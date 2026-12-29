#!/usr/bin/env python3
"""safebox.py: draw the format's safe box and text zones on frames of a finished file (maker check M5:
plan/production/maker-checklist.md §5).

usage: python3 src/prod/safebox.py <final.mp4> <format_id> <t1,t2,…> <out_dir>
       python3 src/prod/safebox.py <p01.png | p01.jpg> photo - <out_dir>      (a photo panel: one image)

Who runs it: the maker, on the FINAL file (with captions), at each text event's time.
For each time t it writes <out_dir>/zones_<t>.png (a photo panel: zones_<name>.png): that frame with the safe box
in red and every text zone in yellow, from the format header (safe, zones; for a photo also grid_safe_x, the
centre 3:4 area, in cyan). It uses ffmpeg drawbox, as the M5 command in the maker checklist does.
The frame size must be the format's canvas. It replaces its own zones_*.png images of the same names.
Look at the images: each caption must sit inside its yellow band, and inside the red box.
"""
import sys

sys.dont_write_bytecode = True

import argparse                          # noqa: E402
import json                              # noqa: E402
import subprocess                        # noqa: E402
from pathlib import Path                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))        # the libraries both modules share
import prodlib as P                      # noqa: E402

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}
SAFE = "color=red@0.9:t=4"               # the M5 command's colours and line widths (maker checklist §5)
ZONE = "color=yellow@0.6:t=3"
GRID = "color=cyan@0.6:t=3"


def probe(path, rep):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(path)],
                       capture_output=True, text=True)
    if r.returncode:
        P.die(rep, "file", "-", f"ffprobe can't read {path}: {r.stderr.strip()}")
    d = json.loads(r.stdout)
    s = (d.get("streams") or [{}])[0]
    dur = (d.get("format") or {}).get("duration")
    return s.get("width"), s.get("height"), float(dur) if dur not in (None, "N/A") else None


def boxes(fmt):
    """The drawbox filters: the safe box, each zone over the safe box's width, and (photo) the grid-safe area."""
    w, h = fmt["canvas"]
    s = fmt["safe"]
    x, y, bw, bh = s["left"], s["top"], w - s["left"] - s["right"], h - s["top"] - s["bottom"]
    out = [f"drawbox=x={x}:y={y}:w={bw}:h={bh}:{SAFE}"]
    for name, (z0, z1) in fmt["zones"].items():
        out.append(f"drawbox=x={x}:y={z0}:w={bw}:h={z1 - z0}:{ZONE}")
    if fmt.get("grid_safe_x"):
        g0, g1 = fmt["grid_safe_x"]
        out.append(f"drawbox=x={g0}:y=0:w={g1 - g0}:h={h}:{GRID}")
    return ",".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="safebox.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Draw the format's safe box (red) and text zones (yellow) on frames of a finished file, as maker\n"
                    "check M5 says. Who runs it: the maker. Writes <out_dir>/zones_<t>.png (it replaces old\n"
                    "images of the same name). A photo panel: one image, zones_<name>.png, with the centre 3:4 area in cyan.",
        epilog="examples (P = content/ab-s01/ab-s01e001/ab-s01e001-short-v1):\n"
               "  python3 src/prod/safebox.py $P/renders/ab-s01e001-short-v1.mp4 short 1.0,8.0,11.0 $P/checks\n"
               "  python3 src/prod/safebox.py <photo piece>/renders/p01.png photo - <photo piece>/checks")
    ap.add_argument("final", help="the final file (with captions), or a photo panel image")
    ap.add_argument("format", help="the format id: short, long or photo")
    ap.add_argument("times", help="seconds, comma-separated, e.g. 1.0,8.0 ('-' for a photo panel image)")
    ap.add_argument("out_dir", help="where the images go, e.g. <piece>/checks")
    args = ap.parse_args(argv)
    rep = P.Report()
    try:
        fmt, fpath = P.load_component("format", args.format)
    except P.ComponentError as e:
        P.die(rep, "format", args.format, str(e))
    src = Path(args.final)
    if not src.is_file():
        P.die(rep, "file", "-", f"no file {src}")
    w, h, dur = probe(src, rep)
    if [w, h] != list(fmt["canvas"]):
        P.die(rep, "size", "-", f"{src.name} is {w}x{h}, but the {args.format} canvas is "
                                f"{'x'.join(map(str, fmt['canvas']))}: the boxes would be in the wrong place")
    vf = boxes(fmt)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    jobs = []
    if src.suffix.lower() in IMAGE_SUFFIXES:
        if args.times not in ("-", "0", "0.0"):
            rep.info("times", "-", "a still image has one frame: the times are not used")
        jobs.append((None, out / f"zones_{src.stem}.png"))
    else:
        for t in [x.strip() for x in args.times.split(",") if x.strip()]:
            try:
                cs = P.hs(t)
            except ValueError:
                rep.error("args", t, "a time is a number of seconds, e.g. 8.0")
                continue
            if cs < 0 or (dur is not None and cs / 100 >= dur):
                rep.error("frame", t, f"{P.secs(cs)} s is outside the file (0-{dur:.2f} s)")
                continue
            jobs.append((cs, out / f"zones_{P.secs(cs)}.png"))
    if not jobs and not rep.errors:
        rep.error("args", "-", "no times given")
    for cs, png in jobs:
        cmd = ["ffmpeg", "-v", "error", "-y"] + (["-ss", P.secs(cs)] if cs is not None else []) + \
              ["-i", str(src), "-frames:v", "1", "-update", "1", "-vf", vf, str(png)]
        if png.exists():
            png.unlink()
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode or not png.is_file():
            rep.error("frame", P.secs(cs) if cs is not None else src.name,
                      f"ffmpeg wrote no frame: {r.stderr.strip() or 'no frame at this time'}")
            continue
        print(f"wrote {png}")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
