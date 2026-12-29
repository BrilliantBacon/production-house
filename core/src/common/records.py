#!/usr/bin/env python3
"""records.py: the records of a function's output: who checked, reviewed or approved it, and on which content.

usage:
    python3 src/common/records.py list <folder | file>
    python3 src/common/records.py passed <file> "<function>"        # exit 0 when the file, as it is now, has that pass
    python3 src/common/records.py hash <file>                       # the file's content hash (a reviewer's file names it)

A record is one JSON line in `records.jsonl`, in the folder of the output it is about:
    {"date", "function", "output", "hash", "draft", "by", "verdict", "note"}
- "function": the function that wrote the record, by number and name ("SW10 approve", "VP12 approve_storyboard").
- "output": the file the record is about (repo-relative). "hash": that file's content when the record was written.
- "verdict": "pass", "revise" or "fail". "by": "producer", "program", or the agent's role ("reader", "director").

Why: a page's status is never typed by hand. A page is approved when its
last approval record is a pass AND carries the hash of the page as it is now: change one word after the approval and
the approval no longer counts. Records are only added, never edited. Tools write them (src/story/approve.py,
src/prod/accept.py, …); this file is their shared library.
"""
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prodlib as P                      # noqa: E402

NAME = "records.jsonl"
VERDICTS = ("pass", "revise", "fail")


def text_hash(text):
    """A short hash of a page's text (line ends and trailing spaces don't count)."""
    text = text.replace("\r\n", "\n")
    text = "\n".join(l.rstrip() for l in text.split("\n")).strip() + "\n"
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def file_hash(path):
    """A short hash of a file's content (line ends and trailing spaces don't count)."""
    return text_hash(Path(path).read_text(encoding="utf-8"))


def order_hash(path):
    """A short hash of what a build order asks for. Its line "episodes" is left out: it says which storyboards wait for the lot, and
    nothing the lot draws hangs on it. A report and a pass keep this one."""
    return text_hash(re.sub(r'"episodes"\s*:\s*\[[^\]]*\]\s*,?\s*', "", Path(path).read_text(encoding="utf-8"), count=1))


def same_order(said, path):
    """True when a report or a pass (its "order_hash") is of the order as it is now. One of before counted the whole page."""
    return said in (order_hash(path), file_hash(path))


def records_file(output_path):
    return Path(output_path).parent / NAME


READ = {}                                 # a records file: (when it was written and how long it is, its records)


def read(folder_or_file):
    """The records of a folder (or of the folder of a file), oldest first, as they stand now: never to be changed by who asks (load gives
    copies). One question about a season asks the same file some thousand times: it is read again only when somebody has written in it."""
    p = Path(folder_or_file)
    f = p / NAME if p.is_dir() else (p if p.name == NAME else records_file(p))
    try:
        s = f.stat()
    except OSError:
        return []
    mark, key = (s.st_mtime_ns, s.st_size, s.st_ino), str(f)
    if READ.get(key, (None,))[0] != mark:
        out = []
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        READ[key] = (mark, out)
    return READ[key][1]


def load(folder_or_file):
    """Every record of a folder (or of the folder of a file), oldest first. A line that doesn't parse is skipped."""
    return [dict(r) if isinstance(r, dict) else r for r in read(folder_or_file)]


def add(output_path, function, by, verdict, note=None, root=P.ROOT, date=None, **extra):
    """Append one record about an output file; returns the record."""
    if verdict not in VERDICTS:
        raise ValueError(f"verdict {verdict!r} is not one of: {', '.join(VERDICTS)}")
    output_path = Path(output_path)
    h, _ = P.read_header(output_path)
    rec = {"date": date or datetime.date.today().isoformat(), "function": function,
           "output": P.rel(output_path, root), "hash": file_hash(output_path),
           "draft": (h or {}).get("draft", (h or {}).get("version")), "by": by, "verdict": verdict, "note": note}
    rec.update({k: v for k, v in extra.items() if v is not None})
    with open(records_file(output_path), "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def carry(rec, output_path, root=P.ROOT):
    """A record of an approved film's page goes along with the version that begins as that film: the same words, by the same eyes, of the
    same day, about the new version's page, which says the same. "of" names the page it was given to. Returns the new record."""
    output_path = Path(output_path)
    new = {**rec, "output": P.rel(output_path, root), "hash": file_hash(output_path), "of": rec.get("of") or rec.get("output"),
           "carried": datetime.date.today().isoformat()}
    with open(records_file(output_path), "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(new, ensure_ascii=False) + "\n")
    return new


def latest(output_path, function, root=P.ROOT):
    """The last record a function wrote about an output file (None if there is none)."""
    rel = P.rel(Path(output_path), root)
    hit = next((r for r in reversed(read(output_path)) if r.get("output") == rel and r.get("function") == function), None)
    return dict(hit) if hit else None


def holds(rec, output_path):
    """Whether a record is about the file as it is now. A storyboard has one section that asks for no new approval, the rulings a
    director writes after a look (prodlib.staging_sha1): its record names the hash of all the rest too, and that one is enough."""
    return rec.get("hash") == file_hash(output_path) or bool(rec.get("staging_sha1")) and rec["staging_sha1"] == P.staging_sha1(output_path)


def passed(output_path, function, root=P.ROOT):
    """True when the function's last record about the file is a pass on the file as it is now."""
    r = latest(output_path, function, root)
    return bool(r) and r.get("verdict") == "pass" and holds(r, output_path)


def state(output_path, function, root=P.ROOT):
    """'none' (no record), 'pass', 'revise' / 'fail', or 'stale' (a pass on an older content of the file)."""
    r = latest(output_path, function, root)
    if not r:
        return "none"
    if r.get("verdict") == "pass" and not holds(r, output_path):
        return "stale"
    return r.get("verdict")


# ---------- what a page said before ----------
def git(root, *args):
    """What a git command prints in a project's folder; "" when it fails, or when the folder has no git."""
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""
    return r.stdout if r.returncode == 0 else ""


def versions(path, root=P.ROOT):
    """(the hash, the text) of each version of a page in the project's git, the newest first. A page is written over; what is left
    of an older one is the hash in its records, and git."""
    rel = P.rel(Path(path), root)
    for commit in git(root, "log", "--format=%H", "--", rel).split():
        text = git(root, "show", f"{commit}:./{rel}")
        if text:
            yield text_hash(text), text


def as_it_was(path, page_hash, root=P.ROOT):
    """The text of a page as it stood when a record gave it this hash, or None when it cannot be read any more."""
    return next((text for h, text in versions(path, root) if h == page_hash), None) if page_hash else None


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) == 2 and args[0] == "list":
        for r in load(args[1]):
            print(json.dumps(r, ensure_ascii=False))
        return 0
    if len(args) == 2 and args[0] == "hash":
        if not Path(args[1]).is_file():
            print(f"records.py: no file {args[1]}")
            return 1
        print(file_hash(args[1]))
        return 0
    if len(args) == 3 and args[0] == "passed":
        s = state(args[1], args[2])
        print(f"{args[2]} on {args[1]}: {s}")
        return 0 if s == "pass" else 1
    print(__doc__)
    return 0 if {"-h", "--help"} & set(args) else 2


if __name__ == "__main__":
    sys.exit(main())
