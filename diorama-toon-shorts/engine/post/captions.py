"""Word-pop captions burned onto rendered frames (reference style, measured on 7xS87iActkU):

* ONE word on screen at a time (occasionally two short ones), lower-case as spoken, punctuation kept
* heavy geometric sans (Montserrat Black), white fill, thick black stroke (~0.75% of width) + soft shadow
* centred, baseline band at ~71-72% of frame height (clear of the Shorts UI at the bottom)
* each word pops in over 3 frames (0.80 -> 1.07 -> 1.0 scale) and holds until the next word
"""
import glob
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                    "assets", "fonts", "Montserrat-Black.ttf")
POP = (0.80, 1.07, 1.0)


def active_word(words, t, hold=0.45):
    """Word i shows from its start until the next word starts, but clears `hold` s after it is spoken
    (so long pauses - e.g. an impact beat - play without a caption over the action)."""
    cur = None
    for i, w in enumerate(words):
        nxt = words[i + 1]["start"] if i + 1 < len(words) else float("inf")
        if w["start"] <= t < max(min(nxt, w["end"] + hold), w["start"] + 0.12):
            cur = (i, w)
    return cur


def draw_word(img, text, scale=1.0, y_frac=0.715, size_frac=0.083, stroke_frac=0.0075, font_path=FONT):
    W, H = img.size
    size = max(8, int(W * size_frac * scale))
    font = ImageFont.truetype(font_path, size)
    stroke = max(2, int(round(W * stroke_frac * scale)))
    cx, cy = W // 2, int(H * y_frac)
    # soft drop shadow
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((cx, cy + int(size * 0.06)), text, font=font, fill=(0, 0, 0, 150), anchor="mm",
                            stroke_width=stroke + 2, stroke_fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(size * 0.07))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    d.text((cx, cy), text, font=font, fill=(255, 255, 255, 255), anchor="mm", stroke_width=stroke,
           stroke_fill=(10, 10, 12, 255))
    return img


def burn(frames_glob, out_dir, words, fps=30, first_frame_time=0.0, **style):
    """frames_glob: sorted input frames; frame k (0-based) is shown at first_frame_time + k/fps."""
    os.makedirs(out_dir, exist_ok=True)
    files = sorted(glob.glob(frames_glob))
    started = {}
    for k, path in enumerate(files):
        t = first_frame_time + k / fps
        img = Image.open(path).convert("RGBA")
        aw = active_word(words, t)
        if aw:
            i, w = aw
            started.setdefault(i, k)
            age = k - started[i]
            scale = POP[age] if age < len(POP) else 1.0
            draw_word(img, w["text"], scale=scale, **style)
        img.convert("RGB").save(os.path.join(out_dir, os.path.basename(path)))
    return len(files)
