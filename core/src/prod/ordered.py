"""ordered.py: which names do the build orders of a season give? (a library; functions VP10 and VP11)

A storyboard is written while its season is still built, so it names what is not there yet: a thing in a claim (`paper-boat.sail`), a
function of the kit (`boat(…)`), or a word given to one (`{ of: 'far-pier' }`). sbcheck.py waits for such a name when an order GIVES it:
    in the order's header       "elements", "helpers", "views"
    in its tables               the columns of names ("Name in the kit", "Parts with a name", "View", "Call", "Helper", …)
    as code in backticks        anywhere on its page: `holds: 'trumpet'` gives holds and trumpet
    in the lots' shared table   | Call | Whose | … on a page of the season that the order names in backticks: the rows whose "Whose" is
                                this lot. (Several lots built side by side: the producer settles the names once, for all of them and for the
                                storyboards that are written meanwhile.) A lot that has no order yet may stand there too.
A word in an order's prose is no name: "near" and "place" stand in almost every order, and every wrong camera of a page would wait for a
lot that knows nothing of it. The names come line by line, a table's row being a line: words that are only
wrong together (this framing at that place) are given only where they stand together.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import lots as LO                        # noqa: E402
import prodlib as P                      # noqa: E402
import scriptlib as SL                   # noqa: E402

ACTOR_RE = re.compile(r"[a-z][a-z0-9-]*(?:\.[a-z0-9-]+)*")                      # a thing or a part as a claim names it: box.lid
WORD_RE = re.compile(r"[A-Za-z_$][\w$]*(?:[.-][\w$]+)*")                        # a name in code: aCam, far-pier, box.lid
CODE_RE, FENCE_RE = re.compile(r"`([^`\n]+)`"), re.compile(r"(?ms)^```.*?^```[^\n]*$")
QUOTED_RE = re.compile(r"'([\w.-]+)'|\"([\w.-]+)\"")
PARTS, IN_KIT = "Parts with a name", "Name in the kit"
COLUMNS = {PARTS.lower(), IN_KIT.lower(), "element", "view", "call", "helper", "framing", "sound", "move"}
SHARED = ("Call", "Whose")
ASKED = "Asked of the scene kit"                                               # a storyboard's own table of what it needs and nobody has ordered
ASKED_COLS = ("What", "Shots", "What it must do", "New, or a change of")
ASKED_FORM = "| " + " | ".join(ASKED_COLS) + " |"


def scene_lot(lot, order=None):
    """True for a lot of the season's scene kit, or of a later round of it: by its name, or by what its order builds (lots.scene_kit)."""
    return lot == "kit" or lot.startswith("kit-") or order is not None and LO.scene_kit(order)


def of_scene_kits(rig, root=P.ROOT):
    """What of the kit is the scene kits' own: {a function: did a scene kit's lot build it?} by the "Built" tables of every report in the
    project, and {a drawing file (rig: their folder)} in which most of the functions a report names are."""
    import assets as AS
    built, files = {}, set()
    for f in sorted((Path(root) / "content").glob("*/build/report-*.md")):
        lot = f.name[len("report-"):-3]
        for word in AS.owners(AS.built_rows_of(f.parent, lot)):
            built[word] = built.get(word, True) and scene_lot(lot, f.with_name(f"order-{lot}.md"))
    for f in sorted(Path(rig).glob("*.js")):
        whose = [built[n] for n in AS.given(f.read_text(encoding="utf-8")) if n in built]
        if 2 * sum(whose) > len(whose):
            files.add(f.name)
    return built, files


def words_of(code):
    """The names in a piece of code: `juggle: { high, low }` -> juggle, high, low. Of a dotted one its pieces too (s.harp_low: harp_low)."""
    return {n for w in WORD_RE.findall(code) for n in (w, *w.split("."))}


def in_line(line):
    return set().union(*(words_of(c) for c in CODE_RE.findall(line)), {a or b for a, b in QUOTED_RE.findall(line)} if line.startswith("|") else set())


def in_cell(cell):
    """The names of a cell in a column of names: its code, its words in quotes, and what stands there as nothing but a name (hook, box-a)."""
    return in_line("|" + cell) | {p for p in (x.strip(" `*") for x in re.split(r"[,;]", cell)) if WORD_RE.fullmatch(p)}


class Given:
    """The names one lot's order gives (order: None for a lot that only the shared table names). ids: its "elements" and "helpers"; views;
    parts: the names a claim uses; calls: {a word of the column "Name in the kit": the parts of its row}; lines: [(its names in columns of
    names, all its names)], one for each line that gives any."""

    def __init__(self, order=None, shared=()):
        head = (P.read_header(order)[0] or {}) if order else {}
        self.ids, self.views = ({str(x) for k in keys for x in (head.get(k) if isinstance(head.get(k), list) else [])} for keys in (("elements", "helpers"), ("views",)))
        self.parts, self.calls, self.lines = [], {}, [({n}, {n}) for n in sorted(self.ids | self.views)] + list(shared)
        text = FENCE_RE.sub("", Path(order).read_text(encoding="utf-8")) if order else ""
        for cols, rows in SL.tables_in(text.split("\n")):
            for r in rows:
                own = set().union(*(in_cell(v) for c, v in r.items() if c.lower() in COLUMNS))
                self.lines.append((own, own.union(*map(in_line, ("|" + v for v in r.values())))))
                self.things(r)
        self.lines += [(set(), found) for l in text.split("\n") if not l.startswith("|") for found in [in_line(l)] if found]
        self.parts = list(dict.fromkeys(self.parts))

    def things(self, row):
        if PARTS not in row:
            return
        mine = []
        for piece in re.split(r"[,;]", row[PARTS]):
            bare = piece.strip(" `*")
            mine += [bare] if ACTOR_RE.fullmatch(bare) else [n for n in CODE_RE.findall(piece) if "." in n and ACTOR_RE.fullmatch(n)]
        self.parts += mine
        for word in re.findall(r"`([A-Za-z_$][\w$]*)(?:\([^`]*)?`", row.get(IN_KIT) or ""):
            self.calls.setdefault(word, mine or [n for n in [(row.get("Element") or "").strip(" `*")] if n in self.ids])

    def rank(self, words, beside=()):
        """How well this order gives all these words in one line: 0 with what stands beside them (the option's name), 1 one of them in a
        column of names, 2 as code; None when it does not."""
        words, best = set(words), None
        for own, names in self.lines:
            if words and words <= names:
                got = 0 if beside and set(beside) <= names else 1 if words & own else 2
                best = got if best is None else min(best, got)
        return best


def shared_table(orders, root=P.ROOT):
    """{a lot: [its lines]} of the tables of names that the lots of a season share (SHARED): on the pages of content/ these orders name."""
    pages, out = {}, {}
    for f in orders:
        for path in re.findall(r"`(content/[\w./-]+\.md)`", Path(f).read_text(encoding="utf-8")):
            pages[path] = Path(root) / path
    for f in pages.values():
        for cols, rows in SL.tables_in(f.read_text(encoding="utf-8").split("\n")) if f.is_file() else []:
            for r in rows if all(c in cols for c in SHARED) else []:
                line = (in_cell(r["Call"]), in_cell(r["Call"]).union(*map(in_line, ("|" + v for v in r.values()))))
                for lot in re.findall(r"[a-z][a-z0-9-]*", r["Whose"]):
                    out.setdefault(lot, []).append(line)
    return out


def asked_on(page):
    """[the names of each row] of a storyboard's own table ASKED: known by its columns, wherever it stands. Its first cell gives its plain
    words too: a person wrote it for a person."""
    return [set(WORD_RE.findall(r[ASKED_COLS[0]])).union(*map(in_line, ("|" + v for v in r.values())))
            for cols, rows in SL.tables_in(Path(page).read_text(encoding="utf-8").split("\n")) if all(c in cols for c in ASKED_COLS[:3]) for r in rows]
