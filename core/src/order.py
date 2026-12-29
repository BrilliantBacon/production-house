#!/usr/bin/env python3
"""order.py: the input page of a season or of a new story, the order: every input of both modules on one page, input/<id>.md (the main
program's first job; plan/production/producer.md §1b).

usage: python3 src/order.py new <id> --from <an earlier order's id>    draft the next order from an earlier one
       python3 src/order.py new <story id>                             a new series' first order, from the starting order
       python3 src/order.py check <id> [--part story|production|all]   every input there, by name and version
       python3 src/order.py show <id>                                  the order as a table, and who obeys what
       python3 src/order.py files <id> --part story|production         the files that module reads, and nothing else

Who runs it: the producer. <id> is a season ID (ab-s04) or, for a new story plan, the story's ID (ab-short2).
`new` copies the earlier order and shows what it did: the versions are the components' versions of today; what must be
decided every time is written as <…>, and `check` fails until it is filled in: a test or a real season (the first season of a story takes
that over from the story's order), the idea in the user's own words, what the last season taught. It never overwrites a page.
A new series starts with its story's order: `new <code>-short1`, with no --from, is drafted from the starting
order (components/order-start.md): what every series shares (the format, the platforms, the theme, the look, the fixed
rules); the series' own inputs (the characters, the setting, the canon) are filled from its own pages, or written as
<…>. Its first season's order is then drafted from that story's order (`new <code>-s01 --from <code>-short1`): the style, the
engine and the file come from the starting order, the kit is the series' own. A season's order is never drafted from
another series' order (plan/operating-new-series.md). One series, one project: an order of another series is refused.
Output of `check`: one line per finding, then JSON {"errors": n, "warnings": n, "inputs": n}; exit 1 on an error.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import copy                              # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent / "common"))
import orderlib as O                     # noqa: E402
import prodlib as P                      # noqa: E402
import projectlib as PL                  # noqa: E402
import scriptlib as SL                   # noqa: E402

KINDS = ("theme", "setting", "brand", "look", "style", "engine", "format", "kit", "rules")      # an input that names one component


def order_json(h):
    """The header with one input per line: the page is read by people."""
    lines = []
    for k, v in h.items():
        if k in O.BLOCKS:
            inner = ",\n".join(f"    {json.dumps(a)}: {json.dumps(b, ensure_ascii=False)}" for a, b in v.items())
            lines.append(f"  {json.dumps(k)}: {{\n{inner}\n  }}")
        else:
            lines.append(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}")
    return "{\n" + ",\n".join(lines) + "\n}"


IDEA = """<What it is about, in your own words: the wish or the event, what must be in it, what must not, what should differ from the last one.
One line is enough. {none}>"""


THE_FIRST_SEASON = """
**A number of films or a length that was asked for** goes beside `seasons` as well, and the first season's order takes it over: `"count": 3, "spares": 0, "length_s": [20, 30]` (outside the usual length with `"length_why": "<the words of whoever asks>"`). **One film alone:** `"seasons": [1, 1], "count": 1, "spares": 0`.
"""


def ask_for_the_idea(h, row):
    """The gap for the user's own words. A season's gap says what the story plan has for it already."""
    if h["for"] != "season":
        return IDEA.format(none="No idea? Write: the writer proposes.")
    has = re.sub("[<>]", "", O.planned(h, row)) if row else ""
    return IDEA.format(none=(has[0].upper() + has[1:] + ". To take that, write: the story plan decides. An idea of your own wins over it." if has else
                             "No idea? Write: the story plan decides."))


def page(h, row=None):
    """The order page: what to fill in, the header, the place for the user's own words, and who uses what. `row`: the season's row of the story plan."""
    name = f"season `{h['id']}`" if h["for"] == "season" else f"story `{h['id']}`"
    rows = []
    for block, key, text, sw, vp, _ in O.wanted(h["for"], "all"):
        rows.append(f"| {block} | `{key}` | {text} | {sw} | {vp} |")
    return f"""<!-- The input of {name}: every input of both modules, by name and version (the order). Whoever asks for the videos fills it in, or the producer does it for them; neither module changes it. Form and rules: src/order.py. -->

# Order: {name}

**Fill in every `<…>`, and change what should be different this time:** who watches and in which tone (`audience`, `tone`: a theme), the goal (`purpose`; `real`: people will see the films, `test`: they only try something), the app (`platforms`), short or long, how many and how long (`episodes`), the language (`language`), and the idea, below. The other lines are filled in already; a line that nobody spoke of stays. What can be named stands in `components/themes/`, `components/platforms/` and `components/formats/`; the page behind each name: `python3 src/order.py files {h['id']} --part story`. Then: `python3 src/order.py check {h['id']}` (0 errors).
{THE_FIRST_SEASON if h["for"] == "story" else ""}
```json
{order_json(h)}
```

## The idea
{ask_for_the_idea(h, row)}

## Who uses what
"obey": the module must follow it. "know": the module is told, and no check fails on it. "-": not given.

| Block | Input | What it is | Story writer | Video production |
|---|---|---|---|---|
{chr(10).join(rows)}
"""


def today(ref, kind, root, notes, rid):
    """The same component at its version of today."""
    got = O.ref_of(ref)
    if not got:
        return ref
    try:
        h, _ = P.load_component(kind, got[0], root)
    except P.ComponentError:
        return ref
    now = f"{got[0]}@{h.get('version')}"
    if now != ref:
        notes.append(f"{rid}: {ref} -> {now}")
    return now


OWN = ("setting", "characters", "character_looks")          # the shared inputs that belong to one series
START = "components/order-start.md"                         # the starting order: a new series' first draft
KIT_OWN = ("kit", "sound", "captions")                      # Video production's inputs that name the series' kit


def start_order(root):
    """(the header of the starting order, None) or (None, why)."""
    h, problem = P.read_header(Path(root) / START)
    if problem or (h or {}).get("type") != "order":
        return None, f"{START}: {problem or 'not an order page'}"
    return h, None


def the_setting(brand, root):
    """The one setting this series has, at its version; a gap when there is none, or a choice."""
    there = [f"{h.get('id')}@{h.get('version')}" for h in (P.read_header(p)[0] or {} for p in sorted((Path(root) / "components/settings").glob(f"{brand}-*.md"))) if h.get("id")]
    return there[0] if len(there) == 1 else f"<{' or '.join(there)}>" if there else f"<{brand}-…@1.0: the ID and the version of a page in components/settings/, written first>"


def draft(oid, frm, root):
    """(the header of the next order, the notes about newer versions), or (None, why). frm None: a new series' first
    order, drafted from the starting order."""
    kind = "season" if O.SEASON_ID.match(oid) else "story"
    brand = O.brand_of(oid)
    start, problem = start_order(root)
    if frm is None:
        if kind == "season":
            return None, (f"a season's order is drafted from its story's order or from the last season's: "
                          f"python3 src/order.py new {oid} --from <{brand}-short1 | the last season of its kind, short or long>")
        if problem:
            return None, problem
        old, frm = start, "the starting order"
    else:
        old, problem_ = O.read(frm, root)
        if problem_:
            return None, problem_
    was = old.get("for") if old is not start else "start"
    other = old is start or O.brand_of(frm) != brand
    if other and kind == "season":
        return None, (f"{frm} is an order of another series ({O.brand_of(frm)}). A new series starts with its story's order: "
                      f"python3 src/order.py new {brand}-short1 --from {frm}; its first season is then drafted from that one "
                      f"(plan/operating-new-series.md)")
    notes, h = [], {"type": "order", "id": oid, "for": kind}
    if kind == "season":
        h["story"] = old.get("story") if was == "season" else old.get("id")
        h["season_no"] = old["season_no"] + 1 if was == "season" else 1
    h["written_by"], h["date"] = "producer", datetime.date.today().isoformat()
    for block, key, _, _, _, what in O.wanted(kind, "all"):
        v, rid = copy.deepcopy(O.value(old, block, key)), f"{block}.{key}"
        if v is None and block == "video_production" and was == "story":
            # the first season of a story: its story's order carries no production input. The house's choices come from
            # the starting order; the kit is this series' own
            if key in KIT_OWN:
                kits = sorted(p.parent.name for p in (Path(root) / "components/kits").glob(f"{brand}-*/kit.md"))
                # (the kit's version of today, without a note: "@0.0" here is only a way to ask for it)
                v = (today(f"{kits[0]}@0.0", "kit", root, [], rid) if len(kits) == 1
                     else f"<the kit of this series: components/kits/{brand}-<style>/kit.md (VP0 open_kit)>")
                what = "kit"
            elif key == "file":                              # the file goes with the format, and the starting order is a short's
                v = today(f"{O.id_of(O.value(h, 'shared', 'episodes').get('format'))}@0.0", what, root, [], rid)
            elif start is not None:
                v = copy.deepcopy(O.value(start, block, key))
        if what in KINDS:
            v = today(v, what, root, notes, rid)
        elif what == "platforms" and isinstance(v, list):
            v = [today(x, "platform", root, notes, rid) for x in v]
        elif what == "language" and isinstance(v, dict):
            v["theme"] = today(v.get("theme"), "theme", root, notes, rid)
        elif what == "episodes" and isinstance(v, dict):
            fmt = today(v.get("format"), "format", root, notes, rid)
            if kind == "story":
                v = {"format": fmt, "seasons": v.get("seasons") or [4, 5]}
                if was == "story" and v["seasons"] != [4, 5]:
                    notes.append(f"from the order of {frm}: {rid} = seasons {json.dumps(v['seasons'])}, as many as that story has. Change it here if this one is to have others ([4, 5] is a series)")
            elif was == "season":
                v["format"] = fmt
                if "length_why" in v:                      # the reason was that season's
                    v["length_why"] = "<why this length again: it is outside the usual one; or change length_s, and take this line out>"
            else:
                # a story's first season: the numbers its story's order names already (whoever asked has said them), and
                # for the rest the starting numbers of this format, which are on the starting order
                said = {k: v[k] for k in ("count", "spares", "length_s", "length_why") if k in v}
                if said:
                    notes.append(f"from the order of the story, {frm}: {rid} = " + ", ".join(f"{k} {json.dumps(x, ensure_ascii=False)}" for k, x in said.items()))
                s = O.value(start, block, key) if start is not None else None
                if isinstance(s, dict) and "count" in s and O.id_of(s.get("format")) == O.id_of(fmt):
                    rest = {k: s.get(k) for k in ("count", "spares", "length_s") if k not in said}
                    if rest:
                        notes.append(f"from the starting order ({START}): {rid} = " + ", ".join(f"{k} {x}" for k, x in rest.items())
                                     + f", the starting numbers for a {O.id_of(fmt)} season. Change them here if this season differs")
                else:
                    rest = {k: x for k, x in (("count", "<how many>"), ("spares", "<how many>"), ("length_s", "<[shortest, longest]>")) if k not in said}
                v = {"format": fmt, **{k: said.get(k, rest.get(k)) for k in ("count", "spares", "length_s", "length_why") if k in said or k in rest}}
        if other and block == "shared" and key in OWN:      # another series' character and place are never copied
            page_ = Path(root) / f"components/brands/{brand}/brand.md"
            v = (today(f"{brand}@0.0", "brand", root, [], rid) if key != "setting" and page_.is_file() else
                 the_setting(brand, root) if key == "setting" else
                 f"<{brand}@version: write the character page components/brands/{brand}/brand.md first>")
        h.setdefault(block, {})[key] = v if v is not None else "<not on the earlier order: decide it>"
    if old is start:
        notes.append(f"from the starting order ({START}): the house's choices of today; setting, characters and character_looks "
                     f"are this series' own")
    elif other:
        notes.append(f"from another series ({O.brand_of(frm)}): only what every series shares was copied; setting, characters and "
                     f"character_looks are this series' own")
    # what is decided every time, and what follows from the new ID (a story's first season is asked for with the story: the same words)
    purpose = O.value(old, "shared", "purpose") or {}
    if kind == "season" and was == "story" and purpose.get("run") in O.RUNS:
        notes.append(f"from the order of the story, {frm}: shared.purpose = {purpose['run']}")
    else:
        h["shared"]["purpose"] = {"run": "<test | real>", "goal": purpose.get("goal") or "views"}
    stories = Path(root) / "components/stories"
    where = f"components/stories/{h['story']}/{oid}" if kind == "season" else f"components/stories/{oid}"
    canon = [f"components/brands/{brand}/elements.md"]
    if kind == "season":
        canon.append(f"components/stories/{h['story']}/story.md")
        canon += sorted(P.rel(p, root) for p in (stories / h["story"]).glob("*/script.md") if p.parent.name != oid)
    h["story_writer"] = {"idea": f"{where}/brief.md", "canon": canon, "last_review": "<what the owner and the viewers said last time, or none>"}
    if kind == "season":
        h["video_production"]["script"] = f"{where}/script.md"
        h["video_production"]["last_review"] = "<the lessons and the owner's words this season answers, or none>"
    return h, notes


def cmd_new(a, root):
    if not (O.SEASON_ID.match(a.id) or O.STORY_ID.match(a.id)):
        print(f"ERROR order - {a.id!r} is neither a season ID (ab-s04, two digits) nor a story ID (ab-short2)")
        return 1
    out = O.path_of(a.id, root)
    if out.exists():
        print(f"ERROR order - {P.rel(out, root)} exists: an order is changed by hand, never written again")
        return 1
    h, notes = draft(a.id, a.frm, root)
    row, bad = None, []
    if h is not None and h["for"] == "season":
        sh, row, bad = O.place(h, O.id_of(O.value(h, "shared", "episodes").get("format")), root)
        if sh is None:                                    # nothing a season could be a row of
            h, notes = None, bad[0][1]
    if h is None:
        print(f"ERROR order - {notes}")
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    P.write_new(out, page(h, row))
    print(f"MADE order {P.rel(out, root)} from {a.frm or START}")
    for n in notes:
        print(f"  {'note' if n.startswith('from ') else 'taken, the version of today'}: {n}")
    for line in ([O.planned(h, row) + ". Another idea than that? plan/production/producer.md §1b says what to do"] if row else []) + [why for _, why in bad]:
        print(f"  note: {line}")
    print("next: fill in every <…>, read every input, then: python3 src/order.py check " + a.id)
    return 0


def cmd_check(a, root):
    rep = P.Report()
    h, problem = O.read(a.id, root)
    if problem:
        rep.error("order", "-", problem)
    else:
        O.check(h, rep, root, a.part)
        idea, why = O.idea(a.id, root)
        if why:
            rep.error("order", "words", why)
        elif O.unlike_the_idea(h, idea):
            rep.warn("order", "words", O.unlike_the_idea(h, idea))
        script = SL.read_script(a.id, root) if h.get("for") == "season" else None
        if script and script["lock"] == "locked":
            must, told = O.compare(script["header"], h)
            if must:
                rep.error("order", "script", f"the locked script was written with other inputs: {O.said(must)}. The Story writer revises it, or the order goes back")
            if O.not_compared(script["header"]):
                rep.warn("order", "script", f"the script was locked before the order page existed: nothing can tell whether "
                                            f"{', '.join(O.not_compared(script['header']))} changed since. Change one only with a new script revision")
            if told:
                rep.warn("order", "script", f"changed since the script was locked: {O.said(told)}. The script stays approved; does a joke depend on it?")
    n = len(O.wanted(h.get("for"), a.part)) if h else 0
    if not rep.errors:
        print(f"next: python3 src/pipeline.py {a.id} (it names every step from here)")
    print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "inputs": n}))
    return 1 if rep.errors else 0


def cmd_show(a, root):
    h, problem = O.read(a.id, root)
    if problem:
        print(f"ERROR order - {problem}")
        return 1
    print(f"{'input':30} {'Story writer':13} {'production':11} value")
    for block, key, _, sw, vp, _ in O.wanted(h.get("for"), "all"):
        print(f"{block + '.' + key:30} {sw:13} {vp:11} {json.dumps(O.value(h, block, key), ensure_ascii=False)}")
    return 0


def cmd_files(a, root):
    h, problem = O.read(a.id, root)
    if problem:
        print(f"ERROR order - {problem}")
        return 1
    for keys, path, note in O.files(h, a.part, root):
        print(f"{path}" + (f" ({note})" if note else "") + f": {keys}" + ("" if (Path(root) / path).exists() else "   [not there yet]"))
    if a.part == "story":                                # (a reader opens one part of the brief at most, and never the look card)
        print("(the writer's list. The reader opens only what plan/story/coverage-sheet.md §1 names: of the brief one part at most, never the look card)")
    return 0


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("id")
    p.add_argument("--from", dest="frm")
    p = sub.add_parser("check")
    p.add_argument("id")
    p.add_argument("--part", choices=("story", "production", "all"), default="all")
    p = sub.add_parser("show")
    p.add_argument("id")
    p = sub.add_parser("files")
    p.add_argument("id")
    p.add_argument("--part", choices=("story", "production"), required=True)
    a = ap.parse_args(argv)
    why = PL.guard_id(root, a.id)                        # one series, one project
    if why:
        print(f"ERROR project {a.id} {why}")
        print(json.dumps({"errors": 1, "warnings": 0, "inputs": 0}))
        return 1
    return {"new": cmd_new, "check": cmd_check, "show": cmd_show, "files": cmd_files}[a.cmd](a, Path(root))


if __name__ == "__main__":
    sys.exit(main())
