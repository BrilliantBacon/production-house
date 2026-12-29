#!/usr/bin/env python3
"""setupreview.py: the review of a new series' first set-up (the main program's step `review_setup`;
plan/operating-new-series.md §2; the reviewer's sheet: plan/series/setup-review.md).

The set-up is written once per series, and everything is made from it: the character page, the story canon, the
setting, the lines of the orders. A mistake there is drawn, written and animated before anybody sees it. So before a
series' first story plan is written, the set-up pack is read cold by one fresh reviewer, the producer answers every
finding, the reviewer (resumed) checks the mends of the findings that must be mended, and this program writes the
record.

usage: python3 src/setupreview.py pack                    the set-up pack: the pages the reviewer reads
       python3 src/setupreview.py check                   the program's part (run it before the reviewer starts)
       python3 src/setupreview.py approve --by producer   the record: the review is there, every finding has its answer,
                                                          and every finding that must be mended was checked

Who runs it: the producer, in the series' project folder (the series is the project's own: no ID is given).
Input: the pack (below). Output: components/brands/<code>/setup-review.md, written by the reviewer from the sheet's
form, and its record in components/brands/<code>/records.jsonl.

The pack: the character page (components/brands/<code>/brand.md), the story canon (elements.md beside it), the
settings (components/settings/<code>-*.md), every order of the series (input/<code>-*.md), and the kit
cards when a kit is opened (components/kits/<code>-*/kit.md). The reviewer also opens every page an order names
(python3 src/order.py show <order id>). Last, after the cold read: what was asked for, the series' first input
(input/character.md: who the main character is). A series made before that page existed has none.

`check` finds what a program can see: a page of the pack that is missing; a <…> left in the character page, a
setting or what was asked for, and a line of the first input that has no answer; a picture in `ref/` that the character page does not name
(whoever draws him is given only what it names), and one that a page names and nobody put there; an order that does not pass its own check, or that names an older version of a page than the page has; a side of the character named without "his own" (a one-sided
mark is named by the character's own side, never by the screen: plan/series/character-page-template.md).

`approve` reads the review's "Findings" table:
    | # | Page | Finding | How bad | Answer | Check |
- "How bad" is must, should or could. "Answer" is the producer's: `fixed: <what changed>`, `kept: <why>`, or
  `owner: <the question, as it stands in plan/state.md>` (a brand change or a fixed rule is the owner's).
- "Check" is the reviewer's, resumed: `ok` or `open: <what is still wrong>`. A must finding passes with `ok`, or with
  an answer that starts `owner:`. A should or could finding passes with any answer.
The record names the content of every page of the pack as it was approved; `python3 src/pipeline.py <story id>` shows
when the character page or a setting changed since (the canon, the orders and the kit card grow by design).
Output of check and approve: one line per finding, then JSON; exit 1 on an error.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent / "common"))
import orderlib as O                     # noqa: E402
import prodlib as P                      # noqa: E402
import projectlib as PL                  # noqa: E402
import records as R                      # noqa: E402

FUNCTION = "review_setup"
SHEET = "plan/series/setup-review.md"
HOW_BAD = ("must", "should", "could")
COLUMNS = ("#", "Page", "Finding", "How bad", "Answer", "Check")
# a side of his body: "his left ear", "the right eye", "on his left" ("a man left in the sun" names no side)
SIDE = re.compile(r"\b(?:left|right)\s+(?:ear|eye|paw|leg|side|cheek|foot|hand|arm|flank|whiskers?|horn|wing|fin|tusk|brow|eyebrow|"
                  r"nostril|shoulder|hip|half|fore\w*|hind\w*|front|back)\b|\bon (?:his|her|its|their) (?:left|right)\b", re.I)
OWN_SIDE = re.compile(r"\b(?:his|her|its|their) own (?:left|right)\b", re.I)
# a side that is not the character's: a direction he looks or moves ("looks left and right", "to the left")
NOT_A_MARK = re.compile(r"\b(?:left and right|right and left|left or right|right or left|(?:to|from|on|at) the (?:left|right)|"
                        r"(?:screen|stage|viewer'?s?) (?:left|right)|right (?:away|now|after|before|beside|behind|under|on top)|"
                        r"(?:just|is|are|not|all) right)\b", re.I)


def brand_of(root):
    s = PL.series(root)
    return (s or {}).get("brand")


def review_path(root, brand=None):
    return Path(root) / "components" / "brands" / (brand or brand_of(root) or "-") / "setup-review.md"


ASKED = "what was asked for"


def pack(root, brand=None):
    """[(what, path)] of the set-up pack as it stands: the pages that exist, in the order they are read."""
    root, brand = Path(root), brand or brand_of(root)
    got = [("the character page", root / "components/brands" / brand / "brand.md"),
           ("the story canon", root / "components/brands" / brand / "elements.md")]
    got += [("a setting", p) for p in sorted((root / "components/settings").glob(f"{brand}-*.md"))]
    got += [("an order", p) for p in sorted((root / O.FOLDER).glob(f"{brand}-*.md"))]
    got += [("a kit card", p) for p in sorted((root / "components/kits").glob(f"{brand}-*/kit.md"))]
    return got + [(ASKED, p) for p in [root / PL.CHARACTER] if p.is_file()]


def pack_hashes(root, brand=None):
    return {P.rel(p, root): R.file_hash(p) for _, p in pack(root, brand) if p.is_file()}


WATCHED = ("the character page", "a setting", ASKED)


def changed_since(root, brand=None):
    """The character page, the settings and what was asked for, when their content is not what the last passing record names
    (a new setting too). The canon, the orders and the kit card are in the record as well, but they grow by design (a row per story,
    an order per season, a version per build): a change there is the work going on, not a set-up page rewritten."""
    rec = R.latest(review_path(root, brand), FUNCTION, root)
    if not rec or rec.get("verdict") != "pass" or not isinstance(rec.get("pack"), dict):
        return []
    watched = {P.rel(p, root) for what, p in pack(root, brand) if what in WATCHED and p.is_file()}
    now = pack_hashes(root, brand)
    return sorted(p for p in now if p in watched and rec["pack"].get(p) != now[p])


def sides(text):
    """The lines of a page that name a side of the character without "his own": [(line number, the line)]."""
    out = []
    for n, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        rest = NOT_A_MARK.sub(" ", OWN_SIDE.sub(" ", line))
        if SIDE.search(rest):
            out.append((n, line.strip()))
    return out


def check(root, rep):
    """The program's part of the review. Returns the number of pages looked at."""
    root, brand = Path(root), brand_of(root)
    if not brand:
        P.die(rep, "setup", "-", "no series here: the set-up review is run in a series' project folder "
                                 "(plan/operating-new-series.md §2)")
    pages = pack(root, brand)
    for what, p in pages[:2]:
        if not p.is_file():
            rep.error("setup", P.rel(p, root), f"{what} is not there (plan/operating-new-series.md §2)")
    kinds = [what for what, p in pages if p.is_file()]
    if "a setting" not in kinds:
        rep.error("setup", f"components/settings/{brand}-…", "no setting of this series (plan/operating-new-series.md §2)")
    if "an order" not in kinds:
        rep.error("setup", f"{O.FOLDER}/{brand}-…", "no order of this series: the story's order is part of the pack "
                                                           f"(python3 src/order.py new {brand}-short1)")
    first, given = PL.first_input(root), O.pictures_given(root)
    if first and first["open"] == [PL.CHARACTER]:                  # it is gone, or no program can read it
        rep.error("setup", PL.CHARACTER, first["why"])
    for what, p in pages:
        if not p.is_file():
            continue
        rel = P.rel(p, root)
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            if what != ASKED:
                rep.error("setup", rel, PL.NOT_UTF8)
            continue
        if what in WATCHED:
            left = first["open"] if what == ASKED else PL.blanks_in(text)
            if left:
                rep.error("setup", rel, f"not filled in: {', '.join(left[:4])}" + (" …" if len(left) > 4 else ""))
        away = [one for one in O.drawings_given(brand, root) if not (root / one).exists()] if what == "the character page" else []
        for one in away:
            rep.error("setup", rel, f"it names the drawing {one}, which is not there")
        if first and what in ("the character page", ASKED):       # (a series begun before the first input: what lies in its ref/ was never asked for)
            for said in O.pictures_said(text):                   # (one that lies elsewhere in the project is no drawing somebody gave: the look card's picture)
                name = said.split("/")[-1]
                if not ((root / said).exists() or (p.parent / said).exists() or any(g.lower().endswith(name.lower()) for g in given) or name in {one.split("/")[-1] for one in away}):
                    rep.error("setup", rel, f"it names the drawing {name}, which is not in ref/")
            for one in sorted(set(given) - set(O.drawings_given(brand, root))) if what == "the character page" else []:
                rep.error("setup", rel, f'the picture {one} is not named there, and whoever draws him is given only what this page names: under "Drawings that were '
                                        f'given" say what in it counts, or that nothing does')
        if what == "the character page":
            h, problem = P.read_header(p)
            if problem:
                rep.error("setup", rel, problem)
            elif "working name" in str(h.get("name", "")).lower():
                rep.info("setup", rel, "the name is a working name: the owner's to decide (a finding for the owner, not a fault)")
            # his looks in words, and the rules of the brand: where a one-sided mark is named
            looks = _section_like(text, "looks in words") or _section_like(text, "2. ", start=True)
            body = "\n".join(filter(None, (looks, P.section(text, "Review rules (the brand-specific checks)"))))
            for n, line in sides(PL.plain(body)):
                rep.warn("setup", rel, f'a side is named without "his own": "{line[:110]}" (a one-sided mark is named by the '
                                       f"character's own side, never by the screen; plan/series/character-page-template.md)")
        if what == "an order":
            oid = p.stem
            run = subprocess.run([sys.executable, str(Path(root) / "src/order.py"), "check", oid],
                                 capture_output=True, text=True, cwd=root)
            try:
                got = json.loads(run.stdout.strip().splitlines()[-1])
            except (IndexError, ValueError):
                got = {"errors": 1}
            if got.get("errors"):
                rep.error("setup", rel, f"the order does not pass its own check (python3 src/order.py check {oid})")
            for line in run.stdout.splitlines():           # a page of the pack at a newer version than the order says
                if line.startswith("WARN order ") and "is now at" in line:
                    rep.warn("setup", rel, line[len("WARN order "):].split(" ", 1)[-1])
    return len([1 for _, p in pages if p.is_file()])


def _section_like(text, words, start=False):
    """The text under the first heading whose title contains `words` (the character page's §2 carries his name);
    with `start`, whose title starts with them."""
    lines, out, level = text.replace("\r\n", "\n").split("\n"), [], None
    for line in lines:
        m = re.match(r"^(#+)\s+(.*)$", line)
        if m and level is None and (m.group(2).lower().startswith(words) if start else words in m.group(2).lower()):
            level = len(m.group(1))
            continue
        if m and level is not None and len(m.group(1)) <= level:
            break
        if level is not None:
            out.append(line)
    return "\n".join(out) if level is not None else None


def findings(review):
    """The rows of the review's "Findings" table: [{column: cell}], or a text that says why it cannot be read."""
    body = P.section(Path(review).read_text(encoding="utf-8"), "Findings")
    if body is None:
        return 'no "## Findings" section'
    rows, head = [], None
    for line in body.split("\n"):
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if head is None:
            head = cells
            if tuple(head) != COLUMNS:
                return f'the "Findings" table has the columns {" | ".join(head)}: it needs {" | ".join(COLUMNS)}'
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if len(cells) != len(COLUMNS):
            return f"a row of the table has {len(cells)} cells, not {len(COLUMNS)} (no | inside a cell): {line.strip()[:80]}"
        rows.append(dict(zip(COLUMNS, cells)))
    if head is None:
        return 'the "Findings" section has no table (a review with no finding still has the table\'s first line)'
    return rows


def problems_of(review, root, brand):
    """Why the review cannot be approved as it stands: a list of (row id, text)."""
    h, problem = P.read_header(review)
    if problem:
        return [("-", problem)]
    bad = []
    if h.get("type") != "setup_review" or h.get("series") != brand:
        bad.append(("-", f'the header needs "type": "setup_review" and "series": "{brand}"'))
    if not str(h.get("reviewed_by", "")).strip() or str(h.get("reviewed_by", "")).split("/")[0] == "producer":
        bad.append(("-", 'the review is a fresh reviewer\'s, not the producer\'s own: "reviewed_by": "reviewer/<model name>"'))
    rows = findings(review)
    if isinstance(rows, str):
        return bad + [("-", rows)]
    for r in rows:
        rid, how, answer, chk = r["#"] or "?", r["How bad"].lower(), r["Answer"], r["Check"].lower()
        if how not in HOW_BAD:
            bad.append((rid, f'"How bad" is {r["How bad"]!r}: one of {", ".join(HOW_BAD)}'))
            continue
        kind = answer.split(":", 1)[0].strip().lower()
        if kind not in ("fixed", "kept", "owner") or ":" not in answer or not answer.split(":", 1)[1].strip():
            bad.append((rid, "no answer yet: the producer writes `fixed: <what changed>`, `kept: <why>` or `owner: <the question>`"))
            continue
        if how == "must" and kind == "kept":
            bad.append((rid, "a finding that must be mended is not kept: mend it (`fixed:`), or it is the owner's (`owner:`); "
                             "when the reviewer is wrong, it says so itself in its check"))
        elif how == "must" and kind == "fixed" and not chk.startswith("ok"):
            bad.append((rid, "a must finding's mend is checked by the reviewer, resumed: its \"Check\" says `ok` "
                             + (f"(now: {r['Check'][:60]})" if r["Check"] else "(now: empty)")))
    return bad


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pack")
    sub.add_parser("check")
    p = sub.add_parser("approve")
    p.add_argument("--by")
    p.add_argument("--date")
    a = ap.parse_args(argv)
    root, rep = Path(root), P.Report()
    brand = brand_of(root)
    if not brand:
        P.die(rep, "setup", "-", "no series here: the set-up review is run in a series' project folder "
                                 "(plan/operating-new-series.md §2)")
    if a.cmd == "pack":
        for what, p in pack(root, brand):
            print(f"{P.rel(p, root)}   ({what}{', read last, after the cold read' if what == ASKED else ''}{'' if p.is_file() else ': not there'})")
        print(f"(and every page an order names: python3 src/order.py show <order id>; the sheet: {SHEET})")
        return 0
    n = check(root, rep)
    if a.cmd == "check":
        print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "pages": n}))
        return 1 if rep.errors else 0
    review = review_path(root, brand)
    if a.by != "producer":
        P.die(rep, "setup", "-", "say who approves: --by producer (the producer answers the findings and stands for the record)")
    if rep.errors:
        P.die(rep, "setup", "-", "the program's part has errors (above): mend them before the record")
    if not review.is_file():
        P.die(rep, "setup", P.rel(review, root), f"no review yet: start one fresh reviewer with the sheet ({SHEET})")
    bad = problems_of(review, root, brand)
    for rid, text in bad:
        rep.error("setup", rid, text)
    if bad:
        print(json.dumps({"errors": rep.errors, "accepted": False, "function": FUNCTION, "output": P.rel(review, root)}))
        return 1
    rows = findings(review)
    count = {k: sum(1 for r in rows if r["Answer"].split(":", 1)[0].strip().lower() == k) for k in ("fixed", "kept", "owner")}
    note = (f"{len(rows)} findings: {count['fixed']} fixed, {count['kept']} kept, {count['owner']} with the owner; "
            f"{len(pack_hashes(root, brand))} pages in the pack")
    R.add(review, FUNCTION, "producer", "pass", note=note, root=root, date=a.date, pack=pack_hashes(root, brand))
    print(f"PASS setup {P.rel(review, root)} ({note})")
    print(json.dumps({"errors": 0, "accepted": True, "function": FUNCTION, "output": P.rel(review, root), **count}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
