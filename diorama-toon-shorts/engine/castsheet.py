"""Gate 2 - character & hero-prop sheets on neutral grey #E8E8E8 (turnaround + every expression).

blender -b --factory-startup -P castsheet.py -- --cast <episode>/cast.py --out <episode>/castsheet [--scale 1]

cast.py defines CAST = {"Name": spec, ...} and optionally PROPS = {"Name": (build_fn(col, ink) -> obj, (rx,ry,rz))}.
Renders each panel with the SAME toon shading the shots use (lit by a key sun, cast shadow on a toon floor that
matches the grey backdrop), then tiles everything into <out>/castsheet.png and runs the silhouette/colour
uniqueness check (post/sheet.py, system python + Pillow).
"""
import argparse
import importlib.util
import math
import os
import shutil
import subprocess
import sys

ENGINE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ENGINE)

import bpy  # noqa: E402

from toonkit import character, core, geo, light, mat  # noqa: E402

GREY = "#E8E8E8"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--cast", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=1.0)
ap.add_argument("--samples", type=int, default=16)
ap.add_argument("--preset", default="golden_day")
args = ap.parse_args(argv)
os.makedirs(args.out, exist_ok=True)

spec = importlib.util.spec_from_file_location("cast", args.cast)
cast = importlib.util.module_from_spec(spec)
sys.path.insert(0, os.path.dirname(os.path.abspath(args.cast)))
spec.loader.exec_module(cast)

W, H = int(640 * args.scale), int(960 * args.scale)
core.new_scene()
core.setup_render(W, H, 30, 1, 1, samples=args.samples, motion_blur=False, view_transform="Standard")
col = core.collection("Sheet")
# same light the shots use (gloss/cel bands depend on it), but the camera sees flat neutral grey
light.apply(args.preset, col, sun=(32, 240, 4.2, "#FFE3BC", 1.2), backdrop=GREY, rim=None)
floor = geo.plane("Floor", 30, 30, col, mat.toon("FloorToon", GREY, "#C3C0D6", threshold=0.3))
ink = mat.ink()

cam_d = bpy.data.cameras.new("SheetCam")
cam_d.type = "ORTHO"
cam = bpy.data.objects.new("SheetCam", cam_d)
col.objects.link(cam)
cam.rotation_euler = (math.radians(90), 0, 0)  # looks along +Y
bpy.context.scene.camera = cam


def frame_box(zmin, zmax, xmid=0.0, pad=1.18):
    h = (zmax - zmin) * pad
    cam_d.ortho_scale = max(h, (zmax - zmin) * pad * W / H) if W > H else h
    cam.location = (xmid, -10.0, (zmin + zmax) / 2)


panels = []
VIEWS = (("front", 0.0), ("three-quarter", -35.0), ("side", -90.0), ("back", 180.0))
for name, s in cast.CAST.items():
    ch = character.Character(name, s, ink, camera=cam, pos=(0, 0, 0), yaw=0.0)
    exprs = list(s.get("expressions", ("neutral",)))
    for i, (_, yaw) in enumerate(VIEWS):
        ch.key(1 + i, "snap", yaw=yaw)
    for j, e in enumerate(exprs):
        ch.key(len(VIEWS) + 1 + j, "snap", yaw=-12.0)
        ch.express(len(VIEWS) + 1 + j, e)
    ch.bake(1, len(VIEWS) + len(exprs))
    R = s.get("head_r", 0.27)
    head_z = s.get("leg_len", 0.46) + s.get("torso_h", 0.54) - 0.07 + R * 0.8
    top = head_z + R + (0.55 if s.get("hat") else 0.05)
    for i, (vname, _) in enumerate(VIEWS):
        frame_box(-0.05, top)
        p = os.path.join(args.out, f"{name}_{i}_{vname}.png")
        core.render_still(p, 1 + i)
        panels.append((name, vname, p))
    for j, e in enumerate(exprs):
        frame_box(head_z - R * 1.35, head_z + R * 1.6)
        p = os.path.join(args.out, f"{name}_face_{j}_{e}.png")
        core.render_still(p, len(VIEWS) + 1 + j)
        panels.append((name, e, p))
    for o in ch.col.all_objects:
        o.hide_render = True

for pname, (build, rot) in getattr(cast, "PROPS", {}).items():
    pc = core.collection("Prop_" + pname.replace(" ", "_"))
    ob = build(pc, ink)
    ob.rotation_euler = rot
    ob.location = (0, 0, 0.35)
    bpy.context.view_layer.update()
    zs = [(o.matrix_world @ v.co).z for o in pc.all_objects if o.type == "MESH" for v in o.data.vertices]
    xs = [(o.matrix_world @ v.co).x for o in pc.all_objects if o.type == "MESH" for v in o.data.vertices]
    frame_box(min(zs) - 0.1, max(zs), (min(xs) + max(xs)) / 2, pad=1.4)
    p = os.path.join(args.out, f"prop_{pname.replace(' ', '_')}.png")
    core.render_still(p, 1)
    panels.append(("props", pname, p))
    for o in pc.all_objects:
        o.hide_render = True

with open(os.path.join(args.out, "panels.txt"), "w", encoding="utf-8") as f:
    for row in panels:
        f.write("\t".join(row) + "\n")
py = shutil.which("python") or shutil.which("python3")
if py:
    r = subprocess.run([py, "-I", os.path.join(ENGINE, "post", "sheet.py"), args.out], capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-2000:])
print("[castsheet] panels:", len(panels), "->", args.out)
