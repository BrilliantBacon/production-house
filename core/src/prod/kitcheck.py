#!/usr/bin/env python3
"""kitcheck.py: the handles of a build lot: every drawn part can be measured, placed and sized by the scene that uses
it (function VP7 check_build; plan/production/video-production.md, rule 8).

usage: python3 src/prod/kitcheck.py <season_id> <lot> [--from <file of saved probe lines>] [--tol 12]
       python3 src/prod/kitcheck.py <season_id> <lot> --desk        (the kit with the lot's desk laid over it: desk.py)

Why: a thing that is built as a finished set piece, with a fixed place, size or timing, is drawn again by the maker of
every scene that needs it otherwise. The art department builds parts with handles; where a part stands in a shot is the
maker's blocking.

Who runs it: the builder, until it prints 0 errors, before it reports; the producer, before the director's look
(VP8). `accept.py build` asks for its report.

It reads the lot's build order (content/<season_id>/build/order-<lot>.md: the IDs of its "elements" and "helpers")
and the builder's handles file, content/<season_id>/build/<lot>/handles.md, whose "Handles" table is:

    | ID | Part | Loop | Rest | Moved | Scaled | Shift | Scale | Fixed because |
    |---|---|---|---|---|---|---|---|---|
    | windmill | windmill | modelThings | 0 | 1 | 2 | 120, 90 | 1.4 | - |
    | windmill | windmill.sails | modelThings | 0 | 1 | 2 | 120, 90 | 1.4 | - |
    | cartwheel | - | - | - | - | - | - | - | a movement: it is wherever he is |

- ID: an ID of the order ("elements" or "helpers"). Every ordered ID has at least one row.
- Part: the name the probe measures (the element ID, or one of its parts). A thing with parts that move on their
  own, or that a beat of the script names, has one row per part.
- Loop, Rest, Moved, Scaled: the builder's model loop, and three of its times. At Rest the part is drawn by its
  plain call. At Moved the same call puts it at another place (same size). At Scaled the same call draws it at
  another size (same place). The part is whole on the frame at all three.
- Shift: "dx, dy", how far the Moved call moves it, in px. Scale: how many times bigger the Scaled call draws it.
- Fixed because: "-" for a part with handles. For an ID with no handle (a sound, a move of the hero, a camera, the
  set itself), the reason, in a few words; the other cells are then "-". The director reads the reasons.

It measures the frames (render.mjs --brand=<brand> --loop=<loop> --probe=…: the part's real shape on the GPU frame)
and checks each row:
  K0  every ordered ID has a row, and so has every part the order asks a name for; a part is the element itself
      or "<element>.<part>"; one part proves one ID;  K3  moved: its middle moved by Shift, and its size stayed;
  K1  the part is on the frame (it is named);      K4  scaled: its width and height are Scale times the rest's;
  K2  it is whole on the frame at the three times; K5  a fixed row says why.
A part is measured in whole pixels, so K4 allows a pixel on each measured side besides its 8 %. A side so short that a
part that does not grow at all would pass (15 px at a scale of 1.25, 6 px at 1.5) proves nothing by itself: the part's
other side then proves the size, and a part with both sides that short is "too small to be judged": no error, but not
proved either. Prove it by the same call, closer (its count stands in the summary as "too_small").
**A camera** has no handle, but it is a promise to every maker who calls it: the hero at its point stands inside the
format's safe box. A lot that makes named cameras (the scene kit) lists them in the same page, in the table "Cameras":

    | ID | Camera | Loop | At | Holds |
    |---|---|---|---|---|
    | cameras | wide at the lighthouse, him on its steps and at its railing | modelKit | 8, 21 | hero |
    | cameras | close, the trumpet at his mouth | modelKit | 47 | hero.head |

- ID: the order's ID that makes the camera. Camera: its name and place, as a maker calls it.
- Loop, At: the seconds of the model loop that show the hero through it, at its own point, in each pose a shot uses there
  (and at the end of a push or a pull): the panels that the director looks at anyway.
- Holds: the actor that must lie inside the safe box: the whole hero in a whole framing, his head in a closer one.
  K6  at least 98 % of its shape is inside the safe box of the season's format, on the season's canvas (the tip of a hat
      or of what trails him may stand out: the line says so); and an ID whose "Fixed because" speaks of a camera has a row here.

**A move** has three handles of its own, whatever the move is: the weight while the feet that carry him stay, what trails him
(his hair, a scarf, whatever hangs from him) in its own time, the eyes in their own time. They are what an animator acts with: a word for
the weight that pushes the standing feet away is no handle. A lot that builds moves of a character lists them in the same page,
in the table "Moves":

    | ID | Move | Weight | Trail | Eyes | Loop | At | Stay |
    |---|---|---|---|---|---|---|---|
    | hero-side | the walk (`heroSide`) | `weight` | `pigtailLag` | `eyesTo` | modelMoves | 3.5, 4.5 | hero.foot-l, hero.foot-r |
    | hero-side | the jump (`heroJump`) | he has left the ground | `pigtailLag` | `eyesTo` | - | - | - |

- ID: the order's ID that makes the move. Move: its name in the order's table "The moves", and its call.
- Weight, Trail, Eyes: the option that moves it and nothing else, in `backticks`; or, in three words or more, why this move
  cannot have it ("nothing trails him"). The director reads the reasons. (A page that calls one of the columns otherwise is read
  all the same when that column stands in its place, as here.)
- Loop, At: two seconds of the model loop, one moment of the move: the weight up, and the weight down (his whole outline is
  measured: take a moment at which nothing that holds still, like an arm he holds up, is his highest point). Stay: the parts that
  carry or hold him, by the names the probe knows; or, in words, why they cannot be measured.
  K7  every move of the order has its row, and so has an ID whose "Fixed because" says that it is a move (not asked of a lot
      that passed before); each cell has its option or its reason; and where "Stay" names parts, his outline moves between
      the two seconds and each of those parts stays where it is.

**A lot of sounds draws nothing,** and nothing is asked of it here: its order asks for sounds, lists no element of the
script, and names no file of the drawing kit among those its builder may write. Its proof is hitcheck.py's. (A drawing
report of such a lot would be old each time another lot changes the kit.) A handles page it has all the same is checked as ever.
**A lot that only lays out a film** (its order's "layout"; storyboard-long.md §7) makes nothing of the kit either: its proof is layout.py's.

It writes content/<season_id>/build/handles-<lot>.json (the kit's hash, the hashes of the order and of the handles
file, the errors), and in it, under "parts", what a storyboard's claim can ask of each part: its size at rest, the size
of its whole thing on the same frame, and the largest share of it that shows on any panel of the model sheet (a wheel
behind its mudguard never shows whole). sbcheck.py refuses a claim that asks for more; `assets.py parts` lists them.
What it cannot tell: whether the place and the size are options of the thing's own call, or the model loop only moves
and scales the canvas round a fixed drawing; and whether a "Fixed because" reason is a good one. The director reads
the reasons (VP8), and the pilot's blocking shows a set piece at once (the shakedown).
--from reads saved lines instead of rendering (tests; a machine without a GPU): "LOOP <name>" lines, each
followed by that loop's "PROBE {json}" lines.

Output: 'OK|ERROR handle <code> <ID> <part>: …' lines, then JSON: {"errors": n, "rows": n, "fixed": n} (and "too_small": n
when there are such parts, "cameras": n when the page lists cameras, "moves": n when it lists moves).
Exit 1 when a check fails.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from concurrent.futures import ThreadPoolExecutor        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import hitcheck as HI                    # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import renderlib                         # noqa: E402

COLS = ("ID", "Part", "Loop", "Rest", "Moved", "Scaled", "Shift", "Scale", "Fixed because")
CAMERA_COLS = ("ID", "Camera", "Loop", "At", "Holds")
MOVE_COLS = ("ID", "Move", "Weight", "Trail", "Eyes", "Loop", "At", "Stay")
ACTS = {"Weight": "the weight while the feet stay", "Trail": "what trails him in its own time", "Eyes": "the eyes in their own time"}
A_MOVE = re.compile(r"(?i)\b(?:a|the|his|her|its) moves?\b")        # a "Fixed because" that says so
PART = re.compile(r"[a-z][a-z0-9-]*(?:\.[a-z0-9][a-z0-9-]*)*")     # a name the probe knows
STAYS = 0.006                                      # of his height: what a foot that stays may be off (his line wobbles by a pixel or two)
HELD = 0.98                                        # the share of a shape a named camera keeps inside the safe box
NONE = ("", "-", "—", "none", "None")


def number(cell):
    try:
        return float(cell)
    except (TypeError, ValueError):
        return None


def named_parts(order):
    """The part names a build order asks for: every `<element>.<part>` in the column "Parts with a name" of its table
    "The things" (build-order-template.md). [] when the order has no such table or column."""
    try:
        rows = H.table(order, "The things")
    except (ValueError, OSError):
        return []
    out = []
    for r in rows:
        for name in re.findall(r"[a-z][a-z0-9-]*(?:\.[a-z0-9][a-z0-9-]*)+", r.get("Parts with a name") or ""):
            if name not in out:
                out.append(name)
    return out


def draws_nothing(order, kit, root=P.ROOT):
    """True for a lot that makes no part of the drawing kit: one of sounds alone, or one that only lays out a film (its order's
    "layout"; lots.only_lays_out). Its order lists no element, view or framing, and names no file of the drawing kit among those
    its builder may write (no such list: it could be any). What another lot draws is nothing to it."""
    h = (P.read_header(order)[0] if order.is_file() else None) or {}
    if h.get("elements") or h.get("views") or h.get("framings") or not (HI.asked(order) or LO.only_lays_out(order.parent, order.name[len("order-"):-3])):
        return False
    rig = P.rel(K.path(kit, "rig", root), root) + "/"
    mine = [str(f).strip("` ").split()[0].strip("`").rstrip("*/") + "/" for f in h.get("files") or [] if str(f).strip("` ")]
    return bool(mine) and not any(f.startswith(rig) or rig.startswith(f) for f in mine)


def read_rows(page):
    """The "Handles" rows of a lot's handles file: ([row dicts], problem or None)."""
    try:
        rows = H.table(page, "Handles", strict=True)
    except (ValueError, OSError):
        return [], ('no "Handles" table in the lot\'s handles file (build/<lot>/handles.md; build-report-template.md): one '
                    'row per drawn part, or a row that says why a thing has no handle')
    lost = [c for c in COLS if rows and c not in rows[0]]
    if lost:
        return [], f'the "Handles" table has no column {", ".join(lost)}'
    return rows, None


def ordered_moves(order):
    """The moves a build order asks for: ([their names in its table "The moves"], problem or None). A section of that name
    without the table is a problem: nothing would ask for the handles of its moves."""
    if not order.is_file() or not re.search(r"(?im)^#+\s*(?:\d+\.\s*)?the moves\b", order.read_text(encoding="utf-8")):
        return [], None
    try:
        rows = H.table(order, "The moves")
    except ValueError:
        rows = []
    if not rows or "Move" not in rows[0]:
        return [], ('its section "The moves" has no table with the column "Move" (build-order-template.md): one row for each move, or nothing asks '
                    'whether an animator gets its weight, what trails it and its eyes')
    return [r["Move"].strip() for r in rows if r["Move"].strip() not in NONE and not r["Move"].strip().startswith("<")], None


def listed(page, title, cols):
    """The rows of a table a lot's handles file may have ("Cameras", "Moves"): ([row dicts], problem or None). A page
    without that heading has none. A column that stands where the missing one belongs is that one under another name; elsewhere it is none."""
    if not re.search(rf"(?im)^#+\s*(?:\d+\.\s*)?{title}\s*$", page.read_text(encoding="utf-8")):
        return [], None
    try:
        rows = H.table(page, title, strict=True)
    except ValueError:
        return [], f'the "{title}" table cannot be read: its head row, the |---| line, and as many cells in every row'
    lost, strange = [c for c in cols if rows and c not in rows[0]], [c for c in (rows[0] if rows else ()) if c not in cols]
    if len(lost) == len(strange) == 1 and list(rows[0]).index(strange[0]) == cols.index(lost[0]):
        rows, lost = [{lost[0] if c == strange[0] else c: cell for c, cell in r.items()} for r in rows], []
    return ([], f'the "{title}" table has no column {", ".join(lost)}') if lost else (rows, None)


def frames_of(lines):
    """{loop name: {t: frame}} from saved lines: "LOOP <name>", then its "PROBE {json}" lines."""
    out, loop = {}, None
    for line in lines:
        line = line.strip()
        if line.startswith("LOOP "):
            loop = line[5:].strip()
            out.setdefault(loop, {})
        elif line.startswith("PROBE ") and loop is not None:
            f = json.loads(line[6:])
            out[loop][round(float(f["t"]), 2)] = f
    return out


ENGINE_CANVAS = [1080, 1920]                       # the frame the engine takes when it is told none (upright)


def format_of(season_id, root=P.ROOT):
    """The header of the season's format ({} when it cannot be read)."""
    h, _ = P.read_header(Path(root) / "content" / str(season_id) / "season.md")
    try:
        return P.load_component("format", (h or {}).get("format"), root)[0]
    except P.ComponentError:
        return {}


def safe_box(season_id, root=P.ROOT):
    """The safe box of the season's format, in px of its canvas: [left, top, right, bottom], or None."""
    fmt = format_of(season_id, root)
    c, s = fmt.get("canvas"), fmt.get("safe")
    return [s["left"], s["top"], c[0] - s["right"], c[1] - s["bottom"]] if c and s else None


def canvas_args(season_id, root=P.ROOT):
    """The flag that makes the probe measure a lot on its season's own canvas (the "canvas" of the season's format).
    Nothing for the upright canvas the engine takes by itself: the command of such a season is as it always was."""
    c = format_of(season_id, root).get("canvas")
    if isinstance(c, list) and len(c) == 2 and all(isinstance(v, int) for v in c) and list(c) != ENGINE_CANVAS:
        return [f"--canvas={c[0]}x{c[1]}"]
    return []


SESSIONS = 4                                       # sessions of the engine side by side
FEW = 5                                            # times: fewer than these are not worth a session of their own


def sessions(brand, jobs, extra=()):
    """The probe on the model loops, a few sessions side by side (a long list of times is shared out among them: every
    frame is measured by itself): jobs = {key: (loop, times, parts)} -> ({key: {t: frame}}, the first problem or None).
    extra: more flags for the engine (the season's canvas)."""
    tasks = []
    for key, (loop, times, parts) in jobs.items():
        times = sorted(times)
        n = max(1, min(SESSIONS, len(times) // FEW))
        tasks += [(key, loop, times[k::n], parts) for k in range(n)]

    def one(task):
        _, loop, times, parts = task
        return renderlib.run_render([f"--brand={brand}", f"--loop={loop}", "--probe=" + ",".join(f"{t:g}" for t in times),
                                     "--actors=" + ",".join(sorted(parts)), *extra], long=True)
    out = {}
    with ThreadPoolExecutor(SESSIONS) as pool:
        for (key, loop, _, _), (code, lines) in zip(tasks, pool.map(one, tasks)):
            if code != 0:
                return out, f"the probe render of the loop {loop} failed: " + renderlib.why(lines)[0]
            out.setdefault(key, {}).update({round(float(f["t"]), 2): f for f in (json.loads(l[6:]) for l in lines if l.startswith("PROBE "))})
    return out, None


def measure(brand, wanted, extra=()):
    """Run the probe on each model loop: wanted = {loop: (times, parts)} -> ({loop: {t: frame}}, problem or None)."""
    return sessions(brand, {loop: (loop, *wanted[loop]) for loop in sorted(wanted)}, extra)


def through(brand, views, extra=()):
    """The probe on the seconds of the named cameras: {(loop, what it holds): {t: frame}}, problem or None. One session of
    the engine for all that hold the same."""
    return sessions(brand, {(loop, who): (loop, {t for v in views if (v[2], v[4]) == (loop, who) for t in v[3]}, who)
                            for loop, who in dict.fromkeys((v[2], v[4]) for v in views)}, extra)


def beyond(box, safe):
    """Where a box stands out of the safe box, in words ("78 px below it"); "" when it does not."""
    over = zip((safe[0] - box[0], safe[1] - box[1], box[2] - safe[2], box[3] - safe[3]), ("left of it", "above it", "right of it", "below it"))
    return " and ".join(f"{px} px {where}" for px, where in over if px > 0)


def box_of(frames, loop, t, part):
    """The part's measured shape on one frame of a loop: its record, or None when it is not there."""
    f = (frames.get(loop) or {}).get(round(t, 2))
    got = ((f or {}).get("actors") or {}).get(part) or {}
    return got if got.get("area") else None


FREE = 0.85                                        # the most a claim asks by itself (claims.py: "whole")


def most_seen(brand, live, frames, extra=(), look=True):
    """{part: the largest share of it that a viewer sees}. At its three times a thing stands among its neighbours in one
    view, and another view may show it free: a part that shows less than FREE there is measured again on every panel of
    its model loop, up to the last one the table names (one panel a second); not with look=False (saved lines)."""
    best, again = {}, {}
    for _, part, loop, times, _, _ in live:
        shown = [b["seen"] for b in (box_of(frames, loop, t, part) for t in times) if b and "seen" in b]
        if not shown:
            continue
        best[part] = max(shown)
        if look and best[part] < FREE:
            last = max(t for _, _, lo, ts, _, _ in live if lo == loop for t in ts)
            again.setdefault(loop, ({n + 0.5 for n in range(int(last) + 1)}, set()))[1].add(part)
    more, _ = measure(brand, again, extra)
    for loop, (times, names) in again.items():
        for part in names:
            best[part] = max([best[part]] + [(box_of(more, loop, t, part) or {}).get("seen", 0) for t in times])
    return best


PIXEL = 1.0                                        # px a measured side may be off: a half at each of its two edges


def grew(rest, scaled, scale):
    """One side of a part, in whole px at rest and at `scale` times the size -> (right, judged). right: it is `scale`
    times as long, within 8 % and the pixel of each measure. judged: False when it is so short that a side that does not
    grow at all would be right too."""
    room = 0.08 * scale * rest + PIXEL * (1 + scale)
    return abs(scaled - scale * rest) <= room, abs(rest - scale * rest) > room


def off(was, now):
    """How far a part that carries him went between two seconds, in px: its middle from left to right, or that one of its
    lower and its upper edge that went less (a foot gets flatter under a weight, and it holds by one of the two)."""
    side = abs(was[0] + was[2] - now[0] - now[2]) / 2
    return max(side, min(abs(was[1] - now[1]), abs(was[3] - now[3])))


def main(argv=None, root=P.ROOT):
    import desk
    with desk.drawn_from():
        return checked(argv, root, desk)


def checked(argv, root, desk):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("season_id")
    ap.add_argument("lot")
    ap.add_argument("--from", dest="src", help="a file of saved LOOP and PROBE lines (no render)")
    ap.add_argument("--desk", action="store_true", help="draw with the lot's desk laid over the kit (desk.py)")
    ap.add_argument("--tol", type=float, default=12.0, help="px a middle may be off (the line's wobble; default 12)")
    a = ap.parse_args(argv)
    build = Path(root) / "content" / a.season_id / "build"
    order, page = build / f"order-{a.lot}.md", build / a.lot / "handles.md"
    out_file = build / f"handles-{a.lot}.json"
    try:
        kit = K.of_season(a.season_id, root)
        if a.desk:
            desk.sit(f"{a.season_id}/{a.lot}", root)
        elif not a.src:
            desk.still(kit, root)
        mark = K.rig_sha1(kit, root)
    except K.KitError as e:
        print(f"ERROR handle kit - {e}")
        print(json.dumps({"errors": 1, "rows": 0, "fixed": 0}))
        return 1
    brand = kit["brand"]
    errors, results, too_small, cameras, moves, parts = 0, [], 0, [], [], {}

    def say(ok, code, rid, part, msg):
        nonlocal errors
        errors += 0 if ok else 1
        results.append({"ok": ok, "check": code, "id": rid, "part": part, "said": msg})
        print(f"{'OK' if ok else 'ERROR'} handle {code} {rid} {part}: {msg}")

    def done():
        since = None if a.desk or a.src else K.gone_on(kit, mark, root)
        if since:
            print(since)
        fixed = sum(1 for r in results if r["check"] == "K5" and r["ok"])
        rows_n = len({(r["id"], r["part"]) for r in results if r["check"] not in ("K0", "K6", "K7")})
        summary = {"errors": errors, "rows": rows_n, "fixed": fixed, **({"too_small": too_small} if too_small else {}),
                   **({"cameras": len(cameras)} if cameras else {}), **({"moves": len(moves)} if moves else {})}
        if page.is_file():
            out_file.write_text(json.dumps({"check": "kitcheck", "id": a.season_id, "lot": a.lot, "kit": kit["id"],
                                            "rig_sha1": mark,
                                            "handles_hash": R.file_hash(page), "order_hash": R.order_hash(order),
                                            "measured": not a.src, **summary,
                                            "results": results, "parts": parts}, indent=1) + "\n", encoding="utf-8")
            for line in LO.other_marks(build, a.lot, mark, K.rig_sha1(kit, root, live=True)):
                print(line)
        print(json.dumps(summary))
        return 1 if errors else 0

    if not page.is_file() and draws_nothing(order, kit, root):
        films = LO.lays_out(build, a.lot)
        print("OK handle - - -: " + (f"this lot only lays out {' and '.join(films)} (python3 src/prod/layout.py {films[0]}), and names no file of the drawing kit" if films else
                                     "this lot draws nothing (its order asks for sounds, and names no file of the drawing kit)") + ": no handles are asked of it")
        print(json.dumps({"errors": 0, "rows": 0, "fixed": 0}))
        return 0
    oh, problem = P.read_header(order) if order.is_file() else (None, f"no {P.rel(order, root)}")
    if problem or not page.is_file():
        print(f"ERROR handle file - - {problem or 'no ' + P.rel(page, root)}")
        print(json.dumps({"errors": 1, "rows": 0, "fixed": 0}))
        return 1
    rows, problem = read_rows(page)
    if problem:
        say(False, "K0", "-", "-", problem)
        return done()
    elements = [str(i) for i in oh.get("elements") or []]
    ordered = elements + [str(i) for i in oh.get("helpers") or []]
    if not ordered:
        say(False, "K0", "-", "-", 'the order lists nothing to build (its "elements" and "helpers" are empty; of a lot that only lays out a film '
                                   '("layout") or makes sounds nothing is asked here, when its "files" name no file of the drawing kit)')
    have = {(r["ID"] or "").strip() for r in rows}
    owner, pairs = {}, set()
    for r in rows:
        rid, part = (r["ID"] or "").strip(), (r["Part"] or "").strip()
        if part in NONE:
            continue
        if (rid, part) in pairs:
            say(False, "K0", rid, part, "this part has two rows: one row per part")
        pairs.add((rid, part))
        if owner.setdefault(part, rid) != rid:
            say(False, "K0", rid, part, f"this part already stands for {owner[part]}: one part cannot prove two IDs")
        if rid in elements and part != rid and not part.startswith(rid + "."):
            say(False, "K0", rid, part, f'the part of an element is the element itself or one of its parts ("{rid}" or "{rid}.<part>")')
    for name in named_parts(order):                       # the parts the order asks a name for (its "Parts with a name")
        if name not in owner:
            say(False, "K0", name.split(".")[0], name, 'the order asks for this part by name ("Parts with a name") and it has no row')
    for rid in ordered:
        if rid not in have:
            say(False, "K0", rid, "-", 'the order lists it and it has no row in "Handles": give its parts, or say why it has no handle')
    for rid in sorted(have - set(ordered)):
        say(False, "K0", rid or "-", "-", "the order does not list this ID (its \"elements\" and \"helpers\")")
    live, wanted = [], {}
    for r in rows:
        rid, part, why = r["ID"].strip(), r["Part"].strip(), r["Fixed because"].strip()
        if why not in NONE:
            say(len(why.split()) >= 3, "K5", rid, part or "-", f"no handle: {why}" if len(why.split()) >= 3
                else f'"{why}" does not say why this thing has no place or size of its own')
            continue
        loop, times = r["Loop"].strip(), [number(r[c].strip()) for c in ("Rest", "Moved", "Scaled")]
        shift = [number(x.strip()) for x in r["Shift"].split(",")]
        scale = number(r["Scale"].strip())
        if part in NONE or loop in NONE or None in times or len(shift) != 2 or None in shift or not scale:
            say(False, "K1", rid, part or "-", 'a row with handles gives the part, the loop, three times, Shift as "dx, dy" and Scale '
                                               '(or says under "Fixed because" why it has none)')
            continue
        if len(set(times)) < 3 or (abs(shift[0]) + abs(shift[1]) < 50) or abs(scale - 1) < 0.2:
            say(False, "K1", rid, part, "the three times must differ, the shift must be at least 50 px and the scale at least "
                                        "1.2 (or at most 0.8): a handle that hardly moves proves nothing")
            continue
        live.append((rid, part, loop, times, shift, scale))
        w = wanted.setdefault(loop, (set(), set()))
        w[0].update(times)
        w[1].add(part)
    moves, problem = listed(page, "Moves", MOVE_COLS)
    if problem:
        say(False, "K7", "-", "-", problem)
    elif not P.lot_stands(build, a.lot, root):            # (a lot that passed before is not asked)
        named, unread = ordered_moves(order)
        owe = 'and the page\'s table "Moves" has no row of it: give ' + ", ".join(ACTS.values()) + ", or say why it cannot have one"
        if unread:
            say(False, "K7", "-", "-", f"the order: {unread}")
        for name in named:
            if not any(name.replace("`", "").lower() in m["Move"].replace("`", "").lower() for m in moves):
                say(False, "K7", "-", "-", f"{name}: the order asks for this move, {owe}")
        for rid in dict.fromkeys(r["ID"].strip() for r in rows if A_MOVE.search(r["Fixed because"])):
            if rid not in {m["ID"].strip() for m in moves}:
                say(False, "K7", rid, "-", f"it says that it is a move, {owe}")
    held = []                                             # the moves whose weight is measured
    for m in moves:
        rid, name, loop, stay = (m[c].strip() for c in ("ID", "Move", "Loop", "Stay"))
        times, on = [number(x) for x in m["At"].split(",")], [w.strip() for w in stay.split(",")]
        lost = [f"{c} ({ACTS[c]})" for c in ACTS if "`" not in m[c] and len(m[c].split()) < 3]
        words = "; ".join([f"{c} by {m[c].strip()}" for c in ACTS if "`" in m[c]] + [f"no handle: {c}: {m[c].strip()}" for c in ACTS if "`" not in m[c]])
        parts_named = all(PART.fullmatch(w) for w in on)
        if rid not in ordered:
            say(False, "K7", rid or "-", "-", f"{name}: the order does not list this ID")
        elif lost:
            say(False, "K7", rid, "-", f"{name}: nothing under {', '.join(lost)}: the option that moves it and nothing else, in `backticks`, or, in three "
                                       f"words or more, why this move cannot have it")
        elif "`" not in m["Weight"]:                       # nothing carries him, by the page: the director reads why
            say(True, "K7", rid, "-", f"{name}: {words}")
        elif parts_named and loop not in NONE and len(times) == 2 and None not in times and times[0] != times[1]:
            whole = on[0].split(".")[0]
            held.append((rid, name, m["Weight"].strip(), loop, times, whole, on, words))
            w = wanted.setdefault(loop, (set(), set()))
            w[0].update(times)
            w[1].update([whole, *on])
        elif not parts_named and len(stay.split()) >= 3:
            say(True, "K7", rid, "-", f"{name}: {words}; the weight is not measured: {stay}")
        else:
            say(False, "K7", rid, "-", f'{name}: a weight with a handle is shown at two seconds of a model loop ("Loop", "At": one moment of the move, the '
                                       f'weight up and the weight down), with the parts that carry him under "Stay" (or, in words, why they cannot be measured)')
    cameras, problem = listed(page, "Cameras", CAMERA_COLS)
    if problem:
        say(False, "K6", "-", "-", problem)
    for r in rows:                                        # an ID that says it is a camera, and no row that holds it
        rid, why = r["ID"].strip(), r["Fixed because"]
        if re.search(r"(?i)\bcameras?\b", why) and not problem and rid not in {c["ID"].strip() for c in cameras}:
            say(False, "K6", rid, "-", 'nothing holds this camera to the format\'s safe box: give it a row in the page\'s table "Cameras" '
                                       '(the seconds of your model loop that show the hero through it, at its own point)')
    views = []
    for c in cameras:
        rid, name, loop = (c[k].strip() for k in ("ID", "Camera", "Loop"))
        times, who = [number(x) for x in c["At"].split(",")], tuple(w.strip() for w in c["Holds"].split(",") if w.strip() not in NONE)
        if rid not in ordered:
            say(False, "K6", rid or "-", "-", f"{name}: the order does not list this ID")
        elif None in times or not who or loop in NONE:
            say(False, "K6", rid, "-", f'{name}: a row of "Cameras" gives the loop, the seconds of it that show the hero through this camera, and the actor it holds')
        else:
            views.append((rid, name, loop, times, who))
    if a.src:
        frames, problem = frames_of(Path(a.src).read_text(encoding="utf-8").split("\n")), None
    elif wanted:
        frames, problem = measure(brand, wanted, canvas_args(a.season_id, root))
    else:
        frames, problem = {}, None
    if problem:
        say(False, "K1", "-", "-", problem)
        return done()
    for rid, part, loop, times, shift, scale in live:
        boxes = [box_of(frames, loop, t, part) for t in times]
        if None in boxes:
            lost = [n for n, b in zip(("rest", "moved", "scaled"), boxes) if b is None]
            say(False, "K1", rid, part, f'it is not on the frame at {", ".join(lost)} of the loop {loop} (or its drawing is not '
                                        f'tagged as the actor "{part}"): the probe cannot measure it')
            continue
        say(True, "K1", rid, part, f"named and on the frame (loop {loop})")
        if any(b.get("edge") for b in boxes):
            say(False, "K2", rid, part, "it touches the frame's edge at one of the three times: show it whole, or the measure is cut")
            continue
        (x0, y0, x1, y1), (mx0, my0, mx1, my1), (sx0, sy0, sx1, sy1) = (b["bbox"] for b in boxes)
        w, h = x1 - x0, y1 - y0
        dx, dy = (mx0 + mx1) / 2 - (x0 + x1) / 2, (my0 + my1) / 2 - (y0 + y1) / 2
        tol = max(a.tol, 0.05 * (abs(shift[0]) + abs(shift[1])))
        same = max(a.tol, 0.06 * max(w, h))
        ok = abs(dx - shift[0]) <= tol and abs(dy - shift[1]) <= tol and abs((mx1 - mx0) - w) <= same and abs((my1 - my0) - h) <= same
        say(ok, "K3", rid, part, f"moved by ({dx:.0f}, {dy:.0f}) px for a shift of ({shift[0]:g}, {shift[1]:g}); its size "
                                 f"{w}x{h} then {mx1 - mx0}x{my1 - my0}" + ("" if ok else ": the place is not an option of the call"))
        kw, kh = (sx1 - sx0) / max(w, 1), (sy1 - sy0) / max(h, 1)
        (wide, wide_judged), (tall, tall_judged) = grew(w, sx1 - sx0, scale), grew(h, sy1 - sy0, scale)
        ok = wide and tall
        more = ""
        if not ok:
            more = ": the size is not an option of the call"
        elif not wide_judged and not tall_judged:
            too_small += 1
            more = (f", but it is too small to be judged at {w}x{h} px (one pixel more or less is too much of it): "
                    f"prove it closer, by the same call")
        elif not (wide_judged and tall_judged):
            more = f" ({w} px wide is too little to judge: its height proves it)" if tall_judged else f" ({h} px tall is too little to judge: its width proves it)"
        say(ok, "K4", rid, part, f"{kw:.2f} times as wide and {kh:.2f} times as tall for a scale of {scale:g}{more}")
    for rid, name, weight, loop, times, whole, on, words in held:
        two = {p: [box_of(frames, loop, t, p) for t in times] for p in [whole, *on]}
        lost = [f"{p} at {t:g}" for p, got in two.items() for t, b in zip(times, got) if not b or p != whole and b.get("edge")]
        if lost:
            say(False, "K7", rid, "-", f"{name}: {', '.join(dict.fromkeys(lost))} of the loop {loop} is not on the frame, or is cut by its edge: the probe cannot measure it")
            continue
        was, now = (b["bbox"] for b in two[whole])
        room = max(3.0, STAYS * (was[3] - was[1]))
        went, moved = {p: off(*(b["bbox"] for b in two[p])) for p in on}, max(abs(x - y) for x, y in zip(was, now))
        gone = [f"{p} by {px:.0f} px" for p, px in went.items() if px > room]
        if gone:
            say(False, "K7", rid, "-", f"{name}: the weight by {weight} takes what carries him with it: {', '.join(gone)} (at most {room:.0f}): it is no handle of the weight alone")
        else:
            say(moved >= 3 * room, "K7", rid, "-", f"{name}: {words}; between {times[0]:g} and {times[1]:g} his outline moves {moved} px"
                + (f", and what carries him stays ({max(went.values()):.0f} px at most)" if moved >= 3 * room
                   else f": too little to be a weight (at least {3 * room:.0f}): the two seconds show one picture, or the option does nothing"))
    safe, problem = safe_box(a.season_id, root), None
    if views and not safe:
        problem = "the season's format gives no safe box (content/<season_id>/season.md: \"format\")"
    elif views and not a.src:
        seen, problem = through(brand, views, [*canvas_args(a.season_id, root), "--safe=" + ",".join(str(v) for v in safe)])
    if problem:
        say(False, "K6", "-", "-", problem)
        return done()
    for rid, name, loop, times, who in views:
        for part in who:
            bad, least = [], (1.0, "")
            for t in times:
                b = box_of(frames if a.src else {loop: seen[loop, who]}, loop, t, part)
                if not b or not b.get("seen"):
                    bad.append(f'at {t:g} "{part}" is not on the frame' + (" (something covers it)" if b else f' of the loop {loop} (or its drawing has no such name)'))
                    continue
                share, box = min(1.0, b.get("seen_safe", b["seen"]) / b["seen"]), b.get("seen_bbox") or b["bbox"]
                if share < HELD:
                    bad.append(f"at {t:g} only {100 * share:.0f} % of it is inside the format's safe box: it stands {beyond(box, safe)} "
                               f"(its box x {box[0]}-{box[2]}, y {box[1]}-{box[3]}; the safe box x {safe[0]}-{safe[2]}, y {safe[1]}-{safe[3]})")
                elif share < least[0]:
                    least = share, f" (all but {100 * (1 - share):.1f} % of it, at {t:g}: {beyond(box, safe)})"
            say(not bad, "K6", rid, part, f"{name}: " + ("; ".join(bad) if bad else f"inside the safe box at {', '.join(f'{t:g}' for t in times)}{least[1]}"))
    if not errors:                                        # what a claim can ask of each part (assets.py parts, sbcheck.py)
        def size(b):
            return [b["bbox"][2] - b["bbox"][0], b["bbox"][3] - b["bbox"][1]]
        best = most_seen(brand, live, frames, canvas_args(a.season_id, root), look=not a.src)
        for rid, part, loop, times, _, _ in live:
            whole = box_of(frames, loop, times[0], rid)
            parts[part] = {"id": rid, "size": size(box_of(frames, loop, times[0], part))}
            if whole and part != rid:
                parts[part]["of"] = size(whole)
            if part in best:
                parts[part]["seen"] = round(best[part], 3)
    return done()


if __name__ == "__main__":
    sys.exit(main())
