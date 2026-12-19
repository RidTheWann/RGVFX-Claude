# Roblox Limits and Property Semantics

Stage 2–5 reference. These limits are law, not suggestions: a spec that breaks one cannot be built. The numbers live in `rgvfx_rules.ROBLOX`; `check_spec.py` enforces the ones marked with a checker rule.

## Hard limits

| Limit | Value | Checker rule |
|---|---|---|
| Flipbook playback | ≤ 30 fps (`FlipbookFramerate`) | R05 |
| OneShot flipbook | Plays all frames once over the particle Lifetime, so `frames / Lifetime.min` ≤ 30 | R07 |
| Flipbook layouts | Grid2x2, Grid4x4, Grid8x8 (spec `grid`: `2x2`, `4x4`, `8x8`; `1x1` = plain sprite) | S01 |
| Texture size | ≤ 1024 px per side, power of two, exact multiple of the grid | R04 |
| Frames | ≤ grid cells (4, 16, 64) | R04 |
| Particle and Trail `Lifetime` | ≤ 20 s | R02 |
| `Rate` per emitter | ≤ 400/s on desktop | R03 (error) |
| Aggregate `Rate` on mobile | ≤ 100/s across the effect | R03 (warning) |
| NumberSequence / ColorSequence | ≤ 20 keypoints, first time 0, last time 1, strictly ascending | R01 |
| Additive blend | `LightEmission = 1` (0 = normal alpha blend) | R06 |
| Texture reference | The **image** asset ID, not the decal ID | – |
| Distortion / refraction | Not available on particles in live games (warp and alpha erosion are a Studio beta, not publishable); never promise heat haze | – |

## What Roblox cannot do, and the substitute

| Wanted | Substitute |
|---|---|
| Heat haze, shockwave refraction | Faint additive shimmer ring or soft alpha ring |
| Per-particle lighting of the world | A PointLight layer (T3+) |
| Soft particles (depth fade) | Raise the emitter; `ZOffset`; ground decals for floor elements |
| Bloom control per effect | `Brightness` > 1 on the core with `LightInfluence = 0` |
| More than 30 fps flipbooks | Fewer frames, longer holds |
| Mesh particles | `blender_mesh` MeshPart, pose to pose (`recipes.md`) |

## ParticleEmitter properties

| Property | Meaning | Typical values |
|---|---|---|
| `Rate` | Particles per second while enabled | One-shots: 0 and use `emit_count`. Loops: 4–40 per layer |
| `emit_count` (spec field) | Particles fired once by `Emit(n)` | Core/arc/star 1 · ring 1 · sparks 8–20 · embers 6–12 · smoke 3–6 |
| `Lifetime` | `[min, max]` seconds | Flash 0.05–0.1 · core 0.15–0.3 · sparks 0.15–0.5 · smoke 0.3–2 |
| `Speed` | `[min, max]` studs/s | Static sprite 0 (Size does the motion) · embers 2–5 · floaty sparks 14–30 · shoot-and-stop sparks 40–120 · debris 20–40 |
| `SpreadAngle` | `[x, y]` degrees | Directional 15–40 · omni `[180,180]` |
| `Size` | NumberSequence, studs | Ease curves live here; see `timing.md` |
| `Transparency` | NumberSequence, 0 opaque → 1 invisible | Must end at 1 (checker P01) |
| `Color` | ColorSequence | The element gradient from `elements.md` |
| `Squash` | NumberSequence; positive = taller and narrower | Sparks `[[0,1],[1,0.5]]` |
| `LightEmission` | 0 alpha blend, 1 additive | Core/glow/sparks 1 · smoke/debris 0 |
| `LightInfluence` | How much world light tints it | Energy 0 · smoke 0.3–1 · ambience 0.5–1 |
| `Brightness` | Emission multiplier (only when `LightInfluence = 0`) | Body 1–3 · core 2–5 · flash, star 5–14 (community medians: ring 3, slash 5, spark 6, star 14) |
| `ZOffset` | Studs toward (+) or away (−) from the camera | Core +0.5 · body +0.2 · smoke −0.5 |
| `Orientation` | `FacingCamera`, `FacingCameraWorldUp`, `VelocityParallel`, `VelocityPerpendicular` | Sparks `VelocityParallel` · ground rings `VelocityPerpendicular` |
| `Drag` | Velocity half-life in seconds | Floaty sparks 0.1–0.3 · shoot-and-stop sparks 2–10 (fly out, stop dead) · embers 0.5 |
| `Acceleration` | `[x, y, z]` constant force | Gravity `[0,-30,0]` · buoyancy `[0,3..8,0]` |
| `Rotation`, `RotSpeed` | `[min, max]` degrees, degrees/s | `[0,360]` kills repetition; `[0,0]` for directional shapes |
| `LockedToPart` | Particles move with the parent | Auras, slash arcs, projectile heads |
| `VelocityInheritance` | Fraction of parent velocity inherited | Shed embers 0.3–1 |
| `Shape`, `ShapeStyle`, `ShapeInOut` | `Box`/`Sphere`/`Cylinder`/`Disc`; `Volume`/`Surface`; `Outward`/`Inward`/`InAndOut` | Ring: Disc + Surface + Outward · implosion: Sphere + Inward |
| `FlipbookLayout` | `Grid2x2`, `Grid4x4`, `Grid8x8` | Must match `texture.grid` |
| `FlipbookMode` | `OneShot`, `Loop`, `PingPong`, `Random` | Must match `texture.mode` |
| `FlipbookFramerate` | `[min, max]` fps, ≤ 30; used by Loop and PingPong | 12–24 |
| `FlipbookStartRandom` | Start on a random frame | `true` on loop layers |

Default trap: an emitter created by script has `LightInfluence = 0`, one inserted in Studio has 1. Always set it explicitly.

## Beam, Trail, PointLight

| Class | Key properties | Notes |
|---|---|---|
| Beam | `Width0`, `Width1`, `CurveSize0`, `CurveSize1`, `Segments`, `TextureMode`, `TextureLength`, `TextureSpeed`, `FaceCamera`, `Color`, `Transparency`, `LightEmission`, `ZOffset` | Needs two attachments. Core + sheath = two Beams stacked with `ZOffset`. `TextureSpeed` scrolls the texture |
| Trail | `Lifetime` (seconds, ≤ 20), `MinLength`, `WidthScale`, `TextureMode`, `FaceCamera`, `Color`, `Transparency`, `LightEmission` | Width = distance between its two attachments. Shorter `Lifetime` = shorter trail (0.15–0.4 s) |
| PointLight | `Brightness`, `Range`, `Color` (hex string), `Shadows` | Flash: Brightness 2–4, Range 10–18, `Shadows` false, lit only for the layer's `dur_f` (3–5 f) |

Other classes and textures:

- ParticleEmitter `Size` is the width of the square in studs, not a radius. A head that "equals the collision radius" peaks at `Size` ≈ 2 × radius; a ring that marks an 8-stud radius peaks at 16.
- A PointLight that travels with a projectile: `Brightness` 1–2, `Range` 8–12, `dur_f` = the flight. Only a hit flash uses 2–4.
- `FlipbookStartRandom`: `true` on loop layers with many particles; `false` on a single looping particle.
- `MeshPart` props: `Size` `[x, y, z]`, `Color` (hex), `Material` (enum name, usually `Neon` or `ForceField`), `Transparency`, `Reflectance`, `CastShadow` (false). Mesh file: `roblox.mesh_file` (default `<layer id>.fbx`).
- `CameraShake` takes no props (`"props": {}`); strength is `camera.shake`, and the layer's `start_f` is when it fires.
- Beam and Trail textures are one horizontal strip, not a flipbook: `grid` `1x1`, `frames` 1, source `roblox_native`, drawn to tile left-to-right. Use `TextureMode` `Wrap` with `TextureLength` in studs to repeat it, `Stretch` to span it once; `TextureSpeed` scrolls a Beam.

## Screen, camera and events (T4+)

Camera-role layers have no instance in the world. They do not count toward the tier's layer budget (at most 10 per spec), run on the client only, and never on a loop.

| Class | `props` | Effect |
|---|---|---|
| `ScreenFx` `Kind: impact_frame` | `Style`: `white` (world white, subjects black), `black`, `ink` (the scene's own shapes in pure black and white, subjects black) or `ink_inverse` (the same, polarity flipped, subjects white) | The drawn "impact frame": 1–4 f, on the hit frame. Subjects are the characters the game passes to `Play.play` |
| `ScreenFx` `Kind: flash` | `Color`, `Intensity` 0–1 | Full-screen flash fading over `dur_f` |
| `ScreenFx` `Kind: grade` | `Color` (tint), `Saturation`, `Contrast`, `Brightness` (−1…1), `FadeIn`, `FadeOut` (s) | Tints the whole picture for `dur_f`: the one-colour world of a signature move |
| `ScreenFx` `Kind: fov_punch` | `FovDelta` (±30°) | Field of view jumps and eases back over `dur_f` |
| `ScreenFx` `Kind: overlay` | `Color`, `Transparency` (0 to under 1), `Fps` (1–30, default 15), `FadeOut` (s); needs a `texture` with `bg` `rgba` | A full-screen image in the player's GUI: speed lines (`speed_lines`), an impact burst (`impact_splat`). A sheet plays as a flipbook at `Fps`. Post effects do not touch the GUI, so it stays visible through an impact frame or a grade |
| `CameraShot` | `From`, `LookAt` (required), `To`, `LookAtTo` as `[x, y, z]` studs relative to the effect; `Fov`, `FovTo`; `Ease` `linear` `in` `out` `inout` | One shot of a cutscene. Shots must not overlap; a new shot is a hard cut. Plays only when the game asks for the cutscene, and the camera is handed back afterwards |

Use them like an editor, not like a filter: one impact frame on the one hit that matters, a grade that starts with the charge and ends just after the hit, an FOV punch one or two frames after the impact frame. No more than 3 flashes in any second (patch R17, rule C02); players can switch all of it off.

`events` put gameplay on the same timeline. The effect never deals damage, moves a character or plays a sound; it tells the game when: `hit` = apply damage now (always one at the start of `impact` for an effect with a hitbox), `anim` = start this animation, `sound` = play this sound, `custom` = anything else. `note` says what the game should do.

An overlay of 4 f or less counts as a flash; screen effects that start on the same frame count once. Pair speed lines with the impact frame on the hit frame: the world goes flat, the lines and the silhouette carry the drawing.

Not available: true motion blur, radial blur, distortion, inverted colours (except `ink_inverse`), and character animation itself (the game owns the rig and its animations).

## Blend choice

| Layer content | `blend` | `LightEmission` | Texture `bg` |
|---|---|---|---|
| Light: core, glow, sparks, energy rings | `additive` | 1 | `black` (RGB on black, no alpha needed) |
| Matter: smoke, dust, debris, leaves, shards | `alpha` | 0 | `rgba` (straight alpha) |
| Dark magic body | `alpha` | 0 | `rgba`, plus a thin additive rim layer |

Additive layers cannot darken the frame, so anything that must look dark is alpha-blended. Additive disappears against bright sky or snow; give additive effects a dark alpha backing: a layer with role `glow`, blend `alpha`, `LightEmission` 0, coloured `palette.smoke` or, when that is null, `palette.edge` (patch R04).

## Performance

| Rule | Reason |
|---|---|
| Design the mobile-safe version first; devices default to `["desktop","mobile"]` | Mobile caps particles and may disable flipbooks under memory pressure |
| On mobile a flipbook may show a single frame | Frame 0 (or the strongest frame) must read on its own |
| Keep aggregate `Rate` ≤ 100/s on mobile, never above 400/s per emitter | Roblox guidance for particle rate |
| Prefer few, small, short-lived particles | Large overlapping transparent quads cause overdraw |
| Pre-author sequences; do not tween emitter properties every frame | Emitter property changes are expensive |
| One grayscale sheet tinted per use | Each unique texture loads separately; 1024² = 4× the memory of 512² |
| ≤ 20 keypoints is a cap, not a target | 3–5 keypoints cover almost every curve |

## Common failures

| Symptom | Cause | Fix |
|---|---|---|
| Texture blank or grey | Decal ID used in a script | Use the image asset ID |
| Particles dark at night | `LightInfluence = 1` | Set 0 for energy layers |
| Burst never appears | Rig destroyed right after `Emit`, or not yet in the workspace | Parent first; clean up after the longest Lifetime |
| Whole sheet shows as one sprite | `FlipbookLayout` unset, or size not a multiple of the grid | Set the layout; use 512 or 1024 sheets |
| Sphere/Cylinder emission wrong | Emitter parented to an Attachment | Parent shaped emitters to a Part |
| Beam or Trail invisible edge-on | Flat ribbon | `FaceCamera = true` |
| Effect trails behind the character | World-space particles | `LockedToPart` or `VelocityInheritance` |

## What the user must do by hand

Textures become usable only after the user uploads them and gives back the image IDs. Until then the build uses a placeholder image and marks the layer as needing a texture. The spec names files (`texture.file`), never asset IDs.
