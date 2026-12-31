#!/usr/bin/env python3
"""waive.py: sign off a check that a tool limit makes fail (function VP31 waive_check;
plan/production/video-production.md, rule 7).

The programs serve the work. When a check cannot measure something that is right on the real frames or in the real
sound, the work is not bent to please the check: the limit is logged (src/prod/toollimit.py, VP30), someone looks at
the real thing, and this program records the sign-off. The approval that reads the check (src/prod/accept.py) then
takes the waived errors as settled, and says so in its own record.

usage:
    python3 src/prod/waive.py <content_id> claims|cues|video|legs --limit TL-n --by producer --why "<what was looked at>"
    python3 src/prod/waive.py <storyboard_id> storyboard --codes B3,C2:R4 --limit TL-n --by producer --why "<…>"
    --dry-run with any of them: every check below, and what would be recorded; nothing is recorded

- claims:      <piece>/checks/probe.json     (the claims on the finished scene; VP15)
- cues:        <piece>/checks/cuecheck.json  (the sound rows and their cues; VP19)
- video:       <piece>/checks/vcheck.json    (the final file's check; VP22). Never while it has a `loudness` error
               (the level and the true peak are the platforms' rule). An `order` error (the storyboard's loudest
               moment is not the loudest) is first answered with a trim (the palette's s.trim); it is signed off only
               when the measure itself is wrong (two sounds in one window).
- legs:        <piece>/checks/events.json    (the pictures of his strides; VP17). A shot where he flickers: right only when
               nobody sees his feet there (tall grass, a wall before them).
- storyboard:  the storyboard's own check (sbcheck.py; VP11). --codes names each finding to waive: its check code,
               or code:row for one row (as sbcheck.py prints them: 'ERROR <code> <row> …').
What it checks first: the limit is a row of the register and is not `fixed` (a fixed tool is run again); the report
has errors to waive; the storyboard's named findings are there; --why says what was looked at: a sentence, and, for a
piece, it names a file of the piece that is there (checks/final.jpg, or the bare name of a file in its folders), a
second of the video (at 48.30) or a beat's frame. So a call made to try the program leaves no sign-off. The
record is tied to the report's content (or the storyboard's): a new run with another result needs a new sign-off.
Never waived: what holds a storyboard to the script and its components (H1, H2, S4), the family and no-advert rules
(L1, L2), a report of another file, a missing report, the licences, the loudness, the owner's word.
The claims at blocking are the director's own call: `accept.py blocking --accept-failed "<why>"`.

Output: 'PASS waive …', 'DRY waive …' (--dry-run) or 'ERROR waive …'; the last line is JSON.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import datetime                          # noqa: E402
import json                              # noqa: E402
import os                                # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import toollimit as TL                   # noqa: E402

FUNCTION = "VP31 waive_check"
REPORTS = {"claims": "probe.json", "cues": "cuecheck.json", "video": "vcheck.json", "legs": "events.json"}
NEVER = ("H1", "H2", "S4", "S8", "L1", "L2")   # a storyboard is held to the script, its components and the fixed rules;
                                               # and to its segment lines: each is a file one maker is given (newpiece.py)
NEVER_VIDEO = ("loudness",)              # the finished file's level and true peak: a fixed rule (video-production.md, rule 7)
BY = "producer"                          # the one whose approval reads the check (VP12, VP24)
WORDS = 6                                # a reason is a sentence: at least so many different words beside the names and numbers in it
TIME_RE = re.compile(r"(?:\b(?:at|around|about|near|seconds?)\s+|@\s*)(\d+(?:\.\d+)?)(?![\d.]*\s*(?:px|db|lu|%))"
                     r"|\b(\d+(?:\.\d+)?)\s*(?:s|secs?|seconds?)\b", re.I)          # "at 48.30", "@48.30", "6.2 s"; not "at 0 px"
LENGTH_RE = re.compile(r"(?:\b(?:within|by|under|over|below|above|than|for|every|last|lasts|takes)\s+|[±+<>-]\s*)$", re.I)      # "within 0.25 s": no moment


# ---------- what a reason says ----------
def words(why):
    """The different words of a reason. A name, a file, a number, a letter and one letter typed over and over are none."""
    said = set()
    for word in why.split():
        word = P.strip_ends(word).lower()
        if not re.search(r"[\d/.]", word) and len({c for c in word if c.isalpha()}) > 1:
            said.add(word)
    return said


def sentence(why):
    """True when a reason says something: at least WORDS different words."""
    return len(words(why)) >= WORDS


def looked_at(why, pdir):
    """What a reason names of a piece that someone can look at or listen to, as it is written there: a file of the piece
    that is there (a path, or the bare name of a file in its folders; not a check's own report: that is what failed), a
    second of the video, a beat (every sheet names its frames by the beats). [] when it names nothing of the piece."""
    pdir = Path(pdir).resolve()
    piece, _ = P.read_header(pdir / "piece.md")
    files = {f.relative_to(pdir).as_posix() for f in pdir.rglob("*") if f.is_file() and f.name not in REPORTS.values()}
    names, out = {f.rsplit("/", 1)[-1] for f in files}, []
    for word in re.split(r"[\s,;()\[\]\"'`]+", why):
        word = word.strip(".:!?")
        if word in names or word in files or ("/" in word and os.path.isfile(P.ROOT / word) and P.rel(P.ROOT / word, pdir) in files):
            out.append(word)
    length = ((piece or {}).get("render") or {}).get("duration_s")
    times = [m.group(1) or m.group(2) for m in TIME_RE.finditer(why) if m.group(1) or not LENGTH_RE.search(why[:m.start(2)])]
    out += [t for t in times if not P.is_number(length) or float(t) <= length]
    sb = P.id_path(str((piece or {}).get("storyboard") or "-"))
    try:
        beats = {r["id"] for r in H.table(sb, "Timing sheet", strict=True) if r["track"] == "read"} if sb else set()
    except (OSError, ValueError, KeyError):
        beats = set()
    return out + [w for w in re.findall(r"\bR\d+\b", why) if w in beats]


def reason_problem(why, pdir=None):
    """None, or what a reason lacks: words, or (for a piece) the name of what was looked at."""
    if not sentence(why):
        return "says what was looked at, what is seen or measured there, and why the work is right (a full sentence)"
    if pdir is not None and not looked_at(why, pdir):
        return (f"names nothing of {Path(pdir).name} that was looked at: name a file of the piece that is there (checks/final.jpg), a "
                f"second of the video (at 12.40) or a beat's frame (R4), and what is seen or measured there")
    return None


def waiver(path, root=P.ROOT):
    """The sign-off on a check report (or a storyboard) as it is now: the last VP31 record when it is a pass on the
    file's current content, and its tool limit is still in the register and not fixed. Else None."""
    path = Path(path)
    if not path.is_file() or R.state(path, FUNCTION, root) != "pass":
        return None
    rec = R.latest(path, FUNCTION, root)
    row = TL.find(str(rec.get("limit")), root)
    return rec if row is not None and row["State"] != "fixed" else None


def sb_findings(sb):
    """The ERROR lines of sbcheck.py on a storyboard: [(code, row, message)]."""
    r = subprocess.run([sys.executable, P.program("sbcheck.py"), str(sb)], capture_output=True, text=True)
    out = []
    for line in r.stdout.splitlines():
        parts = line.split(" ", 3)
        if len(parts) >= 3 and parts[0] == "ERROR":
            out.append((parts[1], parts[2], parts[3] if len(parts) > 3 else ""))
    return out


def covers(codes, finding):
    """True when a waiver's codes cover one finding: its code, or code:row."""
    code, row = finding[0], finding[1]
    return code in codes or f"{code}:{row}" in codes


def left_over(sb, root=P.ROOT):
    """(errors that stand, errors that are waived, the waiver record or None) for a storyboard as it is now."""
    found = sb_findings(sb)
    rec = waiver(sb, root)
    codes = set((rec or {}).get("codes") or [])
    stand = [f for f in found if f[0] in NEVER or not covers(codes, f)]
    return stand, [f for f in found if f not in stand], rec


def main(argv=None):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("target")
    ap.add_argument("check", choices=sorted(REPORTS) + ["storyboard"])
    ap.add_argument("--limit", required=True)
    ap.add_argument("--by", required=True)
    ap.add_argument("--why", required=True)
    ap.add_argument("--codes")
    ap.add_argument("--dry-run", dest="dry_run", action="store_true", help="check everything, and record nothing")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    a = ap.parse_args(argv)

    def refuse(msg):
        print(f"ERROR waive {a.target} {msg}")
        print(json.dumps({"errors": 1, "waived": False}))
        return 1

    if a.by.split("/")[0] != BY:
        return refuse(f"{FUNCTION} is the {BY}'s: --by {BY} (the one whose approval reads this check)")
    if reason_problem(a.why):
        return refuse(f"--why {reason_problem(a.why)}; nothing is recorded")
    row = TL.find(a.limit)
    if row is None:
        return refuse(f"{a.limit} is not in {TL.REGISTER}: log the limit first (python3 src/prod/toollimit.py from-report … | add …)")
    if row["State"] == "fixed":
        return refuse(f"{a.limit} is fixed ({row['Note']}): run the check again, it should pass now")
    path = P.id_path(a.target)
    extra = {}
    if a.check == "storyboard":
        if path is None or not Path(path).is_file() or not str(path).endswith(".md"):
            return refuse("no such storyboard")
        codes = [c.strip() for c in (a.codes or "").split(",") if c.strip()]
        if not codes:
            return refuse("--codes names the findings to waive: B3,C2:R4 (as sbcheck.py prints them)")
        never = [c for c in codes if c.split(":")[0] in NEVER]
        if never:
            return refuse(f"{', '.join(never)} cannot be waived: it holds the storyboard to the script, its components or the fixed rules")
        found = sb_findings(path)
        unused = [c for c in codes if not any(covers({c}, f) for f in found)]
        if unused:
            return refuse(f"sbcheck.py prints no ERROR for {', '.join(unused)}: nothing to waive there")
        n = sum(1 for f in found if covers(set(codes), f))
        target, extra = Path(path), {"codes": codes}
    else:
        if path is None or not (Path(path) / "piece.md").is_file():
            return refuse("no such piece")
        target = Path(path) / "checks" / REPORTS[a.check]
        if not target.is_file():
            return refuse(f"no {P.rel(target)}: a missing report cannot be waived (run the check)")
        got = json.loads(target.read_text(encoding="utf-8"))
        n = got.get("errors")
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            return refuse(f"{P.rel(target)} has no errors to waive")
        fixed_rules = sorted({f[1] for f in got.get("findings") or [] if f[0] == "ERROR" and f[1] in NEVER_VIDEO})
        if a.check == "video" and fixed_rules:
            return refuse(f"the video check has an error of {', '.join(fixed_rules)}: the loudness is never signed off "
                          f"(mend the sound, then finish.py and vcheck.py again)")
        if reason_problem(a.why, path):
            return refuse(f"--why {reason_problem(a.why, path)}; nothing is recorded")
    if a.dry_run:
        print(f"DRY waive {P.rel(target)} {a.check}: {n} errors would be signed off under {a.limit}; nothing is recorded")
        print(json.dumps({"errors": 0, "waived": False, "dry_run": True, "check": a.check, "limit": a.limit, "count": n, "output": P.rel(target)}))
        return 0
    rec = R.add(target, FUNCTION, a.by, "pass", a.why, date=a.date, limit=a.limit, check=a.check, errors=n, **extra)
    print(f"PASS waive {rec['output']} {a.check}: {n} errors signed off under {a.limit}")
    print(json.dumps({"errors": 0, "waived": True, "check": a.check, "limit": a.limit, "count": n, "output": rec["output"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
