#!/usr/bin/env python3
"""loudness.py: bring a sound file to -14 LUFS with its true peak at or below -2 dBTP, with ONE fixed gain.

usage: python3 src/video/loudness.py <sound in> <sound out.wav>
       finish.sh runs it. It writes a 32-bit float WAV and prints one JSON line (what it measured and did).

How it works (the targets are the format files' loudness.target_lufs and loudness.target_tp_db):
  1. Measure the sound with ffmpeg's ebur128 meter: the same meter as maker check M8.
  2. gain = -14 - measured LUFS. If the true peak after that gain stays at or below the limiter ceiling (-2.5 dBTP),
     apply the gain: that's all.
  3. Otherwise the gain is followed by a true-peak limiter at the ceiling (ffmpeg alimiter run at 4x the sample
     rate), which shaves only the peaks that would go over. The limiter takes a little loudness too, so the gain is
     raised a bit until the result is -14 LUFS (a few measuring passes).
  4. Check what will really be shipped: encode the result to AAC exactly as finish.sh does and measure that. The AAC
     encoder adds 0.2-1.5 dB of true peak, and the amount jumps around with tiny changes in the input (measured on
     a short sound and on a 5-minute loop of it); at a hard hit, or where a broad noise begins all at once,
     it adds up to 7 dB, for some hundredths of a second. If the AAC copy peaks above -2 dBTP:
       - by a hair, and the limiter is at work anyway: its ceiling is lowered by that hair (SOFT dB in all at most), which
         takes it from the highest points alone;
       - else the places where it does are turned down by what is too much there, softly in and out ("dips" in the JSON
         line), and nothing else of the sound is touched;
       - only when a place would need more than DIP_MAX dB, or when there are too many of them, the ceiling is lowered by
         all of it, for the whole sound.
     When the loudness is off by more than 0.05 LU, the gain is adjusted. Then it is encoded again: at most ROUNDS rounds;
     if no round meets both targets, the round with the lowest AAC peak is kept. finish.sh's AAC copy comes out
     sample-identical to this check when the sound and the picture have the same length (tested), so these are the final
     file's numbers.
     The encoder's noise substitution is off (-aac_pns 0): with it on, ffmpeg's AAC encoder sometimes adds a burst of
     up to 6 dB of true peak, and the rounds then lower the ceiling and flatten the whole mix (measured:
     overshoot 2.5-6.0 dB with it on, 0.2-1.1 dB with it off).
  5. Guards. The gain search never asks for more than MAX_EXTRA dB over the plain gain, and the ceiling
     never goes below CEILING_MIN: a mix that needs more is not saved by a limiter. The JSON line gets "warn" (a list
     of plain sentences) when the limiter cuts the loudest peak by more than CUT_WARN dB, when the AAC rounds lowered
     the ceiling by more than 1.5 dB, or when a bound was hit. The program FAILS (exit 1, the reason on stderr) when
     the shipped sound would be outside the format's band (TARGET +/- BAND_LU, true peak above TP_FAIL) or the cut
     is more than CUT_FAIL dB: fix the mix (lower its loudest hits, or raise what lies under them), not this tool.
  The loudness is always moved by one fixed gain over the whole clip (linear): no level riding, no pumping (the places
  of step 4 are told, and are too short for a listener).

Why not ffmpeg loudnorm: its first pass seems to leave out about the last 3 s of the
sound [measured: it reads one sound as -22.51 LUFS, ebur128 reads -22.0, and with 3 s of silence added at the
end loudnorm reads -22.08; the cause is inferred]. On a 10-45 s clip its linear gain misses -14 by 0.3-0.5 LU, and when
the gain would push the peak over -2 dBTP it switches to its dynamic mode (-14.9 LUFS, -1.7 dBTP after AAC).
"""
import json
import math
import os
import subprocess
import sys
import tempfile

TARGET = -14.0     # LUFS of the final (AAC) sound
TP_MAX = -2.0      # dBTP: the final (AAC) sound's true peak stays at or below this
CEILING = -2.5     # dBTP: the limiter's first ceiling (before AAC); lowered when the AAC copy peaks too high at more than a few places
SILENT = -60.0     # LUFS: quieter than this is treated as silence (no gain)
TOL = 0.02         # LU: the gain search stops when the loudness after the limiter is this close to its target
MAX_PASSES = 8     # measuring passes per gain search
ROUNDS = 6         # AAC check rounds at most
SOFT = 0.5         # dB: so much in all the ceiling may go down for the encoder's sake; what is more is turned down at its place
DIP_MAX = 9.0      # dB: a place where the encoder adds too much is turned down by this at most (it takes back what the encoder adds:
                   # up to 7 dB in the first moment of a gust; no setting of the encoder is free of it)
DIP_PART = 0.02    # of the sound: when the places together are longer than this (and than DIP_S), the ceiling goes down instead
DIP_S = 0.5        # s
DIP_SIDE, DIP_RAMP = 0.02, 0.03   # s: a dip lies this far round its place, and comes and goes this softly
LU_TOL = 0.05      # LU: the AAC copy's loudness must be this close to TARGET
MAX_EXTRA = 12.0   # dB: the most gain the search may add over the plain gain (TARGET - measured) to feed the limiter
CEILING_MIN = -6.0  # dBTP: the AAC rounds never lower the limiter's ceiling below this
CUT_WARN = 6.0     # dB: a limiter cut of the loudest peak above this gets a warning (the brand: about 6 or less)
CUT_FAIL = 15.0    # dB: above this the program fails: the mix is flattened
BAND_LU = 1.0      # LU: the shipped sound must be within TARGET +/- this (the formats' band: -15 to -13 LUFS)
TP_FAIL = -1.0     # dBTP: the shipped sound's true peak must not be above this (the formats' limit)
# The AAC settings of finish.sh. Keep the two in step, or this check stops predicting the final file.
AAC = ["-c:a", "aac", "-b:a", "192k", "-aac_pns", "0", "-ar", "48000", "-ac", "2"]
# Every reading is made on the sound as the final file gets it: stereo, 48 kHz (a mono sound is spread over both
# channels by ffmpeg's default mix, so its loudness stays the same).
BASE = "aformat=channel_layouts=stereo,aresample=48000"
# The meter says a line for each whole tenth of a second and none for what lies after the last one: a loud hit there would be heard by nobody. So two
# tenths of silence stand behind the sound while it is measured, as they do when it is played. They are always two lines more, and only the true
# peak is read from those.
AFTER, AFTER_LINES = "apad=pad_dur=0.2", 2


def ffmpeg(args, what):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "error", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"loudness.py: ffmpeg could not {what}: {r.stderr.strip()}")
    return r.stdout


def readings(path, chain=None):
    """What the meter says of the first sound stream of path, after the filter chain (if any): (integrated LUFS, true peak dBTP, [the
    momentary loudness every 100 ms]), with all the decimals it gives. One reader for the program that sets a sound's loudness and for the one that
    checks it (vcheck.py): the two can never read one file differently. The true peak is that of the whole sound, its last moment too (AFTER); the
    loudness is what the sound itself has, without the silence behind it. Raises ValueError when there is nothing to read."""
    af = ",".join(x for x in (BASE, chain, AFTER, "ebur128=metadata=1:peak=true,ametadata=mode=print:file=-") if x)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "error", "-i", str(path), "-map", "0:a:0", "-af", af, "-f", "null", "-"], capture_output=True, text=True)
    got = {"I": [], "M": [], "true_peak": []}
    for line in r.stdout.splitlines() if not r.returncode else ():
        key, _, value = line.partition("=")
        if key.startswith("lavfi.r128.") and key[11:] in got:
            got[key[11:]].append(float(value))
    loud, moments = got["I"][:-AFTER_LINES], got["M"][:-AFTER_LINES]
    if r.returncode or not loud or not got["true_peak"]:
        raise ValueError(f"no loudness could be measured (no sound stream?){': ' + r.stderr.strip().splitlines()[-1] if r.stderr.strip() else ''}")
    peak = got["true_peak"][-1]
    return loud[-1], (20 * math.log10(peak) if peak > 0 else -99.0), moments


def measure(path, chain=None):
    """(integrated LUFS, true peak dBTP) of the first sound stream of path, after the filter chain (if any)."""
    try:
        return readings(path, chain)[:2]
    except ValueError as e:
        sys.exit(f"loudness.py: {path}: {e}")


def gain_and_limit(gain_db, ceiling):
    """gain_db of gain, then a true-peak limiter at ceiling (dBTP): alimiter at 192 kHz (4x oversampling), 5 ms
    look-ahead, 50 ms release, no make-up gain, its delay removed. The limiter always works near 0 dBFS, so any
    input level is fine."""
    return (f"volume={gain_db:.3f}dB,aresample=192000,"
            f"alimiter=limit={10 ** (ceiling / 20):.6f}:attack=5:release=50:level=disabled:latency=1,"
            "aresample=48000")


def places(path, limit):
    """[[from s, to s, dB over the limit]] where a sound's true peak goes over limit (dBTP): in steps of 10 ms, those less than .1 s
    apart as one. It hears what readings() hears: a sound that is cut off loud has a peak just behind its last sample."""
    af = (f"{BASE},{AFTER},aresample=192000,aformat=sample_fmts=fltp,asetnsamples=n=1920:p=0,astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=Peak_level,"
          "ametadata=mode=print:key=lavfi.astats.Overall.Peak_level:file=-")
    out, n = [], -1
    for line in ffmpeg(["-i", path, "-map", "0:a:0", "-af", af, "-f", "null", "-"], f"look for the peaks of {path}").splitlines():
        if line.startswith("frame:"):
            n += 1
        elif line.startswith("lavfi.astats.Overall.Peak_level="):
            top = float(line.split("=", 1)[1].replace("-inf", "-99"))
            if top > limit:
                if out and n / 100 - out[-1][1] < .1:
                    out[-1][1:] = [(n + 1) / 100, max(out[-1][2], top - limit)]
                else:
                    out.append([n / 100, (n + 1) / 100, top - limit])
    return out


def turned_down(dips, more):
    """The places that are turned down already, and those of this round: one that lies at an old one makes that one deeper.
    Several at the same old one make it deeper once, by the most that is too much there; and old ones that a new one joins are
    one place from then on, as deep as the deeper of them."""
    out = [[*d, None] for d in dips]          # from s, to s, dB of the rounds before, and the most that is still too much there
    for a, b, over in more:
        at = [d for d in out if a < d[1] + DIP_SIDE + DIP_RAMP and b > d[0] - DIP_SIDE - DIP_RAMP]
        out = [d for d in out if not any(d is x for x in at)]
        out.append([min([a, *(d[0] for d in at)]), max([b, *(d[1] for d in at)]), max([0.0, *(d[2] for d in at)]),
                    max([over, *(d[3] for d in at if d[3] is not None)])])
    return sorted([a, b, was if now is None else was + now + .1] for a, b, was, now in out)


def dipped(chain, dips):
    """The chain, and after it each place turned down by its dB, softly in and out."""
    if not dips:
        return chain
    side = DIP_SIDE + DIP_RAMP
    each = "*".join(f"pow(10,-{db / 20:.5f}*clip(min(t-{a - side:.3f},{b + side:.3f}-t)/{DIP_RAMP},0,1))" for a, b, db in dips)
    return f"{chain},asetnsamples=n=64:p=0,volume=volume='{each}':eval=frame,asetnsamples=n=1024:p=0"


def plan(src, i0, p0, target, ceiling):
    """The filter chain that brings src to target LUFS with its true peak at most ceiling. Returns (chain, report); "gain" is the
    gain as the chain has it, for what is decided with it, and "gain_db" the same as it is told."""
    rep = {"limiter": False, "passes": 0}
    top = TARGET - i0 + MAX_EXTRA           # the bound of every round: more gain than this only flattens the mix
    g = min(target - i0, top)
    if p0 + g <= ceiling:
        rep.update(gain=g, gain_db=round(g, 2))
        return f"{BASE},volume={g:.3f}dB", rep

    # The limiter takes some loudness away, so more gain is needed. loud(gain) = the loudness after gain + limiter;
    # find the gain where it is the target (secant steps; usually 3-4 measuring passes).
    def loud(gain):
        rep["passes"] += 1
        return measure(src, gain_and_limit(gain, ceiling))[0]

    g0, i0_ = g, loud(g)
    g1 = min(g0 + (target - i0_), top)
    i1 = loud(g1)
    while abs(target - i1) > TOL and rep["passes"] < MAX_PASSES and not (g1 >= top and i1 < target):
        slope = (i1 - i0_) / (g1 - g0) if g1 != g0 else 1.0
        slope = min(max(slope, 0.05), 1.0)
        g0, i0_, g1 = g1, i1, min(g1 + (target - i1) / slope, top)
        i1 = loud(g1)
    if g1 >= top and i1 < target - TOL:
        rep["bound"] = True                 # the limiter eats more than MAX_EXTRA dB: the target was not reached
    rep.update(gain=g1, gain_db=round(g1, 2), limiter=True)
    return f"{BASE},{gain_and_limit(g1, ceiling)}", rep


def judged(p0, gain, p, ceiling, bound, ai, ap):
    """What is to be said of the finished sound: (how much the limiter took off the loudest peak, or None without a limiter; the warnings; the
    reasons to refuse it). p0, p: the true peak before and after; gain: the gain itself, or None without a limiter; ai, ap: the loudness and
    the true peak as shipped. Every number is held against its limit as it was measured, and rounded only where it is told."""
    def told(value, limit, decimals):                       # with the decimals that tell it from the limit it broke
        return next(s for s in (f"{value:.{d}f}" for d in (*range(decimals, 9), 17)) if float(s) != limit)
    warn, fail, cut = [], [], None if gain is None else p0 + gain - p
    if cut is not None and cut > CUT_FAIL:
        fail.append(f"the limiter would cut the loudest peak by {told(cut, CUT_FAIL, 1)} dB (more than {CUT_FAIL:g}): the mix is flattened")
    elif cut is not None and cut > CUT_WARN:
        warn.append(f"the limiter cuts the loudest peak by {told(cut, CUT_WARN, 1)} dB (the brand asks for about {CUT_WARN:g} or less): "
                    "lower the loudest hits in the mix, or raise what lies under them")
    if CEILING - ceiling > 1.5:
        warn.append(f"the AAC rounds lowered the limiter's ceiling by {CEILING - ceiling:.1f} dB (to {ceiling:.1f} dBTP): "
                    "part of the peak cut is the encoder's, not the mix's")
    if bound:
        warn.append(f"the gain search stopped at its bound ({MAX_EXTRA:g} dB over the plain gain)")
    if abs(ai - TARGET) > BAND_LU:
        fail.append(f"the shipped sound would be {told(ai, TARGET - BAND_LU if ai < TARGET else TARGET + BAND_LU, 2)} LUFS, outside {TARGET - BAND_LU:g} to {TARGET + BAND_LU:g}")
    if ap > TP_FAIL:
        fail.append(f"the shipped sound's true peak would be {told(ap, TP_FAIL, 2)} dBTP, above {TP_FAIL:g}")
    return cut, warn, fail


def seconds(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout or 0)


def main():
    if {"-h", "--help"} & set(sys.argv[1:]):
        return print(__doc__)
    if len(sys.argv) != 3:
        sys.exit("usage: python3 src/video/loudness.py <sound in> <sound out.wav>")
    src, out = sys.argv[1:]
    i0, p0 = measure(src)
    head = {"in_lufs": round(i0, 2), "in_tp_db": round(p0, 2)}
    if i0 < SILENT:
        ffmpeg(["-y", "-i", src, "-map", "0:a:0", "-af", BASE, "-c:a", "pcm_f32le", out], "write the sound")
        print(json.dumps({**head, "limiter": False, "gain_db": 0.0, "note": "silent: no gain"}))
        return
    target, ceiling, dips, plans = TARGET, CEILING, [], {}
    tried = []   # (chain, report, AAC lufs, AAC true peak, ceiling, dips) of every round
    with tempfile.TemporaryDirectory() as tmp:
        check = os.path.join(tmp, "check.m4a")
        for rnd in range(1, ROUNDS + 1):
            if (target, ceiling) not in plans:
                plans[target, ceiling] = plan(src, i0, p0, target, ceiling)
            chain, rep = plans[target, ceiling]
            chain = dipped(chain, dips)
            ffmpeg(["-y", "-i", src, "-map", "0:a:0", "-af", chain, "-c:a", "pcm_f32le", out], "write the sound")
            ffmpeg(["-y", "-i", out, *AAC, check], "encode the AAC check")
            ai, ap = measure(check)
            tried.append((chain, rep, ai, ap, ceiling, dips))
            ok_i, ok_tp = abs(ai - TARGET) <= LU_TOL, ap <= TP_MAX
            if ok_i and ok_tp:
                break
            if not ok_i:
                target += TARGET - ai
            if not ok_tp and rep["limiter"] and not dips and ceiling - (ap - TP_MAX + 0.1) >= CEILING - SOFT:
                ceiling -= ap - TP_MAX + 0.1
            elif not ok_tp:
                more = turned_down(dips, places(check, min(TP_MAX, ap - .02)))
                if max(d[2] for d in more) <= DIP_MAX and sum(d[1] - d[0] for d in more) <= max(DIP_S, DIP_PART * seconds(src)):
                    dips = more
                else:
                    ceiling, dips = max(CEILING_MIN, ceiling - ((ap - TP_MAX) + 0.1)), []
        else:
            # No round met both targets (the AAC peak jumps around): keep the round with the lowest AAC peak among
            # those with the right loudness, and write it again (the same chain gives the same samples).
            good = [t for t in tried if abs(t[2] - TARGET) <= LU_TOL] or tried
            best = min(good, key=lambda t: t[3])
            if best is not tried[-1]:
                ffmpeg(["-y", "-i", src, "-map", "0:a:0", "-af", best[0], "-c:a", "pcm_f32le", out], "write the sound")
            chain, rep, ai, ap, ceiling, dips = best
    i, p = measure(out)
    gain, rep = rep["gain"], {k: v for k, v in rep.items() if k not in ("passes", "gain")}
    bound = rep.pop("bound", False)
    rep = {**head, **rep, "ceiling_db": round(ceiling, 2), "rounds": len(tried),
           "out_lufs": round(i, 2), "out_tp_db": round(p, 2), "aac_lufs": round(ai, 2), "aac_tp_db": round(ap, 2)}
    if dips:             # where the encoder adds too much: [from s, to s, dB]
        rep["dips"] = [[round(a, 2), round(b, 2), round(-db, 1)] for a, b, db in dips]
    cut, warn, fail = judged(p0, gain if rep["limiter"] else None, p, ceiling, bound, ai, ap)
    if cut is not None:  # how much the limiter took off the loudest peak
        rep["peak_cut_db"] = round(cut, 1)
    if warn:
        rep["warn"] = warn
    if fail:
        sys.exit("loudness.py: " + "; ".join(fail) + ". Fix the mix (lower its loudest hits, or raise what lies under "
                 "them); this tool cannot. What it measured: " + json.dumps(rep))
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
