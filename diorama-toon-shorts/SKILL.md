---
name: diorama-toon-shorts
description: Make animated story shorts (9:16 Shorts/Reels, any story, era or place) in the stylised-3D-diorama cartoon style of Ricks Clips "Why Perfect Railroads Don't Work" (youtube.com/shorts/7xS87iActkU) entirely in code - Blender 5.3 EEVEE driven by Python (toonkit engine) plus a numpy/Pillow/ffmpeg post chain. White round-headed ink-outlined characters with drawn faces, glossy hats and bean torsos; literal 3D diorama locations; hazy golden light with purple shadows; continuous FPV camera; word-pop captions. Use for "make a short/episode/scene in this style", "animate this story", "Ricks Clips style", "diorama toon", "3-second sample". No AI video generators.
---

# Diorama toon shorts (code-only)

Output: 1080x1920, 30 fps H.264 + AAC at -14 LUFS, every frame a real 3D render (lit characters casting
real shadows inside a literal location), word-pop captions, neural narration, procedural SFX.

Read `C:\Users\sarve\bible\PERFECT_VIDEO_PIPELINE_RULES.md` first: its 7 rules bind this skill. Flat 2D/SVG
backdrops are banned, locations must be literal, no Kokoro, and the 4 gates below are mandatory.

## Setup (once per machine)
- Blender 5.3.1 portable: `C:\Users\sarve\tools\blender-5.3.1-windows-x64\blender.exe` (EEVEE id `BLENDER_EEVEE`).
- System python: `numpy`, `Pillow`, `edge-tts`; `ffmpeg`/`ffprobe` on PATH.
- Engine: `engine/toonkit` (runs inside Blender), `engine/post` (normal python), `engine/castsheet.py`.
- Font: `assets/fonts/Montserrat-Black.ttf` (OFL). Painted textures cache in `engine/.cache` (auto-invalidates).

## Pipeline = the 4 gates (never render blind)

**Gate 1: story and shot plan.** Write `episodes/<slug>/plan.md` (start from `templates/plan_template.md`) covering:
- The beats, using the 5-beat hook → setup → escalation → turn → payoff structure from `GOOGLE_FLOW_PRODUCTION_BIBLE.md`.
- The narration lines with target times. Speech runs at about 3.5–4 words/s.
- The cast (2–4 characters) and their identity slots.
- Every literal location, and the props.
- A shot list with camera verbs.

Pace it like the reference. It has few hard cuts (about 1 per 15 s) because the camera itself carries the cuts. The camera moves on about 88% of frames, and the picture should change meaningfully every 2 s or so. See `references/camera-grammar.md`.

**Gate 2: cast and hero-prop sheets.** Put the character specs and prop builders in `episodes/<slug>/cast.py` (start from `templates/cast_template.py`), following `references/characters.md`. Then run:
```
blender -b --factory-startup -P engine/castsheet.py -- --cast episodes/<slug>/cast.py --out episodes/<slug>/castsheet
```
This produces the turnaround and every expression on #E8E8E8, plus a uniqueness report: front-silhouette IoU and costume dE. Show the user the sheet and get approval.

**Gate 3: look-dev every shot.** Copy `templates/shot_template.py` to `episodes/<slug>/shotNN.py` and render its key frames at half resolution:
```
blender -b --factory-startup -P shotNN.py -- --frames "8,30,46,57,80" --scale 0.5 --samples 16 --out lookdev/vXX_f####.png
```
- Tile the frames next to reference frames and measure the regions (palette numbers in `references/style-dna.md`).
- Fix the scene and re-render. Stop after 3 rounds or once nothing on the checklist fails; quality gains plateau after about 3 rounds.
- Show the user a contact sheet of **every** shot.

**Gate 4: render, post and QA.**
- Render: `-- --anim --scale 1 --samples 24 --out frames/f_####`. Measured on the sample: 90 frames at 1080x1920 took 489 s on the Arc 140T iGPU, including the scene build. That is about 5 s a frame. Denser scenes are slower, so time the Gate 3 frames first.
- Post: `python -I post01.py` (copy `templates/post_template.py`). It handles narration, the SFX mix, captions, the two-pass loudnorm encode, and the QA gates in `references/qa-checklist.md`.
- Deliver the MP4 plus the QA report. Do not deliver until the gates pass.

## The look in one paragraph (details: references/style-dna.md)

**World:** a hazy, high-key stylised 3D diorama.
- Pale periwinkle sky (saturation ≤0.5, luma 150–200) with wispy cirrus.
- Warm sun on orange sand, with **purple-blue shadows (#5A5186)**.
- Strong aerial haze: distant strata turn lavender.
- Fine mauve gravel ballast, weathered grey ties, polished silver rails, soft bloom, shallow depth of field on macro shots.

**Characters:**
- Flat white round head (about 1.0–1.1× torso height) with a thick ink outline and only a faint grey crescent.
- A compact 2D face: no nose, no ears.
- A glossy toon hat.
- A bean torso in one strong costume colour with drawn details (buttons, chains, lapels).
- Thick black rubber-hose limbs (about 0.065× head diameter) ending in dot hands and L-feet.

**Camera:** never parked for long. It swoops, pushes in, rolls a few degrees, whips, and cuts to macro inserts.

**Captions:** one word at a time, Montserrat Black, white with a thick black stroke, centred at 71.5% of frame height.

## Shot script anatomy (see templates/shot_template.py)
```python
core.new_scene(); core.setup_render(...)            # EEVEE, motion blur, overscan
lit = light.apply("golden_day", col, sun=(elev, azim, strength, color, angle))
env.ground(...); trk = env.track(...); env.mesas(...)   # literal location kit (references/environments.md)
c = character.Character("Name", SPEC, ink, camera=rig.cam, pos=..., yaw=...)
c.hold(prop, grips); c.key(frame, ease, **pose); c.express(f, "shock"); c.blink(f); c.add_layer(fn); c.bake(1, N)
fx.sparks / impact_star / dust / glint (...)        # cartoon physics accents
rig.path([...]); rig.u / target / roll / lens / offset .key(...); rig.impact(f); rig.handheld(); rig.bake(1, N)
core.setup_post(**lit["post"])                      # haze (mist) -> bloom -> lens -> vignette -> grade
```

## Hard-won engine rules (Blender 5.3)
- `bmesh.ops.create_grid(calc_uvs=True)` only does anything if a UV layer already exists. Without one, billboards are invisible. Fixed in `geo.plane`.
- In 5.x, Python `keyframe_insert` ignores the interpolation preference. Call `core.set_interp(id, path, "CONSTANT")` for anything that must switch: expressions, FX pops, the shutter.
- Mist depth must exceed the farthest geometry. Anything at mist=1 is treated as sky and gets no haze.
- An alpha billboard must cover the **whole shutter** on an impact frame: key it half a frame early.
- Rubber-hose limbs: `bend_curve` stretches (slack 1.12) and caps the bow at 0.42× the chord, so there are no loops. Pose hands within reach and **in front of** the torso.
- Twist sign: a character faces −Y and their right is −X. A backswing to their right is a **negative** twist.
- **Interior rooms:** always use `env.room(...)` (ceiling slab + side walls + baseboards + framed windows — never let open sky peek over or beside interior walls) and `env.floor_tiles(..., style="tile"|"wood")` (grout/plank seams + tonal wear + bump — never a plain flat floor).
- **World density & plot pacing:** dress all 3 depth layers (foreground props/foliage, detailed multi-part midground structures like `env.stone_well`/`env.farmhouse`/`env.windmill`, layered horizon) and break 45–60 s stories into **5–7 distinct visual shots / setups** (never linger >15 s in one static setting).
- More in `references/engine-api.md`.

## Honest limits (tell the user)
- **New locations** each need a procedural kit or CC0 assets: Kenney, Quaternius, Poly Haven. Expect roughly 0.5–1 day per new location type, and dense architecture takes longer.
- **Acting** is keyed procedural pose-to-pose. Subtle, nuanced performance and lip-sync take the most effort.
- **Simulations** (water, cloth, smoke) are stylised approximations.
- **Render time** on the iGPU is about 5 s per final frame for a scene like the sample (measured: 90 frames in 489 s). 60 s of video (1800 frames) is therefore about 2.5–3 h per full render pass, and longer for denser scenes. Half-resolution look-dev frames take 3–8 s each once the scene is built.

## References
- `references/style-dna.md`: frame-by-frame findings and measured palette.
- `references/camera-grammar.md`: measured camera numbers and move recipes.
- `references/lighting.md`: presets, measured colours, haze.
- `references/characters.md`: construction, proportions, identity and uniqueness, acting.
- `references/environments.md`: location kits and how to build a new literal location.
- `references/captions-audio.md`: captions, narration, SFX, mix and loudness.
- `references/qa-checklist.md`: automated gates and the manual look checklist.
- `references/engine-api.md`: toonkit and post API, plus Blender 5.3 gotchas.
- Sample episode: `C:\Users\sarve\bible\episodes\golden-spike-sample\` (cast.py, shot01.py, post01.py, lookdev/).
