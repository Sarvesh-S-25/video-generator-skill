"""Smoke test for the post audio chain: edge-tts narration with word timings + every procedural SFX.

Usage: python -I test_audio.py [out_dir]      (default: ./audio_test next to this script)
Prints each phrase's duration and word boundaries, and each SFX's length/peak/NaN check; writes the wavs.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine"))
from post import audio, narrate  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio_test")
os.makedirs(out, exist_ok=True)
t0 = time.time()
for k, text in enumerate(["The boss swung...", "and missed."]):
    wav, ws = narrate.speak(text, os.path.join(out, f"vo_{k}.wav"), rate="+6%")
    ws = narrate.attach_punctuation(ws, text)
    x = audio.read_wav(wav)
    print(text, "| dur %.2fs" % (len(x) / audio.SR), [(w["text"], round(w["start"], 2), round(w["end"], 2)) for w in ws])
print("tts %.1fs" % (time.time() - t0))
t0 = time.time()
for name, sig in [("whoosh", audio.whoosh(1.15, 900, 240, 0.3, 1.1)), ("swing", audio.whoosh(0.26, 420, 2800, 0.88, 1.6)),
                  ("clang", audio.clang()), ("crackle", audio.crackle()), ("boing", audio.boing()),
                  ("pop", audio.pop()), ("slide", audio.slide_whistle()), ("wind", audio.wind(3.0))]:
    audio.write_wav(os.path.join(out, f"sfx_{name}.wav"), sig * 0.9)
    print(name, len(sig), "samples, peak %.2f, nan=%s" % (abs(sig).max(), bool((sig != sig).any())))
print("sfx %.1fs" % (time.time() - t0))
