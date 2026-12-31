#!/usr/bin/env python3
"""layout.py: the layout is the blocking (function VP14 block_scene, for a film whose scene kit was proved by laying it out;
plan/production/storyboard-long.md §7).

usage: python3 src/prod/layout.py <storyboard_id> [--file <layout.js>]    is the layout whole? (the builder, before the lot is handed in)
                       [--desk=<season_id>/<lot>]                         with the kit as it is with that lot's desk laid over it (desk.py)
       python3 src/prod/layout.py <storyboard_id> --sheets [--from s] [--to s]    the rough film as it runs, to look through: a picture every half
                                                                          second, twenty on a sheet, each with its shot's name (build/<lot>/checks/run/)
       python3 src/prod/layout.py <content_id>    [--file <layout.js>]    the same, then: from the layout to the part files
       python3 src/prod/layout.py <content_id>    --brought A,K | all     a maker's parts: these shots of the newer layout were brought in by hand

Why: the scene kit's proof is a file with one function for each shot of the storyboard, played at every second. That is the
blocking already: nobody blocks the same shots again.

The layout: content/<season>/build/<lot>/layout-<storyboard_id>.js (or --file). Its form:
- one function for each shot, (t, sec) => the whole picture at that second of the film, with the shot's words in a comment above
  it: // H 11.25–14.75 medium: past the two haystacks to the barn …
- one table of the shots in their order: ['H', 11.25, 14.75, layH, 13]: letter, from, to (the storyboard's), its function, the
  second that shows it best;
- what several shots share: small helpers, each a function or a constant with its comment. What belongs to single shots
  stands in a table by their letters ({ F: …, 'C skate': … }): every part gets its own rows. A table whose name ends in EVENTS
  says what touches what in a shot (events.py): his legs are counted from it here, and the parts hand it to the sound;
- nothing else at the top level: no `let`, and nothing that does something when the file is loaded (a constant whose value is such a call goes
  into no part unless a shot names it: this program says which ones stay behind);
- its first comment names the loop of the kit that plays it, "played by LOOPS.<name>": a second of that loop is a second of the film,
  and its titles are the shots' letters (--sheets draws it; or say --loop=<name>).
What is checked: the form; the letters and the seconds against the storyboard; every shot is run at its first and last frame, its
middle and its best second, without a picture (drycall.py), with the storyboard's moments.
What is written (a content id): each segment's part file, inside one function: its shots, word for word, with the helpers and the
rows they use (a video without segments: scene.js). A part that a maker has changed is never written over. Then every shot is
run from its part, and what it paints is held to what the layout paints.
When the layout changes after that, the parts are of the older one: this program keeps a hash of each shot's code (its helpers and its rows
with it; comments do not count), so blocking.py and pipeline.py can say which shots are otherwise now. While nobody has worked in the parts they
are written again; what a maker has worked in stays, and each changed shot is brought in by hand (--brought says that it is).
Next: python3 src/prod/blocking.py <content_id> (the pack), the director's look (VP16), and the makers begin with the motion (VP17).

Output: 'ERROR|WARN|INFO layout …' lines, one line a part, then JSON: {"errors", "shots", "parts", "same"}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import hashlib                           # noqa: E402
import itertools                         # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import tempfile                          # noqa: E402
from concurrent.futures import ThreadPoolExecutor        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import drycall as DC                     # noqa: E402
import events as EV                      # noqa: E402
import header as H                       # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402
import renderlib as RL                   # noqa: E402

STEP, ON_A_SHEET, COLS, WIDE = .5, 20, 5, 400      # the running sheets: a picture every half second, twenty on a sheet, five in a row, px of each
AT_ONCE = 4                              # sheets drawn side by side
REPORT = "layout.json"                   # in the piece's checks/: which layout the parts were made from, and how each part was written
ONCE = ("the older lot is retired (assets.py retire; while the new one is built, its order's \"replaces\" says it), or the film's needs list "
        "says on which one it was made, in a line above its table: **The layout:** <lot>")
WORDS = re.compile(r"[A-Za-z_$][\w$]*")
PLAIN = set("Array async BigInt Boolean Map Number Object RegExp Set String Symbol catch for function if isNaN parseFloat parseInt structuredClone switch while".split())      # called, they set nothing
SHOT_ROW = re.compile(r"\[\s*['\"]([A-Z]+\d*)['\"]\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([A-Za-z_$][\w$]*)\s*(?:,\s*([\d.]+)\s*)?\]")
SAID_OF = re.compile(r"//\s*([A-Z]+\d*)\s+\d")              # a comment that is a shot's own words: // H 11.25–14.75 …
EVENTS_OF = "Object.keys({0}).map(key => ({{ shot: key.split(' ')[0], of: {0}[key] }}))"          # a layout's table as the entries of the page's EVENTS
HEAD = ("// Its start is the scene kit's layout ({layout}), put here by src/prod/layout.py: each shot of it as it was laid out, with the helpers\n"
        "// and the rows of the tables it uses. What a shot is, where he stands and how he crosses a cut stays; how he feels while he does it is\n"
        "// the maker's. The seconds are the video's (sec = t); a second with two decimals is a moment and comes from MOMENTS.\n")


# ---------------------------------------------------------------- reading JavaScript, as far as a layout needs it
def blank(src, strings=True):
    """The code with its strings, comments and patterns blanked out, letter for letter: brackets and names can be counted in it.
    strings=False: only the comments are."""
    out, i, n, inside = list(src), 0, len(src), []                       # inside: the open `…` strings, each with its depth of braces

    def wipe(a, b, comment=False):
        for k in range(a, min(b, n) if strings or comment else a):
            if out[k] != "\n":
                out[k] = " "

    def string(k):                                                        # the text of a `…` string up to its end or its next ${
        while k < n and src[k] != "`":
            if src[k] == "\\":
                wipe(k, k + 2)
                k += 2
            elif src.startswith("${", k):
                wipe(k, k + 2)
                inside.append(0)
                return k + 2
            else:
                wipe(k, k + 1)
                k += 1
        return k + 1
    while i < n:
        two, ch = src[i:i + 2], src[i]
        if two == "//":
            j = src.find("\n", i)
            j = n if j < 0 else j
            wipe(i, j, comment=True)
        elif two == "/*":
            j = src.find("*/", i)
            j = n if j < 0 else j + 2
            wipe(i, j, comment=True)
        elif ch in "'\"":
            j = i + 1
            while j < n and src[j] != ch and src[j] != "\n":
                j += 2 if src[j] == "\\" else 1
            wipe(i + 1, j)
            j += 1
        elif ch == "`":
            j = string(i + 1)
        elif inside and ch == "}" and inside[-1] == 0:
            inside.pop()
            wipe(i, i + 1)
            j = string(i + 1)
        elif ch == "/" and re.search(r"(?:^|[=(,:\[!&|?{};<>+*%~^-]|\b(?:return|typeof|case|of|in))\s*$", "".join(out[max(0, i - 40):i])):
            j, group = i + 1, False                                        # a pattern: /[,/]\s*/g
            while j < n and src[j] != "\n" and (group or src[j] != "/"):
                group = src[j] == "[" or group and src[j] != "]"
                j += 2 if src[j] == "\\" else 1
            wipe(i + 1, j)
            j += 1
        else:
            if inside and ch in "{}":
                inside[-1] += 1 if ch == "{" else -1
            j = i + 1
        i = j
    return "".join(out)


def statements(src):
    """The top-level statements of a script, in order: [{"names": [what it declares], "kind": "function" | "const" | "let" | "",
    "text", "note" (the comment lines right above it), "code" (its text, blanked), "line"}]."""
    code, out, i, n = blank(src), [], 0, len(src)
    while True:
        while i < n and code[i] in " \t\r\n;":
            i += 1
        if i >= n:
            return out
        start, depth, k, fn = i, 0, i, bool(re.match(r"(?:async\s+)?function\b", code[i:i + 20]))
        while k < n:
            ch = code[k]
            depth += (ch in "([{") - (ch in ")]}")
            if depth == 0 and (ch == ";" or ch == "}" and fn):
                k += 1
                break
            if depth == 0 and ch == "\n" and not re.search(r"[=,+\-*/&|?:.(<>{\[!~^%]\s*$", code[start:k]) and not re.match(r"\s*[.,+\-*/&|?:)\]}=<>]", code[k:]):
                break                                                     # no semicolon: the line is a whole statement
            k += 1
        end = src.find("\n", k)
        end = n if end < 0 else end
        end = end if not code[k:end].strip() else k                      # a comment behind it on its line is its own
        lines, first = src[:start].split("\n"), src.count("\n", 0, start)
        blanked, note = code[:start].split("\n"), []
        for r in range(len(lines) - 2, -1, -1):                          # the comment lines right above it
            if not lines[r].strip() or blanked[r].strip():
                break
            if not re.match(r"\s*//\s*[-=*_─—]{4,}", lines[r]):             # (a dividing line is the layout's own)
                note.insert(0, lines[r])
        text = code[start:end]
        m = re.match(r"(?:async\s+)?function\s*\*?\s*([\w$]+)", text)
        d = re.match(r"(const|let|var|class)\s+", text)
        names = [m.group(1)] if m else []
        if d:
            depth, at = 0, d.end()
            pattern = re.match(r"\s*([{\[][^=]*)=", text[at:])
            names = WORDS.findall(re.sub(r"[\w$]+\s*:", " ", pattern.group(1))) if pattern else []
            for q in range(at, len(text)):                               # const a = …, b = …;
                depth += (text[q] in "([{") - (text[q] in ")]}")
                if not pattern and depth == 0 and (q == at or text[q - 1] == ","):
                    w = re.match(r"\s*([A-Za-z_$][\w$]*)", text[q:])
                    names += [w.group(1)] if w else []
        out.append({"names": names, "kind": "function" if m else {"var": "let"}.get(d.group(1), d.group(1)) if d else "", "text": src[start:end].rstrip(),
                    "note": note, "code": text, "line": first + 1})
        i = end


def at_once(code):
    """A blanked piece of a script without the bodies of its functions: what runs when the file is read."""
    out, i = list(code), 0
    while i < len(code):
        m = re.compile(r"=>\s*|\bfunction\b[^{]*").match(code, i)
        if not m:
            i += 1
            continue
        k, depth, block = m.end(), 0, code[m.end():m.end() + 1] == "{"
        while k < len(code) and not (depth == 0 and not block and code[k] in ",;)]}"):
            depth += (code[k] in "([{") - (code[k] in ")]}")
            k += 1
            if block and depth == 0:
                break
        out[i:k] = " " * (k - i)
        i = k
    return "".join(out)


def at_commas(code):
    """A list's parts, cut at the commas that stand in no bracket (const a = f(1, 2), b = 3)."""
    out, depth = [""], 0
    for ch in code:
        depth += (ch in "([{") - (ch in ")]}")
        if ch == "," and depth == 0:
            out.append("")
        else:
            out[-1] += ch
    return [x for x in out if WORDS.search(x)]


def rows_by_shot(st, shots):
    """[(the row's text with the comment above it, its shot, its code)] of a table whose every key begins with a shot's letter
    ({ F: …, 'C skate': … }), or None: another constant."""
    m = re.match(r"const\s+[\w$]+\s*=\s*\{", st["code"])
    end = st["code"].rfind("}")
    if not m or not re.fullmatch(r"[\s;]*", st["code"][end + 1:]):
        return None
    out, depth, a = [], 0, m.end()
    for k in range(m.end(), end + 1):
        ch = st["code"][k]
        if depth == 0 and (ch == "," or k == end):
            text, code = st["text"][a:k], st["code"][a:k]
            if code.strip():
                key = re.match(r"\s*(?:([\w$]+)|['\"]([^'\"\n]*)['\"])\s*(?::|\()", st["text"][a + len(code) - len(code.lstrip()):k])
                word = ((key.group(1) or key.group(2)).split() or [""])[0] if key else ""
                if word not in shots:
                    return None
                text = text.strip("\n").rstrip()
                out.append((text if text.startswith("  ") else "  " + text.lstrip(), word, code))
            a = k + 1
        depth += (ch in "([{") - (ch in ")]}")
    return out


class Layout:
    """A layout file, read."""

    def __init__(self, path):
        self.path, self.bad, self.shots = Path(path), [], []
        self.all = statements(self.path.read_text(encoding="utf-8"))
        table = None
        for st in self.all:
            body = re.match(r"const\s+[\w$]+\s*=\s*\[", st["code"])
            found = SHOT_ROW.findall(re.sub(r"//[^\n]*", "", st["text"])) if body else []
            if found and re.fullmatch(r"[\s,\[\];]*", SHOT_ROW.sub("", re.sub(r"//[^\n]*", "", st["text"][body.end():]))):
                if table is not None:
                    self.bad.append(f"line {st['line']}: a second table of shots: a layout has one")
                table, self.shots = st, [(n, float(a), float(b), fn, float(best) if best else (float(a) + float(b)) / 2) for n, a, b, fn, best in found]
            if st["kind"] == "let":
                self.bad.append(f"line {st['line']}: `{st['text'].splitlines()[0][:60]}` at the top level: a picture may not remember another one (frames are drawn in any order): const, or inside the shot")
            elif not st["kind"]:
                self.bad.append(f"line {st['line']}: `{st['text'].splitlines()[0][:60]}` is no function and no constant: it would be lost, because only what a shot uses goes into its part")
        self.where = {name: i for i, st in enumerate(self.all) for name in st["names"]}
        twice = sorted({n for st in self.all for n in st["names"] if sum(n in s["names"] for s in self.all) > 1})
        self.bad += [f"{name} is declared twice" for name in twice]
        if table is None:
            self.bad.append("no table of its shots: const SHOTS_OF_THE_FILM = [['A', 0, 5.5, layA, 3], …]: letter, from, to, the shot's function, the second that shows it best")
        self.table = self.where.get(table["names"][0]) if table else None
        self.bad += [f"{n}: the function {fn} is not in the file" for n, _, _, fn, _ in self.shots if fn not in self.where]
        letters = {s[0] for s in self.shots}
        self.divided = {i: rows for i, st in enumerate(self.all) if i != self.table and letters for rows in [rows_by_shot(st, letters)] if rows}
        self.of_shot = {self.where[s[3]]: s[0] for s in self.shots if s[3] in self.where}
        self.events = [i for i in self.divided if self.all[i]["names"][0].upper().endswith("EVENTS")]        # what touches what, by shot
        for i, st in enumerate(self.all):                                # a shot's own words may stand above the small helper it needs: they go to the shot
            m = SAID_OF.match(st["note"][0].strip()) if st["note"] else None
            home = next((k for k, n in self.of_shot.items() if m and n == m.group(1)), None)
            if home is not None and home != i:
                self.all[home]["note"], st["note"] = st["note"] + self.all[home]["note"], []

    def uses(self, letters):
        """What the shots with these letters are made of: (these shots, their functions, their rows of the divided tables, the tables of events with a row of
        theirs, and everything of the layout that they use, those included), all but the first as numbers of statements."""
        mine = [s for s in self.shots if s[0] in letters]
        own = [self.where[s[3]] for s in mine]
        rows = {i: [r for r in got if r[1] in letters] for i, got in self.divided.items()}
        events = [i for i in self.events if rows[i]]
        used, todo = set(own + events), own + events
        while todo:
            i = todo.pop()
            code = " ".join(r[2] for r in rows[i]) if i in rows else self.all[i]["code"]
            for word in set(WORDS.findall(code)):
                k = self.where.get(word)
                if k is not None and k not in used and k != self.table:
                    used.add(k)
                    todo.append(k)
        return mine, own, rows, events, used

    def left_behind(self):
        """[(name, the function it calls)]: the constants that no shot uses and whose value is a call. The call runs in the layout and in no part: when it
        sets something (`const FILM = asAFilm([…])`), every shot stands under it here, and none does there."""
        used, out = self.uses({s[0] for s in self.shots})[-1], []
        for i, st in enumerate(self.all):
            if st["kind"] == "const" and i not in used and i != self.table:
                for one in at_commas(at_once(st["code"])[len("const"):]):
                    calls = [w for w in re.findall(r"(?<![\w$.])([A-Za-z_$][\w$]*)\s*\(", one.partition("=")[2]) if w not in PLAIN]
                    out += [(WORDS.search(one).group(), calls[0])] if calls else []
        return out

    def part(self, letters, name=""):
        """The text of the shots with these letters, and everything of the layout that they use: helpers and tables first, in the
        file's own order, then the shots, then what they hand to the sound."""
        mine, own, rows, events, used = self.uses(letters)
        out = []
        for i, st in enumerate(self.all):
            if i in used and i not in own:
                text = st["text"] if i not in rows else st["text"][:st["text"].index("{") + 1] + "\n" + "\n".join(r[0] + "," for r in rows[i]) + "\n};"
                out.append("\n".join([*st["note"], text]))
        out += ["\n" + "\n".join([*self.all[i]["note"], self.all[i]["text"]]) for i in own]
        out.append("")
        for i in events:
            table = self.all[i]["names"][0]
            out += ["// what touches what in these shots, for the sound and for the legs (src/prod/events.py)", f"(window.EVENTS = window.EVENTS || []).push(...{EVENTS_OF.format(table)});"]
        out.append("shots([" + ", ".join(f"[{s[1]:g}, t => {s[3]}(t, t)]" for s in mine) + "]);")
        return "\n".join(out)


# ---------------------------------------------------------------- is a call, or a value, in a shot? (needs.py)
def values(code, src, name):
    """What an option is given wherever it stands in a script (`name: …`): the words as they are written."""
    out = []
    for m in re.finditer(rf"(?<![\w$.]){re.escape(name)}\s*:", code):
        depth, k = 0, m.end()
        while k < len(code) and (depth > 0 or code[k] not in ",}])"):
            depth += (code[k] in "([{") - (code[k] in ")]}")
            k += 1
        out.append(src[m.end():k].strip())
    return out


def numbers(words):
    """The numbers in a piece of code, each with its sign (`-1` is one, `a - 1` is a 1)."""
    out = []
    for m in re.finditer(r"(?<![\w$.])(?:\d+\.?\d*|\.\d+)(?![\w$])", words):
        before = words[:m.start()].rstrip()
        out.append(-float(m.group()) if before.endswith("-") and not re.search(r"[\w$)\].]\s*-$", before) else float(m.group()))
    return out


def lacks(lay, shot, said):
    """What the layout's shot does not have of a call or of values as a page writes them (`turn: .6, high: 1`, `aTrumpet(…)`), its
    helpers and its rows of the tables included: ["turn: .6 (it has turn: 0)", …]. A call and a name are looked up; an option that
    is given a number, a text or true/false has it somewhere in what the shot gives it (`leanBy: 12` is in `(12 + 30 * k) * q`)."""
    src = lay.part([shot])
    code, words, out = blank(src), blank(said), []
    code, words = re.sub(r"\.\.\.", "   ", code), re.sub(r"\.\.\.", "   ", words)          # ({ ...a(…) }: a name after three dots stands by itself)
    options = [m for m in re.finditer(r"(?<![\w$.?])([A-Za-z_$][\w$]*)\s*:", words)]
    for m in options:
        name, want = m.group(1), next(iter(values(words[m.start():], said[m.start():], m.group(1))), "")
        has = values(code, src, name)
        if not has and re.search(rf"[{{,]\s*{re.escape(name)}\s*[,}}]", code):
            continue                                                       # { sit, … }: given by a name of its own
        plain = re.fullmatch(r"-?\s*(?:\d+\.?\d*|\.\d+)", want)
        there = any(numbers(want)[0] in numbers(h) for h in has) if plain else any(re.search(rf"(?<![\w$]){re.escape(want)}(?![\w$])", h) for h in has) if re.fullmatch(r"'[^']*'|\"[^\"]*\"|true|false|null", want) else bool(has)
        if not there:
            out.append(f"{name}: {want}" + (f" (it has {'; '.join(f'{name}: {h[:40]}' for h in list(dict.fromkeys(has))[:2])})" if has else ""))
    calls = re.findall(r"(?<![\w$.])([A-Za-z_$][\w$]*)\s*\(", words)
    out += [f"{c}(…)" for c in dict.fromkeys(calls) if not re.search(rf"(?<![\w$.]){re.escape(c)}\s*\(", code)]
    if not options and not calls:
        out += [w for w in WORDS.findall(words)[:1] if not re.search(rf"(?<![\w$]){re.escape(w)}(?![\w$])", code)]
    return out


# ---------------------------------------------------------------- the layout against its storyboard
def newer(build, lot):
    """The lots that draw a lot, or something of it, again: their orders say it ("replaces"), or the record of it does (assets.py retire)."""
    home = build.parent.name
    asked = {new for new in LO.lots(build) for e in LO.header(build, new).get("replaces") or [] if (LO.split(e, home) or ())[:2] == (home, lot)}
    return (asked | {n for rec in LO.said(build, lot).values() for n in rec["replaced_by"]}) - {lot}


def find(sb_id, root=P.ROOT):
    """The layout of a storyboard that counts, by the name of the file: [it], [] when the film is not laid out, or several when nothing
    says which one. A lot that a newer lot replaces has none any more; of two lots, the one that draws something of the other again has
    the film's, from the day its order says so; else the film's needs list may say on which one it was made (needs.told)."""
    build = Path(root) / "content" / str(K.season_of(sb_id)) / "build"
    films = {f.parent.name: f for f in sorted(build.glob(f"*/layout-{sb_id}.js")) if not LO.replaced(build, f.parent.name)}
    if len(films) > 1:
        import needs as ND                                                 # (needs.py reads layouts with this program)
        films = {lot: f for lot, f in films.items() if not newer(build, lot) & set(films)} or films
        told = ND.told(P.id_path(sb_id, root)) if len(films) > 1 else ""
        films = {told: films[told]} if told in films else films
    return list(films.values())


def start_of(piece, sb_id, root=P.ROOT):
    """The layout a video starts from (its piece.md's header), or None. A version that mends another one goes on from that one's parts,
    which are animated; but a film that was laid out again since starts from the new layout. So does one
    whose layout was mended in its own file, while nobody has worked in the parts: when somebody has, their work stays, and blocking.py says
    which shots are otherwise in the layout now. When nothing says which of two layouts counts, one is named, and this program asks which (main)."""
    films, parent, line = find(sb_id, root), piece.get("parent"), []
    while len(films) == 1 and parent and parent not in line:              # up the line of versions: v4 mends v3, which mended v2
        line.append(parent)
        pdir = Path(P.id_path(parent, root) or ".")
        report = report_of(pdir)
        if report.get("layout") == P.rel(films[0], root):
            return films[0] if len(line) == 1 and as_written(pdir, report) and changed(report, films[0], root) != [] else None
        parent = (P.read_header(pdir / "piece.md")[0] or {}).get("parent") if (pdir / "piece.md").is_file() else None
    return films[-1] if films else None


# ---------------------------------------------------------------- the layout changed after the parts were made from it
def report_of(pdir):
    """What this program wrote of a piece's parts (checks/layout.json), or {}."""
    try:
        return json.loads((Path(pdir) / "checks" / REPORT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def came_from(pdir, root=P.ROOT):
    """The report of the layout that a piece's parts were made from: its own, or that of the version whose parts it goes on from
    (newpiece.py copies them), up the line; {} for parts that came from no layout, and for a piece that has none yet (empty starts)."""
    pdir, line, sb_id = Path(pdir), [], None
    parts = P.scene_parts(pdir) or [f for f in [pdir / "scene.js"] if f.is_file()]
    if not report_of(pdir) and len(P.unmade_parts(pdir)) == len(parts):
        return {}
    while (pdir / "piece.md").is_file() and pdir.name not in line:
        line.append(pdir.name)
        head = P.read_header(pdir / "piece.md")[0] or {}
        sb_id = sb_id or head.get("storyboard")
        report = report_of(pdir) if head.get("storyboard") == sb_id else {}
        if report or not head.get("parent"):
            return report
        pdir = Path(P.id_path(head["parent"], root) or ".")
    return {}


def as_written(pdir, report):
    """True while every part of a piece stands as this program wrote it: nobody has worked in one."""
    files = {Path(pdir) / name: was for name, was in (report.get("parts") or {}).items()}
    return bool(files) and all(f.is_file() and sha1(f.read_text(encoding="utf-8")) == was for f, was in files.items())


def codes(lay):
    """{shot: a hash of its code in the layout, its helpers and its rows of the tables with it}: comments and spaces are none of it."""
    return {s[0]: sha1(" ".join(blank(lay.part([s[0]]), strings=False).split()))[:12] for s in lay.shots}


def changed(report, film, root=P.ROOT):
    """The shots that this layout has otherwise than the one a report's parts were made from; None: it changed, and which shots cannot be
    told (it does not read now, or the report is older than the question)."""
    if report.get("layout") == P.rel(film, root) and report.get("layout_sha1") == sha1(Path(film).read_text(encoding="utf-8")):
        return []
    lay, was = Layout(film), report.get("of")
    if lay.bad or not was:
        return None
    now = codes(lay)
    return [s for s in dict.fromkeys([*now, *was]) if now.get(s) != was.get(s)]


def behind(pdir, root=P.ROOT, shots=None):
    """(what the layout that counts has otherwise than a piece's parts, in words, or ""; True while the parts stand as this program wrote
    them, so it may write them again). shots: ask of these only (one segment's)."""
    report = came_from(pdir, root)
    films = find(report["storyboard"], root) if report.get("storyboard") else []
    late = changed(report, films[0], root) if len(films) == 1 else []
    late = late if late is None or shots is None else [s for s in late if s in shots]
    if late == []:
        return "", False
    cid, kept = Path(pdir).name, as_written(pdir, report_of(pdir))
    which = "which shots cannot be told" if late is None else f"{'shot' if len(late) == 1 else 'the shots'} {', '.join(late)}"
    return (f"the layout changed after these parts were made from it: {which} ({P.rel(films[0], root)}). "
            + (f"Nobody has worked in the parts: python3 src/prod/layout.py {cid} writes them again" if kept else
               f"The parts are a maker's now: bring {'what changed' if late is None or len(late) > 1 else 'it'} in by hand, then say so: python3 src/prod/layout.py {cid} --brought "
               + ("all" if late is None else ",".join(late)))), kept


def brought(pdir, letters, film, root, say):
    """--brought: these shots stand in a maker's parts as the layout has them now. It goes into the piece's own report."""
    report, lay = came_from(pdir, root), Layout(film)
    if not report or lay.bad:
        return say("ERROR", "layout", f"{pdir.name}'s parts were made from no layout: there is nothing to bring in" if not report else f"the layout does not read: {lay.bad[0]}")
    now, late, was = codes(lay), changed(report, film, root), report.get("of")
    names = list(now) if letters == "all" else [s.strip() for s in letters.split(",") if s.strip()]
    if not names or [s for s in names if s not in now]:
        return say("ERROR", "layout", f"the layout has no shot {', '.join(s for s in names if s not in now) or '(none is named)'}: --brought A,K, or all")
    if not was and letters != "all":
        return say("ERROR", "layout", "which shots changed cannot be told (these parts were written before the program kept it): look at every shot, then --brought all")
    of = now if letters == "all" else {**was, **{s: now[s] for s in names}}
    left = [s for s in dict.fromkeys([*now, *of]) if now.get(s) != of.get(s)]
    write_report(pdir, {**report, "piece": pdir.name, "of": of, "parts": report_of(pdir).get("parts") or {},
                        **({} if left else {"layout": P.rel(film, root), "layout_sha1": sha1(film.read_text(encoding="utf-8"))})})
    done = [s for s in names if late is None or s in late]
    print(f"OK layout {pdir.name}: {P.plural(len(done), 'shot')} brought in ({', '.join(done) or 'none was otherwise'})" + (f"; still otherwise in the layout: {', '.join(left)}" if left else ""))


def write_report(pdir, report):
    f = Path(pdir) / "checks" / REPORT
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")


def held(lay, sb_path):
    """What does not fit between the layout's table and the storyboard's shots: [(shot, message)]. Shots that follow each other and moved alike
    are said once: after a revision that put one beat in, every shot behind it stands that beat's length later."""
    rows = {r["id"]: (float(r["start"]), float(r["end"])) for r in H.table(sb_path, "Timing sheet", strict=True) if r["track"] == "shot"}
    out, seen, runs = [], set(), []                                        # runs: [how far, its shots]
    for n, a, b, _, best in lay.shots:
        if n in seen:
            out.append((n, "stands twice in the layout's table"))
        seen.add(n)
        if n not in rows:
            out.append((n, "is no shot of the storyboard"))
        elif abs(rows[n][0] - a) > .005 or abs(rows[n][1] - b) > .005:
            far, alike = round(rows[n][0] - a, 2), abs(rows[n][1] - rows[n][0] - b + a) < .005
            if alike and runs and runs[-1][0] == far:
                runs[-1][1].append(n)
            else:
                runs.append([far if alike else None, [n]])
            out.append((n, f"the layout has it from {a:.2f} to {b:.2f}, the storyboard from {rows[n][0]:.2f} to {rows[n][1]:.2f}: the storyboard is the clock"))
        else:
            runs.append([None, []])
        if not a <= best < b:
            out.append((n, f"the second that shows it best, {best:g}, is not in it"))
    for far, ns in (r for r in runs if len(r[1]) > 2):
        first = next(i for i, (n, _) in enumerate(out) if n == ns[0])
        out = [x for x in out if x[0] not in ns or "the storyboard is the clock" not in x[1]]
        out.insert(first, (ns[0], f"to {ns[-1]}: these {len(ns)} shots stand {abs(far):.2f} s {'earlier' if far > 0 else 'later'} in the layout than in the storyboard, each as long as there: a beat before them was put in, "
                                  f"taken out or lasts otherwise. Every second they use moves by {far:+.2f}: in the table, in their functions, in what they share (what comes from MOMENTS has moved already)"))
    return out + [(n, "has no function in the layout: every shot of the storyboard is laid out") for n in rows if n not in seen]


def seconds(a, b, best, fps):
    return sorted({round(x, 4) for x in (a, best, (a + b) / 2, b - 1 / fps)})


def run(kit, sb_path, files, jobs, root=P.ROOT):
    """Run [(code, its functions, [seconds], span)] with these files loaded after the kit: (the results, what did not load) or (None, why)."""
    head = P.read_header(sb_path)[0]
    fmt, _ = P.load_component("format", head["format"], root)
    canvas = fmt.get("canvas") if isinstance(fmt.get("canvas"), list) else [1920, 1080]
    return DC.run(kit, [{"code": c, "names": names, "at": at, "span": list(span)} for c, names, at, span in jobs], canvas, fmt.get("fps") or 24,
                  head.get("duration_s") or 10, P.moments_of(sb_path)[0], files=files, root=root, want="painted")


def played_by(path):
    """The loops of the kit that the layout's first comment names ("played by LOOPS.<name>")."""
    head = itertools.takewhile(lambda l: l.startswith("//") or not l.strip(), Path(path).read_text(encoding="utf-8").split("\n"))
    return list(dict.fromkeys(a or b for a, b in re.findall(r"\bLOOPS\.(\w+)|--loop=(\w+)", "\n".join(head))))


def sheets(lay, sb, root, say, loop=None, a=None, b=None, at_a_desk=False):
    """The rough film as it runs, to look through (the producer for the needs list, the director at the look): running sheets, drawn from a copy
    of the kit, in the lot's checks/run/ (on the disk only)."""
    import desk as DK
    import kitcheck as KC
    names, season = [loop] if loop else played_by(lay.path), K.season_of(sb.stem)
    if len(names) != 1:
        return say("ERROR", "layout", f"which loop of the kit plays {P.rel(lay.path, root)}? " + ("Its first comment names " + " and ".join(names) if names else
                   'Its first comment names none ("played by LOOPS.<name>")') + ": --loop=<name>")
    a, b = lay.shots[0][1] if a is None else a, lay.shots[-1][2] if b is None else b
    times = [round(a + i * STEP, 2) for i in range(int((b - a) / STEP + 1 - 1e-6))]
    out, kit = lay.path.parent / "checks" / "run", K.of_season(sb.stem, root)
    out.mkdir(parents=True, exist_ok=True)

    def one(some):
        f = out / f"run-{some[0]:06.2f}.jpg"
        f.unlink(missing_ok=True)
        code, lines = RL.run_render([f"--brand={kit['brand']}", *KC.canvas_args(season, root), f"--loop={names[0]}", "--sheet=" + ",".join(f"{t:g}" for t in some),
                                     f"--cols={COLS}", f"--w={WIDE}", "--labels", f"--out={f}"], long=True)
        return some, f, "" if not code and f.is_file() else RL.why(lines)[0]
    with DK.drawn_from():
        if not at_a_desk:                                                  # (main sits at the desk already)
            DK.still(kit, root)
        with ThreadPoolExecutor(AT_ONCE) as pool:
            for some, f, why in pool.map(one, [times[i:i + ON_A_SHEET] for i in range(0, len(times), ON_A_SHEET)]):
                say("ERROR", "sheet", f"{some[0]:g} to {some[-1]:g} s: {why}") if why else print(f"MADE sheet {P.rel(f, root)}: {some[0]:g} to {some[-1]:g} s")


def sha1(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("id", help="a storyboard ID (check the layout) or a content ID (check it, then write the parts)")
    ap.add_argument("--file", help="the layout, when it does not stand at build/<lot>/layout-<storyboard_id>.js")
    ap.add_argument("--desk", metavar="SEASON/LOT", help="a storyboard's layout, tried with the files on this lot's desk (desk.py)")
    ap.add_argument("--brought", metavar="A,K|all", help="these shots, which the layout has otherwise now, were brought into a maker's parts by hand")
    ap.add_argument("--sheets", action="store_true", help="the rough film as it runs, in running sheets")
    ap.add_argument("--from", dest="start", type=float, help="with --sheets: from this second on")
    ap.add_argument("--to", dest="end", type=float, help="with --sheets: up to this second")
    ap.add_argument("--loop", help="with --sheets: the loop of the kit that plays the layout, when its first comment does not name one")
    a = ap.parse_args(argv)
    n = {"errors": 0, "shots": 0, "parts": 0, "same": 0}

    def say(level, rid, msg):
        print(f"{level} {rid} {msg}")
        n["errors"] += level == "ERROR"

    def done():
        print(json.dumps(n))
        return 1 if n["errors"] else 0
    pdir = P.id_path(a.id, root) if "-sb" not in a.id else None
    piece = P.read_header(pdir / "piece.md")[0] if pdir and (pdir / "piece.md").is_file() else None
    sb_id = piece.get("storyboard") if piece else a.id
    sb = P.id_path(str(sb_id), root) if pdir is None or piece else None
    if sb is None or not sb.is_file():
        say("ERROR", "layout", f"no {'piece' if pdir else 'storyboard'} {a.id}")
        return done()
    why = OUT.closed(pdir, piece, root) if piece else None
    if why:
        say("ERROR", "layout", why)
        return done()
    files = [Path(a.file) if Path(a.file).is_absolute() or Path(a.file).is_file() else Path(root) / a.file] if a.file else find(sb_id, root)
    if len(files) != 1 or not files[0].is_file():
        say("ERROR", "layout", f"no layout: content/{K.season_of(sb_id)}/build/<lot>/layout-{sb_id}.js (or --file). A film without one is blocked by its makers (VP14)" if not files or a.file else
            "more than one layout counts: " + ", ".join(P.rel(f, root) for f in files) + f". Say which one: --file; or once for every program: {ONCE}")
        return done()
    if a.desk:
        why = DC.sit(a.desk, root) if pdir is None else f"--desk goes with a storyboard ({sb_id}): a video's parts are made with the kit as it is, so the lot hands in first (desk.py)"
        if why:
            say("ERROR", "layout", why)
            return done()
    if a.brought is not None:
        if piece is None:
            say("ERROR", "layout", "--brought is said of a piece (its content ID)")
        else:
            brought(pdir, a.brought, files[0], root, say)
        return done()
    lay, kit = Layout(files[0]), K.of_season(sb_id, root)
    for msg in lay.bad:
        say("ERROR", "layout", msg)
    if not lay.bad:
        for shot, msg in held(lay, sb):
            say("ERROR", shot, msg)
        for name, call in lay.left_behind():
            say("WARN", name, f"no shot uses it, and its value is a call: {call}(…). Only what a shot uses goes into its part, so what {call} sets is set in no part. When the shots need it, "
                              f"let each of them name {name}, or something that each of them uses")
    if n["errors"]:
        return done()
    if a.sheets:
        sheets(lay, sb, root, say, a.loop, a.start, a.end, bool(a.desk))
        return done()
    n["shots"], fps = len(lay.shots), P.load_component("format", P.read_header(sb)[0]["format"], root)[0].get("fps") or 24
    at = {s[0]: seconds(s[1], s[2], s[4], fps) for s in lay.shots}
    jobs = [(f"{s[3]}(sec, sec)", [s[3]], at[s[0]], s[1:3]) for s in lay.shots]
    first, more = run(kit, sb, [files[0]], jobs, root)
    if first is None:
        say("WARN", "layout", f"its shots were not run: {more}")
    for name, why in more if first is not None else []:
        say("ERROR" if name == files[0].name else "WARN", name, f"did not load without a picture: {DC.words(why)}")
    if n["errors"]:
        return done()                                                      # (its shots would only say the same once more, in other words)
    for s, got in zip(lay.shots, first or []):
        if got["state"] in ("stops", "unread"):
            say("ERROR", s[0], f"stops the picture: {DC.words(got['message'])}")
        elif len(got.get("painted") or []) < len(at[s[0]]):
            say("WARN", s[0], f"was run at {len(got.get('painted') or [])} of its {len(at[s[0]])} seconds: {DC.words(got.get('message')) or 'it takes long here'}")
    if n["errors"]:
        return done()
    # what touches what: for the sound, and his legs are counted before anybody animates them (a fault here stops no part: it is mended with the motion)
    from cuecheck import event_names
    asked, events = event_names(sb), []
    if lay.events and first is not None:
        events, bad, _ = EV.ask(kit, sb, [files[0]], "[" + ", ".join("..." + EVENTS_OF.format(lay.all[i]["names"][0]) for i in lay.events) + "]", root, places=False)
        for shot, msg in bad:
            say("ERROR", shot, msg)
        floor = EV.floors(root)
        for level, shot, msg in EV.said_of(EV.legs(events, fps, floor), floor):
            say(level, shot, msg)
    lost = EV.not_given(asked, events)
    if lost:
        say("WARN", "-", f"events the sound rows name and the layout does not give: {lost}: rows of its table …EVENTS, or the maker's with the motion (storyboard-long.md §7c)")
    if pdir is None:
        if not n["errors"]:
            import needs as ND                                             # (needs.py reads layouts with this program)
            print(f"OK layout {P.rel(files[0], root)}: {n['shots']} shots, as the storyboard has them" + ("; each runs at its first and last frame, its middle and its best second" if first is not None else ""))
            if ND.asked(sb) and not ND.file_of(sb).is_file():
                print(f"INFO - next: the needs list (VP11a), on the stills of this layout, while the lot is open: storyboard-long.md §7b, then python3 src/prod/needs.py {sb_id}")
        return done()

    # ---------- into the part files ----------
    before = n["errors"]
    segs = P.segments_of(sb) if P.rules_of(piece["format"], root).get("segments") else []
    parts = [(P.SEGMENT_FILE.format(n=g["n"]), g, [s[0] for s in lay.shots if g["a"] / 100 - .005 <= s[1] < g["b"] / 100 - .005]) for g in segs] or [("scene.js", None, [s[0] for s in lay.shots])]
    wrote, came = report_of(pdir).get("parts") or {}, came_from(pdir, root)
    late, texts = changed(came, files[0], root) if came else None, {}
    for name, g, letters in parts:
        old = (pdir / name).read_text(encoding="utf-8") if (pdir / name).is_file() else None
        if old is not None and P.SEGMENT_STUB not in old and sha1(old) != wrote.get(name):
            mine = None if late is None else [s for s in late if s in letters]
            say("ERROR", name, "is a maker's: it is neither the empty start nor what this program wrote. Nothing is written; "
                + ("bring what changed in the layout into it by hand" if mine is None else f"bring what changed in the layout into it by hand: {', '.join(mine)} (then: --brought {','.join(mine)})" if mine else
                   "and none of its shots changed in the layout since they came from it"))
        if not letters:
            say("ERROR", name, "no shot of the layout begins in this segment")
        what = f"segment {g['n']}, \"{g['name']}\" ({g['a'] / 100:.2f}-{g['b'] / 100:.2f}), of {a.id}" if g else f"{a.id}"
        texts[name] = f"// {name}: {what}. From the storyboard {sb_id}.\n{HEAD.format(layout=P.rel(files[0], root))}(() => {{\n{lay.part(letters)}\n}})();\n"
    if n["errors"] > before:
        return done()
    # every shot, run from its part: it paints what it paints in the layout. The parts are tried beside the piece and put into it with their
    # record at the very end: a call that is cut off here (it takes minutes when much is drawn) leaves nothing behind
    with tempfile.TemporaryDirectory(prefix="layout-") as tmp:
        for name, text in texts.items():
            (Path(tmp) / name).write_text(text, encoding="utf-8")
        second, more = run(kit, sb, [Path(tmp) / name for name in texts], [("drawWorld(sec)", ["drawWorld"], at[s[0]], s[1:3]) for s in lay.shots], root)
    for name, why in more if second is not None else []:
        if name in texts:
            say("ERROR", name, f"does not load: {DC.words(why)}")
    for s, x, y in zip(lay.shots, first or [], second or []):
        if x.get("painted") and x.get("painted") == y.get("painted"):
            n["same"] += 1
        elif x.get("painted"):
            say("ERROR", s[0], f"does not paint in its part what it paints in the layout: {DC.words(y.get('message')) or 'read the two beside each other'}")
    for name, text in texts.items():
        (pdir / name).write_text(text, encoding="utf-8")
    write_report(pdir, {"piece": a.id, "storyboard": sb_id, "layout": P.rel(files[0], root), "layout_sha1": sha1(files[0].read_text(encoding="utf-8")),
                        "parts": {name: sha1(text) for name, text in texts.items()}, "of": codes(lay), "shots": n["shots"], "same": n["same"]})
    n["parts"] = len(texts)
    for name, msg in P.check_parts(pdir, sb)[0] if segs else []:
        say("ERROR", name, msg)
    for name, g, letters in parts:
        print(f"OK {name} {P.plural(len(letters), 'shot')} ({', '.join(letters)}), {len(texts[name].splitlines())} lines")
    held_to = f"{n['same']} of {n['shots']} shots paint the same from their part as from the layout" if first and second else "the shots are in their parts, and nothing held them to the layout: look at the pack beside it"
    print(f"INFO layout {held_to}." + (f" Next: python3 src/prod/blocking.py {a.id} (the pack: VP14 is done with it)" if not n["errors"] else ""))
    return done()


if __name__ == "__main__":
    sys.exit(main())
