#!/usr/bin/env python3
"""toollimit.py: the register of tool limits of Video production (function VP30 log_tool_limit;
plan/production/video-production.md, rule 7).

A tool limit is a case where a program, the drawing kit's engine, a template or a rule of this module could not do
something, could not measure it, or refused something that is right. The agent that meets one does not bend the
video to please the tool and does not stop: it does the step the craft way, and writes the limit down in its
report's "Tool limits" table. This program puts those rows into one register, so that every limit is fixed in the
tool later, or kept as a known limit: plan/tool-limits.md in the project.

usage:
    python3 src/prod/toollimit.py from-report <content_id>            the maker's report.md of one video
    python3 src/prod/toollimit.py from-report <season_id> <lot>       the builder's build/report-<lot>.md
                                              [--new 4,7]             these rows are limits of their own (see below)
    python3 src/prod/toollimit.py add --found-by director|producer|maker|builder --where <id> --program "<name>"
                                      --limit "<what it could not do, or refused>" --did "<what was done instead>"
    python3 src/prod/toollimit.py list [--state open|fixed|accepted] [--where <id or its start>]
    python3 src/prod/toollimit.py set <TL-n> fixed|accepted --note "<the commit or the rule that settles it>"

- The register is the project's own (plan/tool-limits.md). It starts empty: what other series met is in their registers,
  and what was learned from it is in the programs and the rule pages. A limit carries the series' code in its ID:
  TL-<code>-1. Whoever updates the core reads the register of every project.

- from-report reads the tables of the report's "## Tool limits" section (| # | Program or rule | The limit | What I did
  instead | Evidence |), those under a sub-heading too, and adds every row that is not in the register yet. A report
  that says "None" adds nothing.
- A row is known by its words, not by its number: a report is written again after a mend, and its rows get new
  numbers and other words. The same words are the same row, wherever it stands now. A row whose words changed is taken
  for a row of the same report whose words have gone from it, when the program is the same and at least half of the
  words (three or more) are: it is not added again, and a SKIP line says for which row it was taken. When it is
  another limit all the same, --new <its number> adds it. A limit told in quite other words is added as a new one.
- add is for a limit that has no report: the director's (it says so in its last message) or the producer's own.
- States: `open` (logged; the tool is as it was), `fixed` (the tool was changed: the note names the commit),
  `accepted` (the limit stays, and the way around it is the rule from now on: the note names where it is written).
Only this program writes the register. A check that a limit makes fail is waived by src/prod/waive.py (VP31),
which names the limit's ID.

Output: 'MADE limit TL-n …' / 'SKIP …' lines, then JSON: {"errors": n, "added": [...], "open": n}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import projectlib as PL                  # noqa: E402
import records as R                      # noqa: E402

FUNCTION = "VP30 log_tool_limit"
ID_RE = re.compile(r"TL-(?:[a-z]{2,4}-)?([0-9]+)")       # TL-<n> (one from before the projects), TL-<code>-<n> (a series')
REGISTER = "plan/tool-limits.md"
SECTION = "Tool limits"                  # the section of a maker's or a builder's report
HEAD = ("ID", "Date", "Found by", "Where", "Program or rule", "The limit", "What was done instead", "Source", "State", "Note")
REPORT_HEAD = ("#", "Program or rule", "The limit", "What I did instead", "Evidence")
STATES = ("open", "fixed", "accepted")
ROLES = ("director", "builder", "maker", "producer")
SMALL = frozenset("a an and are as at be been but by can cannot for from had has have in is it its may no not of on only or so than that "
                  "the their then there they this to was were will with".split())          # words that say nothing about a limit
START = """<!-- The register of tool limits of Video production (function VP30 log_tool_limit, plan/production/video-production.md, rule 7). Written only by src/prod/toollimit.py: never by hand. -->

# Tool limits: Video production

> **What this is:** every case where a program, the drawing engine, a template or a rule of Video production could not do something, could not measure it, or refused something that was right. The agent went on in the craft way and wrote the limit down; this register keeps it until the tool is fixed or the limit is accepted.
> **Who reads it:** the producer, at each season's end (VP27 `video_notes`): every `open` row becomes a change to a tool or a rule (`fixed`), or a known limit with its way around (`accepted`). A waiver of a check (VP31, `src/prod/waive.py`) names a row here.

## The limits
| ID | Date | Found by | Where | Program or rule | The limit | What was done instead | Source | State | Note |
|---|---|---|---|---|---|---|---|---|---|
"""


def cell(text):
    """One table cell: one line, no pipe."""
    return re.sub(r"\s+", " ", str(text or "").replace("|", "/")).strip() or "-"


def register_path(root=P.ROOT):
    return Path(root) / REGISTER


def rows(root=P.ROOT):
    """The register's rows, as dicts ([] when there is no register yet)."""
    f = register_path(root)
    if not f.is_file():
        return []
    return [{k: v.strip() for k, v in r.items()} for r in H.table(f, "The limits", strict=True)]


def find(limit_id, root=P.ROOT):
    """The register row of one ID, or None."""
    for r in rows(root):
        if r["ID"] == limit_id:
            return r
    return None


def tables(body, name):
    """Every pipe table of a section's text, those under its sub-headings too: [[row dicts], …]. Fenced blocks are skipped.
    Raises ValueError when one has no |---| line, or a row with another number of cells than its head row."""
    out, block, fence = [], [], None
    for line in body.split("\n") + [""]:
        s = line.strip()
        if fence or s[:3] in ("```", "~~~"):
            fence = (None if s.startswith(fence) else fence) if fence else s[:3]
            s = ""
        if s.startswith("|"):
            block.append([c.strip() for c in s.strip("|").split("|")])
            continue
        if block:
            head, rest = block[0], block[1:]
            if not rest or not all(re.fullmatch(r":?-{3,}:?", c) for c in rest[0]):
                raise ValueError(f"{name}: a table under {SECTION!r} has no |---| line under its head row")
            for r in rest[1:]:
                if len(r) != len(head):
                    raise ValueError(f"{name}: a row of a table under {SECTION!r} has {len(r)} cells, not {len(head)} (a '|' inside a "
                                     f"cell?): {' | '.join(r)}")
            out.append((head, [dict(zip(head, r)) for r in rest[1:]]))
            block = []
    return out


def report_rows(report, root=P.ROOT):
    """The rows of a report's "Tool limits" section, of every table in it: [] when the section is missing, or says "None"
    (no table). Raises ValueError when a table there is not in the template's form."""
    report = Path(report)
    text = report.read_text(encoding="utf-8") if report.is_file() else ""
    out = []
    for head, got in tables(P.section(text, SECTION) or "", P.rel(report, root)):
        if tuple(head) != REPORT_HEAD:
            raise ValueError(f"{P.rel(report, root)}: the \"{SECTION}\" table has the columns | {' | '.join(REPORT_HEAD)} |; a table "
                             f"of something else stands under a heading of its own")
        for r in got:
            n = r["#"].strip()
            if not n.isdigit():
                raise ValueError(f"{P.rel(report, root)}: a \"{SECTION}\" row is numbered 1, 2, … (found {n!r})")
            if any(v.strip().startswith("<") and v.strip().endswith(">") for v in r.values()):
                raise ValueError(f"{P.rel(report, root)}: row {n} of \"{SECTION}\" still holds the template's text: write the limit, or "
                                 f"write \"None\" in place of the table")
            out.append({**{k: v.strip() for k, v in r.items()}, "source": f"{P.rel(report, root)}#{n}"})
    return out


# ---------- a row is known by its words ----------
def words(text):
    """The words of a cell, in small letters and without marks."""
    return re.findall(r"[^\W_]+", cell(text).lower())


def shared(a, b):
    """(how many telling words two cells share, which part of the shorter one's that is: 0 to 1)."""
    a, b = set(words(a)) - SMALL, set(words(b)) - SMALL
    return len(a & b), len(a & b) / (min(len(a), len(b)) or 1)


def same_tool(r, x):
    """Whether two rows are about the same program or rule (its cell may say more in one of them)."""
    return shared(r["Program or rule"], x["Program or rule"])[1] >= .5


def where_of(report):
    """How the register names the place of a report's rows: "<season> lot <lot>", or the piece's ID."""
    report = Path(report)
    return report.parent.name if report.name == "report.md" else f"{report.parent.parent.name} lot {report.stem[len('report-'):]}"


def known(report, root=P.ROOT, new=()):
    """[(a row of the report, the register's row of the same limit or None, True when its words have changed since)].
    `new`: the numbers of rows that are limits of their own, whatever they are like."""
    got, have, where = report_rows(report, root), rows(root), where_of(report)
    season = (H.parse_id(where) or {}).get("series") or where.split()[0]
    mine = [x for x in have if x["Source"].startswith(P.rel(Path(report), root) + "#")]
    typed = [x for x in have if x["Source"] == "-" and re.match(re.escape(season) + r"(?![0-9])", x["Where"])]     # put in with `add`
    found = {}                                                   # {the row's place in the report: (its register row, changed)}
    for i, r in enumerate(got):                                  # 1. the same words (a typed row may say more after them)
        said = words(r["The limit"])
        for x in mine + typed:
            text = words(x["The limit"])
            if same_tool(r, x) and (text == said or (x in typed and text[:len(said)] == said)):
                found[i] = (x, False)
                break
    taken = {x["ID"] for x, _ in found.values()}
    pairs = []                                                   # 2. what is left on both sides: other words for the same limit
    for i, r in enumerate(got):
        for x in mine + [y for y in typed if y["Where"] == where]:
            count, part = shared(r["The limit"], x["The limit"])
            if i not in found and r["#"] not in new and x["ID"] not in taken and same_tool(r, x) and count >= 3 and part >= .5:
                pairs.append((-part, -count, i, x))
    for _, _, i, x in sorted(pairs, key=lambda pair: pair[:3]):  # the likest first, each row taken once
        if i not in found and x["ID"] not in taken:
            found[i] = (x, True)
            taken.add(x["ID"])
    return [(r, *found.get(i, (None, False))) for i, r in enumerate(got)]


def unlogged(report, root=P.ROOT, new=()):
    """The rows of a report's "Tool limits" section that are not in the register yet (a row that stands there twice: once)."""
    out = {}
    for r, x, _ in known(report, root, new):
        if x is None:
            out.setdefault((*words(r["Program or rule"]), "|", *words(r["The limit"])), r)
    return list(out.values())


def of_report(report, root=P.ROOT):
    """The register rows that came from one report."""
    start = P.rel(Path(report), root) + "#"
    return [r for r in rows(root) if r["Source"].startswith(start)]


def append(found_by, where, program, limit, did, source, date, root=P.ROOT):
    """Add one row; returns its ID."""
    f = register_path(root)
    if not f.is_file():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(START, encoding="utf-8", newline="\n")
    # the number goes on from the highest one in this register; in a project the ID carries the series' code
    # (TL-<code>-147), so that two series never give out the same ID
    n = max([int(m.group(1)) for m in (ID_RE.fullmatch(r["ID"]) for r in rows(root)) if m] + [0]) + 1
    code = (PL.series(root) or {}).get("brand")
    limit_id = f"TL-{code}-{n}" if code else f"TL-{n}"
    line = "| " + " | ".join(cell(c) for c in (limit_id, date, found_by, where, program, limit, did, source, "open", "-")) + " |"
    lines = f.read_text(encoding="utf-8").rstrip("\n").split("\n")
    last = max(i for i, l in enumerate(lines) if l.startswith("|"))          # the table is the file's only one
    lines.insert(last + 1, line)
    f.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    R.add(f, FUNCTION, "program", "pass", f"{limit_id}: {cell(program)}: {cell(limit)}", root=root, date=date, limit=limit_id, source=source)
    return limit_id


def set_state(limit_id, state, note, date, root=P.ROOT):
    f = register_path(root)
    lines = f.read_text(encoding="utf-8").split("\n")
    for i, l in enumerate(lines):
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if l.startswith("|") and cells and cells[0] == limit_id:
            cells[HEAD.index("State")], cells[HEAD.index("Note")] = state, cell(f"{date}: {note}")
            lines[i] = "| " + " | ".join(cells) + " |"
            f.write_text("\n".join(lines), encoding="utf-8", newline="\n")
            R.add(f, FUNCTION, "producer", "pass", f"{limit_id} -> {state}: {note}", root=root, date=date, limit=limit_id, state=state)
            return True
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    sub = ap.add_subparsers(dest="cmd", required=True)
    fr = sub.add_parser("from-report")
    fr.add_argument("target")
    fr.add_argument("lot", nargs="?")
    fr.add_argument("--new", default="", help="numbers of rows that are limits of their own, although their words are like an older row's: 4,7")
    ad = sub.add_parser("add")
    ad.add_argument("--found-by", dest="found_by", required=True, choices=ROLES)
    ad.add_argument("--where", required=True)
    ad.add_argument("--program", required=True)
    ad.add_argument("--limit", required=True)
    ad.add_argument("--did", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("--state", choices=STATES)
    ls.add_argument("--where")
    st = sub.add_parser("set")
    st.add_argument("id")
    st.add_argument("state", choices=("fixed", "accepted"))
    st.add_argument("--note", required=True)
    for p in (fr, ad, st):
        p.add_argument("--date", default=datetime.date.today().isoformat())
    a = ap.parse_args(argv)
    rep = P.Report()
    added = []
    if P.PL.kind(P.ROOT) == "core":
        P.die(rep, "limit", "-", f"this folder is the core: the register is a project's own page ({REGISTER} in projects/<code>). Start the program there")
    if a.cmd == "from-report":
        if a.lot:
            report, found_by, where = P.ROOT / "content" / a.target / "build" / f"report-{a.lot}.md", "builder", f"{a.target} lot {a.lot}"
        else:
            folder = P.id_path(a.target)
            if folder is None or not Path(folder).is_dir():
                P.die(rep, "limit", a.target, "no such piece (a build report: toollimit.py from-report <season_id> <lot>)")
            report, found_by, where = Path(folder) / "report.md", "maker", a.target
        if not report.is_file():
            P.die(rep, "limit", a.target, f"no {P.rel(report)}")
        forced = [n.strip() for n in a.new.split(",") if n.strip()]
        try:
            seen, new = known(report, new=forced), unlogged(report, new=forced)
        except ValueError as e:
            P.die(rep, "limit", a.target, str(e))
        unknown = [n for n in forced if n not in [r["#"] for r, _, _ in seen]]
        if unknown:
            P.die(rep, "limit", a.target, f"--new {', '.join(unknown)}: {P.rel(report)} has no such row")
        for r, x, changed in seen:
            if changed:
                print(f"SKIP limit {r['source']}: its words changed; taken for {x['ID']} ({x['The limit'][:90]}). Another limit? "
                      f"Run again with --new {r['#']}")
        for r in new:
            if "-" in (cell(r["The limit"]), cell(r["What I did instead"])):
                P.die(rep, "limit", r["source"], "a row says what the tool could not do and what was done instead")
        for r in new:
            limit_id = append(found_by, where, r["Program or rule"], r["The limit"],
                              r["What I did instead"] + (f" (evidence: {r['Evidence']})" if cell(r["Evidence"]) != "-" else ""),
                              r["source"], a.date)
            added.append(limit_id)
            print(f"MADE limit {limit_id} {r['source']}: {cell(r['Program or rule'])}")
        if not new:
            print(f"SKIP limit {P.rel(report)}: no row that is not in the register ({len(report_rows(report))} in the report)")
    elif a.cmd == "add":
        limit_id = append(a.found_by, a.where, a.program, a.limit, a.did, "-", a.date)
        added.append(limit_id)
        print(f"MADE limit {limit_id} {cell(a.program)}")
    elif a.cmd == "set":
        row = find(a.id)
        if row is None:
            P.die(rep, "limit", a.id, f"no such row in {REGISTER}")
        set_state(a.id, a.state, a.note, a.date)
        print(f"MADE limit {a.id} {row['State']} -> {a.state}")
    else:
        for r in rows():
            if (a.state and r["State"] != a.state) or (a.where and not r["Where"].startswith(a.where)):
                continue
            print(f"{r['ID']} {r['State']:8} {r['Where']}: {r['Program or rule']}: {r['The limit']} -> {r['What was done instead']}")
    print(json.dumps({"errors": rep.errors, "added": added, "open": sum(1 for r in rows() if r["State"] == "open")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
