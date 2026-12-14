"""Per-frame camera motion curve.

Usage: python -I camera_curve.py <video> <out_prefix>
Writes <out_prefix>.csv (per frame: zoom rate, pan x/y in % of frame per
second, roll deg/s, inlier ratio, blur) and <out_prefix>.png (graph).
"""
import csv
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, prefix = sys.argv[1], sys.argv[2]
cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
AW, AH = 270, 480
rows = []
prev = None
i = 0
while True:
    ok, f = cap.read()
    if not ok:
        break
    g = cv2.cvtColor(cv2.resize(f, (AW, AH), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    blur = cv2.Laplacian(g, cv2.CV_64F).var()  # low = motion-blurred / soft
    rec = {"frame": i, "t": i / fps, "zoom_ps": 0.0, "pan_x_ps": 0.0, "pan_y_ps": 0.0,
           "roll_ps": 0.0, "inliers": 1.0, "sharpness": blur}
    if prev is not None:
        p0 = cv2.goodFeaturesToTrack(prev, 400, 0.01, 5)
        if p0 is not None and len(p0) >= 15:
            p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p0, None, winSize=(21, 21), maxLevel=4)
            a, b = p0[st == 1], p1[st == 1]
            if len(a) >= 15:
                M, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=2.0)
                if M is not None:
                    s = float(np.hypot(M[0, 0], M[1, 0]))
                    rec["zoom_ps"] = (s - 1.0) * fps * 100           # % size change per second
                    rec["pan_x_ps"] = -M[0, 2] / AW * fps * 100       # + = camera pans right
                    rec["pan_y_ps"] = M[1, 2] / AH * fps * 100        # + = camera tilts up
                    rec["roll_ps"] = float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))) * fps
                    rec["inliers"] = float(inl.mean()) if inl is not None else 0.0
    rows.append(rec)
    prev = g
    i += 1

with open(prefix + ".csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    for r in rows:
        w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})

# ---- graph ----
def smooth(x, k=5):
    x = np.asarray(x, float)
    return np.convolve(x, np.ones(k) / k, mode="same")

n = len(rows)
series = [
    ("zoom %/s (+ push in)", smooth([r["zoom_ps"] for r in rows]), (255, 210, 0), 60),
    ("pan x %/s (+ right)", smooth([r["pan_x_ps"] for r in rows]), (0, 200, 255), 150),
    ("tilt y %/s (+ up)", smooth([r["pan_y_ps"] for r in rows]), (255, 90, 200), 150),
    ("roll deg/s", smooth([r["roll_ps"] for r in rows]), (120, 255, 120), 60),
    ("sharpness (low = blur)", smooth([r["sharpness"] for r in rows]), (230, 230, 230), None),
]
PW, PH = 2400, 260
img = Image.new("RGB", (PW, PH * len(series) + 40), (18, 18, 22))
d = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("arial.ttf", 18)
except OSError:
    font = ImageFont.load_default()
for si, (name, y, col, clip) in enumerate(series):
    top = si * PH + 30
    mid = top + PH // 2
    lim = clip if clip else max(1e-6, float(np.percentile(y, 99)))
    d.line([(0, mid), (PW, mid)] if clip else [(0, top + PH - 10), (PW, top + PH - 10)], fill=(70, 70, 80))
    pts = []
    for k in range(n):
        x = k / max(1, n - 1) * (PW - 1)
        v = max(-lim, min(lim, y[k]))
        yy = mid - v / lim * (PH / 2 - 14) if clip else (top + PH - 10) - v / lim * (PH - 30)
        pts.append((x, yy))
    d.line(pts, fill=col, width=2)
    d.text((8, top + 2), f"{name}  (clip +/-{lim:.0f})" if clip else name, fill=col, font=font)
for sec in range(0, int(n / fps) + 1):
    x = sec * fps / max(1, n - 1) * (PW - 1)
    d.line([(x, 20), (x, PH * len(series) + 30)], fill=(45, 45, 55) if sec % 5 else (90, 90, 100))
    if sec % 5 == 0:
        d.text((x + 2, 2), f"{sec}s", fill=(200, 200, 200), font=font)
img.save(prefix + ".png")
print("frames", n, "->", prefix + ".csv / .png")
