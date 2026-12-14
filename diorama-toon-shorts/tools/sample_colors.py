"""Sample mean sRGB colours of boxes in an image. Usage: python -I sample_colors.py img x0,y0,x1,y1:label ..."""
import sys

import numpy as np
from PIL import Image

im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32)
H, W, _ = im.shape
print(sys.argv[1], W, "x", H)
for spec in sys.argv[2:]:
    box, label = spec.split(":")
    x0, y0, x1, y1 = [float(v) for v in box.split(",")]
    # fractions of width/height
    a = im[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)].reshape(-1, 3)
    m = a.mean(0)
    hexc = "#%02X%02X%02X" % tuple(int(round(v)) for v in m)
    mx, mn = a.max(1), a.min(1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).mean()
    lum = (0.2126 * a[:, 0] + 0.7152 * a[:, 1] + 0.0722 * a[:, 2]).mean()
    print(f"  {label:14s} {hexc}  sat={sat:.2f}  luma={lum:.0f}  std={a.std(0).mean():.1f}")
