# VFX Taxonomy: Branches, Roles, Layer Anatomy

Stage 1 (classify) and stage 2 (expand) reference. Pick exactly one `branch`, then one `role`, then build the layer list for the chosen tier. Durations are the typical range from `rgvfx_rules.BRANCHES`; a duration the user states always wins (checker reports `T01` as a warning).

## How to classify

| Decide | Rule |
|---|---|
| `branch` | Match the user's noun/verb to the triggers below. A compound request takes the branch of its longest-visible part: "fireball" = `projectile` (muzzle and impact are layers of it); "fire sword slash" = `slash`. |
| `role` | `payoff` = slash, hit, explode, shoot · `telegraph` = warning, charge, danger zone · `state` = aura, buff, shield, persistent zone · `feedback` = hit-spark, pickup, UI flash · `ambience` = environment dressing |
| `loop` | `true` only for a persistent state: aura, ambience, held beam, idle portal, persistent zone. Everything else `false`. Branches marked *mixed* default to `false` unless the user describes something that stays on. |
| Element | See `elements.md`. Unstated: first the element the subject itself implies (grenade → `fire`, snowball → `ice`, thunder strike → `lightning`); otherwise `arcane` if magical, else `neutral`. Always an `assumptions` entry. |
| Tier | See `tiers.md`. Unstated → T3. |

Layer lists below are cumulative: T2 = T1 plus the T2 items; T3 = T2 plus the T3 items. Names in `code` are layer `role` values. T4/T5 extras are listed once in `tiers.md`.

## Branches

### slash
- **Triggers:** slash, swing, cleave, sword/axe/claw trail, melee arc (ID: tebasan, sabetan, ayunan).
- **Play:** one-shot · 0.3–0.6 s (9–18 f); arc visible only 5–10 f · role `payoff` · hitbox `arc`, reach 4–6 studs.
- **T1:** arc `core` (primary, flipbook, bright leading edge) + soft arc `body` + `secondary` sparks.
- **T2:** + fading tail `trail` + 1–3 f hit-star.
- **T3:** + drifting embers + thin dark `smoke` backing + `light` flash (0.15 s); `camera.shake` micro.
- **Rule:** the arc follows the real swing path and equals the hitbox; leading edge brightest, tail darker and blurrier.
- **Patches:** B01, U01, U02, U05, R03.

### projectile
- **Triggers:** bolt, fireball, bullet, arrow, missile, orb, throw (ID: tembakan, bola api, proyektil, peluru).
- **Play:** *mixed*, default one-shot · 0.3–2.0 s (9–60 f) = muzzle 3–7 f + flight + impact 9–30 f · hitbox `sphere`, head 1–2 studs.
- **Flight:** the `sustain` phase is the flight for an assumed range. Record it (`{"field": "range", "value": "40 studs", …}`) so the user can give the real one; the head's `Lifetime` covers the flight.
- **T1:** head `core` (primary) + tail `trail` + impact burst `secondary`.
- **T2:** + muzzle flash `glow` + shed motes/shards `secondary`.
- **T3:** + head halo `glow` + impact `shockwave` ring + `light` on the head.
- **Rule:** head is the brightest, sharpest element and equals the collision radius; the tail shows direction even in a still frame.
- **Patches:** B02, U01, U05, R13.

### aoe
- **Triggers:** zone, circle, ground blast, field, pool, meteor mark, danger area (ID: area, lingkaran, zona, ledakan area).
- **Play:** *mixed*, default one-shot · 0.5–3.0 s (15–90 f) · role `payoff` (or `telegraph`/`state`) · hitbox `cylinder`, radius 8–12 studs.
- **T1:** outline ring `telegraph` (hard edge) + low-opacity fill `decal` + burst `core` (primary).
- **One hit or lingering:** a single blast drops its outline ring within about 12 f of the hit and lets quiet residue (mist, frost, embers) fill the rest of the forced length; a zone that keeps hurting keeps the ring until it ends.
- **Shake:** `none` at T1 and for lingering zones, `micro` at T2, `light` at T3 for a blast. A dark backing (R04) sits under the burst only, for the burst's few frames; it is not the fill and the 30% limit does not apply to it.
- **Primary by role:** `payoff` → the burst `core`; `telegraph` (warning only, no burst) → the outline ring; `state` (a zone that stays) → the fill or cloud `body`.
- **T2:** + expanding `shockwave` + rising motes/bubbles `secondary`.
- **T3:** + lingering cloud `smoke` + `light` flash + inward pulse on the ring.
- **Rule:** the hard outline is the exact hitbox; fill stays under ~30% opacity; a dodgeable telegraph lasts ≥ 0.65 s (20 f), which forces `total_f` ≥ 80 (see `timing.md`).
- **Patches:** B03, U01, U08, U13.

### aura
- **Triggers:** aura, buff, shield glow, power-up state, enchant, charged idle (ID: aura, kekuatan, perisai).
- **Play:** loop · period 1.0–3.0 s (30–90 f), seamless · role `state` · hitbox `cylinder` around the character, radius 2.5–4 studs.
- **T1:** foot ring `decal` + rising wisps `body` (primary) + motes `secondary`.
- **T2:** + soft body `glow` + occasional accent spark.
- **T3:** + slow orbiting motes + second, larger wisp size + faint `light`.
- **Rule:** low noise because it never goes away; one pulse per ≥ 30 f (slower than 60 BPM); never hides the character silhouette.
- **Patches:** B04, R05, R13, R16.

### explosion
- **Triggers:** explosion, blast, bomb, detonation, burst, nova (ID: ledakan, bom, meledak).
- **Play:** one-shot · 0.6–2.5 s (18–75 f); smoke lives longest · role `payoff` · hitbox `sphere`, radius 6–12 studs.
- **T1:** flash `core` (2–4 f) + fireball `body` (primary) + `smoke`.
- **T2:** + `shockwave` ring + sparks with drag.
- **T3:** + debris `secondary` + scorch `decal` + `light` flash; `camera.shake` light.
- **Rule:** shockwave outruns the smoke; smoke is the darkest and longest layer; spiky edge, never a perfect ball; stagger starts 2–3 f.
- **Patches:** B06, U01, U05, R04.

### beam
- **Triggers:** beam, laser, ray, lightning chain, drain tether, breath (ID: sinar, laser, petir menyambar).
- **Play:** *mixed* · 0.3–3.0 s (9–90 f) = charge 6–30 f + sustain + end 3–9 f · hitbox `box`, width 1–2 studs.
- **T1:** core `beam` (thin, bright, primary) + sheath `beam` (wide, soft, scrolling) + end splash `secondary`.
- **T2:** + source flare `glow` + sparks along the beam.
- **T3:** + charge-up motes pulled inward + impact `decal` + `light` at the end point.
- **Rule:** core plus sheath is the minimum; texture scrolls source → target; both `FaceCamera`.
- **Patches:** B07, R12, U14.

### summon
- **Triggers:** summon, portal, magic circle, teleport, spawn, rune seal (ID: panggil, portal, lingkaran sihir).
- **Play:** *mixed* · 0.5–4.0 s (15–120 f) = intro 15–45 f + idle loop 60–120 f + outro · hitbox `cylinder`, radius 4–8 studs.
- **T1:** ground circle `decal` (primary, rotating) + inward swirl `secondary` + completion burst `core`.
- **T2:** + counter-rotating inner glyph `decal` + rising motes.
- **T3:** + vertical pillar `beam` + `shockwave` on completion + `light`.
- **Rule:** counter-rotation and inward motion read as gathering power; the completion burst is the impact phase.
- **Patches:** B08, U01, U14.

### heal
- **Triggers:** heal, regen, restore, cure, pickup, collect, level-up sparkle (ID: sembuh, penyembuhan, ambil item).
- **Play:** one-shot · 0.6–1.5 s (18–45 f); collect burst 6–15 f · role `payoff` or `feedback` · hitbox `cylinder`, radius 2–3 studs.
- **T1:** rising motes `body` (primary) + foot ring `decal` + soft `glow`.
- **T2:** + plus/leaf shapes `secondary` + upward column `glow`.
- **T3:** + ring pulse `shockwave` (slow, soft) + sparkle accents + faint `light`.
- **Rule:** round shapes, upward motion, slow tempo; must never look threatening or be confusable with poison.
- **Patches:** B09, U16, U03.

### ambience
- **Triggers:** dust, fireflies, falling leaves, snow, rain, fog, embers in the air, god rays (ID: suasana, debu, salju, hujan, kabut).
- **Play:** loop · 1.0–10.0 s (30–300 f) · role `ambience` · hitbox `box` = emission volume.
- **T1:** motes `body` (primary) + one fog/haze `smoke` card.
- **T2:** + second mote size/speed + occasional accent.
- **T3:** + god-ray `glow` cards + ground-hugging mist.
- **Rule:** lowest attention and cost in the game; regular rhythm; `LightInfluence` > 0 so it sits in world lighting.
- **Patches:** B10, R05, U17.

### ui_screen
- **Triggers:** screen flash, vignette, damage tint, speed lines, low-health pulse, UI burst (ID: layar, kilatan layar).
- **Play:** *mixed* · 0.1–0.5 s (3–15 f) for hits; loop for states · role `feedback` · hitbox `screen`.
- **T1:** flash or tint `camera` (primary) + edge vignette `glow`.
- **T2:** + speed lines or directional streaks `secondary`.
- **T3:** + UI burst around the triggering widget.
- **Rule:** never covers the crosshair or critical HUD; local to one player; no more than 3 flashes per second.
- **Patches:** B11, U15.

### hit_spark
- **Triggers:** hit, impact, hit-spark, on-hit, clash, parry spark (ID: kena, pukulan, percikan, benturan).
- **Play:** one-shot · 0.15–0.4 s (5–12 f) · role `feedback` · hitbox `sphere`, 1–2 studs at the contact point.
- **T1:** contact star `core` (primary, 1–3 f) + directional sparks `secondary` + small ring `shockwave`.
- **T2:** + soft `glow` pop + second spark size.
- **T3:** + small `smoke` puff + `light` flash; `camera.shake` micro.
- **Rule:** starts on the damage frame (impact at f0, no anticipation); sparks are short stretched streaks, not dots.
- **Patches:** B05, U01, R03.

### death_dissolve
- **Triggers:** death, dissolve, disintegrate, vanish, despawn, fade to ash (ID: mati, hancur, menghilang, lenyap).
- **Play:** one-shot · 0.6–2.0 s (18–60 f) · role `feedback` · hitbox = character bounds.
- **T1:** shedding ash/embers `body` (primary) + final puff `smoke` + edge `glow`.
- **T2:** + rising motes `secondary` + soft flash at the start.
- **T3:** + residue `decal` + faint `light` + second ember size.
- **Rule:** erosion runs one direction (feet → head or the reverse); embers rise; ends fully transparent.
- **Patches:** B12, U03, U10.

## Build scope

`vfx-build` v1 builds `slash`, `projectile`, `aoe`, `aura`, `hit_spark`, `explosion`, `heal`, `beam` at T1–T4. Every other branch, and any T4/T5 effect, still gets a complete brief and spec; say so instead of trimming the design.
