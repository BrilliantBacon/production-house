#!/usr/bin/env python3
"""drycall.py: does the kit take this call? It is run, without a picture (functions VP10, VP11, VP14).

usage: python3 src/prod/drycall.py <season_id | storyboard_id> "<call>" ["<call>" …] [--at <second>] [--desk=<season_id>/<lot>]
  e.g. python3 src/prod/drycall.py <storyboard_id> "aCam('near', { of: 'door' })" --at 145

Why: the kit has a camera, a way or a pose under a name only when its own code finds it under that name. The words of the
code do not say it: a word may stand somewhere in the kit, and no camera knows it.
So the engine's own files and the kit's are loaded in Node, as the page loads them (drycall.js), with nothing to paint on,
and each call is run at a second or three. It takes a moment and no graphics card. What only the picture can say (is it
drawn well, is it seen) is not asked here.

For a storyboard, its table of moments is there (MOMENTS; an empty one when the page has none, as in the browser) and a call is
tried at --at, or in the middle of the video. A call that stops for want of a moment says which.
sbcheck.py runs every call of a storyboard this way (S9). As a library: run(kit, calls, …).
--desk: the kit as it is with that lot's desk laid over it (desk.py): what a builder tries before the hand-in.

Output: 'OK|ERROR|WARN call …' lines, then JSON: {"errors": n, "calls": n}. Exit code 1 when a call stops the picture.
"""
import sys

sys.dont_write_bytecode = True

import json                              # noqa: E402
import os                                # noqa: E402
import shutil                            # noqa: E402
import subprocess                        # noqa: E402
from concurrent.futures import ThreadPoolExecutor      # noqa: E402
from pathlib import Path                 # noqa: E402
from urllib.parse import urlencode       # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402

ANIM = Path(__file__).resolve().parents[1] / "anim"                 # the engine: read here, never started (renderlib.py is its door)
ENGINE = ("config.js", "core.js", "fx.js", "timeline.js")          # its files, in the order studio.html loads them
SAYS = 170                                                          # how much of the kit's own words a finding repeats
AT_ONCE = 4                                                         # whole pictures (want=…) are shared out among so many Nodes


def desk_in(args):
    """The desk that a list of words names (--desk=<season_id>/<lot>, or in two words), taken out of the list; None for none."""
    i = next((i for i, x in enumerate(args) if x.partition("=")[0] == "--desk"), None)
    if i is None:
        return None
    word, _, name = args.pop(i).partition("=")
    return name or (args.pop(i) if i < len(args) else "")


def sit(name, root=P.ROOT):
    """--desk: from here on the kit is read as it is with that lot's desk laid over it (desk.py). "", or why it cannot be."""
    import desk
    try:
        desk.sit(name, root)
    except K.KitError as e:
        return str(e)
    return ""


def run(kit, calls, canvas=(1920, 1080), fps=24, duration=10, moments=None, files=(), root=P.ROOT, want=None):
    """Run calls: [{"code": "aCam('near', …)", "names": [the functions it calls], "at": [seconds], "span": [from, to]}].
    Returns (one result per call: {"state", "message", "camera", "idle", "by"} (drycall.js says what they mean), what did not load
    of the kit: [[file, message]]), or (None, why they could not be run here). files: scripts that are loaded after the kit's (a
    film's layout, its parts). want: "painted" or "values": only ask what each call paints (a number made of its strokes) or
    gives back, once for each of its seconds: the result has them under that name."""
    if K.style_of(kit, root).get("engine", "canvas-2d") != "canvas-2d":
        return None, "the kit is drawn by another engine"
    rig, node = K.path(kit, "rig", K.DESK or root), shutil.which("node")
    if not node:
        return None, "Node.js is not on this machine"
    engine = [ANIM / "src" / f for f in ENGINE]
    if not all(f.is_file() for f in engine):
        return None, "the engine's own files are not here (src/anim/src)"
    if not (rig / "brand.js").is_file():
        return None, f"the kit has no {P.rel(rig, root)}/brand.js"
    search = "?" + urlencode({"brand": kit["brand"], "w": canvas[0], "h": canvas[1], "fps": fps, "dur": duration, "render": 1})
    page = [f for f in (ANIM / "node_modules/p5/lib/p5.min.js", ANIM / "node_modules/p5.brush/dist/p5.brush.js") if f.is_file()]
    job = {"search": search, "engine": [str(f) for f in engine], "page": [str(f) for f in page], "rig": str(rig),
           "files": [str(Path(f).resolve()) for f in files], "moments": moments or {}, "want": want}

    def one(mine):
        r = None
        try:
            r = subprocess.run([node, str(Path(__file__).resolve().parent / "drycall.js")], input=json.dumps({**job, "calls": mine}), capture_output=True, text=True, timeout=180)
            return json.loads(r.stdout), ""
        except (subprocess.TimeoutExpired, ValueError):
            return None, (r.stderr.strip().splitlines() or ["no output"])[-1][:200] if r else "it took too long"
    n = max(1, min(AT_ONCE, os.cpu_count() or 1, len(calls))) if want else 1
    with ThreadPoolExecutor(n) as pool:
        got = list(pool.map(one, [calls[i::n] for i in range(n)]))
    for part, why in got:
        if part is None:
            return None, f"src/prod/drycall.js did not come to its end ({why})"
    out = [None] * len(calls)
    for i, (part, _) in enumerate(got):
        out[i::n] = part["calls"]
    return out, got[0][0]["broken"]


def words(message):
    """The kit's own words, short: a list of every name it knows is cut."""
    text = " ".join(str(message or "").split())
    return text if len(text) <= SAYS else text[:SAYS].rsplit(" ", 1)[0].rstrip(",;:") + " …"


def idle_words(result):
    """["of: 'sky'", "'clay'"]: the words of a call the kit does not look at."""
    return [f"{key}: '{word}'" if key else f"'{word}'" for _, key, word in result.get("idle") or []]


def main(argv=None, root=P.ROOT):
    args, at = list(sys.argv[1:] if argv is None else argv), None
    if "--at" in args:
        i = args.index("--at")
        try:
            at = float(args[i + 1])
        except (IndexError, ValueError):
            print("ERROR call - --at takes a second (12.5)")
            return 2
        del args[i:i + 2]
    name = desk_in(args)
    if len(args) < 2 or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args[:1] in (["-h"], ["--help"]) else 2
    why = sit(name, root) if name is not None else ""
    if why:
        print(f"ERROR call - {why}")
        return 1
    import assets as AS
    from sbcheck import LABELLED, calls as calls_of
    page = P.id_path(args[0], root) if "-sb" in args[0] else None
    try:
        kit = K.of_season(args[0], root)
    except K.KitError as e:
        print(f"ERROR call - {e}")
        return 1
    head = (P.read_header(page)[0] or {}) if page else {}
    fmt = head.get("format") or (P.read_header(Path(root) / "content" / str(K.season_of(args[0])) / "season.md")[0] or {}).get("format")
    try:
        canvas = P.load_component("format", fmt, root)[0].get("canvas") or [1920, 1080]
    except P.ComponentError:
        canvas = [1920, 1080]
    length = head.get("duration_s") or 10
    at = length / 2 if at is None else at
    todo = [{"code": c.strip("`"), "names": sorted({n for n, _ in calls_of(c)} - set(LABELLED)), "at": [at], "span": [at, at + 1]} for c in args[1:]]
    got, more = run(kit, todo, canvas, 24, length, P.moments_of(page)[0] if page else None, root=root)
    if got is None:
        print(f"ERROR call - not tried: {more}")
        return 1
    for name, why in more:
        print(f"WARN call - {name} of the kit did not load here: {words(why)}")
    names, errors = AS.Names(kit, K.DESK or root), 0
    for c, g in zip(todo, got):
        lost = [n for n in c["names"] if not names.has(n)]
        bad = bool(lost) or g["state"] in ("stops", "unread")
        errors += bad
        why = (f"the kit has no function {', '.join(lost)}" if lost else words(g.get("message")) if g["state"] in ("stops", "unread", "unsure") else
               f"it does not look at {', '.join(idle_words(g))}" if g.get("idle") else "it runs")
        print(f"{'ERROR' if bad else 'WARN' if g['state'] == 'unsure' or g.get('idle') else 'OK'} call {c['code']}: {why}")
    print(json.dumps({"errors": errors, "calls": len(todo)}))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
