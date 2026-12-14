"""Drawn 2D face / hair / costume textures (the reference's 'ink on a 3D head' look).

Face textures use the head's FRONT projection: the square maps to x,z in [-R, R],
so (0,0) is the face centre and 1.0 is the head radius.  Hair and costume use a
cylindrical wrap: u = 0.5 is the front, 0.25 the character's right (-X), 0.75 left.
"""
import math

from .paint import Canvas

INK = "#1B1918"


class FacePen:
    """Coordinate helper in head-radius units for a square front-projected texture."""

    def __init__(self, size=2048, ink=INK, ink_w=0.078):
        self.cv = Canvas(size, size)
        self.s = size / 2.0
        self.ink = ink
        self.w = ink_w  # main stroke width in R units

    def P(self, u, v):
        return (self.s + u * self.s, self.s + v * self.s)

    def L(self, x):
        return x * self.s

    def stroke(self, pts_uv, w=None, color=None):
        pts = [self.P(u, v) for u, v in pts_uv]
        self.cv.stroke(pts, self.L(w or self.w), color or self.ink)

    def curve(self, a, c, b, w=None, color=None, n=28):
        pts = Canvas.bezier(self.P(*a), self.P(*c), self.P(*b), n=n)
        self.cv.stroke(pts, self.L(w or self.w), color or self.ink)

    def ellipse(self, u, v, ru, rv, fill, outline=None, ow=None, ang=0.0):
        cx, cy = self.P(u, v)
        d = self.cv.sd_ellipse(cx, cy, self.L(ru), self.L(rv), ang)
        if outline:
            self.cv.paint(d - self.L(ow or self.w * 0.55), outline)
        self.cv.paint(d, fill)
        return d

    def poly(self, pts_uv, fill, outline=None, ow=None):
        d = self.cv.sd_polygon([self.P(u, v) for u, v in pts_uv])
        if outline:
            self.cv.paint(d - self.L(ow or self.w * 0.5), outline)
        self.cv.paint(d, fill)
        return d


# ------------------------------------------------------------------ eyes
def eyes_halflid(p, ex=0.30, ey=0.10, look=(0.035, -0.01), lid_tilt=0.0, size=1.0):
    """Sleepy-smug: thick lid line with a half-pupil hanging under it (reference 'default')."""
    for side in (-1, 1):
        cx = side * ex
        lw = 0.165 * size
        y0 = ey + 0.012 * side * lid_tilt
        # pupil (clipped below lid)
        px, py = p.P(cx + look[0], ey - 0.04 * size + look[1])
        d = p.cv.sd_ellipse(px, py, p.L(0.078 * size), p.L(0.084 * size))
        lid_y = p.P(0, y0)[1]
        d = __import__("numpy").maximum(d, p.cv.Y - lid_y)
        p.cv.paint(d, p.ink)
        p.stroke([(cx - lw, y0 + 0.01 - 0.02 * side * lid_tilt), (cx, y0 + 0.024), (cx + lw, y0 + 0.006 + 0.02 * side * lid_tilt)], w=0.066 * size)


def eyes_round(p, ex=0.27, ey=0.12, r=(0.15, 0.17), pupil=0.055, look=(0.0, 0.0), white="#FFFFFF"):
    """Googly eyes (shock / happy)."""
    for side in (-1, 1):
        cx = side * ex
        p.ellipse(cx, ey, r[0], r[1], white, outline=p.ink, ow=0.04)
        p.ellipse(cx + look[0], ey + look[1], pupil, pupil * 1.08, p.ink)


def eyes_dot(p, ex=0.27, ey=0.10, r=0.06):
    for side in (-1, 1):
        p.ellipse(side * ex, ey, r * 0.85, r, p.ink)


def eyes_closed(p, ex=0.30, ey=0.08, happy=False):
    for side in (-1, 1):
        cx = side * ex
        if happy:  # ^ ^
            p.curve((cx - 0.12, ey - 0.02), (cx, ey + 0.12), (cx + 0.12, ey - 0.02), w=0.05)
        else:      # relaxed closed lids
            p.curve((cx - 0.13, ey + 0.02), (cx, ey - 0.05), (cx + 0.13, ey + 0.02), w=0.05)


def eyes_squeeze(p, ex=0.30, ey=0.10):
    """> <  (strain, impact)."""
    for side in (-1, 1):
        cx = side * ex
        tip = cx - side * 0.06
        back = cx + side * 0.10
        p.stroke([(back, ey + 0.09), (tip, ey), (back, ey - 0.09)], w=0.055)


# ------------------------------------------------------------------ brows
def brows(p, kind="flat", ex=0.30, ey=0.36, raise_r=0.0, raise_l=0.0, w=0.088):
    for side in (-1, 1):
        cx = side * ex
        up = raise_r if side < 0 else raise_l
        if kind == "flat":
            p.stroke([(cx - 0.13, ey + up), (cx + 0.13, ey + up - 0.01 * side)], w=w)
        elif kind == "angry":  # inner ends down: \ /
            p.stroke([(cx - side * 0.15, ey + 0.05 + up), (cx + side * 0.13, ey - 0.06 + up)], w=w)
        elif kind == "worried":  # inner ends up: / \
            p.stroke([(cx - side * 0.15, ey - 0.03 + up), (cx + side * 0.12, ey + 0.07 + up)], w=w)
        elif kind == "arch":
            p.curve((cx - 0.14, ey - 0.01 + up), (cx, ey + 0.10 + up), (cx + 0.14, ey - 0.01 + up), w=w)


# ------------------------------------------------------------------ mouths
def mouth_smirk(p, mx=0.04, my=-0.40, side=1):
    p.curve((mx - 0.13 * side, my + 0.01), (mx + 0.02 * side, my - 0.045), (mx + 0.15 * side, my + 0.06), w=0.06)


def mouth_line(p, mx=0.0, my=-0.40, w=0.22):
    p.stroke([(mx - w / 2, my), (mx + w / 2, my - 0.005)], w=0.06)


def mouth_frown(p, mx=0.0, my=-0.42):
    p.curve((mx - 0.11, my - 0.03), (mx, my + 0.05), (mx + 0.11, my - 0.03), w=0.06)


def mouth_o(p, mx=0.02, my=-0.42, r=(0.11, 0.14)):
    p.ellipse(mx, my, r[0], r[1], "#4A1416", outline=p.ink, ow=0.035)
    # tongue
    cx, cy = p.P(mx, my - r[1] * 0.45)
    dt = p.cv.sd_ellipse(cx, cy, p.L(r[0] * 0.62), p.L(r[1] * 0.38))
    clip = p.cv.sd_ellipse(*p.P(mx, my), p.L(r[0]), p.L(r[1]))
    p.cv.paint(__import__("numpy").maximum(dt, clip), "#E1676B")


def mouth_teeth(p, mx=0.0, my=-0.40, hw=0.22, hh=0.09, cols=5):
    cx, cy = p.P(mx, my)
    d = p.cv.sd_box(cx, cy, p.L(hw), p.L(hh), p.L(0.03))
    p.cv.paint(d - p.L(0.035), p.ink)
    p.cv.paint(d, "#FFFFFF")
    for i in range(1, cols):
        x = mx - hw + 2 * hw * i / cols
        p.stroke([(x, my - hh), (x, my + hh)], w=0.022)
    p.stroke([(mx - hw, my), (mx + hw, my)], w=0.022)


def mouth_grin(p, mx=0.0, my=-0.36, hw=0.24, depth=0.16):
    """Open D-shaped grin with a top row of teeth (reference 'happy')."""
    pts = [(mx - hw, my + 0.02)] + [(mx + hw * math.cos(math.pi - math.pi * i / 20), my + 0.02 - depth * math.sin(math.pi * i / 20)) for i in range(21)] + [(mx + hw, my + 0.02)]
    p.poly(pts, "#3B1012", outline=p.ink, ow=0.035)
    teeth = [(mx - hw * 0.8, my + 0.02), (mx + hw * 0.8, my + 0.02), (mx + hw * 0.72, my - 0.04), (mx - hw * 0.72, my - 0.04)]
    p.poly(teeth, "#FFFFFF")
    for i in range(1, 4):
        x = mx - hw * 0.76 + 1.52 * hw * i / 4
        p.stroke([(x, my - 0.04), (x, my + 0.02)], w=0.018)


# ------------------------------------------------------------------ extras
def mustache(p, mx=0.0, my=-0.24, w=0.26, color=INK):
    for side in (-1, 1):
        p.curve((mx, my + 0.02), (mx + side * w * 0.55, my - 0.07), (mx + side * w, my + 0.03), w=0.07, color=color)


def walrus(p, mx=0.0, my=-0.26, w=0.36, color="#DCD7CF"):
    """Big bushy 1860s walrus mustache: arched top, drooping scalloped lobes, a few ink strands."""
    top, bot = [], []
    n = 40
    for i in range(n + 1):
        t = -1 + 2 * i / n
        top.append((mx + t * w, my + 0.075 * (1 - t * t) + 0.01))
    for i in range(n + 1):
        t = 1 - 2 * i / n
        droop = 0.085 * abs(t) ** 1.4
        scallop = 0.022 * math.cos(t * math.pi * 3.0)
        bot.append((mx + t * w * 1.04, my - 0.045 - droop + scallop))
    p.poly(top + bot, color, outline=p.ink, ow=0.04)
    for k in (-0.6, -0.3, 0.3, 0.6):
        p.stroke([(mx + k * w, my + 0.02), (mx + k * w * 1.08, my - 0.05 - 0.05 * abs(k))], w=0.022)


def glasses(p, ex=0.27, ey=0.10, r=0.15):
    for side in (-1, 1):
        cx, cy = p.P(side * ex, ey)
        d = p.cv.sd_circle(cx, cy, p.L(r))
        p.cv.paint(abs(d) - p.L(0.022), p.ink)
    p.stroke([(-ex + r, ey + 0.02), (ex - r, ey + 0.02)], w=0.03)


def blush(p, ex=0.42, ey=-0.12, color="#F29A9A"):
    for side in (-1, 1):
        p.ellipse(side * ex, ey, 0.09, 0.05, color)


# ------------------------------------------------------------------ expression presets
def draw_expression(name, size=2048, opts=None):
    """Return a FacePen with the named expression drawn. opts can tweak placement per character."""
    o = dict(ex=0.30, ey=0.10, my=-0.40, look=(0.035, -0.01), stache=False, specs=False)
    o.update(opts or {})
    p = FacePen(size)
    ex, ey, my = o["ex"], o["ey"], o["my"]
    if name in ("smug", "proud"):
        eyes_halflid(p, ex, ey, o["look"], lid_tilt=0.4)
        brows(p, "flat", ex, ey + 0.26, raise_l=0.09 if name == "proud" else 0.05)
        mouth_smirk(p, 0.04, my, side=1)
    elif name == "neutral":
        eyes_halflid(p, ex, ey, o["look"])
        brows(p, "flat", ex, ey + 0.26)
        mouth_line(p, 0.02, my, 0.18)
    elif name == "blink":
        eyes_closed(p, ex, ey)
        brows(p, "flat", ex, ey + 0.25, raise_l=0.05)
        mouth_smirk(p, 0.04, my, side=1)
    elif name == "strain":
        eyes_squeeze(p, ex, ey)
        brows(p, "angry", ex, ey + 0.27)
        mouth_teeth(p, 0.0, my + 0.01, 0.2, 0.085)
    elif name == "shock":
        eyes_round(p, ex - 0.02, ey + 0.03, (0.15, 0.175), 0.045, (0.0, 0.0))
        brows(p, "arch", ex, ey + 0.36)
        mouth_o(p, 0.02, my - 0.04)
    elif name == "happy":
        eyes_round(p, ex - 0.02, ey + 0.02, (0.13, 0.15), 0.06)
        brows(p, "arch", ex, ey + 0.30)
        mouth_grin(p, 0.0, my + 0.05)
    elif name == "angry":
        eyes_halflid(p, ex, ey, (0.0, 0.0))
        brows(p, "angry", ex, ey + 0.24)
        mouth_teeth(p, 0.0, my, 0.2, 0.08)
    elif name == "worried":
        eyes_round(p, ex - 0.02, ey + 0.02, (0.12, 0.14), 0.05)
        brows(p, "worried", ex, ey + 0.30)
        mouth_frown(p, 0.0, my)
    elif name == "skeptical":
        eyes_halflid(p, ex, ey, (0.0, -0.01), lid_tilt=-0.8)
        brows(p, "flat", ex, ey + 0.26, raise_r=0.10)
        mouth_line(p, 0.03, my, 0.16)
    else:
        raise ValueError(f"unknown expression {name}")
    if o["stache"] == "walrus":
        walrus(p, 0.0, my + 0.13, 0.29, o.get("stache_color", "#DCD7CF"))
    elif o["stache"]:
        mustache(p, 0.0, my + 0.15, 0.28)
    if o["specs"]:
        glasses(p, ex - 0.02, ey + 0.02, 0.15)
    return p


# ------------------------------------------------------------------ hair (cylindrical on head)
def draw_hair(style, color="#7A4B2A", size=(2048, 1024), ink=INK):
    cv = Canvas(*size)
    W, H = size
    if style in (None, "none", "bald"):
        return cv

    def band(u0, u1, v_top, v_bot, jag_n=0, jag_a=0.0):
        pts = [(u0 * W, v_top * H), (u1 * W, v_top * H)]
        n = max(2, jag_n)
        for i in range(n + 1):
            u = u1 - (u1 - u0) * i / n
            v = v_bot + (jag_a if i % 2 else 0.0)
            pts.append((u * W, v * H))
        d = cv.sd_polygon(pts)
        cv.paint(d - 7, ink)
        cv.paint(d, color)

    if style == "tufts":  # reference protagonist: brown sides/back, jagged lower edge
        band(0.66, 1.0, 1.0, 0.50, 14, 0.035)
        band(0.0, 0.34, 1.0, 0.50, 14, 0.035)
    elif style == "muttonchops":
        band(0.70, 1.0, 1.0, 0.56, 12, 0.03)
        band(0.0, 0.30, 1.0, 0.56, 12, 0.03)
        for uc in (0.305, 0.695):  # bushy side whiskers down to the jaw
            pts = []
            for i in range(40):
                a = 2 * math.pi * i / 40
                rr = 1.0 + 0.10 * math.sin(a * 7)
                pts.append(((uc + 0.055 * rr * math.cos(a)) * W, (0.40 + 0.19 * rr * math.sin(a)) * H))
            d = cv.sd_polygon(pts)
            cv.paint(d - 7, ink)
            cv.paint(d, color)
    elif style == "ring":  # bald with a ring of hair at the back (reference 'old boss')
        band(0.72, 1.0, 0.72, 0.52, 10, 0.03)
        band(0.0, 0.28, 0.72, 0.52, 10, 0.03)
    elif style == "bob":
        band(0.58, 1.0, 1.0, 0.36, 16, 0.02)
        band(0.0, 0.42, 1.0, 0.36, 16, 0.02)
    return cv


# ------------------------------------------------------------------ costumes (cylindrical on torso)
def _button(cv, x, y, r, color, ink=INK):
    d = cv.sd_circle(x, y, r)
    cv.paint(d - 5, ink)
    cv.paint(d, color)
    cv.paint(cv.sd_circle(x - r * 0.3, y + r * 0.3, r * 0.35), "#FFF6D8", 0.8)


def draw_costume(kind, pal, size=(2048, 1024), ink=INK):
    W, H = size
    cv = Canvas(W, H, bg=pal.get("main", "#888888"))
    U = lambda u: u * W
    V = lambda v: v * H
    if kind == "frock_coat":
        # white shirt V and lapels
        shirt = cv.sd_polygon([(U(0.435), V(1.02)), (U(0.565), V(1.02)), (U(0.5), V(0.60))])
        cv.paint(shirt - 6, ink); cv.paint(shirt, pal.get("shirt", "#F4F1EA"))
        for s in (-1, 1):
            lap = cv.sd_polygon([(U(0.5 + s * 0.068), V(1.02)), (U(0.5 + s * 0.105), V(1.02)), (U(0.5 + s * 0.075), V(0.74)), (U(0.5 + s * 0.012), V(0.60))])
            cv.paint(lap - 6, ink); cv.paint(lap, pal.get("lapel", "#5C1422"))
        tie = cv.sd_polygon([(U(0.478), V(1.0)), (U(0.522), V(1.0)), (U(0.512), V(0.86)), (U(0.5), V(0.80)), (U(0.488), V(0.86))])
        cv.paint(tie - 5, ink); cv.paint(tie, pal.get("tie", "#1E1A1A"))
        _button(cv, U(0.5), V(0.90), 9, pal.get("buttons", "#E8B53A"))
        cv.stroke([(U(0.5), V(0.60)), (U(0.5), V(0.0))], 7, ink)
        for v in (0.50, 0.36, 0.22):
            _button(cv, U(0.522), V(v), 15, pal.get("buttons", "#E8B53A"))
        for s in (-1, 1):  # pocket flaps
            fl = cv.sd_box(U(0.5 + s * 0.11), V(0.27), 46, 13, 6)
            cv.paint(fl - 5, ink); cv.paint(fl, pal.get("lapel", "#5C1422"))
        chain = Canvas.bezier((U(0.525), V(0.44)), (U(0.57), V(0.36)), (U(0.61), V(0.30)), n=12)
        for x, y in chain:
            cv.paint(cv.sd_circle(x, y, 6) - 3, ink); cv.paint(cv.sd_circle(x, y, 6), pal.get("buttons", "#E8B53A"))
    elif kind == "overalls":
        shirt = pal.get("shirt", "#D8452F")
        cv.rgba[..., :3] = __import__("numpy").array([int(shirt[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        bib = cv.sd_box(U(0.5), V(0.38), U(0.07), V(0.40), 10)
        body = cv.sd_box(U(0.5), V(0.12), U(0.5), V(0.16), 0)
        import numpy as np
        d = np.minimum(bib, body)
        cv.paint(d - 6, ink); cv.paint(d, pal.get("main", "#3E64A8"))
        for s in (-1, 1):
            cv.stroke([(U(0.5 + s * 0.055), V(0.76)), (U(0.5 + s * 0.13), V(1.02))], 26, ink)
            cv.stroke([(U(0.5 + s * 0.055), V(0.76)), (U(0.5 + s * 0.13), V(1.02))], 16, pal.get("main", "#3E64A8"))
            _button(cv, U(0.5 + s * 0.055), V(0.74), 10, pal.get("buttons", "#E3C27A"))
        pk = cv.sd_box(U(0.5), V(0.52), U(0.035), V(0.07), 5)
        cv.paint(pk - 5, ink); cv.paint(pk, pal.get("pocket", "#355A99"))
    elif kind == "vest_shirt":  # reference protagonist: shirt + suspenders + bandana
        for s in (-1, 1):
            cv.stroke([(U(0.5 + s * 0.06), V(0.0)), (U(0.5 + s * 0.06), V(1.0))], 20, ink)
            cv.stroke([(U(0.5 + s * 0.06), V(0.0)), (U(0.5 + s * 0.06), V(1.0))], 12, pal.get("suspenders", "#5A3A22"))
        for v in (0.62, 0.45, 0.28):
            _button(cv, U(0.5), V(v), 10, "#F2EEE6")
        band = cv.sd_polygon([(U(0.43), V(1.02)), (U(0.57), V(1.02)), (U(0.5), V(0.80))])
        cv.paint(band - 6, ink); cv.paint(band, pal.get("bandana", "#C0272D"))
    elif kind == "waistcoat":
        shirt = cv.sd_polygon([(U(0.45), V(1.02)), (U(0.55), V(1.02)), (U(0.5), V(0.70))])
        cv.paint(shirt - 6, ink); cv.paint(shirt, "#F4F1EA")
        bow = cv.sd_polygon([(U(0.47), V(0.99)), (U(0.5), V(0.96)), (U(0.53), V(0.99)), (U(0.53), V(0.93)), (U(0.5), V(0.96)), (U(0.47), V(0.93))])
        cv.paint(bow - 4, ink); cv.paint(bow, "#1E1A1A")
        cv.stroke([(U(0.5), V(0.70)), (U(0.5), V(0.0))], 7, ink)
        for v in (0.60, 0.47, 0.34, 0.21):
            _button(cv, U(0.515), V(v), 12, pal.get("buttons", "#C9962E"))
    return cv
