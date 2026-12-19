# Intensity Tiers and Production Routing

Stage 1 (pick the tier), stage 2 (how many layers) and stage 3 (where each layer is made). Tiers scale layer count, secondary motion, screen presence and budget together. A higher tier adds **secondaries**, never a second primary.

## Tier table

Numbers are `rgvfx_rules.TIERS`; the checker enforces them.

| Tier | Use | Layers | Emitters | Lights | Alive | Adds over the tier below | Shake |
|---|---|---|---|---|---|---|---|
| T1 | Basic attack, minor pickup | 2–3 | ≤ 3 | 0 | ≤ 40 | Core + body + one secondary | none |
| T2 | Standard ability | 4–5 | ≤ 5 | 0 | ≤ 80 | Glow halo, sparks with drag, smoke or residue, colour gradient over life | micro |
| T3 | Signature ability (**default**) | 6–8 | ≤ 8 | ≤ 1 | ≤ 150 | Shockwave or ring, ground decal, light flash, custom flipbook, 2–3 f stagger, two particle sizes | micro–light |
| T4 | Ultimate, boss attack | 9–14 | ≤ 12 | ≤ 2 | ≤ 250 | Charge phase, mesh debris, orbiting motes, sub-bursts (2–3 waves), lingering residue, screen flash | medium |
| T5 | Cinematic finisher, legendary skin | 15–24 | ≤ 20 | ≤ 3 | ≤ 400 | Intro → climax → outro, sim-based flipbooks, colour shift between phases, environment reaction, camera choreography | heavy |

- **Layers** = entries in `layers`. **Emitters** = layers whose class is ParticleEmitter, Beam or Trail. **Lights** = PointLight layers. **Alive** = worst-case particles on screen.
- Alive estimate: one-shot = Σ `emit_count` + Σ `Rate × min(Lifetime.max, dur_f/30)`; loop = Σ `Rate × Lifetime.max`.
- Set `budget.max_emitters` and `budget.max_alive` to the tier's values.
- **Shake** fires once, at the start of the `impact` phase (T4+ may time it with a `camera` layer). It is the most the tier allows. A branch in `taxonomy.md` may name less and then wins: `hit_spark` is `none` at T1–T2 and `micro` at T3; a `projectile` is `none`, because its `impact` phase is the launch, not the hit.

## Choosing the tier

| Signal in the request | Tier |
|---|---|
| "simple", "basic", "small", "minimal", "light" (ID: simpel, sederhana, biasa, kecil) | T1; T2 if the branch needs more than three layers to read |
| "normal", "standard", a regular skill | T2 |
| Nothing stated | T3 |
| "cool", "premium", "signature", "special" (ID: keren, spesial) | T3 |
| "ultimate", "boss", "epic", "huge" (ID: ulti, jurus pamungkas, dahsyat) | T4 |
| "legendary", "cinematic", "finisher", "mythic" (ID: legendaris, sinematik) | T5 |
| "mobile only", "low-end", "must be cheap" | Cap at T2 and add patch R05 |

These words set the tier only when they describe how big or rich the effect is ("a simple slash", "keep it light"). They do not when they name the subject or the look: "light beam" and "holy light" are the `holy` element, "small fairy" is a subject, "simple shapes" is a style note. If you cannot tell, keep the default tier and list the word under assumptions.

A tier word the user states wins over a guess from the branch. "Simple" beats the T3 default even for a branch that usually looks rich (`aura api tapi simpel` → T2 or lower). T4+ is the only case where one clarifying question about references is worth asking. If you do not ask it (the request is already specific, the user asked not to be questioned, or the effect is one of a kit), add `{"field": "question", "value": "skipped", "reason": "…"}` to `assumptions`.

## Checker rules tied to the tier

| Rule | Level | Trigger |
|---|---|---|
| B01 | error | More layers than the tier maximum |
| B01 | warning | Fewer layers than the tier minimum |
| B02 | error | Too many emitters or lights for the tier |
| B03 | error | Alive estimate above the tier maximum |
| S02 | error | Not exactly one layer with `primary: true` |

If the design needs more than the tier allows, cut a layer before raising the tier; raise it only when the user's words support it, and record that in `assumptions`.

## Upgrade order

How a senior artist makes an effect "more premium", in priority order. Stop when the tier's budget is reached.

1. **Sharpen timing**: stronger anticipation/impact contrast, front-loaded curves. Costs no layers.
2. **Secondary motion**: embers or orbiting motes with a different speed and size from the sparks.
3. **Grounding**: decal, debris, dust, light flash.
4. **Custom flipbooks**: Blender or After Effects frames replace generic sprites.
5. **Screen and camera response**: T4 and above.
6. **Multi-stage structure**: sub-bursts, phase colour shift. T5.

A premium variant must stay at least as readable as the basic one and must not change the gameplay silhouette.

## Layer roles

`role` values for a layer and what each is for.

| Role | Purpose | Blend | Typical class |
|---|---|---|---|
| `core` | Brightest, sharpest focal point; carries the gameplay signal | additive | ParticleEmitter |
| `body` | Readable main shape and silhouette, mid value | additive or alpha | ParticleEmitter |
| `glow` | Soft halo that sells energy; large, low opacity | additive | ParticleEmitter |
| `secondary` | Sparks, embers, motes, debris: detail, direction, scale cues | additive (sparks), alpha (debris) | ParticleEmitter |
| `smoke` | Dissipation, weight, dark backing for contrast | alpha | ParticleEmitter |
| `shockwave` | Radius and force at the impact moment; fast expanding ring | additive or alpha | ParticleEmitter |
| `decal` | Ground mark, footprint, rune circle; lingers | alpha or additive | ParticleEmitter (flat) or Beam |
| `telegraph` | Pre-warning outline; hard edge, low noise | additive or alpha | ParticleEmitter or Beam |
| `trail` | Ribbon behind a moving point | additive or alpha | Trail |
| `beam` | Ribbon between two points | additive | Beam |
| `light` | Dynamic light on the environment | additive | PointLight |
| `camera` | Shake or screen response as its own layer (T4+) | additive | CameraShake |

At T1–T3, camera response is the `camera.shake` field, not a layer. At T4+ it can also be `ScreenFx` layers (impact frame, flash, grade, FOV punch, image overlay) and `CameraShot` layers (cutscene shots); these cost no layer slot. See `roblox-limits.md`.

The blend in this table is the usual one. A solid primary (ice spikes, rock, a dark body) may be `alpha` even in the `core` role.

## Production routing

Choose `source` per layer. Prefer the cheapest source that still reads; a T3 effect normally has one or two custom flipbooks, not eight.

| `source` | Use when | `texture.recipe` (required) |
|---|---|---|
| `roblox_native` | Dots, soft blobs, streaks, simple rings, lights, trails: anything a single generic sprite or no texture can do | none |
| `blender_flipbook` | The shape must animate, erode or tile: slash arcs, rings, puffs, bolts, cracks, runes, cel fire, scrolling beam textures | a Blender recipe from `recipes.md` |
| `ae_flipbook` | A Blender shape that needs a hand-drawn finish (`cel_finish` with `base`), or hand-timed 2D frames | `cel_finish`, `hitspark`, `glow_grade`, `sheet_comp` |
| `ae_texture` | A single graded still (soft glow, gradient ring) | `glow_grade`, `cel_finish`, `hitspark`, `sheet_comp` |
| `blender_mesh` | Mesh slash, ring, dome, pillar, tornado or shard (`mesh.recipe`), played pose to pose; T3+ in anime styles | none |

Routing by tier:

| Tier | Custom textures | Guidance |
|---|---|---|
| Tier 1 | 0–1 | Native sprites; one flipbook only if the primary cannot read without it |
| Tier 2 | 1–2 | Flipbook for the primary; a still for the glow |
| Tier 3 | 2–3 | Flipbook primary, flipbook smoke or ring, After Effects hit-star |
| Tier 4–5 | 4+ | Add meshes and sim-based flipbooks; reuse sheets across layers by tinting |

If a production tool is not connected, keep the ideal `source` in the spec; the build stage decides the fallback. Do not downgrade the design in advance.

## Texture budget by tier

| Use | Size | Grid | Frames |
|---|---|---|---|
| Generic sprite (dot, blob, streak) | 256–512 | `1x1` | 1 |
| Impact flipbook (star, flash) | 512–1024 | `2x2` | 3–4 |
| Animated shape (arc, ring, puff) | 1024 | `4x4` | 6–16 |
| Long loop (flame, orb idle) | 1024 | `8x8` | 32–64, Loop mode only |

Sizes are powers of two, at most 1024. 1024² costs four times the memory of 512²; use the smaller one for anything that is not the primary.
