#!/usr/bin/env python3
"""measure.py: measure a finished video; print ONE JSON line with what piece.md "measured" takes (checks M8, M10).

usage: python3 src/video/measure.py <final.mp4> [key=value ...]
       finish.sh runs it as its last step. Each key=value is added to the line (a value that starts with { is read
       as JSON; an empty value becomes null). The maker can also run it on any final file.

keys:
  out                          the file measured
  duration_s, frames, fps      the video stream (ffprobe)
  size                         [width, height] in px
  bytes                        the file size
  lufs, tp_db                  integrated loudness and true peak of the sound (ffmpeg ebur128, as check M8);
                               null when the file has no sound
  frame0, median               check M10: the mean brightness (0-255) of frame 0 and of the median frame, measured
                               exactly as the format's one command: a 270x480 full-range gray copy of every frame
                               (480x270 for a landscape video: the long format's measure_scale)
  frame0_ratio                 frame0 / median
  frame0_pass                  frame0 >= median / 2 (format.first_frame.min_ratio = 0.5)
"""
import json
import os
import statistics
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loudness import measure as measure_sound  # noqa: E402


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate,nb_frames,duration", "-of", "json", path],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"measure.py: ffprobe could not read {path}: {r.stderr.strip()}")
    streams = json.loads(r.stdout)["streams"]
    v = next((s for s in streams if s["codec_type"] == "video"), None)
    if v is None:
        sys.exit(f"measure.py: {path} has no video stream")
    return v, any(s["codec_type"] == "audio" for s in streams)


def frame_means(path, w, h):
    """Mean gray level of every frame: the M10 command (scale, area, tv -> pc range, gray), read one frame at a time."""
    sw, sh = (480, 270) if w > h else (270, 480)
    n = sw * sh   # 129600 either way
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf",
                          f"scale={sw}:{sh}:flags=area:in_range=tv:out_range=pc,format=gray", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    m = []
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        m.append(sum(b) / n)
    if p.wait():
        sys.exit(f"measure.py: ffmpeg could not decode {path}")
    return m


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) >= 2 else 2)
    path = sys.argv[1]
    if not os.path.isfile(path):
        sys.exit(f"measure.py: no such file: {path}")
    v, has_sound = probe(path)
    w, h = int(v["width"]), int(v["height"])
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    fps = num / den
    m = frame_means(path, w, h)
    frames = int(v["nb_frames"]) if v.get("nb_frames", "").isdigit() else len(m)
    if frames != len(m):
        print(f"measure.py: note: the file says {frames} frames, {len(m)} were decoded", file=sys.stderr)
    med = statistics.median(m) if m else 0.0
    d = {"out": path,
         "duration_s": round(float(v["duration"]), 3) if v.get("duration") else round(frames / fps, 3),
         "frames": frames,
         "fps": int(fps) if fps == int(fps) else round(fps, 3),
         "size": [w, h],
         "bytes": os.path.getsize(path),
         "lufs": None, "tp_db": None}
    if has_sound:
        i, tp = measure_sound(path)
        d["lufs"], d["tp_db"] = round(i, 1), round(tp, 1)
    d.update(frame0=round(m[0], 1) if m else None, median=round(med, 1),
             frame0_ratio=round(m[0] / med, 3) if m and med else None,
             frame0_pass=bool(m) and m[0] >= med / 2)
    for kv in sys.argv[2:]:
        k, _, val = kv.partition("=")
        d[k] = json.loads(val) if val.startswith("{") else (val if val != "" else None)
    print(json.dumps(d, ensure_ascii=False))


if __name__ == "__main__":
    main()
