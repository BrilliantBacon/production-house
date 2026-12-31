#!/usr/bin/env python3
"""finish.py: finish one piece: the frames, the soundtrack and the captions become the final video and the textless
master, and the numbers of the final file go into a report (function VP21 mix_master; plan/production/video-production.md).

usage: python3 src/prod/finish.py <content_id | piece folder> [--silent]
       python3 src/prod/finish.py <content_id | piece folder> --sound-only
       python3 src/prod/finish.py <content_id | piece folder> --sound-round

Who runs it: the maker, after the frames are rendered and the soundtrack is written.
It reads the piece's own files, all at their fixed places:
    <piece>/renders/frames/f%05d.jpg     the rendered frames (render.mjs --piece … --frames)
    <piece>/renders/sound.wav            the soundtrack (the piece's sound.py)
    <piece>/captions.ass                 the captions, if the storyboard has text rows (sb2ass.py); none: no captions
and piece.md for the final file's name, the master's name and the frame rate. It runs src/video/finish.sh, which does
the work (loudness, the encode, the captions through libass, the measuring). Then it writes:
    <piece>/<files.final>                the final video, with captions if there are any
    <piece>/<files.master>               the textless master (without captions: a copy of the final video)
    <piece>/checks/finish.json           finish.sh's one JSON line (duration_s, frames, fps, size, lufs, tp_db,
                                         frame0_ratio …) plus "sha1": the SHA-1 of the final file, and "from": the
                                         render's record and the soundtrack it was mixed from (renderrec.py)
    <piece>/checks/finish.log            what finish.sh said
Nobody types these numbers: src/prod/accept.py copies them from the report into piece.md, and refuses a report that is
not of the final file as it is. A film that was finished once (accepted, or answered by the owner) is not written again: its mend is the next version.
--silent: a piece with no soundtrack at all (never for a cartoon video; tests).
--sound-only: the soundtrack is finished alone, exactly as it will sound in the film, into <piece>/renders/sound-only.m4a,
while the pictures are still being made. `vcheck.py <id> --sound-only` and `hitcheck.py <id> --sound-only` measure it. No other report is written or changed.
--sound-round: one try of the soundtrack in one command: the film's sound.py, then --sound-only, then those two checks, and what they
say. What does not wait for anything else runs at the same time (each sound by itself is measured while the loudness is set).

Output: 'MADE finish …' lines, then the report as one JSON line. Exit 1 when finish.sh fails.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import os                                # noqa: E402
import shutil                            # noqa: E402
import subprocess                        # noqa: E402
import time                              # noqa: E402
from concurrent.futures import ThreadPoolExecutor                              # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import blockdiff as BD                   # noqa: E402
import hearlib as HL                     # noqa: E402
import kitlib as K                       # noqa: E402
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402
import renderrec as RR                   # noqa: E402


def run_finish(root, picture, sound, captions, out, fps, fonts=None):
    """Run src/video/finish.sh; returns (its JSON line as a dict or None, its stderr). fonts: the kit's fonts folder."""
    r = subprocess.run(["bash", str(Path(root) / "src/video/finish.sh"), str(picture), str(sound), str(captions), str(out), str(fps)],
                       capture_output=True, text=True, cwd=root, env={**os.environ, **({"FONTSDIR": str(fonts)} if fonts else {})})
    lines = [l for l in r.stdout.strip().splitlines() if l.startswith("{")]
    try:
        got = json.loads(lines[-1]) if r.returncode == 0 and lines else None
    except json.JSONDecodeError:
        got = None
    return got, r.stderr


def sound_only(pdir, root, checks=True):
    """The soundtrack finished alone: <piece>/renders/sound-only.m4a."""
    sound = pdir / "renders" / "sound.wav"
    if not sound.is_file():
        print(f"ERROR finish - no soundtrack {P.rel(sound, root)}: run the piece's sound.py first")
        return 1
    out = pdir / HL.SOUND_ONLY
    got, log = run_finish(root, "-", P.rel(sound, root), "-", P.rel(out, root), 24)
    if got is None or not out.is_file():
        print("ERROR finish - finish.sh failed: " + (log.strip().splitlines()[-1] if log.strip() else "no output"))
        return 1
    print(f"MADE finish {P.rel(out, root)} (the sound alone; the film's own file is made by finish.py {pdir.name} when its pictures are there)")
    if checks:
        print(f"next: python3 src/prod/vcheck.py {pdir.name} --sound-only   and   python3 src/prod/hitcheck.py {pdir.name} --sound-only")
    print(json.dumps({**got, "sha1": P.sha1_of(out), "from": P.sha1_of(sound)}))
    return 0


def sound_round(pdir, root):
    """One try of the soundtrack: laid, finished alone, measured. Returns the exit code."""
    here, script, began = Path(__file__).resolve().parent, pdir / "sound.py", time.time()

    def run(*args):
        return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=root)
    if not script.is_file():
        print(f"ERROR finish - no {P.rel(script, root)}: the film's sound script")
        return 1
    laid = run(script)
    if laid.returncode:
        print(f"ERROR finish - the sound script stopped: {(laid.stderr.strip() or laid.stdout.strip() or 'no output').splitlines()[-1][:300]}")
        return 1
    print(f"MADE finish {P.rel(pdir / 'renders' / 'sound.wav', root)}: the script ran, {time.time() - began:.0f} s", flush=True)
    with ThreadPoolExecutor(2) as ex:
        ahead = ex.submit(run, here / "hitcheck.py", pdir.name, "--ahead")
        bad = sound_only(pdir, root, checks=False)
        ahead.result()
        done = [] if bad else [x.result() for x in [ex.submit(run, here / tool, pdir.name, "--sound-only") for tool in ("vcheck.py", "hitcheck.py")]]
    for r in done:
        print(r.stdout.rstrip() or f"ERROR finish - {r.stderr.strip()[-300:]}")
    print(f"INFO finish one round of the sound: {time.time() - began:.0f} s")
    return 1 if bad or any(r.returncode for r in done) else 0


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece")
    ap.add_argument("--silent", action="store_true")
    ap.add_argument("--sound-only", action="store_true")
    ap.add_argument("--sound-round", action="store_true")
    a = ap.parse_args(argv)
    root = Path(root)
    pdir = Path(a.piece) if Path(a.piece).is_dir() else P.id_path(a.piece, root)
    h, problem = P.read_header(Path(pdir) / "piece.md") if pdir else (None, "not a piece")
    if problem:
        print(f"ERROR finish - {a.piece}: {problem}")
        return 1
    why = OUT.closed(pdir, h, root)
    pdir = Path(pdir).resolve()
    if why:
        print(f"ERROR finish - {why}")
        return 1
    if a.sound_round:
        return sound_round(pdir, root)
    if a.sound_only:
        return sound_only(pdir, root)
    files = h.get("files") or {}
    final, master = files.get("final"), files.get("master")
    fps = (h.get("render") or {}).get("fps") or 24
    frames = pdir / "renders" / "frames"
    if not (frames / "f00000.jpg").is_file():
        print(f"ERROR finish - no frames in {P.rel(frames, root)}: render them first (render.mjs --piece={pdir.name} --frames)")
        return 1
    sound = pdir / "renders" / "sound.wav"
    if not sound.is_file() and not a.silent:
        print(f"ERROR finish - no soundtrack {P.rel(sound, root)}: run the piece's sound.py first")
        return 1
    captions = pdir / "captions.ass"
    cap = P.rel(captions, root) if captions.is_file() else "-"
    (pdir / "checks").mkdir(exist_ok=True)
    try:
        fonts = K.path(K.of_season(pdir.name, root), "fonts", root)
    except K.KitError as e:
        print(f"ERROR finish - {e}")
        return 1
    got, log = run_finish(root, P.rel(frames, root) + "/f%05d.jpg", P.rel(sound, root) if sound.is_file() else "-", cap,
                          P.rel(pdir / final, root), fps, fonts)
    if got is None or not (pdir / final).is_file():
        (pdir / "checks" / "finish.log").write_text(log, encoding="utf-8")
        print("ERROR finish - finish.sh failed: " + (log.strip().splitlines()[-1] if log.strip() else "no output"))
        return 1
    print(f"MADE finish {P.rel(pdir / final, root)}")
    if master:
        if cap == "-":
            shutil.copyfile(pdir / final, pdir / master)
        else:                                          # the textless master: the same picture and sound, no captions
            m, mlog = run_finish(root, P.rel(frames, root) + "/f%05d.jpg", P.rel(sound, root) if sound.is_file() else "-", "-",
                                 P.rel(pdir / master, root), fps, fonts)
            log += mlog
            if m is None:
                (pdir / "checks" / "finish.log").write_text(log, encoding="utf-8")
                print("ERROR finish - finish.sh failed on the textless master")
                return 1
        print(f"MADE finish {P.rel(pdir / master, root)} (textless master)")
    got["sha1"] = P.sha1_of(pdir / final)
    got["from"] = RR.made_from(pdir)
    got["made_by"] = "VP21 mix_master (src/prod/finish.py)"
    (pdir / "checks" / "finish.json").write_text(json.dumps(got) + "\n", encoding="utf-8")
    (pdir / "checks" / "finish.log").write_text(log, encoding="utf-8")
    print(f"MADE finish {P.rel(pdir / 'checks' / 'finish.json', root)}")
    owed = BD.owed(pdir, root)
    if owed:
        print(f"WARN finish - {owed}")
    print(json.dumps(got))
    return 0


if __name__ == "__main__":
    sys.exit(main())
