# Style DNA: Ricks Clips "Why Perfect Railroads Don't Work" (7xS87iActkU)

Source: 65 s, 1080x1920, 30 fps, VP9. Analysed with 1 fps contact sheets, full-resolution character crops, a
per-frame camera curve (`reference/7xS87iActkU/analysis/camera_curve.csv`) and region colour sampling
(`analysis/cmp/`). Treat everything below as measured unless it is marked *observed*.

## Structure and pacing
- **Hard cuts: only 4** (3.73 s, 44.03 s, 57.73 s, 64.23 s), plus one cross-dissolve ("Meanwhile," at 48 s).
  The camera does the editing: continuous swoops, push-ins, whip-pans with motion smear, and macro inserts.
- The camera moves on **88% of usable frames**. Smear events (whips or fast moves, sharpness below 45% of the median) are
  about 7% of frames; most last 2–4 frames.
- Narration runs continuously at about 3.5–4 words/s. Every beat has a visual change within about 2 s.
- The climax and payoff move to sunset light (pink/orange sky, purple shadows).

## World
- **Diorama realism:** real 3D geometry, soft GI, contact shadows, shallow DOF on close shots, and a miniature
  feel from the wide lens plus haze. Nothing is flat 2D except the faces and costume details on the characters.
- **Sky (measured):** pale and hazy, never deep saturated blue.
  - Top of frame: #C6C7DC (saturation 0.10, luma 200).
  - Mid: #BFCCED. Toward the horizon: #7DAAE3 (saturation 0.45).
  - Another shot: top #648ACF, mid #6AA2E6.
  - Wispy cirrus streaks, no cartoon cumulus puffs. → `light.PRESETS["golden_day"]` plus sky wisps.
- **Shadow and ambient colour:** purple-blue. Canyon wall in shade #5A5186, shade on sand #4E508E. → ambient
  fill #8E8DEA mixed 55% into world lighting.
- **Canyon:** layered strata in orange #E8743A, red-orange #D9502A, light #F09A50 and deep red #B83A22, with soft
  warped bands. Distant walls go lavender and pink through the haze. → `mat.strata_rock` plus mist haze.
- **Track:**
  - Ballast is small mixed stones (mean #7C5D60, high variance): dark blue-grey, maroon, red-brown, pale pink.
    Each stone is about 1/5 of a tie width.
  - Ties are weathered grey-brown wood (#58485B in shade) with chalk numbers on some.
  - Rails are polished silver with bright specular highlights.
  → `env.track` (Voronoi gravel bed plus 3D pebble scatter near camera).
- **Props:** chunky, bevelled, saturated, outlined only when held by characters, for example a green toolbox with a
  calendar, gold-topped canes and pocket watches.
- **Physics accents (observed):** rails glow with emissive heat (magenta → orange → yellow), with sparks, smoke puffs and
  a steam-cloud explosion. Use emissive colour ON the object, never a 2D overlay.

## Characters (full-resolution crops: analysis/chars_a.jpg, chars_b.jpg)
- **Head:**
  - Flat white sphere with a thick near-black outline (about 3% of head diameter).
  - Only a faint grey crescent on the shadow side; never a strong cel band across the face.
  - May turn fully purple when angry, with steam puffs.
- **Face (2D, compact):** features sit within ±0.45R horizontally.
  - Eyes are small black ovals with a heavy half-lid line (smug), or googly circles for shock.
  - Brows are short, thick and angled.
  - The mouth is small: a smirk, frown, gritted-teeth grid, or an O with a tongue.
  - Extras: sweat drop, steam, blush, mustache, round glasses.
  - No nose, no ears.
- **Hair:** a flat painted patch with a jagged edge on the side or back of the head (grey with hatching, or brown).
- **Hats:** glossy 3D toon objects with an outline and drawn band lines. Examples: bowler (dark grey-black), striped
  engineer cap (blue/white), top hat, conductor cap.
- **Torso:** a bean or pill shape, about head height. One strong costume colour carries drawn details: buttons,
  a beaded gold watch chain, lapels, a bandana, suspenders, a bow tie, and a dotted fabric pattern.
- **Limbs:** thick black tubes (about 0.065× head diameter) bent like rubber hose, with dot or mitten hands and
  L-shaped feet. Legs are short; characters stand about 2 heads tall plus the hat.
- **Uniqueness:** each character differs in at least two of: hat silhouette, costume colour, hero prop,
  default expression, and posture. Examples: smug bowler-and-mustard-vest guy, teal-jacket engineer with a striped
  cap, purple angry face.

## Lighting
- **Default:** bright, slightly hazy afternoon sun from the front-side. Shadows are short to medium and violet. The
  bloom is soft and the overall exposure high-key.
- **Interiors (train car, station):** warm tungsten key with cool fill.
- **Climax:** sunset pink and orange sky, a long rim, purple shade.

## Captions
- One word at a time, occasionally two short words, keeping the spoken case and punctuation ("purple.").
- Heavy geometric sans (Montserrat Black match). White fill, thick black stroke, soft shadow.
- Centred, with the word centre at about 71–72% of frame height.

## Measured palette cheat-sheet (sRGB)
| Element | Reference | Engine default |
|---|---|---|
| sky zenith/top | #C6C7DC / #648ACF | #7FA2DE (+ white wisps) |
| sky mid | #BFCCED / #6AA2E6 | #A2BFEE |
| horizon | #7DAAE3 | #D3DDF3 + lavender haze |
| shadow fill | #5A5186 | ambient #8E8DEA (55%) |
| ballast mean | #7C5D60 | palette #5B3B3A…#C9A99A |
| ties (shade) | #58485B | #574E49/#6F655E/#8A7F76 |
