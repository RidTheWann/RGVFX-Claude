# Timing: Phases, Frames, Easing

Stage 2 reference. All frame numbers are at the authoring rate, **30 fps** (`timing.fps` must be 30; Roblox flipbooks cap at 30 fps). Seconds → frames: `round(s × 30)`.

| s | 0.1 | 0.15 | 0.25 | 0.3 | 0.4 | 0.5 | 0.6 | 0.65 | 1.0 | 1.5 | 2.0 | 3.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| f | 3 | 5 | 8 | 9 | 12 | 15 | 18 | 20 | 30 | 45 | 60 | 90 |

## Phase model

`telegraph → anticipation → impact → sustain → dissipation`. Use only the phases the effect needs; names are unique, contiguous, in this order, and end by `total_f`.

| Phase | What happens | Size it |
|---|---|---|
| `telegraph` | Gameplay warning: outline, charge glow. Low noise, hard footprint. | ≥ 8 f to be noticed; ≥ 20 f (0.65 s) if the player must react |
| `anticipation` | Energy gathers: inward motion, rising brightness, blade glint | 15–25% of a one-shot; 2–5 f for fast attacks; 0 f for hit-sparks |
| `impact` | Peak value and saturation, flash frame, shockwave launches | 5–10% of total, at least 3 f; synced to the damage frame |
| `sustain` | Steady state of a loop, flight, held beam, lingering zone | Gameplay duration; the only phase a pure loop must have |
| `dissipation` | Decelerate, desaturate, darken, erode; smoke lingers | 65–80% of a one-shot; shorter is better |

## Shaping the hit

- **Reveal:** the primary appears in 1-2 frames. A slow rise reads weaker than a pop.
- **Flash:** one per hit, at most 3 f, instant in, eased out. If a flash feels wrong, halve it first. A second bright flash reads as a second explosion.
- **Pre-impact beat (T2+, optional):** the charge shrinks over 1-2 f, one empty frame, one frame where everything is exaggerated, then the hit.
- **Curves:** intensity over time is never flat or linear. Anticipation accelerates into the hit; everything after it decelerates.
- **Fade order:** glow first, then flares, then sparks, then small motes last. Themed secondaries may linger a little longer than the trail. A state effect (shield, trap, buff) may blink out hard.
- **Scrolling textures:** fast scroll into slow; hold the scroll near the end and let erosion or transparency finish the shape.
- **Pace by intent:** heals and buffs pulse no faster than once per 30 f; attacks run faster than a heartbeat.

## Rules the checker enforces

| Rule | Level | Meaning | Consequence when designing |
|---|---|---|---|
| T01 | warning | `total_f / 30` outside the branch range | Keep a user-stated duration; report the warning under "What I assumed" |
| T02 | error | One-shot: `impact.start_f` > 25% of `total_f` | Telegraph and anticipation count. A wind-up of N frames needs `total_f ≥ 4N` |
| T03 | error | A phase or layer ends past `total_f` | `start_f + dur_f ≤ total_f` for every layer |
| L01 | error | One-shot without `impact`, or loop without `sustain` | Projectile: impact = launch pop; the hit is a second burst layer |
| R07 | error | OneShot flipbook: `frames / Lifetime.min` > 30 | A 0.2 s particle shows at most 6 frames; 16 frames need ≥ 0.54 s |

T02 arithmetic: a dodgeable 20 f telegraph forces `total_f ≥ 80` (2.67 s). If the user asks for a longer telegraph than the branch range allows, keep their value, stretch `total_f` to 4× the wind-up, and report the T01 warning.

## Default phase templates

Start here, then scale to a user-stated duration by keeping the proportions (impact stays ≥ 3 f).

| Branch | `total_f` | Phases (start–end f) |
|---|---|---|
| slash | 17 (0.57 s) | anticipation 0–3 · impact 3–8 · dissipation 8–17 |
| projectile | 36 (1.2 s) | anticipation 0–2 · impact 2–6 (launch) · sustain 6–26 (flight) · dissipation 26–36 (hit burst) |
| aoe | 84 (2.8 s) | telegraph 0–20 · impact 20–27 · sustain 27–66 · dissipation 66–84 |
| aoe, not dodgeable | 30 (1.0 s) | anticipation 0–5 · impact 5–10 · dissipation 10–30 |
| aura (loop) | 60 (2.0 s) | anticipation 0–5 · sustain 5–54 · dissipation 54–60 |
| explosion | 45 (1.5 s) | anticipation 0–2 · impact 2–8 · dissipation 8–45 |
| heavy skill, two bursts | 132 (4.4 s) | anticipation 0–4 · impact 4–12 (first hit) · sustain 12–72 (charge; the main release at f 54 is a second burst layer with its own `hit` event, peak held about 20 f) · dissipation 72–132 |
| beam | 60 (2.0 s) | anticipation 0–9 (charge) · impact 9–13 · sustain 13–52 · dissipation 52–60 |
| summon | 90 (3.0 s) | anticipation 0–20 · impact 20–28 · sustain 28–75 · dissipation 75–90 |
| heal | 30 (1.0 s) | anticipation 0–4 · impact 4–10 · dissipation 10–30 |
| ambience (loop) | 120 (4.0 s) | sustain 0–120 |
| ui_screen | 9 (0.3 s) | impact 0–3 · dissipation 3–9 |
| hit_spark | 9 (0.3 s) | impact 0–3 · dissipation 3–9 |
| death_dissolve | 36 (1.2 s) | anticipation 0–4 · impact 4–12 · dissipation 12–36 |

For a loop, `anticipation` and `dissipation` are the fade-in and fade-out around the repeating `sustain`.

Measured in the owner's reference videos (Roblox showcases, 30 fps): light combo hits run 10–22 f and pop to most of their peak size in one frame; the one heavy skill ran 144 f with two bursts; no clip froze a frame for hit-stop. Use these as the target feel, and the user's numbers over both.

## Layer life at 30 fps

| Layer | Starts | Lives | Notes |
|---|---|---|---|
| Flash / hit-star | impact f0 | 1–3 f | The "impact frame"; one held frame is fine |
| Core (arc, burst) | impact f0 | 5–10 f | Brightest in its first third |
| Shockwave ring | impact +0–1 f | 4–8 f | Reaches 80% of final size in the first third |
| Sparks | impact +1–2 f | 6–15 f | High speed killed by drag; gravity pulls down |
| Light flash | impact +0–1 f | 3–5 f | PointLight; brightness tweened to 0 |
| Body / fireball | impact +0–2 f | 8–20 f | Mid value; outlives the core |
| Embers / motes | impact +2–3 f | 8–20 f | Slow drift, opposite character to the sparks |
| Smoke | impact +3–5 f | 9–60 f | Slowest and darkest; near-constant rise |
| Decal / scorch | impact +1 f | to the end | Fades last |

Stagger layer starts by 2–3 f (patch U05). Everything firing on one frame reads as one flat blob.

## Easing as keypoints

Never linear on a payoff. Easing lives in the Size and Transparency sequences (`[[t, value], …]`, t from 0 to 1 over the particle's life).

| Intent | Size | Transparency |
|---|---|---|
| Pop then settle (core, star) | `[[0,0.3×],[0.2,1×],[1,0.8×]]` | `[[0,0],[0.5,0.2],[1,1]]` |
| Ease-out growth (ring, arc, blast) | `[[0,0.4×],[0.3,0.85×],[1,1×]]` | `[[0,1],[0.08,0],[0.55,0.2],[1,1]]` |
| Shrink away (sparks, embers) | `[[0,1×],[1,0.15×]]` | `[[0,0],[0.7,0.2],[1,1]]` |
| Swell and thin (smoke) | `[[0,0.5×],[1,1.2×]]` | `[[0,1],[0.15,0.5],[1,1]]` |
| Soft loop particle (aura wisp) | `[[0,0.6×],[0.5,1×],[1,0.7×]]` | `[[0,1],[0.2,0.4],[0.8,0.5],[1,1]]` |

`×` = the layer's peak size in studs. Rules: fade in over the first 5–10% unless the layer is a flash; Transparency always ends at 1 (checker `P01`).

## Motion character

| Feeling | Recipe |
|---|---|
| Aggressive, fast | Pulses faster than a heartbeat; short life (≤ 10 f); sharp ease-out; high Speed + Drag 0.1–0.3 |
| Calm, benign | One pulse per ≥ 30 f (under 60 BPM); long fade; upward drift 1–3 studs/s |
| Heavy | Short burst up, strong downward Acceleration (−30 to −60), lingering low dust |
| Weightless / magical | Low Speed, upward Acceleration (+3 to +8), orbiting or spiralling |
| Digital | Stepped values, no fade-in, 1–2 f flicker |
| Loop rhythm | Regular and continuous; hide the seam with random Rotation and Lifetime ranges |
| One-shot rhythm | Disruptive: build-up, one impulse, long tail |

## Variation (3-3-3)

Across the secondaries, vary three sizes (S/M/L), three speeds (fast/medium/slow) and three rhythms (burst/staggered/continuous). In practice: every particle layer has a real range on `Lifetime`, `Speed` and `Rotation`, and no two secondary layers share the same size and speed (patch U06).

## Hit-stop and shake

| `camera.shake` | Use | Tier |
|---|---|---|
| `none` | Loops, ambience, projectiles in flight | any |
| `micro` | Light melee hits, hit-sparks | T1–T3 |
| `light` | Signature hits, explosions | T3 |
| `medium` | Ultimates | T4 |
| `heavy` | Cinematic finishers | T5 |

Hit-stop freezes the attacker and the target on the hit frame. Fighting games use about 9, 11 and 13 frames at 60 fps for light, medium and heavy hits; at this spec's 30 fps that is 2–4 f for a normal hit and 4–8 f for a heavy one. It delays input, so it is the game's decision: mark the frame with a `hitstop` event (kind `custom`, the length in `note`) and say so in the brief. The effect itself never pauses.
