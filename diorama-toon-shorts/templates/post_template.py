"""TEMPLATE - copy to episodes/<slug>/postNN.py. Edit LINES (text, start time on the shot's beat), the SFX
cues (frame-accurate: t(frame)), FPS/NFRAMES and the output name. Everything else is reusable.

Post for the 3-second sample: narration + procedural SFX + word-pop captions + encode + QA.

python -I post01.py            (after shot01.py --anim has written frames/f_0001..0090.png)
Timeline is in shot frames (frame f is shown at t = (f-1)/30 s), matching shot01.py's beats.
"""
import json
import os
import sys

ENGINE = os.path.join(os.path.expanduser("~"), ".claude", "skills", "diorama-toon-shorts", "engine")
sys.path.insert(0, ENGINE)

from post import assemble, audio, captions, narrate, qa  # noqa: E402

EP = os.path.dirname(os.path.abspath(__file__))
FPS, NFRAMES = 30, 90
DUR = NFRAMES / FPS
AUD = os.path.join(EP, "audio")
os.makedirs(AUD, exist_ok=True)


def t(frame):
    return (frame - 1) / FPS


# ------------------------------------------------------------------ narration (two phrases, placed on beats)
LINES = [
    ("The boss swung...", 0.30),          # over the swoop + proud pose, ends before the wind-up
    ("and missed.", t(62)),               # punchline lands just after the CLANG (f56) and hat pop (f61)
]
words, voice_clips = [], []
for k, (text, at) in enumerate(LINES):
    wav, ws = narrate.speak(text, os.path.join(AUD, f"vo_{k}.wav"), rate="+6%")
    ws = narrate.attach_punctuation(ws, text)
    lead = ws[0]["start"] if ws else 0.0           # trim the TTS's own leading silence
    words += narrate.offset(ws, at - lead)
    voice_clips.append((audio.read_wav(wav)[int(lead * audio.SR):], at))
    print(f"[post] '{text}' at {at:.2f}s:", [(w["text"], round(w["start"] + at - lead, 2)) for w in ws])

# ------------------------------------------------------------------ mix
bus = audio.Bus(DUR)
bus.place(audio.wind(DUR), 0.0, -27.0, 0.0)
bus.place(audio.whoosh(1.15, 900.0, 240.0, peak_at=0.30, q=1.1, seed=2), 0.0, -10.0,
          pan=__import__("numpy").linspace(0.35, -0.1, int(1.15 * audio.SR)))           # FPV swoop down the track
bus.place(audio.whoosh(0.26, 420.0, 2800.0, peak_at=0.88, q=1.6, seed=4), t(50), -5.0, -0.3)  # maul swing
bus.place(audio.clang(1.6, 455.0), t(56), -1.5, -0.25)                                  # rail hit
bus.place(audio.crackle(0.7), t(56) + 0.01, -11.0, -0.3)                                # sparks
bus.place(audio.pop(), t(61), -12.0, 0.15)                                              # hat pops
bus.place(audio.boing(0.5), t(61) + 0.02, -9.0, 0.15)
bus.place(audio.pop(0.06, 900.0, 1600.0), t(71), -20.0, -0.2)                           # sweat drop
for clip, at in voice_clips:
    bus.place(clip, at, 0.0, 0.0)
end_vo = max(w["end"] for w in words)
if end_vo + 0.55 < DUR:                                                                 # sting only if it fits
    bus.place(audio.slide_whistle(0.5), end_vo + 0.04, -13.0, 0.0)
bus.fade(0.01, 0.12)
mix = bus.write(os.path.join(AUD, "mix.wav"), peak_db=-1.0)

# ------------------------------------------------------------------ captions + encode
with open(os.path.join(AUD, "caption_words.json"), "w", encoding="utf-8") as f:
    json.dump(words, f, indent=1)
n = captions.burn(os.path.join(EP, "frames", "f_*.png"), os.path.join(EP, "final_frames"), words, fps=FPS)
print(f"[post] captioned {n} frames")
out = os.path.join(EP, "golden_spike_sample_3s.mp4")
assemble.encode(os.path.join(EP, "final_frames", "f_%04d.png"), mix, out, fps=FPS)
print("[post] wrote", out)

# ------------------------------------------------------------------ QA gates
ref = os.path.join(os.path.dirname(os.path.dirname(EP)), "reference", "7xS87iActkU", "source.mp4")
rep = qa.report(out, ref if os.path.exists(ref) else None)
print(json.dumps(rep, indent=1))
