"""renderlib.py: the one door to the engine: the program that turns a scene into frames and measures them.

Every production program, and every agent through src/prod/render.py, starts an engine here and nowhere else. Which
engine: the one the season's style sheet names (components/styles/<style>/style.md "engine"); its card is
components/engines/<engine>.md. A second engine (Blender, for 3D) is a second card and a second runner in ENGINES.

canvas-2d, the engine of today: src/anim/render.mjs, Node.js with a headless Chrome on the graphics card
(plan/production/runbook.md). Both are looked for where the programs run. A computer on which that way does not lead to the
card has a way of its own, and its owner writes it down outside the house (own_way): the machine is an input too. A render
that would be drawn without the card stops with a plain message, unless --soft-gl asks for it.

The graphics card is shared by every project, every agent and the owner's own programs, so a render waits for its place
here (place): PLACES pages of the engine at once on the whole computer, and whoever finds them taken stands in line.
"""
import contextlib
import fcntl
import functools
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import kitlib as K
import ownpython
import prodlib as P

ANIM = Path(__file__).resolve().parents[1] / "anim"
OWN_FILE = "~/.config/production-house/machine.py"
MACHINE = os.environ.get("HOUSE_MACHINE", OWN_FILE)      # this computer's own way to the engine, when it has one (own_way)
PLACES = 14                              # pages of the engine that draw at once on one computer, all projects together (places)
LONG = .6                                # of the places: what the long jobs in the background may hold, all together
QUEUE = Path(tempfile.gettempdir()) / "studio-renders"      # the places (a lock each), the two lines before them, and the file `places`
WORKERS = {"frames": 4, "png": 3, "see": 4, "pops": 12, "words": 12, "cams": 4}     # how many pages render.mjs opens for each of these when nobody says --workers


def own_way():
    """This computer's own way to the engine: the file MACHINE as a module, or None (most computers need none). It holds only what is needed
    here, each thing for itself (runbook §1):
        FLAGS = ["--gpu-angle=vulkan"]   flags that every render gets on this computer
        PLACES = 8                       how many pages draw at once here (places)
        command(line, args, folder)      the command that runs `node <line> <args>` in that folder: (the command, the folder it is started
                                         from, or None); (None, why) when it cannot
        path(file)                       a file as the engine is to be given it there
        PROGRAMS = ["…", "…"]            the command that lists the programs there, where there is no `ps` (left_open)
        needs()                          more rows of --check-machine: [(is it there, what, what was found)]"""
    file = Path(MACHINE).expanduser()
    if not MACHINE or (MACHINE == OWN_FILE and not file.is_file()):
        return None
    if not file.is_file():
        raise SystemExit(f"ERROR machine {file} is not there (the variable HOUSE_MACHINE names it)")
    return _module(str(file))


@functools.lru_cache(maxsize=None)
def _module(file):
    spec = importlib.util.spec_from_loader("machine", importlib.machinery.SourceFileLoader("machine", file))      # (whatever its name ends in)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as e:                                  # whatever is wrong in it: the file and the words of the error, not our stack
        raise SystemExit(f"ERROR machine {file} does not load: {type(e).__name__}: {e}") from None
    if not isinstance(getattr(module, "FLAGS", []), (list, tuple)):
        raise SystemExit(f'ERROR machine {file}: FLAGS is a list: FLAGS = ["--gpu-angle=vulkan"]')
    if not isinstance(getattr(module, "PLACES", 1), int):
        raise SystemExit(f"ERROR machine {file}: PLACES is a number: PLACES = 8")
    said = getattr(module, "PROGRAMS", None)
    if said is not None and not (isinstance(said, (list, tuple)) and said and all(isinstance(x, str) for x in said)):
        raise SystemExit(f"ERROR machine {file}: PROGRAMS is a command as a list of texts, the program first")
    return module


def there(file):
    """A file as the engine is to be given it (own_way): the path as it is, on most computers."""
    way = own_way()
    return str(way.path(file)) if hasattr(way, "path") else str(file)


def node_command(line, args=()):
    """(the command that runs `node <line> <args>` in src/anim, its working folder), or (None, why it cannot)."""
    way = own_way()
    if hasattr(way, "command"):
        return way.command(line, [str(a) for a in args], ANIM)
    if not shutil.which("node"):
        return None, "Node.js was not found on this computer (node)"
    return ["node", *line.split(), *map(str, args)], ANIM


def places():
    """How many pages may draw at once on this computer. The number in the file `places` beside the locks counts first: it can be changed
    while everybody works. Then the one in the computer's own file (own_way), then PLACES."""
    try:
        return max(1, int((QUEUE / "places").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return max(1, getattr(own_way(), "PLACES", PLACES))


def lane(long):
    """The places a render may take, in the order it looks at them (place)."""
    return range(max(1, round(places() * LONG))) if long else range(places() - 1, -1, -1)


def pages(args):
    """(how many pages this render opens, its arguments): one, or its workers. More than half of the places are given to nobody: such
    a render gets fewer workers, and draws the same."""
    flags = {a.split("=", 1)[0].lstrip("-"): a.partition("=")[2] for a in map(str, args)}
    asked = next((n for k, n in WORKERS.items() if k in flags), None)
    if asked is None:
        return 1, args
    n = max(1, min(int(flags["workers"]) if flags.get("workers", "").isdigit() else asked, places() // 2))
    return n, [*(a for a in args if not str(a).startswith("--workers=")), f"--workers={n}"]


def taken(fd, wait=False):
    """Take the lock of an open file; False when somebody has it (wait: stay until it is free)."""
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
    except BlockingIOError:
        return False
    return True


@contextlib.contextmanager
def place(n=1, look=.2, patience=15, long=False):
    """n places at the graphics card for one render; yields the open files that hold them. Too many renders at once fill the
    card's memory: then none of them ends, and a new one cannot even open its page. Whoever finds the places
    taken stands in line: only the first of the line looks for free places and the others wait behind it, so a render that needs
    several is not passed by for ever, and two of those cannot hold each other up. The files are handed on to the render itself:
    its place is taken as long as it runs, also when the program that started it was stopped.
    long: a job that takes minutes in the background (the kit's loops at a hand-in's first try, the old frames, a film). Those stand in a line
    of their own and get the lower LONG of the places, no more; a picture somebody waits for looks from the top down. (Else a few
    hand-ins at the same time hold nearly all the places for minutes, and every still of the others stands behind them.)"""
    QUEUE.mkdir(parents=True, exist_ok=True)
    line, held, since = os.open(QUEUE / ("line-long" if long else "line"), os.O_RDWR | os.O_CREAT, 0o666), [], time.monotonic()
    told = threading.Timer(patience, lambda: print(f"INFO render waits for its place: {places()} pages draw at once on this computer, for all who "
                                                   f"work on it{drawn_now(films())}. Nothing is wrong; don't start it again", file=sys.stderr, flush=True))
    told.daemon = True
    try:
        told.start()
        taken(line, wait=True)
        while len(held) < min(n, len(lane(long))):
            for i in lane(long):
                fd = os.open(QUEUE / f"place-{i}", os.O_RDWR | os.O_CREAT, 0o666)
                if not taken(fd):
                    os.close(fd)
                    continue
                held.append(fd)
                if len(held) >= n:
                    break
            else:
                time.sleep(look)
        os.close(line)
        line = None
        told.cancel()
        if time.monotonic() - since > patience:
            print(f"INFO render has its place, after {time.monotonic() - since:.0f} s", file=sys.stderr, flush=True)
        yield held
    finally:
        told.cancel()
        for fd in [*held, *([line] if line is not None else [])]:
            os.close(fd)


def films():
    """The whole films that are being drawn on this computer now: ["<the piece>, since 15:21"]."""
    out = []
    for f in sorted(QUEUE.glob("film-*")):
        fd = os.open(f, os.O_RDONLY)
        try:
            if not taken(fd):
                out.append(f.read_text(encoding="utf-8").strip() or "one")
        finally:
            os.close(fd)
    return out


def drawn_now(names):
    return f"; {'a whole film is' if len(names) == 1 else 'whole films are'} being drawn ({'; '.join(names)})" if names else ""


@contextlib.contextmanager
def film(name):
    """While a whole film is drawn it stands in a list that everybody on this computer can ask (films). Two films at once go through the
    same places, picture by picture, and each takes longer: whoever begins the second is told."""
    QUEUE.mkdir(parents=True, exist_ok=True)
    others, i = films(), 0
    if others:
        print(f"NOTE render: {'another whole film is' if len(others) == 1 else 'other whole films are'} being drawn on this computer ({'; '.join(others)}): they share the places at "
              f"the graphics card, so each takes about as much longer. Nothing is wrong. Who has other work goes on with it (the sound, the moments of the next part)", flush=True)
    while True:
        fd = os.open(QUEUE / f"film-{i}", os.O_RDWR | os.O_CREAT, 0o666)
        if taken(fd):
            break
        os.close(fd)
        i += 1
    try:
        os.ftruncate(fd, 0)
        os.write(fd, f"{name}, since {time.strftime('%H:%M')}".encode())
        yield
    finally:
        os.close(fd)


def start(cmd, cwd, timeout, live, held=()):
    """Run a command; (exit code, its output lines). live: print each line as it comes (a long render). held: open files that it
    holds as long as it runs (place)."""
    if not live:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, errors="replace", pass_fds=held)
        out = (r.stdout + "\n" + r.stderr).replace("\r", "")
        return r.returncode, [line for line in out.split("\n") if line.strip()]
    lines = []
    with subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", pass_fds=held) as p:
        for line in p.stdout:
            line = line.rstrip("\r\n")
            if line.strip():
                lines.append(line)
                print(line, flush=True)
    return p.returncode, lines


def run_canvas_2d(args, timeout=1800, live=False, long=False):
    """The engine lies in the core, what it draws in the project beside it: both are named by their real places, for Node.js
    goes by them and not by a link. timeout: of the drawing itself; what it waits for its place does not count. long: place; a render with workers is one by itself."""
    n, args = pages([*args, *getattr(own_way(), "FLAGS", ())])
    if P.ROOT != P.CORE and ANIM == P.CORE / "src/anim":               # (a desk is a folder that holds the engine and the kit: desk.bench)
        args = [*args, f"--project={there(P.ROOT)}"]
    args = [f"--piece={there(str(a)[8:])}" if str(a).startswith("--piece=/") else a for a in args]
    cmd, cwd = node_command("render.mjs", args)
    if cmd is None:
        if live:
            print(f"ERROR render - {cwd}")
        return 1, [f"ERROR render - {cwd}"]
    with place(n, long=long or n > 1) as held:
        return start(cmd, cwd, timeout, live, held)


ENGINES = {"canvas-2d": run_canvas_2d}


def engine_for(args, root=P.ROOT):
    """The engine of what is rendered: --piece=<content_id or folder> -> its season's kit; --brand=<id> -> that brand's
    kit; neither (--scene, --info alone) -> the 2D engine. Raises kitlib.KitError when the kit can't be found."""
    val = {a.split("=", 1)[0].lstrip("-"): a.split("=", 1)[1] for a in map(str, args) if "=" in a}
    if val.get("piece"):
        kit = K.of_season(val["piece"].replace("\\", "/").rstrip("/").split("/")[-1], root)
    elif val.get("brand"):
        kit = K.find(val["brand"], root)
    else:
        return "canvas-2d"
    return K.style_of(kit, root).get("engine")


def run_render(args, timeout=1800, engine=None, live=False, long=False):
    """Render: args is a list of the engine's '--key=value' flags. Returns (exit code, output lines). long: a job of minutes that
    nobody sits and waits for (place)."""
    try:
        name = engine or engine_for(args)
    except K.KitError as e:
        name, why = None, str(e)
    else:
        why = f"no program here draws the engine {name!r} (src/prod/renderlib.py ENGINES has: {', '.join(ENGINES)})"
    if name not in ENGINES:
        if live:
            print(f"ERROR render - {why}")
        return 1, [f"ERROR render - {why}"]
    return ENGINES[name](args, timeout=timeout, live=live, long=long)


def why(lines, n=1):
    """What stopped a render, in at most n lines, from its output: the engine's own error ("render.mjs: …": the error in
    its own words, with the drawing file and the line, then the way there). When it said nothing of the kind: its last
    lines."""
    at = next((i for i, l in enumerate(lines) if l.startswith(("render.mjs: ", "ERROR render "))), None)
    return (lines[-n:] if at is None else lines[at:at + n]) or ["no output"]


def value(where, expression, timeout=600):
    """A value of the kit, or of one video's scene, asked from the page itself. where: "--brand=<id>" or
    "--piece=<content_id>"; expression: JavaScript of the kit ("fireflyTimes()", "{ lighthouse: EPISODE.lighthouse }"). For a video's sound
    script or a page that needs a helper's times: the picture's own numbers, not a copy made by hand. RuntimeError, with
    the engine's words, when it cannot be given."""
    code, lines = run_render([where, f"--eval={expression}"], timeout=timeout)
    got = next((l[5:] for l in lines if l.startswith("EVAL ")), None)
    if code != 0 or got is None:
        raise RuntimeError(f"{expression}: {why(lines)[0]}")
    return json.loads(got)


# ---------------------------------------------------------------- the machine (input 27)
def first_brand(root=P.ROOT):
    """A brand that has a kit here with something to draw, for a test drawing: the first kit card's (by name) whose rig
    holds the character's drawing file. None when no kit is built yet: no card, or a kit that was only opened (VP0) and
    waits for its first build, which makes its brand.js."""
    for card in sorted((Path(root) / "components/kits").glob("*/kit.md")):
        h, problem = P.read_header(card)
        if problem or not h.get("brand") or not h.get("rig"):
            continue
        if (Path(root) / str(h["rig"]) / "brand.js").is_file():
            return h["brand"]
    return None


def too_old(said):
    """What is wrong with this version of Node.js ("v18.19.1"), or "": the browser library says the oldest one it works with."""
    try:
        asked = json.loads((ANIM / "node_modules/puppeteer-core/package.json").read_text(encoding="utf-8"))["engines"]["node"]
    except (OSError, ValueError, KeyError, TypeError):
        return ""
    has, least = (tuple(map(int, m.groups())) if m else () for m in (re.search(r"(\d+)\.(\d+)", t) for t in (said, asked)))
    return f": too old, the browser library works with {least[0]}.{least[1]} or newer" if has and least and has < least else ""


def left_open():
    """(ok, what was found, in words): the browsers that a render left open on this computer. They are closed, and the temporary files of
    renders that are gone are taken away. A browser whose render still runs stays, and so does everybody else's (src/anim/browser.mjs)."""
    own = getattr(own_way(), "PROGRAMS", None)
    cmd, cwd = node_command("browser.mjs", ["--left-open", *([f"--list={json.dumps(list(own))}"] if own else [])])
    code, lines = start(cmd, cwd, 60, False) if cmd else (1, [cwd])
    got = next((json.loads(l[10:]) for l in lines if l.startswith("LEFT-OPEN ")), None)
    if code != 0 or got is None:
        return False, why(lines)[0]
    said = [f"{got['ended']} left open by a render that is gone, closed now" if got["ended"] else "none was left open"]
    if got["draw"]:
        said.append(f"{got['draw']} at work for a render that still runs")
    if got["folders"]:
        said.append(f"temporary files of ended renders taken away ({got['folders']} folder{'s' if got['folders'] > 1 else ''})")
    if got["stay"]:
        said.append(f"could not be closed: program {', '.join(map(str, got['stay']))} of this computer")
    return not got["stay"], "; ".join(said)


def packages():
    """(ok, what was found, in words): are the engine's packages here, each in the one version that package.json names? After an update of the house
    the old ones still lie there, and they may paint otherwise."""
    page, what = ANIM / "package.json", "run `npm ci` in core/src/anim"
    asked = json.loads(page.read_text(encoding="utf-8"))["dependencies"] if page.is_file() else {}
    files = {name: ANIM / "node_modules" / name / "package.json" for name in asked}
    here = {name: json.loads(f.read_text(encoding="utf-8"))["version"] if f.is_file() else None for name, f in files.items()}
    if not any(here.values()):
        return False, f"missing: {what}"
    off = [f"{name} is missing" if not here[name] else f"{name} {here[name]} (the list says {asked[name]})" for name in asked if here[name] != asked[name]]
    return not off, f"not as listed: {', '.join(off)}: {what}" if off else ", ".join(f"{name} {version}" for name, version in here.items())


def check_machine(brand=None, draw=True):
    """[(ok, what, said)]: is everything here that the 2D engine needs? One row draws a real frame of a kit that is here: `brand`'s
    (render.py --check-machine --brand=<id>), or the first kit card's. The last one: is a browser of a render still open (left_open)?"""
    out = []
    brand = brand or first_brand()
    way = own_way()
    if way:
        out.append((True, "this computer's own way to the engine", way.__file__))
    out += [tuple(row) for row in way.needs()] if hasattr(way, "needs") else []
    what, said = ownpython.state()
    out.append((what in ("as listed", "other"), "Python and its libraries", f"{said}, {ownpython.whose()}"))
    cmd, cwd = node_command("-v")
    code, lines = start(cmd, cwd, 60, False) if cmd else (1, [cwd])
    node = code == 0 and bool(lines)
    old = too_old(lines[0]) if node else ""
    out.append((node and not old, "Node.js", (lines[0] if lines else "no answer") + old))
    mods = (ANIM / "node_modules" / "puppeteer-core").is_dir()
    listed, said = packages()
    out.append((listed, "src/anim/node_modules", said))
    ff = shutil.which("ffmpeg")
    libass = False
    if ff:
        libass = " subtitles " in subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    out.append((bool(ff and libass), "FFmpeg with libass", ff if libass else ("ffmpeg has no libass (subtitles filter)" if ff else "ffmpeg not found")))
    if draw and node and mods:
        # with a kit that has a character: one real frame of it. With none yet (a new series before its first build):
        # the engine's own page is asked which graphics card Chrome draws on; nothing of it goes into any piece
        code, lines = run_canvas_2d([f"--brand={brand}", "--loop=model", "--info"] if brand else ["--info"], timeout=180)
        gpu = next((m.group(1) for m in (re.match(r'\s*"gpu": "(.*)",?$', l) for l in lines) if m), None)
        soft = bool(gpu) and any(w in gpu.lower() for w in ("swiftshader", "llvmpipe", "softpipe", "software", "basic render"))
        note = "" if brand else " (asked on the engine's own page: no kit here has a character drawn yet)"
        on_the_card = code == 0 and bool(gpu) and not soft
        out.append((on_the_card, "Google Chrome on the graphics card",
                    ((gpu + (" (drawn without a graphics card)" if soft else "") + note) if gpu else why(lines)[0])
                    + ("" if on_the_card else "; what to do: plan/production/runbook.md §1")))
        ok, said = left_open()
        out.append((ok, "browsers of renders", said))
    return out
