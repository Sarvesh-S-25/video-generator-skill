# Video Generator Skill (`diorama-toon-shorts`)

Code-only 3D diorama cartoon Shorts/Reels generator skill powered by **Blender 5.3+ (EEVEE)**, the **`toonkit`** procedural 3D Python engine, **`edge-tts`** neural narration, procedural SFX, Montserrat Black word-pop captions, and **`ffmpeg`** two-pass `-14 LUFS` mastering with automated QA gates.

## What's Included
- `diorama-toon-shorts/SKILL.md` — Core 4-gate production pipeline (Plan → Cast Sheet → Look-Dev → Render & QA).
- `diorama-toon-shorts/engine/toonkit/` — Procedural 3D character rig, facial expressions, hats, lighting presets, cartoon FX, camera rig, and high-detail environment builders (`env.room`, `env.floor_tiles`, `env.stone_well`, `env.farmhouse`, `env.windmill`, `env.scatter_foliage`, `env.mesas`, `env.track`, etc.).
- `diorama-toon-shorts/engine/post/` — `edge-tts` narration alignment, procedural SFX mixing, Montserrat Black word-pop caption burning, `-14 LUFS` H.264/AAC encoding, and automated QA (`qa.py`).
- `diorama-toon-shorts/references/` — Style DNA, camera grammar, lighting, character design, 3-layer environment density rules, audio/captions, and QA checklist.
- `diorama-toon-shorts/templates/` & `tools/` — Starter templates and look-dev / tiling / analysis utilities.
- `diorama-toon-shorts/assets/fonts/` — `Montserrat-Black.ttf` (OFL).

## Prerequisites
- **Blender 5.3+** (EEVEE)
- **Python 3.10+** with `numpy`, `Pillow`, and `edge-tts`
- **`ffmpeg`** and **`ffprobe`** on `PATH`

## Installation
Copy the `diorama-toon-shorts` folder into your agent skills directory (e.g., `~/.claude/skills/diorama-toon-shorts` or `~/.agents/skills/diorama-toon-shorts`).
