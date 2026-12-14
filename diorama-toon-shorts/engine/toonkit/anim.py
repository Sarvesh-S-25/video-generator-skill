"""Animation maths: easing curves, keyed tracks, springs, shakes, smooth noise.

Everything is a pure function of the frame number, so a shot renders the same
every time and any single frame can be rendered alone for review.
"""
import math

# ----------------------------------------------------------------- easing
def linear(t):
    return t


def smooth(t):  # smoothstep
    return t * t * (3 - 2 * t)


def in_cubic(t):
    return t ** 3


def out_cubic(t):
    return 1 - (1 - t) ** 3


def in_out_cubic(t):
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def in_out_sine(t):
    return -(math.cos(math.pi * t) - 1) / 2


def out_expo(t):
    return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)


def in_expo(t):
    return 0.0 if t <= 0 else 2 ** (10 * t - 10)


def out_back(t, s=1.70158):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def in_back(t, s=1.70158):
    return t * t * ((s + 1) * t - s)


def out_elastic(t):
    if t in (0, 1):
        return t
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi) / 3) + 1


EASE = {
    "linear": linear, "smooth": smooth, "in": in_cubic, "out": out_cubic, "inout": in_out_cubic,
    "sine": in_out_sine, "outexpo": out_expo, "inexpo": in_expo, "back": out_back, "inback": in_back,
    "elastic": out_elastic, "hold": lambda t: 0.0, "snap": lambda t: 1.0,
}


def _lerp(a, b, t):
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t


class Track:
    """Sparse keys -> value at any frame. key(frame, value, ease) eases INTO that key."""

    def __init__(self, default=0.0):
        self.keys = []
        self.default = default

    def key(self, frame, value, ease="inout"):
        self.keys.append((float(frame), value, ease))
        self.keys.sort(key=lambda k: k[0])
        return self

    def __call__(self, f):
        if not self.keys:
            return self.default
        if f <= self.keys[0][0]:
            return self.keys[0][1]
        for (f0, v0, _), (f1, v1, e1) in zip(self.keys[:-1], self.keys[1:]):
            if f0 <= f <= f1:
                t = 0.0 if f1 == f0 else (f - f0) / (f1 - f0)
                return _lerp(v0, v1, EASE[e1](t))
        return self.keys[-1][1]


class Switch:
    """Discrete states over time (expressions, visibility)."""

    def __init__(self, default):
        self.keys = [(-1e9, default)]

    def at(self, frame, state):
        self.keys.append((float(frame), state))
        self.keys.sort(key=lambda k: k[0])
        return self

    def __call__(self, f):
        s = self.keys[0][1]
        for k, v in self.keys:
            if f >= k:
                s = v
        return s

    def changes(self):
        return [(int(k), v) for k, v in self.keys if k > -1e8]


# ----------------------------------------------------------------- procedural layers
def _hash(i, seed=0):
    x = math.sin(i * 127.1 + seed * 311.7) * 43758.5453
    return x - math.floor(x)


def noise1(x, seed=0):
    """Smooth value noise in [-1, 1]."""
    i = math.floor(x)
    f = x - i
    a, b = _hash(i, seed), _hash(i + 1, seed)
    return (a + (b - a) * smooth(f)) * 2 - 1


def fbm(x, seed=0, octaves=3):
    v, amp, freq, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        v += amp * noise1(x * freq, seed + o * 17)
        norm += amp
        amp *= 0.5
        freq *= 2.0
    return v / norm


def impact_shake(f, f0, amp=1.0, decay=7.0, freq=11.0, fps=30.0, seed=0):
    """Decaying shake that starts at frame f0 (returns x, y, roll multipliers in [-amp, amp])."""
    if f < f0:
        return 0.0, 0.0, 0.0
    t = (f - f0) / fps
    env = amp * math.exp(-decay * t)
    return (env * math.sin(2 * math.pi * freq * t + 0.3),
            env * math.sin(2 * math.pi * freq * 1.37 * t + 1.7),
            env * noise1(t * freq, seed))


def handheld(f, amp=1.0, speed=0.35, seed=3):
    """Slow organic drift (x, y, roll) for a 'living' camera."""
    return (amp * fbm(f * speed / 10.0, seed), amp * fbm(f * speed / 10.0, seed + 5), amp * fbm(f * speed / 10.0, seed + 9))


def vibrate(f, f0, f1, amp, fps=30.0):
    """Cartoon post-impact vibration: alternates sign every frame, decays to zero at f1."""
    if f < f0 or f > f1:
        return 0.0
    k = (f1 - f) / max(1.0, (f1 - f0))
    return amp * k * (1 if int(f) % 2 == 0 else -1)


def pop(f, f0, dur=6.0, overshoot=1.18):
    """0 -> overshoot -> 1 scale pop starting at f0."""
    if f < f0:
        return 0.0
    t = min(1.0, (f - f0) / dur)
    return out_back(t, s=2.2 * (overshoot - 1) / 0.18 if overshoot > 1 else 0)
