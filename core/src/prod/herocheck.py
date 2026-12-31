#!/usr/bin/env python3
"""herocheck.py: a character in a new view (the hero, and every other one that acts): large proof frames, one body or not,
and the record of the looks at them (functions VP7 check_build and VP8 approve_build; plan/production/hero-drawing.md §4, §5).

usage:
    python3 src/prod/herocheck.py <season_id> <lot> [--desk]            (--desk: the kit with the lot's desk laid over it: desk.py)
    python3 src/prod/herocheck.py <season_id> <lot> --look --by reviewer|director|producer [--views side,back|all]
    python3 src/prod/herocheck.py <season_id> <lot> --seen pass|revise --views side,back|all --by reviewer|director|producer --note "<what was seen>" [--look <n>]
    python3 src/prod/herocheck.py <season_id> <lot> --known <view> --by producer --note "<why this one; of a new character: the owner's words>"

Why: a studio passes the model sheet before anyone animates. On a sheet where he is as big as a stamp nobody sees a leg
that is not joined, a hand without its arm, a neck with a gap in it: every shot is then animated on it. The same
holds for every other character that acts: one that is ordered as "a thing" is drawn like a thing.

Who runs it: the builder of a lot whose order lists new views ("views" in the order's header), when the stills are drawn
and again after the lot's last change; the producer, before the looks. `accept.py build` asks for it. A view that the order
asks for and that is not drawn yet is told, and holds the lot's pass: the others can be looked at meanwhile.

It reads content/<season_id>/build/<lot>/views.json, which the builder writes:

    {"loop": "modelViews",
     "views": [{"view": "accepted", "at": 0.5, "actor": "hero", "head": "hero.head", "scale": 1.16},
               {"view": "side",     "at": 1.5, "actor": "hero", "head": "hero.head", "scale": 1.16},
               {"view": "handstand", "at": 2.5, "actor": "hero-handstand", "head": "hero-handstand.head", "scale": 0.86}]}

- loop: the builder's model loop with one whole frame per view: him alone, about 900 px tall, on a plain ground.
- view: a name of the order's "views"; the first row is `accepted`, the drawing the viewer knows. Of a new character nobody
  knows one yet: in its first lot (`hero`) the first row is its plain view, `rest`, and the others are held against that. at: the loop's second. actor, head: the names the probe knows him
  by there. scale: the scale of his call (it says how thick his line is on that frame).
- "apart": "<what is loose, and why>", a sentence, when a view shows him in pieces on purpose (his hat flies off in the
  wind). The on-model look is told of it, and the lot's pass says it.
- "leaves": "<edges>: <what goes on out there>", when a view leaves the picture on purpose: somebody on
  stilts ("bottom: the stilts go on out of the picture"), a caterpillar that is longer than the picture ("left and right: it
  goes on to both sides"). The edges: left, right, top, bottom. He may then touch
  those edges and no other. He is shown as large as in the film: a small whole proof hides what the film shows.
- "with": ["<name>"], what he wears or holds and the probe knows by a name of its own (a scarf round his neck, a hat): it is drawn
  into his black shape, so that the looker sees the shape that the film shows. V1, V2 and the sizes measure him alone, as ever.
- "look_of": "<view>", when the row shows the pose of another view of this list in another look (<pose>-pyjamas: "look_of":
  "<pose>", "look": "pyjamas; …"). The storyboards go on naming the pose, and stills.py finds the look by the second.
- **another character** (a row of the script's cast that is a "character", and not the main one) has its views in the same
  list, with its ID in front of each name: {"view": "<its id>-side", "actor": "<its id>", …}. Its first row is the
  drawing its other views are held against, for its line and its size: of a new character the plainest view, of one that is
  known already its accepted drawing ("<its id>-accepted").

It writes, in content/<season_id>/build/<lot>/proof/: <view>.jpg (the frame, full size: what the on-model look opens),
<view>.shape.jpg (him as a black shape); and content/<season_id>/build/hero-<lot>.json. It measures, per view:
- V1 he is on the frame, whole (but for the edges that "leaves" names), and at least 500 px tall (a small cell hides what is wrong);
- V2 he is ONE body: when everything as thin as his outline is taken away, one piece is left. A loose piece is named with
  its place: a leg that is not joined, a hand without its arm, a neck with a gap in it;
- for the eye, no error: how big his head and his body are beside the accepted view's (100 % = the same).
What it cannot tell: whether he is well drawn. That is the on-model look's question, and it is recorded here (--seen): a
pass belongs to the picture that was seen. A view that is drawn otherwise later has to be looked at again (otherwise to the
eye: pictures.py; the card rounds a few pixels anew each time, and the passes stay). The one who
drew him does not pass him: --by names the reviewer, the director or the producer ("reviewer/claude-opus-5-6").
**A look is a look at pictures that stand still.** --look begins it: the pictures are set aside as they are at that moment,
in content/<season_id>/build/<lot>/checks/look-<n>/ (on the disk only; the record names each one by its hash), the
accepted drawing with them. The looker opens those, and --seen records the verdict on those, whatever was drawn since: a
view drawn anew in the meantime simply has no verdict yet, and the builder never has to wait for a look. Without --views
a look holds the views that still need this looker. (Else, when he is drawn again while somebody looks, the pass stands on
pictures nobody has seen.) --seen finds the look by itself;
when two looks of one looker wait for a word on the same view, --look <n> names the one whose pictures were opened.
**The drawing the viewer knows** is one picture for all lots, kept beside the kit's model sheet (model/<the character's id>.jpg, .shape.jpg
and .json: which lot's view it is). --known says which it is from now on: a view with both its passes, or his accepted drawing, which owes no look; again when he is drawn anew.
**Of a new character it is the owner's yes:** they have seen his large stills, their words are the note, and no move is built and no lot
passes before it (video-production.md §5a, step 7). (When its pictures are gone, or its
lot was checked before they were written down in the report, that one view is drawn again, and only the very picture that passed
counts.) Every look gets that picture beside the new views, and the sizes are told against it, whatever the lot's own list draws in its first row. As
long as nobody has named one, a look gets the lot's own first row, and says so.
**A view needs two passes on its picture as it is now:** the fresh eye's (reviewer: is he well drawn?) and the director's
(does it read in the story?). Neither stands for the other. The
producer's pass stands for the reviewer's when the reviewer has passed an earlier picture of that view (small things were
mended since), or has sent it back twice.

--from <folder> reads saved frames instead of rendering (<view>.png, <view>.shape.png, <view>.head.png): tests. Such a
report says "measured": false, and no lot is approved on it.

Output: 'OK|ERROR hero <code> <view>: …' lines, then JSON: {"errors": n, "views": n, "seen": n} (--look: {"errors", "look",
"views"}; --seen: {"errors", "views", "look", "still_open"}). Exit 1 on an error.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import shutil                            # noqa: E402
import tempfile                          # noqa: E402
from concurrent.futures import ThreadPoolExecutor         # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import ownpython                         # noqa: E402,F401  (first: the house's own Python, which has numpy)
import numpy as np                       # noqa: E402
import kitcheck as KC                    # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import pictures as PC                    # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import scriptlib as SL                   # noqa: E402
import waive as WV                       # noqa: E402

FUNCTION = "VP8 on_model"
LOOKERS = ("reviewer", "director", "producer")
DIRECTOR = "well drawn, and the director has not looked at it yet: does it read in the story (hero-drawing.md §6)?"
SENT_BACK = "the last look"              # … says revise, on this very picture: it is drawn anew before anyone looks again
BROWSERS = 4                             # that draw the proof frames side by side
PROOFS = (".jpg", ".shape.jpg")          # the pictures of a view: the frame, and him as a black shape
TALL = 500                               # px: smaller than this, a fault cannot be seen
THIN = 0.0065                            # of the accepted view's height: a little more than half his outline
LOOSE = 0.003                            # a piece smaller than this share of him is a speck, not a part of him


class Stop(Exception):
    pass


def shape_of(path):
    """Where the probe's flat colour is: the hero's shape on the frame."""
    a = PC.pixels(path).astype(int)
    return (a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 110)


def box(m):
    y, x = np.nonzero(m)
    return [int(x.min()), int(y.min()), int(x.max()), int(y.max())]


def pieces(m, r):
    """[(share of him, [x0, y0, x1, y1])]: the parts that stay when everything thinner than about 2r px is taken away."""
    from scipy import ndimage as nd
    core = nd.binary_erosion(m, structure=nd.generate_binary_structure(2, 1), iterations=r)
    lab, n = nd.label(core, structure=np.ones((3, 3)))
    size = np.bincount(lab.ravel())[1:]
    all_of_it = size.sum() or 1
    return sorted(((round(float(size[i] / all_of_it), 4), [int(v) for v in (s[1].start, s[0].start, s[1].stop, s[0].stop)])
                   for i, s in enumerate(nd.find_objects(lab)) if size[i] / all_of_it >= LOOSE), reverse=True)


def render(season, kit, page, rows, out, root):
    """The frames of the views, and him alone in the probe's colour, as <view>.png, <view>.shape.png, <view>.head.png."""
    import kitcheck
    import renderlib as RL
    canvas = kitcheck.canvas_args(season, root)
    jobs = {}                                                       # one browser for the frames, one per name of him or of his head
    for r in rows:
        jobs.setdefault((".png", None), []).append(r)
        jobs.setdefault((".shape.png", r["actor"]), []).append(r)
        if r.get("head"):
            jobs.setdefault((".head.png", r["head"]), []).append(r)
        for n, thing in enumerate(r.get("with") or []):
            jobs.setdefault((f".with{n}.png", thing), []).append(r)

    def one(job):
        (end, actor), views = job
        d = Path(tempfile.mkdtemp(dir=out))
        code, lines = RL.run_render([f"--brand={kit['brand']}", f"--loop={page['loop']}", *canvas, "--stills=" + ",".join(f"{v['at']:g}" for v in views),
                                     f"--out={d}", *([f"--solo={actor}"] if actor else [])])
        for v in views:
            f = d / f"t{v['at']:.2f}.png".replace(".", "_", 1)
            if code or not f.is_file():
                raise Stop(f"{v['view']}: the engine made no frame of {page['loop']} at {v['at']:g}: " + (" | ".join(x for x in lines if x.strip())[-300:] or "no word"))
            f.replace(Path(out) / f"{v['view']}{end}")
    with ThreadPoolExecutor(BROWSERS) as pool:
        list(pool.map(one, jobs.items()))


def whose(view, others):
    """The other character a view is of (its name begins with that ID), or "" for the main one's."""
    return max((i for i in others if view == i or view.startswith(i + "-")), key=len, default="")


def read_views(build, lot, asked, root, others=()):
    page = build / lot / "views.json"
    if not page.is_file():
        raise Stop(f"no {P.rel(page, root)}: one row per view (the form is at the top of src/prod/herocheck.py)")
    try:
        d = json.loads(page.read_text(encoding="utf-8"))
        rows = [dict(r, at=float(r["at"]), scale=float(r["scale"])) for r in d["views"]]
        d["loop"], [r["actor"] for r in rows]
        if any(not isinstance(r.get("with") or [], list) or any(not isinstance(x, str) or not x.strip() for x in r.get("with") or []) for r in rows):
            raise ValueError('"with" is a list of names')
    except (ValueError, KeyError, TypeError) as e:
        raise Stop(f"{P.rel(page, root)} does not read ({type(e).__name__}: {e}): every row needs view, at, actor and scale")
    names, new = [r["view"] for r in rows], first_lot(build.parent.name, lot, root)
    if next((v for v in names if not whose(v, others)), "accepted" if names else "") not in ("accepted", *(["rest"] if new else [])):
        raise Stop(f"{P.rel(page, root)}: the first row is " + ('"rest", his plain view: nobody knows a drawing of a new character yet, and his other views are held against this one' if new else
                   '"accepted", the drawing the other views are held against; only in the first lot of a new character, `hero`, it is his plain view ("rest")')
                   + (f" (a view of another character begins with its ID: {', '.join(others)})" if others else ""))
    if len(set(names)) != len(names) or not all(re.fullmatch(r"[a-z0-9-]+", n) for n in names):
        raise Stop(f"{P.rel(page, root)}: every view has its own name (small letters, digits, -)")
    for i, r in enumerate(rows):
        same = next((q["view"] for q in rows[:i] if f"{q['at']:.2f}" == f"{r['at']:.2f}"), None)
        if same:
            raise Stop(f"{P.rel(page, root)}: {same} and {r['view']} are the same second of the loop ({r['at']:g}): one picture is not two views")
    return page, d, rows, [v for v in asked if v not in names]


EDGES = ("left", "right", "top", "bottom")


def leaves(row):
    """(the edges a view may touch, what is said of it, or why it says nothing): the row's "leaves"."""
    said = str(row.get("leaves") or "").strip()
    if not said:
        return set(), "", ""
    where, _, why = said.partition(":")
    named = {w for w in re.findall(r"[a-z]+", where.lower()) if w != "and"}
    if not named or named - set(EDGES) or not WV.sentence(why):
        return set(), said, f'"leaves" says "{said}": the edges ({", ".join(EDGES)}), a colon, and in a sentence what goes on out there'
    return named, said, ""


def model_page(season, character, root=P.ROOT):
    """The page of the drawing of a character that the viewer knows (its pictures lie beside it, .jpg and .shape.jpg)."""
    kit = K.of_season(season, root)
    return (K.path(kit, "model_sheet", root) or K.path(kit, "rig", root)).parent / "model" / f"{character}.json"


def model_of(season, character, root=P.ROOT):
    """(its page, what it says), or (None, {}) when nobody has named that drawing yet."""
    try:
        page = model_page(season, character, root)
        got = json.loads(page.read_text(encoding="utf-8"))
        return (page, got) if all(page.with_suffix(end).is_file() for end in PROOFS) else (None, {})
    except (K.KitError, KeyError, OSError, ValueError):
        return None, {}


def his_model(season, root=P.ROOT):
    """model_of for the main character of a season; None when nothing says who that is."""
    try:
        return model_of(season, main_elements(season, root)[0], root)
    except (K.KitError, P.ComponentError, OSError, KeyError, ValueError, IndexError):
        return None


def first_lot(season, lot, root=P.ROOT):
    """True for the first lot of a new character (`hero`): no drawing of him has been named as the one the viewer knows (--known), or
    the one that has been is this very lot's: the lot goes on after the owner's yes, and is checked again."""
    named = his_model(season, root) if lot == "hero" else None
    return named is not None and (named[0] is None or (named[1].get("season"), named[1].get("lot")) == (season, lot))


def owners_yes(season, lot, root=P.ROOT):
    """What is still owed to the owner before a move is built on a new character, or "". They see his large stills when both looks have
    passed; their yes goes in by --known, which names the drawing the viewer knows from then on. Asked of the lot `hero` alone."""
    named = his_model(season, root) if lot == "hero" and order_views(Path(root) / "content" / season / "build", lot) else None
    if named is None or named[0] is not None:
        return ""
    return (f"show the owner his large stills (build/{lot}/proof/) and wait for their yes (plan/operating-new-series.md §4; one that was given in advance counts); then "
            f"python3 src/prod/herocheck.py {season} {lot} --known <his plain view> --by producer --note \"<the owner's words>\"")


def sizes(him, head, scale):
    """(his head, the rest of him), in his own px², from the two shapes on a frame."""
    return float(head.sum()) / scale ** 2, float((him & ~head).sum()) / scale ** 2


def drawn_again(season, lot, row, tmp, root, saved=None):
    """A view whose pictures are gone, or whose check did not write down yet which they are: this one is drawn anew, alone, so that no
    other view of its lot is opened again. Only the very picture that has the passes counts. -> (its row, with his sizes; its pictures)."""
    import desk
    build, view, src = Path(root) / "content" / season / "build", row["view"], Path(saved or tmp)
    kit = K.of_season(season, root)
    _, d, rows, _ = read_views(build, lot, [], root, other_characters(season, root))
    mine = [r for r in rows if r["view"] == view]
    if mine and not saved:
        desk.still(kit, root)
        render(season, kit, d, mine, src, root)
    frame = PC.pixels(src / f"{view}.png") if mine else None
    if frame is None or PC.pixel_hash(frame) not in known_as(row):
        raise Stop(f"the pictures of {view} in build/{lot}/proof/ are not those of the last check, and drawn anew it is another picture: run the check again")
    him, head, out = shape_of(src / f"{view}.shape.png"), src / f"{view}.head.png", [Path(tmp) / f"known{end}" for end in PROOFS]
    worn = [shape_of(src / f"{view}.with{n}.png") for n in range(len(mine[0].get("with") or []))]
    for a_picture, f in zip((frame, np.where(np.any([him, *worn], axis=0), 0, 255).astype(np.uint8)), out):
        PC.save(a_picture, f)
    big = [round(s) for s in sizes(him, shape_of(head), mine[0]["scale"])] if head.is_file() else []
    return {**row, "files": [P.sha1_of(f) for f in out], **dict(zip(("head", "body"), big))}, out


def name_model(season, lot, view, by, note, root, saved=None):
    """--known: this view's picture is the one the viewer knows from now on."""
    build = Path(root) / "content" / season / "build"
    report = build / f"hero-{lot}.json"
    row = next((v for v in json.loads(report.read_text(encoding="utf-8")).get("views") or [] if v["view"] == view), None)
    if row is None:
        raise Stop(f"--known names one view of the report of lot {lot}, and {view!r} is none")
    lacks = "" if known([view]) else owed(report, view, known_as(row))        # (an accepted drawing owes no look: finished films stand on it)
    if lacks:
        raise Stop(f"{view} is not the drawing the viewer knows before it has its passes: {lacks}")
    him = whose(view, other_characters(season, root)) or main_elements(season, root)[0]
    page, pictures = model_page(season, him, root), [build / lot / "proof" / f"{view}{end}" for end in PROOFS]
    with tempfile.TemporaryDirectory(dir=build / lot) as tmp:
        if [P.sha1_of(f) if f.is_file() else None for f in pictures] != row.get("files"):
            row, pictures = drawn_again(season, lot, row, tmp, root, saved)
        page.parent.mkdir(parents=True, exist_ok=True)
        for f, end in zip(pictures, PROOFS):
            shutil.copyfile(f, page.with_suffix(end))
    page.write_text(json.dumps({"character": him, "season": season, "lot": lot, "view": view, **{k: row[k] for k in ("frame", "files", "tall", "head", "body") if k in row},
                                "by": by, "note": note, "date": datetime.date.today().isoformat()}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return him, page


def order_views(build, lot):
    h, _ = P.read_header(build / f"order-{lot}.md")
    return [str(v) for v in (h or {}).get("views") or []]


def main_elements(season, root=P.ROOT):
    """The elements of a season's cast that are the main character: his own row (its name is the brand's "main_character"; when
    no row has it, every character) and his abilities."""
    script = SL.read_script(season, root)
    if not script:
        raise ValueError(f"{season} has no movie script, and its cast says who he is: this check is for a season that is made from one")
    brand, _ = P.load_component("brand", K.of_season(season, root)["brand"], root)
    cast = [(r["ID"].strip().strip("`"), r["Kind"].strip().lower(), r["Name"].strip().lower()) for r in script["cast"]]
    name = str((brand or {}).get("main_character") or "").strip().lower()
    him = [i for i, kind, n in cast if n == name] or [i for i, kind, n in cast if kind == "character"]
    return him + [i for i, kind, n in cast if kind == "ability" and i not in him]


def main_character(season, root=P.ROOT):
    """The ID of the main character in a season's cast (the row with the name the brand calls its "main_character"), or None: a season without him,
    or no script, brand or kit to ask."""
    try:
        brand, _ = P.load_component("brand", K.of_season(season, root)["brand"], root)
        name = str((brand or {}).get("main_character") or "").strip().lower()
        return next((r["ID"].strip().strip("`") for r in (SL.read_script(season, root) or {"cast": []})["cast"] if name and r["Name"].strip().lower() == name), None)
    except (K.KitError, P.ComponentError, OSError, KeyError, ValueError):
        return None


def nobody_is_him(season, root=P.ROOT):
    """What the character page calls the main character (None: it does not say), when no row of the season's cast has that name and nobody knows a drawing of
    anybody in this style yet; else "". (A new series whose script calls him otherwise than his page does: no program would know which of the new ones he is.)"""
    try:
        brand, _ = P.load_component("brand", K.of_season(season, root)["brand"], root)
        name, seen = str((brand or {}).get("main_character") or "").strip(), any(model_page(season, "any", root).parent.glob("*.json"))
    except (K.KitError, P.ComponentError, OSError, KeyError, ValueError):
        return ""
    return "" if seen or main_character(season, root) else name or None


def other_characters(season, root=P.ROOT):
    """{ID: name} of the characters of a season's cast besides the main one. The script calls a thing with acting of its own a
    "character" and a thing that is only used an "item". {} when there is no script, brand or kit to ask."""
    try:
        him = main_elements(season, root)
        return {i: r["Name"].strip() for r in SL.read_script(season, root)["cast"]
                if r["Kind"].strip().lower() == "character" and (i := r["ID"].strip().strip("`")) not in him}
    except (K.KitError, P.ComponentError, OSError, KeyError, ValueError):
        return {}


def by_whom(views, others):
    """[(the hero, or another character's ID; its views)] of an order's list of new views, the hero's first."""
    out = {"the hero": []}
    for v in views:
        out.setdefault(whose(v, others) or "the hero", []).append(v)
    return [(who, names) for who, names in out.items() if names]


def draw_him(season, root=P.ROOT):
    """The lots of a season whose orders draw the main character in a new view: [lot], without those a newer lot replaced. A view of
    another character has its ID in front (its order is one about that character, and says nothing about his looks). stills.py
    asks the same for a storyboard (Stills.asked)."""
    build = Path(root) / "content" / season / "build"
    asked = {lot: order_views(build, lot) for lot in LO.lots(build) if not LO.replaced(build, lot)}
    others = other_characters(season, root) if any(asked.values()) else {}
    return [lot for lot, views in asked.items() if any(not whose(v, others) for v in views)]


def views_unsaid(season, lot, root=P.ROOT):
    """What is wrong with an order about a character that does not say its new views, or "". It lists them ("views"), or says
    in a sentence why nothing of it is new to the eye ("no_new_view"). A side, a back or another dress that stands among the
    "moves" is looked at by nobody, and so is a character that stands there as a thing. And its moves stand in
    the table that asks for their handles. An order is about
    a character when it names one of its elements, or a drawing file of it (<its id>-side.js), or has moves in its table "The moves":
    a hero who is built already stands in no "elements", and his next moves are helpers. A lot that passed is not asked,
    until its order changes."""
    build = Path(root) / "content" / season / "build"
    if P.lot_stands(build, lot, root):
        return ""
    order = build / f"order-{lot}.md"
    h = (P.read_header(order)[0] if order.is_file() else None) or {}
    elements, others = [e for e in h.get("elements") or []], other_characters(season, root)
    drawn = re.findall(r"([\w-]+)\.js\b", " ".join(str(f) for f in h.get("files") or []))
    of = lambda ids: [f"{n}.js" for n in drawn if any(n == i or n.startswith(i + "-") for i in ids)]     # noqa: E731
    if lot == "hero":
        him = ["the lot hero"]
    else:
        try:
            main = main_elements(season, root)
        except (K.KitError, P.ComponentError, OSError, KeyError, ValueError):
            return ""                    # no script, brand or kit: the checks of VP1 say so
        him = [e for e in elements if e in main] or of(main)
    more = [e for e in others if e in elements or of([e])]
    views, why = h.get("views"), str(h.get("no_new_view") or "")
    said = {whose(str(v), others) for v in views} if isinstance(views, list) else set()
    reason = isinstance(views, list) and WV.sentence(why)
    silent = [e for e in more if e not in said and not (reason and (len(more) == 1 and not him or any(w.lower() in why.lower() for w in (e, others[e]))))]
    out, moves = [], KC.ordered_moves(order)[0]
    if moves and not him and not more and not said and not reason:         # whose moves they are, the order doesn't say
        out.append(f'it builds moves of a character ({", ".join(moves[:4])}{", …" if len(moves) > 4 else ""}) and does not say the new views: "views": [each side, '
                   f'pose or look that no accepted drawing shows], or "views": [] and "no_new_view": "<a sentence: why nothing of it is new to the eye>" '
                   f'(plan/production/hero-drawing.md §1)')
    if him and "" not in said and not reason:
        out.append(f'it draws the main character ({", ".join(him)}) and does not say his new views: "views": [each side, pose or look of him that no '
                   f'accepted drawing shows], or "views": [] and "no_new_view": "<a sentence: why nothing of him is new to the eye>" '
                   f'(plan/production/hero-drawing.md §1)')
    if silent:
        one = len(silent) == 1
        out.append(f'it draws {", ".join(silent)}, {"a character" if one else "characters"} with acting of {"its" if one else "their"} own in the script, '
                   f'and does not say {"its" if one else "their"} views: "views": ["{silent[0]}-<view>", …], each side, pose or look that no accepted drawing '
                   f'shows, or a sentence in "no_new_view" that names {silent[0]} and says why nothing of it is new to the eye (plan/production/hero-drawing.md §1)')
    out += [text for text in KC.ordered_moves(order)[1:] if text]
    return "; and ".join(out)


def looker(by):
    """The first word of --by: reviewer, director, producer, or what stands there."""
    return re.split(r"[\s/(,]", (by or "").strip())[0]


def looks(report, view):
    """Every look at a view, oldest first: [(who, verdict, the hash of the picture that was seen)]."""
    return [(looker(r.get("by")), r["verdict"], r["views"][view]) for r in R.load(report)
            if r.get("function") == FUNCTION and r.get("output", "").endswith(report.name) and view in (r.get("views") or {})]


def known_as(row):
    """What a view's picture is called, of the report's row: the hash of its pixels, and those of the pictures of a look that no eye
    can tell from it ("same"). A lot is drawn again after every change of the kit, and the graphics card rounds a few pixels otherwise
    each time: a pass on such a picture is a pass on this one."""
    return [row.get("frame"), *(row.get("same") or [])]


def look_alike(build, lot, rows, before):
    """{view: the names of the pictures somebody looked at that look the same as the one drawn now}: of the pictures the looks set
    aside (checks/look-<n>/), held as rigcheck.py holds the kept ones (pictures.py). before: the rows of the report of the last run."""
    proof, jobs, same = build / lot / "proof", {}, {}
    for r in rows:
        v, was = r["view"], before.get(r["view"]) or {}
        same[v] = [n for n in was.get("same") or [] if was.get("frame") == r["frame"]]
        for k in looks_begun(build, lot):
            name, f = k["views"].get(v), build / lot / "checks" / f"look-{k['look']}" / f"{v}.jpg"
            if name and name not in (r["frame"], *same[v]) and f.is_file():
                jobs[v, name] = f
    now = {v: PC.pixels(proof / f"{v}.jpg") for v in {v for v, _ in jobs}}
    with ThreadPoolExecutor(6) as pool:
        for (v, name), far in zip(jobs, pool.map(lambda job: PC.differs(PC.small_print(PC.pixels(jobs[job])), now[job[0]]), jobs)):
            same[v] += [] if far else [name]
    return same


def owed(report, view, frame):
    """What look a view still needs on its picture as it is now (frame: its hash, or all its names), or "". The last word on that
    picture counts; a word on an older picture that comes in late (two looks may run at the same time) takes nothing away from it."""
    frame = [frame] if frame is None or isinstance(frame, str) else frame
    every = looks(report, view)
    if not every:
        return "nobody has looked at it large (the on-model look)"
    now = [(who, verdict) for who, verdict, was in every if was in frame]
    if not now:
        who, verdict, _ = every[-1]
        return ("it is drawn otherwise since it was looked at" if verdict == "pass" else f"the last look (the {who}'s) says {verdict}, and it is drawn anew since") + ": look again"
    if now[-1][1] != "pass":
        return f"{SENT_BACK} (the {now[-1][0]}'s) says {now[-1][1]}"
    fresh = [verdict for who, verdict, _ in every if who == "reviewer"]
    stands_in = fresh and (fresh[-1] == "pass" or fresh.count("revise") > 1) and ("producer", "pass") in now
    if ("reviewer", "pass") not in now and not stands_in:
        return "no fresh eye has passed this picture (the on-model look, --by reviewer; the director's look does not stand for it)"
    return "" if ("director", "pass") in now else DIRECTOR


def owing(build, lot):
    """The views a lot owes its passes on: those its order names, and every other one of its report that a look sent back. (A builder
    draws more stills than the order names, and a fresh eye sees them all: one that goes back is owed too.)"""
    asked, report = order_views(build, lot), build / f"hero-{lot}.json"
    there = [v["view"] for v in json.loads(report.read_text(encoding="utf-8")).get("views") or []] if report.is_file() else []
    return asked + [v for v in there if v not in asked and any(verdict != "pass" for _, verdict, _ in looks(report, v))]


def unlooked(build, lot, others=()):
    """The stills of a lot that its order does not name and that nobody has looked at. The pass asks only for the views the order names:
    these it names (accept.py build), so that the look at the lot is at all of it. (Each character's first still is its accepted drawing.)"""
    report, asked, first = build / f"hero-{lot}.json", order_views(build, lot), {}
    names = [v["view"] for v in json.loads(report.read_text(encoding="utf-8")).get("views") or []] if report.is_file() else []
    for v in names:
        first.setdefault(whose(v, others), v)
    return [v for v in names if v not in asked and v not in first.values() and not looks(report, v)]


def not_seen(build, lot, older=None):
    """Why the new views of a lot cannot be approved yet: [text]. [] for a lot that orders none, or when every one passed.
    older: what says why a report of a state of the kit no longer holds, or "" (lots.too_old)."""
    asked = owing(build, lot)
    if not asked:
        return []
    f = build / f"hero-{lot}.json"
    if not f.is_file():
        return [f"no build/{f.name}: run herocheck.py {build.parent.name} {lot}"]
    got = json.loads(f.read_text(encoding="utf-8"))
    out = [f"the hero check has {got['errors']} errors"] if got.get("errors") else []
    if got.get("measured") is not True:
        out.append(f"build/{f.name} is not of rendered frames (made with --from, or by hand): run herocheck.py again")
    why = older(got.get("rig_sha1")) if older else ""
    if why:
        out.append(f"build/{f.name} is of an older kit ({why}): run herocheck.py again")
    frames = {v["view"]: known_as(v) for v in got.get("views") or []}
    return out + by_reason({v: owed(f, v, frames[v]) if v in frames else "not in the hero check's report: draw it (a row in views.json), and run the check again" for v in asked})


def by_reason(why):
    """{view: what it still needs, or ""} → ["side, back: <the reason they share>", …]."""
    return [f"{', '.join(v for v in why if why[v] == w)}: {w}" for w in dict.fromkeys(why.values()) if w]


def in_pieces(build, lot):
    """[(view, what is loose and why)]: the views a lot shows in pieces on purpose, by its report."""
    f = build / f"hero-{lot}.json"
    got = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    return [(v["view"], v["apart"]) for v in got.get("views") or [] if v.get("apart")]


# ---------------------------------------------------------------- a look: from its begin to its verdict
def looks_begun(build, lot):
    """[what checks/look-<n>/look.json says] of the looks that have begun, oldest first."""
    found = [json.loads(f.read_text(encoding="utf-8")) for f in (build / lot / "checks").glob("look-*/look.json")]
    return sorted(found, key=lambda k: k["look"])


def begin(season, lot, by, named, root):
    """--look: the pictures of the views are set aside as they are at this moment, the drawing they are held against with
    them. Returns (the number of the look, its views), or raises Stop."""
    build = Path(root) / "content" / season / "build"
    report, proof, who = build / f"hero-{lot}.json", build / lot / "proof", looker(by)
    rows = {v["view"]: v for v in json.loads(report.read_text(encoding="utf-8")).get("views") or []}
    others, asked = other_characters(season, root), owing(build, lot)
    base = {}
    for v in rows:
        base.setdefault(whose(v, others), v)                     # the first view of each character: the others are held against it
    if named:
        views = [v for v in rows if v not in known(base.values())] if named == "all" else full_names(named, list(rows))
        lost = [v for v in views if v not in rows]
        if lost or not views:
            raise Stop(f"--views names views of the report ({', '.join(rows)}), or all")
    else:                                                        # what waits for this looker: the director comes after the fresh eye
        need = {v: owed(report, v, known_as(rows[v])) for v in asked if v in rows}
        views = [v for v, why in need.items() if why and (why == DIRECTOR) == (who == "director")
                 and not (why.startswith(SENT_BACK) and not why.endswith("look again"))]
        if not views:
            raise Stop(f"nothing waits for the {who}'s look ({'; '.join(by_reason(need)) or 'every view has its passes'}). --views names the ones to look at all the same")
    beside = [v for v in dict.fromkeys(base[whose(v, others)] for v in views) if v not in views]
    him = main_elements(season, root)[0]
    models = {v: page for v in beside for page, _ in [model_of(season, whose(v, others) or him, root)] if page}
    numbers = [k["look"] for k in looks_begun(build, lot)] + [r["look"] for r in R.load(report) if str(r.get("output") or "").endswith("/" + report.name) and r.get("look")]
    n = 1 + max(numbers, default=0)
    aside = build / lot / "checks" / f"look-{n}"
    pictures = [(proof / f"{v}{end}", want) for v in [*beside, *views] if v not in models for end, want in zip(PROOFS, rows[v].get("files") or [None] * len(PROOFS))]
    for f, want in pictures:
        if not f.is_file() or P.sha1_of(f) != want:
            raise Stop(f"{P.rel(f, root)} is not the picture of the last check: the check is drawing now, or it is an old one. "
                       f"Run it (python3 src/prod/herocheck.py {season} {lot}), let it end, then begin the look")
    aside.mkdir(parents=True)
    for f, _ in pictures:
        shutil.copyfile(f, aside / f.name)
    for v, page in models.items():
        for end in PROOFS:
            shutil.copyfile(page.with_suffix(end), aside / f"{v}{end}")
    (aside / "look.json").write_text(json.dumps({
        "look": n, "for": who, "begun": datetime.datetime.now().isoformat(" ", "minutes"), "beside": beside,
        "views": {v: rows[v]["frame"] for v in views}}, indent=1) + "\n", encoding="utf-8")
    print(f"LOOK {n} hero {', '.join(views)} (for the {who})")
    print(f"  open: {P.rel(aside, root)}/: {' and '.join(f'{v}.jpg' for v in beside) + ' (the drawing to hold them against), then ' if beside else ''}"
          f"<view>.jpg and <view>.shape.jpg of each. They stay as they are, whatever is drawn meanwhile")
    for v in beside:
        said = json.loads(models[v].read_text(encoding="utf-8")) if v in models else {}
        new = not said and not whose(v, others) and first_lot(season, lot, root)
        print(f"  {v}.jpg is " + (f"the drawing the viewer knows: {said['view']} of lot {said['lot']}, {said['season']} ({P.rel(models[v], root)})" if said else
                                  "this lot's own first row, his plain view: he is new, and nobody knows a drawing of him yet (the owner's yes, after the looks, makes it that one)" if new else
                                  f"what this lot's own list draws in its first row: nobody has said which drawing the viewer knows. Look whether it is that one; "
                                  f"then name it, once for all lots: herocheck.py <season> <lot> --known <view> --by producer --note \"<why this one>\""))
    more = [] if named else [v for v in unlooked(build, lot, others) if v not in views]
    if more:                                                     # (a drawer makes more stills than the order names)
        print(f"WARN hero - this look leaves out {P.plural(len(more), 'still')} that the order does not name and nobody has looked at: {', '.join(more)}. "
              f"A look at them too: begin it again with --views {','.join([*views, *more])}")
    for v in views:
        if rows[v].get("apart"):
            print(f"  {v} is in pieces on purpose ({rows[v]['apart']})")
        if rows[v].get("leaves"):
            print(f"  {v} leaves the picture on purpose ({rows[v]['leaves']})")
    print(f"  the verdict: python3 src/prod/herocheck.py {season} {lot} --seen pass|revise --views {','.join(views)} --by {who} --note \"<what was seen>\"")
    return n, views


def known(models):
    """The drawings among them that the viewer knows already: no look is owed on them."""
    return [v for v in models if v == "accepted" or v.endswith("-accepted")]


def full_names(named, views):
    """The views of --views by their full names: another character's may be called as the pages call it, without its ID in front (juggle →
    <its id>-juggle), when only one can be meant."""
    out = []
    for v in (x.strip() for x in named.split(",")):
        whole = [n for n in views if v and n.endswith("-" + v)]
        out += [whole[0] if v not in views and len(whole) == 1 else v] if v else []
    return list(dict.fromkeys(out))


def look_of(build, lot, by, named, number):
    """The look a verdict is about, and its views: (look, [view]), or raises Stop."""
    who, begun = looker(by), looks_begun(build, lot)
    mine = [k for k in begun if k["for"] == who]
    again = f"python3 src/prod/herocheck.py {build.parent.name} {lot} --look --by {who} sets its pictures aside; the looker opens those"
    if number is not None:
        mine = [k for k in mine if k["look"] == number]
        if not mine:
            raise Stop(f"no look {number} of the {who} has begun ({', '.join(str(k['look']) + ' of the ' + k['for'] for k in begun) or 'none has'})")
    if not mine:
        raise Stop(f"no look of the {who} has begun, and a verdict is about pictures that stand still: {again}")
    views = None if named == "all" else full_names(named or "", list(dict.fromkeys(v for k in mine for v in k["views"])))
    fit = [k for k in mine if views is None or views and all(v in k["views"] for v in views)]
    if not fit:
        raise Stop(f"--views names views of one look, or all ({'; '.join('look ' + str(k['look']) + ' holds ' + ', '.join(k['views']) for k in mine)})")
    said = {(r.get("look"), v) for r in R.load(build / f"hero-{lot}.json") if r.get("function") == FUNCTION
            and str(r.get("output") or "").endswith(f"/hero-{lot}.json") and looker(r.get("by")) == who for v in r.get("views") or {}}
    wait = [k for k in fit if any((k["look"], v) not in said for v in views or k["views"])]
    look = (wait or fit)[-1]
    other = [k for k in wait[:-1] if any(look["views"].get(v) != k["views"][v] for v in views or k["views"])]       # another picture of it waits too
    if other:
        both = [str(k["look"]) for k in [*other, look]]
        raise Stop(f"looks {' and '.join(both)} of the {who} hold different pictures of {', '.join(views or ['their views'])}, and each still waits for a word: "
                   f"name the one whose pictures were opened ({' or '.join('--look ' + n for n in both)}). A look that was given up ends when its folder is "
                   f"deleted (build/{lot}/checks/look-<n>/)")
    return look, views or list(look["views"])


def main(argv=None, root=P.ROOT):
    import desk
    with desk.drawn_from():
        return checked(argv, root, desk)


def checked(argv, root, desk):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("season")
    ap.add_argument("lot")
    ap.add_argument("--look", nargs="?", const=0, type=int, metavar="<n>", help="begin a look: set its pictures aside; with --seen: the number of the look the verdict is about")
    ap.add_argument("--seen", choices=("pass", "revise"))
    ap.add_argument("--views")
    ap.add_argument("--by")
    ap.add_argument("--note")
    ap.add_argument("--known", metavar="<view>", help="this view is the drawing the viewer knows from now on, for the looks of every lot")
    ap.add_argument("--from", dest="saved")
    ap.add_argument("--desk", action="store_true", help="draw with the lot's desk laid over the kit (desk.py)")
    a = ap.parse_args(argv)
    build = Path(root) / "content" / a.season / "build"
    report = build / f"hero-{a.lot}.json"

    def stop(msg):
        print(f"ERROR hero - {msg}")
        print(json.dumps({"errors": 1, "views": 0, "seen": 0}))
        return 1
    asked = order_views(build, a.lot)
    if a.known:
        if a.seen or a.look is not None or looker(a.by) != "producer" or not WV.sentence(a.note or ""):
            return stop('--known stands alone, with --by producer and a --note that says in a sentence why this drawing is the one the viewer knows')
        try:
            him, page = name_model(a.season, a.lot, a.known, a.by.strip(), a.note.strip(), root, a.saved)
        except (Stop, K.KitError, P.ComponentError, OSError, KeyError, ValueError, IndexError) as e:
            return stop(e)
        print(f"KNOWN hero {him}: {a.known} of lot {a.lot} is the drawing the viewer knows ({P.rel(page, root)}): every look gets it beside the new views")
        print(json.dumps({"errors": 0, "character": him, "view": a.known}))
        return 0
    if a.seen or a.look is not None:
        if not report.is_file():
            return stop(f"no build/{report.name}: run the check first, then look at its frames")
        if looker(a.by) not in LOOKERS:
            return stop(f"--by says who looks: {', '.join(LOOKERS)} (and who that is: reviewer/<model>). The one who drew him does not pass him")
        try:
            if not a.seen:
                if a.look:
                    return stop("--look <n> goes with --seen; --look alone begins a new look")
                n, views = begin(a.season, a.lot, a.by, a.views, root)
                print(json.dumps({"errors": 0, "look": n, "views": len(views)}))
                return 0
            look, views = look_of(build, a.lot, a.by, a.views, a.look or None)
        except (Stop, OSError, ValueError) as e:
            return stop(e)
        if not WV.sentence(a.note or ""):
            return stop('--note says what was seen on the large frames, in a sentence: a pass is a look, not a word')
        R.add(report, FUNCTION, a.by.strip(), a.seen, a.note.strip(), root, look=look["look"], views={v: look["views"][v] for v in views})
        print(f"{a.seen.upper()} hero {', '.join(views)} (look {look['look']}, by {a.by.strip()})")
        frames = {v["view"]: known_as(v) for v in json.loads(report.read_text(encoding="utf-8")).get("views") or []}
        asked = owing(build, a.lot)                              # (this very word may have sent one back that the order does not name)
        left = {v: owed(report, v, frames.get(v)) for v in asked}
        for line in by_reason(left):
            print(f"next: {line}")
        print(json.dumps({"errors": 0, "views": len(views), "look": look["look"], "still_open": [v for v in asked if left[v]]}))
        return 0
    try:
        kit = K.of_season(a.season, root)
        if a.desk:
            desk.sit(f"{a.season}/{a.lot}", root)
        elif not a.saved:
            desk.still(kit, root)
        mark = K.rig_sha1(kit, root)
        others = other_characters(a.season, root)
        page, d, rows, lost = read_views(build, a.lot, asked, root, others)
        if lost:                                                              # an order grows while its lot is at work: the others are looked at meanwhile
            print(f"WARN hero - ordered, and not drawn yet: {', '.join(lost)} (no row in {P.rel(page, root)}): the lot passes only when they stand; a look at the others can begin")
        brand = K.path(kit, "rig", root) / "brand.js"
        if a.lot == "hero" and brand.is_file() and not re.search(r"\bwholeLines:\s*true\b", brand.read_text(encoding="utf-8")):
            print(f"WARN hero - {P.rel(brand, root)} does not say wholeLines: true: a long outline may stop halfway (a new kit starts with it; src/anim/ANIMATION_GUIDE.md, Painting)")
        proof = build / a.lot / "proof"
        proof.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=proof) as tmp:
            src = Path(a.saved) if a.saved else Path(tmp)
            if not a.saved:
                render(a.season, kit, d, rows, src, root)
            out, errors, base, first = [], 0, {}, {}                          # base, first: of each character's first view
            for who in {whose(r["view"], others) for r in rows}:
                _, known_one = model_of(a.season, who or main_elements(a.season, root)[0], root)
                if known_one.get("head") and known_one.get("body"):
                    base[who] = (known_one["head"], known_one["body"], "the known drawing")
            for r in rows:
                v, said, who = r["view"], str(r.get("apart") or "").strip("- "), whose(r["view"], others)
                frame, m = PC.pixels(src / f"{v}.png"), shape_of(src / f"{v}.shape.png")
                got = {"view": v, "at": r["at"], "frame": PC.pixel_hash(frame)}
                out.append(got)
                things = {name: shape_of(src / f"{v}.with{n}.png") for n, name in enumerate(r.get("with") or [])}
                gone = [name for name, there in things.items() if not there.any()]
                if gone:
                    print(f'ERROR hero V1 {v}: nothing of {", ".join(gone)} ("with") is on the frame at {r["at"]:g} (is that the name the probe knows it by there?)')
                    errors += 1
                for end, a_picture in zip(PROOFS, (frame, np.where(np.any([m, *things.values()], axis=0), 0, 255).astype(np.uint8))):
                    PC.save(a_picture, proof / f"{v}{end}")
                got["files"] = [P.sha1_of(proof / f"{v}{end}") for end in PROOFS]           # a look begins only on these
                if not m.any():
                    print(f"ERROR hero V1 {v}: nothing of {r['actor']} is on the frame at {r['at']:g} (is that the name the probe knows him by there? A see-through "
                          "part, like the glass of his spectacles, counts only when its own paint call says `body: true`)")
                    errors += 1
                    continue
                x0, y0, x1, y1 = box(m)
                tall = got["tall"] = y1 - y0 + 1
                model = first.setdefault(who, (tall, r["scale"]))
                at_edge = [e for e, there in zip(EDGES, (x0 <= 0, x1 >= m.shape[1] - 1, y0 <= 0, y1 >= m.shape[0] - 1)) if there]
                may, out_there, unsaid = leaves(r)
                cut = [e for e in at_edge if e not in may]
                long_side = max(tall, x1 - x0 + 1)                       # lying down he is long, not tall
                bad = (f"only {long_side} px long: a proof frame shows him large ({TALL} px or more)" if long_side < TALL else unsaid if unsaid else
                       f"cut by the frame's {' and '.join(cut)} edge" + ("" if may else ' (a view that leaves the picture on purpose says so in its row: "leaves")') if cut else None)
                errors += bool(bad)
                if may and at_edge and not bad:
                    got["leaves"] = out_there
                print(f"{'ERROR' if bad else 'OK'} hero V1 {v}: " + (bad or (f"{tall} px tall; it leaves the picture on purpose, {out_there}" if got.get("leaves") else f"whole, {tall} px tall")))
                thin = max(2, round(THIN * model[0] * r["scale"] / model[1]))
                parts = pieces(m, thin)
                got["pieces"], loose = len(parts), parts[1:]
                if loose and said:
                    got["apart"] = said
                got["loose"] = [{"share": s, "box": b} for s, b in loose]
                if len(parts) <= 1:
                    print(f"OK hero V2 {v}: one body")
                else:
                    named = WV.sentence(said)
                    errors += not named
                    where = "; ".join(f"{s * 100:.1f} % of him at x {b[0]}-{b[2]}, y {b[1]}-{b[3]}" for s, b in loose[:5])
                    print(f"{'OK' if named else 'ERROR'} hero V2 {v}: he falls into {len(parts)} pieces when his outline is taken away ({where})"
                          + (f"; on purpose: {said}" if named else f'; "apart" says "{said}": a sentence says what is loose, and why' if said else
                             ": a part that only touches him, or does not, is not joined"))
                h = src / f"{v}.head.png"
                if h.is_file():
                    head, body = sizes(m, shape_of(h), r["scale"])
                    h0, b0, name = base.setdefault(who, (head, body, v))
                    got["head"], got["body"] = round(head), round(body)
                    if head and h0 and b0:
                        got["head_pct"], got["body_pct"] = round(100 * head / h0), round(100 * body / b0)
                        its, of = ("its" if who else "his"), ("the accepted view's" if name == "accepted" else f"{name}'s")
                        print(f"OK hero size {v}: {its} head is {got['head_pct']} % and {its} body {got['body_pct']} % of {of} (for the eye: no limit)")
    except (Stop, K.KitError, OSError, ValueError) as e:
        return stop(e)
    before = json.loads(report.read_text(encoding="utf-8")).get("views") or [] if report.is_file() else []
    for v, same in look_alike(build, a.lot, out, {x["view"]: x for x in before}).items():
        if same:
            next(x for x in out if x["view"] == v)["same"] = same
    since = None if a.desk or a.saved else K.gone_on(kit, mark, root)
    if since:
        print(since)
    names = [v["view"] for v in out]
    rec = {"check": "herocheck", "id": a.season, "lot": a.lot, "rig_sha1": mark, "views_hash": R.file_hash(page),
           "measured": not a.saved, "errors": errors, "views": out}
    report.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for line in LO.other_marks(build, a.lot, mark, K.rig_sha1(kit, root, live=True)):
        print(line)
    asked = [v for v in owing(build, a.lot) if v in names]
    why = {v: owed(report, v, next(known_as(x) for x in out if x["view"] == v)) for v in asked}
    left, story = [v for v in asked if why[v] and why[v] != DIRECTOR], [v for v in asked if why[v] == DIRECTOR]
    begins = f"python3 src/prod/herocheck.py {a.season} {a.lot} --look --by"
    if left:
        print(f"next: the on-model look at {', '.join(left)} (plan/production/hero-drawing.md §5): {begins} reviewer sets the large frames aside for it"
              + "".join(f"; tell the reviewer that {v['view']} is in pieces on purpose ({v['apart']})" for v in out if v.get("apart"))
              + "".join(f"; {v['view']} leaves the picture on purpose ({v['leaves']})" for v in out if v.get("leaves")))
    if story:
        print(f"{'then' if left else 'next'}: the director's look at {', '.join(story)}: does each read in the story (hero-drawing.md §6)? {begins} director")
    print(json.dumps({"errors": errors, "views": len(names), "seen": len(asked) - len(left) - len(story)}))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
