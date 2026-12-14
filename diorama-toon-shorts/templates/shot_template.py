"""TEMPLATE - copy to episodes/<slug>/shotNN.py and adapt. It is the working golden-spike sample shot.

Adapt in this order (each block below is labelled):
  1. scene + look: pick the light preset (references/lighting.md) and the sun angle (front-side, 28-36 deg)
  2. world: replace the railway kit with this shot's LITERAL location (references/environments.md)
  3. cast: import specs/props from cast.py (Gate 2 approved), place characters, hold props
  4. performance: key poses per beat (anticipation -> action -> impact -> settle), expressions, blinks, layers
  5. FX on contact frames (sparks / impact_star / dust / glint)
  6. camera: path + target/roll/lens/offset/focus keys, impact shake, handheld (references/camera-grammar.md)
  7. render: --frames for look-dev, --anim for the final
Keep the CLI (--frames/--variants/--still/--anim/--scale/--samples/--out) so the gate tooling works.

Sample shot (3.0 s @ 30 fps): "The boss swung... and MISSED."  (Promontory Summit, 1869)

Run (from anywhere):
  blender -b --factory-startup -P shot01.py -- --still 45 --scale 0.5 --samples 16 --out C:/tmp/look.png
  blender -b --factory-startup -P shot01.py -- --anim --out C:/.../frames/f_####
Beats (frames):
  1-46   FPV swoop down the track into a low hero angle; boss poses with the golden maul (proud)
  18     blink;  8 spike glint
  30-50  anticipation: crouch, lean back, wind the maul up behind the right shoulder (strain face)
  50-56  swing (6 frames, motion-blur smear)
  56     CLANG - the maul hits the RAIL, not the spike: sparks, impact star, dust, camera shake, hat pops
  56-66  cartoon vibration
  64-90  shock face, sweat drop, camera punch-in + dutch
"""
import argparse
import math
import os
import sys

ENGINE = os.path.join(os.path.expanduser("~"), ".claude", "skills", "diorama-toon-shorts", "engine")
sys.path.insert(0, ENGINE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from toonkit import anim, camera, character, core, env, fx, geo, light, mat  # noqa: E402
from cast import BOSS, MAUL_GRIPS, MAUL_LEN, build_maul  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--still", type=int, default=None)
ap.add_argument("--frames", default="")
ap.add_argument("--variants", default="")
ap.add_argument("--anim", action="store_true")
ap.add_argument("--scale", type=float, default=1.0)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--start", type=int, default=1)
ap.add_argument("--end", type=int, default=90)
ap.add_argument("--out", default="")
ap.add_argument("--view", default="Standard")
ap.add_argument("--save-blend", default="")
args = ap.parse_args(argv)

FPS, F0, F1 = 30, 1, 90

# ------------------------------------------------------------------ scene + look
core.new_scene()
core.setup_render(int(1080 * args.scale), int(1920 * args.scale), FPS, F0, F1, samples=args.samples,
                  motion_blur=True, shutter=0.5, view_transform=args.view)
world_col = core.collection("World")
set_col = core.collection("Set")
fx_col = core.collection("FX")
lit = light.apply("golden_day", world_col, sun=(30, 255, 4.3, "#FFE3BC", 0.9))  # low side sun: visible cast shadow
ink = mat.ink()

# ------------------------------------------------------------------ world (stylised diorama, literal location)
env.ground(set_col, material=mat.sand(colors=("#C7834C", "#DA9D63", "#E9BA83")))
laurel = mat.wood("LaurelTie", "#3A2015", "#5A3220", "#7A4A2E", scale=4.0, rough=0.35)
trk = env.track(set_col, y0=-80.0, y1=170.0, gauge=1.2, scatter_from=-17.0, scatter_to=9.0,
                pebble_density=1500.0, special_ties={128: laurel})
TIE = trk["tie_top"]
RAIL_TOP = trk["rail_top"]
env.scrub(set_col)
env.boulders(set_col)
env.mesas(set_col)
env.telegraph(set_col, x=-5.8)
env.banner(set_col, "THE LAST SPIKE \u2022 1869", center=(0.0, 7.5, 3.7), width=5.6, height=1.0,
           font_path="C:/Windows/Fonts/ROCKEB.TTF")

# golden spike in the laurel tie (one tie in front of the boss, beside his right rail)
tie_y = trk["ties"][128].location.y
gold = mat.metal("Gold", "#F6C445", rough=0.16, emission="#FFB82E", emission_strength=0.35)
spike = geo.box("GoldenSpike", 0.026, 0.026, 0.16, set_col, gold, bevel=0.004, seg=1)
spike.location = (-0.46, tie_y, TIE + 0.03)
cap = geo.box("GoldenSpikeHead", 0.05, 0.034, 0.018, set_col, gold, bevel=0.005, seg=1)
cap.location = (-0.46 - 0.008, tie_y, TIE + 0.115)
geo.outline(spike, 0.004, ink)
geo.outline(cap, 0.004, ink)
plaque = geo.box("Plaque", 0.30, 0.12, 0.008, set_col, mat.metal("Silver", "#D9DCE2", rough=0.2), bevel=0.003, seg=1)
plaque.location = (0.25, tie_y, TIE + 0.004)

# ------------------------------------------------------------------ camera
rig = camera.CameraRig("Cam", lens=16, fstop=2.8)
HEAD = Vector((0.0, 0.0, TIE + 1.15))

# ------------------------------------------------------------------ the boss (original character, spec in cast.py)
boss = character.Character("Boss", BOSS, ink, camera=rig.cam, pos=(0.0, -0.02, TIE), yaw=-8.0)
maul = build_maul(boss.col, ink)   # golden maul: pivot at the butt end, handle along +Z
boss.hold(maul, MAUL_GRIPS)


def maul_pose(head_pt, butt_pt):
    """Euler (deg) + butt position so the handle runs butt -> head."""
    d = (Vector(head_pt) - Vector(butt_pt)).normalized()
    q = d.to_track_quat("Z", "Y")
    e = q.to_euler("XYZ")
    return tuple(butt_pt), tuple(math.degrees(a) for a in e)


# key poses (root space; boss faces -Y, his right is -X)
REST = maul_pose((-0.60, 0.30, 1.28), (-0.24, -0.26, 0.60))      # upright at his right side, proud
# wound up: hands in FRONT of the right shoulder (so the crossing left arm reads in front of the chest),
# maul head up and back, clear of the head + hat silhouette
WIND = maul_pose((-0.653, 0.063, 1.447), (-0.30, -0.34, 0.80))
HIT_HEAD = Vector((-0.60, -0.66 - 0.02, RAIL_TOP - TIE + 0.055))  # on the RIGHT RAIL, beside the spike
HIT = maul_pose(tuple(HIT_HEAD), tuple(HIT_HEAD - Vector((-0.20, -0.62, -0.50)).normalized() * MAUL_LEN))
RECOIL = maul_pose(tuple(HIT_HEAD + Vector((0.0, 0.0, 0.10))), tuple(Vector(HIT[0]) + Vector((0.0, 0.0, 0.07))))

b = boss
b.key(1, elbowL=(0.2, -1.0, -0.45), elbowR=(-0.8, -0.45, -0.4))
b.key(1, hold=1.0, prop_pos=REST[0], prop_rot=REST[1], lean=-5, nod=7, squash=1.0, twist=0, hip_h=0.0, turn=-6)
b.key(30, "inout", prop_pos=REST[0], prop_rot=REST[1], lean=-6, nod=9, squash=1.02, turn=-4)
# anticipation (crouch + lean back + wind up; chest twists toward his right = negative twist)
b.key(44, "inout", prop_pos=WIND[0], prop_rot=WIND[1], lean=-12, nod=3, squash=0.93, hip_h=-0.05, twist=-18, turn=6)
b.key(50, "out", prop_pos=WIND[0], prop_rot=WIND[1], lean=-14, squash=1.05, hip_h=-0.02, twist=-22)
# swing (fast in, hard stop)
b.key(56, "in", prop_pos=HIT[0], prop_rot=HIT[1], lean=20, nod=-6, squash=0.90, hip_h=-0.07, twist=-6, turn=-10)
b.key(60, "out", prop_pos=RECOIL[0], prop_rot=RECOIL[1], lean=16, squash=0.96)
b.key(66, "inout", prop_pos=HIT[0], prop_rot=HIT[1], lean=8, nod=6, squash=1.03, hip_h=-0.03, twist=-3, turn=-14)
b.key(90, "inout", lean=5, nod=8, squash=1.04, hip_h=-0.02, turn=-16)
b.key(1, hat_lift=0.0, hat_tilt=-4.0).key(56, "hold", hat_lift=0.0).key(61, "out", hat_lift=0.17, hat_tilt=-14).key(72, "back", hat_lift=0.035, hat_tilt=-11)
b.key(1, sweat=0.0).key(66, "hold", sweat=0.0).key(71, "back", sweat=1.0)
b.key(1, footL=(0.10, -0.02, 0.0), footR=(-0.12, 0.03, 0.0)).key(44, footR=(-0.15, 0.08, 0.0)).key(56, "in", footR=(-0.14, -0.02, 0.0))
b.express(1, "proud").express(40, "strain").express(57, "strain").express(64, "shock")
b.blink(18)
b.add_layer(lambda f, p: p.__setitem__("body_x", p["body_x"] + anim.vibrate(f, 56, 67, 0.028)))
b.add_layer(lambda f, p: p.__setitem__("squash", p["squash"] + 0.012 * math.sin(f * 0.21)))  # breathing
b.bake(F0, F1)

# ------------------------------------------------------------------ FX at the clang (frame 56)
root_m = b.root.matrix_world.copy()  # boss root doesn't rotate during the shot (yaw keyed constant)
hit_world = Vector((0, 0, 0))
yaw = math.radians(-8.0)
hx = HIT_HEAD.x * math.cos(yaw) - HIT_HEAD.y * math.sin(yaw)
hy = HIT_HEAD.x * math.sin(yaw) + HIT_HEAD.y * math.cos(yaw)
hit_world = Vector((hx, hy - 0.02, TIE + HIT_HEAD.z - 0.04))
fx.sparks(fx_col, hit_world, 56, n=30, seed=5)
fx.impact_star(fx_col, rig.cam, hit_world + Vector((0, -0.05, 0.08)), 56, size=0.62)
fx.dust(fx_col, hit_world + Vector((0, 0, -0.04)), 56, n=6, ink=None)
fx.glint(fx_col, rig.cam, Vector((-0.468, tie_y - 0.03, TIE + 0.13)), 6, dur=9, size=0.26)

# ------------------------------------------------------------------ camera performance
# FPV swoop: from 2.6 m down the track to a near-eye-level hero framing (reference: camera ~ character
# head height, wide lens, track vanishing behind him), then a punch-in for the reaction.
rig.path([(0.6, -13.5, 2.6), (0.2, -7.5, 1.75), (-0.1, -4.2, 1.42), (-0.2, -2.45, 1.36), (-0.17, -2.15, 1.40)])
rig.fstop.key(1, 4.0).key(62, 4.0, "hold").key(70, 2.8, "out")
rig.u.key(1, 0.0).key(46, 3.0, "out").key(90, 3.5, "linear")
rig.target.key(1, (0.0, 0.0, TIE + 0.85)).key(46, (-0.10, 0.0, TIE + 0.78), "inout").key(56, (-0.30, -0.35, TIE + 0.55), "inout").key(70, (0.0, -0.02, TIE + 1.12), "out").key(90, (0.0, 0.0, TIE + 1.15), "inout")
rig.focus.key(1, (0.0, 0.0, TIE + 1.15)).key(50, (-0.3, -0.35, TIE + 0.95)).key(62, (0.0, 0.0, TIE + 1.15), "out")
rig.roll.key(1, -9.0).key(28, 3.0, "inout").key(46, 0.0, "inout").key(60, 0.0, "hold").key(70, 5.5, "out").key(90, 6.5, "linear")
rig.lens.key(1, 15.0).key(46, 17.0, "out").key(62, 17.0, "hold").key(70, 21.0, "out").key(90, 22.0, "linear")
rig.offset.key(1, (0, 0, 0)).key(62, (0, 0, 0), "hold").key(70, (0.08, 0.68, 0.06), "out").key(90, (0.09, 0.78, 0.08), "linear")
rig.impact(56, amp=0.016, rot=0.8, decay=7.5, freq=12)
# shorter shutter while the camera shakes, so the impact frames stay readable
sc = bpy.context.scene
for fr, sh in ((55, 0.5), (56, 0.18), (63, 0.18), (66, 0.5)):
    sc.render.motion_blur_shutter = sh
    try:
        sc.render.keyframe_insert("motion_blur_shutter", frame=fr)
    except Exception as ex:
        print("[shot01] shutter not animatable:", ex)
core.set_interp(sc, "motion_blur_shutter", "CONSTANT")
rig.handheld(0.006, 0.25)
rig.bake(F0, F1, FPS)

core.setup_post(**lit["post"])
print("[shot01] built. objects:", len(bpy.data.objects), "| GPU:", core.gpu_info())
for fr in (56, 57, 58):
    sc.frame_set(fr)
    print(f"[shot01] dbg f{fr} shutter={sc.render.motion_blur_shutter:.2f} head={tuple(round(v, 3) for v in boss.head.matrix_world.translation)}"
          f" hat={tuple(round(v, 3) for v in boss.hat_objs[0].matrix_world.translation) if boss.hat_objs else None}"
          f" focus={sc.camera.data.dof.focus_distance:.2f}")

if args.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=args.save_blend)
if args.frames:
    import time
    variants = [v for v in args.variants.split(",") if v]
    for fr in [int(x) for x in args.frames.split(",")]:
        t0 = time.time()
        core.render_still(args.out.replace("####", f"{fr:04d}"), fr)
        print(f"[shot01] frame {fr} rendered in {time.time() - t0:.1f}s")
        for v in variants:  # diagnostics: same frame with one feature switched off
            mb, dof = sc.render.use_motion_blur, sc.camera.data.dof.use_dof
            if v == "nomb":
                sc.render.use_motion_blur = False
            if v == "nodof":
                sc.camera.data.dof.use_dof = False
            core.render_still(args.out.replace("####", f"{fr:04d}_{v}"), fr)
            sc.render.use_motion_blur, sc.camera.data.dof.use_dof = mb, dof
            print(f"[shot01] frame {fr} variant {v} done")
elif args.still is not None:
    core.render_still(args.out or "//still.png", args.still)
elif args.anim:
    core.render_frames(args.out or "//frames/f_####", args.start, args.end)
