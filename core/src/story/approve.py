#!/usr/bin/env python3
"""approve.py: record the producer's approval of one page of the Story writer (function SW10 approve).

usage:
    python3 src/story/approve.py <story_id | season_id | page.md> [--outline | --script] --by producer [--note "<text>"]
                                 [--no-coverage "<why>"] [--accept-open "<why>"]

A season ID names its season plan; with --script, its script draft; with --outline, the outline of its episodes.

It approves only what the records allow:
1. the program check has no ERROR (src/story/storycheck.py, run here on the page as it is now);
2. the reader has read it: `<page>-coverage.md` beside the page (SW7), with the verdict "pass" on this draft; or a
   coverage of an earlier draft plus `<page>-notes-check.md` (SW9) on this draft with no open note.
   The reader's files name the page, the draft and the page's content hash as it was read: a page changed after the
   read (even with the same draft number) was not read.
   --no-coverage "<why>" approves without a reader in one case only: a revision of a page approved before (the
   producer read the change). Never a first draft, and never against the reader's "revise" (on this draft, or on any
   draft the reader read after the last approval).
   --accept-open "<why>" approves with notes still open after the one rewrite (the producer's call, on the record).
Then it adds a pass record to `records.jsonl` beside the page (src/common/records.py). The record carries the page's
content hash: change the page afterwards and the approval no longer counts. Nobody types a status by hand.

Output: the check's lines, then 'PASS approve <page> draft <n>' or 'ERROR approve …', then a JSON summary.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import orderlib as O                     # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import storycheck as SC                  # noqa: E402

STEMS = {"story.md": "story", "plan.md": "plan", "script-draft.md": "script"}
FUNCTION = SC.APPROVE


def reader_files(page):
    stem = STEMS.get(page.name, page.stem)
    return page.parent / f"{stem}-coverage.md", page.parent / f"{stem}-notes-check.md"


def coverage_state(page, draft, root=P.ROOT):
    """(ok, text, step): whether the reader's files allow an approval of this draft of the page AS IT IS NOW, and the
    function that comes next: "SW7 cover", "SW8 rewrite", "SW9 check_notes", "decide" (a note is still open after the
    one rewrite: the producer's call) or "SW10 approve".
    The reader's files name the page ("of"), the draft they read ("draft") and the page's content hash as it was read
    ("hash", from `python3 src/common/records.py hash <page>`): a page changed after the read was not read."""
    cov, chk = reader_files(page)
    rel, now = P.rel(page, root), R.file_hash(page)
    ch, problem = P.read_header(cov)
    if problem:
        return False, f"no coverage ({P.rel(cov, root)}): the reader reads the page first (SW7)", "SW7 cover"
    if ch.get("type") != "coverage" or type(ch.get("draft")) is not int:           # a number, not true/false
        return False, f'{P.rel(cov, root)}: the header must have "type": "coverage" and the "draft" it read', "SW7 cover"
    if ch.get("of") != rel:
        return False, f'{P.rel(cov, root)} is the coverage of "{ch.get("of")}", not of {rel}', "SW7 cover"
    if type(draft) is not int or ch["draft"] > draft:
        return False, (f"the coverage is of draft {ch['draft']}, and the page says draft {draft}: a draft number only goes "
                       f"up"), "SW7 cover"
    changed = ("the page changed after the reader read it (the {what} names the page's hash {was}; it is {now} now): a "
               "change is a new draft, and the reader reads the page as it is")
    if ch["draft"] == draft:
        if ch.get("hash") != now:
            return False, changed.format(what="coverage", was=ch.get("hash"), now=now), "SW7 cover"
        if ch.get("verdict") == "pass":
            return True, f"coverage of draft {draft}: pass", "SW10 approve"
        return False, (f"the coverage of draft {draft} says \"{ch.get('verdict')}\": the writer rewrites once (SW8), then the "
                       f"reader checks its notes (SW9)"), "SW8 rewrite"
    nh, problem = P.read_header(chk)
    if problem or nh.get("type") != "notes_check" or nh.get("draft") != draft or nh.get("of") != rel:
        return False, (f"draft {draft} has no notes check ({P.rel(chk, root)}): the reader checks its own notes on the "
                       f"rewrite (SW9)"), "SW9 check_notes"
    if nh.get("hash") != now:
        return False, changed.format(what="notes check", was=nh.get("hash"), now=now), "SW9 check_notes"
    if nh.get("open") == 0 and nh.get("verdict") == "pass":
        return True, f"coverage of draft {ch['draft']}, notes check of draft {draft}: no open note", "SW10 approve"
    new = nh.get("new_faults") if type(nh.get("new_faults")) is int and nh.get("new_faults") > 0 else 0
    return False, (f"the notes check of draft {draft} has {nh.get('open')} open{f' and {new} new' if new else ''}: the "
                   f"producer decides (--accept-open \"<why>\", a changed brief, or back one level)"), "decide"


def last_pass(page, root=P.ROOT):
    """The last pass record of SW10 on a page (on any earlier content of it), or None."""
    before = [r for r in R.load(page) if r.get("output") == P.rel(page, root) and r.get("function") == FUNCTION
              and r.get("verdict") == "pass"]
    return before[-1] if before else None


def no_reader_allowed(page, h, step, root=P.ROOT):
    """(ok, why, reader): --no-coverage approves without the reader in one case only, and never against the reader's
    word ("reader" is True when it is the reader's "revise" that stands in the way):
    a revision of a page that was approved before (plan/story/story-writer.md §5c: the producer read the change).
    Never a first draft. And not when the reader has read a draft after that approval and said "revise": then the
    reader's word stands until its notes check passes, whatever the draft number is now."""
    if step in ("SW8 rewrite", "decide"):
        return False, ("the reader's verdict on this draft stands: --no-coverage cannot overrule it (the writer rewrites; "
                       "--accept-open is for a note still open after the one rewrite)"), True
    before = last_pass(page, root)
    if not before:
        return False, "--no-coverage is for a revision of a page that was approved before: a first draft is read by the reader (SW7)", False
    was = before.get("draft") if isinstance(before.get("draft"), int) else 0
    for f in reader_files(page):                    # the coverage, and the notes check: the reader's word in either
        ch, problem = P.read_header(f)
        if problem or not isinstance(ch.get("draft"), int) or ch["draft"] <= was or ch.get("of") != P.rel(page, root):
            continue
        said = ch.get("verdict") == "pass" and (ch.get("type") != "notes_check" or ch.get("open") == 0)
        if not said:
            return False, (f"the reader read draft {ch['draft']} after the last approval (draft {was}) and said "
                           f"\"{ch.get('verdict')}\": its word stands until its notes check passes (SW9); --no-coverage cannot overrule it"), True
    return True, f"a revision of the page approved on {before.get('date')} (draft {before.get('draft')})", False


def next_step(page, h, root=P.ROOT):
    """(step, text): the function that is owed on a page that is not approved as it is now. One of "SW7 cover",
    "SW8 rewrite", "SW9 check_notes", "decide", "SW10 approve" (the reader's files allow it) or "SW10 approve
    --no-coverage" (a revision of an approved page the reader has not said "revise" to). src/pipeline.py shows it,
    so the view never names an approval that this program would refuse."""
    ok, text, step = coverage_state(page, h.get("draft"), root)
    if ok:
        return "SW10 approve", text
    allowed, why, reader = no_reader_allowed(page, h, step, root)
    if allowed:
        return "SW10 approve --no-coverage", why
    if reader and step in ("SW7 cover", "SW9 check_notes"):     # a revision the reader said "revise" to, rewritten since
        return "SW9 check_notes", why
    return step, text


def main(argv=None):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("page")
    ap.add_argument("--script", action="store_true")
    ap.add_argument("--outline", action="store_true")
    ap.add_argument("--by", required=True, choices=("producer",), help="SW10 is the producer's approval")
    ap.add_argument("--note")
    ap.add_argument("--no-coverage", dest="no_coverage")
    ap.add_argument("--accept-open", dest="accept_open")
    ap.add_argument("--date")
    a = ap.parse_args(argv)
    rep = P.Report()
    page = SC.resolve(a.page, which="script" if a.script else ("outline" if a.outline else None))
    h, problem = P.read_header(page)
    if problem:
        P.die(rep, "approve", a.page, problem)
    if h.get("process") != 3:
        P.die(rep, "approve", a.page, f"{P.rel(page)} is not a process-3 page: give it the class's form first (\"process\": 3, a draft "
                                      f"number, no status); a typed status approves nothing")
    out = SC.run(page, rep)
    if rep.errors:
        rep.error("approve", h.get("id") or "-", f"the program check has {P.plural(rep.errors, 'error')}: fix the page first")
        print(json.dumps({"errors": rep.errors, "approved": False}))
        return 1
    ok, text, step = coverage_state(page, h.get("draft"))
    if not ok and a.no_coverage:
        allowed, why, _ = no_reader_allowed(page, h, step)
        ok, text = (True, f"no coverage: {a.no_coverage} ({why})") if allowed else (False, why)
    elif not ok and a.accept_open and step == "decide":
        ok, text = True, f"open notes accepted: {a.accept_open}"
    if not ok:
        rep.error("approve", h.get("id") or "-", text)
        print(json.dumps({"errors": rep.errors, "approved": False}))
        return 1
    extra = {}
    ref = (h.get("made_from") or {}).get("brief")       # the order the page was approved against (storycheck.brief_moved)
    if ref and (P.ROOT / str(ref)).is_file():
        extra["brief_hash"] = R.file_hash(P.ROOT / str(ref))
        oh, problem = O.read(h.get("id"))
        if not problem:                                # the shared inputs the story obeys
            extra["order_hash"] = O.story_hash(oh)
    for key, _ in SC.ABOVE:                               # the pages above it, as they are now (storycheck.above_moved)
        ref = (h.get("made_from") or {}).get(key) if isinstance(h.get("made_from"), dict) else None
        if ref and (P.ROOT / str(ref)).is_file():
            extra[f"{key}_hash"] = R.file_hash(P.ROOT / str(ref))
    rec = R.add(page, FUNCTION, a.by, "pass", a.note, date=a.date, basis=text, **extra)
    print(f"PASS approve {rec['output']} draft {rec['draft']} ({text})")
    print(json.dumps({"errors": 0, "approved": True, "page": rec["output"], "draft": rec["draft"], "hash": rec["hash"], **{k: v for k, v in out.items() if k in ("season", "story", "page")}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
