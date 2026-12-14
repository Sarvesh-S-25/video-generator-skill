"""Full-resolution crops at given times, tiled.

Usage: python -I crops.py <video> <out.jpg> <tile_h> <cols> "t,x,y,w,h" ...
"""
import sys

import cv2
from PIL import Image, ImageDraw, ImageFont

src, out, tile_h, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
specs = [tuple(float(v) for v in a.split(",")) for a in sys.argv[5:]]
cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
tiles = []
for t, x, y, w, h in specs:
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
    ok, f = cap.read()
    if not ok:
        continue
    c = f[int(y):int(y + h), int(x):int(x + w)]
    im = Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGR2RGB))
    im = im.resize((int(im.width * tile_h / im.height), tile_h), Image.LANCZOS)
    tiles.append((t, im))
try:
    font = ImageFont.truetype("arialbd.ttf", 22)
except OSError:
    font = ImageFont.load_default()
rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
W = max(sum(im.width for _, im in r) for r in rows)
sheet = Image.new("RGB", (W, len(rows) * tile_h), "black")
d = ImageDraw.Draw(sheet)
for ri, r in enumerate(rows):
    x = 0
    for t, im in r:
        sheet.paste(im, (x, ri * tile_h))
        d.text((x + 6, ri * tile_h + 4), f"{t:.2f}s", fill="yellow", font=font, stroke_width=2, stroke_fill="black")
        x += im.width
sheet.save(out, quality=92)
print(out, sheet.size)
