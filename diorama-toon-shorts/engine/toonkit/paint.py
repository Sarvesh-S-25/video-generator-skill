"""Anti-aliased 2D painter (numpy signed-distance fields) for face, hair and costume textures.

Runs inside Blender's bundled Python (numpy only, no Pillow).
Coordinates are in *pixels*, origin bottom-left, y up (Blender image convention).
Every shape is an SDF; coverage = clamp(0.5 - d, 0, 1) gives 1-px anti-aliasing at any size.
"""
import hashlib
import json
import math
import os

import numpy as np

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".cache")


def cached_image(name, key, paint_fn, code_files=()):
    """Load a painted texture from disk if the same (key + painter source) was drawn before.

    code_files: module paths whose modification time is part of the key, so editing the
    drawing code invalidates the cache automatically.
    """
    import bpy
    stamp = [os.path.getmtime(p) for p in code_files if os.path.exists(p)]
    h = hashlib.md5(json.dumps([key, stamp], sort_keys=True, default=str).encode()).hexdigest()[:14]
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, f"{name}_{h}.png")
    if os.path.exists(path):
        img = bpy.data.images.load(path, check_existing=False)
        img.name = name
        img.alpha_mode = "STRAIGHT"
        return img
    cv = paint_fn()
    img = cv.to_blender(name)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


class Canvas:
    def __init__(self, w, h, bg=None):
        self.w, self.h = w, h
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        self.X = xs + 0.5
        self.Y = ys + 0.5
        self.rgba = np.zeros((h, w, 4), np.float32)
        if bg is not None:
            self.rgba[..., :3] = hex_rgb(bg) if isinstance(bg, str) else bg
            self.rgba[..., 3] = 1.0

    # ---------- unit helpers: normalised coords (0..1 of width / height) ----------
    def nx(self, u):
        return u * self.w

    def ny(self, v):
        return v * self.h

    # ---------- SDF primitives ----------
    def sd_circle(self, cx, cy, r):
        return np.hypot(self.X - cx, self.Y - cy) - r

    def sd_ellipse(self, cx, cy, rx, ry, ang=0.0):
        x, y = self.X - cx, self.Y - cy
        if ang:
            c, s = math.cos(-ang), math.sin(-ang)
            x, y = x * c - y * s, x * s + y * c
        k0 = np.hypot(x / rx, y / ry)
        k1 = np.hypot(x / (rx * rx), y / (ry * ry))
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)

    def sd_segment(self, ax, ay, bx, by, r):
        px, py = self.X - ax, self.Y - ay
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        h = np.clip((px * vx + py * vy) / L2, 0.0, 1.0) if L2 > 0 else 0.0
        return np.hypot(px - vx * h, py - vy * h) - r

    def sd_polyline(self, pts, r):
        d = None
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            s = self.sd_segment(ax, ay, bx, by, r)
            d = s if d is None else np.minimum(d, s)
        return d

    def sd_polygon(self, pts):
        """Exact signed distance to a closed polygon (IQ), negative inside."""
        P = np.asarray(pts, np.float32)
        n = len(P)
        d = (self.X - P[0, 0]) ** 2 + (self.Y - P[0, 1]) ** 2
        s = np.ones_like(d)
        j = n - 1
        for i in range(n):
            ex, ey = P[j, 0] - P[i, 0], P[j, 1] - P[i, 1]
            wx, wy = self.X - P[i, 0], self.Y - P[i, 1]
            L2 = ex * ex + ey * ey
            h = np.clip((wx * ex + wy * ey) / L2, 0.0, 1.0) if L2 > 0 else 0.0
            bx, by = wx - ex * h, wy - ey * h
            d = np.minimum(d, bx * bx + by * by)
            c1 = self.Y >= P[i, 1]
            c2 = self.Y < P[j, 1]
            c3 = ex * wy > ey * wx
            flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
            s = np.where(flip, -s, s)
            j = i
        return s * np.sqrt(d)

    def sd_box(self, cx, cy, hw, hh, rad=0.0, ang=0.0):
        x, y = self.X - cx, self.Y - cy
        if ang:
            c, s = math.cos(-ang), math.sin(-ang)
            x, y = x * c - y * s, x * s + y * c
        qx, qy = np.abs(x) - hw + rad, np.abs(y) - hh + rad
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad

    # ---------- curve sampling ----------
    @staticmethod
    def bezier(p0, p1, p2, p3=None, n=24):
        out = []
        for i in range(n + 1):
            t = i / n
            if p3 is None:  # quadratic
                x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
                y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            else:
                x = (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0]
                y = (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1]
            out.append((x, y))
        return out

    @staticmethod
    def arc(cx, cy, rx, ry, a0, a1, n=32):
        return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

    # ---------- compositing ----------
    def paint(self, d, color, alpha=1.0, feather=1.0):
        a = np.clip(0.5 - d / feather, 0.0, 1.0) * alpha
        if isinstance(color, str):
            color = hex_rgb(color)
        c = np.asarray(color[:3], np.float32)
        A = self.rgba[..., 3]
        outA = a + A * (1.0 - a)
        num = c[None, None, :] * a[..., None] + self.rgba[..., :3] * (A * (1.0 - a))[..., None]
        self.rgba[..., :3] = num / np.maximum(outA, 1e-6)[..., None]
        self.rgba[..., 3] = outA

    def paint_outlined(self, d, fill, ink="#1B1918", ow=6.0, alpha=1.0):
        """Ink outline of width ow (px) around a filled shape."""
        self.paint(d - ow, ink, alpha)
        self.paint(d, fill, alpha)

    def stroke(self, pts, width, color="#1B1918", alpha=1.0):
        self.paint(self.sd_polyline(pts, width * 0.5), color, alpha)

    def multiply_mask(self, d, color, alpha=1.0):
        """Darken inside shape (for cel shadow bands painted into textures)."""
        a = np.clip(0.5 - d, 0.0, 1.0) * alpha
        c = np.asarray(hex_rgb(color) if isinstance(color, str) else color, np.float32)
        self.rgba[..., :3] = self.rgba[..., :3] * (1 - a[..., None]) + self.rgba[..., :3] * c * a[..., None]

    # ---------- export ----------
    def to_blender(self, name):
        import bpy
        img = bpy.data.images.get(name)
        if img is None or img.size[0] != self.w or img.size[1] != self.h:
            if img is not None:
                bpy.data.images.remove(img)
            img = bpy.data.images.new(name, self.w, self.h, alpha=True)
        img.alpha_mode = "STRAIGHT"
        img.pixels.foreach_set(np.clip(self.rgba, 0, 1).ravel())
        img.pack()
        return img
