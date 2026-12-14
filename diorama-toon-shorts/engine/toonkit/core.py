"""Scene, render, colour-management and post (compositor) setup for Blender 5.x.

Everything here is version-tolerant: properties are set through `setp`, which
skips names a given Blender build does not have instead of crashing.
"""
import math

import bpy

EEVEE = "BLENDER_EEVEE"


def setp(obj, attr, value):
    """Set obj.attr if it exists; return True on success."""
    try:
        if hasattr(obj, attr):
            setattr(obj, attr, value)
            return True
    except Exception as ex:  # read-only or wrong enum on this build
        print(f"[toonkit] skip {type(obj).__name__}.{attr}: {ex}")
    return False


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    return sc


def collection(name, parent=None):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    par = parent or bpy.context.scene.collection
    if col.name not in [c.name for c in par.children]:
        par.children.link(col)
    return col


def link(obj, col=None):
    (col or bpy.context.scene.collection).objects.link(obj)
    return obj


def interpolation(kind):
    """Default interpolation for keyframes inserted from now on (LINEAR / CONSTANT / BEZIER).
    NOTE: Blender 5.x ignores this for Python keyframe_insert(); call set_interp() afterwards
    for anything that must switch (expressions, visibility, shutter)."""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = kind


def fcurves(id_data):
    """All F-curves of an ID's action, for both legacy and 4.4+/5.x slotted actions."""
    ad = getattr(id_data, "animation_data", None)
    if ad is None or ad.action is None:
        return []
    act = ad.action
    legacy = getattr(act, "fcurves", None)
    if legacy is not None:
        try:
            return list(legacy)
        except Exception:
            pass
    try:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
        if cb is not None:
            return list(cb.fcurves)
    except Exception:
        pass
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out


def set_interp(id_data, contains="", kind="CONSTANT"):
    n = 0
    for fc in fcurves(id_data):
        if contains in fc.data_path:
            for kp in fc.keyframe_points:
                kp.interpolation = kind
            n += 1
    return n


def setup_render(width=1080, height=1920, fps=30, start=1, end=90, samples=48,
                 motion_blur=True, shutter=0.5, mb_steps=1, view_transform="Standard",
                 exposure=0.0, raytrace=True, fast_gi=True, shadow_quality="high"):
    sc = bpy.context.scene
    r = sc.render
    r.engine = EEVEE
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.fps, r.fps_base = fps, 1.0
    sc.frame_start, sc.frame_end = start, end
    setp(r, "use_motion_blur", motion_blur)
    setp(r, "motion_blur_shutter", shutter)
    r.film_transparent = False
    setp(r, "filter_size", 1.2)
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    setp(r.image_settings, "color_depth", "8")
    setp(r.image_settings, "compression", 15)

    ee = sc.eevee
    setp(ee, "taa_render_samples", samples)
    setp(ee, "use_raytracing", raytrace)
    setp(ee, "use_shadows", True)
    setp(ee, "shadow_ray_count", 2 if shadow_quality == "high" else 1)
    setp(ee, "shadow_step_count", 10 if shadow_quality == "high" else 6)
    setp(ee, "shadow_resolution_scale", 1.0)
    setp(ee, "use_fast_gi", fast_gi)
    setp(ee, "fast_gi_distance", 2.5)
    setp(ee, "fast_gi_quality", 0.5)
    setp(ee, "motion_blur_steps", mb_steps)
    setp(ee, "use_overscan", True)
    setp(ee, "overscan_size", 3.0)
    rto = getattr(ee, "ray_tracing_options", None)
    if rto is not None:
        setp(rto, "resolution_scale", "2")
        setp(rto, "use_denoise", True)

    vs = sc.view_settings
    setp(vs, "view_transform", view_transform)
    setp(vs, "look", "None")
    vs.exposure = exposure
    vs.gamma = 1.0
    return sc


def gpu_info():
    """Report which device EEVEE/Cycles will use (for logs)."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "ONEAPI"
        prefs.get_devices()
        return [d.name for d in prefs.devices if d.type != "CPU"]
    except Exception:
        return []


# ----------------------------------------------------------------- post stack
def _menu(node, socket, value):
    try:
        node.inputs[socket].default_value = value
    except Exception as ex:
        print(f"[toonkit] menu {node.bl_idname}.{socket}={value}: {ex}")


def setup_post(bloom=0.22, bloom_threshold=0.95, bloom_size=0.55,
               distortion=0.018, dispersion=0.003,
               vignette=0.25, saturation=1.06, contrast=4.0, brightness=0.0,
               haze_color=None, haze=0.0, mist_start=12.0, mist_depth=260.0, mist_falloff="QUADRATIC"):
    """Compositor: haze (mist pass) -> bloom -> lens distortion -> vignette -> grade."""
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    tree = bpy.data.node_groups.new("ToonPost", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    sc.compositing_node_group = tree
    N, L = tree.nodes, tree.links
    rl = N.new("CompositorNodeRLayers")
    out = N.new("NodeGroupOutput")
    cur = rl.outputs["Image"]

    if haze_color and haze > 0:
        vl.use_pass_mist = True
        ms = sc.world.mist_settings
        ms.start, ms.depth = mist_start, mist_depth
        # depth must exceed the farthest geometry, else it is treated as sky. QUADRATIC is what the approved
        # golden-spike sample was rendered with.
        setp(ms, "falloff", mist_falloff)
        mist = rl.outputs.get("Mist")
        if mist is not None:
            # factor = mist * haze, but never on the sky (mist == 1)
            lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.9995
            L.new(mist, lt.inputs[0])
            m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; m1.inputs[1].default_value = haze
            L.new(mist, m1.inputs[0])
            m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
            L.new(m1.outputs[0], m2.inputs[0]); L.new(lt.outputs[0], m2.inputs[1])
            mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MIX"
            L.new(m2.outputs[0], mix.inputs[0])
            L.new(cur, mix.inputs[6])
            mix.inputs[7].default_value = (*haze_color, 1.0)
            cur = mix.outputs[2]

    if bloom > 0:
        g = N.new("CompositorNodeGlare")
        _menu(g, "Type", "Bloom")
        _menu(g, "Quality", "High")
        g.inputs["Threshold"].default_value = bloom_threshold
        g.inputs["Strength"].default_value = bloom
        g.inputs["Size"].default_value = bloom_size
        L.new(cur, g.inputs["Image"])
        cur = g.outputs["Image"]

    if distortion or dispersion:
        ld = N.new("CompositorNodeLensdist")
        ld.inputs["Distortion"].default_value = distortion
        ld.inputs["Dispersion"].default_value = dispersion
        try:
            ld.inputs["Fit"].default_value = True
        except Exception:
            pass
        L.new(cur, ld.inputs["Image"])
        cur = ld.outputs["Image"]

    if vignette > 0:
        em = N.new("CompositorNodeEllipseMask")
        em.inputs["Size"].default_value = (0.95, 0.80)
        bl = N.new("CompositorNodeBlur")
        bl.inputs["Size"].default_value = (260.0, 260.0)
        L.new(em.outputs["Mask"], bl.inputs["Image"])
        # vig = 1 - vignette*(1-mask)
        inv = N.new("ShaderNodeMath"); inv.operation = "MULTIPLY_ADD"
        inv.inputs[1].default_value = vignette
        inv.inputs[2].default_value = 1.0 - vignette
        L.new(bl.outputs["Image"], inv.inputs[0])
        mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        L.new(cur, mul.inputs[6]); L.new(inv.outputs[0], mul.inputs[7])
        cur = mul.outputs[2]

    if saturation != 1.0:
        hs = N.new("CompositorNodeHueSat")
        hs.inputs["Saturation"].default_value = saturation
        L.new(cur, hs.inputs["Image"])
        cur = hs.outputs["Image"]
    if contrast or brightness:
        bc = N.new("CompositorNodeBrightContrast")
        bc.inputs["Brightness"].default_value = brightness
        bc.inputs["Contrast"].default_value = contrast
        L.new(cur, bc.inputs["Image"])
        cur = bc.outputs["Image"]
    L.new(cur, out.inputs[0])
    return tree


def render_still(path, frame=None):
    sc = bpy.context.scene
    if frame is not None:
        sc.frame_set(frame)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_frames(pattern, start=None, end=None):
    """pattern like C:/out/f_#### ; renders the animation range."""
    sc = bpy.context.scene
    if start is not None:
        sc.frame_start = start
    if end is not None:
        sc.frame_end = end
    sc.render.filepath = pattern
    bpy.ops.render.render(animation=True)


def deg(x):
    return math.radians(x)
