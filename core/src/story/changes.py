#!/usr/bin/env python3
"""changes.py: what a rewrite changed in the words of a page of the Story writer (rule 6b of plan/story/story-writer.md).

usage: python3 src/story/changes.py <story_id | season_id> [--script | --outline] [--since <commit>]

Without --since: against the page as it was committed last (the producer commits a page before each rewrite); a page that is
committed as it stands: against the one before.

Why: one new beat at the start of an episode moves the number and the seconds of every beat after it, so git's own comparison of
a long script is nearly all numbers, and the few lines that say something new are lost in it. Here a beat is known by its words, its link
and its kind. The producer looks at this after every rewrite, and names to the reader what "## Changes" does not name.

Output, section by section:
    NEW | GONE <section>          a whole section (its own lines are not repeated)
    - / +                         a line, or a beat with its number and its seconds, as it was and as it is
    ~                             a line of which a part changed: [-what went-] {+what came+}; long stretches that stayed are cut to …;
                                  a beat has its new number and its new seconds
    seconds                       the beats that have the same words and another length
Then JSON: {"errors": 0, "since": "<commit>", "changed": n, "seconds": n, "sections": [...]}. It judges nothing.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import difflib                           # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
import prodlib as P                      # noqa: E402
import projectlib as PL                  # noqa: E402
import storycheck as SC                  # noqa: E402

ALIKE = .5                               # so much of two lines is the same: one line that was changed, not one that went and one that came
AROUND = 6                               # so many words of what stayed are shown beside a change


def sections(text):
    """{section: [(what is shown, what it is compared by, its seconds or None, a beat's number and times)]} of a page, in its order."""
    out, here, head = {}, "the top of the page", None
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            here, head, ep = line[3:].strip(), None, SC.EPISODE_HEAD_RE.match(line)
            if ep:                                           # an episode is known by its number: another title is a change in it, not another episode
                here = f"Episode {int(ep.group(1))}"
                out.setdefault(here, []).append((f"title: {ep.group(2)}", ("title", ep.group(2)), None, ""))
        rows = out.setdefault(here, [])
        if not line.startswith("|"):
            head = None
            if line.strip() and not line.startswith("## "):
                rows.append((line.strip(), line.strip(), None, ""))
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not "".join(cells).strip("-: "):
            continue
        if head is None:
            head = cells
        beat = len(cells) == len(head) and "Start" in head and "End" in head and cells is not head
        if not beat:
            rows.append((" | ".join(cells), tuple(cells), None, ""))
            continue
        row = dict(zip(head, cells))
        rest = tuple(v for k, v in row.items() if k not in ("#", "Start", "End"))
        try:
            long = round(float(row["End"]) - float(row["Start"]), 2)
        except ValueError:
            long = None
        rows.append((" | ".join(rest), rest, long, f"{row.get('#', '')} ({row['Start']} to {row['End']} s) "))
    return out


def within(old, new):
    """One line that was changed in a part of it, in the way of git's word comparison; long stretches that stayed are cut."""
    a, b, out = old.split(), new.split(), []
    steps = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    for k, (tag, i, j, m, n) in enumerate(steps):
        if tag == "equal":
            part = a[i:j]
            first, last = part[:AROUND] if k else [], part[-AROUND:] if k < len(steps) - 1 else []
            out += part if len(part) <= len(first) + len(last) + 2 else [*first, "…", *last]
        else:
            out += ([f"[-{' '.join(a[i:j])}-]"] if j > i else []) + ([f"{{+{' '.join(b[m:n])}+}}"] if n > m else [])
    return " ".join(out)


def compare(old, new):
    """[(section, "new" | "gone" | None, [lines to show], [beats with another length], how many changed)] of two texts of a page."""
    a, b, out = sections(old), sections(new), []
    for name in [*b, *(n for n in a if n not in b)]:
        if name not in a or name not in b:
            out.append((name, "gone" if name in a else "new", [], [], 1))
            continue
        lines, longer, changed = [], [], 0
        for tag, i, j, m, n in difflib.SequenceMatcher(None, [r[1] for r in a[name]], [r[1] for r in b[name]], autojunk=False).get_opcodes():
            was, now = a[name][i:j], b[name][m:n]
            if tag == "equal":
                longer += [y[3].split(" ")[0] for x, y in zip(was, now) if x[2] is not None and y[2] is not None and abs(x[2] - y[2]) > .001]
                continue
            changed += max(len(was), len(now))
            pairs = len(was) == len(now) and all(difflib.SequenceMatcher(None, x[0].split(), y[0].split(), autojunk=False).ratio() >= ALIKE for x, y in zip(was, now))
            lines += [f"~ {y[3]}{within(x[0], y[0])}" for x, y in zip(was, now)] if pairs else [f"- {x[3]}{x[0]}" for x in was] + [f"+ {y[3]}{y[0]}" for y in now]
        if lines or longer:
            out.append((name, None, lines, longer, changed))
    was, now = [n for n in a if n in b], [n for n in b if n in a]
    if was != now:
        out.append(("the order of the sections", None, ["- " + " | ".join(was), "+ " + " | ".join(now)], [], 1))
    return out


def before(path, root, since=None):
    """(the commit, the page as it stood there): the one that is named, or the last one in which the page was not what it is now."""
    page = P.rel(path, root)
    commits = [since] if since else (PL.git(root, "log", "--format=%h", "--", page) or "").split()
    for c in commits:
        r = subprocess.run(["git", "-C", str(root), "show", f"{c}:./{page}"], capture_output=True)
        if r.returncode == 0 and (since or r.stdout.decode("utf-8") != path.read_text(encoding="utf-8")):
            return c, r.stdout.decode("utf-8")
    return None, None


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("id", help="a story or a season")
    ap.add_argument("--script", action="store_true", help="the script draft of a season")
    ap.add_argument("--outline", action="store_true", help="the outline of a season")
    ap.add_argument("--since", metavar="COMMIT", help="against the page as it stood in this commit")
    a = ap.parse_args(argv)
    path = SC.resolve(a.id, root, "script" if a.script else "outline" if a.outline else None)
    commit, old = before(path, Path(root), a.since) if path and path.is_file() else (None, None)
    if old is None:
        print(f"ERROR page {a.id} " + ("there is no such page" if not (path and path.is_file()) else f"no commit {a.since!r} holds {P.rel(path, root)}" if a.since
                                       else f"no older state of {P.rel(path, root)} is in git: commit the page before it is rewritten"))
        print(json.dumps({"errors": 1}))
        return 1
    found = compare(old, path.read_text(encoding="utf-8"))
    for name, whole, lines, longer, _ in found:
        print(f"{whole.upper()} {name}" if whole else f"== {name}")
        for line in lines:
            print("  " + line)
        if longer:
            print(f"  seconds: beat{'' if len(longer) == 1 else 's'} {', '.join(longer)}: the same words, another length")
    print(json.dumps({"errors": 0, "since": commit, "changed": sum(f[4] for f in found), "seconds": sum(len(f[3]) for f in found), "sections": [f[0] for f in found]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
