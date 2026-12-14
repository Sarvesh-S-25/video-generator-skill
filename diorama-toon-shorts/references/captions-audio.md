# Captions, narration, SFX, mix (engine/post)

## Captions: `post.captions.burn(frames_glob, out_dir, words, fps)`
- **Words:** one word per pop (two only if both are 3 letters or fewer). Keep the spoken case and the
  punctuation ("missed.").
- **Font and colour:** Montserrat Black (`assets/fonts`, OFL), white fill, near-black stroke at 0.75% of frame
  width, soft drop shadow.
- **Size and placement:** 8.3% of frame width (about 90 px at 1080). Centred, word centre at y = 71.5% of height.
- **Pop:** scale 0.80 → 1.07 → 1.0 over the first 3 frames. A word holds until the next word or 0.45 s after it
  is spoken, so impact beats play without a caption.
- Timings come from TTS word boundaries; never guess them.

## Narration: `post.narrate.speak(text, wav, rate="+6%")`
- **Voices (pipeline Rule 5):** `en-US-BrianMultilingualNeural` through edge-tts (online), or the local Iapetus
  clone through Kyutai Pocket TTS (it must return the same (wav, words) contract). **Kokoro is banned.**
- **Line splitting:** split the script into lines, one per beat. Place each line on its beat in the shot's frame
  time (t = (frame-1)/30) and trim the TTS's leading silence (`words[0].start`). Speech runs at about 3.5–4
  words/s.
- **Punctuation:** `narrate.attach_punctuation(words, text)` puts punctuation back for the captions.

## Procedural SFX: `post.audio` (numpy, 48 kHz, nothing to license)
| Generator | Use | Typical placement / gain |
|---|---|---|
| `whoosh(dur, f0, f1, peak_at, q)` | camera swoops (f0 > f1, 1 s, −10 dB); swings (0.25 s, 400→2800 Hz, peak 0.88, −5 dB) | swing ends on the contact frame |
| `clang(dur, base)` | metal-on-metal hit (rail, anvil, bell) | contact frame, −1.5 dB |
| `crackle(dur, rate)` | sparks, electric fizz | contact + 10 ms, −11 dB |
| `boing(dur, f)` / `pop()` | hat pops, springs, things appearing | −9 / −12 dB |
| `slide_whistle(dur)` | comedy fail sting | after the punchline, −13 dB |
| `wind(dur)` | exterior bed | whole clip, −27 dB |

- Pan SFX toward the screen side where the action is (−1 is left, +1 is right). A pan array gives a moving source.
- For new sounds, compose from `noise`, `fft_filter`, `stft_filter` (time-varying band-pass), `envelope`, and
  partial stacks. Keep each one short and band-limited so it never masks the voice band (1–4 kHz) under
  narration.

## Mix and master
- `Bus(dur).place(sig, at, gain_db, pan)`, then `.fade()` and `.write(wav, peak_db=-1)`.
- `assemble.encode(...)` runs a two-pass EBU R128 loudnorm to −14 LUFS integrated and −1.5 dBTP, then encodes
  H.264 (crf 14, tune animation, yuv420p, faststart) with AAC 192k.
- Rule 5 asks for background music 20 dB under the voice on full episodes. Use a licensed or CC0 track, or a
  procedural pluck bed. The 3-second sample is voice plus SFX only.
