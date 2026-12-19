# Texture recipes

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
| `lightning` | jagged bolt with two branches, redrawn every two frames | lightning strike, electric arc | 8-16 / 4x4 |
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

## After Effects

| Recipe | Does |
|---|---|
| `hitspark` | draws a star with streaks (hand-timed hit flash) |
| `glow_grade` | adds glow to frames Blender rendered |
| `sheet_comp` | packs an existing comp into a sheet; draws nothing itself |

## Rules for cel recipes

`ring_toon`, `toon_smoke`, `toon_fire`, `impact_splat`, `glint`, `magic_circle`, `lightning`, `speed_lines`, `ground_crack` and `tile_bands` have hard edges. They read as hand-drawn only when:

- **Cells are big enough.** `magic_circle`, `speed_lines` and `impact_splat` need cells of 256 px or more (a 4x4 sheet at 1024 px). Smaller cells alias.
- **Playback is stepped.** Give them `FlipbookFramerate` 12 to 15, or a `Lifetime` that shows each frame for about two game frames. A cel shape that moves on every frame looks like a filter, not a drawing.
- **Tones stay flat.** Use two or three colour stops with short transitions, not a long gradient. Keep the white core, one body colour and one dark accent.
- **They are not stacked.** One cel shape per moment. Two overlapping hard-edged sprites turn into noise.

Mixing is fine and usually right: a cel primary (`ring_toon`, `impact_splat`) over soft support (`glow_orb`, `erosion_puff`).

## When no recipe fits

Pick the closest one, say so under "What I assumed", and name that file as the one to replace with hand-made art. Shapes still missing: feathers, petals, chains, weapon silhouettes, characters, text.
