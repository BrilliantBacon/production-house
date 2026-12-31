"""Auto-reframe 16:9 → 9:16 following the subject.
Usage (needs an environment with torch + torchvision + opencv):
    <venv>/bin/python -I src/video/reframe.py in.mp4 out_916.mp4 debug.jpg [detect|motion]
detect (default) = torchvision Faster R-CNN (COCO) finds a person or an animal (WANT) per frame on the GPU (~25 s for 19 s of 1080p).
motion          = background subtraction; fails when the camera moves (about 2 of 6 frames right, detect about 5 of 6).
Pass 2 smooths the path offline (~0.6 s, looks ahead like an operator), clamps to the frame, crops at full height → 1080×1920 NVENC.
debug.jpg = 8 frames with the chosen crop (yellow) and subject point (red): LOOK at it before trusting the output.
Keeps no audio: add sound/captions afterwards with finish.sh.
"""
import subprocess
import sys

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d

src, dst, dbg = sys.argv[1:4]
cap = cv2.VideoCapture(src)
fps, W, H = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
cw = int(round(H * 9 / 16)) // 2 * 2  # crop width for 9:16 at full height
MODE = sys.argv[4] if len(sys.argv) > 4 else "detect"
xs, ws, frames = [], [], []
while True:
    ok, f = cap.read()
    if not ok:
        break
    frames.append(f)
if MODE == "detect":
    import torch
    from torchvision.models.detection import fasterrcnn_resnet50_fpn_v2, FasterRCNN_ResNet50_FPN_V2_Weights
    model = fasterrcnn_resnet50_fpn_v2(weights=FasterRCNN_ResNet50_FPN_V2_Weights.DEFAULT).eval().cuda().half()
    WANT = {1, *range(16, 26)}  # COCO: a person, or any animal
    prev, small = W / 2, (960, 540)                                              # what the model looks at
    with torch.no_grad():
        for i in range(0, len(frames), 8):
            batch = [torch.from_numpy(cv2.cvtColor(cv2.resize(f, small), cv2.COLOR_BGR2RGB)).permute(2, 0, 1).cuda().half() / 255
                     for f in frames[i:i + 8]]
            for out in model(batch):
                best = None
                for b, l, sc in zip(out["boxes"].float().cpu().numpy(), out["labels"].cpu().numpy(), out["scores"].float().cpu().numpy()):
                    if int(l) in WANT and sc > 0.5:
                        cx = (b[0] + b[2]) / 2 * W / small[0]                    # in px of the film
                        area = (b[2] - b[0]) * (b[3] - b[1])
                        # prefer confident, big subjects, and continuity with the previous position
                        key = sc * area / (1 + abs(cx - prev) / W * 3)
                        if best is None or key > best[0]:
                            best = (key, cx)
                if best:
                    prev = best[1]
                    xs.append(best[1]); ws.append(1e6)
                else:
                    xs.append(np.nan); ws.append(0.0)
else:
    bg = cv2.createBackgroundSubtractorMOG2(history=120, varThreshold=40, detectShadows=False)
    for f in frames:
        small = cv2.resize(f, (W // 4, H // 4))
        m = bg.apply(cv2.GaussianBlur(small, (5, 5), 0))
        m = cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((7, 7), np.uint8))
        n, lab, stats, cent = cv2.connectedComponentsWithStats(m)
        blobs = [(stats[i, cv2.CC_STAT_AREA], cent[i][0] * 4) for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > 150]
        if blobs:
            a = np.array(blobs); top = a[np.argsort(-a[:, 0])[:3]]
            xs.append(float((top[:, 0] * top[:, 1]).sum() / top[:, 0].sum())); ws.append(float(top[:, 0].sum()))
        else:
            xs.append(np.nan); ws.append(0.0)
xs = np.array(xs)
# hold the last known subject position through frames with no detection, start at centre
last = W / 2
for i in range(len(xs)):
    if np.isnan(xs[i]) or ws[i] < 400:
        xs[i] = last
    else:
        last = xs[i]
path = gaussian_filter1d(xs, sigma=fps * 0.6)  # ~0.6 s smoothing, centred (looks ahead)
x0 = np.clip(path - cw / 2, 0, W - cw).astype(int)

ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                       "-s", f"{cw}x{H}", "-r", str(fps), "-i", "-", "-vf", "scale=1080:1920:flags=lanczos",
                       "-c:v", "h264_nvenc", "-cq", "20", "-pix_fmt", "yuv420p", dst], stdin=subprocess.PIPE)
for f, x in zip(frames, x0):
    ff.stdin.write(np.ascontiguousarray(f[:, x:x + cw]).tobytes())
ff.stdin.close()
ff.wait()

# debug sheet: 8 frames with the crop window drawn
idx = np.linspace(0, len(frames) - 1, 8).astype(int)
tiles = []
for i in idx:
    f = frames[i].copy()
    cv2.rectangle(f, (int(x0[i]), 0), (int(x0[i]) + cw, H - 1), (0, 255, 255), 8)
    cv2.circle(f, (int(xs[i]), H // 2), 18, (0, 0, 255), -1)
    tiles.append(cv2.resize(f, (480, 270)))
cv2.imwrite(dbg, np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])]))
print(f"{len(frames)} frames, crop {cw}x{H} → 1080x1920, path range x={x0.min()}..{x0.max()}")
