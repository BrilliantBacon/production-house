#!/usr/bin/env python3
"""stays.py: how long does a film stay in one place at one size? (plan/production/storyboard-long.md §5; functions VP14 block and
VP24a review_film.)

usage: python3 src/prod/stays.py <content_id> [--most 10] [--step .5]                     a film, rough or finished
       python3 src/prod/stays.py --brand <id> --loop <name> [--canvas WxH] [--most 10]    a rough film that is still a loop of the kit

Why: every shot can be right for itself, and the film stands still all the same. A page that says "near, still" five times in a
row does not show it, and in a sheet of single pictures nobody counts seconds. A viewer does.

What it does. The scene is asked where its camera stands, every half second, and in which place of the canon (nothing is painted).
Two seconds show the same picture when the place is the same, the size is within a fifth, and the middle has moved by less than a
fifth of the frame. A cut to the same picture is no change.
    STAY   one picture for longer than --most seconds
    BACK   one picture that comes back unchanged, with other shots between, and fills more than half of a stretch and longer than
           --most seconds of it
The end of the film is left out when it stands still by its order (the last shot: an end screen).
It is a question for the director (VP16) and for the reviewer, never an error: a long still look can be the point of a scene. The
answer is another framing between the same events, or one line that says why the film stays.

Output: 'STAY|BACK film …' lines, then JSON: {"errors": 0, "stays": n, "backs": n, "longest_s": …, "pictures": n}. Written, for a piece:
<piece>/checks/stays.json.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import math                              # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "common")]

import filmcheck as FC                   # noqa: E402
import prodlib as P                      # noqa: E402
import renderlib as RL                   # noqa: E402

SIZE = 1.2                               # one size: the zooms are within this factor
AWAY = .2                                # one framing: the middle has moved by less than this share of the frame's width
MOST = 10.0                              # seconds
FILLS = .5                               # of a stretch: so much of it is the one picture that comes back


def same(p, q, width):
    """Do two seconds show the same picture? p, q: [t, x, y, zoom, place]."""
    return (p[4] == q[4] and abs(math.log(p[3] / q[3])) <= math.log(SIZE)
            and math.hypot(p[1] - q[1], p[2] - q[2]) * min(p[3], q[3]) <= AWAY * width)


def runs(cams, step, width):
    """The film as pictures that stay: [{"from", "to", "cam"}]; each second is held to the first one of its run, so a slow push that
    has come nearer by a fifth begins another."""
    out = []
    for c in cams:
        if out and same(out[-1]["cam"], c, width):
            out[-1]["to"] = round(c[0] + step, 3)
        else:
            out.append({"from": c[0], "to": round(c[0] + step, 3), "cam": c})
    return out


def before(pictures, end):
    """The pictures up to `end`: one that goes on into the last shot counts up to there."""
    return [{**r, "to": r["to"] if end is None else min(r["to"], end)} for r in pictures if end is None or r["from"] < end]


def found(cams, step=.5, width=1920, most=MOST, end=None):
    """(the stays, the ones that come back): of the cameras up to `end` (where the last shot begins, when it stands to the end)."""
    here = before(runs(cams, step, width), end)
    stays = [r for r in here if r["to"] - r["from"] > most]
    backs, had = [], set()
    for i, r in enumerate(here):
        if i in had:
            continue
        alike, total, best = [], 0.0, None
        for j in range(i, len(here)):
            if same(r["cam"], here[j]["cam"], width):
                alike.append(j)
                total += here[j]["to"] - here[j]["from"]
                if len(alike) > 1 and total > most and total >= FILLS * (here[j]["to"] - r["from"]):          # the longest stretch that it fills
                    best = {"from": r["from"], "to": here[j]["to"], "cam": r["cam"], "times": len(alike), "seconds": round(total, 1)}, list(alike)
        if best:
            backs.append(best[0])
            had.update(best[1])
    return stays, backs


def said(cam):
    return f"{cam[4] or 'no place of the canon'}, {cam[3]:g} times, middle {cam[1]:g}, {cam[2]:g}"


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece", nargs="?")
    ap.add_argument("--brand")
    ap.add_argument("--loop")
    ap.add_argument("--canvas")
    ap.add_argument("--most", type=float, default=MOST)
    ap.add_argument("--step", type=float, default=.5)
    a = ap.parse_args(argv)

    def stop(msg):
        print(f"ERROR stays - {msg}")
        print(json.dumps({"errors": 1}))
        return 1
    pdir = None
    if a.loop:
        if a.piece or not a.brand:
            return stop("a loop is asked with --brand <id> --loop <name>")
        name, brand, target = a.loop, a.brand, [f"--brand={a.brand}", f"--loop={a.loop}", *([f"--canvas={a.canvas}"] if a.canvas else [])]
        width = int((a.canvas or "1920x1080").split("x")[0])
    else:
        pdir = P.id_path(a.piece or "-", root)
        if pdir is None or not (Path(pdir) / "piece.md").is_file():
            return stop(P.no_piece(a.piece, root))
        pdir = Path(pdir)
        render = (P.read_header(pdir / "piece.md")[0] or {}).get("render") or {}
        name, brand, target = pdir.name, render.get("brand") or pdir.name.split("-")[0], [f"--piece={pdir.name}"]
        width = (render.get("canvas") or [1080, 1920])[0]
    places = FC.cast(brand, root)[1]
    code, lines = RL.run_render([*target, f"--cams=::{a.step:g}", *([f"--places={','.join(places)}"] if places else [])])
    got = next((x[5:] for x in lines if x.startswith("CAMS ")), None)
    if code or got is None:
        return stop("the scene does not say where its camera stands: " + RL.why(lines)[0])
    cams, end = json.loads(got), None
    if pdir:                                             # the last shot stands to the end of the film: an end screen
        last = RL.value(target[0], "SHOTS.map(s => s[0])")[-1]
        tail = runs([c for c in cams if c[0] >= last], a.step, width)
        end = last if len(tail) == 1 else None
    stays, backs = found(cams, a.step, width, a.most, end)
    for r in stays:
        print(f"STAY film {r['from']:g} to {r['to']:g}: {r['to'] - r['from']:.1f} s of one picture ({said(r['cam'])})")
    for r in backs:
        print(f"BACK film {r['from']:g} to {r['to']:g}: one picture {r['times']} times, {r['seconds']:g} s of it ({said(r['cam'])})")
    out = {"errors": 0, "stays": len(stays), "backs": len(backs), "longest_s": round(max((r["to"] - r["from"] for r in before(runs(cams, a.step, width), end)), default=0), 1),
           "pictures": len(cams)}
    if pdir:
        (pdir / "checks").mkdir(exist_ok=True)
        (pdir / "checks" / "stays.json").write_text(json.dumps({"check": "stays", "piece": name, "scene_sha1": P.scene_sha1(pdir), **out, "most_s": a.most, "stay": stays, "back": backs}, indent=1) + "\n",
                                                    encoding="utf-8")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
