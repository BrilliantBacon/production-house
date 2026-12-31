#!/usr/bin/env python3
"""alone.py: each sound of a film by itself, held against everything else that plays at the same moment, as a phone plays the
two. A tool of hitcheck.py (function VP22 qc).

usage: python3 src/prod/alone.py < asked.json          (hitcheck.py calls it; the answer is JSON on the last line)

Why: in a finished file a sound can only be compared with the seconds round it. That guesses wrong for a step among steps, for
a long sound (it is held against itself), for a sound that comes when the bed steps back, and for one that ends.

How: the film's own sound script is run once more in this process, and writes nothing. The mix notes every signal that is laid
into it (sfxlib.Mix.place), with the lines of the script and the cue it was laid under. What belongs to a row is its sound; the
mix, as the script hands it over, less that sound is the rest. (A sound the script turned up or down on its way into the mix is
taken as loud as it is found there.) Both are weighed as a phone gives them to an ear (hearlib.py), and a room that is not quite
still (ROOM_DB under the film) is part of the rest: a tick over nothing is still a small tick.

asked: {"script": sound.py, "sound": the folder of the palette, "audio": the folder of sfxlib.py, "made": renders/sound.wav,
        "items": [{"id", "name", "hits": [seconds], "end": second, "lines": [lines of the script] or null, "others": [names of cues]}]}
   lines   the statements that lay the row's sound (null: those that laid the cue `name` at its first hit)
   others  cues of these names are another row's, though the same statement lays them
   "inside": true   no sound begins at its second: a longer one changes there (the waterfall gets louder)
   "begins"         the second its first hit's cue begins, when that is not the hit's own: a sound with a run-up is measured where it touches
answer: {"items": {id: {"phone", "phone_band", "hz", "flat", "flat_band", "at", "ends", "under"} or null}, "seconds": n}
   of the hit that is heard best. ends: true when the sound does not begin there but breaks off: it is measured before it goes.
   change (of an item "inside"): how many dB louder or softer its sound gets there, by itself, on a phone.
   under: the cue that covers it most, or "the room" (it is too soft for a phone). null: it cannot be found in the mix.
Exit 1 when the script does not run, or lays another sound than the one in "made" (the film's own).
"""
import sys

sys.dont_write_bytecode = True

import importlib                         # noqa: E402
import json                              # noqa: E402
import runpy                             # noqa: E402
import time                              # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import ownpython                         # noqa: E402,F401  (first: the house's own Python, which has numpy)
import numpy as np                       # noqa: E402
import hearlib as HL                     # noqa: E402

ROOM_DB = 30.0                           # a room that is not quite still lies this far under what the film sounds like on the whole
LONG_S, STRETCH_S = .4, .15              # a sound that goes on longer than this counts by its first moment or by the better quarter of its stretches
HIT_S, ROUND_S = .3, .05                 # a hit's loudest moment lies this soon after its cue; the rest is taken this far to both sides of it
END_DB = 10.0                            # a sound that is this much weaker after a second than before it, and does not rise there, ends there


class Take:
    """One run of the script: what was laid, by which lines, under which cue."""

    def __init__(self, script):
        self.script, self.parts, self.cues, self.mixes, self.done = str(script), [], [], [], None

    def lines(self):
        f, out = sys._getframe(2), []
        while f:
            if f.f_code.co_filename == self.script:
                out.append(f.f_lineno)
            f = f.f_back
        return tuple(out)

    def run(self, sound, audio):
        sys.path[:0] = [str(audio), str(sound)]
        S = importlib.import_module("sfxlib")
        take, was = self, S.Mix.place

        def place(mix, sig, at, gain=1.0, pan=0.0):
            i, s = mix.heard(sig, at)
            if len(s):
                s, th = np.asarray(s, np.float32) * gain, (pan + 1) * np.pi / 4
                take.parts.append((i, np.stack([s * np.cos(th), s * np.sin(th)], 1).astype(np.float32), take.lines(), len(take.cues) - 1))
            return was(mix, sig, at, gain, pan)

        class Noted(list):
            def append(self, cue):
                take.cues.append((str(cue[0]), float(cue[1]), take.lines()))
                super().append(cue)

        def begin(first):
            def init(pal, *a, **k):
                first(pal, *a, **k)
                pal.cues = Noted(pal.cues)
            return init

        def write(mix, *a, **k):
            take.done = np.stack([mix.L, mix.R], 1).astype(np.float32)
        S.Mix.place, S.Mix.write = place, write
        palette = importlib.import_module("palette")
        for c in {c for c in vars(palette).values() if isinstance(c, type) and hasattr(c, "save_cues")}:
            if "__init__" in vars(c) or not any("__init__" in vars(b) for b in c.__mro__[1:] if hasattr(b, "save_cues")):
                c.__init__ = begin(c.__init__)
            c.save_cues = lambda pal, *a, **k: None
        sys.argv = [self.script]
        runpy.run_path(self.script, run_name="__main__")
        if self.done is None:
            raise ValueError("the script wrote no sound")
        self.rate = S.SR
        return self


def same(take, made):
    """The numbers are the film's only when the script lays the film's own sound."""
    if not made or not Path(made).is_file():
        return
    x, y = HL.read_sound(made), take.done
    n = min(len(x), len(y))
    a, b = x[:n].astype(np.float64).ravel(), y[:n].astype(np.float64).ravel()
    alike = float(a @ b) / max(1e-12, float(np.sqrt((a @ a) * (b @ b))))
    if abs(len(x) - len(y)) > take.rate // 10 or alike < .98:
        raise SystemExit(f"the sound script lays another sound now than the film was finished with ({Path(made).name}): run it again, then the finish")


def asked(take, item):
    """The parts of the take that are this item's sound."""
    names = [c[0] for c in take.cues]
    if item.get("lines"):
        lines, others = set(item["lines"]), set(item.get("others") or ())
        return [p for p in take.parts if lines & set(p[2]) and (p[3] < 0 or names[p[3]] not in others)]
    first = item.get("begins", item["hits"][0])
    near = [(abs(at - first), lines) for name, at, lines in take.cues if name == item["name"] and at <= first + .3]
    if not near:
        return []
    lines = min(near)[1]
    return [p for p in take.parts if p[2][-len(lines):] == lines and 0 <= p[3] and names[p[3]] == item["name"]]


def laid(parts, a, z):
    """What these parts are together, from sample a to sample z."""
    out = np.zeros((z - a, 2), np.float32)
    for i, s, *_ in parts:
        lo, hi = max(a, i), min(z, i + len(s))
        if hi > lo:
            out[lo - a:hi - a] += s[lo - i:hi - i]
    return out


def measure(take, item, room, weights):
    """The numbers of one item: see the top of the file."""
    parts, rate, w = asked(take, item), take.rate, take.done
    if not parts:
        return None
    n, hop = int(HL.WINDOW_S * rate), int(HL.HOP_S * rate)
    lo, hi = max(0, min(p[0] for p in parts)), min(len(w), max(p[0] + len(p[1]) for p in parts))
    own = laid(parts, lo, hi)
    power = float((own.astype(np.float64) ** 2).sum())
    gain = float((own.astype(np.float64) * w[lo:hi]).sum()) / power if power > 0 else 0.0
    if not .05 < gain < 20:                                       # turned round, moved, or not in the mix at all
        return None
    if item.get("inside"):                                        # how far it goes from what it was, at its farthest until just after the row
        t = item["hits"][0]
        a, z = max(0, int((t - 1) * rate)), min(len(w), int((max(item["end"], t) + 1) * rate))
        at = np.arange(0, z - a - n, hop)
        level, mid = (HL.bands(laid(parts, a, z), rate, at) * weights["phone"]).sum(1), (a + at + n / 2) / rate
        was, now, k = level[mid < t - .05], level[mid > t + .05], int(.3 / HL.HOP_S)
        if len(was) < 2 or len(now) < k:
            return None
        smooth = 10 * np.log10(np.maximum(np.convolve(now, np.ones(k) / k, "valid"), 1e-14) / max(float(was.mean()), 1e-14))
        return {"change": round(float(smooth[np.abs(smooth).argmax()]), 1), "at": round(t, 2)}
    r, best = int(ROUND_S / HL.HOP_S), None
    long = len(item["hits"]) == 1 and item.get("end", 0) - item["hits"][0] > LONG_S
    for t in item["hits"]:
        a, z = max(0, int((t - .75) * rate)), min(len(w), int((max(t + 1.0, item["end"] + .1) if long else t + 1.0) * rate) + n)
        s = laid(parts, a, z) * gain
        at = np.arange(0, z - a - n, hop)
        if not len(at) or not s.any():
            continue
        h, b = HL.bands(s, rate, at), HL.bands(w[a:z] - s, rate, at)
        mid = (a + at + n / 2) / rate
        level = (h * weights["phone"]).sum(1)
        before, hit, after = level[(mid > t - .5) & (mid < t - .08)], (mid > t - .05) & (mid < t + HIT_S), level[(mid > t + .25) & (mid < t + .75)]
        ends = bool(len(before) and len(after) and before.mean() > 1e-9 and before.mean() > after.mean() * 10 ** (END_DB / 10)
                    and level[hit].max(initial=0) < 2 * before.max())

        def stands(k):
            """How the sound stands in window k over the rest of the same moment."""
            out = {"at": round(float(mid[k]), 2)}
            rest = b[max(0, k - r):k + r + 1].mean(0)
            for name, g in weights.items():
                x, y = h[k] * g, rest * g + (room[name] if name in room else 0)
                whole = max(float(y.sum()), 1e-14)
                q = x / (y + whole * 10 ** (-HL.FLOOR_DB / 10))
                j = int(q.argmax())
                out[name] = round(float(10 * np.log10(max(float(x.sum()), 1e-14) / whole)), 1)
                out[name + "_band"] = round(float(10 * np.log10(max(float(q[j]), 1e-9))), 1)
                if name == "phone":
                    out["hz"], out["rest"] = round(float(HL.CENTRES[j])), float((rest * g).sum())
            return out
        if ends:
            got = {**stands(int(np.flatnonzero((mid > t - .5) & (mid < t - .08))[before.argmax()])), "ends": True}
        elif long:
            span = np.flatnonzero((mid > t - .05) & (mid < max(t + HIT_S, item["end"])))
            step, top = int(STRETCH_S / HL.HOP_S), level[span].max()
            loud = [k for k in (c[level[c].argmax()] for c in (span[i:i + step] for i in range(0, len(span), step))) if level[k] >= top * .05]
            heard = sorted((stands(int(k)) for k in loud), key=lambda q: (q["phone"], q["phone_band"]), reverse=True)
            got = max([heard[len(heard) // 4], stands(int(np.flatnonzero(hit)[level[hit].argmax()]))], key=lambda q: (q["phone"], q["phone_band"]))
        else:
            got = stands(int(np.flatnonzero(hit)[level[hit].argmax()])) if hit.any() else None
        if got and (best is None or (got["phone"], got["phone_band"]) > (best["phone"], best["phone_band"])):
            best = got
    if best and HL.word({**best, "by": "itself"}) in ("lost", "faint"):               # what covers it: worth a word only where one has to mend
        mine, k, over = {id(p) for p in parts}, int((best["at"] - HL.WINDOW_S) * rate), {}
        for p in take.parts:
            if id(p) not in mine and p[0] < k + 2 * n and p[0] + len(p[1]) > k and p[3] >= 0:
                over.setdefault(take.cues[p[3]][0], []).append(p)
        loud = {name: float((HL.bands(laid(ps, k, k + 2 * n), rate, [0, n // 2, n]) * weights["phone"]).sum()) for name, ps in over.items()} if k >= 0 else {}
        if loud:
            best["under"] = max(loud, key=loud.get)
        if room["phone"].sum() > best.pop("rest"):
            best["under"] = "the room"
    if best:
        best.pop("rest", None)
    return best


def main():
    if len(sys.argv) > 1:                                         # (its question comes on its input, never as an argument)
        return print(__doc__)
    began, want = time.time(), json.load(sys.stdin)
    keep, sys.stdout = sys.stdout, sys.stderr                     # what the script prints is not the answer
    try:
        take = Take(want["script"]).run(want["sound"], want["audio"])
    finally:
        sys.stdout = keep
    same(take, want.get("made"))
    weights = {k: 10 ** (v / 10) for k, v in HL.WEIGHTS.items()}
    n = int(HL.WINDOW_S * take.rate)
    film = HL.bands(take.done, take.rate, np.arange(0, len(take.done) - n, 4 * n))
    # the room's noise: as much in every third of an octave, as an ear hears it
    room = {"phone": (film * weights["phone"]).sum(1).mean() * 10 ** (-ROOM_DB / 10) * weights["phone"] / weights["phone"].sum()}
    out = {}
    for item in want["items"]:
        out[item["id"]] = measure(take, item, room, weights)
    print(json.dumps({"items": out, "seconds": round(time.time() - began)}))


if __name__ == "__main__":
    main()
