"""hearlib.py: what an ear hears of a sound beside another one, and what is left of it on a phone. Nobody here can listen:
these are the numbers the programs hold a sound to (hitcheck.py: a lot's sounds over their beds, and every hit of a finished
mix; the review of a film, review.py). Shared by functions VP7, VP22 and VP24a.

A sound is taken in windows of 50 ms and in thirds of an octave. Two weightings:
    flat     as it is in the file
    phone    as a phone's small speaker gives it to an ear: next to nothing under 250 Hz, all of it from 700 Hz to 8 kHz
             (PHONE), and an ear at that loudness (the A curve)
A third of an octave counts only as far as an ear can hear it beside the rest: a trace in a band where the other sound has
nothing is not "30 dB over it". So each band of the other sound is taken as at least FLOOR_DB under its
whole.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import ownpython                         # noqa: E402,F401  (first: the house's own Python, which has numpy)
import numpy as np                       # noqa: E402

SOUND_ONLY = "renders/sound-only.m4a"    # a piece's soundtrack finished alone (finish.py --sound-only): it sounds as it will in the film
WINDOW_S, HOP_S = .05, .01
FLOOR_DB = 30.0                          # a band of the bed is heard as at least this far under the whole bed
CENTRES = 1000 * 2.0 ** (np.arange(-10, 13) / 3)                 # 99 Hz to 16 kHz
# what a phone's speaker leaves of each frequency (dB): a small box plays no bass
PHONE = ((80, -34), (100, -30), (125, -26), (160, -22), (200, -18), (250, -14), (315, -9), (400, -5), (500, -2), (630, -1), (800, 0), (8000, 0),
         (10000, -3), (12500, -8), (16000, -15))
NEAR_S = 1.5                             # what plays round a hit is looked for this far away, to both sides
GAP, PEAK_DB = 20, 3.0                   # among hits: the level under which a fifth of the time lies is the gaps' own, and the peaks of a bed of noise, of a room's
#                                          tone stand 2 to 3 dB over that level (wherever no hit strikes)
CLEAR_DB, THERE_DB, BAND_DB = 6.0, 3.0, 12.0       # of a hit in a finished mix, as a phone plays it: see word()
# a sound taken by itself, against the rest of the very same moment: what the whole of it needs, or its best third of an octave alone (an ear hears a
# sound as soon as it stands over the rest in one such band; ten dB more, and it is plainly there)
ITSELF = (("clear", 6.0, 15.0), ("there", 3.0, 10.0), ("faint", 0.0, 5.0))
LOST_DB, LOST_BAND_DB = 1.5, 8.0         # 9 of 10 moments without any hit stay under these two: a bed of noise does as much by itself


def a_curve(f):
    return 20 * np.log10(12194 ** 2 * f ** 4 / ((f ** 2 + 20.6 ** 2) * np.sqrt((f ** 2 + 107.7 ** 2) * (f ** 2 + 737.9 ** 2)) * (f ** 2 + 12194 ** 2))) + 2


WEIGHTS = {"flat": np.zeros(len(CENTRES)),
           "phone": np.interp(np.log2(CENTRES), np.log2([f for f, _ in PHONE]), [d for _, d in PHONE]) + a_curve(CENTRES)}


def bands(x, rate, starts):
    """The power in each third of an octave of the 50 ms windows that begin at `starts` (samples): windows × bands. x: samples,
    or samples × channels (their mean)."""
    x = np.asarray(x, np.float32)
    x = x[:, None] if x.ndim == 1 else x
    n, nf = int(WINDOW_S * rate), 2 * int(WINDOW_S * rate)
    win, freq = np.hanning(n).astype(np.float32), np.fft.rfftfreq(nf, 1 / rate)
    sort = np.array([(freq >= c / 2 ** (1 / 6)) & (freq < c * 2 ** (1 / 6)) for c in CENTRES], np.float32)
    out, starts = np.zeros((len(starts), len(CENTRES)), np.float64), np.asarray(starts, int)
    for a in range(0, len(starts), 1000):
        at = starts[a:a + 1000, None] + np.arange(n)
        for k in range(x.shape[1]):
            out[a:a + 1000] += (np.abs(np.fft.rfft(x[at, k] * win, nf)) ** 2) @ sort.T
    return out / x.shape[1] / ((win ** 2).sum() * nf / 2)


def over(hit, bed, weight):
    """How far a hit stands over a bed (two rows of bands()), weighed: (dB of the whole, dB of its best band, that band in Hz)."""
    g = 10 ** (WEIGHTS[weight] / 10)
    h, b = hit * g, bed * g
    whole = max(float(b.sum()), 1e-14)
    q = h / (b + whole * 10 ** (-FLOOR_DB / 10))
    j = int(q.argmax())
    return 10 * np.log10(max(float(h.sum()), 1e-14) / whole), 10 * np.log10(max(float(q[j]), 1e-9)), round(float(CENTRES[j]))


def lift(db):
    """A sound that stands `db` over a bed lifts what is heard by this much (the two together against the bed)."""
    return 10 * np.log10(1 + 10 ** (db / 10))


def read_sound(path, rate=48000):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "2", "-ar", str(rate), "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, "<f4")
    if not len(x):
        raise ValueError(f"{path}: no sound can be read: {r.stderr.decode()[:160]}")
    return x[: len(x) // 2 * 2].reshape(-1, 2)


class Mix:
    """A finished mix, asked how its hits stand over what plays round them. cues: the seconds of every hit in it."""

    def __init__(self, x, cues, rate=48000):
        n, hop = int(WINDOW_S * rate), int(HOP_S * rate)
        starts = np.arange(0, len(x) - n, hop)
        power = bands(x, rate, starts)
        self.mid, self.cues = (starts + n / 2) / rate, np.array(sorted(cues))
        self.g = {k: power * 10 ** (w / 10) for k, w in WEIGHTS.items()}
        self.s = {k: g.sum(1) for k, g in self.g.items()}
        # what plays round a hit: the loudest window in each 150 ms where no hit has just struck. A peak is held against peaks
        blocks = np.arange(0, max(0, len(starts) - 15), 15)
        self.at = self.mid[blocks + 7] if len(blocks) else np.array([])
        self.free = np.array([not np.any((self.cues > self.mid[b] - .25) & (self.cues < self.mid[b + 14] + .06)) for b in blocks], bool)
        self.top = {k: np.array([s[b:b + 15].max() for b in blocks]) for k, s in self.s.items()}
        self.bands = {k: np.array([g[b:b + 15].max(0) for b in blocks]) for k, g in self.g.items()}

    def stands(self, t, until=None):
        """How the hit at t stands over what plays round it: {"flat", "flat_band", "phone", "phone_band", "hz", "at": the
        second of its loudest 50 ms}, in dB; None when the mix is too short to say. until: the sound may go on to this second (a
        slide, a hiss): then its first moment counts, or the louder quarter of its stretches, whichever is heard better."""
        i0, i1 = np.searchsorted(self.mid, t - .02), np.searchsorted(self.mid, t + .13)
        if i1 <= i0 or not len(self.at):
            return None
        near = np.flatnonzero(self.free & (np.abs(self.at - t) < NEAR_S) & (np.abs(self.at - t) > .15))
        if len(near) >= 5:
            peaks = {k: (float(np.median(self.top[k][near])), np.median(self.bands[k][near], 0)) for k in WEIGHTS}
        else:                            # hits all round it (a step among steps): it stands in the gaps between them (a long one: beside itself)
            end = max(t, min(until or t, float(self.mid[-1])))
            gaps = ((self.mid > t - NEAR_S) & (self.mid < t - .15)) | ((self.mid > end + .15) & (self.mid < end + NEAR_S))
            if gaps.sum() < 20:
                return None
            peaks = {k: tuple(np.percentile(x[k][gaps], GAP, 0) * 10 ** (PEAK_DB / 10) for x in (self.s, self.g)) for k in WEIGHTS}

        def measured(span):
            out = {}
            for k in WEIGHTS:
                a, b = span[k]
                i = a + int(self.s[k][a:b].argmax())
                ref, row = peaks[k]
                q = self.g[k][i] / (row + ref * 10 ** (-FLOOR_DB / 10) + 1e-14)
                j = int(q.argmax())
                out[k] = round(float(10 * np.log10(max(self.s[k][i], 1e-14) / max(ref, 1e-14))), 1)
                out[k + "_band"] = round(float(10 * np.log10(max(q[j], 1e-9))), 1)
                if k == "phone":
                    out["hz"], out["at"] = round(float(CENTRES[j])), round(float(self.mid[i]), 2)
            return out
        said = [measured({k: (i0, i1) for k in WEIGHTS})]
        if until and until - t > .4:
            parts = [(a, min(a + 15, len(self.mid))) for a in range(i0, np.searchsorted(self.mid, until - .1), 15)]
            said.append(measured({k: sorted(parts, key=lambda p: s[p[0]:p[1]].max(), reverse=True)[len(parts) // 4] for k, s in self.s.items()}))
        return max(said, key=lambda q: (q["phone"], q["phone_band"]))


def word(q):
    """What the numbers of Mix.stands, or of alone.py ("by": "itself"), mean on a phone: "clear", "there", "faint" (one has to wait
    for it) or "lost" (what plays round it does as much by itself)."""
    if q.get("by") == "itself":
        return next((w for w, whole, band in ITSELF if q["phone"] >= whole or q["phone_band"] >= band), "lost")
    if q["phone"] >= CLEAR_DB:
        return "clear"
    if q["phone"] >= THERE_DB or q["phone_band"] >= BAND_DB:
        return "there"
    return "lost" if q["phone"] < LOST_DB and q["phone_band"] < LOST_BAND_DB else "faint"
