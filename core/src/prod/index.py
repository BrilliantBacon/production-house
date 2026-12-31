#!/usr/bin/env python3
"""index.py: rebuild a series' episode index, components/series/<series_id>/episodes.md, from the files
(plan/production/producer.md §2).

usage: python3 src/prod/index.py <series_id>            rewrite the table under "## Episodes"
       python3 src/prod/index.py <series_id> --check    only print the differences (exit 1 if any)

Who runs it: the producer (after a brief, a storyboard approval, an OK or a DROP).
One row per episode folder content/<series_id>/<episode_id>/, sorted by episode number (as numbers):
  episode | status | title | logline | punchline | seed | tags | storyboards | pieces
- status, title, logline, punchline, seed: the episode.md header;
- tags: the first approved storyboard: hook:<…> gag:<…> topic:<…> end:<…> gags:<a+b>;
- storyboards: the approved storyboard IDs (the review's verdict is "approved"), joined with +;
- pieces: every piece with its status, e.g. <code>-s01e001-short-v1 (approved), joined with +; a finished one that was sent back says so.
Only that table changes; the rest of the file stays as it is. The files win over the old table.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import difflib                           # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402

COLUMNS = ["episode", "status", "title", "logline", "punchline", "seed", "tags", "storyboards", "pieces"]
STATUSES = ["planned", "in_progress", "done", "dropped"]
HEADING = "Episodes"
TAG_KEYS = [("hook", "hook_type"), ("gag", "gag_type"), ("topic", "topic"), ("end", "ending")]


def cell(v, rep, where):
    if v is None:
        return ""
    s = " ".join(str(v).split())
    if "|" in s:
        rep.warn("cell", where, "a '|' in a cell became '/' (cells never contain |)")
        s = s.replace("|", "/")
    return s


def tags_cell(tags):
    tags = tags if isinstance(tags, dict) else {}
    parts = [f"{short}:{tags.get(key) or '-'}" for short, key in TAG_KEYS]
    rec = tags.get("recurring")
    rec = "+".join(rec) if isinstance(rec, list) and rec else (rec if isinstance(rec, str) and rec else "-")
    return " ".join(parts + [f"gags:{rec}"])


def build_rows(series_id, rep):
    rows = []
    seen = {}
    for n, d in P.episode_dirs(series_id):
        if n in seen:
            rep.warn("episode", d.name, f"the same episode number as {seen[n]}")
        seen[n] = d.name
        eh, problem = P.read_header(d / "episode.md")
        if problem:
            rep.warn("episode", d.name, f"{problem}: the row has the id only")
            eh = {}
        if eh and eh.get("id") != d.name:
            rep.warn("episode", d.name, f'the episode.md header says id {json.dumps(eh.get("id"))}')
        if eh and eh.get("status") not in STATUSES:
            rep.warn("episode", d.name, f'status {json.dumps(eh.get("status"))} is not one of {", ".join(STATUSES)}')
        order = list(eh.get("formats") or {}) if isinstance(eh.get("formats"), dict) else []
        rank = {f: i for i, f in enumerate(order)}
        approved = []
        for f, k, p in P.storyboards_in(d):
            r = P.review_of(p)
            if r and r.get("storyboard") not in (None, p.name[:-3]):
                rep.warn("episode", d.name, f'{P.review_path(p).name} says storyboard {json.dumps(r.get("storyboard"))}')
            if r and r.get("verdict") == "approved":
                approved.append((rank.get(f, len(rank) + P.FORMATS.index(f)), k, p))
        approved.sort(key=lambda x: (x[0], x[1]))
        tags = ""
        if approved:
            sh, problem = P.read_header(approved[0][2])
            if problem:
                rep.warn("episode", d.name, problem)
            tags = tags_cell((sh or {}).get("tags"))
        pieces = []
        for f, k, pd in P.pieces_in(d):
            ph, problem = P.read_header(pd / "piece.md")
            if problem:
                rep.warn("piece", pd.name, problem)
            pieces.append(f"{pd.name} ({'sent back' if OUT.taken_back(pd, ph or {}) else (ph or {}).get('status') or '?'})")
        row = [d.name, eh.get("status"), eh.get("title"), eh.get("logline"), eh.get("punchline"), eh.get("seed"),
               tags, "+".join(p.name[:-3] for _, _, p in approved), "+".join(pieces)]
        rows.append([cell(v, rep, d.name) for v in row])
    return rows


def table_lines(rows):
    out = ["| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return out


def rebuild(text, rows, series_id):
    """The file text with the table under '## Episodes' replaced (or a new file if text is None)."""
    if text is None:
        return "\n".join([
            f"# Episode index: `{series_id}`", "",
            "```json", json.dumps({"type": "episode_index", "series": series_id}), "```", "",
            "> Rebuilt by `python3 src/prod/index.py " + series_id + "` from the files. The files win if the two differ.",
            "", f"## {HEADING}", *table_lines(rows), ""])
    lines = text.split("\n")
    fence, at = None, None
    for i, l in enumerate(lines):
        s = l.strip()
        if fence:
            fence = None if s.startswith(fence) else fence
            continue
        if s.startswith("```") or s.startswith("~~~"):
            fence = s[:3]
            continue
        m = P.HEADING_RE.match(l)
        if m and re.sub(r"^[0-9.]+\s+", "", m.group(2)).strip().lower() == HEADING.lower():
            at = i
            break
    if at is None:
        return None
    j = at + 1
    while j < len(lines) and not lines[j].startswith("|") and not P.HEADING_RE.match(lines[j]):
        j += 1
    k = j
    while k < len(lines) and lines[k].startswith("|"):
        k += 1
    new = table_lines(rows)
    if j == k:                                   # no table yet: put it under the heading
        new = new + ([""] if j < len(lines) and lines[j].strip() else [])
    return "\n".join(lines[:j] + new + lines[k:])


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="index.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Rebuild components/series/<series_id>/episodes.md (the table under '## Episodes') from the\n"
                    "episode, storyboard, review and piece files. Who runs it: the producer.\n"
                    "--check prints the differences without writing.",
        epilog="examples:\n  python3 src/prod/index.py ab-s01 --check\n  python3 src/prod/index.py ab-s01")
    ap.add_argument("series", help="the series id, e.g. ab-s01")
    ap.add_argument("--check", action="store_true", help="print the differences from the current file; write nothing "
                                                          "(exit 1 if they differ)")
    args = ap.parse_args(argv)
    rep = P.Report()
    try:
        _, spath = P.load_component("series", args.series)
    except P.ComponentError as e:
        P.die(rep, "series", args.series, str(e))
    path = spath.parent / "episodes.md"
    old = path.read_text(encoding="utf-8") if path.is_file() else None
    rows = build_rows(args.series, rep)
    new = rebuild(old, rows, args.series)
    if new is None:
        P.die(rep, "file", "-", f'{P.rel(path)} has no "## {HEADING}" heading: add it, or delete the file to make a new one')
    if new == old:
        print(f"{P.rel(path)} is up to date ({P.plural(len(rows), 'episode')})")
        return 0
    if args.check:
        diff = difflib.unified_diff((old or "").splitlines(), new.splitlines(), f"{P.rel(path)} (now)",
                                    f"{P.rel(path)} (from the files)", lineterm="")
        print("\n".join(diff))
        print(f"{P.rel(path)} differs from the files: run python3 src/prod/index.py {args.series} to rebuild it")
        return 1
    path.write_text(new, encoding="utf-8", newline="\n")
    print(f"wrote {P.rel(path)} ({P.plural(len(rows), 'episode')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
