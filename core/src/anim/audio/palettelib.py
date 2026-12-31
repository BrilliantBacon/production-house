"""palettelib.py: what every series' sound palette is built on (Video production; the sound lot of a build).

A series' palette is its own file, in its kit (the kit card's "sound" folder: palette.py). It holds that series' sounds,
one function per sound at one fixed level. What is the same for every series is here, so no series copies another's
palette to get it:
- PaletteBase: placing a sound in the mix (with the loop wrap), the fixed levels, one video's trims (a hit turned down,
  never up, never a bed), the list of cues that cuecheck.py holds against the storyboard (save_cues), and the gentle
  low-pass every sound ends with;
- small signal helpers (_norm, _soft, _conv, _glide, _bell, _beats, _cut, _loop_bed).

A series' palette:
    from palettelib import PaletteBase, _norm, _soft           # with numpy and sfxlib
    LEVELS = {"thump": .3, "ski_jump": .24, "brook_far": .02}
    class Palette(PaletteBase):
        LEVELS = LEVELS
        BEDS = ("brook_far",)
        CONTACT = {"ski_jump": .2}                         # the swish first, the landing .2 s after the cue
        def thump(self, at, pan=0.0, var=0):
            R = self.rng("thump", var)
            ...
            self._out("thump", _norm(sig), at, pan)

A palette that is older than this file keeps its own copy of these parts, unchanged, so its videos sound as they did.
"""
import zlib

from sfxlib import SR, Mix, _t, band, env, lowp  # noqa: F401  (a palette takes its tools from here; and it sees to the right Python before numpy)

import numpy as np  # noqa: E402


def _norm(x):
    return x / (np.abs(x).max() + 1e-9)


def _soft(x, k=2.0):
    """Round off the sharpest peaks (peak 1), so hits stay even and the final limiter cuts little."""
    return np.tanh(k * _norm(x)) / np.tanh(k)


def _conv(x, h):
    """x convolved with h (FFT), as long as x + h."""
    n = len(x) + len(h) - 1
    N = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(h, N), N)[:n]


def _glide(d, f0, f1, curve=1.0):
    """A sine whose pitch glides f0 -> f1 (curve > 1: it moves late)."""
    tt = _t(d)
    f = f0 + (f1 - f0) * (tt / d) ** curve
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def _bell(d, partials):
    """A struck thing's ring: decaying partials (freq, amp, t60)."""
    tt = _t(d)
    return sum(a * np.exp(-6.9 * tt / t60) * np.sin(2 * np.pi * f * tt) for f, a, t60 in partials)


# ---- more helpers (the sounds above don't use them) ----
def _beats(d, rate, rate_to=None, jitter=0.0, R=None):
    """Event times in [0, d): `rate` a second, gliding to `rate_to` across d; `jitter` = a little unevenness."""
    rate_to = rate if rate_to is None else rate_to
    out, t = [], 0.0
    while t < d - 1e-9:
        out.append(t)
        step = 1.0 / max(.25, rate + (rate_to - rate) * t / max(d, 1e-9))
        if jitter and R is not None:
            step *= max(.5, 1 + R.normal(0, jitter))
        t += step
    return out


def _cut(n, a=.03):
    """The envelope of a sound that is cut off at once, like a drill's: a short start and a hard end (4 ms)."""
    return env(n, a, .004)


def _loop_bed(R, n, filt, xf):
    """n samples of filtered noise whose end flows into its start (a crossfade of xf samples), so that a bed plays round without a seam."""
    pre = SR // 2
    x = filt(R.standard_normal(pre + n + xf))[pre:]
    w = np.linspace(0, 1, xf)
    bed = x[:n].copy()
    bed[:xf] = x[:xf] * np.sqrt(w) + x[n:n + xf] * np.sqrt(1 - w)
    return bed / (np.sqrt(np.mean(bed ** 2)) + 1e-12)        # rms 1


class PaletteBase:
    def __init__(self, mix, loop=True):
        self.m, self.loop = mix, loop
        self.cues = []                     # every cue placed through this palette, (name, seconds): see save_cues()
        self.trims = {}                    # {sound: dB, 0 to -6}: a hit turned down for this one piece (trim())

    LEVELS = {}                            # {sound: the gain of its peak-1 signal in the Mix}: the series' palette sets it
    BEDS = ()                              # the names of the beds (a bed is never trimmed): the series' palette sets it
    CONTACT = {}                           # {sound: seconds from its cue to the moment it touches}: only the sounds with a
    #                                        run-up (a whip: the swish, then the crack); cues.json carries it to cuecheck.py

    def trim(self, name, db):
        """Turn one sound down for this piece, by 0 to 6 dB (never up, never a bed). Call it before the cues."""
        if name not in self.LEVELS:
            raise ValueError(f"trim: the palette has no sound {name!r} (use the name cues.json lists)")
        if name in self.BEDS:
            raise ValueError(f"trim: {name!r} is a bed; its level is the season's (vcheck.py holds it to the first piece's)")
        if not (-6.0 <= float(db) <= 0.0):
            raise ValueError(f"trim: {db} dB; a piece may turn a hit down by at most 6 dB, and never up")
        if self.cues:
            raise ValueError("trim: call it before the first cue (a trim set later would be saved and not heard)")
        self.trims[name] = float(db)

    def _lv(self, name):
        """The level of a sound in this piece: its fixed level, turned down by this piece's trim, if it has one."""
        t = self.trims.get(name)
        return self.LEVELS[name] if not t else self.LEVELS[name] * 10 ** (t / 20)

    # ---------------- placing ----------------
    def rng(self, name, var=0):
        return np.random.default_rng(zlib.crc32(f"{name}|{var}".encode()))

    def put(self, sig, at, gain, pan=0.0, pan_to=None, parts=16):
        """Place a mono signal; with pan_to the pan glides across it. With loop, what starts before 0 or runs past the
        end wraps round (a piece's loop point flows)."""
        m = self.m
        if pan_to is not None:
            n, first = len(sig), int(round(at * SR))
            for i in range(parts):         # (counted in samples from the first one: each part begins where the one before it ends)
                a, b = i * n // parts, (i + 1) * n // parts
                self.put(sig[a:b], (first + a) / SR, gain, pan + (pan_to - pan) * (i + .5) / parts)
            return
        i0 = int(round(at * SR))
        if self.loop and i0 >= m.n:
            i0 %= m.n                      # a start past the end wraps round too
        if i0 < 0:
            if self.loop:
                self.put(sig[:-i0], (m.n + i0) / SR, gain, pan)          # (counted from the last sample: a loop may end between two)
            sig, i0 = sig[-i0:], 0
        head = sig[: max(0, m.n - i0)]
        m.place(head, i0 / SR, gain, pan)
        if self.loop and len(sig) > len(head):
            m.place(sig[len(head):], 0.0, gain, pan)

    def save_cues(self, script, extra=()):
        """Write <piece>/checks/cues.json, the list of cues this palette placed (plus `extra`: (name, seconds) of
        sounds made outside it, or another palette's .cues). src/prod/cuecheck.py holds it against the storyboard's
        sound rows. Call it last in a piece's sound script: s.save_cues(__file__). It changes no sound."""
        import json
        import os
        d = os.path.join(os.path.dirname(os.path.abspath(script)), "checks")
        os.makedirs(d, exist_ok=True)

        def when(t):
            return round(float(t) % self.m.dur if self.loop else float(t), 3)
        cues = [{"at": when(t), "name": n, **({"contact": when(t + self.CONTACT[n])} if n in self.CONTACT else {})}
                for n, t in list(self.cues) + list(extra)]
        cues.sort(key=lambda c: (c["at"], c["name"]))
        with open(os.path.join(d, "cues.json"), "w", encoding="utf-8") as fh:
            json.dump({"dur_s": self.m.dur, "loop": bool(self.loop), "cues": cues,
                       **({"trims": dict(sorted(self.trims.items())), "beds": sorted(self.BEDS)} if self.trims else {})},
                      fh, indent=1)

    def _out(self, name, sig, at, pan, pan_to=None):
        self.cues.append((name, at))
        # every sound ends with a gentle 11 kHz low-pass: the rounded (soft-clipped) hits leave no edge above it, so the
        # AAC encoder adds no true-peak overshoot and the final limiter stays light
        self.put(lowp(lowp(sig, 11000), 11000), at, self._lv(name), pan, pan_to)
