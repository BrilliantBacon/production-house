"""kitlib.py: the kit of a season, the one place where Video production finds its drawing files. A library.

A kit is one brand built in one style (components/kits/<kit>/kit.md): its header names the folder of the drawing code,
the manual, the asset register, the model sheet, the caption styles, the fonts and the sounds. No production program
names such a file by itself.

Which kit:
- a season with an order page (input/<season_id>.md): the kit its order names;
- a season made before the order page existed, or a render that names a brand and no season (a model loop): the brand's
  one kit; when a brand has several kits (a second style), the one with "for_seasons_without_an_order": true.
A kit belongs to one brand: no program reaches another brand's kit through it (plan/operating-new-series.md).
"""
import hashlib
import re
from pathlib import Path

import orderlib as O
import prodlib as P
import projectlib as PL

SEASON_RE = re.compile(r"^([a-z]{2,4}-s[0-9]+)")
PATHS = ("rig", "manual", "register")                        # what every kit card must name


class KitError(Exception):
    pass


def season_of(any_id):
    """'ab-s03e001-short-v1' -> 'ab-s03'; None when the ID has no season."""
    m = SEASON_RE.match(str(any_id or ""))
    return m.group(1) if m else None


def load(kit_id, root=P.ROOT):
    """The header of a kit card, by the kit's ID ('ab-painted-2d' or 'ab-painted-2d@1.0')."""
    cid = str(kit_id).split("@")[0]
    try:
        h, path = P.load_component("kit", cid, root)
    except P.ComponentError as e:
        raise KitError(str(e)) from None
    lost = [k for k in PATHS + ("brand", "style") if not h.get(k)]
    if lost:
        raise KitError(f"{P.rel(path, root)} names no {', '.join(lost)}")
    for key, value in h.items():                         # every path the card names stays inside the project
        for one in (value.values() if isinstance(value, dict) else [value]):
            if isinstance(one, str) and "/" in one and key not in ("name", "what"):
                inside(one, root)
    return h


def of_brand(brand, root=P.ROOT):
    """The kit of a brand where no order names one: its only kit, or, of several, the one marked for it."""
    cards = []
    for card in sorted((Path(root) / "components/kits").glob("*/kit.md")):
        h, problem = P.read_header(card)
        if not problem and h.get("brand") == brand:
            cards.append(h)
    marked = [h["id"] for h in cards if h.get("for_seasons_without_an_order") is True]
    found = marked if marked or len(cards) != 1 else [cards[0]["id"]]       # a brand's one kit needs no mark
    if len(found) != 1:
        raise KitError(f"the brand {brand!r} has {len(cards) or 'no'} kit card{'s' if len(cards) != 1 else ''} "
                       f"(components/kits/<kit>/kit.md)" + (f", and {len(marked) or 'none'} of them with "
                       f"\"for_seasons_without_an_order\": true" if cards else ""))
    return load(found[0], root)


def find(name, root=P.ROOT):
    """A kit by its own ID, or by its brand's ID."""
    cid = str(name).split("@")[0]
    return load(cid, root) if (Path(root) / "components/kits" / cid).is_dir() else of_brand(cid, root)


def of_season(any_id, root=P.ROOT):
    """The kit of the season an ID belongs to (a season, an episode, a storyboard or a piece)."""
    sid = season_of(any_id)
    if sid is None:
        raise KitError(f"{any_id!r} names no season")
    if O.path_of(sid, root).is_file():
        h, problem = O.read(sid, root)
        kid = O.id_of(O.value(h, "video_production", "kit")) if h else None
        if problem or not kid:
            raise KitError(problem or f"the order of {sid} names no kit (input/{sid}.md)")
        return load(kid, root)
    return of_brand(sid.split("-")[0], root)


def inside(text, root=P.ROOT):
    """The full path of a file or folder a kit card names: it stays inside the project (no '..', no absolute path, no
    link that leads out). A card that names anything else is refused: through it a program of one series would read,
    or write, another series' kit."""
    try:
        return PL.inside(root, text)
    except PL.ProjectError as e:
        raise KitError(f"the kit card names {e}") from None


def path(kit, key, root=P.ROOT):
    """A file or folder the kit card names, as a full path; None when the card does not name it."""
    return inside(kit[key], root) if kit.get(key) else None


def caption_style_file(kit, fmt, root=P.ROOT):
    """The caption style file of a format, as a full path; None when the card names none for it."""
    name = (kit.get("caption_style_files") or {}).get(fmt)
    return inside(name, root) if name else None


def card(kit, root=P.ROOT):
    return P.component_path("kit", kit["id"], root)


def ref(kit):
    return f"{kit['id']}@{kit['version']}"


def style_of(kit, root=P.ROOT):
    try:
        return P.load_component("style", kit["style"], root)[0]
    except P.ComponentError as e:
        raise KitError(str(e)) from None


DESK = None        # a lot's desk (desk.py): the folder this program draws from instead of the project; None: the project


def rig_sha1(kit, root=P.ROOT, live=False):
    """One hash of a kit's drawing code: every .js file of its rig folder (name and bytes); of the desk's, at a desk (live: the project's all the same)."""
    h = hashlib.sha1()
    for f in sorted(path(kit, "rig", root if live else DESK or root).glob("*.js")):
        h.update(f.name.encode("utf-8") + b"\0" + f.read_bytes())
    return h.hexdigest()[:12]


def made_with(kit, root=P.ROOT):
    """One hash of all that a finished film takes from a kit: its drawing code, its letters, its sounds and its caption styles; none of its pages, and not the
    kept pictures beside the code."""
    files = [f for key, some in (("rig", "*.js"), ("fonts", "*"), ("sound", "*")) if kit.get(key) for f in path(kit, key, root).rglob(some)]
    files += [inside(name, root) for name in (kit.get("caption_style_files") or {}).values()]
    h = hashlib.sha1()
    for f in sorted({f for f in files if f.is_file() and f.suffix not in (".md", ".pyc")}):
        h.update(f.name.encode("utf-8") + b"\0" + f.read_bytes())
    return h.hexdigest()[:12]


def gone_on(kit, mark, root=P.ROOT):
    """What a check of the kit itself says when others handed in while it drew (mark: rig_sha1 when it began), or None. It drew from a copy
    (desk.py, still), so it saw one state and holds for that one."""
    now = rig_sha1(kit, root, live=True)
    return None if now == mark else (f"NOTE kit {kit['id']}: others handed in while this check drew ({mark}, now {now}). It drew from a copy and holds for the "
                                     "first; it counts for the lot's pass until somebody hands in a file this lot has made (lots.py, too_old)")
