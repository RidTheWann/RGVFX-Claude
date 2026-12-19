# After Effects mastery for stylized 2D game VFX (anime skill FX, impact elements → flipbooks/textures for Roblox)

Scope note. This file adds to `docs/research/after-effects-vfx-advanced.md` and the recipes in `plugins/rgvfx/skills/vfx-build/recipes/ae/` (hitspark, glow_grade, sheet_comp, rgvfx_lib). It does not repeat their content (blend modes, glow stack, Fractal Noise/Turbulent Displace/Polar parameter lists, basic expressions table, aerender, Roblox budgets).

Evidence labels used throughout:
- **Cited Findings** = stated by a source fetched or searched in this session (Dec 2026). Items marked *(snippet)* come from a search-result summary only, not a full page read.
- **Inferences** = the researcher's working recipes and reasoning. All numeric starting values in recipes are **unverified starting points** (no source gave numbers); tune in AE.
- matchNames marked ✔ were read from the ae-scripting first-party list this session. Sub-property matchNames (e.g. `ADBE Lightning 2-0003`) were **not** verified; resolve them at runtime with the dump script in the ExtendScript section.

Research limits: Adobe's helpx pages (Generate effects, i.e. Advanced Lightning / Radio Waves parameter reference), TV Tropes and Know Your Meme returned HTTP 403. No realtimevfx.com thread was retrieved. Ben Marriott / ECAbrams / Video Copilot / Motion Design School transcripts were not retrieved.

---

## 1. Canonical built-in-only recipe per asset type (effect order, key values, built-in equivalents of paid plugins)

### Takeaway
Every asset type in scope can be built from a small verified set of first-party effects (matchNames below), and the one professionally documented "hand-drawn" stack found (School of Motion) is: animate at 12 fps, Turbulent Displace (Twist, animated Offset) on an adjustment layer, Simple Choker copies for cel shading, extreme Sharpen for edge definition, a one-frame inverted flash, stroke-width taper instead of opacity fades. Numeric recipes beyond that are the researcher's unverified starting points.

### Cited Findings

**Verified first-party matchNames (new relative to the existing doc)** — all from [ae-scripting first-party matchnames](https://ae-scripting.docsforadobe.dev/matchnames/effects/firstparty/):

| Use | Effect | matchName ✔ |
|---|---|---|
| Lightning | Advanced Lightning | `ADBE Lightning 2` (this confirms the value the existing doc marked unverified) |
| Lightning (legacy) | Lightning | `ADBE Lightning` |
| Shockwave rings | Radio Waves | `APC Radio Waves` |
| Tileable/scroll | Offset | `ADBE Offset` |
| Tileable/scroll | Motion Tile | `ADBE Tile` |
| Tileable | CC RepeTile / CC Tiler | `CC RepeTile` / `CC Tiler` |
| Impact frame | Invert | `ADBE Invert` |
| Impact frame | Threshold | `ADBE Threshold2` |
| Impact frame / cel bands | Posterize | `ADBE Posterize` |
| Impact frame | CC Threshold / CC Threshold RGB | `CC Threshold` / `CC Threshold RGB` |
| Ink lines | Find Edges | `ADBE Find Edges` |
| Flash | Strobe Light | `ADBE Strobe` |
| Beam / saber core | Beam | `ADBE Laser` |
| Write-on stroke | Write-on | `ADBE Write-on` |
| Particles | Particle Playground | `ADBE Playgnd` |
| Particles | CC Particle Systems II | `CC Particle Systems II` |
| Particles (grid/ball) | CC Ball Action | `CC Ball Action` |
| Debris shatter | Shatter / CC Pixel Polly / CC Scatterize | `APC Shatter` / `CC Pixel Polly` / `CC Scatterize` |
| Liquid | CC Mr. Mercury / CC Glass / CC Blobbylize | `CC Mr. Mercury` / `CC Glass` / `CC Blobbylize` |
| Liquid sim | Wave World / Caustics | `APC Wave World` / `APC Caustics` |
| Distort | CC Lens / CC Flo Motion / Twirl / Ripple / Spherize / Mirror | `CC Lens` / `CC Flo Motion` / `ADBE Twirl` / `ADBE Ripple` / `ADBE Spherize` / `ADBE Mirror` |
| Warp | Liquify / Mesh Warp / Bezier Warp / Warp / Corner Pin | `ADBE LIQUIFY` / `ADBE MESH WARP` / `ADBE BEZMESH` / `ADBE WRPMESH` / `ADBE Corner Pin` |
| Transform-as-effect | Transform | `ADBE Geometry2` |
| Generators | Circle / Ellipse / Grid / Checkerboard / Cell Pattern | `ADBE Circle` / `ADBE ELLIPSE` / `ADBE Grid` / `ADBE Checkerboard` / `ADBE Cell Pattern` |
| Light | CC Light Burst 2.5 / CC Light Sweep / CC Star Burst / Lens Flare | `CC Light Burst 2.5` / `CC Light Sweep` / `CC Star Burst` / `ADBE Lens Flare` |
| Radial wipes | CC Radial ScaleWipe / CC Radial Blur | `CC Radial ScaleWipe` / `CC Radial Blur` |
| Symmetry | CC Kaleida | `CC Kaleida` (no effect named "Kaleidoscope" is listed) |
| Time/trails | CC Wide Time / CC Time Blend / CC Force Motion Blur / Time Difference / Pixel Motion Blur | `CC Wide Time` / `CC Time Blend` / `CC Force Motion Blur` / `ADBE Difference` / `ADBE OFMotionBlur` |
| Channel ops | Channel Combiner / Set Channels / Calculations / Compound Arithmetic / Blend / Solid Composite / CC Composite | `ADBE Channel Combiner` / `ADBE Set Channels` / `ADBE Calculations` / `ADBE Compound Arithmetic` / `ADBE Blend` / `ADBE Solid Composite` / `CC Composite` |
| Colour | Hue/Saturation / Brightness & Contrast / Color Balance | `ADBE HUE SATURATION` / `ADBE Brightness & Contrast 2` / `ADBE Color Balance 2` |
| Blur | Channel Blur / Compound Blur / Camera Lens Blur / Bilateral / Smart Blur | `ADBE Channel Blur` / `ADBE Compound Blur` / `ADBE Camera Lens Blur` / `ADBE Bilateral` / `ADBE Smart Blur` |
| Sharpen | Sharpen / Unsharp Mask | `ADBE Sharpen` / `ADBE Unsharp Mask2` |
| Noise/cleanup | Noise / Median / Dust & Scratches / Scatter / Mosaic | `ADBE Noise` / `ADBE Median` / `ADBE Dust & Scratches` / `ADBE Scatter` / `ADBE Mosaic` |
| Alpha | Alpha Levels / Remove Color Matting / Extract / Refine Soft Matte | `ADBE Alpha Levels2` and `ADBE Alpha Levels3` (both listed) / `ADBE Remove Color Matting` / `ADBE Extract` / `ADBE RefineMatte2` |
| Misc | Drop Shadow / Bevel Alpha / Emboss / Texturize / Paint Bucket / Scribble / Venetian Blinds / Card Dance / Foam | `ADBE Drop Shadow` / `ADBE Bevel Alpha` / `ADBE Emboss` / `ADBE Texturize` / `ADBE Paint Bucket` / `ADBE Scribble Fill` / `ADBE Venetian Blinds` / `APC CardDanceCam` / `APC Foam` |

- The native **Unmult** effect (AE 26.0+) is **not listed** on the first-party matchName page; its matchName is unknown — [ae-scripting matchnames](https://ae-scripting.docsforadobe.dev/matchnames/effects/firstparty/).

**Documented hand-drawn / cartoon FX stack (School of Motion "Cartoon Explosion")** — all from [School of Motion](https://www.schoolofmotion.com/tutorials/cartoon-explosion-after-effects):
- The comp is animated at **12 fps** on purpose ("I'm animating at 12 frames a second") for a staccato cartoon feel, instead of 24/30.
- The burst is built in an oversized **2500 × 2500** master comp so Polar Coordinates does not clip at the edges; the final comp is 1920 × 1080.
- Radial lines: animate **one** line's position with X/Y dimensions separated, duplicate it and nudge copies horizontally only (keys survive), then put **Polar Coordinates on an adjustment layer** above; horizontal layout becomes angular position and vertical motion becomes radial motion. Line thickness = stroke width.
- Inward "suck-in" particles (anticipation): animate one dot's Y + opacity, duplicate, randomize the second key's time per layer, then **time-remap the precomp backwards** so the outward burst becomes an inward pull.
- Hand-drawn wobble: **Turbulent Displace, Displacement = Twist, high Amount and Size, Offset keyframed**, on an adjustment layer; duplicates use higher Complexity than the base (base was 3). Placed before Polar Coordinates, the offset motion reads as outward flow.
- Turbulent Displace pinning: "Pin All" keeps edges fixed; None lets distortion reach the frame edge.
- Cel shading without drawing: a copy shrunk inward with **Simple Choker**, at about **16 % opacity**, stacked as highlight and shadow layers (four colours total in the slow build).
- **Sharpen cranked very high (about 70)** to get hard edge definition.
- Shock ring: scale curve fast-then-slow; the **stroke width tapers from thick to thin instead of fading opacity**.
- Dissipation by erasure: an inverted alpha track matte, and three solid "eraser" layers scaling open at offsets using **Silhouette Alpha** to knock holes in the ring.
- Flash: a **one-frame inverted adjustment layer** over a black solid; plus an Add-mode circle that grows and fades.
- Timing: explosion is very fast for about 1–3 frames then decelerates; initial burst shape is a two-frame line; fizzle line lasts three frames; a few frames of pause before secondary lines.
- Edge push: **Optics Compensation with Reverse Lens Distortion** on an adjustment layer.
- Built-in glow: duplicate → desaturate → blur → boost Levels → Screen/Add over the original.

**Speed lines / pulse rays (ProVideo Coalition, Chris & Trish Meyer)** *(snippet)* — [ProVideo Coalition "Pulse Rays"](https://www.provideocoalition.com/pulse_rays/):
- Fractal Noise with **Uniform Scaling off** stretches the pattern into lines; **Evolution** makes lines form and disperse; **Offset Turbulence** moves them.
- Polar Coordinates, Rect to Polar, Interpolation 100 % converts lines to radial spokes; Polar Coordinates works best on **square** sources (they used 1000 × 1000).
- A "focus" wipe is made by masking the pre-polar strip from the top, so after Polar Coordinates the lines grow from or toward the centre.
- Polar Coordinates and Radial Blur are among the slower effects; work at half resolution.

**Liquid / gooey merge** *(snippets, forum-level)*:
- Gaussian Blur followed by a Curves adjustment on the alpha channel (pulling both ends to the middle) creates a threshold on transparency so nearby shapes merge — [Creative COW thread](https://creativecow.net/?p=252248).
- Gaussian Blur + Roughen Edges on shapes is suggested for a smooth liquid look — [Adobe community](https://community.adobe.com/t5/after-effects-discussions/ideas-on-how-to-animate-this/m-p/15498906).

### Inferences (working recipes — unverified starting values, built-in effects only)

Conventions: cell comp square (512 or 1024), 24 or 30 fps, author **white/grayscale on transparent**, colour last (CC Toner/Tint) or leave white for engine tint. "Step N" means `posterizeTime(N)` on the animated property.

**R1. Hand-drawn slash arc ("tebasan")**
1. Shape layer: bezier arc path, Stroke 100 % white, width 40 px @512, Round cap. Stroke **Taper** (AE 2020+): Start Length 60 %, End Length 100 %, Start/End Width 0 % → crescent with sharp tips.
2. Trim Paths: End 0→100 in 3 frames (ease-out), Start 0→100 delayed 2–3 frames, both finished by frame 8–10. The 2–3 frame lag is the visible smear length.
3. Shape operators: Wiggle Paths (Size 6, Detail 4, Wiggles/Second 0, Random Seed expression `Math.floor(time*12)`) → boil on twos; optional Zig Zag (Size 2, Ridges 6) for a rougher blade.
4. Effects in order: `ADBE Turbulent Displace` (Turbulent, Amount 18, Size 45, Complexity 2, Evolution expr `Math.floor(time*12)*97`) → `ADBE Roughen Edges` (Roughen, Border 4, Edge Sharpness 2–4, Scale 60, Evolution same stepped expr) → `ADBE Simple Choker` (+1) to re-harden.
5. Second-tone layer: duplicate, Simple Choker +6..+10, fill with the core colour (white core over coloured body) = 2-tone cel.
6. Dissipation frames (last 30–40 %): animate Roughen Edges Border 4→40 or an erosion matte, never an opacity fade. Stroke width 100 %→30 %.
7. Smear frame: on frames 2–3 only, add `ADBE Motion Blur` (Directional Blur) along the tangent, length 30–60 px, then `ADBE Threshold2`/Levels on alpha to keep it hard-edged.

**R2. Energy blob / aura flame (procedural toon)**
Solid → `ADBE Fractal Noise` (Turbulent Sharp or Dynamic, Contrast 300, Brightness −20, Scale W 80 / H 220, Complexity 3, Offset Turbulence y = `-time*400` stepped, Cycle Evolution on) → `ADBE Ramp` on a matte layer (bottom white → top black) multiplied in → `ADBE Easy Levels2` crush to near-binary (Input Black 110, Input White 140 of 255) → `ADBE Gaussian Blur 2` 3 px → Levels again (rounds corners = "liquid" silhouette) → `ADBE Posterize` Level 3 on a soft pre-threshold copy for banding → `CC Toner`. Step everything at 12.

**R3. Radial focus lines (anime shūchūsen)**
1. Solid 2× cell size, square. Fractal Noise: Basic, Noise Type Block, Contrast 400–900, Brightness −60..−20 (controls line density), Uniform Scaling off, Scale Width 2–6, Scale Height 3000–6000, Complexity 1, Evolution expr `Math.floor(time*12)*211` (re-randomizes on twos; real focus lines jump every drawing).
2. `ADBE Easy Levels2` to pure black/white.
3. Radial length/taper: multiply with a vertical `ADBE Ramp` (white at the bottom = outer edge, black toward the top = centre) then threshold again, so each line becomes a wedge with a random inner end. Thresholding noise × ramp gives per-line random lengths automatically.
4. `ADBE Polar Coordinates` Rect to Polar 100 %.
5. Centre clear zone: subtract an ellipse mask (feather 0) or Circle effect; 35–55 % of radius left empty so the subject reads.
6. Variants: linear speed lines = skip step 4, rotate the solid, add Offset Turbulence scroll x = `time*3000`; "inward" lines = animate the ramp midpoint.

**R4. Lightning without Saber**
- Option A, Advanced Lightning (`ADBE Lightning 2`) on a solid: Lightning Type Direction or Strike, set Origin/Direction, Conductivity State expr `Math.floor(time*12)*3.7` (new shape every 2 frames, held), Core Radius 2–3, Core Opacity 100, Glow Radius 0–10 with Glow Opacity low (do glow later), Turbulence 1–1.6, Forking 20–40 %, Decay 0.2–0.4, Decay Main Core off. Then Roughen Edges (Border 1.5) and optional Threshold for an inked bolt. Parameter names are from memory of the UI; the Adobe reference page could not be fetched this session.
- Option B, path-based "saber": shape layer path with Zig Zag (Size 20, Ridges 9, Corner) + Wiggle Paths (Size 25, Detail 8, seed stepped) + Stroke taper; duplicate ×3 with widths 100/40/15 %.
- Option C, fractal bolt (tileable, good for beams): Fractal Noise (Basic, Contrast 100, Scale W 600 / H 80) → `ADBE Displacement Map` driving a thin white horizontal line, max vertical displacement 60 → second pass at Scale 80, displacement 12 → Levels. Or the classic: Fractal Noise → Levels to isolate the 50 % grey iso-line: `Invert`/`Difference` against 50 % grey then Levels (Input White 8–15) gives thin electric filaments everywhere.
- Built-in Saber substitute = core (white, hard) + 2 Glow passes + CC Vector Blur/Turbulent Displace for flicker; Beam (`ADBE Laser`) gives a tapered straight core with Starting/Ending Thickness.
- Timing rule: on 1–3 frames, off 1–2 frames, new seed each on-phase.

**R5. Toon smoke puff**
5–9 ellipse shapes in one shape layer, per-ellipse position offset by index; → Turbulent Displace (Bulge, Amount 30, Size 60, stepped Evolution) → Gaussian Blur 6 → Levels/Simple Choker (merges circles into one cloud outline = metaball trick) → shadow tone: duplicate, offset down-right 6 %, Simple Choker +8, darker fill, Set Matte to the body alpha → erosion: Fractal Noise luma matte with Levels Input Black animated 0→255 over the dissipation phase, stepped at 8–12.

**R6. Liquid / splash**
Shapes (teardrops with Trim Paths or scaling ellipses) → Gaussian Blur 8–14 → Levels on **alpha** (Alpha Input Black ~120, Input White ~136 of 255) or Simple Choker 4–8 → result: goo that merges and pinches off. Add `CC Glass` (Bump Map = self, Softness 5–10, Height 20–40, Displacement 0) or Bevel Alpha + Posterize for a 2-band specular. CC Mr. Mercury on a solid gives droplets procedurally (Animation: Explosive/Fractal Omni, Blob Birth/Death Size, Influence Map), then Threshold to flatten it to toon.

**R7. Shockwave / ripple**
- Shape ring: Ellipse path, Stroke only; Scale 0→100 % with strong ease-out (≈80 % of size in the first 25 % of time); **Stroke Width 100 %→0 %** over the life (taper, not fade); Dashes + Trim Paths offset for broken "anime ring" arcs; Wiggle Paths stepped for wobble.
- Radio Waves (`APC Radio Waves`): Wave Type Polygon, Sides 64 (circle) or Star for spiky rings, Frequency 1–3 with keyframed to 0 after the burst, Expansion 5–10, Lifespan 0.4–0.8 s, Stroke Profile Square or Gaussian, Start Width 20 / End Width 1, Fade-out Time 0. Good for multiple concentric rings from one layer. Parameter names from memory.
- Polar strip method (already in the existing doc) gives the best noise-eroded ring; add Turbulent Displace before the polar step for a flame-edged ring.
- Ground ripple decal: render the ring top-down as a texture; perspective belongs in the engine (Roblox decal/part), not in the sprite.
- Distortion ring for engines without refraction: fake with a dark inner edge + bright outer edge (2-tone ring).

**R8. Magic circle**
Concentric shape rings (Ellipse + Stroke, dashes), Polystar with Repeater (Copies N, Rotation 360/N) for glyph spokes, text strip → Polar Coordinates for rune rings, CC Kaleida for instant N-fold symmetry of any scribble. Reveal: Trim Paths 0→100 per ring with index-staggered delay; Radial Wipe as fallback. Counter-rotate alternate rings (`time*20*(index%2==0?1:-1)`). Export as one static texture + rotate in engine where possible (cheaper than a flipbook); flipbook only the draw-on.

**R9. Glow that survives export** — see section 6.

**R10. Particle bursts**
- CC Particle Systems II: Birth Rate keyed 8→0 over 2 frames (hold keys), Longevity 0.4–0.8, Producer Radius small, Physics Animation Explosive, Velocity 2–4, Gravity 0–0.5, Resistance 20–60 (gives the ease-out), Particle Type Line (streaks; length follows velocity) or Star/Faded Sphere, Birth Size 0.15 → Death Size 0, Max Opacity 100, Transfer Mode Composite when building white-on-alpha. Follow with Posterize Time or precomp + time-remap hold to step it. Names from memory.
- CC Particle World: same idea in 3D; Textured QuadPolygon with a hand-drawn spark texture gives custom sprites; Floor bounce for debris.
- Particle Playground (`ADBE Playgnd`): slow and legacy; only worth it for layer-map driven emission/behaviour (Layer Exploder, property mappers).
- CC Ball Action / CC Pixel Polly / Shatter: break a rendered shape into debris for impact chunks.
- Fully deterministic alternative that scripts well: N shape layers with index-seeded expressions (section 4), as hitspark.jsx already does for streaks.

**R11. Trails / echo**
Echo on a precomp (Echo Time −1/fps × k, 4–8 echoes, Decay 0.6, Operator Maximum for hard-edged toon trails rather than Add) → then threshold/posterize the result so the trail has stepped bands. CC Wide Time for symmetric smears; CC Force Motion Blur for smears of procedurally animated layers. Trim-Paths lag (R1) is the cleanest trail for slashes.

**Paid plugin → closest built-in**

| Paid norm | Built-in substitute |
|---|---|
| Saber | Advanced Lightning or shape path (Zig Zag + Wiggle Paths + taper) + Glow stack; Vegas for outline crawl; Beam for straight cores |
| Trapcode Particular / Form | CC Particle World / CC Particle Systems II; CC Ball Action for grid forms; index-seeded shape layers |
| Deep Glow / Optical Glow | 32-bpc stacked blurs of increasing radius added together (existing `RGVFX_glowStack` is the Glow-effect version); manual: duplicate → blur 4/16/64 px → Add at 100/60/35 % |
| Stardust | CC Particle World |
| Twitch / flicker | index/time-seeded `random()` expressions on Opacity/Exposure |
| Sheetah / sprite-sheet scripts | time-shifted grid comp (existing sheet_comp.jsx) or PNG sequence + external packer |
| Newton / liquid sims | blur + alpha threshold metaballs; CC Mr. Mercury |

### Gaps
- Adobe's own parameter reference for Advanced Lightning and Radio Waves could not be fetched (HTTP 403 on helpx); all parameter names for those effects, CC Particle Systems II, CC Mr. Mercury, CC Glass above are from the researcher's memory of the UI.
- No tutorial source with **numeric** settings was found for Roughen Edges, focus lines, toon smoke, liquid thresholds or lightning. Every number in R1–R11 is an untested starting value.
- No source confirmed what paid plugins are the "industry norm" for 2D game FX specifically; the table reflects general motion-design practice.
- The matchName for the native Unmult effect is not published in the list consulted.

---

## 2. Impact frames: definition, design rules, AE recreation

### Takeaway
An impact frame is a very brief (a frame or a few), usually monochrome or palette-swapped stylized drawing inserted at the moment of contact; the one concrete AE method found in a professional tutorial is a **single-frame Invert adjustment layer over black** at the explosion's peak. Detailed design rules (exact durations, palette, line/debris conventions) are poorly documented in citable sources; the rule set below is mostly inference.

### Cited Findings
- Impact frames are "stylized shots, usually monochromatic," added to dynamic moments (explosion, gunshot, punch) to emphasize them; a 2025 Blender tutorial by Pierrick Picaut frames the craft around **contrast, directionality and expressionism** — [80.lv](https://80.lv/articles/learn-how-to-add-accents-to-your-animations-with-impact-frames).
- The earliest online description (Sakuga Booru, Aug 2013) calls them special frames drawn by animators that appear for a split second, often to add impact; the term spread widely in 2023 via Vincent Chansard's One Piece (Wano) cuts *(snippet; page itself returned 403)* — [Know Your Meme](https://knowyourmeme.com/memes/cultures/impact-frames).
- A duration of "1–3 frames" appears in one low-quality guide only *(snippet, weak source)* — search summary of [impact-frames-meaning](https://www.arhfoundation.org/impact-frames-meaning).
- In AE practice: a **one-frame inverted adjustment layer over a black solid** is used as the flash frame of a cartoon explosion, with an Add-mode circle that grows and fades around it — [School of Motion](https://www.schoolofmotion.com/tutorials/cartoon-explosion-after-effects).
- A Guilty Gear-inspired combo breakdown states that speed lines, rim light and impact frames were all created in After Effects on top of the 3D animation *(snippet)* — [80.lv](https://80.lv/articles/animating-guilty-gear-inspired-fighting-game-combo-in-maya/).
- Roblox community practice for in-engine impact frames: slowing reference clips shows the sequence **speed-line particles → black ColorCorrection → white Highlight on the character → more particles**; methods listed include ColorCorrection saturation push with Lighting switched to black or white, Highlight to recolor objects, hand-drawn frames, and frame capture → desaturate → filter → invert in an image editor (example uses **two frames**). A reported pitfall: enabling ColorCorrection hid the particle effects, leaving only the Highlight visible; ViewportFrames were suggested but may lag — [Roblox DevForum](https://devforum.roblox.com/t/advanced-impact-frames/2468478).
- A held drawing at the moment of impact makes a hit feel stronger and lets the expression register (One-Punch Man example) — [Wave Motion Cannon](https://wavemotioncannon.com/2016/12/31/an-introduction-to-framerate-modulation/).
- AE's Threshold effect converts luminance to pure black or white at a cutoff; Invert inverts colour information *(snippet of Adobe documentation)* — [Adobe Stylize effects](https://helpx.adobe.com/after-effects/using/stylize-effects.html).

### Inferences (encodable design rules — unverified)
- **Sequence template at 24 fps** (frame 0 = contact): f−2..−1 anticipation (speed lines converge, subject darkens); **f0 = impact frame A** (white background, black silhouettes, or the inverse); **f1 = impact frame B** (inverse of A, or a red/black or cyan/black duotone, different drawing, 5–15 % larger scale); f2 = white or near-white flash at 60–100 %; f3+ normal colour returns with shock ring, debris and smoke already at ~60 % of final size. Total 2–4 frames of abstraction. At 30 fps keep the same frame counts (do not stretch).
- **Never the same drawing twice**: each impact frame changes at least two of polarity, scale, rotation (±3–8°), line seed.
- **Palette**: 2 values (black/white) + at most 1 accent hue. Silhouettes fully flat; no gradients, no glow on the impact frame itself (glow comes back on f2).
- **Composition**: radial focus lines to the contact point (R3) with an empty core; jagged starburst polygon at the contact point (Polystar, 7–11 points, inner radius 35–55 %, Wiggle Paths); 5–12 debris shards as black triangles along rays; thick rough outline (Roughen Edges) on silhouettes.
- **Hit-stop**: the engine should hold the pose for the same 2–4 frames; the sprite alone will not sell it.
- **AE build as an element (transparent, for flipbook)**: precomp "burst" (starburst + focus lines + debris, white on alpha) → adjustment layer with `ADBE Threshold2` (Level ≈ 50 %) → `ADBE Invert` with Blend With Original keyed by hold keyframes 0/100 on alternate frames, or simply two layers each one frame long. For a full-screen game overlay, export two textures (A and B) and flip them in engine rather than a flipbook.
- **AE build on footage/captured game frames** (for cutscene compositing): duplicate → `ADBE HUE SATURATION` saturation −100 → Levels crush → `ADBE Threshold2` → optional `ADBE Find Edges` multiplied back for ink lines → `ADBE Invert` on frame B → `ADBE Tint` to the accent duotone.
- **Roblox split**: because ColorCorrection can hide particles (cited above), author impact frames as (a) a full-screen ImageLabel overlay texture pair with the burst, plus (b) Highlight on characters, rather than relying on ColorCorrection alone.
- **Photosensitivity**: keep full-screen polarity flips to one A/B alternation per hit and avoid repeating faster than about 3 per second; the existing doc already says to keep them inside the effect for gameplay sprites.

### Gaps
- No Sakuga Blog, animator interview or textbook source was retrieved that states impact-frame design rules (frame counts, palette, line conventions) or their history (Kanada/Imaishi lineage). The search for that lineage returned nothing usable.
- TV Tropes "Monochrome Impact Shot" and Know Your Meme pages were blocked (403); only search snippets were available.
- No After Effects tutorial specifically on impact frames (Threshold/Invert workflow) was found; the AE pipeline above is assembled from generic effect behaviour.
- The Picaut tutorial's actual steps are in a video and were not extracted.

---

## 3. How 2D FX animators structure timing (2s/3s, smears, anticipation, dissipation) → numeric rules

### Takeaway
Citable numbers: 24 fps base with drawings held on ones/twos/threes/fours = 24/12/8/6 drawings per second, modulated within a shot (faster rate for the important or violent beat, slower for mass); cartoon explosions run at 12 fps with a 1–3 frame fast phase then deceleration; one frame of anticipation already improves readability. Gilland's contribution is qualitative (energy path first, stylize and simplify), not numeric.

### Cited Findings
- Ones = 24 drawings/s, twos = 12, threes = 8, fours = 6 at 24 fps; "framerate modulation" is changing the drawing rate inside a single cut while the film rate stays 24 — [Wave Motion Cannon](https://wavemotioncannon.com/2016/12/31/an-introduction-to-framerate-modulation/).
- TV anime standardized on threes after the 1960s; Miyazaki's Samurai Giants put most action on threes and the pitch on twos — [Wave Motion Cannon](https://wavemotioncannon.com/2016/12/31/an-introduction-to-framerate-modulation/).
- Modulation uses: slower rates suggest size and mass (Otsuka's threes for giants in Horus); varying rates creates visual hierarchy (Digimon Adventure fireball and electric effects draw the eye by running at a different rate); anime sometimes uses *lower* rates to imply speed, while Western cartoons raise the rate for fast action — [Wave Motion Cannon](https://wavemotioncannon.com/2016/12/31/an-introduction-to-framerate-modulation/).
- Kanada inherited irregular timing from Keiichiro Kimura (Tiger Mask opening moves from twos to ones) — [Wave Motion Cannon](https://wavemotioncannon.com/2016/12/31/an-introduction-to-framerate-modulation/).
- Cartoon explosion timing in AE: 12 fps; the blast is very fast for about 1–3 frames then decelerates like air resistance; initial burst = a two-frame line; fizzle line = three frames; a few frames of pause before secondary lines; the slow build shrinks for **one frame** at its end (anticipation squash before release); one-frame flash — [School of Motion](https://www.schoolofmotion.com/tutorials/cartoon-explosion-after-effects).
- Mariel Cartwright (Skullgirls): anticipation gives moves contrast, readability and power; "even a frame of anticipation" improves readability; designers may give only six frames for a punch *(snippet)* — [80.lv](https://80.lv/articles/tips-on-making-fluid-and-powerful-animations).
- Too much anticipation feels like input lag; too much recovery feels sticky *(snippet)* — [Slynyrd Pixelblog 9](https://slynyrd.com/blog/2018/9/8/pixelblog-9-melee-attacks).
- Fire Emblem sprite analysis: most frames on 3s; a key held seven extra frames for anticipation; the smear is on 2s to give a sudden snap *(snippet)* — [lost-worlds blog](https://lost-worlds.neocities.org/blog/2024/10/20/fire-emblem-animation/).
- Gilland (Elemental Magic): capture the underlying energy and movement before detail; an energy pattern follows a logical path until the energy dissipates; "stylize, simplify, and find the energy focus"; magic effects may set physics aside and follow their own rules *(preview excerpts and secondary citation)* — [O'Reilly preview ch. 2](https://www.oreilly.com/library/view/elemental-magic/9780240811635/000_9781136137259_chapter2.html), [Autodesk Research "Energy-Brushes"](https://www.research.autodesk.com/app/uploads/2023/03/energybrushes-interactive-tools-for.pdf_recLZKwlbN9z9hOXd.pdf).
- 2D FX artist Dmitry Sarkisov: more frames is smoother but "doesn't always work"; he uses double framing (twos) for velocity and dynamics — [80.lv](https://80.lv/articles/stylized-animated-2d-effects-tips-and-tricks).
- Flipbook practice: use temporal remapping to fit N source frames into M output frames, linearly or non-linearly, which also tunes acceleration and damping — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/).

### Inferences (numeric encodings — unverified, for spec defaults)
- **Phase budget** for a one-shot effect of N flipbook frames: anticipation 10–20 % (min 1 frame), release/peak 10–15 % (1–3 frames, reach ≥ 70 % of max size here), sustain 0–20 %, dissipation 50–65 %. For a 16-frame sheet: 2 / 2 / 2 / 10.
- **Non-linear frame sampling** (follows the vfxdoc remap point): spend flipbook frames where change is fastest. Sample source time `t_i = T * (i/(N-1))^p` with p ≈ 1.6–2.2, i.e. dense early, sparse late; and play the sheet at constant rate in engine. This is "ones on the impact, threes on the dissipation" baked into the sheet.
- **Drawing-rate presets**: impact/slash core on ones for 2–4 frames, then twos; smoke, aura, lingering embers on threes; giant/heavy effects on threes throughout; secondary elements deliberately at a different rate from the primary (hierarchy).
- **Size curve**: `s(u) = 1 - (1-u)^k`, k = 3–5 (ease-out expo-like); slashes k≈5, smoke k≈3.
- **Smear**: 1–2 frames, length 1.5–3× the per-frame travel, on the frames right after release only; the frame after the smear shows the shape already at 85–100 % extent.
- **Anticipation** shapes: inward converging lines/particles (reverse of the burst, per the School of Motion time-reverse trick), 1-frame scale dip to 85–90 % before the pop.
- **Dissipation shapes** (Gilland-style "energy runs out"): mass breaks into fewer, smaller, more angular pieces; holes open from the origin outward (the origin was hottest first and dies first); pieces continue along the original force direction with decay; last 2 frames are isolated specks. Encode as erosion threshold 0→1 with the erosion centre at the origin + stroke taper to 0, never opacity ramp alone.
- **Boil**: held shapes still re-randomize every 2–3 frames with small amplitude (1–2 % of cell size).

### Gaps
- No primary Arc System Works or Riot (League of Legends) source on hand-drawn FX timing was found; the suggested GDC talks were not retrieved.
- Gilland's books were only available as preview excerpts; no numeric rules or his specific shape vocabulary (e.g. fire/water/smoke design chapters) could be cited.
- No source quantified smear-frame length or phase percentages; those are inference.
- "Bloop Animation" and GarageFarm smear-frame articles appeared in search but were not read.

---

## 4. Expressions that matter for procedural FX

### Takeaway
The expressions needed are simple and deterministic: stepped time (`posterizeTime` or `Math.floor(time*fps)/fps`), stepped seeds for boil, index-driven offsets for duplicated layers, `valueAtTime` for lag/trails, and cycle-safe evolution for loops. AE 26.0 added expression methods for finding keys/markers before/after a time, JavaScript engine only.

### Cited Findings
- AE 26.0 shipped new expression methods for getting the keyframes or markers before or after any given time; they work only in the JavaScript expression engine *(snippet)* — [Adobe community product update](https://community.adobe.com/productUpdates/314514/replies/7485490).
- AE 26.0 expression access to variable font axes through text animators *(snippet)* — [ae-expressions changelog](https://ae-expressions.docsforadobe.dev/introduction/changelog/).
- Rotation driven by `time ×` a constant is the standard constant-spin expression used in the cartoon explosion build — [School of Motion](https://www.schoolofmotion.com/tutorials/cartoon-explosion-after-effects).

### Inferences (expression snippets — standard expression language; test in AE)

The existing doc already lists wiggle, looped wiggle, loopOut, basic valueAtTime, seedRandom, flicker, exp decay. New, FX-specific ones:

```js
// E1 Stepped boil seed for any "Evolution"/"Random Seed"/"Conductivity" property (holds on twos at 24 fps)
stepFps = 12; Math.floor(time * stepFps) * 137.5;

// E2 Stepped wiggle that does not swim between steps
posterizeTime(12); wiggle(12, 6);

// E3 Stepped time without posterizeTime (works inside sampleImage / valueAtTime chains)
st = Math.floor(time * 12) / 12; thisProperty.valueAtTime(st);

// E4 Per-layer deterministic random, then per-step random on top
seedRandom(index, true); base = random(0.6, 1.4);
seedRandom(index * 1000 + Math.floor(time * 12), true); base * random(0.9, 1.1);

// E5 Radial burst placement for duplicated layers (position), N from a slider on a control layer
n = thisComp.layer("CTRL").effect("Count")("Slider");
a = (index - 1) / n * 2 * Math.PI; seedRandom(index, true); a += random(-0.15, 0.15);
r = thisComp.layer("CTRL").effect("Radius")("Slider") * random(0.7, 1.3);
[thisComp.width / 2 + Math.cos(a) * r, thisComp.height / 2 + Math.sin(a) * r];
// rotation companion: radiansToDegrees(a) + 90

// E6 Follow-the-leader trail (position of copy k lags the leader by k steps, stepped)
lead = thisComp.layer("LEAD"); lag = (index - lead.index) * (1 / 12);
lead.transform.position.valueAtTime(time - lag);
// opacity companion: 100 * Math.pow(0.7, index - lead.index)
// scale companion:   lead.transform.scale.valueAtTime(time - lag) * Math.pow(0.85, index - lead.index)

// E7 Index-staggered start (use on Trim Paths End / Scale with keyframes on the property)
d = 0.04; thisProperty.valueAtTime(time - (index - 1) * d);

// E8 Ease-out growth without keyframes (scale), life in seconds from layer inPoint
life = 0.4; k = 4; u = clamp((time - inPoint) / life, 0, 1); s = 100 * (1 - Math.pow(1 - u, k)); [s, s];

// E9 Stroke width taper to zero over life (shape stroke width)
life = 0.4; u = clamp((time - inPoint) / life, 0, 1); 40 * Math.pow(1 - u, 1.5);

// E10 Seamless loop evolution (Fractal Noise / Turbulent Displace with Cycle Evolution on, Cycle = c revolutions)
c = 2; loopDur = thisComp.duration; (time % loopDur) / loopDur * c * 360;

// E11 Seamless scroll for a tileable strip (Offset effect "Shift Center To"), exactly one tile per loop
loopDur = thisComp.duration; w = thisLayer.width;
[thisLayer.width / 2 + (time % loopDur) / loopDur * w, thisLayer.height / 2];

// E12 Lightning on/off gating (opacity): on 2 frames, off 1, random per cycle
f = Math.floor(time / thisComp.frameDuration); seedRandom(Math.floor(f / 3), true);
(f % 3 < 2 && random() > 0.2) ? 100 : 0;

// E13 Impact-frame polarity flip (Invert "Blend With Original", 0 = inverted, 100 = original)
f = Math.round((time - inPoint) / thisComp.frameDuration); (f == 0) ? 0 : 100;

// E14 Erosion threshold driven by life (Levels Input Black on a noise matte, 8-bpc units scaled to 0..1 in 32-bpc)
life = 0.5; u = clamp((time - inPoint) / life, 0, 1); linear(Math.pow(u, 1.5), 0, 1, 0, 1);

// E15 Time-remap hold to play a precomp on threes while the comp stays at 24/30
step = 3; f = Math.floor(timeToFrames(time) / step) * step; framesToTime(f);
```

- Use `seedRandom(x, true)` (timeless) for anything that must render identically across sheet cells; non-timeless random changes with the time-shifted copies that sheet_comp.jsx creates, which is desired only for boil.
- **Sheet-cell caveat**: sheet_comp.jsx places time-shifted copies of the source comp, so every expression must depend only on the source comp's own `time` (true for all of the above), never on the containing comp.
- ExtendScript sets these as strings: `prop.expression = "..."`; check `prop.canSetExpression` first (the lib already does).

### Gaps
- The exact names/signatures of the AE 26.0 "key/marker before/after time" expression methods were not retrieved.
- The ae-expressions reference was not re-fetched this session; snippets are standard-language but unverified against the 2026 docs.

---

## 5. ExtendScript automation: matchNames, keyframes, precomps, gaps, 2024–2026 changes

### Takeaway
ExtendScript remains the automation surface; almost everything in a recipe is scriptable by matchName, but **output-module Format cannot be set by script** (a user-made template applied by name is required), and effect sub-property matchNames should be discovered at runtime. Scripting additions in 24.x–26.x are mostly fonts/text and 3D (ThreeDModelLayer, ParametricMeshLayer); the one directly useful for FX rigs is 26.5's `Property.setLayerInputStage()` family for effect layer inputs.

### Cited Findings

**Changelog 22.0 → 27.1 beta** — all from the [ae-scripting changelog](https://ae-scripting.docsforadobe.dev/introduction/changelog/):
- 22.0 (Oct 2021): `Layer.id`, `Project.layerByID()`, `Property.essentialPropertySource`, `RenderQueue.queueNotify`, `RenderQueueItem.queueItemNotify`, `app.setMultiFrameRenderingConfig()`.
- 22.6: `Property.keyLabel()`, `Property.setLabelAtKey()`.
- 23.0 (Oct 2022): `AVLayer.setTrackMatte()`, `removeTrackMatte()`, `trackMatteLayer` (any layer can be a matte; `trackMatteType`, `isTrackMatte`, `hasTrackMatte` updated).
- 24.0 (Oct 2023): `getEnumAsString()`, `app.fonts` and Font objects, many `TextDocument` attributes. 24.2: vertical text layers. 24.3: `CharacterRange`/`ParagraphRange`, `app.purge(PurgeTarget.ALL_CACHES)` now includes disk cache. 24.4: `ThreeDModelLayer`. 24.5: `Project.replaceFont()`, `usedFonts`. 24.6: box-text attributes.
- 25.1 (Dec 2024): font-fallback hooks. 25.2: `LightLayer.lightSource` updated. 25.4 (Aug 2025): `app.restart()`.
- 26.0 (Jan 2026): `PropertyGroup.addVariableFontAxis()`, `Property.propertyParameters`, `Property.valueText`.
- 26.3 (Jun 2026): `LayerCollection.addParametricMesh()`, `ParametricMeshLayer`, `ParametricMeshType`, `ParametricMeshOptions`, `ParametricBevelOptions`; camera `FocusAreaWidth`, `NearFarBlurMultiplier` (Advanced 3D only).
- 26.5 (Sep 2026): `GuideOptions` and guide APIs; **`Property.layerInputStage`, `Property.setLayerInputStage()`, `Property.inputLayerAndStage`, `Property.setInputLayerAndStage()`, `Property.getInputStageCycleSafeLimit()`, `Property.LayerInputStageType`**; breaking change: guide enum integers differ between versions, compare against enum constants.
- 27.1 Beta build 52: `AVLayer.isMaterialSource`; material assignment APIs on `ParametricMeshLayer`, `ThreeDModelLayer`, `ShapeLayer`, `TextLayer`; `MaterialAssignmentPropertyGroup`, `MaterialPropertyGroup`; documented material/displacement matchNames. Beta, subject to change.
- Sources disagree on labels: one mirror attributes the font-fallback methods to 25.0 and another search summary placed `addVariableFontAxis`/`propertyParameters`/`valueText` under 26.3; the official page (used above) says 25.1 and 26.0 — [official changelog](https://ae-scripting.docsforadobe.dev/introduction/changelog/); contradicted in part by the [readthedocs mirror](https://after-effects-scripting-guide.readthedocs.io/introduction/changelog.html) *(snippet)*.

**Output module / render queue** — from [ae-scripting OutputModule](https://ae-scripting.docsforadobe.dev/renderqueue/outputmodule/) unless noted:
- `applyTemplate(name)` applies an existing template; `saveAsTemplate(name)` saves the current module as a template; `templates` is a read-only array of installed template names.
- `getSettings(GetSettingsFormat.STRING | NUMBER | STRING_SETTABLE | NUMBER_SETTABLE)` and `setSettings(obj)` exist since AE 13.0 (CC 2014). **Modifying settings can invalidate the OutputModule object; re-fetch it afterwards.**
- **"Format" is readable but not settable.** Settable keys shown: Crop, Crop Top/Bottom/Left/Right, and "Output File Info" → "Base Path", "Subfolder Path", "File Name" or "Full Flat Path". "File Template" is readable.
- `file` (read/write File), `includeSourceXMP`, `postRenderAction` (`NONE`, `IMPORT`, `IMPORT_AND_REPLACE_USAGE`, `SET_PROXY`).
- Community confirmation: setting Format raises "Invalid Value for key: Format. Property is read-only"; `applyTemplate("...")` only works if that template already exists on the machine, so it must be created by hand in the UI once *(snippet)* — [Adobe community](https://community.adobe.com/t5/after-effects-discussions/how-to-set-render-queue-item-outputmodule-format-to-openexr/m-p/13948269).
- Channels enum values via settings: RGB = 0, RGB + Alpha = 1, Alpha = 2; choosing RGB + Alpha in the UI switches Color to Straight (Unmatted); a developer reported Channels being reset to RGB when 32-bit depth was chosen *(snippets)* — [Adobe community](https://community.adobe.com/t5/after-effects-discussions/how-to-access-the-output-module-settings-in-script/m-p/14260729), [Adobe community](https://community.adobe.com/t5/after-effects-discussions/export-rendering-rgb-alpha/m-p/14304552).

### Inferences

**I1. Runtime matchName dump (ES3) — resolves every "unverified" sub-property once per AE version.** Run on a scratch comp; cache the JSON per `app.version`.
```js
function RGVFX_dumpEffect(matchName) {
    var comp = app.project.items.addComp("RGVFX_probe", 64, 64, 1, 1, 24);
    var lyr = comp.layers.addSolid([0, 0, 0], "probe", 64, 64, 1);
    var out = [];
    var fx, i, p;
    if (!lyr.property("ADBE Effect Parade").canAddProperty(matchName)) {
        comp.remove();
        return null;                       // effect missing on this install
    }
    fx = lyr.property("ADBE Effect Parade").addProperty(matchName);
    for (i = 1; i <= fx.numProperties; i++) {
        p = fx.property(i);
        out.push([i, p.name, p.matchName, String(p.propertyValueType), p.hasMin ? p.minValue : "", p.hasMax ? p.maxValue : ""].join("\t"));
    }
    comp.remove();
    return out.join("\n");
}
```
Notes: `p.hasMin`/`minValue` throw on some non-numeric properties in older builds; wrap in try/catch. Popup (dropdown) parameters are set by 1-based integer index, and separators inside the menu count as items, so resolve option indices by trial or (26.0+) inspect `Property.propertyParameters` (cited in the changelog; described in the scripting guide as the list of dropdown item strings — treat as unverified here).

**I2. Shape-layer matchNames needed for the recipes** (from the researcher's memory of the ae-scripting shape-layer page; not re-fetched this session; hitspark.jsx already uses the first group successfully):
`ADBE Root Vectors Group` (Contents), `ADBE Vector Group`, `ADBE Vectors Group` (group contents), `ADBE Vector Shape - Group` (path; value property `ADBE Vector Shape`), `ADBE Vector Shape - Rect`, `ADBE Vector Shape - Ellipse`, `ADBE Vector Shape - Star`, `ADBE Vector Graphic - Stroke` (`ADBE Vector Stroke Color`, `ADBE Vector Stroke Width`, `ADBE Vector Stroke Line Cap`), `ADBE Vector Graphic - Fill`, `ADBE Vector Graphic - G-Fill`, `ADBE Vector Filter - Trim` (`ADBE Vector Trim Start/End/Offset`), `ADBE Vector Filter - Repeater` (`ADBE Vector Repeater Copies`, transform group `ADBE Vector Repeater Transform`), `ADBE Vector Filter - Roughen` (Wiggle Paths), `ADBE Vector Filter - Wiggler` (Wiggle Transform), `ADBE Vector Filter - Zigzag`, `ADBE Vector Filter - PB` (Pucker & Bloat), `ADBE Vector Filter - Twist`, `ADBE Vector Filter - Offset`, `ADBE Vector Filter - RC` (Round Corners), `ADBE Vector Filter - Merge`; stroke taper group `ADBE Vector Stroke Taper` with `ADBE Vector Taper Start Length`, `ADBE Vector Taper End Length`, `ADBE Vector Taper Start Width`, `ADBE Vector Taper End Width`, `ADBE Vector Taper Start Ease`, `ADBE Vector Taper End Ease`; dashes `ADBE Vector Stroke Dashes` / `ADBE Vector Stroke Dash 1` / `ADBE Vector Stroke Gap 1` / `ADBE Vector Stroke Offset`. **All unverified this session**; verify with `canAddProperty`.

**I3. Scriptable building blocks (ES3)**
```js
// Bezier arc path for a slash
var shp = new Shape();
shp.vertices = [[-180, 60], [0, -90], [180, 60]];
shp.inTangents = [[0, 0], [-110, 0], [0, 0]];
shp.outTangents = [[0, 0], [110, 0], [0, 0]];
shp.closed = false;
pathGroup.property("ADBE Vector Shape").setValue(shp);

// Hold keys (true stepped animation without expressions)
prop.setValueAtTime(t, v);
prop.setInterpolationTypeAtKey(prop.nearestKeyIndex(t), KeyframeInterpolationType.HOLD, KeyframeInterpolationType.HOLD);

// Ease-out key
var ez = new KeyframeEase(0, 85);
prop.setTemporalEaseAtKey(k, [ez], [ez]);   // one KeyframeEase per dimension: 1 for 1D/spatial, 2-3 for scale

// Adjustment layer
var adj = comp.layers.addSolid([1, 1, 1], "FX adj", comp.width, comp.height, 1); adj.adjustmentLayer = true;

// Precompose (indices array, moveAllAttributes = true)
var pre = comp.layers.precompose([lyr.index], "RGVFX_pre_burst", true);

// Track matte (23.0+)
target.setTrackMatte(matteLayer, TrackMatteType.LUMA);

// Layer parameter of an effect (e.g. Displacement Map layer): set to a layer index
fx.property(1).setValue(mapLayer.index);

// Blend mode, collapse, quality
lyr.blendingMode = BlendingMode.ADD; lyr.collapseTransformation = true;

// Time remap on a precomp layer
lyr.timeRemapEnabled = true; lyr.property("ADBE Time Remapping").expression = "...E15...";

// Project bit depth: 8, 16 or 32
app.project.bitsPerChannel = 16;
```

**I4. Known scripting gaps / traps relevant to RGVFX**
- Output-module **Format, codec/format options (PNG vs TIFF, depth), Channels reliably** → require a pre-made template (cited). RGVFX already assumes template "RGVFX PNG RGBA Straight"; add a preflight that checks `om.templates` for it and emits a clear user instruction when missing (one-time manual step: Edit › Templates › Output Module).
- After `setSettings`, re-acquire `rqItem.outputModule(1)` (cited invalidation warning).
- Effect **layer-input stage** (Source / Masks / Effects & Masks) was not scriptable before 26.5; with 26.5 `Property.setLayerInputStage()` is listed (cited). The meaning (it controls that dropdown) is inferred from the name. For older versions, the workaround stays "precompose the map layer".
- **Curves** custom curve data, **Colorama** output cycle, **Liquify/Mesh Warp** meshes, **Puppet** pins, paint strokes and Roto data are custom/no-value properties: not settable via `setValue`; use Tint/Tritone/CC Toner/Levels instead of Curves/Colorama in generated recipes, or ship an `.ffx` preset and `layer.applyPreset(File)`.
- `applyPreset` acts on **selected** layers; deselect others first.
- Media Encoder queueing from script: `app.project.renderQueue.queueInAME(render_immediately)` exists but encoding presets are not controllable from the AE side (researcher's memory, unverified); PNG sequences should go through the AE render queue or aerender anyway.
- Scripts cannot answer modal dialogs; wrap with `app.beginSuppressDialogs()` / `app.endSuppressDialogs(false)`.
- `aerender` uses the saved project's render-queue items; a template name can be passed with `-OMtemplate`, which is the other route around the Format gap.
- Font/text additions (24.x–25.x) matter only for rune text in magic circles (`TextDocument.fontObject`, `app.fonts`).
- 3D additions (ThreeDModelLayer 24.4, ParametricMeshLayer 26.3, materials 27.1 beta) enable native 3D primitives (e.g. a torus/cylinder for a 3D shock ring or slash mesh) inside AE, but Advanced 3D renderer output for stylized flipbooks is untested here; Blender remains the 3D route in this project.

### Gaps
- The semantics and enum values of `LayerInputStageType` (26.5) were not read from its own doc page.
- Whether `queueInAME` and AME presets are scriptable in 2026 was not checked.
- No official statement was found on a UXP replacement timeline beyond what the existing project doc already records.
- The shape-layer matchName list (I2) was not re-verified against the docs in this session.

---

## 6. Sprite sheet assembly in AE; edge bleed, premultiplication fringes; glow for additive vs alpha sprites

### Takeaway
Render straight (unmatted) alpha with enough empty margin per cell, keep grid counts and texture sizes power-of-two, and treat the comp background colour as part of the premultiplication maths; fringes come from a premultiplied render being read as straight (or the reverse). Glow must be authored differently for additive and alpha-blended sprites (inference).

### Cited Findings
- Pack frames in a grid of rows × columns; use **power-of-two row/column counts (2, 4, 8, 16, 32) and power-of-two texture sizes**; aim for sheet ratios 1:1, 2:1, 4:1, 1:2, 1:4; breaking these risks mip artifacts because deeper mips do not split cells on whole pixels — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/).
- Render with sufficient space around the effect so it is fully contained in the card; if content touches the edge, fade it out manually or with a gradient on alpha ("edge fading") — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/).
- Crop frames to remove blank space for efficient alpha coverage, but over-cropping forces edge fixing — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/).
- For semi-transparent pixels rendered over a known background colour, remove the background with an inverse lerp by alpha (un-premultiply); because the division blows up, only apply it above a low alpha threshold — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/).
- Frame count trades against per-frame resolution and memory; frame blending / optical-flow blending reduce the frames needed; start from a source longer than the desired loop for seamless loops — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/).
- Tool chain named: AE for sequencing and fixes + Photoshop/XnView for packing (many manual steps) — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/).
- Black fringing appears when a premultiplied render is interpreted as straight; general advice is to render straight *(snippet)* — [Creative COW](https://creativecow.net/?p=57034).
- After Effects can premultiply with **any** colour: the matte colour follows the comp background colour *(snippet)* — [ProVideo Coalition](https://www.provideocoalition.com/alpha-channels-premultiplied-vs-straight/).
- Straight vs premultiplied must match between artwork and engine material to avoid fringes *(snippet)* — [Cinevva sprite guide](https://app.cinevva.com/guides/sprites/effects).
- Roblox developers report black outlines on particles as a recurring problem *(thread title/snippet only)* — [Roblox DevForum](https://devforum.roblox.com/t/particles-have-black-outlines/2685170).
- Third-party helpers exist (not for recipes): Sheetah (one-click comp → sprite sheet) — [aescripts](https://aescripts.com/sheetah-spritesheet-tools/); PixFlipBook (reads sheets back inside AE) — [itch.io](https://wunkolo.itch.io/pixflipbook).

### Inferences
- **Two in-AE grid methods**: (a) time-shifted copies of the source comp, one per cell (what sheet_comp.jsx does; exact, scriptable, no extra effects); (b) one layer per cell with Time Remap expression `framesToTime(index-1)` — same result, more expression overhead. A third: `CC RepeTile`/Motion Tile cannot time-offset tiles, so they do not make flipbooks. External packing (PNG sequence → Pillow/ImageMagick on the Linux side) remains the most controllable because padding/dilation happens there.
- **Margins**: keep content inside the central ~90 % of the cell (≥ 5 % or ≥ 8 px margin at 256 px cells, whichever is larger) so bilinear filtering and mips do not pull neighbours in; glow radius counts as content. Preflight in AE: add a guide layer with a rectangular stroke at the safe area; or script a check by rendering alpha and testing the border band in the packer.
- **Fringe rule for Roblox (straight alpha PNG, bilinear sampled)**: RGB under alpha = 0 still gets filtered in. So (1) set comp background to black for additive assets or to the effect's dominant colour for alpha-blended assets before rendering straight; (2) dilate RGB outward in post (existing doc §5.4) — a colour-matched, non-black RGB under transparent pixels is the actual fix for dark halos; (3) never render "Premultiplied (Matted)" for Roblox.
- **Glow, additive sprites** (LightEmission = 1 in Roblox): alpha matters little, luminance is everything. Author on black, keep the glow in RGB, and derive alpha = max(R,G,B) (Unmult-style; `ADBE Shift Channels` with Take Alpha From = Lightness/Luminance, or `ADBE Set Matte3` from a luminance copy; then `ADBE Remove Color Matting` with black to restore straight colour). Wide low-level glow survives because add never darkens.
- **Glow, alpha-blended sprites** (LightEmission = 0, toon smoke, ink, impact silhouettes): a glow halo becomes a semi-transparent rim that will look grey/dirty over bright scenes and bands at 8 bits. Either omit glow (let Roblox Bloom do it) or tighten it (radius ≤ 3–4 % of cell) and make sure its RGB is the saturated glow colour with only alpha falling off.
- **Colour depth**: work 16-bpc minimum (32-bpc for stacked glows per the existing doc), export 8-bpc PNG; add 0.3–0.5 % noise (`ADBE Noise`, Clip Result on) before the 8-bit conversion to dither wide glow falloffs and avoid banding; roll highlights off below 1.0 before export because PNG clips.
- **Split-channel option**: where an effect needs both a hard toon body and soft glow, export two sheets (body = alpha-blended, glow = additive) and layer two ParticleEmitters; this avoids the grey-rim problem entirely.
- **Hybrid LightEmission** values between 0 and 1 in Roblox are a blend of both behaviours; author as additive if > 0.5.

### Gaps
- No realtimevfx.com thread on AE flipbook authoring was retrieved; the suggested source remains unread.
- No source gave pixel padding values; margins above are inference.
- Roblox's exact handling of straight-alpha edge pixels (whether it bleeds/dilates on upload in 2026) was not researched here (outside this assignment; adjacent researchers may cover it).
- The Creative COW / ProVideo Coalition / Adobe community points are from search snippets, not full-page reads.

---

## 7. Tileable scroll textures in AE (Offset, Motion Tile, Fractal Noise cycle evolution)

### Takeaway
No source in this session documented a tileable-texture workflow in AE beyond the already-recorded Fractal Noise Cycle Evolution loop; the verified pieces are the effect matchNames (`ADBE Offset`, `ADBE Tile`, `CC RepeTile`, `CC Tiler`) and the general rule that temporal looping is "tiling over time" best made from a longer source. The procedures below are inference.

### Cited Findings
- Offset = `ADBE Offset`, Motion Tile = `ADBE Tile`, CC RepeTile = `CC RepeTile`, CC Tiler = `CC Tiler` — [ae-scripting matchnames](https://ae-scripting.docsforadobe.dev/matchnames/effects/firstparty/).
- Fractal Noise: Evolution makes features form and disperse while Offset Turbulence translates them *(snippet)* — [ProVideo Coalition](https://www.provideocoalition.com/pulse_rays/).
- A seamless temporal loop is analogous to spatial tiling and works better from a source sequence longer than the loop — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/).
- Polar Coordinates needs square sources for undistorted results *(snippet)* — [ProVideo Coalition](https://www.provideocoalition.com/pulse_rays/).

### Inferences (procedures — unverified)
- **T1. Make any layer tile (cross-blend method)**: precomp the texture at tile size W×H → apply `ADBE Offset` with Shift Center To = [W, H] (i.e. half-tile shift; default centre is [W/2, H/2]) so the seams move to the middle → hide the seam cross: duplicate the un-offset precomp above, mask it with a feathered rectangle/ellipse covering the centre cross (feather 15–25 % of W) → precomp again. Result tiles in both axes. For one-axis scroll textures (beams, trails) only shift X and only blend a vertical band.
- **T2. Tileable noise by construction (mirror method)**: Fractal Noise → Motion Tile (`ADBE Tile`) with Output Width/Height 200 %, Mirror Edges on → crop to the 2×2 mirrored block. Always seamless, but mirror symmetry is visible; break it with a second, non-mirrored noise multiplied in via T1.
- **T3. Tileable in one axis via polar round-trip**: build the strip, Polar Coordinates Rect→Polar, fix the seam radially (blur/clone across the single seam line at 12 o'clock), Polar→Rect back. Costs resolution; use 2× size.
- **T4. Scrolling inside a loop**: animate Offset's Shift Center by exactly an integer number of tile widths over the loop (expression E11); combine with E10 (cycle evolution) so both the scroll and the boil loop. Do **not** animate Fractal Noise Offset Turbulence for loops (the existing doc notes it breaks the loop); scroll the baked tile with Offset instead.
- **T5. Verify tiling in AE**: preview comp at 2×2 tile size with `CC RepeTile` (Expand Right/Down = W/H, Tiling = Repeat) or Motion Tile (Output 200 %, no mirror) and inspect seams; script it as a throwaway check comp.
- **T6. Roblox use**: Beam/Trail textures scroll along U in engine (TextureSpeed), so only X-tiling is needed; author 4:1 or 2:1 strips (e.g. 1024×256), alpha fading to 0 at top and bottom edges (V does not tile on a Beam), no glow crossing the V edges.
- **T7. Flow-style textures for slashes/trails**: horizontal streak noise (Fractal Noise, Scale W 600–1200 / H 15–40, Contrast 200) → Levels → vertical Ramp multiply (soft top/bottom) → horizontal Ramp for head-bright/tail-dim only if the texture is stretched once (TextureMode Stretch) rather than tiled.
- **T8. Gradient-encoded erosion textures**: keep the pre-threshold greyscale (do not threshold in AE) so the engine or a later pass can threshold it over lifetime; in Roblox this maps to flipbook frames generated by sweeping the threshold (E14), since there is no custom shader.

### Gaps
- Adobe's reference for Offset and Motion Tile parameters was not fetched (helpx 403); parameter names (Shift Center To, Blend With Original; Tile Center, Tile Width/Height, Output Width/Height, Mirror Edges, Phase, Horizontal Phase Shift) are from memory.
- No tutorial or realtimevfx thread on making tileable textures in AE was retrieved; T1–T8 are untested here.
- Roblox Beam/Trail texture facts in T6 come from general knowledge, not a source read in this session.
