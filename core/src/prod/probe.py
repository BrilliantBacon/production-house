#!/usr/bin/env python3
"""probe.py: check a storyboard's "Must be seen" claims on a piece's real frames (function VP15 check_claims).

usage: python3 src/prod/probe.py <content_id | piece folder> [--from <file of PROBE lines>] [--paper] [--segment <n>]
       python3 src/prod/probe.py <content_id | piece folder> --light <place> [<place> …] --at <seconds>[,<seconds> …]
       python3 src/prod/probe.py <brand> --loop <model loop> [--canvas 1920x1080] --light <place> … --at …

Who runs it: the maker, when the scene is built (and again after every change of staging or camera); the
producer, before the season's pack.
It reads the piece's storyboard (piece.md "storyboard"), takes its "Must be seen" table (src/prod/claims.py has
the grammar), measures every claimed frame with `node render.mjs --piece=<id> --probe=… --actors=…` (the actors'
real shapes on the GPU frame: src/anim/src/core.js probeAt), and judges each claim.
It writes <piece>/checks/probe.json (the measurements and the verdicts).
A claim the director accepted at a look at the blocking (accept.py blocking --accept-failed) stays settled:
- accepted at the pass: the finished scene is held to the number that pass set, not to the storyboard's (a scene
  blocked again is not: --paper);
- accepted at a look that sent the blocking back: the mended pack is held to that look's number, as long as the
  storyboard's claims are the same and the mend did not change the claim's beat. When it did (blockdiff.py's comparison of the
  two packs), the acceptance is void: the storyboard's number holds again, and the line says so;
- accepted, but its measured number can hold nothing (two things that touch at 0 px, a thing not on the frame): it is
  held by a look. It is no error; its line begins with LOOK, the report lists it under "looks", and the finished piece
  is accepted only with what was seen there (accept.py piece --looked).
--from reads saved "PROBE {json}" lines instead of rendering (tests; a machine without a GPU).
--segment <n> (a video made in segments): only the claims whose times all lie inside that segment of the storyboard;
the report goes to <piece>/checks/probe-seg<n>.json, a maker's working report, and checks/probe.json is left alone.

A scene makes its things measurable by tagging them: the brand's rig functions are tagged by element ID
(BRAND.actors); a thing the scene builds from parts is wrapped in actor('<name>', () => { … }), with the name
the storyboard's header lists in "scene_actors".

Light (--light): the claims measure bodies; a light has none. This says what a viewer sees at a place, on the finished
frame (washes, glow and grain; no captions): how bright (0 black, 100 white), what colour, how much of it is bright, and
how far the picture there changes from the first time asked. A place is an actor's name (its own shape, as far as it is
seen; it goes with him) or x,y,w,h in px of the frame; two places at one time tell a lit spot from the ground beside it.
Lit or dark: ask for a dark moment and for the light beside it, in one camera (across a cut everything changes). The bright
part grows at a light, also when the body moves; the change tells only while it lies still (about 2 is the least an eye
sees; the breath and the line's wobble alone make up to 5). --at takes words of the kit too: --at '8.90,lanternTimes()'.
It measures and says; it judges nothing and writes no file.
    LIGHT 8.20 lantern: brightness 52 of 100, colour #7F8B57, 3920 px seen; its bright part (76 and over) 1240 px; against
    8.90: the picture there changed by 14.2, 21 % of it brighter and 3 % darker

Output: one line per claim and time, `OK|LOOK|ERROR claim <id> <t> <who> <must>: <what was measured>`, then JSON:
{"errors": n, "claims": n, "frames": n} (and "looks": [...] when a claim is held by a look). Exit code 1 if a claim fails.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
from concurrent.futures import ThreadPoolExecutor                       # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import blockdiff as BD                   # noqa: E402
import claims as C                       # noqa: E402
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import renderlib                         # noqa: E402


AT_ONCE, LEAST_EACH = 4, 6                                       # browsers that measure frames side by side, and what one of them is worth opening for
LOOKED = {"pass": "at the blocking pass", "look": "at the look that sent this blocking back"}


def settled_of(pdir, sb_path, paper=False, root=P.ROOT):
    """The claims the director accepted at the last look at the blocking: {"<claim id>@<t>": {"at": "pass" | "look",
    "held": its number, or None for a claim held by a look, "must", "paper", "edge"?}}. Empty before any look.
    A pass counts for the pack as it is now, and not with paper=True (a scene blocked again). A look that sent the
    blocking back counts for the pack it saw (checks/blocking-look<n>.json), while the storyboard is the same."""
    checks = Path(pdir) / "checks"
    pack = checks / "blocking.json"
    r = (R.latest(pack, P.BLOCK_APPROVE, root) if pack.is_file() else None) or {}
    at = {"pass": "pass", "revise": "look"}.get(r.get("verdict"))
    if at == "look":
        pack = next((f for f in checks.glob("blocking-look*.json") if R.file_hash(f) == r.get("hash")), None)
    if at is None or (at == "pass" and paper) or pack is None or r.get("hash") != R.file_hash(pack):
        return {}
    was = json.loads(pack.read_text(encoding="utf-8"))
    claims = lambda lines: {k: v for k, v in (lines or {}).items() if k.startswith("claim ")}                    # noqa: E731
    same = P.made_from(was, sb_path) or bool(was.get("lines")) and claims(was["lines"]) == claims(P.staging_lines(sb_path))      # no claim was rewritten since
    out = {k: {**v, "at": at} for k, v in (r.get("held") or {}).items() if same or at == "pass"}
    out.update({k: {"held": None, "at": at} for k in r.get("not_held") or [] if same})
    return out


def beat_of(reads, t):
    """The read row a second lies in (the last one before it, for a second of the end screen)."""
    return max((r for r, (a, _) in reads.items() if a <= t + 1e-6), key=lambda r: reads[r][0], default=None)


def void_of(pdir, settled, reads):
    """{"<claim id>@<t>": why} for the claims accepted at a look that sent the blocking back, when the mend changed their
    beat: what the director accepted is not what is there now. It is known when the pack is of the scene as it is now
    (blocking.py writes it before it runs this program); a maker's own run in between is judged by the numbers."""
    checks = Path(pdir) / "checks"
    beats = {k: beat_of(reads, float(k.split("@")[1])) for k, v in settled.items() if v["at"] == "look"}
    pack = json.loads((checks / "blocking.json").read_text(encoding="utf-8")) if beats else {}
    if not pack.get("sheet") or pack.get("scene_sha1") != P.scene_sha1(pdir):
        return {}
    try:
        frames = BD.compare(checks, only=set(beats.values()))[2]
    except BD.SamePack:
        return {}                                    # nothing was mended yet
    except BD.Unlike as e:
        return {k: f"its beat {beat} cannot be compared with the one the director saw ({e})" for k, beat in beats.items()}
    changed = {k: (beat, BD.changed_at(frames[beat])) for k, beat in beats.items()}
    return {k: f"the mend changed its beat {beat}{BD.told(at, frames[beat])}" for k, (beat, at) in changed.items() if at}


def judge(c, frame, zones, h=None, void=None):
    """One claim on one measured frame: (it holds, what was measured, the marks of its verdict). h: what the director settled
    about it at a look (settled_of), or None. void: why that no longer counts, or None. The marks: "needs" (the number it
    was judged on, when that is not the storyboard's), "set_at_pass" or "set_at_look", "by_look", "void"."""
    ok, msg = C.judge(c, frame, zones)
    if h is None or (h["at"] == "look" and ok):          # nothing was accepted; or it holds as the storyboard says
        return ok, msg, {}
    if void:
        return ok, f"{msg} [the director accepted it {LOOKED[h['at']]}, but {void}: the acceptance is void]", {"void": void}
    marks = {f"set_at_{h['at']}": True}
    if h["held"] is None:
        if ok:
            return ok, msg, {}
        return ok, f"{msg} [the director accepted it {LOOKED[h['at']]}, and no number can hold it: it is held by a look]", {**marks, "by_look": True}
    ok, msg = C.judge({**c, "value": h["held"], "edge_ok": bool(h.get("edge"))}, frame, zones)
    said = "the number was set at the blocking pass" if h["at"] == "pass" else f"the director accepted it {LOOKED['look']}"
    return ok, f"{msg} [{said}; the storyboard says {c['value']:g}]", {**marks, "needs": h["held"]}


def light(where, places, at):
    """What a viewer sees at these places at these times (render.mjs --light), in words, one line for each."""
    code, lines = renderlib.run_render([*where, "--light=" + "|".join(places), f"--at={at}"])
    got = next((json.loads(l[6:]) for l in lines if l.startswith("LIGHT ")), None)
    if code != 0 or got is None:
        print("ERROR render - the light was not measured:\n  " + "\n  ".join(renderlib.why(lines, 8)))
        return 1
    first = got["frames"][0]["t"] if got["frames"] else 0
    for f in got["frames"]:
        for place, g in f["places"].items():
            if not g["px"]:
                print(f"LIGHT {f['t']:.2f} {place}: not on this frame")
                continue
            print(f"LIGHT {f['t']:.2f} {place}: brightness {g['bright']} of 100, colour #{''.join(f'{v:02X}' for v in g['rgb'])}, {g['px']} px seen; "
                  f"its bright part ({got['level'][place]} and over) {g['bright_px']} px"
                  + ("" if g.get("change") is None else f"; against {first:.2f}: the picture there changed by {g['change']:g}, "
                                                        f"{100 * g['up']:.0f} % of it brighter and {100 * g['down']:.0f} % darker"))
    return 0


def frames_of(piece, times, actors, box):
    """(exit code, output) of measuring these seconds: many of them in up to AT_ONCE browsers at the same time, neighbours together, for
    a frame needs no other one; the first that fails speaks for all."""
    n = max(1, min(AT_ONCE, len(times) // LEAST_EACH))
    parts = [times[len(times) * i // n:len(times) * (i + 1) // n] for i in range(n)]
    ask = lambda ts: renderlib.run_render([f"--piece={piece}", "--probe=" + ",".join(f"{t:g}" for t in ts),
                                           "--actors=" + ",".join(actors), "--safe=" + ",".join(str(v) for v in box)])
    with ThreadPoolExecutor(n) as crew:
        got = list(crew.map(ask, parts))
    bad = next((g for g in got if g[0] != 0), None)
    return bad or (0, [ln for _, lines in got for ln in lines])


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece", help="a content id (ab-s02e001-short-v1) or a piece folder; with --loop, a brand (ab)")
    ap.add_argument("--light", nargs="+", metavar="PLACE", help="measure what a viewer sees at these places (an actor's name, or x,y,w,h) instead of the claims")
    ap.add_argument("--at", help="the seconds for --light; the first is the one the others are held against")
    ap.add_argument("--loop", help="with --light: a brand's model loop instead of a piece")
    ap.add_argument("--canvas", help="with --loop: the frame's size (1920x1080)")
    ap.add_argument("--from", dest="src", help="a file of saved PROBE lines (no render)")
    ap.add_argument("--paper", action="store_true",
                    help="not by the numbers of an older pass (a scene blocked again: blocking.py without --final). "
                         "Without it, a claim the director's pass accepted is held to the number that pass set")
    ap.add_argument("--segment", help="a video made in segments: only the claims inside this segment (checks/probe-seg<n>.json)")
    a = ap.parse_args(argv)
    if a.light:
        if not a.at:
            ap.error("--light needs --at <seconds>")
        where = [f"--brand={a.piece}", f"--loop={a.loop}", *([f"--canvas={a.canvas}"] if a.canvas else [])] if a.loop else [f"--piece={Path(a.piece).name}"]
        return light(where, a.light, a.at)
    pdir = Path(a.piece) if Path(a.piece).is_dir() else P.id_path(a.piece, root)
    piece, problem = P.read_header(Path(pdir) / "piece.md")
    if problem:
        print(f"ERROR piece - {problem}")
        return 1
    sb_path = P.id_path(piece.get("storyboard") or "-", root)
    sb_path = Path(str(sb_path) + ".md") if sb_path and not str(sb_path).endswith(".md") else sb_path
    sb, problem = P.read_header(sb_path) if sb_path else (None, "no storyboard")
    if problem:
        print(f"ERROR storyboard {piece.get('storyboard')} {problem}")
        return 1
    fmt, _ = P.load_component("format", sb["format"], root)
    D = float(sb["duration_s"])
    try:
        rows = H.table(sb_path, "Must be seen", strict=True)
    except ValueError:
        print(f"ERROR claims - the storyboard {sb['id']} has no \"Must be seen\" table")
        return 1
    reads = {r["id"]: (float(r["start"]), float(r["end"])) for r in H.table(sb_path, "Timing sheet", strict=True) if r["track"] == "read"}
    claims, problems = C.parse(rows, reads, D)
    if a.segment:                                    # one segment of a video made in segments: the claims that lie inside it
        span = next(((g["a"] / 100, g["b"] / 100) for g in P.segments_of(sb_path) if g["n"] == str(a.segment)), None)
        if span is None:
            print(f"ERROR claims - the storyboard {sb['id']} has no segment {a.segment}")
            return 1
        ends = D if span[1] >= D else None           # the last segment holds the video's last frame too
        claims = [c for c in claims if span[0] <= min(c["times"]) and (max(c["times"]) < span[1] or max(c["times"]) == ends)]
        problems = []                                # the table's own faults are the whole pack's (and sbcheck's) to say
    errors = 0
    for rid, msg in problems:
        print(f"ERROR claim {rid} - {msg}")
        errors += 1
    fps = (piece.get("render") or {}).get("fps") or fmt.get("fps") or 24
    last = D - 1 / fps
    times = sorted({min(t, last) for c in claims for t in c["times"]})
    actors = sorted({w for c in claims for w in c["who"]})
    w, h = fmt["canvas"]
    safe = fmt["safe"]
    box = [safe["left"], safe["top"], w - safe["right"], h - safe["bottom"]]
    if a.src:
        lines = Path(a.src).read_text(encoding="utf-8").split("\n")
    elif not claims:
        lines = []
    else:
        code, lines = frames_of(piece["id"], times, actors, box)
        if code != 0:
            print("ERROR render - the probe render failed:\n  " + "\n  ".join(renderlib.why(lines, 8)))
            return 1
    now = {f"{c['id']}@{min(t, last):.2f}": (c["must"], c["value"]) for c in claims for t in c["times"]}
    settled = {k: h for k, h in settled_of(pdir, sb_path, a.paper, root).items()          # a claim rewritten since that look
               if k in now and (h["held"] is None or (h.get("must"), h.get("paper")) == now[k])}      # (another number) is not
    void = void_of(pdir, settled, reads)
    frames = {}
    for line in lines:
        if line.startswith("PROBE "):
            f = json.loads(line[6:])
            frames[round(float(f["t"]), 2)] = f
    verdicts, looks = [], []
    spans = [] if a.segment else P.segments_of(sb_path)      # a video made in segments: a failed claim names its segment,
    for c in claims:                                         # so the producer knows whose part it is
        for t in c["times"]:
            t = round(min(t, last), 2)
            f = frames.get(t) or frames.get(min(frames, key=lambda x: abs(x - t), default=None))
            key = f"{c['id']}@{t:.2f}"
            got, edge, marks = None, False, {}
            if f is None or abs(float(f["t"]) - t) > 0.021:
                ok, msg = False, "this time was not measured"
            else:
                got, edge = C.measure(c, f)
                ok, msg, marks = judge(c, f, fmt.get("zones"), settled.get(key), void.get(key))
            look = bool(marks.get("by_look"))
            errors += 0 if ok or look else 1
            looks += [key] if look else []
            verdicts.append({"id": c["id"], "t": t, "who": c["who"], "must": c["must"], "ok": ok, "measured": msg,
                             "got": got, "needs": c["value"], "paper": c["value"], **({"edge": True} if edge else {}), **marks})
            seg = "" if ok else next((f" [segment {g['n']}]" for g in spans if g["a"] / 100 <= t < g["b"] / 100 or (g is spans[-1] and t >= g["a"] / 100)), "")
            print(f"{'OK' if ok else 'LOOK' if look else 'ERROR'} claim {c['id']} {t:.2f} {', '.join(c['who'])} {c['must']}: {msg}{seg}")
    summary = {"errors": errors, "claims": len(claims), "frames": len(frames), **({"looks": looks} if looks else {})}
    if not a.src:
        out = Path(pdir) / "checks"
        out.mkdir(exist_ok=True)
        (out / (f"probe-seg{a.segment}.json" if a.segment else "probe.json")).write_text(json.dumps({"piece": piece["id"], "storyboard": sb["id"],
                                                    "scene_sha1": P.scene_sha1(pdir),
                                                    "storyboard_sha1": P.sha1_of(P.id_path(sb["id"])),
                                                    "staging_sha1": P.staging_sha1(P.id_path(sb["id"])), "safe": box, **summary,
                                                    "verdicts": verdicts, "frames": [frames[k] for k in sorted(frames)]}, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
