#!/usr/bin/env python3
"""blockdiff.py: which beats of a blocking sheet changed since the director's look (function VP16 approve_blocking,
the second look; plan/production/video-production.md §5b).

usage: python3 src/prod/blockdiff.py <content_id | piece folder> [--min-db 40]

Who runs it: the producer, after the maker's mend of a blocking the director sent back. `accept.py blocking
--verdict revise` keeps the sheets the director saw (checks/blocking-look<n>.jpg, -beside.jpg and .json). This program
compares the mended sheets (checks/blocking.jpg, blocking-beside.jpg) with them, frame by frame (ffmpeg's PSNR on each
tile): every beat at its middle, near its start and near its end, and at every other second a claim is about. A beat
changed when one of these frames did. It writes checks/blockdiff.json: the beats that changed and where, the beats
that are the same, the hash of the blocking pack it compared, and which words of the storyboard moved since the look
("reworded": the director puts a mended picture into its words in the look itself; the beats have to be the same ones at the
same seconds). (An old look has only the middles; then only they are compared, and a WARN line says so.)
The producer then looks at the changed beats against the director's notes, word for word:
- every note is plainly answered, and no other beat changed in a way that matters: the second look is the
  producer's (`accept.py blocking <id> --by producer --second-look --note "<each note, and the beat that answers it>"`);
- a note is not plainly answered, a claim fails, words changed where no note names a beat, or the beats themselves
  changed (the storyboard was restaged): the director looks again.
Why: a second look by the director loads the director's whole memory, to find what a comparison of the two sheets shows.

Output: 'CHANGED|SAME beat <read id> <t of its middle> psnr <dB>' lines (and, for a change, where: 'at start, end (<t> s
psnr <dB>; …)'), 'REWORDED shot K, sfx S4 …', then JSON: {"errors": n, "look": n, "changed": [...], "same": [...], "at": {read: ["start", …]}}.
Exit 1 when the two sheets cannot be compared.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import math                              # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
from concurrent.futures import ThreadPoolExecutor      # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402

COLS = 5                                 # blocking.py's default: an old pack does not name its columns
MIN_DB = 40.0                            # a frame under this PSNR against the look's changed


class Unlike(Exception):
    """Two packs that cannot be compared: the message says why."""


class SamePack(Unlike):
    """The pack is the one the look saw: nothing was mended yet."""


def owed(pdir, root=P.ROOT):
    """'' or what is still owed of the director's look (VP16) at a video of a season made from a movie script. finish.py says it: the film
    review and the owner come after that look, and accept.py piece, the last step of all, refuses a video without it."""
    p = H.parse_id(Path(pdir).name)
    if not p or P.season_process(p["series"], root) != 3:
        return ""
    s = R.state(Path(pdir) / "checks" / "blocking.json", "VP16 approve_blocking", root)
    if s == "pass":
        return ""
    what = {"none": "nobody has recorded the director's look at the blocked video", "stale": "the director passed another pack than the one that lies there now"}
    return (what.get(s, "the director sent the blocked video back, and no look at the mends is recorded") + " (VP16). It comes before the film review, and accept.py piece "
            "refuses the video without it: blocking.py --again when the scene was mended since, then accept.py blocking (plan/production/video-production.md §5b, steps 3 and 3a)")


def last_look(checks):
    """(n, the sheet, the pack) of the last look the director sent back; (0, None, None) when there is none."""
    looks = sorted((int(m.group(1)), f) for f in checks.glob("blocking-look*.jpg")
                   for m in [re.match(r"^blocking-look(\d+)\.jpg$", f.name)] if m)
    if not looks:
        return 0, None, None
    n, sheet = looks[-1]
    return n, sheet, sheet.with_suffix(".json")


def size_of(image):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", str(image)], capture_output=True, text=True)
    w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
    return w, h


def psnr(a, b, box):
    """The PSNR in dB of one tile (x, y, w, h) of two sheets; math.inf when the tiles are the same."""
    x, y, w, h = box
    crop = f"crop={w}:{h}:{x}:{y}"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(a), "-i", str(b), "-lavfi",
                        f"[0:v]{crop}[a];[1:v]{crop}[b];[a][b]psnr", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"average:(inf|[0-9.]+)", r.stderr)
    if not m:
        raise ValueError("ffmpeg gave no PSNR: " + (r.stderr.strip().splitlines() or ["no output"])[-1])
    return math.inf if m.group(1) == "inf" else float(m.group(1))


def beside(sheet):
    """The sheet of the frames beside the beats' middles, of a pack's sheet (blocking.jpg -> blocking-beside.jpg)."""
    return Path(sheet).with_name(Path(sheet).stem + "-beside.jpg")


def tiles_of(old_sheet, new_sheet, n, cols):
    """The boxes (x, y, w, h) of the n frames of two sheets of one layout; Unlike when they have not the same layout."""
    if size_of(old_sheet) != size_of(new_sheet):
        raise Unlike("the two sheets have another layout (columns or size): make both with the same blocking.py options")
    w, h = size_of(new_sheet)
    tw, th = w // cols, h // math.ceil(n / cols)
    return [((i % cols) * tw, (i // cols) * th, tw, th) for i in range(n)]


def reworded(old, new):
    """Which words of the storyboard moved between two packs: ["shot K", "sfx S4", "claim P8", …] (prodlib.staging_lines), [] when none
    did. Unlike when a pack does not say it (an older program made it)."""
    key = "staging_sha1" if new.get("staging_sha1") and old.get("staging_sha1") else "storyboard_sha1"
    if new.get(key) == old.get(key):
        return []
    was, now = old.get("lines"), new.get("lines")
    if not was or not now:
        raise Unlike("the storyboard's beats, shots or claims changed since the director's look (it was restaged), and a pack of an older "
                     "program does not say which: the director looks again")
    moved = [k for k in {**was, **now} if was.get(k) != now.get(k)]
    if not moved:
        raise Unlike("the storyboard changed since the director's look (it was restaged), and none of its lines says where: the director looks again")
    return moved


def compare(checks, only=None):
    """The mended pack against the pack of the last look, frame by frame: (n of the look, the look's sheet, {read: {"middle":
    (t, dB), "start": …, "end": …, <claim id>: …}}, whether both packs have the frames beside the middles). only: these
    reads. Raises Unlike when the packs cannot be compared."""
    n, old_sheet, old_pack = last_look(checks)
    new_sheet, new_pack = checks / "blocking.jpg", checks / "blocking.json"
    if not n:
        raise Unlike("no earlier look to compare with: the director has not sent this blocking back "
                     "(accept.py blocking --verdict revise keeps the sheet it saw)")
    if not new_sheet.is_file() or not new_pack.is_file():
        raise Unlike("no checks/blocking.jpg and blocking.json: run blocking.py first")
    try:
        new, old = json.loads(new_pack.read_text(encoding="utf-8")), json.loads(old_pack.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise Unlike(f"a blocking pack cannot be read ({e})")
    if new.get("scene_sha1") == old.get("scene_sha1"):
        raise SamePack("checks/blocking.json is still the pack the director sent back: the maker's mend is not blocked yet")
    reworded(old, new)
    beats, before = new.get("beats") or [], old.get("beats") or []
    if [(b["read"], b["t"]) for b in beats] != [(b["read"], b["t"]) for b in before]:
        raise Unlike(f"the beats changed since the director's look ({len(before)} then, {len(beats)} now, or other times): "
                     f"the storyboard was restaged, and the director looks again")
    cols = int(new.get("cols") or COLS)
    if int(old.get("cols") or COLS) != cols:
        raise Unlike("the two sheets have another layout (columns or size): make both with the same blocking.py options")
    jobs = [(b["read"], "middle", b["t"], old_sheet, new_sheet, box)
            for b, box in zip(beats, tiles_of(old_sheet, new_sheet, len(beats), cols))]
    more = (new.get("beside") or {}).get("frames")
    both = bool(more) and more == (old.get("beside") or {}).get("frames") and beside(old_sheet).is_file() and beside(new_sheet).is_file()
    if both:
        jobs += [(f["read"], f["at"], f["t"], beside(old_sheet), beside(new_sheet), box)
                 for f, box in zip(more, tiles_of(beside(old_sheet), beside(new_sheet), len(more), cols))]
    jobs = [j for j in jobs if only is None or j[0] in only]
    with ThreadPoolExecutor(8) as pool:
        levels = list(pool.map(lambda j: psnr(j[3], j[4], j[5]), jobs))
    out = {}
    for (read, at, t, *_), db in zip(jobs, levels):
        out.setdefault(read, {})[at] = (t, db)
    return n, old_sheet, out, both


def changed_at(frames, min_db=MIN_DB):
    """Where a beat changed: the names of its frames under min_db, in the order of time ([]: nowhere)."""
    return [at for at, (t, db) in sorted(frames.items(), key=lambda x: x[1][0]) if db < min_db]


def said(db):
    return "inf" if db == math.inf else f"{db:.1f}"


def number(db):
    """A level as the report writes it: null for two frames that are the same."""
    return None if db == math.inf else round(db, 1)


def told(at, frames):
    """" at start, middle, end (5.2 s psnr 7.9; …)": where a beat changed. The middle's own number stands before it."""
    more = "; ".join(f"{frames[k][0]:g} s psnr {said(frames[k][1])}" for k in at if k != "middle")
    return f" at {', '.join(at)}" + (f" ({more})" if more else "")


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece")
    ap.add_argument("--min-db", type=float, default=MIN_DB, help="a frame under this PSNR counts as changed (default 40)")
    a = ap.parse_args(argv)
    pdir = Path(a.piece) if Path(a.piece).is_dir() else P.id_path(a.piece, root)
    checks = Path(pdir) / "checks"
    try:
        n, old_sheet, beats, both = compare(checks)
    except Unlike as e:
        print(f"ERROR blockdiff - {e}")
        print(json.dumps({"errors": 1, "look": last_look(checks)[0], "changed": [], "same": []}))
        return 1
    if not both:
        print(f"WARN blockdiff - {old_sheet.name} or this pack has no frames beside the beats' middles (it was made by an older "
              f"program): only the middles are compared, and a change beside a middle is not seen")
    changed, same, places = [], [], {}
    for read, frames in beats.items():
        at = changed_at(frames, a.min_db)
        (changed if at else same).append(read)
        t, db = frames["middle"]
        if both and at:
            places[read] = at
        print(f"{'CHANGED' if at else 'SAME'} beat {read} {t:g} psnr {said(db)}{told(at, frames) if read in places else ''}")
    words = reworded(*(json.loads(f.read_text(encoding="utf-8")) for f in (old_sheet.with_suffix(".json"), checks / "blocking.json")))
    if words:
        print(f"REWORDED {', '.join(words)}: the storyboard says it otherwise than at the look. Hold these beats to the words as they are now")
    out = {"errors": 0, "piece": Path(pdir).name, "look": n, "against": f"checks/{old_sheet.name}", "reworded": words,
           "blocking_hash": R.file_hash(checks / "blocking.json"), "min_db": a.min_db, "changed": changed, "same": same,
           "psnr": {read: number(frames["middle"][1]) for read, frames in beats.items()}}
    if both:
        out["at"] = places
        out["beside"] = {read: {at: number(db) for at, (_, db) in frames.items() if at != "middle"} for read, frames in beats.items()}
    (checks / "blockdiff.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"MADE blockdiff {P.rel(checks / 'blockdiff.json', root)}")
    print(json.dumps({"errors": 0, "look": n, "changed": changed, "same": same, **({"at": places} if both else {})}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
