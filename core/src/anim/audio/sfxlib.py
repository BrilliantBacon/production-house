"""sfxlib: tiny procedural sound-design kit for the animation scenes (numpy + scipy, no samples, 100% ours).

Usage pattern (one script per scene, times copied from the scene's timing sheet):
    from sfxlib import Mix
    m = Mix(dur=10.0)
    m.rain(pan=0.3)                          # ambience bed, a little to the right
    m.whoosh(1.20, 0.40, 500, 1600, pan=-0.6)  # at 1.20 s, 0.40 s long, sweeping 500→1600 Hz, panned left
    m.write("out/scene.wav")
A blow that must keep its body in the finished film: m.rounded(lambda: m.thwack(3.2)); a sound that must be over at a second:
m.over_by(3.0, 3.1, lambda: m.whoosh(...)).
A film with quiet beds: m.points() once before m.write(...), or the finish's limiter pulls every hit down.
Then finish with src/video/finish.sh (loudness to -14 LUFS). Verify timing by eye: ffmpeg showwavespic / showspectrumpic.
Everything is seeded, so a scene's soundtrack renders identically every time (like the animation).

In a content piece folder: copy src/anim/audio/sound_template.py to <piece>/sound.py. Its first lines find this folder
from anywhere in the repo, so `from sfxlib import ...` works; piece_duration() reads the length from the piece header
and piece_wav() gives <piece>/renders/sound.wav.

The character's own sounds, without words (voice_mode own_sounds): Mix(dur, voice=brand_voice(__file__)), then one of its calls:
m.utter(at, "hum", "a short, surprised hum"). A call is a sung vowel or a rolled one, made here from a few numbers. The numbers
are the kit's: the voice's in the kit card ("voice_synth": {...}), its calls in the kit's sound folder (calls.json), so every
piece of a brand has the same voice. The moods here are for any character.
"""
import glob
import hashlib
import json
import os
import re
import sys
import wave
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "common"))
import ownpython  # noqa: E402,F401  (first: the house's own Python, which has these two. A film's sound script is started by hand, too)
sys.path.pop(0)
import numpy as np  # noqa: E402
from scipy.signal import butter, sosfilt  # noqa: E402

SR = 48000
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))   # the repo


def _t(d):
    return np.arange(int(SR * d)) / SR


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lowp(x, f):
    return sosfilt(butter(2, f, btype="low", fs=SR, output="sos"), x)


def env(n, a, r):
    """Linear attack/release envelope over n samples (a, r in seconds)."""
    e = np.ones(n)
    na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def _keys(keys, n):
    """n samples of a smooth curve through (fraction of the length 0..1, value) keys, eased like the scenes' kf()."""
    ks = sorted(keys)
    ts, vs = np.array([k[0] for k in ks], float), np.array([k[1] for k in ks], float)
    if len(ks) == 1:
        return np.full(n, vs[0])
    x = np.linspace(0, 1, n)
    i = np.clip(np.searchsorted(ts, x, side="right") - 1, 0, len(ts) - 2)
    u = np.clip((x - ts[i]) / np.maximum(ts[i + 1] - ts[i], 1e-9), 0, 1)
    return vs[i] + (vs[i + 1] - vs[i]) * u * u * (3 - 2 * u)


# ---------- the character's voice: synthesized calls, no words ----------
# A call is a sung vowel: harmonics of a gliding pitch, each shaped by the formants of a moving vowel, plus breath noise.
# VOWELS: (centre Hz, bandwidth Hz, level) of F1-F3 for a human-size tract; the brand's formant_scale moves them up.
VOWELS = {
    "m":  ((250, 80, 1.0), (1150, 200, .12), (2400, 300, .06)),   # closed mouth: the nasal murmur a call starts with
    "i":  ((270, 70, 1.0), (2290, 120, .5), (3010, 160, .35)),     # "ee"
    "e":  ((530, 80, 1.0), (1840, 110, .55), (2480, 160, .3)),     # "eh"
    "ae": ((660, 90, 1.0), (1720, 110, .55), (2410, 160, .3)),     # "a" as in "hat"
    "a":  ((730, 100, 1.0), (1090, 110, .6), (2440, 160, .25)),    # "ah"
    "o":  ((570, 90, 1.0), (840, 100, .5), (2410, 170, .15)),      # "aw"
    "u":  ((300, 80, 1.0), (870, 100, .35), (2240, 170, .1)),      # "oo"
}
# The calls are the kit's (sound/calls.json): {name: {"d": length (s), "pitch": keys (fraction of d, × the brand's base pitch),
# "vowels": keys (fraction, vowel), "amp": keys (fraction, level), "breath": × the brand's breath, "trill": depth of a rolled
# "rr" (0 = none), "words": the words a voice row may use for it, "moods": {mood: {"pitch": keys, "vowels": keys}}: what a mood
# changes in this call's own shape}}.
# Moods: words a storyboard voice row uses ("[a short, surprised hum]"). Applied in the order written. d, pitch_x, gain,
# breath, vib, trill_x multiply; lift (added to the last pitch key) and rough (growl, 0-1) add; pitch and vowels
# replace the keys.
MOODS = {
    "short":     {"d": .65},
    "long":      {"d": 1.5},
    "soft":      {"gain": .6, "breath": 1.4},
    "happy":     {"pitch_x": 1.12, "lift": .22, "breath": .8},
    "surprised": {"d": .8, "gain": 1.1},
    "annoyed":   {"pitch_x": .85, "d": .85, "rough": .35, "trill_x": 1.05},
    "sad":       {"pitch_x": .95, "d": 1.35, "breath": 1.8, "vib": 2.2, "gain": .85},
    "sleepy":    {"pitch_x": .85, "d": .9, "gain": .6, "breath": 2.0},
    "curious":   {"lift": .35, "d": .9},
    "demanding": {"d": 1.3, "gain": 1.15, "rough": .12},
}
MOOD_SYNONYMS = {"grumpy": "annoyed", "excited": "happy", "shocked": "surprised", "hungry": "demanding",
                 "tired": "sleepy", "quiet": "soft", "questioning": "curious", "quick": "short"}
FILLER = {"a", "an", "the", "and", "very"}
MOOD_OPS = {"multiply": {"d", "pitch_x", "gain", "breath", "vib", "trill_x"}, "add": {"lift", "rough"},
            "replace": {"pitch", "vowels"}}


def call_plan(voice, kind, mood="", d=None, pitch=1.0):
    """The settings of one of the voice's calls, changed by each mood word in turn, with the brand's voice numbers.
    mood: words such as "happy surprised"; a storyboard voice row works as it is ("a short, surprised hum").
    d (s) and pitch (× the brand's base pitch) override the length and shift the whole call.
    A brand can add or retune mood words in its voice block ("moods": {"smug": {"pitch_x": 0.9}}): no engine change."""
    calls = voice.get("calls") or {}
    if kind not in calls:
        raise ValueError(f'call "{kind}": ' + (f'use {", ".join(calls)}' if calls else "this voice has no calls yet (calls.json in the kit's sound folder)"))
    call = calls[kind]
    moods = {**MOODS, **(voice.get("moods") or {})}
    p = dict({"breath": 1.0, "trill": 0.0}, **call, pitch_x=1.0, lift=0.0, gain=1.0, vib=1.0, trill_x=1.0, rough=float(voice.get("rough", 0.0)))
    p["words"] = []
    for w in re.findall(r"[a-z]+", mood.lower()):
        w = MOOD_SYNONYMS.get(w, w) if w not in moods else w
        if w in FILLER or w == kind or w in (call.get("words") or ()):
            continue
        if w not in moods:
            raise ValueError(f'mood word "{w}": use {", ".join(moods)} (or {", ".join(MOOD_SYNONYMS)})')
        p["words"].append(w)
        for op, val in {**moods[w], **((call.get("moods") or {}).get(w) or {})}.items():
            if op in MOOD_OPS["replace"]:
                p[op] = [tuple(k) for k in val]                  # (fraction, value) keys; JSON gives lists
            elif op in MOOD_OPS["add"]:
                p[op] += float(val)
            elif op in MOOD_OPS["multiply"]:
                p[op] *= float(val)
            else:
                raise ValueError(f'mood "{w}": "{op}" is not a mood setting (use {", ".join(sorted(set().union(*MOOD_OPS.values())))})')
    bad = [v for _, v in p["vowels"] if v not in VOWELS]
    if bad:
        raise ValueError(f'vowel "{bad[0]}": use {", ".join(VOWELS)}')
    if d is not None:
        p["d"] = float(d)
    keys = sorted(tuple(k) for k in p["pitch"])
    p["pitch"] = keys[:-1] + [(keys[-1][0], keys[-1][1] + p["lift"])]
    p["f0_hz"] = float(voice["f0_hz"]) * pitch * p["pitch_x"]
    return p


def voice_call(voice, kind, mood="", d=None, pitch=1.0):
    """One synthesized call: (mono signal, peak 1 × the mood's gain; its planned pitch in Hz per sample).
    voice: the brand's "synth" block (brand_voice()): f0_hz (base pitch), formant_scale (a small cartoon tract moves
    the vowels up), tilt (how fast the harmonics fall off), breath, vibrato [depth, Hz], trill_hz (a rolled call's rate,
    20-30 Hz), rough (growl), and its calls. The noise is seeded by the call itself (its kind, mood words, length and pitch), so the
    same call sounds the same in every piece."""
    p = call_plan(voice, kind, mood, d, pitch)
    rng = np.random.default_rng(zlib.crc32(f"{kind}|{' '.join(p['words'])}|{p['d']}|{pitch}".encode()))
    n, t = int(SR * p["d"]), _t(p["d"])
    f0 = p["f0_hz"] * _keys(p["pitch"], n)                       # the planned glide
    depth, rate = voice.get("vibrato", (0.0, 5.0))
    vib = 1 + depth * p["vib"] * np.sin(2 * np.pi * rate * t) * _keys([(0, 0), (.35, 0), (.7, 1), (1, 1)], n)
    jit = lowp(rng.standard_normal(n), 30)                       # a little pitch wobble, more when rough
    f = f0 * vib * (1 + jit * (.003 + .02 * p["rough"]) / max(1e-9, float(np.std(jit))))
    ph = 2 * np.pi * np.cumsum(f) / SR
    sc, tilt = float(voice.get("formant_scale", 1.0)), float(voice.get("tilt", 1.0))
    # [formant][centre, bandwidth, level] per sample; at a small character's high pitch the bandwidths are wider (× 1.6)
    form = [[_keys([(k, VOWELS[v][j][q] * (sc if q == 0 else 1.6 * sc if q == 1 else 1)) for k, v in p["vowels"]], n)
             for q in range(3)] for j in range(3)]
    sig, top = np.zeros(n), 16000.0
    for k in range(1, int(top // max(1.0, float(f.min()))) + 1):   # harmonics below 16 kHz (no aliasing)
        fk = k * f
        shape = .08 + sum(g / (1 + ((fk - c) / (b / 2)) ** 2) for c, b, g in form)
        sig += k ** -tilt * shape * np.clip((top - fk) / 2000, 0, 1) * np.sin(k * ph + rng.uniform(0, 2 * np.pi))
    if p["rough"]:                                               # growl: half-pitch and 36 Hz flutter
        sig *= 1 - .3 * p["rough"] * (.5 + .5 * np.cos(ph / 2))
        sig *= 1 - .35 * p["rough"] * (.5 + .5 * np.sin(2 * np.pi * 36 * t))
    if p["trill"]:                                               # the rolled "rr": the brand's trill rate, rising a little
        tr = 2 * np.pi * np.cumsum(float(voice.get("trill_hz", 24)) * p["trill_x"] * (1 + .08 * t / p["d"])) / SR
        sig *= (1 - p["trill"]) + p["trill"] * (.5 + .5 * np.cos(tr)) ** 1.5
    amp = _keys(p["amp"], n) * env(n, min(.012, p["d"] / 4), min(.03, p["d"] / 4))
    sig *= amp
    sig /= max(1e-9, float(np.sqrt(np.mean(sig[amp > .05] ** 2))))
    breath = band(rng.standard_normal(n), 1500, 7000)            # breath: strongest at the onset, then under the vowel
    breath *= float(voice.get("breath", .1)) * p["breath"] / max(1e-9, float(np.std(breath)))
    sig += breath * (amp * .6 + 1.5 * _keys([(0, 0), (.03, 1), (.12, .2), (1, 0)], n)) * env(n, .004, .02)
    return sig / max(1e-9, float(np.abs(sig).max())) * p["gain"], f0


class Mix:
    def __init__(self, dur, seed=7, voice=None):
        self.dur, self.n = dur, int(SR * dur)
        self.L, self.R = np.zeros(self.n), np.zeros(self.n)
        self.rng = np.random.default_rng(seed)
        self.voice = voice   # the brand's synthesized voice (brand_voice()), for utter()

    # ---------- placement ----------
    def heard(self, sig, at):
        """(sample, signal): where a signal that begins at `at` seconds lies in the film, and as much of it as the film has: it begins at the
        sample nearest to its second, and what would sound before second 0 or after the end is cut off."""
        i = int(round(at * SR))
        sig, i = (sig[-i:], 0) if i < 0 else (sig, i)
        return i, sig[: max(0, self.n - i)]

    def place(self, sig, at, gain=1.0, pan=0.0):
        """Add a mono signal at `at` seconds; pan −1 left … +1 right (constant power)."""
        i, sig = self.heard(sig, at)
        if not len(sig):
            return
        sig = sig * gain
        th = (pan + 1) * np.pi / 4
        self.L[i : i + len(sig)] += sig * np.cos(th)
        self.R[i : i + len(sig)] += sig * np.sin(th)

    # ---------- generators (return mono arrays) ----------
    def noise_sweep(self, d, f0, f1, q=0.6):
        """Band-passed noise whose centre glides f0 → f1 (20 ms blocks)."""
        n, out, blk = int(SR * d), [], int(SR * 0.02)
        x = self.rng.standard_normal(n)
        for k in range(0, n, blk):
            f = f0 + (f1 - f0) * (k / n)
            out.append(band(x[k : k + blk], f * (1 - q / 2), f * (1 + q / 2)))
        return np.concatenate(out)[:n]

    @staticmethod
    def tone(d, f, harm=(1, 0.5, 0.25), decay=6.0):
        """Decaying harmonic tone (bells, plucks, stings)."""
        t = _t(d)
        return sum(a * np.sin(2 * np.pi * f * (h + 1) * t) for h, a in enumerate(harm)) * np.exp(-decay * t)

    @staticmethod
    def glide(d, f0, f1, vib=0.0, vib_hz=7.0):
        """Sine pitch glide f0 → f1, optional vibrato depth (fraction) — zips, boings, slide whistles."""
        t = _t(d)
        f = np.linspace(f0, f1, len(t)) * (1 + vib * np.sin(2 * np.pi * vib_hz * t))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.005, min(0.04, d / 3))

    # ---------- ready-made effects (place directly) ----------
    def whoosh(self, at, d, f0, f1, gain=0.8, pan=0.0, a=0.25, r=0.2):
        self.place(self.noise_sweep(d, f0, f1) * env(int(SR * d), min(a, d / 2), min(r, d / 2)), at, gain, pan)

    def flick(self, at, gain=0.35, pan=0.0):
        n = int(SR * 0.03)
        self.place(band(self.rng.standard_normal(n), 3000, 8000) * env(n, 0.001, 0.025), at, gain, pan)

    def thwack(self, at, gain=0.8, pan=0.0):
        """Impact: noise crack + low thump."""
        n = int(SR * 0.08)
        crack = band(self.rng.standard_normal(n), 900, 5000) * np.exp(-40 * _t(0.08))
        self.place(crack, at, gain, pan)
        self.place(self.tone(0.25, 110, (1, 0.3), 18), at, gain * 0.9, pan)

    def chime(self, at, notes=(1865, 2349, 2794), step=0.045, gain=0.12, pan=0.0):
        for i, f in enumerate(notes):
            self.place(self.tone(0.35, f, (1, 0.2), 10), at + i * step, gain, pan)

    def sting(self, at, f=196.0, d=0.8, gain=0.5):
        self.place(self.tone(d, f, (1, 0.6, 0.35, 0.2), 3.5), at, gain)

    def pluck(self, at, f, gain=0.25, pan=0.0):
        """Pizzicato-style pluck (sneaking music)."""
        self.place(self.tone(0.18, f, (1, 0.4, 0.15), 22), at, gain, pan)

    def scrub(self, at, d, gain=0.4):
        """Dry brush scrubbing (for brush-wipe transitions)."""
        n = int(SR * d)
        am = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 9 * _t(d)))
        self.place(band(self.rng.standard_normal(n), 700, 3500) * am * env(n, 0.05, 0.15), at, gain)

    def rain(self, gain=0.05, pan=0.0, drops=None, fade=(0.4, 0.4)):
        """Soft rain bed + sparse droplets for the whole duration, the drops spread round the side the rain is on."""
        bed = lowp(self.rng.standard_normal(self.n), 2500) * gain
        for _ in range(drops or int(23 * self.dur)):
            m = int(SR * 0.012)
            d = band(self.rng.standard_normal(m), 2500, 6000) * env(m, 0.001, 0.01)
            self.place(d, self.rng.uniform(0, self.dur - 0.02), self.rng.uniform(0.04, 0.12), self.rng.uniform(1.2 * pan - 0.3, 1.2 * pan + 0.3))
        self.place(bed * env(self.n, *fade), 0, 1.0, pan)

    def iris_open(self, at, d=0.4):
        self.whoosh(at, d, 300, 2500, gain=0.5, a=0.02, r=0.15)

    def iris_close(self, at, d=0.32, pop_at=None):
        self.whoosh(at, d, 2200, 300, gain=0.45, a=0.05, r=0.05)
        if pop_at is not None:
            self.place(self.glide(0.06, 500, 180), pop_at, 0.35)

    # ---------- the character's voice (its own sounds, from the brand's voice: Mix(voice=brand_voice(__file__))) ----------
    def call(self, kind, mood="", d=None, pitch=1.0):
        """One call in the brand's voice, a mono signal; mood words as in MOODS. See voice_call()."""
        if not self.voice:
            raise SystemExit('sfxlib: no voice: use Mix(dur, voice=brand_voice(__file__)); the kit card needs '
                             '"voice_synth": {"f0_hz": ...}')
        return voice_call(self.voice, kind, mood, d, pitch)[0]

    def utter(self, at, kind, mood="", d=None, pitch=1.0, gain=0.4, pan=0.0):
        """One of the character's calls, put into the mix at `at` seconds. mood: e.g. "happy surprised", or the storyboard's
        row as it is: m.utter(3.10, "hum", "a short, surprised hum")."""
        self.place(self.call(kind, mood, d, pitch), at, gain, pan)

    # ---------- a sound that is worked on by itself before it goes into the mix ----------
    def apart(self, lay, work):
        """What `lay()` puts down goes through work(one channel) by itself, and only then into the mix. lay: any calls that lay
        something, of this mix or of a palette on it: m.apart(lambda: s.thump(3.2), work)."""
        keep, (self.L, self.R) = (self.L, self.R), (np.zeros(self.n), np.zeros(self.n))
        try:
            lay()
            one = self.L, self.R
        finally:
            self.L, self.R = keep
        self.L += work(one[0])
        self.R += work(one[1])

    def rounded(self, lay, top=0.45):
        """What `lay()` puts down gets its highest points rounded off at `top`. For a short, hard blow: the finish lifts the whole
        film to its loudness, and its limiter pulls such a blow down as a whole, by 3 to 4 dB, for the sake of a few points that
        stand out. Rounded before, it keeps its body (hitcheck.py says which hits the finish pulls down)."""
        self.apart(lay, lambda x: x / (1 + (x / top) ** 4) ** 0.25)

    def points(self, share=0.54):
        """The highest points of the WHOLE mix rounded off, by the same curve: once, when the beds and the hits are laid down and before
        `write` (a bell, or another pure tone, comes after it). The quieter a film's beds are, the more the finish lifts it, and the deeper
        its limiter then pulls every hit down for the sake of a few points. share: where the rounding begins, a part of the highest point;
        what lies far under it stays as it is."""
        top = share * max(1e-9, np.abs(self.L).max(), np.abs(self.R).max())
        self.L, self.R = (x / (1 + (x / top) ** 4) ** 0.25 for x in (self.L, self.R))

    def over_by(self, a, z, lay):
        """What `lay()` puts down dies away between the seconds a and z, and is gone from z on: a foghorn that has to be
        silent before somebody speaks, a drill that stops before the word it would cover."""
        i, j = min(self.n, max(0, int(a * SR))), min(self.n, max(0, int(z * SR)))
        fall = np.concatenate([np.ones(i), np.linspace(1, 0, j - i) ** 2, np.zeros(self.n - j)])
        self.apart(lay, lambda x: x * fall)

    # ---------- output ----------
    def write(self, path, peak_db=-1.0):
        mix = np.stack([self.L, self.R], axis=1)
        mix /= max(1e-9, np.abs(mix).max()) / (10 ** (peak_db / 20))
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(np.rint(mix * 32767).astype("<i2").tobytes())       # (the nearest step; cut, every number would lean towards silence)
        print("wrote", path)
        note_soundtrack(path)


# ---------- content pieces ----------
def json_header(path):
    """The first ```json block of a Markdown file (a piece.md, a brand.md, ...), parsed."""
    m = re.search(r"^```json[ \t]*\r?\n(.*?)\r?\n```", open(path, encoding="utf-8").read(), re.S | re.M)
    if not m:
        raise SystemExit(f"{path}: no ```json header block")
    return json.loads(m.group(1))


def piece_header(script):
    """The piece.md header (its first ```json block) of the piece folder that holds `script` (e.g. __file__)."""
    return json_header(os.path.join(os.path.dirname(os.path.abspath(script)), "piece.md"))


def kit_card(script):
    """The kit card of the piece that holds `script`: the kit the piece uses ("uses": {"kit": ...} of its header), else the brand's
    kit for the seasons without an order page ("render": {"brand": ...}; components/kits/<kit>/kit.md)."""
    h = piece_header(script)
    brand, named = h["render"]["brand"], str((h.get("uses") or {}).get("kit") or "").split("@")[0]
    cards = [json_header(c) for c in sorted(glob.glob(os.path.join(ROOT, "components", "kits", "*", "kit.md")))]
    kits = [k for k in cards if (k.get("id") == named if named else k.get("brand") == brand and k.get("for_seasons_without_an_order"))]
    if len(kits) != 1:
        raise SystemExit(f"no kit card for this piece ({named or 'the brand ' + brand}): components/kits/<kit>/kit.md")
    return kits[0]


def kit_sounds(script):
    """The folder of the kit's sounds, for the piece that holds `script` ("sound" of its kit card): palette.py lies in it.
    sys.path.insert(0, kit_sounds(__file__)); from palette import Palette."""
    card = kit_card(script)
    folder = os.path.join(ROOT, str(card.get("sound") or "-"))
    if not os.path.isfile(os.path.join(folder, "palette.py")):
        raise SystemExit(f'components/kits/{card["id"]}/kit.md: no palette.py in its "sound" folder ({card.get("sound") or "the card names none"})')
    return folder


def brand_voice(script):
    """The brand's synthesized voice for the piece that holds `script`: "voice_synth": {...} in its kit card (kit_card).
    Its calls are the kit's own: calls.json in the kit's sound folder ("sound" of the card).
    One voice per brand (Review rule R4). None if the kit has no synth voice (then utter() stops)."""
    card = kit_card(script)
    synth = card.get("voice_synth")
    if synth is None:
        return None
    if not float(synth.get("f0_hz") or 0) > 0:
        raise SystemExit(f'components/kits/{card["id"]}/kit.md: "voice_synth" needs "f0_hz" (the base pitch)')
    calls = os.path.join(ROOT, str(card.get("sound") or ""), "calls.json")
    if card.get("sound") and os.path.isfile(calls):
        with open(calls, encoding="utf-8") as fh:
            synth = {**synth, "calls": {**json.load(fh), **(synth.get("calls") or {})}}
    return synth


def piece_duration(script):
    """The piece length in seconds, from its header: "render": {"duration_s": ...}. Use it as Mix(dur=...)."""
    return float(piece_header(script)["render"]["duration_s"])


def piece_moments(script):
    """The storyboard's table of moments, as src/prod/moments.py wrote it into the piece folder that holds `script`:
    {"kettle": [2.4, 9.6], "door": {"shut": 141.3}}. The picture reads the same table, so a sound laid at a moment of it
    follows when the storyboard moves. {} when the storyboard has no such table."""
    f = os.path.join(os.path.dirname(os.path.abspath(script)), "moments.json")
    if not os.path.isfile(f):
        return {}
    with open(f, encoding="utf-8") as h:
        return json.load(h)


class Events(list):
    """What touches what in the picture, in its order (src/prod/events.py): [{"t": 61.2, "name": "oar.dip", "shot": "K",
    "on": "lake", "x": 0.2, "foot": …, "way": …, "who": …}]; "x": -1 the left edge of the screen, 1 the right."""

    def all(self, name, **where):
        """Every event of this name, in one shot or of one foot when asked: E.all("step", shot="F"). A name the picture never
        gives stops the script: a sound that is left out without a word is one nobody misses."""
        got = [e for e in self if e["name"] == name]
        if not got:
            raise SystemExit(f'no event "{name}" in the picture: it has {", ".join(sorted({e["name"] for e in self}))} (src/prod/events.py)')
        return [e for e in got if all(e.get(k) == v for k, v in where.items())]

    def one(self, name, near=None, **where):
        """The one event of this name; of several, the one nearest to the second `near`."""
        got = self.all(name, **where)
        if not got or len(got) > 1 and near is None:
            raise SystemExit(f'the event "{name}"{f" ({where})" if where else ""} comes {len(got)} times ({", ".join(format(e["t"], ".2f") for e in got[:6])}): say which one: near=<second>')
        return min(got, key=lambda e: abs(e["t"] - near)) if near is not None else got[0]


def piece_events(script):
    """The picture's events, as src/prod/events.py asked them from the scene of the piece folder that holds `script`:
    E = piece_events(__file__); e = E.one("oar.dip"); s.dip(e["t"], pan=.5 * e.get("x", 0)). A sound laid at an event
    follows when the picture moves. Empty when the scene names none. Stops when the picture has moved since."""
    piece = os.path.dirname(os.path.abspath(script))
    f = os.path.join(piece, "events.json")
    sys.path.insert(0, os.path.join(ROOT, "src", "prod"))
    try:
        import events
        said = events.older(piece, os.path.abspath(os.path.join(piece, "..", "..", "..", "..")))          # content/<season>/<episode>/<piece>
    finally:
        sys.path.pop(0)
    if said:
        raise SystemExit(said)
    if not os.path.isfile(f):
        return Events()
    with open(f, encoding="utf-8") as h:
        return Events(json.load(h))


def note_soundtrack(path):
    """A piece's soundtrack says what made it: <piece>/checks/sound.json, {"wav": its hash, "made_from": {file: hash}}: the
    piece's own files (sound.py, moments.json, events.json, a script it loads) and the kit's (the palette), as they were at this run.
    src/prod/renderrec.py older_sound holds the soundtrack to them: a script, a moment or a palette that changed and was
    not run again is seen. Mix.write calls it; any other .wav leaves nothing."""
    path = os.path.realpath(path)
    piece = os.path.dirname(os.path.dirname(path))
    if os.path.relpath(path, piece) != os.path.join("renders", "sound.wav") or not os.path.isfile(os.path.join(piece, "piece.md")):
        return
    root = os.path.abspath(os.path.join(piece, "..", "..", "..", ".."))                # content/<season>/<episode>/<piece>
    kits = os.path.join(root, "components") + os.sep

    def sha1(f):
        with open(f, "rb") as h:
            return hashlib.sha1(h.read()).hexdigest()[:12]
    loaded = {os.path.realpath(m.__file__) for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
    mine = {os.path.join(piece, n) for n in ("sound.py", "moments.json", "events.json")} | {f for f in loaded if f.startswith((piece + os.sep, kits))}
    made = {os.path.relpath(f, piece if f.startswith(piece + os.sep) else root).replace(os.sep, "/"): sha1(f) for f in mine if os.path.isfile(f)}
    os.makedirs(os.path.join(piece, "checks"), exist_ok=True)
    with open(os.path.join(piece, "checks", "sound.json"), "w", encoding="utf-8") as h:
        json.dump({"wav": sha1(path), "made_from": dict(sorted(made.items()))}, h, indent=1)


def piece_wav(script):
    """<piece>/renders/sound.wav for the piece folder that holds `script` (the folder is made if needed)."""
    d = os.path.join(os.path.dirname(os.path.abspath(script)), "renders")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "sound.wav")
