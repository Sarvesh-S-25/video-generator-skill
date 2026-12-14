"""Procedural cartoon SFX + a tiny stereo mixer.  numpy only, 48 kHz float32.

Every generator returns a mono float32 array peaking near 1.0; place it on a Bus with a gain in dB.
Sounds are synthesised, not sampled, so there is nothing to license and every episode can re-tune them.
"""
import math
import wave

import numpy as np

SR = 48000


# ----------------------------------------------------------------- basics
def secs(n):
    return np.arange(n, dtype=np.float32) / SR


def noise(n, seed=0):
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def norm(x, peak=1.0):
    m = float(np.max(np.abs(x))) if len(x) else 0.0
    return (x * (peak / m)).astype(np.float32) if m > 0 else x


def fft_filter(x, lo=None, hi=None, tilt=0.0):
    """Zero-phase high/low-pass (4th-order-like rolloff) and spectral tilt (dB/oct ~ 6*tilt)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1.0 / (1.0 + (lo / np.maximum(f, 1.0)) ** 4)
    if hi:
        g *= 1.0 / (1.0 + (f / hi) ** 4)
    if tilt:
        g *= (np.maximum(f, 20.0) / 1000.0) ** tilt
    return np.fft.irfft(X * g, n=len(x)).astype(np.float32)


def stft_filter(x, gain_fn, win=2048, hop=512):
    """Time-varying filter: gain_fn(t_seconds, freqs) -> gains.  Overlap-add, Hann^2 normalised."""
    n = len(x)
    w = np.hanning(win).astype(np.float32)
    f = np.fft.rfftfreq(win, 1.0 / SR)
    xp = np.concatenate([np.zeros(win, np.float32), x, np.zeros(win, np.float32)])
    out = np.zeros(len(xp), np.float32)
    nrm = np.zeros(len(xp), np.float32)
    for s in range(0, len(xp) - win, hop):
        X = np.fft.rfft(xp[s:s + win] * w)
        y = np.fft.irfft(X * gain_fn((s + win / 2 - win) / SR, f), n=win).astype(np.float32) * w
        out[s:s + win] += y
        nrm[s:s + win] += w * w
    return (out / np.maximum(nrm, 1e-3))[win:win + n]


def envelope(n, attack, release, curve=2.0):
    """Rise over `attack` s, then decay to 0 by the end with the given curve."""
    t = secs(n)
    dur = n / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    r = np.clip((dur - t) / max(release, 1e-4), 0, 1) ** curve
    return (a * r).astype(np.float32)


# ----------------------------------------------------------------- generators
def whoosh(dur=0.45, f0=350.0, f1=2200.0, peak_at=0.65, q=1.3, seed=0):
    """Air swish: band-passed noise whose centre glides f0 -> f1, loudest at peak_at (0..1)."""
    n = int(dur * SR)

    def g(t, f):
        u = min(max(t / dur, 0.0), 1.0)
        fc = f0 * (f1 / f0) ** u
        return np.exp(-0.5 * ((f - fc) / (fc / q)) ** 2)

    y = stft_filter(noise(n, seed), g)
    u = np.linspace(0, 1, n, dtype=np.float32)
    e = np.where(u < peak_at, (u / peak_at) ** 2.2, ((1 - u) / (1 - peak_at)) ** 1.6)
    return norm(y * e)


def clang(dur=1.8, base=430.0, seed=3, brightness=1.0):
    """Struck steel rail: inharmonic partials with staggered decays + click transient + low thump."""
    n = int(dur * SR)
    t = secs(n)
    rng = np.random.default_rng(seed)
    ratios = (1.0, 1.006, 2.32, 3.86, 5.41, 6.79, 8.21, 11.7)
    decays = (1.25, 1.1, 0.75, 0.52, 0.40, 0.30, 0.21, 0.11)
    amps = (1.0, 0.55, 0.75, 0.58 * brightness, 0.44 * brightness, 0.32 * brightness, 0.24 * brightness, 0.16 * brightness)
    y = np.zeros(n, np.float32)
    for r, d, a in zip(ratios, decays, amps):
        y += a * np.sin(2 * np.pi * base * r * t + rng.uniform(0, 6.28)) * np.exp(-t / d)
    y = norm(y)
    click = fft_filter(noise(n, seed + 1), lo=2500.0) * np.exp(-t / 0.005)
    thump = np.sin(2 * np.pi * 95.0 * t) * np.exp(-t / 0.07)
    return norm(0.75 * y + 0.9 * norm(click) + 0.55 * thump)


def crackle(dur=0.7, rate=90.0, seed=5):
    """Spark crackle: sparse sharp clicks, denser and louder at the start."""
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    y = np.zeros(n, np.float32)
    k = rng.poisson(rate * dur)
    for _ in range(k):
        pos = int(min(rng.exponential(dur * 0.3), dur * 0.98) * SR)
        ln = int(rng.uniform(0.0008, 0.0035) * SR)
        if pos + ln >= n:
            continue
        burst = rng.standard_normal(ln).astype(np.float32) * np.exp(-np.arange(ln) / (ln * 0.3))
        y[pos:pos + ln] += burst * rng.uniform(0.3, 1.0) * math.exp(-pos / SR / (dur * 0.45))
    return norm(fft_filter(y, lo=2200.0))


def boing(dur=0.5, f=210.0, vib=26.0, depth=0.32):
    """Cartoon spring (hat pops off)."""
    n = int(dur * SR)
    t = secs(n)
    inst = f * (1 + depth * np.sin(2 * np.pi * vib * t) * np.exp(-t / 0.22)) * (1 + 0.45 * np.exp(-t / 0.04))
    ph = 2 * np.pi * np.cumsum(inst) / SR
    y = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.exp(-t / 0.16) * np.clip(t / 0.004, 0, 1)
    return norm(y)


def pop(dur=0.09, f0=380.0, f1=1100.0):
    n = int(dur * SR)
    t = secs(n)
    inst = f0 * (f1 / f0) ** (t / dur)
    y = np.sin(2 * np.pi * np.cumsum(inst) / SR) * np.exp(-t / 0.03) * np.clip(t / 0.002, 0, 1)
    return norm(y)


def slide_whistle(dur=0.55, f0=1450.0, f1=430.0, vib=6.0, seed=8):
    """Descending slide whistle: the comedy 'missed it' sting."""
    n = int(dur * SR)
    t = secs(n)
    inst = f0 * (f1 / f0) ** (t / dur) * (1 + 0.012 * np.sin(2 * np.pi * vib * t))
    ph = 2 * np.pi * np.cumsum(inst) / SR
    tone = np.sin(ph) + 0.12 * np.sin(2 * ph)
    breath = fft_filter(noise(n, seed), lo=900.0, hi=5000.0) * 0.08
    return norm((tone + breath) * envelope(n, 0.02, 0.12, 1.0))


def wind(dur, seed=11, gust_hz=0.35):
    """Desert air bed: low-passed noise with slow gusts."""
    n = int(dur * SR)
    t = secs(n)
    y = fft_filter(noise(n, seed), lo=60.0, hi=650.0, tilt=-0.5)
    g = 0.65 + 0.35 * np.sin(2 * np.pi * gust_hz * t + 1.3) * np.sin(2 * np.pi * gust_hz * 0.37 * t + 0.4)
    return norm(y * g)


# ----------------------------------------------------------------- mixing
class Bus:
    """Stereo mix bus.  place(signal, at_seconds, gain_db, pan -1..1 or array)."""

    def __init__(self, dur):
        self.n = int(round(dur * SR))
        self.buf = np.zeros((self.n, 2), np.float32)

    def place(self, sig, at, gain_db=0.0, pan=0.0):
        sig = np.asarray(sig, np.float32)
        s = int(round(at * SR))
        if s >= self.n:
            return self
        if sig.ndim == 1:
            p = np.asarray(pan, np.float32)
            if p.ndim == 0:
                p = np.full(len(sig), float(p), np.float32)
            th = (p + 1) * np.pi / 4  # constant-power pan
            sig = np.stack([sig * np.cos(th), sig * np.sin(th)], 1)
        a, b = max(0, s), min(self.n, s + len(sig))
        self.buf[a:b] += sig[a - s:b - s] * (10 ** (gain_db / 20.0))
        return self

    def fade(self, fade_in=0.02, fade_out=0.08):
        fi, fo = int(fade_in * SR), int(fade_out * SR)
        if fi:
            self.buf[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
        if fo:
            self.buf[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        return self

    def write(self, path, peak_db=-1.0):
        x = self.buf
        m = float(np.max(np.abs(x)))
        if m > 0:
            x = x * (10 ** (peak_db / 20.0) / m)
        write_wav(path, x)
        return path


def write_wav(path, x):
    x = np.asarray(x, np.float32)
    if x.ndim == 1:
        x = x[:, None]
    pcm = np.clip(x, -1, 1)
    pcm = (pcm * 32767.0 + np.random.default_rng(0).uniform(-0.5, 0.5, pcm.shape)).astype("<i2")  # TPDF-ish dither
    with wave.open(path, "wb") as w:
        w.setnchannels(pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def read_wav(path):
    with wave.open(path, "rb") as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        data = np.frombuffer(w.readframes(n), "<i2").astype(np.float32) / 32768.0
    data = data.reshape(-1, ch)
    if sr != SR:
        raise ValueError(f"{path}: expected {SR} Hz, got {sr} (convert with ffmpeg -ar {SR})")
    return data.mean(1) if ch > 1 else data[:, 0]
