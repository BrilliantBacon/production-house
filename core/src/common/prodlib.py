"""Shared helpers for the tools of both modules (src/story/ and src/prod/). Not a command.

It holds:
- the project's folder (ROOT) and the core's (CORE), the finding lines (ERROR / WARN / INFO) and the exit codes;
- times in whole hundredths of a second, and the overlap rule;
- component lookup from `id@version` (uses), word lists and the base-form rule;
- Markdown sections, review files, episode / storyboard / piece folders, and the JSON header layout.

Numbers never live here: every rule value is read from the component headers.
"""
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import header as H
import projectlib as PL

ROOT = PL.here()                                    # the project one works in (its links lead to the core); a plain copy: itself
CORE = PL.CORE                                      # the one shared core: where the programs really are
VOICES = ("none", "own_sounds", "talk")             # a season's voice_mode; own_sounds: the characters' own sounds, no words


def voice_in(mode, modes):
    """Is this voice mode one of these? An older page says whose sounds they are (`<name>_sounds`): that is own_sounds."""
    now = lambda m: VOICES[1] if isinstance(m, str) and m.endswith("_sounds") else m       # noqa: E731
    return now(mode) in [now(m) for m in modes]


def _door():
    """Every program of both modules reads this library first, so the project's door is here: in a project a
    program works only on that series' seasons, and only with a core that is as its version says; in the core no season is made. A folder
    that is neither (a test's copy) has no door."""
    why = PL.door(ROOT, sys.argv[1:], sys.argv[0] if sys.argv else None)
    if why:
        print(f"ERROR project - {why}")
        print(json.dumps({"errors": 1}))
        sys.exit(1)


_door()

FORMATS = ("short", "long", "photo")
FACE_THIRDS = ("upper", "middle", "lower")          # where the face sits in a framing: a storyboard's word and the kit's table's
NO_FACE = "none"                                    # a shot's word for a framing in which the main character is not seen: it waits for no measure
EPISODE_RE = re.compile(r"^(?P<series>(?P<brand>[a-z]{2,4})-s[0-9]+)e(?P<ep>[0-9]+)$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
REF_RE = re.compile(r"^(?P<id>[a-z0-9][a-z0-9-]*)@(?P<version>[0-9]+\.[0-9]+)$")
NUM_RE = re.compile(r"^-?[0-9]+(?:\.[0-9]+)?$")      # a time or a number in a table cell ([0-9]: no digits of other scripts)
NUMBER_TOKEN_RE = re.compile(r"^[0-9]+(?:[.,:][0-9]+)*$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
SB_APPROVE = "VP12 approve_storyboard"              # the function whose pass record approves a storyboard
SB_REDRAFT = "VP10 redraft"                         # sbdraft.py --revision: the storyboard was drafted again after a new revision of the script
BLOCK_APPROVE = "VP16 approve_blocking"             # the function whose pass record approves a blocking pack
RULINGS = "rulings after the blocking"              # a storyboard's section that no scene is made from (staging_sha1)

COMPONENT_PATHS = {
    "brand": "components/brands/{}/brand.md",
    "theme": "components/themes/{}/theme.md",
    "series": "components/series/{}/series.md",
    "format": "components/formats/{}.md",
    "platform": "components/platforms/{}.md",
    # the inputs of both modules
    "setting": "components/settings/{}.md",
    "look": "components/looks/{}/look.md",
    "rules": "components/rules.md",             # one file: its ID is "rules"
    # Video production's own
    "style": "components/styles/{}/style.md",
    "kit": "components/kits/{}/kit.md",
    "engine": "components/engines/{}.md",
}


# ---------- findings ----------
class Report:
    """Prints one line per finding: '<LEVEL> <check> <row id or -> <message>'."""

    def __init__(self, stream=None):
        self.stream = stream or sys.stdout
        self.errors = 0
        self.warnings = 0
        self.lines = []

    def _add(self, level, check, rid, msg):
        rid = re.sub(r"\s+", "_", str(rid).strip()) if rid not in (None, "") else "-"
        line = f"{level} {check} {rid} {msg}"
        self.lines.append((level, check, rid, msg))
        print(line, file=self.stream, flush=True)

    def error(self, check, rid, msg):
        self.errors += 1
        self._add("ERROR", check, rid, msg)

    def warn(self, check, rid, msg):
        self.warnings += 1
        self._add("WARN", check, rid, msg)

    def info(self, check, rid, msg):
        self._add("INFO", check, rid, msg)


def die(report, check, rid, msg, code=1):
    """Print one ERROR line and stop with exit code 1 (nothing was written)."""
    report.error(check, rid, msg)
    sys.exit(code)


def no_face(framing):
    """True for a framing of the kit's table in which the main character is not seen: "face_third": null, and no bands. Nothing of it is measured."""
    return isinstance(framing, dict) and "face_third" in framing and not any(framing.get(k) for k in ("face_third", "face_y", "head_y"))


# ---------- times and ranges ----------
def hs(value):
    """A time in whole hundredths of a second: round(t × 100), half up. '4.90' -> 490.

    Accepts a table cell ('4.40'), an int or a float. Raises ValueError for anything else.
    """
    if isinstance(value, bool):
        raise ValueError(f"not a number: {value!r}")
    if isinstance(value, int):
        return value * 100
    if isinstance(value, float):
        d = Decimal(repr(value))
    elif isinstance(value, str) and NUM_RE.match(value.strip()):
        d = Decimal(value.strip())
    else:
        raise ValueError(f"not a number: {value!r}")
    return int((d * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def is_number(value):
    """True for an int or float header value (not a bool)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def shown(value, limit, decimals):
    """A measured number as a message shows it beside the limit it broke: rounded to `decimals`, or to as many more as
    it takes to tell the two apart ("20.04 s … at most 20 s", never "20 s … at most 20 s")."""
    for d in range(decimals, 7):
        text = f"{value:.{d}f}"
        if abs(float(text) - limit) > 1e-9:
            break
    return text


def secs(cs):
    """Hundredths -> '13.20'."""
    sign = "-" if cs < 0 else ""
    cs = abs(cs)
    return f"{sign}{cs // 100}.{cs % 100:02d}"


def ass_time(cs):
    """Hundredths -> the ASS time 'H:MM:SS.cc'."""
    h, rest = divmod(cs, 360000)
    m, rest = divmod(rest, 6000)
    s, c = divmod(rest, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def overlaps(a, b, c, d):
    """[a, b] and [c, d] overlap when a < d and c < b. Ranges that only touch don't overlap."""
    return a < d and c < b


def num_text(v):
    """A header number for messages: 0.5, 7, 2.0."""
    return f"{v:g}" if isinstance(v, float) else str(v)


def plural(n, word):
    """'1 episode', '2 episodes'."""
    return f"{n} {word}" + ("" if n == 1 else "s")


# ---------- paths ----------
def rel(path, root=ROOT):
    """A path from the project's folder, with / (as the pages and the read lists write them). A page of the core is named as the project
    names it, by its link: the same name in both."""
    p = Path(path).resolve()
    for top in (Path(root).resolve(), CORE):
        if p.is_relative_to(top):
            return p.relative_to(top).as_posix()
    return p.as_posix()


def program(name):
    """The path one program starts another by: src/prod/<name> as the project names it, so that the other one works in the same project,
    wherever the first was called from (projectlib.here)."""
    return str(ROOT / "src/prod" / name)


def read_header(path):
    """(header, problem): problem is None, or a short text when the file or its JSON header is bad."""
    path = Path(path)
    if not path.is_file():
        return None, f"no file {rel(path)}"
    try:
        h = H.header(path)
    except json.JSONDecodeError as e:
        return None, f"{rel(path)}: the JSON header doesn't parse ({e.msg}, line {e.lineno})"
    except (OSError, UnicodeDecodeError) as e:
        return None, f"{rel(path)}: can't read it ({e})"
    if not isinstance(h, dict):
        return None, f"{rel(path)}: no ```json header block"
    return h, None


# ---------- components ----------
class ComponentError(Exception):
    pass


def parse_ref(ref):
    """'ab@1.0' -> ('ab', '1.0'). Raises ComponentError."""
    m = REF_RE.match(ref) if isinstance(ref, str) else None
    if not m:
        raise ComponentError(f"{ref!r} is not <id>@<major.minor>")
    return m.group("id"), m.group("version")


def version_tuple(v):
    """'1.0' -> (1, 0); None if it isn't major.minor."""
    if not isinstance(v, str) or not re.match(r"^[0-9]+\.[0-9]+$", v):
        return None
    a, b = v.split(".")
    return int(a), int(b)


def component_path(kind, cid, root=ROOT):
    if not isinstance(cid, str) or not SLUG_RE.match(cid):
        raise ComponentError(f"{kind} id {cid!r} is not a lowercase slug")
    return Path(root) / COMPONENT_PATHS[kind].format(cid)


about = PL.about                                        # what --help says of a program


def load_component(kind, cid, root=ROOT):
    """(header, path) of a component file, from its kind and id. Raises ComponentError."""
    p = component_path(kind, cid, root)
    h, problem = read_header(p)
    if problem:
        raise ComponentError(problem)
    return h, p


def read_words(path):
    """A word list (words.txt): one word per line, lowercase; '#' lines and blank lines are skipped."""
    words = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            w = norm_quotes(line.strip()).lower()
            if w and not w.startswith("#"):
                words.add(w)
    return words


# ---------- words (check C1) ----------
def norm_quotes(s):
    return s.replace("’", "'").replace("‘", "'")


def strip_ends(s):
    """Strip punctuation at both ends of a token (anything that isn't a letter or a digit)."""
    i, j = 0, len(s)
    while i < j and not s[i].isalnum():
        i += 1
    while j > i and not s[j - 1].isalnum():
        j -= 1
    return s[i:j]


def tokens(text):
    """Words of an on-screen text (check C1): split on spaces; strip the punctuation at the ends
    (inner ' and - stay); lowercase. ' / ' (a line break) is not a word."""
    out = []
    for raw in norm_quotes(text).split():
        t = strip_ends(raw).lower()
        if t:
            out.append(t)
    return out


def base_candidates(token, base_forms):
    """The base forms a token may come from: each ending in the theme's base_forms taken off,
    plus the spelling changes: y -> i (babies, tried), a doubled last letter (stopped, running),
    a dropped final e (liked, making)."""
    out = set()
    for suf in base_forms:
        if suf and token.endswith(suf) and len(token) > len(suf):
            stem = token[: -len(suf)]
            out.add(stem)
            out.add(stem + "e")
            if stem.endswith("i"):
                out.add(stem[:-1] + "y")
            if len(stem) >= 2 and stem[-1] == stem[-2]:
                out.add(stem[:-1])
    return out


def _listed_one(t, words, base_forms):
    return t in words or bool(NUMBER_TOKEN_RE.match(t)) or bool(base_candidates(t, base_forms) & words)


def is_listed(token, words, base_forms):
    """A token is listed if it, or its base form, is on the lists; digits are allowed. A hyphenated
    token is listed if the whole token is listed (uh-oh), or else if each part is."""
    if _listed_one(token, words, base_forms):
        return True
    if "-" in token:
        parts = token.split("-")
        return all(p and _listed_one(p, words, base_forms) for p in parts)
    return False


# ---------- Markdown ----------
_heading_title = H.heading_name                     # a heading's name without the number before it ("4a. The moments")


def section(text, title):
    """The text under the first heading whose title is `title` (a leading '1.' is ignored), up to the
    next heading of the same or a higher level. Fenced blocks are skipped. None if there's no such heading."""
    lines = text.replace("\r\n", "\n").split("\n")
    fence = None
    start = level = None
    for i, line in enumerate(lines):
        s = line.strip()
        if fence:
            if s.startswith(fence):
                fence = None
            continue
        if s.startswith("```") or s.startswith("~~~"):
            fence = s[:3]
            continue
        m = HEADING_RE.match(line)
        if not m:
            continue
        if start is None:
            if _heading_title(m.group(2)) == title.lower():
                start, level = i + 1, len(m.group(1))
        elif len(m.group(1)) <= level:
            return "\n".join(lines[start:i])
    return None if start is None else "\n".join(lines[start:])


def look_alike(text, title, cols=(), word=None):
    """What on a page looks like its section `title` and is not read as it: "" when the section is read, and when nothing
    looks like it. A section that a program does not find reads as empty, so the reader of an optional one says what it saw:
    a heading or a line in bold that holds the section's own word ("## 4. Moments", "**The moments**"); a table with the
    section's first columns (cols) under another heading; the section twice (only the first is read). word: the section's own
    word, when it is not the title's last."""
    word = word or title.lower().split()[-1]
    fence, above, found, near = None, "", [], []
    for line in text.replace("\r\n", "\n").split("\n"):
        s = line.strip()
        if fence:
            fence = None if s.startswith(fence) else fence
            continue
        if s[:3] in ("```", "~~~"):
            fence = s[:3]
            continue
        m = HEADING_RE.match(line)
        bold = re.fullmatch(r"\*\*([^*]+?):?\*\*:?", s)
        if m:
            above = m.group(2).strip()
            if _heading_title(above) == title.lower():
                found.append(above)
            elif word in re.findall(r"[a-z]+", above.lower()):
                near.append(f'the heading "{above}"')
        elif bold and _heading_title(bold.group(1)) == title.lower():
            near.append(f'the line "{s}"')
        elif cols and s.startswith("|") and [c.strip().lower() for c in s.strip("|").split("|")][:len(cols)] == [c.lower() for c in cols] \
                and _heading_title(above) != title.lower():
            near.append(f'the table with the columns {" | ".join(cols)} under "{above}"')
    if len(found) > 1:
        return f'"{title}" stands twice on the page: only the first is read. Make them one'
    if found or not near:
        return ""
    return f'{near[0]} looks like the section "{title}", and no program reads it. Head it "## 4. {title}" (any number)'


def dump_header(d, expand=()):
    """The JSON header layout of the templates: one top-level key per line; the keys in `expand`
    (a list or an object) get one item per line."""
    items = list(d.items())
    out = ["{"]
    for k, (key, v) in enumerate(items):
        comma = "," if k < len(items) - 1 else ""
        if key in expand and isinstance(v, list) and v:
            out.append(f"  {json.dumps(key)}: [")
            for j, x in enumerate(v):
                out.append(f"    {json.dumps(x, ensure_ascii=False)}{',' if j < len(v) - 1 else ''}")
            out.append(f"  ]{comma}")
        elif key in expand and isinstance(v, dict) and v:
            out.append(f"  {json.dumps(key)}: {{")
            for j, (a, x) in enumerate(v.items()):
                out.append(f"    {json.dumps(a)}: {json.dumps(x, ensure_ascii=False)}{',' if j < len(v) - 1 else ''}")
            out.append(f"  }}{comma}")
        else:
            out.append(f"  {json.dumps(key)}: {json.dumps(v, ensure_ascii=False)}{comma}")
    out.append("}")
    return "\n".join(out)


def write_new(path, text):
    """Write a NEW file: never overwrite (raises FileExistsError)."""
    with open(path, "x", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------- content folders ----------
def series_of(episode_id):
    m = EPISODE_RE.match(episode_id)
    return m.group("series") if m else None


def episode_dir(episode_id, root=ROOT):
    return Path(root) / "content" / series_of(episode_id) / episode_id


def episode_dirs(series_id, root=ROOT):
    """[(number, folder)] of the episode folders of a series, sorted by number (as numbers)."""
    d = Path(root) / "content" / series_id
    rx = re.compile(rf"^{re.escape(series_id)}e([0-9]+)$")
    out = []
    if d.is_dir():
        for p in d.iterdir():
            m = rx.match(p.name)
            if m and p.is_dir():
                out.append((int(m.group(1)), p))
    return sorted(out, key=lambda x: (x[0], x[1].name))


def whose(season_id, day, root=ROOT):
    """The number of the episode that a page of the season is about when it names none (a build order, a build report): the one that was opened
    first, while no second one was open on the day the page was written (YYYY-MM-DD, as its header says; None: it says none). An episode is
    open from its first record on (records.jsonl is only ever added to; the dates in a page's own header are written anew). None: it may be any."""
    import records as R
    never = "~"                                                                      # (later than every date)
    days = sorted((min((str(r["date"]) for r in R.load(d) if r.get("date")), default=never), n) for n, d in episode_dirs(season_id, root))
    first = days[0][1] if days else None
    return first if len(days) < 2 or days[1][0] > max(days[0][0], str(day or "9999-12-31")) else None


def id_path(any_id, root=ROOT):
    """A storyboard ID -> its .md file; a content ID -> its piece folder (the ID tells the folders)."""
    p = H.parse_id(any_id)
    if not p:
        return None
    ep = Path(root) / "content" / p["series"] / f"{p['series']}e{p['ep']}"
    return ep / f"{any_id}.md" if p["sb"] else ep / any_id


def no_piece(name, root=ROOT):
    """What to say when no film is called `name`: which films its episode (or its season) has, by their IDs. The output's names (<episode>.mp4) and
    an episode's ID are what a person sees first."""
    m = re.match(r"([a-z]{2,4}-s[0-9]{2})(e[0-9]{3})?", str(name or ""))
    have = [film.name for _, ep in episode_dirs(m.group(1), root) if m.group(2) in (None, ep.name[len(m.group(1)):]) for _, _, film in pieces_in(ep)] if m else []
    return f"no piece {name}" + (f": a film is named by its content ID. {'Its episode' if m.group(2) else 'This season'} has {', '.join(have[-12:])}" if have else "")


def storyboards_in(ep_dir):
    """[(format, n, path)] of the storyboard files of an episode folder, by format then number."""
    ep_dir = Path(ep_dir)
    rx = re.compile(rf"^{re.escape(ep_dir.name)}-(short|long|photo)-sb([0-9]+)\.md$")
    out = []
    if ep_dir.is_dir():
        for p in ep_dir.iterdir():
            m = rx.match(p.name)
            if m and p.is_file():
                out.append((m.group(1), int(m.group(2)), p))
    return sorted(out, key=lambda x: (FORMATS.index(x[0]), x[1]))


def pieces_in(ep_dir):
    """[(format, n, folder)] of the piece folders of an episode folder, by format then number."""
    ep_dir = Path(ep_dir)
    rx = re.compile(rf"^{re.escape(ep_dir.name)}-(short|long|photo)-v([0-9]+)$")
    out = []
    if ep_dir.is_dir():
        for p in ep_dir.iterdir():
            m = rx.match(p.name)
            if m and p.is_dir():
                out.append((m.group(1), int(m.group(2)), p))
    return sorted(out, key=lambda x: (FORMATS.index(x[0]), x[1]))


def with_the_ok(ep_dir, header):
    """The header of the film with the owner's OK that this version goes on from, itself or over other versions (a better version of
    it), or None."""
    seen = set()
    while header.get("status") != "approved" and header.get("change_type") == "fix" and header.get("parent") not in seen | {None}:
        seen.add(header["parent"])
        header = read_header(Path(ep_dir) / str(header["parent"]) / "piece.md")[0] or {}
    return header if seen and header.get("status") == "approved" else None


def review_path(sb_path):
    sb_path = Path(sb_path)
    return sb_path.with_name(sb_path.name[: -len(".md")] + ".review.md")


def review_of(sb_path):
    """The header of a storyboard's review file (<storyboard_id>.review.md), or None."""
    h, problem = read_header(review_path(sb_path))
    return None if problem else h


def sha1_of(path, n=12):
    """The first n hex digits of a file's SHA-1 (its bytes as they are): what a report says it measured."""
    import hashlib
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


def staging_sha1(sb_path, n=12):
    """The hash of what a scene is made from in a storyboard: its whole text but the section "Rulings after the
    blocking", where the director writes, after a look at a blocking, a ruling that changes no shot, beat, sound row
    or claim. A blocking pack, a claims report and a cue check name this hash: a new ruling does not make them old.
    Line ends and trailing spaces don't count."""
    import hashlib
    out, skip = [], False
    for line in Path(sb_path).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"):
        m = HEADING_RE.match(line)
        if m and len(m.group(1)) <= 2:
            skip = _heading_title(m.group(2)) == RULINGS
        if not skip:
            out.append(line.rstrip())
    return hashlib.sha1(("\n".join(out).strip() + "\n").encode("utf-8")).hexdigest()[:n]


def staging_lines(sb_path, n=8):
    """{what a line is about: the hash of its words}, of the same text as staging_sha1: "shot K" (its line in the list of shots, and
    its row), "read R11", "sfx S4" (the other rows of the timing sheet), "claim P8" (a row of "Must be seen"), and for every other
    line the name of its section. A blocking pack keeps them: so one sees which words moved between two looks (blockdiff.py)."""
    import hashlib
    out, title = {}, ""
    for line in Path(sb_path).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"):
        m = HEADING_RE.match(line)
        title = _heading_title(m.group(2)) if m and len(m.group(1)) <= 2 else title
        if title == RULINGS or not line.strip():
            continue
        cells, shot = [c.strip().strip("`") for c in line.strip().strip("|").split("|")] if line.startswith("|") else [], re.match(r"- ([A-Z]+\d*) \d", line)
        about = f"shot {shot.group(1)}" if shot else title
        if len(cells) > 3 and re.match(r"[A-Z]+\d*$", cells[0]) and title in ("timing sheet", "must be seen"):
            about = f"{cells[3] if title == 'timing sheet' else 'claim'} {cells[0]}"
        out.setdefault(about, hashlib.sha1()).update((line.rstrip() + "\n").encode("utf-8"))
    return {k: h.hexdigest()[:n] for k, h in out.items()}


def made_from(report, sb_path):
    """True when a check report (blocking.json, probe.json, cuecheck.json) is of the storyboard as it is now. A
    report names "staging_sha1" (what a scene is made from); an old report names only
    "storyboard_sha1", the whole file as it was."""
    if not Path(sb_path).is_file():
        return False
    if (report or {}).get("staging_sha1") is not None:
        return report["staging_sha1"] == staging_sha1(sb_path)
    return (report or {}).get("storyboard_sha1") == sha1_of(sb_path)


def storyboard_rules(fmt, root=ROOT):
    """The page of Video production's storyboard rules for a format: plan/production/storyboard-<format>.md."""
    return Path(root) / "plan" / "production" / f"storyboard-{fmt}.md"


def production_built(fmt, root=ROOT):
    """Whether Video production can make a script-made season of this format: it has the format's storyboard rules.
    A format without them is not built here: its locked script is read on paper, and no season is opened for it."""
    return isinstance(fmt, str) and bool(re.fullmatch(r"[a-z][a-z0-9-]*", fmt)) and storyboard_rules(fmt, root).is_file() \
        and not rules_problems(fmt, root)


RULES_KEYS = ("type", "format", "version", "draft", "episode", "claims", "segments")
RULES_MAY = ("needs_list", "fresh_review", "episode_staging")       # keys a format may leave out (then they are off)


def rules_problems(fmt, root=ROOT):
    """What is wrong with the header of a format's storyboard rules page: [] when it is whole (or when the format has
    no page: then the format is not built, which is another matter). The header is checked whole, as a pack of the
    Story writer is: a key typed wrong would otherwise turn a check off without a word."""
    path = storyboard_rules(fmt, root) if isinstance(fmt, str) and re.fullmatch(r"[a-z][a-z0-9-]*", fmt) else None
    if path is None or not path.is_file():
        return []
    h, problem = read_header(path)
    if problem:
        return [f"its header does not read: {problem}"]
    out = []
    if h.get("type") != "storyboard_rules":
        out.append('"type" must be "storyboard_rules"')
    if h.get("format") != fmt:
        out.append(f'"format" must be "{fmt}" (the page\'s own name)')
    out += [f'"{k}" is not a key of this header (the keys: {", ".join(RULES_KEYS + RULES_MAY)})' for k in h if k not in RULES_KEYS + RULES_MAY]
    out += [f'"{k}" is missing' for k in RULES_KEYS if k not in h]
    text = lambda v: isinstance(v, str) and v.strip() != ""                     # noqa: E731
    dr = h.get("draft")
    if "draft" in h and not (isinstance(dr, dict) and all(text(dr.get(k)) for k in ("opening", "closing", "shots_out"))
                             and isinstance(dr.get("script_notes"), list)
                             and all(isinstance(x, list) and len(x) == 2 and all(text(y) for y in x) for x in dr["script_notes"])):
        out.append('"draft" must hold "script_notes" (pairs of [the label, the script\'s field]) and the words "opening", "closing", "shots_out"')
    ep = h.get("episode")
    if "episode" in h and not (isinstance(ep, dict) and text(ep.get("punchline"))):
        out.append('"episode" must hold "punchline": the script\'s field that is an episode\'s punchline')
    cl = h.get("claims")
    if "claims" in h and not (isinstance(cl, dict) and isinstance(cl.get("kinds"), list) and cl["kinds"] and all(text(k) for k in cl["kinds"])
                              and isinstance(cl.get("min"), int) and not isinstance(cl.get("min"), bool) and cl["min"] >= 0 and text(cl.get("say"))):
        out.append('"claims" must hold "kinds" (the kinds of beat that need a claim), "min" (a whole number) and "say" (the words of the warning)')
    if "segments" in h and not isinstance(h["segments"], bool):
        out.append('"segments" must be true or false')
    out += [f'"{k}" must be true or false' for k in RULES_MAY if not isinstance(h.get(k, False), bool)]
    return out


def rules_of(fmt, root=ROOT):
    """What a format's storyboard rules tell the programs: the JSON header of plan/production/storyboard-<format>.md
    ("type": "storyboard_rules"). The format is a parameter of Video production's functions and this page is its value
    here, as a pack is in the Story writer: no program of the module types a field name or a beat kind that is one
    format's own. Its keys:
      "draft":    what a drafted storyboard shows of the script, and the words of its opening and closing rows;
      "episode":  which field of the script an episode file's "punchline" is;
      "claims":   the kinds of beat that must carry a claim, the fewest claims, the words of the warning;
      "segments": true when a video of this format is made in segments (one part file per segment);
      "needs_list": true when a storyboard is approved only with its needs list (needs.py). A format may leave it out;
      "fresh_review": true when a finished video is looked at by a fresh eye before the producer (review.py). The same.
      "episode_staging": true when a season is made episode by episode: each episode has a staging page of its own beside the
                  season's (staging_page), and its storyboard waits only for what this episode needs (accept.py). The same.
    {} when the format has no page: a program then drafts and checks nothing that is a format's own. A page whose
    header is not whole stops the program (rules_problems): no check is turned off by a key typed wrong."""
    path = storyboard_rules(fmt, root) if isinstance(fmt, str) and re.fullmatch(r"[a-z][a-z0-9-]*", fmt) else None
    if path is None or not path.is_file():
        return {}
    bad = rules_problems(fmt, root)
    if bad:
        raise SystemExit(f"ERROR rules {rel(path, root)}: {'; '.join(bad)} (the page's header is what the programs read: mend the page)")
    return read_header(path)[0]


def staging_page(season_id, root=ROOT, ep=None):
    """The staging page of a season (staging.md: what holds for every episode), or of one episode of it (<episode_id>-staging.md,
    beside its storyboard: what is only this episode's; the formats whose rules say "episode_staging")."""
    cdir = Path(root) / "content" / season_id
    if ep is None:
        return cdir / "staging.md"
    eid = f"{season_id}e{int(ep):03d}"
    return cdir / eid / f"{eid}-staging.md"


def loops_on(piece, root=ROOT, fmt=None):
    """The platforms of a piece (its header) whose player starts the film again when it is over (the "end_style" of their fit for this format is
    "loop"): there a viewer sees the first picture right after the last one. [codes]"""
    out = []
    for pid in (piece.get("settings") or {}).get("for_platforms") or []:
        try:
            fit, _ = load_component("platform", pid, root)
        except ComponentError:
            continue
        if ((fit.get(fmt or piece.get("format")) or {}).get("story") or {}).get("end_style") == "loop":
            out.append(pid)
    return out


def end_screen_of(fits):
    """(seconds, platform code) of the end screen a video closes on: the longest "end_screen_s" of the target fits
    whose "end_style" is "end_screen" (fits: {code: the fit's story block}); None when no target has one. The end
    screen is production's, after the story's last beat: a calm closing shot with no story read and no text."""
    ends = [(st["end_screen_s"], c) for c, st in fits.items()
            if isinstance(st, dict) and st.get("end_style") == "end_screen" and is_number(st.get("end_screen_s"))]
    return max(ends) if ends else None


# A segment line in a storyboard's Shots section (storyboard-template.md §4; storyboard-long.md §5):
#   **Segment 2: <its name> (50.00–85.00; payoff: …)**
SEGMENT_RE = re.compile(r"^\s*(?:[-*]\s+)?\*\*Segment\s+([0-9]+):\s*(.*?)\s*\(\s*([0-9]+(?:\.[0-9]+)?)\s*[–-]\s*"
                        r"([0-9]+(?:\.[0-9]+)?)\s*;\s*payoff:\s*(.*?)\)\s*\*\*\s*$", re.I)


def segments_of(sb_path):
    """The segment lines of a storyboard's Shots section, in the order written:
    [{"n": "2", "name", "a", "b" (hundredths of a second), "payoff"}]. [] when it has none."""
    shots_text = section(Path(sb_path).read_text(encoding="utf-8"), "Shots") or ""
    out = []
    for line in shots_text.split("\n"):
        m = SEGMENT_RE.match(line)
        if m:
            out.append({"n": m.group(1), "name": m.group(2), "a": hs(float(m.group(3))), "b": hs(float(m.group(4))),
                        "payoff": m.group(5).strip()})
    return out


SEGMENT_FILE = "seg-{n}.js"                        # one segment of a scene made in segments (newpiece.py writes the first ones)
SEGMENT_STUB = "NOT MADE YET: this is the empty start src/prod/newpiece.py wrote"       # a part no maker has written yet


def loader_text(content_id, sb_id, names):
    """The scene file of a video made in segments, as src/prod/newpiece.py writes it: it only loads the part files."""
    return (f"// scene.js: {content_id}, a video made in segments. Written by src/prod/newpiece.py from the storyboard\n"
            f"// {sb_id}; nobody edits it. The scene is this file and its part files together: each segment of the\n"
            f"// storyboard is one part file, made by the maker of that segment, and registers its own shots with\n"
            f"// shots([...]) at the storyboard's times (the seconds of the whole video).\n"
            f"(() => {{\n"
            f"  const PARTS = {json.dumps(names)};\n"
            f"  const here = document.currentScript.src.replace(/[^/]*$/, '');\n"
            f"  for (const f of PARTS) document.write(`<script src=\"${{here}}${{f}}\"><\\/script>`);\n"
            f"}})();\n")


# ---------- the moments: every second that more than one page needs, once, by name (storyboard-long.md §7a) ----------
MOMENTS_TITLE, MOMENTS_JS, MOMENTS_JSON = "The moments", "moments.js", "moments.json"
EVENTS_JSON = "events.json"            # what touches what in the picture, asked from the scene (src/prod/events.py; §7c there)
MOMENT_NAME = re.compile(r"^[a-z][A-Za-z0-9]*(\.[a-z][A-Za-z0-9]*)?$")


def moments_of(sb_path, length=None):
    """The storyboard's table of moments: ({name: seconds}, [what is wrong]). A cell holds one second (12.4), a list
    (2.4, 9.6) or a list of lists (60.2, 60.8; 61.5, 62.0); a name with a dot is one of a group (door.shut).
    ({}, []) for a storyboard without the table: it is optional."""
    text = Path(sb_path).read_text(encoding="utf-8")
    seen = look_alike(text, MOMENTS_TITLE, ("Moment", "Seconds"))
    if seen or section(text, MOMENTS_TITLE) is None:
        return {}, [seen] if seen else []
    try:
        rows = H.table(sb_path, MOMENTS_TITLE, strict=True)
    except (KeyError, ValueError) as e:
        return {}, [f'the table under "{MOMENTS_TITLE}" does not read ({e})']
    out, bad, seen = {}, [], set()
    for r in rows:
        name, cell = str(r.get("Moment") or "").strip().strip("`"), str(r.get("Seconds") or "").strip()
        if not MOMENT_NAME.match(name):
            bad.append(f"{name or 'a row with no name'}: a moment's name is one word, or group.word (door.shut), and starts with a small letter")
            continue
        if name in seen:
            bad.append(f"{name} stands twice: every moment has one row")
            continue
        seen.add(name)
        try:
            one = lambda s: [float(x) for x in s.split(",") if x.strip()]                          # noqa: E731
            value = [one(s) for s in cell.split(";") if s.strip()] if ";" in cell else one(cell) if "," in cell else float(cell)
        except ValueError:
            bad.append(f"{name}: \"{cell}\" is not a second, a list (2.4, 9.6) or a list of lists (60.2, 60.8; 61.5, 62.0)")
            continue
        flat = [v for x in (value if isinstance(value, list) else [value]) for v in (x if isinstance(x, list) else [x])]
        if length and any(v < 0 or v > length for v in flat):
            bad.append(f"{name}: {', '.join(f'{v:g}' for v in flat if v < 0 or v > length)} is outside the video (0 to {length:g} s)")
        group, _, word = name.partition(".")
        if word and isinstance(out.get(group), dict) or word and group not in out:
            out.setdefault(group, {})[word] = value
        elif not word and group not in out:
            out[group] = value
        else:
            bad.append(f"{name}: {group} is a moment and a group of moments at the same time")
    return out, bad


def loader_names(sb_path):
    """The files the loader of a video made in segments loads, in order: the moments first (when the storyboard has the
    table), then one part per segment."""
    return ([MOMENTS_JS] if moments_of(sb_path)[0] else []) + [SEGMENT_FILE.format(n=g["n"]) for g in segments_of(sb_path)]


def parts_problems(pdir, sb_path):
    """What does not fit between a video made in segments and its files: every segment line of the storyboard has its
    part file, no other part file lies beside them, and scene.js is the loader the program wrote for exactly these
    parts. [] for a scene that is one file (no part file, and scene.js is no loader)."""
    pdir = Path(pdir)
    scene = pdir / "scene.js"
    loose = sorted(f.name for f in pdir.glob("seg-*.js"))
    is_loader = scene.is_file() and "const PARTS = " in scene.read_text(encoding="utf-8", errors="replace")
    if not loose and not is_loader:
        return []
    names = [SEGMENT_FILE.format(n=g["n"]) for g in segments_of(sb_path)]
    out = [f"{n} is missing: the storyboard's segment line has no part file" for n in names if n not in loose]
    out += [f"{n} is a part file of no segment of the storyboard" for n in loose if n not in names]
    if not out and (not scene.is_file() or scene.read_text(encoding="utf-8") != loader_text(pdir.name, Path(sb_path).name[:-3], loader_names(sb_path))):
        out.append("scene.js is not the file the program wrote (it only loads the parts, and nobody edits it): "
                   "what a segment shows is written in its part file")
    return out


def check_parts(pdir, sb_path, only=None):
    """Read the part files of a video made in segments without the engine (src/prod/partcheck.js, in Node): does each
    one parse, do two of them declare the same name, and does each register its shots inside its own segment, the
    first one on the segment's first frame. Returns (errors, warnings): [(part file, message)]. only: the number of
    the one segment whose maker asks (the faults of the other parts are then said as theirs). A machine without Node
    gives one warning and no error."""
    import shutil
    import subprocess
    segs = [g for g in segments_of(sb_path) if (Path(pdir) / SEGMENT_FILE.format(n=g["n"])).is_file()]
    if not segs:
        return [], []
    node = shutil.which("node")
    if not node:
        return [], [("-", "Node.js is not on this machine: the part files were not read before the render")]
    args = [f"{SEGMENT_FILE.format(n=g['n'])}:{g['a'] / 100:g}:{g['b'] / 100:g}" for g in segs]
    r = subprocess.run([node, str(Path(__file__).resolve().parents[1] / "prod" / "partcheck.js"), str(pdir), *args],
                       capture_output=True, text=True, timeout=120)
    try:
        got = json.loads(r.stdout)
    except ValueError:                                 # the check itself broke: a fault of the program, said as one
        return [("-", "src/prod/partcheck.js did not run: " + (r.stderr.strip().splitlines() or ["no output"])[-1])], []
    mine = SEGMENT_FILE.format(n=only) if only is not None else None
    errors = [(f, m if mine is None or f == mine else f"{m} (another segment's part: not yours to mend. Wait a minute and run again; "
                                                       f"if it stays, say so in your report)") for f, m in got.get("errors") or []]
    return errors, [tuple(x) for x in got.get("warnings") or []]


def unmade_parts(pdir):
    """The part files of a scene made in segments that are still the empty start the program wrote: [names]."""
    return [f.name for f in scene_parts(pdir) if SEGMENT_STUB in f.read_text(encoding="utf-8", errors="replace")]


def scene_parts(pdir):
    """The part files of a scene made in segments (seg-<n>.js beside scene.js), by segment number. [] for a scene
    that is one file."""
    found = [(int(m.group(1)), f) for f in Path(pdir).glob("seg-*.js") for m in [re.fullmatch(r"seg-([0-9]+)\.js", f.name)] if m]
    return [f for _, f in sorted(found)]


BUILD_APPROVE = "VP8 approve_build"
# In every ffmpeg call that writes a JPG straight out of a finished film, as the last filter before the tiles: through red, green and
# blue. Without it ffmpeg leaves the numbers of the film's colour table (bt709) in a file that is read with a JPG's own (bt601), and a
# red comes out darker than it was drawn.
AS_DRAWN = "format=rgb24"


def order_changed(build, lot, root=ROOT):
    """True when a lot's build order is no longer the one the lot passed with: what was added since is not built. The pass's
    record names the order ("order_hash"); for an old pass the handles report of that round does. False for
    a lot that has not passed, and when nothing says which order it was."""
    import records as R                      # late: records.py imports this module
    build = Path(build)
    order, report, was = build / f"order-{lot}.md", build / f"report-{lot}.md", None
    rec = R.latest(report, BUILD_APPROVE, root) if report.is_file() else None
    if not order.is_file() or not rec or rec.get("verdict") != "pass":
        return False
    was = rec.get("order_hash")
    if was is None:
        try:
            was = json.loads((build / f"handles-{lot}.json").read_text(encoding="utf-8")).get("order_hash")
        except (OSError, ValueError, AttributeError):
            return False
    return bool(was) and not R.same_order(was, order)


def lot_stands(build, lot, root=ROOT):
    """True for a lot that passed, while its order is what it was then: a check that is new asks nothing of it."""
    import records as R                      # late: records.py imports this module
    report = Path(build) / f"report-{lot}.md"
    return report.is_file() and R.state(report, BUILD_APPROVE, root) == "pass" and not order_changed(build, lot, root)


def sha1_with(first, more, n=12):
    """The hash of a file and of the files it reads (their names and their bytes); of the file alone when it reads none
    (sha1_of, as always). None when the file is not there."""
    import hashlib
    if not Path(first).is_file():
        return None
    if not more:
        return sha1_of(first, n)
    h = hashlib.sha1(Path(first).read_bytes())
    for p in more:
        h.update(p.name.encode("utf-8"))
        h.update(p.read_bytes())
    return h.hexdigest()[:n]


def scene_sha1(pdir, n=12):
    """The hash of a piece's scene as it is now: what a blocking pack, a claims report and a final sheet say they are
    of. A scene that is one file: the hash of scene.js, as always. A scene made in segments: scene.js and every part
    file, so a change in any segment is seen; and the storyboard's moments, when the piece has them (moments.js): a
    second that moved there moves the picture. None when there is no scene.js."""
    seconds = Path(pdir) / MOMENTS_JS
    return sha1_with(Path(pdir) / "scene.js", ([seconds] if seconds.is_file() else []) + scene_parts(pdir), n)


def sound_sha1(pdir, n=12):
    """The hash of a piece's sound script as it is now: sound.py, and, when the piece has them, the storyboard's moments and
    the picture's events (moments.json, events.json: the script reads its seconds there). None when there is no sound.py."""
    seconds = [Path(pdir) / f for f in (MOMENTS_JSON, EVENTS_JSON)]
    return sha1_with(Path(pdir) / "sound.py", [f for f in seconds if f.is_file()], n)


def not_built_text(fmt, root=ROOT):
    """Why Video production opens no season of this format: it has no rules page, or the page's header does not read."""
    bad = rules_problems(fmt, root)
    return BAD_RULES.format(fmt=fmt, problems="; ".join(bad)) if bad else NOT_BUILT.format(fmt=fmt)


THUMB_RE = re.compile(r"^- \*\*The thumbnail's time:\*\*\s*(.*)$", re.M)


def wants_thumbnail(finishes):
    """True when a target platform's fit asks for a thumbnail as the video's cover (finishes: the fits' "finish"
    blocks of the format). The storyboard then names the second the thumbnail is cut from."""
    return any(isinstance(f, dict) and f.get("cover") == "thumbnail" for f in finishes)


def thumbnail_time(sb_path):
    """The second the thumbnail is cut from, as the storyboard says it ("- **The thumbnail's time:** 128.5"):
    (seconds, None), or (None, what is wrong)."""
    m = THUMB_RE.search(Path(sb_path).read_text(encoding="utf-8"))
    if not m:
        return None, "there is no line \"- **The thumbnail's time:** <seconds>\" under World and look notes"
    word = m.group(1).strip().split(" ")[0].rstrip(".,;")
    if not re.fullmatch(r"[0-9]+(\.[0-9]+)?", word):
        return None, f"the thumbnail's time \"{m.group(1).strip()[:40]}\" does not start with a time in seconds"
    return float(word), None


BAD_RULES = ("Video production's rules for a {fmt!r} episode do not read (plan/production/storyboard-{fmt}.md: {problems}): "
             "no season is opened for the format until the page is mended")
NOT_BUILT = ("Video production's rules for a {fmt!r} episode are not built (there is no plan/production/storyboard-{fmt}.md): "
             "the locked script is read on paper, and no season is opened for it (plan/story/story-writer.md §9)")


def season_process(series_id, root=ROOT):
    """The process number of a season. 3 = a season made from a movie script: its storyboards and pieces are held to
    the script and approved only by records.
    A season that has a movie script is process 3 whatever content/<series_id>/season.md says (a typed field there
    switches nothing off). The one exception is a season whose script was converted from older pages: the script's
    own header (covered by the lock's record) then names content/<series_id>/season.md as the season PLAN it was made
    from, so that file is an older plan and the season's production pages keep their older form (2).
    A season without a script: what its season.md says (None when there is no such file: the first flow)."""
    import scriptlib as SL                   # late: scriptlib imports this module
    s = SL.read_script(str(series_id), root)
    if s is not None:
        plan = f"content/{series_id}/season.md"
        return 2 if any((m or {}).get("file") == plan for m in s["header"].get("made_from") or []) else 3
    h, problem = read_header(Path(root) / "content" / str(series_id) / "season.md")
    return None if problem else h.get("process")


def verdict_of(sb_path, root=ROOT):
    """A storyboard's state: 'approved' / 'revise' / 'escalate' / 'stale', or None.
    - In a season made from a movie script (season_process 3) only a record counts (VP12 approve_storyboard, in
      records.jsonl beside the storyboard); a typed review file is ignored. 'approved' holds only while the file is as
      it was when approved AND its episode has not changed in the script since the revision it was made from (the
      script's revision notes: scriptlib.changed_since) AND the script is locked by its record; otherwise 'stale'.
    - An older storyboard: its review file's verdict; without one, a record."""
    import records as R                      # late: records.py imports this module
    sb_path = Path(sb_path)
    p = H.parse_id(sb_path.name[:-len(".md")])
    if p and season_process(p["series"], root) == 3:
        import scriptlib as SL
        state = R.state(sb_path, SB_APPROVE, root)
        if state != "pass":
            return {"revise": "revise", "fail": "revise", "stale": "stale"}.get(state)
        h, _ = read_header(sb_path)
        s = SL.read_script(p["series"], root)
        made_from = (h or {}).get("script_revision")
        if s is None or s["lock"] != "locked" or not made_from or SL.changed_since(s, made_from, p["ep"]):
            return "stale"
        return "approved"
    r = review_of(sb_path)
    if r:
        return r.get("verdict")
    return {"pass": "approved", "revise": "revise", "fail": "revise"}.get(R.state(sb_path, SB_APPROVE, root))


def once_approved(season_id, ep, root=ROOT):
    """True when a storyboard of this episode has had its pass, whatever changed on it since (verdict_of says how a page stands
    now): it was approved with what the season had then, so nothing that came later is owed for it."""
    import records as R                      # late: records.py imports this module
    folder = Path(root) / "content" / str(season_id) / f"{season_id}e{int(ep):03d}"
    return any(r.get("function") == SB_APPROVE and r.get("verdict") == "pass" for r in R.load(folder))


LOUDEST_RE = re.compile(r"\*\*The loudest moment:?\*\*:?[ \t]*(.*)")


def loudest_moment(sb_path):
    """What a storyboard's sound plan names as its loudest moment (storyboard-short.md §5, "Sound plan"):
    (the sound row's ID | "none" | None, a problem in plain words | None). The line is
        - **The loudest moment:** S9, the goat lands on the tractor. …      or      - **The loudest moment:** none. …
    The first sentence names the row (it may stand in brackets: "the anvil (S31)"; "nothing in this
    episode is loud" reads as none). vcheck.py holds the finished file to it; cuecheck.py shows it."""
    m = LOUDEST_RE.search(Path(sb_path).read_text(encoding="utf-8"))
    if not m:
        return None, 'the sound plan has no line "**The loudest moment:** <a sound row\'s ID, or none>"'
    if m.group(1).lstrip().startswith("<"):
        return None, 'the sound plan\'s "**The loudest moment:**" is still the template\'s text'
    first = re.split(r"(?<=[.;])\s", m.group(1).strip(), maxsplit=1)[0]
    row = re.search(r"\bS\d+\b", first)
    if row:
        return row.group(0), None
    if re.match(r"(none|nothing|no\b)", first, re.I):
        return "none", None
    return None, ('the sound plan\'s "**The loudest moment:**" names no sound row in its first sentence: write the row\'s ID '
                  '(S12), or "none" when nothing in the episode is loud')
