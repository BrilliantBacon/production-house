#!/usr/bin/env python3
"""house.py: the production house: its one core and its projects. The main program's tool: it belongs to no module.

The core holds the programs, the engine, the rule pages, the agent roles and the shared library, once, for every project. A project (one
main character, one brand code) is a folder of its own in projects/: its input, its work, its output, and links to the core. This program
makes a project, checks one or all, and gives the core a new version.

usage, anywhere in the house:
    python3 src/house.py list               every project: where it is, its inputs, its outputs, whether it is whole; the core's version; where the
                                            house's own book lies
    python3 src/house.py verify [<code>]    in a project: this project is whole. In the core: the core is as its version says, it holds no
                                            series, nothing private stands in what the house shares, and every project (or this one) is whole
    python3 src/house.py new <code> --name "<the series' name>"      make a new project (the first step of plan/operating-new-series.md)
    python3 src/house.py links [<code>]     make the links a project lacks (every project's, without a code)
    python3 src/house.py python [--with <a Python>]      make the house's own Python (core/.venv), with the libraries of core/requirements.txt: once on
                                            each computer, and when that list was changed. Is it as the list asks already, nothing is done
usage, in the core, at the end of an update (the house's start page, "Update the core"):
    python3 src/house.py release --note "<what changed>" --stopped    a new version: every test, the old pictures of every project, then
                                            the number, the list of hashes, the start page at the top of the house, a commit and a tag

- <code>: the project's brand code, 2 to 4 small letters. Every ID of its seasons starts with it.
- new refuses a code that is taken and a folder that is not empty.
- new gives the project its first input to fill in, input/character.md: who the main character is. The house has none of its own.
- The core and the pages at the top of the house can be given to anybody. Every project is private and has a git of its own: verify and release look for
  its words and its files in all that is shared, and in the words of the commits (src/common/privatelib.py). A word that is an ordinary one: "public_words" in that project's
  series.json; one more that may never be shared: "private_words". new writes down which of a project's words the core holds already.
- release refuses a core with files that are not committed (what is tested is what gets the number), and without --stopped: the owner stops
  every Claude before the core is changed, because one change reaches every project at once. A test that fails, or an old picture that looks
  otherwise, and nothing gets a number: the core stays closed to every project until it is mended or put back. The old pictures of a project
  are not drawn again when the engine, the programs that draw, its kit and its list of pictures are the very files they were drawn with last
  (projects/pictures.json, of this computer only: when it is gone they are drawn again).
- links also puts the agent roles where Claude looks for them, at the top of the house (.claude/agents): once on each computer, for no git holds that link.
- python: every program of the house then runs on it by itself, whatever Python the command names (src/common/ownpython.py). It is made from the Python
  that runs this command, or from the one that --with names (3.12 or newer); made again later, it stays with that one. The old one is kept until the new one works. It
  takes the two libraries from PyPI, so it needs the internet.
- Tests (src/tests/runall.py) are run by release where the core has some. A core without them goes by the old pictures alone, and release says so; one
  whose git knows them gets no version while they are gone.

Output: 'OK|ERROR|MADE …' lines, then JSON: {"errors": n, …}. Exit code 1 on an error.
"""
import sys

sys.dont_write_bytecode = True
import os                                # noqa: E402  (Python has it loaded before any program starts)

# This program is the one that says whether the core and a project are whole, so it must not be led astray by a file dropped beside
# it: Python's own modules are found before anything in src/ (a planted argparse.py), and the project library after.
_HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if p and os.path.realpath(p) != _HERE]

import argparse                          # noqa: E402
import hashlib                           # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import shutil                            # noqa: E402
import subprocess                        # noqa: E402
from concurrent.futures import ThreadPoolExecutor        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.append(str(Path(__file__).resolve().parent / "common"))
import ownpython as OP                   # noqa: E402
import projectlib as PL                  # noqa: E402
import privatelib as V                   # noqa: E402

NUMBER = re.compile(r"^core-v([0-9]+)$")
DRAWS = ("src/anim/", "src/common/", "src/prod/")         # what an old picture is drawn and compared with
RUNALL = "src/tests/runall.py"                            # every test, where the core has some
PICTURES = f"{PL.PROJECTS}/pictures.json"                 # what the old pictures of each project were last drawn with, on this computer
SHOWN = 20                                                # so many places are named; the rest is counted


def fail(message, **more):
    print(f"ERROR house - {message}")
    print(json.dumps({"errors": 1, **more}))
    return 1


# ---------------------------------------------------------------- a project
def commit_all(dest, message):
    """Start the git of a new project (local only), with the name the house's git has, and commit everything: also in a house that is in no git itself (it was
    downloaded as a ZIP). None when git knows no name yet: said, with the way on."""
    subprocess.run(["git", "init", "-q", "-b", "main", str(dest)], check=True)
    for key in ("user.name", "user.email"):
        value = PL.git(PL.CORE, "config", key)
        if value:
            subprocess.run(["git", "-C", str(dest), "config", key, value], check=True)
    if PL.git(dest, "var", "GIT_COMMITTER_IDENT") is None:
        print(f"INFO house - git knows no name for this computer yet, so nothing is committed in {dest}: git config --global user.name \"…\", git config --global "
              f"user.email \"…\" (ask the owner), then git -C {dest} add -A and git -C {dest} commit -m \"{message}\"")
        return None
    subprocess.run(["git", "-C", str(dest), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(dest), "commit", "-q", "-m", message], check=True)
    return PL.git(dest, "rev-parse", "--short", "HEAD")


def cmd_new(a):
    if not PL.CODE_RE.match(a.code):
        return fail(f"the brand code {a.code!r}: 2 to 4 small letters")
    if a.code in PL.projects():
        return fail(f"the project {a.code!r} is there already: {PL.projects()[a.code]}")
    why = PL.core_problem()
    if why:
        return fail(why)
    dest = PL.house() / PL.PROJECTS / a.code
    if dest.exists() and any(dest.iterdir()):
        return fail(f"{dest} is there and is not empty")
    dest.mkdir(parents=True, exist_ok=True)
    made = PL.start_project(dest, a.code, a.name, today=a.date)
    roles()
    mark, known = PL.series(dest), V.ordinary(dest)
    if known:                                             # (words that the core held before this project came: they tell nothing of it)
        (dest / PL.SERIES_FILE).write_text(json.dumps({**mark, "public_words": known}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    first = commit_all(dest, f"The project {a.code} ({a.name}): made with {PL.version().get('version')}")
    print(f"MADE project {a.code} {dest}   [links to the core: {len(PL.links())}; its own first pages: {', '.join(made)}]")
    print(f"next: work in that folder: cd {dest}; read plan/state.md there. Fill in {PL.CHARACTER} first: who the main character is, in the words of whoever asks for "
          f"the series (plan/operating-new-series.md §2). A Claude that is started there lists the agent roles by itself")
    print(json.dumps({"errors": 0, "project": a.code, "path": str(dest), "version": PL.version().get("version"), "commit": first}))
    return 0


def cmd_links(a):
    got = PL.projects()
    if a.code and a.code not in got:
        return fail(f"no project {a.code!r} in {PL.house() / PL.PROJECTS} (python3 src/house.py list)")
    errors = 0
    print(roles())
    print(own_python())
    for code, dest in got.items():
        if a.code in (None, code):
            try:
                made = PL.make_links(dest)
                print(f"OK links {code}: " + (f"made: {', '.join(made)} (commit it in the project's git)" if made else "all there"))
            except PL.ProjectError as e:
                errors += 1
                print(f"ERROR house - [{code}] {e}")
    print(json.dumps({"errors": errors}))
    return 1 if errors else 0


def check_project(dest):
    """[(level, message)] of one project."""
    out, mark = [], PL.series(dest)
    why = PL.marker_problem(dest)
    if why or not mark:
        return [("ERROR", f"{dest}: {why or 'no ' + PL.SERIES_FILE + ': not a project'}")]
    brand = mark.get("brand")
    for pattern in mark.get("own_files") or []:
        if any(PL._matches(name, [pattern]) or PL._matches(f"{name}/x", [pattern]) for name in PL.links(PL.core_of(dest))):
            out.append(("ERROR", f"{PL.SERIES_FILE} \"own_files\": {pattern!r} covers links to the core: name the series' own files only"))
    for name, how in PL.link_state(dest):
        out.append(("ERROR", f"{name}: a link to the core, {how} (python3 src/house.py links {brand})"))
    for path in PL.added(dest):
        out.append(("ERROR", f"{path}: in none of this project's own places. A file of this series belongs in one of them (or is named in {PL.SERIES_FILE} \"own_files\")"))
    for path in PL.foreign(dest):
        out.append(("ERROR", f"{path}: a file of another series (this project is the series {brand!r})"))
    for path in PL.links_out(dest):
        out.append(("ERROR", f"{path}: a link that leads out of this project. A project links to the core and to nothing else"))
    return out


def open_faults(dest):
    """How many faults of the core a project has written down that nobody has mended yet (its page plan/core-bugs.md): every row that is neither
    "mended" nor "no fault", in whatever words its state says so."""
    page = Path(dest) / "plan/core-bugs.md"
    rows = [l.strip().strip("|").split("|") for l in page.read_text(encoding="utf-8", errors="replace").splitlines() if l.startswith("|")] if page.is_file() else []
    return sum(1 for r in rows if r[0].strip().isdigit() and not r[-1].strip(" `*").lower().startswith(("mended", "no fault")))


def top_pages():
    """[(the source in the core, its place at the top of the house)]: the start page, which every Claude reads that is started anywhere in the house."""
    return [(PL.CORE / src, PL.house() / name) for src, name in (PL.spec().get("top") or {}).items()]


def private_things(more=None):
    """[message]: what is private and stands in what the house shares."""
    got = V.look(PL.CORE, more)
    word = f" (an ordinary word: \"public_words\" in that project's {PL.SERIES_FILE})"
    out = [f"{where}: {what}. The core can be given to anybody: nothing of a project may stand there"
           + ("" if what.startswith(("the very file ", "a file of ")) else word) for where, what in got[:SHOWN]]
    return out + ([f"and {len(got) - SHOWN} places more where something private stands"] if len(got) > SHOWN else [])


def cmd_verify(a, root):
    findings, checked, kind = [], [], PL.kind(root)
    if kind == "series" and not a.code:
        findings += check_project(root)
        checked.append(str(root))
    elif kind in ("core", "series"):
        findings += [("ERROR", f"{p}: the core holds no series: this belongs in its project") for p in PL.series_in_core()]
        findings += [("ERROR", f"{to}: it is not the start page of the core ({src.relative_to(PL.CORE)}); house.py release puts it there")
                     for src, to in top_pages() if not to.is_file() or to.read_bytes() != src.read_bytes()]
        got = PL.projects()
        if a.code and a.code not in got:
            findings.append(("ERROR", f"no project {a.code!r} in {PL.house() / PL.PROJECTS}"))
        if not a.code:
            findings += [("ERROR", m) for m in private_things()]
        for code, dest in got.items():
            if a.code in (None, code):
                findings += [(lvl, f"[{code}] {msg}") for lvl, msg in check_project(dest)]
                checked.append(str(dest))
    else:
        return fail(f"{root} is not the core and not a project (no {PL.CORE_FILE}, no {PL.SERIES_FILE})")
    why = PL.core_problem()
    if why:
        findings.append(("ERROR", why))
    findings += [("ERROR", f"{PL.CORE.name}/{p}: a page of nobody in the core. Written there through a project's link: move it into the project it belongs to (its logs "
                           f"and lessons lie in plan/, not in plan/production/ or plan/story/). About the house itself: it belongs into the house's own book, {PL.BOOK}/ of one project") for p in PL.strays()]
    for level, message in findings:
        print(f"{level} house - {message}")
    errors = sum(1 for level, _ in findings if level == "ERROR")
    if not errors:
        print(f"OK house - {'this project is whole' if kind == 'series' and not a.code else str(len(checked)) + ' project(s) whole'}; the core is {PL.version().get('version')}, as it was released")
    print(json.dumps({"errors": errors, "core": PL.version().get("version"), "checked": checked}))
    return 1 if errors else 0


def cmd_list(a):
    ver, odd = PL.version(), PL.core_state() if PL.version() else []
    print(f"the core: {PL.CORE}   {ver.get('version') or 'no version yet'}" + (f" ({ver.get('date')}: {ver.get('note')})" if ver else "") + (f"   {len(odd)} files changed since" if odd else ""))
    rows, base = [], PL.house() / PL.PROJECTS
    for code, dest in PL.projects().items():
        errors = sum(1 for level, _ in check_project(dest) if level == "ERROR")
        ins, first = sorted(f.stem for f in (dest / "input").glob(f"{code}-*.md")), PL.first_input(dest)
        who = [] if first is None else ["the character" + (f" ({first['why']}: {PL.CHARACTER})" if first["open"] else "")]
        outs = {f.name: len([*f.glob("*.mp4")]) for f in sorted((dest / "output").glob("*")) if f.is_dir()}
        about = "the sample series of the tests: no film is made in it   " if V.is_shared(dest) else ""
        print(f"{code:<5} {(PL.series(dest) or {}).get('name', ''):<28} {dest}   {about}{'whole' if not errors else f'{errors} problem(s): python3 src/house.py verify {code}'}")
        if (dest / PL.BOOK).is_dir():
            print(f"      the house's own book (the owner's words about the house, the decisions, the designs, past cases): {dest / PL.BOOK}")
        faults = open_faults(dest)
        print(f"      input: {', '.join(who + ins) or 'none'}   output: {', '.join(f'{k} ({n} videos)' for k, n in outs.items()) or 'none'}" + (f"   {faults} faults of the core written down, not mended yet" if faults else ""))
        rows.append({"project": code, "path": str(dest), "character_blanks": None if first is None else len(first["open"]), "input": ins, "output": outs, "errors": errors, "core_faults_open": faults})
    for f in sorted(base.iterdir()) if base.is_dir() else []:
        if f.is_dir() and not (f / PL.SERIES_FILE).is_file():
            print(f"      {f}: no project (no {PL.SERIES_FILE})")
    print(json.dumps({"errors": 0, "core": ver.get("version"), "projects": rows}, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------- the house's own Python
def own_python():
    """One line: the house's own Python, and whether it is as core/requirements.txt asks."""
    if not Path(OP.PYTHON).is_file():
        return f"NOTE the house has no Python of its own yet: it runs on the one that is called, and that one needs {', '.join(OP.wanted())} ({OP.MAKE})"
    what, said = OP.state(OP.PYTHON)
    return f"OK the house's own Python: {said}" if what == "as listed" else f"NOTE the house's own Python is not as its list asks: {said}. Make it anew: {OP.MAKE}"


def cmd_python(a):
    """The new one is made at its place (what lies in such a folder knows its own path), while the old one waits beside it: it comes back when the new one fails."""
    at, aside = Path(OP.FOLDER), Path(OP.FOLDER + "-before")
    base = shutil.which(a.of) if a.of else getattr(sys, "_base_executable", None) or sys.executable       # (inside the house's own Python: the one it was made from)
    if not base:
        return fail(f"{a.of}: no such Python")
    if not a.of and Path(OP.PYTHON).is_file():
        what, said = OP.state(OP.PYTHON)
        if what == "as listed":
            print(f"OK python {at}: {said}, as {Path(OP.LIST).name} asks")
            print(json.dumps({"errors": 0, "python": OP.PYTHON, "made": False}))
            return 0
    if aside.exists():
        shutil.rmtree(aside)
    if at.exists():
        at.rename(aside)
    why = stopped = "it was stopped"
    try:
        for what, cmd in (("it cannot be made", [base, "-m", "venv", str(at)]),
                          ("its libraries cannot be fetched", [OP.PYTHON, "-m", "pip", "install", "--quiet", "--no-input", "--disable-pip-version-check",
                                                               "--only-binary", ":all:", "-r", OP.LIST]),
                          ("its libraries do not start", [OP.PYTHON, "-c", "import numpy, scipy.signal, scipy.ndimage"])):
            why = stopped                                 # (until this step has ended well: one that is stopped in it is no success of the one before)
            r = subprocess.run(cmd, capture_output=True, text=True)
            why = None if r.returncode == 0 else f"{what} ({' '.join(map(str, cmd[:4]))} …): " + " ".join((r.stderr.strip() or r.stdout.strip() or "no answer").split())[-600:]
            if why:
                break
        if not why:
            why = stopped
            what, said = OP.state(OP.PYTHON)
            why = None if what == "as listed" else f"it is not as the list asks: {said}"
    finally:
        if why:                                           # (stopped by hand, too)
            shutil.rmtree(at, ignore_errors=True)
            if aside.exists():
                aside.rename(at)
        elif aside.exists():
            shutil.rmtree(aside)
    if why:
        return fail(f"no new Python for the house: {why}" + (". The one of before is back in its place" if at.exists() else ""))
    print(f"MADE python {at}: {said}   [from {base}]. Every program of the house runs on it from now on; the commands stay python3 src/…")
    print(json.dumps({"errors": 0, "python": OP.PYTHON, "made": True}))
    return 0


# ---------------------------------------------------------------- a new version of the core
def drawn_with(dest):
    """One hash of all that an old picture of a project comes from: the engine, the programs that draw and compare, its kit, its list of pictures."""
    h = hashlib.sha1()
    for path, f in sorted(PL.release().items()):
        if path.startswith(DRAWS):
            h.update(f"{path} {PL.sha1(f)}\n".encode())
    for f in sorted((dest / "components/brands").rglob("*")):
        if f.is_file() and "/rig/" in f.as_posix() + "/":
            h.update(f"{f.relative_to(dest)} {PL.sha1(f)}\n".encode())
    return h.hexdigest()


def old_pictures(code, dest, was, report):
    """(why the old pictures of a project stop the version, or None; what is written down of them)."""
    lists = sorted((dest / "components/brands").glob("*/rig/regress.json"))
    n = sum(len(json.loads(f.read_text(encoding="utf-8")).get("frames") or []) for f in lists)
    if not n:
        print(f"OK pictures {code}: no old pictures yet")
        return None, None
    now = drawn_with(dest)
    if (was or {}).get("drawn_with") == now:
        print(f"OK pictures {code}: {n} old pictures: nothing they come from was changed since {was['at']}, when they were drawn")
        return None, was
    env = {**os.environ, PL.CHECKING: PL.state_hash()}
    r = subprocess.run([sys.executable, str(dest / "src/prod/rigcheck.py"), lists[0].parent.parent.name], cwd=dest, env=env, capture_output=True, text=True)
    report.write_text(r.stdout + r.stderr, encoding="utf-8")
    if r.returncode:
        return f"an old picture of the project {code} looks otherwise with this core, or could not be drawn: {report}", None
    print(f"OK pictures {code}: {n} old pictures drawn again: all as they were")
    return None, {"drawn_with": now, "pictures": n, "at": None}


def cmd_release(a):
    core = PL.CORE
    if PL.kind(core) != "core" or PL.git(core, "rev-parse", "--short", "HEAD") is None:
        return fail("a version is given in the core of the house, which is in git" + ("" if PL.git(core, "rev-parse", "--git-dir") else
                    ". This one is in none (it was downloaded without it). At its top: git init -b main, git add -A, git commit -m \"the house as it came\""))
    if not a.stopped:
        return fail("the core is changed only while no other Claude works: ask the owner, who stops them all; then say --stopped")
    if PL.git(core, "symbolic-ref", "-q", "HEAD") is None:
        return fail("the core is not on a branch: go back to it first (git switch main)")
    for code, dest in PL.projects().items():                                 # (first of all: no program runs in a project with a link that leads nowhere)
        made = PL.make_links(dest)
        if made:
            print(f"MADE links {code}: {', '.join(made)}")
    left = (PL.git(core, "status", "--porcelain") or "").splitlines()
    if left:
        return fail(f"{len(left)} files are not committed ({', '.join(l.split(None, 1)[-1] for l in left[:5])}{' …' if len(left) > 5 else ''}): commit them first; what is tested is what gets the number")
    series = PL.series_in_core()
    if series:
        return fail(f"{series[0]}: the core holds no series")
    old, record = PL.version(), PL.house() / PICTURES
    last = old.get("version") if PL.git(core, "rev-parse", "-q", "--verify", f"refs/tags/{old.get('version')}") else None
    commits = PL.git(core, "log", "--format=%B", f"{last}..HEAD" if last else "HEAD") or ""
    private = private_things({"the note": a.note, "the words of a commit (git log)": commits})
    if private:
        for m in private:
            print(f"ERROR house - {m}")
        return fail(f"no new version: {len(private)} private things in what the house shares. A commit's words are changed with git commit --amend, or with git rebase before they went out")
    number = "core-v" + str(max([int(m[1]) for m in map(NUMBER.match, [old.get("version") or "", *(PL.git(core, "tag") or "").splitlines()]) if m] or [0]) + 1)
    tested = (core / RUNALL).is_file()
    if not tested and PL.git(core, "log", "-1", "--format=%h", "--", RUNALL):
        return fail(f"the tests are gone ({RUNALL}), and this house had them: put them back (git); no version goes out without them")
    logs = Path(os.environ.get("TMPDIR") or "/tmp") / f"{number}-checks"
    logs.mkdir(parents=True, exist_ok=True)
    print(f"INFO release {number}: {'every test, and' if tested else 'this core has no tests, so only'} the old pictures of "
          f"{len(PL.projects())} project(s); the reports: {logs}", flush=True)
    with ThreadPoolExecutor(1) as pool:
        tests = pool.submit(subprocess.run, [sys.executable, str(core / RUNALL), "--workers", str(a.workers)], cwd=core, capture_output=True, text=True) if tested else None
        pictures, bad, was = {}, [], PL.read_json(record) or {}
        for code, dest in PL.projects().items():
            why, got = old_pictures(code, dest, was.get(code), logs / f"pictures-{code}.txt")
            bad += [why] if why else []
            if got:
                pictures[code] = {**got, "at": got["at"] or number}
        r, said = tests.result() if tested else None, {}
    if tested:
        (logs / "tests.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
        try:
            said = json.loads(r.stdout.strip().splitlines()[-1])
        except (IndexError, json.JSONDecodeError):
            pass
    if tested and (r.returncode or not said.get("tests")):
        bad.append(f"the tests: {len(said.get('failed') or []) or 'not all'} failed: {logs / 'tests.txt'}")
    if bad:
        return fail(f"no new version. {'; '.join(bad)}. The core stays closed to every project until this is mended, or the change is taken back (git)")
    print(f"OK tests: {said['tests']}, none failed" if tested else "INFO house - no test held this change: try it on a real page or film before anybody works with it")
    PL.write_version(core, number, a.note, today=a.date)
    for src, to in top_pages():
        shutil.copyfile(src, to)
        print(f"MADE {to}")
    roles(core)
    record.parent.mkdir(exist_ok=True)
    record.write_text(json.dumps(pictures, indent=1) + "\n", encoding="utf-8")
    whole = Path(PL.git(core, "rev-parse", "--show-toplevel") or core)       # (the house's git; a core with a git of its own holds nothing beside it)
    new = [core / PL.VERSION_FILE, *[to for _, to in top_pages() if whole in to.parents]]
    subprocess.run(["git", "-C", str(whole), "add", "--", *[str(f.relative_to(whole)) for f in new]], check=True)
    subprocess.run(["git", "-C", str(whole), "commit", "-q", "-m", f"{number}: {a.note}"], check=True)
    subprocess.run(["git", "-C", str(whole), "tag", "-a", number, "-m", a.note], check=True)
    print(f"MADE version {number}: {a.note}")
    print("next: tell the owner, who starts the others again")
    print(json.dumps({"errors": 0, "version": number, "tests": said.get("tests", 0), "pictures": {k: v["pictures"] for k, v in pictures.items()}}))
    return 0


def roles(core=PL.CORE):
    """The agent roles at the top of the house too: a Claude that is started there, or adds the house's folder to its session, finds them. (The link is made
    on each computer, and no git holds it. What is somebody's own in its place stays: a folder, a link that leads out of the house.) A line that says so."""
    at, there = PL.house(core) / PL.ROLES, PL.source(PL.ROLES, core)
    if at.exists() and at.resolve() != there.resolve() and not (at.is_symlink() and PL.house(core) in at.resolve().parents):
        return f"NOTE {at} is somebody's own and stays: a Claude that is started at the top of the house does not list the agent roles of the house (they are in {there})"
    if at.exists() and at.resolve() == there.resolve():
        return f"OK the agent roles: {at}"
    at.parent.mkdir(parents=True, exist_ok=True)
    at.unlink(missing_ok=True)
    os.symlink(os.path.relpath(there, at.parent.resolve()), at)
    return f"MADE the link to the agent roles: {at} (a Claude that is started from now on lists them)"


def main(argv=None, root=None):
    ap = argparse.ArgumentParser(description=PL.about(__doc__))
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new")
    n.add_argument("code")
    n.add_argument("--name", required=True)
    n.add_argument("--date")
    k = sub.add_parser("links")
    k.add_argument("code", nargs="?")
    v = sub.add_parser("verify")
    v.add_argument("code", nargs="?")
    sub.add_parser("list")
    y = sub.add_parser("python")
    y.add_argument("--with", dest="of", metavar="<a Python>", help="make it from this Python (3.12 or newer), in the place of the one that runs this command")
    r = sub.add_parser("release")
    r.add_argument("--note", required=True, help="one line: what changed")
    r.add_argument("--stopped", action="store_true", help="the owner was asked, and has stopped every other Claude")
    r.add_argument("--workers", type=int, default=14)
    r.add_argument("--date")
    a = ap.parse_args(argv)
    root = Path(root) if root else PL.here()
    try:
        return {"new": cmd_new, "links": cmd_links, "verify": lambda x: cmd_verify(x, root), "list": cmd_list, "python": cmd_python, "release": cmd_release}[a.cmd](a)
    except PL.ProjectError as e:
        return fail(str(e))


if __name__ == "__main__":
    sys.exit(main())
