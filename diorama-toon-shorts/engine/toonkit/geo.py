"""Geometry builders (bmesh, no operators -> safe in background mode) + ink outlines."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector


def _finish(name, bm, col, mat=None, smooth=True, mats=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    else:
        me.shade_flat()
    for m in (mats or ([mat] if mat else [])):
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def empty(name, col, loc=(0, 0, 0), parent=None, size=0.1):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    col.objects.link(e)
    if parent is not None:
        e.parent = parent
    e.location = loc
    return e


def parent_keep(child, parent, local_loc=(0, 0, 0)):
    child.parent = parent
    child.matrix_parent_inverse = Matrix.Identity(4)
    child.location = local_loc


def sphere(name, r, col, mat, seg=64, rings=40, scale=(1, 1, 1), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    if scale != (1, 1, 1):
        for v in bm.verts:
            v.co.x *= scale[0]; v.co.y *= scale[1]; v.co.z *= scale[2]
    return _finish(name, bm, col, mat, smooth)


def superellipsoid(name, w, d, h, col, mat, n=2.6, bottom_bulge=0.10, top_shrink=0.06, seg=64, rings=48):
    """Bean / pill torso: rounded-box sides (exponent n), a little wider at the bottom."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    e = 2.0 / n
    for v in bm.verts:
        x, y, z = v.co
        r_xy = math.hypot(x, y)
        phi = math.atan2(z, r_xy)  # latitude
        c, s = math.cos(phi), math.sin(phi)
        rr = abs(c) ** e
        zz = math.copysign(abs(s) ** e, s)
        t = (zz + 1) / 2  # 0 bottom .. 1 top
        prof = 1.0 + bottom_bulge * (1 - t) - top_shrink * t
        ang = math.atan2(y, x)
        v.co = Vector((math.cos(ang) * rr * prof * w / 2, math.sin(ang) * rr * prof * d / 2, zz * h / 2))
    return _finish(name, bm, col, mat, True)


def cylinder(name, r_bot, r_top, h, col, mat, seg=48, cap=True, smooth=True, z0=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r_bot, radius2=r_top, depth=h)
    for v in bm.verts:
        v.co.z += h / 2 + z0
    ob = _finish(name, bm, col, mat, smooth)
    if smooth:
        _autosmooth(ob)
    return ob


def _autosmooth(ob, angle=35):
    """Flat caps + smooth sides via 'Smooth by Angle' (4.1+) equivalent: split sharp edges."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > math.radians(angle)]
    bmesh.ops.split_edges(bm, edges=sharp)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()


def box(name, sx, sy, sz, col, mat, bevel=0.0, seg=2, smooth=False, origin="center", mats=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        if origin == "bottom":
            v.co.z += sz / 2
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel, segments=seg,
                        affect="EDGES", profile=0.5, clamp_overlap=True)
    ob = _finish(name, bm, col, mat, smooth, mats)
    if bevel > 0:
        ob.data.shade_smooth()
        _autosmooth(ob, 40)
    return ob


def torus(name, R, r, col, mat, seg=64, ring=16, scale=(1, 1, 1)):
    bm = bmesh.new()
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            row.append(bm.verts.new((x * scale[0], y * scale[1], z * scale[2])))
        verts.append(row)
    for i in range(seg):
        for j in range(ring):
            a, b = verts[i][j], verts[(i + 1) % seg][j]
            c, d = verts[(i + 1) % seg][(j + 1) % ring], verts[i][(j + 1) % ring]
            bm.faces.new((a, b, c, d))
    return _finish(name, bm, col, mat, True)


def brim(name, r_in, r_out, thick, col, mat, curl=0.0, front_dip=0.0, seg=72, rings=6, oval=1.0):
    """Hat brim: annulus with thickness; `curl` raises the sides (x), `front_dip` lowers front/back."""
    bm = bmesh.new()
    top, bot = [], []
    for k in range(rings + 1):
        rr = r_in + (r_out - r_in) * k / rings
        rt, rb = [], []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            x, y = rr * math.cos(a), rr * math.sin(a) * oval
            edge = (rr - r_in) / max(1e-6, (r_out - r_in))
            z = curl * (abs(math.cos(a)) ** 2) * edge ** 2 - front_dip * (abs(math.sin(a)) ** 2) * edge ** 2
            rt.append(bm.verts.new((x, y, z + thick / 2)))
            rb.append(bm.verts.new((x, y, z - thick / 2)))
        top.append(rt); bot.append(rb)
    for k in range(rings):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((top[k][i], top[k][j], top[k + 1][j], top[k + 1][i]))
            bm.faces.new((bot[k][i], bot[k + 1][i], bot[k + 1][j], bot[k][j]))
    for i in range(seg):  # outer and inner rims
        j = (i + 1) % seg
        bm.faces.new((top[-1][i], top[-1][j], bot[-1][j], bot[-1][i]))
        bm.faces.new((top[0][i], bot[0][i], bot[0][j], top[0][j]))
    return _finish(name, bm, col, mat, True)


def rock(name, radius, height, col, mat, seed=0, seg=18, rings=6, jag=0.18, terrace=0.0, flat_top=True, smooth=False):
    """Faceted butte / mesa / boulder (flat-shaded low-poly, the reference's canyon look)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    rows = []
    for k in range(rings + 1):
        t = k / rings
        z = height * t
        shrink = 1.0 - 0.18 * t - (0.25 * t ** 6 if flat_top else 0.6 * t ** 2)
        if terrace and k % 2 == 1:
            shrink -= terrace
        row = []
        for i in range(seg):
            a = 2 * math.pi * (i + rnd.uniform(-0.25, 0.25)) / seg
            rr = radius * shrink * (1 + rnd.uniform(-jag, jag))
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z + rnd.uniform(-0.04, 0.04) * height)))
        rows.append(row)
    for k in range(rings):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i]))
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    return _finish(name, bm, col, mat, smooth)


def plane(name, sx, sy, col, mat, subdiv=0, uv=True):
    bm = bmesh.new()
    if uv:
        bm.loops.layers.uv.new("UVMap")  # calc_uvs is silently ignored unless a UV layer already exists
    bmesh.ops.create_grid(bm, x_segments=max(1, subdiv), y_segments=max(1, subdiv), size=0.5, calc_uvs=uv)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy
    return _finish(name, bm, col, mat, True)


def prism_along_y(name, profile_xz, y0, y1, col, mat, smooth=False, mats=None):
    """Extrude a closed XZ profile along Y (rails, ballast bed, beams)."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in profile_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in profile_xz]
    n = len(profile_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish(name, bm, col, mat, smooth, mats)


def polyline_curve(name, npts, radius, col, mat, res=4, caps=True):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = res
    cu.use_fill_caps = caps
    sp = cu.splines.new("POLY")
    sp.points.add(npts - 1)
    sp.use_smooth = True
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    col.objects.link(ob)
    return ob


def set_polyline(ob, pts, frame=None):
    sp = ob.data.splines[0]
    for p, c in zip(sp.points, pts):
        p.co = (c[0], c[1], c[2], 1.0)
        if frame is not None:
            p.keyframe_insert("co", frame=frame)


def billboard(name, size, col, mat, aspect=1.0):
    ob = plane(name, size * aspect, size, col, mat, 1, True)
    ob.visible_shadow = False
    return ob


def metaball_cloud(name, col, mat, size=20.0, seed=0, puffs=9, flat=0.35):
    rnd = random.Random(seed)
    mb = bpy.data.metaballs.new(name)
    mb.resolution = size * 0.08
    mb.render_resolution = size * 0.05
    mb.threshold = 0.6
    for i in range(puffs):
        el = mb.elements.new()
        x = rnd.uniform(-0.9, 0.9) * size
        y = rnd.uniform(-0.25, 0.25) * size
        rr = size * rnd.uniform(0.32, 0.55) * (1.0 - 0.45 * abs(x) / size)
        z = rnd.uniform(0.0, 0.35) * size + rr * 0.3
        el.co = (x, y, z)
        el.radius = rr
    base = mb.elements.new()  # flat cartoon bottom
    base.type = "ELLIPSOID"
    base.co = (0, 0, 0)
    base.radius = size * 0.7
    base.size_x, base.size_y, base.size_z = 1.6, 0.6, flat
    mb.materials.append(mat)
    ob = bpy.data.objects.new(name, mb)
    col.objects.link(ob)
    return ob


# ----------------------------------------------------------------- ink outline (inverted hull)
def outline(ob, thickness, ink_mat, col=None):
    """Separate shell object (shares mesh): flipped-normal solidify + backface-culled ink.

    It is a separate object so it can be excluded from shadows (a shell around a head
    would otherwise shadow the head itself).
    """
    me = ob.data
    if len(me.materials) == 0:
        me.materials.append(ink_mat)
    ol = bpy.data.objects.new(ob.name + ".ink", me)
    (col or ob.users_collection[0]).objects.link(ol)
    ol.parent = ob
    ol.matrix_parent_inverse = Matrix.Identity(4)
    for m in ob.modifiers:
        if m.type == "SUBSURF":
            nm = ol.modifiers.new(m.name, "SUBSURF")
            nm.levels, nm.render_levels = m.levels, m.render_levels
    so = ol.modifiers.new("ink", "SOLIDIFY")
    so.thickness = thickness
    so.offset = 1.0
    so.use_flip_normals = True
    so.use_rim = False
    so.use_even_offset = True
    so.use_quality_normals = True
    for slot in ol.material_slots:
        slot.link = "OBJECT"
        slot.material = ink_mat
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        try:
            setattr(ol, attr, False)
        except Exception:
            pass
    ob["ink"] = ol.name
    return ol
