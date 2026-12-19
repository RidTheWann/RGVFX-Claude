# Art Direction and Craft Principles for Anime-Style Game VFX (gameplay skills vs cinematic ultimates)

Scope note. This file adds to, and does not repeat, `docs/research/vfx-pipeline-standards.md` and `vfx-enhance/references/{timing,tiers,elements,patches}.md`. Those already cover: the 5-phase model, impact within the first 25%, default phase templates per branch, layer life table, 3-3-3 variation, shape-to-meaning table, value/colour rules, tier layer counts, and patches U01–U17. New here: hit-stop numbers, stepped (on 2s) FX timing, mesh + sprite layering, impact frames, photosensitivity limits as numbers, cinematic editing, per-archetype anatomy, and a 0–2 scoring rubric.

Reading conventions:
- All frame counts state their rate. Fighting-game frame data is **60 fps**; the project authors at **30 fps** (halve the number).
- **Cited Findings** carry a source. Everything under **Inferences** is my synthesis (rule of thumb), marked `[SYN]`, and should be treated as a tunable default, not an industry standard.
- Source quality varies. Primary/standards: W3C, Microsoft XAG, Game Accessibility Guidelines, Riot. Community/commercial: Dustloop, Sonic Hurricane blog, a Fab/Unreal marketplace pack post, a Blender add-on doc. These are labelled where used.
- Several sources were reached only through search-result snippets (fetch failed or was not attempted). Those are labelled "(snippet)".

---

## 1. Layered anatomy of a high-end stylized skill effect (per archetype, with frame timings)

### Takeaway
No retrievable source publishes a frame-by-frame anatomy per archetype; what sources do give is the three-part slash construction (white core on the cutting edge, coloured body, dark accent that breaks into speed lines), "peak flash = 1 frame", "cut holds 2–4 frames then breaks", and "slash ≈ 14 frames at 30 fps". The per-archetype tables below are therefore synthesis built on those anchors plus the project's existing layer-life table.

### Cited Findings
- A commercial anime-slash pack describes each slash as a hard-edged drawn shape in three parts: a white core on the cutting edge, a white-cyan body, and a dark accent that breaks into speed lines; master material exposes core/body/accent colours plus thickness, glow and speed-line controls. (Marketplace showcase post, one artist's practice, not a studio standard.) — [Unreal forums: Mythforge Anime Sword Slashes VFX](https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205)
- Same pack: shapes are "drawn on twos at 12 frames a second"; the peak flash lasts one frame at 24 fps; cuts hold for 2 to 4 frames before breaking into shards; each cut fires on the swing animation's cut frame. — [Unreal forums: Mythforge](https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205)
- Same pack, set-piece scale: a "line of light" 14 m long; a travelling wave 6 m tall travelling 20 m; an "afterimage cross" of four cuts at four angles each leaving two stepped afterimages. Hit/clash effects sit on the contact point with their forward axis pointing back toward the attacker. — [Unreal forums: Mythforge](https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205)
- A Blender stylized-VFX add-on lists a slash attack preset at 14 frames at 30 fps (0.47 s) and evaluates every layer on a normalized lifetime 0→1. (Snippet; tool documentation.) — [Stylizer VFX docs](https://superhivemarket.com/products/stylizer-vfx/docs)
- A realtimevfx answer splits sword slashes into two constructions: an animation-driven trail/ribbon, and a "sweep" mesh (most likely a flat cylindrical mesh with a panning texture). (Snippet.) — [realtimevfx: Need Help Unreal5 stylise](https://realtimevfx.com/t/need-help-unreal5-stylise/20641/2)
- Riot/LoL guidance summarised by VFX Apprentice: the impact peak is reached within the first quarter of the lifespan; body in mid values; highest value spikes reserved for the instantaneous primary flash; leading edge of a projectile carries the brightest value and sharpest contrast. — [VFX Apprentice: 10 LoL VFX design tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)
- Meshes used in VFX are typically spheres, cylinders and custom shapes such as spirals and stretched semicircles, used for swipes, slashes and shockwaves; quads are the default camera-facing particle. — [VFX Apprentice: Textures, Meshes, Shaders](https://www.vfxapprentice.com/blog/textures-meshes-shaders-vfx-basics)

### Inferences
All tables `[SYN]`. Frames are at **30 fps**, counted from the damage/contact frame `I` (I+0). Negative = before contact. "M" = 3D mesh with scrolling/eroding texture, "S" = 2D sprite/flipbook, "L" = light, "C" = camera/screen. Multiply by 2 for 60 fps.

**A. Slash (melee arc), total ≈ 14–18 f**

| # | Element | Type | Start | Life | Note |
|---|---|---|---|---|---|
| 1 | Blade glint (4-point star on weapon) | S | I−4…−3 | 2–3 f | Anticipation; only for signature tier and up |
| 2 | Sweep arc: white core on leading edge | M | I+0 | 3–5 f | Fully revealed in ≤ 2 f; UV scroll then erode from tail |
| 3 | Sweep arc: coloured body | M | I+0 | 6–9 f | Same mesh or second shell 5–10% larger |
| 4 | Dark accent / speed lines | M or S | I+1 | 4–6 f | Breaks up the trailing edge; gives negative space |
| 5 | Contact flash / hit star | S | I+0 | 1–2 f | Only if the slash connects |
| 6 | Sparks along tangent | S | I+1 | 6–12 f | Direction = blade travel, not radial |
| 7 | Wind wisps / air cut lines | S | I+2 | 6–10 f | 2–4 thin streaks, low opacity |
| 8 | Light | L | I+0 | 3–4 f | |
| 9 | Micro shake / hit-stop | C | I+0 | 2–3 f | See section 2 |

**B. Dash strike (iaido / blink cut), total ≈ 24–36 f**

| # | Element | Type | Start | Life |
|---|---|---|---|---|
| 1 | Charge pinch (inward lines, foot dust) | S | I−8…−5 | 4–6 f |
| 2 | Body smear / afterimage ghosts (2–3) | M (character copies) | I−2 | 4–8 f, stepped fade |
| 3 | Straight speed-line streak along path | M (stretched quad/plane) | I−1 | 3–5 f |
| 4 | Held "cut line" (thin bright line across target) | S or M | I+0 | hold 2–4 f |
| 5 | Delayed slash burst (the cut "opens") | M + S | I+4…+8 | 6–10 f |
| 6 | Ground dust trail along dash path | S | I+0 | 12–20 f |
| 7 | Impact frame (optional, T4+) | C | at the delayed burst | 1–2 f |

The delay between the cut line (4) and the burst (5) is the signature of this archetype; the attacker is already past the target when the damage reads.

**C. Punch / haymaker impact, total ≈ 18–30 f**

| # | Element | Type | Start | Life |
|---|---|---|---|---|
| 1 | Fist trail / smear cone | M | I−3 | 3–4 f |
| 2 | Core flash (hard-edged star, not a soft blob) | S | I+0 | 1–2 f |
| 3 | Radial spikes / impact burst | S (flipbook) | I+0 | 4–6 f |
| 4 | Shockwave ring, perpendicular to punch axis | M (ring/disc) | I+1 | 5–8 f, 80% of size in first third |
| 5 | Cone of air pressure behind target | M (cone) | I+1 | 5–8 f |
| 6 | Debris / rock chips (if near ground or wall) | M | I+2 | 12–24 f |
| 7 | Dust puff | S | I+3 | 15–30 f |
| 8 | Hit-stop + directional shake along punch axis | C | I+0 | 3–5 f |

**D. Beam, total = charge 9–20 f + hold + 8 f**

| # | Element | Type | Start | Life |
|---|---|---|---|---|
| 1 | Gathering motes moving inward | S | charge start | whole charge |
| 2 | Muzzle orb growing with rising brightness | S + M sphere | charge start | whole charge |
| 3 | Pre-fire thin line (telegraph) | M (thin cylinder/Beam) | I−6…−3 | 3–6 f |
| 4 | Release flash at muzzle | S | I+0 | 1–2 f |
| 5 | Beam core (white, narrow) | M (cylinder, fast UV scroll) | I+0 | hold |
| 6 | Beam sheath (coloured, wider, slower scroll, opposite noise) | M | I+0 | hold |
| 7 | Spiral ribbons around beam | M (helix) | I+2 | hold |
| 8 | Muzzle ring pulses | M | every 6–10 f | 5 f each |
| 9 | End-point splash + sparks + scorch decal | S | I+1 | hold + 10 f |
| 10 | Width collapse: beam thins to 0 | — | end | 4–8 f |

Width profile: overshoot to ~120% in the first 2–3 f, settle to 100%, collapse to 0 at the end.

**E. Ground slam, total ≈ 36–60 f**

| # | Element | Type | Start | Life |
|---|---|---|---|---|
| 1 | Descent streak | M | I−4 | 3–4 f |
| 2 | Core flash at contact | S | I+0 | 1–2 f |
| 3 | Ground crack decal (appears instantly) | S decal | I+0 | to end, fades last |
| 4 | Ground-hugging shockwave ring | M (flat ring) | I+1 | 6–10 f |
| 5 | Rock spikes / pillars erupting outward | M | I+1…+4, staggered by distance from centre | 20–40 f |
| 6 | Vertical dust column | S | I+2 | 20–40 f |
| 7 | Flying debris (3 sizes) | M | I+2 | 15–30 f |
| 8 | Low radial dust skirt | S | I+3 | 25–45 f |
| 9 | Hit-stop + vertical shake | C | I+0 | 4–6 f |

**F. Power-up aura, intro ≈ 20–30 f then loop**

| # | Element | Type | Start | Life |
|---|---|---|---|---|
| 1 | Inward gather lines | S | 0 | 8–12 f |
| 2 | Burst flash + ground ring (the "ignite") | S + M | ~f10 | 2 f flash, 6–8 f ring |
| 3 | Rising flame shell around body | M (cone/cylinder, upward UV scroll, erode at top) | f10 | loop |
| 4 | Ground glow disc | S decal | f10 | loop |
| 5 | Rising motes / embers | S | f12 | loop |
| 6 | Intermittent arcs or wisps (irregular rhythm) | S | every 20–45 f, randomised | 3–6 f |
| 7 | Character rim/emissive | material | f10 | loop |

Loop layers must stay at "secondary" value and opacity; only the ignite burst is allowed to hit peak value.

**General ordering rule `[SYN]`:** glint/telegraph → mesh primary → flash → ring → sparks → debris → smoke → decal, with screen response on the contact frame. This is the existing layer-life table extended with the mesh primary and the anticipation glint.

### Gaps
- No studio-published frame-accurate breakdown of a slash, dash strike, punch, beam, slam or aura was retrieved. GDC Vault talks (Guilty Gear Xrd, Diablo, Overwatch, League) are video/slide content that did not come through; the Guilty Gear Xrd handout PDF returned HTTP 503.
- The tables above should be validated against frame-stepped reference footage (the user's own reference videos) before being hard-coded in a checker.

---

## 2. Timing: hit-stop, stepped animation, easing, linger

### Takeaway
The best-sourced numbers are hit-stop: fighting games freeze roughly 8–16 frames at 60 fps (≈ 130–270 ms) scaled by attack strength, and Guilty Gear Strive adds 11/21/31 frames for small/mid/large counter-hits. Stylized anime FX are animated stepped ("on twos", 12 steps per second) rather than smoothly interpolated, with a 1-frame peak flash.

### Cited Findings
- "In most games, light attacks freeze around 9 frames, medium attacks around 11, hard attacks around 13"; old Street Fighter II was around 14 frames regardless of strength; SF4 jab about 10; SF4 projectiles 8. All at 60 fps. (Long-running fighting-game community blog, informal.) — [Sonic Hurricane: Impact Freeze](https://sonichurricane.com/?p=1043)
- A Capcom-hosted Street Fighter seminar gives the illustrative scheme of light/medium/heavy = 8F/12F/16F of hit/block stop (presented as an example, not a universal standard). (Snippet.) — [Capcom CFN: SF Seminar](https://game.capcom.com/cfn/sfv/column/131545?lang=en)
- Guilty Gear Strive counter-hit tiers: Small adds 11 frames of hitstop, Mid 21, Large 31 (60 fps); on Mid and Large the receiver stays frozen one extra frame after the attacker leaves hitstop. A level table fragment shows Lv.0 hitstop = 11 frames. (Snippet; page returned 403 on fetch; community wiki.) — [Dustloop: GGST Attack Attributes](https://dustloop.com/w/GGST/Attack_Attributes), [Dustloop template](https://www.dustloop.com/w/Template:AdditionalDataHeader-GGST)
- Functional reasons for hit-stop: makes a connecting attack visibly connect (without it, attacks appear to pass through), and opens a buffer window for cancels. — [Sonic Hurricane: Impact Freeze](https://sonichurricane.com/?p=1043)
- Stepped FX: shapes drawn on twos at 12 fps; peak flash one frame at 24 fps; cuts hold 2–4 frames before breaking; "Thousand Cuts" freezes everything for a held frame. (Commercial pack.) — [Unreal forums: Mythforge](https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205)
- Guilty Gear Xrd character motion was built on keyframes only, borrowing sprite/cel methods instead of 3D interpolation; limited animation was chosen because its poses read more clearly. (Snippets from Japanese press reports of the GDC/CEDEC 2015 talks.) — [Game Watch](https://game.watch.impress.co.jp/docs/news/20150307_691725.html), [GDC Vault session page](https://gdcvault.com/play/1022031/GuiltyGearXrd-s-Art-Style-The)
- Avoid linear timing; three-stage curve (brief rapid anticipation, pop, smooth erosion); keep effects short because even a few lingering frames past usefulness cost overdraw and clarity. — [VFX Apprentice: 10 LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)
- Genshin Impact community frame data is counted at 60 frames per second, and frames from the start of a burst animation until the first frame of damage taken are treated as invulnerability frames. — [KQM Theorycrafting Library: Frames](https://library.keqingmains.com/combat-mechanics/frames)

### Inferences
- `[SYN]` Hit-stop converted to the project's 30 fps: light 4–5 f (≈ 150 ms), medium 5–6 f (≈ 185 ms), heavy 6–8 f (≈ 215–270 ms), cinematic counter/finisher 10–16 f (≈ 350–520 ms). The existing `timing.md` range "2–6 f" matches the light-to-heavy band; add a separate finisher band rather than widening the default.
- `[SYN]` In a multiplayer action game (Roblox), full-world hit-stop is usually impossible; emulate locally: freeze only attacker + victim animation, hold the VFX primary on its peak frame, and run a 2–4 f camera micro-shake. In PvP keep it ≤ 3 f at 30 fps so it does not eat input.
- `[SYN]` Stepped FX rule for a 30 fps flipbook: author the hand-drawn primary at 12–15 unique drawings per second (each drawing held 2 game frames), keep the flash at exactly 1–2 game frames, and let additive glow, lights and camera move at full frame rate. Mixing stepped shapes with smooth secondary motion is what makes the "anime" read; smooth interpolation of the primary shape reads as generic 3D.
- `[SYN]` Smear rule: a smear replaces the object for 1–2 f at the point of maximum velocity; it spans the distance travelled that frame (start pose to end pose), tapers at the tail, and is never held longer than 2 f at 30 fps.
- `[SYN]` Easing as numbers: primary reveal reaches ≥ 80% of final size by 25–33% of its life (already in project for rings; apply to mesh arcs too); UV scroll speed should decay over life (start 2–3× the end speed) rather than run at constant speed; erosion threshold runs non-linearly (slow for the first 40% of life, fast for the last 60%).
- `[SYN]` Linger ladder (30 fps): flash 1–2 f < core 3–5 f < body 6–10 f < sparks 6–15 f < debris 12–30 f < smoke 15–60 f < decal to end. No two adjacent rungs should share a duration.

### Gaps
- No primary Arc System Works, Capcom or miHoYo source for hit-stop values was fetched directly; Dustloop and Sonic Hurricane are community sources.
- Vlambeer's "The Art of Screenshake" is widely cited for hit-pause and shake but no source with its exact millisecond values was retrieved.
- No citable source for smear-frame durations or FX easing percentages was found; those are synthesis.
- Joseph Gilland's *Elemental Magic* principles could not be retrieved (search returned only book listings), so nothing is attributed to it.

---

## 3. Shape and motion language

### Takeaway
Existing project references already encode the shape-to-meaning table and primary/secondary hierarchy. What sources add is the Riot definition of primary vs secondary traits and the three-part hard-edged slash construction with a dark accent; element-by-element motion differences beyond the project's `elements.md` could not be sourced and are synthesis.

### Cited Findings
- Riot's VFX style guide lists primary-element traits as: high value range, strong contrast in value or saturation, clear silhouette, high opacity, strong shape, intense movement; secondary traits: lower value range, blurry silhouettes, small size, low opacity. (Snippet of the public PDF.) — [Riot VFX Style Guide PDF](https://nexus.leagueoflegends.com/wp-content/uploads/2017/10/VFX_Styleguide_final_public_hidpjqwx7lqyx0pjj3ss.pdf)
- Hand-paint shapes; mix soft and hard shapes; avoid photographic textures and noisy procedural detail; do not over-layer alpha shapes or stack contradictory shapes; motion blur conveys direction and power. — [VFX Apprentice: 10 LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)
- A dark accent that breaks into speed lines is used as a deliberate third component of an anime slash next to the white core and the coloured body. — [Unreal forums: Mythforge](https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205)
- Repetition is a named common mistake: repeated visuals are easy to spot and break the illusion; vary shapes (for example with sprite sheets). — [VFX Apprentice: Textures, Meshes, Shaders](https://www.vfxapprentice.com/blog/textures-meshes-shaders-vfx-basics)
- Impact frames are designed around "contrast, directionality, and expressionism" (Pierrick Picaut's Blender pipeline, as summarised). — [80.lv: impact frames](https://80.lv/articles/learn-how-to-add-accents-to-your-animations-with-impact-frames)

### Inferences
- `[SYN]` Big/medium/small rule as numbers: in any single frame at peak, roughly 1 big shape (≥ 50% of the effect's bounding area), 2–4 medium shapes (10–25% each) and 6–20 small shapes (< 3% each). An effect with only small shapes reads as noise; only big shapes reads as a blob.
- `[SYN]` Negative space: at peak, 30–50% of the effect's bounding box should be empty or dark. The dark accent/speed-line layer is the tool for cutting holes into an additive mass.
- `[SYN]` Flow lines: every streak, spark and debris vector at spawn should lie within ±30° of one of at most two dominant directions (the attack direction and its reaction). Purely radial 360° sprays are reserved for omnidirectional explosions.
- `[SYN]` Silhouette test: render the peak frame as a flat single-colour mask at 64 px tall; the archetype (slash vs burst vs beam) must still be identifiable.
- `[SYN]` Asymmetry: avoid mirror symmetry and evenly spaced repeats; offset the brightest point to roughly one third along the primary shape, not the centre; taper crescents so the thick end is 3–5× the thin end.
- `[SYN]` Elements differ by motion signature, not only colour:

| Element | Primary shape | Motion signature | Step / rhythm | Dissipation |
|---|---|---|---|---|
| Fire | Teardrops, licking tongues, S-curves | Rises, accelerates upward, edges break off | Continuous flicker, irregular | Erodes from the base upward, ends in embers |
| Ice | Faceted shards, straight edges, radial spikes | Snaps to full size instantly then is static | 1–2 f growth, then hold | Shatters into chunks or sublimates as slow mist |
| Lightning | Jagged polylines, forks with 20–40° branch angles | Teleports between poses, no in-betweens | Hold 1–2 f, change shape completely, 2–4 re-strikes | Vanishes instantly; afterglow 2–3 f |
| Wind | Thin crescents, spirals, parallel streaks | Fast curved travel, wraps around forms | Smooth, mostly transparent | Thins lengthwise until gone |
| Dark energy | Blobs with thorny edges, tendrils, inverted (dark core + bright rim) | Slow viscous crawl with sudden lunges | Low frequency, heavy | Collapses inward, sinks |
| Holy light | Straight rays, rings, crosses, soft discs | Expands evenly, descends or ascends vertically | Slow, regular | Long soft fade upward, sparkles |

### Gaps
- No source gave numeric ratios for big/medium/small shapes or negative-space percentage; these are conventions taught qualitatively.
- realtimevfx threads on shape language and the "VFX principles" resources were not fetched in detail.

---

## 4. Value and colour

### Takeaway
Sourced rules: body in mid values, no pure 0% or 100%, highest value only for the instantaneous flash, VFX owns the highest saturation band, strict dominant-to-accent ratio, and Riot rates each spell's visual importance 1–10 so brightness matches gameplay weight. Monochrome world-tint moments and phase colour shifts are common practice but were not found in a citable source.

### Cited Findings
- Avoid absolute extremes ("0% pure black or 100% pure white"); paint the body in mid-range values; reserve the highest value spikes for the instantaneous primary flash; use a localized emissive glow that fades over time to extend value range and signal remaining duration. — [VFX Apprentice: 10 LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)
- Riot's style guide: higher value range draws more focus, contrast can define a clear area of effect, and pure 0% or 100% values can be confused with environment or UI. (Snippet.) — [Riot VFX Style Guide PDF](https://nexus.leagueoflegends.com/wp-content/uploads/2017/10/VFX_Styleguide_final_public_hidpjqwx7lqyx0pjj3ss.pdf)
- Saturation zoning: environment low and muted, UI controlled, VFX the widest and highest saturation ceiling; complementary schemes need a strict dominant-to-submissive ratio with the accent desaturated and limited to small highlights. — [VFX Apprentice: 10 LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)
- Riot designers rate a spell's importance from 1 to 10 in a Visual Hierarchy document so visual weight matches gameplay weight; an early Mecha Kingdoms Garen auto-attack was "extremely bright and opaque", broke the hierarchy guidelines, and was toned down and made more transparent. (Snippet.) — [Riot: Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)
- Gradient mapping (LUTs) maps grayscale to a colour gradient so one particle shows several colours; described as "super powerful" for stylized VFX. — [realtimevfx: bread & butter shader techniques](https://realtimevfx.com/t/most-common-bread-butter-shaders-and-materials-techniques/19127)
- Impact frames are "usually monochromatic". — [80.lv: impact frames](https://80.lv/articles/learn-how-to-add-accents-to-your-animations-with-impact-frames)

### Inferences
- `[SYN]` One hot spot: at any frame, pixels at ≥ 90% value should cover ≤ 5–10% of the effect's area and sit in one connected region; outside the 1–2 f flash, cap value at ~85%.
- `[SYN]` Value steps: use 3 readable bands (core 85–100%, body 45–70%, accent/shadow 10–30%) with visible gaps between them; a smooth gradient with no step reads as soft and realistic rather than anime.
- `[SYN]` Colour budget: 60–70% dominant hue, 20–30% neighbouring hue (hue-shifted along the gradient), ≤ 10% complementary accent. White counts as value, not as a hue.
- `[SYN]` Bloom restraint: bloom/glow radius ≤ 1.5× the core width and glow intensity tuned so the hard edge of the primary shape is still visible through it; if the silhouette disappears under bloom, lower emission before adding detail.
- `[SYN]` World tint ("monochrome moment"): for ultimates only, drop environment saturation to 0–20% and value by 30–50% for the charge and release beats (typically 10–40 f at 30 fps), leaving the character and the effect at full colour. Restore over 6–10 f. This is a contrast tool, so it loses effect if used on ordinary skills.
- `[SYN]` Phase colour shift: charge in a cooler/darker version of the dominant hue, release at maximum saturation, aftermath desaturated and darker. Hue shift per phase should be ≤ 30° unless the design intentionally signals a transformation.
- `[SYN]` Importance scale as a number (after Riot's 1–10 idea): map tier to peak brightness and footprint, for example T1 peak value ≤ 70% and no light, T3 ≤ 90%, T5 full range plus world tint.

### Gaps
- No citable numeric standard for bloom threshold/intensity, hot-spot area, or world-tint strength was found.
- The Riot PDF was matched only via search snippet; the project's earlier note says the link redirected, so its availability is uncertain.

---

## 5. Mixing 3D mesh VFX and 2D sprites

### Takeaway
Professional stylized effects use meshes for the directional, volumetric primaries (arcs, rings, cylinders, cones, spirals) driven by panning textures plus erosion, and sprites/flipbooks for flashes, sparks, smoke and hand-drawn bursts. The common faults named by sources are uniform opacity fades instead of erosion, visible repetition, constant-rate panning, and overdraw from stacked shells.

### Cited Findings
- Meshes give depth and form; typical VFX meshes are spheres, cylinders and custom shapes such as spirals and stretched semicircles for swipes, slashes and shockwaves. Non-tiling textures give a base shape (core flash, soft glow); flipbooks play frame grids; tiled textures serve visuals that move indefinitely (a fiery ring); noise adds supporting breakup; erosion maps are black-and-white maps driving dissolve. Textures are usually black and white, with colour and opacity set in the particle system. — [VFX Apprentice: Textures, Meshes, Shaders](https://www.vfxapprentice.com/blog/textures-meshes-shaders-vfx-basics)
- Dissolve/erosion makes parts disappear at different times and is preferred to "fading it out uniformly"; uniform fading "looks flat". — [VFX Apprentice: Textures, Meshes, Shaders](https://www.vfxapprentice.com/blog/textures-meshes-shaders-vfx-basics)
- UV panning and alpha erosion are listed among the most important bread-and-butter techniques, for simple particles and for complex geometry like spheres and donuts. — [realtimevfx: bread & butter shader techniques](https://realtimevfx.com/t/most-common-bread-butter-shaders-and-materials-techniques/19127)
- UV distortion numbers: remap grayscale noise to a small range such as −0.1 to +0.1 and add to UVs; +1 = 100% repositioning, 0.01 ≈ 1% of the image, and 5–10% is usually enough for a wobble. Using two noise textures (one for U, one for V) breaks up uniform motion. — [realtimevfx: bread & butter shader techniques](https://realtimevfx.com/t/most-common-bread-butter-shaders-and-materials-techniques/19127)
- Layer two copies of a texture scrolling at different speeds, such as 1 and −0.5, and key the UV scroll speed over the particle's lifetime. (Snippet from a realtimevfx answer.) — [realtimevfx: Shannon Berke LoL FX knowledge share](https://realtimevfx.com/t/shannon-berke-lol-fx-knowledge-share/1133?page=6)
- Vertex offset is cheap, depends on mesh subdivision, and should be used in small amounts for stylized effects; fresnel controls edge brightness/feathering and, inverted, gives shield/aura gradients; keep overdraw low (one artist cut 20 spheres to 12 for that reason). — [realtimevfx: bread & butter shader techniques](https://realtimevfx.com/t/most-common-bread-butter-shaders-and-materials-techniques/19127)
- Simple sprites are the "low-tech" and often fastest way of making particles but can increase overdraw. (Snippet.) — [vfxdoc: Textures overview](https://vfxdoc.readthedocs.io/en/latest/textures/overview/)
- One 40-effect anime slash pack ships only 9–10 static meshes and 10 effect textures (≤ 1024×1024) because most shape work is in material masters (a distance-field crescent, a wave, a stepped trail, a drawn sprite). — [Unreal forums: Mythforge](https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205)
- Guilty Gear Xrd's stated aim was an image that hides 3D cues and looks hand-drawn; cutscenes stripped 3D cues and added anime-style exaggeration. (Snippet, Japanese press.) — [Famitsu: CEDEC 2015 report](https://www.famitsu.com/news/201508/27087024.html)

### Inferences
- `[SYN]` Division of labour:

| Use a mesh when | Use a sprite / flipbook when |
|---|---|
| The shape has a direction and must hold up from any camera angle (arc, ring, cone, cylinder, helix, dome) | The shape is a moment (flash, star, burst) or many small things (sparks, motes) |
| Energy must appear to flow (scrolling UVs) | The motion is hand-drawn frame by frame (2D impact burst, smoke puff) |
| It is the primary, 1–3 per effect | It is a secondary, many per effect |

- `[SYN]` Typical counts per tier (meshes / sprite emitters): T1 0–1 / 2; T2 1 / 3–4; T3 1–2 / 4–6; T4 3–5 / 6–9; T5 5–8 / 10–16. Meshes should never outnumber sprite layers.
- `[SYN]` Mesh primary recipe: (a) UVs laid out so U runs along the motion direction; (b) mask texture giving the hard-edged silhouette with a tapered tail; (c) noise A scrolling along U at speed s, noise B at −0.5s (cited ratio) multiplied in; (d) erosion threshold animated 0→1 over life so the tail eats toward the head; (e) vertex-colour or UV gradient fading the mesh ends so no hard geometric edge shows; (f) a second, 5–10% larger shell with lower opacity for the body/glow.
- `[SYN]` Scroll speed: the texture should traverse the mesh roughly 0.75–1.5 times during the layer's life for a one-shot. Less looks static, more looks like a conveyor belt.
- `[SYN]` Roblox mapping: no custom shaders, so emulate scroll with `Beam.TextureSpeed`, `Texture`/`Decal` `OffsetStudsU` tweens on a MeshPart, or a flipbook of a pre-rendered scrolling/eroding mesh from Blender; emulate erosion by baking it into the flipbook frames (Blender/AE) since alpha-threshold erosion is not available at runtime.
- `[SYN]` Common mistakes and fixes:

| Mistake | Symptom | Fix |
|---|---|---|
| Flat ribbon | Arc vanishes edge-on, looks like paper | Give the mesh curvature in two axes or cross two planes at 60–90°; add a second shell |
| Visible tiling | Repeating blobs slide past | Non-repeating mask over the tile; two noises at different speeds and scales; random UV offset per spawn |
| Uniform speed | Conveyor-belt look | Decay scroll speed over life; ease the mesh scale |
| Uniform fade | Ghostly, weak ending | Erosion from tail to head instead of opacity fade |
| Hard mesh ends | Geometric rectangle edge visible | Fade both ends in the texture or vertex alpha |
| Mesh and sprites unrelated | Looks like two effects | Shared palette gradient; sprites spawn from the mesh's leading edge |
| Everything additive | White blob, no shape | At least one alpha-blended dark accent layer |

### Gaps
- No source gave typical counts of mesh vs sprite layers per effect; the counts above are synthesis aligned to the project's tier table.
- Gnomon/CGMA course content (Pawel Margacz and others) on stylized mesh FX is paywalled and was not retrieved.

---

## 6. Impact frames and screen response

### Takeaway
Impact frames are split-second, usually monochromatic, high-contrast stylised frames placed on the heaviest hits; sources do not give a standard count or duration. The hard limits come from accessibility standards: no more than three flashes in any one-second period unless below luminance/area thresholds, saturated-red flashes are stricter, and Xbox guidance fails flashes covering about 20% of the screen; games ship toggles such as Honkai: Star Rail's "Eye Comfort Mode".

### Cited Findings
- Impact frames are "special frames drawn by animators that appear for a split second, often added to make an impact"; Yutaka Nakamura is credited as an early mainstream user (e.g. Cowboy Bebop); they became a meme in 2023 through One Piece (Vincent Chansard's work). (Pop-culture reference site.) — [Know Your Meme: Impact Frames](https://knowyourmeme.com/memes/cultures/impact-frames)
- Impact frames are stylized shots, "usually monochromatic", inserted to emphasise dynamic moments such as explosions, gunshots and punches; design focuses on contrast, directionality and expressionism. — [80.lv: impact frames](https://80.lv/articles/learn-how-to-add-accents-to-your-animations-with-impact-frames)
- A peak flash of one frame at 24 fps; a held freeze frame used in a multi-cut finisher. (Commercial pack.) — [Unreal forums: Mythforge](https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205)
- WCAG 2.3.1 (Level A): nothing flashes "more than three times in any one second period" unless below the general flash and red flash thresholds. A general flash is "a pair of opposing changes in relative luminance of 10% or more of the maximum relative luminance (1.0)" where the darker image is below 0.80. A red flash is any pair of opposing transitions involving a saturated red (R/(R+G+B) ≥ 0.8). — [W3C: Understanding SC 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html)
- WCAG area allowance: combined concurrent flashing area of no more than 0.006 steradians within any 10-degree visual field (25% of that field); reference rectangle 341 × 256 px on a 1024 × 768 screen. Tools listed for information: Trace Center PEAT and the Harding FPA. No tool is needed if flashing is three or fewer times per second. — [W3C: Understanding SC 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html)
- WCAG 2.3.2 (AAA) is stricter: no flashing above 3 per second regardless of brightness or size. (Snippet.) — [W3C: Understanding Three Flashes](https://www.w3.org/WAI/WCAG21/Understanding/three-flashes.html)
- Xbox Accessibility Guideline 118: about 1 in 4,000 people can have a seizure from such images; eliminating trigger content is preferred over splash-screen warnings; all games should be tested even without intentional flashing. Luminance flash failure: more than about three per second, covering about 20% or more of the screen; lower-intensity flashing can also fail if sustained. Red flash: either extreme a saturated red (R/(R+G+B) ≥ 0.8). Spatial pattern failure: high-contrast alternating bands with > 10% contrast difference over about 20% or more of the screen. Mitigations: reduce contrast, reduce frequency, reduce size, desaturate red. Tool: Harding FPA. — [Microsoft: XAG 118 Photosensitivity](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/118)
- Game Accessibility Guidelines: avoid any flashing sequence longer than 5 seconds; more than three flashes in one second covering 25%+ of the screen; moving repeated patterns over 25%+ or static over 40%+; more than 8 static or 5 moving high-contrast stripes. A flash is "an instantaneous high change in brightness/contrast (including fast cuts), or to/from the colour red". If unavoidable, give clear warning and investigate an option to disable. Never label a setting "epilepsy safe"; name it by what it controls ("screen flash effects", "effects intensity"). Examples with toggles: Even the Ocean, TowerFall. Percentages assume a typical screen, so VR needs more caution. — [Game Accessibility Guidelines: flickering images](https://gameaccessibilityguidelines.com/avoid-flickering-images-and-repetitive-patterns/)
- Honkai: Star Rail added an "Eye Comfort Mode" setting in version 1.2 (19 July 2023) after HoYoverse said in May 2023 it would add an option to turn down the flashing in Seele's ultimate. (Snippet; games press.) — [GamesRadar](https://gamesradar.com/honkai-star-rails-best-dps-does-so-much-damage-that-shes-damaging-players-eyeballs-so-her-animations-getting-nerfed)
- Source conflict to note: WCAG measures area against a 10-degree visual field, XAG says about 20% of the screen, and Game Accessibility Guidelines say 25% of the screen. — [W3C](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html); [XAG 118](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/118); [GAG](https://gameaccessibilityguidelines.com/avoid-flickering-images-and-repetitive-patterns/)

### Inferences
- `[SYN]` Checker-ready flash budget (take the strictest reading): count every opposing luminance swing ≥ 10% that covers ≥ 20% of the screen. Allow **at most 3 such flash pairs in any rolling 30-frame window (30 fps)**, and none using saturated red (R/(R+G+B) ≥ 0.8) as either state. A white frame followed by a black frame followed by normal picture is one to two flash pairs, so a 3-frame W-B-W cluster already uses most of a second's budget.
- `[SYN]` Note that the Game Accessibility Guidelines count fast cuts as flashes, so a rapid-cut ultimate with alternating bright/dark shots consumes the same budget as impact frames.
- `[SYN]` Design rules for an impact frame: 1–2 f at 30 fps (≈ 33–66 ms; 2–3 f at 60 fps); two values only (black + white, or black + one saturated non-red hue); silhouettes of attacker and victim preserved as flat shapes; radial or directional speed lines converging on the contact point; contact point placed off-centre; no gradients; optionally the second frame is the inverse of the first. Follow immediately with hit-stop so the eye lands on a stable pose.
- `[SYN]` Frequency: gameplay skills T1–T3: none (local flash only, < 20% of screen). T4 ultimate: 1 cluster (1–2 frames). T5 cinematic: at most 2–3 clusters in the whole sequence, spaced ≥ 30 f apart, the largest on the final hit. More than that and each one loses weight.
- `[SYN]` Screen-response ladder by tier: micro shake (2–3 f) → shake + local flash → hit-stop + shake + 1 f full-frame flash → impact frame + world tint + radial blur/chromatic offset + FOV punch (2–5° for 3–6 f). Never stack all of them on a T1–T3 effect.
- `[SYN]` Reduced-flash mode (name it "Reduce screen flashes", not "epilepsy safe"): replace black/white impact frames with a 40–50% contrast tint held 3–4 f, cap full-screen brightness change at < 10% relative luminance per frame, remove red flashes, halve shake amplitude, keep hit-stop (it is not a flash). The spec should carry both variants so the build step can emit a toggle.
- `[SYN]` Shake design: directional along the hit vector for punches and slams, amplitude decaying to zero within 6–12 f, 1 main impulse plus at most 2 rebounds; no continuous shake during a held beam beyond a low-amplitude rumble.

### Gaps
- No authoritative animation source gave a standard frame count, placement rule or count-per-sequence for impact frames; sakuga-focused sources (Sakuga Blog, animator tutorials) did not surface in search.
- Harding FPA pass/fail parameters themselves (Ofcom guidance PDF) were not fetched; the Ofcom link is on the Game Accessibility Guidelines page.
- No published description of exactly what Honkai: Star Rail's Eye Comfort Mode changes numerically.

---

## 7. Cinematic ultimates and cutscenes: editing, camera, length

### Takeaway
This is the weakest-sourced area: no retrievable source documents shot counts, cut rhythm, FOV choices or measured durations of ultimates in Genshin, Honkai, Wuthering Waves, fighting games or arena fighters. What is sourced is structural: bursts grant invulnerability during the animation, Honkai: Star Rail ultimates were reported as unskippable, Street Fighter 6 expands the cinematic only when the player is at ≤ 25% health, and Arc System Works built a dedicated anime-style camera for cutscenes. The shot grammar below is synthesis and needs validation against the user's reference videos.

### Cited Findings
- In Genshin Impact, frames from the start of the burst animation until the first frame damage can be taken are invulnerability frames; frame data is counted at 60 fps; perceived extra burst duration after cooldown start is due to hitlag, not remaining animation. (Community theorycrafting library.) — [KQM Library: Frames](https://library.keqingmains.com/combat-mechanics/frames)
- Honkai: Star Rail guides (2023) reported that the ultimate battle animation cannot be skipped. (Snippet; dated games-press guides, may be outdated.) — [GINX: Can you skip ultimate animation in HSR](https://www.ginx.tv/en/?p=52694); [Spiel Times](https://www.spieltimes.io/news/honkai-star-rail-skip-ultimate-battle-animation)
- Street Fighter 6: when a player is low on health (25% or lower) the Level 3 super becomes a Critical Art with an expanded cinematic scene, i.e. the longest cinematic is gated to a rare, match-deciding state. (Snippet.) — [Wikipedia: Street Fighter 6](https://en.wikipedia.org/wiki/Street_Fighter_6)
- Guilty Gear Xrd: using 3D allowed a "dynamic camera" framing characters from free angles for anime-style staging; cutscenes used 2D-style posing in 3D with a dedicated camera method and playback system. (Snippets, Japanese press on the GDC and CEDEC 2015 talks.) — [Game Watch](https://game.watch.impress.co.jp/docs/news/20150307_691725.html); [Famitsu](https://www.famitsu.com/news/201508/27087024.html)
- Wuthering Waves drew launch criticism for lengthy unskippable story cutscenes and the developer moved to make them skippable (this concerns story cutscenes, not combat ultimates). (Snippet.) — [GamesRadar](https://gamesradar.com/games/action-rpg/after-a-shaky-launch-the-new-arpg-hungry-for-genshin-impacts-lunch-is-making-its-lengthy-cutscenes-skippable-and-giving-away-a-5-star-character-of-your-choice)
- Fast cuts count as flashes for photosensitivity purposes. — [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/avoid-flickering-images-and-repetitive-patterns/)

### Inferences
All `[SYN]`. Durations are working defaults from general familiarity with these genres, not measured values.

- **Two classes, never mixed:**

| | Gameplay skill effect | Cinematic ultimate / cutscene |
|---|---|---|
| Camera | Player-owned, untouched (shake/FOV punch only) | Sequence-owned, returns control at the end |
| Length | 0.3–1.5 s (9–45 f at 30 fps) | Action-game burst cut-in 1–3 s; turn-based or fighting-game super 3–8 s; finisher/arena-fighter ultimate 6–15 s |
| Blocking | Never blocks input or view of other players | Blocks the user's view by design; world usually frozen or caster invulnerable |
| Readability target | Hitbox and team readable at gameplay distance | Showpiece; readability of the composition per shot |
| Screen FX | Local only | Full-screen tint, letterbox, impact frames allowed |
| Repeat tolerance | Seen thousands of times | Must stay tolerable on the 100th viewing: provide a short variant or a skip |

- **Shot structure for a 6–8 s ultimate at 30 fps (≈ 200 f):**

| # | Beat | Shot | Length | Camera | VFX content |
|---|---|---|---|---|---|
| 1 | Trigger | Cut-in on gameplay frame | 3–6 f | Snap zoom or whip to caster; time-slow world to 10–30% | Glint, world tint begins |
| 2 | Establish | Medium / low angle on caster | 15–25 f | Slow push-in 5–10% | Aura ignite, ground ring |
| 3 | Charge | Close-up (eyes, hand, weapon) | 12–20 f | Locked or slight roll 3–8°, shallow DOF | Inward lines, rising brightness |
| 4 | Anticipation hold | Extreme close or silhouette | 4–8 f | Still | Near-silence, 1 small glint |
| 5 | Release | Wide, shows attack travelling to target | 10–18 f | Whip pan or fast dolly back, FOV +10–20° | Primary mesh, speed lines |
| 6 | Impact | Target-side angle | 2–4 f impact frames + 6–10 f hit-stop | Shake, FOV punch | Core flash, shockwave |
| 7 | Multi-hit (optional) | 3–5 rapid cuts | 3–6 f each | Alternating angles, cross the line deliberately | One slash per cut |
| 8 | Aftermath | Wide or hero pose from behind | 24–45 f | Slow orbit 10–20° or drift | Smoke, embers, decal, tint restores |
| 9 | Return | Blend to gameplay camera | 8–12 f | Ease-in-out | Residue only |

- **Cut rhythm:** long–short–shorter–hold. Shot lengths should shrink toward the impact (for example 24 f → 16 f → 8 f → 4 f) and the longest shot should come after it. Average shot length around 0.5–1.0 s; no shot under 3 f except impact frames.
- **Camera rules:** one dominant move per shot; ease every move; never cut between two moving shots travelling in opposite directions unless a whip-pan blur hides it; keep the caster on a consistent screen side until the release.
- **FOV:** close-ups long lens 20–35°; gameplay default ~70°; release/wide 80–100° for speed and scale; dolly zoom reserved for one moment per sequence.
- **Speed ramp:** slow to 10–30% speed for 6–12 f immediately before impact, snap to 100% on the contact frame, optional 200% for 2–3 f after. Slow motion after the impact reads as weak unless it is the hero pose.
- **Letterbox:** bars slide in over 4–6 f on the trigger and out over 6–8 f on return; common target 2.35:1 (bars ≈ 12% of height each on a 16:9 screen). Bars double as a signal that input is suspended.
- **Tolerance rules:** T4 in-combat cut-in ≤ 2.5 s; T5 finisher ≤ 8 s by default and ≤ 15 s only for once-per-fight moments; provide a short variant (beats 1, 5, 6, 9 only, ≤ 1.5 s) for repeat casts and for other players watching in multiplayer; other players should see the world-space effect without having their camera taken.
- **Skill effects inside a "cutscene-looking" video:** the user noted the reference videos mix full cutscenes and plain skill effects. Classify each reference by one test: is the camera taken from the player? If no, it is a gameplay skill with high tier (T3–T4) and must obey section 8.

### Gaps
- No measured durations of Genshin Impact bursts, Honkai: Star Rail / Honkai Impact 3rd ultimates, Wuthering Waves Resonance Liberations, Street Fighter 6 Level 3 / Critical Arts, or Naruto Storm / Dragon Ball arena-fighter ultimates were found in a citable source. These should be measured from footage (frame-step the user's five reference videos) and recorded.
- No source on how long players tolerate ultimate animations, nor on current skip options (Honkai: Star Rail skip status is from 2023 guides and may have changed).
- No cinematography source specific to game ultimates (shot lists, FOV values, speed-ramp percentages) was retrieved; the Guilty Gear Xrd GDC handout failed to load (HTTP 503).

---

## 8. Readability rules for gameplay effects (studio style guides)

### Takeaway
Riot's public material remains the only concrete studio style guide retrieved: readability beats theme, visual weight is ranked 1–10 against gameplay weight, primary vs secondary traits are defined explicitly, and hitbox-indicator accuracy is the top priority in VFX updates. Most of this is already in the project (patches U07, U08, U13, U16); the additions are the 1–10 importance scale and the "tone down bright opaque autos" precedent.

### Cited Findings
- Gameplay readability always prevails over thematic resonance; the top VFX-update priority is correcting inaccurate hitbox indicators. (Snippet.) — [Riot: Behind the scenes of VFX updates](https://leagueoflegends.com/en-au/news/dev/dev-behind-the-scenes-of-vfx-updates)
- Designers rate each spell's importance 1–10 in a Visual Hierarchy document. (Snippet.) — [Riot: Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)
- A basic attack that was "extremely bright and opaque" violated hierarchy and was made dimmer and more transparent. (Snippet.) — [Riot: Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/)
- Primary elements carry the gameplay signal and define the hitbox; secondaries add flavour and must never compete. A weak attack must not have the scale of an ultimate; ultimates may feel bigger but stay bound to their ground-level gameplay space. — [VFX Apprentice: 10 LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)
- Keep effects short; lingering particles cause overdraw and visual clutter. — [VFX Apprentice: 10 LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)
- Hit effects are placed on the contact point and oriented back toward the attacker, so direction of the hit stays readable. (Commercial pack convention.) — [Unreal forums: Mythforge](https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205)

### Inferences
- `[SYN]` Attention budget as numbers for a gameplay skill: peak screen coverage at gameplay camera distance ≤ 10% (T1), ≤ 20% (T3), ≤ 35% (T4); never cover the target character's silhouette for more than 3–5 f; opacity of anything overlapping another player ≤ 60% after the flash.
- `[SYN]` Importance scale: add an integer 1–10 `importance` to the brief; derive peak value, saturation, footprint and shake from it so two effects from the same kit cannot both claim maximum.
- `[SYN]` Hitbox fidelity: the hard edge of the primary equals the hitbox within ±10% in size and ±2 f in time (visual must not persist more than 2–3 f after the hitbox ends).
- `[SYN]` Noise control: after the impact phase, the count of simultaneously visible distinct layers should fall to ≤ 3 within 10 f; persistent/looping effects stay at secondary value.
- `[SYN]` Team/ownership colours: reserve two hues for ally/enemy indication and forbid them as dominant element hues; the telegraph layer uses ownership colour, the payoff uses element colour.

### Gaps
- GDC talks from Blizzard (Diablo, Overwatch), Valve Dota 2 art guides, and the GDC "Attention Overload: Creating Readable VFX" talk were not retrieved in this pass (the project's earlier research also has only that talk's abstract). No numbers are attributed to them.
- No source gives numeric screen-coverage or opacity limits; those are synthesis.

---

## 9. Quality rubric (0–2 per item) and common amateur faults

### Takeaway
No published scoring rubric for VFX was found; the rubric below is synthesis that turns the cited principles into reviewable items. Items 1–16 apply to every effect; 17–24 only to cinematic sequences.

### Cited Findings
- Principles the rubric is built from: impact in the first quarter; mid-value body with reserved peak; primary/secondary separation; strict dominant-to-accent colour ratio; hand-painted, non-noisy shapes; short life. — [VFX Apprentice: 10 LoL tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)
- Erosion instead of uniform fade; avoid visible repetition. — [VFX Apprentice: Textures, Meshes, Shaders](https://www.vfxapprentice.com/blog/textures-meshes-shaders-vfx-basics)
- Two-speed counter-scrolling textures, 5–10% UV distortion, low overdraw. — [realtimevfx: bread & butter shader techniques](https://realtimevfx.com/t/most-common-bread-butter-shaders-and-materials-techniques/19127)
- Flash limits: ≤ 3 flashes per second, ~20–25% screen area, saturated-red caution, offer an option to disable. — [W3C SC 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html); [XAG 118](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/118); [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/avoid-flickering-images-and-repetitive-patterns/)
- Readability over theme; hitbox accuracy first; visual importance matched to gameplay importance. — [Riot: Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/); [Riot: VFX updates](https://leagueoflegends.com/en-au/news/dev/dev-behind-the-scenes-of-vfx-updates)
- Stepped shapes on twos, 1-frame peak flash, 2–4 frame holds, three-part slash. (Commercial pack.) — [Unreal forums: Mythforge](https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205)
- Hit-stop scaled by strength (about 8–16 f at 60 fps). — [Sonic Hurricane](https://sonichurricane.com/?p=1043); [Capcom SF Seminar](https://game.capcom.com/cfn/sfv/column/131545?lang=en)

### Inferences
`[SYN]` Scoring: 0 = absent or wrong, 1 = present but weak, 2 = clearly done. Suggested gates: gameplay effect passes at ≥ 24/32 with no 0 in items 1, 5, 9, 15, 16; cinematic passes at ≥ 36/48 with no 0 in items 15–17.

**A. All effects (16 items, max 32)**

| # | Item | 2 points when | Typical amateur fault | Fix |
|---|---|---|---|---|
| 1 | Silhouette | Archetype identifiable from a flat mask of the peak frame | Soft glowing blob | Hard-edged primary shape; cut holes with a dark accent |
| 2 | Shape hierarchy | 1 big, 2–4 medium, many small | All particles same size | Add one dominant mesh; shrink and thin the rest |
| 3 | Directional flow | All streaks within ±30° of ≤ 2 directions | Radial spray on a directional attack | Aim sparks along the hit vector |
| 4 | Negative space | 30–50% of the bounding box empty at peak | Screen filled edge to edge | Remove a layer; erode the body |
| 5 | Value structure | One hot spot ≤ 10% of area, body in mid values, 3 clear bands | Everything white (additive stacking) | Lower emission; add an alpha-blended dark layer |
| 6 | Colour discipline | One dominant hue, ≤ 10% complementary accent, hue shift over life | Rainbow, or one flat hue | Gradient map from one palette |
| 7 | Anticipation | Readable wind-up (glint, pinch, inward motion) sized to the attack | Effect starts at full size | Add 2–9 f of anticipation |
| 8 | Impact timing | Peak within the first 25%; flash 1–2 f; synced to the animation's contact frame | Peak drifts late; flash lasts 5+ f | Move peak earlier; shorten flash |
| 9 | Easing | No linear scale, alpha or scroll; fast-in slow-out | Constant-speed growth and fade | Front-load curves; decay scroll speed |
| 10 | Stagger and linger ladder | Layers start 2–3 f apart and die in order flash → core → body → sparks → smoke → decal | Everything starts and ends together | Offset starts; give each layer its own life |
| 11 | Stepped anime read | Primary drawn on twos; secondary motion smooth | Fully smooth "3D particle" look | Hold drawings 2 f; keep flash 1 f |
| 12 | Mesh + sprite integration | 1–3 mesh primaries with scroll + erosion, sprites spawn from them, shared palette | Flat ribbon; sprites unrelated to mesh | Curve the mesh; second shell; tie spawn points |
| 13 | Texture motion | Two noises at different speeds, no visible tiling, erosion not fade | Conveyor-belt scroll, visible repeat, uniform fade | Counter-scroll at 1 and −0.5; mask; erode tail to head |
| 14 | Element identity | Shape and motion signature match the element with colour removed | Fire, ice and lightning differ only by tint | Apply the element motion table (section 3) |
| 15 | Gameplay readability | Hard edge = hitbox ±10%; importance matches tier; target not hidden > 5 f; reads on bright and dark maps | Huge basic attack; hitbox mismatch | Scale to importance; trim footprint |
| 16 | Flash safety and screen response | ≤ 3 large flash pairs per second, no saturated-red flashes, response scaled to tier, reduced-flash variant defined | Strobe of white frames; shake on every hit | Count flashes; add toggle variant; reserve shake |

**B. Cinematic sequences only (8 items, max 16)**

| # | Item | 2 points when | Typical amateur fault | Fix |
|---|---|---|---|---|
| 17 | Length and skip | Within the tier's length cap; short variant or skip exists | 12 s ultimate on every cast | Cut to cap; add short variant |
| 18 | Shot structure | Trigger → establish → charge → release → impact → aftermath all present | One static wide shot | Add a close-up charge and a wide release |
| 19 | Cut rhythm | Shots shorten toward impact; longest shot after impact | Even cut lengths | Re-time to long–short–shorter–hold |
| 20 | Camera intent | One eased move per shot; FOV changes between close and wide | Constant orbit; linear camera | Assign one move per shot; ease |
| 21 | Impact frame design | 1–3 clusters total, 1–2 f each, two-value, silhouettes preserved, largest on the final hit | Impact frames every hit; grey muddy frames | Reduce count; enforce two values |
| 22 | Hit-stop and speed ramp | Slow before impact, snap on contact, freeze scaled to strength | Slow motion after the hit | Move the ramp before the contact frame |
| 23 | Colour script | World tint during charge/release; restore in aftermath; phase colour shift | Same grade throughout | Add tint and restore keys |
| 24 | Hand-off | Camera and world return to gameplay within 8–12 f, residue only | Hard pop back; leftover full-screen FX | Blend the camera; fade tint |

**Top amateur faults ranked by frequency `[SYN]`:** (1) additive white blob with no dark accent; (2) no anticipation and no stagger; (3) linear fades and constant-speed scroll; (4) same-size particles and radial symmetry; (5) flat ribbon mesh with visible tiling; (6) elements differing only by colour; (7) flashes and shake on everything; (8) cinematic with even cuts and a drifting camera; (9) effect larger and brighter than its gameplay importance; (10) lingering smoke and glow long after the hit.

### Gaps
- No published studio rubric or scored checklist for VFX review was found; thresholds here are untested and should be calibrated by scoring the user's reference videos (expected high scores) and a few known-weak effects.
- The fault ranking is experience-based synthesis, not survey data.

---

## Source list (used in this file)

- Riot Games, VFX Style Guide PDF (public, 2017; matched via search snippet): https://nexus.leagueoflegends.com/wp-content/uploads/2017/10/VFX_Styleguide_final_public_hidpjqwx7lqyx0pjj3ss.pdf
- Riot Games, Clarity in League: https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/
- Riot Games, Behind the scenes of VFX updates: https://leagueoflegends.com/en-au/news/dev/dev-behind-the-scenes-of-vfx-updates
- VFX Apprentice, 10 Design Tips from the LoL VFX Style Guide: https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips
- VFX Apprentice, Textures, Meshes, Shaders: https://www.vfxapprentice.com/blog/textures-meshes-shaders-vfx-basics
- realtimevfx, Most common bread & butter shaders and materials techniques: https://realtimevfx.com/t/most-common-bread-butter-shaders-and-materials-techniques/19127
- realtimevfx, Shannon Berke LoL FX knowledge share: https://realtimevfx.com/t/shannon-berke-lol-fx-knowledge-share/1133?page=6
- realtimevfx, Need Help Unreal5 stylise (sweep mesh vs trail): https://realtimevfx.com/t/need-help-unreal5-stylise/20641/2
- vfxdoc, Textures overview: https://vfxdoc.readthedocs.io/en/latest/textures/overview/
- Unreal forums, Mythforge Anime Sword Slashes VFX (commercial pack description): https://forums.unrealengine.com/t/mythforge-games-anime-sword-slashes-vfx/2880205
- Stylizer VFX (Blender add-on) docs: https://superhivemarket.com/products/stylizer-vfx/docs
- Sonic Hurricane, Impact Freeze: https://sonichurricane.com/?p=1043
- Capcom CFN, SF Seminar column: https://game.capcom.com/cfn/sfv/column/131545?lang=en
- Dustloop, GGST Attack Attributes: https://dustloop.com/w/GGST/Attack_Attributes
- KQM Theorycrafting Library, Frames: https://library.keqingmains.com/combat-mechanics/frames
- GDC Vault, Guilty Gear Xrd's Art Style: The X Factor Between 2D and 3D: https://gdcvault.com/play/1022031/GuiltyGearXrd-s-Art-Style-The
- Game Watch (JP), GDC 2015 Guilty Gear Xrd report: https://game.watch.impress.co.jp/docs/news/20150307_691725.html
- Famitsu (JP), CEDEC 2015 Guilty Gear Xrd report: https://www.famitsu.com/news/201508/27087024.html
- 80.lv, Impact frames (Pierrick Picaut): https://80.lv/articles/learn-how-to-add-accents-to-your-animations-with-impact-frames
- Know Your Meme, Impact Frames: https://knowyourmeme.com/memes/cultures/impact-frames
- W3C, Understanding SC 2.3.1 Three Flashes or Below Threshold (WCAG 2.2): https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html
- Microsoft, Xbox Accessibility Guideline 118 Photosensitivity (archived page; current copy at docs.xbox.com): https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/118
- Game Accessibility Guidelines, Avoid flickering images and repetitive patterns: https://gameaccessibilityguidelines.com/avoid-flickering-images-and-repetitive-patterns/
- GamesRadar, Honkai: Star Rail Seele ultimate flashing / Eye Comfort Mode: https://gamesradar.com/honkai-star-rails-best-dps-does-so-much-damage-that-shes-damaging-players-eyeballs-so-her-animations-getting-nerfed
- GINX, Can you skip ultimate animation in Honkai: Star Rail: https://www.ginx.tv/en/?p=52694
- Wikipedia, Street Fighter 6: https://en.wikipedia.org/wiki/Street_Fighter_6
