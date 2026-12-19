# Professional VFX Design Standards and the Blender + After Effects to Roblox Pipeline

Research reference for **RGVFX**, a Claude skill that turns a short request ("fire sword slash", "healing aura") into a production-grade VFX spec, then builds it with Blender (bpy), After Effects (ExtendScript) and Roblox Studio (Luau), all driven through MCP servers on the user's machine.

Scope: tool-agnostic VFX design knowledge a senior VFX artist or VFX lead uses to turn a brief into a spec, plus the combined pipeline and the Roblox implementation target. Blender-specific and AE-specific tooling, and the MCP servers themselves, are covered in other research files.

**Legend for confidence**
- No tag: stated in a cited primary or secondary source.
- **(rule of thumb)**: common practitioner convention, consistent with sources but with no single authoritative number. Good for defaults, not to be presented as law.
- **(unverified)**: plausible, could not be confirmed during this research. Verify before encoding as a hard rule.

---

## 0. Executive summary: what the enhancer must encode

1. **Readability beats spectacle.** Riot's public VFX style guide ranks "visual clarity for gameplay" first among four goals; a later Riot post says gameplay readability wins over thematic resonance when they conflict ([Riot, VFX style guide announcement](https://nexus.leagueoflegends.com/en-us/2017/10/dev-leagues-vfx-style-guide/); [Riot, Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)).
2. **Attention should match importance.** "The amount of attention an ability grabs should match its level of importance" ([Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)). A premium enhancer scales layers, brightness and duration with an **intensity tier** and does not just pile on more.
3. **Timing has three beats:** anticipation, then impact, then dissipation. The impact should peak early: "fully active within the first quarter of the lifespan" ([VFX Apprentice summary of the Riot guide](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)). Linear curves "ruin" the feel.
4. **Value structure:** a bright core, mid-value body, low-value and low-opacity secondaries. Never use pure 0% black or 100% white for the body; save peak values for the instant flash ([VFX Apprentice](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)).
5. **The hitbox must match the visual.** A mismatch is "a major source of frustration" ([Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)).
6. **"If your FX feel long, they're way too long."** Lingering transparent layers cause overdraw and clutter ([VFX Apprentice](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)).
7. **Roblox hard limits shape the spec:** flipbook ≤30 fps, Lifetime capped at 20 s, Rate guidance of ≤400/s on desktop and ≤100/s on mobile, flipbook texture size an exact multiple of the grid, Number/ColorSequence ≤20 keypoints, practical 1024² texture ceiling, and texture memory set by pixel count ([Roblox particle emitters](https://create.roblox.com/docs/effects/particle-emitters); [ParticleEmitter API](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter.md); [Performance: improve](https://create.roblox.com/docs/performance-optimization/improve)).

---

## 1. Taxonomy of VFX types (classification branches)

The enhancer should classify every request into one **primary branch**, plus optional sub-branches. For example, "fireball" is a projectile with impact, so it has three phases: muzzle, travel and impact. Each branch has a canonical layer anatomy. The **layer vocabulary** used below:

| Layer | Purpose | Typical blend |
|---|---|---|
| **Core** | Brightest, sharpest focal point; carries the gameplay signal | Additive, high value |
| **Body / main shape** | Defines the silhouette and the readable shape | Additive or alpha, mid value |
| **Glow / bloom halo** | Soft falloff around the core; sells energy | Additive, low opacity, large soft sprite |
| **Secondary (sparks, embers, motes, debris)** | Detail, energy and direction; adds scale cues | Additive (sparks) / alpha (debris) |
| **Smoke / residue** | Dissipation, weight, dark backing for contrast | Alpha-blended, low-to-mid value |
| **Shockwave / ring** | Communicates radius and force at the impact moment | Additive or alpha, fast expanding |
| **Distortion / heat haze** | Refraction cue | Shader (often not available in Roblox, see §8) |
| **Decal / ground mark** | Grounds the effect, shows AoE footprint, lingers | Alpha on ground plane |
| **Light** | Dynamic light flash on the environment | PointLight / SpotLight |
| **Camera / screen** | Shake, flash, vignette, chromatic hit, hit-stop | Script / post-process |
| **Telegraph** | Pre-warning indicator (AoE outline, charge glow) | Alpha/additive, low noise |

### 1.1 Branch table

Durations are for a 60 fps game; frame counts are given at **30 fps**, the authoring rate for flipbooks because Roblox flipbooks cap at 30 fps. All durations are **(rule of thumb)** unless cited.

| # | Branch | Loop / one-shot | Standard layer anatomy (priority order) | Typical total duration | Notes |
|---|---|---|---|---|---|
| 1 | **Slash / melee trail** | One-shot | Slash arc (core edge + soft body), fading tail, hit-spark at contact, small sparks/embers, optional ground scuff, micro camera shake on hit | Arc visible 0.15–0.35 s (5–10 f); total with dissipation 0.3–0.6 s | Arc must follow the weapon's actual swing path and match the hitbox. The leading edge is the brightest. |
| 2 | **Projectile** (3 phases) | Muzzle: one-shot; travel: loop; impact: one-shot | **Muzzle:** flash, small cone burst, smoke puff. **Travel:** head/core (brightest), body, trail/tail (blurred, darker), orbiting motes, light. **Impact:** see Hit-spark/Explosion | Muzzle 0.1–0.25 s; travel = flight time; impact 0.3–1.0 s | The tail shows the direction "even when still, typically by blurring the tail end" ([Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)). The tip marks what to dodge. |
| 3 | **AoE / ground zone** | Telegraph: loop; payoff: one-shot; persistent zone: loop | Outline ring (hard edge equals hitbox), soft fill, inward or outward pulse, rising motes, ground decal, payoff burst | Telegraph ≥0.25–0.65 s; persistent zone = gameplay duration | The indicator must not overstate dodgeability ([Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)). The edge must be clearly readable. |
| 4 | **Aura / buff loop** | Loop | Base ring/decal at feet, rising wisps/motes, soft body glow (optional character highlight), occasional accent spark | Loop period 1–3 s; seamless | Low noise because it is persistent. The heal/buff pulse rate should be **slower than ~60 BPM** ([VFX Apprentice: timing](https://www.vfxapprentice.com/blog/the-soul-of-effects-what-is-timing-in-vfx)). |
| 5 | **Explosion** | One-shot | Flash (2–4 f), burst core/fireball, burst ring/shockwave, sparks, debris, smoke (dark, slow, longest), ground scorch decal, light flash, camera shake | 0.6–2.5 s (smoke longest) | One stylized explosion used 18 layers grouped as shockwave, smoke, instant flash, burst ring, burst core and sparks, staggered by 2–3 frames ([realtimevfx breakdown](https://realtimevfx.com/t/stylized-frag-launcher-explosion-overwatch-inspiration-breakdown-posted/1894?page=2)). The shockwave travels faster than the smoke, and the smoke hugs the ground ([realtimevfx feedback](https://realtimevfx.com/t/looking-for-feedback-on-explosion-vfx/29528)). |
| 6 | **Beam / laser** | Charge: one-shot; sustain: loop; end: one-shot | Charge-up at source, start-point flare, core beam (thin, bright), outer beam (wider, soft, scrolling noise), end-point impact splash, sparks along the beam, light | Charge 0.2–1.0 s; sustain = gameplay; end 0.1–0.3 s | Two-layer beam (core + sheath) is the minimum for a premium look. |
| 7 | **Summon / portal / magic circle** | Intro: one-shot; idle: loop; outro: one-shot | Ground circle (rune decal, rotating), inner glyph ring counter-rotating, vertical light pillar, swirling particles inward, burst on completion, residue | Intro 0.5–1.5 s; idle loop 2–4 s | Counter-rotation and inward motion read as gathering power. |
| 8 | **Heal / pickup** | Heal: one-shot; pickup idle: loop; collect: one-shot | Soft rising motes, plus/cross or leaf shapes, gentle ring at feet, soft body glow; pickup: bobbing idle glow, collect burst toward the player | Heal 0.6–1.5 s; collect 0.2–0.5 s | Heals should be green and "should not feel threatening" ([realtimevfx: LoL missile anatomy](https://realtimevfx.com/t/anatomy-of-a-league-of-legends-missile-part-2-what-are-we-communicating-with-our-vfx/13062)). Use round, upward shapes with slow rhythm. |
| 9 | **Environmental ambience** | Loop | Low-density motes/dust/embers, fog cards, falling leaves/snow/rain, god-ray cards, occasional accent | Continuous | Regular, flowing rhythm ([VFX Apprentice: timing](https://www.vfxapprentice.com/blog/the-soul-of-effects-what-is-timing-in-vfx)). Must be low-attention and low-cost. Use LightInfluence > 0 so it sits in the world lighting. |
| 10 | **UI / screen VFX** | Either | Screen flash, vignette pulse, edge glow, speed lines, damage tint, UI burst | 0.1–0.5 s for hits; loops for states | Never cover the crosshair or critical HUD. Halo's muzzle flashes are authored to seldom overlap the crosshair ([Game Developer: ludology of VFX](https://gamedeveloper.com/design/vfx-as-game-design-tools-the-ludology-of-vfx-in-god-of-war-ragnarok-and-halo-infinite)). |
| 11 | **Hit-spark / impact** | One-shot | Contact flash/star (1–3 f), directional spark spray, small ring, hit-flash on target, optional hit-stop, micro shake | 0.15–0.4 s | Must appear "exactly at the same time" damage is dealt ([VFX Apprentice: timing](https://www.vfxapprentice.com/blog/the-soul-of-effects-what-is-timing-in-vfx)). |
| 12 | **Death / dissolve** | One-shot | Edge-glow dissolve (erosion) on the mesh, ember/ash particles shedding upward, final puff, residue decal | 0.6–2.0 s | Uses alpha erosion (black-point fade) on textures ([vfxdoc textures](https://vfxdoc.readthedocs.io/en/latest/textures/overview/)). |

### 1.2 Phase model every branch maps onto

All branches decompose into up to five phases. The enhancer should name the phases explicitly in the spec:

`TELEGRAPH (optional) → ANTICIPATION / CHARGE → RELEASE / IMPACT → SUSTAIN (loops only) → DISSIPATION / RESIDUE`

An ADSR envelope (attack, decay, sustain, release) is an equivalent framing used in VFX documentation. Release can carry emphasis, for example the puff when a flamethrower shuts off ([vfxdoc: authoring VFX](https://vfxdoc.readthedocs.io/en/latest/vfx/authoringvfx/)).

---

## 2. The professional VFX brief / spec template

No public studio template was found. The fields below are synthesized from Riot's visual-hierarchy practice, where designers rate each spell's importance 1–10, separately for caster, allies and enemies ([realtimevfx: LoL missile anatomy](https://realtimevfx.com/t/anatomy-of-a-league-of-legends-missile-part-2-what-are-we-communicating-with-our-vfx/13062)); from game-art brief guidance, which says to state the player-facing purpose in one sentence and to include engine constraints ([Game Developer: crafting the perfect game art brief](https://www.gamedeveloper.com/design/crafting-the-perfect-game-art-brief)); and from the readability literature cited throughout.

```yaml
vfx_spec:
  id: fire_sword_slash_t3
  one_line_purpose: "Player's heavy fire slash; must read as a frontal 120° cone hit within 4 studs."
  branch: slash            # §1 taxonomy
  sub_phases: [anticipation, swing_arc, hit_spark, dissipation]
  gameplay:
    role: payoff            # telegraph | payoff | state | feedback | ambience
    hitbox: {shape: cone, angle_deg: 120, range_studs: 4}
    importance: {caster: 6, ally: 3, enemy: 8}   # 1-10, Riot-style visual hierarchy
    must_be_dodgeable: false
    viewpoint_variants: false   # different look for caster vs enemies?
  look:
    element: fire
    faction_or_team_color: null
    style: stylized_toon     # stylized_toon | anime | semi_real | realistic | pixel | low_poly
    shape_language: sharp_crescent   # sharp/angular = aggressive; round = benign
    palette: {core: "#FFF6D0", mid: "#FF8A1F", edge: "#C2260B", smoke: "#2A1A14"}
    value_structure: "bright core, mid body, dark smoke backing"
    references: []
  intensity_tier: T3_rare    # §6
  timing:
    total_s: 0.55
    anticipation_s: 0.08
    impact_frame: 3          # @30fps, relative to release
    dissipation_s: 0.35
    loop: false
    easing: "ease-out on scale, fast-in/slow-out on alpha"
  camera:
    distance: third_person_mid   # first_person | third_person_close | third_person_mid | top_down | cinematic
    screen_fx: {shake: light, flash: none, hitstop_ms: 40}
  platform_budget:
    target: roblox
    devices: [pc, mobile]
    max_emitters: 6
    max_particles_alive: 120
    textures: {max_px: 1024, flipbooks: 1}
  deliverables:
    blender: [slash_arc_flipbook_8x8.png]
    after_effects: [hitspark_flipbook_4x4.png]
    roblox: [VFX/FireSlash (Attachment tree + emitters + trail), play() Luau module]
  acceptance:
    - "Reads at 60 studs on a bright and a dark map"
    - "No layer lives longer than 0.6 s except smoke"
    - "Mobile: <=100 particles/s aggregate"
```

**Field notes**
- **Telegraph vs payoff** decides everything downstream. Telegraphs are low-noise, have a hard-edged footprint, and are long enough to react to. Payoffs are short and peak early.
- **Reaction floor for telegraphs:** anticipation should begin at least **0.25 s** before a critical effect so the player notices it; add **0.4 s** if a player reaction is required, giving a **≥0.65 s** minimum ([vfxdoc: authoring VFX](https://vfxdoc.readthedocs.io/en/latest/vfx/authoringvfx/)).
- **Importance per viewpoint:** Riot shows some indicators only to the caster and the affected targets to reduce clutter ([realtimevfx: LoL missile anatomy](https://realtimevfx.com/t/anatomy-of-a-league-of-legends-missile-part-2-what-are-we-communicating-with-our-vfx/13062)). In Roblox this maps to client-only rendering (LocalScript) versus replicated effects.
- **Distance scaling:** God of War's Fast Travel Door particulates grow as the player moves away so the door stays readable from afar ([Game Developer: ludology of VFX](https://gamedeveloper.com/design/vfx-as-game-design-tools-the-ludology-of-vfx-in-god-of-war-ragnarok-and-halo-infinite)). The camera-distance field should drive minimum on-screen size.

---

## 3. Timing principles

### 3.1 The three-beat curve
| Beat | What happens | Guidance |
|---|---|---|
| **Anticipation / cast / charge** | Energy gathers, inward motion, rising brightness, telegraph appears | "Brief, rapid wind-up to alert the opponent" ([VFX Apprentice: LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)). Instant effects skip it and start at peak intensity ([VFX Apprentice: timing](https://www.vfxapprentice.com/blog/the-soul-of-effects-what-is-timing-in-vfx)). |
| **Release / impact / pop** | Peak value and saturation, the flash frame, shockwave launches | Fully active within the **first 25%** of the lifespan ([VFX Apprentice: LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)). For hits, synchronize exactly with the damage frame. |
| **Dissipation / follow-through / erosion** | Elements decelerate, desaturate, darken, erode; smoke lingers | "Dissipate them gracefully" by reducing intensity before ending ([VFX Apprentice: timing](https://www.vfxapprentice.com/blog/the-soul-of-effects-what-is-timing-in-vfx)). Natural dissipation usually beats a blink-out for big moments ([gamedev.net / Sparkball](https://gamedev.net/news/5168/)) (secondary). |

### 3.2 Default ratios (rule of thumb)
For one-shots without a gameplay telegraph, use **~15–25% anticipation / ~5–10% impact peak / ~65–80% dissipation** of total duration. With a telegraph, the telegraph is a separate phase sized by the reaction floor in §2.

At 30 fps:

| Element | Frames |
|---|---|
| Flash / hit-star | 1–3 f, single hold allowed (the "impact frame") |
| Shockwave expansion | 4–8 f, ease-out (fast start, slow end) |
| Spark life | 6–15 f, with drag |
| Smoke | 20–60 f, slowest; rises at a near-constant speed ([vfxdoc](https://vfxdoc.readthedocs.io/en/latest/vfx/authoringvfx/)) |

Stagger layer starts by **2–3 frames** to avoid everything firing at once ([realtimevfx frag breakdown](https://realtimevfx.com/t/stylized-frag-launcher-explosion-overwatch-inspiration-breakdown-posted/1894?page=2)).

### 3.3 Easing and motion character
- **Never linear** on scale or alpha for payoffs. Linear timing "ruins" immersion ([VFX Apprentice: LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)).
- **Logarithmic growth:** explosions grow quickly then slowly, and the lingering final size lets players register the radius ([Game Developer: ludology of VFX](https://gamedeveloper.com/design/vfx-as-game-design-tools-the-ludology-of-vfx-in-god-of-war-ragnarok-and-halo-infinite)).
- **Debris:** strong initial momentum that is killed by drag and gravity ([vfxdoc](https://vfxdoc.readthedocs.io/en/latest/vfx/authoringvfx/)). In Roblox: high `Speed`, `Drag` around 0.1–0.3 s (half-life), negative-Y `Acceleration`.
- **Tempo carries emotion:** faster than a heartbeat reads as aggressive, so attacks should be fast; heal effects should pulse at less than 60 BPM ([VFX Apprentice: timing](https://www.vfxapprentice.com/blog/the-soul-of-effects-what-is-timing-in-vfx)).
- **Rhythm types:** use regular rhythm for loops and ambience; use disruptive rhythm, with intensity varying over life, for one-shots. A fireball has rhythm during build-up, an impulse on cast, rhythm during travel and an impulse on hit ([VFX Apprentice: timing](https://www.vfxapprentice.com/blog/the-soul-of-effects-what-is-timing-in-vfx)).
- **Hit-stop / hold frames:** 2–6 frames (≈30–100 ms) of freeze or hold at impact adds weight in melee **(rule of thumb)**. It must be a gameplay decision, because it delays inputs.
- **Variation (3-3-3 rule):** vary size (S/M/L), speed (fast/moderate/slow) and rhythm (jerky/syncopated/continuous) across sub-emitters. Colour, brightness and lifetime are extra axes ([vfxdoc](https://vfxdoc.readthedocs.io/en/latest/vfx/authoringvfx/)).

---

## 4. Shape language and readability

### 4.1 Hierarchy rules
- **Primary vs secondary:** the primary element has high value, a clear silhouette, high opacity and a sharp focal point. Secondaries have lower values, reduced opacity, simpler blurred shapes and subtle motion ([VFX Apprentice: LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)).
- **"If everything is important, nothing is important"** ([realtimevfx: LoL missile anatomy](https://realtimevfx.com/t/anatomy-of-a-league-of-legends-missile-part-2-what-are-we-communicating-with-our-vfx/13062)).
- **Scale of importance:** "spells that do more damage should be bigger, brighter, and more threatening" (same source). High-damage spells are brighter and more saturated ([Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)).
- **Hitbox match:** the visible footprint equals the gameplay footprint. Ultimates may feel huge but must stay bound to their ground-level gameplay space ([VFX Apprentice: LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)).
- **Noise budget:** "noise should be kept minimal". Big effects may be noisier, but only to a degree ([Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)).
- **Function-shared language:** abilities with the same function share visual grammar. For example, a root is a ring on the floor plus a cylinder rising from the target ([realtimevfx: LoL missile anatomy](https://realtimevfx.com/t/anatomy-of-a-league-of-legends-missile-part-2-what-are-we-communicating-with-our-vfx/13062)).
- **Shape identifies the source:** Halo's muzzle flashes have distinct shapes per weapon, and long forward flashes show the aim direction ([Game Developer: ludology of VFX](https://gamedeveloper.com/design/vfx-as-game-design-tools-the-ludology-of-vfx-in-god-of-war-ragnarok-and-halo-infinite)).

### 4.2 Shape-to-meaning table (rule of thumb, widely taught)
| Shape | Reads as | Use for |
|---|---|---|
| Sharp, angular, spiky, triangles | Danger, aggression, speed | Attacks, lightning, crits, shadow |
| Round, soft, circles, bubbles | Safety, benign, healing | Heal, shields, pickups, water |
| Squares, hard rectangles, hex grids | Stability, tech, constructed | Sci-fi shields, barriers, UI |
| Spirals, swirls, inward motion | Gathering, magic, summoning | Charge-ups, portals, arcane |
| Upward motion | Buff, release, ascension | Heals, buffs, holy |
| Downward motion | Debuff, weight, doom | Curses, poison drips, slows |

### 4.3 Value and colour hierarchy
- **Value range:** avoid 0% black and 100% white in the body. Paint the body in mid values and reserve the highest spikes for the instant flash or core ([VFX Apprentice: LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)).
- **Saturation zoning:** environment low and muted; UI controlled; VFX gets the widest and highest saturation so it cuts through (same source).
- **Dominant/accent ratio:** one hue drives the theme. The complementary accent is desaturated and limited to small highlights. Two equal saturated complements create noise (same source).
- **Hue-shift the gradient:** a common recipe is hot to cool over the lifetime (white-yellow core, then orange, red, dark), so no layer is a flat single hue **(rule of thumb)**.
- **Leading edge:** for projectiles, make the leading edge the brightest, highest-contrast area and place it next to dark low-frequency values (same source).
- **Contrast against the environment:** test in the real game lighting and maps, not on a grey preview. "A sprite based effect on its own VERY rarely look[s] good" ([80.lv: real-time VFX production tips](https://80.lv/articles/real-time-vfx-production-tips/)).
- **Hand-drawn shapes:** avoid photographic textures and noisy procedural detail for stylized games, and avoid stacking contradictory alpha shapes that muddy the silhouette ([VFX Apprentice: LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)).

---

## 5. Element colour / material recipes

Hex values are starting points **(rule of thumb)**. "Gradient over lifetime" maps directly to a Roblox `ColorSequence` on a grayscale texture.

| Element | Core to edge to end gradient (over life) | Textures / shapes | Motion character | Blend notes |
|---|---|---|---|---|
| **Fire** | `#FFF7D6` → `#FFC23A` → `#FF6A13` → `#B3200A` → smoke `#2B2220` | Flame-licks flipbook, soft blobs, embers (dots/streaks), smoke puffs | Upward buoyancy, turbulent, fast flicker; embers drift up with drag | Additive flames over an alpha-blended dark smoke backing |
| **Ice / frost** | `#FFFFFF` → `#BFF3FF` → `#5CC8F2` → `#2E6FA8` | Shards (angular), crystals, frost-crack decal, cold mist | Sharp snaps in, slow fall-out, minimal turbulence; shards fall with gravity | Mostly alpha with additive glints; frost leans blue ([VFX Apprentice](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)) |
| **Lightning / shock** | `#FFFFFF` → `#E6E0FF` → `#8A7CFF` (or cyan `#6FE8FF`) | Branching bolt flipbook, arc beams, spark dots | Instant, jittery, 1–2 frame flicker; Beam texture swapped rapidly | Additive; Halo's Shock spans pale to deep blue ([Game Developer](https://gamedeveloper.com/design/vfx-as-game-design-tools-the-ludology-of-vfx-in-god-of-war-ragnarok-and-halo-infinite)) |
| **Poison / acid** | `#E8FF6B` → `#8BE03A` → `#3F8F2A` → `#2A3A1A` (alt purple `#9B4DFF`) | Bubbles, drips, sickly cloud, goo splats | Slow, bubbling, downward drips, lingering cloud | Alpha-heavy; keep separate from heal green with yellow-shift and bubble shapes |
| **Water** | `#FFFFFF` → `#9FE7FF` → `#2D9CDB` → `#1B4F8A` | Splash flipbook, droplets, ripple rings, foam | Arcs with gravity, splash crowns, ripple rings on ground | Alpha with additive highlights; LightInfluence > 0 helps it sit in the world |
| **Earth / rock** | `#D9C3A0` → `#8C6A46` → `#4A3426` | Rock chunks (mesh), dust clouds, cracks decal | Heavy, short, upward burst then gravity; dust lingers low | Alpha only (no additive); needs dust for weight |
| **Wind / air** | `#FFFFFF` (alpha 0.6) → `#D8F6F0` → transparent | Thin streak lines, swirl ribbons, leaves | Fast, curving arcs, spirals; low opacity | Alpha, very low value contrast; carried mostly by motion |
| **Holy / light** | `#FFFFFF` → `#FFF1B0` → `#FFD35A` → `#F2A93B` | God-ray cards, feathers, crosses/rings, soft orbs | Descending pillar then upward motes; slow, calm | Additive, soft, gold accents; avoid pure white on the body |
| **Shadow / void** | `#E9D8FF` (core rim) → `#7A3CFF` → `#2B0B4F` → `#0A0610` | Tendrils, wispy smoke, inverted rims, cracks | Inward pull, slow creep, sudden snaps | Alpha-blended dark body plus a thin bright rim (dark effects need a bright edge to read) |
| **Arcane / magic** | `#FFFFFF` → `#FF9CF2` → `#B14DFF` → `#3D1A8F` | Runes, glyph circles, star sparkles, swirls | Orbiting, counter-rotating rings, spirals | Additive; God of War separates similar purples with hue shifts and accents ([Game Developer](https://gamedeveloper.com/design/vfx-as-game-design-tools-the-ludology-of-vfx-in-god-of-war-ragnarok-and-halo-infinite)) |
| **Nature / life** | `#F3FFD6` → `#9BE564` → `#3FAF4F` → `#24703A` | Leaves, petals, vines, pollen motes | Gentle drift, upward, swaying; slow tempo | Alpha leaves plus additive pollen; overlaps heal, so differentiate with leaf shapes |
| **Tech / sci-fi** | `#FFFFFF` → `#7FF9FF` → `#18B8FF` → `#0A3D7A` (or orange `#FF8A00`) | Hex grids, scanlines, hard-edged rings, glitch blocks, beams | Precise, linear-snapped, stepped animation, glitch flicker | Additive, crisp edges; stepped (not smooth) easing reads as "digital" |

Universal recipe: **author textures in grayscale/white, colour with the lifetime gradient.** This also follows Roblox guidance to tint one texture rather than upload per-colour variants ([Performance: improve](https://create.roblox.com/docs/performance-optimization/improve)).

---

## 6. Intensity / quality tiers (the "premium" scaler)

The enhancer should let users pick, or infer, a tier. Tiers scale **layer count, secondary motion, screen presence, duration and budget** together. A higher tier must still obey hierarchy: the extra layers are secondaries, never competing primaries.

| Tier | Typical use | Layers | Additions over the previous tier | Screen FX | Budget (Roblox, rule of thumb) |
|---|---|---|---|---|---|
| **T1 Common / Basic** | Basic attack, minor pickup | 2–3 (core + body + 1 secondary) | n/a | None | ≤3 emitters, ≤40 particles alive |
| **T2 Uncommon / Enhanced** | Standard ability | 4–5 | Glow halo, sparks with drag, smoke or residue, colour gradient over life | Tiny shake on hit | ≤5 emitters, ≤80 alive |
| **T3 Rare / Hero** | Signature ability | 6–8 | Shockwave/ring, ground decal, dynamic light flash, flipbook body, staggered timing, 2+ particle sizes (3-3-3 variation) | Light shake, brief hit-stop | ≤8 emitters + 1 light, ≤150 alive |
| **T4 Epic / Ultimate** | Ultimate, boss attack | 9–14 | Anticipation charge phase, distortion substitute, debris (mesh), secondary-motion (orbiting motes, embers), mesh slash/shock, residue lingering, sub-bursts (2–3 waves) | Shake + screen flash/vignette, short FOV punch | ≤12 emitters + 2 lights, ≤250 alive; mobile fallback |
| **T5 Legendary / Mythic** | Cinematic, finisher, legendary skin | 15–20+ | Multi-stage narrative (intro → climax → outro), bespoke flipbooks from Blender sims, colour-shift between phases, environmental reaction (ground cracks, lighting change), camera choreography | Full: shake curve, colour-correction pulse, blur, hit-stop | Explicit LOD tiers; desktop-only extras gated by quality level |

**How pros scale up (in priority order):**
1. Sharpen the timing first (anticipation and impact contrast) before adding layers.
2. Add a **secondary motion** layer (embers, orbiting motes) with different speed and size (3-3-3).
3. Add **grounding**: decal, debris, dust, light flash. Camera shake, decals and debris ground an effect but should be limited so they don't overwhelm ([80.lv: production tips](https://80.lv/articles/real-time-vfx-production-tips/)).
4. Add **custom flipbooks** (Blender sims, AE stylized frames) to replace generic sprites.
5. Add **screen-space and camera** response, for top tiers only.
6. Add **multi-stage structure** (sub-bursts, phase colour shift), for top tiers only.

**Skins rule:** a premium variant must stay **at least as clear** as the base and must not change the gameplay silhouette ([Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)).

---

## 7. Blender ↔ After Effects pipeline

### 7.1 Division of labour
| Task | Blender | After Effects | Why |
|---|---|---|---|
| Fluid/smoke/fire sims (Mantaflow), volumetrics | ✅ | n/a | True 3D volume and lighting; render to flipbook |
| Rigid-body debris, shattered rocks, mesh shards | ✅ | n/a | Also exportable as meshes for Roblox MeshParts |
| Slash-arc meshes, shockwave rings, swirl meshes, cylinders | ✅ | n/a | UV-ready meshes with gradient UVs |
| Geometry Nodes procedural shapes (lightning branches, runes in 3D) | ✅ | n/a | |
| Normal/light-direction renders for lit smoke sprites | ✅ | n/a | Larian fakes smoke volume this way ([PC Gamer](https://www.pcgamer.com/how-great-game-explosions-are-made)) |
| 2D stylized/anime FX (shape-layer bursts, toon flames, hand-drawn-look) | Possible (Grease Pencil) | ✅ | AE shape layers, Fractal Noise, Turbulent Displace |
| Noise/erosion textures, gradient ramps, seamless loops | Possible | ✅ | Fast iteration on 2D noise and loop offsetting |
| Glow, colour grading, edge cleanup, alpha matting | n/a | ✅ | Compositing strength |
| Sprite-sheet assembly (grid packing), padding between cells | ✅ (compositor/script) | ✅ (comp grid/script) | Either. Deterministic scripting in Blender or Python/PIL is simpler for exact grids (rule of thumb) |
| Preview/reference videos, look-dev boards | n/a | ✅ | |

Industry pattern: simulate expensive things offline and ship them as textures. "I can afford to render one out, and use it as a texture on some camera-facing sprite particles" ([80.lv: production tips](https://80.lv/articles/real-time-vfx-production-tips/)). Making a smoke sim loopable, then masking top and bottom to get a sprite-friendly ball, is the classic flipbook technique (same source).

### 7.2 Interchange formats
| Hand-off | Format | Settings |
|---|---|---|
| Blender render → AE comp | **OpenEXR (single or multilayer) image sequence** | 16-bit half (32-bit float for data passes), ZIP/PIZ lossless, RGBA, Film > Transparent. Blender says OpenEXR is recommended for intermediate files: "always stored in scene linear color spaces, without any data loss" ([Blender manual: colour management](https://docs.blender.org/manual/en/4.2/render/color_management.html)). |
| Render passes for comp | Multilayer EXR with Emission, Diffuse, Mist/Z, AO, **Cryptomatte** | Cryptomatte in multilayer EXR has historical reliability problems in AE's native effect: it works as a separate EXR but reports "no cryptomatte layers found" when part of a multichannel EXR ([Adobe community](https://community.adobe.com/t5/after-effects-discussions/exr-cryptomattes-unusable/m-p/14521618)) **(dated, re-verify)**. Safer: render Cryptomatte to its own EXR, or use simple object-index/holdout mattes. |
| Simple elements, no comp needed | PNG 8-bit RGBA sequence | Display-referred; view transform baked in. Fine for direct-to-texture. |
| Camera / 3D layout → AE | Not needed for sprite VFX; for comp alignment, export the camera (FBX/JSX via add-ons) | Covered by the Blender/AE researchers |
| Final game texture | **PNG RGBA, sRGB, straight (unpremultiplied) alpha** | Roblox accepts .png, .jpg, .tga, .bmp ([texture specs](https://create.roblox.com/docs/art/modeling/texture-specifications)). Unpremultiply in AE before export to avoid dark fringes **(rule of thumb)**. |
| Meshes → Roblox | FBX / OBJ (import via 3D Importer) | Mesh triangle limits apply **(unverified: check current import limits)** |

### 7.3 Colour space hand-off
- **Blender** renders scene-linear internally. The view transform (Standard / Filmic / **AgX**; Filmic is deprecated and superseded by AgX in 4.x, which handles saturated colours better) is applied for display and for saved **display formats only**. By default only renders are saved with the view transform applied. EXR stays linear ([Blender 4.0 manual](https://docs.blender.org/manual/en/4.0/render/color_management.html)).
- **Consequence for VFX:** AgX desaturates very bright saturated emission toward white. That is great for realism and bad for punchy stylized fire. For stylized game sprites, render with **Standard** view transform when baking PNGs directly, or comp from linear EXR and grade in AE **(rule of thumb)**.
- **After Effects** supports **OCIO colour management**. Set the Colour Engine to "OCIO color managed" in Project Settings, with a linear working space; AE 26.5 ships OCIO 2.5.1 with ACES 2.0 support ([Adobe: OCIO and ACES](https://helpx.adobe.com/after-effects/using/opencolorio-aces-color-management.html)). Use **32-bpc** to keep values above 1.0 ([Adobe community](https://community.adobe.com/t5/after-effects-beta-discussions/welcome-to-native-ocio-aces-support-in-after-effects/m-p/13603933)).
- **Simplest robust recipe (rule of thumb):** Blender EXR (linear Rec.709) → AE project in 32-bpc linear (or OCIO with `Linear Rec.709 (sRGB)` working space) → glow/grade → output **sRGB PNG** with straight alpha. Keep data passes (Z, crypto) uninterpreted.
- **Game target reminder:** Roblox textures are display-referred sRGB and are multiplied by `Color`, so the final sprite should usually be **grayscale/white with full value range** and get its colour from the ColorSequence.

### 7.4 Flipbook production spec (tool-agnostic)
- **Grid must match Roblox layouts:** 2×2, 4×4, 8×8, or Custom (`FlipbookSizeX/Y`). The texture pixel size must be an exact multiple of the grid ([ParticleEmitter API](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter.md)).
- **At 1024²:** 8×8 gives 64 frames of 128 px; 4×4 gives 16 frames of 256 px; 2×2 gives 4 frames of 512 px.
- **Frames vs duration:** Roblox plays at ≤30 fps. `OneShot` mode stretches the frames across the particle lifetime and ignores the framerate (same source), so 16 frames at 0.5 s lifetime is about 32 effective fps but is clamped visually by frame count.
- **Padding:** leave transparent spacing between frames; mip filtering may need more ([Roblox particle emitters](https://create.roblox.com/docs/effects/particle-emitters)). Use about 2–4 px per cell edge at 128 px cells **(rule of thumb)**.
- **Loops:** for `Loop` mode, the last frame must flow into the first. Make the sim loopable or crossfade the tail into the head in AE.
- **Centre the element** in every cell, with a consistent pivot. Fit the largest frame to about 90% of the cell, never touching edges.
- **Memory:** flipbooks cost memory, and low-memory devices automatically deactivate them ([Roblox particle emitters](https://create.roblox.com/docs/effects/particle-emitters)). Always design a single-frame fallback that still reads.

---

## 8. Roblox implementation (Luau run inside Studio via MCP)

The agent runs Luau in Studio through the user's Roblox Studio MCP server. That Luau creates the instance tree, sets properties and installs a playback module. Asset upload is partially manual (see §8.6).

### 8.1 Instance architecture (recommended convention)
```
ReplicatedStorage/RGVFX/<EffectName>  (Folder or Model, Attributes: Tier, Duration, Branch)
 ├─ Root (Part, Anchored, CanCollide=false, CanQuery=false, CanTouch=false, Transparency=1, Size small)
 │   ├─ Core (Attachment)
 │   │   ├─ Flash      (ParticleEmitter, Enabled=false, Attr EmitCount=1, EmitDelay=0)
 │   │   ├─ CoreGlow   (ParticleEmitter, Enabled=false, Attr EmitCount=3, EmitDelay=0)
 │   │   └─ Light      (PointLight, Enabled=false or Brightness=0)
 │   ├─ Sparks (Attachment) → ParticleEmitter (Attr EmitCount=25, EmitDelay=0.03)
 │   ├─ Ring   (Attachment, rotated so Y is up) → ParticleEmitter Orientation=VelocityPerpendicular or a flat MeshPart
 │   ├─ Smoke  (Attachment) → ParticleEmitter (Attr EmitCount=8, EmitDelay=0.06)
 │   ├─ BeamA0 / BeamA1 (Attachments) → Beam
 │   └─ TrailA0 / TrailA1 (Attachments) → Trail (for weapons, parented on the weapon)
 └─ (optional) Meshes: SlashArc (MeshPart), Shockwave (MeshPart) animated by TweenService
```
`EmitCount`, `EmitDelay` and `EmitDuration` attributes are a **community convention** used by Roblox VFX plugins such as vfxer ([vfxer attributes](https://vfxer.gitbook.io/plugin/attributes.md)). They are not engine API, but adopting them makes RGVFX output compatible with popular emit-plugins.

### 8.2 Core property cheat-sheet (verified semantics)
Source for all rows: [ParticleEmitter API (.md)](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter.md) and [Particle emitters guide](https://create.roblox.com/docs/effects/particle-emitters).

| Property | Semantics / limits | Spec mapping |
|---|---|---|
| `Texture` | rbxassetid of the **image** (not decal) | Grayscale sprite or flipbook |
| `Rate` | particles/s while `Enabled`. Guidance: ≤400/s, ≤100/s on mobile | Loops only; one-shots use `Emit(n)` with `Enabled=false` |
| `Lifetime` | NumberRange; **capped at 20 s**; 0 prevents emission | Phase duration |
| `Speed`, `SpreadAngle` | NumberRange; Vector2 degrees per axis | Burst force, cone width (180,180 = omni) |
| `Size`, `Transparency`, `Squash` | NumberSequence over life; ≤20 keypoints; envelope gives per-particle randomness; Squash + = taller/narrower | Ease curves live here: front-load the peak |
| `Color` | ColorSequence over life (20-keypoint cap reported, [third-party doc](https://blupo.github.io/Color/api/gradient)) | Element gradient from §5 |
| `LightEmission` | 0 = normal blend, **1 = additive**; does not light surroundings (use PointLight) | Core/glow/sparks = 1; smoke/debris = 0 |
| `LightInfluence` | 0 = unaffected by world light. **Default 1 when inserted in Studio, 0 via `Instance.new`** | Energy FX 0; ambient/rain/smoke 0.3–1 |
| `Brightness` | Scales emission **only when LightInfluence = 0** | Push cores above 1 for punch (interaction with Bloom (unverified)) |
| `ZOffset` | Studs toward (+) or away (−) from camera without size change | Layer ordering: core +0.5, smoke −0.5 |
| `Orientation` | FacingCamera (default), FacingCameraWorldUp, VelocityParallel, VelocityPerpendicular | Streak sparks = VelocityParallel; ground rings = VelocityPerpendicular |
| `Drag` | **Half-life in seconds** of velocity (exponential) | Sparks 0.1–0.3 s (rule of thumb) |
| `Acceleration` | Vector3 constant force | Gravity on debris, buoyancy on fire/smoke |
| `TimeScale` | 0–1 playback speed | Global slow-mo / hit-stop on the effect |
| `LockedToPart` / `VelocityInheritance` | Move with parent / inherit fraction of velocity. The docs suggest VelocityInheritance=1 is often better | Auras = locked; trails of embers = inheritance 0.3–1 |
| `EmissionDirection`, `Shape`, `ShapeStyle`, `ShapeInOut`, `ShapePartial` | Box/Sphere/Cylinder/Disc; Volume or Surface; Inward/Outward/InAndOut. **Sphere/Cylinder misbehave when parented to an Attachment, so use a BasePart parent** | Rings: Disc + Surface + Outward; implosion: Sphere + Inward |
| `Flipbook*` | Layouts 2×2/4×4/8×8/Custom; modes Loop / OneShot (stretches over lifetime) / PingPong / Random (crossfade); `FlipbookFramerate` ≤30; `FlipbookStartRandom` | §7.4 |
| `Rotation`, `RotSpeed` | NumberRanges in degrees | Random rotation kills repetition |
| Methods | `Emit(count)` (default 16), `Clear()` | One-shot playback |

**Beam:** `Attachment0/1` are required. `Width0/1` are in studs (values below 0 reset to 0). `CurveSize0/1` drive a cubic Bézier: P1 sits CurveSize0 studs along +X of Attachment0, and P2 sits CurveSize1 along −X of Attachment1. Also `Segments`, `FaceCamera`, `TextureMode` (Wrap/Static repeat per TextureLength studs; Stretch repeats TextureLength times), `TextureSpeed` scroll, `ZOffset` for stacking beams, and `LightEmission`/`LightInfluence`/`Brightness` ([Beams guide](https://create.roblox.com/docs/effects/beams); [Beam API](https://create.roblox.com/docs/reference/engine/classes/Beam)).

**Trail:** two attachments, whose separation sets the width. Also `Lifetime` (shorter gives a shorter trail), `MinLength`, `MaxLength`, `WidthScale` (NumberSequence), `FaceCamera`, `TextureMode`/`TextureLength`, colour/transparency sequences, and `Clear()` ([Trails guide](https://create.roblox.com/docs/effects/trails); [Trail API](https://create.roblox.com/docs/reference/engine/classes/Trail)).

### 8.3 Luau patterns an agent should generate

**Build an emitter from a spec layer** (runs in Studio via MCP):
```lua
local function seq(points) -- points: {{t, v[, env]}, ...}  (<=20 keypoints)
	local kps = {}
	for _, p in ipairs(points) do
		table.insert(kps, NumberSequenceKeypoint.new(p[1], p[2], p[3] or 0))
	end
	return NumberSequence.new(kps)
end

local function cseq(points) -- {{t, Color3}, ...}
	local kps = {}
	for _, p in ipairs(points) do table.insert(kps, ColorSequenceKeypoint.new(p[1], p[2])) end
	return ColorSequence.new(kps)
end

local pe = Instance.new("ParticleEmitter")
pe.Name = "Sparks"
pe.Enabled = false                      -- one-shot: driven by Emit()
pe.Texture = "rbxassetid://<IMAGE_ID>"  -- image id, not decal id
pe.LightEmission = 1                    -- additive
pe.LightInfluence = 0                   -- NOTE: Instance.new defaults this to 0 anyway
pe.Brightness = 2
pe.Lifetime = NumberRange.new(0.2, 0.45)
pe.Speed = NumberRange.new(25, 45)
pe.SpreadAngle = Vector2.new(35, 35)
pe.Drag = 0.15
pe.Acceleration = Vector3.new(0, -30, 0)
pe.Orientation = Enum.ParticleOrientation.VelocityParallel
pe.Size = seq({{0, 0.35, 0.1}, {0.2, 0.25}, {1, 0}})
pe.Squash = seq({{0, 1.5}, {1, 0.5}})
pe.Transparency = seq({{0, 0}, {0.7, 0.2}, {1, 1}})
pe.Color = cseq({{0, Color3.fromHex("FFF7D6")}, {0.3, Color3.fromHex("FFC23A")}, {1, Color3.fromHex("B3200A")}})
pe.ZOffset = 0.3
pe:SetAttribute("EmitCount", 25)
pe:SetAttribute("EmitDelay", 0.03)
pe.Parent = sparksAttachment
```

**Playback module (runtime, client-side for responsiveness):**
```lua
local VFX = {}
function VFX.play(template: Instance, cf: CFrame, parent: Instance?)
	local fx = template:Clone()
	local root = fx:FindFirstChild("Root") :: BasePart
	root.CFrame = cf
	fx.Parent = parent or workspace
	local maxLife = 0
	for _, d in ipairs(fx:GetDescendants()) do
		if d:IsA("ParticleEmitter") then
			local delay = d:GetAttribute("EmitDelay") or 0
			local count = d:GetAttribute("EmitCount") or 10
			task.delay(delay, function() d:Emit(count) end)
			maxLife = math.max(maxLife, delay + d.Lifetime.Max)
		elseif d:IsA("PointLight") then
			-- flash light: tween Brightness down quickly
		end
	end
	-- Emit() does not yield: do NOT destroy immediately or particles vanish
	game:GetService("Debris"):AddItem(fx, maxLife + 0.1)
	return fx
end
return VFX
```
Destroying the effect right after `Emit()` cuts the burst, because `Emit()` does not yield. This is a common DevForum pitfall ([DevForum discussion via search](https://devforum.roblox.com/t/particles-not-emitting-when-using-emit/3675063)). The official explosion tutorial uses the `Enabled=false` + `Emit(100)` pattern, with Lifetime 0.2–0.6, Speed 20–40, SpreadAngle 180,180 and Drag 10 ([Roblox explosion tutorial](https://create.roblox.com/docs/tutorials/use-case-tutorials/vfx/use-particles-for-explosions)).

**Non-particle layers in Roblox:**
- **Mesh slash / shockwave:** a MeshPart (from Blender) with a texture, animated by TweenService on `Size`, `CFrame` and `Transparency`. Scrolling UV requires a `Texture` instance with `OffsetStudsU/V` tweened **(rule of thumb)**.
- **Light flash:** a PointLight with Brightness/Range tweened down over 0.1–0.3 s. Shadows are expensive; the engine disables them below quality level 4 ([Performance: improve](https://create.roblox.com/docs/performance-optimization/improve)).
- **Hit flash on target:** a `Highlight` instance tweened (FillTransparency) **(rule of thumb)**.
- **Camera shake / screen FX:** client LocalScript offsets on `Camera.CFrame`, plus `ColorCorrectionEffect` / `BlurEffect` tweened briefly.
- **Distortion / heat haze:** Roblox particles have no refraction shader **(unverified, believed true)**. Substitute low-opacity wavy alpha sprites or skip it. The enhancer must not promise true distortion.
- **Bloom:** `BloomEffect` under Lighting is game-wide. Do not add it per effect; note it as a scene recommendation.

### 8.4 Performance budgets (Roblox)
- Rate ≤400/s desktop and ≤100/s mobile, kept as low as possible. Large particles raise fill-rate cost, and overlapping transparent layers increase overdraw ([Particle emitters](https://create.roblox.com/docs/effects/particle-emitters)).
- Particles, decals and textures don't batch and add draw calls. "Property changes to ParticleEmitters can have a dramatic impact on performance", so avoid per-frame property tweening of emitters and prefer pre-authored sequences ([Performance: improve](https://create.roblox.com/docs/performance-optimization/improve)).
- Texture memory follows pixel count: 1024² is 4× the memory of 512². Most images need at most 512², and minor images should be under 256². Upload each asset once, because duplicates load separately (same source).
- Test at the lowest and highest Editor Quality Level ([Beams guide](https://create.roblox.com/docs/effects/beams)).
- Texture size ceiling: texture-spec docs state support up to 4096² but also limit texture maps to 1024², and community reports say uploads are downscaled to 1024² ([texture specs](https://create.roblox.com/docs/art/modeling/texture-specifications); [DevForum](https://devforum.roblox.com/t/why-is-the-max-image-resolution-1024x1024/1679078)). **Author at 1024² max for particles/flipbooks.**
- Suggested per-tier budgets are in §6 **(rule of thumb)**.

### 8.5 What commonly fails in Roblox VFX
| Failure | Cause | Fix |
|---|---|---|
| Texture shows as blank or grey | Decal ID used instead of image ID in script | Resolve to the image asset ID; the Properties window converts automatically, scripts don't ([Open Cloud assets guide](https://create.roblox.com/docs/cloud/guides/usage-assets); [DevForum](https://devforum.roblox.com/t/provide-a-stable-open-cloud-api-to-get-an-image-id-from-a-decal-id/3594046)) |
| Particles too dark at night or indoors | `LightInfluence = 1` (Studio-insert default) | Set 0 for energy FX |
| Burst never appears | Effect destroyed right after `Emit()`, or the emitter not yet parented to workspace | Delay cleanup by the max lifetime; parent first |
| Flipbook plays as the whole sheet | Layout not set, or texture size not an exact grid multiple (`FlipbookIncompatible`) | Set `FlipbookLayout`; use 1024² sheets |
| Flipbook missing on phones | Low-memory clients disable flipbooks | Single-frame fallback must read |
| Sphere/Cylinder shape wrong | Emitter parented to an Attachment | Parent those shapes to a BasePart |
| Additive layer invisible on bright sky/snow | Additive adds to an already-bright background | Add an alpha-blended dark backing layer (smoke, `LightEmission=0`) under the core |
| Beam/Trail invisible from some angles | Flat 2D ribbon | `FaceCamera = true` (or cross two beams) |
| Effect lags behind a fast character | World-space particles | `LockedToPart` or `VelocityInheritance` |
| Mobile flicker or missing particles | Lower particle caps on mobile | Lower Rate/Lifetime/area ([Particle emitters](https://create.roblox.com/docs/effects/particle-emitters)) |

### 8.6 Manual steps the user must do (cannot be fully automated via MCP)
1. **Uploading textures and meshes.** Images become Roblox assets only after upload: via Studio's Asset Manager / 3D Importer (user-driven), or via the **Open Cloud Assets API** (HTTP, needs an API key with asset-write permission; ≤20 MB per call; decal types .png/.jpeg/.bmp/.tga) ([Open Cloud assets guide](https://create.roblox.com/docs/cloud/guides/usage-assets); [rblx-open-cloud docs](https://rblx-open-cloud.readthedocs.io/en/latest/creator.html)). The skill can automate the Open Cloud path only if the user provides an API key and creator ID. Never hard-code keys.
2. **Moderation.** Uploaded images go through moderation; results surface as a `moderationResult` state. An asset may be unusable until approved, so the skill should poll or ask the user to confirm (exact moderation flow (unverified)).
3. **Decal → image ID resolution.** Decal uploads create a separate Image asset; scripts need the image ID (see §8.5).
4. **`AssetService:CreateAssetAsync`** exists in Luau (needs the AssetCreateUpdate capability). The only documented example uploads a Mesh; Image support and Studio/plugin context are **(unverified)** ([AssetService API](https://create.roblox.com/docs/reference/engine/classes/AssetService)).
5. **Placeholder strategy:** until IDs exist, build with placeholder IDs or Roblox's built-in textures (e.g. the tutorial's `rbxassetid://6101261905`), store the intended filename as an attribute (`SourceFile`), and swap IDs when the user reports the upload.
6. **Publishing and testing on device:** the user must publish and test on real mobile hardware; Studio quality-level emulation is only approximate.

---

## 9. Prompt / brief failure modes and sensible defaults

### 9.1 What vague requests lack (what a senior artist always clarifies or defaults)
| Missing field | Why it matters | Enhancer default if unstated |
|---|---|---|
| Gameplay role (telegraph / payoff / state / ambience) | Changes timing, noise budget and hitbox treatment | Infer from verbs: "slash/explode/hit" = payoff; "aura/buff" = state loop; "warning/charge" = telegraph |
| Branch / phases | "Fireball" implies muzzle + travel + impact | Expand to all phases of the branch (§1) |
| Hitbox / size in studs | Readability equals hitbox match | Slash 4–6 studs, AoE radius 8–12 studs, projectile head 1–2 studs **(rule of thumb; Roblox character ≈5 studs tall (unverified))** |
| Duration | "Too long" is the #1 failure | Use the §1 branch defaults; one-shots ≤1 s unless T4+ |
| Intensity tier | Drives layer count and budget | T2 for "basic", T3 default, T4 for "ultimate/boss", T5 for "legendary/cinematic" |
| Style | Stylized vs realistic changes textures and blend | Stylized toon for Roblox (dominant platform aesthetic) **(rule of thumb)** |
| Element / palette | Colour carries meaning | Map keywords to §5; unknown → arcane-neutral |
| Camera distance / view | Sets minimum on-screen size and detail level | Third-person mid (Roblox default camera) |
| Platform / devices | Mobile halves budgets | PC + mobile; design the mobile-safe version first, add desktop extras |
| Loop vs one-shot | Loop seam work, Rate vs Emit | Auras/ambience/beams-sustain = loop; everything else one-shot |
| Who sees it (caster / ally / enemy) | Client-only vs replicated | Combat payoffs replicated; UI/screen FX local only |
| References / mood words | Disambiguates style | Ask once if the tier is T4+; else proceed with defaults |

**Enhancer behaviour (mirrors the image-enhancer design):** preserve the user's nouns and adjectives verbatim, add only missing fields, mark every inferred value as a default in the spec, and append **patches** (below) for the branch.

### 9.2 Failure modes in finished VFX: append as patches
| Failure mode | Symptom | Patch (fix) |
|---|---|---|
| **Overdraw** | FPS drops when the effect covers the screen | Fewer, smaller particles; shorter lifetimes; fewer stacked large transparent layers ([VFX Apprentice](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips); [Roblox perf](https://create.roblox.com/docs/performance-optimization/improve)) |
| **Muddy / washed-out additive** | Effect turns into a white or flat blob | Dark alpha backing layer; lower brightness on secondaries; reserve peak value for the core; avoid 100% white body |
| **Unreadable / noisy** | Can't tell what or where it hits | One primary shape; secondaries lower in value and opacity; cut a layer before adding one |
| **Too long** | Clutters fights, hides targets | Cut dissipation; impact by 25% of life; "if FX feel long, they're way too long" |
| **No anticipation** | Hits feel cheap or unfair | Add a 0.1–0.3 s charge (≥0.65 s for dodgeable telegraphs) |
| **Linear timing** | Floaty, lifeless | Ease-out scale, front-loaded alpha, drag on velocity |
| **Popping** (spawn or kill) | Particles appear or vanish abruptly | Start Size/Transparency keys at 0/1 and fade in over the first 5–10% of life; end at transparency 1 |
| **Clipping into geometry** | Sprites cut by the ground or walls | ZOffset toward camera, raise the emitter, use ground decals for floor elements |
| **Loop seams** | Visible pulse or jump in loops | Loopable flipbooks (crossfade), `FlipbookStartRandom`, randomized Rotation/Lifetime ranges |
| **Banding** | Stepped gradients in soft glows | Author at 16-bit, dither before 8-bit PNG, avoid huge smooth gradients at low alpha **(rule of thumb)** |
| **Repetition / déjà-vu** | All particles identical | 3-3-3 variation, random rotation, size envelopes ([vfxdoc](https://vfxdoc.readthedocs.io/en/latest/vfx/authoringvfx/)) |
| **Hitbox mismatch** | "I dodged that" frustration | Size the hard edge to the hitbox; soft glow may extend but must fall off clearly |
| **Colour collision** | Heal reads as poison; ally reads as enemy | Distinct hue plus shape plus motion per meaning; team colours reserved |
| **Blobby sparks** | Sparks read as dots of light | Keep sparks a few pixels, stretched (VelocityParallel + Squash) ([realtimevfx](https://realtimevfx.com/t/looking-for-feedback-on-explosion-vfx/29528)) |
| **Perfectly round fireball** | Looks synthetic | Spiky smoke/dirt flipbooks around the edge (same source) |
| **Preview-only beauty** | Looks great on grey, bad in game | Validate on bright and dark maps in real lighting ([80.lv](https://80.lv/articles/real-time-vfx-production-tips/)) |
| **Dark fringes on sprites** | Black halos around alpha edges | Straight (unpremultiplied) alpha PNG; for additive grayscale sprites without alpha, use LightEmission=1 ([Roblox particle emitters](https://create.roblox.com/docs/effects/particle-emitters)) |

### 9.3 Per-branch default patch sets (to append automatically)
- **Slash:** match the arc to the swing path and hitbox; brightest leading edge; hit-spark synced to the damage frame; total ≤0.6 s.
- **Projectile:** brightest head; blurred, darker tail showing direction; muzzle + impact phases included; head size = collision radius.
- **AoE:** hard outline = exact radius; telegraph ≥0.65 s if dodgeable; fill low opacity; payoff peaks in the first 25%.
- **Aura:** pulse <60 BPM; low noise; seamless loop; does not hide the character silhouette.
- **Explosion:** flash 2–4 f; shockwave faster than smoke; smoke darkest and longest; stagger layers by 2–3 f; decal residue.
- **Beam:** core + sheath; scrolling texture; start/end flares; FaceCamera.
- **Heal:** green family, round and upward shapes, non-threatening, slow tempo.
- **Ambience:** LightInfluence > 0, low rate, regular rhythm, never competes with combat FX.
- **UI/screen:** never cover the crosshair or critical HUD; ≤0.3 s for hit flashes; local only.
- **Death/dissolve:** edge-glow erosion; embers upward; ends fully transparent; no pop.

---

## 10. Compact professional glossary

| Term | Meaning |
|---|---|
| **Additive blending** | Colour is added to the background; black = invisible. Roblox `LightEmission = 1`. |
| **Alpha blending** | Standard transparency; can darken. Roblox `LightEmission = 0`. |
| **Alpha erosion / dissolve / black-point fade** | Animating the alpha threshold so a texture appears to be eaten away ([vfxdoc textures](https://vfxdoc.readthedocs.io/en/latest/textures/overview/)). |
| **Anticipation / wind-up** | The pre-impact beat that signals what is coming. |
| **Billboard** | Camera-facing quad (`Orientation = FacingCamera`). |
| **Burst** | Instant emission of N particles (`Emit(n)`). |
| **Core** | Brightest, sharpest focal element. |
| **Cryptomatte** | Auto-generated ID mattes stored in EXR for compositing selection. |
| **Decal** | Projected or flat ground texture; also a Roblox asset type (with a separate image ID). |
| **Dissipation / follow-through** | Post-impact decay phase. |
| **Draw call** | One batch submitted to the GPU; particles don't batch well in Roblox. |
| **Drag** | Velocity damping; in Roblox, the half-life in seconds. |
| **Envelope** | Per-keypoint random range in a Roblox NumberSequence. |
| **Flipbook / sprite sheet / SubUV** | Grid of animation frames in one texture. |
| **Frame blending / motion vectors** | Interpolating flipbook frames for smoothness (Guerrilla / Klemen Lozar technique, [80.lv](https://80.lv/articles/learning-fx-workflow/)). |
| **Hit-stop / hit-pause** | Brief freeze at impact to add weight. |
| **Hitbox match** | The visual footprint equals the gameplay collision area. |
| **Impact frame** | The single peak frame (often a flash or held frame) at contact. |
| **Linear workflow / scene-linear** | Math done in light-linear values; display transform applied last. |
| **Loop seam** | Visible discontinuity where a loop restarts. |
| **Muzzle / cast** | Source-side burst when a projectile or spell launches. |
| **Noise (visual)** | Non-essential detail competing with the gameplay signal. |
| **Overdraw** | Pixels shaded multiple times by overlapping transparent layers. |
| **Premultiplied vs straight alpha** | Whether RGB is pre-multiplied by alpha; a mismatch causes fringes. |
| **Readability / clarity** | How quickly a player understands what, where and how dangerous. |
| **Residue** | Lingering leftovers (scorch, ash, puddle) after an effect. |
| **Secondary motion** | Supporting motion (embers, orbits) that adds life without leading. |
| **Shape language** | Meaning carried by shape (sharp = danger, round = safe). |
| **Shockwave** | Fast expanding ring/sphere at impact indicating force and radius. |
| **Silhouette** | The readable outline of the effect at a glance. |
| **Telegraph** | Warning indicator before a payoff, sized to the hitbox. |
| **Tier** | Intensity/quality level controlling layers, screen FX and budget. |
| **Value** | Lightness/brightness independent of hue; the main readability lever. |
| **View transform (AgX/Filmic/Standard)** | Blender's scene-to-display mapping; affects how bright saturated colour reads. |
| **VelocityParallel / Perpendicular** | Roblox particle orientations aligned to, or across, the motion direction (streaks, rings). |
| **ZOffset** | Roblox per-emitter depth nudge for layer ordering without resizing. |

---

## Sources (primary first)

**Roblox Creator Docs**
- ParticleEmitter API: https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter (and `.md`)
- Particle emitters guide: https://create.roblox.com/docs/effects/particle-emitters
- Beam API / guide: https://create.roblox.com/docs/reference/engine/classes/Beam, https://create.roblox.com/docs/effects/beams
- Trail API / guide: https://create.roblox.com/docs/reference/engine/classes/Trail, https://create.roblox.com/docs/effects/trails
- Explosion tutorial: https://create.roblox.com/docs/tutorials/use-case-tutorials/vfx/use-particles-for-explosions
- Performance (improve): https://create.roblox.com/docs/performance-optimization/improve
- Texture specifications: https://create.roblox.com/docs/art/modeling/texture-specifications
- NumberSequence (20 keypoints): https://create.roblox.com/docs/reference/engine/datatypes/NumberSequence
- AssetService: https://create.roblox.com/docs/reference/engine/classes/AssetService
- Open Cloud assets: https://create.roblox.com/docs/cloud/guides/usage-assets

**Studio / practitioner design sources**
- Riot VFX style guide announcement: https://nexus.leagueoflegends.com/en-us/2017/10/dev-leagues-vfx-style-guide/ (the public PDF link now redirects)
- Riot, Clarity in League: https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/
- realtimevfx, Anatomy of a LoL missile pt.2: https://realtimevfx.com/t/anatomy-of-a-league-of-legends-missile-part-2-what-are-we-communicating-with-our-vfx/13062
- VFX Apprentice, 10 LoL VFX style guide tips (secondary): https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips
- VFX Apprentice, Timing in VFX: https://www.vfxapprentice.com/blog/the-soul-of-effects-what-is-timing-in-vfx
- vfxdoc, Authoring VFX: https://vfxdoc.readthedocs.io/en/latest/vfx/authoringvfx/
- Game Developer, VFX as game design tools (GoW Ragnarök / Halo Infinite): https://gamedeveloper.com/design/vfx-as-game-design-tools-the-ludology-of-vfx-in-god-of-war-ragnarok-and-halo-infinite
- GDC Vault, Attention Overload: Creating Readable VFX: https://gdcvault.com/play/1034360/Attention-Overload-Creating-Readable-VFX (abstract only)
- 80.lv, Real-time VFX production tips: https://80.lv/articles/real-time-vfx-production-tips/
- realtimevfx stylized frag explosion breakdown: https://realtimevfx.com/t/stylized-frag-launcher-explosion-overwatch-inspiration-breakdown-posted/1894?page=2
- realtimevfx explosion feedback: https://realtimevfx.com/t/looking-for-feedback-on-explosion-vfx/29528
- PC Gamer, How great game explosions are made: https://www.pcgamer.com/how-great-game-explosions-are-made
- vfxer plugin attributes (EmitDelay etc.): https://vfxer.gitbook.io/plugin/attributes.md

**Pipeline / colour**
- Blender manual, Colour management (4.0/4.2): https://docs.blender.org/manual/en/4.0/render/color_management.html
- Adobe, OCIO and ACES colour management in AE: https://helpx.adobe.com/after-effects/using/opencolorio-aces-color-management.html
- Adobe community, Cryptomatte in multichannel EXR: https://community.adobe.com/t5/after-effects-discussions/exr-cryptomattes-unusable/m-p/14521618

**Not retrieved (gaps):** the full Riot VFX style guide PDF (its URL now redirects), and the full GDC "Attention Overload" talk (abstract only). Numeric timing ratios beyond "impact within the first 25%" and the vfxdoc reaction floors are practitioner conventions and are marked as such.
