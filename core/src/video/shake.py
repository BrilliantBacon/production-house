"""Camera-shake meter: mean frame-to-frame global shift and jitter (px at 480p) via phase correlation.
Usage: <venv>/bin/python -I src/video/shake.py before.mp4 after.mp4   (compare stabilization settings)
Tested: handheld clip 2.52 jitter → vidstab smoothing=20: 1.96 → smoothing=60+optzoom: 1.25.
"""
import sys, cv2, numpy as np
def shake(p):
    cap, prev, d = cv2.VideoCapture(p), None, []
    while True:
        ok, f = cap.read()
        if not ok: break
        g = np.float32(cv2.cvtColor(cv2.resize(f, (854, 480)), cv2.COLOR_BGR2GRAY))
        if prev is not None:
            (dx, dy), _ = cv2.phaseCorrelate(prev, g); d.append(np.hypot(dx, dy))
        prev = g
    d = np.array(d); jit = np.abs(np.diff(d))   # jitter = change of motion between frames (shake, not pans)
    return d.mean(), jit.mean()
for p in sys.argv[1:]:
    m, j = shake(p); print(f"{p.split('/')[-1]:<16} mean motion {m:5.2f} px/frame   jitter {j:5.2f}")
