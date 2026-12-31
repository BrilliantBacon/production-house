#!/usr/bin/env python3
"""assets.py: the asset register of a kit: what Video production has built, and under which drawing names
(plan/production/video-production.md, function VP9 register_assets).

usage:
    python3 src/prod/assets.py list [--kit <id>] [--state built|retired]
    python3 src/prod/assets.py set <element_id> built --built-as "<drawing names>" --why "<reason>" [--since <season_id>]
    python3 src/prod/assets.py set <element_id> retired --why "<reason>" [--kit <id>]
    python3 src/prod/assets.py register <season_id> <lot>          (function VP9: a whole approved build lot)
    python3 src/prod/assets.py retire <season_id> <lot>[/<thing>] … --by-lot <new lot> … --why "<reason>" | … --both --why … | … --undo --why …
    python3 src/prod/assets.py parts <season_id>                   (the parts a storyboard's claim may name)

The register is the file the kit card names (components/kits/<kit>/kit.md "register"), and only this program writes it. It is Video production's
file: one row per element that is drawn, joined to the story canon (components/brands/<brand>/elements.md, the Story
writer's) by the element ID. The Story writer never reads it: a story may ask for anything, and production says what
it costs at the breakdown (src/prod/breakdown.py).

`set` is the correction by hand (a wrong name, a retired asset): it needs --why, and leaves a record beside the
register (records.jsonl), so a row that did not come from an approved build can be told
apart. `set … built` adds the row when the register does not have it yet. With --since it checks that the season's
movie script names the element in its cast (so a typing mistake cannot enter the register).

`register` is how a build enters the register. It needs the director's pass on the lot's build report
(content/<season_id>/build/report-<lot>.md; `VP8 approve_build`, src/prod/accept.py) on the report as it is now. Then:
- every row of the report's "Built" table (| ID | Built as | Proof |) is held to the lot's build order
  (build/order-<lot>.md): an ID of the order's "elements" becomes a built asset, since this season; an ID of its
  "helpers" (the home layout, a signature, a scene helper, a move of the hero: not in the script) is left out of the
  register, and the manual holds it. An ID that is in neither list, or an ordered ID that is missing from the table,
  is an error, and then nothing is written;
- the report's "For the manual" text is added to the kit's manual, under "Season builds", word for word; a lot
  that is built again (a mend after a later look) has its block replaced by the new text;
- the kit's minor version goes up once per season's build, with a changelog line in the kit card. The brand (who he
  is) does not change when something new is drawn;
- a record `VP9 register_assets` on the build report says the lot is registered (src/pipeline.py reads it);
- what the lot's order says it draws again ("replaces": a whole lot, or things of one) is retired, as below. A lot that two
  orders replace waits for both.
Running it twice changes nothing the second time.

`retire` says that a lot, or single things of it (`<lot>/<thing>`), were drawn again by newer lots that have passed and are
registered. It is for orders that do not say it themselves and must not be edited any more. From then on the old drawing
counts for no program (src/prod/lots.py is the one answer): its part of the manual becomes one line that says where the text
went (its build report has it, word for word), its kept pictures are not drawn, the parts that only it had are not built. Its
calls stay in the kit's code, for the videos made with them. It leaves a record on the old lot's order (`VP9 retire_lot`), and
names what is left for you: a row of the register that still has the old names, a framing nobody measured again. --undo takes
it back, with a reason too. --both is the other answer to the same question (`breakdown.py --orders` asks it of every lot that a
later one made again): the old lot goes on counting beside the new one, and nobody asks again (record `VP9 both_count`).

`parts` only reads: the parts of the kit's built things that a storyboard's "Must be seen" claim may name, each with what it
covers (its size, and its share of the whole thing) and the most of it that ever shows on its model sheet. The numbers are
the handles check's (kitcheck.py, VP7). sbcheck.py holds the claims to them.

Output: one line per finding, 'ERROR|WARN|INFO <check> <id> <message>'; the last line is a JSON summary.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import shutil                            # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import renderlib                         # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import scriptlib as SL                   # noqa: E402
import waive as WV                       # noqa: E402

HEADING = "The assets"
COLS = ["ID", "State", "Built as", "Since"]
STATES = ("built", "retired")
APPROVE_BUILD = "VP8 approve_build"
REGISTER = LO.REGISTER
MANUAL_HEADING = "## 10. Season builds"


def register_path(kit, root=P.ROOT):
    """The register of a kit (its header, from kitlib)."""
    return K.path(kit, "register", root)


def rows(kit, root=P.ROOT):
    """The register's rows as dicts; [] when the file or the table is missing."""
    path = register_path(kit, root)
    if not path.is_file():
        return []
    try:
        out = H.table(path, HEADING, strict=True)
    except ValueError:
        return []
    for r in out:
        r["ID"] = r["ID"].strip().strip("`").strip()
    return out


def built(kit, root=P.ROOT):
    """{element ID: its drawing names} of everything that is built."""
    return {r["ID"]: r.get("Built as", "") for r in rows(kit, root) if r.get("State", "").strip() == "built"}


def names(kit, root=P.ROOT):
    """The element IDs a storyboard's claim may name: everything that is built."""
    return set(built(kit, root))


# ---------- the names of the kit: what a storyboard's claims and calls may say ----------
# A name a drawing file gives to the others (a function or a table at the top level; `window.heroBack = …`, or
# `Object.assign(window, { heroBack, heroSide })`, which a file with its own closed block uses), a sound of the palette, and a word in quotes or a key: a place,
# a framing, a pose, a part ('window-top', wood: …). STEM: the start of part names that the code puts together
# ('hero-swim.hand-' + n).
DEF_RE = re.compile(r"^(?:(?:async )?(?:function\*?|const|let|var) +|[ \t]*(?:window|globalThis)\.(?=[\w$]+ *=[^=]))([A-Za-z_$][\w$]*)", re.M)
GIVE_RE = re.compile(r"^([ \t]*)Object\.assign\( *(?:window|globalThis) *, *\{([^{}]*)\} *\)", re.M)
SOUND_RE = re.compile(r"^\s*def +(\w+)", re.M)
WORD_RE = re.compile(r"""(['"`])([A-Za-z_$][\w$.-]*)\1""")
KEY_RE = re.compile(r"(?:^|[{,(\s])([A-Za-z_$][\w$]*)\s*:(?!:)")
STEM_RE = re.compile(r"""['"`]([a-z][a-z0-9-]*\.[\w-]+)(?:['"`]\s*\+|\$\{)""")
NAME_RE = re.compile(r"(?:(?<![\w$.])|(?<=\.\.\.))[A-Za-z_$][\w$]*")
CALL_RE = re.compile(r"^(?:Object\.assign\( *([A-Za-z_$][\w$]*) *,|([A-Za-z_$][\w$]*)\()", re.M)        # a statement that hands words on: addPlaces({ … }), Object.assign(PLACES, { … })
QUIET_RE = re.compile(r"//[^\n]*|/\*.*?\*/|'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"", re.S)    # a comment, or a string that may hold "//"
STEPS = 3


def tops_of(text):
    """Of one drawing file: [(where its code begins, a name, does the file give it to the others?)], in order. A closed block that
    hands its names out in one go (GIVE_RE) makes them in its own lines: the code of each begins there, and the block's helpers
    stand between them, for the words that a call takes may be theirs."""
    out = {(m.start(), m.group(1), True) for m in DEF_RE.finditer(text)}
    for g in GIVE_RE.finditer(text):
        made = {m.group(1): m.start() for m in re.finditer(rf"^{g.group(1)}(?:async )?(?:function\*?|const|let|var) +([A-Za-z_$][\w$]*)", text, re.M)}
        gives = [[*(x.strip() for x in pair.split(":")), pair.strip()][:2] for pair in g.group(2).split(",") if pair.strip()]      # (`a: b`, or `a` alone)
        out |= {(at, name, name in {n for n, _ in gives}) for name, at in made.items()} if g.group(1) else set()
        out |= {(made.get(of, g.start()), name, True) for name, of in gives if name not in made}
    return sorted(out)


def given(text):
    """The names a drawing file gives to the others."""
    return [name for _, name, gives in tops_of(text) if gives]


class Names:
    """What a kit's code knows by name. It is read from the code itself (the kit's drawing files, the engine's, the kit's
    sounds): that is what a maker's call runs, and the manual is a copy of it in words, made by hand."""

    def __init__(self, kit, root=P.ROOT):
        rig, anim = sorted(K.path(kit, "rig", root).glob("*.js")), renderlib.ANIM
        self.reads = bool(rig)                                       # False: another engine's kit, whose files are not read here
        self.code, self._words, self.own, handed = {}, {}, set(), []   # own: the names the kit's files give (the others are the engine's)
        for f in rig + sorted((anim / "src").glob("*.js")):
            text = QUIET_RE.sub(lambda m: " " if m.group(0)[0] == "/" else m.group(0), f.read_text(encoding="utf-8"))
            tops = tops_of(text)
            self.own |= {name for _, name, gives in tops if gives} if f in rig else set()
            for at, name, _ in tops:
                self.code[name] = self.code.get(name, "") + "\n" + text[at:next((b for b, *_ in tops if b > at), len(text))]
            starts = [m.start() for m in re.finditer(r"^[^\s})\]]", text, re.M)]
            handed += [(m.group(1) or m.group(2), text[m.start():next((b for b in starts if b > m.start()), len(text))]) for m in CALL_RE.finditer(text)]
        # what a statement hands to a function or a table of the kit counts there, and in the tables that function writes into: a file of one film
        # that only says "these places too" gives no name of its own, and nobody would know its places
        for name, text in handed:
            into = {n for n in NAME_RE.findall(self.code.get(name, "")) if re.match(r"\s*(?:const|let|var)\b", self.code.get(n, ""))}
            for n in {name, *into} & set(self.code):
                self.code[n] += "\n" + text
        sound = K.path(kit, "sound", root)
        self.sounds = {name for f in [*(sorted(sound.glob("*.py")) if sound else []), *sorted((anim / "audio").glob("*.py"))]
                       for name in SOUND_RE.findall(f.read_text(encoding="utf-8"))}
        self.used = {m for code in self.code.values() for m in re.findall(r"([A-Za-z_$][\w$]*)\(", code)}
        self.stems = {m for code in self.code.values() for m in STEM_RE.findall(code)}
        here, old = measured_parts(kit, root)
        calls = old_calls(root) if old else set()
        self.gone = {part for part in old if not self.still_drawn(part, here, calls)}

    def words(self, name):
        """The words that stand in the code of one function or table."""
        if name not in self._words:
            code = self.code.get(name, "")
            self._words[name] = {w for _, w in WORD_RE.findall(code)} | set(KEY_RE.findall(code))
        return self._words[name]

    def all(self):
        return set().union(*(self.words(name) for name in self.code))

    def reach(self, name, steps=STEPS):
        """The words a call of this function can mean: the ones in its own code and in what that code uses, `steps` steps on
        (a right name is at most 3 steps away; the framings of another season's scene kit begin at 4)."""
        seen, edge = {name}, {name}
        for _ in range(steps):
            edge = {n for e in edge for n in NAME_RE.findall(self.code.get(e, "")) if n in self.code} - seen
            seen |= edge
        return set().union(*(self.words(n) for n in seen))

    def takes(self, name, word):
        """True when a call of this function can mean this word: it knows it, or puts it together ('glass-' + n)."""
        reach = self.reach(name)
        numbered = re.match(r"(.*?)[0-9]+$", word)
        return word in reach or bool(numbered and numbered.group(1) in reach)

    def knows(self, word):
        return word in self.all()

    def has(self, name):
        """True for a function of the kit, the engine or the sounds, and for one the kit's own code calls (the canvas's)."""
        return name in self.code or name in self.sounds or name in self.used

    def has_part(self, part):
        """True when the code tags a drawing by this name: whole, put together from a stem ('hero-swim.hand-' + n), or a
        name with a number ('boats.b7' where the code says 'boats.b')."""
        words = self.all()
        numbered = re.match(r"(.*[a-z-])[0-9]+(?:\.[a-z-]+)?$", part)
        return part not in self.gone and (not self.reads or part in words or bool(numbered and numbered.group(1) in words)
                                          or any(part.startswith(s) for s in self.stems))

    def parts(self, thing):
        return {w for w in self.all() if w.startswith(thing + ".") and w[-1] not in ".-" and w not in self.stems} - self.gone

    def still_drawn(self, part, here, old):
        """Of a part that only a replaced drawing measured: does the rest of the code draw it too? (old: the calls of the replaced
        drawings, which may stand in the code for the videos made with them; here: the parts that the lots in force measured.)
        It does when a function names it, whole or in two halves ('hero-swim.' + n, and 'hand-l'). A name the code puts together
        ('fence.bar-' + i) may be it: it is not, when the new lot measured two or more of that row and left this one out."""
        code, (thing, _, rest) = [n for n in self.code if n not in old], part.partition(".")
        for words in map(self.words, code):
            if part in words or rest and thing + "." in words and rest in words:
                return True
        numbered = re.match(r"(.*[a-z-])[0-9]+(?:\.[a-z-]+)?$", part)
        starts = {s for n in code for s in STEM_RE.findall(self.code[n]) if part.startswith(s)}
        starts |= {numbered.group(1)} if numbered and any(numbered.group(1) in self.words(n) for n in code) else set()
        return bool(starts) and sum(p.startswith(tuple(starts)) for p in here) < 2


def number(season):
    return int(season.rsplit("s", 1)[1])


def measured(kit, root=P.ROOT):
    """Every part that a build of this kit proved (the handles reports: kitcheck.py, VP7), season by season: (the season, the lot,
    the part, what the report keeps of it, and the record that says this drawing is replaced, or None)."""
    files = [f for f in (Path(root) / "content").glob("*/build/handles-*.json") if K.season_of(f.parent.parent.name) == f.parent.parent.name]
    for f in sorted(files, key=lambda f: (number(f.parent.parent.name), f.name)):
        try:
            got = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if got.get("kit") != kit["id"]:
            continue
        lot = f.name[len("handles-"):-5]
        gone = LO.retired(f.parent, lot)
        for r in got.get("results") or []:
            if r.get("check") == "K1" and r.get("ok"):
                yield (f.parent.parent.name, lot, r["part"], (got.get("parts") or {}).get(r["part"]) or {}, gone.get(None) or gone.get(r.get("id")))


def measured_parts(kit, root=P.ROOT):
    """(the parts that a lot in force measured, the parts that only a replaced drawing did)."""
    here, old = set(), set()
    for _, _, part, _, rec in measured(kit, root):
        (old if rec else here).add(part)
    return here, old - here


def owners(built_rows):
    """{a call: the thing it belongs to}, from a report's "Built" table: a cell names its own calls first, and may name another
    thing's further on ("windmill, at the barn's roofAt")."""
    first = {}
    for r in built_rows:
        for i, word in enumerate(NAME_RE.findall(r.get("Built as") or "")):
            if word not in first or i < first[word][0]:
                first[word] = (i, (r.get("ID") or "").strip().strip("`"))
    return {word: thing for word, (_, thing) in first.items()}


def old_calls(root=P.ROOT):
    """The calls that only the replaced drawings have, by the "Built" tables of every lot in the project."""
    here, old = set(), set()
    for f in sorted((Path(root) / "content").glob("*/build/report-*.md")):
        lot = f.name[len("report-"):-3]
        gone = LO.retired(f.parent, lot)
        for word, thing in owners(built_rows_of(f.parent, lot)).items():
            (old if None in gone or thing in gone else here).add(word)
    return old - here


def proved(any_id, kit, root=P.ROOT):
    """{part: what its build proved}: the parts the handles reports name (kitcheck.py, VP7), of the season's own lots and of
    the seasons before it in the same kit, without the drawings a newer lot replaced (lots.py). "lot": where it was built;
    and, when the report keeps them (its "parts"), "size": [w, h] in px at rest, "of": the size of the whole thing on the same
    frame, and "seen": the largest share of it that shows on any panel of its model sheet. Of two seasons that measured a part
    the later one counts; of two lots of a season (the hero's front and his back), the one that shows more of it. A thing whose
    new lot proved no part of it is there by its own name, "unmeasured": its old parts are not."""
    out, gone, sid = {}, {}, K.season_of(any_id)
    for home, lot, part, info, rec in measured(kit, root):
        if home.split("-")[0] != sid.split("-")[0] or number(home) > number(sid):
            continue
        have = out.get(part, {"lot": ""})
        if rec:
            gone[part.split(".")[0]] = {"lot": f"{home}, {LO.by(rec)}", "unmeasured": True}
        elif not have["lot"].startswith(home + ",") or (info.get("seen") or 0) >= (have.get("seen") or 0):
            out[part] = {"lot": f"{home}, lot {lot}", **info}
    alive, have = {p.split(".")[0] for p in out}, built(kit, root) if gone else {}
    return {**out, **{thing: info for thing, info in gone.items() if thing not in alive and thing in have}}


def _row(cells):
    return "| " + " | ".join(str(c).replace("|", "/").strip() for c in cells) + " |"


def kit_of(args, rep, root=P.ROOT):
    """The kit a command works on: --kit; else the season's (register, --since); else the only kit there is."""
    try:
        if getattr(args, "kit", None):
            return K.find(args.kit, root)
        season = getattr(args, "season", None) or getattr(args, "since", None)
        if season:
            return K.of_season(season, root)
        cards = sorted((Path(root) / "components/kits").glob("*/kit.md"))
        if len(cards) == 1:
            return K.load(cards[0].parent.name, root)
    except K.KitError as e:
        P.die(rep, "kit", "-", str(e))
    P.die(rep, "kit", "-", f"{len(cards)} kits: say which one with --kit <kit_id>")


def cmd_set(args, rep, quiet=False):
    kit = kit_of(args, rep)
    path = register_path(kit)
    if not path.is_file():
        P.die(rep, "register", kit["id"], f"no asset register {P.rel(path)}")
    if args.state == "built" and not args.built_as:
        P.die(rep, "args", args.element, 'a built asset needs --built-as "<its drawing names>"')
    if not quiet and not (getattr(args, "why", None) or "").strip():
        P.die(rep, "args", args.element, 'a change by hand needs --why "<reason>": a build enters the register through '
                                         '`assets.py register <season> <lot>`, after the director\'s pass')
    if args.since:
        s = SL.read_script(args.since)
        if s is None:
            P.die(rep, "since", args.since, "the season has no movie script")
        if args.element not in [r["ID"].strip().strip("`") for r in s["cast"]]:
            P.die(rep, "since", args.element, f"the script of {args.since} does not name this element in its cast")
    lines = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    i = next((k for k, l in enumerate(lines) if l.startswith("#") and H._title(l) == HEADING.lower()), None)
    if i is None:
        P.die(rep, "register", kit["id"], f'{P.rel(path)} has no heading "{HEADING}"')
    k = i + 1
    while k < len(lines) and not lines[k].startswith("|"):
        k += 1
    start = end = k + 2
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    where = {H._cells(lines[n])[0].strip("`"): n for n in range(start, end)}
    if args.element in where:
        cells = H._cells(lines[where[args.element]])
        old = cells[1]
        cells[1] = args.state
        if args.built_as:
            cells[2] = args.built_as
        lines[where[args.element]] = _row(cells)
        note = f"`{args.element}` {old} → {args.state}"
    elif args.state == "built":
        lines[end:end] = [_row([args.element, "built", args.built_as, args.since or "—"])]
        note = f"`{args.element}` built"
    else:
        P.die(rep, "id", args.element, "no such asset in the register")
    if args.built_as:
        note += f" (built as {args.built_as})"
    if not any(l.strip().lower() == "## changelog" for l in lines):
        lines += ["", "## Changelog"]
    while lines and not lines[-1].strip():
        lines.pop()
    lines.append(f"- {args.date}: {note}.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    rep.info("set", args.element, note)
    if not quiet:
        R.add(path, REGISTER, "producer", "pass", f"by hand: {note}: {args.why.strip()}", date=args.date, element=args.element)
        print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "kit": kit["id"], "element": args.element, "state": args.state}))
    return 0


FRAMING_KEYS = ("canvas", "framings", "canvas_16x9", "framings_16x9", "bands_basis", "frame0_iris_basis", "framings_16x9_basis")


def read_built(report):
    """The rows of a build report's "Built" table. ValueError in plain words when it is missing or cannot be read. Asked before the
    pass too (accept.py build): a report that has to be mended after its pass has none any more."""
    try:
        return H.table(report, "Built", strict=True)
    except ValueError as e:
        raise ValueError(f'the report\'s "Built" table is missing or doesn\'t parse: {e}') from None


def built_wrong(rows_, order, oh, script=None):
    """What the registration cannot take of a "Built" table, held to the lot's build order (its header: oh): (the thing or None, the
    words), or None. script: the season's movie script; without it nothing is held to the cast."""
    elements, helpers = set(oh.get("elements") or []), set(oh.get("helpers") or [])
    cast = {r["ID"].strip().strip("`") for r in script["cast"]} if script else None
    ids = []
    for r in rows_:
        eid, names_ = (r.get("ID") or "").strip().strip("`"), (r.get("Built as") or "").strip()
        if not eid or not names_:
            return eid or None, 'a "Built" row needs an ID and its drawing names (Built as)'
        if eid not in elements and eid not in helpers:
            return eid, (f"is not in the lot's build order ({P.rel(order)}: its \"elements\" or its \"helpers\"): a typing "
                         f"mistake, or something that was not ordered")
        if cast is not None and eid in elements and eid not in cast and oh.get("script_revision") == script["header"].get("revision"):
            return eid, "the order lists it as an element, and the script's cast does not have it"
        ids.append(eid)
    missing = sorted((elements | helpers) - set(ids))
    if missing:
        return None, (f"the order's {', '.join(missing)} {'is' if len(missing) == 1 else 'are'} not in the report's \"Built\" "
                      f"table: what could not be built goes back to the producer first (the report's \"Not built\")")
    return None


def read_framings(report):
    """The JSON of a build report's "Framings" section ({} when the report has none). Raises ValueError when the block
    is there and is not usable: a framing gives its camera, where the face and the head sit (two numbers each), and the
    face's third in a word that a storyboard's shot may say. One in which he is not seen gives its camera and "face_third": null."""
    body = P.section(Path(report).read_text(encoding="utf-8"), "Framings")
    m = re.search(r"```json[ \t]*\n(.*?)\n```", body or "", re.S)
    if not m:
        return {}
    try:
        got = json.loads(m.group(1))
    except json.JSONDecodeError as e:
        raise ValueError(f'the "Framings" block does not parse: {e}') from None
    bad = sorted(set(got) - set(FRAMING_KEYS))
    if bad:
        raise ValueError(f'the "Framings" block has {", ".join(bad)}: it may hold {", ".join(FRAMING_KEYS)}')
    for table in ("framings", "framings_16x9"):
        for name, f in (got.get(table) or {}).items():
            for key in ("face_y", "head_y") if not P.no_face(f) else ():
                band = (f or {}).get(key) if isinstance(f, dict) else None
                if not (isinstance(band, list) and len(band) == 2 and all(isinstance(v, (int, float)) for v in band) and band[0] < band[1]):
                    raise ValueError(f'"Framings": {table}.{name}.{key} is [top, bottom] in pixels of the canvas (a framing in which he is not seen gives '
                                     f'neither, and says "face_third": null)')
            if not isinstance(f.get("camera"), dict):
                raise ValueError(f'"Framings": {table}.{name} gives no camera')
            third = f.get("face_third")
            if third is not None and third not in P.FACE_THIRDS:
                raise ValueError(f'"Framings": {table}.{name}.face_third is {json.dumps(third)}: use '
                                 f'{", ".join(P.FACE_THIRDS[:-1])} or {P.FACE_THIRDS[-1]} (the words of a storyboard\'s shots)')
    return got


def header_json(h):
    """A manual's header as text: one line per key, and one line per framing."""
    lines = ["{"]
    keys = list(h)
    for i, key in enumerate(keys):
        end = "," if i < len(keys) - 1 else ""
        if key in ("framings", "framings_16x9") and isinstance(h[key], dict) and h[key]:
            rows = [f"    {json.dumps(name)}: {json.dumps(f, ensure_ascii=False)}" for name, f in h[key].items()]
            lines.append(f"  {json.dumps(key)}: {{\n" + ",\n".join(rows) + f"\n  }}{end}")
        else:
            lines.append(f"  {json.dumps(key)}: {json.dumps(h[key], ensure_ascii=False)}{end}")
    return "\n".join(lines + ["}"])


def write_framings(report, manual, rep):
    """Put a build report's measured framings into the manual's header; returns the names written."""
    try:
        got = read_framings(report)
    except ValueError as e:
        P.die(rep, "report", "framings", str(e))
    if not got:
        return []
    text = manual.read_text(encoding="utf-8")
    h = H.header(manual)
    names = []
    for key in FRAMING_KEYS:
        if key not in got:
            continue
        if key in ("framings", "framings_16x9"):
            h[key] = {**(h.get(key) or {}), **got[key]}
            names += [f"{key}.{n}" for n in got[key]]
        else:
            h[key] = got[key]
    new, n = re.subn(r"^```json[ \t]*\r?\n[\s\S]*?\r?\n```", lambda _: "```json\n" + header_json(h) + "\n```", text, count=1, flags=re.M)
    if n != 1:
        P.die(rep, "manual", "framings", f"{P.rel(manual)} has no header block")
    manual.write_text(new, encoding="utf-8", newline="\n")
    rep.info("register", "framings", f"the manual's header has {', '.join(names)} (from {P.rel(Path(report))})")
    return names


# ---------- the lot's part of the kit's manual ----------
def title_of(sid, lot):
    return f"### `{sid}`, lot {lot}"


def own_heading(sid, lot):
    return re.compile(rf"^{re.escape(title_of(sid, lot))}(?= \(|$)[^\n]*", re.M)


def block_of(text, sid, lot):
    """(where a lot's part of the manual starts, where it ends), or None. It ends at the next lot's heading: a heading of its
    own text, or a second copy of its own title, is inside it."""
    there = own_heading(sid, lot).search(text)
    if not there:
        return None
    nxt = re.search(rf"\n(?=### `(?!{re.escape(sid)}`, lot {re.escape(lot)}(?: \(|\n))[^`\n]+`, lot |## )", text[there.end():])
    return there.start(), there.end() + nxt.start() + 1 if nxt else len(text)


def put_block(cap, sid, lot, manual, date):
    """Writes a lot's part of the manual: "added", "replaced" (it was there and said something else), or None (nothing to do)."""
    text, title = cap.read_text(encoding="utf-8"), title_of(sid, lot)
    span = block_of(text, sid, lot)
    if not manual:
        return None
    if span:
        # the lot was built again (a mend after a later look at it): its block is replaced, word for word, so the
        # manual never tells a maker a call or a range the rig no longer has
        old = text[span[0]:span[1]].split("\n", 1)
        if (old[1] if len(old) > 1 else "").strip() == manual:
            return None
        cap.write_text(text[:span[0]] + f"{title} ({date})\n{manual}\n" + ("\n" + text[span[1]:] if span[1] < len(text) else ""),
                       encoding="utf-8", newline="\n")
        return "replaced"
    block = f"{title} ({date})\n{manual}\n"
    if MANUAL_HEADING not in text:
        block = (f"{MANUAL_HEADING}\nWhat each season's build added, in the builder's own words, added by "
                 f"`src/prod/assets.py register` (nobody edits this section by hand).\n\n" + block)
    head, sep, tail = text.partition("\n## Changelog")
    cap.write_text(head.rstrip("\n") + "\n\n" + block + (sep + tail if sep else ""), encoding="utf-8", newline="\n")
    return "added"


LEAD_RE = re.compile(r"^(?:[-*] +)?(?:\*\*|`)+([A-Za-z_$][\w$]*)\(")      # a paragraph or a list line that begins with a call: **thing(x, y)**


def cut(text, rows_, gone):
    """(the text without what it says of the things in `gone`, {thing: the calls whose text went}, the text that went). A call's
    text goes from the line that begins with it to the next such line or the next heading. rows_: the report's "Built" table
    (owners)."""
    owner = owners(rows_)
    out, old, went, stays, fence = [], [], {}, True, None
    for line in text.split("\n"):
        lead, start = None if fence else LEAD_RE.match(line), line.strip()[:3]
        if fence:
            fence = None if start == fence else fence
        elif start in ("```", "~~~"):
            fence = start
        elif line.startswith("#"):
            stays = True
        elif lead:
            thing = owner.get(lead[1])
            stays = thing not in gone
            if not stays:
                went.setdefault(thing, []).append(lead[1])
        (out if stays else old).append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip(), went, "\n".join(old)


def own_text(build, lot):
    """A lot's text for the manual, as its report gives it. (The heading is this program's: a report that begins with it says it once.)"""
    report = build / f"report-{lot}.md"
    text = (P.section(report.read_text(encoding="utf-8"), "For the manual") or "").strip() if report.is_file() else ""
    own = own_heading(build.parent.name, lot)
    return own.sub("", text, count=1).strip() if own.match(text) else text


def built_rows_of(build, lot):
    try:
        return H.table(build / f"report-{lot}.md", "Built", strict=True)
    except (OSError, ValueError):
        return []


def kept_page(build, lot):
    """The page that has a lot's part of the manual as it stood, when somebody had changed it by hand (its report has other words)."""
    return build / lot / "manual.md"


def manual_text(build, lot, stood=None):
    """(what the kit's manual says of a lot, {thing: the calls whose text went}): its report's words; without the things that a newer
    lot draws, and one line on top says where their text went; and of a lot that is replaced whole, only that line. stood: the
    words to take instead of the report's (the page was changed by hand, and the change is worth keeping)."""
    text, gone, page = own_text(build, lot), LO.retired(build, lot), kept_page(build, lot)
    where = f"`{P.rel(page)}`" if page.is_file() else f"`{P.rel(build / f'report-{lot}.md')}`, \"For the manual\""
    if not gone or not (stood or text):
        return text, {}

    def line(who, recs, of, apart=True):
        only = sorted({n for r in recs for n in r.get("told_there") or []})
        return (f"{who} by {LO.by(recs[0], '`')} ({recs[0]['date']}): call the new drawing, under its own heading"
                + (f". What stood here{of} is in {where}, for a video that was made with the old one" if apart else f"; what the text below says{of} is old")
                + (f"; only that page tells how to call {', '.join(f'`{n}`' for n in only)}, which the code still has." if only else "."))
    if None in gone:
        return line("Replaced", [gone[None], *gone.values()], ""), {}
    left, went, _ = cut(text, built_rows_of(build, lot), set(gone))
    left = cut(stood, built_rows_of(build, lot), set(gone))[0] if stood else left
    groups = {}
    for thing, rec in gone.items():
        groups.setdefault((tuple(rec["replaced_by"]), rec["date"], thing in went), []).append(thing)
    top = [line(", ".join(f"`{t}`" for t in names) + ": replaced", [gone[t] for t in names], " of it" if len(names) == 1 else " of them", apart)
           for (_, _, apart), names in groups.items()]
    return "\n".join(top) + "\n\n" + left, went


# ---------- a drawing that newer lots replace ----------
def registered(build, lot):
    """True for a lot that has passed on the order as it is now, and is registered."""
    report = build / f"report-{lot}.md"
    return (report.is_file() and R.state(report, APPROVE_BUILD) == "pass" and not P.order_changed(build, lot)
            and R.state(report, REGISTER) == "pass")


def framings_of(build, lot):
    try:
        got = read_framings(build / f"report-{lot}.md")
    except (OSError, ValueError):
        return set()
    return {f"{table}.{name}" for table in ("framings", "framings_16x9") for name in got.get(table) or {}}


TOP_RE = re.compile(r"^`[^`]+`(?:, `[^`]+`)*: replaced by lots? `[^\n]*\n+", re.M)          # the first lines of a part that lost a thing


def standing(kit, season, lot):
    """A lot's part of the manual as it stands, without its heading, and the rest of the page; (None, "") when it has none."""
    text, title = K.path(kit, "manual").read_text(encoding="utf-8"), own_heading(season, lot)
    span = block_of(text, season, lot)
    if not span:
        return None, ""
    stood = text[span[0]:span[1]].split("\n", 1)[-1].strip()
    return title.sub("", stood, count=1).strip() if title.match(stood) else stood, text[:span[0]] + text[span[1]:]


def only_there(kit, goes, rest):
    """The kit's own calls that a text explains and the rest of the manual never names: who looks for one of them has to find
    where its words went."""
    own = Names(kit).own
    return sorted({n for n in re.findall(r"([A-Za-z_$][\w$]*)\(", goes) if n in own and not re.search(rf"(?<![\w$]){re.escape(n)}(?![\w$])", rest)})


def leave_manual(kit, season, lot, gone, before, date, rep):
    """A lot's part of the manual after it, or things of it, were retired. before: what the program had written there. Other words
    than those are a change by hand: no report has them, so they are kept on a page beside the lot, and what they say of the
    things that stay stands in the manual as it did."""
    build, page = LO.build_of(season, P.ROOT), kept_page(LO.build_of(season, P.ROOT), lot)
    stood, _ = standing(kit, season, lot)
    if stood is None:                                                                         # it was never registered
        return
    lines, by_hand = len(stood.splitlines()), stood != before
    if by_hand and not page.is_file():
        page.parent.mkdir(exist_ok=True)
        page.write_text(f"{title_of(season, lot)}: its part of the manual as it stood on {date}\n\n{stood}\n", encoding="utf-8", newline="\n")
    while by_hand and TOP_RE.match(stood):
        stood = TOP_RE.sub("", stood, count=1)
    new, went = manual_text(build, lot, stood if by_hand else None)
    put_block(K.path(kit, "manual"), season, lot, new, date)
    gone_now = LO.retired(build, lot)
    only = sorted({n for r in gone_now.values() for n in r.get("told_there") or []})
    told = f"; only that page tells how to call {', '.join(only)} now, and the code still has {'it' if len(only) == 1 else 'them'}" if only else ""
    if None in gone_now:
        rep.info("retire", "manual", f"the text of lot {lot} ({P.plural(lines, 'line')}) left the manual; one line says where it went{told}")
        return
    calls = [c for t in gone for c in went.get(t, [])]
    if calls:
        rep.info("retire", "manual", f"what lot {lot} says of {', '.join(calls)} left the manual; its first line says where it went{told}")
    for t in [t for t in gone if t not in went]:
        rep.warn("retire", t, f"the manual's text of lot {lot} does not set it apart (no paragraph begins with its call): what it says of it stays, and "
                              f"the first line says that it is old")


def retire(kit, season, lot, gone, news, who, why, date, rep):
    """Writes down that a lot (gone: [None]), or these things of it, are replaced by the lots `news` ((their build folder, their
    lot) each), does what follows from it in the kit's manual, and says what is left for the producer."""
    build, had = LO.build_of(season, P.ROOT), measured_parts(kit)[1]
    before, (stood, rest) = manual_text(build, lot)[0], standing(kit, season, lot)
    left, _, goes = ("", {}, stood or "") if gone == [None] else cut(stood or "", built_rows_of(build, lot), set(gone))
    names = [n if b.parent.name == season else f"{b.parent.name}/{n}" for b, n in news]
    rec = R.add(build / f"order-{lot}.md", LO.RETIRE, who, "pass", why, date=date, lot=lot, things=None if gone == [None] else gone, replaced_by=names,
                told_there=only_there(kit, goes, rest + left) or None)
    for t in gone:
        rep.info("retire", f"{season}/{lot}" + (f"/{t}" if t else ""), f"replaced by {LO.by(rec)}")
    leave_manual(kit, season, lot, gone, before, date, rep)
    whole = None in LO.retired(build, lot)
    rep.info("retire", "pictures", f"rigcheck.py draws no kept picture of lot {lot} any more" if whole else
             f"the kept pictures of lot {lot} are of the old drawing too: before its next round, keep them again: python3 src/prod/rigcheck.py "
             f"{kit['id']} --keep {season} {lot}")
    lost, none = sorted(measured_parts(kit)[1] - had), Names(kit).gone
    if none & set(lost):
        rep.info("retire", "parts", f"the new drawing has no {', '.join(p for p in lost if p in none)}: a new storyboard cannot claim that")
    if set(lost) - none:
        rep.info("retire", "parts", f"{', '.join(p for p in lost if p not in none)}: measured on the old drawing only, and the code still names or counts "
                                    f"such parts: a claim on one is measured for the first time at the blocking")
    was, now = ({r["ID"].strip().strip("`"): r["Built as"].strip() for b, n in ls for r in built_rows_of(b, n)} for ls in ([(build, lot)], news))
    row = built(kit)
    stale = [t for t in LO.things(build, lot) if (t in gone or gone == [None]) and t in was and t not in now and row.get(t) == was[t]]
    for t in stale:
        rep.warn("retire", t, f"the register still names the old drawing ({was[t]}), and the report of {LO.by(rec)} has no row for it: name what draws it now: "
                              f"python3 src/prod/assets.py set {t} built --built-as \"<its new calls>\" --why \"<why>\"")
    if stale:
        rep.info("retire", "built", f"{LO.by(rec)} built {'; '.join(f'{i}: {c}' for i, c in now.items())}. When that draws no {' and no '.join(stale)}: take "
                                    f"this back (--undo), and name only the things that are drawn again (<lot>/<thing>)")
    old = framings_of(build, lot) - set().union(*(framings_of(b, n) for b, n in news)) if gone == [None] else set()
    if old:
        rep.warn("retire", "framings", f"{', '.join(sorted(old))}: measured on the old drawing, and by no lot that replaces it. The manual's header still "
                                       f"gives those numbers: before a storyboard names one, a lot measures it again (\"framings\" in its order)")


def retire_by_order(kit, sid, lot, date, rep):
    """What the order of a lot that was just registered says it replaces ("replaces"): retired now; what the order of another lot
    replaces too waits for both. Returns what was retired."""
    build, groups, done = LO.build_of(sid, P.ROOT), {}, []
    for entry in LO.header(build, lot).get("replaces") or []:
        season, old, thing = LO.split(entry, sid)
        groups.setdefault((season, old), []).append(thing)
    for (season, old), gone in groups.items():
        ready = {}
        for t in [None] if None in gone else dict.fromkeys(gone):
            if LO.replaced(LO.build_of(season, P.ROOT), old, t):
                continue
            makers = LO.announced(build, old, t, season)
            waits = [n for n in makers if not registered(build, n)]
            if not waits:
                ready.setdefault(tuple(makers), []).append(t)
                continue
            rep.info("retire", f"{season}/{old}" + (f"/{t}" if t else ""),
                     f"{t + ' of ' if t else ''}lot {old} stays until {LO.say(waits)} {'is' if len(waits) == 1 else 'are'} registered too: "
                     f"{'its order replaces' if len(waits) == 1 else 'their orders replace'} it as well")
        for makers, things in ready.items():
            retire(kit, season, old, things, [(build, n) for n in makers], "program", f"the order of {LO.say(makers)} says so", date, rep)
            done += [f"{season}/{old}" + (f"/{t}" if t else "") for t in things]
    return done


def cmd_retire(args, rep):
    sid, root = args.season, P.ROOT
    groups, news = {}, []
    if not WV.sentence(args.why or ""):
        P.die(rep, "args", sid, "--why says in a sentence why the old drawing " + ("still counts" if args.undo else "is replaced") + ": it is kept with the record")
    for entry in args.what:
        why = LO.names_no_lot(entry, "", sid, root)
        if why:
            P.die(rep, "lot", sid, why)
        season, old, thing = LO.split(entry, sid)
        groups.setdefault((season, old), []).append(thing)
    kit = kit_of(args, rep)
    if args.undo:
        return undo(kit, groups, args, rep)
    if not args.by_lot:
        P.die(rep, "args", sid, "--by-lot names the new lot (or lots) that drew it again")
    if args.both:
        return both_count(kit, groups, args, rep)
    for name in args.by_lot:
        why = LO.names_no_lot(name, "", sid, root)
        season, new, thing = LO.split(name, sid) if not why else (sid, name, None)
        if why or thing:
            P.die(rep, "lot", new, why or f"--by-lot names a lot, not a thing of it: {name}")
        if (season, new) in groups:
            P.die(rep, "lot", new, f"lot {new} cannot replace itself")
        if not registered(LO.build_of(season, root), new):
            P.die(rep, "lot", new, f"lot {new} is not registered: the old drawing counts until the new one has passed and is registered "
                                   f"(python3 src/prod/accept.py build {season} {new} --by director; python3 src/prod/assets.py register {season} {new})")
        rec = LO.replaced(LO.build_of(season, root), new)
        if rec:                                                                # nobody would draw the thing any more
            P.die(rep, "lot", new, f"lot {new} is itself replaced, by {LO.by(rec)} ({rec['date']}): its drawing counts no more. Name the lot that draws the thing now")
        news.append((LO.build_of(season, root), new))
    done = []
    for (season, old), gone in groups.items():
        gone, build = [None] if None in gone else list(dict.fromkeys(gone)), LO.build_of(season, root)
        for t in list(gone):
            rec = LO.replaced(build, old, t)
            if rec:
                rep.info("retire", f"{season}/{old}" + (f"/{t}" if t else ""), f"is replaced already, by {LO.by(rec)} ({rec['date']}): nothing is written")
                gone.remove(t)
        if gone:
            made = LO.things(build, old) if gone == [None] else gone
            again = {t for b, n in news for t in LO.things(b, n)}
            if made and not again & set(made) and not any(b == build and re.fullmatch(rf"{re.escape(old)}-r[0-9]+", n) for b, n in news):
                rep.warn("retire", f"{season}/{old}", f"nothing it made ({', '.join(made)}) stands in the order of {LO.say([n for _, n in news])} ({', '.join(sorted(again)) or 'nothing'}): "
                                                      f"is that the lot that drew it again? If not: the same command with --undo")
            retire(kit, season, old, gone, news, "producer", args.why.strip(), args.date, rep)
            done += [f"{season}/{old}" + (f"/{t}" if t else "") for t in gone]
    print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "kit": kit["id"], "retired": done}))
    return 0


def both_count(kit, groups, args, rep):
    """--both: a later lot names what an older one made, and both are used (one adds to the other; each has its own season part)."""
    build = LO.build_of(args.season, P.ROOT)
    for (season, old) in groups:
        asked = LO.made_again(build).get(old, {}) if season == args.season else {}
        lost = [n for n in args.by_lot if n not in asked]
        if lost:
            P.die(rep, "lot", old, f"nobody asks what becomes of lot {old} beside {LO.say(lost)}: no later lot names what it made, or it is said already (python3 src/prod/breakdown.py {args.season} --orders)")
    for (_, old) in groups:
        R.add(build / f"order-{old}.md", LO.BOTH, "producer", "pass", args.why.strip(), date=args.date, lot=old, beside=list(args.by_lot))
        rep.info("retire", f"{args.season}/{old}", f"counts beside {LO.say(args.by_lot)}: written down, and not asked again")
    print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "kit": kit["id"], "both_count": sorted(old for _, old in groups)}))
    return 0


def undo(kit, groups, args, rep):
    """A retirement that was wrong is taken back: the drawing counts again, and its text stands in the manual again."""
    for (season, old), gone in groups.items():
        there = LO.said(LO.build_of(season, P.ROOT), old)
        for t in gone:
            if t not in there and not (t is None and there):
                P.die(rep, "lot", old, f"lot {old} is replaced whole: take that back, not one thing of it" if None in there else
                      f"{t + ' of ' if t else ''}lot {old} is not replaced: there is nothing to take back")
    for (season, old), gone in groups.items():
        build, cap = LO.build_of(season, P.ROOT), K.path(kit, "manual")
        there = LO.said(build, old)                                  # one word took it away whole, or one for each thing of it
        things = None if None in there else [t for t in there if None in gone or t in gone]
        R.add(build / f"order-{old}.md", LO.RETIRE, "producer", "fail", args.why.strip(), date=args.date, lot=old, things=things)
        if block_of(cap.read_text(encoding="utf-8"), season, old):
            put_block(cap, season, old, manual_text(build, old)[0], args.date)
        still, page = LO.told(LO.retired(build, old)), kept_page(build, old)
        rep.info("retire", f"{season}/{old}" + ("" if None in gone else "/" + ",".join(gone)), "counts again, and its report's text stands in the manual again"
                 + (f" (still {still})" if still else "") + (f". Somebody had changed that text by hand: {P.rel(page)} has it as it stood" if page.is_file() else "")
                 + ". A row of the register that names the new calls is yours to put right (assets.py set)")
    print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "kit": kit["id"], "taken_back": [f"{s}/{o}" for s, o in groups]}))
    return 0


def his_sheet(kit, sid, lot, ids, report, rep, root=P.ROOT):
    """The lot that draws the main character for the first time. Its model sheet goes to the place the kit card names: whoever judges
    "on model" opens it there, and no page asked anybody to put it there. And it is said while nobody has named the drawing the viewer knows."""
    import herocheck as HC
    import rigcheck as RG
    try:
        him = HC.main_elements(sid, root)[0]
        to = K.path(kit, "model_sheet", root)
    except (K.KitError, P.ComponentError, OSError, KeyError, ValueError, IndexError):
        return
    if him not in ids:
        return
    shown = [report.parent / lot / name.strip("`") for name, _, _ in RG.sheet_rows(report)]
    have = next((f for f in shown if f.is_file()), None)
    if to is not None and to.is_file():
        if have and P.sha1_of(have) != P.sha1_of(to):
            rep.warn("register", him, f"this lot draws him too, and his model sheet in the kit ({P.rel(to, root)}) is another picture. Look at both; "
                                      f"when he looks otherwise now, this lot's takes its place: cp {P.rel(have, root)} {P.rel(to, root)}")
    elif to is not None:
        if have:
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(have, to)
            rep.info("register", him, f"his model sheet is in the kit now: {P.rel(to, root)} (the first sheet the report names, {P.rel(have, root)})")
        else:
            rep.warn("register", him, f"the kit card names {P.rel(to, root)} as his model sheet, and it is not there: copy the sheet that has the pass to it")
    if HC.model_of(sid, him, root)[0] is None:
        rep.warn("register", him, f"nobody has named the drawing the viewer knows yet: python3 src/prod/herocheck.py {sid} {lot} --known <view> --by producer --note \"<why this one; of a new character: the owner's words>\"")


def cmd_register(args, rep):
    sid, lot, date = args.season, args.lot, args.date
    report = P.ROOT / "content" / sid / "build" / f"report-{lot}.md"
    if not report.is_file():
        P.die(rep, "report", sid, f"no build report {P.rel(report)}")
    gone = LO.retired(report.parent, lot)
    if None in gone:
        P.die(rep, "order", lot, f"lot {lot} is replaced by {LO.by(gone[None])} ({gone[None]['date']}): its names and its text do not come back. "
                                 f"If that was wrong: python3 src/prod/assets.py retire {sid} {lot} --undo --why \"<why>\"")
    state = R.state(report, APPROVE_BUILD)
    if state != "pass":
        P.die(rep, "approval", sid, f"the build report has no pass of {APPROVE_BUILD} on it as it is now (its state: {state}): "
                                    f"python3 src/prod/accept.py build {sid} {lot} --by director")
    build = P.ROOT / "content" / sid / "build"
    if LO.only_lays_out(build, lot):            # a film's layout: nothing of it is the kit's
        films = " and ".join(LO.lays_out(build, lot))
        rep.info("register", f"{sid}/{lot}", f"makes nothing of the kit, it lays out {films}: no row, no text in the manual")
        if R.state(report, REGISTER) != "pass":
            R.add(report, REGISTER, "program", "pass", f"lot {lot}: nothing of the kit; it lays out {films}", date=date, lot=lot)
        print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "registered": 0, "kit_only": 0}))
        return 0
    try:
        built_rows = read_built(report)
    except ValueError as e:
        P.die(rep, "report", sid, str(e))
    kit = kit_of(args, rep)
    have = built(kit)
    script = SL.read_script(sid)
    if script is None or script["lock"] != "locked":
        P.die(rep, "script", sid, "the season has no locked movie script")
    cast = {r["ID"].strip().strip("`") for r in script["cast"]}
    order = P.ROOT / "content" / sid / "build" / f"order-{lot}.md"
    oh, problem = P.read_header(order)
    if problem or oh.get("type") != "build_order":
        P.die(rep, "order", sid, problem or f"{P.rel(order)} is not a build order: a lot is built from its order")
    elements, helpers = set(oh.get("elements") or []), set(oh.get("helpers") or [])
    wrong = LO.wrong(order.parent, lot)
    if wrong:
        P.die(rep, "order", lot, wrong)
    wrong = built_wrong(built_rows, order, oh, script)              # first every row is checked; only then is anything written
    if wrong:
        P.die(rep, "report", wrong[0] or sid, wrong[1])
    made = kit_only = 0
    for r in built_rows:
        eid, names_ = (r.get("ID") or "").strip().strip("`"), (r.get("Built as") or "").strip()
        if eid in gone:                         # a round of a lot that lost this thing: its old name and its old text do not come back
            rep.info("register", eid, f"is replaced by {LO.by(gone[eid])}: its row and its text are that lot's")
            continue
        if eid in elements and eid not in cast:                # ordered from an older revision; the script has dropped it since
            rep.info("register", eid, f"is no longer in the script (the lot was ordered from revision {oh.get('script_revision')}): the kit has it, and the register stays as it is")
            kit_only += 1
            continue
        if eid in helpers:                      # the home layout, a signature, a move: the kit has it, the story does not name it
            rep.info("register", eid, f"a helper of the order: left out of the register (the manual holds {names_})")
            kit_only += 1
            continue
        if have.get(eid) == names_.replace("|", "/"):           # as the register writes it (_row)
            continue
        args.element, args.state, args.built_as, args.since, args.kit = eid, "built", names_, sid, kit["id"]
        cmd_set(args, rep, quiet=True)
        made += 1
    # the manual: the report's own words, under "Season builds"
    cap = K.path(kit, "manual")
    did = put_block(cap, sid, lot, manual_text(order.parent, lot)[0], date)
    manual_added, manual_replaced = did == "added", did == "replaced"
    # the measured framings (a new character's first build, or a new canvas): the report's "Framings" block goes into
    # the manual's header, where sbcheck.py and every agent read them
    framings_added = write_framings(report, cap, rep)
    # the kit's version: one minor step per season's build (the brand, who he is, does not change)
    bfile = K.card(kit)
    btext = bfile.read_text(encoding="utf-8")
    mark = f"the build of season `{sid}`"
    version = H.header(bfile)["version"]
    if mark not in btext:
        major, minor = version.split(".")
        new = f"{major}.{int(minor) + 1}"
        btext = re.sub(r'("version":\s*")' + re.escape(version) + '"', r"\g<1>" + new + '"', btext, count=1)
        btext = btext.rstrip("\n") + f"\n- {date}: v{new}, {mark} (its build reports: `content/{sid}/build/`; the register: `{kit['register']}`).\n"
        bfile.write_text(btext, encoding="utf-8", newline="\n")
        version = new
    rep.info("register", f"{sid}/{lot}", f"{made} assets registered; the manual {'has the lot' if manual_added else 'has the lot again, its text replaced' if manual_replaced else 'is unchanged'}; kit {kit['id']}@{version}")
    if R.state(report, REGISTER) != "pass":
        R.add(report, REGISTER, "program", "pass", f"lot {lot}: {made} assets registered, {kit_only} kit-only rows", date=date, lot=lot)
    retired = retire_by_order(kit, sid, lot, date, rep)
    his_sheet(kit, sid, lot, {str(r.get("ID") or "").strip().strip("`") for r in built_rows}, report, rep)
    print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "kit": kit["id"], "version": version, "registered": made,
                      "kit_only": kit_only, "manual_added": manual_added, "manual_replaced": manual_replaced,
                      "framings": framings_added, **({"retired": retired} if retired else {})}))
    return 0


def cmd_parts(args, rep):
    """The parts a claim may name, each with what it covers and how much of it can show: for the director, before the claims
    are written."""
    import claims as C
    kit = kit_of(args, rep)
    known, names_ = proved(args.season, kit), Names(kit)
    things = {p.split(".")[0] for p in known}
    rows_ = {**{p: None for thing in things for p in names_.parts(thing)}, **known}
    wide = max([len(p) for p in rows_] or [0])
    for part, got in sorted(rows_.items()):
        if got is None:
            print(f"{part:<{wide}}  a name in the drawing code: not measured")
            continue
        said = ["no part of it was measured"] if got.get("unmeasured") else []
        if got.get("size"):
            said.append("{}x{} px".format(*got["size"]))
        if got.get("of") and "." in part:
            said.append(f"{got['size'][0] / got['of'][0]:.0%} as wide and {got['size'][1] / got['of'][1]:.0%} as tall as {part.split('.')[0]}")
        if P.is_number(got.get("seen")):
            said.append(f"at most {got['seen']:.2f} of it shows" + (f" (a claim of {C.DEFAULT['seen']:g} cannot pass)"
                                                                 if got["seen"] + C.MARGIN < C.DEFAULT["seen"] else ""))
        print(f"{part:<{wide}}  {'; '.join(said) or 'measured, its size not kept: run kitcheck.py on its lot again'}  ({got['lot']})")
    print(json.dumps({"errors": 0, "warnings": 0, "kit": kit["id"], "parts": len(rows_)}))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("list")
    a.add_argument("--kit"), a.add_argument("--state", choices=STATES)
    a = sub.add_parser("set")
    a.add_argument("element"), a.add_argument("state", choices=STATES), a.add_argument("--built-as"), a.add_argument("--since")
    a.add_argument("--why")
    a.add_argument("--kit"), a.add_argument("--date", default=datetime.date.today().isoformat())
    a = sub.add_parser("register")
    a.add_argument("season"), a.add_argument("lot")
    a.add_argument("--kit"), a.add_argument("--date", default=datetime.date.today().isoformat())
    a = sub.add_parser("retire")
    a.add_argument("season"), a.add_argument("what", nargs="+", metavar="<lot>[/<thing>]"), a.add_argument("--by-lot", nargs="+", default=[])
    a.add_argument("--why"), a.add_argument("--undo", action="store_true"), a.add_argument("--both", action="store_true")
    a.add_argument("--kit"), a.add_argument("--date", default=datetime.date.today().isoformat())
    a = sub.add_parser("parts")
    a.add_argument("season"), a.add_argument("--kit")
    args = ap.parse_args(argv)
    rep = P.Report()
    if args.cmd == "set":
        return cmd_set(args, rep)
    if args.cmd == "parts":
        return cmd_parts(args, rep)
    if args.cmd == "register":
        return cmd_register(args, rep)
    if args.cmd == "retire":
        return cmd_retire(args, rep)
    kit = kit_of(args, rep)
    shown = [r for r in rows(kit) if not args.state or r.get("State") == args.state]
    for r in shown:
        print(f"{r['ID']:<16} {r['State']:<8} {r.get('Built as', '')}  (since {r.get('Since', '')})")
    print(json.dumps({"errors": 0, "warnings": 0, "kit": kit["id"], "assets": len(shown)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
