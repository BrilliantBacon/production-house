#!/usr/bin/env python3
"""sbcheck.py: check ONE storyboard file against the components it uses (function VP11 check_storyboard).

usage: python3 src/prod/sbcheck.py <storyboard_id | storyboard.md>

Who runs it: the director (before it reports back) and src/prod/accept.py (before a storyboard is approved).
It only reads files. Every rule value comes from the component headers that the storyboard's `uses` names:
the brand (+ capabilities.md), the theme (+ its word list), the series (+ its word list and tags), the
format, and the platform fit files. A claim's part and a call of the kit are held to the kit itself: its drawing code
and what its builds proved (assets.py, Names and proved), and each call is run there without a picture (drycall.py).
A thing the season has ordered and not got yet (a framing, a call or a word of one, a thing or a part in a claim) is waited for:
no error while the storyboard is written, one INFO line that names the lot. Which names an order gives: ordered.py. What the page
needs and nobody has ordered yet it asks for in its own table "Asked of the scene kit". accept.py approves the storyboard when
nothing is waited for.

Output: one line per finding,
    ERROR|WARN <check> <row id or -> <message>
(INFO lines only tell: a photo's crop range). <check> is the review-checklist item (H1, B2, C3, ...).
The last line is JSON: {"errors": n, "warnings": n, "text_words": n, "shots": n}
(with "waits": n when the page waits for a lot, "drawn": k when k of these are things of a claim that the kit draws
already, whose lot has not passed yet, and "looks": l when l of them are stills that wait only for the director's look, which
is given in the film itself: VP8 and VP16 in one call; a photo storyboard adds "crop_y": {"P1": [[0, 258]], ...}).
Exit code: 1 if there is any ERROR, else 0.
"""
import sys

sys.dont_write_bytecode = True          # read-only: no __pycache__ (the writer and reviewer only read)

import argparse                          # noqa: E402
import difflib                           # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import unicodedata                       # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import ordered as OD                     # noqa: E402
import orderlib as O                     # noqa: E402
import prodlib as P                      # noqa: E402
import sb2ass as SA                      # noqa: E402

# The header fields of plan/production/storyboard-template.md §2 (a test of the core keeps them equal).
REQUIRED = ["type", "id", "episode", "format", "aspect", "version", "for_platforms", "uses", "derived_from",
            "derived_as", "change_note", "voice_mode", "tags", "new_assets", "written_by", "written_at"]
VIDEO_ONLY, PHOTO_ONLY = ["duration_s"], ["panels"]
USES_KEYS = ["brand", "theme", "series", "format", "platforms"]
DERIVED_AS = ["revision", "platform", "length", "text", "remake"]
VOICE_MODES = P.VOICES                      # used only if the brand header has no voice.modes
VIDEO_COLS = ["id", "start", "end", "track", "what"]
PHOTO_COLS = ["id", "source", "framing", "pose and acting", "style", "text", "zone"]
TRACKS = {"shot", "read", "transition", "camera", "sfx", "voice", "music"}
TEXT_TRACK_RE = re.compile(r"^text:(?P<style>[^@\s]+)@(?P<zone>\S+)$")
THIRDS = "|".join((*P.FACE_THIRDS, P.NO_FACE))
SHOT_RE = re.compile(rf"^(?P<framing>[a-z][a-z0-9_-]*) \(face (?P<third>{THIRDS})\):")
PANEL_FRAMING_RE = re.compile(rf"^(?P<framing>[a-z][a-z0-9_-]*) \(face (?P<third>{THIRDS})\)$")
ROW_ID_RE = re.compile(r"^([A-Za-z]+)[0-9]+$")           # R12, S3, X0, P7 (a shot's ID is letters: A, B … AA)
GRAB_RE = re.compile(r"^grab:(?P<sb>[^@\s]+)@(?P<t>[0-9]+(?:\.[0-9]+)?)$")
PANEL_ID_RE = re.compile(r"^P([0-9]+)$")
RADIUS_RE = re.compile(r"radius\s*(?:of\s*|:\s*)?(≥|>=|>|=|≤|<=|<)?\s*([0-9]+(?:\.[0-9]+)?)", re.I)
QUOTED_RE = re.compile(r'["“]([^"”]*[^\W_][^"”]*)["”]')
# L1 / L2 (whole words, any case; a word also counts in its base forms: links, buying, shopping ...)
AD_WORDS = ["link", "bio", "shop", "store", "price", "sale", "discount", "coupon", "promo", "buy", "cart",
            "basket", "order", "qr"]
# In picture descriptions (shot, read, sfx, camera, transition rows; a photo's pose; the Script) ordinary words like
# "a basket of turnips" or "in order" are fine: only these count there. On-screen text and spoken
# words keep the full list.
AD_WORDS_PICTURE = ["link", "price", "discount", "coupon", "promo", "buy", "qr"]
# (A storyboard's segment lines in the Shots section are read by prodlib.segments_of.)
# (A price also shows by its sign: every sign of money, whatever the country, and the percent sign of a sale: see ad_check.)
# The platforms and the big shops of the world, in the order of the letters. (A name that is a plain word or a place too is left out: a leg can twitch,
# birds twitter, and there is a river with the name of a shop.)
PLATFORM_NAMES = ["aliexpress", "ebay", "etsy", "facebook", "flipkart", "instagram", "jumia", "lazada", "mercadolibre", "pinterest", "rakuten",
                  "reddit", "shein", "shopee", "shopify", "snapchat", "temu", "tiktok", "walmart", "whatsapp", "youtube", "zalando"]
SECOND = "second"            # the text style of a film's second language (sb2ass.py): the word lists are not its words
# The frame-0 rule's iris radius: the format header's first_frame.min_iris_radius_px; if a format has no such
# value, the rule text of the format file ("an iris that starts at radius ≥ 600 px", format §6); else a value of its own.
IRIS_RULE_RE = re.compile(r"iris that starts at radius\s*(?:≥|>=)\s*([0-9]+)")
SPEC_IRIS_RADIUS = 600
# A call of the kit, written in backticks: `aCam('near', { at: <his way along the pier> })`. Its angle brackets are not the
# draft's places (S7), and its numbers are not positions (S6).
CALL_RE = re.compile(r"`[^`\n]*\w\([^`\n]*`")
# What a call is made of: a function (".front(" is a thing's own, not the kit's), the brackets, a word in quotes. A label
# that the caller makes up (a key for the line's wobble, a name for the probe) is not one of the kit's words.
CALL_PART_RE = re.compile(r"(?P<dots>\.*)(?<![\w$\\])(?P<name>[A-Za-z_$][\w$]*)\(|(?P<bracket>[()])"
                          r"|(?P<label>\b(?:key|tag|name|[a-z]+Name): *)?(?:'(?P<one>[^'\n]*)'|\"(?P<two>[^\"\n]*)\")")
LABELLED = ("actor", "actorBegin", "boilSeed")         # the engine's calls that only take a label
MOMENT_RE = re.compile(r"\bMOMENTS((?:\.[A-Za-z_]\w*|\[[0-9]+\])+)")        # MOMENTS.kettle[0], MOMENTS.door.shut
LATE_CHECKS = "2026-12-22"          # a page approved until this day is only warned by H2 (a shot's letter), S5 (a part of the kit) and S9: Lint.late
LATER_CHECKS = "2026-12-24"         # the same for the contacts of a sound row (S7) and the calls that are run (S9)
STAGING_APPROVE, REGISTER = "VP3 approve_staging", "VP9 register_assets"        # the records a lot is ordered and in by
ROW_RE = re.compile(r"^(?:\| *([A-Za-z]{1,2}[0-9]*) *\||- ([A-Z]{1,2}) [0-9])")      # a row of a table, or a shot's line: its ID
# A position in pixels: "x 640", "at 640 px", "80 px to the right". A size is none ("about 140 px", "to 20 px wide").
POSITION_RE = re.compile(
    r"\b[xy]\s?[=≈]?\s?[0-9]{3,4}\b"
    r"|(?i:(?<!px )\b(?:at|to|from|by|[xy])\s+(?:about\s+)?[0-9]{2,4}\s?px\b(?!\s+(?:wide|tall|high|long|across|thick|deep)\b)"
    r"|\b[0-9]{2,4}\s?px\s+(?:to the|in from|from|left|right|up|down|above|below|over|under|off|higher|lower)\b)")
# A line may name a thing to deny it ("no fade, no iris from black"). A denial holds to the end of its phrase; a comma
# ends the phrase, but not inside a bare list ("no fade, iris or black": items of one or two words, then "or").
DENIAL_RE = re.compile(r"\b(?:no|not(?! only| just)|nor|never|without|nothing|instead of|rather than)\b|n['’]t\b", re.I)
LIST_ITEM = r"(?!(?:an?|the|no|not|it|he)\b)[\w-]+(?: [\w-]+)?"
PHRASE_END_RE = re.compile(rf"\.(?![0-9])|[;:()—]| [-–] |\b(?:but|then)\b|\band(?= (?:an?|the)\b)"
                           rf"|,(?! *(?:{LIST_ITEM}, *)*(?:{LIST_ITEM} )?n?or\b)", re.I)


class Stop(Exception):
    """The file can't be checked further (no header, a component missing)."""


def quoted(cell):
    """The text of a cell that is ONE string in double quotes, else None."""
    if len(cell) >= 2 and cell[0] == '"' and cell[-1] == '"' and '"' not in cell[1:-1]:
        return cell[1:-1]
    return None


def says(line, words):
    """True when a line says one of the words (a pattern) and does not deny it: "a fade, not a cut" says a fade,
    "no fade, no iris from black" says none of them."""
    said = (DENIAL_RE.split(phrase, maxsplit=1)[0] for phrase in PHRASE_END_RE.split(line))
    return any(re.search(words, part, re.I) for part in said)


def calls(span):
    """[(function, [the words in quotes that are given to it])] of a piece of code in backticks: each word belongs to the
    innermost call it stands in."""
    out, open_ = [], []
    for m in CALL_PART_RE.finditer(span):
        if m.group("name"):
            words = []
            if m.group("dots") != ".":
                out.append((m.group("name"), [] if m.group("name") in LABELLED else words))
            open_.append(words)
        elif m.group("bracket") == "(":
            open_.append(open_[-1] if open_ else [])
        elif m.group("bracket"):
            del open_[-1:]
        elif open_ and not m.group("label"):
            open_[-1].append(m.group("one") if m.group("one") is not None else m.group("two"))
    return out


def ranges(ys):
    """[0, 1, 2, 5, 6] -> [[0, 2], [5, 6]]."""
    out = []
    for y in ys:
        if out and y == out[-1][1] + 1:
            out[-1][1] = y
        else:
            out.append([y, y])
    return out


class Build:
    """What this season has ordered for an episode and has not got yet. Its storyboards are written while its lots are built (the
    scene kit is even built from them), so a framing, a call or a thing of an open lot is no fault of the page. A lot is in when it has passed (VP8), is registered (VP9), and its order says what it said then; it keeps the
    letter of the script it was made from, so a newer letter alone takes nothing away. A lot that a newer one replaces is none of
    them any more, nor is one whose order says that other episodes wait for it ("episodes"). Nothing is waited for before the
    staging sheet is approved: only that sheet orders. Which names an order gives: ordered.py. staged: that sheet is approved, so
    what the page asks of the scene kit can be ordered; on: something of the build is still open."""

    def __init__(self, sid, root=P.ROOT, episode=None):
        import breakdown as BR
        import records as REC
        self.framings, self.staged, self.on, self.lots, self.others = [], False, False, {}, {}
        cdir = Path(root) / "content" / str(sid)
        sheet, build = cdir / "staging.md", cdir / "build"
        if not sheet.is_file() or REC.state(sheet, STAGING_APPROVE, root) != "pass":
            return
        self.staged = True
        self.framings = BR.framings_to_measure(sid, root)                       # on the sheet, and not in the kit's manual
        for f in sorted(build.glob("order-*.md")) if build.is_dir() else []:
            lot, h, rep = f.name[len("order-"):-3], P.read_header(f)[0] or {}, build / f"report-{f.name[len('order-'):]}"
            if LO.replaced(build, lot):
                continue
            if isinstance(h.get("episodes"), list) and h["episodes"] and episode is not None and episode not in h["episodes"]:
                self.others[lot] = {"framings": h.get("framings") or [], "file": f, "episodes": f"episode{'s' if len(h['episodes']) > 1 else ''} {BR.eps_text(h['episodes'])}"}
                continue
            passed = rep.is_file() and all(REC.state(rep, fn, root) == "pass" for fn in (P.BUILD_APPROVE, REGISTER))
            self.lots[lot] = {"in": passed and not P.order_changed(build, lot, root), "framings": h.get("framings") or [],
                              "file": f, "kit": OD.scene_lot(lot, f)}
        shared = OD.shared_table([v["file"] for v in (*self.lots.values(), *self.others.values())], root)
        for lot in shared:                                                                               # named for all, and not ordered yet
            if lot not in self.lots and lot not in self.others and not (build / f"order-{lot}.md").is_file():
                self.lots[lot] = {"in": False, "framings": [], "file": None, "kit": OD.scene_lot(lot)}
        self.on = (P.read_header(sheet)[0] or {}).get("kit_lot") is True and not any(v["kit"] for v in self.lots.values()) or any(not v["in"] for v in self.lots.values())
        for lot, v in (*self.lots.items(), *self.others.items()):
            if not v.get("in"):
                v["gives"] = OD.Given(v["file"], shared.get(lot) or ())

    def said(self, lot):
        return f"the lot {lot}" + ("" if self.lots[lot]["file"] else " (no order yet: VP4)")

    def framing(self, name):
        """Whom a framing that the kit has not measured waits for, in words; "" when nobody will measure it (an error)."""
        asked = [n for n, v in self.lots.items() if name in v["framings"]]
        for lot in asked:
            if not self.lots[lot]["in"]:
                return f"the lot {lot}"
        if name not in self.framings or asked or self.elsewhere(name):          # asked for, and the lot is in: it was not measured
            return ""
        return "the lot that will measure it (no build order names it yet: VP4)"

    def elsewhere(self, name):
        """Which lot measures a framing for other episodes only, in words, or ""."""
        lot = next((n for n, v in self.others.items() if name in v["framings"]), None)
        return self.for_others(lot, "measures") if lot else ""

    def for_others(self, lot, does):
        return f'the lot {lot} {does} it, for {self.others[lot]["episodes"]} only: when this page needs it, put this episode into its order ("episodes")'

    def call(self, words, beside=(), scene=False):
        """Whom something the kit does not have waits for: (who, "") or ("", what else there is to say). words: a function, or the
        word one refuses; of several, each is there and only together they are not. beside: the option the word stands under: when an
        order gives that option, only a line of the two together gives the word (the "half" of a plank is no word for his hat). scene:
        the scene kit's own function refuses it (a camera, a way): that name comes with an order of the scene kit, or it is a view
        that is ordered; a point of a place that another lot builds under the same name is no camera."""
        both = beside and any(v["gives"].rank(beside) is not None for v in (*self.lots.values(), *self.others.values()) if "gives" in v)

        def rank(v):
            if scene and not v.get("kit"):
                return 0 if set(words) <= v["gives"].views else None
            r = v["gives"].rank(words, beside)
            return None if both and r else r

        def best(lots):
            return min(((r, lot) for lot, v in lots.items() if not v.get("in") for r in [rank(v)] if r is not None), default=(None, None))[1]
        lot = best(self.lots)
        other = None if lot else best(self.others)
        return (self.said(lot), "") if lot else ("", self.for_others(other, "builds") if other else "")

    def actor(self, name, built):
        """The same for a thing or a part that a claim names: ("the lot <lot>", "" or what to look at now), ("", what is wrong with
        the name). built: the thing is in the kit already, so an order that names some of its parts brings those only, unless it
        draws the whole thing again."""
        thing, asked = name.split(".")[0], [(lot, v, v["gives"]) for lot, v in (*self.lots.items(), *self.others.items()) if not v.get("in")]
        for exact in (True, False):
            for lot, v, g in asked:
                mine = [p for p in g.parts if p.startswith(thing + ".")]
                if not (name in g.ids or name in g.parts if exact else thing in g.ids or thing in g.parts or mine and not built):
                    continue
                if lot in self.others:
                    return "", self.for_others(lot, "builds")
                return self.said(lot), "" if exact or not g.parts else (
                    f"the order of the lot {lot} names no part {name}" + (f" (of {thing}: {', '.join(mine)})" if mine else "") +
                    f': claim what it names, or have the part put into the order ("{OD.PARTS}")')
        said = next(((lot, g.calls[name]) for lot, v, g in asked if g.calls.get(name)), None)
        return "", f"the lot {said[0]} builds it, and a claim calls it {said[1][0]}" if said else ""

    def given(self, *kinds):
        """What the open lots of this episode name ("ids", "parts", or "lines": all): what a slip may have meant."""
        out = set()
        for g in (v["gives"] for v in self.lots.values() if not v["in"]):
            for kind in kinds:
                out |= set().union(*(names for _, names in g.lines)) if kind == "lines" else set(getattr(g, kind))
        return out


class Lint:
    def __init__(self, path, rep):
        self.path = Path(path)
        self.rep = rep
        self.text_words = 0
        self.shots = 0
        self.extra = {}
        self.new_words = {}          # word -> [row ids]
        self.used_framings = []      # framings named by shots / panels, in order
        self.no_framing = []         # shots / panels whose framing is not one of the kit's …
        self.not_checked = []        # … and what could not be checked because of it (said by finish)
        self.kit_names = None
        self.waits = 0               # things this page waits for: an ordered lot will bring them (Build) …
        self.drawn = 0               # … of these, the things of its claims that the kit draws already (their lot has not passed yet)
        self.looks = 0               # … and the lots whose stills of this page wait for the director's look alone
        self.waiting = []            # … and the shots whose framing is one of them
        self.build_ = None
        self.lacking = False         # a call of the page is one the kit does not take …
        self.unasked = False         # … and nobody has ordered it, while the season is still built
        self.asked_ = None           # what the page itself asks of the scene kit (its table)
        self.scene_ = None           # which functions of the kit are the scene kits' own (OD.of_scene_kits)

    # ---------- helpers ----------
    def E(self, check, rid, msg):
        self.rep.error(check, rid, msg)

    def W(self, check, rid, msg):
        self.rep.warn(check, rid, msg)

    def late(self, check, rid, msg, came=LATE_CHECKS):
        """An error; on a storyboard first approved before the check was there (came: its day), a warning: a piece is made
        from that page. A page that was drafted again after a revision of the script is a new page: it counts from there."""
        import records as REC
        mine = [r for r in REC.load(self.path) if r.get("output") == P.rel(self.path) and r.get("verdict") == "pass"]
        again = max((i for i, r in enumerate(mine) if r.get("function") == P.SB_REDRAFT), default=-1)
        first = next((r.get("date") for r in mine[again + 1:] if r.get("function") == P.SB_APPROVE), None)
        (self.W if first and first <= came else self.E)(check, rid, msg)

    def build(self):
        """What the season has ordered for this episode and not got yet (Build); read once, and only when the kit lacks something."""
        if self.build_ is None:
            p = H.parse_id(self.h.get("id")) if isinstance(self.h.get("id"), str) else None
            self.build_ = Build(self.series_id if self.process == 3 else None, P.ROOT, int(p["ep"]) if p else None)
        return self.build_

    def wait(self, check, rid, msg):
        """A thing that is ordered and not there yet: said, counted, and no error. The approval wants it there (accept.py)."""
        self.waits += 1
        self.rep.info(check, rid, msg)

    def names(self):
        """What the kit's code knows by name (assets.Names); read once, and only when a claim or a call needs it."""
        if self.kit_names is None:
            import assets as AS
            self.kit_names = AS.Names(self.kit, P.ROOT)
        return self.kit_names

    def use_framing(self, name):
        if name not in self.used_framings:
            self.used_framings.append(name)

    # ---------- H1: the header, and the components it names ----------
    def header_checks(self):
        h, problem = P.read_header(self.path)
        if problem:
            self.E("H1", "-", problem)
            raise Stop
        self.h = h
        fmt_name = h.get("format")
        self.photo = fmt_name == "photo"
        need = REQUIRED + (PHOTO_ONLY if self.photo else VIDEO_ONLY)
        for k in need:
            if k not in h:
                self.E("H1", "-", f'missing header field "{k}" (storyboard-template.md §2)')
        if "type" in h and h["type"] != "storyboard":
            self.E("H1", "-", f'"type" is {json.dumps(h["type"])}; a storyboard has "type": "storyboard"')
        sid = h.get("id")
        fname = self.path.name[:-3] if self.path.name.endswith(".md") else self.path.name
        p = H.parse_id(sid) if isinstance(sid, str) else None
        if not p or not p["sb"]:
            self.E("H1", "-", f'id {json.dumps(sid)} is not a storyboard ID ({{episode}}-{{format}}-sb{{n}}, '
                              f'e.g. ab-s01e001-short-sb1)')
        else:
            if sid != fname:
                self.E("H1", "-", f'id "{sid}" is not the file name "{self.path.name}"')
            ep = f"{p['series']}e{p['ep']}"
            if h.get("episode") != ep:
                self.E("H1", "-", f'"episode" is {json.dumps(h.get("episode"))}, but the id says "{ep}"')
            if fmt_name != p["format"]:
                self.E("H1", "-", f'"format" is {json.dumps(fmt_name)}, but the id says "{p["format"]}"')
            v = h.get("version")
            if not isinstance(v, int) or isinstance(v, bool) or v != int(p["sb"]):
                self.E("H1", "-", f'"version" is {json.dumps(v)}, but the id says {int(p["sb"])}')
        self.series_id = p["series"] if p else None
        # the process is the season's (its production file, made by a program), never the storyboard's own word:
        # a storyboard cannot switch off its checks against the script by changing its header
        season_process = P.season_process(self.series_id) if self.series_id else None
        self.process = 3 if season_process == 3 else self.h.get("process")
        if season_process == 3:
            if self.h.get("process") != 3:
                self.E("H1", "-", f'"process" is {json.dumps(self.h.get("process"))}: season {self.series_id} is made from a movie '
                                  f'script, so its storyboards have "process": 3')
            if not self.h.get("script_revision"):
                self.E("H1", "-", '"script_revision" is missing: a storyboard names the revision of the script it was made from')
        v = h.get("version")
        if isinstance(v, int) and not isinstance(v, bool) and v > 1 and not (h.get("derived_from") and h.get("derived_as")):
            self.E("H1", "-", f"version {v} needs derived_from (the version it comes from) and derived_as (why)")
        da = h.get("derived_as")
        if da is not None and da not in DERIVED_AS:
            self.E("H1", "-", f'derived_as {json.dumps(da)}: use null or one of {", ".join(DERIVED_AS)}')
        if fmt_name not in P.FORMATS:
            self.E("H1", "-", f'"format" {json.dumps(fmt_name)}: use short, long or photo')
            raise Stop
        self.load_components()
        self.check_fits_and_tags()

    def load_components(self):
        h = self.h
        uses = h.get("uses")
        if not isinstance(uses, dict):
            self.E("H1", "-", '"uses" must be {"brand": "<id>@<version>", "theme": …, "series": …, "format": …, '
                              '"platforms": […]}')
            raise Stop
        for k in USES_KEYS:
            if k not in uses:
                self.E("H1", "-", f'"uses" has no "{k}"')
        if any(k not in uses for k in USES_KEYS):
            raise Stop
        self.comp, self.comp_path = {}, {}
        fatal = False
        for kind in ["brand", "theme", "series", "format"]:
            try:
                cid, ver = P.parse_ref(uses[kind])
                ch, cpath = P.load_component(kind, cid)
            except P.ComponentError as e:
                self.E("H1", "-", f"uses.{kind}: {e}")
                fatal = True
                continue
            self.comp[kind] = ch
            self.comp_path[kind] = cpath
            self.version_note(f"uses.{kind}", cid, ver, ch, cpath)
        if fatal:
            raise Stop
        self.brand, self.theme = self.comp["brand"], self.comp["theme"]
        self.series, self.fmt = self.comp["series"], self.comp["format"]
        # the storyboard's own ids must agree with the components it names
        if self.series_id and self.series.get("id") != self.series_id:
            self.E("H1", "-", f'uses.series is "{self.series.get("id")}", but the id says series "{self.series_id}"')
        if self.fmt.get("id") != h.get("format"):
            self.E("H1", "-", f'uses.format is "{self.fmt.get("id")}", but "format" is "{h.get("format")}"')
        for kind, key in (("brand", "brand"), ("theme", "theme")):
            if self.series.get(key) and self.comp[kind].get("id") != self.series.get(key):
                self.E("H1", "-", f'uses.{kind} is "{self.comp[kind].get("id")}", but the series bible names '
                                  f'{kind} "{self.series.get(key)}"')
        if "aspect" in h and h.get("aspect") != self.fmt.get("aspect"):
            self.E("D1", "-", f'aspect {json.dumps(h.get("aspect"))} is not the format\'s aspect "{self.fmt.get("aspect")}"')
        try:                                         # the kit: the drawing side of the brand (kitlib.py)
            self.kit = K.of_season(self.series.get("id"))
            named = K.load(uses["kit"]) if uses.get("kit") else self.kit
        except K.KitError as e:
            self.E("H1", "-", f"kit: {e}")
            raise Stop from None
        if named["id"] != self.kit["id"]:
            self.E("H1", "-", f'uses.kit is "{named["id"]}", but the season is built in the kit "{self.kit["id"]}" (its order page)')
        self.caps, problem = P.read_header(K.path(self.kit, "manual"))
        if problem:
            self.E("H1", "-", f"the kit's manual: {problem}")
            raise Stop
        # the framing table of this canvas: "framings" (9:16), or "framings_16x9" when the format's canvas is the
        # 16:9 canvas of capabilities.md (the long format)
        fc = list(self.fmt.get("canvas") or [])
        if self.caps.get("canvas_16x9") and fc == list(self.caps["canvas_16x9"]):
            self.framings, self.fr_canvas = self.caps.get("framings_16x9") or {}, fc
        else:
            self.framings, self.fr_canvas = self.caps.get("framings") or {}, list(self.caps.get("canvas") or [None, None])
        try:
            self.words = P.read_words(P.ROOT / self.theme["word_list"]) | P.read_words(P.ROOT / self.series["word_list"])
        except (KeyError, OSError) as e:
            self.E("H1", "-", f"word lists: can't read the theme's or the series' word_list ({e})")
            raise Stop
        self.base_forms = self.theme.get("base_forms") or []
        self.styles = self.kit.get("caption_styles") or {}
        self.zones = self.fmt.get("zones") or {}
        self.main = self.brand.get("main_character") or "the main character"
        iris = (self.fmt.get("first_frame") or {}).get("min_iris_radius_px")
        if iris is None:
            m = IRIS_RULE_RE.search(self.comp_path["format"].read_text(encoding="utf-8"))
            iris = int(m.group(1)) if m else SPEC_IRIS_RADIUS
            if "first_frame" in self.fmt:
                self.W("H1", "-", f'the {self.fmt.get("id")} format header has no first_frame.min_iris_radius_px: '
                                  f'the frame-0 check uses {iris} px ({"the rule text" if m else "sbcheck"}\'s number)')
        self.iris_min = int(iris)

    def version_note(self, where, cid, ver, ch, cpath):
        cur = ch.get("version")
        a, b = P.version_tuple(ver), P.version_tuple(cur)
        if a and b and a < b:
            self.W("H1", "-", f"{where} is {cid}@{ver}, but {P.rel(cpath)} is now at {cur}: "
                              f"check its changelog; the checks here use the current file")
        elif a and b and a > b:
            self.W("H1", "-", f"{where} is {cid}@{ver}, newer than {P.rel(cpath)} ({cur}): a typo?")

    def check_fits_and_tags(self):
        h = self.h
        h_fmt = h.get("format")
        self.fits = {}
        plats = self.h["uses"].get("platforms")
        if not isinstance(plats, list) or not plats:
            self.E("H1", "-", 'uses.platforms must be a list of fit files, e.g. ["tt@0.1"]')
            raise Stop
        for ref in plats:
            try:
                code, ver = P.parse_ref(ref)
                fh, fpath = P.load_component("platform", code)
            except P.ComponentError as e:
                self.E("H1", "-", f"uses.platforms: {e}")
                continue
            self.version_note("uses.platforms", code, ver, fh, fpath)
            if not isinstance(fh.get(h_fmt), dict) or not isinstance(fh[h_fmt].get("story"), dict):
                self.E("H1", "-", f'{P.rel(fpath)} has no "{h_fmt}" block: {code} gets no {h_fmt} pieces')
                continue
            self.fits[code] = fh[h_fmt]["story"]
            self.finishes = {**getattr(self, "finishes", {}), code: fh[h_fmt].get("finish")}
            if fh[h_fmt]["story"].get("safe"):
                self.W("D5", "-", f"{code}'s fit changes the safe zone (safe: {json.dumps(fh[h_fmt]['story']['safe'])}); "
                                  f"sbcheck checks the format's zones only")
        codes = [P.parse_ref(r)[0] for r in plats if isinstance(r, str) and P.REF_RE.match(r)]
        fp = h.get("for_platforms")
        if not isinstance(fp, list) or sorted(fp) != sorted(codes):
            self.E("H1", "-", f"for_platforms {json.dumps(fp)} doesn't match the codes of uses.platforms {json.dumps(codes)}")
        if not self.fits:
            raise Stop
        vocab = self.series.get("tags") or {}
        tags = h.get("tags")
        if tags is not None and not isinstance(tags, dict):
            self.E("H1", "-", '"tags" must be an object, e.g. {"hook_type": "statement", …}')
        for k, v in (tags.items() if isinstance(tags, dict) else []):
            if k not in vocab:
                self.E("H1", "-", f'tag "{k}" is not in the series vocabulary (series.md: {", ".join(vocab)})')
                continue
            for x in (v if isinstance(v, list) else [v]):
                if x not in vocab[k]:
                    self.E("H1", "-", f'tag {k} {json.dumps(x)} is not in the series vocabulary: use one of '
                                      f'{", ".join(vocab[k])}')
        modes = (self.brand.get("voice") or {}).get("modes") or VOICE_MODES
        if "voice_mode" in h and not P.voice_in(h["voice_mode"], modes):
            self.E("H1", "-", f'voice_mode {json.dumps(h["voice_mode"])}: use one of {", ".join(modes)}')

    # ---------- shared text rules (C1, C2, H2, D2) ----------
    def text_rules(self, rid, style, zone, cell, second=False):
        """The rules every text (row or panel) shares. Returns (text, words) or (None, [])."""
        if style not in self.styles:
            self.E("H2", rid, f'text style "{style}" is not in the kit\'s caption_styles ({", ".join(self.styles)})')
        elif second:                                                # the letters of its font, as sb2ass.py will read them
            try:
                SA.letters_of(self.kit)
            except ValueError as e:
                self.E("H2", rid, str(e))
        if zone not in self.zones:
            self.E("D2", rid, f'zone "{zone}" is not in the format\'s zones ({", ".join(self.zones)})')
        text = quoted(cell)
        if text is None:
            self.E("H2", rid, 'the text must be ONE string in double quotes, e.g. "Not now."')
            return None, []
        if not text.strip():
            self.E("H2", rid, "the text is empty")
            return None, []
        bad = [c for c in "{}\\|" if c in text]
        if bad:
            self.E("H2", rid, f"the text has a character captions can't take: {' '.join(bad)}")
        lines = text.split(" / ")
        if len(lines) > self.fmt["max_lines"]:
            self.E("C2", rid, f"{len(lines)} lines, more than format.max_lines {self.fmt['max_lines']}")
        for line in lines:
            if len(line) > self.fmt["max_chars_line"]:
                self.E("C2", rid, f'line "{line}" has {len(line)} characters, more than format.max_chars_line '
                                  f'{self.fmt["max_chars_line"]}')
        if second:                     # a second language: its words are on no list of ours: not counted
            return text, []
        words = P.tokens(text)
        if len(words) > self.theme["max_words"]:
            self.E("C2", rid, f"{len(words)} words, more than theme.max_words {self.theme['max_words']}")
        for w in words:
            if not P.is_listed(w, self.words, self.base_forms):
                self.new_words.setdefault(w, []).append(rid)
        self.text_words += len(words)
        return text, words

    def ad_check(self, rid, text, words=AD_WORDS):
        """L1 / L2: no links, shops, prices, 'buy', no platform or shop names. words: AD_WORDS for on-screen text and
        spoken words, AD_WORDS_PICTURE for picture descriptions."""
        hits = []
        hits += [("L1", s) for s in dict.fromkeys(text) if s == "%" or unicodedata.category(s) == "Sc"]        # Sc: a sign of money
        if re.search(r"#ad(?![a-z0-9])", text, re.I):
            hits.append(("L1", "#ad"))
        for tok in P.tokens(text):
            for t in [tok] + (tok.split("-") if "-" in tok else []):
                forms = {t} | P.base_candidates(t, self.base_forms)
                hits += [("L1", w) for w in words if w in forms]
                hits += [("L2", w) for w in PLATFORM_NAMES if w in forms]
        seen = set()
        for check, w in hits:
            if (check, w) in seen:
                continue
            seen.add((check, w))
            if check == "L1":
                self.E("L1", rid, f'"{w}": no links, shops, prices, ads or "buy" in a film (components/rules.md, F1)')
            else:
                self.E("L2", rid, f'"{w}": no platform or shop names in a piece')

    def script_ads(self):
        text = self.path.read_text(encoding="utf-8")
        s = P.section(text, "Script")
        if s is None:
            self.W("L1", "Script", "no Script section: L1 is not checked there")
        else:
            self.ad_check("Script", s, AD_WORDS_PICTURE)

    # ---------- video ----------
    def own_length(self):
        """[shortest, longest] of the film when its season is ordered outside the usual lengths, with the reason on the order; an end screen comes on top."""
        order = O.read(self.series_id)[0] if self.process == 3 and self.series_id else None
        own, end = O.own_length(order) if order else None, P.end_screen_of(self.fits)
        return [own[0], own[1] + end[0]] if own and end else own

    def video_checks(self):
        h, fmt = self.h, self.fmt
        D = None
        if not P.is_number(h.get("duration_s")) or h["duration_s"] <= 0:
            if "duration_s" in h:
                self.E("H1", "-", f"duration_s {json.dumps(h.get('duration_s'))} must be a number of seconds, e.g. 13.2")
        else:
            D = P.hs(h["duration_s"])
            own = self.own_length()
            lo, hi = own or fmt["length_s"]
            if not (P.hs(lo) <= D <= P.hs(hi)):
                whose = "the length its order asks for," if own else "the format's length_s"
                self.E("D1", "-", f"duration_s {P.secs(D)} is outside {whose} {lo}-{hi}")
            for code, st in [] if own else self.fits.items():
                ts = st.get("target_s")
                if ts and not (P.hs(ts[0]) <= D <= P.hs(ts[1])):
                    self.E("D5", "-", f"duration_s {P.secs(D)} is outside the target_s {ts[0]}-{ts[1]} of {code}")
        self.script_ads()
        try:
            rows = H.table(self.path, "Timing sheet", strict=True)
        except ValueError as e:
            self.E("H2", "-", f'the "Timing sheet" table is missing or doesn\'t parse: {str(e).split(": ", 1)[-1]}')
            return
        if rows and list(rows[0].keys()) != VIDEO_COLS:
            self.E("H2", "-", f"the Timing sheet columns must be: {' | '.join(VIDEO_COLS)}")
            return
        R = []
        seen = set()
        for r in rows:
            rid = r["id"]
            if not rid:
                self.E("H2", "-", f"a row has no id: {' | '.join(r.values())}")
                continue
            if rid in seen:
                self.E("H2", rid, "the id is used twice")
            seen.add(rid)
            try:
                a, b = P.hs(r["start"]), P.hs(r["end"])
            except ValueError:
                bad = [k for k in ("start", "end") if not P.NUM_RE.match(r[k].strip())]
                self.E("H2", rid, f"{' and '.join(bad)} is not a number of seconds (e.g. 4.90)")
                continue
            if a >= b:
                self.E("H2", rid, f"start {P.secs(a)} is not before end {P.secs(b)}")
            if a < 0 or (D is not None and b > D):
                self.E("H2", rid, f"{P.secs(a)}-{P.secs(b)} is outside [0, duration_s"
                                  f"{' ' + P.secs(D) if D is not None else ''}]")
            tr = r["track"]
            m = TEXT_TRACK_RE.match(tr)
            if tr not in TRACKS and not m:
                self.E("H2", rid, f'unknown track "{tr}": use shot, read, transition, camera, sfx, voice, music '
                                  f'or text:<style>@<zone>')
                continue
            self.ad_check(rid, r["what"], AD_WORDS if (m or tr == "voice") else AD_WORDS_PICTURE)
            R.append({"id": rid, "a": a, "b": b, "track": tr, "what": r["what"], "m": m})
        self.R = R
        if D is None:
            return
        self.D = D
        shots = sorted([x for x in R if x["track"] == "shot"], key=lambda x: (x["a"], x["b"]))
        self.shots = len(shots)
        self.check_shots(shots, D)
        trans = sorted([x for x in R if x["track"] == "transition"], key=lambda x: (x["a"], x["b"]))
        self.check_transitions(shots, trans, D)
        reads = sorted([x for x in R if x["track"] == "read"], key=lambda x: (x["a"], x["b"]))
        if self.process in (2, 3):
            self.check_outline(reads, D)                # the reads are the beats of the story (script or outline)
        else:
            self.check_reads(reads, trans, D)
        texts = sorted([x for x in R if x["m"]], key=lambda x: (x["a"], x["b"]))
        self.check_texts(texts, reads, shots)
        self.check_end_screen(reads, texts, D)
        self.check_segments(D)
        self.check_voice([x for x in R if x["track"] == "voice"], texts)
        if self.process in (2, 3):
            self.check_claims(reads, D)
            self.check_joins(reads, D)
            self.check_loudest({x["id"] for x in R if x["track"] == "sfx"})
            self.check_moments(D)
            self.check_contacts()
            self.check_pixels()
        if self.process == 3:
            self.check_filled()
            self.check_shot_ids(shots)
            self.check_calls()
            self.check_looks(shots, D)

    # ---------- a storyboard made from a story (plan/production/storyboard-short.md) ----------
    def check_outline(self, reads, D):
        """S4: the storyboard's read rows are the story's beats, second for second (R1 … Rn), so the pace the Story
        writer approved cannot drift. The story is the season's movie script; a process-2 season without a script
        gives its outlines (src/common/scriptlib.py reads either)."""
        import scriptlib as SL
        ep = int(H.parse_id(self.h["id"])["ep"])
        o = SL.episode_of(self.series_id, ep, P.ROOT)
        if o is None or not o["beats"]:
            self.E("S4", "-", f"no episode {ep} in the movie script of {self.series_id} (or, for a process-2 season, in "
                              f"content/{self.series_id}/outlines.md): a storyboard is made from the script")
            return
        page = "movie script" if o["source"] == "script" else "outlines"
        if o.get("lock") == "changed":
            self.E("S4", "-", SL.CHANGED)
        elif not o["ready"]:
            need = "locked" if o["source"] == "script" else "approved"
            self.E("S4", "-", f"the {page} of {self.series_id} is not {need} (status \"{o['status']}\")")
        want = self.h.get("script_revision")
        if o["source"] == "script" and want and want != o["revision"]:
            changed = o["changed_since"](want)          # the script's own revision notes say which episodes changed
            if changed:
                self.E("S4", "-", f"the storyboard was made from revision {want} of the script; the script is now revision "
                                  f"{o['revision']}, and episode {ep} changed in revision {', '.join(changed)} (the script's "
                                  f"revision notes). `python3 src/prod/sbdraft.py {self.series_id} --episodes {ep} --revision` drafts it again: what "
                                  "the script did not change keeps its words, and what changed is marked for the director")
            else:
                self.rep.info("S4", "-", f"made from revision {want}; the script is now revision {o['revision']}, and episode "
                                         f"{ep} is unchanged since: the storyboard holds")
        if self.process == 3 and o["source"] == "script":
            mine = " ".join((P.section(self.path.read_text(encoding="utf-8"), "Script") or "").split())
            if mine != " ".join(o["fields"].get("The story", "").split()):
                self.E("S4", "-", "section 1, Script, is not the script's \"The story\" word for word: the story in "
                                  "plain words is the Story writer's (a change is a script revision request)")
        beats = o["beats"]
        self.story_beats = beats if o["source"] == "script" else []
        try:
            end = P.hs(beats[-1]["end"])
        except ValueError:
            self.E("S4", "-", f"the last beat of the {page} has no end time")
            return
        # a season made from a movie script: when a target platform closes on an end screen, the video is the
        # story's length plus that end screen (production's calm closing shot; B5 keeps it free of reads and texts)
        tail = P.end_screen_of(self.fits) if self.process == 3 and o["source"] == "script" else None
        if end + (P.hs(tail[0]) if tail else 0) != D:
            self.E("S4", "-", f"duration_s {P.secs(D)} is not the length in the {page}, {P.secs(end)}"
                              + (f", plus the end screen of {tail[1]}, {P.num_text(tail[0])} s: "
                                 f"{P.secs(end + P.hs(tail[0]))}" if tail else ""))
        by_id = {r["id"]: r for r in reads}
        for b in beats:
            rid = f"R{b['n']}"
            r = by_id.pop(rid, None)
            if r is None:
                self.E("S4", rid, f"beat {b['n']} of the {page} ({b['start']}-{b['end']}) has no read row \"{rid}\"")
            elif (r["a"], r["b"]) != (P.hs(b["start"]), P.hs(b["end"])):
                self.E("S4", rid, f"the read is {P.secs(r['a'])}-{P.secs(r['b'])}, but beat {b['n']} of the {page} is "
                                  f"{b['start']}-{b['end']}: a storyboard keeps the story's seconds")
        for rid in by_id:
            self.E("S4", rid, f"a read row that is not a beat of the {page} (the reads are R1 … R{len(beats)}): a beat "
                              f"is the Story writer's to add or change (a script revision request)")

    def check_loudest(self, sfx_ids):
        """S7: the sound plan names its loudest moment by a sound row, or says "none" (prodlib.loudest_moment).
        vcheck.py holds the finished file to that row, so a storyboard cannot leave the line out."""
        if self.process != 3 or not sfx_ids:
            return
        row, problem = P.loudest_moment(self.path)
        if problem:
            self.E("S7", "-", problem)
        elif row != "none" and row not in sfx_ids:
            self.E("S7", row, 'the sound plan\'s loudest moment is not a sound row (track "sfx") of the timing sheet')

    def check_moments(self, D):
        """S7: the table of moments reads (optional; storyboard-long.md §7a): the picture and the sound take their seconds
        from it, so a row that does not read would reach nobody. And a call of the page that takes a moment names one that is there."""
        table, bad = P.moments_of(self.path, D / 100)
        for msg in bad:
            self.E("S7", "-", f"The moments: {msg}")
        lost = {}
        for n, line in enumerate(self.path.read_text(encoding="utf-8").split("\n") if not bad else [], 1):
            row = ROW_RE.match(line)
            for m in (m for span in CALL_RE.findall(line) for m in MOMENT_RE.finditer(span)):
                v = table
                for word in re.findall(r"\w+", m.group(1)):
                    v = v.get(word) if isinstance(v, dict) else v[int(word)] if isinstance(v, list) and word.isdigit() and int(word) < len(v) else None
                if v is None:
                    lost.setdefault(m.group(0), []).append((row.group(1) or row.group(2)) if row else f"line {n}")
        for name, at in lost.items():
            rid, where = self.places_of(at)
            self.late("S7", rid, f'{name}{where} is not in the table "The moments": the call gets no second', LATER_CHECKS)

    def check_contacts(self):
        """S7: the contacts and the events a sound row names are all read, and a contact lies inside the row (cuecheck.py holds
        the sound to them once it is made: what is dropped here is a sound nobody misses there)."""
        import cuecheck as CC
        for r in self.R:
            if r["track"] != "sfx":
                continue
            for t in CC.unread_contacts(r):
                self.late("S7", r["id"], f'"{t}" stands behind the word contact and is not read: write {CC.CONTACT_FORM}', LATER_CHECKS)
            for said in CC.unread_events(r):
                self.E("S7", r["id"], f'"{said}" names no event that is read: write {CC.EVENT_FORM}')
            if CC.events_of(r) and CC.contacts_of(r):
                self.E("S7", r["id"], "names an event and a contact: the event's second is the picture's, so the contact goes")
            for t in CC.contacts_of(r):
                if not r["a"] - .1 <= P.hs(t) <= r["b"] + .1:
                    self.late("S7", r["id"], f"the contact {t:.2f} is outside its own span ({P.secs(r['a'])} to {P.secs(r['b'])})", LATER_CHECKS)

    def check_claims(self, reads, D):
        """S5: the "Must be seen" table parses (src/prod/claims.py). probe.py judges the claims on real frames."""
        import claims as C
        try:
            rows = H.table(self.path, "Must be seen", strict=True)
        except ValueError as e:
            self.E("S5", "-", f'the "Must be seen" table is missing or doesn\'t parse: {str(e).split(": ", 1)[-1]}')
            return
        if rows and list(rows[0].keys()) != C.COLS:
            self.E("S5", "-", f"the Must be seen columns must be: {' | '.join(C.COLS)}")
            return
        sa = self.h.get("scene_actors")
        if sa is not None and not (isinstance(sa, list) and all(isinstance(x, str) and re.match(r"^[a-z][a-z0-9.-]*$", x) for x in sa)):
            self.E("S5", "-", '"scene_actors" must be a list of names (lowercase letters, digits, "-"), e.g. ["windmill"]')
        cl, problems = C.parse(rows, {r["id"]: (r["a"] / 100, r["b"] / 100) for r in reads}, D / 100)
        for rid, msg in problems:
            self.E("S5", rid, msg)
        self.check_actors(C.actors(rows))
        self.claims = len(cl)
        self.claim_list = cl
        rules = (P.rules_of(self.h.get("format")).get("claims") or {}) if self.process == 3 else {}
        least = rules.get("min") if P.is_number(rules.get("min")) else 4
        if len(cl) < least:
            self.W("S5", "-", f"only {len(cl)} claims: " + (rules.get("say") or "say what a viewer must see at the hook, "
                                                           "at each turn, at the twist and at the last frame"))
        if not any(min(c["times"]) <= 0.05 and c["must"] in ("whole", "seen") for c in cl):
            self.W("S5", "-", "no claim on the first frame (at 0.00: who is whole or seen): the first frame is the hook")
        if self.process != 3:
            return
        # a season made from a movie script: these too are checks (video-production.md, VP11)
        for r in rows:
            if (r.get("must") or "").strip() == "apart":
                self.E("S5", (r.get("id") or "-").strip(), 'a gap claim carries the number the story needs ("apart 90": still out '
                                                           'of reach; "apart 8": the two only must not touch)')
        for b in getattr(self, "story_beats", []):
            if b["kind"] not in (rules.get("kinds") or []):     # the kinds of beat that must carry a claim: the format's
                continue                                        # (plan/production/storyboard-<format>.md, "claims")
            try:
                a, e = float(b["start"]), float(b["end"])
            except ValueError:
                continue
            if not any(a - 1e-6 <= t <= e + 1e-6 for c in cl for t in c["times"]):
                self.E("S5", f"R{b['n']}", f"the {b['kind']} (beat {b['n']}, {b['start']}-{b['end']}) has no claim: say what a "
                                           f"viewer must see when the story turns")
        self.check_parts(cl)

    def check_actors(self, at):
        """S5: the probe will know every actor of the claims (at: {actor: its rows}): a built thing, a part that its build proved or
        the kit's code tags, a name of the header's "scene_actors" (the maker tags that one). A thing no build has proved is left
        alone: the maker tags its parts. What an open lot's order names is waited for, like a call and a still."""
        import assets as AS
        built, own = AS.names(self.kit, P.ROOT), {str(x) for x in self.h.get("scene_actors") or []}
        known = AS.proved(self.h.get("id"), self.kit, P.ROOT) if self.process == 3 else {}      # (a check of a season made from a movie script)
        things = {part.split(".")[0] for part in known}
        for name, rows in at.items():
            thing, (rid, where) = name.split(".")[0], self.places_of(rows)
            there = thing in built or thing in own or name in own
            if there and (name == thing or name in known or name in own or self.names().has_part(name)):
                continue
            who, more = self.build().actor(name, there)
            if who:
                drawn = self.names().knows(name) or self.names().has_part(name)
                self.drawn += drawn
                self.wait("S5", rid, f"waits for {who}: {name}{where}" + (" (the kit draws it already; the lot has not passed)" if drawn else ""))
                if more:
                    self.W("S5", rid, more)
            elif there and thing not in things:
                continue
            elif there:
                near = difflib.get_close_matches(name, sorted({p for p in {*known, *self.build().given("parts")} if p.startswith(thing + ".")} | self.names().parts(thing)), 2)
                self.late("S5", rid, f'the kit names no part "{name}"{where}' + (f": {more}" if more else (f" (nearest: {', '.join(near)})" if near else "") +
                          f": python3 src/prod/assets.py parts {K.season_of(self.h.get('id'))} lists them; a part the maker tags in the "
                          f'scene stands in the header\'s "scene_actors"'))
            else:
                near = difflib.get_close_matches(name, sorted(built | own | self.build().given("ids", "parts")), 2)
                self.E("S5", rid, f'actor "{name}"{where} is not an element of the brand\'s library, a part, or one of the storyboard\'s "scene_actors"' +
                       (f": {more}" if more else f": nearest {', '.join(near)}" if near else ""))

    def check_parts(self, cl):
        """S5: the claims against what the kit's builds proved of each part (assets.proved: kitcheck.py measured it): a share that no
        panel of its model sheet ever showed is never reached, because other drawings lie over the part."""
        import assets as AS
        import claims as C
        known = AS.proved(self.h.get("id"), self.kit, P.ROOT)
        for c in cl:
            most = (known.get(c["who"][0]) or {}).get("seen")
            if c["must"] in ("seen", "whole") and P.is_number(most) and c["value"] > most + C.MARGIN:
                self.late("S5", c["id"], f"asks for {c['value']:g} of {c['who'][0]}, and its model sheet never shows more than "
                                         f"{most:.2f} of it: other drawings lie over it. Claim a part a viewer sees" +
                          (f', or a number it can reach ("seen {most - C.MARGIN:.2f}")' if most >= 3 * C.MARGIN else ""))

    def check_filled(self):
        """S7: a storyboard is finished paper: nothing of the draft's "<…>" places is left."""
        text = CALL_RE.sub("`…`", self.path.read_text(encoding="utf-8"))
        hits = [m for m in re.findall(r"<[^<>\n|]+>", text) if not m.startswith("<!--")]
        if hits:
            self.E("S7", "-", f"{len(hits)} places still hold the draft's text (\"{hits[0][:50]}\" …): fill each one")

    def check_calls(self):
        """S9: a call of the kit in backticks is one the kit takes. Its functions are in the kit's code (assets.Names), and the call
        is run there without a picture, at three seconds of its own row (drycall.py): one that stops would stop the picture, and a
        name that changes nothing about the camera is one no camera has (it may stand somewhere in the kit all the same). Where a call cannot be run (an open place decides it, no Node), the words of the code are read, as before: a
        word that is far from the function (another scene kit's framing) is then only a warning."""
        spots, places = {}, {}                       # a call -> its rows; (function, word or None) -> its rows and its calls: in the page's order
        message = False                              # inside the page's own table of what it asks of the scene kit: that is no use of a call
        for n, line in enumerate(self.path.read_text(encoding="utf-8").split("\n"), 1):
            message = line.startswith("|") and (message or all(c in H._cells(line) for c in OD.ASKED_COLS[:3]))
            if message:
                continue
            row = ROW_RE.match(line)
            for span in CALL_RE.findall(line):
                at, code = (row.group(1) or row.group(2)) if row else f"line {n}", span.strip("`")
                spots.setdefault(code, []).append(at)
                for name, words in calls(span):
                    for word in [None] + [w for w in words if re.fullmatch(r"[A-Za-z_][\w.-]*", w)]:
                        rows, codes = places.setdefault((name, word), ([], []))
                        rows.append(at)
                        codes.append(code)
        if not places:
            return None
        if not self.names().reads:
            return self.W("S9", "-", "not checked: whether the kit has the functions and the names this page calls (its drawing files are "
                                     "not JavaScript, and no other code is read here)")
        ran = self.run_calls(spots)
        for (name, word), (at, codes) in places.items():
            kit, (rid, where) = self.names(), self.places_of(at)
            if not kit.has(name):
                if word is None:
                    near = difflib.get_close_matches(name, sorted({*kit.code, *kit.sounds, *self.build().given("lines")}), 2)
                    self.lacks(rid, f'the kit has no function "{name}"{where}', f": nearest {', '.join(near)}" if near else "", [name], came=LATE_CHECKS)
            elif word is not None and name in kit.code and not kit.takes(name, word):
                if all((ran.get(c) or {}).get("state") in ("runs", "stops") for c in codes):
                    continue                         # it was run: what is wrong with it is said below, by the kit itself
                near, scene = self.nearest(name, word), self.of_scene_kit(name)
                if kit.knows(word):
                    self.lacks(rid, f'{name} does not seem to take "{word}"{where}', f": the kit has the word, but not for this function{near}", [word], scene=scene, tell=self.W)
                else:
                    self.lacks(rid, f'{name} knows no "{word}"{where}', near, [word], scene=scene, came=LATE_CHECKS)
        self.say_runs(spots, ran)
        if self.unasked:
            self.rep.info("S9", "-", f'a camera, a way or a helper that this page needs and the kit does not have goes into the page\'s table "{OD.ASKED}", under '
                                     f'"Assumptions and notes": {OD.ASKED_FORM}. Then the page waits for it, and the producer orders it')
        if self.lacking and self.process == 3:
            import shotcalls as SC                    # a lot's report says what the shots should call: a program enters it
            for lot, n in SC.open_in(self.path, self.series_id, P.ROOT):
                self.rep.info("S9", "-", f"the report of the lot {lot} has calls for the shots and does not say of which episode, or not in the form a program reads: "
                                         f"python3 src/prod/shotcalls.py {self.path.stem} {lot} --show" if not n else
                                         f"the report of the lot {lot} has {P.plural(n, 'call')} for these shots that their lines do not hold: "
                                         f"python3 src/prod/shotcalls.py {self.path.stem} {lot} enters them, and touches no other word")

    def check_looks(self, shots, D):
        """S10: he is shown only in views and looks that were drawn large and passed (stills.py): a pair of the two that
        nobody ordered is found here. A season that draws him in no new view is asked for nothing."""
        import stills as ST
        got = ST.read(self.path, self.kit, self.series_id, {s["id"]: (s["a"] / 100, s["b"] / 100) for s in shots}, D / 100, P.ROOT)
        stills, late = got["stills"], lambda rid, msg: self.late("S10", rid, msg, LATER_CHECKS)
        if not (stills.asked or got["table"] or got["named"]):
            return
        for msg in got["bad"]:
            late("-", msg)
        if stills.asked and not got["table"] and not got["bad"]:
            late("-", f"no table {ST.FORM}: the season draws him in new views, and no program can hold the shots to the stills without it "
                      "(section 2; storyboard-short.md §5)")
        for name, at in got["lost"].items():
            rid, where = self.places_of(at)
            late(rid, f'the view {name}{where} is in no order\'s "views" and among no lot\'s stills{ST.near(name, {**stills.known, **stills.guests})}. It is drawn large and '
                      "looked at before anybody animates it (hero-drawing.md §1): order it, or name a still that is there")
        for rid, msg in got["faults"]:
            late(rid, msg)
        if stills.asked and got["silent"]:
            rid, where = self.places_of(got["silent"])
            late(rid, f'names no still he is drawn from{where}: "view <name>"; or "he: not in the picture"; or "no still: <why>", when too little of him is seen')
        if got["unknown"]:
            self.W("S10", "-", 'not checked: no page says what he looks like on the stills ' + ", ".join(f"{n} ({', '.join(at)})" for n, at in got["unknown"].items())
                   + '. Their rows in the lot\'s views.json say it ("look": "pyjamas")')
        for rid, msg in got["loose"]:
            self.W("S10", rid, msg)
        if got["odd"]:
            self.rep.info("S10", "-", "not held to his looks, because the order's words for the still name none: " + "; ".join(
                f'{n} ({", ".join(at)}): "{stills.odd(n)[1][:60]}" (lot {stills.odd(n)[0]})' for n, at in got["odd"].items()) + ". Is that the look he has there?")
        open_, extra = {}, {}
        for name, at in got["named"].items():
            state, who = stills.state(name)
            if state == "WAIT":
                open_.setdefault((who, stills.for_the_director(name)), {})[name] = at
            elif state != "OK":
                extra.setdefault(who, {})[name] = at
        for (lot, look), names in open_.items():
            at = [s for x in names.values() for s in x]
            self.looks += look
            self.wait("S10", at[0], (f"waits for the director's look (lot {lot}; a fresh eye has passed {'them' if len(names) > 1 else 'it'})" if look else
                                     f"waits for the lot {lot}") + f": the still{'s' if len(names) > 1 else ''} {', '.join(names)} ({P.plural(len(set(at)), 'shot')})")
        for why, names in extra.items():
            self.W("S10", "-", f"in no order's \"views\", so nobody was asked to look at them large: the stills " + ", ".join(f"{n} ({', '.join(at)})" for n, at in names.items())
                   + f": {why}. List them in the lot's order, or record the look (herocheck.py --seen)")

    def run_calls(self, spots):
        """{call: what running it showed (drycall.py)} of the page's calls; {} for those that cannot be run here."""
        import drycall as DC
        kit, rows, fps = self.names(), {r["id"]: (r["a"] / 100, r["b"] / 100) for r in self.R}, self.fmt.get("fps") or 24
        todo = []
        for code, at in spots.items():
            names = sorted({n for n, _ in calls(code)} - set(LABELLED))
            if not names or not all(n in kit.code or n in kit.used for n in names):
                continue                             # a sound of the palette, a thing's own function, one the kit does not have
            spans = [rows[r] for r in dict.fromkeys(at) if r in rows] or [(0, self.D / 100)]
            a, b = spans[0]
            todo.append({"code": code, "names": names, "at": [(x + y) / 2 for x, y in spans[:4]] + [a + 1 / fps, b - 1 / fps], "span": [a, b]})
        if not todo:
            return {}
        got, more = DC.run(self.kit, todo, self.fr_canvas if all(self.fr_canvas) else [1080, 1920], fps, self.D / 100, P.moments_of(self.path)[0])
        if got is None:
            self.W("S9", "-", f"the calls were not run, only their words were read: {more}")
            return {}
        for name, why in more:
            self.W("S9", "-", f"{name} of the kit did not load without a picture, so what it draws was read and not run: {DC.words(why)}")
        return {t["code"]: g for t, g in zip(todo, got)}

    def say_runs(self, spots, ran):
        """What running the calls showed: the ones that stop, and the names nothing in the kit looks at. The same thing said by
        two calls (another push, the same name) is one finding, with its places."""
        import drycall as DC
        found = {}                                   # what is wrong -> [the first call that shows it, the rows]
        for code, got in ran.items():
            fn, file = got.get("by") or ("", "")                                 # the function that stopped it: its report says whose it is, else its file does
            wrong = [("stops", got["message"], tuple(self.refused(code, got["message"])), self.of_scene_kit(fn, file))] if got["state"] == "stops" else []
            wrong += [("camera" if got["camera"] else "idle", name, key, word) for name, key, word in got.get("idle") or []]
            for w in wrong:
                found.setdefault(w, [code, []])[1].extend(spots[code])
        for (how, *what), (code, at) in found.items():
            rid, where = self.places_of(at)
            short = f"`{code}`" if len(code) <= 110 else f"`{code[:110].rstrip()} …`"
            if how == "stops":
                near = next((x for name, words in calls(code) for w in words for x in [self.nearest(name, w)] if x and not self.names().takes(name, w)), "")
                self.lacks(rid, f"{short} stops the picture{where}: {DC.words(what[0])}", near, what[1], scene=what[2], waits=f"{short}{where}: {DC.words(what[0])}")
                continue
            name, key, word = what
            arg = f"{key}: '{word}'" if key else f"'{word}'"
            if how == "camera":
                self.lacks(rid, f"{short}: {name} does not look at {arg}{where}: the kit has no camera of that name",
                           f", and with any other word the picture is the same{self.nearest(name, word)}", [word], [key] if key else [], scene=True)
            else:
                self.lacks(rid, f"{short}: {name} does not look at {arg}{where}", ": nothing is different without it", [word], [key] if key else [], tell=self.W)

    def of_scene_kit(self, fn, file=None):
        """True for a function that a lot of the scene kit built (its report says it), or that stands in a file of theirs."""
        if self.scene_ is None:
            self.scene_ = OD.of_scene_kits(K.path(self.kit, "rig", P.ROOT), P.ROOT) if self.process == 3 else ({}, set())
        return self.scene_[0].get(fn, file in self.scene_[1])

    def refused(self, code, message):
        """What a call that stops was refused for: the words of it that the kit's message repeats in quotes, those first that its function
        does not take (aWay(sec, { on: 'ice', gait: 'walk' }): there is a way "ice", and the message says that there is no such ground);
        else all that it does not take; else every word of it (each is there, together they are not), or its functions."""
        said = list(dict.fromkeys((name, w) for name, words in calls(code) for w in words))
        odd, every = (list(dict.fromkeys(ws)) for ws in ([w for name, w in said if not self.names().takes(name, w)], [w for _, w in said]))
        quoted = [w for w in every if re.search(rf"""['"`]{re.escape(w)}['"`]""", message or "")]
        return [w for w in odd if w in quoted] or quoted or odd or every or [name for name, _ in calls(code)]

    def nearest(self, name, word):
        near = difflib.get_close_matches(word, sorted(self.names().reach(name).union(self.build().given("lines"), *self.asked())), 2)
        return f": nearest {', '.join(near)}" if near and word not in near else ""

    @staticmethod
    def places_of(at):
        """(the row a finding stands on, "(3 places: K, M …)" when it is said once for several)."""
        at = list(dict.fromkeys(at))
        rid = at[0] if not at[0].startswith("line") else "-"
        return rid, (f" ({len(at)} places: {', '.join(at[:6])}{' …' if len(at) > 6 else ''})" if len(at) > 1 else "" if rid != "-" else f" ({at[0]})")

    def lacks(self, rid, msg, more, words, beside=(), scene=False, came=LATER_CHECKS, tell=None, waits=None):
        """A call the kit does not take: waited for while the lot is open whose order gives the name (words, beside, scene: Build.call), or
        when this page's own table asks the scene kit for it (waits: what such a line says, when it is not msg); else a finding (more: what
        helps to mend it)."""
        (who, why), self.lacking = self.build().call(words, beside, scene), True
        if who:
            return self.wait("S9", rid, f"waits for {who}: {waits or msg}")
        if self.build().staged and any(set(words) <= names for names in self.asked()):
            return self.wait("S9", rid, f'waits for the scene kit: {waits or msg}; asked for in this page\'s table "{OD.ASKED}", and in no order yet')
        msg += f": {why}" if why else more
        if tell:
            return tell("S9", rid, msg)
        if self.build().on and not why:
            self.unasked = True
            msg += f'; no open order gives {" with ".join(words)}, and this page\'s table "{OD.ASKED}" does not ask for it'
        self.late("S9", rid, msg, came)

    def asked(self):
        if self.asked_ is None:
            self.asked_ = OD.asked_on(self.path)
        return self.asked_

    def check_pixels(self):
        """S6: a process-v2 storyboard gives no positions in pixels: they are measured on real frames (probe.py)."""
        text = self.path.read_text(encoding="utf-8")
        body = text[text.find("```", text.find("```") + 3) + 3:]
        hits = POSITION_RE.findall(CALL_RE.sub("`…`", body))
        if hits:
            self.W("S6", "-", f"{len(hits)} positions in pixels (\"{hits[0]}\" …): say what must be seen and where in words "
                              f"(left of him, behind him, on the wall); positions are measured on real frames")

    def check_shots(self, shots, D):
        if not shots:
            self.E("B3", "-", "no shot rows: the shots must cover the whole length")
            return
        if shots[0]["a"] != 0:
            self.E("D1", shots[0]["id"], f"the first shot starts at {P.secs(shots[0]['a'])}, not 0.00")
        reach, reach_id = shots[0]["b"], shots[0]["id"]
        for s in shots[1:]:
            if s["a"] > reach:
                self.E("D1", s["id"], f"a gap between the shots: {reach_id} ends {P.secs(reach)}, {s['id']} starts {P.secs(s['a'])}")
            elif s["a"] < reach:
                self.E("D1", s["id"], f"the shots overlap: {reach_id} ends {P.secs(reach)}, {s['id']} starts {P.secs(s['a'])}")
            if s["b"] > reach:
                reach, reach_id = s["b"], s["id"]
        if reach != D:
            self.E("D1", reach_id, f"the shots end at {P.secs(reach)}, not at duration_s {P.secs(D)}")
        self.shot_framing, missing, empty = {}, {}, set()
        self.empty = empty                                                       # the shots without him ("face none") whose framing is not in the kit yet
        for s in shots:
            m = SHOT_RE.match(s["what"])
            if not m:
                self.E("B3", s["id"], f'a shot\'s "what" must start with "<framing> (face <{THIRDS}>):", '
                                      'e.g. "wide (face middle): …"')
                self.no_framing.append(s["id"])
                continue
            fr = m.group("framing")
            if fr not in self.framings:
                missing.setdefault(fr, []).append(s["id"])
                (empty.add if m.group("third") == P.NO_FACE else self.no_framing.append)(s["id"])
                continue
            self.shot_framing[s["id"]] = fr
            self.use_framing(fr)
            third = P.NO_FACE if P.no_face(self.framings[fr]) else self.framings[fr].get("face_third")
            if third and m.group("third") != third:
                self.W("B3", s["id"], f'says "face {m.group("third")}", but the framing table gives {fr} "face {third}"')
        for fr, ids in missing.items():
            who = self.build().framing(fr)
            if who and empty.issuperset(ids):                                    # its camera comes with its lot; of his face there is nothing to wait for
                self.rep.info("B3", ids[0], f'the framing "{fr}" comes with {who}; {self.main} is not seen in it ("face {P.NO_FACE}"), so this page waits for no measure of it '
                                            f'({P.plural(len(ids), "shot")}: {", ".join(ids)})')
                continue
            if who:
                self.wait("B3", ids[0], f'waits for {who}: the framing "{fr}" ({P.plural(len(ids), "shot")}: {", ".join(ids)})')
                self.waiting += ids
                continue
            brought = [n for n, v in self.build().lots.items() if fr in v["framings"]]       # its lot is in, and brought no measure
            why = f"the lot {brought[0]} was to measure it and is in without it (the \"Framings\" block of its report; VP9)" if brought else self.build().elsewhere(fr)
            for rid in ids:
                self.E("B3", rid, f'framing "{fr}" is not in capabilities.md ({", ".join(self.framings)})' + (f": {why}" if why else ""))
        first = shots[0]
        if self.no_framing:
            self.not_checked.append("the face's third")
        if first["id"] in self.no_framing:
            self.not_checked.append(f"that {first['id']}, the first shot, is whole-body (B2)")
        fr = self.shot_framing.get(first["id"])
        if first["id"] in empty:
            self.E("B2", first["id"], f'the first shot says "face {P.NO_FACE}": frame 0 must show {self.main}\'s whole head and body')
        if fr and self.framings[fr].get("whole_body") is not True:
            self.E("B2", first["id"], f'the first shot is "{fr}", which doesn\'t show the whole body '
                                      f'(whole_body: false): frame 0 must show {self.main}\'s whole head and body')

    def check_shot_ids(self, shots):
        """H2: a shot's ID never looks like a row's ID of the same page: no shot P beside the claims P1, P2 … (the rule is in
        storyboard-short.md §5)."""
        try:
            claims = [r.get("id") or "" for r in H.table(self.path, "Must be seen", strict=True)]
        except ValueError:
            claims = []                              # check_claims says it
        rows = {}
        for rid in [r["id"] for r in self.R if r["track"] != "shot"] + claims:
            m = ROW_ID_RE.match(rid.strip())
            if m:
                rows.setdefault(m.group(1), rid.strip())
        for s in shots:
            name = s["id"].rstrip("0123456789")
            if name in rows:
                self.late("H2", s["id"], f"the shot looks like a row of this page ({rows[name]} …): name the shots A, B, C …, then AA, "
                                         f"AB …, and leave out the letters that name rows (P, R, S, T, V, X)")

    def check_transitions(self, shots, trans, D):
        at0 = [t for t in trans if t["a"] <= 0 <= t["b"]]
        if not at0:
            self.E("B6", "-", "no transition at time 0 (a transition row with start 0.00)")
        else:
            w = at0[0]["what"]
            if says(w, r"black|fade"):
                self.W("D3", at0[0]["id"], 'the opening transition mentions "black" or "fade": frame 0 must show the set '
                                           'and the main character (no fade or iris from black)')
            if says(w, r"\biris"):
                need, why = self.iris_need(shots)
                if not self.iris_ok(w, need):
                    self.W("B2", at0[0]["id"], f'an iris opening must start at "radius ≥ {need}" px{why} (write it in '
                                               f'its what): no iris from face size or from black (the frame-0 rule)')
                if not re.search(r"\bmiddle\b", w, re.I):
                    self.W("B2", at0[0]["id"], f"an opening iris is centred on {self.main}'s middle (write \"centred on "
                                               f"the … middle\" in its what), not on the face (the frame-0 rule)")
        for s in shots[1:]:
            cut = s["a"]
            if not any(t["a"] <= cut <= t["b"] for t in trans):
                self.E("B6", s["id"], f"no transition covers the shot boundary at {P.secs(cut)}")
        if not any(t["b"] == D for t in trans):
            self.E("B6", "-", f"no out-transition ending at duration_s {P.secs(D)}")

    def iris_need(self, shots):
        """(radius, why): the format's number, or the first framing's whole-body radius when that is larger."""
        fr = self.shot_framing.get(shots[0]["id"]) if shots else None
        if shots and not fr:
            self.not_checked.append("that the opening iris holds the whole body (B2)")
        whole = int(((self.framings.get(fr) or {}).get("frame0_iris") or {}).get("min_radius_px") or 0)
        if whole > self.iris_min:
            return whole, f" (the {fr} framing's whole-body radius, capabilities.md frame0_iris)"
        return self.iris_min, ""

    def iris_ok(self, what, need):
        m = RADIUS_RE.search(what)
        if not m or m.group(1) in ("≤", "<=", "<"):
            return False
        return float(m.group(2)) >= need

    def check_reads(self, reads, trans, D):
        tm = self.fmt["timing"]
        if reads and reads[0]["a"] > P.hs(tm["first_read_by_s"]):
            self.E("B2", reads[0]["id"], f"the first read starts at {P.secs(reads[0]['a'])}, after "
                                         f"format.timing.first_read_by_s {tm['first_read_by_s']}")
        hooks = [(st["hook_by_s"], c) for c, st in self.fits.items() if P.is_number(st.get("hook_by_s"))]
        if hooks:
            hook, code = min(hooks)
            if not any(r["b"] <= P.hs(hook) for r in reads):
                self.E("B2", "-", f"no read ends by {P.num_text(hook)} s (hook_by_s of {code}: the situation must be "
                                  f"clear by then)")
        for r in reads:
            n = r["b"] - r["a"]
            if n < P.hs(tm["min_read_s"]) and "(anticipated)" not in r["what"].lower():
                self.E("B4", r["id"], f"the read is {P.secs(n)} s, shorter than format.timing.min_read_s "
                                      f"{tm['min_read_s']}: make it longer, or write \"(anticipated)\" in its what")
            elif n < P.hs(tm["short_read_s"]):
                self.W("B4", r["id"], f"the read is {P.secs(n)} s, shorter than format.timing.short_read_s {tm['short_read_s']}")
        reach = None
        for r in reads:
            if reach and r["a"] < reach["b"]:
                self.E("B4", r["id"], f"overlaps read {reach['id']} ({P.secs(reach['a'])}-{P.secs(reach['b'])}): story "
                                      f"reads never overlap")
            if reach is None or r["b"] > reach["b"]:
                reach = r
        self.check_gaps(reads)
        outs = [t for t in trans if t["b"] == D]
        if reads and outs:
            last = max(reads, key=lambda r: (r["b"], r["a"]))
            out = min(outs, key=lambda t: t["a"])
            if out["a"] - last["b"] < P.hs(tm["end_hold_s"]):
                self.E("B5", last["id"], f"the last read ends at {P.secs(last['b'])}, {P.secs(out['a'] - last['b'])} s before "
                                         f"the out-transition {out['id']} starts ({P.secs(out['a'])}): leave at least "
                                         f"format.timing.end_hold_s {tm['end_hold_s']}")

    def check_gaps(self, reads):
        """B10 (no dead time): a gap between story reads longer than format.pacing.max_gap_s. Only between reads:
        the start is B2's (first_read_by_s), the end B5's (end_hold_s)."""
        gap = (self.fmt.get("pacing") or {}).get("max_gap_s") if isinstance(self.fmt.get("pacing"), dict) else None
        if not P.is_number(gap):
            self.W("B10", "-", "the format has no pacing.max_gap_s: the dead-time check is skipped")
            return
        reach = None
        for r in reads:
            if reach and r["a"] - reach["b"] > P.hs(gap):
                self.W("B10", r["id"], f"{P.secs(r['a'] - reach['b'])} s with no story read before it "
                                       f"({P.secs(reach['b'])}-{P.secs(r['a'])}, after {reach['id']}), more than "
                                       f"format.pacing.max_gap_s {P.num_text(gap)}: add a beat or close the gap, or "
                                       f"explain the planned beat under Assumptions")
            if reach is None or r["b"] > reach["b"]:
                reach = r

    def end_screen_start(self, D):
        """(start, code, seconds) of the end screen: the longest end_screen_s of the target fits whose end_style is
        end_screen; None if there is none."""
        got = P.end_screen_of(self.fits)
        if not got:
            return None
        sec, code = got
        return D - P.hs(sec), code, sec

    def check_end_screen(self, reads, texts, D):
        """The end screen (the last end_screen_s of the fit) is a calm closing shot: no story read, no text."""
        es = self.end_screen_start(D)
        if not es:
            return
        start, code, sec = es
        for r in reads + texts:
            if r["b"] > start:
                what = "text" if r.get("m") else "story read"
                self.E("B5", r["id"], f"this {what} ends at {P.secs(r['b'])}, inside the end screen (the last "
                                      f"end_screen_s {P.num_text(sec)} s of {code}, from {P.secs(start)}): the end "
                                      f"screen is a calm closing shot with no story read and no text")

    def check_segments(self, D):
        """B10 (long): the segment lines of the Shots section (storyboard-template.md §4) cover the episode up to the
        end screen, in order, each at most format.pacing.max_segment_s. Warnings only: the reviewer judges.
        A format whose videos are made in segments (its storyboard rules say "segments": true; a season made from a
        movie script) is held to them: check_work_segments."""
        if self.process == 3 and P.rules_of(self.h.get("format")).get("segments"):
            self.check_work_segments(D)
            return
        most = (self.fmt.get("pacing") or {}).get("max_segment_s") if isinstance(self.fmt.get("pacing"), dict) else None
        if not P.is_number(most):
            return
        segs = P.segments_of(self.path)
        if not segs:
            self.W("B10", "-", "no segment lines in the Shots section (**Segment <n>: <name> (<start>–<end>; payoff: "
                               "…)**): the segment checks are skipped")
            return
        es = self.end_screen_start(D)
        stop = es[0] if es else D
        at = 0
        for g in segs:
            rid = f"Segment-{g['n']}"
            if g["a"] >= g["b"]:
                self.W("B10", rid, f"start {P.secs(g['a'])} is not before end {P.secs(g['b'])}")
                continue
            if g["b"] - g["a"] > P.hs(most):
                self.W("B10", rid, f"{P.secs(g['b'] - g['a'])} s, longer than format.pacing.max_segment_s "
                                   f"{P.num_text(most)}: split it, or explain it under Assumptions")
            if not g["payoff"] or g["payoff"] in ("…", "..."):
                self.W("B10", rid, "no payoff named: every segment has its own small payoff")
            if abs(g["a"] - at) > 10:                      # more than 0.1 s of gap or overlap
                self.W("B10", rid, f"starts at {P.secs(g['a'])}, but the segment before ends at {P.secs(at)}: the "
                                   f"segments follow each other with no gap and no overlap")
            at = max(at, g["b"])
        if abs(at - stop) > 10:
            self.W("B10", "-", f"the segments end at {P.secs(at)}, but the "
                               f"{'end screen starts' if es else 'episode ends'} at {P.secs(stop)}")

    def check_work_segments(self, D):
        """S8: a video made in segments (plan/production/storyboard-<format>.md, "segments": true). Each segment is
        made as its own part of the scene, so the lines are exact: numbered 1, 2, 3 … in order; the
        first starts at 0.00; each starts where the one before ends; the last ends at the video's end (it holds the
        end screen); every border is a cut (a shot starts there) and no beat lies across it. A segment longer than
        format.pacing.max_segment_s, or without a payoff, is a warning: the director judges."""
        segs = P.segments_of(self.path)
        if not segs:
            self.E("S8", "-", "no segment lines in the Shots section (**Segment <n>: <name> (<start>–<end>; payoff: …)**): "
                              "a video of this format is made in segments, each its own part of the scene")
            return
        most = (self.fmt.get("pacing") or {}).get("max_segment_s") if isinstance(self.fmt.get("pacing"), dict) else None
        cuts = {x["a"] for x in getattr(self, "R", []) if x["track"] == "shot"}
        reads = [x for x in getattr(self, "R", []) if x["track"] == "read"]
        at = 0
        for i, g in enumerate(segs, 1):
            rid = f"Segment-{g['n']}"
            if g["n"] != str(i):
                self.E("S8", rid, f"the segments are numbered 1, 2, 3 … in order: this is the {i}. line")
            if g["a"] >= g["b"]:
                self.E("S8", rid, f"start {P.secs(g['a'])} is not before end {P.secs(g['b'])}")
                continue
            if g["a"] != at:
                self.E("S8", rid, f"starts at {P.secs(g['a'])}, but " + ("the first segment starts at 0.00" if i == 1 else
                                  f"the segment before ends at {P.secs(at)}") + ": the segments follow each other with no gap and no overlap")
            if i > 1 and g["a"] not in cuts:
                self.E("S8", rid, f"no shot starts at {P.secs(g['a'])}: a segment begins on a cut (each segment is its own part of the scene)")
            across = [r["id"] for r in reads if r["a"] < g["a"] < r["b"]]
            if across:
                self.E("S8", rid, f"{', '.join(across)} lies across the segment's start at {P.secs(g['a'])}: a beat is in one segment")
            if P.is_number(most) and g["b"] - g["a"] > P.hs(most):
                self.W("S8", rid, f"{P.secs(g['b'] - g['a'])} s, longer than format.pacing.max_segment_s {P.num_text(most)}: "
                                  f"split it, or explain it under Assumptions")
            if not g["payoff"] or g["payoff"] in ("…", "..."):
                self.W("S8", rid, "no payoff named: every segment has its own small payoff")
            if not any(g["a"] <= r["a"] < g["b"] for r in reads):
                self.E("S8", rid, "no beat of the story lies in this segment: a segment is a part of the story (the end screen "
                                  "belongs to the last segment, after its last beat)")
            at = g["b"]
        if at != D:
            self.E("S8", "-", f"the segments end at {P.secs(at)}, not at duration_s {P.secs(D)}: the last segment holds the end of the video")

    def check_joins(self, reads, D):
        """S8, the joins of a video made in segments: two makers who never talk draw the two
        sides of every border, so the storyboard must say the join and a program must be able to measure it.
        - every segment but the last ends with a hand-over line (`- hand-over: …` under its shots);
        - a claim (whole or seen) lies on the first frame of every segment;
        - a claim (whole or seen) lies inside the end screen: no beat's frame shows it, so only a claim holds it.
        S7: the thumbnail's time, when a target's cover is a thumbnail: a second inside the story."""
        if self.process != 3 or not P.rules_of(self.h.get("format")).get("segments"):
            return
        segs = P.segments_of(self.path)
        cl = [c for c in getattr(self, "claim_list", []) if c["must"] in ("whole", "seen")]
        text = self.path.read_text(encoding="utf-8")
        lines = (P.section(text, "Shots") or "").split("\n")
        marks = [i for i, ln in enumerate(lines) if P.SEGMENT_RE.match(ln)]
        for k, g in enumerate(segs):
            rid = f"Segment-{g['n']}"
            if not any(abs(t - g["a"] / 100) <= 0.05 for c in cl for t in c["times"]):
                self.E("S8", rid, f"no claim on the segment's first frame (at {P.secs(g['a'])}: who is whole or seen): it is the frame "
                                  f"where two parts of the scene meet")
            if k + 1 < len(segs) and k < len(marks):
                body = lines[marks[k] + 1:marks[k + 1] if k + 1 < len(marks) else len(lines)]
                if not any(re.match(r"^- hand-over:\s*\S", ln.strip()) for ln in body):
                    self.E("S8", rid, "no hand-over line under its shots (`- hand-over: <where he is, how he looks, the framing, "
                                      "where every thing that goes on is>`): the next segment starts from exactly that")
        end = max((r["b"] for r in reads), default=D)
        if segs and end < D and not any(end / 100 - 1e-6 <= t <= D / 100 + 1e-6 for c in cl for t in c["times"]):
            self.E("S8", "-", f"no claim inside the end screen ({P.secs(end)} to {P.secs(D)}: who is whole or seen): no beat's frame "
                              f"shows the end screen, so only a claim holds it")
        if P.wants_thumbnail(getattr(self, "finishes", {}).values()):
            t, problem = P.thumbnail_time(self.path)
            if problem and "<" not in (P.THUMB_RE.search(text).group(1) if P.THUMB_RE.search(text) else ""):
                self.E("S7", "-", f"{problem}: a target's cover is a thumbnail, cut from one frame of the finished video")
            elif t is not None and not (0 <= t <= end / 100):
                self.E("S7", "-", f"the thumbnail's time {t:g} is not inside the story (0 to {P.secs(end)})")

    def check_texts(self, texts, reads, shots):
        tm, th = self.fmt["timing"], self.theme
        for t in texts:
            t["style"], t["zone"] = t["m"].group("style"), t["m"].group("zone")

        def pair(x, y):     # a row of the second language under one of the first: the same start, end and zone
            return (x["style"] == SECOND) != (y["style"] == SECOND) and x["a"] == y["a"] and x["b"] == y["b"] \
                and x["zone"] == y["zone"]

        for t in texts:
            t["paired"] = t["style"] == SECOND and any(pair(t, u) for u in texts if u is not t)
        for t in texts:
            text, words = self.text_rules(t["id"], t["style"], t["zone"], t["what"], second=t["style"] == SECOND)
            if text is None or t["paired"]:
                continue
            on = t["b"] - t["a"]
            if t["style"] == SECOND:
                need, why = P.hs(th["min_text_s"]), f"theme.min_text_s {th['min_text_s']}"
            else:
                n = len(words)
                need = max(P.hs(th["sec_per_word"] * n + self.fmt["extra_s"]), P.hs(th["min_text_s"]))
                why = (f"theme.sec_per_word {th['sec_per_word']} x {n} words + format.extra_s {self.fmt['extra_s']}, "
                       f"and at least theme.min_text_s {th['min_text_s']}")
            if on < need:
                self.E("C3", t["id"], f"on screen {P.secs(on)} s, but it needs {P.secs(need)} s ({why})")
            if t["style"] == "hook" and t["a"] > P.hs(tm["hook_text_by_s"]):
                self.E("B2", t["id"], f"the hook text starts at {P.secs(t['a'])}, after format.timing.hook_text_by_s "
                                      f"{tm['hook_text_by_s']}")
            labelled = [r["id"] for r in reads if P.overlaps(t["a"], t["b"], r["a"], r["b"])]
            if len(labelled) > 1:
                self.E("B4", t["id"], f"overlaps {len(labelled)} reads ({', '.join(labelled)}): a caption may overlap "
                                      f"only the read it labels")
        for i, x in enumerate(texts):
            for y in texts[i + 1:]:
                if P.overlaps(x["a"], x["b"], y["a"], y["b"]) and not pair(x, y):
                    self.E("C4", y["id"], f"overlaps text {x['id']} ({P.secs(x['a'])}-{P.secs(x['b'])}): one text at a time")
        counted = [t for t in texts if not t["paired"]]
        caps = [(st["max_texts"], c) for c, st in self.fits.items() if P.is_number(st.get("max_texts"))]
        if caps:
            most, code = min(caps)
            if len(counted) > most:
                self.E("D5", "-", f"{len(counted)} texts, more than max_texts {most} ({code}; a line and its second language count once)")
        self.check_zones(counted, shots)

    def check_zones(self, texts, shots):
        cw, chh = self.fr_canvas
        if list(self.fmt.get("canvas") or []) != [cw, chh]:
            if texts:
                self.W("C5", "-", f"the framing bands are for the {cw}x{chh} canvas (capabilities.md), but this format's "
                                  f"canvas is {'x'.join(map(str, self.fmt.get('canvas') or []))}: the zone checks are "
                                  f"skipped; check the layout by eye")
            return
        lost = {}                                    # the texts over a shot whose framing is not one of the kit's
        for t in texts:
            if t["zone"] not in self.zones:
                continue
            z0, z1 = self.zones[t["zone"]]
            for s in shots:
                fr = getattr(self, "shot_framing", {}).get(s["id"])
                if not P.overlaps(t["a"], t["b"], s["a"], s["b"]) or s["id"] in getattr(self, "empty", ()) or P.no_face(self.framings.get(fr)):
                    continue                                                     # (no face is in it that a text could cover)
                if not fr:
                    lost[t["id"]] = s["id"]
                    continue
                face = self.framings[fr].get("face_y")
                if not face:
                    self.W("C5", t["id"], f"framing {fr} has no bands (face_y: null): its zone check is skipped")
                elif P.overlaps(z0, z1, face[0], face[1]):
                    self.E("C5", t["id"], f"zone {t['zone']} ({z0}-{z1}) is over the face band of {fr} "
                                          f"({face[0]}-{face[1]}) in shot {s['id']}: use another zone")
        self.texts_not_checked(lost)

    def texts_not_checked(self, ids):
        if ids:
            self.not_checked.append(f"that {', '.join(ids)} leave{'s' if len(ids) == 1 else ''} the face free (C5)")

    def check_voice(self, voices, texts):
        talk = self.h.get("voice_mode") == "talk"
        said = [P.tokens(t["what"]) for t in texts if t.get("style") != SECOND]
        for v in voices:
            lines = QUOTED_RE.findall(v["what"])
            if not lines:
                continue
            if not talk:
                self.E("A4", v["id"], f'quoted words, but voice_mode is {json.dumps(self.h.get("voice_mode"))}: '
                                      f'spoken words need voice_mode "talk" (his sounds go in [brackets])')
                continue
            for q in lines:
                if P.tokens(q) not in said:
                    self.W("A4", v["id"], f'the spoken line "{q}" has no text row with the same words')

    # ---------- photo ----------
    def photo_checks(self):
        h, fmt = self.h, self.fmt
        n = h.get("panels")
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            if "panels" in h:
                self.E("H1", "-", f"panels {json.dumps(n)} must be a whole number, e.g. 2")
            n = None
        else:
            lo, hi = fmt["panels"]
            if not lo <= n <= hi:
                self.E("D1", "-", f"panels {n} is outside the format's panels {lo}-{hi}")
            for code, st in self.fits.items():
                pr = st.get("panels")
                if pr and not pr[0] <= n <= pr[1]:
                    self.E("D5", "-", f"panels {n} is outside the panels {pr[0]}-{pr[1]} of {code}")
        self.script_ads()
        try:
            rows = H.table(self.path, "Panels", strict=True)
        except ValueError as e:
            self.E("H2", "-", f'the "Panels" table is missing or doesn\'t parse: {str(e).split(": ", 1)[-1]}')
            return
        if rows and list(rows[0].keys()) != PHOTO_COLS:
            self.E("H2", "-", f"the Panels columns must be: {' | '.join(PHOTO_COLS)}")
            return
        self.shots = len(rows)
        if n is not None and len(rows) != n:
            self.E("H2", "-", f"{len(rows)} panel rows, but the header says panels {n}")
        crop = {}
        seen = set()
        lost = []                                    # the texts of the panels whose framing is not one of the kit's
        for k, r in enumerate(rows, 1):
            rid = r["id"] or f"row{k}"
            if rid in seen:
                self.E("H2", rid, "the id is used twice")
            seen.add(rid)
            m = PANEL_ID_RE.match(r["id"])
            if not m or int(m.group(1)) != k:
                self.E("H2", rid, f"panel ids are P1, P2, … in reading order: row {k} should be P{k}")
            self.check_source(rid, r["source"])
            self.ad_check(rid, r["pose and acting"], AD_WORDS_PICTURE)
            self.ad_check(rid, r["text"])
            fm = PANEL_FRAMING_RE.match(r["framing"])
            fr = None
            if not fm:
                self.E("C5", rid, f'framing must be "<framing> (face <{THIRDS}>)", e.g. "wide (face middle)"')
            elif fm.group("framing") not in self.framings:
                self.E("C5", rid, f'framing "{fm.group("framing")}" is not in capabilities.md ({", ".join(self.framings)})')
            else:
                fr = fm.group("framing")
                self.use_framing(fr)
                third = P.NO_FACE if P.no_face(self.framings[fr]) else self.framings[fr].get("face_third")
                if third and fm.group("third") != third:
                    self.W("C5", rid, f'says "face {fm.group("third")}", but the framing table gives {fr} "face {third}"')
            if not fr:
                self.no_framing.append(rid)
            if r["text"].strip() in ("-", ""):
                continue
            if not fr:
                lost.append(rid)
            text, _ = self.text_rules(rid, r["style"], r["zone"], r["text"], second=r["style"] == SECOND)
            if text is not None and fr and r["zone"] in self.zones:
                ys = self.crop_range(rid, fr, r["zone"])
                if ys is not None:
                    crop[rid] = ys
        if crop:
            self.extra["crop_y"] = crop
        if self.no_framing:
            self.not_checked.append("the face's third")
        self.texts_not_checked(lost)

    def check_source(self, rid, src):
        if src == "still":
            return
        g = GRAB_RE.match(src)
        if not g:
            self.E("H2", rid, f'source "{src}" must be "still" or "grab:<storyboard_id>@<seconds>"')
            return
        sb, t = g.group("sb"), P.hs(g.group("t"))
        p = H.parse_id(sb)
        if not p or not p["sb"] or f"{p['series']}e{p['ep']}" != self.h.get("episode") or p["format"] == "photo":
            self.E("grab", rid, f'"{sb}" is not a video storyboard of this episode ({self.h.get("episode")})')
            return
        f = self.path.parent / f"{sb}.md"
        gh, problem = P.read_header(f)
        if problem:
            self.E("grab", rid, f"{sb}: {problem}")
            return
        if not P.is_number(gh.get("duration_s")):
            self.E("grab", rid, f"{sb} has no duration_s")
        elif not 0 <= t < P.hs(gh["duration_s"]):
            self.E("grab", rid, f"{P.secs(t)} s is outside {sb} (duration_s {gh['duration_s']})")

    def crop_range(self, rid, fr, zone):
        """The crop offsets y that keep the zone clear of the face band and the whole head band in the photo."""
        f = self.framings[fr]
        face, head = f.get("face_y"), f.get("head_y")
        if not face or not head:
            self.W("C5", rid, f"framing {fr} has no bands (face_y / head_y: null): its zone check is skipped")
            return None
        canvas = self.fmt["canvas"]
        render = self.fmt.get("render_canvas") or canvas
        if list(render) != list(self.caps.get("canvas") or []) or render[0] != canvas[0]:
            self.W("C5", rid, f"the framing bands are for the {'x'.join(map(str, self.caps.get('canvas') or []))} canvas, "
                              f"but the photo is rendered at {'x'.join(map(str, render))}: the zone check is skipped")
            return None
        z0, z1 = self.zones[zone]
        top = render[1] - canvas[1]
        ys = [y for y in range(0, top + 1)
              if not P.overlaps(z0 + y, z1 + y, face[0], face[1]) and y <= head[0] and head[1] <= y + canvas[1]]
        if not ys:
            self.E("C5", rid, f"no crop offset y (0-{top}) keeps the {zone} zone ({z0}-{z1}) clear of the face band of "
                              f"{fr} ({face[0]}-{face[1]}) with the whole head band ({head[0]}-{head[1]}) in the photo: "
                              f"use another zone or framing (the wide framing fits best)")
            return None
        rs = ranges(ys)
        self.rep.info("C5", rid, f"crop offset y {', '.join(f'{a}-{b}' for a, b in rs)}: the {zone} zone stays clear of "
                                 f"the {fr} face band, and the whole head is in the photo (the maker picks y in it)")
        return rs

    # ---------- the whole storyboard ----------
    def finish(self):
        if self.no_framing:                          # nobody takes silence for a pass
            (self.rep.info if set(self.no_framing) <= set(self.waiting) else self.W)(
                "C5" if self.photo else "B3", "-",
                f"not checked, because the framing of {', '.join(self.no_framing)} is not one of the kit's: "
                f"{'; '.join(self.not_checked)}. Run the check again when the framing is there")
        if self.new_words:
            listed = ", ".join(f'"{w}" ({"+".join(ids)})' for w, ids in self.new_words.items())
            most = self.theme["max_new_words"]
            if len(self.new_words) > most:
                self.E("C1", "-", f"{len(self.new_words)} new words, more than theme.max_new_words {most}: {listed} "
                                  f"(not on the theme's or the series' word list, by base form)")
            else:
                for w, ids in self.new_words.items():
                    self.W("C1", ids[0], f'one new word "{w}" (not on the word lists): the picture must show its meaning')
        est = [f for f in self.used_framings if self.framings.get(f, {}).get("measured") is not True and not P.no_face(self.framings.get(f))]
        if est:
            self.W("C5", "-", f'the framing bands of {", ".join(est)} are estimates ("measured" is not true in '
                              f'capabilities.md): the zone checks use them until they are measured on rendered frames')

    def run(self):
        self.header_checks()
        if self.photo:
            self.photo_checks()
        else:
            self.video_checks()
        self.finish()


def page_of(arg):
    """A storyboard's ID, or its file (as accept.py and newpiece.py take it) -> the file."""
    return (None if arg.endswith(".md") else P.id_path(arg)) or Path(arg)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="sbcheck.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Check ONE storyboard against the components its header 'uses' (function VP11 check_storyboard).\n"
                    "Who runs it: the director, and accept.py before an approval. It only reads files.\n"
                    "Prints 'ERROR|WARN <check> <row id or -> <message>' lines (<check> = the review-checklist item),\n"
                    "then one JSON line. Exit code 1 if there is any ERROR.",
        epilog="examples:\n  python3 src/prod/sbcheck.py ab-s01e001-short-sb1\n"
               "  python3 src/prod/sbcheck.py content/ab-s01/ab-s01e001/ab-s01e001-short-sb1.md")
    ap.add_argument("storyboard", help="the storyboard id, or its file (<storyboard_id>.md)")
    args = ap.parse_args(argv)
    rep = P.Report()
    lint = Lint(page_of(args.storyboard), rep)
    try:
        lint.run()
    except Stop:
        pass
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, OSError) as e:
        rep.error("sbcheck", "-", f"can't finish the check ({type(e).__name__}: {e}): a header value is missing or "
                                  f"has the wrong type?")
    out = {"errors": rep.errors, "warnings": rep.warnings, "text_words": lint.text_words, "shots": lint.shots}
    if lint.waits:
        out.update({"waits": lint.waits, **({"drawn": lint.drawn} if lint.drawn else {}), **({"looks": lint.looks} if lint.looks else {})})
    out.update(lint.extra)
    print(json.dumps(out, ensure_ascii=False))
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
