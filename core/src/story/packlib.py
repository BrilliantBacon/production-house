#!/usr/bin/env python3
"""packlib.py: the format packs of the Story writer (plan/story/packs/).

The Story writer is one list of functions for every format. What a format's story looks like is not in the
programs: it is in the format's pack, a rule page plan/story/packs/<format>.md whose JSON header holds
- the shape of each page the format has built: the story plan, the season plan, the outline of each episode (a
  format that outlines before it scripts), the script (the headings, the tables and their columns, the fields of an
  episode, the kinds of beat, the numbers);
- the rules of a script's beats, as a list: each rule is one of the rule types below, with its numbers;
- what the lock copies from the plans into the movie script.
A page a pack does not hold is not built for that format, and the checks say so.

No program of the Story writer names a format, and no program types a name that is a pack's own (tests hold both). A format that needs a rule no type can say gets a new, general rule type here, with
a test: never a line for one format.

THE CORE. A few names are the same on every format's pages, because the canon, the lock and Video production read
them by name: CORE below. A pack must hold them; the programs may type them. Every other name is the pack's.

A PACK IS CHECKED WHOLE WHEN IT IS LOADED (check_pack): a missing key, an unknown key, a kind no list has, a number
name no "pace" has, a rule that measures from a kind no rule before it makes sure of: each is one plain PackError,
never a rule that is silently not run and never a crash in the middle of a check.

The rule types of a script's beats (the row of a beat: start, end, kind, link, number):
  first         the first beat's kind; with "by_fit", it ends by the platform fit's hook time
  longest_beat  no beat is longer than "most" seconds
  next          a kind comes only right before another kind, and at most "most" times
  turns         at least "least" links are "but"; with "kind": a beat of that kind has the link "but" (a warning)
  chain         at most the share "most_then" of the links is "then", and never two in a row
  count         a kind is there exactly n times; with "stop", the rules after it are not run when it fails
  place         where a kind starts, as a share of the episode's length ("at": [from, to])
  before        at least "least" beats of a kind come before the anchor kind
  after         at least one beat of a kind comes after the anchor kind ("why": what it is for)
  tail          the time after the last beat of a kind after the anchor (or after the anchor): at most the share "most"
  last          the last beat's kind
  rate          at least "least" of a thing each minute of the episode
  gap           no stretch of the episode longer than "most" seconds without the thing
  info          one line of what was counted ("say", filled with the values the rules above found)
A number in a rule ("most", "least", "exactly", "most_then", "at") is a number, or the name of one of the pack's
"pace" numbers: those the producer may change for a season, in the season brief's "pace" block.
"place", "before", "after" and "tail" measure from a kind: a "count" rule of that kind with "stop" comes before them.
"tail" is the time after the last beat of a kind ("kind"), or of any of several ("kinds": a list), that comes after
the anchor; with none, after the anchor itself.
The thing "rate" and "gap" count is either beats of some kinds ("kinds": a list) or a link ("link": so, but, then);
"name" is the one small word the messages call it by ("payoff", "turn").
What "info" may say: {length}, {beats}; {turns} after "turns"; {<kind>_at} after "place"; {tail} after "tail";
{<name>s} and {<name>s_per_min} after "rate"; {longest_without_<name>} after "gap".

usage: python3 src/story/packlib.py            (lists the packs and the pages each has built; checks each whole)
"""
import sys

sys.dont_write_bytecode = True

import difflib                           # noqa: E402
import json                              # noqa: E402
import math                              # noqa: E402
import re                                # noqa: E402
import string                            # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import prodlib as P                      # noqa: E402
import scriptlib as SL                   # noqa: E402

FOLDER = "plan/story/packs"
PAGES = ("story_plan", "season_plan", "outline", "script", "lock")       # what a pack may hold, in the order of the work
TOP = ("type", "format", "version", "pages") + PAGES
FORMAT_ID = re.compile(r"[a-z][a-z0-9]*")                     # a pack's file name is the format's ID, in small letters
PACK_MARK = re.compile(r'"type"\s*:\s*"story_pack"')           # and its header says what it is
# The core: the names every format's pages share (the canon reads the seasons and the new elements of a story plan; the
# lock and Video production read these fields of an episode). A pack must hold them.
CORE = {
    "sections": ("The seasons", "The new elements"),          # of a story plan (not listed in a pack: every plan has them)
    "season_cols": ("No", "New"),                             # of a story plan's seasons: the number, the new elements
    "fields": SL.CORE_FIELDS,                                 # of an episode
}
# rule type: (the keys it needs, the keys it may have); every rule also has "rule" and "check"
RULES = {
    "first": (("kind",), ("by_fit",)),
    "longest_beat": (("most",), ()),
    "next": (("kind", "next"), ("most",)),
    "turns": (("least",), ("kind",)),
    "chain": (("most_then",), ()),
    "count": (("kind", "exactly"), ("stop",)),
    "place": (("kind", "at"), ()),
    "before": (("kind", "anchor", "least"), ()),
    "after": (("kind", "anchor"), ("why",)),
    "tail": (("anchor", "name", "most"), ("kind", "kinds")),
    "last": (("kind",), ()),
    "rate": (("name", "least"), ("kinds", "link")),
    "gap": (("name", "most"), ("kinds", "link")),
    "info": (("say",), ()),
}
KIND_KEYS, NUMBER_KEYS, PAIR_KEYS, FLAG_KEYS, TEXT_KEYS = ("kind", "next", "anchor"), ("most", "least", "exactly", "most_then"), ("at",), ("by_fit", "stop"), ("why", "name", "say")
MEASURED_FROM = {"place": "kind", "before": "anchor", "after": "anchor", "tail": "anchor"}
COUNTS_A_THING = ("rate", "gap")          # their thing: beats of "kinds", or a "link"; "name" is one small word
ONE_OF = {"tail": ("kind", "kinds")}      # a rule that takes exactly one of two keys: one kind, or a list of kinds
LINKS = ("so", "but", "then")             # how a beat follows the one before: the same for every format
WORD = re.compile(r"[a-z]+")
WORDS = {1: "one", 2: "two", 3: "three"}
_cache = {}


class PackError(Exception):
    pass


def folder(root=P.ROOT):
    return Path(root) / FOLDER


def ids(root=P.ROOT):
    """The formats that have a pack, in the order of the alphabet. A pack's file is named after its format, in small
    letters, and its header says "type": "story_pack"; another page in the folder (a README, notes) is not a pack."""
    return sorted(p.stem for p in folder(root).glob("*.md")
                  if FORMAT_ID.fullmatch(p.stem) and PACK_MARK.search(p.read_text(encoding="utf-8", errors="replace")))


def load(fmt, root=P.ROOT):
    """The pack of a format (its header, checked whole), or None when the format has no pack. Raises PackError on a
    broken pack."""
    path = folder(root) / f"{fmt}.md" if isinstance(fmt, str) and FORMAT_ID.fullmatch(fmt) else None
    if path is None or not path.is_file():
        return None
    stat = path.stat()
    key = (str(path.resolve()), stat.st_mtime_ns, stat.st_size)       # a pack changed on disk is read again
    if key not in _cache:
        h, problem = P.read_header(path)
        if problem:
            raise PackError(problem)
        where = P.rel(path, root)
        if h.get("type") != "story_pack" or h.get("format") != fmt:
            raise PackError(f"{where}: the header must have \"type\": \"story_pack\" and \"format\": \"{fmt}\"")
        check_pack(h, where)
        _cache[key] = h
    return _cache[key]


def having(page, root=P.ROOT):
    """The formats whose pack holds a page (PAGES), in the order of the alphabet. A pack that does not load is not
    among them: the check of a page of that format says what is wrong with it."""
    out = []
    for f in ids(root):
        try:
            if page in (load(f, root) or {}):
                out.append(f)
        except PackError:
            pass
    return out


def page(fmt, name, root=P.ROOT):
    """One page's shape from a format's pack, or None when the format has no pack or the pack has no such page."""
    return (load(fmt, root) or {}).get(name)


def step_of(fmt, name, default, root=P.ROOT):
    """The number of a page's step in its format's track: its place among the pages the pack holds, the story plan
    being step 1 (a format with an outline has one step more before the script). `default` when the pack says nothing."""
    try:
        h = load(fmt, root)
    except PackError:
        return default
    pages = [p for p in PAGES if h and p in h]
    return pages.index(name) + 1 if name in pages else default


def lock_headings(fmt, root=P.ROOT):
    """What the lock copies into the movie script, as the headings of the plans' sections: {"show", "rules", "line"},
    or None when the format's pack has no lock. The pack's "lock" names each as "<page>.<block>"; the heading itself
    stands once, in that block."""
    h = load(fmt, root) or {}
    if "lock" not in h:
        return None
    return {key: _at(h, path)["heading"] for key, path in h["lock"].items()}


def one_of(names):
    """The names, each in quotes, with "or" between them: how a message names the choices."""
    return " or ".join(repr(n) for n in names)


# ---------- the check of a whole pack ----------
def shown(value, limit, decimals):
    """A measured number as a message shows it beside the limit it broke: rounded to `decimals`, or to as many more as
    it takes to tell the two apart ("20.04 s … at most 20 s", never "20 s … at most 20 s")."""
    for d in range(decimals, 7):
        text = f"{value:.{d}f}"
        if abs(float(text) - limit) > 1e-9:
            break
    return text


def _at(h, path):
    block = h
    for part in str(path).split("."):
        block = block.get(part) if isinstance(block, dict) else None
    return block


def _is_number(v, flags=False):
    """A number a rule can count with: whole or not, and finite (JSON as Python reads it has NaN and Infinity).
    `flags`: true and false count as 1 and 0, as they always did in a season's own pace numbers."""
    return isinstance(v, (int, float)) and (flags or not isinstance(v, bool)) and math.isfinite(v)


class _Pack:
    """The small questions check_pack asks of a block; each failure is one PackError that names the place."""

    def __init__(self, where):
        self.where = where

    def fail(self, at, message):
        raise PackError(f"{self.where}: {at}: {message}")

    def block(self, d, key, at, need, may=()):
        b = d.get(key)
        if not isinstance(b, dict):
            self.fail(f"{at}.\"{key}\"", "is missing, or is not a { } block")
        return self.keys(b, f"{at}.\"{key}\"", need, may)

    def keys(self, b, at, need, may=()):
        missing = [k for k in need if k not in b]
        unknown = [k for k in b if k not in need and k not in may]
        if missing:
            self.fail(at, f"has no {', '.join(repr(k) for k in missing)}")
        if unknown:
            self.fail(at, f"has {', '.join(repr(k) for k in unknown)}, which nothing reads (the keys: {', '.join(tuple(need) + tuple(may))})")
        return b

    def text(self, b, key, at, spaces=False):
        """A text that is not empty; with `spaces`, a text of spaces counts (a separator)."""
        if not isinstance(b.get(key), str) or not (b[key] if spaces else b[key].strip()):
            self.fail(f"{at}.\"{key}\"", "is a text, and it is missing or empty")
        return b[key]

    def texts(self, b, key, at, among=None, holds=()):
        v = b.get(key)
        if not isinstance(v, list) or not v or any(not isinstance(x, str) or not x.strip() for x in v) or len(set(v)) != len(v):
            self.fail(f"{at}.\"{key}\"", "is a list of different texts, and it is missing, empty or not one")
        for x in v if among is not None else ():
            if x not in among:
                self.fail(f"{at}.\"{key}\"", f"names {x!r}, which is not one of: {', '.join(among)}")
        for x in holds:
            if x not in v:
                self.fail(f"{at}.\"{key}\"", f"does not hold {x!r}: every format has it (the core)")
        return v

    def among(self, b, key, at, names):
        if b.get(key) not in names:
            self.fail(f"{at}.\"{key}\"", f"is {b.get(key)!r}, which is not one of: {', '.join(names)}")
        return b[key]

    def whole(self, b, key, at, least=0):
        v = b.get(key)
        if isinstance(v, bool) or not isinstance(v, int) or v < least:
            self.fail(f"{at}.\"{key}\"", f"is {v!r}: a whole number, at least {least}")
        return v

    def number(self, v, at, above=None):
        if not _is_number(v) or (above is not None and not v > above):
            self.fail(at, f"is {v!r}: a number" + (f" above {above}" if above is not None else ""))
        return v

    def pair(self, v, at):
        if not isinstance(v, list) or len(v) != 2 or not all(_is_number(x) for x in v):
            self.fail(at, f"is {v!r}: two numbers, [from, to]")
        return v


def check_pack(h, where):
    """Check a pack's header whole. Raises PackError with the place and what is wrong; returns nothing."""
    c = _Pack(where)
    c.keys(h, "the header", ("type", "format", "version"), ("pages",) + PAGES)
    if "pages" in h and (not isinstance(h["pages"], dict) or any(not isinstance(v, str) for v in h["pages"].values())):
        c.fail("\"pages\"", "is a { } block of texts")
    said = (h.get("pages") or {}).get("outline_episode")          # what the producer reads must be what the pack has
    if "pages" in h and said is None:
        c.fail("\"pages\".\"outline_episode\"", "is missing: it says whether this format outlines an episode before its script "
                                                  "(\"used: …\" or \"not used: …\")")
    if said is not None and said.strip().lower().startswith("used") != ("outline" in h):
        c.fail("\"pages\".\"outline_episode\"", f"says {said!r}, and the pack has {'an' if 'outline' in h else 'no'} \"outline\": "
                                                  f"it starts with \"used\" when the pack has one, with \"not used\" when it has none")
    for name, needs in (("season_plan", ("story_plan",)), ("outline", ("story_plan", "season_plan")), ("script", ("story_plan", "season_plan")),
                        ("lock", ("story_plan", "season_plan", "script"))):
        for other in needs if name in h else ():
            if other not in h:
                c.fail(f"\"{name}\"", f"is there, and \"{other}\" is not: a format's pages are built from the top")

    if "story_plan" in h:
        at = "\"story_plan\""
        sp = c.block(h, "story_plan", "the header", ("template", "fields", "rules", "season_cols", "summary", "page"),
                     ("season_lists", "last_row_open", "ideas"))
        c.text(sp, "template", at)
        fields = c.block(sp, "fields", at, ("heading", "rows"))
        c.text(fields, "heading", f"{at}.\"fields\"")
        c.texts(fields, "rows", f"{at}.\"fields\"")
        rules = c.block(sp, "rules", at, ("heading", "least", "most"))
        c.text(rules, "heading", f"{at}.\"rules\"")
        c.whole(rules, "most", f"{at}.\"rules\"", c.whole(rules, "least", f"{at}.\"rules\"", 1))
        cols = c.texts(sp, "season_cols", at, holds=CORE["season_cols"])
        summary = c.block(sp, "summary", at, ("heading", "most"))
        c.text(summary, "heading", f"{at}.\"summary\"")
        c.whole(summary, "most", f"{at}.\"summary\"", 1)
        c.texts(sp, "page", at)
        if "last_row_open" in sp:
            c.texts(sp, "last_row_open", at, among=cols)
        if "season_lists" in sp and not isinstance(sp["season_lists"], list):
            c.fail(f"{at}.\"season_lists\"", "is a list")
        for i, lst in enumerate(sp.get("season_lists", ()), 1):
            here = f"{at}.\"season_lists\", item {i}"
            c.keys(lst if isinstance(lst, dict) else c.fail(here, "is a { } block"), here, ("col", "least", "sep"))
            c.among(lst, "col", here, cols)
            c.whole(lst, "least", here, 1)
            c.text(lst, "sep", here, spaces=True)
        if "ideas" in sp:
            here = f"{at}.\"ideas\""
            ideas = c.block(sp, "ideas", at, ("heading", "cols", "number_col", "least", "kind_col", "of", "kinds_warn", "share_warn"), ("each",))
            c.text(ideas, "heading", here)
            for key in ("number_col", "kind_col"):
                c.among(ideas, key, here, c.texts(ideas, "cols", here))
            c.whole(ideas, "least", here, 1)
            if "each" in ideas:
                c.whole(ideas, "each", here, 1)
            c.text(ideas, "of", here)
            c.whole(ideas, "kinds_warn", here)
            c.number(ideas.get("share_warn"), f"{here}.\"share_warn\"", above=0)

    if "season_plan" in h:
        at = "\"season_plan\""
        se = c.block(h, "season_plan", "the header", ("template", "episodes", "line"), ("ideas", "variety", "setups"))
        c.text(se, "template", at)
        idea_cols = None                 # a format with a stock of ideas chooses its episodes from it; a chain has none
        if "ideas" in se:
            ideas = c.block(se, "ideas", at, ("heading", "cols", "number_col", "least"), ("each",))
            c.text(ideas, "heading", f"{at}.\"ideas\"")
            idea_cols = c.texts(ideas, "cols", f"{at}.\"ideas\"")
            c.among(ideas, "number_col", f"{at}.\"ideas\"", idea_cols)
            c.whole(ideas, "least", f"{at}.\"ideas\"", 1)
            if "each" in ideas:
                c.whole(ideas, "each", f"{at}.\"ideas\"", 1)
        here = f"{at}.\"episodes\""
        eps = c.block(se, "episodes", at, ("heading", "cols", "number_col", "title_col") + (("idea_col",) if idea_cols else ()) + ("spares",),
                      ("says", "last_row_open"))
        c.text(eps, "heading", here)
        cols = c.texts(eps, "cols", here)
        for key in ("number_col", "title_col") + (("idea_col",) if idea_cols else ()):
            c.among(eps, key, here, cols)
        c.whole(eps, "spares", here)
        if "last_row_open" in eps:
            c.texts(eps, "last_row_open", here, among=cols)
        if "says" in eps and not isinstance(eps["says"], list):
            c.fail(f"{here}.\"says\"", "is a list")
        for i, say in enumerate(eps.get("says", ()), 1):
            item = f"{here}.\"says\", item {i}"
            c.keys(say if isinstance(say, dict) else c.fail(item, "is a { } block"), item, ("col", "word", "ask"))
            c.among(say, "col", item, cols)
            c.text(say, "word", item)
            c.text(say, "ask", item)
        if "variety" in se and not isinstance(se["variety"], list):
            c.fail(f"{at}.\"variety\"", "is a list")
        for i, v in enumerate(se.get("variety", ()), 1):
            item = f"{at}.\"variety\", item {i}"
            c.keys(v if isinstance(v, dict) else c.fail(item, "is a { } block"), item, ("col", "unit"), ("of", "least", "strip", "from"))
            source = v.get("from", "ideas")              # whose column it is: the idea an episode was made from, or the episode's own row
            if source not in ("ideas", "episodes"):
                c.fail(f"{item}.\"from\"", f"is {source!r}, which is not one of: ideas, episodes")
            if source == "ideas" and idea_cols is None:
                c.fail(item, "takes its column from the ideas, and this pack has no \"ideas\": write \"from\": \"episodes\"")
            c.among(v, "col", item, idea_cols if source == "ideas" else cols)
            c.text(v, "unit", item)
            for key in ("of", "strip"):
                if key in v:
                    c.text(v, key, item, spaces=key == "strip")
            if "least" in v:
                c.whole(v, "least", item, 1)
        if "setups" in se:               # a table of things planted in one episode and paid off in a later one
            here = f"{at}.\"setups\""
            su = c.block(se, "setups", at, ("heading", "cols", "from_col", "to_col", "least"))
            c.text(su, "heading", here)
            su_cols = c.texts(su, "cols", here)
            for key in ("from_col", "to_col"):
                c.among(su, key, here, su_cols)
            c.whole(su, "least", here)
        line = c.block(se, "line", at, ("heading", "rows"))
        c.text(line, "heading", f"{at}.\"line\"")
        c.texts(line, "rows", f"{at}.\"line\"")

    if "outline" in h:                   # a format that outlines each episode before its script
        at = "\"outline\""
        ou = c.block(h, "outline", "the header", ("template", "fields", "steps"))
        c.text(ou, "template", at)
        c.texts(ou, "fields", at)
        here = f"{at}.\"steps\""
        steps = c.block(ou, "steps", at, ("cols", "number_col", "unit", "per_min"))
        c.among(steps, "number_col", here, c.texts(steps, "cols", here))
        c.text(steps, "unit", here)
        lo, hi = c.pair(steps.get("per_min"), f"{here}.\"per_min\"")
        if not 0 < lo <= hi:
            c.fail(f"{here}.\"per_min\"", f"is {[lo, hi]}: [least, most] of them in a minute, above 0")

    if "script" in h:
        at = "\"script\""
        sc = c.block(h, "script", "the header", ("template", "fields", "story_sentences", "kinds", "pace", "rules", "tags"), ("step_kinds",))
        c.text(sc, "template", at)
        c.texts(sc, "fields", at, holds=CORE["fields"])
        lo, hi = c.pair(sc.get("story_sentences"), f"{at}.\"story_sentences\"")
        if lo > hi:
            c.fail(f"{at}.\"story_sentences\"", f"is {[lo, hi]}: [least, most]")
        kinds = c.texts(sc, "kinds", at)
        if any(k != k.lower() for k in kinds):
            c.fail(f"{at}.\"kinds\"", "a kind of beat is written in small letters")
        pace = sc.get("pace")
        if not isinstance(pace, dict):
            c.fail(f"{at}.\"pace\"", "is missing, or is not a { } block")
        for name, v in pace.items():
            c.pair(v, f"{at}.\"pace\".\"{name}\"") if isinstance(v, list) else c.number(v, f"{at}.\"pace\".\"{name}\"")
        if not isinstance(sc.get("rules"), list) or not sc["rules"]:
            c.fail(f"{at}.\"rules\"", "is a list of rules, and it is missing or empty")
        check_rules(sc["rules"], kinds, pace, where)
        tags = sc.get("tags")            # the words a tag may be: the tags' names are the core (both modules and the data read them)
        if not isinstance(tags, dict):
            c.fail(f"{at}.\"tags\"", "is missing, or is not a { } block")
        for key in tags:
            if key not in SL.TAG_KEYS:
                c.fail(f"{at}.\"tags\"", f"has {key!r}, which is not a tag (the tags: {', '.join(SL.TAG_KEYS)})")
            c.texts(tags, key, f"{at}.\"tags\"")
        if "step_kinds" in sc:           # the kinds of beat that close a step of the outline (a gag's payoff)
            if "outline" not in h:
                c.fail(f"{at}.\"step_kinds\"", "is there, and \"outline\" is not: it names the beats that close a step of the outline")
            c.texts(sc, "step_kinds", at, among=kinds)
        elif "outline" in h:             # without it nothing would hold the script to its outline, and nothing would say so
            c.fail(f"{at}.\"step_kinds\"", "is missing: a pack with an \"outline\" names the kinds of beat that close a step of it")

    if "lock" in h:
        lock = c.block(h, "lock", "the header", ("show", "rules", "line"))
        for key, page_name in (("show", "story_plan"), ("rules", "story_plan"), ("line", "season_plan")):
            block = _at(h, lock[key]) if isinstance(lock[key], str) and lock[key].startswith(page_name + ".") else None
            if not isinstance(block, dict) or "heading" not in block:
                c.fail(f"\"lock\".\"{key}\"", f"is {lock[key]!r}: it names a block of \"{page_name}\" that has a heading, as \"{page_name}.<block>\"")


def check_rules(rules, kinds, pace, where="the rules"):
    """Check a list of beat rules against the kinds and the pace numbers they may name. Raises PackError."""
    c = _Pack(where)
    sure, filled = set(), {"length", "beats"}       # the kinds a "count" with "stop" made sure of; what "info" may say
    texts = {"beats", "turns"}                        # of those, the ones that are a text ("3 turns"), not a number
    for i, rule in enumerate(rules, 1):
        at = f"\"script\".\"rules\", rule {i}"
        if not isinstance(rule, dict):
            c.fail(at, "is a { } block")
        what = rule.get("rule")
        if what not in RULES:
            raise PackError(f"{where}: the rule type {what!r} is not one of: {', '.join(RULES)}")
        at += f" ({what})"
        need, may = RULES[what]
        c.keys(rule, at, ("rule", "check") + need, may)
        c.text(rule, "check", at)
        for key in rule:
            v, here = rule[key], f"{at}.\"{key}\""
            if key in KIND_KEYS:
                c.among(rule, key, at, kinds)
            elif key == "kinds":
                c.texts(rule, key, at, among=kinds)
            elif key == "link":
                c.among(rule, key, at, LINKS)
            elif key in TEXT_KEYS:
                c.text(rule, key, at)
            elif key in FLAG_KEYS and not isinstance(v, bool):
                c.fail(here, f"is {v!r}: true or false")
            elif key in NUMBER_KEYS + PAIR_KEYS:
                if isinstance(v, str):
                    if v not in pace:
                        c.fail(here, f"names the number {v!r}, which is not in \"pace\" ({', '.join(pace)})")
                    v = pace[v]
                c.pair(v, here) if key in PAIR_KEYS else c.number(v, here, above=0 if key == "most_then" else None)
        if what == "count":
            n = pace[rule["exactly"]] if isinstance(rule["exactly"], str) else rule["exactly"]
            if isinstance(n, float) and n != int(n) or n < 0:
                c.fail(f"{at}.\"exactly\"", f"is {n!r}: a whole number")
            if rule.get("stop") and n >= 1:
                sure.add(rule["kind"])
        if what in MEASURED_FROM and rule[MEASURED_FROM[what]] not in sure:
            kind = rule[MEASURED_FROM[what]]
            c.fail(at, f"measures from the {kind}: a \"count\" rule of the kind {kind!r} with \"stop\": true comes before it, "
                       f"so the {kind} is there when this rule runs")
        if what in ONE_OF and (ONE_OF[what][0] in rule) == (ONE_OF[what][1] in rule):
            a, b = ONE_OF[what]
            c.fail(at, f"takes \"{a}\" (one kind) or \"{b}\" (a list of kinds); it has " + ("both" if a in rule else "neither"))
        if what in COUNTS_A_THING:
            if ("kinds" in rule) == ("link" in rule):
                c.fail(at, "counts one thing: the beats of \"kinds\" (a list of kinds), or a \"link\"; it has "
                           + ("both" if "kinds" in rule else "neither"))
            name = rule["name"]
            if not WORD.fullmatch(name):
                c.fail(f"{at}.\"name\"", f"is {name!r}: one small word, what the messages call the thing (\"turn\")")
            if what == "rate":
                filled.update((f"{name}s", f"{name}s_per_min"))
                texts.add(f"{name}s")
            else:
                filled.add(f"longest_without_{name}")
        if what == "turns":
            filled.add("turns")
        elif what == "place":
            filled.add(f"{rule['kind']}_at")
        elif what == "tail":
            filled.add("tail")
        elif what == "info":
            try:
                names = [re.split(r"[.\[]", name)[0] for _, name, _, _ in string.Formatter().parse(rule["say"]) if name is not None]
            except ValueError as e:
                c.fail(f"{at}.\"say\"", f"is not a text with {{names}} in it: {e}")
            for name in names:
                if name not in filled:
                    c.fail(f"{at}.\"say\"", f"names {{{name}}}, which no rule before it fills (filled here: {', '.join(sorted(filled))})")
            try:                                     # the line is written once here, with made-up values of the right kind
                rule["say"].format(**{name: "1 beat" if name in texts else 0.5 for name in filled})
            except Exception as e:
                c.fail(f"{at}.\"say\"", f"cannot be written ({type(e).__name__}: {e}): {{length}}, {{tail}} and the {{…_at}} "
                                         f"values are numbers, {{beats}} and {{turns}} are texts")


def ideas_needed(stock, films=None):
    """How many ideas a plan takes: the pack's "least". For few films, fewer: "each" (when the pack has it) for each film and
    each spare, so that one film alone is chosen from a handful and not from twenty."""
    return min(stock["least"], stock["each"] * films) if films and "each" in stock else stock["least"]


def pace_of(pack_pace, block):
    """The pace numbers of a season: the pack's, with the changes of the season's "pace" block (the brief's; an older
    page's own). Returns (pace, problems): a problem is (name, message), for a block or a value no rule could use,
    and for a name the pack does not have: no rule would read it, so the number the producer wanted would not hold."""
    pace = dict(pack_pace)
    if not block:
        return pace, []
    if not isinstance(block, dict):
        return pace, [("-", f"the \"pace\" block is {block!r}: it is a {{ }} block of numbers by name ({', '.join(pack_pace)})")]
    problems = []
    for name, v in block.items():
        if name not in pack_pace:
            near = difflib.get_close_matches(str(name), list(pack_pace), 1)
            problems.append((str(name), f"\"{name}\" is not a number of this format"
                                        + (f" (is it \"{near[0]}\"?)" if near else "") + f": its numbers are {', '.join(pack_pace)}"))
        elif isinstance(pack_pace[name], list):
            if not isinstance(v, list) or len(v) < 2 or not all(_is_number(x, flags=True) for x in v[:2]):
                problems.append((name, f"\"{name}\" is {v!r}: two numbers, [from, to]"))
        elif not _is_number(v, flags=True):
            problems.append((name, f"\"{name}\" is {v!r}: a number"))
    pace.update(block)
    return pace, problems


# ---------- how fast a film goes ----------
# The rule types that say how fast an episode goes, and the side of their number: "least" is a floor, "most" a ceiling.
# "turns" is a count for a whole film: between two seasons it is compared as so many a minute, for their films may have other lengths.
SPEED = {"rate": "least", "turns": "least", "gap": "most", "longest_beat": "most"}


def _marks(rule, rows):
    """Where the thing a "rate" or a "gap" counts is, as (from, to) in seconds: a beat of one of the kinds for as
    long as it lasts; a link at the moment its beat starts."""
    if "link" in rule:
        return [(r[0], r[0]) for r in rows[1:] if r[3] == rule["link"]]
    return [(r[0], r[1]) for r in rows if r[2] in rule["kinds"]]


def _stretches(rule, rows):
    """The stretches without the thing a "gap" counts, as (from, to): before the first one, between them, after the last."""
    edges = [0.0] + [x for mark in _marks(rule, rows) for x in mark] + [rows[-1][1]]
    return [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]


def _speed(rule, rows):
    """What one episode reaches on a rule of SPEED: a rate a minute (of the turns too), or seconds."""
    what, length = rule["rule"], rows[-1][1]
    if what == "rate":
        return len(_marks(rule, rows)) / (length / 60) if length > 0 else 0.0
    if what == "gap":
        return max(b - a for a, b in _stretches(rule, rows))
    if what == "longest_beat":
        return max(r[1] - r[0] for r in rows)
    return sum(1 for r in rows[1:] if r[3] == "but") / (length / 60) if length > 0 else 0.0


def speeds(rules):
    """{the number's name: the type of its rule}: the pack's "pace" numbers that say how fast a film goes. A number that is
    written into the rule itself has no name: no brief can change it."""
    return {rule.get(SPEED[rule["rule"]]): rule["rule"] for rule in rules if rule["rule"] in SPEED and isinstance(rule.get(SPEED[rule["rule"]]), str)}


def reached(rules, episodes):
    """How fast a finished season went in its slowest episode, for every number of the pack's "pace" that says how fast a
    film goes: {the number's name: (what was reached, the episode)}. `episodes`: {number: rows, as beat_rules takes them}."""
    out, named = {}, speeds(rules)
    for rule in rules:
        side = SPEED.get(rule["rule"])
        name = rule.get(side) if side else None
        if name not in named:
            continue
        for n, rows in episodes.items():
            v = _speed(rule, rows)
            if name not in out or (v < out[name][0] if side == "least" else v > out[name][0]):
                out[name] = (v, n)
    return out


def slower(rules, pace, before, film_s=None):
    """The numbers of `pace` that let a season go more than a tenth slower than the one `before` it went (reached()):
    [(name, side, the number, what was reached, the episode, the number that keeps the speed)]. `film_s`: how many seconds a
    film of the new season has. A count of turns is held against what the speed of the last season makes in so many seconds
    (without `film_s` it is left out)."""
    out = []
    for name, kind in speeds(rules).items():
        if name not in before or kind == "turns" and not film_s:
            continue
        (v, ep), now, side = before[name], pace[name], SPEED[kind]
        v = v * film_s / 60 if kind == "turns" else v
        holds = (lambda x: x >= .9 * v - 1e-9) if side == "least" else (lambda x: x <= 1.1 * v + 1e-9)         # noqa: E731, B023
        if holds(now):
            continue
        if kind == "turns":
            keep = max(math.floor(v + .5), math.ceil(.9 * v - 1e-9))
        else:                                                # a round number near it that is not slower itself
            near = (math.floor(v * k + 1e-6) / k if side == "least" else math.ceil(v * k - 1e-6) / k for k in (10, 100, 1000))
            keep = next((x for x in near if holds(x)), v)
        out.append((name, side, now, v, ep, keep))
    return out


# ---------- the rules of the beats ----------
def beat_rules(rules, rows, pace, rep, ep, hook_by=None):
    """Run a pack's beat rules on one episode's beats. `rows`: (start, end, kind, link, number), in order, not empty.
    `pace`: the pack's numbers, with the season brief's changes. Findings go to `rep` under each rule's "check".
    Returns True when every rule ran, False when a rule with "stop" failed (the rules after it were not run).
    The rules are a loaded pack's, or were passed through check_rules."""
    length = rows[-1][1]
    links = [r[3] for r in rows[1:]]
    found = {"length": length, "beats": P.plural(len(rows), "beat")}

    def number(x):
        return pace[x] if isinstance(x, str) else x

    def of(kind):
        return [r for r in rows if r[2] == kind]

    for rule in rules:
        what, check, kind = rule["rule"], rule["check"], rule.get("kind")
        if what in MEASURED_FROM and not of(rule[MEASURED_FROM[what]]):
            # a checked pack never comes here: the "count" rule before this one stopped the list. A season's "pace"
            # block that sets that count to 0 does.
            rep.error(check, ep, f"no {rule[MEASURED_FROM[what]]} to measure from")
            continue
        if what == "first":
            if rows[0][2] != kind:
                rep.error(check, ep, f"the first beat is the {kind}")
            elif rule.get("by_fit") and hook_by is not None and rows[0][1] > hook_by + 1e-6:
                rep.error(check, ep, f"the {kind} ends at {rows[0][1]:g} s: the platform fit says by {hook_by:g} s")
        elif what == "longest_beat":
            most = number(rule["most"])
            for a, b, _, _, i in rows:
                if b - a > most + 1e-6:
                    rep.error(check, ep, f"beat {i} is {b - a:.1f} s long: something new at least every {most:g} s")
        elif what == "next":
            these, then, most = of(kind), rule["next"], number(rule.get("most"))
            if most is not None and len(these) > most:
                rep.error(check, ep, f"{len(these)} {kind}s: at most {WORDS.get(most, most)}, right before the {then}")
            for r in these:
                if r[4] == len(rows) or rows[r[4]][2] != then:
                    rep.error(check, ep, f"beat {r[4]} is a {kind}, but the {then} doesn't follow it")
        elif what == "turns":
            buts, least = links.count("but"), number(rule["least"])
            found["turns"] = P.plural(buts, "turn")
            if buts < least:
                rep.error(check, ep, f"{P.plural(buts, 'turn')} (a \"but\" link): it takes at least {least}")
            for _, _, k, link, i in rows[1:]:
                if kind and k == kind and link != "but":
                    rep.warn(check, ep, f"beat {i} is a {kind}, but its link is \"{link}\"")
        elif what == "chain":
            thens, share = links.count("then"), number(rule["most_then"])
            if thens > share * len(links) + 1e-6:
                rep.error(check, ep, f"{thens} of {len(links)} links are \"then\": at most "
                                     + (f"1 in {round(1 / share)}" if share else "none"))
            if any(x == y == "then" for x, y in zip(links, links[1:])):
                rep.error(check, ep, "two \"then\" links in a row")
        elif what == "count":
            n = number(rule["exactly"])
            if len(of(kind)) != n:
                rep.error(check, ep, f"{P.plural(len(of(kind)), kind)}: an episode has exactly {WORDS.get(n, n)}")
                if rule.get("stop"):
                    return False
        elif what == "place":
            at, span = of(kind)[0][0] / length, number(rule["at"])
            lo, hi = span[0], span[1]
            found[f"{kind}_at"] = at
            if not lo - 1e-6 <= at <= hi + 1e-6:
                rep.error(check, ep, f"the {kind} starts at {at:.0%} of the length: it belongs at {lo:.0%} to {hi:.0%}")
        elif what == "before":
            anchor, least = of(rule["anchor"])[0], number(rule["least"])
            n = sum(1 for r in rows if r[2] == kind and r[4] < anchor[4])
            if n < least:
                rep.error(check, ep, f"{P.plural(n, kind)} before the {rule['anchor']}: it takes at least {least}")
        elif what == "after":
            anchor = of(rule["anchor"])[0]
            if not [r for r in rows if r[2] == kind and r[4] > anchor[4]]:
                rep.error(check, ep, f"no {kind} after the {rule['anchor']}" + (f": {rule['why']}" if rule.get("why") else ""))
        elif what == "tail":
            anchor, most = of(rule["anchor"])[0], number(rule["most"])
            later = [r for r in rows if r[2] in (rule.get("kinds") or (kind,)) and r[4] > anchor[4]]
            tail = length - (later[-1] if later else anchor)[1]
            found["tail"] = tail
            if tail > most * length + 1e-6:
                rep.error(check, ep, f"{tail:.1f} s after {rule['name']} ({tail / length:.0%} of the length): at most {most:.0%}")
        elif what == "last":
            if rows[-1][2] != kind:
                rep.error(check, ep, f"the last beat is the {kind}")
        elif what == "rate":
            name, least, n, per_min = rule["name"], number(rule["least"]), len(_marks(rule, rows)), _speed(rule, rows)
            found[f"{name}s"], found[f"{name}s_per_min"] = P.plural(n, name), per_min
            if per_min < least - 1e-9:
                rep.error(check, ep, f"{P.plural(n, name)} in {length:g} s ({shown(per_min, least, 1)} a minute): it takes at least {least:g} a minute")
        elif what == "gap":
            name, most = rule["name"], number(rule["most"])
            found[f"longest_without_{name}"] = _speed(rule, rows)
            for a, b in _stretches(rule, rows):
                if b - a > most + 1e-6:
                    rep.error(check, ep, f"{shown(b - a, most, 0)} s without a {name} (from {a:g} s to {b:g} s): at most {most:g} s")
        elif what == "info":
            try:
                rep.info(check, ep, rule["say"].format(**found))
            except Exception:                        # a rule above did not run (see "no … to measure from")
                rep.info(check, ep, "not everything could be counted")
    return True


def main(argv=None):
    errors = 0
    for f in ids():
        try:
            h = load(f) or {}
        except PackError as e:
            print(f"ERROR pack {f} {e}")
            errors += 1
            continue
        built = [p for p in PAGES if p in h]
        print(f"{f}  version {h.get('version')}  built: {', '.join(built) or 'nothing'}")
    print(json.dumps({"packs": ids(), "errors": errors}))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
