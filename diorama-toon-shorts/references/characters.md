# Characters (toonkit.character + faces + hats)

## Construction (matches the reference crops)

**Hierarchy:**
- `root` (position and yaw) → `hips` (squash, lean, tilt, twist).
- `hips` → `torso`, a superellipsoid bean with the costume painted on by cylindrical projection.
- `hips` → `neck` (nod, roll, turn) → `head`: a white sphere with layers for hair and one face per expression.
- `head` → `hat_pivot` (lift and tilt for hat pops) → glossy toon hat parts.

**Outlines:** inverted-hull shells. The head uses 0.017; the torso and hat use 0.8–0.85× that.

**Limbs:** 16/17-point poly-curves re-shaped every frame by `bend_curve`, a rubber-hose quadratic.
- Arms stretch with slack 1.12, and their bow is capped at 0.42× the chord.
- Legs use slack 1.0.
- Hands are dots by default. Feet are L-shaped.

**Shading:**
- Toon materials are emission-based: Diffuse → Shader-to-RGB → constant ramp, so the palette stays exact while
  cast shadows still land.
- The head's shadow is only `#E4E1E6`: a faint crescent, never a band.
- The gloss highlight (hats, gold) comes from Glossy → Shader-to-RGB. It depends on the environment's brightness,
  so look-dev it under the shot's own light (the cast sheet does).

## Proportions (spec defaults; heights in metres, the head radius R is the unit)
| Field | Default | Rule |
|---|---|---|
| head_r | 0.27 | head about 1.0–1.1× torso height; 1.25× torso width |
| torso_w / torso_d / torso_h | 0.44 / 0.36 / 0.54 | bean; `squareness` 2.6, `bottom_bulge` 0.10, `top_shrink` 0.06 |
| leg_len | 0.46 | 0.8–1.0× torso height |
| arm_len | 0.50 | 0.75–0.9× torso height (rubber hose stretches if needed) |
| limb_r | 0.0175 | about 0.065× head diameter (measured); thinner reads as "stick figure", not the style |
| hand_r | 0.031 | dot hand |
| outline | 0.017 | about 3% of head diameter |

## Identity: every character differs in at least 2 of 4 slots, plus silhouette and motion
1. **Headgear:** `hats.build` kinds are stovepipe, top_hat, bowler, engineer_cap, flat_cap,
   conductor_cap, hard_hat, cowboy. Colours: `hat_colors={"main": ..., "band": ...}`. The engineer cap uses
   stripes. This is the strongest silhouette cue.
2. **Costume colour and kind:** `costume` is frock_coat, overalls, vest_shirt or waistcoat, with
   `palette={"main", "lapel", "shirt", "tie", "buttons", ...}`. Use one dominant saturated hue per character
   and never repeat a hue within a cast (the sheet's dE check enforces this).
3. **Hero prop:** built in `cast.py` with an empty at the grip end and the handle along +Z, then held with
   `c.hold(obj, {"L": (x,y,z), "R": (x,y,z)})`. For a right-handed tool: left hand low, right hand high.
4. **Expression range:** the `expressions` tuple lists the faces to build. Options are proud/smug, neutral,
   blink, strain, shock, happy, angry, worried, skeptical. Always include `blink`.
   `face_opts` takes `look` (pupil offset), `ex`/`ey`/`my` (feature placement), `stache` (True or "walrus"),
   `stache_color` and `specs`.
- **Hair:** `hair` is tufts, muttonchops, ring or bob, with `hair_color`. It is a flat painted patch with a jagged
  edge.
- **Silhouette and motion personality:** posture (default lean and nod), tempo (snappy versus floaty
  eases), and signature moves (the pompous boss leans back with big wind-ups; a nervous clerk makes small fast
  fidgets and blinks more).

Gate 2 runs `engine/castsheet.py`. Pairs with silhouette IoU ≥ 0.80 **and** costume dE ≤ 25 get flagged:
change the hat or the costume hue.

## Acting toolkit (pose-to-pose, baked per frame)
- `c.key(frame, ease, **pose)` eases into the key. Pose fields:
  - pos, yaw, hip_h, lean, tilt, twist, squash, nod, turn, roll
  - hat_lift, hat_tilt
  - handL/R, elbowL/R (bend hints), footL/R, knee
  - sweat, hold, prop_pos, prop_rot
- `c.express(f, name)` switches the face (CONSTANT). `c.blink(f, length=3)`.
- `c.add_layer(lambda f, p: ...)` adds procedural layers on top of the keys: breathing
  (`squash += 0.012*sin(f*0.21)`), impact vibration (`anim.vibrate(f, f0, f1, amp)` on `body_x`), and fidgets
  (`anim.fbm`).
- **Timing grammar (30 fps):**
  - Anticipation: 6–14 frames (crouch with squash 0.93, lean back, twist away). Hold 3–6 frames at the extreme.
  - Action: 4–6 frames with an "in" ease, ending hard on the contact frame.
  - Impact: squash 0.90, camera impact, FX, then vibrate for 8–11 frames.
  - Settle: 8–12 frames with an "out" or "back" ease.
  - Blink every 0.5–2.3 s, or on cue changes. Switch the face on the contact frame or one frame after it.
- **Reach rules:** the shoulder is at about (±0.43·torso_w, 0, leg_len + 0.62·torso_h). Keep the hands within
  arm_len × 1.25 of it, and in front of the torso (y < −torso_d/2) whenever an arm crosses the body.

## Adding a new face, hat or costume
- **Faces:** add a branch in `faces.draw_expression` built from the pen primitives (eyes_*, brows, mouth_*,
  extras). Units are head-radius (±1); the texture is 2048² front-projected.
- **Hats:** add a branch in `hats.build` from `geo` primitives (cylinder, brim, box, sphere) with `mat.toon(...,
  spec=…)` and outlines.
- **Costumes:** add a branch in `faces.draw_costume` on the cylindrical 2048x1024 canvas. u=0.5 is the front;
  v runs from the bottom to the top of the torso.
- The painted-texture cache invalidates automatically when faces.py or paint.py changes.
