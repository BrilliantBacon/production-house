#!/usr/bin/env python3
"""blocking.py: the blocking pack of a piece: one frame per beat, and the claims measured (functions VP14 block_scene
and VP15 check_claims; plan/production/video-production.md).

usage: python3 src/prod/blocking.py <content_id | piece folder> [--final | --again] [--no-render] [--w <px>] [--cols <n>]
       python3 src/prod/blocking.py <content_id | piece folder> --segment <n> [--w 480] [--cols 4]
       python3 src/prod/blocking.py <content_id | piece folder> --same "<why>"        after --final, or with it
(--w and --cols by themselves: 270 and 5 for an upright picture, as always; 320 and 6 for a wide one)

Who runs it: the maker, when the scene is blocked: everything stands in its place and pose at every beat, with no
polish between the beats, no sound and no captions yet. The director looks at the pack before any animation.
It reads the piece's storyboard, takes the middle of every read row (R1 … Rn), and
1. renders one contact sheet of those frames: <piece>/checks/blocking.jpg (render.mjs --sheet, on the GPU); and a second
   one of the frames beside those middles, checks/blocking-beside.jpg: every beat near its start and near its end (10%
   and 90% of it, as a claim's "R7 start" and "R7 end"), and every other second a claim is about. It is there for the
   comparison of a mended pack with the one the director saw (blockdiff.py), and to look at when a beat moves.
   **A shot in which no beat's middle falls** (a short one, a repeat cut into several pictures) would stand on no sheet, and
   nobody would see it before it is animated: its own middle stands on its segment's sheet, and in a video that is not made in
   segments on a sheet of its own, checks/blocking-shots.jpg;
2. runs probe.py: the storyboard's "Must be seen" claims on real frames: <piece>/checks/probe.json;
3. writes <piece>/checks/blocking.json: the times, the hashes of the scene and of the storyboard it was made from,
   the claims' result. src/prod/accept.py records the director's verdict on this file, and refuses it once the
   scene or the storyboard is another one.
--final is for the finished scene, after the blocking was approved: the same frames go to <piece>/checks/final.jpg,
the claims are measured again, and <piece>/checks/final.json says which scene and storyboard that sheet is of.
**It is run before the film is drawn** (a claim that fails costs a mend, not a drawing) **and once more after it:** it is held to the film:
which beats the scene and the kit draw otherwise now than they are in the finished frames (renderrec.py). As long as scene, kit, storyboard and
the director's pass are those of the sheet that lies there, that second run draws no sheet and measures no claim again (KEPT): it only compares. When the scene's own files changed after the render and no beat shows it, the change lies between two of
those pictures or no viewer can see it: the film is rendered again, or --same says why it stays (it counts for this scene
and that render only; accept.py piece writes it into its record).
blocking.json is left as it is, so the director's approval stays on the blocking it saw. The claims are then
judged on the numbers that pass set (probe.py: a claim the director accepted is held to its measured number). A claim
the director accepted and no number can hold is named with LOOK, and its frame is drawn large on checks/final-looks.jpg:
whoever accepts the piece looks at it there (accept.py piece --looked).
A pack the director has passed is not written over: without --final the program refuses. --again blocks the scene
again all the same, and the pass is lost (the director looks again).
--no-render skips 1 and 2 and only writes the times (tests; a machine without a GPU).
A film that was laid out (layout.py): when the layout changed after the parts were made from it, the program says which shots are
otherwise in it now. While nobody has worked in the parts it makes no pack of the older ones: layout.py writes them again first.
A video made in segments (its storyboard has segment lines; each segment is its own part file, seg-<n>.js, made by
its own maker):
- before any sheet, the part files are read without the engine (prodlib.parts_problems, prodlib.check_parts): every
  segment line has its part file and no other lies beside them, scene.js is the loader the program wrote, each part
  parses, declares no name at its top level, and registers its shots inside its own segment. A fault stops the run.
- --segment <n> is the working sheet of that segment alone, for its maker: one frame per beat of the segment goes to
  <piece>/checks/work-seg<n>.jpg, between the segment's first frame and its last (its two joins: what the hand-over
  lines say), and the claims that lie inside the segment are measured (checks/probe-seg<n>.json). A claim the director
  settled is judged as the pack or the final run judges it (probe.py). It writes no pack and needs no pass.
- the pack (no --segment, when every segment is made) is the whole video's, and so is --final. Beside the sheet of
  every beat it makes, from the same scene: one larger sheet per segment (checks/blocking-seg<n>.jpg, or
  final-seg<n>.jpg) and THE JOINS SHEET (checks/blocking-joins.jpg, or final-joins.jpg): for every border between
  two segments the last frame before it and the first frame after it, side by side (outside a wipe that lies on
  the border), and then the end screen (the story's last frame, the end screen's first, its middle and the video's
  last). No beat's middle shows a join or the end screen, so these frames are the only look at them. The pack's
  JSON names them under "views".

Output: 'MADE blocking …' lines, then JSON: {"errors": n, "beats": n, "claims": n} (and "looks": n, the claims held by a
look). Exit 1 when a claim fails or could not be measured.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import hashlib                           # noqa: E402
import json                              # noqa: E402
from concurrent.futures import ThreadPoolExecutor                       # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import blockdiff as BD                   # noqa: E402
import claims as C                       # noqa: E402
import header as H                       # noqa: E402
import layout as LY                      # noqa: E402
import moments                           # noqa: E402
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import probe                             # noqa: E402
import renderlib                         # noqa: E402
import renderrec                         # noqa: E402
import waive as WV                       # noqa: E402
from cuecheck import storyboard_of       # noqa: E402


AT_ONCE = 4                              # sheets of one pack that are drawn at the same time, each in its own browser


def scene_hash(pdir):
    """The hash of the piece's scene as it is now (prodlib.scene_sha1: scene.js, and the part files of a scene made
    in segments)."""
    return P.scene_sha1(pdir)


def segment_of(sb, n):
    """(start, end) in seconds of segment <n> of a storyboard, or None."""
    for g in P.segments_of(sb):
        if g["n"] == str(n):
            return g["a"] / 100, g["b"] / 100
    return None


def judged_by(pdir):
    """What the claims of the finished scene are judged on beside the storyboard: the pack the director passed, with what that pass said."""
    pack = Path(pdir) / "checks" / "blocking.json"
    said = R.latest(pack, P.BLOCK_APPROVE) if pack.is_file() else None
    return hashlib.sha1(json.dumps([P.sha1_of(pack) if pack.is_file() else None, said], sort_keys=True).encode("utf-8")).hexdigest()[:12]


def still_true(pdir, out, root=P.ROOT):
    """The report of an earlier --final run when all it drew and measured is of the scene, the kit, the storyboard and the pass as they are
    now, its pictures lie there and every claim held: then only the film's pictures are left to compare. Else None."""
    was, checks = renderrec.read(pdir, "final.json") or {}, Path(pdir) / "checks"
    if any(was.get(k) != out[k] for k in ("storyboard_sha1", "staging_sha1", "scene_sha1", "beats", "cols", "w")) or was.get("rig_sha1") != renderrec.now(pdir, root)["rig_sha1"]:
        return None
    if not was.get("sheet") or was.get("judged_by") != judged_by(pdir) or not was.get("probe") or was["probe"].get("errors") != 0:
        return None
    if not all((Path(pdir) / f).is_file() for f in [was["sheet"], *(was.get("views") or [])]):
        return None
    claims = renderrec.read(pdir, "probe.json") or {}
    return was if claims.get("scene_sha1") == out["scene_sha1"] and claims.get("errors") == 0 and claims.get("claims") == was["probe"].get("claims") else None


def beat_times(sb_path):
    """[(read id, the middle of the read in seconds)] of a storyboard's read rows, in order."""
    rows = [r for r in H.table(sb_path, "Timing sheet", strict=True) if r["track"] == "read"]
    return [(r["id"], round((float(r["start"]) + float(r["end"])) / 2, 2)) for r in rows]


def bare_shots(sb_path):
    """[(shot, its middle in seconds)]: the shots of the story in which no beat's middle falls: one frame per beat shows none of them.
    (The end screen is no shot of the story; the joins sheet shows it.)"""
    rows, middles = H.table(sb_path, "Timing sheet", strict=True), [t for _, t in beat_times(sb_path)]
    end = max((float(r["end"]) for r in rows if r["track"] == "read"), default=0)
    shots = [(r["id"], float(r["start"]), float(r["end"])) for r in rows if r["track"] == "shot"]
    return [(name, round((a + b) / 2, 2)) for name, a, b in shots if a < end - 1e-6 and not any(a <= t < b for t in middles)]


def beside_frames(sb_path, fps, D):
    """The frames of a pack beside the beats' middles: [{"read", "at", "t"}]: each beat near its start and near its end,
    then every second a claim is about that is none of these ("at" is the claim's id; two claims on one frame: the first),
    then the shots that have no beat's middle ("at": "shot W")."""
    reads = {r["id"]: (float(r["start"]), float(r["end"])) for r in H.table(sb_path, "Timing sheet", strict=True) if r["track"] == "read"}
    share = {"start": C.SHARE["start"][0], "end": C.SHARE["end"][0]}
    out = [{"read": rid, "at": at, "t": round(a + (b - a) * k, 2)} for rid, (a, b) in reads.items() for at, k in share.items()]
    drawn = [f["t"] for f in out] + [t for _, t in beat_times(sb_path)]
    try:
        claims, _ = C.parse(H.table(sb_path, "Must be seen", strict=True), reads, D or max(b for _, b in reads.values()))
    except ValueError:
        claims = []                                           # a storyboard without the table: probe.py says so
    for c in claims:
        for t in c["times"]:
            t = round(min(t, D - 1 / fps) if D else t, 2)
            if all(abs(t - x) >= 0.5 / fps for x in drawn):
                out.append({"read": probe.beat_of(reads, t), "at": c["id"], "t": t})
                drawn.append(t)
    return out + [{"read": probe.beat_of(reads, t), "at": f"shot {name}", "t": t} for name, t in bare_shots(sb_path)
                  if all(abs(t - x) >= 0.5 / fps for x in drawn)]


def no_beat(bare):
    """'the shots H at 7.3 s and KB at 31.8 s, which have no beat of their own': what a sheet shows beside its beats."""
    said = [f"{shot} at {t:g} s" for shot, t in bare]
    return (f"the shot{'s' if len(said) > 1 else ''} {', '.join(said[:-1]) + ' and ' if len(said) > 1 else ''}{said[-1]}, "
            f"which {'have' if len(said) > 1 else 'has'} no beat of {'their' if len(said) > 1 else 'its'} own")


def render_of(pdir):
    """((width, height), frames a second, the length in seconds) of a piece: its piece.md's "render" block."""
    h, _ = P.read_header(Path(pdir) / "piece.md")
    r = (h or {}).get("render") or {}
    c = r.get("canvas") if isinstance(r.get("canvas"), list) and len(r.get("canvas")) == 2 else [1080, 1920]
    return (c[0], c[1]), r.get("fps") or 24, r.get("duration_s")


def layout(canvas):
    """(the width of a frame in px, the frames in a row) of a sheet of the whole video: a wide picture is small at
    270 px, so it gets 320 px, six to a row."""
    return (320, 6) if canvas[0] > canvas[1] else (270, 5)


def sides(sb_path, fps, t):
    """(the last frame before a border, the first frame after it), in seconds. A transition row of the timing sheet
    that lies on the border (a wipe) covers the picture while it runs, so the two frames are taken outside it."""
    half = 0.5 / fps                                          # half a frame back: the frame before
    over = [(float(r["start"]), float(r["end"])) for r in H.table(sb_path, "Timing sheet", strict=True)
            if r["track"] == "transition" and float(r["start"]) - 1e-6 <= t <= float(r["end"]) + 1e-6]
    return round(min([t] + [x[0] for x in over]) - half, 4), round(max([t] + [x[1] for x in over]), 4)


def join_times(sb_path, fps, D):
    """The times of the joins sheet of a video made in segments, four to a row: for every border between two segments
    the last frame before it and the first frame after it; then the end of the story and the end screen (the story's
    last frame, the end screen's first, its middle, the video's last). [] when the storyboard has no segment lines."""
    segs = P.segments_of(sb_path)
    if not segs:
        return []
    out = []
    for g in segs[1:]:
        out += list(sides(sb_path, fps, g["a"] / 100))
    reads = [r for r in H.table(sb_path, "Timing sheet", strict=True) if r["track"] == "read"]
    E = max((float(r["end"]) for r in reads), default=None)
    if E is not None and D and E < D - 1 / fps:               # an end screen follows the story
        out += [*sides(sb_path, fps, E), round((E + D) / 2, 2), round(D - 0.5 / fps, 4)]
    return out


def sheet(pdir, times, cols, w, name):
    """Render one contact sheet of a piece into its checks folder. Returns None, or what went wrong."""
    code, lines = renderlib.run_render([f"--piece={Path(pdir).name}", "--sheet=" + ",".join(f"{t:g}" for t in times),
                                        f"--cols={cols}", f"--w={w}", f"--out={name}"])
    if code != 0 or not (Path(pdir) / "checks" / name).is_file():
        return renderlib.why(lines)[0]
    return None


def sheets(pdir, views):
    """Several sheets of a piece at the same time ([(name, times, cols, w)]; none needs another), at most AT_ONCE browsers: what went
    wrong with each, or None, in their order."""
    with ThreadPoolExecutor(AT_ONCE) as crew:
        return list(crew.map(lambda v: sheet(pdir, v[1], v[2], v[3], v[0]), views))


def measured(pdir, root, *options, name="probe.json"):
    """Run probe.py on a piece: its report, or None when the claims could not be measured (probe.py has said why). The
    report of an older run is taken away first: it is of another scene, and must not stand in for this one."""
    f = Path(pdir) / "checks" / name
    f.unlink(missing_ok=True)
    probe.main([str(pdir), *options], root=root)
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def parts_ok(pdir, sb, root, only=None):
    """A video made in segments: its files fit its segment lines, and every part reads (see the top of this file).
    Prints what is wrong; True when nothing is."""
    bad = P.parts_problems(pdir, sb)
    errors, warnings = ([], []) if bad else P.check_parts(pdir, sb, only=only)
    for msg in bad:
        print(f"ERROR blocking - {msg}")
    for f, msg in errors:
        print(f"ERROR blocking {f} {msg}")
    for f, msg in warnings:
        print(f"WARN blocking {f} {msg}")
    return not bad and not errors


def of_older_layout(pdir, root, sheet_only, shots=None):
    """Say it when the film's layout changed after this piece's parts were made from it. True: stop, for the parts are as the program wrote
    them, and a pack of them would show the director the older layout (sheet_only: a segment's sheet or the final one, which is made all the same)."""
    words, kept = LY.behind(pdir, root, shots)
    stop = bool(words) and kept and not sheet_only
    if words:
        print(f"{'ERROR' if stop else 'WARN'} blocking - {words}" + (", then this pack" if stop else ""))
    return stop


def stays(pdir, why, root=P.ROOT):
    """--same: say in the report of the finished scene why the film stays although its scene's own files changed after the render."""
    f, final = Path(pdir) / "checks" / "final.json", renderrec.read(pdir, "final.json") or {}
    last, scene = renderrec.last_render(pdir), P.scene_sha1(pdir)
    problem = ("is said of a film that was rendered, and nothing says which scene drew this one" if not last.get("scene_sha1") else
               "is not needed: the film was drawn from the scene as it is" if last["scene_sha1"] == scene else
               "goes with the look at the finished scene as it is now: run it with --final" if final.get("scene_sha1") != scene else
               "cannot be said: no picture of that render can be compared" if final.get("unlike_render") is None else
               "cannot be said: these beats are drawn otherwise now: " + renderrec.names([b for b in final["beats"] if b["read"] in final["unlike_render"]], final["unlike_render"]) if final["unlike_render"] else
               WV.reason_problem(why, pdir))
    if problem:
        print(f"ERROR blocking - --same {problem}")
        return 1
    write(f, {**final, "same": {"why": why, "scene_sha1": scene, "rendered": last["scene_sha1"]}})
    print(f"NOTED blocking {P.rel(f, root)}: the film stays as it was rendered: {why}")
    return 0


def write(pack, out):
    Path(pack).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--again", action="store_true", help="block a passed scene again: its pass is lost")
    ap.add_argument("--same", metavar="WHY", help="the scene's own files changed after the render and no beat shows it: why the film stays as it is")
    ap.add_argument("--segment", help="a video made in segments: the working sheet of this segment alone (no pack, no pass)")
    ap.add_argument("--w", type=int)
    ap.add_argument("--cols", type=int)
    a = ap.parse_args(argv)
    pdir = Path(a.piece) if Path(a.piece).is_dir() else P.id_path(a.piece, root)
    canvas, fps, length = render_of(pdir) if pdir is not None and (Path(pdir) / "piece.md").is_file() else ((1080, 1920), 24, None)
    w, cols = (480, 4) if a.segment else layout(canvas)
    a.w, a.cols = a.w or w, a.cols or cols
    sb, problem = storyboard_of(pdir, root)
    if problem:
        print(f"ERROR blocking - {problem}")
        return 1
    why = OUT.closed(pdir, P.read_header(Path(pdir) / "piece.md")[0] or {}, root)
    if why:
        print(f"ERROR blocking - {why}")
        return 1
    if a.same is not None and not a.final:        # a word for the report that is there: nothing is drawn
        return stays(pdir, a.same, root)
    beats = beat_times(sb)
    checks = Path(pdir) / "checks"
    checks.mkdir(exist_ok=True)
    for line in moments.refresh(pdir, sb):        # the storyboard's table of moments, for the scene and the sound
        print(line)
    if a.segment:                                 # one segment's working sheet: its beats, its claims; no pack
        span = segment_of(sb, a.segment)
        if a.final or a.again or span is None:
            print("ERROR blocking - " + ("--segment is a working sheet: it goes with neither --final nor --again" if span else
                                         f"the storyboard has no segment {a.segment} (its Shots section: **Segment <n>: …**)"))
            return 1
        if P.SEGMENT_FILE.format(n=a.segment) in P.unmade_parts(pdir) and not a.no_render:
            print(f"ERROR blocking - {P.SEGMENT_FILE.format(n=a.segment)} is still the empty start the program wrote: write the segment first")
            return 1
        if not parts_ok(pdir, sb, root, only=a.segment):
            return 1
        of_older_layout(pdir, root, True, [r["id"] for r in H.table(sb, "Timing sheet", strict=True) if r["track"] == "shot" and span[0] <= float(r["start"]) < span[1]])
        mine = [(rid, t) for rid, t in beats if span[0] <= t < span[1]]
        bare = [(shot, t) for shot, t in bare_shots(sb) if span[0] <= t < span[1]]
        name, errors, claims, looks = f"work-seg{a.segment}.jpg", 0, None, None
        # the segment's own two joins come first and last on its sheet: its first frame (what the hand-over line of the
        # segment before says) and its last (what its own hand-over line says)
        first = 0.0 if span[0] <= 0 else sides(sb, fps, span[0])[1]
        last = round(length - 0.5 / fps, 4) if length and span[1] >= length else sides(sb, fps, span[1])[0]
        if not a.no_render:
            problem = sheet(pdir, [first] + sorted(t for _, t in mine + bare) + [last], a.cols, a.w, name)
            if problem:
                print("ERROR blocking - the sheet did not render: " + problem)
                return 1
            print(f"MADE blocking {P.rel(checks / name, root)} (segment {a.segment}: its first frame, {len(mine)} beats"
                  + (f" {mine[0][0]} to {mine[-1][0]}" if mine else "") + (f", {no_beat(bare)}" if bare else "") + ", its last frame)")
            # after the director's pass the claims are judged as the final run judges them; before it
            # there is no pass, and the storyboard's numbers hold
            got = measured(pdir, root, "--segment", str(a.segment), name=f"probe-seg{a.segment}.json") or {"errors": 1}
            errors, claims, looks = got["errors"], got.get("claims"), got.get("looks")
        print(json.dumps({"errors": errors, "segment": str(a.segment), "beats": len(mine), "claims": claims, **({"looks": len(looks)} if looks else {})}))
        return 1 if errors else 0
    unmade = P.unmade_parts(pdir)                 # a video made in segments: the pack is of the whole video
    if unmade:
        print(f"ERROR blocking - {', '.join(unmade)} {'is' if len(unmade) == 1 else 'are'} still the empty start the program wrote: "
              f"the pack is of the whole video, when every segment is made (one segment's working sheet: --segment <n>)")
        return 1
    if not parts_ok(pdir, sb, root):
        return 1
    if not a.final and not a.again and (checks / "blocking.json").is_file() \
            and R.state(checks / "blocking.json", P.BLOCK_APPROVE, root) == "pass":
        print("ERROR blocking - the director passed this blocking pack, and this run would write over it: for the finished "
              "scene run blocking.py --final (the pack and its pass stay). To block the scene again and lose the pass: --again")
        return 1
    if of_older_layout(pdir, root, a.final):
        return 1
    out = {"piece": Path(pdir).name, "storyboard": sb.name[:-3], "storyboard_sha1": P.sha1_of(sb), "staging_sha1": P.staging_sha1(sb), "lines": P.staging_lines(sb),
           "scene_sha1": scene_hash(pdir),
           "beats": [{"read": rid, "t": t} for rid, t in beats], "cols": a.cols, "w": a.w, "sheet": None, "probe": None}
    errors, looks = 0, []
    name, pack = ("final.jpg", checks / "final.json") if a.final else ("blocking.jpg", checks / "blocking.json")
    segs = P.segments_of(sb) if P.scene_parts(pdir) else []          # a video made in segments: more views of the same scene
    bare = bare_shots(sb)
    views = [(f"{name[:-4]}-seg{g['n']}.jpg", sorted(t for _, t in beats + bare if g["a"] / 100 <= t < g["b"] / 100), 4, 480) for g in segs]
    if bare and not segs:
        views.append((f"{name[:-4]}-shots.jpg", [t for _, t in bare], 4, 480))
    joins = join_times(sb, fps, length) if segs else []
    if joins:
        views.append((f"{name[:-4]}-joins.jpg", joins, 4, 480))
    views = [v for v in views if v[1]]
    if views:
        out["views"] = [f"checks/{v[0]}" for v in views]
    if segs:
        out["joins"] = joins
    kept = still_true(pdir, out, root) if a.final and not a.no_render else None
    if kept:
        out, looks = kept, kept["probe"].get("looks") or []
        print(f"KEPT blocking {P.rel(checks / name, root)} and its claims: of this scene, this kit, this storyboard and this pass; the film's own pictures are compared with it")
        if looks:
            print(f"LOOK blocking {', '.join(looks)}: held by a look ({P.rel(checks / 'final-looks.jpg', root)})")
    elif not a.no_render:
        frames = [] if a.final else beside_frames(sb, fps, length)        # for the comparison of a mended pack with the one the director saw
        problem, *others = sheets(pdir, [(name, [t for _, t in beats], a.cols, a.w), *views,
                                         *([] if a.final else [(BD.beside(checks / name).name, [f["t"] for f in frames], a.cols, a.w)])])
        if problem:
            print("ERROR blocking - the sheet did not render: " + problem)
            return 1
        out["sheet"] = f"checks/{name}"
        print(f"MADE blocking {P.rel(checks / name, root)} ({len(beats)} beats)")
        for (vname, times, cols, w), problem in zip(views, others):
            if problem:
                print(f"ERROR blocking - the sheet {vname} did not render: " + problem)
                return 1
            here = [] if vname.endswith("-joins.jpg") else [(shot, t) for shot, t in bare if t in times]
            print(f"MADE blocking {P.rel(checks / vname, root)} ({len(times)} frames"
                  + ("; the joins: before and on each border, then the end screen)" if vname.endswith("-joins.jpg") else f"; {no_beat(here)})" if here else ")"))
        if not a.final:
            if others[-1]:
                print("ERROR blocking - the sheet of the frames beside the middles did not render: " + others[-1])
                return 1
            out["beside"] = {"sheet": f"checks/{BD.beside(checks / name).name}", "frames": frames}
            print(f"MADE blocking {P.rel(BD.beside(checks / name), root)} ({len(frames)} frames: every beat near its start and near "
                  f"its end, and the claims' other seconds)")
            write(pack, out)                      # the sheets are of this scene: probe.py compares them with the last look's
        # a blocking pass is judged by the storyboard's numbers; only the finished scene (--final) is held to the
        # numbers the director's pass set (a scene blocked again must not pass on an older pass's numbers)
        got = measured(pdir, root, *([] if a.final else ["--paper"]))
        errors = got["errors"] if got else 1
        looks = (got or {}).get("looks") or []
        if got:
            out["probe"] = {"errors": got["errors"], "claims": got["claims"], **({"looks": looks} if looks else {})}
        if a.final and looks:                     # what no number holds is looked at: those frames, large
            times = sorted({float(k.split("@")[1]) for k in looks})
            cols = min(2, len(times))
            problem = sheet(pdir, times, cols, canvas[0] // cols, "final-looks.jpg")
            if problem:
                print("ERROR blocking - the sheet final-looks.jpg did not render: " + problem)
                return 1
            out.setdefault("views", []).append("checks/final-looks.jpg")
            print(f"MADE blocking {P.rel(checks / 'final-looks.jpg', root)} ({', '.join(looks)}: held by a look)")
    if a.final:
        out["rig_sha1"], out["judged_by"] = renderrec.now(pdir, root)["rig_sha1"], judged_by(pdir)
        try:
            out["unlike_render"] = renderrec.compare(pdir, out["beats"], root) if out["sheet"] else None
        except RuntimeError as e:
            out["unlike_render"] = None
            print(f"WARN blocking - the finished frames could not be compared with what the kit draws now: {str(e).strip().splitlines()[-1].strip()}")
        if out["unlike_render"]:                  # the scene or the kit changed since the frames of the video were made
            print("WARN blocking - drawn otherwise now than in the finished frames: "
                  f"{renderrec.names([b for b in out['beats'] if b['read'] in out['unlike_render']], out['unlike_render'])}: render the video again")
        said = (renderrec.read(pdir, "final.json") or {}).get("same")
        out.update({"same": said} if said else {})                                   # (renderrec.word: it counts while the scene and the render are those it was said of)
    write(pack, out)                              # the finished scene has its own small report; the approved blocking.json stays
    print(f"MADE blocking {P.rel(pack, root)}")
    if not a.final:
        import accept as AC                       # (here: accept.py reads this module)
        left = AC.not_ready(sb, root)
        bare = [lot for lot, why in left if not (sb.parents[1] / "build" / f"report-{lot}.md").is_file()]
        if bare:                                  # the drawer hands it in, or whoever took the work over from one that was stopped
            print(f"WARN blocking - with this look the director passes what is new in the film too, and these lots have no build report yet: {', '.join(bare)}. Each needs "
                  f"its report, and what draws needs its checks (video-production.md §5a): before the look, not after it")
        for lot, why in left:
            if lot not in bare:
                print(f"WARN blocking - with this look the director passes what is new in the film too, and lot {lot} could not be passed as it stands: {why}")
    rough = checks / "blocking.json"
    if a.final and rough.is_file() and (R.state(rough, P.BLOCK_APPROVE, root) != "pass" or not P.made_from(renderrec.read(pdir, "blocking.json"), sb)):
        print(f"WARN blocking - no pass of the look at the blocked film holds for the storyboard as it is (it was sent back, blocked again, or the storyboard changed): the "
              f"film is accepted only with one, and a verdict is written on the plain pack. Before the pictures are drawn: blocking.py {Path(pdir).name}, the look "
              f"(accept.py blocking), then this again")
    if a.final and a.same is not None:
        errors += stays(pdir, a.same, root)
    elif a.final and out["unlike_render"] == {} and renderrec.mended(pdir, out):
        print("WARN blocking - " + ": ".join(renderrec.mended(pdir, out)))
    print(json.dumps({"errors": errors, "beats": len(beats), "claims": (out["probe"] or {}).get("claims"), **({"looks": len(looks)} if looks else {})}))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
