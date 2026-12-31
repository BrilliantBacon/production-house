"""pictures.py: a picture held by what an eye could see in it, and an old picture shown beside a new one
(rigcheck.py: the kept pictures of a build lot and the old videos' frames; function VP7 check_build).

**Why not byte by byte:** the same files drawn twice do not give the same file. Where soft light lies over a picture, the
graphics card rounds a few pixels otherwise from one drawing to the next (by at most 5 steps of 255, on at most 200 or so of
2 million pixels). An eye sees none of it, and a check of the bytes calls other pictures changed every time.

**The small print** of a picture is about 4 KB of text, small enough for git. It holds two kinds of numbers:
- of each tile of 60 x 60 px, its mean colour. It finds a colour a few steps off, on a patch as small as 30 px;
- of each tile of 120 x 120 px, four sums of its pixels, each with its own fixed plus or minus (the same in every picture).
  They find what a mean cannot: a line that moves inside its tile leaves the mean as it was, and turns the sums over.
A picture looks the same when no tile's mean is off by more than MEAN_LIMIT and no sum by more than SUM_LIMIT.

How the numbers were found (some sixty pictures of a kit, with this program; small changes planted in each):
    the noise between two drawings    no picture called changed (the mean 0.009 off at most, a sum 0.28)
    a line of 24 px, one px over      found in 99 of 100      a thin line (1.5 px wide), one px over   100
    a drop of 8 x 14 px, 3 px lower   found in 100            a patch of 30 or 60 px, 2 to 3 steps off  100
    a patch of 16 px, 4 steps off     86                      a patch of 10 px, 8 steps off              72
    and in a kit's own code: thin lines 1 px lower, small shapes 3 px lower and one colour 3 steps lighter on every picture they
    touch, a thin line 0.3 px thicker at its root on 27 of 28
The mean colour alone finds the moved line in 52 of 100 and the thin one in 1: so the sums.
"""
import base64
import functools
import hashlib
import struct
import subprocess
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import ownpython                         # noqa: E402,F401  (first: the house's own Python, which has numpy)
import numpy as np                       # noqa: E402

TILE, MEAN_STEP, MEAN_LIMIT = 60, 0.125, 0.2           # px; the step its numbers are written in; how far off is still the same
WIDE, SUMS, SUM_STEP, SUM_LIMIT = 2 * TILE, 4, 0.5, 1.2
CELL, GAP, ROWS = (640, 360), 6, 3                      # a page of old beside new: its cells, the space between them, its rows
MARK = (255, 47, 160)                                   # the box round what changed


def pixel_hash(a):
    """The short hash of a picture's pixels: the name of the very picture somebody looked at (a view's still: herocheck.py)."""
    return hashlib.sha1(a.tobytes()).hexdigest()[:12]


def pixels(path):
    """(height, width, 3) of a picture file, by ffmpeg (the house needs no picture library). ValueError when it is none."""
    with open(path, "rb") as f:
        head = f.read(24)
    size = struct.unpack(">II", head[16:]) if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) == 24 else subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True).stdout.strip().split(",")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if len(size) < 2 or not raw:
        raise ValueError(f"{path} is not a picture that can be read")
    return np.frombuffer(raw, np.uint8).reshape(int(size[1]), int(size[0]), 3)


def save(a, path):
    """Save a picture (h, w, 3), or a black shape (h, w), for the eye."""
    fmt = "gray" if a.ndim == 2 else "rgb24"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", fmt, "-s", f"{a.shape[1]}x{a.shape[0]}", "-i", "-", "-q:v", "2", str(path)],
                   input=a.tobytes(), capture_output=True)


# ---------------------------------------------------------------- the small print
@functools.lru_cache(maxsize=1)
def signs():
    """The fixed plus and minus of the sums: SUMS patterns over a wide tile and its three colours. They come from a hash, not
    from a library's dice: the print of today must still be read by the numpy of next year."""
    n = SUMS * WIDE * WIDE * 3
    bits = np.unpackbits(np.frombuffer(b"".join(hashlib.sha256(b"pictures.py %d" % i).digest() for i in range(n // 256 + 1)), np.uint8))
    s = bits[:n].reshape(SUMS, WIDE, WIDE, 3) * 2.0 - 1
    return s - s.mean(axis=(1, 2), keepdims=True)       # a flat colour gives nothing: that is the mean's to say


def tiles(a, size):
    """The picture cut into tiles: (rows, columns, size, size, 3). A tile that hangs over the edge repeats the last pixels."""
    h, w = (-(-n // size) * size for n in a.shape[:2])
    a = np.pad(a, ((0, h - a.shape[0]), (0, w - a.shape[1]), (0, 0)), mode="edge")
    return a.reshape(h // size, size, w // size, size, 3).transpose(0, 2, 1, 3, 4)


def numbers(a):
    """((width, height), the mean colour of each tile, the sums of each wide tile) of a picture."""
    a = a.astype(np.float64)
    return (a.shape[1], a.shape[0]), tiles(a, TILE).mean(axis=(2, 3)), np.tensordot(tiles(a, WIDE), signs(), axes=((2, 3, 4), (1, 2, 3))) / WIDE


def small_print(a):
    """The small print of a picture, as text."""
    (w, h), mean, sums = numbers(a)
    flat = np.concatenate([np.round(v / step).transpose(2, 0, 1).ravel() for v, step in ((mean, MEAN_STEP), (sums, SUM_STEP))]).astype("<i2")
    return f"{w}x{h} " + base64.b85encode(zlib.compress(np.diff(flat, prepend=np.int16(0)).astype("<i2").tobytes(), 9)).decode("ascii")


def unpack(text):
    """The numbers of a small print."""
    size, _, body = text.partition(" ")
    w, h = (int(n) for n in size.split("x"))
    flat = np.cumsum(np.frombuffer(zlib.decompress(base64.b85decode(body)), "<i2"), dtype=np.int16)
    shapes, out = [(3, -(-h // TILE), -(-w // TILE)), (SUMS, -(-h // WIDE), -(-w // WIDE))], []
    for shape, step in zip(shapes, (MEAN_STEP, SUM_STEP)):
        n = shape[0] * shape[1] * shape[2]
        out.append(flat[:n].reshape(shape).transpose(1, 2, 0) * step)
        flat = flat[n:]
    return (w, h), *out


def flat(text):
    """The numbers of a small print in one row, each as a part of what is still the same: two pictures of one size look the
    same when no two of these are more than 1 apart (for a list of many prints; differs() says where)."""
    size, mean, sums = unpack(text)
    return size, np.concatenate([mean.ravel() / MEAN_LIMIT, sums.ravel() / SUM_LIMIT])


def differs(kept, now):
    """Where a picture no longer looks like the one of the small print `kept`: [(x, y, width, height)] in its px, the biggest
    difference first; [] when an eye could not tell them apart. now: the picture, or its small print."""
    size, mean, sums = unpack(kept)
    size2, mean2, sums2 = unpack(now) if isinstance(now, str) else numbers(now)
    if size != size2:
        return [(0, 0, *size2)]
    far = np.abs(mean - mean2).max(axis=2) / MEAN_LIMIT
    wide = np.kron(np.abs(sums - sums2).max(axis=2) / SUM_LIMIT, np.ones((2, 2)))[:far.shape[0], :far.shape[1]]
    far = np.maximum(far, wide)
    if far.max() <= 1:
        return []
    from scipy import ndimage as nd
    lab, _ = nd.label(far > 1, structure=np.ones((3, 3)))
    found = sorted(nd.find_objects(lab), key=lambda s: -far[s].max())
    return [(s[1].start * TILE, s[0].start * TILE, min(size[0], s[1].stop * TILE) - s[1].start * TILE,
             min(size[1], s[0].stop * TILE) - s[0].start * TILE) for s in found]


def where(places, most=3):
    """The places of differs() in words."""
    said = [f"x {x}-{x + w}, y {y}-{y + h}" for x, y, w, h in places[:most]]
    return "; ".join(said) + (f"; {len(places) - most} more" if len(places) > most else "")


# ---------------------------------------------------------------- old beside new
def fit(a, size):
    """A picture scaled into a cell of (width, height), whole, on white."""
    k = min(size[0] / a.shape[1], size[1] / a.shape[0])
    w, h = max(2, round(a.shape[1] * k)), max(2, round(a.shape[0] * k))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{a.shape[1]}x{a.shape[0]}", "-i", "-", "-vf",
                          f"scale={w}:{h}:flags={'area' if k < 1 else 'neighbor' if k > 3 else 'bicubic'}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         input=np.ascontiguousarray(a).tobytes(), capture_output=True).stdout
    out = np.full((size[1], size[0], 3), 255, np.uint8)
    y, x = (size[1] - h) // 2, (size[0] - w) // 2
    out[y:y + h, x:x + w] = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
    return out


def boxed(a, places):
    """The picture with a box round each place."""
    a, t = a.copy(), max(2, a.shape[1] // 400)
    for x, y, w, h in places:
        x0, y0, x1, y1 = max(0, x - t), max(0, y - t), min(a.shape[1], x + w + t), min(a.shape[0], y + h + t)
        a[y0:y0 + t, x0:x1] = a[y1 - t:y1, x0:x1] = a[y0:y1, x0:x0 + t] = a[y0:y1, x1 - t:x1] = MARK
    return a


def cut(a, place):
    """The part of a picture round a place, in the shape of a cell: twice as large on the page when the place is small."""
    x, y, w, h = place
    k = max(w * 1.5 / CELL[0], h * 1.5 / CELL[1], .5)
    cw, ch = min(a.shape[1], round(CELL[0] * k)), min(a.shape[0], round(CELL[1] * k))
    x0, y0 = (min(max(0, round(c - s / 2)), full - s) for c, s, full in ((x + w / 2, cw, a.shape[1]), (y + h / 2, ch, a.shape[0])))
    return a[y0:y0 + ch, x0:x0 + cw]


def beside(rows, path):
    """A page for the eye: one row a picture: the new picture whole, with a box round each place that changed; the old one
    round the biggest of them; the new one there. rows: [(the old picture or None, the new one, its places)]."""
    page = np.full((len(rows) * (CELL[1] + GAP) - GAP, 3 * CELL[0] + 2 * GAP, 3), 255, np.uint8)
    for i, (old, new, places) in enumerate(rows):
        places = places or [(0, 0, new.shape[1], new.shape[0])]
        cells = [fit(boxed(new, places), CELL), None if old is None else fit(cut(old, places[0]), CELL), fit(cut(new, places[0]), CELL)]
        for j, c in enumerate(cells):
            if c is not None:
                page[i * (CELL[1] + GAP):i * (CELL[1] + GAP) + CELL[1], j * (CELL[0] + GAP):j * (CELL[0] + GAP) + CELL[0]] = c
    save(page, path)
