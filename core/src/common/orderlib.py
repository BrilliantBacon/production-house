#!/usr/bin/env python3
"""orderlib.py: the order of a season (or of a new story): every input of both modules, by name and version.
A library; both modules read the order through it. The command for a person is src/order.py.

The page: input/<id>.md in the project (<id> = the season's ID, or the story's ID for a new story plan). The producer
writes it; neither module does. Its JSON header has three blocks, like the arguments of a function:
    shared      the inputs both modules get (the same ones, in the same versions)
    story_writer      the inputs only the Story writer gets
    video_production  the inputs only Video production gets (a season's order; a story's order has none)
The list of the inputs, with what each module does with each one, is INPUTS below; the order page says
each one in plain words.

The rules:
- every input is there; an empty one says "none"; no program fills one in;
- "obey": the module must follow it. "know": the module is told, and no check fails on it;
- a module checks its own part only: the Story writer's programs never look at a production input;
- an order names the things of ONE series: its ID, its story, its characters, its setting, its canon, its brief and its
  script all carry the same brand code (the start of every ID: ab-s03, ab-short1 -> ab). What every series shares (the
  formats, the platform fits, the themes, the looks, the styles, the engines, the fixed rules) carries no brand.
"""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote

import header as H
import prodlib as P
import projectlib as PL
import records as R

OBEY, KNOW, NOT = "obey", "know", "-"
# block, key, the input in words, what the Story writer does with it, what Video production does with it, what it names
INPUTS = [
    ("shared", "purpose", "the purpose: a test or a real season; views or sales", KNOW, KNOW, "purpose"),
    ("shared", "episodes", "the episode plan: the format, how many (`count`), how many more in reserve in case one falls out (`spares`), the shortest and the longest in "
     "seconds (`length_s`; outside the format's length or the app's target only with the reason beside it, `length_why`). A story's order: how many seasons "
     "(`seasons`: [fewest, most]; one film alone: [1, 1]), and those numbers of its first season that somebody has named already", OBEY, OBEY, "episodes"),
    ("shared", "platforms", "the platforms", OBEY, OBEY, "platforms"),
    ("shared", "audience", "the audience and the rating", OBEY, OBEY, "theme"),
    ("shared", "tone", "the genre and the tone", OBEY, OBEY, "theme"),
    ("shared", "language", "the language on screen, the words, the reading time", OBEY, OBEY, "language"),
    ("shared", "setting", "the setting: the place, the time, what exists in this world", OBEY, OBEY, "setting"),
    ("shared", "characters", "the characters: who they are, how they behave", OBEY, OBEY, "brand"),
    ("shared", "character_looks", "the characters' looks, in words", KNOW, OBEY, "brand"),
    ("shared", "voice", "who talks, or nobody", OBEY, OBEY, "voice"),
    ("shared", "look", "the look card: half a page and one picture", KNOW, OBEY, "look"),
    ("shared", "music", "is there music", KNOW, OBEY, "text"),
    ("shared", "rules", "the fixed rules", OBEY, OBEY, "rules"),
    ("shared", "references", "works to learn from, and what may not be copied", KNOW, KNOW, "text"),
    ("shared", "product", "the product and the link", OBEY, OBEY, "product"),
    ("story_writer", "idea", "the owner's idea: the brief", OBEY, NOT, "file"),
    ("story_writer", "canon", "the story canon and the earlier episodes", OBEY, NOT, "files"),
    ("story_writer", "last_review", "the last story review", KNOW, NOT, "text"),
    ("video_production", "script", "the movie script", NOT, OBEY, "script"),
    ("video_production", "style", "the style sheet: the technical look", NOT, OBEY, "style"),
    ("video_production", "kit", "the kit: this brand built in this style", NOT, OBEY, "kit"),
    ("video_production", "engine", "the engine: the program that draws", NOT, OBEY, "engine"),
    ("video_production", "outside_assets", "assets we did not make, with their licences", NOT, OBEY, "text"),
    ("video_production", "sound", "the sound palette and how a voice is made", NOT, OBEY, "kit"),
    ("video_production", "captions", "the caption fonts and styles", NOT, OBEY, "kit"),
    ("video_production", "file", "the file numbers: pixels, frames a second, safe box, loudness", NOT, OBEY, "format"),
    ("video_production", "machine", "the machine the engine runs on", NOT, OBEY, "text"),
    ("video_production", "last_review", "the last production review and the lessons", NOT, KNOW, "text"),
]
BLOCKS = ("shared", "story_writer", "video_production")
HEADER_KEYS = ("type", "id", "for", "story", "season_no", "written_by", "date")
RUNS, GOALS = ("test", "real"), ("views", "sales")
FOR = ("season", "story")
FOLDER = "input"


SEASON_ID = re.compile(r"^[a-z]{2,4}-s[0-9]{2}$")            # ab-s04 (core/plan/conventions.md: two digits)
STORY_ID = re.compile(r"^[a-z]{2,4}-(long|short)[0-9]+$")    # ab-short2
WORDS = ("The idea", "In plain words")                      # the section for the user's own words; the second is its name on the pages of before


STORY_OK = "SW10 approve"                                  # the record that approves a story plan


def place(h, fmt, root=P.ROOT):
    """A season's place in its story's plan: (the plan's header, the season's row in it, [(which line, what is wrong)]). `h` names the "story" and the
    "season_no" (an order, a brief, a season plan); `fmt` is the season's format."""
    story, no = str(h.get("story") or "-"), h.get("season_no")
    page, ask = Path(root) / "components/stories" / story / "story.md", f"python3 src/pipeline.py {story} names the next step"
    if not page.is_file():
        return None, None, [("story", f"{story} has no story plan yet, and a season is one row of it: {ask}")]
    sh, problem = P.read_header(page)
    if problem:
        return None, None, [("story", f"the season's story plan: {problem}")]
    bad = []
    if not R.passed(page, STORY_OK, root):
        bad.append(("story", f"the story plan of {story} is not approved as it stands: {ask}"))
    if sh.get("format") != fmt:
        bad.append(("story", f"the story plan of {story} is {sh.get('format')!r}, the season is {fmt!r}: a season has the format of its story. Draft its order from the last "
                             f"{fmt} season (python3 src/order.py new <season> --from …), or begin a new story"))
    try:
        rows = H.table(page, "The seasons", strict=True)
    except ValueError as e:
        return sh, None, bad + [("story", str(e))]
    row = next((r for r in rows if r.get("No", "").strip() == str(no)), None)
    if row is None:
        has = [r.get("No", "").strip() for r in rows]
        bad.append(("season_no", f"the story plan of {story} has no season {no!r} (it has {', '.join(has)}): the writer gives it a row first "
                                 "(plan/story/story-writer.md §5b-1), or the season begins a new story"))
    return sh, row, bad


def planned(h, row):
    """What a story plan holds for this season, in one line."""
    what, new = next((row[k].strip() for k in ("Theme", "Goal") if row.get(k, "").strip()), ""), row.get("New", "").strip()
    return (f"season {h.get('season_no')} of {h.get('story')} is \"{row.get('Title', '').strip()}\" in the story plan" + (f" ({what.rstrip('.')})" if what else "")
            + (f", and brings {new}" if new.strip("-— ") else ""))


def path_of(oid, root=P.ROOT):
    return Path(root) / FOLDER / f"{oid}.md"


def idea(oid, root=P.ROOT):
    """(the user's own words on an input page, None), or (None, why it has none)."""
    text = path_of(oid, root).read_text(encoding="utf-8")
    got = next((s for s in (P.section(text, title) for title in WORDS) if s is not None), None)
    told = re.sub(r"<!--.*?-->", "", got or "", flags=re.S).strip()                     # (a comment is no word of the user, and no gap either)
    if not told or re.search(r"<[^<>]+>", told):                                        # empty, or a `<…>` nobody filled in
        return None, f'the section "## {WORDS[0]}" is not written: what it is about, in the user\'s own words (one line is enough)'
    return told, None


def read(oid, root=P.ROOT):
    """(the order's header, None), or (None, why). `oid` is a season ID or a story ID."""
    p = path_of(oid, root)
    if not p.is_file():
        frm = "<an order of this series; without --from for the first story of a new series>" if STORY_ID.match(str(oid)) else "<the last season of its kind, short or long>"
        return None, f"no order page {P.rel(p, root)}: the producer writes it first (python3 src/order.py new {oid} --from {frm})"
    h, problem = P.read_header(p)
    if problem:
        return None, problem
    if h.get("type") != "order" or h.get("id") != oid:
        return None, f'{P.rel(p, root)} is not the order of {oid} ("type": "order", "id": "{oid}")'
    return h, None


def value(h, block, key):
    return ((h or {}).get(block) or {}).get(key)


def ref_of(v):
    """'ab@1.5' -> ('ab', '1.5'); None when it is not such a name."""
    try:
        return P.parse_ref(v)
    except P.ComponentError:
        return None


def id_of(v):
    """The plain ID of a named component: 'ab@1.5' -> 'ab'."""
    got = ref_of(v)
    return got[0] if got else None


def wanted(kind, part):
    """The inputs an order of this kind has, for one part ("story": shared + story; "production"; "all")."""
    blocks = {"story": BLOCKS[:2], "production": (BLOCKS[0], BLOCKS[2]), "all": BLOCKS}[part]
    return [i for i in INPUTS if i[0] in blocks and not (kind == "story" and i[0] == "video_production")]


# ---------------------------------------------------------------- the check
def _component(kind, v, rid, rep, root, opening=False):
    got = ref_of(v)
    if not got:
        rep.error("order", rid, f"{v!r} names no {kind} with its version (for example <id>@1.0)")
        return None
    try:
        h, p = P.load_component(kind, got[0], root)
    except P.ComponentError as e:
        rep.error("order", rid, str(e))
        return None
    now = h.get("version")
    if now != got[1]:
        a, b = P.version_tuple(got[1]), P.version_tuple(now)
        if a and b and a < b and kind == "kit":            # a season's build raises its own kit's version; rigcheck proves that a
            rep.info("order", rid, f"the order says {v}; the kit has grown to {now} (a build only adds)")     # kit only grows
        elif a and b and a < b:
            text = f"the order says {v}, and {P.rel(p, root)} is now at {now}: read its changelog"
            if opening:                                    # the programs use the file as it is now: the order must say so
                rep.error("order", rid, f"{text}, then write {now} on the order (production starts with what is there now)")
            else:
                rep.warn("order", rid, f"{text}; a season does not change its versions in the middle")
        else:
            rep.error("order", rid, f"the order says {v}, and {P.rel(p, root)} is at {now}")
    return h


def _whole(x, low):
    return isinstance(x, int) and not isinstance(x, bool) and x >= low


def check(h, rep, root=P.ROOT, part="all", opening=False):
    """Every input of the part is there, and names something that exists. `part`: "story" (the Story writer's check:
    it opens no production file), "production", or "all" (the main program). `opening`: Video production opens the
    season now (VP1, the first time): an older version of one of its own inputs is an error, not a warning."""
    root = Path(root)
    kind = h.get("for")
    if kind not in FOR:
        rep.error("order", "for", f'"for" is {kind!r}: an order is for a "season" or for a "story"')
        return
    if kind == "season" and (not isinstance(h.get("story"), str) or not _whole(h.get("season_no"), 1)):
        rep.error("order", "story", 'a season\'s order names its "story" and its "season_no"')
    inputs = wanted(kind, part)
    for key in h:                                          # nothing that is not on the list
        if key not in HEADER_KEYS + BLOCKS:
            rep.error("order", key, "is not a line of an order page (src/common/orderlib.py HEADER_KEYS and INPUTS)")
    for block in BLOCKS:
        for key in (h.get(block) or {}):
            if not any(i[0] == block and i[1] == key for i in INPUTS):
                rep.error("order", f"{block}.{key}", "is not an input on the list (src/common/orderlib.py INPUTS)")
    for block, key, words, _, _, what in inputs:
        rid, v = f"{block}.{key}", value(h, block, key)
        if v is None or v == "" or v == [] or v == {}:
            rep.error("order", rid, f'{words}: not on the order. An empty input says "none"')
            continue
        if "<" in json.dumps(v, ensure_ascii=False):
            rep.error("order", rid, f"{words}: not filled in ({json.dumps(v, ensure_ascii=False)})")
            continue
        if what == "purpose":
            if not isinstance(v, dict) or v.get("run") not in RUNS or v.get("goal") not in GOALS:
                rep.error("order", rid, f'{v!r}: write {{"run": "test" or "real", "goal": "views" or "sales"}}')
        elif what == "episodes":
            _check_episodes(v, kind, rid, rep, root)
        elif what == "platforms":
            if not isinstance(v, list):
                rep.error("order", rid, f"{v!r}: a list of platform fits, for example [\"tt@0.1\"]")
                continue
            for one in v:
                _component("platform", one, rid, rep, root)
        elif what == "language":
            if not isinstance(v, dict) or not v.get("text"):
                rep.error("order", rid, f'{v!r}: write {{"text": "en", "theme": "<theme>@<version>"}}')
            else:
                _component("theme", v.get("theme"), rid, rep, root)
        elif what == "voice":
            if not P.voice_in(v, P.VOICES):
                rep.error("order", rid, f"{v!r}: none, own_sounds or talk")
        elif what in ("theme", "setting", "brand", "look", "style", "engine", "format"):
            _component(what, v, rid, rep, root, opening and block == "video_production")
        elif what == "kit":
            _component("kit", v, rid, rep, root)
        elif what == "rules":
            _component("rules", v, rid, rep, root)
        elif what == "product":
            rules, _ = P.read_header(root / P.COMPONENT_PATHS["rules"])
            if v != "none" and not (rules or {}).get("links_open"):
                rep.error("order", rid, "links and products are closed (components/rules.md, \"links_open\": false): the order says \"none\"")
        elif what in ("file", "files", "script"):
            for one in (v if isinstance(v, list) else [v]):
                if what == "file" and str(one).endswith("/brief.md") and not (root / str(one)).exists():
                    rep.warn("order", rid, f"{one} is not written yet: the brief is the producer's (SW1), when its turn comes")
                elif what != "script" and not (root / str(one)).exists():
                    rep.error("order", rid, f"no file {one}")
                if what == "script" and not str(one).endswith("/script.md"):
                    rep.error("order", rid, f"{one!r}: the path of the season's script.md")
        elif not isinstance(v, (str, list)):
            rep.error("order", rid, f'{v!r}: write words, a file, or "none"')
    _check_one_series(h, rep, root, part)
    _check_length(h, rep, root)
    if kind == "season" and part in ("story", "all"):
        _check_place(h, rep, root)
    if kind == "season" and part in ("production", "all"):
        _check_production(h, rep, root)


def _check_place(h, rep, root):
    """The season is a row of its story's plan. (A season of another format, or one the plan does not have, passed every check up to the season plan:
    the first agent would have been paid for nothing.) A season whose script is locked has been through it."""
    story, oid = h.get("story"), str(h.get("id") or "")
    if not isinstance(story, str) or (root / "components/stories" / story / oid / "script.md").is_file():
        return
    _, row, bad = place(h, id_of((value(h, "shared", "episodes") or {}).get("format")) if isinstance(value(h, "shared", "episodes"), dict) else None, root)
    for key, why in bad:
        rep.error("order", key, why)
    if row and not bad:
        rep.info("order", "story", f"{planned(h, row)}. Does the idea ask for something else? plan/production/producer.md §1b says what to do")


def brand_of(any_id):
    """'ab-s03', 'ab-short1' or 'ab-s03e001-short-v1' -> 'ab': every ID of a series starts with its brand's code."""
    return str(any_id or "").split("-")[0]


def _check_one_series(h, rep, root, part):
    """An order names the things of one series only. (An order copied from another series' passes every other check with that
    one's story, character, setting, kit and canon.)"""
    kind, oid = h.get("for"), str(h.get("id") or "")
    brand = brand_of(oid)
    story = h.get("story") if kind == "season" else oid
    if not isinstance(story, str) or not brand:
        return
    if brand_of(story) != brand:
        rep.error("order", "story", f"the story {story!r} is of the brand {brand_of(story)!r}, and {oid} is of {brand!r}: "
                                     f"a season lives in a story of its own series")
    for key in ("characters", "character_looks"):
        cid = id_of(value(h, "shared", key))
        if cid and cid != brand:
            rep.error("order", f"shared.{key}", f"{value(h, 'shared', key)}: the brand {cid!r}, and {oid} is of the series {brand!r} "
                                                f"(components/brands/{brand}/brand.md)")
    sid = id_of(value(h, "shared", "setting"))
    if sid:
        try:
            owner = P.load_component("setting", sid, root)[0].get("brand")
        except P.ComponentError:
            owner = None                                   # (a missing setting is the check's own error, above)
        if owner and owner != brand:
            rep.error("order", "shared.setting", f"the setting {sid!r} is of the brand {owner!r} (its \"brand\" line), and {oid} is of "
                                                 f"{brand!r}. A setting two series share names no brand")
    home = f"components/stories/{story}/{oid}/" if kind == "season" else f"components/stories/{oid}/"
    filled = lambda x: isinstance(x, str) and "<" not in x     # noqa: E731

    def stays(rid, named):
        """A path an order names is a plain one inside the project: no '..', no link out. (A path that begins
        with the series' own folder may climb out of it with '..'.)"""
        try:
            PL.inside(root, named)
            return True
        except PL.ProjectError as e:
            rep.error("order", rid, str(e))
            return False

    if part in ("story", "all"):
        idea = value(h, "story_writer", "idea")
        if filled(idea) and stays("story_writer.idea", idea) and not idea.startswith(home):
            rep.error("order", "story_writer.idea", f"{idea}: the brief of {oid} lives in its own folder, {home}")
        canon = value(h, "story_writer", "canon")
        for one in canon if isinstance(canon, list) else []:
            if filled(one) and stays("story_writer.canon", one) and not one.startswith((f"components/brands/{brand}/", f"components/stories/{brand}-")):
                rep.error("order", "story_writer.canon", f"{one}: not a page of the series {brand!r}. The canon of a series is in "
                                                         f"components/brands/{brand}/ and components/stories/{brand}-…/")
    if kind == "season" and part in ("production", "all"):
        script = value(h, "video_production", "script")
        if filled(script) and stays("video_production.script", script) and script != home + "script.md":
            rep.error("order", "video_production.script", f"{script}: the script of {oid} is {home}script.md")


def _check_episodes(v, kind, rid, rep, root):
    if not isinstance(v, dict):
        rep.error("order", rid, f"{v!r}: an object with the format and the numbers")
        return
    _component("format", v.get("format"), rid + ".format", rep, root)
    if kind == "story":
        s = v.get("seasons")
        if not (isinstance(s, list) and len(s) == 2 and all(_whole(x, 1) for x in s) and s[0] <= s[1]):
            rep.error("order", rid + ".seasons", f"{s!r}: [fewest, most] seasons of the story")
    # a season's order has these numbers; a story's order has those that whoever asked has named, for its first season
    for key, right, words in (("count", lambda x: _whole(x, 1), "how many episodes, a whole number"),
                              ("spares", lambda x: _whole(x, 0), "how many spare episodes, a whole number"),
                              ("length_s", _a_length, "[shortest, longest] in seconds")):
        if (kind == "season" or key in v) and not right(v.get(key)):
            rep.error("order", f"{rid}.{key}", f"{v.get(key)!r}: {words}")


def _a_length(ln):
    return isinstance(ln, list) and len(ln) == 2 and all(P.is_number(x) for x in ln) and float(ln[0]) <= float(ln[1])


def outside(h, root=P.ROOT):
    """[(whose, its length_s or target_s, a film can keep to both)]: the numbers of the format and of the apps' fits that the order's own length does not
    keep to. The storyboard's check holds every film to them (D1, D5), so a season ordered outside them would stop there, after the whole story was written."""
    e, out = value(h, "shared", "episodes"), []
    ln = e.get("length_s") if isinstance(e, dict) else None
    fmt = id_of(e.get("format")) if isinstance(e, dict) else None
    if not _a_length(ln) or not fmt:
        return out

    def head(kind, cid):
        try:
            return P.load_component(kind, cid, root)[0] if cid else {}
        except P.ComponentError:                         # (a name that leads nowhere is the check's own error)
            return {}
    rows = [(f"the format {fmt}", head("format", fmt).get("length_s"))]
    fits = value(h, "shared", "platforms")
    for code in (id_of(x) for x in (fits if isinstance(fits, list) else [])):
        rows.append((f"the app's fit {code}", ((head("platform", code).get(fmt) or {}).get("story") or {}).get("target_s")))
    for whose, its in rows:
        if _a_length(its) and (ln[0] < its[0] or ln[1] > its[1]):
            out.append((whose, its, max(ln[0], its[0]) <= min(ln[1], its[1])))
    return out


# A length somebody asks for in their own words: a number of seconds or minutes in one sentence with the films ("a film of 9 seconds").
FILM_WORDS = re.compile(r"\b(?:videos?|films?|movies?|clips?|cartoons?|episodes?|shorts?|animations?)\b", re.I)
NUMBER_WORDS = {**{w: n for n, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), 1)},
                **{w: n for n, w in zip(range(20, 100, 10), "twenty thirty forty fifty sixty seventy eighty ninety".split())}}
NUMBER_WORDS.update({f"{ten} {one}": NUMBER_WORDS[ten] + NUMBER_WORDS[one] for ten in list(NUMBER_WORDS)[19:] for one in list(NUMBER_WORDS)[:9]}, **{"a hundred": 100, "one hundred": 100})      # twenty-five
_WORDS = "|".join(w.replace(" ", r"[\s-]") for w in sorted(NUMBER_WORDS, key=len, reverse=True))
_N = rf"(?:[0-9]{{1,3}}(?:,[0-9]{{3}})+|[0-9]+(?:[.,][0-9]+)?|{_WORDS})"
ASKED_LENGTH = re.compile(rf"\b(?:(?P<m>[0-9]{{1,2}}):(?P<s>[0-5][0-9])(?:\s*(?:minutes?|mins?))?"                                   # 1:30
                          rf"|(?P<min>{_N})\s*(?:minutes?|mins?)(?:\s*and)?\s*(?P<sec>{_N})\s*(?:seconds?|secs?|s)"                 # 1 minute 30 seconds
                          rf"|(?P<half>half a|a|one)[\s-]minute(?P<more>[\s-]and[\s-]a[\s-]half)?"                                 # half a minute
                          rf"|(?P<a>{_N})(?:\s*(?:-|–|to|or|and)\s*(?P<b>{_N}))?(?P<plus>[\s-]and[\s-]a[\s-]half)?(?P<gap>[\s-]*)(?P<unit>seconds?|secs?|s|minutes?|mins?|hours?))\b", re.I)


def _number(text):
    """"1,200", "1,5", "2.5", "twenty" or "twenty-five" as a number."""
    return NUMBER_WORDS.get(re.sub(r"[\s-]+", " ", text.lower())) or float(re.sub(r",(?=[0-9]{3}(?:\D|$))", "", text).replace(",", "."))


OF_YEARS = re.compile(r"(?:styles?|looks?|colou?rs?|music|songs?|anime|manga|tv|television|shows?|fashion|design|vibes?|feel(?:ing)?|retro|kids?)", re.I)          # "90s style"


def _years(number, before, after):
    """Whether "80s" or "1920s" means years. A length without a space is written the same way, so the words round it say which it is; in doubt it is a length,
    for whoever uses this only asks."""
    if not re.fullmatch(r"(?:1[7-9]|20)?[0-9]0", number):
        return False
    if len(number) == 4 or re.search(r"\b(?:the|early|late|mid)[\s-]+$", before, re.I):
        return True
    word = re.match(r"[\s-]+([a-z]+)", after, re.I)                                         # "an 80s cartoon"; but "a 60s film" may be a minute
    return bool(word and (OF_YEARS.fullmatch(word[1]) or number in ("50", "70", "80") and FILM_WORDS.fullmatch(word[1])))


def asked_length(words):
    """[(the words, from, to)], in seconds: the lengths the user's own words name in a sentence with the films. It may be a moment of the
    story, too ("in every film he has ten seconds"), so whoever uses this only asks."""
    out = []
    for sentence in re.split(r"(?<=[.!?])\s|\n", words or ""):
        for m in ASKED_LENGTH.finditer(sentence) if FILM_WORDS.search(sentence) else ():
            g = m.groupdict()
            if g["m"]:
                a = b = int(g["m"]) * 60 + int(g["s"])
            elif g["min"]:
                a = b = _number(g["min"]) * 60 + _number(g["sec"])
            elif g["half"]:
                a = b = 30 if g["half"].lower() == "half a" else 90 if g["more"] else 60
            else:
                if g["unit"].lower() == "s" and not g["gap"] and _years(g["b"] or g["a"], sentence[:m.start()], sentence[m.end():]):
                    continue
                k, half = {"m": 60, "h": 3600}.get(g["unit"][0].lower(), 1), .5 if g["plus"] else 0                # (two and a half minutes)
                a, b = (_number(g["a"]) + (0 if g["b"] else half)) * k, (_number(g["b"] or g["a"]) + half) * k
            out.append((m.group(0), float(min(a, b)), float(max(a, b))))
    return out


def unlike_the_idea(h, words):
    """What to ask when the user's own words name a length and the order has none, or one that leaves it out; "" when it is as they said."""
    e, asked = value(h, "shared", "episodes"), asked_length(words)
    ln = e.get("length_s") if isinstance(e, dict) else None
    if not asked or (_a_length(ln) and any(a <= ln[1] + 1e-6 and b >= ln[0] - 1e-6 for _, a, b in asked)):
        return ""
    has = f"the order says {ln[0]:g} to {ln[1]:g} s" if _a_length(ln) else "the order names no length, so the plan is made for the format's usual one"
    said = " and ".join(dict.fromkeys(f"\"{w}\"" for w, _, _ in asked[:3]))
    return (f"the idea says {said}, and {has}. Is that how long the films are to be? Then it goes into \"length_s\" of \"episodes\", in seconds, [shortest, longest] "
            f"(and, outside the usual length, \"length_why\" with the user's words). If it is something in the story, the order stays as it is")


def own_length(h, root=P.ROOT):
    """[shortest, longest] of a season that is ordered outside the usual lengths, with the reason on its order (`length_why`): the storyboard's check
    holds its films to this and to nothing else. None for every other season."""
    e = value(h, "shared", "episodes")
    return list(e["length_s"]) if isinstance(e, dict) and str(e.get("length_why") or "").strip() and outside(h, root) else None


def _check_length(h, rep, root):
    """The order's length is one that a film may have, or the order says why it is another (in the words of whoever asks). Else the storyboard's check
    would be the first to say no, when the story is written and paid for."""
    e, rid = value(h, "shared", "episodes"), "shared.episodes.length_s"
    if not isinstance(e, dict):
        return
    why, odd = str(e.get("length_why") or "").strip(), outside(h, root)
    said = ", ".join(f"{whose} has {its[0]} to {its[1]} s" for whose, its, _ in odd)
    if odd and why:
        rep.info("order", rid, f"{e['length_s']} is outside the usual ({said}): kept, because the order says why (\"{why}\"). Every check takes this length")
    elif odd:
        ask = "ask for a length inside, or say why on the order (\"length_why\": \"<the words of whoever asks>\"): then every check takes the order's length"
        if all(both for _, _, both in odd):
            rep.warn("order", rid, f"{e['length_s']}: {said}, and the storyboard's check refuses a film outside that: {ask}")
        else:
            rep.error("order", rid, f"{e['length_s']}: {said}, and the storyboard's check would refuse every film of this season: {ask}")
    elif why:
        rep.warn("order", "shared.episodes.length_why", "the length is a usual one, and needs no reason: take the line out")


def _check_production(h, rep, root):
    """The production inputs must fit each other: the kit is of this brand and this style, the engine is the style's."""
    def head(kind, key):
        cid = id_of(value(h, "video_production", key))
        try:
            return P.load_component(kind, cid, root)[0] if cid else {}
        except P.ComponentError:
            return {}
    style, kit = head("style", "style"), head("kit", "kit")
    brand = id_of(value(h, "shared", "characters"))
    if kit and brand and kit.get("brand") != brand:
        rep.error("order", "video_production.kit", f"the kit is of the brand {kit.get('brand')!r}, and the characters are {brand!r}")
    for key in ("sound", "captions"):                      # the palette and the caption styles are files of the kit
        ref = value(h, "video_production", key)
        if kit and id_of(ref) and id_of(ref) != kit.get("id"):
            rep.error("order", f"video_production.{key}", f"{ref}: the programs take them from the season's kit, {kit.get('id')!r}")
    if kit and style and kit.get("style") != style.get("id"):
        rep.error("order", "video_production.kit", f"the kit is built in the style {kit.get('style')!r}, and the order's style is {style.get('id')!r}")
    engine = id_of(value(h, "video_production", "engine"))
    if style and engine and style.get("engine") != engine:
        rep.error("order", "video_production.engine", f"the style {style.get('id')!r} is drawn by the engine {style.get('engine')!r}, not {engine!r}")
    look = id_of(value(h, "shared", "look"))
    if style and look and style.get("look") != look:
        rep.error("order", "video_production.style", f"the style {style.get('id')!r} builds the look {style.get('look')!r}, not {look!r}")
    fmt, file_ = value(h, "shared", "episodes") or {}, value(h, "video_production", "file")
    if isinstance(fmt, dict) and fmt.get("format") and file_ and fmt["format"] != file_:
        rep.error("order", "video_production.file", f"the file numbers are of {file_}, and the episode plan's format is {fmt['format']}")


# ---------------------------------------------------------------- what each module takes from it
def story_numbers(h):
    """The order's numbers under the names the Story writer's checks use."""
    e, lang = value(h, "shared", "episodes") or {}, value(h, "shared", "language") or {}
    return {"format": id_of(e.get("format")), "episodes": e.get("count"), "spares": e.get("spares"), "length_s": e.get("length_s"),
            "seasons": e.get("seasons"),
            "platforms": [id_of(x) for x in value(h, "shared", "platforms") or [] if id_of(x)] if isinstance(value(h, "shared", "platforms"), list) else None,
            "language": lang.get("text") if isinstance(lang, dict) else None, "voice": value(h, "shared", "voice"),
            "brand": id_of(value(h, "shared", "characters")), "theme": id_of(lang.get("theme")) if isinstance(lang, dict) else None}


def without_the_reason(episodes):
    """An order's (or a script's) episode numbers without the reason for their length: the reason is no input, the length is."""
    return {k: v for k, v in episodes.items() if k != "length_why"} if isinstance(episodes, dict) else episodes


def obeyed(h):
    """The shared inputs the Story writer obeys: when one changes, its pages are approved again."""
    got = {i[1]: value(h, "shared", i[1]) for i in INPUTS if i[0] == "shared" and i[3] == OBEY}
    if "episodes" in got:
        got["episodes"] = without_the_reason(got["episodes"])
    return got


def told(h):
    """The shared inputs the Story writer is only told: when one changes, its pages stay approved."""
    return {i[1]: value(h, "shared", i[1]) for i in INPUTS if i[0] == "shared" and i[3] == KNOW}


def story_hash(h):
    """One hash of what the Story writer obeys. The approval of a story page keeps it."""
    return hashlib.sha1(json.dumps(obeyed(h), ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def not_compared(script_header):
    """The obeyed inputs a script names nothing about: one locked before the order page existed. Nothing can tell
    whether they changed since, so the programs say it."""
    if isinstance((script_header or {}).get("inputs"), dict):
        return []
    return [i[1] for i in INPUTS if i[0] == "shared" and i[3] == OBEY
            and i[1] not in ("episodes", "platforms", "audience", "tone", "language", "characters", "voice")]


def compare(script_header, h):
    """The shared inputs the script was written with, against the order as it is now: (the obeyed ones that differ, the
    told ones that differ), each as [(input, the script's, the order's)]. A script locked before the order page
    existed names fewer inputs in its header: those are compared, and nothing else."""
    was = script_header.get("inputs")
    if not isinstance(was, dict):
        n, e = story_numbers(h), value(h, "shared", "episodes") or {}
        pairs = [(k, script_header.get(k), v) for k, v in (("format", n["format"]), ("episodes", e.get("count")), ("length_s", n["length_s"]),
                 ("platforms", n["platforms"]), ("language", n["language"]), ("voice", n["voice"]), ("theme", n["theme"]))]
        pairs.append(("characters", str(script_header.get("brand") or "").split("@")[0], n["brand"]))
        return [p for p in pairs if p[1] != p[2]], []
    ob, kn = obeyed(h), told(h)
    if "episodes" in was:                                # the lock writes the order's block as it stands, with its reason
        was = {**was, "episodes": without_the_reason(was["episodes"])}
    return ([(k, was.get(k), v) for k, v in ob.items() if was.get(k) != v],
            [(k, was.get(k), v) for k, v in kn.items() if was.get(k) != v])


PICTURE = r"\.(?:png|jpe?g|webp|gif|bmp|tiff?|svg|heic|avif|pdf|psd)"


def pictures_given(root=P.ROOT):
    """[path]: the pictures a project was given: every picture in its folder `ref/`."""
    base = Path(root) / "ref"
    return sorted(p.relative_to(root).as_posix() for p in base.rglob("*") if p.is_file() and re.fullmatch(PICTURE, p.suffix, re.I)) if base.is_dir() else []


def pictures_said(text):
    """[path]: the picture files a text names, each as it is written there (of a name with a space in it, its last word)."""
    return list(dict.fromkeys(m.lstrip("(") for m in re.findall(rf"[\w./%~()-]+{PICTURE}\b", unquote(text), re.I)))


def drawings_given(brand, root=P.ROOT):
    """[path]: the drawings of the main character that whoever asked for the series gave, as its character page names them: each picture in `ref/` whose name or folder
    stands there, however it is written, and what it names as `ref/…` that is no picture there (src/setupreview.py says so when there is nothing)."""
    page = P.component_path("brand", brand, root) if brand else None
    if not page or not page.is_file():
        return []
    text, there = unquote(page.read_text(encoding="utf-8")), pictures_given(root)
    said = {w.strip().rstrip("/") for w in re.findall(r"`(ref/[^`<>{}…\n]+)`", text)}

    def named(path):
        parts = path.split("/")
        return re.search(rf"(?<![\w-]){re.escape(parts[-1])}(?![\w-])", text, re.I) or any(
            re.search(rf"(?<![\w-]){re.escape('/'.join(parts[:k]))}/?(?![\w/-])", text, re.I) for k in range(2, len(parts)))        # … or a folder of `ref/` it lies in
    return sorted({p for p in there if named(p)} | {w for w in said if not any(p == w or p.startswith(w + "/") for p in there)})


def files(h, part, root=P.ROOT):
    """[(input, file, what to read there)]: the files one module reads, from its inputs. Nothing else of the project is
    this module's to read (besides its own rule pages)."""
    out, root = [], Path(root)
    where = {"theme": "theme", "brand": "brand", "setting": "setting", "look": "look", "rules": "rules", "style": "style", "kit": "kit",
             "engine": "engine", "format": "format"}
    story = part == "story"

    def add(key, kind, ref, note=""):
        cid = id_of(ref)
        if cid:
            out.append((key, P.rel(P.component_path(kind, cid, root), root), note))
    for block, key, _, _, _, what in wanted(h.get("for"), part):
        v = value(h, block, key)
        if what == "episodes":
            add(key, "format", (v or {}).get("format"), 'the part "For both modules" only' if story else "")
        elif what == "platforms":
            for one in v if isinstance(v, list) else []:
                add(key, "platform", one, 'the "story" block only' if story else "")
        elif what == "language":
            add(key, "theme", (v or {}).get("theme"))
            cid = id_of((v or {}).get("theme"))
            theme = P.component_path("theme", cid, root) if cid else None
            words = ((P.read_header(theme)[0] or {}) if theme else {}).get("word_list")
            if words:
                out.append((key, words, "the words a text may use"))
        elif what == "rules" and story:
            add(key, "rules", v, "§1 only")
        elif what in where:
            add(key, where[what], v)
            if what == "brand" and not story:
                out += [(key, one, "a drawing of him that was given; what in it counts stands beside his looks") for one in drawings_given(id_of(v), root)]
        elif what in ("file", "files", "script"):
            out += [(key, str(one), "") for one in (v if isinstance(v, list) else [v])]
    merged = {}
    for key, path, note in out:                        # one line per file, with every input it holds
        got = merged.setdefault(path, [[], note])
        if key not in got[0]:
            got[0].append(key)
    return [(", ".join(keys), path, note) for path, (keys, note) in merged.items()]


def said(diffs):
    return "; ".join(f"{k}: the script {json.dumps(a, ensure_ascii=False)}, the order {json.dumps(b, ensure_ascii=False)}" for k, a, b in diffs)
