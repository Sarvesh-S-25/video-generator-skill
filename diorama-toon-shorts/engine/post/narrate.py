"""Narration with word timings (edge-tts).  Approved voice per the pipeline rules:
en-US-BrianMultilingualNeural (online).  Kokoro is banned.  A local Pocket-TTS clone can replace this
module as long as it returns the same (wav, words) contract.

words = [{"text": "boss", "start": 0.41, "end": 0.66}, ...]  seconds, relative to the clip start.
"""
import asyncio
import json
import os
import subprocess

VOICE = "en-US-BrianMultilingualNeural"


async def _stream(text, voice, rate, pitch, mp3_path):
    import edge_tts
    kw = dict(rate=rate, pitch=pitch)
    try:
        com = edge_tts.Communicate(text, voice, boundary="WordBoundary", **kw)
    except TypeError:  # edge-tts < 7 always emitted word boundaries
        com = edge_tts.Communicate(text, voice, **kw)
    words = []
    with open(mp3_path, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                s = ch["offset"] / 1e7
                words.append({"text": ch["text"], "start": s, "end": s + ch["duration"] / 1e7})
    return words


def speak(text, out_wav, voice=VOICE, rate="+0%", pitch="+0Hz", sr=48000):
    """Synthesise `text` -> 48 kHz mono wav + word timings (json written next to the wav)."""
    mp3 = os.path.splitext(out_wav)[0] + ".mp3"
    words = asyncio.run(_stream(text, voice, rate, pitch, mp3))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", str(sr), out_wav], check=True)
    with open(os.path.splitext(out_wav)[0] + ".words.json", "w", encoding="utf-8") as f:
        json.dump(words, f, indent=1)
    return out_wav, words


def offset(words, seconds):
    return [dict(w, start=w["start"] + seconds, end=w["end"] + seconds) for w in words]


def attach_punctuation(words, text):
    """edge-tts boundaries drop punctuation; re-attach it from the source text for captions."""
    out, pos = [], 0
    for w in words:
        i = text.find(w["text"], pos)
        if i < 0:
            out.append(dict(w))
            continue
        j = i + len(w["text"])
        while j < len(text) and text[j] in ".,!?;:…'\"" and text[j] != " ":
            j += 1
        out.append(dict(w, text=text[i:j]))
        pos = j
    return out
