"""ownpython.py: the programs of the house run on the house's own Python, when there is one. A library, not a command.

The house takes two libraries that Python does not bring, numpy and scipy, each in one exact version (core/requirements.txt). They lie with a
Python of the house's own in core/.venv: `python3 src/house.py python` makes it, once on each computer. The commands on every page stay
`python3 src/…`: a program that was started with another Python starts again here with the house's own, with the same words, before it has done
anything. What it then starts itself (sys.executable) has the right Python from the beginning.

It is read before everything else of the house: by src/common/projectlib.py, so by every program, and by each file that takes numpy, before it does.

- No core/.venv: the program goes on with the Python it was started with. When that one has no numpy or no scipy, the first program that needs it
  says so, and how to get it, and ends there: nobody writes "try: import numpy … except ImportError" in the house (it would never come to the except).
- Only a program of the house starts again: a file in the core, in a project, or in a copy of the house. Somebody else's program that reads a library
  of ours stays what it is, and so does a text that Python reads from a pipe or after -c.
- HOUSE_OWN_PYTHON=no: nothing starts again. It is how the tests are run on another Python.
"""
import os
import sys

CORE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))      # where the programs really are, whatever link one came through
FOLDER = os.path.join(CORE, ".venv")
PYTHON = os.path.join(FOLDER, "bin", "python")
LIST = os.path.join(CORE, "requirements.txt")
MAKE = "python3 core/src/house.py python"
SWITCH, BEGUN = "HOUSE_OWN_PYTHON", "HOUSE_PYTHON_BEGUN"


def wanted():
    """{library: its one version}, as core/requirements.txt says it."""
    try:
        with open(LIST, encoding="utf-8") as f:
            lines = [line.split("#")[0].split(";")[0].split() for line in f]
    except OSError:
        return {}
    return {name: number for name, same, number in (words[0].partition("==") for words in lines if words) if same}


def runs_on_it():
    return os.path.realpath(sys.prefix) == os.path.realpath(FOLDER)


def of_the_house():
    """Is the running program a file of the house (the core, a project), or of a copy of it?"""
    script = getattr(sys.modules.get("__main__"), "__file__", None)
    return bool(script) and os.path.realpath(script).startswith(os.path.join(os.path.dirname(CORE), ""))


def start_again(whoever=False):
    """The same command once more, with the house's own Python. It does not come back, unless there is nothing to do or it cannot be done. whoever: also for
    a program that lies outside of the house (the tests of a core that is somewhere else)."""
    if runs_on_it():
        os.environ.pop(BEGUN, None)                        # (it is done: nothing of it goes on to the programs that this one starts)
        return
    if os.environ.get(SWITCH) == "no" or not os.path.isfile(PYTHON) or not (whoever or of_the_house()):
        return
    why = "it starts, and is another Python"
    if os.environ.get(BEGUN) != str(os.getpid()):          # (a program that starts again keeps its number: so it does this once, and never in a ring)
        os.environ[BEGUN] = str(os.getpid())
        try:
            os.execv(PYTHON, [PYTHON, *sys.orig_argv[1:]])
        except OSError as e:
            why = str(e)
    print(f"WARN python - the house's own Python is not whole ({FOLDER}: {why}). This program goes on with the one it was started with. Make it anew: {MAKE}", file=sys.stderr)


class Missing:
    """Asked last, when Python has found a library nowhere: one line that says what is missing and how it is made, in the place of a page of Python's own."""

    @staticmethod
    def find_spec(name, path=None, target=None):
        if "." in name or name not in wanted():
            return None
        there = os.path.isfile(PYTHON) and not runs_on_it() and os.environ.get(BEGUN) != str(os.getpid())
        sys.exit(f"ERROR python - {name} is not there, and this program needs it. The house keeps its libraries with a Python of its own: "
                 + (f"start this program with {PYTHON}" if there else f"`{MAKE}` makes it, once on each computer (README.md). Then the same command again"))


def whose():
    """For the check of the machine: is the Python of this program the house's own?"""
    if runs_on_it():
        return "the house's own"
    return "not the house's own: that one is switched off" if os.path.isfile(PYTHON) and os.environ.get(SWITCH) == "no" else \
        f"not the house's own: {'it is not whole' if os.path.isdir(FOLDER) else 'it is not made yet'}. {MAKE} makes it"


def state(python=None):
    """(what, in words): this Python, or the one named here, beside the list. what: "as listed", "other" (a library is there in another version),
    "missing" (a library is not there), "dead" (the Python does not start)."""
    import subprocess                                      # (only here: this library is read at every start)
    ask = ("import platform, sys\nfrom importlib import metadata\nprint(platform.python_version())\n"
           "for n in sys.argv[1:]:\n    try: print(metadata.version(n))\n    except metadata.PackageNotFoundError: print('-')")
    want, python = wanted(), str(python or sys.executable)
    try:
        r = subprocess.run([python, "-P", "-c", ask, *want], capture_output=True, text=True)
    except OSError as e:
        return "dead", f"{python} does not start: {e}"
    got = r.stdout.split()
    if r.returncode or len(got) != len(want) + 1:
        return "dead", f"{python} does not start: {(r.stderr.strip() or 'no answer').splitlines()[-1]}"
    have = dict(zip(want, got[1:]))
    gone, other = [n for n in want if have[n] == "-"], [n for n in want if have[n] not in ("-", want[n])]
    said = f"Python {got[0]}" + "".join(f", {n} {v}" for n, v in have.items() if v != "-")
    if gone:
        return "missing", f"{said}, without {' and '.join(gone)}"
    return ("other", f"{said} (the house is tried with {', '.join(f'{n} {want[n]}' for n in other)})") if other else ("as listed", said)


start_again()
if Missing not in sys.meta_path:
    sys.meta_path.append(Missing)
