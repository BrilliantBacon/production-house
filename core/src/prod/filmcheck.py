#!/usr/bin/env python3
"""filmcheck.py: look at EVERY picture of a film and lay out the places where something is sudden
(plan/production/review-recipe.md, step 2: the program half of function VP24a review_film. The scene kit's builder, the
animators and the maker run it on their own work first).

usage: python3 src/prod/filmcheck.py <content_id> [--from s] [--to s] [--rows n]      the finished file
       python3 src/prod/filmcheck.py <content_id> --frames <folder of f00000.jpg …>   a film that is drawn and not finished
       python3 src/prod/filmcheck.py --brand <id> --loop <name> --out <folder> [--canvas WxH] [--from s] [--to s]      a builder's loop
                                                                                 (before the hand-in: --desk <season_id>/<lot>)
       … --no-engine        the pictures only (the scene no longer draws, or it draws another film than the file)

Why: a film of three minutes has over 4,000 pictures, and a fault that lasts one of them is seen by everybody as a flicker and
found by nobody who looks at samples. Most of what it finds has one cause: something is switched on by a yes or no ("if it is
over .3") where an amount is needed.

What it does. Two searches, because each sees what the other does not:
    things    the scene is asked for its shapes, picture by picture (src/anim/src/shapes.js; nothing is painted): what is
              there from one picture to the next, or gone, or far away though it hardly moved before, in another colour or
              layer at once. It knows who that is, and which function and line of the kit made it. Places of the canon
              ("place") are left out: rain and clouds change all the time
    places    the film's own pictures, 640 px long: where one differs from the one before while nothing moves there before
              and after. This one sees what the scene does not know: light, shade, drops, a mirror picture, a fault of the
              file. What the first search explains is left out
Every place gets a number for how much of the frame changes, and one for how alone the change stands in time (3: three
times as much as in the pictures round it). The strongest of both go into the rows. A row is a question, not a fault: most
of what is sudden is meant so (an eye that shuts, a flag in the wind, a splash).
And it says where the hero does not move at all: his still stretches ("holds"), for step 6 of the review.
Third, the fast moves: every move in which something goes 30 px or more from one picture to the next. Nothing in it is
sudden, so the searches pass it, and nobody looks at it: at one picture a second it is never on a sheet.
Fourth, what is asked first, because it is seldom meant:
    GONE   a thing that lay still for half a second is gone from one picture to the next, and nothing came over it
    HAND   a thing changes its holder (it lay in the basket, it is in his hand) and is somewhere else at once: a hand-over has
           pictures of its own
    EDGE   a figure stands for half a second or more as a strip of a few px at a side of the picture
    BLOW   what touches what (events.json): in the first picture that shows a blow, what it sends off is already on its way, so nobody
           sees the two touch. It leaves from the second that is shown: shownAt(t) of the engine
    MISS   the same contacts: the one who does it and what goes off after it are apart in the picture that shows it: he hits the air,
           and it flies all the same. (Whether one can see the two, or one lies behind his head, the eye must say)
    SEAM   a film whose player starts it again at its end (the fit's "end_style": "loop"): its last picture against its first. No other
           search looks there, and every viewer who stays sees it. The last row of these, and always there
Fifth, the cuts: the last picture before each one beside the first one after it, wherever somebody or something is in both. Each
shot is right for itself, and nobody else compares the two: what he wears and holds, his look, a shadow on him, a thing beside him.
In words: the things that are in one of the two only, and other colours on him.
Written: <piece>/checks/filmcheck.json (a stretch, --from/--to, and the pictures alone, --no-engine: filmcheck-part.json and its own
folder: the review reads the whole search only); <piece>/checks/filmcheck/rows-<n>.jpg: per row five neighbouring pictures, cut
out round the place, the picture with the change in the middle (its second in yellow); and moves-<n>.jpg: per row five
pictures of a fast move, half a second at most (a longer move of a whole figure gets more rows; steps alone get one);
first-<n>.jpg: the rows that are asked first; cuts-<n>.jpg: ten cuts on a sheet, two pictures each. The
reviewer looks at every row and answers it in the review (review.py). It fails only when it cannot look (a picture is
missing, the scene is another).
Output: 'GONE|HAND|EDGE|BLOW|MISS|SEAM|CUT|THING|PLACE|FAST|HOLD|INFO|ERROR film …' lines, then JSON: {"errors": n, "pictures": n, "things": n, "places": n, …}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import base64                            # noqa: E402
import json                              # noqa: E402
import multiprocessing                   # noqa: E402
import os                                # noqa: E402
import subprocess                        # noqa: E402
import tempfile                          # noqa: E402
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor        # noqa: E402
from math import hypot                   # noqa: E402
from pathlib import Path                 # noqa: E402

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import renderlib as RL                   # noqa: E402
import renderrec as RR                   # noqa: E402

LONG = 640                               # the copy that is searched: its longer side in px
BOX = 7                                  # a place counts by the mean over 7 × 7 px of it: rain and thin lines stay low
LONGEST = 3                              # a fault of up to three pictures that goes away again
STILL = 4                                # nothing moves there in the four pictures before and after
LEAST = 8.0                              # of 255: below this it is noise of the drawing and of the file
SHOWN = 14.0                             # of 255: a place gets a row from here on. The living lines of a still picture stay under it; the
                                         # faults that a viewer sees give 47 and more
SEEN = 24                                # of 255: a point that changes less than this is not counted as changed
SMALL = 60                               # px of the frame at full strength: what changes less is not seen (8 × 8 px)
PANS = 12                                # px of the frame: where the camera goes farther than this from one picture to the next, all of it changes
CELL = 24                                # px of the frame: how fine the scene says where something moves (shapes.js)
ROWS = 40                                # rows per minute of film (half things, half places), at least 24, at most 160
AT_ONCE = 3                              # rows of one kind in one quarter of a second: a shade over the whole frame is one event
HOLD_S, HOLD_PX = 1.0, .4                # the hero stands still like a picture when nothing of him goes this far for so long
MOVE_ROW, MOVE_GAP = 12, 4               # a row shows at most so many pictures of a fast move; one move goes on over a pause this short
MOVE_LEAST = 3                           # pictures: what goes fast for less is sudden, and the searches see it
MOVE_SMALL = 60                          # px of the frame: a drop on its way is no move to look at
EDGE_S, EDGE_GAP = .5, 1.0               # a strip of somebody at a side of the picture is told when it stands there this long; it goes on over a gap this long
NEAR = .06                               # of the frame's width: what a blow sends off lies no farther from its place
APART = .008                             # of the frame's width (15 px of 1920): two that are farther from each other do not touch
IN_BOTH = .002                           # of the frame: somebody this large in both pictures of a cut makes it one to look at
ALIKE = 24                               # of 255, the channel that is farthest apart: the same colour in a slightly other light
A_THING = 100                            # px of the frame at full strength: a smaller thing on one side of a cut is not named
WRITTEN = .0005                          # s: events.json keeps three decimals, so a contact may stand this far after the picture it falls on (render.mjs --touch)


class CannotLook(Exception):
    pass


# ---------------------------------------------------------------- the pictures

def probe_video(video):
    got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=width,height,avg_frame_rate,nb_read_packets", "-of", "json", str(video)], capture_output=True, text=True)
    try:
        s = json.loads(got.stdout)["streams"][0]
        a, b = s["avg_frame_rate"].split("/")
        return int(s["width"]), int(s["height"]), float(a) / float(b), int(s["nb_read_packets"])
    except (KeyError, IndexError, ValueError, ZeroDivisionError) as e:
        raise CannotLook(f"{Path(video).name} cannot be read: {got.stderr.strip()[:160]}") from e


def picture(source, fps, n, half=False):
    """ffmpeg's words for "from picture n of this film on": a file, or a folder of numbered pictures. half: a drawn picture may
    be read at half its size (three times as fast; the searched copy is smaller still)."""
    if Path(source).is_dir():
        kind = "png" if (Path(source) / f"f{n:05d}.png").is_file() else "jpg"
        return [*(["-lowres", "1"] if half and kind == "jpg" else []), "-start_number", str(n), "-i", str(Path(source) / f"f%05d.{kind}")]
    return ["-ss", f"{max(0, (n - .4) / fps):.6f}", "-i", str(source)]


def small_size(w, h):
    k = LONG / max(w, h)
    return round(w * k / 2) * 2, round(h * k / 2) * 2


def load(source, w, h, fps, first, n, full=0):
    """The pictures first … first + n - 1 of a file, or of a folder f00000.jpg …, small, as one array n × h × w × 3. ffmpeg
    reads them in parts side by side; a part that comes out short is an error, never a black picture. full: the film's own
    longer side."""
    import numpy as np

    def part(job):
        lo, count = job
        out = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", *picture(source, fps, lo, max(LONG, w * 2, h * 2) < full), "-threads", "2", "-frames:v", str(count), "-an", "-fps_mode", "passthrough", "-vf",
                              f"scale={w}:{h}:flags=area,format=rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        a = np.frombuffer(out.stdout, np.uint8)
        if a.size != count * w * h * 3:
            raise CannotLook(f"pictures {lo} to {lo + count - 1}: {a.size // (w * h * 3)} of {count} could be read: {out.stderr.decode()[:160]}")
        return a.reshape(count, h, w, 3)
    jobs = [(i, min(240, first + n - i)) for i in range(first, first + n, 240)]
    with ThreadPoolExecutor(8) as ex:
        return np.concatenate(list(ex.map(part, jobs)))


def find_cuts(film, first):
    """The pictures a new shot begins with, from the pictures alone: nearly all of the frame is another one, and the pictures
    round it are not like that."""
    import numpy as np
    small = film[:, ::4, ::4].astype(np.int16)
    much = np.concatenate([[0], np.abs(np.diff(small, axis=0)).max(3).mean((1, 2))])
    out = []
    for n in range(1, len(much)):
        rest = [much[i] for i in range(max(1, n - 6), min(len(much), n + 7)) if i != n]
        if much[n] > 4 * (np.median(rest) if rest else 0) + 8:
            out.append(first + n)
    return out


# ---------------------------------------------------------------- the search

FILM = None                              # the pictures, shared with the workers by the fork: each colour on its own (n × 3 × h × w)
FIRST = 0


def _sums(i, j):
    """How much the pictures i and j differ round each point: the sum of the largest colour's difference over BOX × BOX px
    (whole numbers: the mean times BOX²; at the border the last px is taken again)."""
    import numpy as np
    a, b = FILM[i - FIRST], FILM[j - FIRST]
    m = np.maximum(a, b) - np.minimum(a, b)                              # of 255, no sign needed
    m = np.maximum(np.maximum(m[0], m[1]), m[2])
    k = BOX // 2
    m = np.pad(m, k, mode="edge").astype(np.uint16)
    rows = m[:-2 * k].copy()
    for q in range(1, BOX):
        rows += m[q:m.shape[0] - 2 * k + q]
    out = rows[:, :-2 * k].copy()
    for q in range(1, BOX):
        out += rows[:, q:rows.shape[1] - 2 * k + q]
    return out


def _grow(m):
    """The largest value within 6 px each way: what moves NEAR the place counts as moving there."""
    import numpy as np
    for q in (1, 2, 3):
        o = m.copy()
        np.maximum(o[:-q], m[q:], out=o[:-q])
        np.maximum(o[q:], m[:-q], out=o[q:])
        m = o.copy()
        np.maximum(m[:, :-q], o[:, q:], out=m[:, :-q])
        np.maximum(m[:, q:], o[:, :-q], out=m[:, q:])
    return m


def _less(a, b):
    """a - b, and 0 where b is larger."""
    import numpy as np
    return np.maximum(a, b) - b


def _most(arrays):
    import numpy as np
    out = arrays[0]
    for a in arrays[1:]:
        out = np.maximum(out, a)
    return out


def _tops(m, each, out, *more):
    import numpy as np
    for _ in range(each):
        y, x = np.unravel_index(m.argmax(), m.shape)
        v = float(m[y, x]) / (BOX * BOX)
        if v < LEAST:
            return
        out.append((v, *more, int(x), int(y)))
        m[max(0, y - 20):y + 21, max(0, x - 20):x + 21] = 0


def _search(job):
    """The pictures ns of one shot (lo … hi): [(how much, picture, for how many pictures (0: it stays), x, y)]."""
    import numpy as np
    ns, lo, hi = job
    D, G, out = {}, {}, []

    def d(i, j):
        if (i, j) not in D:
            D[(i, j)] = _sums(i, j)
        return D[(i, j)]

    def g(i):                            # what moves from picture i to i + 1
        if i not in G:
            G[i] = _grow(d(i, i + 1))
        return G[i]
    for n in ns:
        before, after = range(max(lo, n - 1 - STILL), n - 1), range(n, min(hi, n + STILL))
        if len(before) >= 2 and len(after) >= 2:             # near a cut nobody can say what stood still
            _tops(_less(d(n - 1, n), _most([g(i) for i in (*before, *after)])), 3, out, n, 0)
        for m in range(1, LONGEST + 1):
            p, r = n - 1, n + m
            if r > hi:
                break
            rest = [g(i) for i in range(max(lo, p - 3), p)] + [g(i) for i in range(r, min(hi, r + 3))]
            hit = _less(_most([np.minimum(d(p, i), d(i, r)) for i in range(n, r)]), d(p, r))
            _tops(_less(hit, _most(rest)) if rest else hit, 3, out, n, m)
        for box in (D, G):
            for k in [k for k in box if (k[0] if isinstance(k, tuple) else k) < n - STILL - 2]:
                del box[k]
    return out


def search(film, first, cuts, workers=14):
    """Every place of the pictures film (the first one is picture `first`) that changes while all is still there:
    [{n, for, x, y, much}] in px of the small copy, the strongest first, one entry for one fault. cuts: the pictures a
    shot begins with."""
    import numpy as np
    global FILM, FIRST
    FILM, FIRST = np.ascontiguousarray(film.transpose(0, 3, 1, 2)), first
    last = first + len(film) - 1
    edges = sorted({first, last + 1, *[c for c in cuts if first < c <= last]})
    jobs = []
    for lo, end in zip(edges, edges[1:]):
        ns = list(range(lo + 1, end))
        jobs += [(ns[i:i + 24], lo, end - 1) for i in range(0, len(ns), 24)]
    # by a fork, so that they see FILM as it is here: since Python 3.14 a worker begins with nothing, unless this is asked for
    with ProcessPoolExecutor(workers, multiprocessing.get_context("fork")) as ex:
        hits = [h for got in ex.map(_search, jobs) for h in got]
    by = {}
    for h in hits:
        by.setdefault(h[1], []).append(h)

    def flies(v, n, m, x, y):            # a small thing on its way (a drop) is a hit in every picture, each time a step further on
        return m and any(M == m and 8 < abs(X - x) + abs(Y - y) < 67 and V > .25 * v for k in (n - 1, n + 1) for V, _, M, X, Y in by.get(k, []))
    out = []
    for v, n, m, x, y in sorted((h for h in hits if not flies(*h)), reverse=True):
        q = next((q for q in out if abs(n - q["n"]) <= 3 and abs(x - q["x"]) + abs(y - q["y"]) < 27), None)
        if q is None:
            out.append({"n": n, "for": m, "x": x, "y": y, "much": round(v, 1)})
        elif 0 < m < q["for"] and v > .85 * q["much"]:       # what is gone after one picture is gone after three as well: the shortest says when
            q.update(n=n, **{"for": m})
    return out, sum(len(j[0]) for j in jobs)


# ---------------------------------------------------------------- the scene's own word

def names_of(brand, hero, root=P.ROOT):
    """(the names in the drawings that are the hero himself: his own, and those of his abilities; the other characters' names)."""
    try:
        page, _ = P.load_component("brand", brand, root)
        kinds = [(r["Kind"].strip().lower(), r["ID"].strip().strip("`")) for r in H.table(Path(root) / page["elements"], "The elements")]
    except (P.ComponentError, OSError, KeyError, ValueError, TypeError):
        kinds = []
    return {hero, *(i for kind, i in kinds if kind == "ability")}, {i for kind, i in kinds if kind == "character"} - {hero}


def cast(brand, root=P.ROOT):
    """(the hero's name in the drawings, [the names that are places]) of a brand, from its canon: the row whose name is the
    brand's "main_character", and the rows of the kind "place". (None, []) when the brand has no canon yet."""
    try:
        page, _ = P.load_component("brand", brand, root)
        canon = H.table(Path(root) / page["elements"], "The elements")
    except (P.ComponentError, OSError, KeyError, ValueError, TypeError):
        return None, []
    rows = [{k.strip().lower(): str(v).strip().strip("`") for k, v in r.items()} for r in canon]
    name = str(page.get("main_character") or "").strip().lower()
    him = [r["id"] for r in rows if r.get("name", "").lower() == name] or [r["id"] for r in rows if r.get("kind") == "character"]
    return (him[0] if him else None), [r["id"] for r in rows if r.get("kind") == "place"]


def ask_scene(target, a, b, hero, places, workers, contacts=()):
    """The scene's shapes from a to b seconds (render.mjs --pops): {"cuts", "pops", "moves", "cams", "live", …}; of the contacts (seconds)
    who is where in the first picture that shows each ("touch")."""
    code, lines = RL.run_render([*target, f"--pops={a:.4f}:{b:.4f}", f"--workers={workers}", *([f"--hero={hero}"] if hero else []),
                                 *([f"--places={','.join(places)}"] if places else []), *([f"--touch={','.join(f'{t:.3f}' for t in contacts)}"] if contacts else [])])
    got = next((x[5:] for x in lines if x.startswith("POPS ")), None)
    if code or got is None:
        raise CannotLook("the scene does not give its shapes: " + RL.why(lines)[0])
    return json.loads(got)


def explained(live, n, x, y, w, h):
    """True when the outline of something that moves, comes or goes passes near the point (px of the frame) in picture n."""
    bits, wide, high = live.get(str(n)), -(-w // CELL), -(-h // CELL)
    if not bits:
        return False
    if isinstance(bits, str):
        bits = live[str(n)] = base64.b64decode(bits)
    for cy in range(max(0, int(y // CELL) - 1), min(high, int(y // CELL) + 2)):
        for cx in range(max(0, int(x // CELL) - 1), min(wide, int(x // CELL) + 2)):
            c = cy * wide + cx
            if bits[c >> 3] >> (c & 7) & 1:
                return True
    return False


def holds(moves, cuts, fps, end):
    """The stretches of at least HOLD_S in which the hero is on the frame and nothing of him moves: [(from s, to s)]."""
    out, since = [], None
    for n, px in [*moves, (end, 99)]:
        still = 0 <= px <= HOLD_PX and n not in cuts
        if still and since is None:
            since = n - 1
        elif not still and since is not None:
            if (n - 1 - since) / fps >= HOLD_S:
                out.append((round(since / fps, 2), round((n - 1) / fps, 2)))
            since = None
    return out


def edges_of(strips, cuts, fps):
    """The figures that stand as a strip at a side of the picture for EDGE_S or more: [{"n", "ns", "from", "to", "who", "side", "far" (px), "px", "wide"}].
    One row for a figure at a side as long as it comes and goes there inside one shot."""
    from bisect import bisect_right
    cuts, runs = sorted(cuts), {}
    for n, who, side, px, box in strips:
        some = runs.setdefault((who, side), [])
        same = next((q for q in some[::-1] if n - q["to"] <= EDGE_GAP * fps and bisect_right(cuts, n) == bisect_right(cuts, q["to"])), None)
        if same:
            same["seen"].add(n)
            same.update(to=max(n, same["to"]), far=max(same["far"], px), box=box)
        else:
            some.append({"from": n, "to": n, "who": who, "side": side, "far": px, "box": box, "seen": {n}})
    out = []
    for q in (q for some in runs.values() for q in some if len(q["seen"]) / fps >= EDGE_S):
        step = (q["to"] - q["from"]) // 4
        out.append({**{k: q[k] for k in ("from", "to", "who", "side", "far")}, "n": q["from"] + 2 * step, "ns": [q["from"] + k * step for k in range(5)],
                    "px": [round(v) for v in middle(q["box"])], "wide": 0})
    return sorted(out, key=lambda q: q["n"])


def acts(who, e, his):
    """Whether this one does what the contact says: the event's "who", the hero when it has none."""
    return e["who"] in who.split(".")[0] if e.get("who") else who.split(".")[0] in his


def near(e, box, w, px=0):
    """Whether something lies where the contact is (x: -1 the left side of the picture, 1 the right one); px: how far it has gone since."""
    return e.get("x") is None or box[0] - px - NEAR * w <= (e["x"] + 1) / 2 * w <= box[2] + px + NEAR * w


def blows(events, fast, cams, cuts, fps, w=1920, his=frozenset(), others=frozenset()):
    """The contacts at which something is on its way already in the first picture that shows them: [{"n", "who", "far" (px), "what", "px", "wide"}].
    events: events.json. A footfall and a contact that lasts are none of them; where the camera itself goes fast, nothing can be said. What
    goes on its way there: a thing, or a whole figure, near the contact; slow before it; and not the one who acts (the event's "who", the
    hero when it has none), who is on the way by himself."""
    by, pan, out = {}, {n: px for n, px in cams}, []
    for n, who, px, box, *before in fast:
        if px > 2.5 * sum(before) + 6:
            by.setdefault(n, {})[who] = (px, box)

    def struck(who, px, box, e):
        first = who.split(".")[0]
        return not acts(who, e, his) and (who == first or first not in his | others) and near(e, box, w, px)
    for e in events or []:
        n = first_picture(e["t"], fps, WRITTEN)
        if e.get("foot") or e.get("to") or n / fps - e["t"] < .05 / fps or pan.get(n, 0) > PANS or {n - 1, n, n + 1} & set(cuts):
            continue
        off = {who: q for who, q in by.get(n, {}).items() if not any(who in by.get(k, {}) for k in (n - 1, n - 2)) and struck(who, *q, e)}
        off = {who: q for who, q in off.items() if "." not in who} or off
        if off:
            who, (px, box) = max(off.items(), key=lambda x: x[1][0])
            out.append({"n": n, "who": who, "far": px, "what": e["name"], "at": e["t"], "px": [round(v) for v in middle(box)], "wide": round(1.3 * (box[2] - box[0]))})
    return out


def misses(events, fast, touch, cams, cuts, fps, w=1920, his=frozenset()):
    """The contacts at which the two are apart in the first picture that shows them: [{"n", "who", "with", "far" (px between), "what", "px", "wide"}].
    touch: [picture, who is where in it] (shapes.js, SH.who). The two: the one who acts, when anything of him moves fast, and what lay or stood there
    and goes off in the two pictures after it. The boxes of their shapes are measured, of the whole figure (he may stand on it with his feet while his
    head is fast): what is told is apart for sure; two that lie behind each other are not told."""
    by, pan, at, out = {}, {n: px for n, px in cams}, {n: who for n, who in touch or []}, []
    for n, who, px, box, *before in fast:
        by.setdefault(n, {})[who] = (px, sum(before))
    gap = lambda a, b: hypot(max(0, a[0] - b[2], b[0] - a[2]), max(0, a[1] - b[3], b[1] - a[3]))                 # noqa: E731
    for e in events or []:
        n = first_picture(e["t"], fps, WRITTEN)
        if e.get("foot") or e.get("to") or n not in at or any(pan.get(k, 0) > PANS for k in (n - 1, n, n + 1)) or {n - 1, n, n + 1, n + 2} & set(cuts):
            continue
        quick = {who for k in (n - 2, n - 1, n) for who in by.get(k, {})}
        does = [who for who in at[n] if acts(who, e, his)]
        goes = {who.split(".")[0] for k in (n + 1, n + 2) for who, (px, was) in by.get(k, {}).items()
                if px > 2.5 * was + 6 and who not in quick and who in at[n] and not acts(who, e, his) and near(e, at[n][who][1], w)} & set(at[n])
        if goes and quick & set(does):
            far, a, b = min((gap(at[n][a][1], at[n][b][1]), a, b) for a in does for b in goes)
            if far > APART * w:
                box = at[n][b][1]
                out.append({"n": n, "who": b, "with": a, "far": round(far), "what": e["name"], "at": e["t"], "px": [round(v) for v in middle(box)], "wide": round(1.3 * (box[2] - box[0]) + 2 * far)})
    return out


def like(c, d):
    """Two colours that nobody tells apart over a cut."""
    return max(abs(int(c[i:i + 2], 16) - int(d[i:i + 2], 16)) for i in (1, 3, 5)) <= ALIKE


def joins(pairs, his, w, h):
    """The cuts with somebody or something in both pictures, and what is otherwise: [{"n", "before": [things that are only there], "after",
    "colours": [his colours before, after] or None}]. pairs: [picture, who is in the one before it, who is in it] (shapes.js, SH.who)."""
    out = []
    for n, a, b in pairs:
        whole = lambda side: {k: q for k, q in side.items() if "." not in k}                                      # noqa: E731
        was, now = whole(a), whole(b)
        if not any(k in now and min(was[k][0], now[k][0]) >= IN_BOTH * w * h for k in was):
            continue
        things = [sorted((k for k, q in x.items() if k not in y and k not in his and q[0] >= A_THING), key=lambda k: -x[k][0]) for x, y in ((was, now), (now, was))]
        him = next((k for k in his if k in was and k in now), None)
        colours = None
        if him:
            share = [{c: v / max(1, sum(side[him][2].values())) for c, v in side[him][2].items()} for side in (was, now)]
            own = [[c for c, v in x.items() if v >= .05 and not any(u >= .005 and like(c, d) for d, u in y.items())] for x, y in (share, share[::-1])]
            colours = own if all(own) else None
        out.append({"n": n, "before": things[0], "after": things[1], "colours": colours})
    return out


def fast_moves(fast, cuts, w, h, most):
    """The rows for the fast moves: [{"n", "ns" (its five pictures), "from", "to", "who", "top" (px a picture), "px", "wide"}].
    fast: [picture, actor or named part, px, box, px before] of every picture in which it goes fast (shapes.js). All that goes fast at one
    moment is one move. A move of a whole actor gets a row for every MOVE_ROW pictures; one of parts alone (the feet of a walk,
    a tapping foot) gets one, because it says the same again. At most `most` rows, the longest ways first."""
    from bisect import bisect_right
    cuts, by = sorted(cuts), {}
    for n, name, px, (x0, y0, x1, y1), *_ in fast:
        box = [max(0, x0), max(0, y0), min(w, x1), min(h, y1)]
        if box[2] > box[0] and box[3] > box[1] and max(x1 - x0, y1 - y0) >= MOVE_SMALL:
            by.setdefault(n, []).append((name, px, box))
    moves = []
    for n in sorted(by):
        if moves and n - moves[-1][-1] <= MOVE_GAP and bisect_right(cuts, n) == bisect_right(cuts, moves[-1][-1]):
            moves[-1].append(n)
        else:
            moves.append([n])
    out = []
    for ns in moves:
        lo, hi = ns[0], ns[-1]
        if hi - lo + 1 < MOVE_LEAST:
            continue
        whole = any("." not in name for n in ns for name, _, _ in by[n])
        shot = bisect_right(cuts, lo)
        first, last = (cuts[shot - 1] if shot else 0), (cuts[shot] - 1 if shot < len(cuts) else 10 ** 9)
        count = max(1, -(-(hi - lo + 1 - 2) // MOVE_ROW)) if whole else 1    # (one or two pictures more than a row holds get no row of their own)
        long = -(-(hi - lo + 1) // count) if whole else MOVE_ROW
        for a in range(lo, lo + count * long, long):
            b = min(hi, a + long - 1)
            some = [e for n in range(a, b + 1) for e in by.get(n, [])]
            if not some:
                continue
            step = max(1, -(-(b - a + 1) // 4))                          # five pictures: the one before it goes, and four on its way
            start = max(first, min(a - 1, last - 4 * step))
            x0, y0, x1, y1 = (f(e[2][i] for e in some) for i, f in enumerate((min, min, max, max)))
            names = {}
            for name, px, _ in some:
                names[name] = names.get(name, 0) + 1
            actors = [x for x in names if "." not in x]
            out.append({"n": start + 2 * step, "ns": [start + k * step for k in range(5)], "from": a, "to": b, "who": sorted(actors or names, key=lambda x: -names[x])[:3],
                        "top": max(px for _, px, _ in some), "way": sum(px for _, px, _ in some) / max(1, len(names)),
                        "px": [round((x0 + x1) / 2), round((y0 + y1) / 2)], "wide": round(1.15 * max(x1 - x0, 1.5 * (y1 - y0)))})
    keep = sorted(out, key=lambda q: -q["way"])[:most]
    return [q for q in out if q in keep]


# ---------------------------------------------------------------- how much of it a viewer sees

def changed(film, first, cuts, n, box):
    """How much of the frame changes in the box (px of the small copy) from picture n - 1 to n: px of the frame at full
    strength (a point that changes by 100 of 255 counts as one). None across a cut and at the ends."""
    import numpy as np
    if n - 1 < first or n >= first + len(film) or n in cuts:
        return None
    x0, y0, x1, y1 = box
    d = np.abs(film[n - first, y0:y1, x0:x1].astype(np.int16) - film[n - 1 - first, y0:y1, x0:x1]).max(2)
    return float(np.where(d >= SEEN, d, 0).sum()) / 100


def weigh(film, first, cuts, q, scale):
    """q ("n", "for", "box" in px of the small copy) gets "area" (px of the frame) and "alone" (against the pictures round it)."""
    e = {k: changed(film, first, cuts, q["n"] + k, q["box"]) for k in range(-3, 4 + q.get("for", 0))}
    rest = [v for k, v in e.items() if v is not None and not 0 <= k <= q.get("for", 0)]
    back = scale * scale
    q["area"] = round((e[0] or 0) * back)
    q["alone"] = round(q["area"] / (max(rest) * back + SMALL), 2) if rest and e[0] is not None else 0
    return q


def seam(film, k):
    """What a viewer sees where a film begins again: the place (px of the frame) at which its last picture and its first differ most, how much that is
    (of 255, the mean over BOX × BOX px), and the most that changes in one step just before the end and just after the beginning."""
    import numpy as np

    def step(a, b):
        d = np.abs(a.astype(np.int16) - b).max(2)
        s = np.pad(d.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        return (s[BOX:, BOX:] - s[:-BOX, BOX:] - s[BOX:, :-BOX] + s[:-BOX, :-BOX]) / (BOX * BOX)
    m, some = step(film[-1], film[0]), min(3, len(film) - 1)
    y, x = np.unravel_index(int(m.argmax()), m.shape)
    beside = [step(film[i], film[i + 1]).max() for i in (*range(some), *range(len(film) - 1 - some, len(film) - 1))]
    return [round((x + BOX // 2) * k), round((y + BOX // 2) * k)], round(float(m.max()), 1), round(float(max(beside)), 1)


def pick(things, places, count):
    """The rows: the strongest of both kinds, half and half (what one kind leaves free the other takes), one row per place
    and moment and AT_ONCE per event, in the order of the film. A place counts more when it stands more alone in time and
    when more of the frame changes; a thing that is only a line changes little of it, however sudden it is."""
    def strongest(some, score, taken, most):
        out = []
        for q in sorted(some, key=score, reverse=True):
            near = next((o for o in taken + out if abs(o["n"] - q["n"]) <= 3 and all(abs(a - b) < r for a, b, r in zip(middle(o["box"]), middle(q["box"]), (100, 67)))), None)
            if near:
                near["more"] = near.get("more", 0) + 1
            elif len(out) < most and sum(abs(o["n"] - q["n"]) <= 3 for o in out) < AT_ONCE:
                out.append(q)
        return out
    good_t = [q for q in things if q["area"] >= SMALL and q["alone"] >= .8]
    good_p = [q for q in places if q["area"] >= SMALL and q["alone"] >= 1.2 and q["much"] >= SHOWN]
    by_t, by_p = (lambda q: q["alone"] * q["area"] ** .5), (lambda q: q["much"] * q["alone"] * q["area"] ** .5)
    a = strongest(good_t, by_t, [], max(count // 2, count - len(good_p)))
    b = strongest(good_p, by_p, a, count - len(a))
    return sorted(a + b, key=lambda q: q["n"])


def makers(things):
    """Each thing's "by": the three functions of the kit that say most about where it is made. A function that nearly
    everything passes (the kit's brush) says nothing."""
    often = {}
    for q in things:
        for m in set(q["made"]):
            often[m] = often.get(m, 0) + 1
    for q in things:
        own = [m for m in q["made"] if len(things) < 12 or often[m] <= len(things) / 4] or q["made"]
        q["by"] = [m for m in own if not m.startswith("? ")][:3] or own[:3]


def middle(box):
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


# ---------------------------------------------------------------- the rows for the eye

def cut_sheets(source, fps, cuts, out, w, h, per=10):
    """The cuts ("n", "row"), ten on a sheet: the last picture before each, and beside it the first one after it: <out>/cuts-<n>.jpg."""
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("cuts-*.jpg"):
        f.unlink()
    small, across, files = (480, round(480 * h / w / 2) * 2) if w > h else (270, round(270 * h / w / 2) * 2), 2 if w > h else 5, []

    def one(job):
        f, q = job
        text = f"drawtext=fontfile={font}:text='{q['row']}   {q['n'] / fps:.3f}':x=6:y=5:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.65:enable='eq(n,0)'"
        got = subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *picture(source, fps, q["n"] - 1), "-frames:v", "1", "-vf",
                              f"select='lt(n,2)',setpts=N/({fps}*TB),scale={small[0]}:{small[1]}:flags=area,{text},tile=2x1:padding=2:color=0x222222", str(f)], capture_output=True, text=True)
        if not f.is_file():
            raise CannotLook(f"cut {q['row']} could not be cut out: {got.stderr.strip()[:200]}")
    for s in range(0, len(cuts), per):
        some = cuts[s:s + per]
        with tempfile.TemporaryDirectory(prefix="filmcuts-") as t:
            with ThreadPoolExecutor(6) as ex:
                list(ex.map(one, [(Path(t) / f"r{r}.png", q) for r, q in enumerate(some)]))
            f = out / f"cuts-{s // per + 1}.jpg"
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-framerate", "1", "-i", f"{t}/r%d.png", "-vf",
                            f"tile={across}x{-(-len(some) // across)}:padding=10:color=0x777777", "-frames:v", "1", "-q:v", "3", str(f)], check=True)
            files.append(f)
    return files


def rows(source, fps, hits, out, w, h, lo, end, per=6, name="rows"):
    """One row of five neighbouring pictures for each place ("row", "n", "px": its middle in the frame, "wide": how large the
    cut-out has to be), the picture with the change in the middle: <out>/<name>-<n>.jpg. A move has its own five pictures
    ("ns"). The film has the pictures lo … end - 1."""
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob(f"{name}-*.jpg"):
        f.unlink()
    files = []

    def one(job):
        f, q = job
        n = q["n"]
        ns = q.get("ns") or [n - 2 + c for c in range(5)]
        cw = min(w, max(600, q.get("wide", 0)))
        ch = min(h, round(cw * 2 / 3))
        x, y = min(max(q["px"][0] - cw // 2, 0), w - cw), min(max(q["px"][1] - ch // 2, 0), h - ch)
        there = [m for m in ns if lo <= m < end]                          # black before the first picture and after the last
        runs = [[there[0]]]                                               # one stretch of the film; over the seam of one that begins again, two
        for m in there[1:]:
            runs[-1].append(m) if m > runs[-1][-1] else runs.append([m])
        picks = [f"select='{'+'.join(f'eq(n,{m - run[0]})' for m in run)}'" for run in runs]
        text = ",".join(f"drawtext=fontfile={font}:text='{str(q['row']) + '   ' if not c else ''}{ns[c] / fps:.3f}':x=6:y=5:fontsize=24:fontcolor={'yellow' if c == 2 and ('ns' not in q or q.get('kind') == 'SEAM') else 'white'}"
                        f":box=1:boxcolor=black@0.65:enable='eq(n,{c})'" for c in range(5))
        then = (f"setpts=N/({fps}*TB),scale={w}:{h},crop={cw}:{ch}:{x}:{y},scale=480:320,"
                f"tpad=start={sum(m < lo for m in ns)}:stop={sum(m >= end for m in ns)}:color=black,{text},tile=5x1:padding=3:color=0x222222")
        how = ["-vf", f"{picks[0]},{then}"] if len(runs) == 1 else \
              ["-filter_complex", ";".join(f"[{i}:v]{p},setpts=N/({fps}*TB)[p{i}]" for i, p in enumerate(picks)) + ";" + "".join(f"[p{i}]" for i in range(len(picks))) + f"concat=n={len(picks)}:v=1:a=0,{then}"]
        got = subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *[x for run in runs for x in picture(source, fps, run[0])], "-frames:v", "1", *how, str(f)], capture_output=True, text=True)
        if not f.is_file():
            raise CannotLook(f"row {q['row']} could not be cut out: {got.stderr.strip()[:200]}")
    for s in range(0, len(hits), per):
        some = hits[s:s + per]
        with tempfile.TemporaryDirectory(prefix="filmrows-") as t:
            with ThreadPoolExecutor(6) as ex:
                list(ex.map(one, [(Path(t) / f"r{r}.png", q) for r, q in enumerate(some)]))
            f = out / f"{name}-{s // per + 1}.jpg"
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-framerate", "1", "-i", f"{t}/r%d.png", "-vf",
                            f"tile=1x{len(some)}:padding=3:color=0x222222", "-frames:v", "1", "-q:v", "3", str(f)], check=True)
            files.append(f)
    return files


# ---------------------------------------------------------------- one film

def first_picture(t, fps, late=0.0):
    """The first picture that shows the film at t seconds or later (a cut at 7.5 s: picture 180 at 24 a second). late: how far a
    second may have been written down after the one it means (a contact of events.json: WRITTEN)."""
    return -int(-((float(t) - late) * fps - 1e-6) // 1)


def draw_loop(target, a, b, folder, workers=4):
    """A loop's pictures as files f00000.png … in the folder."""
    code, lines = RL.run_render([*target, "--png", *([f"--range={a:g}:{b:g}"] if b else []), f"--out={RL.there(folder)}", f"--workers={workers}"])
    made = sorted(Path(folder).glob("f[0-9]*.png"))
    if code or not made:
        raise CannotLook("the loop was not drawn: " + RL.why(lines)[0])
    for f in made:                       # the engine counts a loop's pictures in four digits, a film's in five
        f.rename(f.with_name(f"f{int(f.stem[1:]) + int(a * 24 + .5):05d}.png"))      # (its picture nearest to the second, as render.mjs has it: at a half the later one)


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece", nargs="?")
    ap.add_argument("--brand")
    ap.add_argument("--loop")
    ap.add_argument("--canvas", help="of a loop: WxH, when it is not the upright one (1920x1080)")
    ap.add_argument("--desk", metavar="SEASON/LOT", help="of a loop: draw with that lot's desk laid over the kit (desk.py)")
    ap.add_argument("--frames")
    ap.add_argument("--from", dest="a", type=float, default=0)
    ap.add_argument("--to", dest="b", type=float)
    ap.add_argument("--rows", type=int)
    ap.add_argument("--no-engine", action="store_true")
    ap.add_argument("--cuts", help="the seconds the shots begin with; \"each\": every second. Else the scene says it, and of a loop or without the engine the pictures do")
    ap.add_argument("--out", help="write the report and the rows into this folder instead of the piece's checks folder")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args(argv)
    import desk as DK
    with tempfile.TemporaryDirectory(prefix="filmloop-") as temp, DK.drawn_from():        # a loop's pictures are only looked at
        try:
            if a.desk and not a.loop:
                raise DK.Stop("--desk goes with --loop: a film is looked at as it was drawn, with the kit as it is")
            if a.desk:
                DK.sit(a.desk, Path(root))
        except (DK.Stop, DK.K.KitError) as e:
            print(f"ERROR film - {e}")
            print(json.dumps({"errors": 1}))
            return 1
        return look(a, Path(root), Path(temp))


def look(a, root, temp):
    def stop(msg):
        print(f"ERROR film - {msg}")
        print(json.dumps({"errors": 1}))
        return 1
    try:
        if a.loop:
            if a.piece or not a.brand or not a.out:
                return stop("a loop is searched with --brand <id> --loop <name> --out <folder for the rows>")
            name, brand, pdir, target = a.loop, a.brand, None, [f"--brand={a.brand}", f"--loop={a.loop}", *([f"--canvas={a.canvas}"] if a.canvas else [])]
            fps, size, again = 24.0, None, []
            if a.frames:
                source = Path(a.frames)
            else:
                source = temp
                draw_loop(target, a.a, a.b, source)
        else:
            pdir = P.id_path(a.piece or "-", root)
            if pdir is None or not (Path(pdir) / "piece.md").is_file():
                return stop(P.no_piece(a.piece, root))
            pdir = Path(pdir)
            ph, problem = P.read_header(pdir / "piece.md")
            if problem:
                return stop(problem)
            render = ph.get("render") or {}
            name, brand, target = pdir.name, render.get("brand") or pdir.name.split("-")[0], [f"--piece={pdir.name}"]
            fps, size, again = float(render.get("fps") or 24), render.get("canvas") or [1080, 1920], P.loops_on(ph, root)
            source = Path(a.frames) if a.frames else pdir / ((ph.get("files") or {}).get("final") or "-")
        if a.frames or a.loop:
            have = sorted(int(f.stem[1:]) for f in source.glob("f[0-9]*.[jp][pn]g"))
            if not have or have != list(range(have[0], have[-1] + 1)):
                return stop(f"{source}: no pictures f00000.jpg …, or one is missing between them")
            lo, end = have[0], have[-1] + 1
            size = size or probe_video(next(iter(sorted(source.glob("f[0-9]*.[jp][pn]g")))))[:2]
        else:
            if not source.is_file():
                return stop(f"no finished file {P.rel(source, root)} (a film that is only drawn: --frames <folder>)")
            fw, fh, ffps, count = probe_video(source)
            if (fw, fh) != tuple(size) or abs(ffps - fps) > .01:
                return stop(f"{source.name} is {fw}x{fh} at {ffps:g} a second, the piece says {size[0]}x{size[1]} at {fps:g}")
            lo, end = 0, count
            if not a.no_engine:
                f = pdir / "checks" / "final.json"
                old = RR.stale(pdir, json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}, root)
                if old:
                    return stop(f"the scene would be asked about another film than this file: {old} (or --no-engine)")
        w, h = size
        whole = (lo, end)
        lo, end = max(lo, first_picture(a.a, fps)), min(end, first_picture(a.b, fps)) if a.b else end
        if end - lo < 3:
            return stop("fewer than three pictures: nothing to compare")
        sw, sh = small_size(w, h)
        film = None
        if a.cuts:
            cuts = list(range(0, end, round(fps))) if a.cuts == "each" else [first_picture(c, fps) for c in a.cuts.split(",") if c.strip()]
        elif a.no_engine or a.loop:
            film = load(source, sw, sh, fps, lo, end - lo, max(w, h))
            cuts = find_cuts(film, lo)
        else:
            cuts = [first_picture(t, fps) for t in RL.value(target[0], "SHOTS.map(s => s[0])")]
        k = w / sw
        hero, scenery = cast(brand, root) if not a.no_engine else (None, [])
        with ThreadPoolExecutor(1) as ex:                # the scene is asked while the pictures are searched
            touches = pdir / P.EVENTS_JSON if pdir else None
            events = json.loads(touches.read_text(encoding="utf-8")) if touches and touches.is_file() else []
            asked = None if a.no_engine else ex.submit(ask_scene, target, lo / fps, end / fps, hero, scenery, a.workers, [e["t"] for e in events if not e.get("foot") and not e.get("to")])
            film = load(source, sw, sh, fps, lo, end - lo, max(w, h)) if film is None else film
            hits, looked = search(film, lo, cuts, a.workers)
            got = asked and asked.result()
        for q in hits:
            q["px"], q["box"] = [round((q["x"] + .5) * k), round((q["y"] + .5) * k)], [max(0, q["x"] - 30), max(0, q["y"] - 30), min(sw, q["x"] + 31), min(sh, q["y"] + 31)]
        things, still, quick, first, pairs, his, most = [], [], [], [], [], set(), a.rows or max(24, min(160, round(ROWS * (end - lo) / fps / 60)))
        if got:
            pan = {n: px for n, px in got["cams"]}
            hits = [q for q in hits if max(pan.get(n, 0) for n in range(q["n"] - 1, q["n"] + 2)) <= PANS and not explained(got["live"], q["n"], *q["px"], w, h)]
            for p in got["pops"]:
                x0, y0, x1, y1 = p["box"]
                box = [max(0, int(x0 // k) - 1), max(0, int(y0 // k) - 1), min(sw, int(x1 // k) + 2), min(sh, int(y1 // k) + 2)]
                if p["n"] in cuts or box[0] >= box[2] or box[1] >= box[3]:
                    continue
                things.append({"n": p["n"], "for": 0, "box": box, "px": [round(v * k) for v in middle(box)], "wide": round((box[2] - box[0]) * k * 1.3), "who": p["actor"] or p["who"],
                               "what": p["what"], "far": p["far"], "made": p["made"], **({"lay": True} if p.get("lay") else {})})
            makers(things)
            his, others = names_of(brand, hero, root)
            first = [{"kind": "HAND", "n": n, "who": who, "far": px, "with": [had, has], "px": [round(v) for v in middle(box)], "wide": round(1.3 * (box[2] - box[0]))}
                     for n, who, px, box, had, has in got.get("hands") or [] if who not in his | others]      # (a figure that another helper draws from now on is in nobody's hand)
            first += [{"kind": "EDGE", **q} for q in edges_of(got.get("strips") or [], cuts, fps)]
            first += [{"kind": "BLOW", **q} for q in blows(events, got.get("fast") or [], got["cams"], cuts, fps, w, his, others)]
            first += [{"kind": "MISS", **q} for q in misses(events, got.get("fast") or [], got.get("touch"), got["cams"], cuts, fps, w, his)]
            pairs = joins(got.get("pairs") or [], his, w, h)
            still = holds(got["moves"], set(cuts), fps, end)
            quick = fast_moves(got.get("fast") or [], cuts, w, h, most)
    except (CannotLook, RuntimeError) as e:
        return stop(str(e))
    cutset = set(cuts)
    things, hits = [weigh(film, lo, cutset, q, k) for q in things], [weigh(film, lo, cutset, q, k) for q in hits]
    laid = [q for q in things if q.get("lay") and q["area"] >= SMALL and q["alone"] >= .8 and q["who"].split(".")[0] not in his and q["who"] not in others]      # (a line of a figure that goes out is drawn otherwise: a row like the others)
    laid = [q for i, q in enumerate(laid) if not any((q["n"], q["who"]) == (p["n"], p["who"]) for p in laid[:i])]                  # (two eyes that shut are one)
    first = sorted([*first, *({**q, "kind": "GONE"} for q in laid)], key=lambda q: q["n"])
    if again and (lo, end) == whole:                         # its last two pictures and its first three, as a viewer sees them
        px, much, beside = seam(film, k)
        first.append({"kind": "SEAM", "n": lo, "ns": [end - 2, end - 1, lo, lo + 1, lo + 2], "px": px, "much": much, "beside": beside})
    show = pick([q for q in things if q not in laid], hits, most)

    def drawn(q, i):
        return "by itself" if (q.get("with") or ["", ""])[i] in ("", q.get("who")) else f"with {q['with'][i]}"
    say = {"on": "there at once", "off": "gone at once", "far": "far away at once", "tone": "another colour or strength at once", "over": "in another layer at once"}
    for i, q in enumerate(first, 1):
        q["row"], t = f"f{i}", q["n"] / fps
        q["said"] = {
            "GONE": f"{t:.3f} s: {q.get('who')} lay still and is gone, and nothing came over it" + (f"; made by {' < '.join(q['by'])}" if q.get("by") else ""),
            "HAND": f"{t:.3f} s: {q.get('who')} is drawn {drawn(q, 1)}, and was {drawn(q, 0)} in the picture before, {q.get('far')} px away",
            "EDGE": f"{q.get('from', 0) / fps:.2f} to {(q.get('to', 0) + 1) / fps:.2f} s: of {q.get('who')} a strip of {q.get('far')} px stands at the {'upper' if q.get('side') == 'top' else 'lower' if q.get('side') == 'bottom' else q.get('side')} side of the picture",
            "BLOW": f"{t:.3f} s: {q.get('what')} is at {q.get('at', 0):.3f}: in the first picture that shows it {q.get('who')} is {q.get('far')} px on its way already",
            "MISS": f"{t:.3f} s: {q.get('what')} is at {q.get('at', 0):.3f}: in the first picture that shows it {q.get('with')} and {q.get('who')} are {q.get('far')} px apart",
            "SEAM": f"{(end - 1) / fps:.3f} s, then {t:.3f}: the film begins again ({', '.join(again)}): from its last picture to its first the most that changes is {q.get('much')} of 255, "
                    f"at {q['px'][0]},{q['px'][1]}; from one picture to the next beside it at most {q.get('beside')}"}[q["kind"]]
        print(f"{q['kind']} film {q['said']} [row {q['row']}]")
    for i, q in enumerate(pairs, 1):
        q["row"] = f"c{i}"
        said = [f"before it only: {', '.join(q['before'])}" if q["before"] else "", f"after it only: {', '.join(q['after'])}" if q["after"] else "",
                f"{hero} has other colours ({', '.join(q['colours'][0])}; then {', '.join(q['colours'][1])})" if q["colours"] else ""]
        if any(said):
            print(f"CUT film {q['n'] / fps:.3f} s: {'; '.join(x for x in said if x)} [row {q['row']}]")
    for i, q in enumerate(show, 1):
        q["row"] = i
        t = q["n"] / fps
        if q.get("who"):
            words = f"THING film {t:.3f} s ({int(t // 60)}:{t % 60:05.2f}) {q['who']}: {say.get(q['what'], q['what'])}" + (f", {q['far']} px" if q["far"] else "") + (f"; made by {' < '.join(q['by'])}" if q["by"] else "")
        else:
            words = f"PLACE film {t:.3f} s ({int(t // 60)}:{t % 60:05.2f}) at {q['px'][0]},{q['px'][1]}: " + ("changes and stays" if not q["for"] else f"otherwise for {P.plural(q['for'], 'picture')}")
        print(f"{words} ({q['area']} px, alone {q['alone']:g}) [row {i}]")
    for i, q in enumerate(quick, 1):
        q["row"] = f"m{i}"
        print(f"FAST film {q['from'] / fps:.2f} to {q['to'] / fps:.2f} s: {', '.join(q['who'])}, {q['top']} px a picture [row {q['row']}]")
    for x, y in still:
        print(f"HOLD film {x:g} to {y:g} s: nothing of {hero} moves")
    checks = Path(a.out) if a.out else pdir / "checks"
    checks.mkdir(parents=True, exist_ok=True)
    # a search of a stretch, or of the pictures alone, is not the search of the film: it leaves the report the review reads as it is
    to = "filmcheck-part" if not a.out and ((lo, end) != whole or a.no_engine) else "filmcheck"
    try:
        files = rows(source, fps, show, checks / to, w, h, lo, end)
        more = rows(source, fps, quick, checks / to, w, h, lo, end, name="moves")
        early = rows(source, fps, first, checks / to, w, h, lo, end, name="first")
        sides = cut_sheets(source, fps, pairs, checks / to, w, h)
    except CannotLook as e:
        return stop(str(e))
    drew = ((RR.read(pdir) or {}).get("renders") or [{}])[-1] if pdir and source.is_dir() else {}                        # which scene drew these frames (render.py --frames)
    rep = {"check": "filmcheck", "piece": name, "file": source.name, "file_sha1": P.sha1_of(source) if source.is_file() else None, **({"scene_sha1": drew["scene_sha1"]} if drew.get("scene_sha1") else {}), "from": lo, "to": end, "fps": fps, "pictures": looked,
           "shots": len([c for c in cuts if lo <= c < end]), "engine": not a.no_engine, "found": {"things": len(things), "places": len(hits)}, "holds": [list(x) for x in still], "rows": [P.rel(f, root) for f in files], "moves": [P.rel(f, root) for f in more],
           "first": [P.rel(f, root) for f in early], "cuts": [P.rel(f, root) for f in sides],
           "asks": [{key: q[key] for key in ("row", "kind", "n", "who", "far", "with", "side", "what", "from", "to", "by", "px", "much", "beside", "said") if key in q} | {"t": round(q["n"] / fps, 3)} for q in first],
           "joins": [q | {"t": round(q["n"] / fps, 3)} for q in pairs],
           "fast": [{key: q[key] for key in ("row", "from", "to", "who", "top", "px")} | {"t": round(q["from"] / fps, 3)} for q in quick],
           "places": [{key: q[key] for key in ("row", "n", "for", "px", "area", "alone", "much", "who", "what", "far", "by", "more") if key in q} | {"t": round(q["n"] / fps, 3)} for q in show]}
    (checks / f"{to}.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(f"INFO film {looked} pictures searched: {len(things)} sudden things and {len(hits)} more places; the {len(show)} strongest are in the rows (--rows <n> for more, --from and --to for a stretch)")
    if early:
        print(f"next: look at {P.plural(len(early), 'sheet')} of {P.plural(len(first), 'row')} first, {P.rel(early[0], root)} …: few of these are meant")
    if sides:
        print(f"next: look at {P.plural(len(sides), 'sheet')} of cuts, {P.rel(sides[0], root)} …: is he the same on both sides, with the same things on him, in his hands and beside him, in the same look and light?")
    if files:
        print(f"next: look at {P.plural(len(files), 'sheet')} of rows, {P.rel(files[0], root)} …: each row is meant so, or a fault to mend")
    if more:
        print(f"next: look at {P.plural(len(more), 'sheet')} of fast moves, {P.rel(more[0], root)} …: is every picture of the move whole, and can you tell who is who?")
    print(json.dumps({"errors": 0, "pictures": looked, "things": len(things), "places": len(hits), "rows": len(show), "fast": len(quick), "holds": len(still), "first": len(first), "cuts": len(pairs)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
