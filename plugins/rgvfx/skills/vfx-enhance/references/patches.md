# Patches: Known Failures and Their Fixes

Stage 4 reference. A patch is a short clause that prevents a known failure. Apply every patch whose "applies to" matches the effect, design the layers so the patch is actually true, list the IDs in `spec.patches`, and show the patch text in the brief's Patches section.

**Two namespaces, do not mix them.** Patch IDs (`U`, `B`, `R`, `BL`, `AE` + two digits) are design clauses listed in `spec.patches`. Checker rule IDs (`S01`, `T01`, `R01`, … reported by `check_spec.py` in its issues) are validation rules, listed in `spec-schema.md`. Patch `R01` and checker rule `R01` are unrelated; a checker rule ID never goes into `spec.patches`.

Prefixes: **U** universal · **B** branch · **R** Roblox platform · **BL** Blender-made textures · **AE** After Effects-made textures.

How many: T1 about 6–10 patches, T2 8–12, T3 10–15, T4 12–18, T5 15–20. Always U01 (one-shots), U03, U04, the branch patch and R01; add BL/AE patches only when a layer uses that source.

When the user's own value breaks one clause of a patch (a 2-second slash against B01's 0.6 s): keep the patch ID, apply its other clauses, add an `assumptions` entry naming the clause the user's value overrides, and pass the checker's warning on. Never change the user's value to satisfy a patch.

## Universal

| ID | Failure | Patch | Applies to |
|---|---|---|---|
| U01 | Effect peaks late and feels long | Impact starts within the first 25% of `total_f` | All one-shots |
| U02 | Washed-out white blob | No pure-white body; peak value reserved for the core or flash | Any additive body |
| U03 | Particles pop out | Dissipate gracefully; every Transparency sequence ends at 1 | All |
| U04 | Colour baked in, texture not reusable | Grayscale/white textures, tinted by a ColorSequence | All textured layers |
| U05 | Everything fires on one frame | Stagger layer starts by 2–3 frames | 3+ layers |
| U06 | Identical, repeating particles | 3-3-3 variation: real ranges on Rotation, Size and Lifetime; secondaries differ in size and speed | Particle layers |
| U07 | Nothing stands out | Exactly one primary; secondaries dimmer, blurrier, more transparent | All |
| U08 | "I dodged that" | Hard visible edge equals the hitbox; soft glow may extend but falls off clearly | Anything with a hitbox |
| U09 | Floaty, lifeless motion | No linear scale or alpha: ease-out size, front-loaded alpha, drag on velocity | Payoffs |
| U10 | Particles pop in | Fade in over the first 5–10% of life (flash layers excepted) | Non-flash layers |
| U11 | Muddy, too many hues | One dominant hue plus a small desaturated accent | All |
| U12 | Looks good only on grey | Must read on both a bright and a dark map | All |
| U13 | Noisy, unreadable | Cut a layer before adding one; persistent effects stay low-noise | Loops, telegraphs |
| U14 | Hit feels cheap, no wind-up | Add 3–9 f of anticipation (inward motion, rising brightness) | Payoffs except hit-sparks |
| U15 | Photosensitivity risk | No full-screen flash above 3 per second; impact frames stay local | Flashes, screen FX |
| U16 | Reads as the wrong element or team | Element hue + shape + motion all agree; team colours stay reserved | All |
| U17 | Frame drops from overdraw | Fewer, smaller, shorter-lived particles; no stacked large transparent quads | Large or looping layers |

## Branch

| ID | Failure | Patch | Applies to |
|---|---|---|---|
| B01 | Slash without direction or mismatch | Arc follows the swing path and hitbox, brightest leading edge, total ≤ 0.6 s | slash |
| B02 | Projectile unreadable in flight | Brightest head, darker blurred tail, head size = collision radius | projectile |
| B03 | Unfair or unclear zone | Hard outline = exact hitbox, telegraph ≥ 0.65 s if dodgeable, low-opacity fill | aoe |
| B04 | Distracting, seamy aura | Pulse slower than 60 BPM, low noise, seamless loop | aura |
| B05 | Hit feels late or blobby | Synced to the damage frame, ≤ 0.4 s, short stretched sparks | hit_spark |
| B06 | Synthetic ball explosion | Flash 2–4 f, shockwave outruns smoke, smoke darkest and longest, spiky edge, scorch decal | explosion |
| B07 | Flat ribbon beam | Core + sheath, texture scrolls source to target, start and end flares | beam |
| B08 | Portal looks static | Counter-rotating rings, inward gather, burst on completion | summon |
| B09 | Heal looks threatening | Green/gold family, round and upward shapes, slow tempo | heal |
| B10 | Ambience competes with combat | Low rate, regular rhythm, LightInfluence > 0, lowest value contrast | ambience |
| B11 | Screen effect hides gameplay | Never covers crosshair or HUD, hit flashes ≤ 0.3 s, local to one player | ui_screen |
| B12 | Body vanishes abruptly | One-direction edge-glow erosion, embers rise, ends fully transparent | death_dissolve |

## Roblox

| ID | Failure | Patch | Applies to |
|---|---|---|---|
| R01 | Glow renders dull, smoke glows | Additive = LightEmission 1; smoke and debris = LightEmission 0 | Emitters, beams, trails |
| R02 | Flipbook shows the whole sheet or is downscaled | Flipbook ≤ 30 fps, ≤ 1024 px, power of two, exact multiple of the grid | Flipbook layers |
| R03 | Sparks read as dots | Stretched sparks: Orientation VelocityParallel + Squash + Drag | Spark layers |
| R04 | Additive vanishes on bright backgrounds | Dark alpha backing (LightEmission 0) under the additive core | Additive effects |
| R05 | Missing or flickering on phones | Mobile budget: aggregate Rate ≤ 100/s; a single frame of each flipbook must still read | Mobile targets |
| R06 | Texture blank or grey | Use the image asset ID, never the decal ID | Uploaded textures |
| R07 | Too dark at night or indoors | LightInfluence 0 on energy layers; 0.3–1 only on smoke and ambience | Emitters |
| R08 | Promised heat haze cannot be built | No true distortion; substitute a faint additive shimmer or ring | Heat, shock, portal |
| R09 | Sequence rejected | Number/ColorSequence ≤ 20 keypoints, times from 0 to 1 ascending | Sequences |
| R10 | Burst never shows or is cut off | One-shots: Rate 0 + Emit(n); clean up only after the longest Lifetime | One-shots |
| R11 | Sphere/Cylinder emission misbehaves | Shaped emitters are parented to a Part, not an Attachment | Shaped emitters |
| R12 | Ribbon invisible from some angles | FaceCamera on every Beam and Trail | Beams, trails |
| R13 | Effect lags behind a moving character | LockedToPart on attached layers, or VelocityInheritance | Auras, heads, slashes |
| R14 | Sprites clip ground or sort wrongly | ZOffset: core +0.5, smoke −0.5; ground elements are flat rings, not billboards | Layered or ground effects |
| R15 | Flipbook plays too fast | OneShot frames ÷ shortest Lifetime ≤ 30 fps; cut frames or lengthen the life | OneShot flipbooks |
| R16 | Visible loop seam | FlipbookStartRandom and random Rotation/Lifetime ranges on loop layers | Loops |
| R17 | Screen flashes hurt or are unsafe | At most 3 full-screen flashes per second, an impact frame of 1–4 f, screen effects skippable with `Play.screenFxEnabled` | ScreenFx layers |

## Blender

| ID | Failure | Patch | Applies to |
|---|---|---|---|
| BL01 | Washed-out or grey glow | Additive flipbooks rendered on black, Standard view transform | Additive Blender textures |
| BL02 | Dark halo around alpha sprites | Alpha sprites: edge colour dilated into transparent pixels, no black under alpha | Alpha Blender textures |
| BL03 | Square edge or frame bleed | Ortho camera with ≥ 10% margin; nothing touches the cell border | All Blender flipbooks |
| BL04 | Frames play in the wrong order | Frame 0 top-left, row-major, left to right | All Blender flipbooks |
| BL05 | Bloom doubles, stacks to white | No baked bloom or glare; texture peak under 0.9 | Additive Blender textures |
| BL06 | Smoke never fades, loop pops | Last frame fully empty for OneShot; periodic noise or crossfade for loops | Puffs, loops |
| BL07 | Lightning looks like noodles | Shape steps every 2–3 f, jagged, branching, 1–3 f flash | Lightning textures |

## After Effects

| ID | Failure | Patch | Applies to |
|---|---|---|---|
| AE01 | Dark fringe, banded glow | Straight-alpha PNG export, dithered 8-bit | All After Effects textures |
| AE02 | Dim or blown-out versus the comp | Previewed with Add in sRGB; highlights rolled off before export | Additive AE textures |
| AE03 | Effect wobbles or bleeds between cells | Fixed anchor pixel; content inside 85–90% of the cell | AE flipbooks |
| AE04 | Stylized frames look like cheap tweening | Animate on twos (15 fps holds), hard edges, 2–3 tone shading | Anime, toon styles |
| AE05 | Blurry cells | 2x2 or 4x4 for impacts, 8x8 only for loops; built at twice the cell size | AE flipbooks |
| AE06 | Re-render differs | Native effects only, fixed random seeds | All After Effects textures |
