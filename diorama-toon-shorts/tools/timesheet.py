"""Time-sampled contact sheet.

Usage: python -I timesheet.py <video> <out.jpg> <t0> <t1> <step_s> <cols> <thumb_w>
Labels each tile with its timestamp and frame number.
"""
import sys

import cv2
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
t0, t1, step = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
cols, tw = int(sys.argv[6]), int(sys.argv[7])
cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
th = int(tw * H / W)
times = []
t = t0
while t <= t1 + 1e-6:
    times.append(t)
    t += step
wanted = {int(round(x * fps)): x for x in times}
tiles = {}
i = 0
last = max(wanted)
while i <= last:
    ok, f = cap.read()
    if not ok:
        break
    if i in wanted:
        tiles[i] = Image.fromarray(cv2.cvtColor(cv2.resize(f, (tw, th), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB))
    i += 1
try:
    font = ImageFont.truetype("arialbd.ttf", max(12, tw // 12))
except OSError:
    font = ImageFont.load_default()
keys = sorted(tiles)
rows = (len(keys) + cols - 1) // cols
lab = max(16, tw // 9)
sheet = Image.new("RGB", (cols * tw, rows * (th + lab)), "black")
d = ImageDraw.Draw(sheet)
for n, k in enumerate(keys):
    x, y = (n % cols) * tw, (n // cols) * (th + lab)
    sheet.paste(tiles[k], (x, y + lab))
    d.text((x + 3, y + 1), f"{k / fps:.2f}s f{k}", fill="yellow", font=font)
sheet.save(out, quality=90)
print(out, len(keys), "tiles", sheet.size)
