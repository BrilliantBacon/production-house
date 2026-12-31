#!/usr/bin/env python3
"""closing.py: the last steps of a video, one after the other, in their fixed order, with one command (functions VP17 to VP22, and
the sheets of VP24b).

usage: python3 src/prod/closing.py <content_id> [--words] [--workers 6]       after the motion, or after a mend: start it in the background
       python3 src/prod/closing.py <content_id> --sound                       a mend of the sound alone: no picture is asked or drawn
       python3 src/prod/closing.py <content_id> --from <step>                 go on where it stopped (events, sound, cues, claims, words,
                                                                              pictures, search, again, finish, file, review)

The steps, and why in this order: each asks what the one before it settled; what is quick and sends one back comes before what is slow,
and the pictures when nothing before them can change the scene any more.
    events     what touches what, for the sound; how many pictures his strides have (events.py)
    sound      the film's own sound script (sound.py), when the soundtrack is not there or is older than what it is made from
    cues       the sound rows and their cues (cuecheck.py)
    claims     the finished scene's frame per beat, and every claim (blocking.py --final). After a mend it finds that the film was rendered from an
               older scene: that is not told here, for the step "pictures" draws it again, and "again" says it if it is still so
    words      with --words: the words in the scene's calls that change nothing (wordcheck.py; some minutes)
    pictures   the frames of the whole film; after a mend only those that look otherwise (render.py --frames)
    search     of a film nobody has reviewed yet: every drawn picture (filmcheck.py --frames), before the film is finished
    again      the beats held against the drawn frames (blocking.py --final: it only compares)
    finish     the soundtrack at its loudness, the texts, the file (finish.py)
    file       the check of the finished file (vcheck.py)
    review     when the film has been reviewed before: the mended film beside the one that was looked at, and the search of its frames
               (review.py --again). A film nobody has reviewed yet stops here: the review begins cold (review.py)
It stops at the first step that fails, says why, and names the command that goes on. What a step printed is in <piece>/checks/closing/.
It judges nothing: the sheets are looked at, the questions on the review's page are answered, and accept.py comes after that.

Output: 'DONE|KEPT|STOP closing <step> …' lines with the step's seconds, its errors and warnings under it, then JSON:
{"errors": n, "done": [steps], "stopped": step or null, "seconds": n}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import subprocess                        # noqa: E402
import time                              # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import outputlib as OUT                  # noqa: E402
import prodlib as P                      # noqa: E402
import renderrec as RR                   # noqa: E402

STEPS = ("events", "sound", "cues", "claims", "words", "pictures", "search", "again", "finish", "file", "review")
SAID = re.compile(r"^(ERROR|WARN|LOOK|NOTE|SUSPECT)\b")         # the lines of a step that somebody has to read
NEXT = "render the video again"                                 # (blocking.py's words, before the step that does it)
MOST = 12                                                       # so many of them stand here; all are in the step's own file


def commands(pdir, words=False, sound=False, workers=6):
    """[(step, the program and its words)] for this video: what it needs of the steps, in their order."""
    cid, final, page = pdir.name, ("blocking.py", pdir.name, "--final"), pdir / "review.md"
    seen = page.is_file() and "\n## 9." in page.read_text(encoding="utf-8")          # (a page with only its first look is of no older film yet: review.py goes on with this one)
    laid = [("sound", (str(pdir / "sound.py"),)), ("cues", ("cuecheck.py", cid))] if (pdir / "sound.py").is_file() else []
    out = laid if sound else [("events", ("events.py", cid)), *laid, ("claims", final), *([("words", ("wordcheck.py", cid))] if words else []),
                            ("pictures", ("render.py", f"--piece={cid}", "--frames", f"--workers={workers}")),
                            *([] if seen else [("search", ("filmcheck.py", cid, "--frames", str(pdir / "renders" / "frames")))]), ("again", final)]
    out += [("finish", ("finish.py", cid)), ("file", ("vcheck.py", cid))]
    return out + ([("review", ("review.py", cid, "--again"))] if seen else [])


def run(step, words, to):
    """One step, as somebody would type it; what it prints goes to a file. Returns (its exit code, its lines)."""
    with open(to, "w", encoding="utf-8") as f:
        code = subprocess.run([sys.executable, "-B", P.program(words[0]), *words[1:]], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
    return code, Path(to).read_text(encoding="utf-8", errors="replace").splitlines()


def kept(step, pdir, root):
    """Why a step has nothing to do, or ""."""
    if step == "sound" and (pdir / "renders" / "sound.wav").is_file() and not RR.older_sound(pdir, root):
        return "the soundtrack is of the script, the events, the moments and the palette as they are now"
    if step == "review":
        final = pdir / str(((P.read_header(pdir / "piece.md")[0] or {}).get("files") or {}).get("final"))
        if final.is_file() and (P.read_header(pdir / "review.md")[0] or {}).get("file_sha1") == P.sha1_of(final):
            return "the film came out as the very file its page is about: nothing new lies there to be compared"
    return ""


def main(argv=None, root=P.ROOT, run=run):
    ap = argparse.ArgumentParser(prog="closing.py", description=P.about(__doc__))
    ap.add_argument("piece")
    ap.add_argument("--words", action="store_true", help="also the words that change nothing (wordcheck.py): after new calls")
    ap.add_argument("--sound", action="store_true", help="a mend of the sound alone: the soundtrack, the finish, the checks of the file")
    ap.add_argument("--from", dest="start", choices=STEPS, help="go on with this step")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    pdir = P.id_path(a.piece, root)
    if pdir is None or not (pdir / "piece.md").is_file():
        print(f"ERROR closing - no video {a.piece}")
        return 1
    why = OUT.closed(pdir, P.read_header(pdir / "piece.md")[0] or {}, root)
    if why:
        print(f"ERROR closing - {why}")
        return 1
    todo = commands(pdir, a.words or a.start == "words", a.sound, a.workers)
    if a.start:
        todo = [q for q in todo if STEPS.index(q[0]) >= STEPS.index(a.start)]
    logs = pdir / "checks" / "closing"
    logs.mkdir(parents=True, exist_ok=True)
    done, first = [], time.time()
    for step, words in todo:
        t0, to = time.time(), logs / f"{STEPS.index(step) + 1}-{step}.txt"
        why = kept(step, pdir, root)
        if why:
            print(f"KEPT closing {step}: {why}", flush=True)
            done.append(step)
            continue
        code, lines = run(step, words, to)
        told = [q for q in lines if SAID.match(q) and (code or not (step == "claims" and NEXT in q))]        # (the next step does it; but a stop skips it)
        print(f"{'STOP' if code else 'DONE'} closing {step}, {time.time() - t0:.0f} s: {(lines or ['(it says nothing)'])[-1][:200]}", flush=True)
        for q in told[:MOST]:
            print(f"    {q[:400]}")
        if len(told) > MOST:
            print(f"    … and {len(told) - MOST} more: {P.rel(to, root)}")
        if code:
            if not told:
                print("".join(f"    {q[:400]}\n" for q in lines[-6:-1]), end="")
            print(f"next: mend it, then python3 src/prod/closing.py {pdir.name} --from {step}   (all it printed: {P.rel(to, root)})")
            print(json.dumps({"errors": 1, "done": done, "stopped": step, "seconds": round(time.time() - first)}))
            return 1
        done.append(step)
    print(f"next: look at the sheets, checks/final.jpg first; " + ("then answer the new part of review.md, and the one who found a thing looks at its mend (review-recipe.md §4)" if "review" in done
          else f"checks/filmcheck/ next, and then the review of the finished film (python3 src/prod/review.py {pdir.name})"))
    print(json.dumps({"errors": 0, "done": done, "stopped": None, "seconds": round(time.time() - first)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
