# Environments: literal locations as stylised 3D dioramas (toonkit.env)

Rule: a lab must look like a lab. Every location is built for its real setting in real 3D, with real light and
shadow. 2D backdrops and parchment maps are banned. A map must be a 3D tabletop relief.

## Kit available now
| Function | Builds |
|---|---|
| `env.ground(col, material=mat.sand(...))` | 1.4 km ground plane |
| `env.track(col, y0, y1, gauge, scatter_from, scatter_to, pebble_density, special_ties)` | Voronoi gravel bed and 3D pebble scatter (only near the camera), grey ties, tie plates, silver I-beam rails. Returns tie_top, rail_top, ties |
| `env.mesas(col, specs=[(x,y,r,h),...])` | layered strata buttes (`mat.strata_rock`) for distant horizons |
| `env.boulders`, `env.scrub` | faceted rocks; sagebrush scatter |
| `env.telegraph(col, x)` | poles, crossarms, insulators, sagging wires |
| `env.banner(col, text, center, width, height, font_path)` | poles plus waved cloth plus real 3D text |
| `env.room(col, center, width, depth, height, wall_mat, ceiling_mat, trim_mat, windows)` | fully enclosed 3D interior room shell (back wall, left/right side walls, ceiling slab, baseboards, crown molding, framed window cutouts) |
| `env.floor_tiles(col, center, width, depth, style="tile"\|"wood", ...)` | rich procedural interior floor with real grout/plank seams, per-tile wear/grain noise, and bump depth (fast on iGPU) |
| `env.stone_well(col, ink, pos, dry)` | multi-part cobblestone 3D well (individual stacked bevelled stones, timber posts, winch crank, pitched shingled roof) |
| `env.farmhouse(col, ink, pos, yaw, scale)` | detailed 3D mid-ground farmhouse/barn with pitched roof, chimney, porch posts, framed glowing windows & door |
| `env.windmill(col, ink, pos, height, f0, f1)` | tall timber-framed farm windmill with animated spinning slatted blades for living background depth |
| `env.scatter_foliage(col, area, avoid_box, n, kind)` | 3D foreground/midground grass tufts, bushes, dry scrub & small rocks so ground is never bare |
| `env.clouds(col)` | metaball cumulus. **Not** the reference look; prefer the sky wisps |
| `env.scatter(target, source_col, density, scale, seed, ...)` | Geometry-Nodes instancer with a per-instance colour attribute |

Materials (`toonkit.mat`): sand, wood (grain axis, distortion), metal, principled, strata_rock, pebble,
gravel, toon, ink, flat, textured_flat, sky_world.

## Building a new literal location (half a day to a day per new type)
1. **Research.** Get 3–5 real photos or period references of the place. List its 5–8 defining elements, for
   example a station: platform edge, canopy columns, ticket window, clock, benches, signage, lamps. Literal
   accuracy comes from the elements; stylisation comes from the shapes and materials.
2. **Block out.** Use `geo` primitives (box with bevel, cylinder, prism_along_y, brim, rock) at true scale. The
   characters are about 2 m tall with the hat. Use chunky bevels, slightly oversized props, no thin details
   under 2 cm.
3. **Material pass.**
   - Use procedural stylised PBR: wood grain, strata, gravel, sand, painted metal.
   - Use one dominant hue per surface, low noise contrast and roughness 0.6–0.9.
   - Glossy accents go only on metal, glass and gold.
4. **Scatter** small debris only where the camera passes within about 15 m; beyond that, a texture carries it.
5. **Assets.** CC0 kits are acceptable when the shapes are stylised and the shading is converted to this look:
   - Kenney (Train Kit, City Kit, Furniture), Quaternius (nature and buildings), Poly Haven (HDRIs for lighting
     only, textures).
   - Import `.glb` with `bpy.ops.import_scene.gltf`.
   - Re-assign materials to `mat.toon`/`mat.principled` with the episode palette, and add `geo.outline` to hero props.
6. **Light** it with a preset (`references/lighting.md`) and look-dev against the reference numbers.

## Interior rooms & 3-layer world density (mandatory rules)
- **Never show open sky over or beside interior walls.** Every indoor scene (kitchen, bedroom, office, clinic, grocery store, lab) MUST use `env.room(...)` or build a **ceiling slab + left/right return walls + baseboards + crown molding**. Open sky may ONLY appear through a real framed window cutout (`windows=[(wx, wz, ww, wh), ...]`). Set `ceil.visible_shadow = False` so the golden daylight preset still lights the room cleanly without dark cave shadows.
- **Never use a plain flat untextured floor or bare 2-color checker plane.** Every interior floor MUST use `env.floor_tiles(..., style="tile"|"wood")` (recessed grout or staggered plank seams + noise wear/grain + bump depth) and layer grounding elements (area rugs, baseboards, thresholds, floor props) so the floor reads as tactile and lived-in.
- **3-Layer World Density (never bare or primitive!):** Every shot (exterior or interior) MUST be dressed across **all 3 depth planes**:
  1. *Foreground:* framing props (crates, tools, wheelbarrows, rocks/pebbles, grass tufts via `env.scatter_foliage`, rugs, tabletop props).
  2. *Midground:* multi-part 3D hero structures (never bare single-cylinder wells or single-box buildings — use `env.stone_well`, `env.farmhouse`, `env.windmill`, framed windows, bevelled furniture, living moving background props).
  3. *Background:* layered distant architecture, hills/mesas, fence lines, trees, power poles, and atmospheric haze.
- **Plot & Shot Variety (never linger in 1–2 setups):** A 45–60 s story MUST break into **5–7 distinct visual shots / setups** (never sitting in one static room/shaft for 30–40 s). Every 6–12 seconds should advance the visual story with a fresh angle, location, cutaway, or dramatic close-up.

## Recipes for common settings
- **Station / town:**
  - Boxes with bevels for buildings, plank walls (`wood`, grain along Y), and a tin roof (`metal` rough 0.5).
  - Lamp posts (cylinder plus emissive sphere), a clock (textured_flat face plus 3D rim), and real 3D sign text.
- **Train interior:**
  - The interior_warm preset with practical lamps, wood panels, and brass rails (`metal` "#C8A24A").
  - Windows with an emissive sky card outside, and seats as bevelled boxes with toon fabric.
- **Lab / workshop:**
  - Benches (wood), glassware (principled transmission 1.0, roughness 0.05), and brass instruments.
  - Glowing liquids use emission, plus volumetric dust (a world volume scatter of 0.002).
- **Harbour:**
  - Water is a plane with a principled IOR of 1.33, roughness 0.08, and a wave-texture bump.
  - Timber docks are box planks. Rope is `polyline_curve`.
- **Battlefield / field:**
  - Ground with noise displacement, grass as scatter of thin cones, smoke as `fx.dust` puffs, and the noon_harsh
    preset.
- **Bridge / canyon (reference):** strata walls, steel truss built from prism_along_y I-beams, deep haze.

## Performance (Arc 140T iGPU, EEVEE)
- About 150k instanced pebbles (icosphere subdivision 1) plus 1.5k objects renders 1080x1920 at 24 samples in about 5 s per
  frame.
- Keep scatter inside the camera's path corridor. Use `pebble_source(subdiv=1)` for gravel.
- The first frame of a run includes shader compilation (10–25 s).
