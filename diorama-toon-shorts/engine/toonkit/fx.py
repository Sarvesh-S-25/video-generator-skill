"""Cartoon FX: spark bursts, impact stars, dust puffs, glints, steam puffs (all baked per frame)."""
import math
import random

import bpy
from mathutils import Vector

from . import anim, core, geo, mat
from .paint import Canvas


def _star_image(name, points=10, inner=0.42, fill="#FFF2A8", ink="#1B1918", size=512, jag=0.12, seed=1):
    rnd = random.Random(seed)
    cv = Canvas(size, size)
    c = size / 2
    pts = []
    for i in range(points * 2):
        a = math.pi * i / points + math.pi / 2
        r = (0.46 if i % 2 == 0 else 0.46 * inner) * size * (1 + rnd.uniform(-jag, jag))
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d = cv.sd_polygon(pts)
    cv.paint(d - 10, ink)
    cv.paint(d, fill)
    cv.paint(cv.sd_circle(c, c, size * 0.12), "#FFFFFF")
    return cv.to_blender(name)


def _glint_image(name, size=256):
    cv = Canvas(size, size)
    c = size / 2
    import numpy as np
    d1 = cv.sd_ellipse(c, c, size * 0.48, size * 0.06)
    d2 = cv.sd_ellipse(c, c, size * 0.06, size * 0.48)
    cv.paint(np.minimum(d1, d2), "#FFFFFF")
    cv.paint(cv.sd_circle(c, c, size * 0.09), "#FFF6C8")
    return cv.to_blender(name)


def impact_star(col, camera, pos, f0, size=0.55, life=4, name="ImpactStar"):
    m = mat.textured_flat(f"{name}_mat", _star_image(f"{name}_img"))
    ob = geo.billboard(name, size, col, m)
    ob.location = pos
    c = ob.constraints.new("TRACK_TO"); c.target = camera; c.track_axis = "TRACK_Z"; c.up_axis = "UP_Y"
    core.interpolation("CONSTANT")
    # keys sit half a frame early so the star covers the WHOLE shutter of the impact frame (no half-ghost)
    for f, s in ((f0 - 1, 0.0), (f0 - 0.5, 1.15), (f0 + 0.5, 1.0), (f0 + 1.5, 0.8), (f0 + life - 0.5, 0.0)):
        ob.scale = (s, s, s)
        ob.keyframe_insert("scale", frame=f)
    core.set_interp(ob, "scale", "CONSTANT")
    core.interpolation("LINEAR")
    return ob


def glint(col, camera, pos, f0, dur=8, size=0.22, name="Glint"):
    m = mat.textured_flat(f"{name}_mat", _glint_image(f"{name}_img"))
    ob = geo.billboard(name, size, col, m)
    ob.location = pos
    c = ob.constraints.new("TRACK_TO"); c.target = camera; c.track_axis = "TRACK_Z"; c.up_axis = "UP_Y"
    core.interpolation("LINEAR")
    for f in range(f0 - 1, f0 + dur + 1):
        t = (f - f0) / dur
        s = 0.0 if t < 0 or t > 1 else math.sin(math.pi * t) * 1.2
        ob.scale = (s, s, s)
        ob.rotation_euler.z = t * 1.2
        ob.keyframe_insert("scale", frame=f)
    return ob


def sparks(col, pos, f0, n=26, speed=(2.2, 4.8), life=(7, 13), color="#FFC24A", strength=14.0,
           cone=(0.2, 1.0, 0.75), seed=9, fps=30.0, name="Spark"):
    """Emissive streaks flying out of an impact, stretched along their velocity."""
    rnd = random.Random(seed)
    m = mat.flat(f"{name}_mat", color, strength)
    out = []
    core.interpolation("LINEAR")
    P0 = Vector(pos)
    for i in range(n):
        ob = geo.sphere(f"{name}{i}", 1.0, col, m, 8, 6)
        ob.visible_shadow = False
        ang = rnd.uniform(0, 2 * math.pi)
        up = rnd.uniform(0.35, 1.0)
        v = Vector((math.cos(ang) * cone[0] + rnd.uniform(-0.6, 0.6), math.sin(ang) * cone[1] * rnd.uniform(-1, 0.3), up * cone[2] + 0.4))
        v = v.normalized() * rnd.uniform(*speed)
        L = rnd.randint(*life)
        ob.rotation_mode = "QUATERNION"
        for f in range(f0 - 1, f0 + L + 2):
            t = (f - f0) / fps
            if f < f0 or f > f0 + L:
                ob.scale = (0, 0, 0)
                ob.location = P0
            else:
                p = P0 + v * t + Vector((0, 0, -9.8 * 0.5 * t * t))
                vel = v + Vector((0, 0, -9.8 * t))
                k = 1 - (f - f0) / L
                ob.location = p
                ob.rotation_quaternion = vel.to_track_quat("Z", "Y")
                w = 0.010 * (0.4 + 0.6 * k)
                ob.scale = (w, w, 0.010 + vel.length * 0.012 * k)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("scale", frame=f)
            ob.keyframe_insert("rotation_quaternion", frame=f)
        out.append(ob)
    return out


def dust(col, pos, f0, n=6, color="#E3C49A", shade="#B88C6A", spread=0.28, size=0.11, rise=0.18, dur=16, seed=4, name="Dust", ink=None):
    rnd = random.Random(seed)
    m = mat.toon(f"{name}_mat", color, shade, threshold=0.25)
    out = []
    core.interpolation("LINEAR")
    for i in range(n):
        ob = geo.sphere(f"{name}{i}", 1.0, col, m, 24, 16)
        if ink is not None:
            geo.outline(ob, 0.08, ink, col)
        ang = 2 * math.pi * i / n + rnd.uniform(-0.3, 0.3)
        d = Vector((math.cos(ang), math.sin(ang) * 0.6, 0)) * spread * rnd.uniform(0.6, 1.0)
        s_max = size * rnd.uniform(0.7, 1.2)
        for f in range(f0 - 1, f0 + dur + 2):
            t = (f - f0) / dur
            if t < 0 or t > 1:
                s = 0.0
                p = Vector(pos)
            else:
                s = s_max * (anim.out_back(min(1, t * 3.0)) if t < 0.33 else (1 - anim.in_cubic((t - 0.33) / 0.67)))
                p = Vector(pos) + d * anim.out_cubic(t) + Vector((0, 0, rise * anim.out_cubic(t)))
            ob.location = p
            ob.scale = (s, s, s * 0.85)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("scale", frame=f)
        out.append(ob)
    return out
