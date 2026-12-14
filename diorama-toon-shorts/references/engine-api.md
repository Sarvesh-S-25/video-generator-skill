# Engine API (toonkit runs inside Blender 5.3; post runs in system python)

Run a shot: `blender -b --factory-startup -P shot.py -- [args]`. Scripts insert `engine/` on `sys.path`.
Every hex colour you pass is the sRGB value seen on screen; `mat.lin()` converts it to linear.

## core
- `new_scene()`: factory-empty scene plus world. `collection(name, parent)`, `link(obj, col)`.
- `setup_render(w, h, fps, start, end, samples, motion_blur, shutter, mb_steps, view_transform="Standard")`:
  EEVEE with raytracing, fast GI, soft shadows, overscan, PNG output.
- `setup_post(bloom, bloom_threshold, bloom_size, distortion, dispersion, vignette, saturation, contrast,
  brightness, haze_color, haze, mist_start, mist_depth, mist_falloff)`: compositor node group.
- `render_still(path, frame)`, `render_frames(pattern, start, end)`, `gpu_info()`.
- `fcurves(id)` (handles 5.x slotted actions), `set_interp(id, path_contains, "CONSTANT")`.

## geo (bmesh-built, no operators)
- Primitives: `empty`, `sphere`, `superellipsoid` (bean torso), `cylinder`, `box` (bevel, origin), `torus`,
  `brim` (hat brims: curl, front_dip, oval), `rock` (faceted butte), `plane` (with UVs), `prism_along_y`
  (extruded profiles: rails, beds, beams).
- Curves: `polyline_curve(name, npts, radius, col, mat)` and `set_polyline(ob, pts, frame)` for rubber-hose
  limbs, ropes and wires.
- Cartoon helpers: `billboard(name, size, col, mat, aspect)` (use a TRACK_TO constraint to the camera),
  `metaball_cloud`.
- Hierarchy and outlines: `parent_keep(child, parent, local)`, and `outline(ob, thickness, ink, col)` (an
  inverted-hull shell that shares the mesh; no shadow, ray-invisible).

## mat
- `toon(name, base, shadow_tint, threshold, spec, spec_rough, spec_threshold, spec_color, layers, emission,
  rim, rim_color)`.
  - Layers: `{"image", "map": "front"|"cyl", "R" | "z0","z1", "factor": float|"key", "key": name}`.
  - Keyed factors are listed in `mat["keys"]`.
- Basic shaders: `ink()`, `flat(name, color)`, `textured_flat(name, img)` (alpha, BLENDED), `principled(...)`,
  `metal(...)`.
- Procedural world materials: `wood(..., grain_axis, scale, distortion, seed)`, `sand`, `strata_rock`,
  `pebble(palette)`, `gravel(palette, scale)`.
- `sky_world(zenith, mid, horizon, ground, sun_dir, glow, glow_amt, light_strength, sun_disc, wisps,
  wisp_color, wisp_scale, wisp_angle, seed, ambient, ambient_mix, backdrop)`.

## paint (numpy SDF painter for faces, costumes, hair, FX sprites)
- `Canvas(w, h)`: pixel coordinates, origin at bottom-left.
  - Distance fields: `sd_circle/ellipse/segment/polyline/polygon/box`.
  - Drawing: `paint(d, color, alpha)`, `paint_outlined`, `stroke(pts, width, color)`.
  - Output: `to_blender(name)`.
- `cached_image(name, key, paint_fn, code_files)` caches to `engine/.cache`. The key includes the painter
  source's mtimes.

## faces / hats / character
- faces:
  - `FacePen` and the pens (eyes_*, brows, mouth_*, mustache, walrus, glasses, blush).
  - `draw_expression(name, size, opts)`, `draw_hair(style, color)`, `draw_costume(kind, palette)`.
- hats: `build(kind, col, ink, R, colors, outline, name)`, which returns the parts.
- character: `Character(name, spec, ink, camera, parent_col, pos, yaw)` with `.key`, `.express`, `.blink`,
  `.hold`, `.add_layer`, `.pose(f)` and `.bake(f0, f1)`. See characters.md.

## anim
- Easings: `linear smooth in out inout sine outexpo inexpo back inback elastic hold snap`.
- `Track(default).key(frame, value, ease)` eases into that key (tuples allowed). `Switch(default).at(frame, state)`.
- Procedural motion: `noise1`, `fbm`, `impact_shake`, `handheld`, `vibrate(f, f0, f1, amp)` (sign flips each
  frame, decays), `pop`.

## camera
- `CameraRig(name, lens, sensor=36, fstop)`.
- `.path([...])`: Catmull-Rom through points.
- Tracks: `u` (path position 0..n-1), `target`, `focus`, `roll`, `lens`, `fstop`, `offset`.
- `.impact(f, amp, rot, decay, freq)`, `.handheld(amp, rot_deg)`, `.bake(f0, f1, fps)`.

## light / env / fx
- light: `apply(preset, col, **override)` (overrides: sun, rim, wisps, ambient, backdrop…), `sun(...)`,
  `sun_dir(elev, azim)`, `PRESETS`.
- env: see environments.md.
- fx:
  - `sparks(col, pos, f0, n, speed, life, color, strength, cone, seed)`, `impact_star(col, cam, pos, f0, size)`.
  - `dust(col, pos, f0, n, ...)`, `glint(col, cam, pos, f0, dur, size)`.

## post (system python)
- `narrate.speak(text, wav, voice, rate)` returns (wav, words). `narrate.offset`, `narrate.attach_punctuation`.
- `audio.Bus(dur).place(sig, at, gain_db, pan)`, then `.fade()` and `.write()`. The generators are listed in
  captions-audio.md.
- `captions.burn(frames_glob, out_dir, words, fps)`.
- `assemble.encode(frames_pattern, wav, mp4, fps)` (two-pass loudnorm), `assemble.loudness(mp4)`.
- `qa.report(mp4, ref)`, and `sheet.py` for cast-sheet tiling plus uniqueness.

## Blender 5.3 gotchas (each one cost a look-dev round)
1. The engine id is `BLENDER_EEVEE`, and `scene.node_tree` is gone. The compositor is
   `scene.compositing_node_group` with a `NodeGroupOutput`. Glare, lens and blur options are input sockets
   (`Type`, `Size` vector, ...). `CompositorNodeMixRGB` and `MapRange` are gone; use `ShaderNodeMix` and
   `ShaderNodeMath` inside compositor trees.
2. `bmesh.ops.create_grid(calc_uvs=True)` needs an existing UV layer (`bm.loops.layers.uv.new()`).
   Otherwise alpha billboards sample one transparent texel and become invisible.
3. Python `keyframe_insert` ignores `preferences.edit.keyframe_new_interpolation_type`. Set interpolation on
   the F-curves (`core.set_interp`). Actions are slotted; use `core.fcurves`.
4. Mist: geometry beyond start+depth gets mist=1, which the haze treats as sky. Make depth exceed the scene.
5. Glossy → Shader-to-RGB highlights read the world brightness. A bright uniform world makes a whole hat
   white. Light sheets with the shot's sky and use `backdrop` for the flat grey.
6. EEVEE DOF uses the focus distance only. Key `rig.focus` on the subject; when the subject moves fast, a
   wrong focus looks like motion blur on one object.
7. Python with `-I` does not see user site-packages; install post dependencies into the main interpreter.
