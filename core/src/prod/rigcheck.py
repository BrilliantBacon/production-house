#!/usr/bin/env python3
"""rigcheck.py: prove that a change to the engine or to a brand's rig did not change the old videos' frames, nor the
pictures a build lot was passed on (function VP7 check_build; maker checklist §10a).

usage: python3 src/prod/rigcheck.py <brand_id> [--update [<content_id>:<t1,t2,…>]] [--add <content_id>:<t1,t2,…|shots>] [--report <file.json>]
       python3 src/prod/rigcheck.py <brand_id> --report <file.json> --desk <season_id>/<lot>      (the kit with that lot's desk laid over it: desk.py)
       python3 src/prod/rigcheck.py <brand_id> --keep <season_id> <lot>
       python3 src/prod/rigcheck.py <brand_id> --renew <season_id> <lot> --times <t1,t2,…|all> --by producer --note "<what changed, and which note asked for it>"

Who runs it: the maker after any change in components/brands/<brand_id>/rig/ or src/anim/src/, and the producer
before a build is accepted.
It draws the frames listed in components/brands/<brand_id>/rig/regress.json (finished pieces, at fixed times) and
compares each with the one that was stored. A frame that looks otherwise means an old scene no longer draws the same: a
new control must do nothing at its default.
--update stores today's frames as the new reference (only for a change that is meant to be seen, logged in
plan/log.md); with a film's name and its seconds, those frames alone, and all the others stay held. --add adds frames
of a finished piece to the list; `:shots` takes the middle of every shot. A frame that does not repeat (two renders look
different) is refused by --add. The new rows are written before they are named as added, and before the older frames are looked at:
a run that is cut off later has kept what it said it had.
**A finished film is held from that day on:** the producer adds it with `:shots` (accept.py piece says so). The next
episodes' lots draw in the very files it was made with, and it may be rendered again. The check of a lot names a finished film of its
season that is not in the list.

**What "the same" means** (pictures.py): the same file, byte for byte; or, when the file differs, a picture an eye could not
tell from the stored one. Soft light never gives the same bytes twice; a line one px over is a change. For it the list has
a second file beside it, regress-prints.json: the small print of each picture. An old list has none: its
pictures get theirs at the first check that finds the same bytes (or that runs on the very kit they were kept on), and
until then their bytes decide. Several checks run at the same time: each puts only its own new prints into the list as it is
when it ends, and holds what it drew to the pictures that are kept by then. A frame that differs is drawn a second time before it counts. The lists belong to one
machine's GPU and driver ("made_on" in the file): on another machine, look at what it calls changed before believing it.

**A lot of a build that passed** (VP8) is held in the same way, through its next round inside the season. The pass itself
(accept.py build) keeps the pictures its report names: every time in its tables "Sheet | Loop | Time | …" (of a strip, the
two ends), drawn by the loop its row names (a row without one: by the model loop of the lot's handles page), on the
season's canvas. The list goes to content/<season_id>/build/<lot>/regress.json with its prints beside it, and the pictures
themselves to that lot's checks/kept/, which git does not keep. A second past the end of its loop, and a picture that is
there already, are not kept, and that is said: the row's seconds are of another loop.
From then on the check of that lot (--report content/<season_id>/build/check-<lot>.json) holds them too: a picture of the
first round that looks otherwise is an error. It is shown, old beside new, on the pages checks/changed/<n>.jpg of the lot.
**A picture the round was ordered to change:** say so in the report. The producer looks at the pages and renews those
pictures alone (--renew … --times, with a sentence that says what changed); all the others stay held as they were. What is
renewed is the very picture on the page: when the kit changed since, the check comes again, and the look. A pass, and
--keep (for a lot whose pass could not keep its pictures), only add what the report names newly and drop what it no longer
names: a kept picture is never drawn anew by them. A builder runs neither --keep nor --renew: it would hide a change.

**The other lots that passed:** the next lots draw in their files. So the check of a lot also looks at the pictures of each
lot of its season that passed and whose files this one changes (those on its desk that differ from the kit's; after its hand-in,
those it handed in): its kept sheets, and the large stills of the views it drew (herocheck.py). It names every one that looks
otherwise with this lot's files, old beside new on its own pages checks/others/<n>.jpg. A WARN and no error: whoever changed it looks, and no second pass is asked. It is done when nothing else
of the check is an error: it may draw some hundred pictures. At the desk "old" is what the
kit draws without the desk, so what somebody else changed before is not laid at this lot's door, and a list without small prints
can be asked too. After the hand-in there is nothing but the pass to compare with: the lots that wrote in those files are named.

**Several lots closed on one kit** (at a season's end) need the old frames drawn once: the check of the first lot draws them, and the
next ones take its word (one line, "drawn by the check of lot …") as long as the kit, the engine, the old films' scenes and the list
are byte for byte the same, it found nothing, and it is less than a day old. Each lot's own sheets are always drawn. A lot's own
earlier check is no such word, and a check without --report draws everything.

Output: one line per frame, `OK|ERROR frame <content_id> <t> …` (for a lot's sheets, one line for each that changed and one
for the rest), then JSON: {"errors": n, "frames": n} (and "sheets": n for a lot whose sheets are kept; "others": {lot: how
many of its pictures look otherwise with this lot's files}, and in the report file their names; --keep: {"errors", "kept"};
--renew: {"errors", "renewed", "still_changed"}).
Exit code 1 if any frame differs.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import contextlib                        # noqa: E402
import datetime                          # noqa: E402
import fcntl                             # noqa: E402
import hashlib                           # noqa: E402
import json                              # noqa: E402
import os                                # noqa: E402
import re                                # noqa: E402
import shutil                            # noqa: E402
import tempfile                          # noqa: E402
import threading                         # noqa: E402
from concurrent.futures import ThreadPoolExecutor        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import ownpython                         # noqa: E402,F401  (first: the house's own Python, which has numpy)
import numpy as np                       # noqa: E402
import desk as DK                        # noqa: E402
import kitcheck                          # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import outputlib as OUT                  # noqa: E402
import pictures as PC                    # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import renderlib                         # noqa: E402
import waive as WV                       # noqa: E402

ROOT = P.ROOT
RENEW = "VP7 renew_pictures"
BROWSERS = 4                             # that draw at the same time, whatever is asked for
SLOTS = threading.BoundedSemaphore(BROWSERS)
READERS = 8                              # pictures read side by side
DAY = datetime.timedelta(days=1)         # so long one lot's check speaks for another's old frames: after it the browser or the driver may be another
A_FEW = 12                               # changed pictures: so many are drawn a second time; when more changed, no slip of the machine did it
TIME = re.compile(r"(?<![\w.])(?:\d+(?:\.\d+)?|\.\d+)")                        # 7, 0.50, .5


# ---------------------------------------------------------------- drawing
def render(where, times, into):
    """({t: its PNG file in the folder `into`}, the GPU line). where: the flags that name what is drawn (a piece, or a brand's
    model loop). Many frames are drawn by several browsers side by side."""
    share = [times[i::BROWSERS] for i in range(BROWSERS)] if len(times) > 2 * BROWSERS else [times]
    with ThreadPoolExecutor(BROWSERS) as pool:
        got = list(pool.map(lambda ts: render_some(where, ts, into), share))
    return {t: f for out, _ in got for t, f in out.items()}, got[0][1]


def render_some(where, times, into):
    with SLOTS:
        code, lines = renderlib.run_render([*where, "--stills=" + ",".join(str(t) for t in times), f"--out={renderlib.there(into)}"], long=True)
    if code != 0:
        raise SystemExit("rigcheck.py: the render failed:\n  " + "\n  ".join(renderlib.why(lines, 8)))
    gpu = next((line[5:].strip() for line in lines if line.startswith("GPU:")), "")
    return {t: Path(into) / ("t" + f"{float(t):.2f}".replace(".", "_") + ".png") for t in times}, gpu


def hash_of(path):
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()


def each(work, things):
    """[work(thing)], several side by side (what is drawn takes its turn at the browsers: SLOTS)."""
    with ThreadPoolExecutor(READERS) as pool:
        return list(pool.map(work, things))


def twice(where, times, tmp):
    """The frames drawn in two runs: {t: (its file, its small print)} of those that look the same in both, [t] of the others,
    and the GPU line."""
    (one, gpu), (two, _) = (render(where, times, tempfile.mkdtemp(dir=tmp)) for _ in range(2))

    def said(t):
        text = PC.small_print(PC.pixels(one[t]))
        return text if hash_of(one[t]) == hash_of(two[t]) or not PC.differs(text, PC.pixels(two[t])) else None
    prints = dict(zip(times, each(said, times)))
    return {t: (one[t], prints[t]) for t in times if prints[t]}, [t for t in times if not prints[t]], gpu


# ---------------------------------------------------------------- the lists
def key(f):
    """A picture's name in the list of prints: the piece or the loop, and the second."""
    return f"{f.get('piece') or f['loop']} {f['t']:g}"


def read_list(path):
    """A list of kept pictures, each with its loop and the kit it was kept on (an old list says both once,
    for all of them); an empty one when there is none."""
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    data["frames"] = [f if "piece" in f else {"loop": f.get("loop") or data.get("loop"), "t": f["t"], "sha1": f["sha1"], "rig": f.get("rig") or data.get("rig_sha1")}
                      for f in data.get("frames") or []]
    return data


def prints_file(path):
    return path.with_name(path.stem + "-prints.json")


def read_prints(path):
    """{key: [the hash of the picture it is of, the small print]} of a list."""
    f = prints_file(path)
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def list_of(kit, root=ROOT):
    """The kit's list of old frames, where its card says it is (or beside its drawing files)."""
    return K.path(kit, "regress", root) or K.path(kit, "rig", root) / "regress.json"


def list_sha1(path):
    """A mark of the pictures a list keeps now: what a check said of them holds as long as they are the same ones."""
    return hashlib.sha1(json.dumps(sorted((key(f), f["sha1"]) for f in read_list(path)["frames"])).encode()).hexdigest()[:12]


def drawn_from(kit, data, root=ROOT):
    """A mark of everything the old frames are drawn from and held to: the kit's drawing files, the engine, the old films' own scenes, and
    the pictures the list keeps. While it is the same, a second drawing can only give the same answer."""
    h, anim = hashlib.sha1(f"{K.rig_sha1(kit, root)} {list_sha1(list_of(kit, root))}".encode()), renderlib.ANIM
    films = [P.id_path(name, root) for name in sorted({f["piece"] for f in data["frames"]})]
    for f in [anim / "render.mjs", anim / "studio.html", *sorted((anim / "src").rglob("*.js")), *(f for d in films if d for f in sorted(Path(d).glob("*.js")))]:
        if f.is_file():
            h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()[:12]


def looked_at(report, mark):
    """Another lot of the same season whose check drew the old frames from the very same files, against the same pictures, and found
    nothing: (the lot, when), or None. Several lots that are closed on one kit need them drawn once. A lot's own earlier check
    is none."""
    me = Path(report).stem.removeprefix("check-")
    for f in sorted(Path(report).resolve().parent.glob("check-*.json")):
        try:
            got = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        lot = f.stem.removeprefix("check-")
        if me != lot and isinstance(got, dict) and (got.get("check"), got.get("drawn_from"), got.get("mode"), got.get("errors"), got.get("frames_of")) == ("rigcheck", mark, "check", 0, None):
            try:
                if datetime.datetime.now() - datetime.datetime.fromisoformat(str(got.get("at"))) < DAY:
                    return lot, str(got["at"])
            except ValueError:
                pass
    return None


def print_of(prints, f):
    """The small print of a kept picture, or None: a print of another picture than the kept one is none."""
    row = prints.get(key(f))
    return row[1] if row and row[0] == f["sha1"] else None


# A check draws for minutes, and others check, renew and add meanwhile. So nothing of a list is written back as it was read: whoever
# writes reads it again, as it is at that moment, and puts only its own rows into it (else a check that began before
# somebody kept pictures anew ends after it and writes its old prints back).
@contextlib.contextmanager
def one_writer(path):
    """One call at a time writes a list and its prints. (The lock is on the list: it is written in its place, so it stays the same file.)"""
    fd = os.open(path, os.O_RDONLY) if path.is_file() else None
    try:
        if fd is not None:
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        if fd is not None:
            os.close(fd)


def write_list(path, data, prints):
    """The list and its prints, one line a picture (git then shows which one was renewed)."""
    head = {k: v for k, v in data.items() if k not in ("frames", "loop", "rig_sha1")}
    rows = ",\n".join("  " + json.dumps(f, ensure_ascii=False) for f in data["frames"])
    with one_writer(path):
        path.write_text(json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ("," if head else "") + '\n "frames": [' + (f"\n{rows}\n ]" if rows else "]") + "\n}\n", encoding="utf-8")
        put_prints(path, prints)


def write_prints(path, prints):
    """Beside a list as it is now: the prints this call made (put_prints)."""
    with one_writer(path):
        put_prints(path, prints)


def put_prints(path, prints):
    """For every picture the list has now, the print that is of it: the one that stands there, else this call's. One of a picture that
    is kept no longer goes."""
    f, there, rows = prints_file(path), read_prints(path), read_list(path)["frames"]
    now = {key(r): next(p[key(r)] for p in (there, prints) if print_of(p, r)) for r in rows if print_of(there, r) or print_of(prints, r)}
    if now and now != there:
        new = f.with_name(f".{f.name}.new")
        new.write_text("{\n" + ",\n".join(f" {json.dumps(k, ensure_ascii=False)}: {json.dumps(v)}" for k, v in now.items()) + "\n}\n", encoding="utf-8")
        os.replace(new, f)


def put_rows(path, mine, rows, prints):
    """Old videos' frames that this call added or kept anew, into the list as it is now. mine: the list as this call has it (what it says
    beside its frames)."""
    if rows:
        with one_writer(path):
            data, new = {**{k: v for k, v in mine.items() if k != "frames"}, **read_list(path), "made_on": mine["made_on"]}, {key(f): f for f in rows}
            data["frames"] = [new.pop(key(f), f) for f in data["frames"]] + list(new.values())
            path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
            put_prints(path, prints)


def still_odd(path, found):
    """Of the pictures a call found changed [(the frame, its new file, where)], those that are not what the list keeps now: one that
    was kept anew while the call drew is held to that one."""
    rows, prints, out = {key(f): f for f in read_list(path)["frames"]}, read_prints(path), []
    for f, new, places in found:
        now = rows.get(key(f), f)
        if now["sha1"] != f["sha1"]:
            places = [] if hash_of(new) == now["sha1"] else PC.differs(print_of(prints, now), PC.pixels(new)) if print_of(prints, now) else None
            if places == []:
                continue
        out.append((now, new, places))
    return out


def picture_name(f):
    """The file of a kept picture in its lot's checks/kept/ (on the disk only: about 4 MB each)."""
    return re.sub(r"[^\w-]", "_", f"{f['loop']}-{f['t']:.2f}") + ".png"


def changed(where, frames, prints, tmp, rig=None, kept=None):
    """([(the frame, its new file, where it differs)], the GPU line) of the kept frames that no longer look the same, in two
    runs. Where: the places of pictures.differs(), or None when only the bytes can be compared. A picture that holds and has
    no small print yet gets it here (prints): from the same bytes, or, on the very kit it was kept on (rig), from two
    drawings that look alike. kept: the folder of the pictures themselves; one that is missing there is put there."""
    def look(job):
        """None when the frame looks the same as it was kept, else where it differs."""
        f, new, before = job
        text, h = print_of(prints, f), hash_of(new)
        if h == f["sha1"] or text:
            places = [] if h == f["sha1"] else PC.differs(text, PC.pixels(new))
            text = text or PC.small_print(PC.pixels(new))
        else:
            text = PC.small_print(PC.pixels(new))
            places = [] if before and rig and f.get("rig") == rig and not PC.differs(text, PC.pixels(before)) else None
        if places or places is None:
            return places if places else "bytes"
        prints[key(f)] = [f["sha1"], text]
        if kept and not (kept / picture_name(f)).is_file():
            kept.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(new, kept / picture_name(f))
        return None

    def round_of(which, before):
        got, gpu = render(where, [f["t"] for f in which], tempfile.mkdtemp(dir=tmp))
        said = each(look, [(f, got[f["t"]], before.get(f["t"])) for f in which])
        return got, {f["t"]: s for f, s in zip(which, said) if s is not None}, gpu
    first, odd, gpu = round_of(frames, {})
    if odd:                                      # drawn a second time before it counts
        got, odd, gpu = round_of([f for f in frames if f["t"] in odd], first)
        return [(f, got[f["t"]], None if odd[f["t"]] == "bytes" else odd[f["t"]]) for f in frames if f["t"] in odd], gpu
    return [], gpu


# ---------------------------------------------------------------- which pictures a lot keeps
def sheet_rows(report):
    """[(the sheet, the loop its row names or "", [its seconds])] of a report's tables "Sheet | Loop | Time | …" (the loop's
    column may be left out). The seconds: every number of the cell; of a strip, its two ends. A row that says "-" for its
    loop was drawn by none (a cut out of another sheet): it is left out."""
    rows, at = [], None
    for line in report.read_text(encoding="utf-8").split("\n"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if cells and cells[0] == "Sheet" and "Time" in cells:
            at = {n: cells.index(n) for n in ("Time", "Loop") if n in cells}
        elif not cells:
            at = None
        elif at and len(cells) > max(at.values()):
            loop = cells[at["Loop"]].strip("`") if "Loop" in at else ""
            times = [float(x) for x in TIME.findall(cells[at["Time"]])]
            if times and not (loop and loop in kitcheck.NONE):
                rows.append((cells[0], loop, times))
    return rows


def loop_flags(kit, season_id, loop, root):
    return [f"--brand={kit['brand']}", f"--loop={loop}", *kitcheck.canvas_args(season_id, root)]


def lengths(kit):
    """{model loop: how many seconds it has, or None when it does not say}, as the page itself gives them; {} when the page
    does not load (the drawing itself will say why)."""
    try:
        got = renderlib.value(f"--brand={kit['brand']}", "Object.fromEntries(Object.entries(LOOPS).map(([k, f]) => [k, f.len ?? null]))")
    except (RuntimeError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def wanted(kit, season_id, lot, root=ROOT):
    """What the report of a lot names to be kept: ({loop: [its seconds]}, [a word about each row that no loop can draw], what
    is wrong with the whole table, or None). ({}, [], None) for a lot that draws nothing (its handles page names no loop)."""
    build, what = Path(root) / "content" / season_id / "build", f"{season_id}/{lot}"
    report, page = build / f"report-{lot}.md", build / lot / "handles.md"
    rows = sheet_rows(report) if report.is_file() else []
    loops = sorted({r["Loop"].strip() for r in kitcheck.read_rows(page)[0]} - set(kitcheck.NONE)) if page.is_file() else []
    if page.is_file() and not loops and not any(loop for _, loop, _ in rows):
        return {}, [], None
    if not rows:
        return {}, [], f'its report names no sheet (a table "Sheet | Loop | Time | What the cell shows" in {P.rel(report, root)})'
    lost = list(dict.fromkeys(sheet for sheet, loop, _ in rows if not loop)) if len(loops) != 1 else []
    said = (f'which loop draws {", ".join(lost[:4])}{", …" if len(lost) > 4 else ""}? Its handles page names {len(loops)} model loops '
            f'({", ".join(loops) or P.rel(page, root) + " is not there"}), so each row of the report\'s table names its own (column "Loop")')
    named, words, known = {}, [f"WARN sheet {what}: {said}: they are not kept"] if lost else [], lengths(kit)
    for _, loop, times in rows:
        if loop or not lost:
            named.setdefault(loop or loops[0], set()).update(times)
    if not named:
        return {}, [], said
    for loop, times in list(named.items()):
        if known and loop not in known:
            words.append(f"WARN sheet {what} {loop}: the kit has no model loop of this name: its {P.plural(len(times), 'second')} are not kept")
            del named[loop]
            continue
        past = sorted(t for t in times if t > (known.get(loop) or t))         # there it shows its last picture again and again
        if past:
            words.append(f"WARN sheet {what} {loop}: this loop is {known[loop]:g} s long, and {len(past)} of the {len(times)} seconds lie past its end "
                         f"({', '.join(f'{t:g}' for t in past[:4])}{', …' if len(past) > 4 else ''}): they are not kept. \"Time\" is the loop's own second "
                         f"(what --stills takes), and the column \"Loop\" names the loop of a row that is not of the handles page's")
        named[loop] = sorted(times - set(past))
    return {loop: times for loop, times in named.items() if times}, words, None


def copies(frames, prints):
    """{a picture's key: the key of the one before it on its loop that looks the same}."""
    seen, out = {}, {}
    for f in frames:
        text = print_of(prints, f)
        size, row = PC.flat(text) if text else (None, None)
        twin = next((k for k, h, s, r in seen.setdefault(f["loop"], [])
                     if h == f["sha1"] or row is not None and s == size and np.abs(r - row).max() <= 1), None)
        if twin:
            out[key(f)] = twin
        else:
            seen[f["loop"]].append((key(f), f["sha1"], size, row))
    return out


def draw_kept(kit, season_id, lot, root=ROOT):
    """The pictures of a lot that are kept from its pass on: those its report names. Each one that is kept already stays as
    it is; a new one is drawn now, twice. Returns (what store_kept() writes, or None, the lines to print, what is wrong, or
    None). Nothing is stored: the new pictures wait in the lot's checks/kept-new/."""
    folder, what = Path(root) / "content" / season_id / "build" / lot, f"{season_id}/{lot}"
    named, lines, problem = wanted(kit, season_id, lot, root)
    if problem:
        return None, lines, problem
    if not named:
        return (None, lines, "no loop can draw a row of its report's table, so nothing of it is kept, and what was kept before stays") if lines else (
            None, [f"OK sheet {what}: its handles page names no model loop: there is nothing to keep"], None)
    old, prints, rig = read_list(folder / "regress.json"), read_prints(folder / "regress.json"), K.rig_sha1(kit, root)
    have, gone = {}, []
    for f in old["frames"]:
        if f["t"] in named.get(f["loop"], ()):
            have[key(f)] = f
        else:
            gone.append(key(f))
    new_dir, files, gpu, frames, odd = folder / "checks/kept-new", {}, old.get("made_on", ""), [], {}
    shutil.rmtree(new_dir, ignore_errors=True)
    new = {loop: ts for loop, times in named.items() if (ts := [t for t in times if key({"loop": loop, "t": t}) not in have])}
    with tempfile.TemporaryDirectory(prefix="rigcheck-") as tmp:
        for loop, (good, odd[loop], gpu) in zip(new, each(lambda loop: twice(loop_flags(kit, season_id, loop, root), new[loop], tmp), new)):
            for t, (file, text) in good.items():
                f = {"loop": loop, "t": t, "sha1": hash_of(file), "rig": rig}
                have[key(f)], prints[key(f)], files[key(f)] = f, [f["sha1"], text], new_dir / picture_name(f)
                new_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(file, files[key(f)])
    for loop, times in named.items():
        here = [have[k] for k in (key({"loop": loop, "t": t}) for t in times) if k in have]
        twins = copies(here, prints)
        here = [f for f in here if key(f) not in twins]
        frames += here
        lines += [f"OK sheet {what} {loop} {t:g} does not repeat (two renders look different): not kept" for t in odd.get(loop, [])]
        if twins:
            some = ", ".join(f"{k.rsplit(' ', 1)[1]} is {t.rsplit(' ', 1)[1]} again" for k, t in list(twins.items())[:3])
            lines.append(f"WARN sheet {what} {loop}: {len(twins)} of its {len(times)} seconds show the same picture as an earlier one ({some}"
                         f"{', …' if len(twins) > 3 else ''}): kept once. Are they seconds of another loop? The column \"Loop\" names it")
        added = sum(1 for f in here if key(f) in files)
        lines.append(f"OK sheet {what} {loop}: {len(here)} frames of its report kept (build/{lot}/regress.json"
                     + ("" if added == len(here) else f"; {added} of them new, the others as they were" if added else "; all as they were") + ")")
    if gone:
        lines.append(f"OK sheet {what}: {P.plural(len(gone), 'kept picture')} left the list: the report no longer names {'them' if len(gone) > 1 else 'it'}, "
                     f"or no loop has that second ({', '.join(gone[:6])}{', …' if len(gone) > 6 else ''})")
    return {"list": {"brand": kit["brand"], "made_on": gpu, "frames": frames}, "prints": prints, "files": files}, lines, None


def store_kept(data, season_id, lot, root=ROOT):
    """Write what draw_kept() drew: the list, its prints (both in git), and the pictures (on the disk only)."""
    folder = Path(root) / "content" / season_id / "build" / lot
    kept, names = folder / "checks/kept", {picture_name(f) for f in data["list"]["frames"]}
    for k, file in data["files"].items():
        if file.name in names:
            kept.mkdir(parents=True, exist_ok=True)
            shutil.move(file, kept / file.name)
    shutil.rmtree(folder / "checks/kept-new", ignore_errors=True)
    for file in kept.glob("*.png"):
        if file.name not in names:
            file.unlink()
    write_list(folder / "regress.json", data["list"], data["prints"])


def keep(kit, season_id, lot, root=ROOT):
    """--keep: a lot whose pass could not keep its pictures. (The pass itself does the same: accept.py build.)"""
    data, lines, problem = draw_kept(kit, season_id, lot, root)
    if data:
        store_kept(data, season_id, lot, root)
    print("\n".join(lines + ([f"ERROR sheet {season_id}/{lot}: {problem}"] if problem else [])))
    print(json.dumps({"errors": 1 if problem else 0, "kept": len(data["list"]["frames"]) if data else 0}))
    return 1 if problem else 0


# ---------------------------------------------------------------- a lot's next round
def hold(kit, report, root=ROOT):
    """The kept sheets of the lot whose check this is (…/content/<season_id>/build/check-<lot>.json): (how many changed, how
    many are held), and prints. (0, None) for a report of anything else, for a lot that keeps none, and for one that a newer
    lot replaced (lots.py)."""
    build, lot = lot_of(report)
    path = build / lot / "regress.json" if lot else None
    if not path or not path.is_file():
        return 0, None
    gone = LO.replaced(build, lot)
    if gone:                                       # a newer lot draws it: nobody can draw these frames any more, and nobody needs to
        print(f"OK sheet {build.parent.name}/{lot}: replaced by {LO.by(gone)} ({gone['date']}): its kept frames are no longer drawn")
        return 0, None
    data, prints, season_id = read_list(path), read_prints(path), build.parent.name
    what, odd, rig = f"{season_id}/{lot}", [], K.rig_sha1(kit, root)
    loops = {}
    for f in data["frames"]:
        loops.setdefault(f["loop"], []).append(f)
    with tempfile.TemporaryDirectory(prefix="rigcheck-") as tmp:
        for loop, (found, gpu) in zip(list(loops), each(lambda loop: changed(loop_flags(kit, season_id, loop, root), loops[loop], prints, tmp, rig, path.parent / "checks/kept"), loops)):
            found = still_odd(path, found)
            loops[loop] = (len(loops[loop]) - len(found), gpu)
            odd += found
            for f, _, places in found:
                print(f"ERROR sheet {what} {loop} {f['t']:g} changed: " + (f"at {PC.where(places)}" if places else
                      "it is not the kept file byte for byte, and it was kept before pictures had a small print, so light alone may do that: look at it"))
        pages = show(odd, path.parent / "checks", rig)
    write_prints(path, prints)
    if odd:
        gpu = next((g for _, g in loops.values() if g != data.get("made_on")), None)
        times = ",".join(f"{f['t']:g}" if len(loops) == 1 else f"{f['loop']}:{f['t']:g}" for f, _, _ in odd)
        print("  A picture of the round that passed no longer looks the same" + (f" (or another GPU: kept on \"{data.get('made_on')}\", now \"{gpu}\")" if gpu else "")
              + ". Look at each row: the new picture with a box where it changed; the old one there; the new one there:")
        for page, names in pages:
            print(f"  {P.rel(page, root)}: {', '.join(names)}")
        print("  When this round was ordered to change them: say so in the report. The producer looks at these pages and renews those pictures "
              f"alone: python3 src/prod/rigcheck.py {kit['id']} --renew {what.replace('/', ' ')} --times {times} --by producer --note \"<what changed on "
              "them, and which note asked for it>\"")
    for loop, (n, _) in loops.items():
        print(f"OK sheet {what} {loop}: {n} kept frames unchanged")
    return len(odd), len(data["frames"])


# ---------------------------------------------------------------- the pictures of the other lots that passed
def lot_of(report):
    """(the build folder, the lot) whose check a report is (…/content/<season_id>/build/check-<lot>.json), or (None, None)."""
    build, lot = Path(report).resolve().parent, re.fullmatch(r"check-(.+)\.json", Path(report).name)
    return (build, lot[1]) if lot and build.name == "build" else (None, None)


def files_changed(kit, build, lot, desk=None, root=ROOT):
    """The drawing files of the kit that a lot changes: on its desk, those that are no longer as the kit has them (in brand.js the
    list of files does not count: every new file adds its name there); after its hand-in (no desk), those it handed in."""
    if desk is None:
        return set(LO.handed_in(build, lot).get("files") or [])
    rig, bare = K.path(kit, "rig", root), lambda f: DK.LIST.sub(r"\1\3", f.read_text(encoding="utf-8", errors="replace"))
    return {n for n in DK.changed(desk) if (rig / n).is_file() and not DK.same(desk / n, rig / n) and not (n == "brand.js" and bare(desk / n) == bare(rig / n))}


def passed_on(build, lot):
    """The pictures a lot was passed on: the large stills of the views it drew, by the view's name (herocheck.py), then its kept
    sheets. A still has no small print: the hash of its pixels is all that is known of it."""
    page, report, views = build / lot / "views.json", build / f"hero-{lot}.json", {}
    if page.is_file() and report.is_file():
        loop = json.loads(page.read_text(encoding="utf-8")).get("loop")
        views = {(loop, v["at"]): v for v in json.loads(report.read_text(encoding="utf-8")).get("views") or [] if v.get("frame")}
    sheets = [{**f, "view": views.pop((f["loop"], f["t"]))["view"]} if (f["loop"], f["t"]) in views else f for f in read_list(build / lot / "regress.json")["frames"]]
    return [{"loop": loop, "t": t, "sha1": v["frame"], "view": v["view"]} for (loop, t), v in views.items()] + sheets


def shared(kit, report, desk=None, root=ROOT):
    """{another lot of the season that passed: the drawing files that it and this lot both change}. A lot's files are those its
    order names and those it handed in. Without a lot that keeps no picture, that is replaced, or that this lot's order draws anew
    as a whole."""
    build, lot = lot_of(report)
    mine, out = files_changed(kit, build, lot, desk, root) if lot else set(), {}
    for other in LO.lots(build) if mine else []:
        if other != lot and (build / other / "regress.json").is_file() and not LO.replaced(build, other) and lot not in LO.announced(build, other):
            names = [str(f).strip("` ").split() for f in LO.header(build, other).get("files") or []]
            its = {words[0].strip("`").rpartition("/")[2] for words in names if words} | set(LO.handed_in(build, other).get("files") or [])
            if mine & its:
                out[other] = sorted(mine & its)
    return out


def draw_loops(kit, season_id, frames, tmp, stuck, root=ROOT):
    """{(loop, second): its file} of kept pictures. A loop that does not draw is left out; stuck[loop] says why."""
    loops = {}
    for f in frames:
        loops.setdefault(f["loop"], set()).add(f["t"])

    def one(loop):
        try:
            return render(loop_flags(kit, season_id, loop, root), sorted(loops[loop]), tempfile.mkdtemp(dir=tmp))[0]
        except SystemExit as e:
            stuck[loop] = " · ".join(line.strip() for line in str(e).splitlines()[1:3])
            return {}
    return {(loop, t): file for loop, files in zip(loops, each(one, loops)) for t, file in files.items()}


def others(kit, report, both, before=None, root=ROOT):
    """The kept pictures of other lots that passed (both: shared()), drawn with this lot's files: prints which look otherwise with
    them, makes their pages, and returns {lot: [their names]}. before: a folder that draws as the kit does without this lot's desk.
    After the hand-in there is none: then the small prints of their passes are all there is to compare with, and whoever wrote in
    those files may have changed them."""
    build, lot = lot_of(report)
    folder, stuck = build / lot / "checks/others", {}
    prints = {o: read_prints(build / o / "regress.json") for o in both}
    kept = [(o, f) for o in both for f in passed_on(build, o)]
    shutil.rmtree(folder, ignore_errors=True)
    with tempfile.TemporaryDirectory(prefix="rigcheck-") as tmp:
        odd, state = look_at_others(kit, build.parent.name, kept, prints, before, tmp, stuck, root)

        def page(i):
            rows = [(old or build / o / "checks/kept" / picture_name(f), new, places) for o, f, old, new, places in odd[i:i + PC.ROWS]]
            PC.beside([(PC.pixels(old) if old.is_file() else None, PC.pixels(new), places) for old, new, places in rows], folder / f"{i // PC.ROWS + 1}.jpg")
        if odd:
            folder.mkdir(parents=True)
            each(page, range(0, len(odd), PC.ROWS))
    out = {}
    for o, names in both.items():
        what, files, its = f"sheet {build.parent.name}/{o}", " and ".join([", ".join(names[:-1])] * (len(names) > 1) + names[-1:]), [(f, s) for (x, f), s in zip(kept, state) if x == o]
        mine, many, blind = [f.get("view") or key(f) for x, f, *_ in odd if x == o], P.plural(len(its), "kept picture"), sum(1 for _, s in its if s is None)
        lost = sorted({f["loop"] for f, _ in its} & set(stuck))
        for loop in lost:
            print(f"WARN {what} {loop}: that lot passed, and this loop does not draw with this lot's {files}: {stuck[loop]}")
        if mine:
            out[o] = mine
            wrote = [x for x in LO.lots(build) if x not in (o, lot) and set(names) & set(LO.handed_in(build, x).get("files") or [])]
            than = f"with this lot's {files}" if before else f"than at its pass (this lot wrote in {files}{', and so did ' + LO.say(wrote) if wrote else ''})"
            print(f"WARN {what}: that lot passed, and {len(mine)} of its {many} {'looks' if len(mine) == 1 else 'look'} otherwise {than}: "
                  f"{', '.join(mine[:4])}{f' and {len(mine) - 4} more' if len(mine) > 4 else ''}")
        elif not lost and before:
            gone = sum(1 for _, s in its if s)
            print(f"OK {what}: its {many} look the same with this lot's {files}" + (f" ({gone} of them {'is' if gone == 1 else 'are'} no longer as at its pass: somebody else's change)" if gone else ""))
        elif not lost and blind < len(its):
            print(f"OK {what}: {len(its) - blind} of its {many} look as at its pass (this lot wrote in {files})")
        if blind and not before:
            print(f"INFO {what}: {blind} of its {many} cannot be compared: no small print of them was kept, and their bytes are others now. From a desk they can "
                  "(--desk): the check then compares them with what the kit draws without it")
    if out:
        last = -(-len(odd) // PC.ROWS)
        print(f"  Look at each row of {P.rel(folder, root)}/1.jpg{f' to {last}.jpg' if last > 1 else ''} (in the order of {P.rel(report, root)}, \"others\"): the new picture with a box where "
              "it changed; the old one there; the new one there")
        print("  What this lot's order asks for: its report says which of them change, and why. What the order does not ask for: mend it. No second pass of the other lot is needed")
    return out


def look_at_others(kit, season_id, kept, prints, before, tmp, stuck, root=ROOT):
    """(the pictures [(lot, picture)] that this lot draws otherwise: [(lot, picture, how the kit draws it without this lot's desk or None, the new
    file, where)]; for each picture whether it is no longer as at its pass: False, True, or None when only its bytes can say so)."""
    at = lambda job: (job[1]["loop"], job[1]["t"])                # noqa: E731
    new, old, places = draw_loops(kit, season_id, [f for _, f in kept], tmp, stuck, root), {}, []

    def aged(job):
        if at(job) not in new or job[1]["sha1"] in (hash_of(new[at(job)]), PC.pixel_hash(PC.pixels(new[at(job)])) if "view" in job[1] else None):
            return False
        text = print_of(prints[job[0]], job[1])
        return bool(PC.differs(text, PC.pixels(new[at(job)]))) if text else None
    state = each(aged, kept)
    odd = [job for job, s in zip(kept, state) if s or s is None and before]
    if odd and before:                           # what the kit draws without the desk: the question is what THIS lot changes
        with DK.drawn_from(before):
            old = draw_loops(kit, season_id, [f for _, f in odd], tmp, {}, root)
        odd = [job for job in odd if at(job) in old]
    texts = dict(zip(map(at, odd), each(lambda job: PC.small_print(PC.pixels(old[at(job)])), odd))) if before else {}
    for again in (False, True):                  # drawn a second time before it counts
        if again and len(odd) > A_FEW:
            break
        new = draw_loops(kit, season_id, [f for _, f in odd], tmp, stuck, root) if again else new
        odd = [job for job in odd if at(job) in new]
        places = each(lambda job: PC.differs(texts.get(at(job)) or print_of(prints[job[0]], job[1]), PC.pixels(new[at(job)])), odd)
        odd, places = [job for job, p in zip(odd, places) if p], [p for p in places if p]
    return [(*job, old.get(at(job)), new[at(job)], p) for job, p in zip(odd, places)], state


def table_said(kit, report, root=ROOT):
    """The words about the sheet table of the lot whose check this is: what of it could not be kept at the pass, said while
    the builder can still mend it (the seconds of the film on a loop of nine panels). No error: the pass does not need it.
    Nothing of a lot that passed and has no new round: its pass said it, and nobody works on its table."""
    build, lot = lot_of(report)
    if not lot or not (build / f"report-{lot}.md").is_file() or P.lot_stands(build, lot, root):
        return
    _, words, problem = wanted(kit, build.parent.name, lot, root)
    for word in words + ([f"WARN sheet {build.parent.name}/{lot}: {problem}"] if problem else []):
        print(word)


def show(odd, checks, rig):
    """Old beside new, for the eyes of the one who may renew them: the pages checks/changed/<n>.jpg, the new pictures in
    checks/changed/new/, and what they are in changed.json. Pages of an earlier check are taken away: a look belongs to the
    pictures as they are now. Returns [(page, [its pictures from top to bottom])]."""
    folder, pages, rows = checks / "changed", [], []
    shutil.rmtree(folder, ignore_errors=True)
    for i in range(0, len(odd), PC.ROWS):
        part, page = odd[i:i + PC.ROWS], folder / f"{i // PC.ROWS + 1}.jpg"
        (folder / "new").mkdir(parents=True, exist_ok=True)
        cells = []
        for f, new, places in part:
            old, a = checks / "kept" / picture_name(f), PC.pixels(new)
            cells.append((PC.pixels(old) if old.is_file() else None, a, places or []))
            shutil.copyfile(new, folder / "new" / picture_name(f))
            rows.append({"loop": f["loop"], "t": f["t"], "was": f["sha1"], "sha1": hash_of(new), "page": page.name})
        PC.beside(cells, page)
        pages.append((page, [key(f) for f, _, _ in part]))
    if odd:
        (folder / "changed.json").write_text(json.dumps({"rig_sha1": rig, "frames": rows}, indent=1) + "\n", encoding="utf-8")
    return pages


def renew(kit, season_id, lot, times, by, note, root=ROOT):
    """--renew: the pictures a round was ordered to change, and no others, become the kept ones: the very pictures that stand
    on the pages of the last check."""
    build, what = Path(root) / "content" / season_id / "build", f"{season_id}/{lot}"
    path, folder, report = build / lot / "regress.json", build / lot / "checks/changed", build / f"report-{lot}.md"
    seen, data, prints = folder / "changed.json", read_list(path), read_prints(path)

    def stop(msg):
        print(f"ERROR sheet {what}: {msg}")
        print(json.dumps({"errors": 1, "renewed": 0}))
        return 1
    if re.split(r"[\s/(,]", (by or "").strip())[0] != "producer":
        return stop("a kept picture is renewed by the producer (--by producer), never by the one who drew it")
    if not WV.sentence(note or ""):
        return stop("--note says in a sentence what changed on them, and which note or order asked for it")
    again = f"run the check (python3 src/prod/rigcheck.py {kit['id']} --report {P.rel(build / f'check-{lot}.json', root)}) and look at its pages"
    if not seen.is_file() or not report.is_file():
        return stop(f"no kept picture of this lot is known as changed: {again}")
    got = json.loads(seen.read_text(encoding="utf-8"))
    if got["rig_sha1"] != K.rig_sha1(kit, root):
        return stop(f"the kit changed after these pages were made, and a look is a look at the picture that is kept: {again} again")
    rows, wanted = got["frames"], []
    for one in [x.strip() for x in (times or "").split(",") if x.strip()]:
        loop, _, t = one.rpartition(":")
        hits = rows if one == "all" else [r for r in rows if TIME.fullmatch(t) and r["t"] == float(t) and loop in ("", r["loop"])]
        if not hits:
            return stop(f"{one} is not on the pages of what changed ({', '.join(key(r) for r in rows)}): it stays as it was kept")
        if len(hits) > 1 and one != "all":
            return stop(f"{one} stands on two loops: name one ({', '.join(key(r).replace(' ', ':') for r in hits)})")
        wanted += [r for r in hits if r not in wanted]
    frames = {key(f): f for f in data["frames"]}
    old = [key(r) for r in wanted if frames.get(key(r), {}).get("sha1") != r["was"]]
    if not wanted or old:
        return stop(f"--times names the pictures ({', '.join(key(r) for r in rows)}, or all)" if not wanted else f"{', '.join(old)}: the list changed after these pages were made: {again} again")
    (build / lot / "checks/kept").mkdir(parents=True, exist_ok=True)
    for r in wanted:
        new = folder / "new" / picture_name(r)
        frames[key(r)].update(sha1=r["sha1"], rig=got["rig_sha1"])
        prints[key(r)] = [r["sha1"], PC.small_print(PC.pixels(new))]
        shutil.move(new, build / lot / "checks/kept" / picture_name(r))
        print(f"OK sheet {what} {key(r)} renewed")
    write_list(path, data, prints)
    R.add(report, RENEW, by.strip(), "pass", note.strip(), root, frames=[{"loop": r["loop"], "t": r["t"], "was": r["was"], "now": r["sha1"]} for r in wanted])
    left = [r for r in rows if r not in wanted]
    if left:
        seen.write_text(json.dumps({**got, "frames": left}, indent=1) + "\n", encoding="utf-8")
        print(f"  still changed, and held as they were kept: {', '.join(key(r) for r in left)}")
    else:
        shutil.rmtree(folder, ignore_errors=True)
        print("  next: the plain check again, then the pass")
    print(json.dumps({"errors": 0, "renewed": len(wanted), "still_changed": len(left)}))
    return 0


def renewed(build, lot):
    """The pictures of a lot that were renewed since its last pass, with the producer's words, or "" (accept.py writes them
    into the record of the next pass)."""
    out = []
    for r in R.load(Path(build)):
        if str(r.get("output") or "").endswith(f"/report-{lot}.md"):
            if r.get("function") == P.BUILD_APPROVE and r.get("verdict") == "pass":
                out = []
            elif r.get("function") == RENEW:
                out.append(f"{', '.join(key(f) for f in r['frames'])} ({r['note']})")
    return "; ".join(out)


# ---------------------------------------------------------------- the old videos' frames
def seconds_of(piece, said):
    """The seconds of a film that --add and --update name: numbers, or "shots": the middle of every shot, as its scene has them."""
    if said.strip() != "shots":
        return [float(x) for x in said.split(",") if x.strip()]
    try:
        at = renderlib.value(f"--piece={piece}", "[...SHOTS.map(s => s[0]), DUR]")
    except RuntimeError as e:
        raise SystemExit(f"rigcheck.py: the scene of {piece} does not say where its shots begin: {e}") from e
    return [round((a + b) / 2, 2) for a, b in zip(at, at[1:]) if b > a]


def held_before(kit, film, header, root=ROOT):
    """The folder of the nearest film that a version comes from, mend after mend, of which the list holds frames, or None."""
    have = {f.get("piece") for f in read_list(list_of(kit, root))["frames"]}
    while header.get("change_type") == "fix" and header.get("parent"):
        film = Path(film).parent / header["parent"]
        if film.name in have:
            return film
        header = P.read_header(film / "piece.md")[0] or {}
    return None


def drawn_alike(film, before):
    """True when a version's scene is, word for word, that of a film it comes from (only its sound was mended, say): no shot of it is drawn otherwise."""
    scene = lambda f: {p.name: re.sub(rf"(?<![\w-]){re.escape(f.name)}(?![0-9])", "", p.read_text(encoding="utf-8"))                     # noqa: E731
                       for p in [f / "scene.js", *P.scene_parts(f), f / P.MOMENTS_JS] if p.is_file()}
    return (film / "scene.js").is_file() and scene(film) == scene(before)


def add_command(kit, film, header, root=ROOT):
    """The command that holds the kit to a finished film (its folder): the middle of every shot. Of a version that mends another one only what is new goes in; the
    rest is held with the film it comes from (when that one is in the list)."""
    before = held_before(kit, film, header, root)
    return f"python3 src/prod/rigcheck.py {kit['id']} --add {Path(film).name}:" + (f"<a second in each shot that differs from {before.name}>" if before else "shots")


def not_held(kit, frames, report, root=ROOT):
    """A line for each finished film of this build's season (accepted by the producer, or with an OK of the owner; one that was sent back or
    dropped since is not finished) of which the list has no frame. (A photo has no shots: nothing of it is drawn anew. And a version whose scene
    is that of the film it comes from is held with that one.)"""
    build, have = Path(report).resolve().parent, {f["piece"] for f in frames}
    films = {f.parent: P.read_header(f)[0] or {} for f in sorted(build.parent.glob("*e[0-9]*/*/piece.md"))} if build.name == "build" else {}
    loose = {film: h for film, h in films.items() if film.name not in have and h.get("format") != "photo" and OUT.is_finished(film, h, root)}
    return [f"WARN film {film.name}: it is finished, and no frame of it is held: a lot could change it without a word. {add_command(kit, film, h, root)}"
            for film, h in loose.items() if not (before := held_before(kit, film, h, root)) or not drawn_alike(film, before)]


def whose(kit, report, desk=False, root=ROOT):
    """A line under old frames that changed, or "": who has handed in since they were all the same. (A lot may be ordered to change old
    frames: without this line every other lot would look for the fault in its own files.) The state they were all the
    same in is that of the newest plain check without an error, of any lot of this build."""
    build, lot = lot_of(report)
    now, best, at = K.rig_sha1(kit, root, live=True), None, lambda r: str(r.get("at") or "")[5:16].replace("T", " ")            # noqa: E731
    for f in sorted(Path(build).glob("check-*.json")) if lot else []:
        try:
            got = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        way = LO.since(build, got.get("rig_sha1"), now) if got.get("mode") == "check" and got.get("errors") == 0 else None
        if way is not None and (best is None or len(way) < len(best[0])):
            best = way, f"the check of lot {f.stem.removeprefix('check-')}" + (f" ({at(got)})" if at(got) else "")
    if best is None:
        return ""
    came = "; ".join(f"lot {r['lot']}, {at(r)} ({', '.join(r['files'])})" for r in best[0])
    if came:
        return f"INFO the old frames were all the same at {best[1]}. Handed in since then: {came}. Look at the frames, and there, before you search in your own files"
    return f"INFO {best[1]} drew the kit as it is now and found the old frames all the same: " + ("it is what lies on this desk" if desk else "the list of the frames is another one since, or this computer's driver")


def main(argv=None, root=ROOT):
    with DK.drawn_from():
        return checked(argv, root)


def checked(argv, root):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("kit", help="the kit (<code>-<style>), or its brand (<code>)")
    ap.add_argument("--update", nargs="?", const="all", metavar="<content_id>:<t1,t2,…>", help="keep today's frames: all of them, or those named")
    ap.add_argument("--add", action="append", default=[], metavar="<content_id>:<t1,t2,…|shots>")
    ap.add_argument("--report", help="also write the result as JSON to this file (a build's check-<lot>.json: the lot's kept sheets are held too)")
    ap.add_argument("--keep", nargs=2, metavar=("<season_id>", "<lot>"), help="a lot that passed: keep the frames its report names")
    ap.add_argument("--renew", nargs=2, metavar=("<season_id>", "<lot>"), help="the producer, after a look at the pages of what changed: keep the new pictures of --times")
    ap.add_argument("--times", metavar="<t1,t2,…|all>")
    ap.add_argument("--by")
    ap.add_argument("--note")
    ap.add_argument("--desk", metavar="<season_id>/<lot>", help="draw with that lot's desk laid over the kit (desk.py)")
    a = ap.parse_args(argv)
    if a.desk and (a.update or a.add or a.keep or a.renew):
        raise SystemExit("rigcheck.py: what is kept is what the kit draws: hand the desk in first (desk.py --hand-in)")
    try:
        away = P.PL.guard_id(root, a.kit)                                                   # (in the core, or in another project)
        if away:
            raise K.KitError(away)
        kit = K.find(a.kit, root)
        if a.desk:
            DK.sit(a.desk, root)
    except K.KitError as e:
        raise SystemExit(f"rigcheck.py: {e}")
    if not a.desk:
        DK.still(kit, root)
    if a.keep:
        return keep(kit, *a.keep, root)
    if a.renew:
        return renew(kit, *a.renew, a.times, a.by, a.note, root)
    desk = DK.place(*a.desk.split("/", 1), root) if a.desk else None
    both = shared(kit, a.report, desk, root) if a.report and not (a.update or a.add) else {}
    before = DK.bench(kit, desk / "nothing", root) if both and desk else None               # the kit as it is, without this desk
    mark = K.rig_sha1(kit, root)
    path = list_of(kit, root)
    data = read_list(path) if path.is_file() else {"brand": kit["brand"], "made_on": "", "frames": []}
    prints, errors = read_prints(path), 0
    with tempfile.TemporaryDirectory(prefix="rigcheck-") as tmp:
        for spec, anew in [(s, False) for s in a.add] + ([(a.update, True)] if a.update not in (None, "all") else []):
            piece, _, ts = spec.partition(":")
            have = {f["t"]: f for f in data["frames"] if f["piece"] == piece}
            times = seconds_of(piece, ts)
            new, strange = [], [t for t in times if anew and t not in have]
            if strange or not times:
                raise SystemExit(f"rigcheck.py: {spec}: " + (f"the list has no frame of {piece} at {', '.join(f'{t:g}' for t in strange)} (it has {', '.join(f'{t:g}' for t in have) or 'none'})" if strange else "which seconds?"))
            good, odd, gpu = twice([f"--piece={piece}"], times, tmp)
            for t in times:
                if t in odd:
                    print(f"ERROR frame {piece} {t} does not repeat (two renders differ): not {'stored' if anew else 'added'}")
                    errors += 1
                elif anew or t not in have:
                    if not anew:
                        data["frames"].append({"piece": piece, "t": t})
                    f = have[t] if anew else data["frames"][-1]
                    f["sha1"] = hash_of(good[t][0])
                    prints[key(f)] = [f["sha1"], good[t][1]]
                    new.append(f)
            data["made_on"] = gpu
            put_rows(path, data, new, prints)
            for f in new:
                print(f"OK frame {piece} {f['t']} {'stored anew' if anew else 'added'}")
        by_piece = {}
        for f in data["frames"]:
            by_piece.setdefault(f["piece"], []).append(f)
        source = None if a.desk or a.update or a.add or not a.report else drawn_from(kit, data, root)
        before_us = looked_at(a.report, source) if source else None
        if before_us:
            print(f"OK frames: {P.plural(len(data['frames']), 'old frame')} unchanged: drawn by the check of lot {before_us[0]} ({before_us[1]}) from the same kit, engine and scenes")
            by_piece = {}

        def drawn(piece):
            where, frames = [f"--piece={piece}"], by_piece[piece]
            return render(where, [f["t"] for f in frames], tempfile.mkdtemp(dir=tmp)) if a.update == "all" else changed(where, frames, prints, tmp)
        for (piece, frames), (got, gpu) in zip(by_piece.items(), each(drawn, by_piece)):
            if a.update == "all":
                data["made_on"] = gpu
                for f, text in zip(frames, each(lambda f: PC.small_print(PC.pixels(got[f["t"]])), frames)):
                    f["sha1"] = hash_of(got[f["t"]])
                    prints[key(f)] = [f["sha1"], text]
                put_rows(path, data, frames, prints)
                for f in frames:
                    print(f"OK frame {piece} {f['t']} stored")
                continue
            found = {f["t"]: places for f, _, places in still_odd(path, got)}
            for f in frames:
                if f["t"] not in found:
                    print(f"OK frame {piece} {f['t']} unchanged")
                    continue
                errors += 1
                print(f"ERROR frame {piece} {f['t']} changed: an old scene no longer draws the same" + (f" (at {PC.where(found[f['t']])})" if found[f["t"]] else "")
                      + ("" if gpu == data.get("made_on") else f" (or another GPU: stored on \"{data.get('made_on')}\", now \"{gpu}\")"))
    write_prints(path, prints)
    if errors and a.report and (line := whose(kit, a.report, bool(a.desk), root)):
        print(line)
    odd, sheets = hold(kit, a.report, root) if a.report else (0, None)
    errors += odd
    changes = others(kit, a.report, both, before, root) if both and not errors else {}
    if both and errors:                            # some hundred pictures more: not for a check that comes again anyway
        print(f"  The pictures of {LO.say(both)}, in whose files this lot draws, are looked at when this check has no errors")
    if a.report:
        table_said(kit, a.report, root)
        for line in not_held(kit, data["frames"], a.report, root):
            print(line)
    since = None if a.desk else K.gone_on(kit, mark, root)
    if since:
        print(since)
    result = {"errors": errors, "frames": len(data["frames"]), **({} if sheets is None else {"sheets": sheets}), **({"others": {o: len(names) for o, names in changes.items()}} if changes else {}),
              **({"frames_of": before_us[0]} if before_us else {})}
    if a.report:                                   # VP7 check_build: the report accept.py reads
        mode = "update" if a.update else ("add" if a.add else "check")      # only a plain check proves "old frames unchanged"
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(json.dumps({"check": "rigcheck", "brand": kit["brand"], "kit": kit["id"], "mode": mode,
                                              "at": datetime.datetime.now().isoformat(timespec="seconds"), "rig_sha1": mark, "list_sha1": list_sha1(path), **({"drawn_from": source} if source else {}), **result, **({"others": changes} if changes else {})}) + "\n", encoding="utf-8")
        for line in LO.other_marks(Path(a.report).parent, Path(a.report).stem.removeprefix("check-"), mark, K.rig_sha1(kit, root, live=True)):
            print(line)
    print(json.dumps(result))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
