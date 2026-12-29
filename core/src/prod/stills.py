#!/usr/bin/env python3
"""stills.py: in which view and in which look each shot shows the hero, held to the large stills that passed (functions VP4,
VP10 and VP11; plan/production/hero-drawing.md, plan/production/storyboard-short.md §5).

usage: python3 src/prod/stills.py <storyboard_id>

Why: a new view of the hero is drawn large and looked at before anybody animates it, and it is drawn in the looks its order
names. The storyboard, written beside the build, can ask for a pair (a view, a look) nobody ordered: him from behind and in his
raincoat, when the back view is drawn in overalls and in pyjamas, and he wears the raincoat only from the front. This program finds it on paper.

What it reads:
- **the storyboard:** its table "His looks by the second" (From | To | His look: one row per look, from 0 to the end), and in
  each shot line the stills he is drawn from: "view side-left", "views kneel, then handstand". A shot without him says "he: not in the
  picture"; one that shows too little of him for a still says why: "no still: only the top of his head". The still of another
  character stands behind its own name: "the <name>: view <its id>-side".
- **the stills:** the rows of every lot's `views.json` ("look": what he looks like on that still, in the same words as the
  table), and the views an order lists, whose looks stand in its table of the views: the one with the columns "View" and "Its
  looks …", whatever its heading says. A view drawn for one season is his in the next: every season of this kit counts.

How the words of a still are read ("Its looks …" or "look"): the looks stand first, with commas between them, and a semicolon
ends them: "overalls, pyjamas; on a grey wall". Behind it only what is a look of the page word for word counts ("overalls; pyjamas; …"). "The
same" is the row above, "as front-hand" that view's row. A look counts too when the view's name says it (front-pyjamas), and one of
several words when they all stand in the still's row (his rucksack full of flour). Words that name no look are told, and are no error.
A look of the page may say more than its first words, and name the still that shows it all in brackets: "clean, his rucksack
full of flour (flour-pack)". Then a still that is drawn "clean" goes with it: it gives the pose, flour-pack what is on him.

**One pose in several looks:** a still whose row in views.json says "look_of": "laugh-side" shows that pose in another look.
The storyboard's line names the pose, its table of looks says the look, and this program puts the two together: laugh-side at a
second when he is in "pyjamas" is laugh-side-pyjamas, and that still's pass is asked for.

Whose a still is: another character's begins with its ID (herocheck.whose). His table of looks says nothing about it: it is held
to its pass alone.

It prints one line per pair, the longest on the screen first: OK, WAIT (ordered, not passed yet) or ERROR (nobody drew it, or
nobody ordered it). The producer makes the list of an order's new views from it, not from memory (hero-drawing.md §1).
sbcheck.py says the same faults for a storyboard (S10). Exit code 1 on an ERROR.
"""
import sys

sys.dont_write_bytecode = True

import collections                       # noqa: E402
import difflib                           # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import scriptlib as SL                   # noqa: E402

VIEW, LOOKS = "View", "Its looks"        # the columns by which an order's table of its views is known (its heading: people write "The new views", "The views" …)
TITLE, COLS = "His looks by the second", ("From", "To", "His look")
FORM = f'"{TITLE}" ({" | ".join(COLS)})'
DITTO = r"(?:the same|as above)\b"                                                                       # a look that is the row's above
LINE_RE = re.compile(r"^\s*-\s*\**([A-Z]{1,2})\**\s+[0-9]+(?:\.[0-9]+)?\s*[–-]\s*[0-9]")                 # - AB 97.25–99.00 [in: …
VIEW_RE = re.compile(r"(?:^|[;:(,])\s*views?:?\s+([^;]*)")                                             # "; view side-left;", "views kneel, then handstand;"
HE_RE = re.compile(r"(?:^|[;.(\]])\s*(?:he|she)\s*:$")                                                 # "he:" and then "view …": his own stills
AWAY_RE = re.compile(r"(?:^|[;.])\s*[\w' -]+:\s*not in the picture\b")                                 # "he: not in the picture"
NO_STILL_RE = re.compile(r"\bno still:\s*([^;]*)")
NAME = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
LOT_RE = re.compile(r"[a-z]+(?:-[a-z]+)*-r?[0-9]+\b")                                                  # "(<name>-5)", "(<name>-3's look)": a lot's name says no look
SMALL = {"a", "an", "the", "of", "and", "his", "her", "him", "he", "she", "is", "up", "with", "one", "all", "over"}
PLACE_RE = re.compile(r"(?:in|on|at|as|from|to|into|by|before|behind|against|under|over|above|among|beside|with|then|going)\b", re.I)     # "in the light": where he is
THING_RE = re.compile(r"(?:the|a|an|one|two|his|her|its)\b", re.I)                                    # "the patch on his sleeve": what is on him
MOMENT = .2                              # s: a look that is on for less inside a shot (the cut comes just after the change) needs no still there


def words(text):
    return set(re.findall(r"[a-z]+", text.lower())) - SMALL


def pieces(text):
    """What a still's words say of his looks, one by one: "overalls, pyjamas, one arm up; on a grey wall" → [overalls, pyjamas]. (A piece with
    code or a lot in it, "(lot `<name>-5`)", is a note.)"""
    first, *more = [p.strip(" .)") for p in re.split(r"[,(]|\bor\b|\bwith (?=(?:the|a|an|his|one)\b)", text.split(";")[0])]
    return [p for p in ([] if PLACE_RE.match(first) else [first]) + [p for p in more if not PLACE_RE.match(p) and not THING_RE.match(p)] if words(p) and "`" not in p and not LOT_RE.match(p)]


def first_words(look):
    """What a look begins with ("clean" of "clean, his rucksack full of flour"), and whether it says more than that."""
    first = next(iter(pieces(look)), look)
    return first, words(first) != words(look)


def shown(text, looks):
    """Which of the page's looks a still's words name: "pyjamas; the green carpet" → {"pyjamas"}; "half painted" → {"half painted front"}; "clean;
    beside the cactus" → {"clean"}. Of two that one piece names, "red" and "dark red", it is the fuller one."""
    first, *rest = text.split(";")
    hits = {x for x in looks if len(words(x)) > 1 and words(x) <= words(first)} | {
        x for x in looks for part in rest if words(x) and words(x) == words(re.split(r"[,(]", part)[0])}
    for p in pieces(text):
        named = {x for x in looks if words(x) and words(x) <= words(p)}
        hits |= {x for x in named if not any(words(x) < words(y) for y in named)} or {x for x in looks if words(p) <= words(x) and not first_words(x)[1]}
    return hits


def stills_in(look):
    """The stills a look names in brackets: "clean, his rucksack full of flour (flour-pack)" → {flour-pack}."""
    return {x.strip() for part in re.findall(r"\(([^()]*)\)", look) for x in re.split(r",|;|\bthen\b|\band\b", part) if re.fullmatch(NAME, x.strip())}


def brief(text, most=48):
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0].rstrip(" ,;:(") + " …"


def looks_of(page, length=None):
    """The storyboard's table of his looks: ([(from, to, look)], [what is wrong]); ([], []) for a page without it."""
    text = Path(page).read_text(encoding="utf-8")
    if P.section(text, TITLE) is None:
        near = P.look_alike(text, TITLE, COLS, "looks") or next((f'the line "{x.strip()[:60]} …" is no table, and no program reads it'
                                                                 for x in text.split("\n") if TITLE.lower() in x.lower() and not x.startswith("#")), "")
        return [], [f"{near}: his looks stand in a table, {FORM}"] if near else []
    try:
        rows = H.table(page, TITLE, strict=True)
        got = [(float(r["From"]), float(r["To"]), r["His look"].strip().strip("`")) for r in rows]
    except (KeyError, ValueError) as e:
        return [], [f'the table under "{TITLE}" does not read ({e}): its columns are {" | ".join(COLS)}, the first two are seconds']
    bad, at = [], 0
    for a, b, look in got:
        if not look or a != at or b <= a:
            bad.append(f'"{TITLE}": the row {a:.2f} to {b:.2f} ' + ("names no look" if not look else f"begins at {a:.2f}, and the look before it ends at {at:.2f}"
                                                                    if a != at else "ends before it begins"))
        at = b
    if length and got and abs(at - length) > .005:
        bad.append(f'"{TITLE}" ends at {at:.2f}, the video at {length:.2f}: he looks like something to the last frame')
    return got, bad


def views_in(line, known, looks=(), others=()):
    """The stills a shot line names: ([names that are known], [names nobody knows], [another character's still that stands under his own
    "he: view …"]). An item of several words ("the upper half of back-pyjamas") counts by a known name with a hyphen in it; a later single word
    that is no name at all is prose."""
    got, lost, wrong = [], [], []
    for m in VIEW_RE.finditer(line):
        he = bool(HE_RE.search(line[:m.start() + 1]))
        items = [x.strip(" .") for x in re.split(r",\s*(?:and\s+)?(?:then\s+)?|\s+then\s+|\s+and\s+|\s*\(", m.group(1)) if x.strip(" .")]
        for i, item in enumerate(items):
            if re.fullmatch(NAME, item):
                if item in known:
                    got.append(item)
                    wrong += [item] if he and item in others else []
                elif (i == 0 or "-" in item) and item not in looks:
                    lost.append(item)
            else:
                got += [w for w in re.findall(NAME, item) if "-" in w and w in known]
    return [list(dict.fromkeys(x)) for x in (got, lost, wrong)]


def view_rows(order):
    """{view: its row} of an order's table of its views: every table with the columns VIEW and LOOKS, under whatever heading it stands."""
    return {name: r for cols, rows in SL.tables_in(Path(order).read_text(encoding="utf-8").split("\n")) if VIEW in cols and any(looks_col(c) for c in cols)
            for r in rows for name in [(r.get(VIEW) or "").strip(" `*")] if name and not name.startswith("<")}


def looks_col(name):
    return name.lower().startswith(LOOKS.lower())


def looks_cell(row):
    return next((str(v).strip() for k, v in row.items() if looks_col(k)), None)


def no_table(season, lot, root=P.ROOT):
    """What is wrong with an order that lists new views and does not say, where a program reads it, what one must see on them; or "". (An
    order whose table no program reads is told, or nobody looks at its looks.) A lot that passed is not asked, until its order changes."""
    import herocheck as HC
    build = Path(root) / "content" / season / "build"
    views, rows = HC.order_views(build, lot), view_rows(build / f"order-{lot}.md")
    lost = [v for v in views if not looks_cell(rows.get(v) or {})]
    if not lost or P.lot_stands(build, lot, root):
        return ""
    return (f'"views" lists {", ".join(lost[:6])}{" …" if len(lost) > 6 else ""}, and no table of the order says in which looks {"it is" if len(lost) == 1 else "they are"} drawn: '
            f'a row for each, in the table with the columns {VIEW} | … | {LOOKS}, and the ground behind it | … (build-order-template.md, "The new views")')


class Stills:
    """The stills of a kit. known: the hero's, guests: every other character's, both {name: [{"lot", "season", "whose": the other character's
    ID, "text": his looks in words or "", "said": the builder's own word is there ("look"), "row": every word of the still's row, "cell": the
    order's words, "listed", "in", "owed"}]}. asked: this season draws him in new views."""

    def __init__(self, kit, season, root=P.ROOT):
        import herocheck as HC
        self.known, self.guests, self.asked, root, heads = {}, {}, False, Path(root), collections.Counter()
        for order in sorted((root / "content").glob("*/build/order-*.md")):
            sid, build, lot = order.parents[1].name, order.parent, order.name[len("order-"):-3]
            head = P.read_header(order)[0] or {}
            views, page = [str(v) for v in head.get("views") or []], build / lot / "views.json"
            if not views and not page.is_file() or sid != season and not self.same_kit(kit, sid, root) or LO.replaced(build, lot):
                continue                                         # (a lot that a newer one replaces shows him as he was)
            others = HC.other_characters(sid, root) if SL.read_script(sid, root) else {}       # (a season made before there was a script has no cast)
            self.asked = self.asked or sid == season and any(not HC.whose(v, others) for v in views)
            cells, rows, seen, report = self.cells(order), self.rows(page), {}, build / f"hero-{lot}.json"
            if report.is_file():
                try:
                    seen = {v["view"]: HC.owed(report, v["view"], HC.known_as(v)) for v in json.loads(report.read_text(encoding="utf-8")).get("views") or []}
                except (ValueError, KeyError):
                    seen = {}
            passed = build / f"report-{lot}.md"
            is_in = passed.is_file() and R.state(passed, P.BUILD_APPROVE, root) == "pass" and not P.order_changed(build, lot, root)
            actor = {n: str(r.get("actor") or "").split("-")[0] for n, r in rows.items()}
            hero = actor.get("accepted")                         # he is who stands on the drawing the viewer knows: a guest's still is none of his
            for name in dict.fromkeys([*views, *rows]):
                row, (cell, said) = rows.get(name) or {}, cells.get(name) or ("", "")
                if name == "accepted":
                    continue
                whose = HC.whose(name, others) or (str(row["actor"]) if hero and actor.get(name, "") not in ("", hero) else "")
                (self.guests if whose else self.known).setdefault(name, []).append({
                    "lot": lot, "season": sid, "whose": whose, "text": str(row.get("look") or cell), "said": bool(row.get("look")), "cell": cell,
                    "row": words(f"{name} {said} {row.get('look') or ''}"), "listed": name in views, "in": is_in, "owed": seen.get(name, "it is not drawn yet"),
                    "look_of": str(next((v for k, v in row.items() if k.endswith("_of") and v), ""))})        # (whatever the row calls it: "…_of" names the pose)
                if not whose:
                    heads.update(frozenset(words(p)) for p in pieces(cell)[:1])
        self.heads = [h for h, n in heads.items() if n > 1]      # a word that heads two rows or more is the name of a look; "bright" in one is not

    @staticmethod
    def same_kit(kit, sid, root):
        try:
            return K.of_season(sid, root)["brand"] == kit["brand"]
        except (K.KitError, P.ComponentError, OSError, KeyError, ValueError):
            return False

    @staticmethod
    def rows(page):
        """{view: its row in a lot's views.json}. "The same" is the look of the row above, here too."""
        try:
            rows = {str(r["view"]): dict(r) for r in json.loads(page.read_text(encoding="utf-8"))["views"]} if page.is_file() else {}
        except (ValueError, KeyError, TypeError):
            return {}
        above = ""
        for r in rows.values():
            look = str(r.get("look") or "")
            r["look"] = above = re.sub(DITTO, above.split(";")[0].strip(), look, count=1, flags=re.I) if above and re.match(DITTO, look, re.I) else look
        return rows

    @staticmethod
    def cells(order):
        """{view: (its looks in the order's words, all the words of its row)}. "The same" is the row above; "as front-hand, …" is front-hand's."""
        rows, got, above = view_rows(order), {}, ""
        for name, r in rows.items():
            cell = looks_cell(r) or ""
            got[name] = above = above if re.match(DITTO, cell, re.I) else cell
        for _ in range(3):
            for name, cell in got.items():
                m = re.match(rf"as ({NAME})\b", cell)
                got[name] = got.get(m.group(1), cell) if m and m.group(1) != name else cell
        return {name: (cell, " ".join([cell, *map(str, rows[name].values())])) for name, cell in got.items()}

    def state(self, name):
        """(OK | WAIT | LOOK, a word on it): passed large; ordered, and not passed yet; drawn, and nobody asked for the look."""
        every = self.known.get(name) or self.guests[name]
        good = next((e for e in every if not e["owed"] or e["in"] and e["listed"]), None)
        if good:
            return "OK", good["lot"]
        e = next((e for e in every if e["listed"]), every[-1])
        return ("WAIT", e["lot"]) if e["listed"] else ("LOOK", e["owed"])

    def for_the_director(self, name):
        """True for a still that waits for nothing but the director's look: the fresh eye has passed it as it is now. The director gives
        that pass in the film itself, with the look at its key pictures (VP8 and VP16 in one call; producer.md §1c)."""
        import herocheck as HC
        every = self.known.get(name) or self.guests[name]
        e = next((e for e in every if e["listed"]), every[-1])
        return self.state(name)[0] == "WAIT" and e["owed"] == HC.DIRECTOR

    def looks(self, name, looks):
        """The page's looks this still shows; an empty set when it shows another one; None when no page says how he looks on it, or its words
        name no look at all (odd)."""
        every = self.known[name]
        told = [e for e in every if e["text"]]
        hits = set().union(*(shown(e["text"], looks) for e in told)) | {
            x for x in looks if words(x) and (words(x) <= words(name) or name in stills_in(x) or len(words(x)) > 1 and any(words(x) <= e["row"] for e in every))}
        return hits or (set() if any(e["said"] or any(h <= words(p) for h in self.heads for p in pieces(e["text"])) for e in told) else None)

    def others(self, name):
        """The stills that show the pose of this one in another look: their rows in views.json say so ("look_of"). The plainest stands
        last: of two that are "clean", the one with nothing else on him is taken."""
        got = [n for n, every in self.known.items() if n != name and any(e["look_of"] == name for e in every)]
        return sorted(got, key=lambda n: -min(len(words(e["text"].split(";")[0])) for e in self.known[n]))

    def begins(self, name, look):
        """True when the look says more than its first words, and this still shows those: "clean" of "clean, his rucksack full of flour"."""
        first, more = first_words(look)
        return more and bool(self.looks(name, [first]))

    def odd(self, name):
        """(the lot, its order's words) when these words name no look; None when there are none at all."""
        return next(((e["lot"], e["text"]) for e in self.known[name] if e["text"]), None)

    def drawn_as(self, name):
        text = next((e["text"] for e in self.known[name] if e["text"]), "")
        return ", ".join(pieces(text)) or text.split(";")[0].strip()


def read(page, kit, season, shots, length, root=P.ROOT):
    """Everything about one storyboard. shots: {letter: (from, to)}, the timing sheet's.
    Returns {"stills", "table", "bad", "pairs": {(view, look): {"view", "look", "shots", "seconds", "drawn"}}, "faults": [(shot, text)],
    "lost": {name: [shots]}, "silent": [shots], "unknown": {name: [shots]}: nobody says how he looks on it, "odd": the same, where the words
    of its row name no look, "loose": [(shot, text)]: nobody says which still shows what else is on him, "guests": {another character's
    still: [shots]}, "named": {every still: [shots]}, "blank": [(from, to)]: rows of the table that still hold the draft's words. A shot
    in whose seconds such a row lies is held to no look: what is left to fill in is one error of the page (sbcheck.py S7), not one a shot."""
    stills = Stills(kit, season, root)
    table, bad = looks_of(page, length)
    apart, loose = {}, {}                                                  # (a still, the looks on in a shot) -> [(shot, those looks)]; (a still, a look) -> [shots]
    names = list(dict.fromkeys(look for _, _, look in table if not look.startswith("<")))
    out = {"stills": stills, "table": table, "bad": bad, "pairs": {}, "faults": [], "lost": {}, "silent": [], "unknown": {}, "odd": {}, "guests": {}, "named": {},
           "blank": [(x, y) for x, y, look in table if look.startswith("<")]}
    text = P.section(Path(page).read_text(encoding="utf-8"), "Shots") or ""
    lines = {}
    for line in text.split("\n"):
        m = LINE_RE.match(line)
        if m:
            lines[m.group(1)] = lines.get(m.group(1), "") + line[m.end():]
    for shot, (a, b) in shots.items():
        line = lines.get(shot, "")
        got, lost, wrong_one = views_in(line, {**stills.known, **stills.guests}, names, stills.guests)
        for n in lost:
            out["lost"].setdefault(n, []).append(shot)
        for n in [n for n in got if n in stills.guests]:                  # another character's: its pass is asked for, his looks say nothing about it
            got.remove(n)
            out["guests"].setdefault(n, []).append(shot)
            out["named"].setdefault(n, []).append(shot)
        for n in wrong_one:
            who = stills.guests[n][-1]["whose"].replace("-", " ")
            out["faults"].append((shot, f'"he: view {n}": that is a still of the {who}, not of him. Behind "he:" stands one of his own, or "not in the picture"; '
                                        f'the other\'s stands behind its own name: "the {who}: view {n}"'))
        why = NO_STILL_RE.search(line)
        if not got and not lost and not wrong_one and not AWAY_RE.search(line) and not (why and len(why.group(1).split()) > 2):
            out["silent"].append(shot)
        if any(min(b, y) - max(a, x) > .005 for x, y in out["blank"]):
            for n in got:
                out["named"].setdefault(n, []).append(shot)
            continue
        on = [(max(a, x), min(b, y), look) for x, y, look in table if min(b, y) - max(a, x) > .005]
        here, whole, half, judged, wrong = list(dict.fromkeys(look for *_, look in on)), set(), [], True, False
        for n in got:
            out["named"].setdefault(n, []).append(shot)
            shows = stills.looks(n, names)
            if shows is None:
                out["odd" if stills.odd(n) else "unknown"].setdefault(n, []).append(shot)
                judged = False
                continue
            others = stills.others(n)                                      # the page names the pose, its table the look: another still may show the two together
            by_look = {x: c for x in here if x not in shows for c in others if x in (stills.looks(c, names) or ())}
            good = [x for x in here if x in shows or x in by_look]
            part = [x for x in here if x not in good and any(stills.begins(m, x) for m in [n, *others])]
            for c in dict.fromkeys(by_look.values()):
                out["named"].setdefault(c, []).append(shot)
            whole, half = whole | set(good), half + [(n, x) for x in part]
            for look in (good + part or here) if table else ():
                still = by_look.get(look, n)
                pair = out["pairs"].setdefault((still, look), {"view": still, "look": look, "shots": [], "seconds": 0, "drawn": look in good or look in part})
                pair["shots"].append(shot)
                pair["seconds"] += sum(y - x for x, y, k in on if k == look)
            if here and not good and not part and not why:
                wrong = True
                apart.setdefault((n, tuple(here)), []).append((shot, on))
        for n, look in half if not why else ():
            if look not in whole and not stills_in(look) & set(stills.known):
                loose.setdefault((n, look), []).append(shot)
        for x, y, look in on if got and judged and not wrong and not why else ():
            if y - x >= MOMENT and look not in whole and look not in [k for _, k in half]:
                out["faults"].append((shot, f'from {x:.2f} to {y:.2f} he is "{brief(look)}", and no still the line names ({", ".join(got)}) shows him so'))
    for (n, here), at in apart.items():                                    # one line for a still and a look nobody drew together, however many shots ask for it
        when = ", then ".join(f'"{brief(look)}"' + (f" ({x:.2f} to {y:.2f})" if len(at) == 1 else "") for x, y, look in at[0][1])
        when += f" ({sum(y - x for _, on in at for x, y, _ in on):.1f} s in {', '.join(shot for shot, _ in at)})" if len(at) > 1 else ""
        like, told = [m for m in stills.known if (stills.looks(m, names) or set()) & set(here)], next((e for e in stills.known[n] if e["text"]), None)
        out["faults"].append((at[0][0], f'shows him {when}, and the still it names, {n}, shows him "{stills.drawn_as(n)}": nobody drew {n} "{brief(here[0])}". '
                                        'Draw it (a new view in the lot\'s order: "views"; hero-drawing.md §1), or name a still of that look'
                                        + (f" ({', '.join(like[:6])}{' …' if len(like) > 6 else ''})" if like else "")
                                        + '; when a viewer sees too little of him for that, say so in the line: "no still: <why>"'
                                        + ("" if not told or told["said"] else f'. (These are the words of the order, lot {told["lot"]}: when they mean the look he has here, call it so in the table)')))
    out["faults"].sort(key=lambda fault: list(shots).index(fault[0]))
    out["loose"] = [(at[0], f'{n} is drawn "{stills.drawn_as(n)}", and what else is on him there ("{brief(look)}"; {", ".join(at)}) is on no still that the line or the table names: '
                            'name the one that shows it behind the look, in brackets: "clean, his rucksack full of flour (flour-pack)"') for (n, look), at in loose.items()]
    return out


def near(name, known):
    like = difflib.get_close_matches(name, sorted(known), 2)
    return f": nearest {', '.join(like)}" if like else ""


def main(argv=None, root=P.ROOT):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or args[0].startswith("-"):
        print(__doc__)
        return 0 if {"-h", "--help"} & set(args) else 2
    page = P.id_path(args[0], root) if "/" not in args[0] else Path(args[0])
    if not page or not Path(page).is_file():
        print(f"ERROR stills - no storyboard {args[0]}")
        return 1
    head = P.read_header(page)[0] or {}
    season = P.series_of(str(head.get("episode")))
    try:
        kit = K.of_season(season, root)
        shots = {r["id"].strip(): (float(r["start"]), float(r["end"])) for r in H.table(page, "Timing sheet", strict=True) if r["track"].strip() == "shot"}
    except (K.KitError, P.ComponentError, KeyError, ValueError) as e:
        print(f"ERROR stills - {e}")
        return 1
    got = read(page, kit, season, shots, head.get("duration_s"), root)
    errors = 0
    for msg in got["bad"] or ([] if got["table"] else [f'no table {FORM}: the pairs of a view and a look cannot be told']):
        print(f"ERROR stills - {msg}")
        errors += 1
    if got["blank"]:
        print(f'ERROR stills - his look is not written yet in the table "{TITLE}": {", ".join(f"{x:.2f} to {y:.2f}" for x, y in got["blank"])}. The shots there are held to no look')
        errors += 1
    for p in sorted(got["pairs"].values(), key=lambda p: -p["seconds"]):
        state, who = got["stills"].state(p["view"])
        word = "ERROR" if not p["drawn"] else "OK" if state == "OK" else "WAIT" if state == "WAIT" else "WARN"
        why = (f'nobody drew it: the still is "{got["stills"].drawn_as(p["view"])}"' if not p["drawn"] else f"passed ({who})" if state == "OK" else
               f"waits for the lot {who}" if state == "WAIT" else f"in no order's \"views\"; {who}")
        errors += word == "ERROR"
        print(f"{word} stills {p['view']} · {brief(p['look'])}: {p['seconds']:.1f} s in {', '.join(p['shots'])}: {why}")
    for n, at in got["guests"].items():
        state, who = got["stills"].state(n)
        word = {"OK": "OK", "WAIT": "WAIT"}.get(state, "WARN")
        print(f"{word} stills {n} (the {got['stills'].guests[n][-1]['whose'].replace('-', ' ')}) in {', '.join(at)}: " + (f"passed ({who})" if state == "OK" else f"waits for the lot {who}" if state == "WAIT"
              else f"in no order's \"views\"; {who}"))
    for shot, why in got["faults"]:
        if why.startswith('"he: view'):
            print(f"ERROR stills {shot} {why}")
            errors += 1
    for shot, why in got["loose"]:
        print(f"WARN stills {shot} {why}")
    for n, at in got["odd"].items():
        lot, cell = got["stills"].odd(n)
        print(f'INFO stills {n}: its row in the order of the lot {lot} says "{cell[:80]}", and that names no look ({", ".join(at)}): is it the look he has there?')
    for n, at in got["unknown"].items():
        print(f"WARN stills {n}: no page says what he looks like on it ({', '.join(at)}): \"look\" in its row of the lot's views.json")
    for n, at in got["lost"].items():
        print(f"ERROR stills {n}: no order and no lot's stills have it ({', '.join(at)}){near(n, got['stills'].known)}")
        errors += 1
    if got["silent"] and got["stills"].asked:
        print(f"ERROR stills - {', '.join(got['silent'])}: which still is he drawn from? \"view <name>\", or \"he: not in the picture\"")
        errors += 1
    print(json.dumps({"errors": errors, "pairs": len(got["pairs"]), "shots": len(shots)}))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
