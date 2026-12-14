"""Materials: toon characters (cel + gloss + drawn texture layers), ink, and stylised PBR world.

Colour rule: every hex you pass is the colour you SEE on screen (sRGB).  Sockets
need scene-linear values, so `lin()` converts.  Characters are emission-based
toon (exact palette control, still receive cast shadows through Shader-to-RGB);
the world is lit PBR so it gets real shadows, AO, bounce and reflections.
"""
import math

import bpy

from .paint import hex_rgb


def s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lin(h, a=1.0):
    r, g, b = hex_rgb(h) if isinstance(h, str) else h
    return (s2l(r), s2l(g), s2l(b), a)


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return m, nt, nt.nodes, nt.links


def _out(N, L, shader):
    o = N.new("ShaderNodeOutputMaterial")
    L.new(shader, o.inputs["Surface"])
    return o


def _ramp(N, stops, interp="CONSTANT"):
    r = N.new("ShaderNodeValToRGB")
    cr = r.color_ramp
    cr.interpolation = interp
    while len(cr.elements) > 1:
        cr.elements.remove(cr.elements[-1])
    for i, (pos, col) in enumerate(stops):
        e = cr.elements[0] if i == 0 else cr.elements.new(pos)
        e.position = pos
        e.color = lin(col) if isinstance(col, str) else col
    return r


def _mix(N, L, fac, a, b, blend="MIX"):
    m = N.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = fac
    else:
        L.new(fac, m.inputs[0])
    for idx, v in ((6, a), (7, b)):
        if isinstance(v, tuple):
            m.inputs[idx].default_value = v
        else:
            L.new(v, m.inputs[idx])
    return m.outputs[2]


def _math(N, L, op, a, b=None, c=None):
    n = N.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L.new(v, n.inputs[i])
    return n.outputs[0]


def _objxyz(N, L):
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    return sep.outputs[0], sep.outputs[1], sep.outputs[2]


def _image_node(N, img, extension="CLIP", interp="Cubic"):
    t = N.new("ShaderNodeTexImage")
    t.image = img
    t.extension = extension
    t.interpolation = interp
    return t


def front_uv(N, L, R, cx=0.0, cz=0.0):
    """Orthographic front projection (camera looks along +Y at the -Y face)."""
    x, y, z = _objxyz(N, L)
    u = _math(N, L, "MULTIPLY_ADD", x, 0.5 / R, 0.5 - cx * 0.5 / R)
    v = _math(N, L, "MULTIPLY_ADD", z, 0.5 / R, 0.5 - cz * 0.5 / R)
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(u, comb.inputs[0]); L.new(v, comb.inputs[1])
    # mask: only the front hemisphere (y < 0), soft over 10% of the radius
    mr = N.new("ShaderNodeMapRange")
    L.new(y, mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = -0.10 * R
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    mr.clamp = True
    return comb.outputs[0], mr.outputs[0]


def cyl_uv(N, L, z0, z1):
    """Cylindrical wrap: u=0.5 at front (-Y), increasing toward +X; v from z0..z1."""
    x, y, z = _objxyz(N, L)
    negy = _math(N, L, "MULTIPLY", y, -1.0)
    ang = _math(N, L, "ARCTAN2", x, negy)
    u = _math(N, L, "MULTIPLY_ADD", ang, 1.0 / (2 * math.pi), 0.5)
    v = _math(N, L, "MULTIPLY_ADD", z, 1.0 / (z1 - z0), -z0 / (z1 - z0))
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(u, comb.inputs[0]); L.new(v, comb.inputs[1])
    return comb.outputs[0]


def toon(name, base="#FFFFFF", shadow_tint="#C9C3CF", threshold=0.33, spec=0.0, spec_rough=0.22,
         spec_threshold=0.55, spec_color="#FFFFFF", layers=None, emission=1.0, rim=0.0, rim_color="#FFFFFF"):
    """Cel shader.

    layers: list of dicts painted over `base` in order:
      {"image": bpy image, "map": "front"|"cyl", "R": radius (front) | "z0","z1" (cyl),
       "factor": float or "key" (adds a keyframable Value node, returned in mat['keys'])}
    """
    m, nt, N, L = _new(name)
    col = N.new("ShaderNodeRGB")
    col.outputs[0].default_value = lin(base)
    cur = col.outputs[0]
    keys = {}
    for i, ly in enumerate(layers or []):
        img = ly["image"]
        if ly["map"] == "front":
            vec, mask = front_uv(N, L, ly["R"], ly.get("cx", 0.0), ly.get("cz", 0.0))
        else:
            vec = cyl_uv(N, L, ly["z0"], ly["z1"])
            mask = None
        tex = _image_node(N, img, extension="CLIP" if ly["map"] == "front" else "REPEAT")
        L.new(vec, tex.inputs["Vector"])
        a = tex.outputs["Alpha"]
        if mask is not None:
            a = _math(N, L, "MULTIPLY", a, mask)
        f = ly.get("factor", 1.0)
        if f == "key":
            val = N.new("ShaderNodeValue")
            val.outputs[0].default_value = 0.0
            val.label = val.name = f"key_{ly.get('key', i)}"
            keys[ly.get("key", str(i))] = val.name
            a = _math(N, L, "MULTIPLY", a, val.outputs[0])
        elif f != 1.0:
            a = _math(N, L, "MULTIPLY", a, f)
        cur = _mix(N, L, a, cur, tex.outputs["Color"])

    dif = N.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = N.new("ShaderNodeShaderToRGB")
    L.new(dif.outputs[0], s2r.inputs[0])
    ramp = _ramp(N, [(0.0, (0, 0, 0, 1)), (threshold, (1, 1, 1, 1))])
    L.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    shadow = _mix(N, L, 1.0, cur, lin(shadow_tint), blend="MULTIPLY")
    toned = _mix(N, L, ramp.outputs["Color"], shadow, cur)
    if spec > 0:
        gl = N.new("ShaderNodeBsdfGlossy") if "ShaderNodeBsdfGlossy" in dir(bpy.types) else N.new("ShaderNodeBsdfAnisotropic")
        gl.inputs["Roughness"].default_value = spec_rough
        s2 = N.new("ShaderNodeShaderToRGB")
        L.new(gl.outputs[0], s2.inputs[0])
        sr = _ramp(N, [(0.0, (0, 0, 0, 1)), (spec_threshold, (1, 1, 1, 1))])
        L.new(s2.outputs["Color"], sr.inputs["Fac"])
        sf = _math(N, L, "MULTIPLY", sr.outputs["Color"], spec)
        toned = _mix(N, L, sf, toned, lin(spec_color))
    if rim > 0:
        fr = N.new("ShaderNodeLayerWeight")
        fr.inputs["Blend"].default_value = 0.35
        rr = _ramp(N, [(0.0, (0, 0, 0, 1)), (0.72, (1, 1, 1, 1))])
        L.new(fr.outputs["Facing"], rr.inputs["Fac"])
        rf = _math(N, L, "MULTIPLY", rr.outputs["Color"], rim)
        rf = _math(N, L, "MULTIPLY", rf, ramp.outputs["Color"])
        toned = _mix(N, L, rf, toned, lin(rim_color), blend="SCREEN")
    em = N.new("ShaderNodeEmission")
    L.new(toned, em.inputs["Color"])
    em.inputs["Strength"].default_value = emission
    _out(N, L, em.outputs[0])
    m["keys"] = keys
    return m


def ink(name="Ink", color="#161414", backface=True):
    m, nt, N, L = _new(name)
    e = N.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = lin(color)
    e.inputs["Strength"].default_value = 1.0
    _out(N, L, e.outputs[0])
    m.use_backface_culling = backface
    return m


def flat(name, color, strength=1.0):
    m, nt, N, L = _new(name)
    e = N.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = lin(color)
    e.inputs["Strength"].default_value = strength
    _out(N, L, e.outputs[0])
    return m


def textured_flat(name, img, alpha=True):
    """Unlit billboard texture (sweat drops, impact stars) with alpha."""
    m, nt, N, L = _new(name)
    tex = _image_node(N, img)
    em = N.new("ShaderNodeEmission")
    L.new(tex.outputs["Color"], em.inputs["Color"])
    if alpha:
        tr = N.new("ShaderNodeBsdfTransparent")
        mx = N.new("ShaderNodeMixShader")
        L.new(tex.outputs["Alpha"], mx.inputs[0])
        L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
        _out(N, L, mx.outputs[0])
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    else:
        _out(N, L, em.outputs[0])
    return m


def principled(name, color, rough=0.6, metal=0.0, spec=0.5, emission=None, emission_strength=0.0):
    m, nt, N, L = _new(name)
    p = N.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = lin(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in p.inputs:
        p.inputs["Specular IOR Level"].default_value = spec
    if emission:
        p.inputs["Emission Color"].default_value = lin(emission)
        p.inputs["Emission Strength"].default_value = emission_strength
    _out(N, L, p.outputs[0])
    return m


def _noise(N, scale=5.0, detail=3.0, rough=0.55, dim="3D"):
    n = N.new("ShaderNodeTexNoise")
    n.noise_dimensions = dim
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    return n


def _bump(N, L, height, strength=0.3, distance=0.02):
    b = N.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    L.new(height, b.inputs["Height"])
    return b.outputs["Normal"]


def sand(name="Sand", colors=("#C9773F", "#DE9A5B", "#EDB97C"), scale=0.35, rough=0.92):
    m, nt, N, L = _new(name)
    tc = N.new("ShaderNodeTexCoord")
    n = _noise(N, scale, 4.0, 0.6)
    L.new(tc.outputs["Object"], n.inputs["Vector"])
    r = _ramp(N, [(0.30, colors[0]), (0.50, colors[1]), (0.68, colors[2])], "LINEAR")
    L.new(n.outputs["Fac"], r.inputs["Fac"])
    fine = _noise(N, 60.0, 2.0, 0.6)
    L.new(tc.outputs["Object"], fine.inputs["Vector"])
    p = N.new("ShaderNodeBsdfPrincipled")
    L.new(r.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    L.new(_bump(N, L, fine.outputs["Fac"], 0.25, 0.02), p.inputs["Normal"])
    _out(N, L, p.outputs[0])
    return m


def wood(name="Wood", dark="#5B3820", mid="#83552F", light="#A9774A", grain_axis="X", scale=3.0, rough=0.78, seed=0.0,
         distortion=6.0):
    m, nt, N, L = _new(name)
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (seed * 7.1, seed * 3.3, seed * 1.7)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    w = N.new("ShaderNodeTexWave")
    w.wave_type = "BANDS"
    w.bands_direction = {"X": "Y", "Y": "X", "Z": "X"}[grain_axis]  # bands across the long axis -> grain along it
    w.inputs["Scale"].default_value = scale
    w.inputs["Distortion"].default_value = distortion
    w.inputs["Detail"].default_value = 3.0
    w.inputs["Detail Scale"].default_value = 1.5
    L.new(mp.outputs["Vector"], w.inputs["Vector"])
    stretch = N.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (0.25, 4.0, 4.0) if grain_axis == "X" else (4.0, 0.25, 4.0)
    L.new(mp.outputs["Vector"], stretch.inputs["Vector"])
    n = _noise(N, 9.0, 6.0, 0.65)
    L.new(stretch.outputs["Vector"], n.inputs["Vector"])
    mixf = _math(N, L, "MULTIPLY_ADD", w.outputs["Fac"], 0.55, 0.0)
    mixf = _math(N, L, "MULTIPLY_ADD", n.outputs["Fac"], 0.55, mixf)
    r = _ramp(N, [(0.25, dark), (0.55, mid), (0.85, light)], "LINEAR")
    L.new(mixf, r.inputs["Fac"])
    p = N.new("ShaderNodeBsdfPrincipled")
    L.new(r.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    L.new(_bump(N, L, n.outputs["Fac"], 0.35, 0.01), p.inputs["Normal"])
    _out(N, L, p.outputs[0])
    return m


def metal(name, color, rough=0.32, spec_tint=None, emission=None, emission_strength=0.0):
    m = principled(name, color, rough=rough, metal=1.0, emission=emission, emission_strength=emission_strength)
    return m


def strata_rock(name="Strata", palette=("#7E2A22", "#B5452A", "#D7672F", "#E99052", "#F4C38A", "#C35A3D", "#8E3B4E"),
                band_scale=0.16, warp=0.9, rough=0.9, world_space=True):
    """Layered canyon rock: colour bands along Z, warped by noise."""
    m, nt, N, L = _new(name)
    if world_space:
        geo = N.new("ShaderNodeNewGeometry")
        pos = geo.outputs["Position"]
    else:
        tc = N.new("ShaderNodeTexCoord")
        pos = tc.outputs["Object"]
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos, sep.inputs[0])
    n = _noise(N, 0.05, 3.0, 0.5)
    L.new(pos, n.inputs["Vector"])
    z = _math(N, L, "MULTIPLY_ADD", n.outputs["Fac"], warp / band_scale, sep.outputs[2])
    band = _math(N, L, "MULTIPLY", z, band_scale)
    band = _math(N, L, "FRACT", band)
    k = len(palette)
    stops = [(i / k, c) for i, c in enumerate(palette)]
    r = _ramp(N, stops, "CONSTANT")
    L.new(band, r.inputs["Fac"])
    # fine streaks inside each band
    fine = _noise(N, 1.2, 5.0, 0.62)
    L.new(pos, fine.inputs["Vector"])
    dark = _mix(N, L, _math(N, L, "MULTIPLY", fine.outputs["Fac"], 0.35), r.outputs["Color"], lin("#3A1712"), blend="MULTIPLY")
    p = N.new("ShaderNodeBsdfPrincipled")
    L.new(dark, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    L.new(_bump(N, L, fine.outputs["Fac"], 0.45, 0.2), p.inputs["Normal"])
    _out(N, L, p.outputs[0])
    return m


def pebble(name="Pebble", palette=("#7D4434", "#9A5A43", "#B87A5C", "#C9A27E", "#8C8178", "#6B625C", "#D8B996", "#A0502F")):
    """Per-instance colour from the 'peb' instancer attribute written by the scatter node tree."""
    m, nt, N, L = _new(name)
    at = N.new("ShaderNodeAttribute")
    at.attribute_type = "INSTANCER"
    at.attribute_name = "peb"
    k = len(palette)
    r = _ramp(N, [(i / k, c) for i, c in enumerate(palette)], "CONSTANT")
    L.new(at.outputs["Fac"], r.inputs["Fac"])
    tc = N.new("ShaderNodeTexCoord")
    n = _noise(N, 14.0, 3.0, 0.6)
    L.new(tc.outputs["Object"], n.inputs["Vector"])
    col = _mix(N, L, _math(N, L, "MULTIPLY", n.outputs["Fac"], 0.35), r.outputs["Color"], lin("#FFF1DC"), blend="OVERLAY")
    p = N.new("ShaderNodeBsdfPrincipled")
    L.new(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.62
    L.new(_bump(N, L, n.outputs["Fac"], 0.3, 0.005), p.inputs["Normal"])
    _out(N, L, p.outputs[0])
    return m


def cloud(name="Cloud", lit="#FFFFFF", shade="#B9CBEA", threshold=0.30):
    return toon(name, base=lit, shadow_tint=shade, threshold=threshold, emission=1.0)


def _maprange(N, L, v, a, b, c=0.0, d=1.0, smooth=True):
    mr = N.new("ShaderNodeMapRange")
    if smooth:
        mr.interpolation_type = "SMOOTHSTEP"
    L.new(v, mr.inputs["Value"])
    mr.inputs["From Min"].default_value = a
    mr.inputs["From Max"].default_value = b
    mr.inputs["To Min"].default_value = c
    mr.inputs["To Max"].default_value = d
    mr.clamp = True
    return mr.outputs["Result"]


def gravel(name="Gravel", palette=("#5B3B3A", "#7A4E48", "#94695F", "#B48C80", "#6E6470", "#8F8790", "#C9A99A", "#4A3436"),
           scale=34.0, rough=0.85, crevice="#2A1E24"):
    """Procedural ballast: Voronoi pebbles (per-cell palette colour, rounded bump, dark crevices).
    Matches the scattered 3D pebbles so the scatter can stop where the camera no longer resolves it."""
    m, nt, N, L = _new(name)
    geo_ = N.new("ShaderNodeNewGeometry")
    v1 = N.new("ShaderNodeTexVoronoi")
    v1.feature = "F1"
    v1.inputs["Scale"].default_value = scale
    L.new(geo_.outputs["Position"], v1.inputs["Vector"])
    v2 = N.new("ShaderNodeTexVoronoi")
    v2.feature = "DISTANCE_TO_EDGE"
    v2.inputs["Scale"].default_value = scale
    L.new(geo_.outputs["Position"], v2.inputs["Vector"])
    sepc = N.new("ShaderNodeSeparateColor")
    L.new(v1.outputs["Color"], sepc.inputs[0])
    k = len(palette)
    r = _ramp(N, [(i / k, c) for i, c in enumerate(palette)], "CONSTANT")
    L.new(sepc.outputs[0], r.inputs["Fac"])
    edge = v2.outputs["Distance"]
    crev = _maprange(N, L, edge, 0.0, 0.10, 1.0, 0.0)
    col = _mix(N, L, _math(N, L, "MULTIPLY", crev, 0.75), r.outputs["Color"], lin(crevice))
    height = _maprange(N, L, edge, 0.0, 0.28)
    p = N.new("ShaderNodeBsdfPrincipled")
    L.new(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    L.new(_bump(N, L, height, 0.7, 0.03), p.inputs["Normal"])
    _out(N, L, p.outputs[0])
    return m


def sky_world(zenith="#1C56C4", mid="#3F8AE6", horizon="#CFE4F6", ground="#B98A62",
              sun_dir=(0.4, -0.6, 0.6), glow="#FFE9C2", glow_amt=0.35, light_strength=0.55, sun_disc=18.0,
              wisps=0.0, wisp_color="#FFFFFF", wisp_scale=1.0, wisp_angle=14.0, seed=3.0,
              ambient=None, ambient_mix=0.5, backdrop=None):
    """Art-directed gradient sky + optional procedural cirrus wisps.

    Camera rays see the exact colours; lighting uses a dimmer copy, optionally pushed toward an
    `ambient` colour (the reference's purple-blue shadow fill)."""
    w = bpy.context.scene.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    # fac = sin(elevation) remapped so the pale horizon band covers ~0-12 deg, mid ~35 deg, zenith overhead
    r = _ramp(N, [(0.0, ground), (0.49, ground), (0.50, horizon), (0.56, horizon), (0.68, mid), (1.0, zenith)], "LINEAR")
    zz = _math(N, L, "MULTIPLY_ADD", sep.outputs[2], 0.5, 0.5)
    L.new(zz, r.inputs["Fac"])
    sd = N.new("ShaderNodeVectorMath")
    sd.operation = "DOT_PRODUCT"
    L.new(tc.outputs["Generated"], sd.inputs[0])
    mlen = math.sqrt(sum(c * c for c in sun_dir))
    sd.inputs[1].default_value = tuple(c / mlen for c in sun_dir)
    dot = sd.outputs["Value"]
    g = _math(N, L, "MAXIMUM", dot, 0.0)
    g = _math(N, L, "POWER", g, 24.0)
    g = _math(N, L, "MULTIPLY", g, glow_amt)
    col = _mix(N, L, g, r.outputs["Color"], lin(glow), blend="ADD")
    disc = _math(N, L, "GREATER_THAN", dot, 0.99965)
    disc = _math(N, L, "MULTIPLY", disc, sun_disc)
    col = _mix(N, L, _math(N, L, "MINIMUM", disc, 1.0), col, (sun_disc, sun_disc * 0.95, sun_disc * 0.85, 1.0))
    if wisps > 0:
        # project the view direction onto a cloud plane -> natural perspective, streaks along one axis
        gz = sep.outputs[2]
        dz = _math(N, L, "MAXIMUM", _math(N, L, "ADD", gz, 0.05), 0.03)
        comb = N.new("ShaderNodeCombineXYZ")
        L.new(_math(N, L, "DIVIDE", sep.outputs[0], dz), comb.inputs[0])
        L.new(_math(N, L, "DIVIDE", sep.outputs[1], dz), comb.inputs[1])
        comb.inputs[2].default_value = seed
        rot = N.new("ShaderNodeMapping")
        rot.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(wisp_angle))
        L.new(comb.outputs[0], rot.inputs["Vector"])
        st = N.new("ShaderNodeMapping")
        st.inputs["Scale"].default_value = (0.16 * wisp_scale, 1.05 * wisp_scale, 1.0)
        L.new(rot.outputs["Vector"], st.inputs["Vector"])
        n1 = _noise(N, 1.0, 8.0, 0.64)
        n1.inputs["Distortion"].default_value = 0.5
        L.new(st.outputs["Vector"], n1.inputs["Vector"])
        streak = _maprange(N, L, n1.outputs["Fac"], 0.50, 0.75)
        n2 = _noise(N, 0.20, 2.0, 0.5)
        L.new(rot.outputs["Vector"], n2.inputs["Vector"])
        cover = _maprange(N, L, n2.outputs["Fac"], 0.40, 0.62)
        elev = _maprange(N, L, gz, 0.015, 0.22)
        f = _math(N, L, "MULTIPLY", streak, cover)
        f = _math(N, L, "MULTIPLY", f, elev)
        f = _math(N, L, "MULTIPLY", f, wisps)
        col = _mix(N, L, f, col, lin(wisp_color))
    bg_cam = N.new("ShaderNodeBackground")
    if backdrop:  # e.g. cast sheets: camera sees a flat colour, lighting/reflections stay the real sky
        bg_cam.inputs["Color"].default_value = lin(backdrop)
    else:
        L.new(col, bg_cam.inputs["Color"])
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_lit = N.new("ShaderNodeBackground")
    lit_col = _mix(N, L, ambient_mix, col, lin(ambient)) if ambient else col
    L.new(lit_col, bg_lit.inputs["Color"])
    bg_lit.inputs["Strength"].default_value = light_strength
    lp = N.new("ShaderNodeLightPath")
    mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    L.new(bg_lit.outputs[0], mx.inputs[1])
    L.new(bg_cam.outputs[0], mx.inputs[2])
    o = N.new("ShaderNodeOutputWorld")
    L.new(mx.outputs[0], o.inputs["Surface"])
    return w
