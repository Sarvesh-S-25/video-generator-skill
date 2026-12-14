"""Lighting presets (style bible: saturated cinematic daylight / golden hour, crisp cast shadows).

A preset = art-directed gradient sky + key sun + optional cool rim sun + post settings.
Angles: elevation above horizon, azimuth measured from +Y toward +X (degrees).
"""
import math

import bpy
from mathutils import Vector

from . import core, mat

PRESETS = {
    # Reference look (measured on 7xS87iActkU): pale hazy periwinkle sky (sat <= 0.5, luma 150-200) with
    # wispy cirrus, warm sun on orange sand, PURPLE-BLUE shadows (#5A5186), strong aerial haze.
    "golden_day": dict(sky=("#7FA2DE", "#A2BFEE", "#D3DDF3", "#B98A62"), glow="#FFF0D2", glow_amt=0.45,
                       sun=(36, 215, 4.2, "#FFE3BC", 0.9), rim=(18, 35, 1.1, "#CFE0FF"), sky_light=0.80,
                       ambient="#8E8DEA", ambient_mix=0.55, wisps=0.9,
                       post=dict(bloom=0.30, saturation=1.0, contrast=2.0, haze=0.80,
                                 haze_color=(0.42, 0.47, 0.86), mist_start=3.0, mist_depth=1300.0)),
    "noon_harsh": dict(sky=("#1446B8", "#2F7BE0", "#BFDDF7", "#B48A66"), glow="#FFF6E0", glow_amt=0.2,
                       sun=(62, 200, 4.8, "#FFF4E3", 0.6), rim=None, sky_light=0.6,
                       post=dict(bloom=0.16, saturation=1.05, contrast=6.0, haze=0.22, haze_color=(0.82, 0.88, 0.96))),
    # Climax/payoff look from the reference (60s+): pink-orange sky, purple shadows
    "sunset": dict(sky=("#4B4FA8", "#C46FA0", "#FFB77A", "#7E4B5C"), glow="#FFC27A", glow_amt=0.8,
                   sun=(9, 30, 3.6, "#FFB070", 1.4), rim=(25, 210, 0.7, "#9C8CFF"), sky_light=0.7,
                   post=dict(bloom=0.32, saturation=1.10, contrast=4.0, haze=0.45, haze_color=(0.98, 0.76, 0.70))),
    "interior_warm": dict(sky=("#2A1E1A", "#3A2A22", "#4A3428", "#2A1E1A"), glow="#FFD9A0", glow_amt=0.0,
                          sun=(55, 140, 1.2, "#FFE2B0", 3.0), rim=None, sky_light=0.25,
                          post=dict(bloom=0.35, saturation=1.05, contrast=6.0, haze=0.0)),
    "night_moon": dict(sky=("#05091C", "#0E1A3E", "#28406E", "#0A0E1A"), glow="#BFD4FF", glow_amt=0.15,
                       sun=(35, 120, 0.6, "#AFC6FF", 0.8), rim=(15, 300, 0.4, "#6C8CFF"), sky_light=0.4,
                       post=dict(bloom=0.4, saturation=1.0, contrast=3.0, haze=0.25, haze_color=(0.12, 0.18, 0.34))),
}


def sun_dir(elev, azim):
    e, a = math.radians(elev), math.radians(azim)
    return Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))


def sun(name, elev, azim, strength, color, angle_deg=0.9, col=None, shadow=True):
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = strength
    ld.color = mat.lin(color)[:3]
    ld.angle = math.radians(angle_deg)
    core.setp(ld, "use_shadow", shadow)
    core.setp(ld, "shadow_maximum_resolution", 0.002)
    core.setp(ld, "use_shadow_jitter", True)
    core.setp(ld, "shadow_jitter_overblur", 10.0)
    ob = bpy.data.objects.new(name, ld)
    (col or bpy.context.scene.collection).objects.link(ob)
    d = sun_dir(elev, azim)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")  # light shines along -Z = from the sun to the scene
    return ob


def apply(preset="golden_day", col=None, **override):
    P = dict(PRESETS[preset])
    P.update(override)
    el, az, st, c, ang = P["sun"]
    d = sun_dir(el, az)
    z, m, h, g = P["sky"]
    mat.sky_world(z, m, h, g, sun_dir=tuple(d), glow=P["glow"], glow_amt=P["glow_amt"], light_strength=P["sky_light"],
                  wisps=P.get("wisps", 0.0), ambient=P.get("ambient"), ambient_mix=P.get("ambient_mix", 0.5),
                  backdrop=P.get("backdrop"))
    key = sun("KeySun", el, az, st, c, ang, col)
    rim = None
    if P.get("rim"):
        rel, raz, rst, rc, = P["rim"]
        rim = sun("RimSun", rel, raz, rst, rc, 2.0, col, shadow=False)
    return dict(key=key, rim=rim, post=P["post"], sun_dir=d)
