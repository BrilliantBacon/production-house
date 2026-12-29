#!/usr/bin/env python3
"""cuecheck.py: check a piece's sound cues against its storyboard's sound rows (the program half of function VP19
design_sound; plan/production/video-production.md).

usage: python3 src/prod/cuecheck.py <content_id | piece folder> [--tol 0.25]

Who runs it: the maker, after the sound script; the producer never needs to.
Inputs: the storyboard's `sfx` rows (its timing sheet) and <piece>/checks/cues.json, the list of cues the sound script
placed. The brand's sound palette writes that list: end the script with `s.save_cues(__file__)`.
It checks that every sound row has a cue of its own within --tol seconds of its second (default 0.25 s): one cue stands
for one row, so the bed's cue at 0.00 cannot stand for every sound that starts there. It counts the cues no row asks
for. A row's second is the moment the ear should hear it (the contact). It is the row's start; a row about a move that
starts before it touches is a span, and names the second in its words: `8.62 | 9.21 | sfx | A snowball bursts on the
barn, contact 8.87`. The cue is then held to the contact. A row of more hits names each of them, and each has its own cue:
`contact 42.18, 42.61 and 43.07`; a second behind the word contact that is not read is an error.
**A row may name an event of the picture instead of a second:** `The oar goes into the lake, event `oar.dip``. Its second is then
the one the picture gives (events.json, src/prod/events.py), wherever the storyboard planned it, up to a second away (an event
goes to the row it is nearest to): of that name the first one inside the row's span, or else the nearest; with "each event
`clap`" every one of them needs its cue. The picture is then the clock: when it moves, the cue has to follow. A sound that touches
later than it starts (a ski jump: the swish, then the landing) says so in the palette (palettelib.py CONTACT), and the cue
list carries it: such a cue is taken by the second it touches. In a
looping piece (cues.json "loop") the distance is taken round the loop: a sound that starts just before the end and runs
across the seam stands for a row at 0.00. It also tells (INFO lines, and in its report): the sound row the storyboard's
sound plan names as the loudest moment (vcheck.py holds the finished file to it), and every sound this piece turned down
(the palette's s.trim, saved in cues.json "trims"): the maker names each trim in the report's listening notes.
The soundtrack says what made it (checks/sound.json, written by the sound library: the script, the moments, the kit's
palette): when one of them changed since, the soundtrack is an older one, and that is an error (renderrec.py older_sound).
It cannot hear: whether a cue sounds right is the owner's to judge.
Output: <piece>/checks/cuecheck.json (with the hashes of the sound script and the storyboard it checked), and one line
per missing cue; then JSON: {"errors": n, "rows": n, "cues": n, "extra": n, …}. Exit 1 when a row has no cue.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import events as EV                      # noqa: E402
import header as H                       # noqa: E402
import prodlib as P                      # noqa: E402
import renderrec as RR                   # noqa: E402


def storyboard_of(pdir, root=P.ROOT):
    piece, problem = P.read_header(Path(pdir) / "piece.md")
    if problem:
        return None, problem
    sb = P.id_path(piece.get("storyboard") or "-", root)
    if not sb or not Path(sb).is_file():
        return None, f"no storyboard {piece.get('storyboard')}"
    return Path(sb), None


SECOND = r"(?:\d+\.\d+|\d+(?=\s*s\b))"
JOIN = r"(?:\s*[,/&]\s*(?:(?:and|then)\s+){0,2}|\s+(?:and|then)\s+(?:then\s+)?)"           # "a, b and c", "a, then b", "a / b"
CONTACT_RE = re.compile(rf"\bcontacts?(?:\s+at|:)?\s+({SECOND}(?:\s*s\b)?(?:{JOIN}{SECOND}(?:\s*s\b)?)*)", re.I)
CONTACT_FORM = '"contact 5.10", or a list to its end: "contact 5.10, 5.65 and 6.40"'


def contacts_of(row):
    """The seconds a sound row names as its contacts ("…, contact 8.87"; more hits: "contact 42.18, 42.61 and 43.07").
    [] when it names none: the row's second is then its start."""
    return [float(t) for m in CONTACT_RE.finditer(row.get("what") or "") for t in re.findall(SECOND, m.group(1))]


def unread_contacts(row):
    """What stands behind the word contact like a second and is not read as one ("contact 8.87 or 9.13": the 9.13), up to
    the end of its phrase: a contact dropped without a word is a sound nobody misses."""
    what, out = row.get("what") or "", []
    for word in re.finditer(r"\bcontacts?\b", what, re.I):
        m = CONTACT_RE.match(what, word.start())
        rest = re.split(r";|\.(?=\s|$)", what[m.end() if m else word.end():], maxsplit=1)[0]
        lost = re.findall(SECOND, rest)
        if not lost:                                 # "contact 29" (not a second), "contact 1.20 and 2"
            lost = re.findall(rf"^{JOIN if m else '[ :=]*(?:[a-z]+ +){0,3}'}(\d+)\s*(?:$|,|and\b)", rest)
        out += [t for t in lost if t not in out]
    return out


NAME = r"(?:`[a-z][A-Za-z0-9]*(?:\.[a-z][A-Za-z0-9]*)?`|[a-z][A-Za-z0-9]*\.[a-z][A-Za-z0-9]*)"          # `step`, `oar.dip`, oar.dip
EVENT_RE = re.compile(rf"\b((?:each|every)\s+)?events?\s+({NAME}(?:{JOIN}{NAME})*)", re.I)
EVENT_FORM = "event `oar.dip`, or a list: event `chair.hand` and `chair.sit`; each event `clap` when every one of them has its sound"
PLAIN_RE = re.compile(r"\s*(?:$|[^\s`'\"\w]|(?:of|in|on|at|by|to|for|from|with|and|or|that|which|when|where|is|are|was|were|before|after|the|an?|his|her|its|here|there)\b)", re.I)      # what follows "event" in plain words
REACH = 1.0                                  # an event this far outside a row's span is still the row's, when none lies inside it


def events_of(row):
    """[(name, every one of them?)]: the events of the picture a sound row names instead of a second."""
    return [(name.strip("`"), bool(m.group(1))) for m in EVENT_RE.finditer(row.get("what") or "") for name in re.findall(NAME, m.group(2))]


def unread_events(row):
    """The words behind an "event" that is not read as one, when they look like its name (event step: no backticks). The plain word
    ("the event of the night", "a big event;") is a word of the sound's description."""
    what = row.get("what") or ""
    read = {m.end(1) if m.group(1) else m.start() for m in EVENT_RE.finditer(what)}
    return [what[m.start():m.end() + 30].strip() for m in re.finditer(r"\bevents?\b", what, re.I) if m.start() not in read and not PLAIN_RE.match(what, m.end())]


def event_names(sb):
    """{name: [the rows that name it]} of a storyboard's sound rows."""
    out = {}
    for r in H.table(sb, "Timing sheet", strict=True):
        for name, _ in events_of(r) if r["track"] == "sfx" else []:
            out.setdefault(name, []).append(r["id"])
    return out


def rows_events(rows, events, tol=0.25):
    """{row: {name: [seconds]}}: each event of the picture goes to the nearest row that names it, up to a second away. A row that
    wants every one of them has those inside its span (tol before it and behind it count too), and only when none lies there all of
    them: the steps of the row before it, which names their contacts, are not its own. A row that wants the first has the first
    inside its span, or else the nearest."""
    out = {r["id"]: {name: [] for name, _ in events_of(r)} for r in rows if events_of(r)}
    for e in events:
        gaps = [(max(float(r["start"]) - e["t"], e["t"] - float(r["end"]), 0), abs(e["t"] - float(r["start"])), r["id"]) for r in rows if e["name"] in out.get(r["id"], {})]
        if gaps and min(gaps)[0] <= REACH:
            out[min(gaps)[2]][e["name"]].append(e["t"])
    for r in rows:
        a, b = float(r["start"]) - tol, float(r["end"]) + 1e-9
        for name, every in events_of(r):
            ts = sorted(out[r["id"]][name])
            inside = [t for t in ts if a <= t <= b + (tol if every else 0)]
            out[r["id"]][name] = inside or (ts if every else sorted(ts, key=lambda t: max(a - t, t - b))[:1])
    return out


def rows_as_seen(rows, pdir):
    """The sound rows at the seconds of the finished picture: a row that names an event of it is moved, whole, to the first one it
    has (its own seconds were the plan). For the programs that listen to the file: they look for a sound where it is laid."""
    given, out = rows_events(rows, EV.kept(pdir) or []), []
    for r in rows:
        ts = [t for name, _ in events_of(r) for t in given[r["id"]][name]]
        by = min(ts) - float(r["start"]) if ts else 0
        out.append({**r, "start": f"{min(ts):.2f}", "end": f"{max(float(r['end']) + by, max(ts)):.2f}"} if ts else r)
    return out


def off(row, cue, dur=0.0, contact=None):
    """How many seconds a cue is after (+) or before (-) the second its row asks for; in a loop of dur seconds, round the
    loop. A row that names its contact is held to it (contact: to this one of several), and a cue is taken by the second it
    touches (its "contact", when its sound has a run-up). A row that names none takes such a cue by either second."""
    at, touches = float(cue["at"]), float(cue.get("contact", cue["at"]))
    named = [contact] if contact is not None else contacts_of(row)[:1]
    gaps = [touches - t for t in named] or [at - float(row["start"]), touches - float(row["start"])]
    if dur:
        gaps = [(g + dur / 2) % dur - dur / 2 for g in gaps]
    return min(gaps, key=abs)


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece")
    ap.add_argument("--tol", type=float, default=0.25)
    a = ap.parse_args(argv)
    pdir = Path(a.piece) if Path(a.piece).is_dir() else P.id_path(a.piece, root)
    sb, problem = storyboard_of(pdir, root)
    if problem:
        print(f"ERROR cues - {problem}")
        return 1
    cues_file = Path(pdir) / "checks" / "cues.json"
    if not cues_file.is_file():
        print(f"ERROR cues - no {P.rel(cues_file, root)}: end the sound script with s.save_cues(__file__)")
        return 1
    saved = json.loads(cues_file.read_text(encoding="utf-8"))
    cues, trims = saved["cues"], saved.get("trims") or {}
    rows = [r for r in H.table(sb, "Timing sheet", strict=True) if r["track"] == "sfx"]
    cues = sorted(cues, key=lambda c: float(c["at"]))
    times = [float(c["at"]) for c in cues]
    errors, hit = 0, set()
    dur = float(saved.get("dur_s") or 0) if saved.get("loop") else 0
    contacts = {r["id"]: contacts_of(r) for r in rows if contacts_of(r)}
    for r in rows:
        for t in unread_contacts(r):
            errors += 1
            print(f'ERROR cue {r["id"]} - "{t}" stands behind the word contact and is not read: write {CONTACT_FORM}')
        for said in unread_events(r):
            errors += 1
            print(f'ERROR cue {r["id"]} - "{said}" names no event that is read: write {EVENT_FORM}')
    seconds, given = {}, rows_events(rows, EV.kept(pdir) or [], a.tol)          # what the picture gives for the rows that name an event
    for r in rows:
        for name, every in events_of(r):
            got = given[r["id"]][name]
            if got:
                seconds.setdefault(r["id"], []).extend(got if every else got[:1])
                continue
            errors += 1
            there = sorted({e["name"] for e in EV.kept(pdir) or []})
            near = [e["t"] for e in EV.kept(pdir) or [] if e["name"] == name]
            print(f"ERROR cue {r['id']} {float(r['start']):.2f} its event {name} " + (f"is not in the picture within {REACH:g} s of the row: it is at {', '.join(f'{t:.2f}' for t in near[:4])}" if near else
                  f"is not in the picture: it has {', '.join(there)}" if there else f"is not known: python3 src/prod/events.py {Path(pdir).name} asks the picture") + f": {r['what'][:60]}")
            seconds.setdefault(r["id"], [])
    asked = [(t, r) for r in rows for t in seconds.get(r["id"], contacts.get(r["id"], [float(r["start"])]))]
    used = {}                                        # the index of a cue -> the row it stands for (one cue, one row)
    for t, r in sorted(asked, key=lambda x: x[0]):
        event = r["id"] in seconds
        named = r["id"] in contacts or event
        if named and not event and not float(r["start"]) - 1e-9 <= t <= float(r["end"]) + 1e-9:
            errors += 1
            print(f"ERROR cue {r['id']} {t:.2f} the contact it names is outside its own span ({float(r['start']):.2f} to "
                  f"{float(r['end']):.2f}): {r['what'][:60]}")
            continue
        gap = {i: abs(off(r, c, dur, t if named else None)) for i, c in enumerate(cues)}
        near = [i for i in gap if gap[i] <= a.tol + 1e-9]
        hit.update(times[i] for i in near)
        free = [i for i in near if i not in used]
        if free:
            used[min(free, key=gap.get)] = r["id"]
        elif near:
            errors += 1
            print(f"ERROR cue {r['id']} {t:.2f} no cue of its own within {a.tol:g} s: the cue at {times[near[0]]:.2f} already "
                  f"stands for {used[near[0]]} (one cue, one row): {r['what'][:60]}")
        else:
            errors += 1
            closest = min(gap, key=gap.get, default=None)
            where = "-" if closest is None else format(times[closest], ".2f")
            if closest is not None and "contact" in cues[closest]:
                where += f" and touches at {float(cues[closest]['contact']):.2f}"
            print(f"ERROR cue {r['id']} {t:.2f} no cue within {a.tol:g} s{' of its event in the picture' if event else ' of its contact' if named else ''} (the nearest is at "
                  f"{where}): {r['what'][:60]}")
    for name, db in sorted(trims.items()):           # a trim the palette would have refused (typed into the list by hand)
        if not isinstance(db, (int, float)) or isinstance(db, bool) or not -6.0 <= db <= 0.0 or name in (saved.get("beds") or []):
            errors += 1
            print(f"ERROR cue - - trim: {name} {db}: a video may turn a hit down by 0 to 6 dB, never up, and never a bed")
    late = [f"{r['id']} {float(r['start']):.2f} → {min(seconds[r['id']]):.2f}" for r in rows if seconds.get(r["id"]) and not float(r["start"]) - a.tol <= min(seconds[r["id"]]) <= float(r["end"])]
    if late:
        print(f"INFO cue - - the picture has {P.plural(len(late), 'sound')} at another second than the storyboard planned: {', '.join(late)}")
    for r in rows:
        for name, ts in given.get(r["id"], {}).items():
            laid = sum(any(abs(float(c.get("contact", c["at"])) - t) <= .03 for c in cues) for t in ts)
            if 0 < laid < len(ts):
                print(f"INFO cue {r['id']} - {laid} of its {len(ts)} {name} have a cue")
    older = RR.older_sound(pdir, root)
    if older:
        errors += 1
        print(f"ERROR cues - {older}")
    loudest, problem = P.loudest_moment(sb)
    if problem:
        print(f"WARN cue - - {problem}")
    elif loudest != "none" and loudest not in {r["id"] for r in rows}:
        print(f"WARN cue {loudest} - the sound plan's loudest moment is not a sound row of the timing sheet")
    else:
        print(f"INFO cue {loudest} - the storyboard's loudest moment (vcheck.py checks it on the finished file)")
    for name, db in sorted(trims.items()):
        print(f"INFO cue - - trim: {name} turned down {abs(db):g} dB for this video (name it in the listening notes)")
    out = {"errors": errors, "rows": len(rows), "cues": len(times), "extra": len(set(times) - hit), "tol_s": a.tol,
           "loudest": loudest, "trims": trims, **({"contacts": contacts} if contacts else {}), **({"events": seconds} if seconds else {}), **({"older": older} if older else {}),
           "sound_sha1": P.sound_sha1(pdir), "storyboard_sha1": P.sha1_of(sb), "staging_sha1": P.staging_sha1(sb)}
    cues_file.with_name("cuecheck.json").write_text(json.dumps(out) + "\n", encoding="utf-8")
    print(json.dumps(out))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
