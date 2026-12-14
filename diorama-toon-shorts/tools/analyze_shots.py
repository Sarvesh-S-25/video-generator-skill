"""Shot-by-shot style extractor.

Usage: python -I analyze_shots.py <video> <out_dir>

Per shot it measures:
  * cut frames (adaptive pixel + histogram spikes)
  * camera move: global similarity transform from tracked background points
    -> zoom factor, pan/tilt in % of frame, roll in degrees
  * acting energy: optical-flow magnitude left after removing the camera move
  * lighting/colour: key (mean luma), contrast, highlight/shadow clip, saturation,
    warm-cool balance, 6-colour palette
and writes shots.json, an overview sheet, and per-shot first/mid/last sheets.
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)

cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
AW, AH = 270, 480  # analysis size (keeps 9:16)
frames = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    frames.append(cv2.resize(f, (AW, AH), interpolation=cv2.INTER_AREA))
cap.release()
n = len(frames)
if n == 0:
    sys.exit("could not decode video")

# ---------- cut detection ----------
tiny = [cv2.resize(f, (54, 96), interpolation=cv2.INTER_AREA).astype(np.int16) for f in frames]
pix = np.zeros(n)
hst = np.zeros(n)
prev_h = None
for i, f in enumerate(frames):
    hsv = cv2.cvtColor(cv2.resize(f, (90, 160)), cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1], None, [32, 16], [0, 180, 0, 256])
    cv2.normalize(h, h)
    if i:
        pix[i] = np.mean(np.abs(tiny[i] - tiny[i - 1]))
        hst[i] = 1 - cv2.compareHist(h, prev_h, cv2.HISTCMP_CORREL)
    prev_h = h

cuts = [0]
for i in range(1, n):
    lo, hi = max(1, i - 10), min(n, i + 11)
    neigh = np.concatenate([pix[lo:i], pix[i + 1:hi]])
    base = np.median(neigh) if len(neigh) else 0
    score = pix[i] / (base + 1.0)
    if (score > 3.0 and pix[i] > 10) or (hst[i] > 0.5 and pix[i] > 8):
        if i - cuts[-1] >= 6:  # ignore flicker inside 0.2 s
            cuts.append(i)
bounds = cuts + [n]


# ---------- per-shot measurements ----------
def camera_and_acting(a, b):
    """Accumulate global similarity transform over frames [a, b)."""
    zoom, tx, ty, rot = 1.0, 0.0, 0.0, 0.0
    resid = []
    per_frame = []
    for i in range(a + 1, b):
        g0 = cv2.cvtColor(frames[i - 1], cv2.COLOR_BGR2GRAY)
        g1 = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
        p0 = cv2.goodFeaturesToTrack(g0, 300, 0.01, 6)
        if p0 is None or len(p0) < 12:
            continue
        p1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p0, None)
        good0, good1 = p0[st == 1], p1[st == 1]
        if len(good0) < 12:
            continue
        M, inl = cv2.estimateAffinePartial2D(good0, good1, method=cv2.RANSAC,
                                             ransacReprojThreshold=1.5)
        if M is None:
            continue
        s = float(np.hypot(M[0, 0], M[1, 0]))
        r = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
        zoom *= s
        tx += M[0, 2] / AW * 100
        ty += M[1, 2] / AH * 100
        rot += r
        per_frame.append((s, M[0, 2], M[1, 2], r))
        # acting = motion of points the camera model does not explain
        pred = (good0 @ M[:, :2].T) + M[:, 2]
        err = np.linalg.norm(good1 - pred, axis=1)
        outl = err[err > 1.5]
        resid.append(float(np.mean(outl)) * len(outl) / len(err) if len(outl) else 0.0)
    shake = 0.0
    if len(per_frame) > 4:
        txs = np.array([p[1] for p in per_frame])
        shake = float(np.std(np.diff(txs)))  # jitter of the pan speed
    return zoom, tx, ty, rot, (float(np.mean(resid)) if resid else 0.0), shake


def classify(zoom, tx, ty, rot, shake, dur):
    moves = []
    if zoom > 1.03:
        moves.append(f"push-in x{zoom:.2f}")
    elif zoom < 0.97:
        moves.append(f"pull-out x{zoom:.2f}")
    if abs(tx) > 4:
        moves.append(("pan/truck R" if tx < 0 else "pan/truck L") + f" {abs(tx):.0f}%")
    if abs(ty) > 4:
        moves.append(("tilt/boom up" if ty > 0 else "tilt/boom down") + f" {abs(ty):.0f}%")
    if abs(rot) > 1.0:
        moves.append(f"roll {rot:+.1f}deg")
    if shake > 0.6:
        moves.append("handheld/shake")
    return ", ".join(moves) if moves else "locked-off / micro-drift"


def look(img):
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    y = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, lbl, cen = cv2.kmeans(lab, 6, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(lbl.ravel(), minlength=6)
    order = np.argsort(-counts)
    pal = []
    for k in order:
        c = cv2.cvtColor(np.uint8([[cen[k]]]), cv2.COLOR_LAB2RGB)[0, 0]
        pal.append({"hex": "#%02X%02X%02X" % tuple(int(v) for v in c),
                    "share": round(float(counts[k] / counts.sum()), 3)})
    # where is the light? compare luma of left/right and top/bottom halves
    h, w = y.shape
    return {
        "key_luma": round(float(y.mean()), 3),
        "contrast_std": round(float(y.std()), 3),
        "highlights_pct": round(float((y > 0.9).mean() * 100), 1),
        "shadows_pct": round(float((y < 0.08).mean() * 100), 1),
        "saturation": round(float(hsv[..., 1].mean() / 255), 3),
        "warm_minus_cool": round(float((rgb[..., 0] - rgb[..., 2]).mean()), 3),
        "light_bias_LR": round(float(y[:, w // 2:].mean() - y[:, :w // 2].mean()), 3),
        "light_bias_TB": round(float(y[:h // 2].mean() - y[h // 2:].mean()), 3),
        "palette": pal,
    }


shots = []
for k in range(len(bounds) - 1):
    a, b = bounds[k], bounds[k + 1]
    zoom, tx, ty, rot, acting, shake = camera_and_acting(a, b)
    mid = (a + b) // 2
    shots.append({
        "shot": k + 1,
        "start_s": round(a / fps, 3), "end_s": round(b / fps, 3),
        "dur_s": round((b - a) / fps, 2),
        "frames": [a, b - 1],
        "camera": classify(zoom, tx, ty, rot, shake, (b - a) / fps),
        "zoom": round(zoom, 3), "pan_x_pct": round(tx, 1), "tilt_y_pct": round(ty, 1),
        "roll_deg": round(rot, 2), "shake": round(shake, 2),
        "acting_energy": round(acting, 2),
        "look": look(frames[mid]),
    })

with open(os.path.join(out, "shots.json"), "w") as fh:
    json.dump({"fps": fps, "frames": n, "duration_s": round(n / fps, 3), "shots": shots}, fh, indent=1)

# ---------- contact sheets ----------
try:
    font = ImageFont.truetype("arial.ttf", 18)
    small_font = ImageFont.truetype("arial.ttf", 14)
except OSError:
    font = small_font = ImageFont.load_default()

def pil(i, w, h):
    return Image.fromarray(cv2.cvtColor(cv2.resize(frames[i], (w, h)), cv2.COLOR_BGR2RGB))

# overview: middle frame of each shot
TW, TH, COLS = 180, 320, 8
rows = (len(shots) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * TW, rows * (TH + 22)), "black")
d = ImageDraw.Draw(sheet)
for idx, s in enumerate(shots):
    a, b = s["frames"]
    x, y = (idx % COLS) * TW, (idx // COLS) * (TH + 22)
    sheet.paste(pil((a + b) // 2, TW, TH), (x, y + 22))
    d.text((x + 4, y + 2), f"S{s['shot']:02d} {s['start_s']:.1f}s", fill="yellow", font=small_font)
sheet.save(os.path.join(out, "overview.jpg"), quality=90)

# per-shot strips: start / mid / end, 3 shots per sheet
FW, FH, PER = 300, 533, 3
for p in range(0, len(shots), PER):
    group = shots[p:p + PER]
    img = Image.new("RGB", (3 * FW, len(group) * (FH + 46)), "black")
    d = ImageDraw.Draw(img)
    for r, s in enumerate(group):
        a, b = s["frames"]
        picks = [min(a + 2, b), (a + b) // 2, max(b - 2, a)]
        y = r * (FH + 46)
        d.text((6, y + 2), f"S{s['shot']:02d}  {s['start_s']:.2f}-{s['end_s']:.2f}s ({s['dur_s']}s)  cam: {s['camera']}",
               fill="yellow", font=font)
        d.text((6, y + 24), f"acting {s['acting_energy']}  key {s['look']['key_luma']}  sat {s['look']['saturation']}  warm {s['look']['warm_minus_cool']}",
               fill="white", font=small_font)
        for c, fi in enumerate(picks):
            img.paste(pil(fi, FW, FH), (c * FW, y + 46))
    img.save(os.path.join(out, f"sheet_{p // PER + 1:02d}.jpg"), quality=88)

print(f"fps={fps} frames={n} shots={len(shots)}")
for s in shots:
    L = s["look"]
    print(f"S{s['shot']:02d} {s['start_s']:6.2f}-{s['end_s']:6.2f} ({s['dur_s']:4.2f}s) | {s['camera']:<38} | act {s['acting_energy']:5.2f} | "
          f"key {L['key_luma']:.2f} con {L['contrast_std']:.2f} sat {L['saturation']:.2f} warm {L['warm_minus_cool']:+.2f} | "
          + " ".join(c['hex'] for c in L['palette'][:4]))
