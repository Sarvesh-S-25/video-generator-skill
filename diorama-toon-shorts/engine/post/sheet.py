"""Tile cast-sheet panels into one labelled sheet + silhouette/colour uniqueness check.

python -I sheet.py <castsheet_dir>     (reads panels.txt written by castsheet.py)

Uniqueness gate (style bible: every character must read differently at thumbnail size):
  silhouette IoU of the front views (bottom-aligned, same scale) < 0.80  AND/OR
  mean costume colour difference (CIE76 dE) > 25  - a pair failing BOTH is flagged.
"""
import itertools
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

GREY = np.array([232, 232, 232])
d = sys.argv[1]
rows = [ln.rstrip("\n").split("\t") for ln in open(os.path.join(d, "panels.txt"), encoding="utf-8") if ln.strip()]
groups = {}
for who, label, path in rows:
    groups.setdefault(who, []).append((label, path))

try:
    font = ImageFont.truetype("arialbd.ttf", 26)
    big = ImageFont.truetype("arialbd.ttf", 34)
except OSError:
    font = big = ImageFont.load_default()

TH = 420
lines = []
for who, items in groups.items():
    ims = []
    for label, path in items:
        im = Image.open(path).convert("RGB")
        im = im.resize((int(im.width * TH / im.height), TH), Image.LANCZOS)
        ims.append((label, im))
    lines.append((who, ims))
Wd = max(sum(i.width for _, i in ims) for _, ims in lines) + 40
Hd = sum(TH + 80 for _ in lines) + 20
sheet = Image.new("RGB", (Wd, Hd), tuple(GREY))
dr = ImageDraw.Draw(sheet)
y = 10
for who, ims in lines:
    dr.text((20, y), who, fill=(30, 30, 30), font=big)
    x = 20
    for label, im in ims:
        sheet.paste(im, (x, y + 44))
        dr.text((x + 8, y + 50), label, fill=(60, 60, 60), font=font)
        x += im.width
    y += TH + 80
out = os.path.join(d, "castsheet.png")
sheet.save(out)


def silhouette(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.int16)
    m = np.abs(a - GREY).sum(2) > 40
    m[int(m.shape[0] * 0.93):] = False  # ignore the floor shadow strip
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return None, None
    crop = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    img = Image.fromarray((crop * 255).astype(np.uint8)).resize((200, 400))
    col = a[m].mean(0)
    return np.asarray(img) > 127, col


def lab(c):
    c = np.asarray(c, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = M @ c / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


fronts = {who: p for who, label, p in rows if label == "front"}
sil = {who: silhouette(p) for who, p in fronts.items()}
report = []
for a, b in itertools.combinations(sil, 2):
    (ma, ca), (mb, cb) = sil[a], sil[b]
    if ma is None or mb is None:
        continue
    iou = float((ma & mb).sum() / max((ma | mb).sum(), 1))
    de = float(np.linalg.norm(lab(ca) - lab(cb)))
    report.append(dict(pair=f"{a} / {b}", silhouette_iou=round(iou, 3), colour_dE=round(de, 1),
                       too_similar=bool(iou >= 0.80 and de <= 25)))
print(json.dumps({"sheet": out, "uniqueness": report or "single character - n/a"}, indent=1))
