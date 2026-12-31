"""projectlib.py: which project a program is working in, and whether the core is as its version says. A library for
both modules and the main program; the command for a person is src/house.py.

The production house has two kinds of folder, each known by one small file at its top:
    the core        core.json     the programs, the engine, the rule pages, the agent roles, the shared library: one for every
                                  project. version.json beside it holds the number of its version and a hash of every working file.
    a project       series.json   one series (one brand code): its input, its work, its output. It holds no copy of the core: a link
                                  with the same name as in the core stands where the core's folders are named (src, plan/story …).
A folder with neither file is a plain copy (the tests work in such copies): nothing here stops anything there.

What the programs hold with it:
- a program works in the project it was called from (here): the folder it was started through, else the folder one stands in;
- in the core no season is made (guard_id): its input, its script and its videos are in its project;
- in a project only that series' IDs are worked on (guard_id), no file of another series lies there (foreign), and no link leads
  anywhere but to the core (links_out, link_state);
- the core is as its version says (core_state): a core that was changed and has no new version number stops every program of every project.
"""
import datetime
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import ownpython                         # noqa: F401  (first of all: the house's own Python)

CORE = Path(__file__).resolve().parents[2]              # where the programs really are, whatever link one came through
CORE_FILE, SERIES_FILE, VERSION_FILE = "core.json", "series.json", "version.json"
PROJECTS = "projects"                                   # beside the core: one folder for each project
CHARACTER = "input/character.md"                        # the first input of a series: who its main character is, as whoever asks for the series says it
BLANK = re.compile(r"<[^<>\s|!/][^<>\n|]*>")            # a blank of a form that is still to be filled in: <…>
# … and what only looks like one, in somebody's own words: a line break, a word in bold, a picture, an address
NO_BLANK = re.compile(r"</?(?:br|hr|b|i|u|s|em|strong|sub|sup|small|mark)\s*/?>|<(?:a|img)\s+[a-z-]+=[^<>]*>|<[^<>\s]*(?:@|://)[^<>\s]*>", re.I)
NO_ANSWER = re.compile(r"`?\(proposed\)`?|[\s.…?*_\"“”'’`]+", re.I)      # what says nothing: an answer that is only this is none
NOT_UTF8 = "it is not saved as UTF-8, and no program can read it: save it again so (your editor: save as, with the encoding UTF-8)"
# where a series keeps its own pages: (folder, the brand code is the whole name | the start of the name)
OWN_PLACES = (("input", "start"), ("output", "start"), ("components/brands", "whole"), ("components/kits", "start"),
              ("components/stories", "start"), ("components/series", "start"), ("components/settings", "start"), ("content", "start"))
JUNK = ("__pycache__", ".DS_Store")
CODE_RE = re.compile(r"^[a-z]{2,4}$")
SEASON_LIKE = re.compile(r"^([a-z]{2,4})-s[0-9]+(?:e[0-9]+.*)?$")      # a season, an episode, a storyboard, a video
# an ID of a series anywhere in a text or a file name: a season (ab-s03 …) or a story (ab-short1, ab-long1)
ID_IN_TEXT = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]{2,4})-(?:s[0-9]{2}(?![0-9a-df-z])|short[0-9]+|long[0-9]+)", re.I)
LOCAL = (".claude/settings.local.json",)                               # written by a Claude session that works in the folder
ROLES = ".claude/agents"                                               # where a Claude looks for the agent roles, in the folder it is started in
RECORDS = ("plan/records.jsonl",)                                      # written beside a project's logs by the programs
# the house's own book: the owner's words about the house, the decisions, the designs, past cases (plan/conventions.md). It lies in one project, for the
# core can be given to anybody. Its pages may name any series
BOOK = "plan/house"


class ProjectError(Exception):
    pass


def read_json(path):
    try:
        got = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):                         # (not there, no JSON, or saved in another encoding)
        return None
    return got if isinstance(got, dict) else None


def here(called=None):
    """The project a program works in: the nearest folder with a series.json above the program as it was called (projects/<code>/src/… is
    the project's link to the core), else above the folder one stands in. It counts only when its own link leads to these very programs: a
    copy of the programs, made to try something, never works on a real project by standing in it. With neither: the folder of the programs
    itself (the core, or a plain copy)."""
    called = called if called is not None else (sys.argv[0] if sys.argv else "")
    starts = [os.path.abspath(called)] if called and called not in ("-c", "-m") else []
    try:
        stand = os.getcwd()
        shown = os.environ.get("PWD") or stand           # (inside a linked folder the system says where the link leads; the shell knows how one came)
        starts += [shown] * (os.path.realpath(shown) == os.path.realpath(stand)) + [stand]
    except OSError:                                      # (the folder one stands in is gone)
        pass
    for start in starts:
        for folder in [Path(start), *Path(start).parents]:
            if (folder / SERIES_FILE).is_file() and (folder / "src").resolve() == CORE / "src":
                return folder.resolve()
    return CORE


def core_of(root):
    """The core a project works with: where its link src leads; a plain copy is its own."""
    return (Path(root) / "src").resolve().parent


def kind(root):
    """'core', 'series' (a project), or None (a plain copy)."""
    root = Path(root)
    if (root / SERIES_FILE).is_file():
        return "series"
    if (root / CORE_FILE).is_file():
        return "core"
    return None


def marker_problem(root):
    """None, or what is wrong with the files that say what this folder is."""
    root = Path(root)
    has_series, has_core = (root / SERIES_FILE).is_file(), (root / CORE_FILE).is_file()
    if has_series and has_core:
        return (f"this folder holds both {CORE_FILE} and {SERIES_FILE}: it is the core or one project, never both. Remove the one that does "
                f"not belong (git status shows which is new)")
    if has_series:
        mark = read_json(root / SERIES_FILE)
        if not isinstance(mark, dict) or not CODE_RE.match(str(mark.get("brand") or "")):
            return f"{SERIES_FILE} cannot be read, or says no brand code: put it back (git checkout -- {SERIES_FILE})"
        if not (root / "src").is_symlink():
            return (f"{'its folder src is a copy of the programs' if (root / 'src').exists() else 'it has no src'}: a project works with the one core "
                    f"of the house, by a link (python3 <the house>/core/src/house.py links {mark['brand']})")
        name = mark.get("folder") or mark["brand"]       # ("folder": only where a project's folder has another name than its code)
        if root.resolve().parent == house(core_of(root)) / PROJECTS and root.resolve().name != name:
            return (f"{SERIES_FILE} says {'the folder' if mark.get('folder') else 'the brand code'} {name!r}, and its folder is {PROJECTS}/{root.resolve().name}: "
                    f"a project's folder has the name of its code")
    return None


def inside(root, text):
    """The full path of a file a page names. It stays inside the project: no absolute path, no '..', and no link that leads out of it, but
    to the core. (A kit card that says "../<another series>/…" would make a program of one series write another series' register.)"""
    text, root = str(text), Path(root)
    named = Path(text)
    if named.is_absolute() or ".." in named.parts:
        raise ProjectError(f"{text}: a page names a path inside its own project (no '..' and no path from the top of the disk)")
    full = (root / named).resolve()
    if not full.is_relative_to(root.resolve()) and not full.is_relative_to(core_of(root)):
        raise ProjectError(f"{text}: it leads out of this project (a link to another folder)")
    return root / named


def project_of(path):
    """The project a path lies in: the nearest folder above it with a series.json or a core.json, as the path is written (a project's link to
    the core is still that project's name for it), or None. A name the disk cannot hold (too long, a loop of links) lies in no project."""
    try:
        written = Path(os.path.abspath(path))
    except (OSError, ValueError):
        return None
    for folder in [written, *written.parents]:
        if os.path.isfile(folder / SERIES_FILE) or os.path.isfile(folder / CORE_FILE):      # (False, never an error)
            return folder.resolve()
    return None


def series(root):
    """The series.json of a project, or None."""
    return read_json(Path(root) / SERIES_FILE) if kind(root) == "series" else None


def code_of(name):
    """The brand code an ID or a file name starts with: 'ab-s03', 'ab-short1', 'ab-<style>', 'ab-<place>-now.md',
    'ab-s03e001-short-v1' -> 'ab'; 'ab' -> 'ab'."""
    return str(name or "").split(".")[0].split("-")[0]


def sha1(path):
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()


def _matches(path, patterns):
    return any(path == p or path.startswith(p.rstrip("/") + "/") or fnmatch.fnmatch(path, p) for p in patterns)


def plain(text):
    """A page's text without its comments, its fenced blocks and its code spans (their <…> and words are not the page's:
    `components/themes/<theme_id>/theme.md` is a path in general, not a blank to fill)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def blanks(page):
    """The blanks of a form that nobody has filled in yet, each once, in their order; None when there is no such page."""
    page = Path(page)
    return blanks_in(page.read_text(encoding="utf-8")) if page.is_file() else None


def blanks_in(text):
    return list(dict.fromkeys(BLANK.findall(NO_BLANK.sub("", plain(text)))))


def form_lines(text):
    """[(what is asked, the answer)]: the lines of a form's table, `| **The question?** more words | the answer |`, without its head."""
    out = []
    for line in re.sub(r"<!--.*?-->|```.*?```", "", text, flags=re.S).split("\n"):
        if line.strip().startswith("|"):
            first, _, rest = line.strip()[1:].partition("|")
            if first.strip(" :-"):
                out.append((first.strip(), rest.strip().removesuffix("|").strip()))
    return out


def question(cell):
    m = re.search(r"\*\*(.+?)\*\*", cell)
    return (m[1] if m else cell)[:60].strip().rstrip(":")


def first_input(root):
    """How far the first input of a series is filled in, who its main character is (input/character.md): {"open": [what is still to be said], "why": the same in a few
    words}. Still to be said: a blank <…>; a line whose answer was wiped out; and, until the series has its first script, a line of the form that is missing and the words it
    came with (the form may have got a new line since). None for a series that was begun before the page existed (its series.json names no "character")."""
    root = Path(root)
    page = root / CHARACTER
    if not page.is_file():
        return {"open": [CHARACTER], "why": "the page is gone: put it back, with git"} if (series(root) or {}).get("character") else None
    try:
        text = page.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return {"open": [CHARACTER], "why": NOT_UTF8}
    try:
        form = form_lines(starters(core_of(root))[CHARACTER].read_text(encoding="utf-8"))
    except (ProjectError, KeyError):                     # (a plain copy: it has no first pages)
        form = []
    mine = form_lines(text)
    gone = [question(c) for c, _ in form if not any(question(c).lower() in own.lower() for own, _ in mine)]
    other = bool(form) and len(gone) == len(form) <= len(mine)      # written in another language: its lines are counted, not compared
    words = re.search(r"^##\s+The words it came with[^\n]*\n(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    left = blanks_in(text) + [f"{question(c)} (no answer)" for c, a in mine if not NO_ANSWER.sub("", a)]
    if form and not other and not any(root.glob("components/stories/*/*/script.md")):
        left += [f"{q} (the line is missing)" for q in gone] + ([] if words and words[1].strip() else ["The words it came with (nothing stands there)"])
    return {"open": left, "why": f"{len(left)} blank{'' if len(left) == 1 else 's'} left" if left else ""}


def own_place(rel, brand):
    """True when a path lies in one of the series' own places, under its own brand code."""
    parts = str(rel).split("/")
    for folder, how in OWN_PLACES:
        f = folder.split("/")
        if parts[:len(f)] == f and len(parts) > len(f):
            name = parts[len(f)]
            return (name.split(".")[0] if how == "whole" else code_of(name)) == brand and not name.startswith(".")
    return False


def _walk(root, tops=None, into_own=None):
    """(rel, is a folder, is a link) of everything in a project but git's folder and Python's caches. A link is named and not entered.
    `into_own`: the brand whose own places are not entered (they are the series' own, whatever they hold)."""
    root = Path(root)
    for top in tops or sorted(x.name for x in root.iterdir()):
        if top == ".git":
            continue
        first = root / top
        if first.is_symlink() or not first.is_dir():
            if first.exists() or first.is_symlink():
                yield top, first.is_dir(), first.is_symlink()
            continue
        yield top, True, False
        for at, dirs, files in os.walk(first):
            rel_at = os.path.relpath(at, root).replace(os.sep, "/")
            keep = []
            for d in sorted(dirs):
                rel = f"{rel_at}/{d}"
                link = os.path.islink(os.path.join(at, d))
                if d in JUNK:
                    continue
                yield rel, True, link
                if not link and not (into_own and own_place(rel, into_own)):
                    keep.append(d)
            dirs[:] = keep
            for f in sorted(files):
                if f in JUNK:
                    continue
                yield f"{rel_at}/{f}", False, os.path.islink(os.path.join(at, f))


# ---------------------------------------------------------------- the core and its version
def spec(core=CORE):
    """core.json: "files" (what makes a version), "never" (what in them is no part of it), "beside" (what lies in the core and is in no version),
    "links" (what a project has a link to; "called": the ones that have another name here), "start" (the pages a new project begins with), "top" (the start page of the house: its source in the
    core, its name at the top of the house)."""
    got = read_json(Path(core) / CORE_FILE) or {}
    if got.get("type") != "core" or not isinstance(got.get("files"), list):
        raise ProjectError(f"{Path(core) / CORE_FILE}: it is not there, or says no \"files\" (is this the core?)")
    return got


def about(doc):
    """The first paragraph of a program's own text, on one line: what --help says it is."""
    return " ".join((doc or "").strip().split("\n\n")[0].split())


def _never(rel, never):
    parts = rel.split("/")
    return any(part in JUNK for part in parts) or any(
        (n.endswith("/") and (n.rstrip("/") in parts[:-1] or rel.startswith(n))) or rel == n or fnmatch.fnmatch(rel, n)
        for n in never)


def git(root, *args):
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    except OSError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def tracked(core):
    """The core's files that git holds or would hold (not the ignored ones), or None in a copy that is not in git."""
    if git(core, "rev-parse", "--git-dir") is None:
        return None
    r = subprocess.run(["git", "-C", str(core), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True)
    return {x for x in r.stdout.decode("utf-8", "replace").split("\0") if x} if r.returncode == 0 else None


def release(core=CORE, rel=None):
    """{path: file}: the core's working files, as core.json (or `rel`) lists them. In git, only the files git holds: a file git ignores (a test take, a
    scratch video) is no part of a version."""
    core, rel = Path(core), rel or spec(core)
    never, held, out = list(rel.get("never") or []), tracked(core), {}
    for entry in rel["files"]:
        src = core / entry
        for f in sorted(f for f in src.rglob("*") if f.is_file()) if src.is_dir() else [src]:
            path = f.relative_to(core).as_posix()
            if not f.is_file():
                if f != src:                         # it lay in the folder a moment ago: somebody's passing file (Python's own, while it writes one)
                    continue
                raise ProjectError(f"{CORE_FILE}: it names {entry}, which is not in the core")
            if not _never(path, never) and (held is None or path in held):
                out[path] = f
    return out


def version(core=CORE):
    """The version.json of a core ({"version", "date", "note", "files": {path: sha1}}), or {} when it has none yet."""
    got = read_json(Path(core) / VERSION_FILE) or {}
    return got if isinstance(got.get("files"), dict) and got.get("version") else {}


def core_state(core=CORE):
    """[(path, 'changed' | 'missing' | 'added')]: where the core is not as its version says. Empty: it is. 'added': a file beside the programs
    or the agent roles that the version does not know (a file dropped there would run in a program's place)."""
    core, have = Path(core), version(core).get("files") or {}
    out = []
    for path, was in sorted(have.items()):
        f = core / path
        if not f.is_file():
            out.append((path, "missing"))
        elif sha1(f) != was:
            out.append((path, "changed"))
    never = list((read_json(core / CORE_FILE) or {}).get("never") or [])
    for top in ("src", source(ROLES, core).name):
        for at, dirs, files in os.walk(core / top):
            rel_at = os.path.relpath(at, core).replace(os.sep, "/")
            dirs[:] = sorted(d for d in dirs if d not in JUNK and not _never(f"{rel_at}/{d}/x", never))
            out += [(f"{rel_at}/{f}", "added") for f in sorted(files)
                    if f"{rel_at}/{f}" not in have and f"{rel_at}/{f}" not in LOCAL and not _never(f"{rel_at}/{f}", never) and not f.endswith(".pyc")]
    return out


def nobodys(core=CORE):
    """[path]: files in the core that core.json names nowhere: they are no working file, no test, and not the page for who changes the core."""
    core, rel, held = Path(core), spec(core), tracked(core)
    if held is None:                                      # (a copy that is in no git: everything that lies there)
        held = {p for p, is_dir, link in _walk(core) if not is_dir}
    beside = [*(rel.get("never") or []), *(rel.get("beside") or []), *LOCAL, VERSION_FILE, SERIES_FILE]          # (a series.json: marker_problem says it)
    working = release(core)
    return [p for p in sorted(held) if p not in working and (core / p).is_file() and not _never(p, beside) and not p.endswith(".pyc")]


def strays(core=CORE):
    """[path]: files that lie in the core and are in no version of it: written there by mistake, through a project's link (plan/production/… in a project
    IS the core's folder), or a page about the house, which belongs into the house's own book. They stop no program; `house.py verify` names them."""
    have = version(core).get("files") or {}
    odd = {p for p, _ in core_state(core)} if have else set()
    try:
        return sorted({p for p in release(core) if p not in have and p not in odd} | set(nobodys(core))) if have else []
    except ProjectError:                                  # a whole folder of the core is gone: its files are named as missing already
        return []


CHECKING = "CORE_BEING_CHECKED"                          # set by house.py release for the programs it starts, and by nobody else


def state_hash(core=CORE):
    """One hash of the core's working files as they are on the disk now."""
    return hashlib.sha1("".join(f"{p} {sha1(f)}\n" for p, f in sorted(release(core).items())).encode()).hexdigest()


def core_problem(core=CORE):
    """None, or why no program may run with this core now (the core is changed with every Claude stopped, and gets a new number).
    The checks of a core that is to get its number run with it before it has one: house.py release says so (CHECKING), for this very state."""
    core = Path(core)
    if os.environ.get(CHECKING) and os.environ[CHECKING] == state_hash(core):
        return None
    if not version(core):
        return f"the core has no version ({core / VERSION_FILE}): it is being made or mended. Wait until it has one"
    odd = core_state(core)
    if not odd:
        return None
    return (f"the core was changed after its version {version(core)['version']} was given: " + ", ".join(f"{p} ({how})" for p, how in odd[:5])
            + (f" and {len(odd) - 5} more" if len(odd) > 5 else "") + ". Either it is being updated: wait until it has its new version. Or somebody changed it "
            f"by mistake: tell the owner; the file is put back with git -C {core} checkout -- <file>")


def write_version(core, number, note, today=None):
    """version.json of a core as it is on the disk now."""
    got = {"what": "the version of the core, and a hash of every working file: written only by src/house.py release", "version": number,
           "date": today or datetime.date.today().isoformat(), "note": note, "files": {p: sha1(f) for p, f in sorted(release(core).items())}}
    (Path(core) / VERSION_FILE).write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return got


# ---------------------------------------------------------------- the links of a project
def links(core=CORE):
    """The names a project has a link for: each leads to the file or folder of the same name in the core (source: or of the name it is called there)."""
    return list(spec(core).get("links") or [])


def source(name, core=CORE):
    """The file or folder of the core that the link of this name leads to. The agent roles: Claude looks for them in .claude/agents of the folder it is
    started in. Such a folder is a person's own, and the house can be given to anybody: here they lie in agents/ (core.json "called")."""
    return Path(core) / ((read_json(Path(core) / CORE_FILE) or {}).get("called") or {}).get(name, name)


def link_state(root):
    """[(name, 'missing' | 'a file of its own in the place of the link' | 'leads somewhere else')] of a project's links to the core."""
    root, core, out = Path(root), core_of(root), []
    for name in links(core):
        at = root / name
        if not at.is_symlink():
            out.append((name, "a file of its own in the place of the link" if at.exists() else "missing"))
        elif at.resolve() != source(name, core).resolve():
            out.append((name, "leads somewhere else"))
    return out


def make_links(root, core=CORE):
    """Make the links a project lacks, and mend one that leads somewhere else. A file or a folder of its own is never replaced (ProjectError)."""
    root, made = Path(root), []
    real = [name for name in links(core) if (root / name).exists() and not (root / name).is_symlink()]
    if real:
        raise ProjectError(f"{', '.join(real)}: the project holds files of its own where a link to the core belongs. Put them aside first")
    for name in links(core):
        at = root / name
        if at.is_symlink() and at.resolve() == source(name, core).resolve():
            continue
        at.parent.mkdir(parents=True, exist_ok=True)
        at.unlink(missing_ok=True)
        os.symlink(os.path.relpath(source(name, core), at.parent.resolve()), at)
        made.append(name)
    return made


# ---------------------------------------------------------------- what lies in a project
def starters(core=CORE):
    """{path: file in the core}: the pages a new project starts with and then owns, their {{blanks}} still open. The core's own lessons and its
    register of tool limits are records of earlier work: they stay in the core, and a project begins with empty ones. (A name that begins with dot- here
    begins with a point there: dot-claude/ is the project's .claude/.)"""
    core = Path(core)
    start, out = core / (spec(core).get("start") or "-"), {}
    if start.is_dir():
        for f in sorted(start.rglob("*")):
            if f.is_file() and not any(part in JUNK for part in f.parts):
                out[re.sub(r"(^|/)dot-", r"\1.", f.relative_to(start).as_posix())] = f
    return out


def own_pages(root):
    """The pages a project owns outside its own places: its first pages, its logs and their records."""
    return set(starters(core_of(root))) | set(RECORDS) | set(LOCAL) | {SERIES_FILE}


def added(root):
    """[path]: files in a project that are none of its own: not in one of its own places, not one of its first pages or logs, not named in
    series.json "own_files", and no link (links are looked at by link_state and links_out)."""
    root = Path(root)
    mark = series(root) or {}
    brand, allowed, own = mark.get("brand"), own_pages(root), list(mark.get("own_files") or [])
    return [rel for rel, is_dir, link in _walk(root, into_own=brand)
            if not is_dir and not link and rel not in allowed and not own_place(rel, brand) and not _matches(rel, (*own, BOOK))]


def foreign(root, deep=True):
    """[path]: pages or videos of another series that lie in a project. Always: what lies at the top of the series' own places under another
    code. `deep`: also a file or folder anywhere whose name carries an ID of another series, and a setting whose header names another brand."""
    root, mark = Path(root), series(root)
    if not mark:
        return []
    brand, out, kept = mark.get("brand"), [], own_pages(root)
    for folder, how in OWN_PLACES:
        base = root / folder
        for f in sorted(base.iterdir()) if base.is_dir() else []:
            code = f.name.split(".")[0] if how == "whole" else code_of(f.name)
            if f.name not in JUNK and (code != brand or f.name.startswith(".")) and f.relative_to(root).as_posix() not in kept:
                out.append(f.relative_to(root).as_posix())
    if deep:
        for rel, is_dir, link in _walk(root):
            if link or rel in kept or rel in out or rel.startswith(BOOK + "/"):
                continue
            m = ID_IN_TEXT.search(rel.rsplit("/", 1)[-1])
            if m and m.group(1).lower() != brand and not any(rel.startswith(o + "/") for o in out):
                out.append(rel)
        for f in sorted((root / "components/settings").glob(f"{brand}-*.md")):
            m = re.search(r'"brand"\s*:\s*"([^"]*)"', f.read_text(encoding="utf-8", errors="replace"))
            if m and m.group(1) != brand:
                out.append(f"{f.relative_to(root)} (its header says the brand {m.group(1)!r})")
    return out


def links_out(root, deep=True):
    """[path]: links in a project that lead out of it, and are none of its links to the core. A link is how one project would reach into another
    without any name giving it away. `deep`=False: only the top of the series' own places (the door)."""
    root, core, out = Path(root), core_of(root), []
    top, known = root.resolve(), set(links(core))

    def leaves(rel):
        if rel in known:
            return False                                 # (where it leads is link_state's to say)
        try:
            return not (root / rel).resolve().is_relative_to(top)
        except (OSError, RuntimeError):                  # (a loop of links)
            return True
    if deep:
        return [rel for rel, _, link in _walk(root) if link and leaves(rel)]
    for folder in sorted({f for f, _ in OWN_PLACES} | {"components", "content", "plan"}):
        base = root / folder
        if base.is_symlink() and leaves(folder):
            out.append(folder)
        for f in sorted(base.iterdir()) if base.is_dir() and not base.is_symlink() else []:
            if f.is_symlink() and leaves(f"{folder}/{f.name}"):
                out.append(f"{folder}/{f.name}")
    return out


def guard_id(root, any_id):
    """None, or why this ID may not be worked on in this project."""
    k = kind(root)
    if k == "core":
        return (f"this folder is the core: it holds no project. {any_id} is made in its project's folder, projects/{code_of(any_id)} beside the core: "
                f"start there (python3 src/house.py list shows every project)")
    if k == "series":
        brand = (series(root) or {}).get("brand")
        if code_of(any_id) != brand:
            return (f"this project is the series {brand!r}: {any_id} belongs to the series {code_of(any_id)!r}, which has its own project "
                    f"(python3 src/house.py list shows every project)")
    return None


def problems(root, deep=False):
    """[(what, path)] of a project: links to the core that are missing or wrong, files of another series, links that lead out; `deep`: also
    files that are none of its own. Empty in the core and in a plain copy. The door calls it with deep=False at every program's start;
    `house.py verify` looks everywhere."""
    if kind(root) != "series":
        return []
    return ([(how, p) for p, how in link_state(root)] + ([("not one of this project's own files", p) for p in added(root)] if deep else [])
            + [("another series", p) for p in foreign(root, deep)] + [("a link out of the project", p) for p in links_out(root, deep)])


# ---------------------------------------------------------------- the door of every program
CODE_FLAGS = ("--brand", "--kit")


def _arg_problem(root, argv, k):
    """None, or why one of the arguments may not be worked on here: it names an ID of another series (anywhere in it, also
    in a sentence, in any case), a brand or a kit of another series, or it is a path that lies in another project."""
    brand = (series(root) or {}).get("brand") if k == "series" else None
    top = Path(root).resolve()
    args = [str(a) for a in argv]
    for i, arg in enumerate(args):
        for m in ID_IN_TEXT.finditer(arg):
            why = guard_id(root, m.group(0).lower())
            if why:
                return why
        flag, _, value = arg.partition("=")
        if flag in CODE_FLAGS and not value and i + 1 < len(args) and not args[i + 1].startswith("-"):
            value = args[i + 1]                          # (a bare --kit before another flag is the engine's own page, no series)
        if flag in CODE_FLAGS and value and k == "series" and code_of(value) != brand:
            return (f"this project is the series {brand!r}: {flag} {value} names the series {code_of(value)!r}, which has its "
                    f"own project")
        value = arg.split("=", 1)[-1]
        if "/" in value or value.startswith(".."):
            other = project_of(value if os.path.isabs(value) else os.path.join(os.getcwd(), value))
            if other is not None and other != top:
                return f"{value} lies in another project, or in the core ({other}): a program works on the files of its own project only"
    return None


def door(root, argv, script=None):
    """None, or why the running program may not go on. Called by src/common/prodlib.py when a program starts, so no program needs its own check.
    It stops on: a folder whose markers are wrong; an argument that names a season, a story, a brand, a kit or a path of another series (in
    the core: of any series); a core that is not as its version says; a link of the project that is missing or wrong; a file of another
    series; a link that leads out of the project. (`script` is not used: the door holds whatever started the program, also `python3 -c`.)"""
    root = Path(root)
    why = marker_problem(root)
    if why:
        return why
    k = kind(root)
    if k is None:
        return None
    why = _arg_problem(root, argv, k)
    if why or k == "core":                               # (in the core nothing else stops a program: it is where it is mended)
        return why
    why = core_problem(core_of(root))
    if why:
        return why
    bad = problems(root)
    if bad:
        how, path = bad[0]
        return (f"{path}: {how}" + (f" (and {len(bad) - 1} more)" if len(bad) > 1 else "") + ". A project holds the links to the core and the files of its "
                "own series, nothing else (python3 src/house.py verify; a missing link: python3 src/house.py links)")
    return None


# ---------------------------------------------------------------- the projects of the house
def house(core=CORE):
    """The folder of the production house: the one the core lies in."""
    return Path(core).resolve().parent


def projects(core=CORE):
    """{code: folder}: every project of the house, by its series.json. A folder without one is no project (house.py list names it)."""
    base = house(core) / PROJECTS
    return {str((read_json(f / SERIES_FILE) or {}).get("brand") or f.name): f for f in sorted(base.iterdir()) if (f / SERIES_FILE).is_file()} if base.is_dir() else {}


def series_in_core(core=CORE):
    """[path]: pages or videos of a series that lie in the core (it holds none)."""
    core, out = Path(core), []
    for folder, _ in OWN_PLACES:
        if folder == "components/settings":
            continue                                     # a setting with no brand line is shared: read by the order check
        base = core / folder
        out += [f.relative_to(core).as_posix() for f in sorted(base.iterdir()) if f.name not in JUNK and not f.name.startswith(".") and f.name != "README.md"] if base.is_dir() else []
    return out


def fill(text, values):
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", str(value))
    return text


def start_project(dest, brand, name, core=CORE, today=None):
    """A new project's links, its series.json and its first pages. Never writes over a file that is there. ("character" in series.json: this series was begun with the
    page that says who its main character is; an older one has none.)"""
    dest, core = Path(dest).resolve(), Path(core).resolve()
    day = today or datetime.date.today().isoformat()
    make_links(dest, core)
    (dest / SERIES_FILE).write_text(json.dumps({"type": "series", "brand": brand, "name": name, "character": CHARACTER, "made": day, "core": os.path.relpath(core, dest),
                                                "made_with": version(core).get("version"), "own_files": ["ref/"]}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    values, made = {"code": brand, "name": name, "date": day, "version": version(core).get("version") or "none yet"}, []
    for path, src in sorted(starters(core).items()):
        target = dest / fill(path, values)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(fill(src.read_text(encoding="utf-8"), values), encoding="utf-8", newline="\n")
            made.append(target.relative_to(dest).as_posix())
    for folder in ("input", "output", "content", "ref"):
        (dest / folder).mkdir(exist_ok=True)
    return made
