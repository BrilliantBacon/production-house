#!/usr/bin/env python3
"""redraft.py: carry a storyboard over to a new revision of the script (function VP10 storyboard). A library:
`python3 src/prod/sbdraft.py <season_id> --episodes <n> --revision` runs it.

Why: a revision of the script can move nearly every beat and change few of them, and the director would type every row again.

What it does with an episode the revision changed:
- the storyboard as it stands is set aside under the revision it was made from (old/<storyboard_id>-rev-A.md, in the episode's folder);
- the script of that older revision is read out of the project's git (the lock's record names its hash), and its beats are
  held against the new ones, by their words;
- the page is carried over: where a beat kept its words, everything that lies in it keeps the director's words, and every
  second in it moves with it: the read, the shots and their lines, the cuts, the sounds and their contacts, the moments,
  the claims, the segments, the calls. The script's own parts (the story, its notes, the header) are the new script's;
- what hangs on a beat that is new, changed or has another length is marked with "<revision B …>" on its own line: its seconds are
  a guess, and the director stages it again and takes the mark out. sbcheck.py finds a mark that is left (S7). A row whose beat
  is gone is dropped (the page set aside still has it).
Which numbers in the director's words are seconds: one with decimals and no unit behind it (18.40, 26.0), from 10 on, or
inside the shot whose line it stands in, or with two decimals outside a call; and a whole number that stands alone in a call,
inside its shot (`whoosh(97)`). Any other second written as a whole number stays as it is.
"""
import sys

sys.dont_write_bytecode = True

import difflib                           # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import scriptlib as SL                   # noqa: E402

SAME, LENGTH, CHANGED, NEW, GONE = "same", "length", "changed", "new", "gone"
BED = 12.0                              # seconds: a sound longer than this runs under several beats
LETTERS = [c for c in "ABCDEFGHIJKLMNOQUWYZ"] + ["A" + c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"] + ["B" + c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
UNIT = (r"(?!\d|\.\d|\s*(?:px|%|°|×|x\b|times\b|body|of (?:it|the|his|him)\b|d[bB]|LUFS|LU\b|LRA|k?Hz|fps|m\b|cm\b|zoom)|\s*s\b|\s*seconds?\b)")
SECOND_RE = re.compile(r"(?<![\w.])(?<![\s(\[]-)(?<![\s(\[]−)(\d{1,3}\.\d{1,2})" + UNIT)
ALONE_RE = re.compile(r"(?<=[(,])(\s*)(\d{2,3})(?=\s*[,)])")                                                              # in a call: `whoosh(97)`
AT_RE = re.compile(r"((?:\bat|\bfrom|\bto|\bby|\buntil|\bcontacts?(?: at)?)\s+)(\d{1,3}\.\d{1,2})(?=\s*s\b)")        # "at 12.5 s": a second, though it has its unit
BEATS_RE = re.compile(r"\b([Bb]eats?\s+)(\d+(?:(?:\s*,\s*|\s+and\s+|\s+to\s+|\s*[–-]\s*)\d+)*)")
READ_RE = re.compile(r"\bR(\d+)\b")
SHOT_LINE_RE = re.compile(r"^(\s*-\s*\**)([A-Z]{1,2})(\**\s+)(\d+(?:\.\d+)?)(\s*[–-]\s*)(\d+(?:\.\d+)?)(.*)$")


def older_script(season, revision, root=P.ROOT):
    """(the text of the script's older revision, None) out of the project's git, or (None, why not). The lock's record says the
    hash of what it wrote: nothing else counts as that revision."""
    path = SL.script_path(season, root)
    if path is None:
        return None, f"{season} has no movie script"
    want = [r.get("hash") for r in R.load(path) if r.get("function") == SL.LOCK and r.get("revision") == revision and r.get("verdict") == "pass"]
    if not want:
        return None, f"no record says what revision {revision} of the script was"
    git = lambda *a: subprocess.run(["git", "-C", str(path.parent), *a], capture_output=True, text=True)          # noqa: E731
    for commit in git("log", "--format=%H", "--", path.name).stdout.split():
        text = git("show", f"{commit}:./{path.name}").stdout
        if text and R.text_hash(text) == want[-1]:
            return text, None
    return None, f"no commit of this project holds revision {revision} of {P.rel(path, root)} as it was locked"


def number(x, like):
    """x with as many decimals as `like` has, or as many as it takes, up to two: "18.40" → 12.40, "26.0" → 20.0 or 20.25."""
    n = len(like.partition(".")[2])
    while n < 2 and abs(round(x, n) - x) > 1e-6:
        n += 1
    return f"{x:.{n}f}"


def beats_told(old, new):
    """What a revision did to an episode's beats, in words: "beat 6 is new; 6 to 30 are 7 to 31 now, 3.00 s later"; "" when they are as
    they were."""
    clock = Clock(old, new, float(old[-1]["end"]), float(new[-1]["end"]))
    start = lambda beats: {int(b["n"]): float(b["start"]) for b in beats}                                       # noqa: E731
    was, now, out = start(old), start(new), []

    def several(ns, one, many):
        parts = []
        for n in sorted(ns):                                                           # 3, 4, 5, 9 -> "3 to 5 and 9"
            if parts and parts[-1][1] == n - 1:
                parts[-1][1] = n
            else:
                parts.append([n, n])
        said = [str(a) if a == b else f"{a} and {b}" if b == a + 1 and len(parts) == 1 else f"{a} to {b}" for a, b in parts]
        return "" if not ns else f"beat {ns[0]} {one}" if len(ns) == 1 else f"beats {' and '.join(filter(None, [', '.join(said[:-1]), said[-1]]))} {many}"
    state = lambda k: [n for n, (s, _) in clock.new.items() if s == k]                                          # noqa: E731
    out += [several(state(NEW), "is new", "are new"), several([o for o, n in clock.beat.items() if n is None], "is gone", "are gone"),
            several(state(CHANGED), "says something else", "say something else")]
    ends = {int(b["n"]): float(b["end"]) for b in new}
    out += [f"beat {n} lasts {ends[n] - now[n]:.2f} s, not {long_:.2f}" for n, (s, long_) in clock.new.items() if s == LENGTH]
    runs = []                                                                          # beats that follow each other and moved alike: [first, last, how many numbers, how many seconds]
    for o, n in sorted((o, n) for o, n in clock.beat.items() if n is not None):
        step = (n - o, round(now[n] - was[o], 2))
        if runs and runs[-1][1] == o - 1 and runs[-1][2] == step:
            runs[-1][1] = o
        else:
            runs.append([o, o, step])
    for a, b, (by, late) in runs:
        when = f"{abs(late):.2f} s {'later' if late > 0 else 'earlier'}" if late else ""
        if by:
            out.append((f"{a} is {a + by} now" if a == b else f"{a} to {b} are {a + by} to {b + by} now") + (f", {when}" if when else ""))
        elif when:
            out.append((f"beat {a} begins " if a == b else f"beats {a} to {b} begin ") + when)
    return "; ".join(x for x in out if x)


class Clock:
    """The older script's seconds and beats, in the new script's."""

    def __init__(self, old, new, old_length, new_length):
        words = lambda b: " ".join(re.findall(r"\w+", b["what"].lower()))                                      # noqa: E731
        t = lambda b, k: float(b[k])                                                                           # noqa: E731
        self.pieces, self.beat, self.new = [], {}, {}                  # (from, to, new from, new to, state) · old beat -> new beat · new beat -> (state, its old length)
        self.old, self.now = old, new
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [words(b) for b in old], [words(b) for b in new], autojunk=False).get_opcodes():
            if tag == "equal" or tag == "replace" and i2 - i1 == j2 - j1:
                for i, j in zip(range(i1, i2), range(j1, j2)):
                    o, n = old[i], new[j]
                    long_ = round(t(o, "end") - t(o, "start"), 3)
                    state = CHANGED if tag == "replace" else SAME if abs(long_ - (t(n, "end") - t(n, "start"))) < .001 else LENGTH
                    self.put(t(o, "start"), t(o, "end"), t(n, "start"), t(n, "end"), state)
                    self.beat[int(o["n"])], self.new[int(n["n"])] = int(n["n"]), (state, long_)
                continue
            at = t(old[i1], "start") if i1 < len(old) else t(old[-1], "end")
            here = t(new[j1], "start") if j1 < len(new) else t(new[-1], "end")
            a, b = (at, t(old[i2 - 1], "end")) if i2 > i1 else (at, at)
            c, d = (here, t(new[j2 - 1], "end")) if j2 > j1 else (here, here)
            self.put(a, b, c, d, GONE if tag == "delete" else NEW if tag == "insert" else CHANGED)
            for j in range(j1, j2):
                self.new[int(new[j]["n"])] = (NEW if tag == "insert" else CHANGED, None)
            for i in range(i1, i2):
                mid = self.at((t(old[i], "start") + t(old[i], "end")) / 2)
                self.beat[int(old[i]["n"])] = next((int(n["n"]) for n in new[j1:j2] if t(n, "start") <= mid < t(n, "end")), None)
        a, b = t(old[-1], "end"), t(new[-1], "end")                    # after the story: the end screen
        if old_length > a or new_length > b:
            self.put(a, old_length, b, new_length, SAME)
        self.length = new_length

    def put(self, a, b, c, d, state):
        self.pieces.append((a, b, c, d, state))

    def at(self, t, end=False):
        """An old second, in the new script. end: it ends something (a shot, a sound): at a border it belongs to what lies before it."""
        for a, b, c, d, _ in self.pieces if not end else reversed(self.pieces):
            if (a <= t < b) if not end else (a < t <= b):
                return round(t + c - a if abs((d - c) - (b - a)) < .001 else c + (t - a) * (d - c) / (b - a), 3)
        return self.length if self.pieces and t >= self.pieces[-1][1] else 0.0

    def gone(self, a, b):
        """Everything between two old seconds is of beats the new script does not have."""
        inside = [p for p in self.pieces if min(b, p[1]) - max(a, p[0]) > .01] or [p for p in self.pieces if p[0] <= a < p[1]]
        return bool(inside) and all(p[4] == GONE for p in inside)

    def cut(self, a, b):
        """Beats the new script does not have lie between two old seconds."""
        return any(p[4] == GONE and min(b, p[1]) - max(a, p[0]) > .01 for p in self.pieces)

    def guessed(self, t, end=False):
        """The new beat an old second falls in, when its place there is a guess: the beat is new, changed or of another length.
        None where it is known: in a beat that is as it was, at the border of one that only lasts longer or shorter, and where a
        thing ends as a beat that is as it was begins."""
        k = next((i for i, p in enumerate(self.pieces) if (p[0] <= t < p[1] if not end else p[0] < t <= p[1])), None)
        if k is None or self.pieces[k][4] in (SAME, GONE):
            return None
        a, b, _, _, state = self.pieces[k]
        after = self.pieces[k + 1][4] if k + 1 < len(self.pieces) else SAME
        if min(abs(t - a), abs(t - b)) < .001 and (state == LENGTH or end and after in (SAME, LENGTH)):
            return None
        x = self.at(t, end)
        inside = (lambda n: float(n["start"]) < x <= float(n["end"])) if end else (lambda n: float(n["start"]) <= x < float(n["end"]))
        return next((int(n["n"]) for n in self.now if inside(n)), None)

    def beats(self, a, b, states=(CHANGED, NEW, LENGTH)):
        """The new beats between two NEW seconds that are not as they were."""
        return [int(n["n"]) for n in self.now if self.new[int(n["n"])][0] in states
                and (min(b, float(n["end"])) - max(a, float(n["start"])) > .01 or a == b and float(n["start"]) <= a < float(n["end"]))]


class Carry:
    """One storyboard, carried from revision `was` of the script to revision `now`. fresh: the draft as the program writes it for the new one."""

    def __init__(self, page, fresh, clock, was, now, notes=()):
        self.c, self.was, self.now, self.fresh = clock, was, now, fresh
        self.labels = [f"- **{x}:**" for x in notes]
        self.again, self.dropped, self.kept, self.shots, self.new_shots = {}, {}, {}, {}, []        # again, dropped, kept: the rows, in the page's order
        self.lines = page.replace("\r\n", "\n").split("\n")
        self.touched = set()                                            # the beats whose guessed seconds stand in the words read last

    # ---------- seconds and beats in the director's words ----------
    def second(self, m, span, in_call):
        text, t = m.group(1), float(m.group(1))
        a, b = span or (None, None)
        if t > self.c.pieces[-1][1] + .001 or not (t >= 10 or span and a - .5 <= t <= b + .5 or not in_call and len(text.partition(".")[2]) == 2):
            return text
        return self.moved(t, text, bool(span) and abs(t - b) < .001)

    def moved(self, t, text, end=False):
        n = self.c.guessed(t, end)
        if n:
            self.touched.add(n)
        return number(self.c.at(t, end), text)

    def words(self, text, span=None):
        """The director's words with their seconds and beats moved: the text, and the calls in it, each by its own rule."""
        out, self.touched = [], set()
        for k, part in enumerate(re.split(r"(`[^`\n]*`)", text)):
            part = SECOND_RE.sub(lambda m: self.second(m, span, k % 2), part)
            if k % 2 and span:
                part = ALONE_RE.sub(lambda m: m.group(1) + (self.moved(int(m.group(2)), m.group(2)) if span[0] - .5 <= int(m.group(2)) <= span[1] + .5
                                                            and int(m.group(2)) >= 10 else m.group(2)), part)
            if not k % 2:
                part = AT_RE.sub(lambda m: m.group(1) + self.moved(float(m.group(2)), m.group(2)), part)
                part = BEATS_RE.sub(lambda m: m.group(1) + re.sub(r"\d+", lambda n: str(self.c.beat.get(int(n.group(0))) or n.group(0)), m.group(2)), part)
                part = READ_RE.sub(lambda m: f"R{self.c.beat.get(int(m.group(1))) or m.group(1)}", part)
            out.append(part)
        return "".join(out)

    # ---------- the marks ----------
    def mark(self, a, b, cut=False, row=None, states=(CHANGED, NEW, LENGTH), also=()):
        """" <revision B …>" for a row between two new seconds, or "". also: more beats it hangs on (the seconds in its words)."""
        mine = {n for n in {*self.c.beats(a, b, states), *also} if self.c.new[n][0] in states}
        words = sorted(n for n in mine if self.c.new[n][0] != LENGTH)
        length = sorted(mine - set(words))
        if not words and not length and not cut:
            if row:
                self.kept[row] = 1
            return ""
        if row:
            self.again[row] = 1
        told = [f"beat{'s' if len(words) > 1 else ''} {', '.join(map(str, words))} {'are' if len(words) > 1 else 'is'} new or changed"] if words else []
        told += [f"beat {n} lasts {self.lasts(n):.2f} s, it was {self.c.new[n][1]:.2f}" for n in length]
        told += [f"beats of revision {self.was} that were here are gone"] if cut else []
        return f" <revision {self.now}: {'; '.join(told)}: stage it again>"

    def lasts(self, n):
        b = next(b for b in self.c.now if int(b["n"]) == n)
        return float(b["end"]) - float(b["start"])

    # ---------- the page ----------
    def page(self):
        section, k = "", 0
        mine = {}                                                       # the sections, in the page's order
        for line in self.lines:
            m = re.match(r"^(#{1,3})\s+(.*)$", line)
            if m and len(m.group(1)) < 4:
                section = H.heading_name(m.group(2)) if len(m.group(1)) > 1 else "title"
            mine.setdefault(section, []).append(line)
        fresh = {}
        for line in self.fresh.split("\n"):
            m = re.match(r"^(#{1,3})\s+(.*)$", line)
            if m:
                k = H.heading_name(m.group(2)) if len(m.group(1)) > 1 else "title"
            fresh.setdefault(k, []).append(line)
        self.new = fresh
        self.read_shots(mine.get("timing sheet") or [])
        parts = {}
        for name, lines in mine.items():
            do = {"title": lambda x: fresh["title"], "script": lambda x: fresh.get("script", x), "shots": self.shot_lines, "timing sheet": self.sheet,
                  "the moments": self.moments, "must be seen": self.claims, "assumptions and notes for the producer": self.old_notes,
                  "rulings after the blocking": lambda x: fresh.get("rulings after the blocking", x), "his looks by the second": self.looks,
                  "new assets": lambda x: x}.get(name, self.prose)
            parts[name] = do(lines)
        order = list(parts)
        for before, name in zip([None, *fresh], fresh):                  # a section the old page did not have (his looks by the second): the draft's
            if name not in parts and before in order:
                parts[name] = fresh[name]
                order.insert(order.index(before) + 1, name)
        return "\n".join(line for name in order for line in parts[name]).rstrip("\n") + "\n"

    def prose(self, lines):
        given = {next((x for x in self.labels if line.startswith(x)), None): line for part in self.new.values() for line in part}
        got = []
        for line in lines:
            label = next((x for x in self.labels if line.startswith(x)), None)
            if label and given.get(label):
                got.append(given[label])                                # the script's own words: the new script's
                continue
            m = re.match(r"^(- \*\*The thumbnail's time:\*\*\s*)(\d+(?:\.\d+)?)(.*)$", line)
            if m:
                t = self.c.at(float(m.group(2)))
                rest = self.words(m.group(3))
                got.append(f"{m.group(1)}{t:.2f}{rest}{self.mark(t, t, also=self.touched)}")
                continue
            got.append(self.told_line(line))
        return got

    def told_line(self, line):
        """A line of plain words, with its seconds moved. One that names a second of a beat that is not as it was says so."""
        text = self.words(line)
        n = sorted(self.touched)
        return text + (f" <revision {self.now}: the seconds in beat{'s' if len(n) > 1 else ''} {', '.join(map(str, n))} are a guess: say them again>" if n else "")

    def old_notes(self, lines):
        said = f"<revision {self.now}: these notes were written for revision {self.was}, with its beats and seconds: keep what still holds, and take out the rest>"
        return [lines[0], said, *lines[1:]]

    def read_shots(self, sheet):
        """{letter: (old from, old to)}: the shots of the page, by its timing sheet."""
        for line in sheet:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(cells) == 5 and cells[3] == "shot" and P.NUM_RE.match(cells[1]) and P.NUM_RE.match(cells[2]):
                self.shots[cells[0]] = (float(cells[1]), float(cells[2]))
        self.cuts = sorted({t for s in self.shots.values() for t in s})
        free = [x for x in LETTERS if x not in self.shots]
        for a, b, c, d, state in self.c.pieces:                         # a new beat between two shots has none of its own
            if state == NEW and d - c > .01 and a in self.cuts:
                self.new_shots.append((free.pop(0), c, d))

    def span(self, a, b):
        """The new (from, to) of a thing that lay between two old seconds."""
        return self.c.at(a), self.c.at(b, True)

    def new_shot(self, name, a, b):
        beats = ", ".join(map(str, self.c.beats(a, b)))
        return f"- {name} {a:.2f}–{b:.2f} [in: <the cut into it>] wide (face middle); event: <revision {self.now}: beat {beats} is new: its shot>; reaction: <…>; camera: <…>"

    def shot_lines(self, lines):
        got, waiting = [], list(self.new_shots)
        for line in lines:
            seg, m = P.SEGMENT_RE.match(line), SHOT_LINE_RE.match(line)
            if seg:
                a, b = float(seg.group(3)), float(seg.group(4))
                x, y = self.span(a, b)
                near = self.mark(max(0, y - .02), min(self.c.length, y + .02), states=(CHANGED, NEW))
                head, tail = line[:seg.start(3)], self.words(line[seg.end(4):])
                got.append(f"{head}{x:.2f}–{y:.2f}{tail}")
                if near:
                    got.append(f"<revision {self.now}: the end of segment {seg.group(1)} lies in a beat that is new or changed: say where it ends, and on what>")
                continue
            if not m or m.group(2) not in self.shots:
                got.append(self.told_line(line))
                continue
            name, (a, b) = m.group(2), self.shots[m.group(2)]
            if self.c.gone(a, b):
                self.dropped[f"shot {name}"] = 1
                continue
            x, y = self.span(a, b)
            while waiting and waiting[0][1] < x + .001:
                got.append(self.new_shot(*waiting.pop(0)))
            words = self.words(m.group(7), (a, b))
            got.append(f"{m.group(1)}{name}{m.group(3)}{x:.2f}{m.group(5)}{y:.2f}{words}{self.mark(x, y, self.c.cut(a, b), f'shot {name}', also=self.touched)}")
        at = next((i for i, x in enumerate(got) if re.match(r"^\s*-\s*\[out:", x)), len(got))
        return got[:at] + [self.new_shot(*x) for x in waiting] + got[at:]

    def sheet(self, lines):
        """The timing sheet. The reads are the new script's beats; every other row moves with the beat it lies in."""
        got, reads, done, rows = [], {}, False, []
        staged = {}                                                     # new beat -> the director's words for it
        for line in lines:
            m = re.match(r"^\|\s*R(\d+)\s*\|[^|]*\|[^|]*\|\s*read\s*\|(.*)\|\s*$", line)
            if m and self.c.beat.get(int(m.group(1))):
                staged.setdefault(self.c.beat[int(m.group(1))], m.group(2).strip())
        self.was_at = {self.c.beat[int(b["n"])]: (float(b["start"]), float(b["end"])) for b in self.c.old if self.c.beat.get(int(b["n"]))}
        for b in self.c.now:
            n, a, e = int(b["n"]), float(b["start"]), float(b["end"])
            state = self.c.new[n][0]
            self.touched = set()
            what = self.words(staged[n], self.was_at[n]) if state in (SAME, LENGTH) and n in staged else b["what"]
            rows.append(f"| R{n} | {a:.2f} | {e:.2f} | read | {what}{self.mark(a, e, row=f'beat {n}', also=self.touched)} |")
        cuts = set()
        for line in lines:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not (line.startswith("|") and len(cells) == 5 and P.NUM_RE.match(cells[1]) and P.NUM_RE.match(cells[2])):
                got.append(line)
                continue
            name, a, b, track, what = cells[0], float(cells[1]), float(cells[2]), cells[3], cells[4]
            if track == "read":
                if not done:
                    got += rows
                    done = True
                continue
            if track == "transition":
                c = next((t for t in self.cuts if a - .001 <= t <= b + .001), a)
                x = self.c.at(c, end=c >= self.c.pieces[-1][1] - .001)
                if self.c.gone(a, b) or round(x, 2) in cuts:
                    self.dropped[f"cut {name}"] = 1
                    continue
                cuts.add(round(x, 2))
                got.append(f"| {name} | {max(0, x - (c - a)):.2f} | {min(self.c.length, x + (b - c)):.2f} | {track} | {self.words(what, (a, b))} |")
                continue
            if self.c.gone(a, b):
                self.dropped[f"{track} {name}"] = 1
                continue
            (x, y), words = self.span(a, b), self.words(what, (a, b))
            row = None if track == "shot" else f"{track} {name}"
            if track != "shot" and y - x > BED:                          # a bed under several shots hangs on the beats it starts and ends in
                ends = {n for n in (self.c.guessed(a), self.c.guessed(b, True)) if n}
                mark = self.mark(x, x, row=row, also=self.touched | ends) if ends | self.touched else self.mark(-1, -1, row=row)
            else:
                mark = self.mark(x, y, self.c.cut(a, b), row, also=self.touched)
            got.append(f"| {name} | {x:.2f} | {y:.2f} | {track} | {words}{mark} |")
        if self.new_shots:
            free = max([int(n) for x in got for n in re.findall(r"^\|\s*X(\d+)\s*\|", x)] or [0]) + 1
            free = free if free > 9 else 10
            at = max((i for i, x in enumerate(got) if re.match(r"^\|[^|]*\|[^|]*\|[^|]*\|\s*shot\s*\|", x)), default=len(got) - 1) + 1
            more = []
            for i, (name, a, b) in enumerate(self.new_shots):
                more.append(f"| {name} | {a:.2f} | {b:.2f} | shot | wide (face middle): <revision {self.now}: beat {', '.join(map(str, self.c.beats(a, b)))} is new: its shot> |")
                if round(a, 2) not in cuts:
                    cuts.add(round(a, 2))
                    more.append(f"| X{free + i} | {a:.2f} | {a + .04:.2f} | transition | <the cut into {name}> |")
                if round(b, 2) not in cuts and b < self.c.length - .01:
                    cuts.add(round(b, 2))
                    more.append(f"| X{free + len(self.new_shots) + i} | {b:.2f} | {b + .04:.2f} | transition | <the cut out of {name}> |")
            got[at:at] = more
        return got

    def moments(self, lines):
        """The table of moments. In a list of seconds a number smaller than the one before it is a length (`42.10, 3.30`: when, how
        long), and so is every number of a row that says "how long": a length stays."""
        got = []
        for line in lines:
            m = re.match(r"^(\|[^|]*\|\s*)([\d.,;\s]*\d)(\s*\|)(.*?)(\s*\|\s*)$", line)
            if not m:
                got.append(self.told_line(line) if not line.startswith("|") else line)
                continue
            name, end, at, guessed = m.group(1).strip("| `"), self.c.pieces[-1][1], [], set()

            def one(x):
                t = float(x.group(0))
                if re.match(r"\s*how long\b", m.group(4), re.I) or at and t < at[-1]:
                    return x.group(0)
                at.append(t)
                n = self.c.guessed(t, t >= end)
                if n:
                    guessed.add(n)
                return number(self.c.at(t, t >= end), x.group(0))
            cell = re.sub(r"\d+(?:\.\d+)?", one, m.group(2))
            if at and all(self.c.gone(t, t) for t in at):
                self.dropped[f"moment {name}"] = 1
                continue
            words = re.sub(r"\((\d+(?:(?:, | and | to |–)\d+)*)(?=[);])", lambda x: "(" + re.sub(r"\d+", lambda n: str(self.c.beat.get(int(n.group(0))) or n.group(0)), x.group(1)),
                           self.words(m.group(4)))
            (self.again if guessed else self.kept)[f"moment {name}"] = 1
            n = sorted(guessed)
            mark = f" <revision {self.now}: beat{'s' if len(n) > 1 else ''} {', '.join(map(str, n))} {'are' if len(n) > 1 else 'is'} not as before: say {'its second' if len(at) < 2 else 'these seconds'} again>" if n else ""
            got.append(f"{m.group(1)}{cell}{m.group(3)}{words}{mark}{m.group(5)}")
        return got

    def looks(self, lines):
        got = []
        for line in lines:
            m = re.match(r"^\|\s*(\d+(?:\.\d+)?)\s*\|\s*(\d+(?:\.\d+)?)\s*\|(.*)$", line)
            if m:
                a, b = float(m.group(1)), float(m.group(2))
                line = f"| {self.c.at(a):.2f} | {self.c.at(b, end=b >= self.c.pieces[-1][1]):.2f} |{m.group(3)}"
            got.append(line)
        return got

    def claims(self, lines):
        got, open_ = [], []
        for line in lines:
            m = re.match(r"^\|\s*(P\d+)\s*\|\s*([^|]*?)\s*\|(.*)$", line)
            if not m:
                got.append(line if line.startswith("|") else self.told_line(line))
                continue
            name, at = m.group(1), m.group(2)
            r = re.match(r"^R(\d+)\b(.*)$", at)
            if r:
                n = self.c.beat.get(int(r.group(1)))
                if n is None:
                    self.dropped[f"claim {name}"] = 1
                    continue
                at, beats = f"R{n}{r.group(2)}", [n] if self.c.new[n][0] in (CHANGED, NEW) else []
            elif P.NUM_RE.match(at):
                t = float(at)
                if self.c.gone(t, t):
                    self.dropped[f"claim {name}"] = 1
                    continue
                x, n = self.c.at(t, t >= self.c.pieces[-1][1]), self.c.guessed(t, t >= self.c.pieces[-1][1])
                at, beats = f"{x:.2f}", [n] if n else []
            else:
                beats = []
            if beats:
                open_.append(f"{name} (beat {beats[0]})")
            (self.again if beats else self.kept)[f"claim {name}"] = 1
            got.append(f"| {name} | {at} |{m.group(3)}")
        if open_:
            last = max(i for i, x in enumerate(got) if x.startswith("|"))
            got[last + 1:last + 1] = ["", f"<revision {self.now}: these claims stand in beats that are new or changed, or have another length: {', '.join(open_)}. Say again what must be seen, and when>"]
        return got

    def to_stage(self):
        """The shots the director stages again: the marked ones, and those of new beats."""
        return [row.split()[-1] for row in self.again if row.startswith("shot ")] + [n for n, _, _ in self.new_shots]

    def told(self):
        """What the program says of a page it carried over: [line]."""
        out = []
        for k, word in (("beat", "beats"), ("shot", "shots"), ("sfx", "sounds"), ("moment", "moments"), ("claim", "claims")):
            keep, again = ([x.split()[-1] for x in rows if x.split()[0] == k] for rows in (self.kept, self.again))
            if keep or again:
                out.append(f"{word}: {len(keep)} kept" + (f"; {len(again)} to stage again: {', '.join(again)}" if again else ""))
        if self.new_shots:
            out.append("new shots, for new beats: " + ", ".join(f"{n} ({a:.2f}–{b:.2f})" for n, a, b in self.new_shots))
        if self.dropped:
            out.append("dropped with their beats: " + ", ".join(self.dropped).replace("sfx ", "sound "))
        return out
