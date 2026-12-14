# Camera grammar (measured on the reference; recipes for `toonkit.camera.CameraRig`)

## Numbers (from camera_curve.csv, 1731 usable frames, cuts excluded)
| Metric | Median | p75 | p90 | p95 |
|---|---|---|---|---|
| zoom / dolly (%/s of frame scale) | 19 | 54 | 121 | 193 |
| horizontal pan (px/s @1080w) | 18 | 66 | 123 | 163 |
| vertical pan (px/s) | 11 | 35 | 76 | 109 |
| roll (deg/s) | 3.0 | 8.6 | 23 | 34 |

- Moving frames: **88%**. Never hold the camera dead still for 12 or more frames. Even "static" beats get a
  0.6–1%/s drift plus handheld noise (`rig.handheld(0.006, 0.25)`).
- Typical push-in is about 0.6%/frame (19%/s). Punch-ins on key words reach 2–4%/frame for 4–8 frames.
- Whip or smear transitions run 2–4 frames of heavy motion blur with a few degrees of roll. The longest smear
  (an FPV dive) was 3.3 s.
- Roll is part of the style: ±3–9° dutch on reveals and reactions, changing at up to about 25°/s.

## Lens and depth
- Wide by default: 15–18 mm on a 36 mm sensor (portrait fit) for FPV and establishing shots. Use 20–24 mm
  for character mids and close-ups. Use 28–35 mm only for macro prop inserts.
- Keep the camera low and near the action: around character head height (1.0–1.3 m above the ground plane)
  for mids, and 5–30 cm above rails or ground for macro shots.
- Depth of field: f/2.8–4 on mids, f/1.4–2 on macro. Focus is keyed to the speaker's head, or to the prop on
  inserts (`rig.focus`).
- Motion blur: shutter 0.5. Drop to 0.15–0.2 on impact frames so the hit stays readable, and set it with
  `core.set_interp(scene, "motion_blur_shutter", "CONSTANT")`.

## Move recipes (CameraRig: path (Catmull-Rom) + tracks u / target / roll / lens / offset / focus / fstop)
- **FPV swoop (hook or establishing):** the path starts 2–3 m up and 10–14 m back and dives along a leading
  line (rail, street, river) to a near-eye-level framing. Use `u` with an "out" ease over 1–1.5 s, roll from
  −9° to +3° to 0°, and lens 15 → 17 mm.
- **Push-in on a punch word:** `offset` moves 0.5–0.9 m toward the subject over 6–8 frames ("out" ease) while
  `lens` rises +3–5 mm and `roll` adds 3–6°.
- **Impact:** `rig.impact(f, amp=0.016, rot=0.8, decay=7.5, freq=12)`. The shake flips sign every frame and
  dies within about 7 frames. Dip the target toward the hit for 6–10 frames before it.
- **Reveal pan:** the target slides 1–2 m sideways while the path arcs (parallax). Roll ±4°.
- **Whip transition:** the yaw target swings 60–120° in 3–4 frames with shutter 0.8 and full motion blur. Cut
  or change scene in the middle of the smear.
- **Macro insert:** the camera sits 10–30 cm from the prop with lens 28–35 mm at f/1.8, and drifts slowly (about
  1%/s) with a rack focus.
- **Over-the-shoulder two-shot:** the camera sits behind and beside the listener's head (about 0.6 m) at head
  height, with the speaker in focus.

## Framing (9:16)
- Keep faces and key action in the centre safe zone: x between 10% and 90%, y between 12% and 66% of height.
  Captions own the band from 64% to 80%. The Shorts UI covers the bottom 20% and the right 12%.
- A character mid shows the head plus hat at about 35–45% of frame height (reference at 14 s: about 40%).
  A close-up shows the head plus hat at about 45–55%.
- Use leading lines (rails, roads, walls) converging behind the subject, horizon in the upper third.
