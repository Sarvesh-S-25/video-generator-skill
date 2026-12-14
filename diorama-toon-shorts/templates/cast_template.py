"""TEMPLATE - copy to episodes/<slug>/cast.py. One spec dict per character (fields: references/characters.md),
CAST = {name: spec}, PROPS = {name: (builder(col, ink) -> empty, display_rotation)}. Then run Gate 2:
  blender -b --factory-startup -P engine/castsheet.py -- --cast episodes/<slug>/cast.py --out episodes/<slug>/castsheet

Cast + hero props for the golden-spike sample (Gate 2 source of truth; shot scripts import from here).

Identity slots (style bible): headgear / costume colour / prop / expression range  +  silhouette & motion.
  BOSS - stovepipe hat with red band | claret frock coat, gold buttons, watch chain | golden maul |
         proud -> strain -> shock | tall top-hat silhouette, pompous lean-back, big wind-ups
"""
import math

BOSS = dict(
    head_r=0.27, torso_w=0.48, torso_d=0.40, torso_h=0.56, leg_len=0.44, arm_len=0.54,
    hair="ring", hair_color="#CFCAC2",
    hat="stovepipe", hat_colors={"main": "#2E2C33", "band": "#A3192F"}, hat_tilt=-4.0,
    costume="frock_coat", palette={"main": "#8E2436", "lapel": "#641628", "shirt": "#F4F1EA",
                                   "tie": "#1E1A1A", "buttons": "#EDB93C"},
    expressions=("proud", "blink", "strain", "shock"),
    face_opts={"look": (0.045, -0.012), "stache": "walrus", "stache_color": "#DDD8D0", "my": -0.44},
    bottom_bulge=0.16,
)

CAST = {"Boss": BOSS}

MAUL_LEN = 0.84
MAUL_GRIPS = {"L": (0, 0, 0.04), "R": (0, 0, 0.19)}   # right-handed: left hand low, right hand high


def build_maul(col, ink):
    """Golden maul. Pivot (empty) at the butt end, handle along +Z. Returns the empty."""
    from toonkit import geo, mat
    handle = geo.cylinder("MaulHandle", 0.019, 0.017, 0.86, col,
                          mat.toon("MaulWood", "#9A6236", "#C7A39A", threshold=0.3), 16, True, True, z0=-0.06)
    head = geo.box("MaulHead", 0.27, 0.11, 0.11, col,
                   mat.toon("MaulGold", "#F4BE3C", "#D9946A", spec=0.9, spec_threshold=0.45, spec_rough=0.15,
                            threshold=0.3), bevel=0.02, seg=2)
    head.location = (0.0, 0.0, 0.84)
    maul = geo.empty("Maul", col)
    for o in (handle, head):
        geo.parent_keep(o, maul, tuple(o.location))
        geo.outline(o, 0.008, ink, col)
    return maul


PROPS = {"Golden maul": (build_maul, (0.0, math.radians(-35.0), 0.0))}  # builder, display rotation
