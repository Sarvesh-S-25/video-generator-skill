"""Hat library. Every hat: glossy toon material + ink outline, origin at the head's crown seat.

Silhouette is the #1 identity cue (style rule): pick a hat whose outline differs
from every other character in the episode.
"""
import math

from . import geo, mat
from .paint import Canvas, hex_rgb


def _stripes_image(name, a="#2F5DA8", b="#F1F1EE", n=18, size=(1024, 512)):
    cv = Canvas(*size, bg=b)
    W, H = size
    for i in range(n):
        x = (i + 0.5) * W / n
        cv.paint(cv.sd_box(x, H / 2, W / n * 0.26, H), a)
    return cv.to_blender(name)


def build(kind, col, ink, R, colors, outline=0.012, name="Hat"):
    """Return list of objects (first = root of the hat), local to a pivot at head centre."""
    c = dict(main="#2B2A31", band="#A0182E", trim="#E3B341", stripe="#2F5DA8")
    c.update(colors or {})
    objs = []
    gloss = dict(spec=0.85, spec_rough=0.16, spec_threshold=0.42, threshold=0.30)

    if kind in ("stovepipe", "top_hat"):
        tall = 1.45 if kind == "stovepipe" else 1.05
        m = mat.toon(f"{name}_mat", c["main"], "#9C97A8", **gloss)
        crown = geo.cylinder(f"{name}_crown", R * 0.60, R * (0.66 if kind == "top_hat" else 0.62), R * tall, col, m, 48, True, True, z0=R * 0.70)
        br = geo.brim(f"{name}_brim", R * 0.50, R * 1.00, R * 0.05, col, m, curl=R * 0.12, front_dip=R * 0.02, oval=0.92)
        br.location.z = R * 0.72
        bm = mat.toon(f"{name}_band", c["band"], "#B8A9B0", threshold=0.30)
        band = geo.cylinder(f"{name}_bandgeo", R * 0.612, R * 0.618, R * 0.20, col, bm, 48, False, True, z0=R * 0.74)
        objs += [crown, br, band]
    elif kind == "bowler":
        m = mat.toon(f"{name}_mat", c["main"], "#9C97A8", **gloss)
        dome = geo.sphere(f"{name}_dome", R * 0.72, col, m, 48, 24, (1.0, 0.95, 0.80))
        dome.location.z = R * 0.66
        br = geo.brim(f"{name}_brim", R * 0.55, R * 0.98, R * 0.05, col, m, curl=R * 0.16, oval=0.9)
        br.location.z = R * 0.62
        bm = mat.toon(f"{name}_band", "#151417", "#99949F", threshold=0.30)
        band = geo.cylinder(f"{name}_bandgeo", R * 0.69, R * 0.67, R * 0.13, col, bm, 48, False, True, z0=R * 0.62)
        objs += [dome, br, band]
    elif kind in ("engineer_cap", "flat_cap"):
        img = _stripes_image(f"{name}_stripes", c["stripe"], "#F1F1EE")
        m = mat.toon(f"{name}_mat", "#FFFFFF", "#B7BCCB", threshold=0.30,
                     layers=[{"image": img, "map": "cyl", "z0": -R, "z1": R}])
        cap = geo.sphere(f"{name}_cap", R * 0.86, col, m, 48, 24, (1.06, 1.0, 0.52))
        cap.location.z = R * 0.60
        vm = mat.toon(f"{name}_visor", "#24252B", "#8E8A99", **gloss)
        vis = geo.brim(f"{name}_visor", R * 0.0, R * 0.62, R * 0.05, col, vm, curl=-R * 0.02, oval=0.55)
        vis.location = (0.0, -R * 0.62, R * 0.50)
        vis.rotation_euler.x = math.radians(-12)
        but = geo.sphere(f"{name}_button", R * 0.09, col, m, 16, 8)
        but.location.z = R * 1.05
        objs += [cap, vis, but]
    elif kind == "conductor_cap":
        m = mat.toon(f"{name}_mat", c["main"], "#8F98B8", threshold=0.30)
        top = geo.cylinder(f"{name}_top", R * 0.84, R * 0.92, R * 0.34, col, m, 48, True, True, z0=R * 0.62)
        vm = mat.toon(f"{name}_visor", "#16171C", "#8E8A99", **gloss)
        vis = geo.brim(f"{name}_visor", 0.0, R * 0.62, R * 0.05, col, vm, curl=-R * 0.02, oval=0.55)
        vis.location = (0.0, -R * 0.60, R * 0.60)
        vis.rotation_euler.x = math.radians(-18)
        tm = mat.toon(f"{name}_trim", c["trim"], "#B59A55", spec=0.6, spec_threshold=0.5)
        trim = geo.cylinder(f"{name}_trim", R * 0.845, R * 0.85, R * 0.07, col, tm, 48, False, True, z0=R * 0.66)
        objs += [top, vis, trim]
    elif kind == "hard_hat":
        m = mat.toon(f"{name}_mat", c.get("main", "#F2B91E"), "#C9926A", spec=0.6, spec_threshold=0.5, threshold=0.30)
        dome = geo.sphere(f"{name}_dome", R * 0.78, col, m, 48, 24, (1.0, 1.05, 0.78))
        dome.location.z = R * 0.58
        br = geo.brim(f"{name}_brim", R * 0.6, R * 0.95, R * 0.05, col, m, curl=0.0, oval=1.05)
        br.location.z = R * 0.55
        objs += [dome, br]
    elif kind == "cowboy":
        m = mat.toon(f"{name}_mat", c.get("main", "#8A5A2E"), "#B58C7A", threshold=0.30)
        crown = geo.sphere(f"{name}_crown", R * 0.66, col, m, 48, 24, (0.9, 1.0, 1.0))
        crown.location.z = R * 0.85
        br = geo.brim(f"{name}_brim", R * 0.5, R * 1.35, R * 0.05, col, m, curl=R * 0.35, front_dip=R * 0.05, oval=0.85)
        br.location.z = R * 0.66
        objs += [crown, br]
    else:
        return []
    for o in objs:
        geo.outline(o, outline, ink, col)
    return objs
