#!/usr/bin/env python3
"""The story canon of a brand (plan/story/story-writer.md, function SW11 update_canon): every character, place,
item and ability its stories can use again. List it, add an approved story plan's new elements, enter a season's
element changes, change a state.

Usage:
    python3 src/story/elements.py list [--brand <id>] [--kind <kind>] [--state <state>]
    python3 src/story/elements.py add <story_id | path/to/story.md> [--date YYYY-MM-DD]
    python3 src/story/elements.py plan <season_id> [--script | --outlines] [--date YYYY-MM-DD]
    python3 src/story/elements.py set <element_id> <state> --why "<reason>" [--limit "<text>"] [--brand <id>] [--date YYYY-MM-DD]
    python3 src/story/elements.py start <brand> --id <element_id> --kind character --name "<name>" --what "<what it is>"
                                        --rule "<its rule>" [--limit "<its limit>"] [--why "<what the review found>"] [--date YYYY-MM-DD]

The canon is components/brands/<brand>/elements.md, and only this program writes it. It is the Story writer's file:
it says what a thing is, its rule and its limit, and whether a season uses it (`idea` -> `used`; `retired` when no
story uses it any more). Whether a thing is drawn yet is not here: that is Video production's asset register
(named by its kit card; src/prod/assets.py), joined to the canon by the element ID. What today's drawing can't do is
not here either: that is the kit's manual. A limit in this file is a limit of the thing in the story ("it holds
three cups and no more"), never of its picture ("drawn from its left side only"): drawing_limit() finds the words of the second kind.

`add` reads the plan's table "The new elements" and enters each row in the state `idea`; it refuses a plan that is
not approved, and an ID that another story already took. `plan` reads an approved season plan: its "Element changes"
enter the canon (new elements, and changed texts), and every element of its table "The new things" goes from `idea`
to `used`. With --script it reads the approved script draft's "Element changes" instead (the last chance to change
the season's elements; --outlines: the same for an older season's outlines). Nothing is ever removed.

`start` is for a new series, before its first story plan (plan/operating-new-series.md §2): it opens the canon of a
brand that has a character page and no canon yet, and enters what exists before any story: the main character (and,
called again, another thing the character page names: his best friend, his home). Such a row is in the state `used`, from
`start`. When the set-up review finds a fault in one, `start` with the whole row and `--why` writes that row again. Once a
story plan has entered its elements, `start` is refused: from then on only approved pages change the canon.

Output: one line per finding, 'ERROR|WARN|INFO <check> <id> <message>'; the last line is a JSON summary.
Exit code 1 when there is an error (then nothing was written).
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H
import prodlib as P
import records as R
import scriptlib as SL

HEADING = "The elements"                     # the library's table
PLAN_HEADING = "The new elements"            # the same table in a story plan (without State and From)
COLS = ["ID", "Kind", "Name", "What it is", "Rule", "Limit", "State", "From"]
PLAN_COLS = ["ID", "Kind", "Name", "What it is", "Rule", "Limit", "Season"]
KINDS = ("character", "place", "item", "ability")
STATES = ("idea", "used", "retired")
APPROVE = "SW10 approve"                     # the function whose pass record approves a process-3 page
ELEMENT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


DRAWING_RE = re.compile(r"\b(is|are|be|being|only|not|yet|today)?\s*(drawn|redrawn|rendered|animated|the rig|rigged|sprite|front view|side view|"
                        r"fixed view|same view|one view|16:9|9:16|on screen only|camera)\b", re.I)


def drawing_limit(text):
    """The words that make a limit one of the drawing and not of the story ("" when there are none)."""
    m = DRAWING_RE.search(text or "")
    return m.group(0).strip() if m else ""


def warn_drawing(rep, eid, limit):
    """Both the checks and the lock say it: the story is never told what today's drawings can't do."""
    words = drawing_limit(limit)
    if words:
        rep.warn("limit", eid, f'the limit "{limit}" speaks of the drawing ("{words}"): a limit here is the thing\'s own, in the '
                               f'story; what today\'s drawing can\'t do is Video production\'s (the kit\'s manual). Write "none" if '
                               f"the story sets no limit")


def brand_of(ref):
    """'ab@1.2' or 'ab' -> 'ab'."""
    return str(ref or "").split("@")[0]


def library_path(brand, root=P.ROOT):
    return Path(root) / "components/brands" / brand / "elements.md"


def story_path(arg, root=P.ROOT):
    """A story plan's file, from its path or its story ID."""
    p = Path(arg)
    return p if p.suffix == ".md" else Path(root) / "components/stories" / str(arg) / "story.md"


def only_brand(root=P.ROOT):
    """The brand ID when the repo has exactly one brand; else None."""
    folders = sorted(d.name for d in (Path(root) / "components/brands").glob("*") if d.is_dir())
    return folders[0] if len(folders) == 1 else None


def clean_id(cell):
    return cell.strip().strip("`").strip()


def is_approved(path, h, root=P.ROOT):
    """True when a page is approved.
    A page of the Story writer (anything under components/stories/, and any process-3 page) is approved only by its
    pass record on the page as it is now (src/common/records.py), whatever its header says: a typed status approves
    nothing, and a header that calls the page "older" switches nothing off.
    Only the pages of an older season that live in content/<season>/ (its season plan season.md and its outlines.md,
    made before the class existed) are approved by their header's status."""
    if (h or {}).get("process") == 3 or P.rel(Path(path), root).startswith("components/stories/"):
        return R.passed(path, APPROVE, root)
    return (h or {}).get("status") in ("approved",) + PLAN_READY


def load(brand, root=P.ROOT):
    """(rows, problem): the library's rows as dicts; problem is None or a short text."""
    path = library_path(brand, root)
    if not path.is_file():
        return [], f"no element library {P.rel(path, root)}"
    try:
        rows = H.table(path, HEADING, strict=True)
    except ValueError as e:
        return [], str(e)
    if rows and list(rows[0].keys()) != COLS:
        return [], f"{P.rel(path, root)}: the head row must be {' | '.join(COLS)}"
    for r in rows:
        r["ID"] = clean_id(r["ID"])
    return rows, None


def plan_elements(path):
    """The rows of a story plan's table "The new elements" (ValueError when the table is missing or broken)."""
    rows = H.table(path, PLAN_HEADING, strict=True)
    for r in rows:
        if "ID" in r:
            r["ID"] = clean_id(r["ID"])
    return rows


# ---------- editing the library file ----------
def _span(lines):
    """(first, last + 1): the line numbers of the library table's body rows."""
    i = next((k for k, l in enumerate(lines) if l.startswith("#") and H._title(l) == HEADING.lower()), None)
    if i is None:
        raise ValueError(f"no heading {HEADING!r}")
    k = i + 1
    while k < len(lines) and not lines[k].startswith("|"):
        k += 1
    start = k + 2                                         # the head row and the |---| line
    end = start
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    return start, end


def _row(cells):
    return "| " + " | ".join(str(c).replace("|", "/").strip() for c in cells) + " |"


def _log(lines, text):
    """Add a line under '## Changelog' (the heading is added when it is missing)."""
    if not any(l.strip().lower() == "## changelog" for l in lines):
        lines += ["", "## Changelog"]
    while lines and not lines[-1].strip():
        lines.pop()
    lines.append(f"- {text}")
    return lines


def touched_since(lines, eid, page, season):
    """Who changed an element's row after the page that added it: the words of the first changelog line that names the
    element and is not of this page of this season ("" when none). Such a row is not brought back to the adding page."""
    mine = f"{page} `{season}`:"
    at = [k for k, l in enumerate(lines) if l.startswith("- ") and mine in l and re.search(rf"\(([^)]*, )?{re.escape(eid)}(, [^)]*)?\)", l)]
    for l in lines[(at[0] + 1) if at else 0:]:
        if l.startswith("- ") and f"`{eid}`" in l and mine not in l:
            return l[2:].split(":", 2)[1].strip() if l.count(":") >= 2 else l[2:60].strip()
    return ""


def _write(path, lines):
    path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8", newline="\n")


def finish(rep, **extra):
    print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, **extra}, ensure_ascii=False))
    return 1 if rep.errors else 0


# ---------- commands ----------
def cmd_list(args, rep):
    brand = args.brand or only_brand()
    if not brand:
        P.die(rep, "brand", "-", "more than one brand: give --brand")
    rows, problem = load(brand)
    if problem:
        P.die(rep, "library", brand, problem)
    shown = [r for r in rows if (not args.kind or r["Kind"] == args.kind) and (not args.state or r["State"] == args.state)]
    for r in shown:
        print(f"{r['ID']:<16} {r['Kind']:<10} {r['State']:<8} {r['Name']}: {r['What it is']}")
    return finish(rep, brand=brand, elements=len(shown))


def cmd_add(args, rep):
    path = story_path(args.story)
    h, problem = P.read_header(path)
    if problem:
        P.die(rep, "plan", args.story, problem)
    sid = h.get("id")
    if h.get("type") != "story":
        P.die(rep, "plan", sid, f"{P.rel(path)} is not a story plan (type {h.get('type')!r})")
    if not is_approved(path, h):
        P.die(rep, "plan", sid, f"the plan is not approved (status {h.get('status')!r}): only an approved plan's elements enter the library")
    brand = brand_of(h.get("brand"))
    lib, problem = load(brand)
    if problem:
        P.die(rep, "library", brand, problem)
    try:
        new = plan_elements(path)
    except ValueError as e:
        P.die(rep, "plan", sid, str(e))
    known = {r["ID"]: r for r in lib}
    add = []
    for r in new:
        eid = r.get("ID", "")
        if not ELEMENT_ID_RE.match(eid):
            rep.error("id", eid or "-", "an element ID has small letters, digits and '-' only")
        elif r.get("Kind") not in KINDS:
            rep.error("kind", eid, f"the kind {r.get('Kind')!r} is not one of: {', '.join(KINDS)}")
        elif eid in known:
            if (known[eid]["From"].split() or [""])[0] == sid:
                rep.info("known", eid, "already in the library from this plan")
            else:
                rep.error("clash", eid, f"the library already has this ID (from {known[eid]['From']}): use that element, or pick another ID")
        elif eid in [a[0] for a in add]:
            rep.error("id", eid, "the plan lists this ID twice")
        else:
            add.append([eid, r["Kind"], r.get("Name", ""), r.get("What it is", ""), r.get("Rule", ""), r.get("Limit", ""),
                        "idea", f"{sid} season {r.get('Season', '?').strip()}"])
    if rep.errors:
        return finish(rep, story=sid, added=0)
    if add:
        lib_path = library_path(brand)
        lines = lib_path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
        _, end = _span(lines)
        lines[end:end] = [_row(c) for c in add]
        _write(lib_path, _log(lines, f"{args.date}: {P.plural(len(add), 'element')} from the story plan `{sid}` (state `idea`): "
                                     + ", ".join(c[0] for c in add) + "."))
        for c in add:
            rep.info("added", c[0], f"{c[1]}: {c[2]}")
    return finish(rep, story=sid, added=len(add), library=P.rel(library_path(brand)))


CANON_START = """<!-- Brand component: the story canon of brand {brand} (the Story writer's file). Every character, place, item and ability a story of this brand can use. Rules: plan/story/story-process.md §8. Only src/story/elements.py writes this file. -->

# Elements: brand `{brand}`

```json
{header}
```

> **What this is:** everything the stories of this brand have invented, so a later season or story can use it again: what each thing is, its rule and its limit.
> - A row in the state `used` is part of a season's story (its plan or its script is approved). A row in the state `idea` is promised by a story plan and no season uses it yet.
> - Whether a thing is drawn yet is not here. That is Video production's list, the asset register (named by the kit card), joined to this one by the ID. A story does not read it.
>
> **This list is a starting idea, not a limit.** A story may add any element and may change any element here. The rules: `plan/story/story-process.md` §8.
>
> **The rows marked `start`** are what existed before the first story plan: what the character page says. A story plan may change them.

## The elements
| ID | Kind | Name | What it is | Rule | Limit | State | From |
|---|---|---|---|---|---|---|---|

## Changelog
- {date}: opened for a new series (`elements.py start`).
"""


def cmd_start(args, rep):
    brand = args.brand
    page = Path(P.ROOT) / "components/brands" / brand / "brand.md"
    h, problem = P.read_header(page)
    if problem or (h or {}).get("type") != "brand" or h.get("id") != brand:
        P.die(rep, "canon", brand, f"{P.rel(page)}: {problem or 'not the character page of this brand'}. The character page comes first "
                                   f"(plan/operating-new-series.md §2)")
    if not ELEMENT_ID_RE.match(args.id):
        P.die(rep, "id", args.id, "an element ID has small letters, digits and '-' only")
    path = library_path(brand)
    if not path.is_file():
        path.write_text(CANON_START.format(brand=brand, date=args.date, header=json.dumps(
            {"type": "elements", "brand": brand, "kinds": list(KINDS), "states": list(STATES)}, indent=2)), encoding="utf-8", newline="\n")
        rep.info("canon", brand, f"opened {P.rel(path)}")
    lib, problem = load(brand)
    if problem:
        P.die(rep, "library", brand, problem)
    later = [r["ID"] for r in lib if (r["From"].split() or [""])[0] != "start"]
    if later:
        P.die(rep, "canon", brand, f"a story has entered its elements already ({', '.join(later[:4])}): from then on only an approved "
                                   f"plan or script changes the canon")
    there, why = next((r for r in lib if r["ID"] == args.id), None), " ".join((args.why or "").split())
    if there and not why:
        P.die(rep, "clash", args.id, "the canon has this ID already. To write its row again (no story has used the canon yet: the set-up "
                                     "review found something), give the whole row and --why \"<what the review found>\"")
    if why and not there:
        P.die(rep, "args", args.id, "--why is for a row that is written again, and the canon has no such ID yet")
    plans = [p.parent.name for p in sorted((P.ROOT / "components/stories").glob("*/story.md")) if (h_ := P.read_header(p)[0]) and brand_of(h_.get("brand")) == brand and is_approved(p, h_)]
    if plans:                                                                               # (for a new row, too: neither the plan nor its reader knew it)
        P.die(rep, "canon", brand, f"the story plan of {', '.join(plans)} is approved, and it was read against this canon: from then on only an approved plan or script "
                                   f"changes it (its \"Element changes\"), or the producer the state and the limit of a row (elements.py set)")
    if there and there["State"].strip() == "retired":
        P.die(rep, "canon", args.id, f"this row is retired. To use it again: python3 src/story/elements.py set {args.id} used --brand {brand} --why \"…\"")
    kind = args.kind or (there["Kind"].strip() if there else "character")                  # (what a second call does not name stays as it was)
    limit = args.limit or (there["Limit"].strip() if there else "none")
    lines = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    start, end = _span(lines)
    row = _row([args.id, kind, args.name, args.what, args.rule, limit, "used", "start"])
    if there:
        lines[next(k for k in range(start, end) if clean_id(H._cells(lines[k])[0]) == args.id)] = row
        said = f"{args.date}: `{args.id}` ({kind}), its row written again before the first story plan: {why}"
    else:
        lines[end:end] = [row]
        said = f"{args.date}: `{args.id}` ({kind}), from the character page, before the first story plan."
    _write(path, _log(lines, said))
    R.add(path, "SW11 update_canon", "program", "pass", f"start: {args.id} ({kind})" + (f", written again: {why}" if there else ""), root=P.ROOT, date=args.date)
    rep.info("changed" if there else "added", args.id, f"{kind}: {args.name}")
    return finish(rep, brand=brand, **{"changed" if there else "added": 1}, library=P.rel(path))


PLAN_READY = ("plan_approved", "storyboards", "making", "owner_review", "passed", "adjust")


def cmd_plan(args, rep):
    path = SL.plan_path(args.season, P.ROOT)
    h, problem = P.read_header(path)
    if problem:
        P.die(rep, "plan", args.season, problem)
    if h.get("type") != "season_plan" and (h.get("type") != "season" or h.get("process") != 2):
        P.die(rep, "plan", args.season, f"{P.rel(path)} is not a season plan")
    if not is_approved(path, h):
        P.die(rep, "plan", args.season, f"the plan is not approved (status {h.get('status')!r}): only an approved plan changes the library")
    page = "the season plan"
    if args.script:
        path = (SL.season_story_dir(args.season) or path.parent) / "script-draft.md"
        dh, problem = P.read_header(path)
        if problem:
            P.die(rep, "plan", args.season, problem)
        if dh.get("type") != "script_draft" or not is_approved(path, dh):
            P.die(rep, "plan", args.season, f"{P.rel(path)} is not approved: only an approved script draft changes the library")
        page = "the script of"
    elif args.outlines:
        path = Path(P.ROOT) / "content" / args.season / "outlines.md"
        oh, problem = P.read_header(path)
        if problem:
            P.die(rep, "plan", args.season, problem)
        if oh.get("type") != "outlines" or oh.get("status") != "approved":
            P.die(rep, "plan", args.season, f"the outlines' status is {oh.get('status')!r}: only approved outlines change the library")
        page = "the outlines of"
    late = args.script or args.outlines
    sh, problem = P.read_header(story_path(str(h.get("story") or "-")))
    if problem:
        P.die(rep, "plan", args.season, problem)
    brand = brand_of(sh.get("brand"))
    lib, problem = load(brand)
    if problem:
        P.die(rep, "library", brand, problem)
    try:
        changes = H.table(path, "Element changes", strict=True)
        things = [] if late else H.table(path, "The new things", strict=True)
    except ValueError as e:
        P.die(rep, "plan", args.season, str(e))
    known = {r["ID"]: r for r in lib}
    lib_path = library_path(brand)
    lines = lib_path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    start, end = _span(lines)
    where = {clean_id(H._cells(lines[k])[0]): k for k in range(start, end)}
    add, notes = [], []
    for r in changes:
        eid = clean_id(r.get("ID", ""))
        if not ELEMENT_ID_RE.match(eid) or r.get("Kind", "").strip() not in KINDS:
            rep.error("changes", eid or "-", "a bad ID or kind: run storycheck.py on the plan first")
        elif r.get("Change", "").strip().lower() == "new":
            if eid in known:
                if (known[eid]["From"].split() or [""])[0] == args.season:
                    # the page that added it was changed and approved again (a revision; "back one level"): the row follows
                    cells = H._cells(lines[where[eid]])
                    new = [cells[0], r["Kind"].strip(), r["Name"].strip(), r["What it is"].strip(), r["Rule"].strip(),
                           r["Limit"].strip()] + cells[6:]
                    # a row another page (or a hand) changed since is the later page's: left as it is, and said as before
                    if new == cells or touched_since(lines, eid, page, args.season):
                        rep.info("known", eid, "already in the library from this plan")
                    else:
                        lines[where[eid]] = _row(new)
                        notes.append(f"`{eid}` follows the page again (the page that added it was changed)")
                        rep.info("changed", eid, "the row follows the page again: the page that added it was changed")
                else:
                    rep.error("clash", eid, f"the library already has this ID (from {known[eid]['From']})")
            else:
                add.append([eid, r["Kind"].strip(), r["Name"], r["What it is"], r["Rule"], r["Limit"], "used", args.season])
        elif eid not in known:
            rep.error("changes", eid, "a change to an element the library doesn't have")
        else:
            cells = H._cells(lines[where[eid]])
            new = [cells[0], cells[1], r["Name"].strip(), r["What it is"].strip(), r["Rule"].strip(), r["Limit"].strip()] + cells[6:]
            if new != cells:
                lines[where[eid]] = _row(new)
                notes.append(f"`{eid}` changed by `{args.season}` ({r['Change'].strip()})")
                rep.info("changed", eid, r["Change"].strip())
    if rep.errors:
        return finish(rep, season=args.season, added=0)
    moved = []
    shown = [clean_id(r.get("Element", "")) for r in things]
    if args.script:
        # what an approved script shows is used, whatever the plan listed. (An element of a later season may be
        # shown once in this one; its plan could not list it, and the canon would go on calling it an idea.)
        for m in re.finditer(r"^\|\s*Elements\s*\|(.*)\|\s*$", path.read_text(encoding="utf-8"), re.M):
            shown += [e for e in SL.ids_in(m.group(1)) if e not in shown]
    for eid in shown:
        if eid in where:
            cells = H._cells(lines[where[eid]])
            if cells[6] == "idea":
                cells[6] = "used"
                lines[where[eid]] = _row(cells)
                moved.append(eid)
                rep.info("used", eid, "idea -> used")
    lines[end:end] = [_row(c) for c in add]
    for c in add:
        rep.info("added", c[0], f"{c[1]}: {c[2]} (used)")
    if add or moved or notes:
        parts = ([f"{P.plural(len(add), 'new element')} ({', '.join(c[0] for c in add)})"] if add else []) \
            + ([f"{len(moved)} from idea to used ({', '.join(moved)})"] if moved else []) + notes
        _write(lib_path, _log(lines, f"{args.date}: {page} `{args.season}`: " + "; ".join(parts) + "."))
    return finish(rep, season=args.season, added=len(add), used=len(moved), changed=len(notes))


def cmd_set(args, rep):
    brand = args.brand or only_brand()
    if not brand:
        P.die(rep, "brand", "-", "more than one brand: give --brand")
    if args.state not in STATES:
        P.die(rep, "state", args.element, f"the state {args.state!r} is not one of: {', '.join(STATES)}")
    if not (args.why or "").strip():
        P.die(rep, "args", args.element, 'a change by hand needs --why "<reason>": a season\'s elements enter the canon through '
                                         '`elements.py add` and `elements.py plan`, from approved pages')
    lib, problem = load(brand)
    if problem:
        P.die(rep, "library", brand, problem)
    if args.element not in [r["ID"] for r in lib]:
        P.die(rep, "id", args.element, "no such element in the library")
    lib_path = library_path(brand)
    lines = lib_path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    start, end = _span(lines)
    for k in range(start, end):
        cells = H._cells(lines[k])
        if clean_id(cells[0]) != args.element:
            continue
        old, was = cells[6], cells[5]
        cells[6] = args.state
        note = f"{args.date}: `{args.element}` {old} → {args.state}."
        if args.limit is not None and args.limit.strip() != was:
            cells[5] = args.limit.strip().replace("|", "/")
            note = f"{args.date}: `{args.element}` its limit by hand: was \"{was}\", now \"{cells[5]}\" ({args.why.strip()})."
            warn_drawing(rep, args.element, cells[5])
        lines[k] = _row(cells)
        _write(lib_path, _log(lines, note))
        R.add(lib_path, "SW11 update_canon", "producer", "pass",
              f"by hand: `{args.element}` {old} → {args.state}" + (f", its limit \"{was}\" → \"{cells[5]}\"" if cells[5] != was else "") + f": {args.why.strip()}",
              date=args.date, element=args.element)
        rep.info("set", args.element, f"{old} -> {args.state}")
        break
    return finish(rep, brand=brand, element=args.element, state=args.state)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    today = datetime.date.today().isoformat()
    a = sub.add_parser("list")
    a.add_argument("--brand"), a.add_argument("--kind", choices=KINDS), a.add_argument("--state", choices=STATES)
    a = sub.add_parser("add")
    a.add_argument("story"), a.add_argument("--date", default=today)
    a = sub.add_parser("plan")
    a.add_argument("season"), a.add_argument("--outlines", action="store_true"), a.add_argument("--script", action="store_true")
    a.add_argument("--date", default=today)
    a = sub.add_parser("set")
    a.add_argument("element"), a.add_argument("state"), a.add_argument("--brand"), a.add_argument("--why"), a.add_argument("--limit")
    a.add_argument("--date", default=today)
    a = sub.add_parser("start")
    a.add_argument("brand"), a.add_argument("--id", required=True), a.add_argument("--kind", choices=KINDS)
    a.add_argument("--name", required=True), a.add_argument("--what", required=True), a.add_argument("--rule", required=True)
    a.add_argument("--limit"), a.add_argument("--why"), a.add_argument("--date", default=today)
    args = ap.parse_args(argv)
    rep = P.Report()
    return {"list": cmd_list, "add": cmd_add, "plan": cmd_plan, "set": cmd_set, "start": cmd_start}[args.cmd](args, rep)


if __name__ == "__main__":
    sys.exit(main())
