#!/usr/bin/env python3
"""Check a story plan or a season plan by program (plan/story/story-process.md §10; steps 1 and 2 of
the story process).

Usage:
    python3 src/story/storycheck.py <story_id | season_id | path/to/story.md | path/to/season.md>
    python3 src/story/storycheck.py <season_id> --brief | --outline | --script
    python3 src/story/storycheck.py <season_id> --outlines        (an older season: the path of its outlines.md)

What a format's pages look like is not in this program: it is in the format's pack (plan/story/packs/<format>.md,
read by src/story/packlib.py): the headings, the tables, the fields, the kinds of beat, the rules of the beats and
their numbers. This program names no format. A page a pack does not hold is "not built yet" for that format.

Step 1, a story plan (components/stories/<story_id>/story.md): the header, every cell filled, the rules,
the seasons, the new elements against the brand's element library, the stock of ideas (when the pack has one), the
summary's length, the three pitches, the size of the page.
Step 2, a season plan (the Story writer's plan.md; an older season: content/<season_id>/season.md): the header and
its story plan, the ideas, the episodes and spares, the variety between neighbours, the new things against
the story plan and the library, the season's line, the element changes.
Between steps 2 and 3, for a format whose pack outlines an episode before its script (SW15 outline_episode): the
outline of every episode (outline.md): its fields, and its steps in order, one line each, counted against the length.
Step 3, a script draft (an older season: content/<season_id>/outlines.md): one section per episode of the season
plan; the fields; the beats' times; then the pack's rules of the beats, in the pack's order. The numbers of those
rules are the pack's "pace" numbers, and the producer may change them for a season with a "pace" block in the
season brief (the numbers of the season itself come from its order page, input/<id>.md:
src/common/orderlib.py; an older outlines page, or a draft converted from one, holds that block in its own header).
A season's brief (--brief): the header against the order page, the "pace" block, and the pace of the last locked season of
the same story, counted from its script: a number that lets the new season go more than a tenth slower is a warning.
It counts what can be counted. It can't judge whether the story is good: the review does that
(story-process.md §6, §7, §9).

Output: one line per finding, 'ERROR|WARN|INFO <check> <row> <message>'; the last line is a JSON summary.
Exit code 1 when there is an error.
"""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import elements as E
import header as H
import orderlib as O
import packlib as PK
import prodlib as P
import records as R
import scriptlib as SL

def story_id(sid, root=P.ROOT):
    """The match of a story ID, <brand>-<format><n>, for the formats that have a pack; None when it is not one."""
    formats = "|".join(re.escape(f) for f in PK.ids(root)) or "-"
    return re.match(rf"^(?P<brand>[a-z]{{2,4}})-(?P<format>{formats})(?P<n>[0-9]+)$", str(sid or ""))


def id_forms(root=P.ROOT):
    """'<brand>-long<n> or <brand>-short<n>': how a message names a story ID."""
    return " or ".join(f"<brand>-{f}<n>" for f in PK.ids(root))


STATUSES = ("draft", "in_review", "approved")
EMPTY = {"", "…", "...", "tbd", "todo", "-", "—", "–", "n/a", "?"}
SEASONS = (4, 5)                     # of a story plan whose order page does not say (one from before the order page)
MAX_PAGE_WORDS = 900
PITCH_WORDS = (60, 350)
PITCH_RE = re.compile(r"^###\s+Pitch\s+([A-Z])\b\s*[:.]?\s*(.*?)\s*$", re.M)
SENTENCE_RE = re.compile(r"[.!?]+[\"'”’)\]]*(?=\s|$)")

def blank(cell):
    """True for a cell nobody filled in: empty, '…', 'TBD', or a template note like '<the dream>'."""
    c = str(cell or "").strip().strip("*_`").strip()
    return c.lower() in EMPTY or (c.startswith("<") and c.endswith(">"))


def words(text):
    """The number of words in a piece of Markdown (table lines and marks don't count)."""
    return sum(1 for w in re.split(r"[\s|]+", text or "") if re.search(r"[^\W_]", w))


def body_lines(text):
    """The lines of a section that are real text: no blank lines, no template notes."""
    return [l for l in (text or "").split("\n") if l.strip() and not blank(l)]


def table(rep, path, heading, cols, check):
    """The rows of a table, or None after an ERROR (missing, broken, or a changed head row)."""
    try:
        rows = H.table(path, heading, strict=True)
    except ValueError as e:
        rep.error(check, "-", str(e).split(": ", 1)[-1])
        return None
    if rows and list(rows[0].keys()) != cols:
        rep.error(check, "-", f"the head row under \"{heading}\" must be: {' | '.join(cols)}")
        return None
    return rows


def has_component(kind, cid, root):
    """True when the component file exists (a bad ID is simply 'no such component')."""
    try:
        return bool(cid) and P.component_path(kind, cid, root).is_file()
    except P.ComponentError:
        return False


def ids_in(cell):
    return [E.clean_id(x) for x in re.split(r"[,;]", cell) if E.clean_id(x)]


# ---------- process 3: drafts, briefs and pass records (plan/story/story-writer.md) ----------
APPROVE = "SW10 approve"                     # the function whose pass record approves a page
BRIEF_FOR = ("story", "season")


def approved(path, h, root=P.ROOT):
    """True when a page is approved: the one rule is elements.is_approved (a page under components/stories/ only by its
    pass record; a typed status approves nothing)."""
    return E.is_approved(path, h, root)


def check_draft(h, rep):
    """A process-3 page carries a draft number, and no status: the status comes from the records."""
    if not isinstance(h.get("draft"), int) or isinstance(h.get("draft"), bool) or h["draft"] < 1:
        rep.error("header", "draft", f"draft is {h.get('draft')!r}: a whole number from 1 (each rewrite adds 1)")
    if "status" in h:
        rep.error("header", "status", "a process-3 page has no \"status\": src/story/approve.py records the approval")


def brief_moved(page, h, root=P.ROOT):
    """"" when the brief and the order a page was made from are still the ones its approval saw; else the reason.
    The order page gives the inputs (the episodes, the lengths, the setting, the characters …) and the brief the words
    and the pace: a page is checked against both. The approval record keeps the brief's hash, and one hash of the
    shared inputs the story OBEYS (orderlib.story_hash). When one of them changes, the page is approved again (by the
    producer, who changed it). An input the story is only told (the look card, the music) changes nothing here."""
    ref = (h.get("made_from") or {}).get("brief")
    last = R.latest(page, APPROVE, root)
    if not ref or not last or last.get("verdict") != "pass" or not last.get("brief_hash"):
        return ""
    b = Path(root) / str(ref)
    if not b.is_file() or R.file_hash(b) != last["brief_hash"]:
        return (f"{ref} changed after {P.rel(Path(page), root)} was approved against it: a changed order is the producer's "
                f"decision, so the producer approves the page again against the brief as it is now")
    if last.get("order_hash"):
        oh, problem = O.read(h.get("id"), root)
        if problem or O.story_hash(oh) != last["order_hash"]:
            return (f"{P.rel(O.path_of(h.get('id'), root), root)} changed an input the story obeys after {P.rel(Path(page), root)} was "
                    f"approved: the producer reads the page against the order as it is now, then approves it again, or the "
                    f"writer revises it" + (f" ({problem})" if problem else ""))
    return ""


ABOVE = (("plan", "the season plan"), ("outline", "the outline"))     # the pages a page may be made from, by their key in "made_from"


def above_state(page, h, root=P.ROOT):
    """("", "") when the pages a page was made from (its season plan, its outline) are still the ones its approval saw;
    else ("changed" | "gone", the reason). The approval record keeps their hashes (approve.py; an
    older record keeps none, and nothing is said). A page above that changed and was approved again was not read
    against this one: the producer reads this page against it and approves it again, or the writer revises it. A page
    above that is gone comes back first."""
    last = R.latest(page, APPROVE, root)
    made = h.get("made_from") if isinstance(h.get("made_from"), dict) else {}
    if not last or last.get("verdict") != "pass":
        return "", ""
    here = P.rel(Path(page), root)
    for key, what in ABOVE:
        ref, was = made.get(key), last.get(f"{key}_hash")
        if not ref or not was:
            continue
        if not (Path(root) / str(ref)).is_file():
            return "gone", (f"{what} ({ref}) is gone, and {here} was approved against it: bring it back as it was "
                            f"(git checkout -- {ref}); a page of a season is never deleted")
        if R.file_hash(Path(root) / str(ref)) != was:
            return "changed", (f"{what} ({ref}) changed after {here} was approved against it: the producer reads "
                               f"{here} against {what} as it is now, then approves it again, or the writer revises it")
    return "", ""


def above_moved(page, h, root=P.ROOT):
    """The reason of above_state, or ""."""
    return above_state(page, h, root)[1]


def same_season(h, season, rep, what):
    """A page made from a season plan says the same story and season number as the plan, and has a title: the lock
    copies all three into the movie script."""
    for key in ("story", "season_no"):
        if h.get(key) != season.get(key):
            rep.error("header", key, f"the {what}'s \"{key}\" is {json.dumps(h.get(key))}; its season plan says {json.dumps(season.get(key))}")
    if blank(h.get("title")):
        rep.error("header", "title", "the title is not filled in")


def later_seasons(h, root=P.ROOT):
    """The numbers of the story plan's seasons after this one."""
    try:
        rows = H.table(E.story_path(str(h.get("story") or "-"), root), "The seasons", strict=True)
        here = int(str(h.get("season_no")))
    except (ValueError, OSError):
        return []
    return sorted(int(r["No"].strip()) for r in rows if r.get("No", "").strip().isdigit() and int(r["No"].strip()) > here)


def with_order(bh, oid, rep, root=P.ROOT):
    """The brief's header with the order's numbers in it (episodes, spares, length_s, platforms, language, voice …).
    The order page is the one place of a number: a brief written before the order page existed may repeat one, and it
    must then be the same. {} after an ERROR."""
    oh, problem = O.read(oid, root)
    if problem:
        rep.error("order", "-", problem)
        return {}
    numbers = {k: v for k, v in O.story_numbers(oh).items() if v is not None}
    for k, v in numbers.items():
        mine = bh.get(k)
        if mine is not None and (E.brand_of(mine) if k in ("brand", "theme") else mine) != v:
            rep.error("order", k, f"the brief says {k} {mine!r}, and the order page says {v!r}: the order page is the one place of it")
    return {**bh, **numbers}


def brief_of(h, rep, want, root=P.ROOT):
    """The header of the brief a process-3 page was made from (its header's made_from.brief); {} after an ERROR."""
    ref = (h.get("made_from") or {}).get("brief")
    if not ref:
        rep.error("brief", "-", 'the header\'s "made_from" names no brief: {"made_from": {"brief": "<path>", …}}')
        return {}
    bh, problem = P.read_header(Path(root) / str(ref))
    if problem:
        rep.error("brief", "-", problem)
        return {}
    if bh.get("type") != "brief" or bh.get("for") != want:
        rep.error("brief", "-", f"{ref} is not the brief of a {want} (\"type\": \"brief\", \"for\": \"{want}\")")
        return {}
    return with_order(bh, h.get("id"), rep, root)


def nothing_after(n, h, root=P.ROOT):
    """True for a season of one film with no season after it in its story: nothing can be seen a second time in it, and nothing it plants can
    be paid off. A season of one film in a longer story is held to what every season is."""
    return n == 1 and not later_seasons(h, root)


def seasons_asked(order, rep):
    """(fewest, most) seasons the order of this story asks for. An older page has none: a story plan's usual ones. None: what the order says is no answer."""
    v = order.get("seasons")
    if v is None:
        return SEASONS
    if isinstance(v, list) and len(v) == 2 and all(isinstance(x, int) and not isinstance(x, bool) and x > 0 for x in v):
        return tuple(v)
    rep.error("order", "seasons", f"the order says \"seasons\": {json.dumps(v, ensure_ascii=False)}. It is two numbers, [fewest, most]: [4, 5], or [1, 1] for one season")
    return None


def films(order):
    """How many films a plan takes its ideas for: the order's episodes and its spares (None: the order does not say)."""
    n, spares = order.get("episodes"), order.get("spares")
    return n + (spares if isinstance(spares, int) else 0) if isinstance(n, int) else None


def season_before(h, root=P.ROOT):
    """The season a new one is measured against: the last locked one before it, of the same story and in the same format, as
    scriptlib.read_script gives it. None when there is none: a first season has only the format's own numbers."""
    last, no = None, h.get("season_no")
    for path in sorted((Path(root) / "components" / "stories" / str(h.get("story") or "-")).glob("*/script.md")):
        s = SL.read_script(path, root)
        n = (s or {}).get("header", {}).get("season_no")
        if s and s["lock"] == "locked" and s["header"].get("format") == h.get("format") and isinstance(n, int) \
                and isinstance(no, int) and n < no and (last is None or n > last["header"]["season_no"]):
            last = s
    return last


def against_the_last(h, script, pace, rep, root=P.ROOT):
    """A season that was passed is the floor of the next one: how fast the last locked season of this story went in its slowest
    episode, and a warning for every pace number that lets the new one go more than a tenth slower. The numbers are the season's
    own script's, counted now: none stands in the core. The brief is held against it; the script is then held to the brief's numbers."""
    last = season_before(h, root)
    if last is None:
        return
    episodes = {}
    for n, ep in last["episodes"].items():
        try:
            episodes[n] = [(float(b["start"]), float(b["end"]), b["kind"].lower(), b["link"].lower(), int(b["n"])) for b in ep["beats"]]
        except ValueError:                           # an older script's row without a number: that episode says nothing
            continue
    before, sid = PK.reached(script["rules"], {n: rows for n, rows in episodes.items() if rows}), last["header"].get("id")
    counts, ln = {name for name, kind in PK.speeds(script["rules"]).items() if kind == "turns"}, h.get("length_s")
    film_s = ln[0] if isinstance(ln, list) and len(ln) == 2 and all(isinstance(x, (int, float)) for x in ln) else None      # (the shortest film: a count that a longer one needs would refuse it)
    if before:
        rep.info("pace", sid, "the last locked season of this story, in its slowest episode for each number: "
                              + ", ".join(f"{name} {v:.3g}{' a minute' if name in counts else ''} (episode {ep})" for name, (v, ep) in before.items()))
    for name, side, now, v, ep, keep in PK.slower(script["rules"], pace, before, film_s):
        here = f" in a film of {film_s:g} s" if name in counts else ""
        rep.warn("pace", name, f"this season may {'go down' if side == 'least' else 'go up'} to {now:g}{here}; {sid} was never "
                               f"{'below' if side == 'least' else 'over'} {'what makes ' if here else ''}{v:.3g}{here} (episode {ep}), so the new season may be slower than "
                               f"it was. Write \"{name}\": {keep:g} (or stricter) into the brief's \"pace\" block, or say in the "
                               f"brief why this season goes slower")


def check_brief(path, rep, root=P.ROOT):
    """SW1's output: the producer's brief, a file of its own: the words that go with the order page. The numbers are on
    the order page, whose story part is checked here too (never its production part)."""
    path = Path(path)
    h, problem = P.read_header(path)
    if problem:
        rep.error("header", "-", problem)
        return {}
    kind = h.get("for")
    out = {"brief": h.get("id"), "for": kind}
    if kind not in BRIEF_FOR:
        rep.error("header", "for", f"\"for\" is {kind!r}: a brief is for a story or for a season")
        return out
    oh, problem = O.read(h.get("id"), root)
    if problem:
        rep.error("order", "-", problem)
        return out
    if oh.get("for") != kind:
        rep.error("order", "for", f"the order is for a {oh.get('for')}, the brief for a {kind}")
    O.check(oh, rep, root, "story")
    h = with_order(h, h.get("id"), rep, root)
    if PK.page(h.get("format"), "story_plan", root) is None:
        rep.error("order", "shared.episodes.format", f"format is {h.get('format')!r}: {PK.one_of(PK.having('story_plan', root))}")
    if kind == "story":
        if not story_id(h.get("id"), root):
            rep.error("header", "id", f"the ID {h.get('id')!r} is not {id_forms(root)}")
    else:
        if not SEASON_ID_RE.match(str(h.get("id") or "")):
            rep.error("header", "id", f"the ID {h.get('id')!r} is not <brand>-s<nn>")
        if not isinstance(h.get("season_no"), int):
            rep.error("header", "season_no", "season_no is the season's number in the story plan")
        for key in ("story", "season_no"):
            if h.get(key) != oh.get(key):
                rep.error("order", key, f"the brief says {key} {h.get(key)!r}, the order {oh.get(key)!r}")
        script = PK.page(h.get("format"), "script", root)         # the season's own pace numbers are said wrong here,
        if script:                                                  # at the first check, not two pages later at the script's
            pace, problems = PK.pace_of(script["pace"], h.get("pace"))
            for name, message in problems:
                rep.error("pace", name, message)
            if not problems:
                against_the_last(h, script, pace, rep, root)
    text = path.read_text(encoding="utf-8")
    body = text[text.find("```", text.find("```json") + 7) + 3:]
    real = [l for l in body_lines(body) if not l.startswith(("#", ">", "<!--"))]
    if len(real) < 3:
        rep.error("brief", "-", "the brief is not written: what this is, what is fixed, what is free")
    if kind == "season" and season_before(h, root) and not body_lines(P.section(text, "What is used up")):
        rep.warn("brief", "used-up", "the part \"What is used up\" is empty or not there, and the story has a season before this one: its big gags, escapes and "
                                     "tricks, one line each. The writer reads it, and the story reviewer after the cold read; else the new season shows them again")
    rep.info("summary", h.get("id") or "-", f"the brief of a {kind}: {P.plural(len(real), 'line')}")
    return out


def check(path, rep, root=P.ROOT):
    path = Path(path)
    h, problem = P.read_header(path)
    if problem:
        rep.error("header", "-", problem)
        return {}
    text = path.read_text(encoding="utf-8")
    sid, fmt = h.get("id"), h.get("format")
    out = {"story": sid, "format": fmt}

    # ---- the header ----
    if h.get("type") != "story":
        rep.error("header", "type", f"type is {h.get('type')!r}, not 'story'")
    m = story_id(sid, root)
    if not m:
        rep.error("header", "id", f"the ID {sid!r} is not {id_forms(root)}")
    else:
        if path.name == "story.md" and path.parent.name != sid and path.parent.parent.name == "stories":
            rep.error("header", "id", f"the ID {sid!r} is not the folder's name {path.parent.name!r}")
        if m.group("format") != fmt:
            rep.error("header", "format", f"the ID says {m.group('format')!r}, the header says {fmt!r}")
    shape = PK.page(fmt, "story_plan", root)
    if shape is None:
        rep.error("header", "format", f"format is {fmt!r}: a story plan is {PK.one_of(PK.having('story_plan', root))}")
        return out
    p3 = h.get("process") == 3
    if p3:
        check_draft(h, rep)
    elif h.get("status") not in STATUSES:
        rep.error("header", "status", f"status is {h.get('status')!r}, not one of: {', '.join(STATUSES)}")
    brand = E.brand_of(h.get("brand"))
    for kind, cid in (("brand", brand), ("theme", E.brand_of(h.get("theme")))):
        if not has_component(kind, cid, root):
            rep.error("header", kind, f"no {kind} component {cid!r}")
    if blank(h.get("title")):
        rep.error("header", "title", "the title is not filled in")

    # ---- the brief: a file of its own (process 3), or section 0 of an older page ----
    b = {}
    if p3:
        b = brief_of(h, rep, "story", root)
        for kind, mine in (("brand", brand), ("theme", E.brand_of(h.get("theme")))):
            if b and b.get(kind) != mine:
                rep.error("order", kind, f"the story plan's {kind} is {mine!r}, the order's is {b.get(kind)!r}")
    elif not body_lines(P.section(text, "The brief (the producer)")):
        rep.error("brief", "-", "section 0, the producer's brief, is not filled in")

    # ---- the fields of the plan (the pack names them: a premise, an engine …) ----
    heading, fields = shape["fields"]["heading"], shape["fields"]["rows"]
    rows = table(rep, path, heading, ["Field", "Text"], "premise")
    if rows is not None:
        got = {r["Field"].strip(): r["Text"] for r in rows}
        for f in fields:
            if f not in got:
                rep.error("premise", f, f"the row \"{f}\" is missing under \"{heading}\"")
            elif blank(got[f]):
                rep.error("premise", f, "not filled in")

    # ---- the rules ----
    heading, lo, hi = shape["rules"]["heading"], shape["rules"]["least"], shape["rules"]["most"]
    rules = [m.group(1) for m in re.finditer(r"^\s*[0-9]+\.\s+(.*)$", P.section(text, heading) or "", re.M) if not blank(m.group(1))]
    if not lo <= len(rules) <= hi:
        rep.error("rules", "-", f"{P.plural(len(rules), 'rule')} under \"{heading}\": it takes {lo} to {hi}")

    # ---- the new elements ----
    lib, problem = E.load(brand, root)
    if problem and has_component("brand", brand, root):
        rep.error("elements", "library", problem)
    known = {r["ID"]: r for r in lib}
    new = table(rep, path, E.PLAN_HEADING, E.PLAN_COLS, "elements") or []
    new_ids = {}
    for r in new:
        eid = r["ID"]
        if blank(eid) or not E.ELEMENT_ID_RE.match(eid):
            rep.error("elements", eid or "-", "an element ID has small letters, digits and '-' only")
            continue
        if eid in new_ids:
            rep.error("elements", eid, "listed twice")
            continue
        new_ids[eid] = r
        if eid in known and (known[eid]["From"].split() or [""])[0] != sid:
            rep.error("elements", eid, f"already in the library (from {known[eid]['From']}): name it in \"New\", don't define it again")
        if r["Kind"].strip() not in E.KINDS:
            rep.error("elements", eid, f"the kind {r['Kind']!r} is not one of: {', '.join(E.KINDS)}")
        for col in ("Name", "What it is", "Rule", "Limit"):
            if blank(r[col]):
                rep.error("elements", eid, f"\"{col}\" is not filled in")

    # ---- the seasons ----
    seasons = table(rep, path, "The seasons", shape["season_cols"], "seasons") or []
    n = len(seasons)
    out.update(seasons=n, new_elements=len(new_ids))
    asked = seasons_asked(b, rep)
    fewest, most = asked or SEASONS
    if seasons and asked and not fewest <= n <= most:
        rep.error("seasons", "-", f"{P.plural(n, 'season')}: " + (f"the order of this story says {fewest}" + (f" to {most}" if most > fewest else "")
                                                                   if b.get("seasons") else f"a story plan has {fewest} or {most}"))
    named = set()
    for k, r in enumerate(seasons, 1):
        no = r["No"].strip()
        if no != str(k):
            rep.error("seasons", no or k, f"row {k} has the number {no!r}: the seasons are numbered 1, 2, 3 … in order")
        for col in (c for c in shape["season_cols"] if c != "No"):
            if col in shape.get("last_row_open", ()) and k == n and r[col].strip() in ("—", "-", "–"):
                continue
            if blank(r[col]):
                rep.error("seasons", k, f"\"{col}\" is not filled in")
        ids = ids_in(r["New"]) if not blank(r["New"]) else []
        named.update(ids)
        for eid in ids:
            if eid not in new_ids and eid not in known:
                rep.error("seasons", k, f"\"New\" names {eid!r}: it is not in section 4 and not in the element library")
        if not any(eid in new_ids and new_ids[eid]["Season"].strip() == str(k) for eid in ids):
            rep.error("seasons", k, "brings nothing new: \"New\" must name at least one element of section 4 whose season this is")
        for lst in shape.get("season_lists", ()):            # a cell that is a list: it has at least so many items
            if not blank(r[lst["col"]]):
                items = [g for g in r[lst["col"]].split(lst["sep"]) if not blank(g)]
                if len(items) < lst["least"]:
                    rep.error("seasons", k, f"\"{lst['col']}\" has {len(items)} (with '{lst['sep']}' between them): it takes {lst['least']}")
    for eid, r in new_ids.items():
        s = r["Season"].strip()
        if not s.isdigit() or not 1 <= int(s) <= max(n, 1):
            rep.error("elements", eid, f"its season {s!r} is not a season of this plan")
        elif eid not in named:
            rep.warn("elements", eid, f"no season's \"New\" names it: is it needed?")

    # ---- the stock of ideas (a pack that has one) ----
    if "ideas" in shape:
        stock = shape["ideas"]
        heading, cols, least = stock["heading"], stock["cols"], PK.ideas_needed(stock, films(b) and films(b) * max(n, fewest))      # (the order's count is one season's)
        ideas = table(rep, path, heading, cols, "ideas")
        if ideas is not None:
            full = [r for r in ideas if not any(blank(r[c]) for c in cols if c != stock["number_col"])]
            out["ideas"] = len(full)
            if len(full) < least:
                rep.error("ideas", "-", f"{len(full)} filled-in ideas (of {len(ideas)} rows): it takes at least {least}")
            kinds = Counter(r[stock["kind_col"]].strip().lower() for r in full)
            if full and len(kinds) < min(stock["kinds_warn"], least):
                rep.warn("ideas", "-", f"only {P.plural(len(kinds), 'kind')} of {stock['of']}: {', '.join(kinds)}")
            if full and kinds.most_common(1)[0][1] > stock["share_warn"] * len(full):
                top, c = kinds.most_common(1)[0]
                rep.warn("ideas", "-", f"{c} of {len(full)} ideas are the kind \"{top}\"")

    # ---- the summary ----
    heading, most = shape["summary"]["heading"], shape["summary"]["most"]
    summary = " ".join(body_lines(P.section(text, heading)))
    count = len(SENTENCE_RE.findall(summary))
    if not summary:
        rep.error("summary", "-", f"\"{heading}\" is not filled in")
    elif count > most:
        rep.error("summary", "-", f"{count} sentences under \"{heading}\": at most {most}")

    # ---- the pitches ----
    pitches = P.section(text, "The pitches") or ""
    if p3:                                          # process 3: the pitches are SW2's output, a file of their own
        pf = path.parent / "pitches.md"
        pitches = pf.read_text(encoding="utf-8") if pf.is_file() else ""
        if not pitches:
            rep.error("pitches", "-", f"no {P.rel(pf, root)}: the three pitches come first (SW2)")
    found = list(PITCH_RE.finditer(pitches))
    letters = [m.group(1) for m in found]
    for letter in "ABC":
        if letter not in letters:
            rep.error("pitches", letter, f"no \"### Pitch {letter}: <name>\"")
    for k, m in enumerate(found):
        end = found[k + 1].start() if k + 1 < len(found) else len(pitches)
        count = words("\n".join(body_lines(pitches[m.end():end])))
        if blank(m.group(2)):
            rep.error("pitches", m.group(1), "the pitch has no name")
        if count < PITCH_WORDS[0]:
            rep.error("pitches", m.group(1), f"{P.plural(count, 'word')}: a pitch is half a page (at least {PITCH_WORDS[0]} words)")
        elif count > PITCH_WORDS[1]:
            rep.warn("pitches", m.group(1), f"{count} words: a pitch is half a page (at most about {PITCH_WORDS[1]})")
    if h.get("pitch_chosen") not in letters:
        rep.error("pitches", "chosen", f"the header's pitch_chosen is {h.get('pitch_chosen')!r}: it names the pitch the plan develops")

    # ---- the size of the page ----
    page = sum(words(P.section(text, s)) for s in shape["page"])
    out["words"] = page
    if page > MAX_PAGE_WORDS:
        rep.warn("size", "-", f"the page has {page} words (the pitches and the ideas don't count): keep it under {MAX_PAGE_WORDS}")
    rep.info("summary", sid or "-", f"a {fmt} story: {P.plural(n, 'season')}, {P.plural(len(new_ids), 'new element')}, {page} words on the page")
    return out


# ---------- step 2: the season plan ----------
SEASON_ID_RE = re.compile(r"^(?P<brand>[a-z]{2,4})-s[0-9]+$")
THINGS_COLS = ["Element", "First seen", "Used in", "What it decides", "Build size"]
CHANGE_COLS = ["ID", "Kind", "Name", "What it is", "Rule", "Limit", "Change"]
SIZES = ("S", "M", "L")


LATER_RE = re.compile(r"\bseasons?\s+([0-9]+)", re.I)                                   # what a table says of a later season: "season 2"


def numbers(cell):
    return [int(x) for x in re.findall(r"[0-9]+", cell)]


def check_changes(rep, path, known, sid):
    """The table "Element changes" of a season plan or of the outlines; returns the IDs marked "new"."""
    changes = table(rep, path, "Element changes", CHANGE_COLS, "changes") or []
    new_here = set()
    for r in changes:
        eid = E.clean_id(r["ID"])
        if not E.ELEMENT_ID_RE.match(eid):
            rep.error("changes", eid or "-", "an element ID has small letters, digits and '-' only")
            continue
        for col in CHANGE_COLS[1:]:
            if blank(r[col]):
                rep.error("changes", eid, f"\"{col}\" is not filled in")
        if r["Kind"].strip() not in E.KINDS:
            rep.error("changes", eid, f"the kind {r['Kind']!r} is not one of: {', '.join(E.KINDS)}")
        E.warn_drawing(rep, eid, r["Limit"])
        is_new = r["Change"].strip().lower() == "new"
        mine = eid in known and (known[eid]["From"].split() or [""])[0] == sid
        if is_new and eid in known and not mine:
            rep.error("changes", eid, f"\"new\", but the library already has it (from {known[eid]['From']})")
        elif not is_new and eid not in known:
            rep.error("changes", eid, "a change to an element the library doesn't have: is it \"new\"?")
        if is_new:
            new_here.add(eid)
    return new_here


def season_story(h, rep, root=P.ROOT):
    """(the story's header, the element IDs its plan promises this season), or (None, []) after an ERROR."""
    sh, row, bad = O.place(h, h.get("format"), root)
    for key, why in bad:
        rep.error("header", key, why)
    return sh, ids_in(row.get("New", "")) if row else []


def later_promises(h, root=P.ROOT):
    """{element: season number}: what the story plan promises for a season after this one."""
    try:
        rows = H.table(E.story_path(str(h.get("story") or "-"), root), "The seasons", strict=True)
        here = int(str(h.get("season_no")))
    except (ValueError, OSError):
        return {}
    out = {}
    for r in rows:
        no = r.get("No", "").strip()
        if no.isdigit() and int(no) > here:
            for eid in ids_in(r.get("New", "")):
                out.setdefault(eid, int(no))
    return out


def check_season(path, rep, root=P.ROOT):
    path = Path(path)
    h, problem = P.read_header(path)
    if problem:
        rep.error("header", "-", problem)
        return {}
    text = path.read_text(encoding="utf-8")
    sid, fmt = h.get("id"), h.get("format")
    out = {"season": sid, "format": fmt, "step": PK.step_of(fmt, "season_plan", 2, root)}

    # ---- the header ----
    p3 = h.get("type") == "season_plan"             # process 3: the Story writer's own page, plan.md, beside its brief
    if p3:
        if h.get("process") != 3:
            rep.error("header", "type", 'a "season_plan" page has "process": 3')
        check_draft(h, rep)
    elif h.get("type") != "season" or h.get("process") != 2:
        rep.error("header", "type", 'the header must have "type": "season_plan" and "process": 3 (or, an older page, '
                                    '"type": "season" and "process": 2)')
    if not SEASON_ID_RE.match(str(sid or "")) or (path.name in ("season.md", "plan.md") and path.parent.name != sid):
        rep.error("header", "id", f"the ID {sid!r} is not <brand>-s<nn>, or not the folder's name")
    shape = PK.page(fmt, "season_plan", root)
    if shape is None:
        rep.error("header", "format", f"the season plan of a {fmt!r} season is not built yet (only: {', '.join(PK.having('season_plan', root))})")
        return out
    brief = brief_of(h, rep, "season", root) if p3 else {}
    n = brief.get("episodes") if p3 else h.get("episodes_planned")
    if not isinstance(n, int) or n < 1:
        rep.error("header", "episodes", f"the number of episodes is {n!r}: it is a whole number (the brief's "
                                        f"\"episodes\"; an older page: episodes_planned)")
        n = 0
    for key in (("title",) if p3 else ("title", "logline")):
        if blank(h.get(key)):
            rep.error("header", key, f"the {key} is not filled in")
    sh, promised = season_story(h, rep, root)
    brand = E.brand_of(sh.get("brand")) if sh else (SEASON_ID_RE.match(str(sid or "")) or re.match("(?P<brand>)", "")).group("brand")
    lib, problem = E.load(brand, root)
    if problem:
        rep.error("things", "library", problem)
    known = {r["ID"]: r for r in lib}

    # ---- the brief (an older page holds it as section 0) ----
    if not p3 and not body_lines(P.section(text, "The brief (the producer)")):
        rep.error("brief", "-", "section 0, the producer's brief, is not filled in")

    # ---- the ideas (a format with a stock of them: its episodes are chosen from it) ----
    ideas, stock = {}, shape.get("ideas")
    if stock:
        heading, cols, least = stock["heading"], stock["cols"], PK.ideas_needed(stock, films(brief))
        number_col = stock["number_col"]
        rows = table(rep, path, heading, cols, "ideas")
        for r in rows or []:
            if any(blank(r[c]) for c in cols if c != number_col):
                continue
            num = r[number_col].strip()
            if not num.isdigit() or num in ideas:
                rep.error("ideas", num or "-", "each idea has its own number")
                continue
            ideas[num] = r
        out["ideas"] = len(ideas)
        if rows is not None and len(ideas) < least:
            rep.error("ideas", "-", f"{len(ideas)} filled-in ideas (of {len(rows)} rows): it takes at least {least}")

    # ---- the episodes and the spares ----
    eps = shape["episodes"]
    heading, cols, idea_col, number_col = eps["heading"], eps["cols"], eps.get("idea_col"), eps["number_col"]
    rows = table(rep, path, heading, cols, "episodes") or []
    kept, spares, used = [], 0, set()
    for r in rows:
        ep = r[number_col].strip().lower()
        if ep != "spare" and not ep.isdigit():
            rep.error("episodes", ep or "-", f"\"{number_col}\" is an episode number, or \"spare\"")
            continue
        for col in (c for c in cols if c != number_col):
            if col in eps.get("last_row_open", ()) and ep == str(n) and r[col].strip() in ("—", "-", "–"):
                continue
            if blank(r[col]):
                rep.error("episodes", ep, f"\"{col}\" is not filled in")
        idea = None
        if idea_col:
            idea = r[idea_col].strip().lstrip("#")
            if idea not in ideas:
                rep.error("episodes", ep, f"\"{idea_col}\" is {r[idea_col].strip()!r}: it names a filled-in idea of section 1 by its number")
            elif idea in used:
                rep.error("episodes", ep, f"idea {idea} is used twice")
            used.add(idea)
        if ep == "spare":
            spares += 1
            continue
        kept.append((int(ep), ideas.get(idea), r))
        for say in eps.get("says", ()):                    # a cell that should hold a word: a question for the writer
            if not blank(r[say["col"]]) and not re.search(rf"\b{re.escape(say['word'])}\b", r[say["col"]], re.I):
                rep.warn("episodes", ep, f"\"{say['col']}\" has no \"{say['word']}\": {say['ask']}")
    if [k for k, _, _ in kept] != list(range(1, n + 1)):
        rep.error("episodes", "-", f"the numbered rows are {[k for k, _, _ in kept]}: it takes 1 to {n}, in order")
    want = brief["spares"] if eps["spares"] and isinstance(brief.get("spares"), int) else eps["spares"]      # the order's number
    if rows and spares < want:
        rep.error("episodes", "spare", f"{P.plural(spares, 'spare')}: it takes {want}" + (" (the order's `spares`)" if want != eps["spares"] else ""))
    elif spares and not eps["spares"]:                     # a chain: no episode can be swapped in
        rep.error("episodes", "spare", f"{P.plural(spares, 'spare')}: a season of this format has no spare row")
    out.update(episodes=len(kept), spares=spares)

    # ---- variety (S2.5) ----
    # each entry of the pack's "variety" is a column of the idea an episode was made from (or, with "from":
    # "episodes", of the episode's own row): with "least", the kept episodes show at least so many different values
    # of it; and neighbours never share its value
    def value(idea, row, v):
        cell = (row if v.get("from") == "episodes" else idea)[v["col"]].strip()
        return (cell.strip(v["strip"]) if v.get("strip") else cell).lower()

    def name(v):
        return f"{v['unit']} of {v['of']}" if v.get("of") else v["unit"]

    variety = shape.get("variety", ())
    own_rows = all(v.get("from") == "episodes" for v in variety)        # no column of an idea is asked for
    tags = [(k, [value(i, r, v) for v in variety]) for k, i, r in kept if i or own_rows]
    for x, v in enumerate(variety):
        seen = {values[x] for _, values in tags}
        if "least" in v and tags and len(seen) < min(v["least"], len(tags)):
            rep.error("variety", "-", f"the episodes use {P.plural(len(seen), v['unit'])}" + (f" of {v['of']}" if v.get("of") else "")
                                      + f" ({', '.join(sorted(seen))}): it takes at least {v['least']}")
    for (a, values_a), (b, values_b) in zip(tags, tags[1:]):
        for x, v in enumerate(variety):
            if values_a[x] == values_b[x]:
                rep.error("variety", f"{a}-{b}", f"neighbours share the {name(v)} \"{values_a[x]}\"")

    # ---- the element changes ----
    new_here = check_changes(rep, path, known, sid)

    # ---- the new things ----
    # (process 3: no "Build size" column: what a thing costs to build is production's to say, at its breakdown)
    things = table(rep, path, "The new things", THINGS_COLS[:-1] if p3 else THINGS_COLS, "things") or []
    listed, later, alone, later_ok = set(), later_promises(h, root), nothing_after(n, h, root), later_seasons(h, root)
    for r in things:
        eid = E.clean_id(r["Element"])
        again = [int(s) for s in LATER_RE.findall(r["Used in"])]                        # "1, season 2": a season of one film names the later one that uses it again
        listed.add(eid)
        if eid not in known and eid not in new_here:
            rep.error("things", eid or "-", "not in the element library and not \"new\" in section 5")
        first, used_in = numbers(r["First seen"]), sorted(set(numbers(LATER_RE.sub(" ", r["Used in"]))))
        if len(first) != 1 or not 1 <= first[0] <= max(n, 1):
            rep.error("things", eid, f"\"First seen\" is {r['First seen'].strip()!r}: it is one episode number")
        elif used_in and first[0] != used_in[0]:
            rep.warn("things", eid, f"first seen in episode {first[0]}, but \"Used in\" starts at {used_in[0]}")
        if any(not 1 <= k <= max(n, 1) for k in used_in):
            rep.error("things", eid, f"\"Used in\" names an episode the season doesn't have: {r['Used in'].strip()}")
        elif any(s not in later_ok for s in again):
            rep.error("things", eid, f"\"Used in\" is {r['Used in'].strip()!r}: a later season of the story plan "
                                     f"({'it has ' + ', '.join(f'season {s}' for s in later_ok) if later_ok else 'it has none after this one'})")
        elif len(used_in) < 2 and len(used_in) == 1 and eid in later:
            # an early look: a thing that is promised for a later season is seen once here, and the canon must not go on calling it an idea
            rep.info("things", eid, f"seen once here: an early look at an element the story plan promises for season {later[eid]}, "
                                    f"which uses it again")
        elif used_in and n == 1 and not alone:                  # one film in a longer story: its second use can only be a later season's
            if not again:
                rep.error("things", eid, f"this season has one film, so a later season uses it again: say which one (\"Used in\": \"1, season {later_ok[0]}\")")
        elif len(used_in) < 2 and not (used_in and alone):
            rep.error("things", eid, "used in fewer than two episodes: an element is used at least twice, in different ways "
                                     "(only an element the story plan promises for a later season may have one early look)")
        if blank(r["What it decides"]):
            rep.error("things", eid, "\"What it decides\" is not filled in")
        if not p3 and r["Build size"].strip() not in SIZES:
            rep.error("things", eid, f"\"Build size\" is {r['Build size'].strip()!r}: S, M or L")
    for eid in promised:
        if eid not in listed:
            rep.error("things", eid, f"the story plan promises it for season {h.get('season_no')}: it is missing from \"The new things\"")
    for eid in sorted(new_here - listed):
        rep.error("things", eid, "\"new\" in section 5, but missing from \"The new things\"")
    out["new_things"] = len(listed)

    # ---- the season's line ----
    heading, fields = shape["line"]["heading"], shape["line"]["rows"]
    rows = table(rep, path, heading, ["Field", "Text"], "line")
    if rows is not None:
        got = {r["Field"].strip(): r["Text"] for r in rows}
        for f in fields:
            if blank(got.get(f)):
                rep.error("line", f, "not filled in")
    # ---- the setups (a format whose season is a chain: what one episode plants, a later one pays off) ----
    said = ""
    if "setups" in shape:
        su = shape["setups"]
        from_col, to_col = su["from_col"], su["to_col"]
        try:                                                     # one film alone: its section says "None.", is empty, or is not there
            none = alone and not [r for r in H.table(path, su["heading"], strict=True) if not all(blank(v) for v in r.values())]
        except ValueError:
            none = alone
        rows, full, seen, later_ok = [] if none else table(rep, path, su["heading"], su["cols"], "setups"), 0, set(), later_seasons(h, root)
        if rows and alone:
            rep.error("setups", "-", f"one film alone, with no season after it, has no later film that pays anything off: under \"{su['heading']}\" stands \"None.\"")
            rows = []
        for k, r in enumerate(rows or [], 1):
            if any(blank(r[c]) for c in su["cols"]):
                rep.error("setups", k, "a cell is not filled in")
                continue
            same = tuple(" ".join(r[c].lower().split()) for c in su["cols"])
            if same in seen:
                rep.error("setups", k, "the same row stands twice")
                continue
            seen.add(same)
            a, later = numbers(r[from_col]), re.fullmatch(r"season\s+([0-9]+)", r[to_col].strip().lower())
            if len(a) != 1 or not 1 <= a[0] <= max(n, 1):
                rep.error("setups", k, f"\"{from_col}\" is {r[from_col].strip()!r}: it is one episode number of this season")
                continue
            b = numbers(r[to_col])
            if later and int(later.group(1)) not in later_ok:
                rep.error("setups", k, f"\"{to_col}\" is {r[to_col].strip()!r}: a later season of the story plan "
                                       f"({'it has ' + ', '.join(f'season {s}' for s in later_ok) if later_ok else 'it has none after this one'})")
            elif not later and (len(b) != 1 or not a[0] < b[0] <= max(n, 1)):
                rep.error("setups", k, f"\"{to_col}\" is {r[to_col].strip()!r}: one episode of this season after episode {a[0]}, "
                                       f"or \"season <number>\" for a later season of the story plan")
            else:
                full += 1
        if rows is not None and full < su["least"] and not alone:
            rep.error("setups", "-", f"{full} of {len(rows)} rows under \"{su['heading']}\" hold: it takes at least {su['least']}")
        out["setups"] = full
        said = f", {P.plural(full, 'setup')}"
    if stock:
        rep.info("summary", sid or "-", f"a {fmt} season plan: {P.plural(len(ideas), 'idea')}, {P.plural(len(kept), 'episode')}, "
                                        f"{P.plural(spares, 'spare')}, {P.plural(len(listed), 'new thing')}{said}")
    else:
        rep.info("summary", sid or "-", f"a {fmt} season plan: {P.plural(len(kept), 'episode')}, {P.plural(len(listed), 'new thing')}{said}")
    return out


# ---------- step 3: the outlines ----------
BEAT_COLS = ["#", "Start", "End", "What happens", "Link", "Kind"]
LINKS = PK.LINKS
OUTLINE_STATUSES = ("draft", "in_review", "approved")
PLAN_READY = ("plan_approved", "storyboards", "making", "owner_review", "passed", "adjust")
EPISODE_HEAD_RE = re.compile(r"^##\s+Episode\s+([0-9]+)\s*[:.]?\s*(.*?)\s*$")


tables_in = SL.tables_in


def outline_of(season_id, ep_no, root=P.ROOT):
    """One episode of a process-2 season's outlines. The reader is src/common/scriptlib.py (both modules use it)."""
    return SL.outline_of(season_id, ep_no, root)


def fit_numbers(season, root=P.ROOT):
    """(hook_by_s, max_texts): the strictest values of the season's target platforms (None when a fit has none)."""
    hooks, texts = [], []
    for code in season.get("targets") or []:
        try:
            h, problem = P.read_header(P.component_path("platform", code, root))
        except P.ComponentError:
            continue
        story = ((h or {}).get(season.get("format")) or {}).get("story") or {}
        if P.is_number(story.get("hook_by_s")):
            hooks.append(float(story["hook_by_s"]))
        if isinstance(story.get("max_texts"), int):
            texts.append(story["max_texts"])
    return (min(hooks) if hooks else None), (min(texts) if texts else None)


def episode_sections(text):
    """[(the episode's number as a text, its title, its lines)] for every "## Episode <n>: <title>" of a page."""
    lines = text.split("\n")
    starts = [(k, EPISODE_HEAD_RE.match(l)) for k, l in enumerate(lines) if EPISODE_HEAD_RE.match(l)]
    ends = [k for k, l in enumerate(lines) if l.startswith("## ")] + [len(lines)]
    return [(m.group(1), m.group(2), lines[k + 1:min(e for e in ends if e > k)]) for k, m in starts]


def outline_steps(path, shape):
    """{episode number: how many steps its outline has} for an outline page (the steps' table has the pack's columns)."""
    out = {}
    for ep, _, lines in episode_sections(Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")):
        rows = next((rows for head, rows in tables_in(lines) if head == shape["steps"]["cols"]), [])
        out[ep] = len(rows)
    return out


def check_outline(path, rep, root=P.ROOT):
    """SW15's output: the outline of every episode of a season (outline.md), for a format whose pack outlines an
    episode before its script: the episode's fields, then its steps in order, one line each."""
    path = Path(path)
    h, problem = P.read_header(path)
    if problem:
        rep.error("header", "-", problem)
        return {}
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    sid, fmt = h.get("id"), h.get("format")
    out = {"season": sid, "format": fmt, "step": PK.step_of(fmt, "outline", 3, root), "page": "outline"}
    if h.get("process") != 3:
        rep.error("header", "type", 'an "outline" page has "process": 3')
    check_draft(h, rep)
    shape = PK.page(fmt, "outline", root)
    if shape is None:
        having = PK.having("outline", root)
        rep.error("header", "format", f"a {fmt!r} season has no outline page: its pack does not outline before the script"
                                      + (f" (only: {', '.join(having)})" if having else ""))
        return out
    made = h.get("made_from") if isinstance(h.get("made_from"), dict) else {}
    season_path = Path(root) / str(made.get("plan") or "-")
    season, problem = P.read_header(season_path)
    if problem or season.get("id") != sid or season.get("process") != 3:
        rep.error("header", "season", problem or f"{P.rel(season_path, root)} is not the season plan of {sid!r}")
        return out
    own = path.parent / "plan.md"
    if own.is_file() and own.resolve() != season_path.resolve():
        rep.error("header", "season", f"this outline's season plan is {P.rel(own, root)}, beside it; its header's made_from.plan "
                                      f"names {P.rel(season_path, root)}")
    if not approved(season_path, season, root):
        rep.error("header", "season", f"the season plan is not approved ({P.rel(season_path, root)})")
    same_season(h, season, rep, "outline")
    moved = brief_moved(season_path, season, root)
    if moved:
        rep.error("brief", "season", moved)
    b = brief_of(season, rep, "season", root)
    n = b.get("episodes") or 0
    lo, hi = (b.get("length_s") or [0, 10 ** 6])[:2]
    plan_eps = PK.page(fmt, "season_plan", root)["episodes"]
    try:
        titles = {r[plan_eps["number_col"]].strip(): r[plan_eps["title_col"]].strip()
                  for r in H.table(season_path, plan_eps["heading"], strict=True)}
    except (ValueError, KeyError):
        titles = {}

    steps = shape["steps"]
    cols, number_col, unit = steps["cols"], steps["number_col"], steps["unit"]
    least = max(1, math.ceil(lo / 60 * steps["per_min"][0] - 1e-9))
    most = max(least, math.floor(hi / 60 * steps["per_min"][1] + 1e-9))
    sections = episode_sections(text)
    found = [int(ep) for ep, _, _ in sections]
    if found != list(range(1, n + 1)):
        rep.error("episodes", "-", f"the episode sections are {found}: it takes 1 to {n}, in order")
    total = 0
    for ep, title, lines in sections:
        if blank(title):
            rep.error("episodes", ep, "the episode has no title")
        elif titles.get(ep) and titles[ep].lower() != title.strip().lower():
            rep.warn("episodes", ep, f"the title is \"{title.strip()}\"; the season plan says \"{titles[ep]}\"")
        tabs = tables_in(lines)
        fields = next((rows for head, rows in tabs if head == ["Field", "Text"]), None)
        if fields is None:
            rep.error("fields", ep, "no table \"| Field | Text |\"")
        else:
            got = {r["Field"].strip(): r["Text"] for r in fields}
            for f in shape["fields"]:
                if blank(got.get(f)):
                    rep.error("fields", ep, f"\"{f}\" is not filled in")
        rows = next((rows for head, rows in tabs if head == cols), None)
        if not rows:
            rep.error("steps", ep, f"no table with the head row: {' | '.join(cols)}")
            continue
        for i, r in enumerate(rows, 1):
            if r[number_col].strip() != str(i):
                rep.error("steps", ep, f"row {i} has the number {r[number_col].strip()!r}: number them 1, 2, 3 …")
            for col in (c for c in cols if c != number_col):
                if blank(r[col]):
                    rep.error("steps", ep, f"row {i}: \"{col}\" is not filled in")
        total += len(rows)
        if not least <= len(rows) <= most:
            rep.error("steps", ep, f"{P.plural(len(rows), unit)}: an episode of {lo:g} to {hi:g} s takes {least} to {most}")
    out.update(episodes=len(sections), steps=total)
    rep.info("summary", sid or "-", f"the outline of a {fmt} season: {P.plural(len(sections), 'episode')}, {P.plural(total, unit)}")
    return out


def check_outlines(path, rep, root=P.ROOT):
    path = Path(path)
    h, problem = P.read_header(path)
    if problem:
        rep.error("header", "-", problem)
        return {}
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    sid, fmt = h.get("id"), h.get("format")
    script = h.get("type") == "script_draft"        # process 3: the writer's script draft (SW5); else a process-2 outlines page
    page = "script draft" if script else "outlines"
    out = {"season": sid, "format": fmt, "step": PK.step_of(fmt, "script", 3, root) if script else 3, "page": page}
    made = h.get("made_from") if isinstance(h.get("made_from"), dict) else {}
    if script:
        if h.get("process") != 3:
            rep.error("header", "type", 'a "script_draft" page has "process": 3')
        check_draft(h, rep)
    else:
        if h.get("type") != "outlines" or h.get("process") != 2:
            rep.error("header", "type", 'the header must have "type": "script_draft" and "process": 3 (or, an older '
                                        'page, "type": "outlines" and "process": 2)')
        if h.get("status") not in OUTLINE_STATUSES:
            rep.error("header", "status", f"status is {h.get('status')!r}, not one of: {', '.join(OUTLINE_STATUSES)}")
    spec = PK.page(fmt, "script", root)
    if spec is None:
        rep.error("header", "format", f"the {page} of a {fmt!r} season is not built yet (only: {', '.join(PK.having('script', root))})")
        return out
    block = None                     # the season's own pace numbers: the producer's brief may change the pack's (below), the page may not
    kinds, story_sentences = tuple(spec["kinds"]), spec["story_sentences"]
    plan_eps = PK.page(fmt, "season_plan", root)["episodes"]         # a pack with a script has a season plan (checked at its load)

    # ---- the season plan (and, process 3, the brief with the order's numbers) ----
    season_path = Path(root) / str(made.get("plan") or "-") if script else path.parent / "season.md"
    season, problem = P.read_header(season_path)
    if problem or season.get("id") != sid or (not script and season.get("process") != 2):
        rep.error("header", "season", problem or f"{P.rel(season_path, root)} is not the season plan of {sid!r}")
        return out
    # an older season's plan lives in production's folder (content/<season>/season.md, process 2); every other plan is
    # the Story writer's own page: plan.md beside the draft, process 3, approved by a record
    legacy_plan = P.rel(season_path, root) == f"content/{sid}/season.md"
    if script:
        own = path.parent / "plan.md"
        if own.is_file() and own.resolve() != season_path.resolve():
            rep.error("header", "season", f"this draft's season plan is {P.rel(own, root)}, beside it; its header's made_from.plan "
                                          f"names {P.rel(season_path, root)}")
        if not legacy_plan and season.get("process") != 3:
            rep.error("header", "season", f"{P.rel(season_path, root)} says \"process\": {season.get('process')!r}: a season plan of "
                                          f"the Story writer has \"process\": 3, a draft number and no status (a typed status approves nothing)")
            return out
    if not approved(season_path, season, root):
        rep.error("header", "season", f"the season plan is not approved ({P.rel(season_path, root)})")
    order = season                                   # an older plan's header holds the order's numbers
    if script and season.get("process") == 3:
        same_season(h, season, rep, "script draft")
        moved = brief_moved(season_path, season, root)
        if moved:
            rep.error("brief", "season", moved)
        b = brief_of(season, rep, "season", root)
        order = {"episodes_planned": b.get("episodes"), "length_s": b.get("length_s"), "targets": b.get("platforms"),
                 "format": b.get("format"), "story": season.get("story")}
        block = b.get("pace")
        if h.get("pace"):
            rep.error("header", "pace", 'a script draft does not set its own pace numbers: a "pace" block belongs in the season '
                                        "brief (the producer's order)")
    elif not script or legacy_plan:
        block = h.get("pace")                    # an older page: outlines, or a draft converted from them (no brief)
    pace, problems = PK.pace_of(spec["pace"], block)
    for name, message in problems:               # a number no rule could use: said here, not as a crash in a rule
        rep.error("pace", name, message)
    if problems:
        return out
    # a format that outlines an episode before its script: the draft is made from the approved outline, and held to it
    outline_shape, steps_of = (PK.page(fmt, "outline", root) if script else None), {}
    if outline_shape is not None:
        opath = Path(root) / str(made.get("outline") or "-")
        oh, problem = P.read_header(opath)
        if problem or oh.get("id") != sid or oh.get("type") != "outline":
            rep.error("header", "outline", (problem or f"{P.rel(opath, root)} is not the outline of {sid!r}")
                                           + ': the header\'s "made_from" names it ({"outline": "<path>"})')
        elif not approved(opath, oh, root):
            rep.error("header", "outline", f"the outline is not approved ({P.rel(opath, root)})")
        elif above_moved(opath, oh, root) or brief_moved(opath, oh, root):
            rep.error("header", "outline", above_moved(opath, oh, root) or brief_moved(opath, oh, root))
        else:
            steps_of = outline_steps(opath, outline_shape)
    n = order.get("episodes_planned") or 0
    lo, hi = (order.get("length_s") or [0, 10 ** 6])[:2]
    hook_by, max_texts = fit_numbers(order, root)
    try:
        titles = {r[plan_eps["number_col"]].strip(): r[plan_eps["title_col"]].strip()
                  for r in H.table(season_path, plan_eps["heading"], strict=True)}
    except (ValueError, KeyError):
        titles = {}
    sh, _ = P.read_header(E.story_path(str(season.get("story") or "-"), root))
    brand = E.brand_of((sh or {}).get("brand"))
    lib, problem = E.load(brand, root)
    if problem:
        rep.error("elements", "library", problem)
    known = {r["ID"]: r for r in lib}

    if not script and not body_lines(P.section(text, "The brief (the producer)")):
        rep.error("brief", "-", "section 0, the producer's brief, is not filled in")
    if script and P.section(text, "Build list (the producer)") is not None:
        rep.error("build", "-", "a script has no build list: production lists what to build, from the locked script")
    new_here = check_changes(rep, path, known, sid)
    # an older outlines page has the script's fields without the three a script added
    field_names = spec["fields"] if script else [f for f in spec["fields"] if f not in SL.NEW_IN_SCRIPT]

    # ---- the episodes ----
    lines = text.split("\n")
    starts = [(k, EPISODE_HEAD_RE.match(l)) for k, l in enumerate(lines) if EPISODE_HEAD_RE.match(l)]
    ends = [k for k, l in enumerate(lines) if l.startswith("## ")] + [len(lines)]
    found = [int(m.group(1)) for _, m in starts]
    if found != list(range(1, n + 1)):
        rep.error("episodes", "-", f"the episode sections are {found}: it takes 1 to {n}, in order")
    used, beats_total, moves, shapes, by_ep = set(), 0, [], [], {}
    for k, m in starts:
        ep = m.group(1)
        end = min(e for e in ends if e > k)
        if blank(m.group(2)):
            rep.error("episodes", ep, "the episode has no title")
        elif titles.get(ep) and titles[ep].lower() != m.group(2).strip().lower():
            rep.warn("episodes", ep, f"the title is \"{m.group(2).strip()}\"; the season plan says \"{titles[ep]}\"")
        tabs = tables_in(lines[k + 1:end])
        fields = next((rows for head, rows in tabs if head == ["Field", "Text"]), None)
        beats = next((rows for head, rows in tabs if head == BEAT_COLS), None)
        # the fields
        if fields is None:
            rep.error("fields", ep, "no table \"| Field | Text |\"")
        else:
            got = {r["Field"].strip(): r["Text"] for r in fields}
            for f in field_names:
                if blank(got.get(f)):
                    rep.error("fields", ep, f"\"{f}\" is not filled in")
            if script and not blank(got.get("The story")):
                count = len(SENTENCE_RE.findall(got["The story"]))
                if not story_sentences[0] <= count <= story_sentences[1]:
                    rep.error("fields", ep, f"\"The story\" has {P.plural(count, 'sentence')}: the story in plain words "
                                            f"takes {story_sentences[0]} to {story_sentences[1]}")
            if script and not blank(got.get("Tags")):
                tags = SL.tags_of(got["Tags"])
                for key in SL.TAG_KEYS:
                    if blank(tags.get(key)):
                        rep.error("fields", ep, f"\"Tags\" has no \"{key}\": write \"hook_type: …; gag_type: …; topic: …; ending: …\"")
                    elif key in spec["tags"] and tags[key] not in spec["tags"][key]:
                        rep.error("fields", ep, f"the tag {key} is {tags[key]!r}: one of {', '.join(spec['tags'][key])}")
            for eid in ids_in(got.get("Elements", "")) if not blank(got.get("Elements")) else []:
                used.add(eid)
                by_ep.setdefault(ep, ([], []))[0].append(eid)
                if eid not in known and eid not in new_here:
                    rep.error("elements", ep, f"{eid!r} is not in the element library and not \"new\" under \"Element changes\"")
            if not blank(got.get("He moves")):
                moves.append(f"{ep}: {got['He moves'].strip()}")
            count = len(re.findall(r"[\"“][^\"”]+[\"”]", got.get("Texts", "")))
            if max_texts is not None and count > max_texts:
                rep.error("fields", ep, f"{count} on-screen texts: the platform fit allows {max_texts}")
        # the beats
        if not beats:
            rep.error("beats", ep, f"no beat table with the head row: {' | '.join(BEAT_COLS)}")
            continue
        rows, bad = [], False
        for i, r in enumerate(beats, 1):
            if r["#"].strip() != str(i):
                rep.error("beats", ep, f"beat {i} has the number {r['#'].strip()!r}: number them 1, 2, 3 …")
            if not (P.NUM_RE.match(r["Start"].strip()) and P.NUM_RE.match(r["End"].strip())):
                rep.error("beats", ep, f"beat {i}: \"Start\" and \"End\" are seconds, for example 2.5")
                bad = True
                continue
            a, b = float(r["Start"]), float(r["End"])
            kind, link = r["Kind"].strip().lower(), r["Link"].strip().lower()
            if blank(r["What happens"]):
                rep.error("beats", ep, f"beat {i}: \"What happens\" is not filled in")
            if kind not in kinds:
                rep.error("beats", ep, f"beat {i}: the kind {r['Kind'].strip()!r} is not one of: {', '.join(kinds)}")
            if i > 1 and link not in LINKS:
                rep.error("beats", ep, f"beat {i}: the link {r['Link'].strip()!r} is not so, but or then")
            if b <= a:
                rep.error("beats", ep, f"beat {i} ends at {b:g} s, not after its start at {a:g} s")
            if abs(a - (rows[-1][1] if rows else 0.0)) > 0.05:
                rep.error("beats", ep, f"beat {i} starts at {a:g} s: it starts where beat {i - 1} ends" if rows else f"beat 1 starts at {a:g} s, not at 0")
            rows.append((a, b, kind, link, i))
            by_ep.setdefault(ep, ([], []))[1].append((i, a, b, r["What happens"]))
        if bad or not rows:
            continue
        beats_total += len(rows)
        length = rows[-1][1]
        if not lo <= length <= hi:
            rep.error("length", ep, f"{length:g} s long: the order says {lo:g} to {hi:g} s")
        closing = spec.get("step_kinds")            # the outline's steps, each closed by a beat of one of these kinds
        if closing and steps_of.get(ep):
            closed = sum(1 for r in rows if r[2] in closing)
            if closed < steps_of[ep]:
                unit = outline_shape["steps"]["unit"]
                rep.warn("outline", ep, f"the outline has {P.plural(steps_of[ep], unit)}, and {P.plural(closed, 'beat')} of the kind "
                                        f"{PK.one_of(closing)} close one: say what was cut under \"Changes from the plan\"")
        # the rules of the beats: the pack's list, in the pack's order (src/story/packlib.py)
        if not PK.beat_rules(spec["rules"], rows, pace, rep, ep, hook_by):
            continue
        shapes.append(tuple(kind for n_, (_, _, kind, _, _) in enumerate(rows) if n_ == 0 or rows[n_ - 1][2] != kind))
    # the same shape of beats in most episodes: the show's engine, or a habit? (a question for the review)
    if len(shapes) >= 4:
        shape, count = Counter(shapes).most_common(1)[0]
        if count > len(shapes) / 2:
            rep.warn("variety", "-", f"{count} of {len(shapes)} episodes have the same shape of beats ({', '.join(shape)}): "
                                     "is that the show's engine, or a habit?")
    for eid in sorted(new_here - used):
        rep.warn("elements", eid, "\"new\" under \"Element changes\", but no episode's \"Elements\" names it")
    if script:
        try:
            changed = H.table(path, "Element changes", strict=True)
        except ValueError:
            changed = []                                # (a broken table is an error of its own, above)
        timed_rules(known, by_ep, rep, changed)
    out.update(episodes=len(starts), beats=beats_total, elements=sorted(used), he_moves=moves)
    rep.info("summary", sid or "-", f"the {page} of a {fmt} season: {P.plural(len(starts), 'episode')}, {P.plural(beats_total, 'beat')}, "
                                    f"{P.plural(len(used), 'element')} used")
    return out


TIMED_RULE_RE = re.compile(r"[^;.]*\b(?:one|two|three|four|five|six|seven|eight|nine|ten|\d+(?:\.\d+)?)\b[^;.]{0,20}\b(?:seconds?|minutes?|times)\b[^;.]*", re.I)


def timed_rules(known, episodes, rep, changes=()):
    """The canon's rules that hold a number a beat can break (so many seconds, so many times), each beside the beats that
    name the thing: a program can put them side by side, and only a reader can say whether they agree. changes: the page's own
    "Element changes": a rule that stands there is the rule in force, and the canon's older words are not quoted."""
    here = {E.clean_id(r.get("ID") or ""): r for r in changes}
    for eid in sorted({e for eids, _ in episodes.values() for e in eids if e in known}):
        said = [m.group(0).strip() for col in ("Rule", "Limit") for m in TIMED_RULE_RE.finditer((here.get(eid) or known[eid]).get(col) or "")]
        if not said:
            continue
        word = re.compile(rf"\b{re.escape((known[eid].get('Name') or eid).split()[-1])}\b", re.I)
        where = []
        for ep, (eids, rows) in episodes.items():
            if eid not in eids or not rows:
                continue
            named = [str(no) for no, _, _, what in rows if word.search(what)]
            where.append(f"episode {ep} (0 to {rows[-1][2]:g} s): " + (f"named in {'beats' if len(named) > 1 else 'beat'} {', '.join(named)}" if named else "named in no beat"))
        for rule in said:
            rep.info("canon", eid, f"{'this page (its Element changes) says' if eid in here else 'the canon says'} \"{rule}\". {'; '.join(where)}. Does every one of these episodes keep to it, also in the beats that "
                                   f"do not name it?")


PAGE_FILES = {"script": "script-draft.md", "brief": "brief.md", "outline": "outline.md"}       # a season's pages, by --<name>


def resolve(arg, root=P.ROOT, which=None):
    """The file to check: a path, a story ID, or a season ID. A season ID gives the season plan (the Story writer's
    plan.md; an older season: content/<id>/season.md); with which="script" its script draft, with "brief" its brief,
    with "outline" the outline of its episodes (a format that has one), with "outlines" an older season's outlines."""
    if str(arg).endswith(".md"):
        return Path(arg)
    if SEASON_ID_RE.match(str(arg)):
        if which == "outlines":
            return Path(root) / "content" / arg / "outlines.md"
        folder = SL.season_story_dir(arg, root)
        if which in PAGE_FILES:
            return (folder or Path(root) / "components/stories/-" / arg) / PAGE_FILES[which]
        return SL.plan_path(arg, root)
    if which == "brief":
        return E.story_path(arg, root).parent / "brief.md"
    return E.story_path(arg, root)


CHECKS = {"season": check_season, "season_plan": check_season, "outlines": check_outlines,
          "script_draft": check_outlines, "brief": check_brief, "outline": check_outline}


def run(path, rep, root=P.ROOT):
    """Check one page of the Story writer by its header's type; returns the summary dict."""
    h, _ = P.read_header(path)
    try:
        return CHECKS.get((h or {}).get("type"), check)(path, rep, root)
    except PK.PackError as e:                        # a pack that does not parse, or names a rule type nobody built
        rep.error("pack", "-", str(e))
        return {}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    which = next((w for w in ("outlines", "outline", "script", "brief") if f"--{w}" in argv), None)
    argv = [a for a in argv if a not in ("--outlines", "--outline", "--script", "--brief")]
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    rep = P.Report()
    out = run(resolve(argv[0], which=which), rep)
    print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, **out}, ensure_ascii=False))
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
