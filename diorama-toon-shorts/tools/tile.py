"""Tile images side by side with labels. Usage: python -I tile.py <out.jpg> <height> <img1> [img2 ...]"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

out, h = sys.argv[1], int(sys.argv[2])
ims = []
for p in sys.argv[3:]:
    im = Image.open(p).convert("RGB")
    im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    ims.append((os.path.basename(p), im))
W = sum(i.width for _, i in ims)
sheet = Image.new("RGB", (W, h), "black")
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("arialbd.ttf", 18)
except OSError:
    font = ImageFont.load_default()
x = 0
for name, im in ims:
    sheet.paste(im, (x, 0))
    d.text((x + 6, 4), name, fill="yellow", font=font, stroke_width=2, stroke_fill="black")
    x += im.width
sheet.save(out, quality=92)
print(out, sheet.size)
