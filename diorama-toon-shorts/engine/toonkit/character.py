"""Character = spec (identity) + tracks (performance) -> baked Blender keyframes.

Coordinates: each character faces -Y in its own root space; its RIGHT side is -X.
Units are metres; the reference proportions are locked in DEFAULTS (style bible 2.1):
head ~1.0-1.1x torso height, head 1.25x torso width, legs 0.8-1.0x torso, arms 0.75-0.9x.
"""
import math

import bpy
from mathutils import Euler, Matrix, Vector

from . import anim, core, faces, geo, hats, mat
from . import paint as paint_mod
from .paint import Canvas

DEFAULTS = dict(
    head_r=0.27, torso_w=0.44, torso_d=0.36, torso_h=0.54, leg_len=0.46, arm_len=0.50,
    limb_r=0.0175, hand_r=0.031, outline=0.017,       # limbs ~0.065x head diameter (measured on the reference)
    skin="#F8F6F2", skin_shadow="#E4E1E6", cloth_shadow="#C4B8CC",
    hair=None, hair_color="#7A4B2A",
    hat=None, hat_colors=None, hat_tilt=0.0,
    costume="vest_shirt", palette={"main": "#2E9C93"},
    expressions=("neutral", "blink"), face_opts=None,
    squareness=2.6, bottom_bulge=0.10, top_shrink=0.06,
)


def _quad(a, c, b, t):
    return a * (1 - t) ** 2 + c * (2 * (1 - t) * t) + b * (t * t)


def bend_curve(a, b, length, hint, n, min_bend=0.07, max_bend=0.42, slack=1.12):
    """Rubber-hose limb as a quadratic Bezier from a to b, bowing toward `hint`.

    The hose stretches when the target is far (always keeps `slack` so it never goes ruler-straight)
    and the bow is capped at `max_bend` x chord so a close target gives a soft arc, never a loop."""
    a, b = Vector(a), Vector(b)
    d = b - a
    dist = max(d.length, 1e-6)
    dn = d / dist
    length = max(length, dist * slack)
    half = length / 2
    bend = math.sqrt(max(0.0, half * half - (dist / 2) ** 2))
    bend = min(max(bend, min_bend * length), max_bend * dist)
    h = Vector(hint)
    h = h - dn * h.dot(dn)
    if h.length < 1e-6:
        h = dn.orthogonal()
    h.normalize()
    ctrl = (a + b) / 2 + h * (2 * bend)
    return [_quad(a, ctrl, b, i / (n - 1)) for i in range(n)]


def _sweat_image(name):
    cv = Canvas(256, 384)
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        x = 128 + 90 * math.sin(a)
        y = 150 + 90 * -math.cos(a)
        if math.cos(a) < -0.2:  # pull the top into a point
            y = 150 + 90 * 1.0 + (360 - 150 - 90) * (-math.cos(a) - 0.2) / 0.8 * 0.92
            x = 128 + (x - 128) * (1 - (-math.cos(a) - 0.2) / 0.8) ** 1.3
        pts.append((x, y))
    d = cv.sd_polygon(pts)
    cv.paint(d - 12, "#1B1918")
    cv.paint(d, "#8BD3F7")
    cv.paint(cv.sd_ellipse(100, 130, 22, 36, 0.4), "#FFFFFF", 0.9)
    return cv.to_blender(name)


class Character:
    def __init__(self, name, spec, ink, camera=None, parent_col=None, pos=(0, 0, 0), yaw=0.0):
        s = dict(DEFAULTS)
        s.update(spec or {})
        self.s, self.name = s, name
        self.col = core.collection(name, parent_col)
        R, th, tw = s["head_r"], s["torso_h"], s["torso_w"]
        self.R = R

        self.root = geo.empty(f"{name}_root", self.col, pos)
        self.root.rotation_euler.z = math.radians(yaw)
        self.hips = geo.empty(f"{name}_hips", self.col, (0, 0, s["leg_len"]), self.root)

        src = (faces.__file__, paint_mod.__file__)
        # ---- torso (bean) with drawn costume
        cos_img = paint_mod.cached_image(f"{name}_costume", ["costume", s["costume"], s["palette"]],
                                         lambda: faces.draw_costume(s["costume"], s["palette"]), src)
        tmat = mat.toon(f"{name}_torso", "#FFFFFF", s["cloth_shadow"], threshold=0.30,
                        layers=[{"image": cos_img, "map": "cyl", "z0": -th / 2, "z1": th / 2}])
        self.torso = geo.superellipsoid(f"{name}_torso", tw, s["torso_d"], th, self.col, tmat,
                                        s["squareness"], s["bottom_bulge"], s["top_shrink"])
        geo.parent_keep(self.torso, self.hips, (0, 0, th / 2 - 0.03))
        geo.outline(self.torso, s["outline"] * 0.85, ink, self.col)

        # ---- head with hair + face layers (one keyable layer per expression)
        self.neck = geo.empty(f"{name}_neck", self.col, (0, 0, th - 0.07), self.hips)
        layers = []
        if s["hair"]:
            himg = paint_mod.cached_image(f"{name}_hair", ["hair", s["hair"], s["hair_color"]],
                                          lambda: faces.draw_hair(s["hair"], s["hair_color"]), src)
            layers.append({"image": himg, "map": "cyl", "z0": -R, "z1": R})
        for e in s["expressions"]:
            fimg = paint_mod.cached_image(f"{name}_face_{e}", ["face", e, s["face_opts"]],
                                          lambda e=e: faces.draw_expression(e, 2048, s["face_opts"]).cv, src)
            layers.append({"image": fimg, "map": "front", "R": R, "factor": "key", "key": e})
        self.hmat = mat.toon(f"{name}_head", s["skin"], s["skin_shadow"], threshold=0.28, layers=layers)
        self.head = geo.sphere(f"{name}_head", R, self.col, self.hmat, 72, 48)
        geo.parent_keep(self.head, self.neck, (0, 0, R * 0.80))
        geo.outline(self.head, s["outline"], ink, self.col)
        self.expr_nodes = dict(self.hmat["keys"])

        # ---- hat
        self.hat_pivot = geo.empty(f"{name}_hatpivot", self.col, (0, 0, 0), self.head)
        self.hat_objs = hats.build(s["hat"], self.col, ink, R, s["hat_colors"], s["outline"] * 0.8, f"{name}_hat") if s["hat"] else []
        for o in self.hat_objs:
            o.parent = self.hat_pivot
            o.matrix_parent_inverse = Matrix.Identity(4)

        # ---- limbs (rubber hose) and dot hands
        lm = mat.flat(f"{name}_limb", "#1B1918")
        self.arm = {k: geo.polyline_curve(f"{name}_arm{k}", 16, s["limb_r"], self.col, lm) for k in "LR"}
        self.leg = {k: geo.polyline_curve(f"{name}_leg{k}", 17, s["limb_r"], self.col, lm) for k in "LR"}
        self.hand = {k: geo.sphere(f"{name}_hand{k}", s["hand_r"], self.col, lm, 20, 12) for k in "LR"}
        for o in list(self.arm.values()) + list(self.leg.values()) + list(self.hand.values()):
            geo.parent_keep(o, self.root)

        # ---- sweat drop billboard (hidden until keyed)
        self.sweat = None
        if camera is not None:
            sm = mat.textured_flat(f"{name}_sweatmat", _sweat_image(f"{name}_sweat"))
            self.sweat = geo.billboard(f"{name}_sweat", R * 0.38, self.col, sm, aspect=256 / 384)
            geo.parent_keep(self.sweat, self.head, (-R * 1.08, -R * 0.30, R * 0.58))
            c = self.sweat.constraints.new("TRACK_TO")
            c.target = camera
            c.track_axis = "TRACK_Z"
            c.up_axis = "UP_Y"
            self.sweat.scale = (0, 0, 0)

        # ---- performance tracks
        sh_z = s["leg_len"] + th * 0.62
        self.tr = {
            "pos": anim.Track(tuple(pos)), "yaw": anim.Track(yaw),
            "hip_h": anim.Track(0.0), "lean": anim.Track(0.0), "tilt": anim.Track(0.0), "twist": anim.Track(0.0),
            "squash": anim.Track(1.0), "nod": anim.Track(0.0), "turn": anim.Track(0.0), "roll": anim.Track(0.0),
            "hat_lift": anim.Track(0.0), "hat_tilt": anim.Track(s["hat_tilt"]),
            "handL": anim.Track((tw * 0.66, -0.03, sh_z - 0.40)), "handR": anim.Track((-tw * 0.66, -0.03, sh_z - 0.40)),
            "elbowL": anim.Track((1.0, 0.25, -0.3)), "elbowR": anim.Track((-1.0, 0.25, -0.3)),
            "footL": anim.Track((0.085, 0.0, 0.0)), "footR": anim.Track((-0.085, 0.0, 0.0)),
            "knee": anim.Track((0.0, -1.0, 0.0)), "sweat": anim.Track(0.0),
            "hold": anim.Track(0.0), "prop_pos": anim.Track((0, 0, 0)), "prop_rot": anim.Track((0, 0, 0)),
        }
        self.expr = anim.Switch(s["expressions"][0])
        self.layers = []
        self.prop = None
        self.grips = None

    # ------------------------------------------------------------------ authoring API
    def key(self, frame, ease="inout", **params):
        for k, v in params.items():
            self.tr[k].key(frame, v, ease)
        return self

    def express(self, frame, name):
        if name not in self.expr_nodes:
            raise ValueError(f"{self.name}: expression '{name}' not built (add it to spec['expressions'])")
        self.expr.at(frame, name)
        return self

    def blink(self, frame, length=3):
        prev = self.expr(frame - 1)
        self.expr.at(frame, "blink").at(frame + length, prev)
        return self

    def hold(self, obj, grips):
        """Attach a prop; grips = {'R': (x,y,z), 'L': (x,y,z)} in the prop's local space."""
        self.prop, self.grips = obj, grips
        geo.parent_keep(obj, self.root)
        return self

    def add_layer(self, fn):
        """fn(frame, pose) -> None; may modify the pose dict in place (vibration, breathing...)."""
        self.layers.append(fn)
        return self

    # ------------------------------------------------------------------ evaluation
    def pose(self, f):
        p = {k: t(f) for k, t in self.tr.items()}
        p["body_x"] = 0.0
        for fn in self.layers:
            fn(f, p)
        return p

    def _hips_matrix(self, p):
        s = self.s
        sq = p["squash"]
        sxy = 1.0 / math.sqrt(max(sq, 1e-3))
        loc = Matrix.Translation((0, 0, s["leg_len"] + p["hip_h"]))
        rot = Euler((math.radians(p["lean"]), math.radians(p["tilt"]), math.radians(p["twist"])), "XYZ").to_matrix().to_4x4()
        return loc @ rot @ Matrix.Diagonal((sxy, sxy, sq, 1.0)), (sxy, sq)

    def bake(self, f0, f1):
        s = self.s
        th, tw = s["torso_h"], s["torso_w"]
        sh_local = {k: Vector((sgn * tw * 0.43, 0.0, th / 2 - 0.03 + th * 0.17)) for k, sgn in (("L", 1), ("R", -1))}
        hip_local = {k: Vector((sgn * 0.075, 0.0, 0.03)) for k, sgn in (("L", 1), ("R", -1))}
        core.interpolation("LINEAR")
        for f in range(f0, f1 + 1):
            p = self.pose(f)
            yaw = math.radians(p["yaw"])
            base = Vector(p["pos"])
            off = Matrix.Rotation(yaw, 4, "Z") @ Vector((p["body_x"], 0, 0))
            self.root.location = base + off
            self.root.rotation_euler = (0, 0, yaw)
            self.root.keyframe_insert("location", frame=f)
            self.root.keyframe_insert("rotation_euler", frame=f)

            M, (sxy, sq) = self._hips_matrix(p)
            self.hips.location = (0, 0, s["leg_len"] + p["hip_h"])
            self.hips.rotation_euler = (math.radians(p["lean"]), math.radians(p["tilt"]), math.radians(p["twist"]))
            self.hips.scale = (sxy, sxy, sq)
            for attr in ("location", "rotation_euler", "scale"):
                self.hips.keyframe_insert(attr, frame=f)

            self.neck.rotation_euler = (math.radians(-p["nod"]), math.radians(p["roll"]), math.radians(p["turn"]))
            self.neck.keyframe_insert("rotation_euler", frame=f)
            self.hat_pivot.location = (0, 0, p["hat_lift"])
            self.hat_pivot.rotation_euler = (math.radians(p["hat_tilt"]), 0, 0)
            self.hat_pivot.keyframe_insert("location", frame=f)
            self.hat_pivot.keyframe_insert("rotation_euler", frame=f)

            # hands: free tracks, blended toward prop grips while holding
            hands = {"L": Vector(p["handL"]), "R": Vector(p["handR"])}
            if self.prop is not None:
                PM = Matrix.Translation(p["prop_pos"]) @ Euler(tuple(math.radians(a) for a in p["prop_rot"]), "XYZ").to_matrix().to_4x4()
                self.prop.location = p["prop_pos"]
                self.prop.rotation_euler = tuple(math.radians(a) for a in p["prop_rot"])
                self.prop.keyframe_insert("location", frame=f)
                self.prop.keyframe_insert("rotation_euler", frame=f)
                for k, g in self.grips.items():
                    hands[k] = hands[k].lerp(PM @ Vector(g), p["hold"])

            for k in "LR":
                sh = M @ sh_local[k]
                hint = Vector(p["elbow" + k])
                geo.set_polyline(self.arm[k], bend_curve(sh, hands[k], s["arm_len"], hint, 16), frame=f)
                self.hand[k].location = hands[k]
                self.hand[k].keyframe_insert("location", frame=f)
                hp = M @ hip_local[k]
                ft = Vector(p["foot" + k])
                ankle = ft + Vector((0, 0, s["limb_r"]))
                pts = bend_curve(hp, ankle, s["leg_len"] * 1.02, Vector(p["knee"]), 16, min_bend=0.03, slack=1.0, max_bend=0.3)
                pts.append(ankle + Vector((0.0, -0.075, 0.0)))
                geo.set_polyline(self.leg[k], pts, frame=f)

            if self.sweat is not None:
                v = max(0.0, p["sweat"])
                self.sweat.scale = (v, v, v)
                self.sweat.keyframe_insert("scale", frame=f)

        # expressions: constant switches on the head material
        core.interpolation("CONSTANT")
        nt = self.hmat.node_tree
        changes = [(f0, self.expr(f0))] + [(fr, e) for fr, e in self.expr.changes() if f0 < fr <= f1]
        for fr, e in changes:
            for ename, node_name in self.expr_nodes.items():
                sock = nt.nodes[node_name].outputs[0]
                sock.default_value = 1.0 if ename == e else 0.0
                sock.keyframe_insert("default_value", frame=fr)
        n = core.set_interp(nt, "nodes[", "CONSTANT")
        if n == 0:
            print(f"[toonkit] WARNING {self.name}: expression keys not found for CONSTANT interpolation")
        core.interpolation("LINEAR")
