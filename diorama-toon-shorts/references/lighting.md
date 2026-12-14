# Lighting (toonkit.light)

`light.apply(preset, collection, **override)` builds:
- An art-directed gradient sky with an optional wisp layer.
- The key sun, plus an optional cool rim sun.
- The post settings for `core.setup_post`.

It returns `dict(key, rim, post, sun_dir)`.

## Presets
| Preset | Use | Sky (zenith, mid, horizon) | Sun (elev, azim, strength) | Notes |
|---|---|---|---|---|
| golden_day | default exteriors (reference look) | #7FA2DE #A2BFEE #D3DDF3 | 36°, 215°, 4.2 | wisps 0.9, ambient #8E8DEA 55%, haze 0.8 lavender |
| noon_harsh | deserts, battle, heat | #1446B8 #2F7BE0 #BFDDF7 | 62°, 200°, 4.8 | short hard shadows |
| sunset | climax / payoff | #4B4FA8 #C46FA0 #FFB77A | 9°, 30°, 3.6 | pink glow, violet rim |
| interior_warm | rooms, carriages, labs | dark | 55°, 140°, 1.2 | add practical lights (lamps) |
| night_moon | night | #05091C #0E1A3E #28406E | 35°, 120°, 0.6 | blue rim |

Azimuth is measured from +Y toward +X. Characters face −Y, toward the camera.

## Rules
- **Sun placement:** put the sun at the front side (azimuth about 230–260°, elevation 28–36°). The character
  casts a visible shadow to the side, and the face gets a soft shadow crescent on the far side. A sun behind the
  camera flattens everything, and a sun behind the character hides its shadow.
- **Ambient:** the world's lighting copy is pushed toward the ambient colour, which gives the reference's
  purple-blue shade. Camera rays still see the exact sky colours.
- **Haze:** mist pass with QUADRATIC falloff (the `setup_post` default; the approved sample used it), start 3 m, depth 1300 m. Haze colour is scene-linear,
  for example (0.42, 0.47, 0.86), a periwinkle. Depth must exceed the farthest object, or that object is treated as
  sky and gets no haze.
- **Post:**
  - Bloom 0.3 (threshold 0.95).
  - Vignette 0.25, mild lens distortion.
  - Saturation 1.0. Do not push saturation: the reference is soft, and the clipped-saturation sky was the
    #1 look failure in look-dev.
- **View transform:** `Standard`, so hex colours land exactly. Toon characters are emission-based and keep
  their exact palette while still receiving cast shadows through Shader-to-RGB.

## New preset checklist
1. Sample 3–5 regions from the reference or mood frame: sky top, sky mid, horizon, lit ground, shade. Use
   `scratchpad sample_colors.py` (box fractions to mean hex, saturation, luma).
2. Set the sky stops to those values. Lower sky saturation and raise luma when in doubt.
3. Pick the ambient colour from the measured shade, and the sun colour from the lit ground's hue.
4. Render a key frame, sample the same regions, and iterate until each is within about 10 luma and 0.1
   saturation of the target.
