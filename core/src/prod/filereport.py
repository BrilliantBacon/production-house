#!/usr/bin/env python3
"""filereport.py: file a report that an agent handed back as text (the output of VP5, VP6 and VP23;
plan/production/video-production.md, rule 7: "A report is the agent's last message").

The harness refuses a sub-agent's write of its report file, so a builder or a maker gives the report's full text in its
last message, and the producer files it word for word. This program does the filing: it takes the report out of the
message, holds it to what the later programs read from it, writes it to its place and leaves a record.

usage:
    python3 src/prod/filereport.py build <season_id> <lot> --from <file>     -> content/<season_id>/build/report-<lot>.md
    python3 src/prod/filereport.py piece <content_id>      --from <file>     -> <piece folder>/report.md
                                   [--agent "<the agent's name or ID>"] [--replace] [--date YYYY-MM-DD]

- <file> holds the message as it came: the few lines before the report and the lines the harness puts round it may be
  in it. The report starts at its title line ("# Build report: season <season_id>, lot <lot>", "# Report: <content_id>,
  …") and goes on to the end of the text, to the line that closes the message (</agent-message>), or to a line of the
  agent's own that says so ("=== end of report.md ==="). The spaces the harness puts before every line are taken off;
  nothing else is changed. When the title stands there more than once, the last one is taken.
- What it holds the text to, before anything is written: the header says what the report is of; and the parts a later
  program reads are there and can be read:
      build: "Built" (its table) and "For the manual" (assets.py register), "Tool limits" (toollimit.py, accept.py), and
             "Framings" when there is one (assets.py register)
      piece: "Listening notes" (storypack.py --videos), "Tool limits" (toollimit.py, accept.py), and the header's "made"
             and "made_by" (accept.py piece)
  A part that only people read ("Sizes", "Checks" …) and that is not there is a WARN.
- A report that is there already and says something else is never written over without --replace (its approval ends then:
  the record of a pass carries the hash of the text it was given for). The same text again: SKIP.
- The record (records.jsonl beside the report) carries the report's hash, who made it (the header's "made_by"), the file
  it was taken from, and the agent (--agent, or the name the harness gives in the message).

Output: 'MADE report <file> …', 'SKIP report …', 'WARN report …' or 'ERROR report …'; the last line is JSON.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import tempfile                          # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import assets as A                       # noqa: E402
import header as H                       # noqa: E402
import lots as LO                        # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import toollimit as TL                   # noqa: E402

# what a later program reads (a report without it is refused), and what only people read (a report without it is told so)
READ = {"build": {"Built": "assets.py register", "For the manual": "assets.py register", TL.SECTION: "toollimit.py and accept.py"},
        "piece": {"Listening notes": "storypack.py --videos", TL.SECTION: "toollimit.py and accept.py"}}
PEOPLE = {"build": ("Sizes", "Handles", "Checks", "Not built"),
          "piece": ("Build notes", "What was looked at", "Licences", "Requests")}
END_RE = re.compile(r"</agent-message>|[\W_]*end of (the )?(build )?report\b", re.I)        # the line after a report


class Refuse(Exception):
    pass


def cut(text, title, ids):
    """The report's text out of a message: from its title line (a first-level heading that starts with `title` and names
    every one of `ids`) to its end. Returns (text, how often the title stands there)."""
    lines = text.replace("\r\n", "\n").split("\n")
    heads = [i for i, l in enumerate(lines) if re.match(rf"\s*#\s+{re.escape(title)}\b", l)]
    mine = [i for i in heads if all(re.search(rf"(?<![\w-]){re.escape(x)}(?![\w-])", lines[i]) for x in ids)]
    if not mine:
        other = f'; it holds "{lines[heads[-1]].strip()}"' if heads else ""
        raise Refuse(f'the text holds no report of {" ".join(ids)}: no line "# {title}: …" that names it{other}')
    first = mine[-1]
    pad = lines[first][:len(lines[first]) - len(lines[first].lstrip())]         # what the harness put before every line
    fence = re.fullmatch(r"\s*(`{3,}|~{3,})\s*(markdown|md)?\s*", lines[first - 1]) if first else None     # the whole text in a block
    out = []
    for line in lines[first:]:
        if line.strip() and not line.startswith(pad):                           # a line outside the message's own lines
            break
        line = line[len(pad):]
        if END_RE.match(line):
            break
        out.append(line)
    while out and not out[-1].strip():
        out.pop()
    if fence and out[-1].strip() == fence.group(1):
        out.pop()
    return "\n".join(out).rstrip() + "\n", len(mine)


def check(kind, text, head, rep, rid):
    """Refuse a text that a later program could not read, before it is filed."""
    with tempfile.TemporaryDirectory() as tmp:                                  # (the readers read a file)
        page = Path(tmp) / "report.md"
        page.write_text(text, encoding="utf-8", newline="\n")
        h, problem = P.read_header(page)
        if problem:
            raise Refuse(f"the report has no JSON header that can be read ({problem.rsplit(': ', 1)[-1]})")
        wrong = [f'"{k}" is {json.dumps(h.get(k))}, not {json.dumps(v)}' for k, v in head.items() if h.get(k) != v]
        if wrong:
            raise Refuse(f"the report's header is not this report's: {'; '.join(wrong)}")
        lost = [f'"{name}" ({who})' for name, who in READ[kind].items() if not (P.section(text, name) or "").strip()]
        lost += [f'the header\'s "{k}" (accept.py piece)' for k in ("made", "made_by") if kind == "piece" and not h.get(k)]
        if lost:
            raise Refuse(f"the report has nothing under what a later program reads: {', '.join(lost)}; write \"None\" where there is "
                         f"nothing to say. Ask the agent for the full text (a message can be cut short)")
        try:
            if kind == "build":
                rows = A.read_built(page)
                if any(not (r.get("ID") or "").strip() or not (r.get("Built as") or "").strip() for r in rows) or not rows:
                    raise ValueError('a row of "Built" needs an ID and its drawing names (Built as)')
                A.read_framings(page)
            TL.report_rows(page)
        except ValueError as e:
            raise Refuse(str(e).replace(P.rel(page), "the report").replace(str(page), "the report")) from None
        for name in PEOPLE[kind]:
            if P.section(text, name) is None:
                rep.warn("report", rid, f'the template\'s "{name}" is not in it')
    return h


def main(argv=None):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("kind", choices=("build", "piece"))
    ap.add_argument("target", help="a season (build) or a piece's ID (piece)")
    ap.add_argument("lot", nargs="?")
    ap.add_argument("--from", dest="source", required=True, metavar="FILE", help="the agent's message, as it came")
    ap.add_argument("--agent", help="the agent's name or ID, for the record")
    ap.add_argument("--replace", action="store_true", help="write over a report that says something else")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    a = ap.parse_args(argv)
    rep = P.Report()
    try:
        if a.kind == "build":
            build = P.ROOT / "content" / a.target / "build"
            if not a.lot or not (build / f"order-{a.lot}.md").is_file():
                raise Refuse(f"no build order {P.rel(build / f'order-{a.lot}.md')}: a report is of a lot that was ordered "
                             f"(filereport.py build <season_id> <lot>)")
            target, rid = build / f"report-{a.lot}.md", f"{a.target} lot {a.lot}"
            title, ids, head = "Build report", (a.target, a.lot), {"type": "build_report", "id": a.target, "lot": a.lot}
            function = "VP6 build_scene_kit" if LO.scene_kit(build / f"order-{a.lot}.md") else "VP5 build_assets"     # what the lot is, its order says
        else:
            folder = P.id_path(a.target)
            if a.lot or folder is None or not (Path(folder) / "piece.md").is_file():
                raise Refuse(f"{P.no_piece(a.target)} (filereport.py piece <content_id>)")
            target, rid = Path(folder) / "report.md", a.target
            title, ids, head = "Report", (a.target,), {"type": "report", "piece": a.target}
            function = "VP23 report_piece"
        source = Path(a.source)
        if not source.is_file():
            raise Refuse(f"no file {a.source}")
        message = source.read_text(encoding="utf-8")
        text, times = cut(message, title, ids)
        h = check(a.kind, text, head, rep, rid)
        old = target.read_text(encoding="utf-8") if target.is_file() else None
        if old is not None and R.text_hash(old) == R.text_hash(text):
            print(f"SKIP report {P.rel(target)}: this very text is filed already")
            print(json.dumps({"errors": 0, "warnings": rep.warnings, "filed": False, "output": P.rel(target), "hash": R.file_hash(target)}))
            return 0
        if old is not None and not a.replace:
            parts = [n for n in (*READ[a.kind], *PEOPLE[a.kind]) if (P.section(old, n) or "").strip() != (P.section(text, n) or "").strip()]
            raise Refuse(f"{P.rel(target)} is there already and says something else ({', '.join(parts) or 'its header'}): --replace files "
                         f"this one in its place")
    except Refuse as e:
        rep.error("report", a.target, str(e))
        print(json.dumps({"errors": 1, "warnings": rep.warnings, "filed": False}))
        return 1
    if times > 1:
        rep.info("report", rid, f"the text holds the report's title {times} times: the last one is filed")
    target.write_text(text, encoding="utf-8", newline="\n")
    named = re.search(r'<agent-message from="([^"]+)">', message)
    rec = R.add(target, function, h.get("made_by") or ("builder" if a.kind == "build" else "maker"), "pass",
                f"filed word for word from the agent's last message ({source.name}){', in place of the one before' if old is not None else ''}",
                date=a.date, agent=a.agent or (named.group(1) if named else None))
    limits = len(TL.report_rows(target))
    print(f"MADE report {rec['output']} ({len(text.splitlines())} lines{'' if old is None else ', in place of the one before'}); "
          f"tool limits named: {limits}" + (f" (next: python3 src/prod/toollimit.py from-report {a.target}{' ' + a.lot if a.lot else ''})" if limits else ""))
    print(json.dumps({"errors": 0, "warnings": rep.warnings, "filed": True, "output": rec["output"], "hash": rec["hash"], "limits": limits}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
