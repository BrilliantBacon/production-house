#!/usr/bin/env python3
"""shotcalls.py: the calls of the scene kit come into the storyboard's shot lines (function VP10, when a lot is in).

usage: python3 src/prod/shotcalls.py <storyboard_id> <lot> [--show]

Why: a storyboard is filled before the scene kit is built from it, so its cameras and ways are guesses: on the day the kit
comes in, most shot lines hold a call that stops the picture, lacks a word or was "asked for". The builder knows the calls; the
words of the line are the director's.

Input: the table of the lot's report (content/<season>/build/report-<lot>.md) under "## Shots that should follow":
    | Episode | Shot | The call | Instead of |
    |---|---|---|---|
    | 1 | B | `aCam('near', { of: 'door', k: aRamp(sec, 4.0, 7.5) })` | |
    | 1 | U | `aTrumpet(sec)` | `aSkate` |
A row for each call; a cell may hold several, each in its own backticks. "Instead of" (it may be left out): the function, or the
whole call, whose place it takes when that is another one. "Episode": 2, or 2, 3. Every episode has a shot B of its own, so when more
than one of them has a storyboard, a table (or a row) that names no episode is refused; only a report from the time when one episode
alone was open is that one's (prodlib.whose). Words without a table are told: no program enters them.
What it does, for each call:
- it is run first, without a picture (drycall.py): one that would stop the picture, or names a camera the kit does not have, is
  not entered, and the line stays as it is;
- it takes the place of the shot's call of the same function, inside the same backticks. No other word of the line is touched;
  only a bracket right behind it that says it was "asked for" goes out. A call the line does not have is added at its end
  (" Also: `…`.");
- what changed is printed, line by line, and the words of a cell that are no call, because the program does not follow them.
--show: prints it and changes nothing. After it: sbcheck.py, and the producer's approval (VP12; an approved page is approved again).

Output: 'CHANGED|ADDED|SAME|TOOK OUT|WARN|ERROR shot message' lines, then JSON: {"errors", "changed", "added", "same", "not_read"}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import drycall as DC                     # noqa: E402
import header as H                       # noqa: E402
import kitlib as K                       # noqa: E402
import lots as LO                        # noqa: E402
import prodlib as P                      # noqa: E402

TITLE = "Shots that should follow"       # the section of a build report
FORM = "| Episode | Shot | The call | Instead of |"
SPAN_RE = re.compile(r"`([^`\n]+)`")
ASKED_RE = re.compile(r"\s*\((?:asked for|not in the kit yet)[^()\n]*\)")       # behind a call: it was not there when the line was written


def function_of(code):
    """The function a piece of code calls (its first), or None: a word in backticks that calls nothing."""
    from sbcheck import calls
    got = calls(f"`{code}`")
    return got[0][0] if got else None


def only_words(report):
    """The first words under "Shots that should follow" when they are no table and do not say "None", or ""."""
    body = (P.section(Path(report).read_text(encoding="utf-8"), TITLE) or "").strip()
    return "" if re.search(r"^\|", body, re.M) or not re.search(r"\w", body) or re.match(r"\W*(?:none|nothing)\b", body, re.I) else " ".join(body.split())


def episodes_said(cell):
    """The numbers of a cell "Episode": 2; e002; episode 2; <code>-s04e002; 2, 3 -> [2, 3]. [] when it says something else."""
    one = r"(?:(?:[a-z][a-z0-9]*-s\d+)?e|episodes?\s+)?(\d{1,3})"
    return [int(n) for n in re.findall(one, cell, re.I)] if re.fullmatch(rf"{one}(?:\s*(?:,|and|&)\s*{one})*", cell.strip("` *"), re.I) else []


def rows_of(report, episode=None):
    """What a build report says the shots should call: ([(shot, [its calls], instead of | None, words that are no call)],
    [what is wrong]). ([], []) when it has no such section, or says "None." there. episode: only the rows of this one."""
    text = Path(report).read_text(encoding="utf-8")
    body = P.section(text, TITLE)
    looks = P.look_alike(text, TITLE, ("Shot", "The call"), word="follow") or P.look_alike(text, TITLE, ("Episode", "Shot"), word="follow")
    if looks:
        return [], [looks]
    if body is None or not re.search(r"^\|", body, re.M):
        return [], []
    try:
        rows = H.table(report, TITLE, strict=True)
    except ValueError as e:
        return [], [f'the table under "{TITLE}" does not read ({e}): {FORM}']
    keys = list(rows[0]) if rows else []
    said = next((k for k in keys if k not in ("Shot", "Episode", "Instead of")), None)
    if rows and ("Shot" not in keys or said is None):
        return [], [f'the table under "{TITLE}" has the columns {", ".join(keys)}: {FORM}']
    out, bad, season, alone = [], [], Path(report).resolve().parents[1], None
    many = sum(bool(P.storyboards_in(d)) for _, d in P.episode_dirs(season.name, season.parents[1]))
    if rows and many > 1 and "Episode" not in keys:
        alone = P.whose(season.name, (P.read_header(report)[0] or {}).get("made_at"), season.parents[1])
        if alone is None:
            return [], [f'the table under "{TITLE}" names no episode, and {many} episodes of this season have a storyboard, each with its own shots: {FORM}']
    for r in rows:
        shot, ep = r["Shot"].strip("` *"), (r.get("Episode") or "").strip()
        if not re.fullmatch(r"[A-Z]{1,2}", shot):
            bad.append(f'"{r["Shot"]}" is no shot: one letter or two (B, AK), one shot a row')
            continue
        of = [alone] if alone else episodes_said(ep)
        if not of and (ep or many > 1):
            bad.append(f'the row of shot {shot} says "{ep}" under "Episode": the number of its episode (2), or several (2, 3)')
            continue
        if of and episode is not None and episode not in of:
            continue
        codes = [c.strip() for c in SPAN_RE.findall(r[said]) if function_of(c)]
        rest = re.sub(r"\s{2,}|^[\s;:,.]+|[\s;,]+$", " ", SPAN_RE.sub(lambda m: "" if function_of(m.group(1)) else m.group(0), r[said])).strip()
        rest = rest if re.search(r"\w", rest) else ""
        out.append((shot, codes, (r.get("Instead of") or "").strip().strip("`").strip(" -–") or None, rest))
    return out, bad


def shot_lines(page):
    """{shot: (the number of its line, from, to)} of a storyboard's section "Shots"."""
    from redraft import SHOT_LINE_RE
    out, inside = {}, False
    for i, line in enumerate(page.split("\n")):
        m = re.match(r"^#{1,4}\s+(.*)$", line)
        if m:
            inside = H.heading_name(m.group(1)) == "shots"
        s = SHOT_LINE_RE.match(line) if inside else None
        if s:
            out[s.group(2)] = (i, float(s.group(4)), float(s.group(6)))
    return out


def enter(line, code, instead=None, entered=()):
    """(the shot's line with this call in it, what was there | None, the bracket that went out | ""). None when the line holds
    more than one call the new one could take the place of. entered: the calls that came into the line just now; they stay."""
    name = function_of(code)
    spots = [m for m in SPAN_RE.finditer(line) if function_of(m.group(1)) and m.group(1).strip() not in entered
             and (m.group(1).strip() == instead or function_of(m.group(1)) == (instead or name))]
    if any(m.group(1).strip() == code for m in SPAN_RE.finditer(line)) and not (instead and spots):
        return line, code, ""
    if len(spots) > 1:
        return None
    if not spots:
        end = line.rstrip()
        return (f"{end[:-1]}; `{code}`." if re.search(r" Also: `[^\n]*`\.$", end) else f"{end}{'' if end[-1:] in '.;:!?' else '.'} Also: `{code}`."), None, ""
    m = spots[0]
    after = ASKED_RE.match(line, m.end())
    return f"{line[:m.start()]}`{code}`{line[after.end() if after else m.end():]}", m.group(1), after.group(0).strip() if after else ""


def open_in(sb_path, sid, root=P.ROOT):
    """[(lot, how many calls)] of the build reports whose table has calls that this storyboard's shot lines do not hold; (lot, 0) when a
    report's rows cannot be read, or do not say of which episode they are (rows_of says what is wrong)."""
    page = Path(sb_path).read_text(encoding="utf-8")
    lines, shots, out = page.split("\n"), shot_lines(page), []
    m = re.match(r".*e([0-9]{3})-", Path(sb_path).name)
    for report in sorted((Path(root) / "content" / str(sid) / "build").glob("report-*.md")):
        if LO.replaced(report.parent, report.stem[len("report-"):]):               # its calls draw what a newer lot draws again
            continue
        rows, bad = rows_of(report, int(m.group(1)) if m else None)
        n = sum(1 for shot, codes, _, _ in rows if shot in shots for code in codes if f"`{code}`" not in lines[shots[shot][0]])
        if n or bad:
            out.append((report.stem[len("report-"):], n))
    return out


def tried(kit, todo, sb_path, head, root=P.ROOT):
    """{call: what running it showed} (drycall.py), or (None, why it could not be tried)."""
    from sbcheck import LABELLED, calls
    fmt, _ = P.load_component("format", head["format"], root)
    canvas = fmt.get("canvas") if isinstance(fmt.get("canvas"), list) else [1920, 1080]
    rows = [{"code": code, "names": sorted({n for n, _ in calls(code)} - set(LABELLED)), "at": [(a + b) / 2, a + .04, b - .04], "span": [a, b]} for code, a, b in todo]
    got, more = DC.run(kit, rows, canvas, fmt.get("fps") or 24, head.get("duration_s") or 10, P.moments_of(sb_path)[0], root=root)
    return (None, more) if got is None else (dict(zip([t[0] for t in todo], got)), "")


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("storyboard")
    ap.add_argument("lot")
    ap.add_argument("--show", action="store_true", help="print what would change, and change nothing")
    a = ap.parse_args(argv)
    sb, sid = P.id_path(a.storyboard, root), K.season_of(a.storyboard)
    report = Path(root) / "content" / str(sid) / "build" / f"report-{a.lot}.md"
    head = P.read_header(sb)[0] if sb and sb.is_file() else None
    if not head or not report.is_file():
        print(f"ERROR calls - no {'storyboard ' + a.storyboard if not head else 'report ' + P.rel(report, root)}")
        return 1
    m = re.match(r".*e([0-9]{3})$", str(head.get("episode")))
    rows, bad = rows_of(report, int(m.group(1)) if m else None)
    for msg in bad:
        print(f"ERROR calls - {P.rel(report, root)}: {msg}")
    words = only_words(report)
    if words:
        print(f'WARN calls - {P.rel(report, root)} has words under "{TITLE}" and no table: no program enters them, they are left to you '
              f'("{words[:90]}{" …" if len(words) > 90 else ""}"). What a program enters: {FORM}')
    if not rows:
        print(f"INFO calls - {P.rel(report, root)} has no call for this page under \"{TITLE}\"" if not bad else "INFO calls - nothing was entered")
        print(json.dumps({"errors": len(bad), "changed": 0, "added": 0, "same": 0, "not_read": 0}))
        return 1 if bad else 0
    page = sb.read_text(encoding="utf-8")
    lines, shots, n = page.split("\n"), shot_lines(page), {"errors": len(bad), "changed": 0, "added": 0, "same": 0, "not_read": 0}

    def say(level, shot, msg):
        print(f"{level} {shot} {msg}")
        n["errors"] += level == "ERROR"
    todo = [(code, *shots[shot][1:]) for shot, codes, _, _ in rows if shot in shots for code in codes]
    try:
        ran, why = tried(K.of_season(sid, root), todo, sb, head, root)
    except K.KitError as e:
        ran, why = None, str(e)
    if ran is None:
        print(f"WARN calls the calls were not run before they were entered: {why}")
    entered = {}
    for shot, codes, instead, rest in rows:
        if shot not in shots:
            say("ERROR", shot, "the storyboard has no such shot line")
            continue
        for k, code in enumerate(codes):
            got = (ran or {}).get(code) or {}
            camera = [w for w in got.get("idle") or [] if got.get("camera")]
            if got.get("state") in ("stops", "unread") or camera:
                what = f"no camera has the name {', '.join(DC.idle_words({'idle': camera}))}" if camera else \
                    f"{'it stops the picture' if got['state'] == 'stops' else 'it is no JavaScript'}: {DC.words(got['message'])}"
                say("ERROR", shot, f"`{code}` is not entered, {what}")
                continue
            i = shots[shot][0]
            new = enter(lines[i], code, instead if k == 0 else None, entered.setdefault(shot, set()))
            if new is None:
                say("ERROR", shot, f"`{code}` is not entered: the line calls {instead or function_of(code)} more than once. Say which one: the whole call under \"Instead of\"")
                continue
            lines[i], was, asked = new
            entered[shot].add(code)
            kind = "same" if was == code else "added" if was is None else "changed"
            n[kind] += 1
            say({"same": "SAME", "added": "ADDED", "changed": "CHANGED"}[kind], shot, f"`{code}`" if was in (code, None) else f"`{was}` -> `{code}`")
            if asked:
                say("TOOK OUT", shot, asked)
            if got.get("state") == "unsure":
                say("WARN", shot, f"`{code}` is entered and could not be tried: a word of it is known only to its writer (a place of the film's own page), and with "
                                  f"what was put there the kit says: {DC.words(got.get('message')) or 'nothing'}. The film itself will show it")
            elif got.get("idle"):
                say("WARN", shot, f"`{code}`: nothing in the kit looks at {', '.join(DC.idle_words(got))}")
        if rest:
            n["not_read"] += 1
            say("WARN", shot, f'the program enters calls and follows no words; these are left to you: "{rest}"')
    if "\n".join(lines) != page and not a.show:
        import records as R
        approved = R.state(sb, P.SB_APPROVE, root) == "pass"
        sb.write_text("\n".join(lines), encoding="utf-8")
        print(f"INFO calls - written: {P.rel(sb, root)}. Next: python3 src/prod/sbcheck.py {sb.stem}" + (
            "; it was approved, and is not any more: approve it again (accept.py storyboard)" if approved else ""))
    print(json.dumps(n))
    return 1 if n["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
