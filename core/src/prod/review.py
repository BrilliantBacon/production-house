#!/usr/bin/env python3
"""review.py: the review of a finished video: makes everything there is to look at and drafts the review's page (function VP24a
review_film; the recipe: plan/production/review-recipe.md §3).

usage: python3 src/prod/review.py <content_id> [--beside <older content_id>]     first: the cold sheets and step 1 of the page; again,
                                                                                 when step 1 is written: all the other steps
       python3 src/prod/review.py <content_id> --make                            makes what the later steps look at, and touches no page:
                                                                                 start it in the background while you write step 1 (as long as
                                                                                 it runs, no other call searches the film a second time: WAIT)
       python3 src/prod/review.py <content_id> --close r12,m31,12.5@600x400,#236    look closer: a row of the search by its name (r: a sudden place,
                                                                                 m: a fast move, f: one of the first, c: a cut, its two pictures); a second (or a picture's number) and a point of the
                                                                                 canvas, five neighbouring pictures; without a point, the whole frame
                                                                                 at full size
       python3 src/prod/review.py <content_id> --check                           what is not answered yet
       python3 src/prod/review.py <content_id> --seen pass|revise --by <who> --note "<what was seen, in a sentence>"
                                                                                 [--without-eye "<why>"]: the producer's pass on a film the fresh
                                                                                 eye has not seen as it is now (a mend of the sound alone, …)
       python3 src/prod/review.py <content_id> --again                           after a polish round (VP24b): the mended film beside the one
                                                                                 that was looked at; a new part of the page asks what changed

Why: one sheet of small frames shows nobody that a film is badly drawn. A film passes when it was searched picture by picture, looked
at large, measured and mended. The same review is asked of every video of every series, whoever does it, and this
program makes it cheap: the reviewer only looks and answers.

The page, <piece>/review.md, has nine steps with their pictures and numbers. Step 1 (cold) is written before anything else is on
the page: whoever has read the storyboard sees what was meant. What the others show:
    2 every picture searched  filmcheck.py: first what the scene itself says is odd (a thing gone, in another hand, a strip at the side, a blow
                              nobody sees), one by one, and the two sides of every cut; then rows of five neighbouring pictures round each
                              sudden change, and five pictures of each fast move
    3 him, large              screening.py's frames; seecheck.py: his size, what lies on his face, his outline; whether one sees the others
                              and what a claim names
    4 cause and effect        every hit of the soundtrack: the picture three before it, at it, three after it
    5 the sound               hitcheck.py: every hit over what plays round it, as a phone plays it; the loudest and the quietest places
    6 the pace                where he does not move at all, the longest shots, the longest time without a new beat; of a film longer than a
                              minute, where it stays in one place at one size (stays.py)
    7 the owner's last word   the owner's last notes; with --beside: the older film beside this one: every place where the two differ (same
                              length: a polish round), or the older film's own picture of every second (another length: made again)
    8 the door                the first second, and the thumbnail at 320 px
    9 the findings            one table: second, what a viewer sees, how heavy (must, should, small), whose it is, its state
A place to answer is "<…>". The pictures lie in <piece>/checks/review/ (not in git: they can be made again).
--seen pass is refused while something is unanswered (a question that was cut out of the page, or answered with a dash, is not answered)
or a "must" is open. The verdict is a record on the page (records.jsonl) and names the file: another final file needs another look
(--again), and for that the film is kept beside the sheets from the moment the page is begun. When the format's rules want a fresh eye,
the producer's pass comes after that eye's own, on the same file: who found a thing looks at its mend.
accept.py asks for the producer's pass when the piece's header says "review".

Output: 'MADE|ASK|WAIT|ERROR review …' lines, then JSON: {"errors": n, "open": n, "findings": n}.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import contextlib                        # noqa: E402
import datetime                          # noqa: E402
import fcntl                             # noqa: E402
import json                              # noqa: E402
import re                                # noqa: E402
import shutil                            # noqa: E402
import statistics                        # noqa: E402
import subprocess                        # noqa: E402
import tempfile                          # noqa: E402
from concurrent.futures import ThreadPoolExecutor   # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import filmcheck as F                    # noqa: E402
import header as H                       # noqa: E402
import moments as MO                     # noqa: E402
import kitlib as K                       # noqa: E402
import prodlib as P                      # noqa: E402
import records as R                      # noqa: E402
import renderrec as RR                   # noqa: E402
import screening as SC                   # noqa: E402
import waive as WV                       # noqa: E402

FUNCTION, OWNER = "VP24a review_film", "VP26 route_notes"
ASK = "<…>"
NOT_FRESH = ("producer", "maker", "owner")                # whose look is not a fresh eye's
SHORT = re.compile(r'or "none"|\? ' + re.escape(ASK) + r"$|Rows looked at|I would swipe away|I did not understand")          # a question that one word can answer
HEAVY, STATES = ("must", "should", "small"), ("open", "mended", "stays")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
LONG_S = 60                              # a video longer than this: one cold picture a second; a shorter one: two
FEWEST = 24                              # and of one that lasts a few seconds at least so many (of two seconds every second picture: what is there for two is seen)
PAIRS = 60                               # old beside new: at most so many pairs of pictures
DIFFERS = 9.0                            # of 255, the mean over a block of 8 × 8 px of the small copy: here two films differ
AROUND = (-3, -1, 2, 5, 10)              # the pictures that show a change: before it begins, and nearly half a second of what it does
HIT_S, NEXT_S = .2, .34                  # a moment this near to a hit of the soundtrack is on its strip; two moments this near are one strip


class Refuse(Exception):
    pass


# ---------------------------------------------------------------- sheets

def label(text):
    return f"drawtext=fontfile={FONT}:text='{re.sub('[^A-Za-z0-9 ._-]', ' ', text)}':x=6:y=5:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.65"


def tiled(files, across, down, out, name):
    """Pictures of one size as sheets <out>/<name>-<n>.jpg."""
    made = []
    for i in range(0, len(files), across * down):
        some = files[i:i + across * down]
        with tempfile.TemporaryDirectory(prefix="review-") as t:
            for k, f in enumerate(some):
                (Path(t) / f"{k:04d}.png").symlink_to(f)
            made.append(out / f"{name}-{i // (across * down) + 1}.jpg")
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-framerate", "1", "-i", f"{t}/%04d.png", "-vf",
                            f"tile={across}x{-(-len(some) // across)}:padding=4:color=0x222222", "-frames:v", "1", "-q:v", "3", str(made[-1])], check=True)
    return made


def strips(film, jobs, out, name, wide, across, down):
    """One strip per job {"label", "n": [picture numbers]} of the film (source, fps, how many pictures), laid out as sheets."""
    source, fps, count = film

    def one(job):
        i, q = job
        ns = [min(max(n, 0), count - 1) for n in q["n"]]
        a, f = min(ns), Path(t) / f"s{i:04d}.png"
        pick, cut = "+".join(f"eq(n,{n - a})" for n in sorted(set(ns))), "crop={2}:{3}:{0}:{1},".format(*q["cut"]) if q.get("cut") else ""
        got = subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *F.picture(source, fps, a), "-frames:v", "1", "-vf",
                              f"select='{pick}',{cut}scale={wide}:-2,tile={len(set(ns))}x1:padding=2:color=0x222222,pad={wide * len(q['n']) + 2 * len(q['n']) - 2}:ih:0:0:0x222222,{label(q['label'])}",
                              "-fps_mode", "passthrough", str(f)], capture_output=True, text=True)
        if not f.is_file():
            raise Refuse(f"the pictures at {a / fps:.2f} s could not be cut out: {got.stderr.strip()[:160]}")
        return f
    with tempfile.TemporaryDirectory(prefix="review-") as t:
        with ThreadPoolExecutor(8) as ex:
            files = list(ex.map(one, enumerate(jobs)))
        return tiled(files, across, down, out, name)


def cold_step(fps, count):
    """(every how many pictures the cold look takes one, in words): every second; of a video under a minute every half second; of one so short that
    this gives fewer than FEWEST, that many."""
    step = round(fps) if count / fps > LONG_S else round(fps / 2)
    if count // step >= FEWEST:
        return step, "second" if count / fps > LONG_S else "half second"
    step = max(1, count // FEWEST)
    return step, f"{step / fps:.2f} s"


def cold(film, w, h, out, name="cold"):
    """One picture of every second (a video under a minute: of every half second; one of a few seconds: cold_step), in order."""
    source, fps, count = film
    step = cold_step(fps, count)[0]
    across, down, wide = (5, 6, 480) if w > h else (8, 2, 300)
    second = r"%{eif\:trunc(t+.001)\:d}." + (r"%{eif\:mod(trunc(100*t+.1)\,100)\:d\:2}" if step < round(fps / 2) else r"%{eif\:mod(trunc(10*t+.01)\,10)\:d}")
    for f in out.glob(f"{name}-*.jpg"):
        f.unlink()
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *F.picture(source, fps, 0), "-vf",
                    f"select='not(mod(n,{step}))',scale={wide}:-2,{P.AS_DRAWN},drawtext=fontfile={FONT}:text='{second}':x=6:y=5:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.65,"
                    f"tile={across}x{down}:padding=4:color=0x222222", "-fps_mode", "passthrough", "-q:v", "3", str(out / f"{name}-%d.jpg")], check=True)
    return sorted(out.glob(f"{name}-*.jpg"), key=lambda f: int(f.stem[len(name) + 1:]))


def differs(new, old, w, h, fps, count):
    """[(from, to, the picture where they differ most)] of two films of the same length."""
    import numpy as np
    sw, sh = (320, 176) if w > h else (176, 320)                             # (whole blocks of 8: the last ones at the edge count, too)
    a, b = F.load(new, sw, sh, fps, 0, count, max(w, h)), F.load(old, sw, sh, fps, 0, count, max(w, h))

    def part(i):
        d = np.abs(a[i:i + 120].astype(np.int16) - b[i:i + 120]).max(3)
        n = len(d)
        return d.reshape(n, sh // 8, 8, sw // 8, 8).mean((2, 4)).max((1, 2))
    with ThreadPoolExecutor(8) as ex:
        much = np.concatenate(list(ex.map(part, range(0, count, 120))))
    out = []
    for n in np.flatnonzero(much > DIFFERS):
        if out and n - out[-1][1] <= fps / 2:
            out[-1][1] = int(n)
        else:
            out.append([int(n), int(n), int(n)])
        if much[n] > much[out[-1][2]]:
            out[-1][2] = int(n)
    return [tuple(q) for q in out]


def pairs(parts, fps, most=PAIRS):
    """The pictures of two films that are laid beside each other: of each place where they differ (differs) the one where they differ most, and of a
    place that lasts also one of every half second, its first and its last; of every second, …, when these are too many for the sheets."""
    every = fps / 2
    while True:
        out = []
        for a, b, top in parts:
            more = [a + round(i * every) for i in range(int((b - a) / every) + 1)] + [b] if b - a > fps / 2 else []
            out += sorted({top, *(n for n in more if abs(n - top) > every / 3)})
        if len(out) <= most or len(out) <= len(parts):
            return out[:most]
        every *= 2


# ---------------------------------------------------------------- what the other programs measure

class Kept:
    """A film that was looked at: the file alone."""

    def __init__(self, path):
        self.final = Path(path)
        self.w, self.h, self.fps, self.count = F.probe_video(self.final)
        self.strip = (self.final, self.fps, self.count)


class Film:
    """A piece with its finished file, its storyboard, and what was measured of it."""

    def __init__(self, name, root):
        from cuecheck import storyboard_of
        d = P.id_path(name, root)
        if d is None or not (Path(d) / "piece.md").is_file():
            raise Refuse(P.no_piece(name, root))
        self.dir, self.root = Path(d), Path(root)
        self.head, problem = P.read_header(self.dir / "piece.md")
        if problem:
            raise Refuse(problem)
        self.final = self.dir / ((self.head.get("files") or {}).get("final") or "-")
        if not self.final.is_file():
            raise Refuse(f"no finished file {P.rel(self.final, root)}: the review is of the file the owner will see (finish.py, vcheck.py)")
        try:
            self.w, self.h, self.fps, self.count = F.probe_video(self.final)
        except F.CannotLook as e:
            raise Refuse(str(e)) from e
        self.sha1, self.checks, self.out = P.sha1_of(self.final), self.dir / "checks", self.dir / "checks" / "review"
        self.sb, problem = storyboard_of(self.dir, root)
        if problem:
            raise Refuse(problem)
        self.strip = (self.final, self.fps, self.count)
        self.out.mkdir(parents=True, exist_ok=True)

    def report(self, name):
        try:
            return json.loads((self.checks / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def rows(self, track):
        return [r for r in H.table(self.sb, "Timing sheet", strict=True) if r["track"] == track]


MEASURES = (("filmcheck.json", "filmcheck.py", "file_sha1"), ("screening.json", "screening.py", "file_sha1"), ("seen.json", "seecheck.py", "scene_sha1"), ("hits.json", "hitcheck.py", "file_sha1"))
STAYS = ("stays.json", "stays.py", "scene_sha1")          # of a film longer than LONG_S: a short one may well be one picture
MINUTES_A_SECOND = 2 / 60                # what the four of them take side by side, for a second of film (said, so nobody starts them a second time)


def measures(film):
    """The reports a film's review stands on."""
    return MEASURES + ((STAYS,) if film.count / film.fps > LONG_S else ())


def unsearched(pdir, head):
    """What was not looked at before the director's look at a blocked film (§2; video-production.md §5b, step 2a), in words, or "". The
    programs leave their reports beside the pack; each names the scene it is of, and the search of a finished file names that
    file: it is of the scene that drew it. Told, never a refusal: a small mend after the first look needs no second search of the
    film. head: the piece's (a piece opened before there was a review is not asked)."""
    if not (head or {}).get("review"):
        return ""
    now, out, mixed = P.scene_sha1(pdir), [], RR.read(pdir, "finish.json") or {}
    drew = ((RR.read(pdir) or {}).get("renders") or [{}])[-1].get("scene_sha1")
    film = mixed.get("sha1") if drew == now and (mixed.get("from") or {}).get("rendered") == RR.made_from(pdir)["rendered"] else None
    for name, tool, what in (("filmcheck.json", "filmcheck.py", "every picture searched"), ("seen.json", "seecheck.py", "how well one sees him"),
                             ("words.json", "wordcheck.py", "the words that do nothing"),
                             *([(*STAYS[:2], "how long it stays in one picture")] if ((head.get("render") or {}).get("duration_s") or 0) > LONG_S else [])):
        f = Path(pdir) / "checks" / name
        try:
            rep = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        except json.JSONDecodeError:
            rep = {}
        if rep.get("scene_sha1") != now and not (film and rep.get("file_sha1") == film):
            out.append(f"{what} ({tool}: {'of an older scene' if rep else 'not run'})")
    return ", ".join(out)


def turn(pdir, head, root=P.ROOT):
    """Whose turn it is with a finished film's review, as the season's view says it: the fresh eye's first, where the format wants
    one, and cold: a page with findings on it is no cold look any more (the producer's pass is refused before it anyway)."""
    page, name = Path(pdir) / "review.md", Path(pdir).name
    final = Path(pdir) / str((head.get("files") or {}).get("final"))
    eyes = [r for r in R.load(page) if r.get("function") == FUNCTION and r.get("by") not in NOT_FRESH] if page.is_file() else []
    mine = f"python3 src/prod/review.py {name} --check, every finding large, your own beside them, then --seen pass|revise --by producer --note \"…\""
    sha1 = P.sha1_of(final) if final.is_file() else ""
    if wants_eye(head, root) and eye_owed(page, sha1):
        laid = page.is_file() and (P.read_header(page)[0] or {}).get("file_sha1") == sha1       # the two films lie beside each other already (closing.py)
        return (f"resume the reviewer: \"the film is mended: {'the last Round of its page' if laid else '--again'}\"; then you: {mine}" if eyes else
                f"call the film reviewer (agent reviewer) with the project folder and \"VP24a on {name}\", nothing else (plan/production/review-recipe.md §3); then you: {mine}")
    return mine if page.is_file() else f"python3 src/prod/review.py {name}"


def pictures_gone(film, rep):
    """True when a report names pictures that do not lie there any more (a copy of the project without them): they are made again."""
    named = [film.checks / "screening" / q["file"] for q in rep.get("frames") or [] if isinstance(q, dict) and q.get("file")]
    named += [film.root / f for key in ("rows", "moves", "first", "cuts") for f in rep.get(key) or [] if isinstance(f, str)]
    return any(not f.is_file() for f in named)


def a_part(rep, count):
    """True when a report of the search says that it looked at a stretch of the film, or at the pictures without asking the scene: such a
    search answers another question than the review's (somebody looked at the place he had mended)."""
    return "from" in rep and (rep["from"] > 0 or rep.get("to", count) < count or rep.get("engine") is False)


def measure(film):
    """Run what has not been run on this very file (side by side); returns the names that could not."""
    now = {"file_sha1": film.sha1, "scene_sha1": P.scene_sha1(film.dir)}

    def there(job):
        rep = film.report(job[0])
        return rep.get(job[2]) == now[job[2]] and not pictures_gone(film, rep) and not a_part(rep, film.count)
    todo, long = [job for job in measures(film) if not there(job)], film.count / film.fps
    if todo:
        print(f"INFO review at work: {', '.join(tool for _, tool, _ in todo)} on {film.final.name} ({long:.0f} s), about {P.plural(max(1, round(long * MINUTES_A_SECOND)), 'minute')}. "
              "It says a line when one of them has ended; asked again meanwhile, it starts nothing", flush=True)

    def one(job):
        name, tool, key = job
        if job not in todo:
            return None
        r = subprocess.run([sys.executable, P.program(tool), film.dir.name], capture_output=True, text=True, cwd=film.root)
        if r.returncode or film.report(name).get(key) != now[key]:
            said = [x for x in r.stdout.splitlines() if x.startswith("ERROR")] or (r.stderr or r.stdout).strip().splitlines()[-1:] or ["no output"]
            return tool, said[0][:300]
        print(f"MADE review {tool}: checks/{name}", flush=True)
        return None
    with ThreadPoolExecutor(5) as ex:
        return [x for x in ex.map(one, measures(film)) if x]


def hits(film):
    """What stands in step 4: a strip for each hit of the soundtrack (at most three of one row), at the picture its sound is at."""
    out = []
    for q in film.report("hits.json").get("rows") or []:
        for t in (q.get("all") or [])[:3]:
            n = round(t * film.fps)
            out.append({"label": f"{q['row']} {q.get('name') or ''} {t:.2f}", "n": [n - 3, n, n + 3]})
    return sorted(out, key=lambda q: q["n"][1])


def apart(film, a, b, older=None):
    """How far each pixel of the film's small pictures a and b is apart (older: of picture a of that film and b of this one)."""
    import numpy as np
    w, h = F.small_size(film.w, film.h)
    one, two = (F.load(f.final, w, h, film.fps, n, 1)[0].astype(np.int16) for f, n in ((older or film, a), (film, b)))
    return np.abs(one - two).max(2)


def most_of(d):
    """The piece (x, y, w, h) of the small picture in which most of d lies, with that in its middle: a quarter as wide and as high, or a half; None: all over it."""
    import numpy as np
    (h, w), sums, whole = d.shape, np.pad(d.cumsum(0).cumsum(1), ((1, 0), (1, 0))), d.sum()
    for part, enough in ((4, .5), (2, .6)) if whole else ():
        cw, ch = w // part, h // part
        s = sums[ch:, cw:] - sums[:-ch, cw:] - sums[ch:, :-cw] + sums[:-ch, :-cw]
        y, x = np.unravel_index(int(s.argmax()), s.shape)
        if s[y, x] >= enough * whole:
            there = d[y:y + ch, x:x + cw]                                    # many pieces hold as much of it: the one with the change in its middle
            middle = [y + (there.sum(1) * np.arange(ch)).sum() / there.sum(), x + (there.sum(0) * np.arange(cw)).sum() / there.sum()]
            as_much = np.argwhere(s >= .98 * s[y, x])
            y, x = as_much[((as_much + [ch / 2, cw / 2] - middle) ** 2).sum(1).argmin()]
            return int(x), int(y), cw, ch
    return None


def in_film(film, piece):
    """A piece (x, y, w, h) of the small picture in the film's own pixels, as ffmpeg can cut it out."""
    k, (x, y, w, h) = film.w / F.small_size(film.w, film.h)[0], piece
    w, h = 2 * int(w * k / 2), 2 * int(h * k / 2)
    return min(int(x * k), film.w - w), min(int(y * k), film.h - h), w, h


def where(film, a, b):
    """The part (x, y, w, h) of the picture in which most of what differs between the film's pictures a and b lies; None: all over it."""
    d = apart(film, a, b)
    piece = most_of(d * (d > 24))                                            # (the rain's thin lines are fainter than that)
    return piece and in_film(film, piece)


def places(film, n, old, most=3):
    """([(x, y, w, h)], whether there are more): every place in which picture n of this film differs from the older one's, the greatest first, by the measure that finds
    the pictures at all (differs): a second, small one is what nobody meant. [None]: it is another picture nearly all over, so the whole one shows it."""
    import numpy as np
    from scipy import ndimage
    d = apart(film, n, n, old)
    (h, w), b = d.shape, max(d.shape) // 40                                  # the block of `differs`, in a small copy of this size
    much, near = np.pad(d, ((0, -h % b), (0, -w % b))).reshape(-(-h // b), b, -(-w // b), b).mean((1, 3)), np.ones((3, 3))
    left = much > DIFFERS if (much > DIFFERS).any() else much == max(much.max(), 1)          # (what lies over the edges of its blocks stays under the measure in each)
    wide, out = left.mean() > .25, []
    while left.any() and len(out) < most:
        names, count = ndimage.label(ndimage.binary_dilation(left, near), near)              # (what is a block or two apart is one place)
        its = left & (names == max(range(1, count + 1), key=lambda k: much[left & (names == k)].sum()))
        (rows, cols), weight = np.nonzero(its), much[its]
        x0, x1, y0, y1 = cols.min() * b, min((cols.max() + 1) * b, w), rows.min() * b, min((rows.max() + 1) * b, h)
        size = next(((w // part, h // part) for part in (4, 2) if x1 - x0 <= w // part and y1 - y0 <= h // part), None)
        if size:                                                             # all of it, and its weight as near the middle as that allows
            (cw, ch), at = size, lambda v: ((v + .5) * weight).sum() / weight.sum() * b
            piece = [int(min(max(m - s / 2, hi - s, 0), lo, full - s)) for m, s, lo, hi, full in ((at(cols), cw, x0, x1, w), (at(rows), ch, y0, y1, h))] + [cw, ch]
        else:                                                                # most of it; what stands out of that piece is a place of its own
            piece = most_of(d * its.repeat(b, 0).repeat(b, 1)[:h, :w])
        if piece is None:
            if wide:
                return [None], False
            piece = [int(min(max((lo + hi - s) / 2, 0), full - s)) for lo, hi, s, full in ((x0, x1, w // 2, w), (y0, y1, h // 2, h))] + [w // 2, h // 2]
        x, y, cw, ch = piece
        inside = lambda k, lo, size, full: (k * b >= lo) & (np.minimum((k + 1) * b, full) <= lo + size)                                         # noqa: E731
        kept = left & ~(inside(np.arange(left.shape[0]), y, ch, h)[:, None] & inside(np.arange(left.shape[1]), x, cw, w)[None])
        if kept.sum() == left.sum():                                         # (nothing of it fits whole into the piece: it is shown all the same)
            kept = left & ~its
        left = kept
        out.append(in_film(film, piece))
    return out or [None], bool(left.any())


def changes(film, jobs):
    """What stands in step 4 too: a strip of five pictures for each moment of the storyboard that is on no hit's strip, cut round
    the place that changes most. What is there, grows, opens or goes out without a sound has its doer too."""
    f = film.dir / "moments.json"
    if not f.is_file():
        return []
    first, out, heard = {}, [], [q["n"][1] / film.fps for q in jobs]
    for name, t in MO.flat(json.loads(f.read_text(encoding="utf-8"))):
        name = name.split("[")[0]
        if t >= first.setdefault(name, t) and t < film.count / film.fps - .5 and all(abs(t - x) > HIT_S for x in heard):        # (a smaller number after the first one is a length)
            out.append((t, name))
    kept = []
    for t, name in sorted(out):
        if kept and t - kept[-1][0] < NEXT_S:
            kept[-1][1].append(name)
        else:
            kept.append((t, [name]))
    size = 2 * int(min(film.w, film.h) / 2)
    with ThreadPoolExecutor(6) as ex:
        cuts = list(ex.map(lambda q: where(film, max(0, round(q[0] * film.fps) + AROUND[0]), min(film.count - 1, round(q[0] * film.fps) + AROUND[3])), kept)) if size else []
    return [{"label": f"{' and '.join(dict.fromkeys(names))} {t:.2f}", "n": [round(t * film.fps) + k for k in AROUND], "cut": c} for (t, names), c in zip(kept, cuts)]


class Running(Exception):
    """The search of this film is running already."""


@contextlib.contextmanager
def searching(film):
    """One search of a film at a time (it takes minutes, and most of the machine): whoever asks while it runs is told since when, and
    starts nothing. The lock goes with the program that holds it, however that ends."""
    f = film.out / ".searching"
    with open(f, "a+", encoding="utf-8") as fd:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            fd.seek(0)
            raise Running(fd.read().strip() or "just now") from None
        fd.truncate(0)
        fd.write(datetime.datetime.now().strftime("%H:%M:%S"))
        fd.flush()
        try:
            yield
        finally:
            f.unlink(missing_ok=True)


def make(film):
    """The sheets of the steps 4 and 8, and the four reports; returns the lines of what could not be made."""
    with searching(film):
        return sheets_and_reports(film)


def sheets_and_reports(film):
    wrong = measure(film)
    for f in [f for kind in ("touch", "change", "door") for f in film.out.glob(f"{kind}-*.jpg")]:
        f.unlink()
    jobs, wide = hits(film), film.w > film.h
    if jobs:
        strips(film.strip, jobs, film.out, "touch", 400 if wide else 200, 2 if wide else 4, 7 if wide else 4)
    more = changes(film, jobs)
    if more:
        strips(film.strip, more, film.out, "change", 400 if wide else 200, 1 if wide else 2, 8 if wide else 4)
    strips(film.strip, [{"label": "the first second", "n": [round(k * film.fps / 4) for k in range(5)]}], film.out, "door", 480 if wide else 300, 1, 1)
    cover = film.dir / ((film.head.get("files") or {}).get("thumbnail") or "-")
    pick = ["-i", str(cover)] if cover.is_file() else F.picture(film.final, film.fps, 0)
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *pick, "-frames:v", "1", "-vf", f"scale={320 if wide else 180}:-2,{P.AS_DRAWN}", "-q:v", "2", str(film.out / "door-thumbnail.jpg")], check=True)
    return wrong


def pace(film):
    """[(from, to, what is still)]: where he does not move, where the film stays in one picture, the longest shots, the longest time
    without a new beat."""
    out, stays = [(a, b, "nothing of him moves") for a, b in film.report("filmcheck.json").get("holds") or [] if b - a >= 1.5 - 1e-6], film.report(STAYS[0])      # (8.04 - 6.54 is a hair less than 1.5)
    out += [(r["from"], r["to"], f"one picture: the same place at the same size for {r['to'] - r['from']:.1f} s, over its cuts") for r in stays.get("stay") or []]
    out += [(r["from"], r["to"], f"one picture that comes back unchanged: {r['times']} times, {r['seconds']:g} s of this stretch") for r in stays.get("back") or []]
    beats = [(float(r["start"]), float(r["end"])) for r in film.rows("read")]
    end = max((b for _, b in beats), default=film.count / film.fps)
    shots = [(float(r["start"]), min(float(r["end"]), end), r["id"]) for r in film.rows("shot") if float(r["start"]) < end]
    if len(shots) > 3:
        usual = statistics.median(b - a for a, b, _ in shots)
        out += [(a, b, f"one shot ({s}), {b - a:.1f} s; the usual one has {usual:.1f}") for a, b, s in sorted(shots, key=lambda s: s[0] - s[1])[:2] if b - a > 1.8 * usual]
    starts = sorted({a for a, _ in beats} | {end})
    gaps = sorted(((b - a, a, b) for a, b in zip(starts, starts[1:])), reverse=True)
    if len(gaps) > 3:
        usual = statistics.median(g for g, _, _ in gaps)
        out += [(a, b, f"no new beat for {g:.1f} s; the usual time is {usual:.1f}") for g, a, b in gaps[:2] if g > 1.8 * usual]
    return sorted(out)


def owners_words(film):
    """The owner's last notes: about this episode, then about the season, the newest first (at most three different ones)."""
    season, episode, got = film.root / "content" / K.season_of(film.dir.name), film.dir.parent.name, []
    for f in season.glob("*/*/records.jsonl"):
        got += [(f.parent.parent.name == episode, r.get("date") or "", f.parent.name, r.get("owner_verdict") or "", r.get("note") or "") for r in R.load(f.parent) if r.get("by") == "owner" and r.get("note")]
    out, seen = [], set()
    for _, date, piece, verdict, note in sorted(got, reverse=True):
        if note not in seen and len(out) < 3:
            seen.add(note)
            out.append((date, piece, verdict, re.sub(r"\s+", " ", note).replace("|", "/")))
    return out


# ---------------------------------------------------------------- the page

def first_page(film, older):
    head = {"type": "review", "id": film.dir.name, "file": film.final.name, "file_sha1": film.sha1, "beside": older}
    sheets = len(list(film.out.glob("cold-*.jpg")))
    return (f"<!-- The review of a finished video (VP24a review_film). The recipe: plan/production/review-recipe.md. Drafted by src/prod/review.py; the answers are the reviewer's. -->\n\n"
            f"# Review {film.dir.name}\n\n```json\n{json.dumps(head, indent=2)}\n```\n\n"
            f"## 1. Cold\nOne picture of every {cold_step(film.fps, film.count)[1]}, in order: `checks/review/cold-1.jpg`{f' to `cold-{sheets}.jpg`' if sheets > 1 else ''}. "
            f"Open nothing else before this step is written.\n\n"
            f"- **The story I saw, in five sentences:** {ASK}\n- **The strongest moment, and the weakest:** {ASK}\n- **I would swipe away at:** {ASK}\n- **What I did not understand:** {ASK}\n")


def later_pages(film, wrong, beside):
    fc, seen, sound, v = film.report("filmcheck.json"), film.report("seen.json"), film.report("hits.json"), film.report("vcheck.json").get("numbers") or {}
    rows, sheets, fast, moves = len(fc.get("places") or []), len(fc.get("rows") or []), fc.get("fast") or [], len(fc.get("moves") or [])
    first, early, cuts, sides = fc.get("asks") or [], len(fc.get("first") or []), fc.get("joins") or [], len(fc.get("cuts") or [])
    p = []
    if wrong:
        p += ["\n## What could not be measured", *[f"- `{tool}`: {why} What was looked at instead: {ASK}" for tool, why in wrong]]
    p += ["\n## 2. Every picture searched"]
    if first:
        p += [f"**First, one by one:** `checks/filmcheck/first-1.jpg` to `first-{early}.jpg`, five pictures each: a thing that lay there and is gone, one that is in another hand and elsewhere, a strip of somebody at the side, "
              f"a blow that no picture shows. Few of these are meant." + (" **The last row:** the film's last two pictures and its first three, as one sees them where it begins again (the two whole: `--close " + first[-1]["row"]
              + "`): does it run on, or does one see a jump, and is that meant?" if first[-1].get("kind") == "SEAM" else ""), "", "| Row | What the program saw | Meant so, or a fault (what a viewer sees) |", "|---|---|---|",
              *[f"| {q['row']} | {q.get('said') or q['kind']} | {ASK} |" for q in first], ""]
    if cuts:
        p += [f"- **The cuts:** `checks/filmcheck/cuts-1.jpg` to `cuts-{sides}.jpg`: the last picture before each of the {len(cuts)} cuts and the first after it. Is he the same on both sides, with the same things on him, in his hands and beside him, in the "
              f"same look and light, and does the move go on (row: what a viewer sees; or \"none\")? {ASK}", ""]
    p += [f"`checks/filmcheck/rows-1.jpg` to `rows-{sheets}.jpg`: {rows} places where something is sudden, five neighbouring pictures each, the change in the middle one (its second in yellow; the words of each row: `checks/filmcheck.json`). "
          "Most are meant (an eye that shuts, a flag in the wind, a splash). Every row that is not named here is meant.", "",
          f"- **Rows looked at:** {ASK} of {rows}", f"- **Faults** (row: what a viewer sees; or \"none\"): {ASK}",
          *([f"- **The fast moves:** `checks/filmcheck/moves-1.jpg` to `moves-{moves}.jpg`, {P.plural(len(fast), 'row')} (m1 to m{len(fast)}): five pictures of each. Is every picture of a move whole, can one tell who is who, does anything go "
             f"through anything (row: what a viewer sees; or \"none\")? {ASK}"] if fast else []),
          "\n## 3. Him, large", "The frames in `checks/screening/`, each opened at full size, and the questions of `hero-drawing.md` §5.", "",
          f"- **One body, his own face, the head of this view, clean lines:** {ASK}"]
    said = [(r, w) for r in seen.get("rows") or [] for w in r.get("said") or []]
    words = {"SMALL": lambda r: f"he is {r['tall']} px tall, the staging sheet asks for {r['asked']}", "COVERED": lambda r: f"{round(100 * r['face']['over'])} of 100 of his face has something across it, {round(100 * r['face']['hidden'])} is behind another body",
             "MELTS": lambda r: f"only {round(100 * r['outline']['share'])} of 100 of his outline stands off the ground"}
    there = sum(1 for r in seen.get("rows") or [] if r.get("tall"))
    also = [(r, x) for r in seen.get("others") or [] for x in r.get("words") or []]
    if not said:
        p += [f"- **Can one see him?** `seecheck.py` looked at him in {there} shots: nothing across his face, his outline stands off the ground, his size is the staging sheet's."]
    if said or also:
        p += ["", f"**Can one see {' and '.join((['him'] if said else []) + (['the others'] if also else []))}?** (`seecheck.py`)", "", "| Second | Shot | What the program measured | Meant so, or a fault |", "|---|---|---|---|",
              *[f"| {r['t']:.2f} | {r['shot'] or '-'} | {words[w](r)} | {ASK} |" for r, w in said], *[f"| {r['t']:.2f} | {r['shot'] or '-'} | {x} | {ASK} |" for r, x in also]]
    n = len(list(film.out.glob("touch-*.jpg")))
    p += ["\n## 4. Cause and effect", f"`checks/review/touch-1.jpg` to `touch-{n}.jpg`: every hit of the soundtrack: the picture three before its sound, at it, and three after." if n else "The soundtrack has no hit.", "",
          f"- **What answers without being touched, too early or too late, or is not the picture of its sound** (row and second; or \"none\"): {ASK}"]
    n = len(list(film.out.glob("change-*.jpg")))
    if n:
        p += [f"- **What changes without a sound:** `checks/review/change-1.jpg` to `change-{n}.jpg`: each moment of the storyboard that no hit shows, by its name there: five pictures round the place that changes most, from just before it to nearly half "
              f"a second after. Who or what makes it happen, and does one see it? What is there, grows, opens, goes out or is gone by itself (moment and second; or \"none\"): {ASK}"]
    weak = sorted((q for q in sound.get("rows") or [] if q["word"] in ("no cue", "lost", "faint")), key=lambda q: (("no cue", "lost", "faint").index(q["word"]), q.get("phone", 0)))
    fair = [q for q in sound.get("rows") or [] if q["word"] == "there"]
    clear = sorted((q for q in sound.get("rows") or [] if q["word"] == "clear" and "phone" in q), key=lambda q: q["phone"])[:3]
    order, beds = v.get("order") or {}, []
    for name, b in (v.get("beds") or {}).items():
        beds += [(x[2], x[0], x[1], name) for x in b.get("at") or []]
    p += ["\n## 5. The sound", "As a phone plays it, " + ("each by itself over everything else at its moment (`hitcheck.py`): 6 dB over the whole, or 15 in its best band, is clear; under 3 and 10 one has to wait for it."
                                                          if any(q.get("by") == "itself" for q in sound.get("rows") or []) else "over what plays round it (`hitcheck.py`): 6 dB is clear, under 3 dB one has to wait for it."), ""]
    if weak:
        p += ["| Row | Second | What it is | On a phone | Does the story need it? |", "|---|---|---|---|---|",
              *[f"| {q['row']} | {q['t']:.2f} | {q['what'].replace('|', '/')[:110]} | {q['word']}" + (f" ({q['phone']:+.1f} dB" + (f", under {q['under']}" if q.get("under") else "") + ")" if "phone" in q else "") + f" | {ASK} |" for q in weak], ""]
    if fair:
        p += ["- **There, not loud (3 to 6 dB):** " + ", ".join(f"{q['row']} at {q['t']:.2f}" for q in sorted(fair, key=lambda q: q["t"]))]
    if clear:
        p += ["- **The faintest of the clear ones:** " + ", ".join(f"{q['row']} at {q['t']:.2f} ({q['phone']:+.1f} dB)" for q in clear)]
    if order:
        p += [f"- **The loudest moment** is at {order.get('loudest_inside_at_s')} s (row {order.get('row')}), {order.get('lead_db')} dB over the next one ({order.get('next_loudest_at_s')} s). Is it the loudest moment of the story? {ASK}"]
    if beds:
        p += ["- **The quietest places:** " + "; ".join(f"{a:g} to {b:g} s ({name}, {db} LUFS)" for db, a, b, name in sorted(beds)[:3]) + f". Is the story quiet there? {ASK}"]
    p += [f"- **A sound without a picture, or a hit in the picture without a sound** (or \"none\"): {ASK}"]
    still = pace(film)
    p += ["\n## 6. The pace"]
    if still:
        p += ["", "| From | To | What is still | It earns its time, or it drags |", "|---|---|---|---|", *[f"| {a:.2f} | {b:.2f} | {what} | {ASK} |" for a, b, what in still]]
    else:
        p += ["He never stands still for a second and a half, and no shot is twice as long as the others."]
    notes = owners_words(film)
    p += ["\n## 7. The owner's last word"]
    if notes:
        p += ["", "| When, about | The owner's words | What one sees now: answered, better, or not |", "|---|---|---|", *[f"| {d}, {c} ({v or '-'}) | {note} | {ASK} |" for d, c, v, note in notes]]
    else:
        p += ["The owner has not said a word about this season yet."]
    p += beside
    p += ["\n## 8. The door", "`checks/review/door-1.jpg` (the first second) and `checks/review/door-thumbnail.jpg` (as small as in a list).", "", f"- **What one sees first, and why one would stay:** {ASK}",
          "\n## 9. The findings", "One row per finding, from all the steps. How heavy: must (a viewer sees it and it hurts), should (a viewer who looks there sees it), small (only we see it). State: open, mended, or stays: and why.", "",
          "| # | Second | What a viewer sees | How heavy | Goes back to | State |", "|---|---|---|---|---|---|", f"| 1 | {ASK} | {ASK} | {ASK} | {ASK} | {ASK} |", ""]
    return "\n".join(p) + "\n"


def compared(film, old, title, name="beside"):
    """The lines and the sheets of an older film beside this one, and where the two differ [(from, to, most)] (None: another length)."""
    wide, parts, more = film.w > film.h, None, ""
    for f in film.out.glob(f"{name}-*.jpg"):
        f.unlink()
    if (old.w, old.h, old.count) == (film.w, film.h, film.count):
        parts = differs(film.final, old.final, film.w, film.h, film.fps, film.count)
        said = (f"The two films have the same length, and they differ in {len(parts)} place{'' if len(parts) == 1 else 's'}" + (": " + ", ".join(f"{a / film.fps:.2f} to {b / film.fps:.2f}" for a, b, _ in parts) if parts else "")
                + ". Every other picture is the same as before.")
        ask = "What changed and was not meant to, or is worse than before (or \"none\")"
        if parts:
            size, across, down, laid = 480 if wide else 240, 2 if wide else 4, 6 if wide else 3, pairs(parts, film.fps)
            with ThreadPoolExecutor(6) as ex:
                found = list(ex.map(lambda n: places(film, n, old, min(3, PAIRS // len(laid))), laid))
            rows = [(n, c, f"place {k} of {len(cuts)}" if len(cuts) > 1 else "the place") for n, (cuts, _) in zip(laid, found) for k, c in enumerate(cuts, 1)]
            more = ", ".join(f"{n / film.fps:.2f}" for n, (_, left) in zip(laid, found) if left)
            beside = 4 if any(c for _, c, _ in rows) else 2                      # (where all of every picture differs there is no place to cut out)
            with tempfile.TemporaryDirectory(prefix="review-") as t:
                t, files = Path(t), []
                for which, one in (("old", old), ("new", film)):                 # the whole picture small, and the place that differs large
                    (t / which).mkdir()
                    strips(one.strip, [q for n, c, word in rows for q in ({"label": f"{which} {n / film.fps:.2f}", "n": [n]}, {"label": f"{which} {word}", "n": [n], "cut": c})],
                           t / which, "one", size, 1, 1)
                for k, (_, c, _) in enumerate(rows):
                    files.append(t / f"p{k:03d}.png")
                    four = [t / which / f"one-{2 * k + part}.jpg" for part in (1, 2) for which in ("old", "new")][:4 if c else 2]
                    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *(x for f in four for x in ("-i", str(f))), "-filter_complex",
                                    f"hstack={len(four)},pad={beside * size}:ih:0:0:0x222222", str(files[-1])], check=True)
                tiled(files, across * 2 // beside, down, film.out, name)
    else:
        cold(old.strip, old.w, old.h, film.out, name)
        said, ask = f"The older film has another length: its own picture of every {cold_step(old.fps, old.count)[1]}.", "Where the new film is worse than the older one (or \"none\")"
    n = len(list(film.out.glob(f"{name}-*.jpg")))
    return ["", f"**{title}:** {said}" + (f" `checks/review/{name}-1.jpg` to `{name}-{n}.jpg`" + (" (each time the older one and the new one, whole, and then the place that differs, large; where a picture differs in several places, and of a place that lasts, one row after the other)." if parts is not None else ", to lay beside the cold sheets.")
            + (f" **At {more} s more of the picture differs than the rows show large:** look at the whole of it, too (`python3 src/prod/review.py {film.dir.name} --close {more.split(',')[0]}`)." if more else "") if n else ""), "", f"- **{ask}:** {ASK}"], parts


def close_row(film, name):
    """Closer: a row of the search's sheets by its name (r12: a sudden place, m31: a fast move, f3: one of the first): its own five pictures,
    cut round its place; of a cut (c7) its two pictures, whole."""
    rep = film.report("filmcheck.json")
    named = {k: rep.get(key) or [] for k, key in (("r", "places"), ("m", "fast"), ("f", "asks"), ("c", "joins"))}
    q = next((q for some in named.values() for q in some if str(q.get("row")) == name.lstrip("r")), None)
    if q is None:
        raise Refuse(f"--close {name}: no such row in checks/filmcheck.json ({', '.join(f'{k}1 to {k}{len(some)}' for k, some in named.items() if some)})")
    if rep.get("file_sha1") != film.sha1:
        raise Refuse(f"--close {name}: the rows are of another file than {film.final.name} as it is now: run filmcheck.py again")
    f = film.out / f"close-{name}.jpg"
    if q.get("kind") == "SEAM":          # where the film begins again: its last picture and its first, whole
        ns, one = [film.count - 1, 0], f"select='eq(n,0)',scale='min(960,iw)':-2:flags=lanczos,{P.AS_DRAWN}"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *F.picture(film.final, film.fps, ns[0]), *F.picture(film.final, film.fps, ns[1]), "-filter_complex",
                        f"[0:v]{one},pad=iw+4:ih:0:0:0x222222[a];[1:v]{one}[b];[a][b]hstack", "-frames:v", "1", "-q:v", "2", str(f)], check=True)
        return f, ns
    if name.startswith("c"):
        ns = [q["n"] - 1, q["n"]]
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *F.picture(film.final, film.fps, ns[0]), "-frames:v", "1", "-vf",
                        f"select='lt(n,2)',scale='min(960,iw)':-2:flags=lanczos,{P.AS_DRAWN},tile=2x1:padding=4:color=0x222222", "-fps_mode", "passthrough", "-q:v", "2", str(f)], check=True)
        return f, ns
    n, step = None if "from" in q else q.get("n"), 1
    if n is None:                        # a move, or a strip that stands there: from the picture before it goes to its last one
        step = max(1, -(-(q["to"] - q["from"] + 1) // 4))
        n = q["from"] - 1 + 2 * step
    ns = [k for k in range(n - 2 * step, n + 2 * step + 1, step) if 0 <= k < film.count]
    side = min(480, film.w, film.h)
    x, y = (min(max(int(v) - side // 2, 0), full - side) for v, full in zip(q["px"], (film.w, film.h)))
    pick = "+".join(f"eq(n,{k - ns[0]})" for k in ns)
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *F.picture(film.final, film.fps, ns[0]), "-frames:v", "1", "-vf",
                    f"select='{pick}',crop={side}:{side}:{x}:{y},{P.AS_DRAWN},tile={len(ns)}x1:padding=4:color=0x222222", "-fps_mode", "passthrough", "-q:v", "2", str(f)], check=True)
    return f, ns


def close(film, wanted):
    """Closer: per place the whole frame at full size, or five neighbouring pictures of a cut round a point of the canvas, or a row
    of the search's sheets by its name."""
    made = []
    for w in wanted.split(","):
        if re.fullmatch(r"\s*[rmfc][0-9]+\s*", w):
            made.append(close_row(film, w.strip()))
            continue
        m = re.fullmatch(r"\s*(#?)([0-9]+(?:\.[0-9]+)?)(?:@([0-9]+)x([0-9]+))?\s*", w)
        n = None if not m else round(float(m.group(2))) if m.group(1) else round(float(m.group(2)) * film.fps)
        if n is None or not 0 <= n < film.count:
            raise Refuse(f"--close {w!r}: a second or a picture's number of this film ({film.count / film.fps:.2f} s, {film.count} pictures), and if you like a point of the canvas: 12.5@600x400, #236; or a row of the search: r12, m31, f3, c7")
        ns, cut = [n], "null"
        if m.group(3):
            side = min(360, film.w, film.h)
            x, y = (min(max(int(v) - side // 2, 0), full - side) for v, full in ((m.group(3), film.w), (m.group(4), film.h)))
            ns, cut = [q for q in range(n - 2, n + 3) if 0 <= q < film.count], f"crop={side}:{side}:{x}:{y},scale=480:480:flags=lanczos,tile={{n}}x1:padding=4:color=0x222222"
        f = film.out / f"close-{n}{'-' + m.group(3) + 'x' + m.group(4) if m.group(3) else ''}.jpg"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *F.picture(film.final, film.fps, ns[0]), "-frames:v", "1", "-vf",
                        f"select='lt(n,{len(ns)})',{P.AS_DRAWN},{cut.replace('{n}', str(len(ns)))}", "-fps_mode", "passthrough", "-q:v", "2", str(f)], check=True)
        made.append((f, ns))
    return made


def asked(film, text, new=False):
    """Remember what the programs wrote on the page, as they wrote it: the questions (what the answers are held to, not_answered) and the
    other lines (where an answer ends). new: a page that is begun. The table of the findings has its own check."""
    f = film.out / "asked.json"
    try:
        was = {} if new else json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        was = {}
    lines = [x for x in text.splitlines() if x.strip() and not x.startswith(f"| 1 | {ASK}")]
    now = {"asked": [x for x in lines if ASK in x], "said": [x for x in lines if ASK not in x]}
    f.write_text(json.dumps({k: list(dict.fromkeys((was.get(k) or []) + v)) for k, v in now.items()}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def not_answered(film, text):
    """The questions the programs asked that the page does not answer any more: cut out, or with no word behind them. [text]"""
    plain = lambda s: re.sub(r"[*`]", "", s).strip()                                                                  # noqa: E731
    try:
        kept = json.loads((film.out / "asked.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []                            # a page from before the questions were kept, or its pictures were cleared away
    lines, own = [plain(x) for x in text.splitlines()], {plain(x) for x in kept["said"]}
    heads, out = [plain(q.split(ASK)[0]) for q in kept["asked"]], []
    for q, head in zip(kept["asked"], heads):
        at = next((i for i, x in enumerate(lines) if x.startswith(head)), None)
        if at is None:
            out.append(f"a question of the page is gone: {head[:120]}")
            continue
        said = [lines[at][len(head):]]       # behind the question, and on the lines below it, up to the next line a program wrote
        for x in lines[at + 1:] if not head.startswith("|") else []:
            if x in own or x.startswith("#") or any(x.startswith(h) for h in heads):
                break
            said.append(x)
        said, need = " ".join(said), 1 if head.startswith("|") or SHORT.search(q) else 3
        if ASK not in said and len(re.findall(r"[^\W\d_]{2,}|[0-9]+", said)) < need:
            out.append(f"no answer, or not in words: {head[:120]}")
    return out


def keep(film):
    """The film that is looked at, and what was measured of its sounds, stay beside the sheets, for the look after the mends: from the
    moment the page is begun, because a film may be made again before anybody has given a verdict. The sounds only when they were measured
    on this very file (another file's stand there until hitcheck.py has run on this one)."""
    if not (film.out / f"looked-{film.sha1}{film.final.suffix}").is_file():
        shutil.copyfile(film.final, film.out / f"looked-{film.sha1}{film.final.suffix}")
    if film.report("hits.json").get("file_sha1") == film.sha1 and film.report(kept_sounds(film.sha1)).get("file_sha1") != film.sha1:
        shutil.copyfile(film.checks / "hits.json", film.checks / kept_sounds(film.sha1))


def kept_sounds(sha1):
    """Where the sounds of a film that was looked at are kept, in its checks folder."""
    return f"review/looked-{sha1}-hits.json"


def again(film, page):
    """The part of the page that asks what a polish round changed; sets the page's file to the film as it is now."""
    text = page.read_text(encoding="utf-8")
    head, _ = P.read_header(page)
    before = (head or {}).get("file_sha1")
    if before == film.sha1:
        raise Refuse(f"{film.final.name} is the very film this page is about: --again comes after the mends")
    kept = film.out / f"looked-{before}{film.final.suffix}"
    if not kept.is_file():
        raise Refuse(f"the film that was looked at ({before}) was not kept ({P.rel(kept, film.root)}): make the review anew (move review.md away), or lay an older piece beside it (--beside)")
    if "## 9." not in text:
        raise Refuse("the page has no findings yet: the first look comes first")
    sounds = film.report(kept_sounds(before))
    was = {q["row"]: q for q in sounds.get("rows") or []} if sounds.get("file_sha1") == before else {}
    wrong, no = make(film), len(re.findall(r"(?m)^## Round ", text)) + 1
    lines, parts = compared(film, Kept(kept), "The mended film beside the one that was looked at", f"round{no}")
    p = [f"\n## Round {no}: after the mends"] + lines
    p += [f"- `{tool}` could not look: {why} What was looked at instead: {ASK}" for tool, why in wrong]
    if parts:
        rows = [q for q in film.report("filmcheck.json").get("places") or [] if any(a - 2 <= q.get("n", -9) <= b + 2 for a, b, _ in parts)]
        if rows:
            p += [f"- **What is sudden in these places** (`checks/filmcheck/`, rows {', '.join(str(q['row']) for q in rows)}): meant, or a fault: {ASK}"]
    moved = [(q, was[q["row"]]) for q in film.report("hits.json").get("rows") or [] if q["row"] in was and abs(q.get("phone", 0) - was[q["row"]].get("phone", 0)) >= 1]
    if moved:
        p += ["- **Sounds that stand otherwise now:** " + "; ".join(f"{q['row']} at {q['t']:.2f}: {o['word']} ({o.get('phone', 0):+.1f} dB) → {q['word']} ({q.get('phone', 0):+.1f} dB)" for q, o in moved) + f". As asked for? {ASK}"]
    if not was and film.report("hits.json").get("rows"):
        p += ["- The sounds of the film that was looked at were not measured: nothing here says which of them stand otherwise now."]
    p += [f"- **Each mended finding, large, old beside new** (its state in the table of step 9 says so now): {ASK}"]
    page.write_text(text.replace(f'"file_sha1": "{before}"', f'"file_sha1": "{film.sha1}"', 1).rstrip("\n") + "\n" + "\n".join(p) + "\n", encoding="utf-8")
    asked(film, "\n".join(p))
    keep(film)
    return no, parts


# ---------------------------------------------------------------- is it answered

def findings(page):
    """[{second, what, heavy, back, state}] of the page's last table, and what is wrong with it."""
    try:
        got = H.table(page, "9. The findings")
    except (OSError, KeyError, ValueError):
        return [], ["the page has no table \"9. The findings\""]
    out, wrong = [], []
    for r in got:
        v = {k: str(r.get(k, "")).strip() for k in ("#", "Second", "What a viewer sees", "How heavy", "Goes back to", "State")}
        if ASK in "".join(v.values()) or v["What a viewer sees"].lower() in ("none", "none."):
            continue
        no, heavy, state = v["#"] or "?", v["How heavy"].lower(), v["State"]
        word = state.split(":")[0].split(" ")[0].strip().lower()
        if heavy not in HEAVY:
            wrong.append(f"finding {no}: how heavy it is, is one of {', '.join(HEAVY)} (not \"{v['How heavy']}\")")
        if word not in STATES:
            wrong.append(f"finding {no}: its state is one of {', '.join(STATES)} (not \"{state}\")")
        if word == "stays" and len(WV.words(state)) < 4:
            wrong.append(f"finding {no} stays: say why, in at least three words")
        if word == "stays" and re.search(r"\bno (more )?time\b", state, re.I):
            wrong.append(f"finding {no} stays: \"no time\" is no reason (review-recipe.md §4)")
        if word == "stays" and heavy == "must" and "owner" not in state.lower():
            wrong.append(f"finding {no} is a \"must\": it is mended, or the video goes back; it stays only when the owner is told (\"stays: the owner is told: <why>\")")
        if not re.match(r"^(VP|SW)[0-9]+[a-z]?\b", v["Goes back to"]):
            wrong.append(f"finding {no}: name the function it goes back to (VP29, VP17 …), not \"{v['Goes back to']}\"")
        if len(WV.words(v["What a viewer sees"])) < 3:
            wrong.append(f"finding {no}: say what a viewer sees, in a sentence a mender can work with")
        out.append({"no": no, "second": v["Second"], "what": v["What a viewer sees"], "heavy": heavy, "back": v["Goes back to"], "state": word, "said": state})
    return out, wrong


def unanswered(film, page):
    """What the page still owes: [text]."""
    text = page.read_text(encoding="utf-8")
    head, _ = P.read_header(page)
    out = []
    if (head or {}).get("file_sha1") != film.sha1:
        out.append(f"the page is about another file than {film.final.name} as it is now: review.py {film.dir.name} --again shows what changed")
    where = ""
    for line in text.splitlines():
        if line.startswith("## "):
            where = line[3:]
        out += [f"{where}: {re.sub(r'[*`]', '', line).strip()[:140]}"] if ASK in line else []
    if "## 9." not in text:
        out.append("the steps 2 to 9 are not on the page yet: write step 1, then run review.py again")
    out += not_answered(film, text)
    m = re.search(r"\*\*Rows looked at:\*\*\s*([0-9]+) of ([0-9]+)", text)
    if m and m.group(1) != m.group(2):
        out.append(f"2. Every picture searched: {m.group(1)} of {m.group(2)} rows looked at")
    return out


def eye_owed(page, sha1):
    """What is owed of the fresh eye before the producer's pass on this very file (sha1), or None. The one who found a thing looks at its
    mend; the producer may say, on the record, why that is not needed (without_eye)."""
    got = [r for r in R.load(page) if r.get("function") == FUNCTION]
    eyes = [r for r in got if r.get("by") not in NOT_FRESH]
    how = f"review.py {Path(page).parent.name} --seen … --by reviewer"
    if not eyes:
        return f"no fresh eye has looked at the finished film: this format's rules ask for one before the producer ({how})"
    last = eyes[-1]
    if last.get("file_sha1") == sha1 and last.get("verdict") == "pass" or any(r.get("without_eye") and r.get("file_sha1") == sha1 for r in got):
        return None
    what = "has not seen the film as it is now" if last.get("file_sha1") != sha1 else f"said \"{last.get('verdict')}\" of this very film"
    return (f"the fresh eye {what} (its last word: {last.get('date')}): the one who found a thing looks at its mend ({how}); or the producer says why that is "
            f"not needed: --seen pass --by producer --without-eye \"<why>\"")


def wants_eye(head, root=P.ROOT):
    return P.rules_of((head or {}).get("format"), root).get("fresh_review") is True


def not_reviewed(pdir, final, root=P.ROOT, fresh=False):
    """Why a finished video has no review that counts, or None. fresh: the format wants an eye that made nothing of it, too."""
    page, name = Path(pdir) / "review.md", Path(pdir).name
    if not page.is_file():
        return f"no review of the finished film: run review.py {name} (plan/production/review-recipe.md §3)"
    head, problem = P.read_header(page)
    if problem or head.get("file_sha1") != P.sha1_of(final):
        return f"the review is of an older final file: look again at what changed (review.py {name} --again)"
    eye = eye_owed(page, P.sha1_of(final)) if fresh else None
    if eye:
        return eye
    last = R.latest(page, FUNCTION, root)
    if R.state(page, FUNCTION, root) != "pass" or (last or {}).get("by") != "producer":
        return f"the review has no pass of the producer as the page is now: review.py {name} --check, then --seen pass --by producer --note \"…\""
    return None


def owed(pdir, head, root=P.ROOT):
    """Why a finished video (its piece.md's header) may not be accepted yet, as far as the eyes go, or None: the review of the finished
    film; for a piece opened before there was one, the producer's look at the large frames (screening.py)."""
    final = Path(pdir) / str((head.get("files") or {}).get("final"))
    if not head.get("review"):
        return SC.not_seen(pdir, final, K.season_of(Path(pdir).name), root)
    return not_reviewed(pdir, final, root, wants_eye(head, root))


def main(argv=None, root=P.ROOT):
    ap = argparse.ArgumentParser(description=P.about(__doc__))
    ap.add_argument("piece")
    ap.add_argument("--beside")
    ap.add_argument("--make", action="store_true")
    ap.add_argument("--close")
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--seen", choices=("pass", "revise"))
    ap.add_argument("--by", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--without-eye", default="")
    a = ap.parse_args(argv)
    try:
        film = Film(a.piece, root)
        page = film.dir / "review.md"
        if a.close:
            for f, ns in close(film, a.close):
                print(f"MADE review {P.rel(f, root)}: picture {', '.join('#%d' % n for n in ns)} ({ns[len(ns) // 2] / film.fps:.2f} s)")
            print(json.dumps({"errors": 0}))
            return 0
        if a.check or a.seen or a.again:
            if not page.is_file():
                raise Refuse(f"no {P.rel(page, root)}: run review.py {film.dir.name} first")
            if a.again:
                no, parts = again(film, page)
                print(f"MADE review {P.rel(page, root)}: round {no}, " + ("another length" if parts is None else f"{len(parts)} places differ") + f"; next: look and answer, then review.py {film.dir.name} --check, then --seen")
                print(json.dumps({"errors": 0, "open": len(unanswered(film, page)), "findings": len(findings(page)[0])}))
                return 0
            owed, (found, wrong) = unanswered(film, page), findings(page)
            for x in owed + wrong if a.check else []:
                print(f"ASK review {x}")
            musts = [q for q in found if q["heavy"] == "must" and q["state"] == "open"]
            left = [q for q in found if q["state"] == "open"]
            if a.seen:
                if not re.fullmatch(r"[a-z][a-z-]*", a.by):
                    raise Refuse('--by says who looked: "reviewer" (a fresh eye), "producer" or "director"')
                if not WV.sentence(a.note):
                    raise Refuse("--note says what was seen, in a sentence: a review is a look, not a word")
                if (P.read_header(page)[0] or {}).get("file_sha1") != film.sha1:
                    raise Refuse(f"the page is about another file than {film.final.name} as it is now: a verdict is about the film that was looked at (review.py {film.dir.name} --again first)")
                if a.without_eye and (a.by != "producer" or a.seen != "pass" or not WV.sentence(a.without_eye)):
                    raise Refuse("--without-eye is the producer's, with --seen pass, and says in a sentence why the fresh eye need not look at the film as it is now")
                if a.seen == "pass" and (owed or wrong):
                    raise Refuse(f"{len(owed) + len(wrong)} places of the page are not answered: no pass yet (review.py {film.dir.name} --check names them; the first: {(owed + wrong)[0][:150]})")
                if a.seen == "pass" and musts:
                    raise Refuse(f"finding {musts[0]['no']} is a \"must\" and still open: {musts[0]['what'][:120]}")
                eye = eye_owed(page, film.sha1) if a.seen == "pass" and a.by == "producer" and wants_eye(film.head, root) and not a.without_eye else None
                if eye:
                    raise Refuse(eye)
                R.add(page, FUNCTION, a.by, a.seen, a.note.strip(), root, file_sha1=film.sha1, findings=len(found), open=len(left), **({"without_eye": a.without_eye.strip()} if a.without_eye else {}))
                keep(film)
                print(f"{a.seen.upper()} review {film.dir.name} by {a.by}: {P.plural(len(found), 'finding')}, {len(left)} open")
            print(json.dumps({"errors": 0 if a.seen else len(owed) + len(wrong), "open": len(left), "findings": len(found)}))
            return 1 if a.check and (owed or wrong) else 0
        if a.make:
            wrong = make(film)
            for tool, why in wrong:
                print(f"ERROR review {tool}: {why}")
            print(json.dumps({"errors": len(wrong)}))
            return 1 if wrong else 0
        if not page.is_file():
            made = cold(film.strip, film.w, film.h, film.out)
            page.write_text(first_page(film, a.beside), encoding="utf-8")
            asked(film, page.read_text(encoding="utf-8"), new=True)
            keep(film)
            print(f"MADE review {P.rel(page, root)} (step 1) and {P.plural(len(made), 'cold sheet')}: {P.rel(film.out / 'cold-1.jpg', root)} …")
            print(f"next: start `python3 src/prod/review.py {film.dir.name} --make` in the background, look at the cold sheets, write step 1, then run review.py {film.dir.name} again")
            print(json.dumps({"errors": 0, "open": 4, "findings": 0}))
            return 0
        text = page.read_text(encoding="utf-8")
        if "## 9." in text:
            raise Refuse(f"{P.rel(page, root)} has all its steps: --check says what is open. (A new final file: look again at what changed, on the same page)")
        if ASK in text:
            raise Refuse("step 1 is not written yet: the cold look comes first, before the page says anything about what was meant")
        head, _ = P.read_header(page)
        older = a.beside or (head or {}).get("beside")
        if (head or {}).get("file_sha1") != film.sha1:        # made again before anything but the cold look was written: the page goes on with this film
            text = text.replace(f'"file_sha1": "{(head or {}).get("file_sha1")}"', f'"file_sha1": "{film.sha1}"', 1).rstrip("\n") + "\n\n*(The film was made again after this first look; the steps below are about the film as it is now.)*\n"
        wrong = make(film)
        if a.beside:
            text = re.sub(r'(?m)^  "beside": .*$', f'  "beside": "{a.beside}"', text, count=1)
        later = later_pages(film, wrong, compared(film, Film(older, root), f"Beside {older}")[0] if older else [])
        page.write_text(text.rstrip("\n") + "\n" + later, encoding="utf-8")
        asked(film, later)
        keep(film)
        for tool, why in wrong:
            print(f"ASK review {tool} could not look: {why}")
        owed = unanswered(film, page)
        print(f"MADE review {P.rel(page, root)}: steps 2 to 9, {len(owed)} places to answer")
        print(f"next: look and answer (plan/production/review-recipe.md §3), then review.py {film.dir.name} --check, then --seen pass|revise --by <who> --note \"…\"")
        print(json.dumps({"errors": 0, "open": len(owed), "findings": 0}))
        return 0
    except Running as e:
        now = {"file_sha1": film.sha1, "scene_sha1": P.scene_sha1(film.dir)}
        there = [name for name, _, key in measures(film) if film.report(name).get(key) == now[key]]
        print(f"WAIT review {film.dir.name}: its search is running since {e}; nothing is started a second time, and the page is as it was. "
              f"Ready so far: {', '.join(there) or 'none'}, of {len(measures(film))} reports. When it has ended, give this command again")
        print(json.dumps({"errors": 0, "waits": True}))
        return 1
    except (Refuse, F.CannotLook, subprocess.CalledProcessError, ValueError, KeyError) as e:
        print(f"ERROR review - {e}")
        print(json.dumps({"errors": 1}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
