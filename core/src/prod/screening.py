#!/usr/bin/env python3
"""screening.py: the producer's screening: a finished video's hero, large (function VP24 accept_piece;
plan/production/video-production.md §7, plan/production/hero-drawing.md §7).

usage:
    python3 src/prod/screening.py <content_id>
    python3 src/prod/screening.py <content_id> --seen pass|revise --note "<what was seen on the large frames>"

Why: a sheet of small frames answers one question: is it what was approved at the blocking? Whether the hero is well drawn
stands on the large frames. A studio's screening looks at the finished picture on the big screen.

It takes up to 10 whole frames, full size, out of the FINISHED FILE: the shots in which he is largest (the storyboard's
framings, with the sizes the kit's manual gives them), at least one of each segment of a long video, each at the middle of
its longest beat; a film of fewer shots gives its other beats too, the longest first; and the end screen, when there is one: no other
picture is looked at for so long. They are in <piece>/checks/screening/<seconds>-<shot>.jpg; checks/screening.json names the file they are of.
The producer opens each one and asks the questions of hero-drawing.md §5 (is he one body, is it him, does the head belong to
the view, the line, would this frame do as the thumbnail?), then writes the look down with --seen. A fault in how he is
drawn goes to the kit (VP29), then the frames are made again.

Who asks for it: `accept.py piece`, when a build order of the season has new views of the hero ("views").

Output: 'FRAME screening …' lines, then JSON: {"errors": n, "frames": n}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import shutil                            # noqa: E402
import subprocess                        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import herocheck as HC                   # noqa: E402
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import waive as WV                       # noqa: E402

FUNCTION, MOST = "VP24 screening", 10
FRAMING = re.compile(r"^([a-z][a-z0-9_-]*) \(")


def sizes(kit, canvas, root=P.ROOT):
    """{framing: how tall his head is on this canvas, in px}, from the kit's manual."""
    h, _ = P.read_header(K.path(kit, "manual", root))
    wide = canvas[0] > canvas[1] and (h or {}).get("framings_16x9")
    out = {}
    for name, f in ((h or {}).get("framings_16x9" if wide else "framings") or {}).items():
        y = f.get("measured_head_y") or f.get("head_y")
        out[name] = y[1] - y[0] if isinstance(y, list) and len(y) == 2 else 0
    return out


def choose(sb, size, most=MOST):
    """[(second, shot, framing)] in the order of the video: the shots where he is largest, one of each segment first; when these are
    fewer than most, the beats that no frame shows yet, the longest first; and the picture held after the story (the end screen)."""
    rows = H.table(sb, "Timing sheet", strict=True)
    beats = [(float(r["start"]), float(r["end"])) for r in rows if r["track"] == "read"]
    end = max((b for _, b in beats), default=0)
    shots, held, spans = [], [], []
    for r in rows:
        m = FRAMING.match(r["what"]) if r["track"] == "shot" else None
        if m and end and float(r["start"]) >= end - .01 and size.get(m.group(1)):
            held.append((size[m.group(1)], round((float(r["start"]) + float(r["end"])) / 2, 2), r["id"], m.group(1)))
        a, b = (float(r["start"]), min(float(r["end"]), end)) if r["track"] == "shot" else (0, 0)
        if m and b > a and size.get(m.group(1)):
            inside = [(min(y, b) - max(x, a), (max(x, a) + min(y, b)) / 2) for x, y in beats if x < b and y > a]
            shots.append((size[m.group(1)], round(max(inside)[1] if inside else (a + b) / 2, 2), r["id"], m.group(1)))
            spans.append((a, b, r["id"], m.group(1)))
    shots.sort(key=lambda s: (-s[0], s[1]))
    segs = [(g["a"] / 100, g["b"] / 100) for g in P.segments_of(sb)] or [(0, end)]
    first = [next((s for s in shots if a <= s[1] < b), None) for a, b in segs]
    got = [s for s in first if s] + [s for s in shots if s not in first]
    for x, y in sorted(beats, key=lambda q: (q[0] - q[1], q[0])):
        t = round((x + y) / 2, 2)
        got += [(0, t, sid, fr) for a, b, sid, fr in spans if a <= t < b and not any(x <= s[1] < y for s in got)]
    return sorted((t, sid, fr) for _, t, sid, fr in got[:max(most - len(held), 1)] + held)


def not_seen(pdir, final, season, root=P.ROOT):
    """Why a finished video has not had its screening yet, or None (also when its season drew no new view of the hero)."""
    if not HC.draw_him(season, root):
        return None
    f = Path(pdir) / "checks" / "screening.json"
    if not f.is_file():
        return f"this season drew the hero in a new view, so the producer looks at him large in the finished file: run screening.py {Path(pdir).name}"
    if json.loads(f.read_text(encoding="utf-8")).get("file_sha1") != P.sha1_of(final):
        return "checks/screening.json is of an older final file: run screening.py again and look again"
    if R.state(f, FUNCTION, root) != "pass":
        return "the large frames in checks/screening/ have no pass: open each one (hero-drawing.md §5), then screening.py --seen pass|revise --note"
    return None


def cut_out(final, t, to):
    """The picture of a finished film at t seconds as a JPG, in the colours it was drawn in."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(final), "-frames:v", "1", "-vf", P.AS_DRAWN, "-q:v", "2", str(to)], capture_output=True)


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece")
    ap.add_argument("--seen", choices=("pass", "revise"))
    ap.add_argument("--note")
    a = ap.parse_args(argv)
    from cuecheck import storyboard_of

    def stop(msg):
        print(f"ERROR screening - {msg}")
        print(json.dumps({"errors": 1, "frames": 0}))
        return 1
    pdir = P.id_path(a.piece, root)
    if pdir is None or not (Path(pdir) / "piece.md").is_file():
        return stop(P.no_piece(a.piece, root))
    ph, _ = P.read_header(pdir / "piece.md")
    final = pdir / ((ph or {}).get("files") or {}).get("final", "-")
    report, out = pdir / "checks" / "screening.json", pdir / "checks" / "screening"
    if not final.is_file():
        return stop(f"no finished file {P.rel(final, root)}: the screening is of the file the owner will see")
    if a.seen:
        if not report.is_file() or json.loads(report.read_text(encoding="utf-8")).get("file_sha1") != P.sha1_of(final):
            return stop("no large frames of the final file as it is now: run screening.py first")
        if not WV.sentence(a.note or ""):
            return stop('--note says what was seen on the large frames, in a sentence: a screening is a look, not a word')
        R.add(report, FUNCTION, "producer", a.seen, a.note.strip(), root)
        print(f"{a.seen.upper()} screening {pdir.name}")
        print(json.dumps({"errors": 0, "frames": len(json.loads(report.read_text(encoding='utf-8'))["frames"])}))
        return 0
    sb, problem = storyboard_of(pdir, root)
    if problem:
        return stop(problem)
    canvas = ((ph.get("render") or {}).get("canvas")) or [1080, 1920]
    try:
        frames = choose(sb, sizes(K.of_season(K.season_of(pdir.name), root), canvas, root))
    except (K.KitError, KeyError, ValueError) as e:
        return stop(f"the shots cannot be read ({e})")
    if not frames:
        return stop("no shot of the storyboard has a framing the kit's manual has measured")
    if out.is_dir():
        shutil.rmtree(out)                               # frames of an older file (only this program writes here)
    out.mkdir(parents=True)
    rows = []
    for t, shot, fr in frames:
        f = out / f"{t:06.2f}-{shot}.jpg"
        cut_out(final, t, f)
        if not f.is_file():
            return stop(f"no frame at {t:g} s in {final.name}")
        rows.append({"at": t, "shot": shot, "framing": fr, "file": f.name})
        print(f"FRAME screening {P.rel(f, root)}: shot {shot}, {fr}")
    report.write_text(json.dumps({"check": "screening", "piece": pdir.name, "file_sha1": P.sha1_of(final), "frames": rows}, indent=1) + "\n", encoding="utf-8")
    print(f"next: open each one, large (plan/production/hero-drawing.md §5), then screening.py {pdir.name} --seen pass|revise --note \"…\"")
    print(json.dumps({"errors": 0, "frames": len(rows)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
