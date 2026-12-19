# Texture recipes

## Three apps, one chain

Each app does the part it is best at. Route a layer by what it needs, not by habit.

| App | Its job | Use it for |
|---|---|---|
| Blender | **Draws the shape**: procedural, exact, loops and tiles cleanly | every authored shape below |
| After Effects | **Finishes the drawing**: line boil, broken edges, held drawings, glow; or hand-timed 2D | the one or two hero shapes of an anime or cel effect (`cel_finish`), soft glows (`glow_grade`), hit-stars (`hitspark`) |
| Roblox Studio | **Assembles and times**: emitters, beams, trails, lights, colour, screen effects, camera, events | everything; colour and motion live here, never in the texture |

The full chain for one texture: `source` `ae_flipbook`, `recipe` `cel_finish`, `base` a Blender recipe. Blender renders the frames, After Effects finishes and packs them, Roblox plays the sheet. A layer that does not need the finish stays `blender_flipbook`; a layer a plain sprite can do stays `roblox_native`.

In an anime or cel effect, send the **primary** and at most one more hero shape through After Effects. Supporting layers (rings, cracks, smoke, glints) come straight from Blender: the finish costs a manual render step per texture, and boil on every layer reads as noise. If the user has no After Effects, use `blender_flipbook` for everything and say the hand-drawn finish was left out.

## The recipes

The authored shapes the build can make. A layer whose `source` is `blender_flipbook`, `ae_flipbook` or `ae_texture` names one of these in `texture.recipe`. Every recipe renders grayscale; colour comes from the Roblox `Color` sequence, so one sheet serves any element.

Pick by the shape the layer must show, not by the element name. Never invent a recipe name.

## Blender: animated one-shots

Use `mode` `OneShot`, and set the particle `Lifetime` to the time the animation should take.

| Recipe | Draws | Typical layer | Frames / grid |
|---|---|---|---|
| `slash_arc` | crescent that sweeps in and erodes from the tail | slash primary | 6-16 / 4x4 |
| `shockwave_ring` | thin soft ring that expands and fades | impact ring, AoE edge | 6-16 / 4x4 |
| `ring_toon` | hard-edged ring that expands, then breaks into gaps | anime shockwave, landing ring | 8-16 / 4x4 |
| `star_flash` | four-point star with a core, peak on frame 2 | hit flash | 4 / 2x2 |
| `glint` | sharp four-point twinkle that grows and shrinks | anticipation glint, blade shine | 4-8 / 2x2 or 4x4 |
| `impact_splat` | spiky cel burst that hollows out to flying tips | hit impact, punch, impact-frame accent | 4-8 / 4x4 |
| `erosion_puff` | soft noisy puff that grows and erodes | smoke, dust, fire body | 6-16 / 4x4 |
| `toon_smoke` | hard-edged two-tone puff that erodes | cel smoke, dust kick, cloud | 8-16 / 4x4 |
| `lightning` | jagged bolt with two branches, redrawn every frame, with a blank flicker cell every fourth cell | lightning strike, electric arc | 8-16 / 4x4 |
| `ground_crack` | cracks that spread from the centre | ground decal under a slam | 8-16 / 4x4 |
| `magic_circle` | double ring, hexagram, rune band; draws itself round | telegraph, summon, charge | 16 / 4x4 |

## Blender: loops

Use `mode` `Loop`. The last frame joins the first without a jump.

| Recipe | Draws | Typical layer | Frames / grid |
|---|---|---|---|
| `glow_orb` | soft glow with a gentle pulse | glow, core, light sprite | 1 / 1x1 or 16 / 4x4 |
| `toon_fire` | cel flame, three flat tones | fire aura, torch, burning ground | 16 / 4x4 |
| `aura_loop` | banded energy blob that churns in place | aura body, charge ball | 16 / 4x4 |
| `ripple_loop` | rings travelling outward for ever | lingering field, water, sonar | 16 / 4x4 |

## Blender: stills

One frame, `grid` `1x1`, `frames` 1.

| Recipe | Draws | Use on |
|---|---|---|
| `spark_streak` | thin tapered streak, bright head | sparks, shards, `VelocityParallel` particles |
| `scorch` | ragged burnt patch | ground decal left after the effect |
| `trail_fire` | flame strip, solid head, eroded tail | `Trail`, or a stretched particle |
| `tile_streaks` | energy streaks that tile along U | `Beam` or `Trail` with `TextureMode` `Wrap`; scrolls with `TextureSpeed` |
| `tile_bands` | banded cel energy that tiles along U | `Beam`, `Trail` |
| `tile_caustic` | bright web that tiles along U | water, ice, shield `Beam` |
| `lightning_tile` | jagged bolt that tiles along U | lightning `Beam` |
| `speed_lines` | radial focus lines, empty centre | camera-facing burst behind an impact; 4-8 frames in `Random` mode make the lines flicker |

The four `tile_` and `lightning_tile` textures are the way to get moving energy on a `Beam` or `Trail`: the engine scrolls them, so no flipbook is needed.

## Blender: meshes

A `blender_mesh` layer names one of these in `mesh.recipe`, as a `MeshPart` with `roblox.motion`. Its texture, if any, is one image (`grid` `1x1`) drawn along U, such as `tile_streaks` or `tile_bands`; Roblox does not scroll it, so the motion does the work.

| `mesh.recipe` | Shape (U runs...) | Use for | Main `params` |
|---|---|---|---|
| `slash_arc` | crescent, fat head and thin tail, soft tips (along the swing) | mesh slash, the primary of a T3+ anime slash | `sweep_deg` 160, `radius` 3, `width` 1 |
| `ring` | flat ring (around) | spinning shock ring, halo | `r_in` 0.6, `r_out` 1 |
| `ring_radial` | flat ring (inner to outer) | expanding shockwave | `r_in`, `r_out` |
| `dome` | half sphere (base to top) | shield, nova dome, impact bubble | `radius`, `lat1_deg` 90 |
| `spike` | cone, tip up (base to tip) | ice spike, earth pillar, burst ray | `radius` 0.35, `height` 2 |
| `tornado` | flared, twisted tube (around) | wind spiral, charge vortex | `r_bottom`, `r_top`, `height`, `twist_turns` |
| `helix_ribbon` | ribbon wound up an axis (along it) | aura swirl, rising spiral | `turns` 2, `width` |
| `shard` | low-poly crystal, flat shaded | ice or glass debris | `length`, `sides`, `seed` |

`roblox.motion` is pose A to pose B over the layer's `dur_f`: `scale_from` and `scale_to` (multiples of `Size`), `spin_deg` about the mesh's up axis, `fade_out` (the last part of the life that fades, 0-1) and `ease` (`out_cubic` default, `out_quint`, `linear`). A Roblox slash typically grows 2-3x while spinning 100-180° in 0.1-0.25 s, eased out; a shock ring grows 2x and fades over its second half.

## After Effects

| Recipe | Does | `texture.base` |
|---|---|---|
| `cel_finish` | hand-drawn finish on a Blender shape: line boil and rough edges that change on every held drawing, playback on twos, glow on additive sheets | **required**: any Blender recipe (`lightning`, `impact_splat`, `slash_arc`, `ring_toon`, `toon_fire`...) |
| `glow_grade` | soft two-pass glow on a Blender shape | optional, default `glow_orb` |
| `hitspark` | draws its own star with streaks (hand-timed hit flash) | none |
| `sheet_comp` | packs a comp the user made by hand into a sheet; draws nothing itself | none |

Do not put `cel_finish` on tiling textures or on `speed_lines` (the displacement breaks the wrap and the cell edge), or on soft shapes (`glow_orb`, `erosion_puff`), where there is no line to boil.

## Rules for cel recipes

`ring_toon`, `toon_smoke`, `toon_fire`, `impact_splat`, `glint`, `magic_circle`, `lightning`, `speed_lines`, `ground_crack` and `tile_bands` have hard edges. They read as hand-drawn only when:

- **Cells are big enough.** `magic_circle`, `speed_lines` and `impact_splat` need cells of 256 px or more (a 4x4 sheet at 1024 px). Smaller cells alias.
- **Playback is stepped where the shape settles.** Fire loops, smoke and dust resolve, sparkles and splashes: `FlipbookFramerate` 12 to 15, or a `Lifetime` that shows each frame for about two game frames. A settling cel shape that changes every frame looks like a filter, not a drawing.
- **Violence plays on every frame.** Lightning, the push of a blast, hits and flashes: 24 to 30 fps. A lightning sheet keeps one or two empty cells; they are the flicker, not waste.
- **The hit changes polarity, not just brightness.** An impact frame inverts or drops to black and white for 1-2 f; hold it 3-6 f only for a finisher. Never loop a flash pair faster than three a second.
- **Tones stay flat.** Use two or three colour stops with short transitions, not a long gradient. The lightest tone sits at the core or leading edge, the body takes the mid tone, the thin trailing parts the darkest. Glow is a separate pass (`glow_grade`, or a soft additive layer under the shape), never painted into the cel sheet.
- **They are not stacked.** One cel shape per moment. Two overlapping hard-edged sprites turn into noise.

Mixing is fine and usually right: a cel primary (`ring_toon`, `impact_splat`) over soft support (`glow_orb`, `erosion_puff`).

## When no recipe fits

Pick the closest one, say so under "What I assumed", and name that file as the one to replace with hand-made art. Shapes still missing: feathers, petals, chains, weapon silhouettes, characters, text.
