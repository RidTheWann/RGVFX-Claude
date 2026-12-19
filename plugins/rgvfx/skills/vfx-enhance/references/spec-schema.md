# spec.json Schema

The machine contract between `vfx-enhance` and `vfx-build`. Always English, whatever language the brief is in. Validate with `python scripts/check_spec.py SPEC.json --json` (exit 0 = no errors, 1 = errors, 2 = unreadable file or invalid JSON). Complete, passing specs: `scripts/examples/*.json`.

## Top-level fields

All 19 are required.

| Field | Type | Rule |
|---|---|---|
| `rgvfx_spec` | int | Always `1` |
| `id` | string | `^[a-z0-9_]{3,48}$`, e.g. `fire_slash`; also the folder name `RGVFX/<id>/` |
| `purpose` | string | One sentence: what the player must understand from the effect |
| `branch` | enum | `slash` `projectile` `aoe` `aura` `explosion` `beam` `summon` `heal` `ambience` `ui_screen` `hit_spark` `death_dissolve` |
| `role` | enum | `telegraph` `payoff` `state` `feedback` `ambience` |
| `element` | enum | `fire` `ice` `lightning` `poison` `water` `earth` `wind` `holy` `shadow` `arcane` `nature` `tech` `neutral` |
| `style` | enum | `stylized_toon` `anime` `semi_real` `realistic` `pixel` `low_poly` |
| `tier` | int | 1–5 |
| `loop` | bool | `true` needs a `sustain` phase; `false` needs an `impact` phase |
| `locked_terms` | [string] | The user's own words, verbatim and in their language, one entry per phrase: a noun with its modifiers stays together (`"pedang api"`, `"grenade explosion"`), a number keeps its unit (`"2 seconds"`), a lone scale or style word is its own entry (`"basic"`). Leave out verbs and filler ("make", "please", "buat"). `[]` if none |
| `timing` | object | See below |
| `palette` | object | `core`, `mid`, `edge` as `#RRGGBB`; `smoke` as `#RRGGBB` or `null` (key required) |
| `hitbox` | object | `shape`: non-empty string (`arc`, `sphere`, `cylinder`, `box`, `cone`, `screen`). `size_studs`: one number = **radius** (`sphere`, `cylinder`; the generator builds twice that width); three numbers = bounding box `[width, height, reach]` in studs (`arc`, `box`, `cone`; `cylinder` may use `[radius, height]`); `screen` uses `1`. It is the gameplay hit area, not the size of the glow |
| `camera` | object | `distance`: non-empty string (default `third_person`; also `first_person`, `top_down`, `cinematic`). `shake`: `none` `micro` `light` `medium` `heavy` |
| `layers` | [object] | Non-empty; exactly one has `primary: true` |
| `budget` | object | `devices`: non-empty list from `desktop` `mobile` `console`. `max_emitters`, `max_alive`: non-negative ints (use the tier's values) |
| `patches` | [string] | Patch IDs from `patches.md`: prefix `U`, `B`, `R`, `BL` or `AE` + two digits |
| `assumptions` | [object] | Each `{field, value, reason}`: one per value the user did not state |
| `assumptions[].field` | string | A spec path (`timing.total_f`, `hitbox.size_studs`) or one of the words `revision`, `question`, `range`, `context` (cast rate, copies on screen, screen share, camera) |
| `events` | [object] | Optional. `{name, kind, f, note?}`: a marker the game is told about at frame `f`. `kind`: `hit` `anim` `sound` `custom`. See `roblox-limits.md` |
| `acceptance` | [string] | 3–6 observable checks a reviewer can tick off in Studio |

## timing

```
"timing": {"fps": 30, "total_f": 17,
           "phases": [{"name": "anticipation", "start_f": 0, "end_f": 3}, ...]}
```

| Field | Rule |
|---|---|
| `fps` | Exactly `30` |
| `total_f` | Positive int, frames at 30 fps |
| `phases[].name` | `telegraph` `anticipation` `impact` `sustain` `dissipation`; each name at most once |
| `phases[].start_f`, `end_f` | Ints, `0 ≤ start_f < end_f ≤ total_f` |

## layers[]

All nine keys are required; `texture` may be `null`.

| Field | Type | Rule |
|---|---|---|
| `id` | string | Unique within the spec, e.g. `arc_core` |
| `role` | enum | `core` `body` `glow` `secondary` `smoke` `shockwave` `decal` `light` `camera` `telegraph` `trail` `beam` |
| `primary` | bool | `true` on exactly one layer |
| `start_f` | int ≥ 0 | Frame the layer begins |
| `dur_f` | int ≥ 1 | `start_f + dur_f ≤ total_f`. The layer's whole visible window: from its first particle to its last one gone, so `Lifetime.max × 30 ≤ dur_f` for a burst |
| `blend` | enum | `additive` or `alpha` |
| `source` | enum | `roblox_native` `blender_flipbook` `blender_mesh` `ae_flipbook` `ae_texture` |
| `mesh` | object | Only with `blender_mesh`: `{recipe, params?}`, `recipe` from the mesh table in `recipes.md`, `params` its shape options (`sweep_deg`, `radius`, `height`...) |
| `texture` | object or null | Required (not null) for `blender_flipbook`, `ae_flipbook`, `ae_texture`; `null` for lights and untextured layers |
| `roblox` | object | `class`, `props`, optional `emit_count` |

### texture

| Field | Rule |
|---|---|
| `file` | PNG file name, e.g. `slash_arc_4x4.png`; never an asset ID |
| `grid` | `1x1` `2x2` `4x4` `8x8` |
| `frames` | Int ≥ 1 and ≤ grid cells (1, 4, 16, 64) |
| `size_px` | Int, power of two, ≤ 1024, exact multiple of the grid |
| `bg` | `black` (additive, RGB on black) or `rgba` (straight alpha) |
| `mode` | `OneShot` `Loop` `PingPong` `Random` |
| `recipe` | **Required** when `source` is `blender_flipbook`: one of the Blender recipes in `recipes.md`. **Required** when `source` is `ae_flipbook` or `ae_texture`: `hitspark` `glow_grade` `cel_finish` `sheet_comp`. Omit for `roblox_native` |
| `base` | The Blender recipe an After Effects recipe finishes. **Required** with `cel_finish`, optional with `glow_grade` (default `glow_orb`), not allowed elsewhere |

What each recipe draws, and how the three apps share the work: `recipes.md`.

### roblox

| Field | Rule |
|---|---|
| `motion` | object | `MeshPart` only: `scale_from`, `scale_to` (0-10), `spin_deg` (±1080), `fade_out` (0-1), `ease` (`out_cubic` `out_quint` `linear`) |
| `class` | `ParticleEmitter` `Beam` `Trail` `PointLight` `MeshPart` `CameraShake` `ScreenFx` `CameraShot` (the last three: role `camera`, no layer slot, `texture` null except a `ScreenFx` overlay) |
| `at` | Optional, unshaped `ParticleEmitter` or `PointLight` only: `center` (default), `start` or `end` of the effect's length. Use `start` for a source flare and `end` for an end splash or impact light; with `play(..., {target = ...})` they follow the caster and the target |
| `emit_count` | Optional int ≥ 0: particles fired once at `start_f` (one-shot layers, with `Rate: 0`) |
| `props` | Object of Roblox property name → encoded value |

## Roblox prop encodings

| Roblox type | JSON | Example |
|---|---|---|
| number, bool | as is | `"Rate": 0`, `"LockedToPart": true` |
| NumberRange | `[min, max]` | `"Lifetime": [0.15, 0.26]` |
| NumberSequence | `[[t, value], …]` or `[[t, value, envelope], …]`; a bare number = constant | `"Size": [[0, 4.2], [0.3, 5.4], [1, 5.8]]` |
| ColorSequence | `[[t, "#RRGGBB"], …]` | `"Color": [[0, "#FFF7D6"], [1, "#FF6A13"]]` |
| Color3 | `"#RRGGBB"` | PointLight `"Color": "#FFC23A"` |
| Vector2 | `[x, y]` | `"SpreadAngle": [25, 25]` |
| Vector3 | `[x, y, z]` | `"Acceleration": [0, -30, 0]` |
| Enum | Item name as a string | `"Orientation": "VelocityParallel"`, `"FlipbookLayout": "Grid4x4"` |

Sequences: 2–20 keypoints, first `t` = 0, last `t` = 1, strictly ascending. Checked sequence props: ParticleEmitter `Size`, `Transparency`, `Squash`, `Color`; Beam `Transparency`, `Color`; Trail `Transparency`, `WidthScale`, `Color`. Trail `Lifetime` is a single number. Property meanings and typical values: `roblox-limits.md`.

## Checker rules

`check_spec.py` returns issues `{rule, level, path, message}`. Fix every **error** before showing the result; report every **warning** under "What I assumed".

| Rule | Level | Fires when |
|---|---|---|
| S01 | error | Missing field, wrong type, bad enum, bad hex, bad `id`, invalid patch ID, duplicate layer id or phase name, texture missing for a texture source, missing or wrong `texture.recipe` or `texture.base` |
| S02 | error | Not exactly one primary layer |
| T01 | warning | Duration outside the branch's typical range (a user-stated value is kept) |
| T02 | error | One-shot whose `impact.start_f` is later than 25% of `total_f` |
| T03 | error | A phase or layer ends past `total_f` |
| L01 | error | One-shot without an `impact` phase, or loop without a `sustain` phase |
| B01 | error / warning | More layers than the tier maximum (error); fewer than the minimum (warning) |
| B02 | error | More emitters (ParticleEmitter + Beam + Trail) or PointLights than the tier allows |
| B03 | error | Estimated particles alive above the tier maximum |
| R01 | error | Sequence malformed, over 20 keypoints, or times not 0 → 1 ascending |
| R02 | error | ParticleEmitter or Trail `Lifetime` above 20 s |
| R03 | error / warning | An emitter's `Rate` above 400/s (error); aggregate `Rate` above 100/s with `mobile` in devices (warning) |
| R04 | error | `size_px` above 1024, not a power of two, or not a multiple of the grid; `frames` above the grid's cells |
| R05 | error | `FlipbookFramerate` above 30 |
| R06 | error | `additive` emitter, beam or trail without `LightEmission` ≥ 1 |
| R07 | error | OneShot flipbook with `frames / Lifetime.min` above 30 fps |
| P01 | error / warning | ParticleEmitter `Transparency` not ending at 1 (error); no `Transparency` at all (warning) |
| V01 | warning | A `body` layer's `Color` contains `#FFFFFF` |
| V02 | warning | Below T4, a layer that is neither the primary nor a flash (particle `Lifetime` ≤ 0.12 s) has `#FFFFFF` in its `Color` |
| C01 | error | Bad `ScreenFx` layer: unknown `Kind`, role not `camera`, tier below 4, on a loop, impact frame over 4 f, `FovDelta` outside ±30, overlay without an `rgba` texture, a texture on any other kind |
| C02 | error | More than 3 full-screen flashes (`impact_frame`, `flash`, an overlay of 4 f or less) within one second; same-frame flashes count once |
| C03 | error | Bad `CameraShot` layer: missing `From`/`LookAt`, tier below 4, on a loop, or shots that overlap |
| E01 | error | Bad `events` entry: name, kind, frame past `total_f`, duplicate name, unknown field |

**Namespaces.** These checker rule IDs and the patch IDs in `spec.patches` are separate. `R01` here means "sequence malformed"; patch `R01` in `patches.md` means "additive = LightEmission 1". Only patch IDs go into `spec.patches`.

## Buildable

`is_buildable(spec)` (in the `--json` output: `buildable`, `buildable_reason`) is true when the branch is `slash`, `projectile`, `aoe`, `aura`, `hit_spark`, `explosion` or `heal`, the tier is 1–4, and the spec has no errors. A spec outside that scope is still valid and complete; it stops at brief + spec.

## Writing rules

| Do | Why |
|---|---|
| Record every default in `assumptions` with a reason | The brief's "What I assumed" is generated from it |
| Keep user-stated numbers exactly, even out of range | The user's intent wins; T01 is only a warning |
| Keep `locked_terms` in the user's language | They prove nothing the user said was dropped |
| One-shot particle layers: `Rate: 0` + `emit_count` | `Rate` is for loops and continuous layers |
| Set `LightEmission`, `LightInfluence` and `Transparency` on every emitter | Defaults differ between Studio and scripts |
| Name each texture file `<what>_<grid>.png` | The build stage reports which files to upload |
