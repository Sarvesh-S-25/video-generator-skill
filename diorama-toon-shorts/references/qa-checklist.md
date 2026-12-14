# QA: automated gates + look checklist

## Automated (`python -I engine/post/qa.py final.mp4 [reference.mp4]`, exit code 1 on failure)
| Gate | Threshold | Why |
|---|---|---|
| resolution / fps | 1080x1920 @ 30 | Shorts spec, matches the reference |
| black frames | 0 | render or encode failure |
| longest still run | ≤ 11 frames | the reference camera never parks; frozen spans read as broken |
| moving frames | ≥ 70% (reference 98% on this metric) | continuous-camera style |
| loudness | −15…−13 LUFS integrated | YouTube normalisation |
| true peak | ≤ −1 dBTP | no clipping after AAC |

The cast sheet (`castsheet.py`) runs the uniqueness gate: silhouette IoU < 0.80 or colour dE > 25 for every pair.

## Look checklist (compare tiled key frames against reference frames)
- [ ] Sky is pale and hazy: top luma 150–200, saturation ≤ 0.5, wisps, no clipped blue.
- [ ] Shadows lean purple-blue, not grey or black. Distant terrain is lavender through the haze.
- [ ] Every character casts a visible shadow, and no feet float above the ground.
- [ ] Heads are flat white with a faint crescent; faces are crisp and compact; outlines are unbroken.
- [ ] Limbs are thick rubber hose: no loops, no ruler-straight arms, and no arm across the face unless intended.
- [ ] The hero is 35–45% of frame height in mids and inside the safe zone. No face is under the caption band
  (64–80%) or the bottom 20% UI.
- [ ] Ground detail is fine-grained, with nothing chunky in the foreground (stones about 1/5 of a tie width).
- [ ] Impact frames: starburst covers the whole shutter, sparks visible, camera shake decays in about 7 frames,
  hit readable (short shutter).
- [ ] Every beat changes the picture within about 2 s. The camera moves in every shot.
- [ ] Captions sit on word boundaries, one word at a time, and clear during impact beats.
- [ ] Location reads as its real place: name its 5 defining elements and find them in the frame.
- [ ] **Interior rooms are fully enclosed** (ceiling slab, left/right return walls, baseboards, crown trim): open sky is NEVER visible over the top edge or sides of an interior wall (only through framed windows).
- [ ] **Interior floors have tactile detail** (recessed grout seams + tonal wear/bump on tiles, plank seams + grain on wood, plus rugs/baseboards via `env.floor_tiles`) — never a plain flat plane or bare 2-color checker.
- [ ] **3-layer background density & multi-part craft:** foreground framing props, detailed multi-part midground architecture (`env.stone_well`, `env.farmhouse`, `env.windmill`, framed windows/doors), and layered distant horizon — reject any frame with bare ground or single-primitive props.
- [ ] **Plot & shot variety:** a 45–60 s story has **5–7 distinct visual shots / setups** (never stuck in one location or angle for >15 s).
- [ ] No garbled text; all 3D text is spelled correctly.

## Look-dev loop
Run up to 3 rounds; gains plateau after that.
1. Render 4–8 key frames at half resolution: `--frames` plus `--scale 0.5 --samples 16`. With warm shader
   and texture caches, one build renders all of them in about 30–60 s (measured: 4 frames in 28 s, 8 frames
   in 46 s). The first run after an engine change takes about 2–2.5 min because shaders recompile.
2. Tile them next to reference frames, and sample regions (sky top, mid, horizon, shade, ground) for mean hex,
   saturation and luma.
3. Fix the biggest measured gap first (palette, then framing, then pose, then details) and re-render.
4. To isolate an artefact, use `--variants nomb,nodof`, which re-renders the same frame without motion blur
   or depth of field.
