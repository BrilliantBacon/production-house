#!/usr/bin/env python3
"""vcheck.py: check a FINISHED video by program (function VP22 qc).

usage:
  python3 src/prod/vcheck.py <piece folder | piece.md | content id> [--ref <piece>]
  python3 src/prod/vcheck.py --season <season_id>
  python3 src/prod/vcheck.py <content id> --sound-only      the soundtrack finished alone (finish.py --sound-only): loudness,
                                                            bed and order, while the pictures are still being made

Who runs it: the maker (function VP22 qc). It reads the video and writes <piece>/checks/vcheck.json, the report
that src/prod/accept.py needs before a piece is accepted.
It measures the final file that piece.md names, and compares it with the piece's own "render" block and with the
format and platform-fit headers the piece uses. It replaces the measuring scripts each maker wrote again.

checks (the <check> word of each finding):
  file      size, frame rate, frame count, codecs and the sound stream, against render + format.file. A final file that is
            older than the last render or the last soundtrack is not measured at all
  colour    the file names the colour standard its finish says it was made in (matrix, primaries, transfer, range), and a
            player that takes that standard for granted shows the drawn colours: its middle picture against the frame it
            was made from. Only for a file whose checks/finish.json names a standard
  loudness  integrated loudness inside format.loudness.pass_lufs; true peak <= format.loudness.max_tp_db
  frame0    frame 0 is not dark: its brightness / the median frame's >= format.first_frame.min_ratio
  flash     flash safety (editing guide §3): the screen's mean brightness may change direction by 10% or more
            at most 6 times in any 1 s (two changes = one flash, so 3 flashes); no frame mostly pure white or
            saturated red. A format header may override the numbers with a "flash" block.
  loop      only if a target platform's fit says end_style "loop": the step from the last frame to frame 0 is
            not much bigger than the steps between neighbouring frames (WARN: look at the seam)
  bed       the background sound's level against a reference piece: --ref, or the season's first piece. WARN beyond
            --bed-tol dB (the kit card, §3).
            One bed all through (a sound row from the first second to the last): the 10th percentile of momentary
            loudness, the quiet stretches. That number is of whatever is quietest, so with a mix of places it is another
            place's level in another piece. When one of the two pieces has such a mix, they are compared bed by bed:
            the storyboard's sound rows of 5 s and more are the beds, named by their cues (checks/cues.json), and
            each bed (or beds that play together) is measured in the seconds where nothing else sounds. A bed that the
            reference plays at several levels (a bandstand one walks up to) is held to the nearest of them. The warning says when
            one gain explains every bed's distance: that is the gain of the whole file (each file is brought to one
            loudness, so a piece with more time in its loud places has every bed a little lower), not a bed laid at
            another level.
            WARN too when the two have no bed in common.
  order     the loudness order (the kit card, §3): the sound row the storyboard's sound plan
            names as "The loudest moment" is still the loudest in the finished file, after the limiter. Measured in
            50 ms windows (RMS, both channels): the loudest window inside the row against the loudest one outside it.
            The row's window is where its cue really landed (checks/cues.json: the cue nearest the row's start, as
            cuecheck.py takes it), and in a looping piece it may run across the seam. It cannot tell two sounds
            inside one long row apart: a louder other sound inside the loudest row's own span passes.
            ERROR when another moment is louder; WARN when the lead is under --lead dB (default 3), or when the sound
            plan names no row. A sound plan that says "none" is only told where the loudest window is. The maker
            answers with a trim of the other sound (the palette's s.trim), never by raising anything.

What it can't check: a flash on only part of the screen that leaves the mean brightness steady, whether a sound
is the right sound, and anything about taste. The owner still watches and listens.

Output: one line per finding,  ERROR|WARN|INFO <check> <content id> <message>
The last line is JSON: {"errors": n, "warnings": n, "pieces": {<content id>: {...the numbers...}}}
Exit code: 1 if there is any ERROR, else 0.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import ast                               # noqa: E402
import functools                         # noqa: E402
import io                                # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
import tokenize                          # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))         # the finish: its reading of the loudness
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import ownpython                         # noqa: E402,F401  (first: the house's own Python, which has numpy)
import numpy as np                       # noqa: E402
import header as H                       # noqa: E402
import hearlib as HL                     # noqa: E402
import kitlib as K                       # noqa: E402
import loudness as LN                    # noqa: E402
import prodlib as P                      # noqa: E402
import renderrec as RR                   # noqa: E402
from cuecheck import off, rows_as_seen   # noqa: E402

# Flash safety, editing guide §3 (WCAG 2.3.1 "three flashes"): used unless the format header has a "flash" block.
FLASH = {"max_per_s": 3, "min_change": 0.10, "white_frame_share": 0.9, "red_frame_share": 0.25}
SMALL = (96, 54)                         # frames are measured at this size (area-scaled): means, not details
EDGE = 7                                 # frames kept at each end for the loop seam
BED_PERCENTILE = 10
STEP, WINDOW = 0.1, 0.4                  # ebur128's momentary loudness: a value every 100 ms, over the 400 ms before it
BED_ROW_S = 5.0                          # a sound row this long plays on under the others: a bed; a shorter one is an event
BED_EDGE, EVENT_TAIL = 0.5, 0.5          # left out: where two beds cross over, and an event with its ring
ALONE_S, HELD_S = 1.0, 2.0               # the shortest stretch that is measured, and the least that is held to another piece
BED_MOVES_DB = 1.5                       # one bed's own movement stays inside this; further off is another planned level
ORDER_WIN, ORDER_HOP, ORDER_SR = 0.05, 0.01, 48000   # the loudness order: 50 ms windows, every 10 ms
COLOUR_OFF = 4.0                         # how far a colour may be off in the file (of 255): a wrong matrix makes 9, a good one 1
ORDER_BEFORE, ORDER_AFTER = 0.15, 0.30   # a hit's own attack and tail are not "another moment": kept out of the outside


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, **kw)


def resolve_piece(arg, root=P.ROOT):
    p = Path(arg)
    if p.is_dir():
        return p
    if p.is_file() and p.name == "piece.md":
        return p.parent
    q = P.id_path(str(arg), root)
    return q if q and q.is_dir() else None


def ffprobe(path):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], text=True)
    if r.returncode:
        raise ValueError(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "ffprobe failed")
    return json.loads(r.stdout)


def audio_stats(path):
    """(integrated LUFS, true peak dBTP, momentary loudness values, the same with one value for every 100 ms of the file)
    of the first sound stream: as measured, not rounded (loudness.py reads the meter, for the finish and for this check)."""
    i, tp, m = LN.readings(path)
    m = np.array(m)
    return i, tp, m[m > -70][4:], m       # the first 0.4 s of M is only filling up


def level_track(path):
    """The level of the first sound stream in 50 ms windows, every 10 ms: (the middle of each window in s, its RMS in
    dB over both channels). A hard-panned hit counts as it sounds, not halved by a mono mix."""
    r = run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "2", "-ar", str(ORDER_SR), "-f", "f32le", "-"])
    x = np.frombuffer(r.stdout, dtype="<f4")
    x = x[: len(x) // 2 * 2].reshape(-1, 2).astype(np.float64)
    w, h = int(ORDER_SR * ORDER_WIN), int(ORDER_SR * ORDER_HOP)
    if len(x) < w:
        return np.array([]), np.array([])
    c = np.concatenate([[0.0], np.cumsum((x ** 2).mean(axis=1))])
    a = np.arange(0, len(x) - w + 1, h)
    return (a + w / 2) / ORDER_SR, 10 * np.log10(np.maximum(1e-12, (c[a + w] - c[a]) / w))


def sound_rows(sb, cues_file):
    """The storyboard's sound rows. One that names an event of the picture stands at the second the picture gave it (the
    storyboard's own is the plan, up to a second away): there the sound is laid, and there these checks listen."""
    rows = [r for r in H.table(sb, "Timing sheet", strict=True) if r["track"] == "sfx"]
    return rows_as_seen(rows, Path(cues_file).parents[1]) if cues_file else rows


def row_window(row, cues_file, tol=0.25):
    """Where a sound row really sits in the finished file: (start s, end s, the loop's length or 0). The storyboard's
    times, moved to the cue that stands for the row (the cue nearest its second, as cuecheck.py takes it: within 0.25 s,
    round the loop in a looping piece; its second is its start, or the contact it names; a cue of the sound the script says
    for the row comes before any other). Without a cue list: the storyboard's times."""
    a, b, dur = float(row["start"]), float(row["end"]), 0.0
    try:
        saved = json.loads(Path(cues_file).read_text(encoding="utf-8")) if cues_file else None
    except (OSError, json.JSONDecodeError):
        saved = None
    if saved:
        dur = float(saved.get("dur_s") or 0) if saved.get("loop") else 0.0
        cues, own = saved.get("cues") or [], said_of(Path(cues_file).parents[1]).get(row["id"], ())
        by = min((off(row, c, dur) for c in cues if c.get("name") in own), key=abs, default=None)
        if by is None or abs(by) > tol + 1e-9:
            by = min((off(row, c, dur) for c in cues), key=abs, default=None)
        if by is not None and abs(by) <= tol + 1e-9:
            a, b = a + by, b + by
            if a < 0 and dur:                             # a loop's row at 0.00 whose cue starts just before the end
                a, b = a + dur, b + dur
    return a, b, dur


def loudness_order(rep, cid, path, sb, lead, cues_file=None):
    """The check "order": the storyboard's loudest moment against every other moment of the finished file."""
    row, problem = P.loudest_moment(sb)
    if problem:
        rep.warn("order", cid, f"{problem}: the loudness order is not checked")
        return None
    t, lv = level_track(path)
    if not len(t):
        return None
    top = int(np.argmax(lv))
    if row == "none":
        rep.info("order", cid, f"the sound plan names no loudest moment; the loudest 50 ms of the file is at {t[top]:.2f} s")
        return {"row": "none", "loudest_at_s": round(float(t[top]), 2)}
    rows = {r["id"]: r for r in sound_rows(sb, cues_file)}
    if row not in rows:
        rep.warn("order", cid, f"the sound plan's loudest moment, {row}, is not a sound row of the timing sheet: not checked")
        return None
    a, b, dur = row_window(rows[row], cues_file)
    if dur:                                           # a looping piece: the row's window may run across the seam
        rel = np.mod(t - a, dur)
        inside = (rel <= (b - a) + ORDER_WIN) | (rel >= dur - ORDER_WIN)
        outside = (rel > (b - a) + ORDER_AFTER) & (rel < dur - ORDER_BEFORE)
    else:
        inside = (t >= a - ORDER_WIN) & (t <= b + ORDER_WIN)
        outside = (t < a - ORDER_BEFORE) | (t > b + ORDER_AFTER)
    if not inside.any() or not outside.any():
        return None
    i, o = float(lv[inside].max()), float(lv[outside].max())
    at_in, at_out = float(t[inside][np.argmax(lv[inside])]), float(t[outside][np.argmax(lv[outside])])
    got = {"row": row, "from_s": round(a, 2), "to_s": round(b, 2), "lead_db": round(i - o, 1), "loudest_inside_at_s": round(at_in, 2),
           "next_loudest_at_s": round(at_out, 2)}
    if i < o:
        rep.error("order", cid, f"the storyboard's loudest moment ({row}, {a:.2f} to {b:.2f} s) is not the loudest in the "
                                f"finished file: the sound at {at_out:.2f} s is {P.shown(o - i, 0, 1)} dB louder (50 ms windows). Turn "
                                f"that sound down for this video (the palette's s.trim), then the sound, the finish and "
                                f"this check again")
    elif i - o < lead:
        rep.warn("order", cid, f"the storyboard's loudest moment ({row}) leads the next loudest sound (at {at_out:.2f} s) by "
                               f"only {P.shown(i - o, lead, 1)} dB in the finished file (under {lead:g}): trim that sound (s.trim), or "
                               f"name it in the listening notes for the owner's ear")
    return got


def palette_of(piece):
    """The palette file of a piece's kit (the kit card names it), or None: such a piece is read from its sound script alone."""
    root = next((d for d in Path(piece).resolve().parents if (d / "components" / "kits").is_dir()), None)
    try:
        f = K.path(K.of_season(Path(piece).name, root), "sound", root) / "palette.py"
        return f if f.is_file() else None
    except (K.KitError, OSError, TypeError, ValueError, AttributeError, KeyError):
        return None


@functools.lru_cache(maxsize=8)
def laid(palette):
    """{a sound's function in the palette: every name its call may write into the list of cues}: its own, those of the sounds it lays
    through others of the palette (`gongs` lays `gong`), and the names it hands on."""
    try:
        tree = ast.parse(Path(palette).read_text(encoding="utf-8")) if palette else None
    except (OSError, SyntaxError, ValueError):
        tree = None
    if tree is None:
        return {}
    own = {n.name: n for c in ast.walk(tree) if isinstance(c, ast.ClassDef) for n in c.body if isinstance(n, ast.FunctionDef)}
    next_, words = {}, {}
    for name, node in own.items():
        calls = [c for c in ast.walk(node) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)]
        next_[name] = {c.func.attr for c in calls if getattr(c.func.value, "id", "") == "self" and c.func.attr in own}
        words[name] = {k.value for c in calls for x in c.args[:1] for k in (x.elts[:1] if isinstance(x, ast.Tuple) else [x])
                       if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value.isidentifier()}
    out = {}
    for name in own:
        seen, todo = set(), [name]
        while todo:
            n = todo.pop()
            if n not in seen:
                seen.add(n)
                todo += next_[n]
        out[name] = seen | {w for n in seen for w in words[n]}
    return out


def noted(script):
    """What the script's own notes say (`s.gong(12.40)   # S5`): ({a function the script wrote: its definition}, [(the rows of
    a note, the statement it belongs to)]). A note belongs to the statement it stands behind (behind the first line of a loop: to all
    of the loop). Nothing when the script says no row, or does not read."""
    try:
        text = Path(script).read_text(encoding="utf-8")
        tree = ast.parse(text)
        notes = [(t.start[0], re.findall(r"\bS\d+\b", t.string)) for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT]
    except (OSError, SyntaxError, ValueError, tokenize.TokenError):
        return {}, []
    lines, out = [n for n in ast.walk(tree) if isinstance(n, ast.stmt) and not isinstance(n, (ast.FunctionDef, ast.ClassDef))], []
    for line, rows in notes:
        here = [n for n in lines if n.lineno <= line <= n.end_lineno] if rows else []
        first = [n for n in here if n.lineno == line]              # what begins on the note's line, whole; or else the shortest that holds it
        if here:
            out.append((rows, max(first, key=lambda n: n.end_lineno) if first else min(here, key=lambda n: n.end_lineno - n.lineno)))
    return {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}, out


def said_lines(script):
    """{sound row: the lines of the script that lay it} (noted)."""
    out = {}
    for rows, node in noted(script)[1]:
        for r in rows:
            out.setdefault(r, set()).update(range(node.lineno, node.end_lineno + 1))
    return out


def said_rows(script, palette=None):
    """{sound row: the sounds the script lays for it}, from the script's own notes (noted): a call of a function the script wrote itself
    is that function's sounds, and a call of the palette that lays other sounds is theirs too (laid)."""
    own, notes = noted(script)
    parts = laid(palette)

    def called(node, inside=()):
        out = set()
        for c in ast.walk(node):
            name = (c.func.attr if isinstance(c.func, ast.Attribute) else getattr(c.func, "id", "")) if isinstance(c, ast.Call) else ""
            out |= called(own[name], (*inside, name)) if name in own and name not in inside else {name, *parts.get(name, ())} - {""}
        return out
    out = {}
    for rows, node in notes:
        for r in rows:
            out.setdefault(r, set()).update(called(node))
    return out


def said_of(piece):
    """What a piece's sound script says of its rows, read with its kit's palette (said_rows)."""
    return said_rows(Path(piece) / "sound.py", palette_of(piece))


def cue_names(rows, cues, dur, said=None, tol=0.25, beds=()):
    """{sound row: the name of its cue}. First the rows whose words name a cue at their second, then the rows whose sound the
    script says (said_rows), then the others, each with the nearest cue that no row has yet: two sounds may start together
    (the splash of an oar, and the creak of the canoe), and the nearer one is not always the row's own. A row whose
    sound the script says, and that has no cue of it there, gets none that is another row's: it is a change inside a longer sound (the
    waterfall gets louder). (A sound the script makes itself has a cue whose name no row says: that one it may have, but no bed's, which
    are the parts of the longer sound. beds: their names.)"""
    left, names, said = [c for c in cues if c.get("name")], {}, said or {}
    told = {name for some in said.values() for name in some} | set(beds)
    for own in (lambda r: re.findall(r"`(\w+)", r["what"]), lambda r: said.get(r["id"], ()), None):
        for r in rows:
            words = own(r) if own else None
            near = [c for c in left if abs(off(r, c, dur)) <= tol + 1e-9 and (c["name"] in words if own else not said.get(r["id"]) or c["name"] not in told)]
            if near and r["id"] not in names:
                c = min(near, key=lambda c: abs(off(r, c, dur)))
                names[r["id"]] = c["name"]
                left.remove(c)
    return names


def sounds(sb, cues_file):
    """What plays when, from the storyboard's sound rows and the cue list: (the beds [(from s, to s, name)], the events
    [(from s, to s)], whether one bed runs all through). A piece without the two lists tells no bed."""
    try:
        saved = json.loads(Path(cues_file).read_text(encoding="utf-8"))
        rows = sound_rows(sb, cues_file)
    except (OSError, ValueError):
        return [], [], False
    cues, end = saved.get("cues") or [], float(saved.get("dur_s") or 0)
    names = cue_names(rows, cues, end if saved.get("loop") else 0.0, said_of(Path(cues_file).parents[1]), beds=saved.get("beds") or ())
    span = {r["id"]: (float(r["start"]), float(r["end"])) for r in rows}
    beds = [(a, b, names[i]) for i, (a, b) in span.items() if i in names and b - a >= BED_ROW_S]
    events = [(a, b) for i, (a, b) in span.items() if i not in names or b - a < BED_ROW_S] + \
             [(c["at"], c["at"]) for c in cues if not any(a - .25 <= c["at"] <= b and c.get("name") == n for a, b, n in beds)]
    return beds, events, any(a <= .5 and b >= end - .5 for a, b, _ in beds)


def beds_alone(m, beds, events, end):
    """{the beds that play together: {"lufs": [[level, seconds], ...], "at": [[from s, to s, level], ...]}}: each measured
    in the stretches of the momentary loudness m where nothing else sounds."""
    runs, last = [], None
    for k, v in enumerate(m):
        b = (k + 1) * STEP
        a = b - WINDOW
        free = a > -1e-9 and not any(b > x and a < y + EVENT_TAIL for x, y in events) and \
            not any(b > e - BED_EDGE and a < e + BED_EDGE for x, y, _ in beds for e in (x, y) if BED_EDGE < e < end - BED_EDGE)
        now = " + ".join(sorted({n for x, y, n in beds if x <= b and y >= a})) if free else ""
        if now and now == last:
            runs[-1][2].append(v)
        elif now:
            runs.append([now, b - STEP, [v]])
        last = now
    out = {}
    for name, at, v in runs:
        if len(v) * STEP >= ALONE_S - 1e-9:
            got = out.setdefault(name, {"lufs": [], "at": []})
            got["lufs"] += v
            got["at"].append([round(at, 1), round(at + len(v) * STEP, 1), round(float(np.median(v)), 1)])
    return {n: {"lufs": levels(got["lufs"]), "at": got["at"]} for n, got in sorted(out.items())}


def levels(values):
    """The levels a bed plays at, [[LUFS, seconds], ...], the longest first: where most of its values lie, then the same
    again among the values further off than its own movement."""
    v, out = np.array(values), []
    while len(v) * STEP >= ALONE_S - 1e-9:
        x = max(v, key=lambda x: np.sum(np.abs(v - x) <= BED_MOVES_DB / 2))
        near = v[np.abs(v - x) <= BED_MOVES_DB / 2]
        if len(near) * STEP < ALONE_S - 1e-9:
            break
        mid = float(np.median(near))
        out.append([round(mid, 1), round(len(near) * STEP, 1)])
        v = v[np.abs(v - mid) > BED_MOVES_DB]
    return out


def one_gain(held, theirs, tol):
    """The one gain (dB) that explains every bed's distance from the reference piece, or None: two beds or more moved by it,
    and with it taken back every level lies on one its bed has there. (A bed of several levels can land beside another of
    them: its distance to the nearest looks small then.)"""
    def miss(g):
        return max(min(abs(lufs - g - x) for x, _ in theirs[name]["lufs"]) for _, _, name, lufs, _ in held)
    far = [h[0] for h in held if abs(h[0]) > tol]
    g = float(min(np.arange(min(far) - tol / 2, max(far) + tol / 2 + .01, .1), key=miss))
    moved = {name for d, _, name, _, _ in held if abs(d - g) <= tol / 2 + .01}
    return g if miss(g) <= tol / 2 + .01 and len(moved) > 1 else None


def background(rep, cid, r, bed, ref, tol):
    """The check "bed": a piece's numbers r (bed: its quiet stretches, not rounded) against the reference piece's numbers (its own quiet
    stretches, not rounded either: "_bed"). Bed by bed the levels are whole tenths, and are compared as such."""
    mine, theirs = r.get("beds"), ref.get("beds")
    mix = [x for x in (r, ref) if x.get("beds") and not x["_one_bed"]]
    if not mix or not mine or not theirs:
        d = bed - ref["_bed"]
        r["bed_vs_ref_db"] = round(d, 1)
        if abs(d) > tol:
            rep.warn("bed", cid, f"the background sound is {'+' if d > 0 else '-'}{P.shown(abs(d), tol, 1)} dB against the reference piece "
                                 f"({bed:.1f} against {ref['bed_lufs']:.1f} LUFS; more than {tol:g} dB apart). A planned change, "
                                 f"like rain that stops, also shows here"
                                 + (f". Not bed by bed: {'the reference piece' if mine else 'this piece'} tells no bed that plays alone (a "
                                    f"sound row of 5 s or more, with its cue in checks/cues.json), so another mix of places shows here too"
                                    if mix else ""))
        return
    held = []
    for name, b in mine.items():
        t = theirs.get(name)
        if not t or not t["lufs"] or sum(y - x for x, y, _ in t["at"]) < HELD_S - 1e-9:
            continue
        for lufs, s in b["lufs"]:
            if s >= HELD_S - 1e-9:
                near = min((x for x, _ in t["lufs"]), key=lambda x: abs(lufs - x))
                held.append((round(lufs - near, 1) + 0.0, s, name, lufs, near))
                b["vs_ref_db"] = max(b.get("vs_ref_db", 0.0), held[-1][0], key=abs)
    if not held:
        rep.warn("bed", cid, f"the background sound is not compared: no bed plays alone for {HELD_S:g} s or more both here "
                             f"({', '.join(mine) or 'none'}) and in the reference piece ({', '.join(theirs) or 'none'}). Listen to both")
        return
    r["bed_vs_ref_db"] = round(float(np.median(np.repeat([h[0] for h in held], [round(h[1] / STEP) for h in held]))), 1)
    off = [h for h in held if abs(h[0]) > tol]
    if off:
        def where(name, lufs):
            a, b, _ = max((x for x in mine[name]["at"]), key=lambda x: (abs(x[2] - lufs) <= BED_MOVES_DB, x[1] - x[0]))
            return f"alone at {a:.1f} to {b:.1f} s"
        g = one_gain(held, theirs, tol)
        whole = "" if g is None else f". All its beds moved together, by about {g:+.1f} dB: that is the gain of the whole file (more " \
                                     f"time in loud places, or louder hits, bring all of it down), not a bed laid at another level"
        rep.warn("bed", cid, f"the background sound is not at the reference piece's level (the same beds alone, more than {tol:g} dB "
                             f"apart): " + "; ".join(f"{n} {d:+.1f} dB ({x:.1f} against {y:.1f} LUFS, {where(n, x)})" for d, _, n, x, y in off)
                             + f"{whole}. A planned change also shows here")


def frame_stats(path):
    """Per frame: mean relative luminance (0..1), mean 8-bit luma, share of pure-white and saturated-red pixels.
    Also the first and the last EDGE frames (small, RGB) for the loop seam."""
    w, h = SMALL
    size = w * h * 3
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-vf",
                             f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    lum, luma, white, red, first, last = [], [], [], [], [], []
    while True:
        buf = proc.stdout.read(size * 240)
        if not buf:
            break
        a = np.frombuffer(buf[: len(buf) // size * size], np.uint8).reshape(-1, h, w, 3)
        if len(first) < EDGE:
            first.extend(a[: EDGE - len(first)].astype(np.int16))
        last = (last + list(a[-EDGE:].astype(np.int16)))[-EDGE:]
        f = a.astype(np.float32) / 255
        lin = np.where(f <= .04045, f / 12.92, ((f + .055) / 1.055) ** 2.4)
        lum.extend((lin @ np.array([.2126, .7152, .0722], np.float32)).mean(axis=(1, 2)))
        luma.extend((f @ np.array([.299, .587, .114], np.float32)).mean(axis=(1, 2)) * 255)
        white.extend((f.min(axis=3) > .98).mean(axis=(1, 2)))
        red.extend(((f[..., 0] > .8) & (f[..., 1] < .3) & (f[..., 2] < .3)).mean(axis=(1, 2)))
    proc.wait()
    return (np.array(lum), np.array(luma), np.array(white), np.array(red), first, last)


def changes(v, thr):
    """How many times v turns by thr or more (a brightening or a darkening = one change)."""
    lo = hi = ext = v[0]
    state = n = 0
    for x in v[1:]:
        if state == 0:
            lo, hi = min(lo, x), max(hi, x)
            if x - lo >= thr:
                state, ext, n = 1, x, n + 1
            elif hi - x >= thr:
                state, ext, n = -1, x, n + 1
        elif state == 1:
            if x > ext:
                ext = x
            elif ext - x >= thr:
                state, ext, n = -1, x, n + 1
        else:
            if x < ext:
                ext = x
            elif x - ext >= thr:
                state, ext, n = 1, x, n + 1
    return n


def worst_second(v, fps, thr):
    """(most changes in any 1 s window, the window's start in s)."""
    k = max(2, int(round(fps)))
    if len(v) <= k:
        return changes(list(v), thr), 0.0
    counts = [changes(list(v[s:s + k]), thr) for s in range(len(v) - k + 1)]
    s = int(np.argmax(counts))
    return counts[s], s / fps


OTHER_SERIES = re.compile(r"components/(?:brands|kits|stories|series|settings|orders)/([a-z]{2,4})[-/]|content/([a-z]{2,4})-s[0-9]")
SOURCES = ("*.js", "*.mjs", "*.py", "*.ass")          # what a maker writes in a piece folder


def other_series(folder, cid):
    """[(file, line number, the path)]: where a piece's own source files name a file of another series. A video uses
    its own series' kit and pages only: a thing of another series is built into this one's kit first, by an order
    (plan/operating-new-series.md §5)."""
    brand, out = cid.split("-")[0], []
    for pattern in SOURCES:
        for f in sorted(Path(folder).glob(pattern)):
            for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                for m in OTHER_SERIES.finditer(line):
                    if (m.group(1) or m.group(2)) != brand:
                        out.append((f.name, n, m.group(0).rstrip("-/")))
    return out


def small_picture(source, matrix, seek=None, size=(320, 180)):
    """One picture of a file as a player shows it, small (array h x w x 3, 0 to 255), read with this colour matrix."""
    r = run(["ffmpeg", "-v", "error", *(["-ss", f"{seek:.5f}"] if seek else []), "-i", str(source), "-frames:v", "1", "-vf",
             f"scale={size[0]}:{size[1]}:flags=area+accurate_rnd+full_chroma_int:in_color_matrix={matrix}:out_range=pc,format=rgb24",
             "-f", "rawvideo", "-"])
    a = np.frombuffer(r.stdout, np.uint8)
    return a.reshape(size[1], size[0], 3).astype(float) if len(a) == size[0] * size[1] * 3 else None


def colours(rep, cid, folder, path, video, frames):
    """The check "colour": a file whose finish says it was made in a colour standard names it in all three places, and a
    player that takes that standard for granted shows the colours that were drawn. A file finished before the standard was
    named (no "colour" in checks/finish.json) is left as it was."""
    try:
        said = json.loads((folder / "checks" / "finish.json").read_text(encoding="utf-8")).get("colour")
    except (OSError, json.JSONDecodeError, AttributeError):
        return
    if not said:
        return
    want = {"color_space": ("matrix", said), "color_primaries": ("primaries", said), "color_transfer": ("transfer", said), "color_range": ("range", "tv")}
    wrong = [f"{word} {video.get(key) or 'not named'} (not {good})" for key, (word, good) in want.items() if video.get(key) != good]
    if wrong:
        rep.error("colour", cid, f"the file does not name its colours as {said}: {', '.join(wrong)}. Finish it again (finish.py)")
        return
    num, _, den = (video.get("r_frame_rate") or "24/1").partition("/")
    at = frames // 2
    drawn = folder / "renders" / "frames" / f"f{at:05d}.jpg"
    a = small_picture(drawn, "bt601") if drawn.is_file() else None
    b = small_picture(path, said, seek=max(0.0, at - .25) * float(den or 1) / float(num)) if a is not None else None      # (ffmpeg gives the first picture that is not before it)
    if a is None or b is None:
        return
    strong = a.max(axis=2) - a.min(axis=2)                              # the most coloured fifth shows a wrong matrix best
    mask = strong >= max(30.0, float(np.percentile(strong, 80)))
    if mask.sum() < 200:
        return
    off_by = np.abs(np.median((b - a)[mask], axis=0))
    if off_by.max() > COLOUR_OFF:
        rep.error("colour", cid, f"picture {at} of the file is not shown in the colours it was drawn in: red, green and blue are off by "
                                 f"{', '.join(P.shown(v, COLOUR_OFF, 0) for v in off_by[:2])} and {P.shown(off_by[2], COLOUR_OFF, 0)} of 255 (at most {COLOUR_OFF:g}). Finish it again (finish.py)")


def check_sound(rep, folder, path, h, fmt, out, root=P.ROOT, ref=None, bed_tol=1.0, lead=3.0):
    """The checks "loudness", "bed" and "order" on the first sound stream of a file: the film's own, or the soundtrack that
    was finished alone. Its numbers go into out."""
    cid = folder.name
    try:
        lufs, tp, m, every = audio_stats(path)
    except ValueError as e:
        rep.error("loudness", cid, str(e))
    else:
        loud = fmt.get("loudness") or {}
        lo, hi = loud.get("pass_lufs") or [None, None]
        if lo is not None and not lo <= lufs <= hi:
            rep.error("loudness", cid, f"{P.shown(lufs, lo if lufs < lo else hi, 1)} LUFS is outside {lo} to {hi}")
        if loud.get("max_tp_db") is not None and tp > loud["max_tp_db"]:
            rep.error("loudness", cid, f"the true peak {P.shown(tp, loud['max_tp_db'], 1)} dBTP is above {loud['max_tp_db']}")
        out.update(lufs=round(lufs, 1), tp_db=round(tp, 1))
        sb, cues = P.id_path(h.get("storyboard") or "-", root), folder / "checks" / "cues.json"
        sb = Path(sb) if sb and Path(sb).is_file() and str(sb).endswith(".md") else None      # a piece made from a storyboard (VP19 to VP21)
        if len(m) >= 20:
            bed = float(np.percentile(m, BED_PERCENTILE))
            out.update(_bed=bed, bed_lufs=round(bed, 1), loudest_over_bed_db=round(float(m.max()) - bed, 1))
            beds, events, one = sounds(sb, cues) if sb else ([], [], False)
            alone = beds_alone(every, beds, events, len(every) * STEP) if beds else {}
            if alone:
                out.update(beds=alone, _one_bed=one)
            if ref:
                background(rep, cid, out, bed, ref, bed_tol)
        if sb:
            order = loudness_order(rep, cid, path, sb, lead, cues)
            if order:
                out["order"] = order


def check_piece(rep, folder, root=P.ROOT, ref=None, bed_tol=1.0, lead=3.0):
    """Check one piece folder (ref: the numbers of the reference piece). Returns its numbers (a dict), or None if it
    could not be measured."""
    folder = Path(folder)
    cid = folder.name
    h, problem = P.read_header(folder / "piece.md")
    if problem:
        rep.error("file", cid, f"piece.md: {problem}")
        return None
    for name, n, what in other_series(folder, cid):
        rep.error("series", cid, f"{name}, line {n}: names {what}…, a file of another series. A video uses its own series' "
                                 f"kit only (plan/operating-new-series.md §5)")
    final = (h.get("files") or {}).get("final")
    path = folder / final if final else None
    if not path or not path.is_file():
        rep.error("file", cid, f"no final file ({final or 'files.final is empty'}): the piece is not made yet")
        return None
    older = RR.older_final(folder)
    if older:                            # The numbers of the film before are no numbers of this one
        rep.error("file", cid, f"{older}. Nothing was measured")
        return None
    render = h.get("render") or {}
    try:
        fid, _ = P.parse_ref((h.get("uses") or {}).get("format"))
        fmt, _ = P.load_component("format", fid, root)
    except P.ComponentError as e:
        rep.error("file", cid, f"uses.format: {e}")
        return None
    out = {}

    # ---- file ----
    try:
        info = ffprobe(path)
    except (ValueError, json.JSONDecodeError) as e:
        rep.error("file", cid, f"{final} can't be read: {e}")
        return None
    video = next((s for s in info["streams"] if s.get("codec_type") == "video"), None)
    audio = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)
    if not video:
        rep.error("file", cid, "no picture stream")
        return None
    spec = fmt.get("file") or {}
    canvas, fps, dur = render.get("canvas"), render.get("fps"), render.get("duration_s")
    size = [video.get("width"), video.get("height")]
    if canvas and size != list(canvas):
        rep.error("file", cid, f"the picture is {size[0]}x{size[1]}, but render.canvas is {canvas[0]}x{canvas[1]}")
    num, _, den = (video.get("r_frame_rate") or "0/1").partition("/")
    real_fps = float(num) / float(den or 1)
    if fps and abs(real_fps - fps) > 0.01:
        rep.error("file", cid, f"the frame rate is {real_fps:g}, but render.fps is {fps}")
    frames = int(video.get("nb_frames") or 0)
    if fps and dur is not None:
        want = round(dur * fps)
        if abs(frames - want) > spec.get("duration_tol_frames", 1):
            rep.error("file", cid, f"{frames} frames, but {dur} s at {fps} fps is {want}")
    for key, got, label in (("vcodec", video.get("codec_name"), "picture codec"),
                            ("pix_fmt", video.get("pix_fmt"), "pixel format")):
        if spec.get(key) and got != spec[key]:
            rep.error("file", cid, f"{label} is {got}, but the format says {spec[key]}")
    if not audio:
        rep.error("file", cid, "no sound stream")
    else:
        for key, got, label in (("acodec", audio.get("codec_name"), "sound codec"),
                                ("audio_hz", int(audio.get("sample_rate") or 0), "sample rate"),
                                ("channels", audio.get("channels"), "channels")):
            if spec.get(key) and got != spec[key]:
                rep.error("file", cid, f"{label} is {got}, but the format says {spec[key]}")
    out.update(duration_s=round(frames / real_fps, 3) if real_fps else None, frames=frames, size=size)
    colours(rep, cid, folder, path, video, frames)

    if audio:
        check_sound(rep, folder, path, h, fmt, out, root, ref, bed_tol, lead)

    # ---- picture ----
    lum, luma, white, red, first, last = frame_stats(path)
    if len(lum):
        ratio = float(luma[0] / max(1e-6, np.median(luma)))
        out["frame0_ratio"] = round(ratio, 3)
        need = (fmt.get("first_frame") or {}).get("min_ratio")
        if need is not None and ratio < need:
            rep.error("frame0", cid, f"frame 0 is dark: its brightness is {P.shown(ratio, need, 2)} of the median frame's "
                                     f"(at least {need})")
        fl = {**FLASH, **(fmt.get("flash") or {})}
        n, at = worst_second(lum, real_fps or 24, fl["min_change"])
        out.update(flashes_max_per_s=n / 2, flash_window_s=round(at, 2))
        if n > 2 * fl["max_per_s"]:
            rep.error("flash", cid, f"{n / 2:g} flashes in the second from {at:.2f} s (at most {fl['max_per_s']})")
        for arr, key, word in ((white, "white_frame_share", "pure white"), (red, "red_frame_share", "saturated red")):
            if len(arr) and arr.max() >= fl[key]:
                t = int(np.argmax(arr)) / (real_fps or 24)
                rep.error("flash", cid, f"a frame is {arr.max():.0%} {word} at {t:.2f} s")
        loop = P.loops_on(h, root, fid)
        if loop and len(first) == EDGE and len(last) == EDGE:
            def step(a, b):
                return float(np.abs(a - b).mean())
            near = [step(first[i], first[i + 1]) for i in range(EDGE - 1)] + \
                   [step(last[i], last[i + 1]) for i in range(EDGE - 1)]
            seam = step(last[-1], first[0])
            out["loop"] = {"seam": round(seam, 2), "near_max": round(max(near), 2)}
            if seam > 2 * max(near) + 1.0:
                rep.warn("loop", cid, f"the step from the last frame to frame 0 is {seam:.1f}, against at most "
                                      f"{max(near):.1f} between neighbouring frames: look at the loop "
                                      f"({', '.join(loop)} loops)")
    return out


def told(r):
    """The numbers as they are printed and saved. A piece with one bed all through, measured by its quiet stretches, names
    no beds. What begins with "_" is only for the comparison with another piece."""
    by_bed = any("vs_ref_db" in b for b in (r.get("beds") or {}).values())
    return {k: v for k, v in r.items() if not k.startswith("_") and (k != "beds" or by_bed or not r["_one_bed"])}


def summary_line(cid, r):
    parts = [f"{r.get('duration_s')} s"]
    if "lufs" in r:
        parts.append(f"{r['lufs']:.1f} LUFS, peak {r['tp_db']:.1f}")
    if "bed_lufs" in r:
        vs = f" ({r['bed_vs_ref_db']:+.1f} against the reference)" if "bed_vs_ref_db" in r else ""
        beds = f" in its quiet stretches, {len(r['beds'])} beds measured alone" if "beds" in r else ""
        parts.append(f"background {r['bed_lufs']:.1f}{beds}{vs}, loudest +{r['loudest_over_bed_db']:.1f}")
    if "flashes_max_per_s" in r:
        n = r["flashes_max_per_s"]
        parts.append(f"at most {n:g} flash{'' if n == 1 else 'es'} in 1 s")
    if "loop" in r:
        parts.append(f"loop step {r['loop']['seam']:g} (neighbours up to {r['loop']['near_max']:g})")
    return "; ".join(parts)


def newest_piece(ep_dir):
    """The newest piece folder of an episode whose final file exists, or None."""
    best = None
    for _, n, folder in P.pieces_in(ep_dir):
        h, problem = P.read_header(folder / "piece.md")
        final = None if problem else (h.get("files") or {}).get("final")
        if final and (folder / final).is_file() and (best is None or n > best[0]):
            best = (n, folder)
    return best[1] if best else None


def sound_alone(rep, args):
    """The sound part of the checks on <piece>/renders/sound-only.m4a, before the film is there."""
    folder = resolve_piece(args.piece) if args.piece else None
    h, problem = P.read_header(folder / "piece.md") if folder else (None, "give one piece with --sound-only")
    path = folder / HL.SOUND_ONLY if folder else None
    if problem or not path.is_file():
        P.die(rep, "file", folder.name if folder else "-", problem or f"no {HL.SOUND_ONLY}: run finish.py {folder.name} --sound-only first")
    fmt, _ = P.load_component("format", P.parse_ref((h.get("uses") or {}).get("format"))[0], P.ROOT)
    out = {}
    check_sound(rep, folder, path, h, fmt, out, P.ROOT, None, args.bed_tol, args.lead)
    out = told(out)
    (folder / "checks").mkdir(exist_ok=True)
    (folder / "checks" / "vcheck-sound.json").write_text(json.dumps({"piece": folder.name, "file": HL.SOUND_ONLY, "file_sha1": P.sha1_of(path), "errors": rep.errors,
                                                                      "warnings": rep.warnings, "numbers": out}, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "pieces": {folder.name: out}}))
    return 1 if rep.errors else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vcheck.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description="Check a finished video by program (function VP22 qc). It writes <piece>/checks/vcheck.json.",
                                 epilog="examples:\n  python3 src/prod/vcheck.py <code>-s01e002-short-v1\n"
                                        "  python3 src/prod/vcheck.py --season <code>-s01")
    ap.add_argument("piece", nargs="?", help="a piece folder, its piece.md, or a content id")
    ap.add_argument("--season", help="check every made piece of a season; the first one is the sound reference")
    ap.add_argument("--ref", help="a piece to compare the background sound's level with")
    ap.add_argument("--bed-tol", type=float, default=1.0, help="dB allowed between background levels (default 1)")
    ap.add_argument("--lead", type=float, default=3.0,
                    help="dB the storyboard's loudest moment must lead the next loudest sound by, or a WARN (default 3)")
    ap.add_argument("--sound-only", action="store_true", help="only the soundtrack, finished alone (finish.py --sound-only): "
                    "loudness, bed and order; it writes checks/vcheck-sound.json and touches no other report")
    args = ap.parse_args(argv)
    rep = P.Report()
    if bool(args.piece) == bool(args.season):
        P.die(rep, "file", "-", "give one piece, or --season <season_id>")
    folders, ref = [], None
    if args.sound_only:
        return sound_alone(rep, args)
    if args.season:
        eps = P.episode_dirs(args.season)
        if not eps:
            P.die(rep, "file", args.season, f"content/{args.season}/ has no episode folders")
        for _, ep_dir in eps:
            f = newest_piece(ep_dir)
            if f:
                folders.append(f)
            else:
                rep.warn("file", ep_dir.name, "no video made yet")
    else:
        f = resolve_piece(args.piece)
        if not f:
            P.die(rep, "file", "-", f"{args.piece}: not a piece folder, a piece.md or a content id")
        folders.append(f)
        if args.ref:
            rf = resolve_piece(args.ref)
            quiet = P.Report(stream=open("/dev/null", "w"))
            r = check_piece(quiet, rf, bed_tol=args.bed_tol) if rf else None
            if not r or "bed_lufs" not in r:
                P.die(rep, "bed", "-", f"--ref {args.ref}: its background level can't be measured")
            ref = r
    pieces = {}
    for k, folder in enumerate(folders):
        r = check_piece(rep, folder, ref=ref, bed_tol=args.bed_tol, lead=args.lead)
        if r is None:
            continue
        if args.season and k == 0 and "bed_lufs" in r:
            ref = r
        r = told(r)
        pieces[folder.name] = r
        mine = [(lvl, c, m) for lvl, c, rid, m in rep.lines if rid == folder.name and lvl in ("ERROR", "WARN")]
        fh, _ = P.read_header(folder / "piece.md")
        final = folder / ((fh or {}).get("files") or {}).get("final", "")
        report = {"piece": folder.name, "file_sha1": P.sha1_of(final) if final.is_file() else None,
                  "errors": sum(1 for x in mine if x[0] == "ERROR"),
                  "warnings": sum(1 for x in mine if x[0] == "WARN"), "findings": [list(x) for x in mine], "numbers": r}
        (folder / "checks").mkdir(exist_ok=True)                   # VP22 qc: the report accept.py reads
        (folder / "checks" / "vcheck.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
        rep.info("summary", folder.name, summary_line(folder.name, r))
    print(json.dumps({"errors": rep.errors, "warnings": rep.warnings, "pieces": pieces}))
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
