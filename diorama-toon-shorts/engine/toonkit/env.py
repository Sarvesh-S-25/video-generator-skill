"""Environment kits: stylised 3D miniature-diorama worlds (never flat 2D backdrops).

Each kit returns the objects it made plus any 'anchor' heights a shot needs
(e.g. the tie-top height a character stands on).
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from . import core, geo, mat


# ----------------------------------------------------------------- geometry-nodes scatter
def _sock(sockets, name, kind=None):
    for s in sockets:
        if s.name == name and (kind is None or s.type == kind):
            return s
    raise KeyError(f"socket {name}/{kind}")


def scatter(target, source_col, density, scale=(0.02, 0.05), seed=0, attr="peb", keep_surface=True,
            flatten=1.0, rot=True):
    """Instance random members of source_col over target's faces; writes a per-instance
    random float attribute `attr` (read in shaders with an INSTANCER Attribute node)."""
    ng = bpy.data.node_groups.new(f"Scatter_{target.name}", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    dist = N.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "RANDOM"
    _sock(dist.inputs, "Density").default_value = density
    _sock(dist.inputs, "Seed").default_value = seed
    L.new(gi.outputs[0], dist.inputs["Mesh"])
    ci = N.new("GeometryNodeCollectionInfo")
    _sock(ci.inputs, "Collection").default_value = source_col
    _sock(ci.inputs, "Separate Children").default_value = True
    _sock(ci.inputs, "Reset Children").default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints")
    L.new(dist.outputs["Points"], iop.inputs["Points"])
    L.new(ci.outputs[0], iop.inputs["Instance"])
    _sock(iop.inputs, "Pick Instance").default_value = True
    ridx = N.new("FunctionNodeRandomValue"); ridx.data_type = "INT"
    _sock(ridx.inputs, "Min", "INT").default_value = 0
    _sock(ridx.inputs, "Max", "INT").default_value = 997
    _sock(ridx.inputs, "Seed", "INT").default_value = seed + 1
    L.new(_sock(ridx.outputs, "Value", "INT"), _sock(iop.inputs, "Instance Index"))
    if rot:
        rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"
        _sock(rr.inputs, "Min", "VECTOR").default_value = (0, 0, 0)
        _sock(rr.inputs, "Max", "VECTOR").default_value = (6.283, 6.283, 6.283)
        _sock(rr.inputs, "Seed", "INT").default_value = seed + 2
        L.new(_sock(rr.outputs, "Value", "VECTOR"), _sock(iop.inputs, "Rotation"))
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"
    _sock(rs.inputs, "Min", "VALUE").default_value = scale[0]
    _sock(rs.inputs, "Max", "VALUE").default_value = scale[1]
    _sock(rs.inputs, "Seed", "INT").default_value = seed + 3
    cxyz = N.new("ShaderNodeCombineXYZ")
    L.new(_sock(rs.outputs, "Value", "VALUE"), cxyz.inputs[0])
    L.new(_sock(rs.outputs, "Value", "VALUE"), cxyz.inputs[1])
    mz = N.new("ShaderNodeMath"); mz.operation = "MULTIPLY"; mz.inputs[1].default_value = flatten
    L.new(_sock(rs.outputs, "Value", "VALUE"), mz.inputs[0])
    L.new(mz.outputs[0], cxyz.inputs[2])
    L.new(cxyz.outputs[0], _sock(iop.inputs, "Scale"))
    st = N.new("GeometryNodeStoreNamedAttribute")
    st.data_type = "FLOAT"
    st.domain = "INSTANCE"
    _sock(st.inputs, "Name").default_value = attr
    ra = N.new("FunctionNodeRandomValue"); ra.data_type = "FLOAT"
    _sock(ra.inputs, "Seed", "INT").default_value = seed + 4
    L.new(_sock(ra.outputs, "Value", "VALUE"), _sock(st.inputs, "Value", "VALUE"))
    L.new(iop.outputs["Instances"], st.inputs["Geometry"])
    if keep_surface:
        j = N.new("GeometryNodeJoinGeometry")
        L.new(st.outputs[0], j.inputs[0])
        L.new(gi.outputs[0], j.inputs[0])
        L.new(j.outputs[0], go.inputs[0])
    else:
        L.new(st.outputs[0], go.inputs[0])
    mod = target.modifiers.new("scatter", "NODES")
    mod.node_group = ng
    return mod


def _variants(name, n, make):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)  # NOT linked to the scene
    for i in range(n):
        col.objects.link(make(i))
    return col


def pebble_source(material, n=14, seed=7, subdiv=2):
    rnd = random.Random(seed)

    def make(i):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
        sx, sy, sz = rnd.uniform(0.8, 1.3), rnd.uniform(0.7, 1.1), rnd.uniform(0.45, 0.75)
        for v in bm.verts:
            n_ = 1 + 0.16 * math.sin(v.co.x * 3.1 + i) * math.cos(v.co.y * 2.7 + i * 0.7)
            v.co.x *= sx * n_; v.co.y *= sy * n_; v.co.z *= sz * n_
        me = bpy.data.meshes.new(f"peb{i}")
        bm.to_mesh(me); bm.free()
        me.shade_smooth()
        me.materials.append(material)
        return bpy.data.objects.new(f"peb{i}", me)
    return _variants("PebbleSrc", n, make)


def bush_source(material, n=6, seed=11):
    rnd = random.Random(seed)

    def make(i):
        bm = bmesh.new()
        for k in range(rnd.randint(3, 5)):
            g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rnd.uniform(0.5, 0.8))
            off = Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(0.2, 0.6)))
            for v in g["verts"]:
                v.co += off
        me = bpy.data.meshes.new(f"bush{i}")
        bm.to_mesh(me); bm.free()
        me.shade_smooth()
        me.materials.append(material)
        return bpy.data.objects.new(f"bush{i}", me)
    return _variants("BushSrc", n, make)


# ----------------------------------------------------------------- ground + track
def ground(col, size=1400.0, material=None):
    material = material or mat.sand()
    g = geo.plane("Ground", size, size, col, material, subdiv=8)
    return g


def track(col, y0=-80.0, y1=160.0, gauge=1.2, tie_spacing=0.62, scatter_from=-30.0, scatter_to=12.0,
          pebble_density=520.0, seed=3, special_ties=None):
    """Railway kit. Returns dict(tie_top=z, rail_top=z, rails=(xL, xR), objects=...)."""
    rnd = random.Random(seed)
    bed_h = 0.24
    # reference ballast: small mauve / red-brown / grey stones (mean #7C5D60, high variance)
    pal = ("#5B3B3A", "#7A4E48", "#94695F", "#B48C80", "#6E6470", "#8F8790", "#C9A99A", "#4A3436")
    pm = mat.pebble(palette=pal)
    bed_mat = mat.gravel("Ballast", palette=pal)
    prof = [(-1.95, 0.0), (1.95, 0.0), (1.30, bed_h), (-1.30, bed_h)]
    far_a = geo.prism_along_y("BallastFarA", prof, y0, scatter_from, col, bed_mat)
    near = geo.prism_along_y("BallastNear", prof, scatter_from, scatter_to, col, bed_mat)
    far_b = geo.prism_along_y("BallastFarB", prof, scatter_to, y1, col, bed_mat)
    src = pebble_source(pm, subdiv=1)
    scatter(near, src, pebble_density, (0.011, 0.025), seed=seed, flatten=1.0)
    # gravel shoulders on the ground either side, for the camera's low passes
    for side in (-1, 1):
        sh = geo.plane(f"Shoulder{side}", 2.6, scatter_to - scatter_from, col, bed_mat, subdiv=2)
        sh.location = (side * 3.1, (scatter_from + scatter_to) / 2, 0.004)
        scatter(sh, src, pebble_density * 0.30, (0.010, 0.022), seed=seed + side * 7, keep_surface=False)

    tie_h, tie_w, tie_len = 0.13, 0.22, 2.05
    tie_z = bed_h - 0.04 + tie_h / 2
    # weathered grey-brown ties (reference #58485B in shade)
    wood = [mat.wood(f"TieWood{i}", "#574E49", "#6F655E", "#8A7F76", scale=7.0, seed=i * 1.37, rough=0.9,
                     distortion=1.6) for i in range(4)]
    tie_proto = geo.box("TieProto", tie_len, tie_w, tie_h, col, wood[0], bevel=0.012, seg=2)
    tie_proto.location = (0, y0 - 50, -50)  # parked
    plate_m = mat.principled("TiePlate", "#3A3431", rough=0.6, metal=0.7)
    plate_proto = geo.box("PlateProto", 0.34, 0.17, 0.014, col, plate_m, bevel=0.003, seg=1)
    plate_proto.location = (0, y0 - 50, -50)
    ties = []
    special_ties = special_ties or {}
    y = y0
    i = 0
    while y < y1:
        t = bpy.data.objects.new(f"Tie{i}", tie_proto.data)
        col.objects.link(t)
        t.location = (rnd.uniform(-0.03, 0.03), y + rnd.uniform(-0.02, 0.02), tie_z + rnd.uniform(-0.006, 0.004))
        t.rotation_euler.z = math.radians(rnd.uniform(-1.6, 1.6))
        t.material_slots[0].link = "OBJECT"
        choice = rnd.choice(wood)
        t.material_slots[0].material = special_ties.get(i) or choice
        ties.append(t)
        for sgn in (-1, 1):
            pl = bpy.data.objects.new(f"Plate{i}_{sgn}", plate_proto.data)
            col.objects.link(pl)
            pl.location = (sgn * gauge / 2, t.location.y, tie_z + tie_h / 2 + 0.007)
        y += tie_spacing
        i += 1
    tie_top = tie_z + tie_h / 2
    base = tie_top + 0.014
    steel = mat.principled("RailSteel", "#B3ADA7", rough=0.30, metal=1.0)  # polished silver like the reference
    rails = []
    for sgn in (-1, 1):
        x = sgn * gauge / 2
        prof_r = [(x - 0.066, base), (x + 0.066, base), (x + 0.066, base + 0.014), (x + 0.012, base + 0.022),
                  (x + 0.012, base + 0.082), (x + 0.036, base + 0.09), (x + 0.036, base + 0.13), (x - 0.036, base + 0.13),
                  (x - 0.036, base + 0.09), (x - 0.012, base + 0.082), (x - 0.012, base + 0.022), (x - 0.066, base + 0.014)]
        rails.append(geo.prism_along_y(f"Rail{sgn}", prof_r, y0, y1, col, steel))
    return dict(tie_top=tie_top, rail_top=base + 0.13, rails=(-gauge / 2, gauge / 2), ties=ties,
                tie_spacing=tie_spacing, y0=y0, rails_obj=rails)


def scrub(col, x_ranges=((3.6, 45.0), (-45.0, -3.6)), y_range=(-35.0, 60.0), density=0.06, seed=5):
    bm_mat = mat.principled("Sage", "#8C9A6A", rough=0.9)
    src = bush_source(bm_mat)
    objs = []
    for k, (xa, xb) in enumerate(x_ranges):
        area = geo.plane(f"ScrubArea{k}", abs(xb - xa), y_range[1] - y_range[0], col, bm_mat, subdiv=2)
        area.location = ((xa + xb) / 2, sum(y_range) / 2, 0.0)
        scatter(area, src, density, (0.18, 0.42), seed=seed + k, keep_surface=False, flatten=0.8)
        objs.append(area)
    return objs


def mesas(col, specs=None, seed=21, palette=None):
    """Distant layered buttes. specs: list of (x, y, radius, height)."""
    rnd = random.Random(seed)
    rock_m = mat.strata_rock(palette=palette) if palette else mat.strata_rock()
    specs = specs or [(-160, 420, 90, 62), (120, 520, 130, 48), (330, 300, 70, 85), (-380, 260, 110, 40),
                      (40, 900, 260, 95), (-90, 700, 120, 70), (520, 650, 160, 58)]
    out = []
    for i, (x, y, r, h) in enumerate(specs):
        ob = geo.rock(f"Mesa{i}", r, h, col, rock_m, seed=seed + i, seg=22, rings=7, jag=0.12, terrace=0.05)
        ob.location = (x, y, -2.0)
        ob.rotation_euler.z = rnd.uniform(0, 6.28)
        out.append(ob)
    return out


def boulders(col, n=14, area=((-18, 18), (-20, 40)), avoid_x=3.2, seed=31):
    rnd = random.Random(seed)
    rock_m = mat.strata_rock("BoulderRock", band_scale=1.6, warp=0.6)
    out = []
    for i in range(n):
        x = rnd.uniform(*area[0])
        if abs(x) < avoid_x:
            x = math.copysign(avoid_x + rnd.uniform(0.5, 6), x)
        y = rnd.uniform(*area[1])
        r = rnd.uniform(0.4, 1.6)
        ob = geo.rock(f"Boulder{i}", r, r * rnd.uniform(0.6, 1.2), col, rock_m, seed=seed + i, seg=9, rings=3, jag=0.25, flat_top=False)
        ob.location = (x, y, -0.1)
        out.append(ob)
    return out


def clouds(col, specs=None, seed=41):
    cm = mat.cloud()
    specs = specs or [(-150, 380, 150, 60), (90, 460, 190, 75), (260, 330, 125, 52), (-320, 300, 165, 62),
                      (170, 240, 210, 44), (-60, 280, 245, 50), (420, 480, 220, 66), (-30, 520, 300, 80),
                      (-260, 520, 260, 70), (330, 160, 170, 40)]
    out = []
    for i, (x, y, z, s) in enumerate(specs):
        ob = geo.metaball_cloud(f"Cloud{i:02d}", col, cm, size=s, seed=seed + i)
        ob.location = (x, y, z)
        out.append(ob)
    return out


def telegraph(col, x=-5.6, y0=-60.0, y1=320.0, spacing=26.0, height=6.4, seed=51):
    rnd = random.Random(seed)
    pole_m = mat.wood("PoleWood", "#4E3420", "#6B4A2E", "#8A6440", grain_axis="Z", scale=1.5)
    glass = mat.principled("Insulator", "#7FC8B5", rough=0.15)
    wire_m = mat.flat("Wire", "#2A2624")
    tops = []
    y = y0
    i = 0
    while y < y1:
        p = geo.cylinder(f"Pole{i}", 0.11, 0.085, height, col, pole_m, 12, True, True)
        p.location = (x + rnd.uniform(-0.1, 0.1), y, 0)
        p.rotation_euler.y = math.radians(rnd.uniform(-1.5, 1.5))
        arm = geo.box(f"Arm{i}", 1.5, 0.1, 0.1, col, pole_m, bevel=0.01, seg=1)
        arm.location = (p.location.x, y, height - 0.35)
        ins = []
        for k, dx in enumerate((-0.62, -0.25, 0.25, 0.62)):
            g = geo.cylinder(f"Ins{i}_{k}", 0.035, 0.03, 0.1, col, glass, 10, True, True)
            g.location = (p.location.x + dx, y, height - 0.3)
            ins.append((p.location.x + dx, y, height - 0.18))
        tops.append(ins)
        y += spacing
        i += 1
    for a, b in zip(tops[:-1], tops[1:]):
        for k in range(4):
            pa, pb = Vector(a[k]), Vector(b[k])
            pts = []
            for s in range(13):
                t = s / 12
                q = pa.lerp(pb, t)
                q.z -= 0.55 * 4 * t * (1 - t)
                pts.append(q)
            w = geo.polyline_curve(f"Wire{len(pts)}_{k}_{a[0][1]:.0f}", 13, 0.008, col, wire_m, res=1, caps=False)
            geo.set_polyline(w, pts)
            w.visible_shadow = False
    return tops


def banner(col, text, center=(0.0, 7.0, 3.9), width=5.2, height=0.95, font_path=None,
           cloth="#F1E3C4", ink="#7E1622", trim="#B3262E", pole_gap=None):
    pole_gap = pole_gap or width + 0.6
    pole_m = mat.wood("BannerPole", "#4E3420", "#6B4A2E", "#8A6440", grain_axis="Z", scale=1.5)
    for sgn in (-1, 1):
        p = geo.cylinder(f"BannerPole{sgn}", 0.07, 0.06, center[2] + height / 2 + 0.6, col, pole_m, 12, True, True)
        p.location = (center[0] + sgn * pole_gap / 2, center[1], 0)
    cm = mat.principled("BannerCloth", cloth, rough=0.85)
    b = geo.plane("Banner", width, height, col, cm, subdiv=12)
    b.rotation_euler.x = math.radians(90)
    b.location = center
    for v in b.data.vertices:  # gentle sag/wave
        v.co.z += 0.06 * math.sin(v.co.x * 2.2)
        v.co.y -= 0.05 * (1 - (2 * v.co.x / width) ** 2)
    tm = mat.principled("BannerTrim", trim, rough=0.8)
    for sgn in (-1, 1):
        t = geo.box(f"BannerTrim{sgn}", width, 0.012, 0.07, col, tm)
        t.location = (center[0], center[1] - 0.03, center[2] + sgn * (height / 2 - 0.02) - 0.05)
    cu = bpy.data.curves.new("BannerText", "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = height * 0.52
    cu.extrude = 0.004
    if font_path:
        try:
            cu.font = bpy.data.fonts.load(font_path)
        except Exception as ex:
            print("[toonkit] font", ex)
    cu.materials.append(mat.flat("BannerInk", ink))
    tx = bpy.data.objects.new("BannerText", cu)
    col.objects.link(tx)
    tx.rotation_euler.x = math.radians(90)
    tx.location = (center[0], center[1] - 0.075, center[2] - 0.04)  # just in front of the sag at the middle
    tx.visible_shadow = False
    return b, tx


def floor_tiles(col, center=(0.0, 0.0), width=12.0, depth=8.0, style="tile",
                col_a="#EDE4D3", col_b="#B8C0D0", mortar="#585468",
                tile_size=0.55, roughness=0.52, bump=0.28, name="InteriorFloor"):
    """Rich procedural interior floor with real grout/plank seams, tonal variation & bump depth.

    Avoids plain flat 2-color planes while rendering in ~0.6s/frame on iGPU.
    style: 'tile' (checkered/grid ceramic tiles with recessed grout + noise wear)
           'wood' (staggered hardwood planks with plank seams + stretched wood grain)
    """
    from .paint import hex_rgb

    m = bpy.data.materials.new(f"{name}_Mat")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Brick texture generates crisp grout/plank seams + subtle per-tile tonal variation
    brk = nt.nodes.new("ShaderNodeTexBrick")
    brk.inputs["Color1"].default_value = (*hex_rgb(col_a), 1.0)
    brk.inputs["Color2"].default_value = (*hex_rgb(col_b), 1.0)
    brk.inputs["Mortar"].default_value = (*hex_rgb(mortar), 1.0)
    brk.inputs["Bias"].default_value = 0.0
    if style == "wood":
        brk.offset = 0.5
        brk.inputs["Scale"].default_value = 1.0 / max(tile_size, 0.05)
        brk.inputs["Brick Width"].default_value = 2.4
        brk.inputs["Row Height"].default_value = 0.28
        brk.inputs["Mortar Size"].default_value = 0.012
        brk.inputs["Mortar Smooth"].default_value = 0.25
    else:
        brk.offset = 0.0
        brk.inputs["Scale"].default_value = 1.0 / max(tile_size, 0.05)
        brk.inputs["Brick Width"].default_value = 1.0
        brk.inputs["Row Height"].default_value = 1.0
        brk.inputs["Mortar Size"].default_value = 0.022
        brk.inputs["Mortar Smooth"].default_value = 0.20

    # Subtle surface wear / grain noise mixed into color & roughness so tiles never look flat/plastic
    noi = nt.nodes.new("ShaderNodeTexNoise")
    noi.inputs["Scale"].default_value = 14.0 if style == "wood" else 6.5
    noi.inputs["Detail"].default_value = 6.0
    noi.inputs["Roughness"].default_value = 0.65
    if style == "wood":
        mp_g = nt.nodes.new("ShaderNodeMapping")
        mp_g.inputs["Scale"].default_value = (0.35, 3.8, 1.0)
        nt.links.new(tc.outputs["Object"], mp_g.inputs["Vector"])
        nt.links.new(mp_g.outputs["Vector"], noi.inputs["Vector"])
    else:
        nt.links.new(mp.outputs["Vector"], noi.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.14 if style == "tile" else 0.22
    nt.links.new(mp.outputs["Vector"], brk.inputs["Vector"])
    nt.links.new(brk.outputs["Color"], mix.inputs["A"])
    nt.links.new(noi.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness variation (grout stays matte, tile/wood has gentle sheen variation)
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = max(0.15, roughness - 0.14)
    rmap.inputs["To Max"].default_value = min(0.95, roughness + 0.18)
    nt.links.new(noi.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    # Real bump depth along grout / plank seams
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    bmp.inputs["Distance"].default_value = 0.012
    nt.links.new(brk.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    fl = geo.box(name, width, depth, 0.20, col, m)
    fl.location = (center[0], center[1], -0.10)
    return fl


def room(col, center=(0.0, 0.0), width=10.0, depth=6.0, height=3.4,
         wall_mat=None, ceiling_mat=None, trim_mat=None, windows=None, name="Room"):
    """Fully enclosed 3D interior room shell (back wall, left/right side walls, ceiling slab,
    baseboards & crown molding). Prevents open sky from ever peeking above or beside interior walls.

    windows: optional list of (wx, wz, ww, wh) cutouts on the back wall (+Y), framed with sill & mullions
             so exterior sky/sunlight enters ONLY through real framed windows.
    """
    wall_mat = wall_mat or mat.toon(f"{name}_Wall", "#F4EDE0", "#C5B9CE", threshold=0.35)
    ceiling_mat = ceiling_mat or mat.toon(f"{name}_Ceil", "#F7F4EE", "#CBC4D6", threshold=0.35)
    trim_mat = trim_mat or mat.toon(f"{name}_Trim", "#9E6E46", "#6A4732", threshold=0.35)

    cx, cy = center
    y_back = cy + depth / 2.0
    x_left = cx - width / 2.0
    x_right = cx + width / 2.0
    t = 0.22
    objs = []

    # Ceiling slab (extends slightly past walls so zero light/sky leaks at corners)
    ceil = geo.box(f"{name}_Ceiling", width + 0.6, depth + 0.6, 0.20, col, ceiling_mat)
    ceil.location = (cx, cy, height + 0.10)
    ceil.visible_shadow = False  # keeps interior bright when lit by exterior sun preset
    objs.append(ceil)

    # Left & right return walls
    wl = geo.box(f"{name}_WallL", t, depth + 0.4, height + 0.2, col, wall_mat)
    wl.location = (x_left - t / 2.0, cy, height / 2.0)
    wr = geo.box(f"{name}_WallR", t, depth + 0.4, height + 0.2, col, wall_mat)
    wr.location = (x_right + t / 2.0, cy, height / 2.0)
    objs += [wl, wr]

    # Back wall (+Y), split cleanly around any framed window cutouts
    wins = sorted(windows or [], key=lambda w: w[0])
    cur_x = x_left
    for wi, (wx, wz, ww, wh) in enumerate(wins):
        w_x0 = max(cur_x, wx - ww / 2.0)
        w_x1 = min(x_right, wx + ww / 2.0)
        if w_x0 > cur_x + 0.02:
            seg = geo.box(f"{name}_BackSeg{wi}", w_x0 - cur_x, t, height + 0.2, col, wall_mat)
            seg.location = ((cur_x + w_x0) / 2.0, y_back + t / 2.0, height / 2.0)
            objs.append(seg)
        # Below & above window opening
        bot_h = max(0.05, wz - wh / 2.0)
        top_z0 = wz + wh / 2.0
        top_h = max(0.05, height - top_z0)
        wb = geo.box(f"{name}_WinBot{wi}", w_x1 - w_x0, t, bot_h, col, wall_mat)
        wb.location = ((w_x0 + w_x1) / 2.0, y_back + t / 2.0, bot_h / 2.0)
        wt = geo.box(f"{name}_WinTop{wi}", w_x1 - w_x0, t, top_h + 0.2, col, wall_mat)
        wt.location = ((w_x0 + w_x1) / 2.0, y_back + t / 2.0, top_z0 + (top_h + 0.2) / 2.0)
        # Window sill & mullions
        sill = geo.box(f"{name}_WinSill{wi}", (w_x1 - w_x0) + 0.14, t + 0.12, 0.06, col, trim_mat, bevel=0.01, seg=1)
        sill.location = ((w_x0 + w_x1) / 2.0, y_back + t / 2.0 - 0.04, bot_h + 0.02)
        mv = geo.box(f"{name}_WinMullV{wi}", 0.06, 0.08, wh, col, wall_mat)
        mv.location = ((w_x0 + w_x1) / 2.0, y_back + t / 2.0, wz)
        mh = geo.box(f"{name}_WinMullH{wi}", w_x1 - w_x0, 0.08, 0.06, col, wall_mat)
        mh.location = ((w_x0 + w_x1) / 2.0, y_back + t / 2.0, wz)
        objs += [wb, wt, sill, mv, mh]
        cur_x = w_x1
    if cur_x < x_right - 0.02:
        seg = geo.box(f"{name}_BackEnd", x_right - cur_x, t, height + 0.2, col, wall_mat)
        seg.location = ((cur_x + x_right) / 2.0, y_back + t / 2.0, height / 2.0)
        objs.append(seg)

    # Baseboard & crown molding along back & side walls (grounds the room visually)
    bb_b = geo.box(f"{name}_BaseBack", width, 0.06, 0.14, col, trim_mat, bevel=0.008, seg=1)
    bb_b.location = (cx, y_back - 0.02, 0.07)
    cr_b = geo.box(f"{name}_CrownBack", width, 0.10, 0.12, col, trim_mat, bevel=0.008, seg=1)
    cr_b.location = (cx, y_back - 0.03, height - 0.06)
    objs += [bb_b, cr_b]
    for sgn, sx in (("L", x_left + 0.02), ("R", x_right - 0.02)):
        bb = geo.box(f"{name}_Base{sgn}", 0.06, depth, 0.14, col, trim_mat, bevel=0.008, seg=1)
        bb.location = (sx, cy, 0.07)
        cr = geo.box(f"{name}_Crown{sgn}", 0.10, depth, 0.12, col, trim_mat, bevel=0.008, seg=1)
        cr.location = (sx, cy, height - 0.06)
        objs += [bb, cr]
    return objs


def stone_well(col, ink, pos=(0.0, 0.0, 0.0), dry=True, name="StoneWell"):
    """Multi-part cobblestone 3D well with individual stacked stones, timber posts, pitched shingled roof,
    hand winch crank, and hanging rope (replaces bare cylinder wells)."""
    px, py, pz = pos
    m_st1 = mat.toon(f"{name}_St1", "#9E958C", "#635E70", threshold=0.35)
    m_st2 = mat.toon(f"{name}_St2", "#877F78", "#534E60", threshold=0.35)
    m_wood = mat.wood(f"{name}_Wood", "#7A5233", "#543520", "#9A6B46", grain_axis="Z", scale=2.0)
    m_roof = mat.toon(f"{name}_Roof", "#8C3E2E", "#592528", threshold=0.35)
    m_iron = mat.toon(f"{name}_Iron", "#4A4F5A", "#2A2D38", spec=0.75, threshold=0.35)
    objs = []

    # 3 staggered courses of individual bevelled cobblestones around the well ring!
    n_stones = 14
    r_ring = 0.68
    for row in range(3):
        rz = pz + 0.12 + row * 0.22
        ang_off = (math.pi / n_stones) * (row % 2)
        for i in range(n_stones):
            a = 2.0 * math.pi * i / n_stones + ang_off
            st = geo.box(f"{name}_S_{row}_{i}", 0.28, 0.20, 0.20, col,
                         m_st1 if (i + row) % 2 == 0 else m_st2, bevel=0.025, seg=1)
            st.location = (px + r_ring * math.cos(a), py + r_ring * math.sin(a), rz)
            st.rotation_euler = (0.0, 0.0, a + math.pi / 2.0)
            objs.append(st)

    # Interior fill: dark shaft hole (dry) or glowing turquoise water (full)
    if dry:
        fill = geo.cylinder(f"{name}_Hole", 0.56, 0.56, 0.04, col, mat.flat(f"{name}_Dark", "#101016"), 18, True, True, z0=pz + 0.64)
    else:
        fill = geo.cylinder(f"{name}_Water", 0.58, 0.58, 0.06, col,
                            mat.principled(f"{name}_WatM", "#3BC8F5", rough=0.06, emission="#2EB8EB", emission_strength=1.1),
                            18, True, True, z0=pz + 0.63)
    fill.location = (px, py, 0.0)
    objs.append(fill)

    # Timber support posts + horizontal winch axle + hand crank
    for sgn in (-1, 1):
        post = geo.box(f"{name}_Post_{sgn}", 0.13, 0.13, 2.05, col, m_wood, bevel=0.012, seg=1)
        post.location = (px + sgn * 0.78, py, pz + 1.02)
        geo.outline(post, 0.007, ink, col)
        objs.append(post)
    axle = geo.cylinder(f"{name}_Axle", 0.055, 0.055, 1.72, col, m_wood, 12, True, True)
    axle.location = (px, py, pz + 1.55)
    axle.rotation_euler = (0.0, math.radians(90.0), 0.0)
    crank = geo.box(f"{name}_Crank", 0.06, 0.06, 0.34, col, m_iron, bevel=0.008, seg=1)
    crank.location = (px + 0.90, py - 0.12, pz + 1.55)
    crank.rotation_euler = (math.radians(45.0), 0.0, 0.0)
    rope = geo.cylinder(f"{name}_Rope", 0.02, 0.02, 0.95, col, mat.toon(f"{name}_RopeM", "#C8A464", "#8A6C3D"), 8, True, True, z0=pz + 0.62)
    rope.location = (px, py, 0.0)
    objs += [axle, crank, rope]

    # Pitched shingled roof (2 sloped roof slabs + ridge cap)
    for sgn in (-1, 1):
        sl = geo.box(f"{name}_Roof_{sgn}", 1.98, 0.92, 0.09, col, m_roof, bevel=0.015, seg=1)
        sl.location = (px, py + sgn * 0.36, pz + 2.26)
        sl.rotation_euler = (math.radians(-sgn * 32.0), 0.0, 0.0)
        geo.outline(sl, 0.008, ink, col)
        objs.append(sl)
    ridge = geo.box(f"{name}_Ridge", 2.02, 0.14, 0.12, col, m_wood, bevel=0.015, seg=1)
    ridge.location = (px, py, pz + 2.52)
    objs.append(ridge)
    return objs


def farmhouse(col, ink, pos=(0.0, 0.0, 0.0), yaw=0.0, scale=1.0, wall_col="#D8C8AE", roof_col="#8C3E2E", name="Farmhouse"):
    """Detailed 3D mid-ground farmhouse/barn with pitched roof, chimney, porch posts, framed windows & door."""
    m_wall = mat.toon(f"{name}_Wall", wall_col, "#96857D", threshold=0.35)
    m_roof = mat.toon(f"{name}_Roof", roof_col, "#592528", threshold=0.35)
    m_wood = mat.wood(f"{name}_Wood", "#6E482A", "#4A2E1A", "#8F603B", grain_axis="Z", scale=2.0)
    m_win = mat.principled(f"{name}_Win", "#FFE6A3", rough=0.15, emission="#FFCE66", emission_strength=0.45)

    root = geo.empty(name, col, pos)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw))
    root.scale = (scale, scale, scale)

    body = geo.box(f"{name}_Body", 4.2, 3.2, 2.5, col, m_wall, bevel=0.04, seg=1)
    geo.parent_keep(body, root, (0.0, 0.0, 1.25))
    geo.outline(body, 0.012, ink, col)

    # Pitched roof + chimney
    for sgn in (-1, 1):
        rf = geo.box(f"{name}_Rf_{sgn}", 4.6, 2.15, 0.16, col, m_roof, bevel=0.02, seg=1)
        rf.rotation_euler = (math.radians(-sgn * 30.0), 0.0, 0.0)
        geo.parent_keep(rf, root, (0.0, sgn * 0.85, 2.95))
        geo.outline(rf, 0.012, ink, col)
    chim = geo.box(f"{name}_Chimney", 0.55, 0.55, 1.4, col, mat.toon(f"{name}_Brick", "#9E4C3C", "#66302E"), bevel=0.02, seg=1)
    geo.parent_keep(chim, root, (1.25, 0.45, 3.45))

    # Front door & framed glowing windows
    door = geo.box(f"{name}_Door", 0.78, 0.08, 1.55, col, m_wood, bevel=0.015, seg=1)
    geo.parent_keep(door, root, (0.0, -1.61, 0.78))
    for wx in (-1.25, 1.25):
        wf = geo.box(f"{name}_WFrame_{wx}", 0.72, 0.10, 0.72, col, m_wood, bevel=0.01, seg=1)
        geo.parent_keep(wf, root, (wx, -1.61, 1.52))
        wg = geo.box(f"{name}_WGlass_{wx}", 0.58, 0.06, 0.58, col, m_win)
        geo.parent_keep(wg, root, (wx, -1.64, 1.52))

    # Covered front porch roof + 3 porch posts
    porch = geo.box(f"{name}_Porch", 4.3, 1.15, 0.10, col, m_roof, bevel=0.015, seg=1)
    porch.rotation_euler = (math.radians(14.0), 0.0, 0.0)
    geo.parent_keep(porch, root, (0.0, -2.10, 2.05))
    for px in (-1.95, 0.0, 1.95):
        pp = geo.box(f"{name}_PPost_{px}", 0.12, 0.12, 1.92, col, m_wood)
        geo.parent_keep(pp, root, (px, -2.52, 0.96))
    return root


def windmill(col, ink, pos=(0.0, 0.0, 0.0), height=5.8, f0=1, f1=300, rpm=12.0, name="Windmill"):
    """Tall timber-framed farm windmill with animated spinning slatted wheel (adds living background motion!)."""
    m_wood = mat.wood(f"{name}_Wood", "#7A5233", "#52341F", "#9A6B46", grain_axis="Z", scale=2.0)
    m_blade = mat.toon(f"{name}_Blade", "#B8C2CC", "#788296", spec=0.65, threshold=0.35)
    root = geo.empty(name, col, pos)

    # 4 tapered corner legs + cross braces
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg = geo.box(f"{name}_Leg_{sx}_{sy}", 0.14, 0.14, height, col, m_wood)
            leg.rotation_euler = (math.radians(sy * 6.5), math.radians(-sx * 6.5), 0.0)
            geo.parent_keep(leg, root, (sx * 0.42, sy * 0.42, height / 2.0))
    for bz in (height * 0.35, height * 0.68):
        w = 1.15 * (1.0 - bz / (height * 1.25))
        br = geo.box(f"{name}_Br_{bz:.1f}", w, w, 0.10, col, m_wood)
        geo.parent_keep(br, root, (0.0, 0.0, bz))

    # Spinning wheel hub + 8 blades
    hub = geo.empty(f"{name}_Hub", col)
    geo.parent_keep(hub, root, (0.0, -0.45, height + 0.10))
    for bi in range(8):
        a = 2.0 * math.pi * bi / 8.0
        bl = geo.box(f"{name}_Bl_{bi}", 0.22, 0.04, 1.35, col, m_blade, bevel=0.008, seg=1)
        bl.rotation_euler = (0.0, a, 0.0)
        geo.parent_keep(bl, hub, (math.sin(a) * 0.72, 0.0, math.cos(a) * 0.72))
        geo.outline(bl, 0.008, ink, col)

    # Animate continuous blade rotation across the shot
    for f in range(f0, f1 + 1, 6):
        ang = (f - f0) / 30.0 * (rpm / 60.0) * 360.0
        hub.rotation_euler = (0.0, math.radians(ang), 0.0)
        hub.keyframe_insert("rotation_euler", frame=f)
    return root


def scatter_foliage(col, area=((-8, 8), (-3, 12)), avoid_box=((-1.8, 1.8), (-1.8, 1.8)),
                    n=28, kind="lush", seed=42, name="Foliage"):
    """Scatter chunky 3D grass tufts, bushes, or dry desert scrub + small rocks so exterior ground is never bare."""
    rnd = random.Random(seed)
    if kind == "dry":
        m1 = mat.toon(f"{name}_Dry1", "#9C844E", "#69573A", threshold=0.35)
        m2 = mat.toon(f"{name}_Dry2", "#7E6B42", "#524530", threshold=0.35)
    else:
        m1 = mat.toon(f"{name}_Grn1", "#4BA644", "#2B6936", threshold=0.35)
        m2 = mat.toon(f"{name}_Grn2", "#6EC44E", "#3D8038", threshold=0.35)
    m_rk = mat.toon(f"{name}_Rock", "#8C837A", "#575262", threshold=0.35)
    objs = []
    for i in range(n):
        x = rnd.uniform(*area[0])
        y = rnd.uniform(*area[1])
        if avoid_box and avoid_box[0][0] <= x <= avoid_box[0][1] and avoid_box[1][0] <= y <= avoid_box[1][1]:
            continue
        r = rnd.uniform(0.14, 0.34)
        if i % 4 == 0:
            ob = geo.rock(f"{name}_Rk_{i}", r, r * 0.65, col, m_rk, seed=seed + i, seg=7, rings=3, jag=0.22)
            ob.location = (x, y, 0.02)
        else:
            ob = geo.sphere(f"{name}_Tuft_{i}", r, col, m1 if i % 2 == 0 else m2, 8, 5)
            ob.location = (x, y, r * 0.45)
            ob.scale = (rnd.uniform(0.9, 1.4), rnd.uniform(0.9, 1.4), rnd.uniform(0.5, 0.85))
        objs.append(ob)
    return objs
