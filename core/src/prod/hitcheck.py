#!/usr/bin/env python3
"""hitcheck.py: is each hit loud enough over what plays under it? Of a sound lot, over the bed it will play on (function
VP7 check_build; plan/production/video-production.md §5a step 6), and of a video, in its finished mix (function VP22 qc).

usage: python3 src/prod/hitcheck.py <season_id> <lot>
       python3 src/prod/hitcheck.py <content_id> [--sound-only]

Why: the palette gives a sound its level alone, and a video may only turn a sound down: a tap or a step that stands 1 dB
over the season's bed is found only in the finished file. A studio's sound team spots its effects against the scene's ambience first.

Who runs it: the builder of the sound lot, before it reports; the producer, before the lot is approved. `accept.py build`
asks for its report when the lot's order has rows under "Sounds".

It reads the lot's list, content/<season_id>/build/<lot>/hits.py, which the builder writes from the order's "Sounds" table:

    SECONDS = 2.6                      # how long each bed below runs; every hit is laid at about 1.0
    HITS = [
        # the order's row, the sound, the beats it is for, its call, the bed it plays on, the bed's call, and "-" or why it
        # is meant to be quiet (three words at least); a sound of several hits has several lines (tap on wood, tap on stone)
        (10, "tap wood", "11", lambda s: s.tap(1.0, "wood"),
         "the street's noise", lambda s: s.street(0, 2.6), "-"),
    ]
    NOT_HITS = {1: "a bed: the room's tone", 2: "a bed: the street", 14: "a long blast of a foghorn that nothing else covers"}

Every row of the order's table is in one of the two, by its number (the column "#"): a sound nobody laid over its bed is
an error, and so is a NOT_HITS row that does not say what the sound is (three words at least). In a season that has no bed at all, NOT_HITS names every row and says so.

`s` is the kit's palette on an empty mix. The program lays the hit alone and the bed alone, takes the hit's loudest 50 ms,
and says how far it lifts the bed **as a phone plays it** (hearlib.py: a phone's speaker has no bass, and an ear does not
hear a trace beside a loud sound): over the whole sound, and in the third of an octave where it stands out most. It is
heard when it lifts the whole by 3 dB or that band by 6 dB (starting numbers; the owner's ear decides). "needs" says how much louder it has to be made in the palette.
It writes content/<season_id>/build/hits-<lot>.json (the hashes of the palette, of the list and of the order, the rows, the
errors).

A video: every hit of its cue list (checks/cues.json), by itself, held against everything else that plays at the same moment
(alone.py runs the film's own sound script once more, about as long as the script takes; the answer is kept in checks/alone.json
until something in it changes): "clear" (6 dB over the rest on a phone, or 15 dB in its best band), "there" (3, or 10), "faint" (0,
or 5), or "lost"; of a faint or a lost one it says what covers it. Where the script cannot be run so, the hits are held against the
peaks of what plays in the seconds round them, in the finished file (or in the sound finished alone, finish.py --sound-only): that
is a guess, and it says so. Told by the storyboard's sound rows (its
beds left out), the weakest first: a row counts by its best hit (light steps between two heavy ones may be lost, a gag's tap may not). A row's
own sound is the one the sound script says for it (`s.thump(31.4)   # S12`); where it says none, the nearest cue. A row whose sound
does not begin at its second but breaks off there is measured before it goes. A row that is a change inside a longer sound (the waterfall
gets louder inside one call of the bed) has no cue at its second: it is told by how far that sound, by itself, gets louder or softer
there as a phone plays it ("clear" from 3 dB, "there" from 1.5, "faint" from .7). It says too
which hits the finish pulls down: the whole film is lifted to its loudness, and a short blow with a few high points loses its body
to the limiter (`m.rounded(lambda: …)` of the sound library keeps it). The
program only tells: whether the story needs a faint sound is answered in the review (review.py). It writes
<piece>/checks/hits.json.

Output: 'OK|QUIET|MEANT hit <sound> over <bed>: …' lines, then JSON: {"errors": n, "rows": n, "meant": n}; of a video:
'LOST|FAINT hit <row> …' lines, then JSON: {"errors": n, "rows": n, "lost": n, "faint": n}.
Exit 1 when a hit of a lot is too quiet and the list does not say it is meant to be, or when nothing can be measured.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import hashlib                           # noqa: E402
import importlib.util                    # noqa: E402
import json                              # noqa: E402
import multiprocessing                   # noqa: E402
import os                                # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
from pathlib import Path                 # noqa: E402

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")                       # the sounds are made side by side instead

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "anim" / "audio"))
import ownpython                         # noqa: E402,F401  (first: the house's own Python, which has numpy)
import numpy as np                       # noqa: E402
import header as H                       # noqa: E402
import hearlib as HL                     # noqa: E402
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import waive as WV                       # noqa: E402

ALL_DB, BAND_DB = 3.0, 6.0               # how far a hit lifts the bed: the whole sound, or its best third of an octave
CHANGES = (("clear", 3.0), ("there", 1.5), ("faint", .7))      # a change inside a longer sound: how many dB of it a listener notices
CUT_DB = 2.0                             # the finish takes this much or more from a hit's loudest 50 ms, against all the rest of the film: it is said


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sound_of(palette, call, seconds, lib):
    """The mono sum of what `call` lays on an empty mix."""
    mix = lib.Mix(dur=seconds, seed=2)
    call(palette.Palette(mix, loop=False))
    return (mix.L + mix.R) / np.sqrt(2)


WORK = None                              # what the workers get by the fork: the list's calls are lambdas, they cannot be sent


def _worker(k):
    """Sound k of WORK: the bed itself, or how far the hit lifts its bed; or the words of what went wrong."""
    palette, lib, seconds, calls, beds = WORK
    try:
        x = sound_of(palette, calls[k][0], seconds, lib)
        return x if beds is None else lift(x, beds[calls[k][1]], lib.SR)
    except Exception as e:               # a call of the list that the palette does not take
        return f"{type(e).__name__}: {e}"


def side_by_side(palette, lib, seconds, calls, beds=None):
    """The sounds of calls [(the call, the name of its bed)], each in a process of its own: 40 hits in the time of the longest few."""
    global WORK
    WORK = (palette, lib, seconds, calls, beds)
    with multiprocessing.get_context("fork").Pool(max(1, min(12, len(calls), os.cpu_count() or 4))) as pool:
        return pool.map(_worker, range(len(calls)), chunksize=1)


def lift(hit, bed, rate):
    """How far the hit's loudest 50 ms lift the bed, flat and as a phone plays it: {weight: (dB of the whole, dB of its best
    third of an octave, that band's middle in Hz, the hit against the bed as a power, the same in that band)}."""
    n = int(HL.WINDOW_S * rate)
    at = int(np.clip(np.convolve(hit ** 2, np.ones(n), "same").argmax() - n // 2, 0, len(hit) - n))
    middle = bed[len(bed) // 5: -len(bed) // 5]
    h, b = HL.bands(hit, rate, [at])[0], HL.bands(middle, rate, np.arange(0, len(middle) - n, n)).mean(axis=0)
    out = {}
    for w in HL.WEIGHTS:
        whole, band, hz = HL.over(h, b, w)
        out[w] = (HL.lift(whole), HL.lift(band), hz, 10 ** (whole / 10), 10 ** (band / 10))
    return out


def needs(whole, band):
    """How many dB louder the hit has to be made to be heard (the nearer of the two ways)."""
    want = lambda db: 10 ** (db / 10) - 1                                    # noqa: E731
    return max(0.0, min(10 * np.log10(want(ALL_DB) / max(whole, 1e-12)), 10 * np.log10(want(BAND_DB) / max(band, 1e-12))))


def reason(text):
    """True when the list says why: at least three real words ("a bed: the noise of the harbour"); "meant" or "bed" says nothing."""
    return len(WV.words(str(text))) >= 3


def asked(order):
    """The sounds a lot's order asks for: {the row's number: the sound}, from its table "Sounds" ({} when it has none)."""
    try:
        rows = H.table(order, "Sounds")                      # "## Sounds (if this lot has them)"
    except (OSError, KeyError, ValueError):
        return {}
    rows = [{k: str(v).strip() for k, v in r.items()} for r in rows]
    return {r.get("#") or str(i): r.get("Sound", "") for i, r in enumerate(rows, 1) if any(v and not v.startswith("<") for k, v in r.items() if k != "#")}


def in_mix(pdir, path, cues, sb, bed_cues=()):
    """Every hit of a video in its mix: ([{"row", "name", "t", "hits", "phone", "phone_band", "hz", "flat", "word", "what"}] one per
    event of the storyboard, the weakest first; [the hits that belong to no row, the same way]). "guess": neither the row nor the
    sound script says which sound is the row's: the nearest one is taken."""
    import vcheck as V
    mix = HL.Mix(HL.read_sound(path), [c["at"] for c in cues])
    rows = V.sound_rows(sb, Path(pdir) / "checks" / "cues.json") if sb else []
    said = V.said_of(pdir)
    names, taken, out = V.cue_names(rows, cues, 0.0, said, beds=bed_cues), set(), []
    beds = {r["id"] for r in rows if float(r["end"]) - float(r["start"]) >= V.BED_ROW_S or "[bed" in r["what"]}
    bed_names = {names[i] for i in beds if i in names}
    for r in rows:
        if r["id"] in beds:
            continue
        own = said.get(r["id"])
        if own and r["id"] not in names:                                                   # inside a longer sound: by_itself says how far it changes
            stands = mix.stands(float(r["start"]))
            out.append({"row": r["id"], "name": sorted(own)[0], "t": float(r["start"]), "hits": 1, "all": [float(r["start"])], "end": float(r["end"]), "inside": True,
                        **(stands or {}), "word": HL.word(stands) if stands else "there", "what": r["what"]})
            continue
        a, b = float(r["start"]) - .26, float(r["end"]) + .06
        own = [(k, c) for k, c in enumerate(cues) if c.get("name") == names.get(r["id"])]
        # a sound with a run-up: does the row stand where it begins, or where it touches? Its nearest cue says it (as cuecheck.py takes it)
        near = min((c for _, c in own), key=lambda c: abs(V.off(r, c)), default={})
        second = "contact" if abs(near.get("contact", 1e9) - float(r["start"])) < abs(near.get("at", 0) - float(r["start"])) else "at"
        at = {k: c.get(second, c["at"]) for k, c in own if a <= c.get(second, c["at"]) <= b}         # {its cue: the second it is measured at}
        got = [(k, q) for k, q in ((k, mix.stands(t, float(r["end"]) if len(at) == 1 else None)) for k, t in at.items()) if q]
        taken |= set(at)
        if not got:
            out.append({"row": r["id"], "name": names.get(r["id"]), "t": float(r["start"]), "hits": 0, "word": "no cue", "what": r["what"]})
            continue
        k, best = max(got, key=lambda x: (x[1]["phone"], x[1]["phone_band"]))
        guess = {} if names[r["id"]] in {*said.get(r["id"], ()), *re.findall(r"`(\w+)", r["what"])} else {"guess": True}
        begins = {} if at[k] == cues[k]["at"] else {"begins": min((at[i], cues[i]["at"]) for i, _ in got)[1]}
        out.append({"row": r["id"], "name": cues[k].get("name"), "t": at[k], "hits": len(got), "all": sorted(at[i] for i, _ in got), "end": float(r["end"]), **begins, **best, "word": HL.word(best), "what": r["what"], **guess})
    more = []
    for k, c in enumerate(cues):
        q = mix.stands(c["at"]) if k not in taken and c.get("name") not in bed_names else None
        if q:
            more.append({"name": c.get("name"), "t": c["at"], **q, "word": HL.word(q)})
    weak = lambda q: (q.get("phone", -99), q.get("phone_band", -99))                       # noqa: E731
    return sorted(out, key=weak), sorted(more, key=weak)


def by_itself(pdir, rows, more):
    """Each hit by itself, against everything else at its moment (alone.py): its numbers and its word take the place of the guess in
    `rows` and `more`. Returns "" when that was done, else the words why not."""
    import vcheck as V
    script, palette, audio = Path(pdir) / "sound.py", V.palette_of(pdir), P.ROOT / "src/anim/audio"          # (by the project's name for it: the sound library finds the kit from there)
    if not script.is_file() or palette is None:
        return "the film has no sound script" if palette else "the kit names no palette"
    lines, items = V.said_lines(script), []
    hits = [q for q in rows if q.get("hits")]
    for q in hits:
        mine = lines.get(q["row"]) or set()
        items.append({"id": q["row"], "name": q["name"], "hits": q["all"], "end": q["end"], "lines": sorted(mine) or None, **({"inside": True} if q.get("inside") else {}), **({"begins": q["begins"]} if "begins" in q else {}),
                      "others": sorted({o["name"] for o in hits if o["name"] != q["name"] and (lines.get(o["row"]) or set()) & mine})})
    items += [{"id": f"+{q['name']} {q['t']}", "name": q["name"], "hits": [q["t"]], "end": q["t"], "lines": None} for q in more]
    items.sort(key=lambda q: q["id"])                                                      # the same question for the sound as it was laid and as it is finished
    want = {"script": str(script.resolve()), "sound": str(palette.parent), "audio": str(audio), "made": str(Path(pdir).resolve() / "renders" / "sound.wav"), "items": items}
    key = hashlib.sha1(json.dumps(items, sort_keys=True).encode())
    for f in (script, palette, *(audio / n for n in ("sfxlib.py", "palettelib.py")), *(Path(__file__).with_name(n) for n in ("alone.py", "hearlib.py")),
              *(Path(pdir) / n for n in ("events.json", "moments.json", "piece.md", "renders/sound.wav"))):
        key.update(f.read_bytes() if f.is_file() else b"-")
    kept = Path(pdir) / "checks" / "alone.json"
    try:
        saved = json.loads(kept.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    if saved.get("key") != key.hexdigest():
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("alone.py"))], input=json.dumps(want), capture_output=True, text=True, cwd=pdir)
        try:
            saved = {"key": key.hexdigest(), **json.loads(r.stdout.splitlines()[-1])} if not r.returncode else {}
        except (IndexError, ValueError):
            saved = {}
        if not saved:
            return (r.stderr.strip().splitlines() or ["it gave no answer"])[-1][:200]
        kept.parent.mkdir(exist_ok=True)
        kept.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8")
    for i, q in [*((q["row"], q) for q in hits), *((f"+{q['name']} {q['t']}", q) for q in more)]:
        got = saved["items"].get(i)
        if q.get("inside") and not got and i in saved["items"]:                             # its sound does not play there at all
            q.update(hits=0, word="no cue")
        elif got:
            q.update(got, by="itself")
            q["word"] = HL.word(q) if "change" not in got else next((w for w, db in CHANGES if abs(got["change"]) >= db), "lost")
    weak = lambda q: (q.get("phone", -99), q.get("phone_band", -99))                       # noqa: E731
    rows.sort(key=weak), more.sort(key=weak)
    return ""


def cuts(wav, path, times):
    """How many dB the finish took from the sound at each of these seconds (its loudest 50 ms), against what it did to the film
    as a whole: [dB, 0 or less]. wav: the soundtrack as the script wrote it; path: the finished sound."""
    hop, n = 480, 2400                                         # 10 ms and 50 ms at 48 kHz
    a, b = (HL.read_sound(p) for p in (wav, path))
    m = min(len(a), len(b))

    def level(x):
        s = np.concatenate([[0.0], np.cumsum((x[:m].astype(np.float64) ** 2).sum(axis=1))])
        at = np.arange(0, max(1, m - n), hop)
        return (s[np.minimum(at + n, m)] - s[at]) / n
    was, now = level(a), level(b)
    db = 10 * np.log10(np.maximum(now, 1e-12) / np.maximum(was, 1e-12))
    loud = was > 1e-6                                          # (silence has no level to compare)
    whole = float(np.median(db[loud])) if loud.any() else 0.0
    out = []
    for t in times:
        i, j = max(0, int((t - .02) * 100) - 2), int((t + .13) * 100) - 1
        k = i + int(was[i:j].argmax()) if i < min(j, len(was)) else None
        out.append(round(min(0.0, float(db[k]) - whole), 1) if k is not None and loud[k] else 0.0)
    return out


def video(name, sound_only, root, ahead=False):
    """The hits of a video in its finished mix. ahead: only each sound by itself, from the soundtrack as it was laid (that is the long
    part of this check; finish.py --sound-round asks for it while the loudness is still being set)."""
    import blocking as BL
    import renderrec as RR
    pdir = P.id_path(name, root)

    def stop(msg):
        print(f"ERROR hit - {msg}")
        print(json.dumps({"errors": 1, "rows": 0}))
        return 1
    h, problem = P.read_header(Path(pdir) / "piece.md") if pdir and Path(pdir).is_dir() else (None, P.no_piece(name, root))
    if problem:
        return stop(problem)
    pdir = Path(pdir)
    path = pdir / "renders" / "sound.wav" if ahead else pdir / HL.SOUND_ONLY if sound_only else pdir / ((h.get("files") or {}).get("final") or "-")
    if not path.is_file():
        return stop(f"no {P.rel(path, root)}: finish it first (finish.py {name}{' --sound-only' if sound_only else ''})")
    old = "" if sound_only else RR.older_final(pdir)
    if old:                                                    # The numbers of an older film pass for the new one's
        return stop(f"{old} (or, for the new sound alone: finish.py {name} --sound-only, hitcheck.py {name} --sound-only)")
    try:
        listed = json.loads((pdir / "checks" / "cues.json").read_text(encoding="utf-8"))
        cues = listed.get("cues") or []
    except (OSError, ValueError):
        return stop("no checks/cues.json: the sound script writes it (sound.py)")
    if not cues:
        return stop("checks/cues.json names no hit")
    sb, problem = BL.storyboard_of(pdir)
    try:
        rows, more = in_mix(pdir, path, cues, None if problem else sb, listed.get("beds") or ())
        why = by_itself(pdir, rows, more)
        if ahead:
            print(json.dumps({"errors": 0, "rows": len(rows), "ahead": not why}))
            return 0
        wav = pdir / "renders" / "sound.wav"
        for q, cut in zip([*rows, *more], cuts(wav, path, [q["t"] for q in [*rows, *more]]) if wav.is_file() else []):
            if cut <= -CUT_DB and q.get("hits", 1):
                q["cut"] = cut
    except ValueError as e:
        return stop(str(e))
    for q in rows:
        if q["word"] in ("lost", "faint", "no cue"):
            said = "no cue is at its second" if not q["hits"] else f"a change inside a longer sound, {q['change']:+.1f} dB of it on a phone" if "change" in q else f"{q['phone']:+.1f} dB on a phone, {q['phone_band']:+.1f} at {q['hz']} Hz; {q['flat']:+.1f} in the file" \
                + (f"; {q['under']} covers it" if q.get("under") else "") + ("; it ends here" if q.get("ends") else "")
            print(f"{q['word'].upper()} hit {q['row']} {q['t']:.2f} s {q['name'] or ''}: {said} ({q['what'][:80]})")
    count = {w: sum(q["word"] == w for q in rows) for w in ("lost", "faint", "there", "clear")}
    down = sorted((q for q in [*rows, *more] if q.get("cut")), key=lambda q: q["cut"])
    if down:
        print(f"INFO hit the finish pulls {P.plural(len(down), 'hit')} down by {CUT_DB:g} dB or more for the sake of a few high points: "
              + ", ".join(f"{q.get('row') or q['name']} {q['t']:.2f} s ({q['cut']:g} dB)" for q in down[:12])
              + "; m.rounded(lambda: …) of the sound library keeps a blow's body")
    beside = [q.get("row") or q["name"] for q in [*rows, *more] if q.get("hits", 1) and q.get("by") != "itself"]
    if why:
        print(f"INFO hit the sounds could not be taken one by one ({why}): each is held against the seconds round it, which is a guess for a "
              "step among steps, a long sound, a sound the bed steps back for")
    elif beside:
        print(f"INFO hit {P.plural(len(beside), 'hit')} not found by itself in the mix, held against the seconds round it: {', '.join(map(str, beside[:20]))}")
    guessed = [q["row"] for q in rows if q.get("guess")]
    if guessed:
        print(f"INFO hit {P.plural(len(guessed), 'row')} measured on the nearest sound, because the sound script says no row for it: "
              f"{', '.join(sorted(guessed, key=lambda x: int(x[1:]) if x[1:].isdigit() else 0)[:20])} (write the row behind the sound: # S12)")
    rep = {"check": "hits", "piece": pdir.name, "file": path.name, "file_sha1": P.sha1_of(path), "rows": rows, "others": more}
    (pdir / "checks").mkdir(exist_ok=True)
    (pdir / "checks" / "hits.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"INFO hit {len(rows)} sound rows of the storyboard: {count['clear']} clear, {count['there']} there, {count['faint']} faint, {count['lost']} lost; "
          f"{len(more)} more hits, {sum(q['word'] == 'lost' for q in more)} of them lost")
    print(json.dumps({"errors": 0, "rows": len(rows), **count}))
    return 0


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("season")
    ap.add_argument("lot", nargs="?")
    ap.add_argument("--sound-only", action="store_true")
    ap.add_argument("--ahead", action="store_true", help="only what takes long: each sound by itself, from the soundtrack as it was laid")
    a = ap.parse_args(argv)
    if a.lot is None:
        return video(a.season, a.sound_only, Path(root), a.ahead)
    build = Path(root) / "content" / a.season / "build"
    page, order = build / a.lot / "hits.py", build / f"order-{a.lot}.md"

    def stop(msg):
        print(f"ERROR hit - {msg}")
        print(json.dumps({"errors": 1, "rows": 0, "meant": 0}))
        return 1
    if not page.is_file():
        return stop(f"no {P.rel(page, root)}: the lot's list of hits and their beds (the form is at the top of src/prod/hitcheck.py)")
    try:
        kit = K.of_season(a.season, root)
        import sfxlib
        source = K.path(kit, "sound", root) / "palette.py"
        palette, mine = load(source, "the_palette"), load(page, "the_hits")
        hits, seconds = [(list(r) + ["-"])[:7] for r in mine.HITS], float(getattr(mine, "SECONDS", 2.6))
        others = {str(k): str(v).strip(" -") for k, v in dict(getattr(mine, "NOT_HITS", {})).items()}
        numbers = {str(r[0]) for r in hits}
    except (K.KitError, OSError, AttributeError, ImportError, SyntaxError, TypeError, ValueError, IndexError) as e:
        return stop(f"the palette or the list cannot be read ({type(e).__name__}: {e})")
    if [r for r in hits if len(r) != 7]:
        return stop("a line of HITS has: the order's row, the sound, its beats, its call, the bed, the bed's call, and why it is meant to be quiet, or \"-\"")
    rows, errors, meant = [], 0, 0
    for n, what in asked(order).items():
        if n not in numbers and not reason(others.get(n, "")):
            print(f"ERROR hit row {n} of the order ({what[:60]}) is in no line of the list: lay it over its bed (HITS), or say why it is no hit "
                  f"(NOT_HITS, in at least three words: \"a bed: the noise of the harbour\")")
            errors += 1
    calls = {}
    for r in hits:
        calls.setdefault(r[4], r[5])
    beds = dict(zip(calls, side_by_side(palette, sfxlib, seconds, [(c, None) for c in calls.values()]))) if hits else {}
    made = side_by_side(palette, sfxlib, seconds, [(r[3], r[4]) for r in hits], beds) if hits else []
    for (number, name, beats, _, bed, _, why), got in zip(hits, made):
        wrong = beds[bed] if isinstance(beds[bed], str) else got if isinstance(got, str) else None
        if wrong:
            print(f"ERROR hit {name} over {bed}: it could not be made ({wrong})")
            errors += 1
            continue
        whole, band, hz, rw, rb = got["phone"]
        more, quiet = needs(rw, rb), whole < ALL_DB and band < BAND_DB
        said = "" if str(why).strip() in ("", "-") else str(why).strip()
        word = "OK" if not quiet else "MEANT" if reason(said) else "QUIET"
        errors += word == "QUIET"
        meant += word == "MEANT"
        rows.append({"row": str(number), "sound": name, "beats": str(beats), "bed": bed, "whole_db": round(float(whole), 1), "band_db": round(float(band), 1),
                     "band_hz": hz, "flat_db": round(float(got["flat"][0]), 1), "needs_db": round(float(more), 1), "said": said or None, "ok": word != "QUIET"})
        print(f"{word} hit {name} over {bed} (beats {beats}): on a phone it lifts it {whole:.1f} dB, and {band:.1f} dB at {hz} Hz ({got['flat'][0]:.1f} dB in the file)"
              + (f"; needs +{more:.1f} dB in the palette" if quiet else "") + (f"; meant to be quiet: {said}" if word == "MEANT" else "")
              + (f"; the list says \"{said}\": say why it is meant to be quiet, in at least three words" if word == "QUIET" and said else ""))
    out = {"check": "hitcheck", "id": a.season, "lot": a.lot, "palette_sha1": P.sha1_of(source), "hits_hash": R.file_hash(page),
           "order_hash": R.order_hash(order) if order.is_file() else None, "errors": errors, "meant": meant, "rows": rows}
    (build / f"hits-{a.lot}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"errors": errors, "rows": len(rows), "meant": meant}))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
