#!/usr/bin/env python3
"""desk.py: a lot's own desk: the drawing files it changes, until they go into the kit all together. (VP5, VP6)

usage: python3 src/prod/desk.py <season_id> <lot>                    what lies on the desk
       python3 src/prod/desk.py <season_id> <lot> --take <file> …    copy these files of the kit onto the desk (again: what
                                                                     others changed in them since then is merged in)
       python3 src/prod/desk.py <season_id> <lot> --hand-in          put the desk's files into the kit, all together

The kit is one live copy: every builder, every look and every check draws from it. While one file of it is half changed
nothing draws for anybody, and a check that runs meanwhile sees two states of it. So while several lots are built, nobody
works in the kit's folder. A lot has a desk, content/<season_id>/build/<lot>/checks/desk/ (on the disk, not in git). A file
it changes is taken there, a new file is written there, and the lot draws and checks with the desk's files laid over the
kit's:
    python3 src/prod/render.py --desk=<season_id>/<lot> --brand=… --loop=… --out=…
    python3 src/prod/rigcheck.py … --desk <season_id>/<lot>        kitcheck.py and herocheck.py: --desk
    python3 src/prod/filmcheck.py --brand … --loop … --out … --desk <season_id>/<lot>
Such a program works on a copy of the kit made when it starts (in the computer's temp folder, gone when the program ends):
nobody sees the lot's half-changed file, and nobody else's change comes in while it draws. A file that was taken and not changed
does nothing: the kit's own is drawn, as it is now (a file taken only to be read must not hide what its lot hands in later).
And when the lot put a file of its own into the list in brand.js, and others handed in files of theirs since, the desk draws with
both: the list is the kit's as it is now, with this lot's own names in it, as the hand-in will write it.
Without --desk the three checks draw from such a copy too, of the kit as it stands: a hand-in meanwhile is nothing to them.
A lot's own scratch (roughs, a page of tries) is a file of the desk whose name ends with lab.js (<lot>-lab.js): the desk draws
with it, without a line in brand.js, and it never goes into the kit.

Handing in, in this order. If a step fails, nothing goes into the kit and the desk stays. **Nobody waits while the files are
tried:** steps 3 and 4 draw from a copy, and only steps 1, 2 and 5 hold the kit's folder, a second each. When another lot handed in
meanwhile, all of it is done once more with its files. What is new then is only the two lots together: step 4 draws the loops of
their files and yours, at AGAIN places each (all the loops when you both changed one file, brand.js left out). That time the others
wait: so it is short, and it stands in the quick line at the graphics card, not behind everybody's long jobs. What goes into the
kit is what was tried: the lot may go on drawing on its desk meanwhile, and a file it changed stays there, to be handed in the next time:
    1. a file that somebody else changed since it was taken: both changes are merged (git merge-file). Every lot adds its
       file to one line, the list of files in brand.js: that list is merged name by name. Where both only put something in
       at the same place, both are in, theirs first. Where both changed the same lines, these are merged word by word (a line of
       a kit runs to thousands of characters, and two lots seldom mean the same words of it): both changes are in, and the line is
       named, to be looked at. Where they changed the same words too, or words that touch, the desk's file gets the usual
       marks (<<<<<<< ======= >>>>>>>) for the lot to settle, and its own version lies beside it as <file>.mine
    2. a function or a constant that these files gave to everybody and no longer give is used by nobody: no other file of
       the kit, no scene of a video (a long one's parts too), no film's layout; and no name stands twice in the kit and the
       engine, nor a loop's: the files are loaded one after the other, and of two functions of one name the later one is
       everybody's, without a word
    3. the kit loads with the desk's files, and every one of them is loaded (a file that brand.js does not list is not), and so
       is every file that was loaded before; and every thing and character is still known by its name (BRAND.actors): a lot
       adds its functions to a list that is there, it never writes the list anew
    4. every loop of the kit draws, in PAGES browsers: those of your files at up to MOMENTS places of their length, all the
       others at up to OTHERS: a name that is missing inside a function shows only when it is drawn, `node --check` does not
       find it. A loop that does not draw with the kit as it is either is told, and stops nobody. It is a sample: eight places a
       loop run about 85 of 100 functions that a picture of every second would, and more places cost everybody minutes. A name that is gone is
       found in the text of all files (step 2); what the lot itself changed is drawn by its own checks; whether the others'
       pictures are the same is rigcheck.py's question
    5. all the files go into the kit in one go, the desk is empty, and content/<season_id>/build/<lot>/handed-in.json says
       when (a sheet of the season's meeting has to be newer than a lot's first hand-in: lots.py). hand-ins.jsonl beside the
       lots' folders lists every hand-in, in order: from which state of the kit to which, and with which files
A check that was made on the desk holds after that, when nobody else handed in since it ran: it names the state of the kit
that it measured (rig_sha1), and that is the state the kit is in now. The program says which reports hold. A check made of the
kit after the hand-in counts for the lot's pass until a file this lot has made is handed in again, by it or by another lot
(lots.py, too_old; the list of files, brand.js, is nobody's).

Output: OK / WARN / ERROR / next: lines, then JSON: {"errors": n, …}. Exit 0 when errors is 0.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import atexit                            # noqa: E402
import contextlib                        # noqa: E402
import datetime                          # noqa: E402
import fcntl                             # noqa: E402
import json                              # noqa: E402
import os                                # noqa: E402
import re                                # noqa: E402
import shutil                            # noqa: E402
import signal                            # noqa: E402
import subprocess                        # noqa: E402
import tempfile                          # noqa: E402
import threading                         # noqa: E402
from concurrent.futures import ThreadPoolExecutor        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import kitcheck                          # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import prodlib as P                      # noqa: E402
import renderlib as RL                   # noqa: E402

TAKEN = ".taken"                         # on the desk: each file as the kit had it when it was taken
MOMENTS = 8                              # pictures of a loop of the handed-in files, at most (one for each second of a short one)
OTHERS = 3                               # and of every other loop of the kit: more places cost everybody minutes
AGAIN = 2                                # and of all when the files are tried a second time, because another lot handed in meanwhile
PAGES = 3                                # the loops are shared out to so many browsers at once
LOOP = re.compile(r"^[ \t]*LOOPS\.(\w+)[ \t]*=(?!=)", re.M)
GIVES = re.compile(r"^(?:async +)?(?:function\*?|const|let|var|class) +([\w$]+)", re.M)       # what a file gives to everybody: its outermost names
REPORTS = {"check": "rigcheck.py", "handles": "kitcheck.py", "hero": "herocheck.py"}
LAB = re.compile(r"(?:^|[-_])lab\.js$")                       # a lot's scratch: drawn from its desk, never handed in
LIST = re.compile(r"(\bfiles\s*:\s*\[)([^\]]*)(\])")        # brand.js: the drawing files, in the order they are loaded
LISTED = re.compile(r"""(['"])([\w.-]+\.js)\1""")
WORDS = re.compile(r"\w+|\s+|[^\w\s]")              # what a line is merged by, when both changed it
HUNK = re.compile(r"^<{7} [^\n]*\n(.*?)^\|{7} [^\n]*\n(.*?)^={7}\n(.*?)^>{7} [^\n]*\n", re.M | re.S)
NAMED = re.compile(r"^\s*(?:(?:async\s+)?(?:function\*?|const|let|var|class)\s+([\w$]+)|([\w$.'\"-]+)\s*(?::|=(?!=))|(?!(?:if|for|while|switch|catch)\b)([\w$]+)\s*\([^)]*\)\s*\{)", re.M)
DRAW = """(async () => { const only = %s, loops = {}; for (const [k, name] of Object.keys(LOOPS).entries()) { if (only ? !only.includes(name) : k %% %d !== %d) continue;
window.LOOP = LOOPS[name]; loops[name] = null; let t = 0; try { const len = LOOPS[name].len || 4, n = Math.min(%s.includes(name) ? %d : %d, Math.ceil(len));
for (let i = 0; i < n; i++) { t = (i + .5) / n * len; await window.renderAt(t, 'image/jpeg', .3); } } catch (e) { loops[name] = { t, said: String((e && e.message) || e), way: String((e && e.stack) || '') }; } }
return { files: [...document.scripts].map(s => decodeURIComponent(s.src).split('/').pop()), loops, actors: Object.fromEntries(Object.entries((typeof BRAND === 'undefined' ? {} : BRAND.actors) || {}).map(([k, v]) => [k, [].concat(v)])) }; })()""".replace("\n", " ")


class Stop(K.KitError):
    """Why nothing was done, in one line. (A KitError, so that a program that was told --desk says it like any other fault of its kit.)"""


def place(season, lot, root=P.ROOT):
    return Path(root) / "content" / season / "build" / lot / "checks" / "desk"


def files(desk):
    """The names of the drawing files on a desk."""
    return sorted(f.name for f in desk.glob("*.js"))


def same(a, b):
    return a.is_file() and b.is_file() and a.read_bytes() == b.read_bytes()


def changed(desk):
    """The files of a desk that are not as they were taken: its own new ones, and those the lot changed."""
    return [n for n in files(desk) if not same(desk / n, desk / TAKEN / n)]


def behind(desk, rig):
    """The files of a desk that somebody else changed in the kit since they were taken."""
    return [n for n in files(desk) if (desk / TAKEN / n).is_file() and not same(desk / TAKEN / n, rig / n)]


def is_lab(name):
    return bool(LAB.search(name))


# ---------------------------------------------------------------- taking a file, and taking it again
def listed(brand):
    """The names in a brand file's list of drawing files, or None: it has no such list, or the list holds more than names."""
    m = LIST.search(brand)
    body = re.sub(r"//.*|/\*.*?\*/", "", m[2]) if m else ""
    return [n for _, n in LISTED.findall(body)] if m and not re.sub(r"[\s,]", "", LISTED.sub("", body)) else None


def unlisted(body, names):
    """The inside of the list without these names."""
    for n in names:
        body = re.sub(rf"\s*(['\"]){re.escape(n)}\1\s*,?", "", body)
    return body.rstrip().rstrip(",")


def one_list(mine, taken, kits):
    """The same three texts of brand.js with one list of files in all of them: the kit's, and what this desk put into it, each name
    after the one it stood behind (and after what others put there since). Every lot adds its file at the end of this one line, so
    every lot but the first got the marks of a merge there, and one that settled them with its own line alone took the other's file
    out of the kit without a word. None when that is not all: a list that holds more than names, or stands in another order."""
    a, o, b = listed(mine), listed(taken), listed(kits)
    if None in (a, o, b) or [n for n in a if n in o] != [n for n in o if n in a]:
        return None
    body, names = LIST.search(kits)[2], list(b)
    for n in [n for n in a if n not in o and n not in b]:
        i = max((names.index(x) for x in a[:a.index(n)] if x in names), default=-1)
        while -1 < i < len(names) - 1 and names[i + 1] not in a and names[i + 1] not in o:
            i += 1
        at = next(m for m in LISTED.finditer(body) if m[2] == names[i]).end() if i > -1 else 0
        body = f"{body[:at]}, '{n}'{body[at:]}" if i > -1 else f"'{n}'{', ' if names else ''}{body}"
        names.insert(i + 1, n)
    return [LIST.sub(lambda m: m[1] + body + m[3], x, count=1) for x in (mine, taken, kits)]


def with_theirs(desk, rig):
    """(brand.js as this desk draws with it, the names others put into its list since it was taken, whether they changed anything else in it), when somebody
    else changed the kit's since then; None when there is nothing to put together, or it cannot be done by the names (then --take does it)."""
    mine, taken, kits = desk / "brand.js", desk / TAKEN / "brand.js", rig / "brand.js"
    if not (mine.is_file() and taken.is_file() and kits.is_file()) or same(mine, taken) or same(taken, kits):
        return None
    texts = [f.read_bytes().decode("utf-8", "surrogateescape") for f in (mine, taken, kits)]
    both = one_list(*texts)
    return both and (both[0], [n for n in listed(texts[2]) if n not in listed(texts[1]) and n not in listed(texts[0])], both[1] != both[2])


def outermost(part):
    """The names a piece of a file gives at its own outermost level (what stands deeper in it is its own affair)."""
    lines = [line for line in part.splitlines() if line.strip()]
    level = min((len(line) - len(line.lstrip()) for line in lines), default=0)
    return {x for line in lines if len(line) - len(line.lstrip()) == level for got in NAMED.findall(line) for x in got if x}


def three(name, *texts):
    """git merge-file over three texts (this desk's, as it was taken, the kit's now): (what it wrote, at how many places it left marks)."""
    with tempfile.TemporaryDirectory(prefix="desk-") as tmp:
        at = [Path(tmp) / n for n in ("mine", "taken", "kit")]
        for f, text in zip(at, texts):
            f.write_bytes(text.encode("utf-8", "surrogateescape"))
        r = subprocess.run(["git", "merge-file", "-p", "-q", "--diff3", "-L", "this desk", "-L", "as it was taken", "-L", "the kit now", *map(str, at)], capture_output=True)
    if not 0 <= r.returncode < 128:
        raise Stop(f"{name}: git merge-file could not merge it (exit {r.returncode})")
    return r.stdout.decode("utf-8", "surrogateescape"), r.returncode


def by_words(name, *texts):
    """The same lines that both changed, merged once more with every word, number and sign as a line of its own: the text, or None
    when both changed the same words, or words that touch each other."""
    got, marks = three(name, *("".join(json.dumps(word) + "\n" for word in WORDS.findall(text)) for text in texts))
    return None if marks else "".join(json.loads(line) for line in got.splitlines())


def merged(name, mine, taken, kits):
    """Three texts of one file merged: (the text, at how many places both changed the same words, at how many both put something in,
    the lines of the text that were merged word by word).
    Two insertions at one place are no question: both are in, the kit's first; unless both give the same name."""
    text, left, both, words, end = three(name, *((one_list(mine, taken, kits) if name == "brand.js" else None) or (mine, taken, kits)))[0], 0, 0, [], 0
    out = ""
    for m in HUNK.finditer(text):
        out, end = out + text[end:m.start()], m.end()
        if not m[2].strip() and not outermost(m[1]) & outermost(m[3]):
            both, part = both + 1, m[3] + m[1]
        elif m[2].strip() and (part := by_words(name, m[1], m[2], m[3])) is not None:
            words.append(out.count("\n") + 1)
        else:
            left, part = left + 1, f"<<<<<<< this desk\n{m[1]}=======\n{m[3]}>>>>>>> the kit now\n"
        out += part
    return out + text[end:], left, both, words


def take(desk, rig, names):
    """Copy files of the kit onto the desk; one that is there already gets what others changed in the kit's since (a merge
    of three: ours, the file as it was taken, the kit's now). -> the names where both changed the same lines."""
    open_ones = []
    for name in names:
        name = Path(name).name if str(rig / Path(name).name).endswith("/" + Path(name).as_posix().lstrip("/")) else name      # given with the kit's folder in front
        kits, mine, taken = rig / name, desk / name, desk / TAKEN / name
        if Path(name).name != name or not name.endswith(".js"):
            raise Stop(f"{name}: a desk holds drawing files of the kit's folder, by their bare names (sets.js)")
        if not kits.is_file():
            raise Stop(f"the kit has no {name} (a new file is written straight onto the desk)")
        if mine.is_file() and not taken.is_file():
            raise Stop(f"{name}: the kit has a file of this name too, and nothing says from which state of it yours came. Put yours aside, take the kit's, and lay your change over it")
        if not mine.is_file():
            taken.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(kits, taken)
            shutil.copyfile(kits, mine)
            print(f"OK desk {name}: taken")
            continue
        if same(kits, taken):
            print(f"OK desk {name}: the kit's own is as it was when you took it")
            continue
        own = mine.read_bytes()
        got, n, both, words = merged(name, *(f.read_bytes().decode("utf-8", "surrogateescape") for f in (mine, taken, kits)))
        mine.write_bytes(got.encode("utf-8", "surrogateescape"))
        shutil.copyfile(kits, taken)                       # what the marks are settled against, and what the next one starts from
        if words:
            print(f"INFO desk {name}: line {', '.join(map(str, words))}: you and somebody else changed other words of the same lines; merged word by word. Read them, and look at what they draw")
        if n:
            (desk / f"{name}.mine").write_bytes(own)
            at = [str(i) for i, line in enumerate(mine.read_text(encoding="utf-8", errors="replace").splitlines(), 1) if line.startswith("<<<<<<< ")]
            print(f"ERROR desk {name}: you and somebody else changed the same words (line {', '.join(at)}): settle the marks in the desk's file; yours as it was: {name}.mine")
            open_ones.append(name)
        else:
            print(f"OK desk {name}: somebody else changed it since you took it: both changes are in the desk's file now" + (f" ({P.plural(both, 'time')} at the very same place: theirs stands first)" if both else "") + ". Look at your sheets again")
    return open_ones


# ---------------------------------------------------------------- drawing from the desk
def names_of(src, dst, skip):
    """The files under src under the same names in dst too: a second name of the same file, which takes no room (on
    another disk, a copy). A link would not do: Node.js goes by the real place of a file, and would draw with the engine's own folder."""
    for folder, subs, found in os.walk(src):
        subs[:] = [s for s in subs if s not in skip]
        to = Path(dst) / os.path.relpath(folder, src)
        to.mkdir(parents=True, exist_ok=True)
        for f in found:
            real = os.path.realpath(os.path.join(folder, f))           # (a page of the core lies in a project as a link: the file itself is named)
            try:
                os.link(real, to / f)
            except OSError:
                shutil.copyfile(real, to / f)


def bench(kit, desk, root=P.ROOT, labs=True):
    """A folder that draws as the project does, with the desk's files laid over a copy of the kit's. Nothing is written
    into it: the kit's files are copies, everything else is only drawn from. labs: with the lot's scratch, which brand.js need not list."""
    to, rig = Path(tempfile.mkdtemp(prefix="desk-")), K.path(kit, "rig", root)
    atexit.register(shutil.rmtree, to, ignore_errors=True)
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))        # a run that is stopped takes its folder away too
    names_of(RL.ANIM, to / "src/anim", {"out", "kit", ".bin"})
    names_of(Path(root) / "components", to / "components", {rig.name})
    names_of(Path(root) / "content", to / "content", {"renders", "checks", "proof"})          # a loop may read its lot's own files; an old video's scene
    there = to / rig.relative_to(Path(root).resolve())
    shutil.copytree(rig, there, dirs_exist_ok=True)
    scratch = [n for n in files(desk) if is_lab(n)]
    for name in [n for n in changed(desk) if labs or n not in scratch]:
        shutil.copyfile(desk / name, there / name)
    brand, both = there / "brand.js", with_theirs(desk, rig)
    if both:                                                           # (else a file that somebody handed in since would be drawn by nobody here)
        brand.write_bytes(both[0].encode("utf-8", "surrogateescape"))
    if labs and scratch and brand.is_file():
        code = brand.read_text(encoding="utf-8")
        more = "".join(f", '{n}'" for n in scratch if n not in (listed(code) or scratch))
        brand.write_text(LIST.sub(lambda m: m[1] + m[2].rstrip().rstrip(",") + more + m[3], code, count=1), encoding="utf-8")
    return to


def sit(name, root=P.ROOT, labs=True):
    """From here on this program draws from a desk (name: <season_id>/<lot>), and what it measures is the kit as it is
    with that desk's files. Stop when nothing lies there."""
    season, _, lot = str(name).partition("/")
    desk, kit = place(season, lot, root), K.of_season(season, root)
    if not lot or not files(desk):
        raise Stop(f"nothing lies on the desk {name} ({P.rel(desk, root)}): python3 src/prod/desk.py {season} {lot or '<lot>'} --take <file>")
    mine = changed(desk)
    rig = K.path(kit, "rig", root)
    both = with_theirs(desk, rig)
    old = [n for n in behind(desk, rig) if n in mine and not (n == "brand.js" and both and not both[2])]
    K.DESK = bench(kit, desk, root, labs)
    RL.ANIM = K.DESK / "src/anim"
    print(f"NOTE desk {name}: the kit as it is now" + (f", with this desk's {', '.join(mine)}" if mine else ", as it is: nothing on this desk is changed")
          + (f" (and with {', '.join(both[1])}, which others put into the list of brand.js since you took it)" if both and both[1] else "")
          + (f". Somebody else changed {', '.join(old)} in the kit since you took it: --take it again, and both changes are in yours" if old else ""))


def still(kit, root=P.ROOT):
    """From here on this program draws from a copy of the kit as it is now, no desk on it: what others hand in meanwhile is nothing to
    it, and its report names the state it measured. (With several lots handing in, a check of the kit itself would
    never end on the state it began with.)"""
    K.DESK = bench(kit, K.path(kit, "rig", root) / "no desk", root)
    RL.ANIM = K.DESK / "src/anim"


@contextlib.contextmanager
def drawn_from(folder=None):
    """Inside it this program draws from this folder (bench), and not from the project or the desk it sits at. Without a folder: from
    wherever it goes in there (sit, still), and afterwards from where it did before."""
    was = K.DESK, RL.ANIM
    if folder:
        K.DESK, RL.ANIM = folder, folder / "src/anim"
    try:
        yield
    finally:
        K.DESK, RL.ANIM = was


# ---------------------------------------------------------------- handing in
def pictures(season, kit, only=None, root=P.ROOT, moments=(MOMENTS, OTHERS), mine=(), long=True):
    """Load the kit and draw every loop of it (only: these), at so many places at most: (those of `mine`, the others). -> (the names of
    the files it loaded, {loop: None, or the error}, {a thing's or character's ID: the functions that draw it}). Stop with the engine's
    own words when it does not load."""
    def page(k, n, only):
        code, lines = RL.run_render([f"--brand={kit['brand']}", *kitcheck.canvas_args(season, root), "--eval=" + DRAW % (json.dumps(only), n, k, json.dumps(list(mine)), *moments)], timeout=1800, long=long)
        got = next((line[5:] for line in lines if line.startswith("EVAL ")), None)
        if code or got is None:
            raise Stop("the kit does not load with these files: " + " · ".join(line.strip() for line in RL.why(lines, 3)))
        return json.loads(got)
    if only is None:
        jobs = [(k, PAGES, None) for k in range(PAGES)]
    else:
        jobs = [(0, 1, only[k::PAGES]) for k in range(PAGES) if k == 0 or only[k::PAGES]]
    with ThreadPoolExecutor(PAGES) as pool:
        got = list(pool.map(lambda job: page(*job), jobs))
    return got[0]["files"], {name: e for g in got for name, e in g["loops"].items()}, got[0].get("actors") or {}


def text(f):
    """A drawing file without its comments."""
    return re.sub(r"//.*", "", f.read_text(encoding="utf-8", errors="replace"))


def films(root):
    """The code of every film of the project: a scene, the parts of a long one, the layouts."""
    return [f for name in ("scene.js", "seg-*.js", "layout-*.js") for f in (Path(root) / "content").glob(f"**/{name}") if not {"checks", "renders", "proof"} & set(f.parts)]


def doubled(desk, rig, new):
    """["a name (the files that give it)"]: what the kit would have twice with these files, an outermost name or a loop. (A small helper that
    has the name of another file's changes that one's drawing without a word.)"""
    at, kit = {}, {**{f.name: f for f in rig.glob("*.js")}, **{n: desk / n for n in new}}
    for name, f in [*((f"the engine's {f.name}", f) for f in sorted((RL.ANIM / "src").glob("*.js"))), *sorted(kit.items())]:
        code = text(f)
        for x in GIVES.findall(code) + [f"LOOPS.{x}" for x in LOOP.findall(code)]:
            at.setdefault(x, []).append(name)
    return [f"{x} ({' and '.join(w) if len(set(w)) > 1 else f'twice in {w[0]}'})" for x, w in sorted(at.items()) if len(w) > 1 and set(w) & set(new)]


def missed(desk, rig, new, root):
    """["a name (who still uses it)"]: what these files gave to everybody and no longer give. Read in the text (without its
    comments): to draw every second of every loop would take minutes."""
    was = {f.name: text(f) for f in rig.glob("*.js")}
    now = {**was, **{n: text(desk / n) for n in new}}
    lost = {x for n in new for x in GIVES.findall(was.get(n, ""))} - {x for t in now.values() for x in GIVES.findall(t)}
    users = {**now, **({P.rel(f, root): text(f) for f in films(root)} if lost else {})}
    found = {x: [w for w, t in users.items() if re.search(rf"(?<![\w$.]){re.escape(x)}(?![\w$])", t)] for x in sorted(lost)}
    return [f"{x} ({', '.join(w[:4])}{f' and {len(w) - 4} more' if len(w) > 4 else ''})" for x, w in found.items() if w]


def unnamed(had, has, given):
    """["…"]: what the kit's things and characters are no longer known by (BRAND.actors: which functions draw a thing; the
    measuring programs ask it). A file that writes such a list anew takes the name away from every drawing somebody else has put
    into it: no picture changes, and a claim about it is "not on the frame". given: the
    functions the kit has with these files; one that is gone for good is no loss here."""
    lost = {k: [f for f in fns if f not in has.get(k, []) and f in given] for k, fns in had.items()}
    return [f"{k} is no longer the name of {', '.join(fns)}: a file writes BRAND.actors['{k}'] anew. Add to it: BRAND.actors['{k}'] = "
            f"[].concat(BRAND.actors['{k}'] || [], '<your function>')" for k, fns in sorted(lost.items()) if fns]


def said(error):
    """An error of a loop in one line: the second, its own words, the drawing file and the line."""
    at = re.search(r"/rig/([^/?:]+\.js)[^\s:]*:(\d+)", error["way"])
    return f"at {error['t']:g} s: {error['said']}" + (f" ({at.group(1)}, line {at.group(2)})" if at else "")


@contextlib.contextmanager
def alone(rig, held=False):
    """One hand-in at a time in the kit's folder. held: whoever calls has it already."""
    if held:
        yield
        return
    fd = os.open(rig, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def new_files(desk, rig, root):
    """Steps 1 and 2: the names of the desk's files that go into the kit, with what others changed in them since. Stop: why not."""
    scratch, brand = [n for n in files(desk) if is_lab(n)], desk / "brand.js"
    own = brand.read_text(encoding="utf-8") if brand.is_file() else ""
    if set(scratch) & set(listed(own) or []):              # a scratch that brand.js lists: the kit would ask for a file it never gets
        brand.write_text(LIST.sub(lambda m: m[1] + unlisted(m[2], scratch) + m[3], own, count=1), encoding="utf-8")
    for name in files(desk):
        if not (desk / TAKEN / name).is_file() and (rig / name).is_file():
            raise Stop(f"{name}: the kit has a file of this name too (somebody else's?): give yours another name, or put it aside and take the kit's")
    if take(desk, rig, behind(desk, rig)):
        raise Stop("nothing was handed in: settle the marks first")
    new = [n for n in files(desk) if n not in scratch and not same(desk / n, rig / n)]
    if not new:
        raise Stop("nothing on the desk differs from the kit")
    gone = missed(desk, rig, new, root)
    if gone:
        raise Stop(f"nothing was handed in: your files no longer have what others still use: {'; '.join(gone)}")
    twice = doubled(desk, rig, new)
    if twice:
        raise Stop(f"nothing was handed in: a name would stand twice, and the later file's would be everybody's, without a word: {'; '.join(twice)}. Give yours another name; "
                   "or, when yours takes the other's place, take that file to your desk too and remove the old one there")
    return new


def tried(season, kit, rig, plain, mine, new, root, moments, long=True, only=None):
    """Steps 3 and 4, drawn from two copies of the kit: plain (as it is) and mine (with these files). -> the loops that drew. Stop: why not.
    long: it stands in the line of the long jobs at the graphics card (renderlib.place). only: these loops, and no other."""
    brand = (plain / rig.relative_to(Path(root).resolve()) / "brand.js").is_file()
    with drawn_from(plain):
        came, _, had = pictures(season, kit, [], root, long=long) if brand else ([], {}, {})          # what is loaded now, and who is known by which name (a page load, no picture)
    with drawn_from(mine):
        own = [x for n in new for x in LOOP.findall(text(mine / rig.relative_to(Path(root).resolve()) / n))]
        loaded, loops, has = pictures(season, kit, only, root, moments, own, long)
    there = mine / rig.relative_to(Path(root).resolve())
    given = {x for f in there.glob("*.js") for x in GIVES.findall(text(f))}
    errors = [f"{n} is loaded by nobody: brand.js does not list it, so nothing here tried it" for n in new if n not in loaded] + unnamed(had, has, given)
    errors += [f"{n} would not be loaded any more: the kit's brand.js lists it, and yours does not. Put '{n}' back into its list (files: [...])" for n in came if n not in loaded and (there / n).is_file()]
    broken = {n: e for n, e in loops.items() if e}
    if broken and brand:
        with drawn_from(plain):
            before = pictures(season, kit, list(broken), root, moments, own, long)[1]    # at the very places where they broke
        for n in [n for n in broken if before.get(n)]:
            print(f"WARN desk the loop {n} does not draw {said(broken.pop(n))}. Nor does it with the kit as it is: not this desk's fault")
    errors += [f"the loop {n} does not draw {said(e)}" for n, e in broken.items()]
    if errors:
        for e in errors:
            print(f"ERROR desk {e}")
        raise Stop("nothing was handed in: the kit is as it was")
    return loops


def put_in(season, desk, kit, rig, root, first, held=False):
    """One go of a hand-in: -> (the names, what drew in words, the kit's hash now), or None: another lot handed in meanwhile.
    first: what the first go leaves for the second one: {"kit": the files it was tried with, "loops": how many drew}."""
    with alone(rig, held):
        new, was = new_files(desk, rig, root), K.rig_sha1(kit, root)
        plain, mine = bench(kit, desk / "nothing", root, labs=False), bench(kit, desk, root, labs=False)
        now = {f.name: f.read_bytes() for f in rig.glob("*.js")}
    theirs = sorted(n for n in now if now[n] != first["kit"].get(n)) if held else []
    both = set(theirs) & set(new) - LO.SHARED
    only = None if both or not held else [x for n in dict.fromkeys(theirs + new) for x in LOOP.findall(text(mine / rig.relative_to(Path(root).resolve()) / n))]
    loops = tried(season, kit, rig, plain, mine, new, root, (AGAIN, AGAIN) if held else (MOMENTS, OTHERS), long=not held, only=only)
    drew = f"every one of the kit's {len(loops) if only is None else first['loops']} loops drew"
    if only is not None:
        drew += f", and with {', '.join(theirs)}, which came in meanwhile, {P.plural(len(loops), 'loop')} of these files and yours once more"
    if not held:
        first.update({"kit": now, "loops": len(loops)})
    with alone(rig, held):
        if K.rig_sha1(kit, root) != was:
            if held:
                raise Stop("nothing was handed in: somebody wrote into the kit's folder while your files were tried, without a desk. Hand in again")
            return None
        for name in new:
            shutil.copyfile(mine / rig.relative_to(Path(root).resolve()) / name, rig / f".{name}.new")
        for name in new:
            os.replace(rig / f".{name}.new", rig / name)
        row = {"at": datetime.datetime.now().isoformat(timespec="seconds"), "lot": desk.parents[1].name, "files": new, "was": was, "rig_sha1": K.rig_sha1(kit, root)}
        with (desk.parents[2] / LO.HAND_INS).open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        return new, drew, row["rig_sha1"]


def cleared(desk, rig, new):
    """After a hand-in: the desk without what is in the kit now. -> the files that were changed on it while they were tried: they stay."""
    stay = [n for n in files(desk) if not is_lab(n) and not same(desk / n, rig / n)]
    for name in [n for n in files(desk) if not is_lab(n) and n not in stay]:
        (desk / name).unlink()
        (desk / TAKEN / name).unlink(missing_ok=True)
    for name in [n for n in stay if n in new]:             # what it was changed against: the state that is in the kit now
        (desk / TAKEN).mkdir(exist_ok=True)
        shutil.copyfile(rig / name, desk / TAKEN / name)
    for f in desk.glob("*.js.mine"):
        f.unlink()
    with contextlib.suppress(OSError):
        (desk / TAKEN).rmdir()
        desk.rmdir()                                       # a builder's own notes on it stay
    return stay


def hand_in(season, lot, root=P.ROOT):
    desk, kit = place(season, lot, root), K.of_season(season, root)
    rig, scratch = K.path(kit, "rig", root), [n for n in files(desk) if is_lab(n)]
    if scratch:
        print(f"INFO desk {', '.join(scratch)}: this lot's scratch stays on the desk (the desk draws with it, and brand.js does not list it)")
    first = {"kit": {}, "loops": 0}
    got = put_in(season, desk, kit, rig, root, first)
    if got is None:
        print("INFO desk the kit was changed while your files were tried (another lot handed in): once more, with those files")
        with alone(rig):
            got = put_in(season, desk, kit, rig, root, first, held=True)
    new, drew, mark = got
    note, now = desk.parents[1] / LO.HANDED, datetime.datetime.now().isoformat(timespec="seconds")          # (the meeting's sheets are held to it: lots.py)
    was = LO.handed_in(desk.parents[2], lot)
    note.write_text(json.dumps({"first": was.get("first") or now, "last": now, "files": sorted({*(was.get("files") or []), *new}), "rig_sha1": mark}) + "\n", encoding="utf-8")
    stay = cleared(desk, rig, new)
    print(f"HANDED IN {', '.join(new)}: {drew}; the kit is {mark} now, and "
          + (f"{', '.join(stay)} is still on the desk: you changed it while it was tried, and what was tried is in the kit" if stay else
             "the desk is empty (--take a file again before you change it again)"))
    for name, program in REPORTS.items():
        f = desk.parents[2] / f"{name}-{lot}.json"
        its = json.loads(f.read_text(encoding="utf-8")).get("rig_sha1") if f.is_file() else None
        if its:
            print(f"OK report {f.name} holds: it measured the kit as it is now" if its == mark else
                  f"next: {program} again: {f.name} measured another state of the kit ({its})")
    return {"handed_in": new, "loops": first["loops"], "rig_sha1": mark}


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("season_id")
    ap.add_argument("lot")
    ap.add_argument("--take", nargs="+", metavar="<file>")
    ap.add_argument("--hand-in", action="store_true")
    a = ap.parse_args(argv)
    try:
        if not (Path(root) / "content" / a.season_id / "build" / f"order-{a.lot}.md").is_file():
            raise Stop(f"no order content/{a.season_id}/build/order-{a.lot}.md: a desk is a lot's")
        desk, rig = place(a.season_id, a.lot, root), K.path(K.of_season(a.season_id, root), "rig", root)
        if a.hand_in:
            got = hand_in(a.season_id, a.lot, root)
        else:
            if a.take and take(desk, rig, a.take):
                raise Stop("settle the marks")
            old = behind(desk, rig)
            got = {"desk": files(desk)}
            for n in files(desk) if not a.take else []:
                print(f"OK desk {n}: " + ("as the kit has it" if same(desk / n, rig / n) else "new" if not (rig / n).is_file() else "changed")
                      + ("; somebody else changed the kit's since you took it: --take it again" if n in old else ""))
    except (K.KitError, OSError) as e:
        print(f"ERROR desk {e}")
        print(json.dumps({"errors": 1}))
        return 1
    print(json.dumps({"errors": 0, **got}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
