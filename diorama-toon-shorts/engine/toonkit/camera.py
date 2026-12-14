"""Camera rig: spline flight path + eased timing + look-at + roll + lens + DOF + shake.

Measured from the reference (camera_curve.csv): the camera is almost never still;
moves are continuous push-ins with banking roll, whip transitions read as motion
blur, impacts get a short decaying shake.  All of it is baked per frame.
"""
import math

import bpy
from mathutils import Quaternion, Vector

from . import anim, core


def catmull(points, u):
    """Uniform Catmull-Rom through points; u in [0, len-1]."""
    n = len(points)
    if n == 1:
        return Vector(points[0])
    u = max(0.0, min(n - 1 - 1e-9, u))
    i = int(math.floor(u))
    t = u - i
    p0 = Vector(points[max(0, i - 1)])
    p1 = Vector(points[i])
    p2 = Vector(points[min(n - 1, i + 1)])
    p3 = Vector(points[min(n - 1, i + 2)])
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


class CameraRig:
    def __init__(self, name="Cam", lens=20.0, sensor=36.0, fstop=2.8, col=None):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.sensor_width = sensor
        cd.sensor_fit = "AUTO"
        cd.clip_start = 0.02
        cd.clip_end = 5000.0
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.aperture_blades = 7
        self.cam = bpy.data.objects.new(name, cd)
        (col or bpy.context.scene.collection).objects.link(self.cam)
        bpy.context.scene.camera = self.cam
        self.points = [(0, -5, 1.5)]
        self.u = anim.Track(0.0)
        self.target = anim.Track((0, 0, 1))
        self.focus = anim.Track((0, 0, 1))
        self.roll = anim.Track(0.0)
        self.lens = anim.Track(lens)
        self.fstop = anim.Track(fstop)
        self.offset = anim.Track((0, 0, 0))  # extra dolly offset in world space (punch-ins)
        self.impacts = []
        self.handheld_amp = 0.0
        self.handheld_rot = 0.0

    def path(self, points):
        self.points = [tuple(p) for p in points]
        return self

    def impact(self, frame, amp=0.03, rot=1.2, decay=7.0, freq=12.0):
        self.impacts.append((frame, amp, rot, decay, freq))
        return self

    def handheld(self, amp=0.01, rot_deg=0.35):
        self.handheld_amp, self.handheld_rot = amp, rot_deg
        return self

    def eval(self, f, fps=30.0):
        pos = catmull(self.points, self.u(f)) + Vector(self.offset(f))
        tgt = Vector(self.target(f))
        roll = self.roll(f)
        dx = dy = dr = 0.0
        for (f0, amp, rot, decay, freq) in self.impacts:
            sx, sy, sr = anim.impact_shake(f, f0, 1.0, decay, freq, fps, seed=int(f0))
            dx += sx * amp; dy += sy * amp; dr += sr * rot
        if self.handheld_amp:
            hx, hy, hr = anim.handheld(f)
            dx += hx * self.handheld_amp; dy += hy * self.handheld_amp; dr += hr * self.handheld_rot
        fwd = (tgt - pos).normalized()
        right = fwd.cross(Vector((0, 0, 1))).normalized()
        up = right.cross(fwd)
        pos = pos + right * dx + up * dy
        q = (tgt - pos).to_track_quat("-Z", "Y")
        q = q @ Quaternion((0, 0, 1), math.radians(roll + dr))
        return pos, q

    def bake(self, f0, f1, fps=30.0):
        core.interpolation("LINEAR")
        cam = self.cam
        cam.rotation_mode = "XYZ"
        prev = None
        for f in range(f0, f1 + 1):
            pos, q = self.eval(f, fps)
            e = q.to_euler("XYZ", prev) if prev is not None else q.to_euler("XYZ")
            prev = e
            cam.location = pos
            cam.rotation_euler = e
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_euler", frame=f)
            cam.data.lens = self.lens(f)
            cam.data.keyframe_insert("lens", frame=f)
            cam.data.dof.focus_distance = max(0.05, (Vector(self.focus(f)) - pos).length)
            cam.data.dof.keyframe_insert("focus_distance", frame=f)
            cam.data.dof.aperture_fstop = self.fstop(f)
            cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
