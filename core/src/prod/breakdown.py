#!/usr/bin/env python3
"""breakdown.py: break a season's movie script down into what production must have (function VP2 break_down;
plan/production/video-production.md).

usage: python3 src/prod/breakdown.py <season_id> [--force] [--episodes 1,2 | --episodes all] [--owner-go "<the owner's words>"]
       python3 src/prod/breakdown.py <season_id> --orders       (the check of function VP4 plan_build)
       python3 src/prod/breakdown.py <season_id> --still-holds <lot> --why "<what you looked at>"
       python3 src/prod/breakdown.py <season_id> --revision <lot>       (an open order follows the script to its newest revision)

Who runs it: the producer, after seasonsetup.py, and again (--force) when the script gets a new revision.
Inputs: the locked movie script (src/common/scriptlib.py) and the asset register of the season's kit
(components/kits/<kit>/kit.md "register"; src/prod/assets.py).
Output: content/<season_id>/breakdown.md, written whole by this program:
1. the things to build: in the script's cast, not in the asset register;
2. the things that are built and that this season changes (check the drawing against the new rule and limit);
3. the things that are built and used as they are;
4. every way the hero moves, with the episodes;
5. the on-screen texts; 6. the sounds that tell the story; 7. each episode's length, beats and elements.
It lists; it decides nothing. Sizes, lots and model sheets are the producer's, in the build order (VP4 plan_build).

--episodes 1 breaks down only those episodes (a pilot made and reviewed before the season: only its things are
built, and only its storyboard can be approved; accept.py and the view hold the other episodes back). The page then
says which episodes it covers, and a later run keeps that scope until --episodes names more (they are added: an
episode that is being made never drops out), or "all". An opened season is never made smaller. More are opened when the
pilot's film is finished, for they learn from it; when the owner says to go on before that, --owner-go carries those words, and
the page's header keeps them.

--orders checks the producer's build orders (content/<season_id>/build/order-<lot>.md, each with "elements": [...]
in its header) against the breakdown: every element to build or changed is in exactly one order, and no order names
an element the script does not have; each new framing is measured by one lot; and an order about the main character says
his new views (hero-drawing.md §1). A thing may stand in two orders when one lot replaces the other ("replaces" in the new
order, or `assets.py retire`: src/prod/lots.py); of a replaced lot nothing more is asked.
In a season that is made episode by episode (its format's rules say so) an order may name, in "episodes", the episodes whose
storyboards wait for its lot; without the line all of them do. The list is held: an episode that shows a thing the lot draws
anew, or that the order's own table names, is left out only when its storyboard has passed.
A lot that has passed keeps the letter of the script it was made from: that is no error. After a revision the check compares
the two texts of the script (the older one is read from the project's git, by the lock's record of it): each thing the lot
built (what it is, its rule, its limit), how the hero moves (a lot that draws him) and what is heard (a lot with sounds), in
the episodes the breakdown covers. Nothing changed: one INFO line. Something changed, and no newer lot has it: an error, with
the two ways out: a new lot from the new revision has it; or you look at the drawing against the new words, and --still-holds
writes down, in a sentence, why it holds (a record on the order, for this revision only).
The beats an order names have the numbers of the revision it was written from ("The beats that need it": 2: 4, 9). After a beat was
put in or taken out, the check names each open order whose numbers are others now, and --revision <lot> writes them, in every table that
names a beat with its episode, and sets the order's letter. Do it when what the script changed stands in the order. A finished lot's
order is a record and stays as it is; so may the order of a lot that is nearly done, for a new letter makes its reports old.

Output lines: 'MADE|SKIP breakdown …', 'ERROR|INFO orders …', then JSON: {"errors": n, "to_build": [...], "changed": [...]}.
"""
import sys

sys.dont_write_bytecode = True

import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import assets as AS                      # noqa: E402
import header as H                       # noqa: E402
import herocheck as HC                   # noqa: E402
import hitcheck as HI                    # noqa: E402
import kitcheck as KC                    # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import redraft as RD                     # noqa: E402
import scriptlib as SL                   # noqa: E402
import stills as ST                      # noqa: E402
import waive as WV                       # noqa: E402

FUNCTION, ORDER = "VP2 break_down", "VP4 plan_build"
OPEN = "It has not passed yet"           # how the way out begins for a lot that is still open


def eps_text(numbers):
    return ", ".join(str(n) for n in sorted(set(numbers)))


def scope_of(season_id, root=P.ROOT):
    """The episodes the season's breakdown covers as it stands: a sorted list, or None when it covers the season."""
    f = Path(root) / "content" / season_id / "breakdown.md"
    h, problem = P.read_header(f) if f.is_file() else (None, "no file")
    eps = None if problem else h.get("episodes")
    return sorted(int(n) for n in eps) if isinstance(eps, list) and eps else None


def smaller(season_id, episodes, root=P.ROOT):
    """Why --episodes may not name only these, or "": they are opened already, and others are too. A season only grows: an episode
    that is opened may have its orders and its pages, and nothing would ask for what it needs any more."""
    page = Path(root) / "content" / season_id / "breakdown.md"
    if not page.is_file() or P.read_header(page)[1]:
        return ""
    scope = scope_of(season_id, root)
    opened = set(scope or (SL.read_script(season_id, root) or {}).get("episodes") or [])
    out = opened - set(episodes)
    if not out or set(episodes) - opened:                                   # a new one is named: it is added, and the others stay
        return ""
    fresh = "" if LO.lots(LO.build_of(season_id, root)) else (f" Only a pilot was meant, and nothing is ordered yet? Remove {P.rel(page, root)}, "
                                                              f"then run this again.")
    return (f"the breakdown covers {f'episodes {eps_text(scope)}' if scope else 'every episode'}, and an opened season is never made smaller: "
            f"episode{'s' if len(out) > 1 else ''} {eps_text(out)} would drop out of it. Leave --episodes out: what is opened is broken down.{fresh}")


def pilot_owed(season_id, scope, root=P.ROOT):
    """Why the next episodes are not opened yet: "" when a film of the episodes the breakdown covers (the pilot) is finished and
    the owner has not sent it back; else where that film stands."""
    said = []
    for n in scope:
        there = OUT.films_of(Path(root) / "content" / season_id / f"{season_id}e{n:03d}", root).values()
        if any(at["out"] for at in there):                                  # (a better version that is being made holds nothing up)
            return ""
        said += [] if there else [f"episode {n} has no film yet"]
        for at in there:
            film, h = at["work"] or at["typed"] or at["newest"]
            said.append(OUT.in_words(at["back"]) + (f"; {film.name}, which is being made, mends it" if at["work"] else "") if at["back"] else
                        f"{film.name}: the owner dropped it" if h.get("status") == "dropped" else f'{film.name}: it is not finished (status "{h.get("status")}")')
    return "; ".join(said)


def go_of(season_id, root=P.ROOT):
    """The owner's words that opened the next episodes before the pilot was finished, as the page keeps them, or ""."""
    f = Path(root) / "content" / season_id / "breakdown.md"
    h, problem = P.read_header(f) if f.is_file() else (None, "no file")
    return "" if problem else str(h.get("owner_go") or "")


def used_in(script, episodes=None):
    """{a thing of the script's cast: the episodes that show it}, of these episodes (None: of all), in the order they name it."""
    out = {}
    for n, ep in sorted(script["episodes"].items()):
        for eid in SL.ids_in(ep["fields"].get("Elements", "")) if episodes is None or n in episodes else []:
            out.setdefault(eid, []).append(n)
    return out


def build(season_id, root=P.ROOT, episodes="keep", go=""):
    """(markdown, header dict), or (None, problem text). episodes: a list of episode numbers (only those are broken
    down), None (the whole season), or "keep" (the scope of the breakdown as it stands). go: the owner's words that
    opened the next episodes before the pilot was finished."""
    s = SL.read_script(season_id, root)
    if s is not None and s["lock"] == "changed":
        return None, SL.CHANGED
    if s is None or s["lock"] != "locked":
        return None, f"no locked movie script of {season_id}"
    h = s["header"]
    try:
        kit = K.of_season(season_id, root)
        built = AS.built(kit, root)
    except K.KitError as e:
        return None, str(e)
    if episodes == "keep":
        episodes = scope_of(season_id, root)
    if episodes is not None:
        lost = [n for n in episodes if n not in s["episodes"]]
        if lost:
            return None, f"the script has no episode {', '.join(str(n) for n in lost)}"
        if sorted(episodes) == sorted(s["episodes"]):
            episodes = None                              # every episode: the whole season
    used, moves, texts, sounds, rows7 = used_in(s, episodes), {}, [], [], []
    for n, ep in sorted(s["episodes"].items()):
        if episodes is not None and n not in episodes:
            continue
        f = ep["fields"]
        ids = SL.ids_in(f.get("Elements", ""))
        for mv in [m.strip() for m in re.split(r";", f.get("He moves", "")) if m.strip()]:
            moves.setdefault(mv, []).append(n)
        texts.append((n, f.get("Texts", "")))
        sounds.append((n, f.get("Sounds", "")))
        rows7.append(f"| {n} | {ep['title']} | {SL.length_of(ep):g} s | {len(ep['beats'])} | {', '.join(ids)} |")
    cast = {r["ID"].strip().strip("`"): r for r in s["cast"]}
    to_build, changed, as_is, unknown = [], [], [], []
    for eid in used:
        r = cast.get(eid)
        if r is None:
            unknown.append(eid)
        elif eid not in built:
            to_build.append(eid)
        elif r["In this season"].strip() == "changed":
            changed.append(eid)
        else:
            as_is.append(eid)
    if unknown:
        return None, f"the script's episodes name elements its cast does not have: {', '.join(unknown)}"

    def canon_row(eid):
        r = cast[eid]
        return f"| {eid} | {r['Kind']} | {r['Name']} | {r['What it is']} | {r['Rule']} | {r['Limit']} | {r['In this season']} | {eps_text(used[eid])} |"

    head = {"type": "breakdown", "id": season_id, "script": P.rel(s["path"], root), "script_revision": h.get("revision"),
            "brand": kit["brand"], "kit": kit["id"], "to_build": to_build, "changed": changed, "built": len(as_is),
            **({"episodes": sorted(episodes)} if episodes is not None else {}),
            **({"owner_go": go or go_of(season_id, root)} if go or go_of(season_id, root) else {}),
            "made_by": f"{FUNCTION} (src/prod/breakdown.py)"}
    part = (f"\n\n> **Only episode{'s' if len(episodes) > 1 else ''} {eps_text(episodes)} of {len(s['episodes'])}.** The other "
            f"episodes are not broken down: nothing is built for them, and their storyboards wait "
            f"(`python3 src/prod/breakdown.py {season_id} --episodes all --force` when the season goes on).") if episodes is not None else ""
    cols = "| ID | Kind | Name | What it is | Rule | Limit | In this season | Episodes |\n|---|---|---|---|---|---|---|---|"
    md = [f"<!-- The breakdown of season {season_id}: what its movie script needs from production. Written whole by src/prod/breakdown.py "
          f"({FUNCTION}); nobody edits it by hand. It lists; the producer decides sizes and lots in the build order. -->", "",
          f"# Breakdown: `{season_id}` (script revision {h.get('revision')})", "", "```json", P.dump_header(head), "```" + part, "",
          "## 1. To build", "In the script's cast, not in the asset register.", "", cols,
          *[canon_row(e) for e in to_build], *([] if to_build else ["", "None."]), "",
          "## 2. Built, and changed by this season", "Check each drawing against the rule and the limit as the script has them now.", "", cols,
          *[canon_row(e) for e in changed], *([] if changed else ["", "None."]), "",
          "## 3. Built, used as it is", "| ID | Built as | Episodes |", "|---|---|---|",
          *[f"| {e} | {built[e]} | {eps_text(used[e])} |" for e in as_is], "",
          "## 4. What the hero does", "Every way he moves, from the episodes' \"He moves\". The rig may not have all of them: the build order says which need work.", "",
          "| Move | Episodes |", "|---|---|", *[f"| {m} | {eps_text(n)} |" for m, n in moves.items()], "",
          "## 5. On-screen texts", "| Episode | Texts |", "|---|---|", *[f"| {n} | {t} |" for n, t in texts], "",
          "## 6. Sounds that tell the story", "| Episode | Sounds |", "|---|---|", *[f"| {n} | {t} |" for n, t in sounds], "",
          "## 7. The episodes", "| Ep | Title | Length | Beats | Elements |", "|---|---|---|---|---|", *rows7, ""]
    return "\n".join(md), head


def framings_to_measure(sid, root=P.ROOT):
    """The framings of the staging sheet's table of sizes that the kit's manual has not measured on this season's canvas
    (a storyboard may name only a measured framing, so one of the build orders has to ask for each of them)."""
    sheet = Path(root) / "content" / sid / "staging.md"
    if not sheet.is_file():
        return []
    named, inside = [], False
    for line in sheet.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if not cells:
            inside = False
        elif cells[0].lower() == "framing":
            inside = True
        elif inside and not set(cells[0]) <= set("-: "):
            m = re.match(r"\W*([A-Za-z][\w-]*)", cells[0])          # the framing's name comes first in the cell
            if m and not cells[0].startswith("<"):
                named.append(m.group(1))
    season, _ = P.read_header(Path(root) / "content" / sid / "season.md")
    try:
        fmt, _ = P.load_component("format", (season or {}).get("format"), root)
        caps, problem = P.read_header(K.path(K.of_season(sid, root), "manual", root))
    except (P.ComponentError, K.KitError):
        return []                                              # VP1 and the season's own checks say what is missing
    if problem:
        return []
    wide = caps.get("canvas_16x9") and list(fmt.get("canvas") or []) == list(caps["canvas_16x9"])
    has = caps.get("framings_16x9" if wide else "framings") or {}
    return [f for f in dict.fromkeys(named) if f not in has]


# ---------- a season that is made episode by episode: whose storyboards wait for a lot ----------
def by_episode(script, root=P.ROOT):
    """True for a season that is made episode by episode (its format's rules say so: prodlib.rules_of, "episode_staging")."""
    return bool(P.rules_of(((script or {}).get("header") or {}).get("format"), root).get("episode_staging"))


def named_episodes(build, lot):
    """The episodes a lot's order names in "episodes", or None: it has no such line, or one that cannot be read (check_orders)."""
    said = LO.header(build, lot).get("episodes")
    return said if isinstance(said, list) and said and all(type(n) is int for n in said) else None


def serves(build, lot, episode):
    """True when this episode's storyboard waits for the lot: its order names it, or names none (then every episode does)."""
    named = named_episodes(build, lot)
    return named is None or int(episode) in named


# The tables of an order that say which episodes need a row, known by two columns, whatever heading they stand under: the name in
# its rows, the column that says it, and whether that one holds beats (then only a number with its beats behind it is an episode: "3: 16").
ROWS = (("Element", "Episodes", False), ("View", "The beats that need it", True), ("Move", "The beats that need it", True), ("Sound", "Used for", True))
EPISODES_RE = re.compile(r"\W*(?:episodes?\s+)?[0-9]{1,3}(?:\s*(?:,|&|and|to|-|–)\s*[0-9]{1,3})*\W*", re.I)


def episodes_in(cell, beats=False):
    """The episodes a cell of an order names: "2, 3", "2 to 5"; with the beats of each, "2: 36 to 42; 3: 22". beats: the column is
    one of beats, and a number without beats behind it is no episode."""
    out = set()
    for part in str(cell or "").split(";"):
        head, colon, _ = part.partition(":")
        if EPISODES_RE.fullmatch(head) and (colon or not beats):
            spans = re.sub(r"([0-9]{1,3})\s*(?:to|-|–)\s*([0-9]{1,3})", lambda m: " ".join(str(n) for n in range(int(m[1]), int(m[2]) + 1)), head)
            out |= {int(n) for n in re.findall(r"[0-9]+", spans)}
    return out


def said_by_rows(order, ids=()):
    """{what a row of an order's own tables is: the episodes that need it}. ids: the names to call a row by, when it holds one."""
    out = {}
    tables = SL.tables_in(Path(order).read_text(encoding="utf-8").split("\n")) if Path(order).is_file() else []
    for name, column, beats in ROWS:
        for r in [r for cols, rows in tables if name in cols and column in cols for r in rows]:
            words = re.sub(r"[`*]", "", r.get(name) or "").strip()
            what = next((i for i in ids if re.search(rf"(?<![\w-]){re.escape(i)}(?![\w-])", words)), " ".join(words.split()[:6]))
            out.setdefault(what, set()).update(episodes_in(r.get(column), beats))
    return out


def episodes_wrong(build, lot, shown, script, root=P.ROOT):
    """What is wrong with an order's "episodes", or "". shown: {a thing to build or change: the episodes that show it}. What the
    lot draws anew is new wherever it is seen, so an episode that shows it is left out only when its storyboard has passed: it was
    approved with what was there. Of anything else (a new state of a thing that is used as it is, a view, a move, a sound) only the
    order knows which episodes need it, and its own tables are held to the list."""
    said = LO.header(build, lot).get("episodes")
    if said is None:
        return ""
    if not by_episode(script, root):
        return '"episodes": a season of this format is built in one go, and each of its lots serves every episode: take the line out'
    if named_episodes(build, lot) is None:
        return '"episodes" is a list of numbers ([2, 3]): the episodes whose storyboards wait for this lot. When all of them do, take the line out'
    lost = [n for n in said if n not in script["episodes"]]
    if lost:
        return f'"episodes": the script has no episode {eps_text(lost)}'
    if passed(build, lot, root):                            # it holds nobody up any more, and an order that is edited opens its lot again
        return ""
    rows, lost = said_by_rows(build / f"order-{lot}.md", LO.things(build, lot)), {}
    for thing in dict.fromkeys([*LO.things(build, lot), *rows]):
        for n in {*shown.get(thing, []), *rows.get(thing, [])} - set(said):
            if n in script["episodes"] and not P.once_approved(build.parent.name, n, root):
                lost.setdefault(n, []).append(thing)
    if not lost:
        return ""
    return (f'"episodes" leaves out {" and ".join(f"episode {n}, which needs {", ".join(things)}" for n, things in sorted(lost.items()))}: '
            f"add {'it' if len(lost) == 1 else 'them'} (a storyboard waits for every lot that makes something new it shows)")


# ---------- a lot, and a newer revision of the script ----------
WORDS = {"What it is": "what it is", "Rule": "its rule", "Limit": "its limit"}
FIELDS = {"He moves": "how he moves", "Sounds": "what is heard"}


def passed(build, lot, root=P.ROOT):
    """True for a lot whose build has its pass on the order as it is now."""
    return P.lot_stands(build, lot, root)


def hero_first(build, root=P.ROOT):
    """True while a new character's first build (the lot `hero`, video-production.md §5a step 0) is not approved and registered: the
    other orders are written after it, at his measured size, so what is in no order yet waits, and is no fault."""
    rep = Path(build) / "report-hero.md"
    return (Path(build) / "order-hero.md").is_file() and not (
        rep.is_file() and R.state(rep, P.BUILD_APPROVE, root) == "pass" and R.state(rep, "VP9 register_assets", root) == "pass")


def cast_of(script):
    return {r["ID"].strip().strip("`"): r for r in script["cast"]}


def items_in(script, field, episodes):
    """{an item of an episode's field ("He moves", "Sounds": items with ; between them) without its marks: (its text, its episodes)}."""
    out = {}
    for n in sorted(episodes):
        for text in [x.strip() for x in (script["episodes"].get(n) or {"fields": {}})["fields"].get(field, "").split(";")]:
            if text:
                out.setdefault(re.sub(r"\W+", " ", text).strip().lower(), (text, []))[1].append(n)
    return out


class Season:
    """What the lots of a season are asked after a revision of its script. Whatever changed is asked of one lot, once:
    - a thing of the cast: of the lot whose order names it and still counts. When newer lots replaced that one and their orders do not
      name the thing (the hero is drawn again as helpers), of the newest of them: it took the old one's place, and what the old order
      said of the thing is the last word about it. So a retirement never makes a question go away;
    - a new move of the main character, and a new sound: of the newest lot of that kind that was ordered for its episode. An older
      one was ordered for what the script said then."""

    def __init__(self, sid, root=P.ROOT):
        self.sid, self.root, self.build, self.now = sid, Path(root), LO.build_of(sid, root), SL.read_script(sid, root)
        self.rev = ((self.now or {}).get("header") or {}).get("revision")
        self.lots = [n for n in LO.lots(self.build) if not LO.replaced(self.build, n)]
        self.scope = set(scope_of(sid, root) or (self.now or {}).get("episodes") or [])
        self.letters = [r["Revision"].strip() for r in (self.now or {}).get("revisions") or []]
        self.others, self.known, self.texts, self.twice = HC.other_characters(sid, root), {}, {}, None
        try:
            self.him = set(HC.main_elements(sid, root))
        except (K.KitError, P.ComponentError, OSError, KeyError, ValueError, TypeError):
            self.him = set()

    def made_again(self):
        """The old lots that later ones made again, while nobody has said what becomes of them (lots.made_again)."""
        if self.twice is None:
            self.twice = LO.made_again(self.build)
        return self.twice

    def rank(self, letter):
        """How new a letter of the script is, by its own notes; one they do not list is older than all."""
        return self.letters.index(str(letter)) if str(letter) in self.letters else -1

    def of(self, lot):
        return self.rank(LO.header(self.build, lot).get("script_revision"))

    def look(self, lot):
        """The producer's last look at a lot ("still holds"), or None."""
        rec = R.latest(self.build / f"order-{lot}.md", ORDER, self.root)
        return rec if rec and rec.get("verdict") == "pass" else None

    def held(self, lot, old=None):
        """The letter the script is compared from: the lot's own, or that of a later look at it. old: for a thing that only the order
        of this older lot names, whose place the lot took."""
        looks = [self.look(n) for n in (lot, old) if n]
        return max([LO.header(self.build, old or lot).get("script_revision"), *(r.get("script_revision") for r in looks if r)], key=self.rank)

    def older(self, letter):
        """The script as it was at a letter, or None when it cannot be read any more."""
        if letter not in self.texts:
            self.texts[letter] = self.now if letter == self.rev else SL.older(self.sid, letter, self.root)
        return self.texts[letter]

    def made_for(self, lot):
        """The episodes a lot was ordered for: those its order names; when it names none, those that were broken down when it was
        ordered, by the project's git (a pilot's lots were ordered for the pilot, and the season was opened after it)."""
        if lot not in self.known:
            named = named_episodes(self.build, lot)
            if named is None:
                rel = f"content/{self.sid}/build/order-{lot}.md"
                came = R.git(self.root, "log", "--diff-filter=A", "--format=%H", "--", rel).split()[-1:]
                page = R.git(self.root, "show", f"{came[0]}:./content/{self.sid}/breakdown.md") if came else ""
                named = scope_in(page) if page else scope_of(self.sid, self.root)
            self.known[lot] = set(named or self.now["episodes"])
        return self.known[lot]

    def does(self, lot, field):
        """True for a lot whose order has to do with the main character's moves, or with sounds."""
        order = self.build / f"order-{lot}.md"
        if field == "Sounds":
            return bool(HI.asked(order))
        views, things = HC.order_views(self.build, lot), LO.things(self.build, lot)
        return (lot == "hero" or any(not HC.whose(v, self.others) for v in views) or any(t in self.him and not LO.replaced(self.build, lot, t) for t in things)
                or bool(KC.ordered_moves(order)[0]) and not views and not any(t in self.others for t in things))

    def newest(self, field, episode):
        """The lot that is asked for a new move or a new sound of an episode, or None when no lot of that kind was ordered for it.
        Of lots with the same letter it is one that is still open: there a row more costs nothing."""
        if (field, episode) not in self.known:
            found = [n for n in self.lots if self.does(n, field) and episode in self.made_for(n)]
            self.known[field, episode] = max(found, key=lambda n: (self.of(n), not passed(self.build, n, self.root), n), default=None)
        return self.known[field, episode]

    def heirs(self, thing):
        """Who answers for a thing that no order names any more, because the lots that had it were replaced: the lots that took
        their place (one of another season as <season>/<lot>)."""
        out, todo, seen = [], [n for n in LO.lots(self.build) if thing in LO.things(self.build, n)], set()
        while todo:
            n = todo.pop()
            gone = None if "/" in n else LO.replaced(self.build, n, thing)
            if n not in seen and gone is None:
                out.append(n)
            todo += gone["replaced_by"] if gone and n not in seen else []
            seen.add(n)
        return sorted(out)

    def ordered(self):
        """{a thing of the script: the lots whose orders name it and count}."""
        out = {}
        for n in self.lots:
            for t in LO.header(self.build, n).get("elements") or []:
                if not LO.replaced(self.build, n, t):
                    out.setdefault(t, []).append(n)
        return out

    def in_no_order(self, to_build, changed, built=()):
        """The things to build or change that no order that counts is asked for. What a replaced lot had is asked of the lots that
        took its place, when it is drawn already; what is not drawn yet has to be named by an order."""
        named = self.ordered()
        return [t for t in to_build if t not in named and t not in built] + [t for t in changed if t not in named and not self.heirs(t)]

    def things(self, lot):
        """{a thing this lot answers for: None, or the older lot whose place it took}: what its order names; while it is still open,
        also the characters it draws in new views (their looks are being drawn now); and what was left behind by a lot it replaced."""
        out = {t: None for t in LO.header(self.build, lot).get("elements") or []
               if not LO.replaced(self.build, lot, t) and not LO.announced(self.build, lot, t)}
        if not passed(self.build, lot, self.root):
            drawn = {HC.whose(v, self.others) for v in HC.order_views(self.build, lot)}
            out.update({t: None for t in sorted((drawn | (self.him if "" in drawn else set())) & set(cast_of(self.now))) if t not in out})
        named = self.ordered()
        for old in LO.lots(self.build):
            for t in LO.header(self.build, old).get("elements") or []:
                if t not in named and max((n for n in self.heirs(t) if "/" not in n), key=lambda n: (self.of(n), n), default=None) == lot:
                    out.setdefault(t, old)
        return out

    def nobody(self):
        """What no lot was ordered for yet, in a season that is made episode by episode: "how he moves in episodes 2, 3; …", or ""."""
        out = []
        for field, said in FIELDS.items() if by_episode(self.now, self.root) else []:
            lost = [n for n in sorted(self.scope) if self.newest(field, n) is None]
            out += [f"{said} in episode{'s' if len(lost) > 1 else ''} {eps_text(lost)}"] if lost else []
        return "; ".join(out)


def scope_in(page):
    """The episodes a breakdown's text covers: a list, or None when it covers the season (or cannot be read)."""
    m = re.search(r"```json\n(.*?)\n```", page, re.S)
    try:
        eps = json.loads(m.group(1)).get("episodes") if m else None
    except (ValueError, AttributeError):
        return None
    return eps if isinstance(eps, list) and eps else None


def told_by_notes(now, was, scope, by_episode):
    """What the script's own revision notes say has changed since a letter: a text, or "" for nothing a lot could be hurt by. The
    lock writes the numbers of the episodes that changed, and any other words when the show or the cast did (lockscript.py). An
    episode's number counts when it is in scope, and only for a lot with moves of the hero or sounds (by_episode): what a thing
    is, the cast says."""
    letters = [r["Revision"].strip() for r in now["revisions"]]
    if was not in letters:
        return f"the revision notes do not list revision {was}"
    out, hurt = [], False
    for r in now["revisions"][letters.index(was) + 1:]:
        numbers, rest = [int(n) for n in re.findall(r"[0-9]+", r["Episodes"])], re.sub(r"[0-9,;\s]+", " ", r["Episodes"]).strip()
        inside = [n for n in numbers if not scope or n in scope]
        what = ([f"episode{'s' if len(inside) > 1 else ''} {eps_text(inside)}"] if inside else []) + ([rest if rest != "all" else "every episode"] if rest else [])
        hurt = hurt or bool(rest or inside and by_episode)
        out += [f"revision {r['Revision'].strip()} changed {' and '.join(what)}"] if what else []
    return "; ".join(out) if hurt else ""


def since(sid, lot, root=P.ROOT, episode=None, season=None):
    """What the script's revisions mean for a lot: None (its order was made from the script as it is), or (True when something is
    owed, the text). Item by item, by Season's rule, for a lot that has passed and for one that is still open. episode: only what
    this episode shows or plays is asked. season: the Season, when the caller asks of many lots."""
    s = season or Season(sid, root)
    build, now, rev, was = s.build, s.now, s.rev, LO.header(s.build, lot).get("script_revision")
    mine = s.things(lot) if now else {}                     # {a thing: None, or the older lot whose order named it last}
    if now is None or was == rev and not any(mine.values()):
        return None
    made, done, start = f"made from script revision {was}", passed(build, lot, root), s.held(lot)
    if was != rev and start == rev:
        look = s.look(lot)
        return False, f"{made}; it holds at revision {rev} (the producer's look, {look['date']}): {look['note']}"
    made += f" (it held at revision {start}: the producer's look, {s.look(lot)['date']})" if start != was else ""
    fields = [f for f in FIELDS if was != rev and s.does(lot, f)]
    if not mine and not fields:
        return False, f"{made}; it {'built' if done else 'builds'} only helpers, and those stand on the staging sheet, not in the script"
    built = "built" if done else "is to build"
    holds = f'python3 src/prod/breakdown.py {sid} --still-holds {lot} --why "<what you looked at>"'
    later = {n: same for n, same in s.made_again().get(lot, {}).items() if LO.in_register(build, n, root)} if done else {}
    ways = (f"Order what changed in a new lot from revision {rev} (with \"replaces\": [\"{lot}\"], or [\"{lot}/<thing>\"], when it draws again what this one drew), "
            f"or look at what is drawn against the script as it is now, and write down that it holds: {holds}"
            + (f"; or, when {LO.say(later)} took its place already: {LO.retire_command(build, lot, later)}" if later else "") if done else
            f"{OPEN}: put what changed into its order, which then says \"script_revision\": \"{rev}\" (python3 src/prod/breakdown.py {sid} --revision {lot} "
            f"writes it, with the new numbers of its beats); or, when the order asks for the right thing as it stands, write that down: {holds}")
    asked = {n for f in fields for n in s.scope & s.made_for(lot) if s.newest(f, n) == lot} & (s.scope if episode is None else {episode})
    from_ = {t: s.held(lot, old) for t, old in mine.items()}
    letters = sorted({*from_.values(), *([start] if fields else [])} - {rev}, key=s.rank)
    unread = [x for x in letters if s.older(x) is None]
    if unread:
        told = told_by_notes(now, letters[0], asked, bool(asked))
        if not told:
            return False, f"{made}; what it {built} of the script has not changed since (by the script's revision notes)"
        return True, f"{made}, and what {'that one' if unread == [was] else f'revision {unread[0]}'} said cannot be read any more (the project's git has no such page); {told}. {ways}"
    here, shown = cast_of(now), None if episode is None else used_in(now, [episode])
    owed, again, elsewhere, same, gone = [], [], [], [], []
    for t, old in mine.items():
        if from_[t] == rev:                                 # its order was made from this script, or was looked at
            continue
        there = cast_of(s.older(from_[t])).get(t, {})
        words = [said for col, said in WORDS.items() if here.get(t, {}).get(col, "").split() != there.get(col, "").split()]
        if t not in here:
            gone += [t] if not old else []
        elif not words:
            same.append(t)
        elif shown is None or t in shown:
            newer = [n for n in s.lots if s.of(n) > s.of(lot) and t in LO.things(build, n) and not LO.replaced(build, n, t)]
            what = f"{t} ({', '.join(words)}{f'; lot {old} had it, from revision {from_[t]}, and this lot took its place without naming it' if old else ''})"
            (again if newer else owed).append(what + (f" in {LO.say(newer)}" if newer else ""))
    for f in fields:
        was_there, fresh = items_in(s.older(start), f, s.made_for(lot)), {}               # fresh: {the lot that is asked: [items]}
        for key, (text, eps) in items_in(now, f, s.scope & s.made_for(lot)).items():
            for who in dict.fromkeys(s.newest(f, n) for n in eps if key not in was_there and episode in (None, n)):
                mine_of = [n for n in eps if s.newest(f, n) == who]
                fresh.setdefault(who, []).append(f'"{text}"' + (f" (episode{'s' if len(mine_of) > 1 else ''} {eps_text(mine_of)})" if by_episode(now, root) else ""))
        for who, texts in fresh.items():
            what = f"{FIELDS[f]} (new: {'; '.join(texts[:3])}{f'; and {len(texts) - 3} more' if len(texts) > 3 else ''})"
            if who == lot:
                owed.append(what)
            else:                                           # it was ordered with this in the script, or it is asked for it
                elsewhere.append(f"{what} is asked of {LO.say([who])}, which was ordered from revision {LO.header(build, who).get('script_revision')}")
        same += [] if fresh else [FIELDS[f]]
    if gone and not done:
        owed += [f"{t} (it is no longer in the script)" for t in gone]
    if owed:
        return True, f"{made}, and the script changed what it {built}: {'; '.join(owed)}. {ways}"
    if was == rev:
        return None
    parts = [f"what it {built} of the script has not changed since ({', '.join(same)})"] if same else []
    parts += [f"what changed since was ordered again: {'; '.join(again)}"] if again else []
    parts += elsewhere
    parts += [f"{', '.join(gone)} {'is' if len(gone) == 1 else 'are'} no longer in the script"] if gone else []
    return False, f"{made}; {'; '.join(parts) or 'nothing that changed since is seen in this episode'}"


# ---------- the beats an order's tables name, after a newer revision ----------
NO = r"[0-9]{1,3}(?!\.?[0-9])"                                                       # 17; the 33 of a second (33.70) is no beat
SPAN_RE = re.compile(rf"({NO})(?:(\s*(?:to|-|–)\s*)({NO}))?")
NAMED_RE = re.compile(rf"(?<![\w.:])({NO})(\s*:\s*)({SPAN_RE.pattern}(?:(?:\s*,\s*|\s+and\s+){SPAN_RE.pattern})*)")          # an episode and its beats: 3: 2, 16 to 21


def counted_anew(text, clocks):
    """(an order's text with the beats its tables name as the script counts them now, [(the row's name, the words before, the words now, the
    named beats that are gone)]). Only a beat that stands behind its episode is known. clocks: {an episode: redraft.Clock of its beats}."""
    told = []

    def cell(m, row):
        clock, out, gone = clocks.get(int(m[1])), "", []
        parts = re.split(r"(\s*,\s*|\s+and\s+)", m[3])
        spans = [SPAN_RE.fullmatch(p) for p in parts[::2]]
        if clock is None or any(int(s[1]) not in clock.beat for s in spans):
            return m[0]
        for s, before in zip(spans, ["", *parts[1::2]]):
            ns = [n for n in range(int(s[1]), int(s[3] or s[1]) + 1) if n in clock.beat]
            here = [clock.beat[n] for n in ns if clock.beat[n]]
            gone += [n for n in ns if not clock.beat[n]]
            if here:                                        # a beat put in between the first and the last of a span lies in it
                out += (before if out else "") + (f"{here[0]}{s[2]}{here[-1]}" if s[2] and here[-1] != here[0] else str(here[0]))
        now = f"{m[1]}{m[2]}{out or '<gone>'}"
        if now != m[0]:
            told.append((row, m[0], now, gone))
        return now
    lines, code = text.split("\n"), False
    for i, line in enumerate(lines):
        code ^= line.startswith("```")
        if line.startswith("|") and not code:
            row = " ".join(next((w for w in (re.sub(r"[`*]", "", c).strip() for c in line.split("|")) if re.search("[A-Za-z]", w)), "").split()[:6])
            lines[i] = NAMED_RE.sub(lambda m: cell(m, row), line)
    return "\n".join(lines), told


def counted_by(season, lot):
    """(an order's text with its beats as the script counts them now, what that changes, what the revisions did to the beats of the episodes
    it names, in words). The text is None when the script as the order knew it cannot be read any more."""
    text, was = (season.build / f"order-{lot}.md").read_text(encoding="utf-8"), LO.header(season.build, lot).get("script_revision")
    older, clocks, words = season.older(was), {}, {}
    if older is None:
        return None, [], ""
    for n in sorted(set(older["episodes"]) & set(season.now["episodes"])):
        old, new = older["episodes"][n]["beats"], season.now["episodes"][n]["beats"]
        if old and new and [b["what"] for b in old] != [b["what"] for b in new]:
            clocks[n], words[n] = RD.Clock(old, new, float(old[-1]["end"]), float(new[-1]["end"])), RD.beats_told(old, new)
    text, told = counted_anew(text, clocks)
    named = {int(before.split(":")[0]) for _, before, _, _ in told}
    return text, told, "; ".join(f"episode {n}: {words[n]}" for n in sorted(named))


def follow(sid, lot, root=P.ROOT):
    """--revision: an open order gets the numbers its beats have in the script as it is now, and the script's letter. Returns the exit code."""
    s = Season(sid, root)
    order, was = s.build / f"order-{lot}.md", LO.header(s.build, lot).get("script_revision")
    problem = (f"there is no build order of a lot {lot} ({P.rel(order, root)})" if not order.is_file() else
               f"lot {lot} has passed: its order stays the record of what was built, with the numbers of revision {was}" if passed(s.build, lot, root) else
               "is replaced: nothing more is built from it" if LO.replaced(s.build, lot) else
               f"is of revision {s.rev}, the script as it is now: there is nothing to do" if was == s.rev else "")
    text, told, _ = (None, [], "") if problem else counted_by(s, lot)
    if not problem and text is None:
        problem = f"what revision {was} said cannot be read any more (the project's git has no such page): put the numbers of its beats right by hand, then its letter"
    if problem:
        print(f"ERROR orders order-{lot}.md {problem}")
        print(json.dumps({"errors": 1}))
        return 1
    news = since(sid, lot, root, season=s)
    order.write_text(re.sub(r'("script_revision"\s*:\s*)"[^"]*"', lambda m: f'{m[1]}"{s.rev}"', text, count=1), encoding="utf-8", newline="\n")
    for row, before, now, gone in told:
        print(f"CHANGED orders order-{lot}.md {row}: {before} -> {now}" + (f"; beat{'s' if len(gone) > 1 else ''} {eps_text(gone)} {'are' if len(gone) > 1 else 'is'} gone" if gone else ""))
    if news and news[0]:
        print(f"WARN orders order-{lot}.md {news[1].partition(f' {OPEN}')[0]} The order has to say it: read it once more")
    print(json.dumps({"errors": 0, "lot": lot, "script_revision": s.rev, "changed": len(told)}))
    return 0


def still_holds(sid, lot, why, root=P.ROOT):
    """The producer's look at a lot after a revision of the script, written down: what is drawn (or, of an open lot, what its order
    asks) is right with the new words too. It stands until a later revision changes the same thing. Returns the exit code."""
    build, rev = LO.build_of(sid, root), ((SL.read_script(sid, root) or {}).get("header") or {}).get("revision")
    order = build / f"order-{lot}.md"
    problem = (f"there is no build order of a lot {lot} ({P.rel(order, root)})" if not order.is_file() else
               f"lot {lot} was made from revision {rev}, the script as it is now: there is nothing to look at" if since(sid, lot, root) is None else
               "--why says in a sentence what you looked at, and why it holds with the new words" if not WV.sentence(why) else "")
    if problem:
        print(f"ERROR orders order-{lot}.md {problem}")
        print(json.dumps({"errors": 1}))
        return 1
    R.add(order, ORDER, "producer", "pass", why.strip(), root, lot=lot, script_revision=rev)
    print(f"PASS orders order-{lot}.md holds at script revision {rev}: {why.strip()}")
    print(json.dumps({"errors": 0, "lot": lot, "script_revision": rev}))
    return 0


def check_orders(sid, head, root=P.ROOT):
    """The build orders against the breakdown. Prints findings; returns the number of errors."""
    need = list(head["to_build"]) + list(head["changed"])
    where, again, measured, errors = {}, {}, {}, 0           # again: {a thing of a lot that is replaced: (its order, the new lots when they are only announced)}
    folder = Path(root) / "content" / sid / "build"
    orders = sorted(folder.glob("order-*.md")) if folder.is_dir() else []
    season = Season(sid, root)
    script = season.now
    cast, shown = set(cast_of(script)), used_in(script, head.get("episodes"))
    shown = {eid: shown[eid] for eid in need}
    for f in orders:
        lot = f.name[len("order-"):-3]
        gone, coming = LO.replaced(folder, lot), LO.announced(folder, lot)
        if gone or coming:                                  # another lot draws all of it again: nothing more is asked of this one
            told = f"replaced by {LO.by(gone)} ({gone['date']})" if gone else LO.coming(folder, lot)
            print(f"INFO orders {f.name} {told}")
            again.update({t: (f.name, None if gone else coming) for t in LO.things(folder, lot)})
            continue
        h, problem = P.read_header(f)
        if problem or h.get("type") != "build_order" or not isinstance(h.get("elements"), list):
            print(f'ERROR orders {f.name} {problem or "the header needs type build_order and a list elements"}')
            errors += 1
            continue
        news, wrong, older = since(sid, lot, root, season=season), LO.wrong(folder, lot), h.get("script_revision") != season.rev
        if news:
            print(f"{'ERROR' if news[0] else 'INFO'} orders {f.name} {news[1]}")
            errors += news[0]
        done = older and passed(folder, lot, root)          # its order was right for the script it was made from
        _, moved, what = counted_by(season, lot) if older and not done else (None, [], "")
        if moved:
            print(f"WARN orders {f.name} names beats by the numbers of revision {h.get('script_revision')}, and {len(moved)} of its cells {'has another' if len(moved) == 1 else 'have others'} now ({what}). "
                  f"Before its builder reads it: python3 src/prod/breakdown.py {sid} --revision {lot}")
        for said in (wrong, episodes_wrong(folder, lot, shown, script, root)):
            if said:
                print(f"ERROR orders {f.name} {said}")
                errors += 1
        for name in h.get("framings") or []:                # the new framings this lot measures for the manual
            measured.setdefault(name, []).append(f.name)
        for eid in h["elements"]:
            coming = LO.announced(folder, lot, eid)
            if LO.replaced(folder, lot, eid) or coming:     # the lot that draws it again has it
                again[eid] = (f.name, None if LO.replaced(folder, lot, eid) else coming)
            else:
                where.setdefault(eid, []).append(f.name)
            if eid not in cast and not older:               # (what a newer revision dropped is said with what else it changed)
                print(f"ERROR orders {f.name} {eid} is not in the script's cast (something the script does not name is a helper: list it under \"helpers\")")
                errors += 1
        unsaid = HC.views_unsaid(sid, lot, root) or ST.no_table(sid, lot, root)
        if unsaid:
            print(f"ERROR orders {f.name} {unsaid}")
            errors += 1
        if not isinstance(h.get("helpers", []), list):
            print(f'ERROR orders {f.name} "helpers" is a list of plain IDs (or [])')
            errors += 1
            continue
        for hid in h.get("helpers", []):        # the scene kit's layout, a signature, a move: not in the script's cast
            if hid in cast and not done:
                print(f"ERROR orders {f.name} {hid} is an element of the script's cast: list it under \"elements\", not \"helpers\"")
                errors += 1
    for old, later in season.made_again().items():          # a word, and no error: nothing is wrong yet, and the old drawing goes on counting
        print(f"WARN orders order-{old}.md {LO.not_said(folder, old, later, root)}")
    first, wait = hero_first(folder, root), []
    try:
        him = HC.main_elements(sid, root)[:1] if first else []            # (he himself does not wait for his own lot, nor does a framing: he is measured in it)
    except (K.KitError, P.ComponentError, OSError, KeyError, ValueError):
        him = []
    he = HC.main_character(sid, root)
    if he in head["to_build"] and HC.model_of(sid, he, root)[0] is None:      # nobody knows a drawing of him yet: the owner sees him first, and what asks for that hangs on his lot
        for name in [n for n in where.get(he, []) if n != "order-hero.md"]:
            print(f"ERROR orders {name} {he} is the main character, and nobody knows a drawing of him in this style yet: he is ordered in the lot `hero`, alone and first "
                  f"(video-production.md §5a, step 0). The owner sees his large stills before anything else is built on them")
            errors += 1
    name = HC.nobody_is_him(sid, root)
    new = [i for r in script["cast"] if r["Kind"].strip().lower() == "character" and (i := r["ID"].strip().strip("`")) in head["to_build"]] if name != "" else []
    if new and name is None:
        print(f'WARN orders the character page names no main character ("main_character" in its header), and {", ".join(new)} is to be built: no program knows that the owner sees '
              "somebody new before anything else is built on his looks (video-production.md §5a, step 0)")
    elif new:                                                               # (the owner would never be shown him: which of them he is hangs on his name)
        print(f'ERROR orders nobody in the script\'s cast is called "{name}", as the character page calls the main character ("main_character"), and {", ".join(new)} is to be built, of whom '
              "nobody knows a drawing yet. Both pages give him one name (a locked script keeps its own: write that one on the character page), and he is ordered in the lot `hero`, alone and "
              "first (video-production.md §5a, step 0)")
        errors += 1
    for eid in need:
        got, (old, coming), heirs = where.get(eid, []), again.get(eid, ("", None)), season.heirs(eid)
        if first and not got and not old and eid not in him:
            wait.append(eid)
            continue
        if len(got) == 1 or not got and not coming and eid in head["changed"] and heirs:        # (the lots that took its lot's place answer for it: since)
            continue
        if coming and not got:
            print(f"ERROR orders {eid} is in {old}, which {LO.say(coming)} {'replaces' if len(coming) == 1 else 'replace'}, and in no other build order: "
                  f"list it in the order that draws it again, or let \"replaces\" name only the things that are drawn again (<lot>/<thing>)")
        elif not got and heirs:
            print(f"ERROR orders {eid} is to be built, and no build order that counts names it: {old} had it, and {LO.say(heirs)} took that lot's place "
                  f"without naming it. List it in the order that draws it")
        else:
            print(f"ERROR orders {eid} is in {len(got)} build orders ({', '.join(got) or 'none'}): each thing to build or change is in exactly one"
                  + (" (an order that draws a thing again says \"replaces\"; for lots that are registered: assets.py retire)" if got else ""))
        errors += 1
    if season.nobody():
        print(f"INFO orders in no order yet: {season.nobody()} (breakdown.md, sections 4 and 6; when the kit has it all already, there is nothing to order)")
    for name in framings_to_measure(sid, root):
        got = measured.get(name, [])
        if len(got) != 1:
            print(f"ERROR orders the framing {name} is on the staging sheet and not in the kit's manual, and {len(got)} build orders ask for it "
                  f"({', '.join(got) or 'none'}): name it in the \"framings\" of the one lot that measures it")
            errors += 1
    if wait:
        print(f"WAIT orders in no order yet: {', '.join(wait)}. Their orders are written when the lot hero is approved and registered (video-production.md §5a, step 0)")
    print(json.dumps({"errors": errors, "orders": len(orders), "to_build": len(head["to_build"]), "changed": len(head["changed"])}))
    return errors


def take(args, option):
    """The value behind an option on the command line ("" when there is none); both are taken out of the list."""
    if option not in args:
        return ""
    i = args.index(option)
    value = "".join(args[i + 1:i + 2])
    del args[i:i + 2]
    return value


def main(argv=None, root=P.ROOT):
    args = list(sys.argv[1:] if argv is None else argv)
    if {"-h", "--help"} & set(args):
        print(__doc__)
        return 0
    force, orders = "--force" in args, "--orders" in args
    args = [a for a in args if a not in ("--force", "--orders")]
    episodes, go = "keep", ""
    if "--revision" in args:
        lot = take(args, "--revision")
        return follow(args[0], lot, root) if len(args) == 1 else 2
    if "--still-holds" in args:
        lot, why = take(args, "--still-holds"), take(args, "--why")
        return still_holds(args[0], lot, why, root) if len(args) == 1 else 2
    if "--owner-go" in args:
        i = args.index("--owner-go")
        go = args[i + 1].strip() if i + 1 < len(args) else ""
        del args[i:i + 2]
        if not go or go.startswith("--"):
            print('ERROR breakdown - --owner-go takes the owner\'s own words, in quotes')
            print(json.dumps({"errors": 1}))
            return 1
    if "--episodes" in args:
        i = args.index("--episodes")
        word = args[i + 1] if i + 1 < len(args) else ""
        del args[i:i + 2]
        if word == "all":
            episodes = None
        elif re.fullmatch(r"[0-9]+(,[0-9]+)*", word):
            episodes = sorted({int(n) for n in word.split(",")})
        else:
            print('ERROR breakdown - --episodes takes episode numbers ("1" or "1,2") or "all"')
            print(json.dumps({"errors": 1}))
            return 1
    if len(args) != 1:
        print(__doc__)
        return 2
    sid, scope = args[0], scope_of(args[0], root)
    if scope and episodes != "keep" and (episodes is None or set(episodes) - set(scope)):     # the season goes on:
        owed = pilot_owed(sid, scope, root)                                 # when the pilot's film is finished
        if owed and not go:
            print(f"ERROR breakdown {sid} the next episodes are opened when the pilot's film is finished, for they learn from it: {owed}. If the owner "
                  f"said to go on before that: --owner-go \"<the owner's words>\"")
            print(json.dumps({"errors": 1}))
            return 1
    if isinstance(episodes, list):
        why = "" if orders else smaller(sid, episodes, root)
        if why:
            print(f"ERROR breakdown {sid} {why}")
            print(json.dumps({"errors": 1}))
            return 1
        episodes = sorted(set(episodes) | set(scope or []))                 # what is opened stays in
    text, head = build(sid, root, episodes, go)
    if text is None:
        print(f"ERROR breakdown {sid} {head}")
        print(json.dumps({"errors": 1}))
        return 1
    if orders:
        return 1 if check_orders(sid, head, root) else 0
    out = Path(root) / "content" / sid / "breakdown.md"
    if not out.parent.is_dir():
        print(f"ERROR breakdown {sid} no content/{sid}/: run seasonsetup.py first")
        print(json.dumps({"errors": 1}))
        return 1
    if out.exists() and out.read_text(encoding="utf-8") == text:
        print(f"SKIP breakdown {sid} {P.rel(out, root)} is up to date")
    elif out.exists() and not force:
        print(f"ERROR breakdown {sid} {P.rel(out, root)} exists and the script or the register changed: run again with --force")
        print(json.dumps({"errors": 1}))
        return 1
    else:
        out.write_text(text, encoding="utf-8", newline="\n")
        print(f"MADE breakdown {sid} {P.rel(out, root)}: {len(head['to_build'])} to build, {len(head['changed'])} changed, {head['built']} built"
              + (f" (episodes {eps_text(head['episodes'])} only)" if head.get("episodes") else ""))
    print(json.dumps({"errors": 0, "to_build": head["to_build"], "changed": head["changed"], "built": head["built"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
