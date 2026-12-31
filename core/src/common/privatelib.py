"""privatelib.py: what may not stand in the part of the house that can be given to anybody. A library; the command for a person is
src/house.py (verify, in the core, and release).

The core and the few pages at the top of the house can be given to anybody; the house's git holds these (and the tests with their sample series, where a
house has them), and nothing else: all of it is SHARED here. Every other project is somebody's own. Nothing of it may stand in a shared file: not its code, its name, a title, an element of its story, a function of its
drawing kit, one of its sounds, a caption of its films, and no copy of one of its files. Nobody can remember all these words, so they are read from the projects themselves (words), and
looked for in every shared file (search).

A project says two more things in its series.json:
    "private_words": ["…"]      other words that may never stand in a shared file (a nickname, a place, a person)
    "public_words":  ["…"]      words of its own that are ordinary ones and may (its code is a word of the language, a title is a saying)
"""
import json
import os
import re
import subprocess
from pathlib import Path

import projectlib as PL

EXAMPLE = f"{PL.PROJECTS}/example"                       # the sample series of the tests, where a house has one. The .gitignore at the top of the house says the same
FOLDERS_PAGE = f"{PL.PROJECTS}/README.md"                # what the folder of the projects is for
TEXT = (".md", ".py", ".js", ".mjs", ".json", ".jsonl", ".html", ".css", ".sh", ".txt", ".ass", ".toml", ".yml", ".yaml", "")
TOP_LEVEL = re.compile(r"^(?:(?:async )?(?:function\*?|const|let|var) +|[ \t]*(?:window|globalThis)\.(?=[\w$]+ *=[^=]))([A-Za-z_$][\w$]*)", re.M)
HEADER = re.compile(r"^```json\n(.*?)\n```", re.M | re.S)
A_ROW = re.compile(r"^\| *`?([a-z0-9]+(?:-[a-z0-9]+)+)`? *\|", re.M)
EPISODE = re.compile(r"^#+ Episode [0-9]+: *(.+?) *$", re.M)
A_SOUND = re.compile(r"^ *def ([A-Za-z]\w*_\w+)", re.M)
A_TAG, A_BREAK = re.compile(r"\{[^}]*\}"), re.compile(r"\\[Nn]")                          # in a caption file: {\an8}, \N
BETWEEN = r"(?:\s|\\[Nnh]|\{[^{}]*\}|/)+"                                               # what may stand between two words of a caption wherever it is quoted


def is_shared(root, core=PL.CORE):
    return Path(root).resolve() == (PL.house(core) / EXAMPLE).resolve()


def private_projects(core=PL.CORE):
    """{code: folder}: every project of the house that is somebody's own."""
    return {code: root for code, root in PL.projects(core).items() if not is_shared(root, core)}


# ---------------------------------------------------------------- what is shared
def names(core=PL.CORE):
    """[path from the top of the house]: all that would go out with the house. In git: what its git holds or would hold. Else (a copy, a test): the
    files at the top, the core and the sample series."""
    top = PL.house(core)
    if PL.git(top, "rev-parse", "--show-toplevel") == str(top):
        r = subprocess.run(["git", "-C", str(top), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True, check=True)
        return sorted({x.rstrip("/") for x in r.stdout.decode("utf-8", "replace").split("\0") if x})
    out = [f.name for f in sorted(top.iterdir()) if f.is_file()] + [FOLDERS_PAGE]
    for folder in (Path(core).name, EXAMPLE):
        for at, dirs, files in os.walk(top / folder):
            dirs[:] = sorted(d for d in dirs if d not in (*PL.JUNK, ".git", "node_modules", "out") and not d.startswith(".venv"))
            out += [os.path.relpath(os.path.join(at, f), top).replace(os.sep, "/") for f in sorted(files) if f not in PL.JUNK]
    return out


def shared(core=PL.CORE):
    """{path from the top of the house: file}: the files among them (a link, and a project that has a git of its own, go out by their names only)."""
    top = PL.house(core)
    return {name: top / name for name in names(core) if (top / name).is_file() and not (top / name).is_symlink()}


def _text(f):
    if f.suffix not in TEXT:
        return None
    try:
        return f.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


# ---------------------------------------------------------------- what is private
def kit_calls(folder):
    """The names a folder of drawing code defines at its top level."""
    return {n for f in sorted(Path(folder).rglob("*.js")) if "node_modules" not in f.parts for n in TOP_LEVEL.findall(f.read_text(encoding="utf-8", errors="replace"))}


def sounds(folder):
    """The names a folder of kits gives its sounds: the functions of their palettes (a name of one word, `thump`, is a word)."""
    return {n for f in sorted(Path(folder).rglob("sound/*.py")) for n in A_SOUND.findall(f.read_text(encoding="utf-8", errors="replace"))}


def captions(root):
    """What the films of a project say on the screen: each caption as one line, without its tags."""
    out = {}
    for f in sorted(f for folder in ("content", "ref") for f in (Path(root) / folder).rglob("*.ass")):
        for row in f.read_text(encoding="utf-8", errors="replace").splitlines():
            if row.startswith("Dialogue:") and row.count(",") > 8:
                out.setdefault(" ".join(A_TAG.sub("", A_BREAK.sub(" ", row.split(",", 9)[9])).split()))
    return list(out)


def _header(text):
    m = HEADER.search(text)
    try:
        got = json.loads(m.group(1)) if m else {}
    except json.JSONDecodeError:
        return {}
    return got if isinstance(got, dict) else {}


def _given_sounds(root, core):
    """The names of sounds that are nobody's: the engine's, those its page for a new palette gives as examples (palettelib.py), those of the starting
    kits, and the sample series'."""
    core = Path(core)
    engine = {n for f in sorted((core / "src/anim/audio").glob("*.py"))
              for n in (re.compile(r"\b[A-Za-z]\w*_\w+") if f.name == "palettelib.py" else A_SOUND).findall(f.read_text(encoding="utf-8", errors="replace"))}
    return engine | sounds(core / "components") | (set() if is_shared(root, core) else sounds(PL.house(core) / EXAMPLE / "components/brands"))


def words(root, core=PL.CORE):
    """{word: what it is}: the words that give a project away, read from its own pages: its code and its names, the titles of its stories, seasons
    and episodes, the elements of its story, the functions of its drawing kit, its sounds, the captions of its films, and what its series.json calls
    private. A word that is one plain word of the language counts only in quotes (a title), or not at all (an element); so does a caption of three
    words, and a shorter one tells nothing."""
    root, mark = Path(root), PL.series(root) or {}
    code, out = str(mark.get("brand") or ""), {}
    if not code:
        return out

    def add(word, what):
        word = " ".join(str(word or "").split())
        if word:
            out.setdefault(word, what)

    def pages(*folders):
        for folder in folders:
            yield from sorted((root / folder).rglob("*.md"))
    add(code, "its code")
    brand = {}
    for f in pages(f"components/brands/{code}"):
        got = _header(f.read_text(encoding="utf-8", errors="replace"))
        if got.get("type") == "brand":
            brand = got
    for name in (mark.get("name"), brand.get("name"), brand.get("display_name"), brand.get("main_character")):
        for part in re.split(r"[()/]", str(name or "")):
            add(part, "its name")
    for f in pages("components/stories", "components/series"):
        text = f.read_text(encoding="utf-8", errors="replace")
        for title in [_header(text).get("title"), *EPISODE.findall(text)]:
            title = str(title or "").strip().strip('"')
            add(title if " " in title or not title.isascii() else f'"{title}"' if title else "", "a title")
    for f in pages(f"components/brands/{code}"):
        if f.name == "elements.md":
            for element in A_ROW.findall(f.read_text(encoding="utf-8", errors="replace")):
                add(element, "an element of its story")
    known = kit_calls(Path(core) / "src/anim") | (set() if is_shared(root, core) else kit_calls(PL.house(core) / EXAMPLE / "components/brands"))
    for name in sorted(kit_calls(root / "components/brands") - known):
        if len(name) > 5 and re.search(r"[a-z0-9][A-Z]", name):              # (`paint` is a word; `heroFront` is a name)
            add(name, "a function of its drawing kit")
    for name in sorted(sounds(root / "components/brands") - _given_sounds(root, core)):
        add(name, "one of its sounds")
    for line in captions(root):
        n = len(line.split()) if line.isascii() else len(line) // 3                                   # (a script without spaces between its words)
        if n >= 3:
            add(f'"{line}"' if n == 3 else line, "a caption of its films")
    for word in mark.get("private_words") or []:
        out[" ".join(str(word).split())] = "a private word"
    for word in mark.get("public_words") or []:
        out.pop(" ".join(str(word).split()), None)
    return out


def _finder(word, what):
    """How a word is looked for: as a whole one. The code also at the start of an ID and in any case (AB-S03); a script without spaces between its
    words has no whole ones."""
    if what.startswith("a caption"):                     # as a page quotes it: with tags, a line break or a slash between its words
        bare = word.strip('"')
        edge = (r"(?<![\w-])", r"(?![\w-])") if bare.isascii() else ("", "")
        return re.compile(('"' if bare != word else edge[0]) + BETWEEN.join(map(re.escape, bare.split())) + ('"' if bare != word else edge[1]))
    if not word.isascii():
        return re.compile(re.escape(word))
    if what == "its code":
        return re.compile(rf"(?<![A-Za-z0-9])(?:{re.escape(word)}(?![A-Za-z0-9])|(?i:{re.escape(word)}-(?:s|short|long)[0-9]))")
    head, tail = r"(?<![\w-])" if word[0].isalnum() else "", r"(?![\w-])" if word[-1].isalnum() else ""
    return re.compile(head + re.escape(word) + tail)


def search(texts, what_of):
    """[(name of the text, line, word, what it is)]: where the words stand in {name: text}."""
    everything, out = "\n".join(texts.values()), []
    low, whole = everything.lower(), set(re.findall(r"[\w$-]+", everything))
    there = {w: _finder(w, k) for w, k in what_of.items()                        # (most words are nowhere: only the others are looked for page by page)
             if (max(w.strip('"').split(), key=len) in everything if k.startswith("a caption") else w.lower() in low if k == "its code" else w in whole if w.isascii() and re.fullmatch(r"[\w$-]+", w) else w and w in everything)}
    for name, text in texts.items():
        small = text.lower()
        for word, rx in there.items():
            if what_of[word].startswith("a caption") or word in text or word.lower() in small:
                out += [(name, text.count("\n", 0, m.start()) + 1, word, what_of[word]) for m in rx.finditer(text)]
    return sorted(out)


def gave(core=PL.CORE):
    """The number (sha1) of every file that a version of the core held. A project has the first pages and the fonts of the version it was begun with, and
    so has the sample series: they stay the core's when a later version gives others. (A house without its git knows only the version it has.)"""
    out = set((PL.version(core).get("files") or {}).values())
    for tag in (PL.git(core, "tag", "--list", "core-v*") or "").split():
        try:
            out.update((json.loads(PL.git(core, "show", f"{tag}:./{PL.VERSION_FILE}") or "{}").get("files") or {}).values())
        except ValueError:
            continue
    return out


def copies(files, root, core=PL.CORE):
    """[(shared path, path in the project)]: shared files that are, byte for byte, a file of a project. Not what the core gave the project (its first
    pages, the fonts of its kit), in this version or in an older one."""
    root, sizes, out, given = Path(root), {}, [], gave(core)
    own = [f for folder in ("components", "input", "output", "plan", "ref") for f in (root / folder).rglob("*") if f.is_file() and not f.is_symlink()]
    for f in own:
        if f.stat().st_size > 64 and "node_modules" not in f.parts:                          # (an empty page or a mark is nobody's)
            sizes.setdefault(f.stat().st_size, []).append(f)
    hashes = {}
    for name, f in files.items():
        for other in sizes.get(f.stat().st_size, ()):
            for x in (f, other):
                if x not in hashes:
                    hashes[x] = PL.sha1(x)
            if hashes[f] == hashes[other] and hashes[f] not in given:
                out.append((name, other.relative_to(root).as_posix()))
                break
    return out


def of_this_computer(core=PL.CORE):
    """{word: what it is}: the folder of the house and the home of the person: a path of one computer leads nobody anywhere, and tells whose it is."""
    out = {str(PL.house(core)): "a path of this computer"}
    home = str(Path.home())
    if len(home) > 5:                                    # (/root is everybody's)
        out[home + "/"] = "a path of this computer"
    return out


# ---------------------------------------------------------------- the check
def look(core=PL.CORE, more=None):
    """[(where, what is wrong)]: everything private in what the house shares, and in `more` ({name: text}: a version's note, the words of the commits)."""
    files, out = shared(core), []
    texts = {name: t for name, t in ((n, _text(f)) for n, f in files.items()) if t is not None}
    texts.update(more or {})
    for name in names(core):
        if name.startswith(PL.PROJECTS + "/") and name != FOLDERS_PAGE and not name.startswith(EXAMPLE + "/"):
            out.append((name, "a file of a project that is somebody's own, in the house's git"))
    what_of = {}
    for code, root in private_projects(core).items():
        for word, what in words(root, core).items():
            what_of.setdefault(word, f"{what} (the project {code})" if what != "its code" else "its code")
        out += [(name, f"the very file {other} of the project {code}") for name, other in copies(files, root, core)]
    what_of.update({w: k for w, k in of_this_computer(core).items() if w not in what_of})
    out += [(f"{name}:{line}", f"{word!r}, {what if what != 'its code' else f'the code of the project {word}'}") for name, line, word, what in search(texts, what_of)]
    return out


def ordinary(root, core=PL.CORE):
    """[word]: the words of a new project (its code, its name) that the shared files hold already: they were there before it, and tell nothing of it."""
    files = shared(core)
    texts = {name: t for name, t in ((n, _text(f)) for n, f in files.items()) if t is not None}
    return sorted({word for _, _, word, _ in search(texts, words(root, core))})
