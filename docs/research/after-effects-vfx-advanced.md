# Advanced Adobe After Effects for VFX, Motion and Game VFX — Studio-Standard Reference

> Research for the RGVFX skill: a VFX prompt enhancer that turns "fire sword slash" into a production spec and then drives After Effects (via an MCP bridge to the user's own AE install), Blender and Roblox Studio.
> Compiled 2026-12-19. Current AE line: **27.x** (UXP beta targets AE 27.1+; a 27.0 bug report exists). Version-specific claims carry a source URL. **(unverified)** marks anything I could not confirm from a primary or reputable source. Parameter names come from the AE UI as I know it unless a source is cited. An agent should still read the real names at runtime by enumerating properties (§7.4).

---

## 0. TL;DR for the enhancer

1. **Decide the delivery target first.** It changes everything downstream:
   - *Additive game sprite* (fire, energy, sparks, glow): render RGB on pure black. Roblox uses `LightEmission = 1`.
   - *Alpha-blended game sprite* (smoke, dust, debris, dark magic): RGBA with straight alpha and dilated edges.
   - *Motion/compositing shot*: 32-bpc linear, OCIO/ACES where needed, EXR/ProRes 4444.
2. **Every effect has three beats: anticipation → impact → dissipation.** Impact peaks within the first ~25% of the lifetime ([VFX Apprentice / LoL style guide](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)).
3. **Flipbook cells are a power-of-two grid.** Roblox supports `Grid2x2`/`Grid4x4`/`Grid8x8`/`Custom`, plays at most 30 fps, and expects square power-of-two textures up to 1024 ([Roblox docs](https://create.roblox.com/docs/effects/particle-emitters), [devforum](https://devforum.roblox.com/t/particles%E2%80%99-flipbook-release/2029388)).
4. **Drive AE one atomic ExtendScript step at a time** through the MCP bridge. Add effects by **matchName** (`"ADBE Glo2"`, `"ADBE Fractal Noise"`…) and set the render template last (§7).

---

## 1. Core compositing for VFX

### 1.1 Blend modes: which one, and when

| Mode | Math (simplified) | Use for | Pitfalls |
|---|---|---|---|
| **Add** (≈ Photoshop *Linear Dodge*) | A + B | Fire, energy, sparks, glows, lens flares, anything that *emits* light. Matches engine additive blending (Roblox `LightEmission=1`, Unity/Unreal Additive). | Clips quickly in 8/16-bpc. In 32-bpc values can exceed 1.0 and must be tone-mapped before 8-bit export. |
| **Screen** | 1 − (1−A)(1−B) | A "softer add" that never exceeds 1.0. Handy in 8-bit motion work and for flares over bright plates. | Does **not** match engine additive, so a preview made with Screen looks dimmer than the result in-engine. Behaves differently in linear/32-bpc. |
| **Linear Dodge** | AE has no separate mode with this name; **Add** is the equivalent. | — | Prompts that say "Linear Dodge" should be mapped to `BlendingMode.ADD`. |
| **Lighter Color / Lighten** | max(A,B) | Overlapping energy strands without hot-spot build-up. | Loses additive "energy accumulation". |
| **Multiply** | A × B | Darkening, scorch decals, shadow-magic underlays. | — |
| **Overlay / Soft Light** | contrast blend | Color grading passes, adding texture into a core. | — |
| **Stencil Alpha / Silhouette Alpha** | uses layer alpha to cut everything below | Masking a whole stack to a shape (for example a sword-trail ribbon). | Affects all layers below, so isolate it in a precomp. |
| **Alpha Add** | adds alpha | Seamless joins between two complementary mattes. | — |

The AE docs note that glows, blurs and some blend modes behave differently in 32-bpc than at lower depths, and that 32-bpc values can go below 0.0 and above 1.0 ([Adobe – Color basics](https://helpx.adobe.com/dk/after-effects/desktop/adjust-colors/color-basics/color-basics.html)).

### 1.2 Track mattes, precomps, adjustment layers

- **Track mattes**: Alpha, Alpha Inverted, Luma, Luma Inverted. Since AE 23 any layer can serve as the matte through the track-matte pick-whip, with no need to sit directly above. ExtendScript exposes `Layer.setTrackMatte(matteLayer, TrackMatteType.LUMA)` **(unverified: API name and version; check [ae-scripting Layer](https://ae-scripting.docsforadobe.dev/layer/layer/))**. VFX uses:
  - *Luma matte erosion*: an animated Fractal Noise used as a luma matte, with Levels pushing it from black to white, dissolves a shape organically. This is the standard "dissipation" technique.
  - *Gradient wipe reveal*: a Linear or Radial Wipe on a matte drives a slash-trail reveal.
- **Precomps** (`Layer > Pre-compose`, script: `comp.layers.precompose(indices, name, moveAllAttributes)`). Structure VFX as `FX_Master` → `Core`, `Glow`, `Sparks`, `Smoke`, `Distortion` subcomps. Turn on **Collapse Transformations** only for vector or 3D pass-through, because it changes effect order.
- **Adjustment layers** apply effects to everything below them. Use them for global glow, grade, film-grain, or chromatic aberration passes, and keep them *inside* the FX precomp so they never touch the game background.

### 1.3 32-bpc linear workflow

- Set **Project Settings → Color → Bit Depth: 32 bits per channel (float)**. Floating point keeps overbright energy (values > 1.0) through blur and glow chains, so cores bloom to white naturally ([Adobe – Color basics](https://helpx.adobe.com/dk/after-effects/desktop/adjust-colors/color-basics/color-basics.html)).
- **Linearize Working Space** and **Blend Colors Using 1.0 Gamma** are separate options. AE is not linear by default, and the user has to enable them ([Adobe community](https://community.adobe.com/t5/after-effects-discussions/linear-colour-opencolorio/m-p/9856178)). An AE 27.0 user report describes wrong display compensation with Linearize Working Space at 32-bpc **(single unverified report)** ([bug report](https://community.adobe.com/bug-reports-528/after-effects-27-0-incorrect-gamma-compensation-in-32-bpc-linearized-rec-709-1659515)).
- **Game-sprite rule:** do the build in 32-bpc linear. Before PNG output, compress highlights with *Exposure* (`"ADBE Exposure2"`), Curves, or an OCIO view transform, because 8-bit PNG clips everything above 1.0 to flat white.

### 1.4 Color management: OCIO and ACES status

- **Native OCIO/ACES** went live in **AE 23.2** ([Adobe community thread](https://community.adobe.com/questions-534/welcome-to-native-ocio-aces-support-in-after-effects-314170)).
- Enable it in **Project Settings → Color → Color Engine: OCIO color managed**. The default is *Adobe color managed* (ICC-based) ([Adobe – OCIO & ACES](https://helpx.adobe.com/after-effects/desktop/adjust-colors/opencolorio-and-aces-color-management/opencolorio-aces-color-management.html)).
- **AE 26.5** upgraded OpenColorIO to **2.5.1**, which adds native **ACES 2.0** configs ("ACES 2.0 CG v4.0", "ACES 2.0 Studio v4.0") (same source).
- The **OCIO File Transform** and **OCIO Color Space Transform** effects work without enabling project-level OCIO (same source).
- *Enhancer guidance*: for game sprites, stay in sRGB output. ACES is for film/cinematic shots, or to match Blender's AgX/Filmic look when compositing Blender renders.

### 1.5 Glow stacking

AE's native **Glow** (`"ADBE Glo2"`) parameters are Glow Based On (Color Channels / Alpha Channel), Glow Threshold, Glow Radius, Glow Intensity, Composite Original (On Top / Behind / None), Glow Operation (blend mode), Glow Colors (Original Colors / A & B Colors / Arbitrary Map), Color Looping, Color Loops, Color Phase, A & B Midpoint, Color A, Color B, and Glow Dimensions.

Studio technique: **stack three or more glows of increasing radius and decreasing intensity**. A single wide glow looks muddy; a stack looks like real light falloff.

| Pass | Radius (px @ 512 cell) | Intensity | Threshold | Purpose |
|---|---|---|---|---|
| Tight | 5–15 | 1.0–2.0 | 60–80% | Hot core / white-out |
| Mid | 30–60 | 0.5–1.0 | 40–60% | Body color |
| Wide | 100–300 | 0.2–0.5 | 20–40% | Ambient bloom |

Variants:
- **Duplicate-and-blur:** duplicate the layer, apply Fast Box Blur (Iterations 3), set the duplicate to Add, and repeat at radii ×3. This is cheaper and more controllable than Glow.
- **Color-ramped glow:** use Glow Colors = A & B, with A as the core color and B as the edge color (fire: A = `#FFE9A0`, B = `#FF4A00`).
- **Third-party:** **Deep Glow / Deep Glow 2** (Plugin Everything, aescripts) is the de-facto "physically accurate" glow. v2 adds cinematic tonemapping, RGB radius multipliers, lens-dirt texturing and multicolor tint ([aescripts listing](https://aescripts.com/deep-glow/?aff=50)). v1 and v2 install side by side ([forum](https://aescripts.com/forums/discussion/3968/deep-glow-2)).

**Hot-core rule:** an energy element reads as bright when its **center desaturates toward white** while its edges stay saturated. Do this with an over-1.0 value in 32-bpc, or with a white-hot core layer on Add.

---

## 2. Native effects that matter for VFX

The parameter names below are taken from the AE UI. The matchNames come from [ae-scripting first-party matchnames](https://ae-scripting.docsforadobe.dev/matchnames/effects/firstparty/).

### 2.1 Procedural noise and distortion (the workhorses)

**Fractal Noise** (`"ADBE Fractal Noise"`). Base texture for fire, smoke, energy, magic, water and erosion mattes.
- Parameters: Fractal Type (Basic, Turbulent Smooth, Turbulent Sharp, Dynamic, Max, Smeary, Swirly, Rocky, Strings…), Noise Type (Block, Linear, Soft Linear, Spline), Invert, **Contrast** (VFX: 150–400), **Brightness** (−50…+50), Overflow (Clip / Soft Clamp / Wrap Back / Allow HDR Results), Transform (Rotation, Uniform Scaling, Scale / Scale Width / Scale Height, **Offset Turbulence**, Perspective Offset), **Complexity** (1–20; 4–8 typical), Sub Settings (Sub Influence %, Sub Scaling, Sub Rotation, Sub Offset), **Evolution** (angle), Evolution Options (**Cycle Evolution**, **Cycle (in Revolutions)**, Random Seed), Opacity, Blending Mode.
- *Seamless loop*: tick Cycle Evolution, set Cycle = N, and animate Evolution from 0 to N×360° over the comp length. A continuously moving Offset Turbulence breaks the loop unless it is compensated; prefer evolution-only motion for loops.
- *Fire recipe*: Turbulent Sharp, Contrast ~250, Scale Height > Scale Width (≈ 200 × 60) for vertical licks, Offset Turbulence animated upward, then Colorama or CC Toner to map onto a fire ramp, then a luma-matte gradient to fade out at the top.

**Turbulent Noise** (`"ADBE AIF Perlin Noise 3D"`) is a faster, GPU-friendly sibling of Fractal Noise.

**Turbulent Displace** (`"ADBE Turbulent Displace"`). Gives organic wobble to shapes: fire edges, smoke wisps, heat shimmer, energy tendrils.
- Parameters: Displacement (Turbulent, Bulge, Twist, Turbulent Smoother, Bulge Smoother, Twist Smoother, Vertical/Horizontal Displacement, Cross Displacement), **Amount** (20–150), **Size** (20–200), Offset (Turbulence), Complexity, Evolution, Evolution Options (Cycle Evolution, Cycle, Random Seed), Pinning (None / Pin All / Pin Edges…), Resize Layer, Antialiasing for Best Quality.
- Stack two copies, one large-and-slow and one small-and-fast, for convincing fire.

**Displacement Map** (`"ADBE Displacement Map"`). Displaces using a map layer, usually a precomped Fractal Noise. Parameters: Displacement Map Layer, Use For Horizontal/Vertical Displacement (Red / Green / Blue / Alpha / Luminance…), Max Horizontal/Vertical Displacement, Displacement Map Behavior (Center / Stretch / Tile), Edge Behavior (Wrap Pixels Around), Expand Output. Used for heat haze, shockwave refraction, and water.

**Wave Warp** (`"ADBE Wave Warp"`). Parameters: Wave Type (Sine, Square, Triangle, Sawtooth, Circle, Semicircle, Uncircle, Noise, Smooth Noise), Wave Height, Wave Width, Direction, Wave Speed, Pinning, Phase, Antialiasing. Use for magical ripples, flag-like energy ribbons and cartoon wobble.

**Polar Coordinates** (`"ADBE Polar Coordinates"`). Parameters: Interpolation (%), Type of Conversion (Rect to Polar / Polar to Rect).
- *Shockwave ring*: draw a horizontal band (gradient plus noise) across the comp, then apply Polar Coordinates with Rect to Polar and Interpolation 100%. The result is a ring. Animate the band's vertical position to expand the ring.
- *Magic circle*: lay out runes or text in a horizontal strip, apply Rect to Polar to get a circular glyph ring, then rotate the precomp.
- *Radial speed lines (anime)*: Fractal Noise with Scale Width ≫ Height (streaks) followed by Rect to Polar.

### 2.2 Particles (native)

**CC Particle World** (`"CC Particle World"`). This is a 3D particle system.
- Birth Rate and Longevity (sec).
- Producer: Position X/Y/Z and Radius X/Y/Z.
- Physics:
  - Animation: Explosive, Direction Axis, Cone Axis, Viscouse, Twirl, Vortex, Fire, Jet Sideways, Fractal Omni, Fractal Uni…
  - Velocity, Inherit Velocity %, Gravity, Resistance, Direction Axis, Extra, Extra Angle.
  - Floor (Floor Position, Floor Action: Bounce…).
- Particle:
  - Particle Type: Line, Shaded Sphere, Faded Sphere, Darkened Sphere, Textured QuadPolygon, Star, Lens Convex/Concave…
  - Texture layer.
  - Birth Size, Death Size, Size Variation, Max Opacity.
  - Color Map: Birth to Death, Origin to Death, Custom.
  - Birth Color, Death Color.
  - Transfer Mode: Composite, Screen, Add, Black Matte.
- Extras: camera and depth cueing.

For sparks, use Explosive or Fire animation, Faded Sphere particles, Add transfer, and a high Birth Rate keyed to zero after 2–4 frames for a burst. Parameter list is from memory **(verify enumerated names at runtime)**.

**CC Particle Systems II** (`"CC Particle Systems II"`). The 2D counterpart, with the same concepts. It is fast and well suited to simple 2D sprite bursts.

### 2.3 Glow, blur, light

| Effect | matchName | VFX use | Key params |
|---|---|---|---|
| Glow | `ADBE Glo2` | bloom stack (§1.5) | Threshold, Radius, Intensity, Glow Colors |
| Fast Box Blur | `ADBE Box Blur2` | cheap soft glows, smoke softening | Blur Radius, **Iterations** (3 ≈ Gaussian), Repeat Edge Pixels |
| Gaussian Blur | `ADBE Gaussian Blur 2` | precise soft blur | Blurriness, Dimensions |
| Directional Blur | `ADBE Motion Blur` | streaks, speed smears | Direction, Blur Length |
| Radial Blur | `ADBE Radial Blur` | zoom / spin bursts | Amount, Center, Type (Spin / Zoom) |
| CC Radial Fast Blur | `CC Radial Fast Blur` | god-ray burst on impact | Center, Amount, Zoom (Standard / Brightest / Darkest) |
| CC Vector Blur | `CC Vector Blur` | smoke/energy flow along a map | Amount, Vector Map, Property |
| CC Light Rays | `CC Light Rays` | volumetric rays from a source | Intensity, Center, Radius, Warp Softness, Shape (Round / Square), Color from Source, Allow Brightening, Transfer Mode |
| Exposure | `ADBE Exposure2` | 32-bpc intensity control and highlight roll-off before export | Exposure (stops), Offset, Gamma Correction |

### 2.4 Time effects

- **Echo** (`"ADBE Echo"`). Parameters: Echo Time (seconds; **negative** gives trailing echoes), Number of Echoes (3–12), Starting Intensity, Decay (0.5–0.8), Echo Operator (Add, Maximum, Minimum, Screen, Composite in Back/Front, Blend). Use it for motion trails on slashes, projectiles and afterimages. It must be applied to a precomp of the moving layer.
- **Time Displacement** (`"ADBE Time Displacement"`). Parameters: Time Displacement Layer (a gradient or noise map), Max Displacement Time [sec], Time Resolution [fps], If Layer Sizes Differ: Stretch Map to Fit. Use it for "time-smear" melting, slit-scan, and wavy dissolve.
- **Posterize Time** (`"ADBE Posterize Time"`). Sets the frame rate of a layer. Prefer the `posterizeTime()` expression (§4) for per-property control.

### 2.5 Strokes and trails

- **Vegas** (`"APC Vegas"`). Parameters:
  - Stroke: Image Contours / Mask/Path.
  - Image Contours: Input Layer, Threshold, Pre-Blur, Tolerance, Render (All / Selected Contour).
  - Segments: **Segments**, **Length**, Segment Distribution, **Rotation** (animate for crawling energy), Random Phase, Random Seed.
  - Rendering: Blend Mode (Transparent / Over / Under / Stencil), Color, **Width**, **Hardness**, Start / Mid-point / End Opacity, Mid-point Position.

  It is the classic way to get **electric outlines, crawling energy borders and magic-circle tracers**. Add Glow and Turbulent Displace on top.
- **Stroke** (`"ADBE Stroke"`). Strokes a mask path with Start/End and Spacing. Use it for write-on runes and slash arcs. Animate End from 0 to 100 and Start with a 2–4 frame lag to get a moving "comet" segment.
- **Shape-layer Trim Paths** is the modern vector alternative for slash arcs and is Lottie-compatible.

### 2.6 Color ramps (luminance → element colors)

Build the effect **in grayscale**, then map luminance to a ramp. This keeps the content separate from the style, which is the same idea as the enhancer's content/style split.

| Effect | matchName | Use |
|---|---|---|
| Tint | `ADBE Tint` | Map Black To / Map White To: quick 2-color |
| Tritone | `ADBE Tritone` | Highlights / Midtones / Shadows |
| CC Toner | `CC Toner` | Tritone/Pentone (Highlights, Brights, Midtones, Darktones, Shadows): **best fire/energy ramp** |
| Colorama | `APC Colorama` | Full gradient map. Output Cycle wheel, preset palettes (e.g. *Fire*), Cycle Repetitions, Interpolate Palette, Blend With Original |
| Curves | `ADBE CurvesCustom` | Per-channel shaping (push red midtones for fire) |
| Levels | `ADBE Easy Levels2` | Matte contrast, erosion thresholding |
| Fill | `ADBE Fill` | Solid recolor of a shape/alpha |
| Gradient Ramp | `ADBE Ramp` | Linear/Radial gradients for mattes and falloff |

### 2.7 Matte utilities

- **Unmult (native, AE 26.0+)**: Keying category. Removes black backgrounds from fire/smoke stock and has a Background Color option for white. Community reports say it can leave residual alpha, and that it bands when the source already has transparency **(check build ≥ 26.3)** ([beta announcement](https://community.adobe.com/announcements-532/new-in-beta-unmult-effect-about-time-right-314503), [bug report](https://community.adobe.com/bug-reports-528/built-in-unmult-leaves-residual-alpha-instead-of-producing-fully-transparent-pixels-1630478), [26.0 news](https://www.newsshooter.com/2026/01/22/whats-new-in-adobe-after-effects-26-0/)).
- Simple Choker (`ADBE Simple Choker`), Matte Choker (`ADBE Matte Choker`), Minimax (`ADBE Minimax`): grow or shrink alpha. Minimax can also dilate color for edge padding (§5.4).
- Set Matte (`ADBE Set Matte3`), Shift Channels (`ADBE Shift Channels`): channel packing (for example noise in R, mask in G, erosion in B for engine shaders).
- Roughen Edges (`ADBE Roughen Edges`): toon or burning edges.

---

## 3. Industry-standard third-party plugins

| Plugin | Vendor | VFX role | Key parameters | Licensing (late 2026) |
|---|---|---|---|---|
| **Trapcode Particular** | Maxon (Red Giant) | The 3D particle standard: sparks, embers, magic dust, smoke, debris | Emitter Behavior (**Continuous, Explode, From Emitter Speed, Dynamic Form, Classic Form**). Emitter Type (Point, Layer, Layer Grid, 3D Model, Text/Mask, Light(s), Emit from Parent System…). **Particles/sec**, Velocity, Velocity Random, Velocity Distribution, Velocity from Emitter Motion. Direction (Uniform, Directional, Bi-Directional, Disc, Outwards, Inwards), Direction Spread. Particle: Life, Life Random, Particle Type (**Sprite, Sphere, Glow Sphere, Cloudlet, Streaklet, Star**…), Sphere Feather, Size, Size/Opacity over Life, Set Color (At Start, Random from Gradient, Over Life…), **Blend Mode** (Normal, Add, Screen, Lighten, Normal/Add over Life, Normal/Screen over Life). Physics: Gravity, Air Resistance (default 0.5), Wind, Air Turbulence, Fast Physics, Turbulence Field. Multi-system (System 2 params get an "S2" suffix). ([Maxon – Emitter](https://help.maxon.net/rg/en-us/Content/html/15-Trapcode-Particular-emitter.html), [Particle](https://help.maxon.net/rg/en-us/Content/html/22-Trapcode-Particular-particle.html), [Interface](https://help.maxon.net/rg/en-us/Content/html/03-Trapcode-Particular-overview-of-the-interface.html)) | Subscription only (Red Giant standalone or Maxon One) ([Digital Production](https://digitalproduction.com/2025/09/17/maxon-drops-red-giant-2026-0/)). matchName `"tc Particular"`; its sub-properties need matchNames such as `"tc Particular-0066"` because display names repeat ([PVC](https://www.provideocoalition.com/effects-match-names/), [Adobe forum](https://community.adobe.com/t5/after-effects-discussions/particular-scripting-jsx/m-p/14275073)) |
| **Trapcode Form** | Maxon | Particle *grids/forms* that never die: audio-reactive fields, magic glyph clouds, hologram meshes | Base Form, Particle, Glow, Streaklet, Rendering groups ([Maxon – Form](https://help.maxon.net/rg/en-us/Content/html/Cat_Form.html)) | Subscription |
| **Trapcode Mir** | Maxon | Fractal 3D surfaces: energy tunnels, terrain, abstract backgrounds | Geometry group, Fractal Amplitude (start at 0) ([Maxon – Mir](https://help.maxon.net/rg/en-us/Content/html/05-Mir-geometry.html)) | Subscription |
| **Trapcode Shine** | Maxon | Volumetric light rays from luminance (god rays, title bursts) | Pre-Process, Source Point, Ray Length, Shimmer, Boost Light, Colorize ([Maxon – Shine](https://help.maxon.net/rg/en-us/Content/html/Cat_Shine.html)) | Subscription |
| **Trapcode Starglow** | Maxon | Directional star streak glints (8-direction) on highlights: sparkles, holy, crystal | Streak Length (master), per-direction lengths and colors, Boost Light, Starglow Opacity ([Maxon – Starglow](https://help.maxon.net/rg/en-us/Content/html/05-Starglow-main-controls.html.md)) | Subscription |
| **Saber** | Video Copilot | Energy beams, lightsabers, neon outlines, electric strokes along masks/text | Preset, Core Type (Layer Masks / Text Layer…), Glow Intensity, Glow Spread, Glow Bias, Core Size, Flicker, Distortion; mask-path start/end ([Video Copilot](https://videocopilot.net/blog/2016/03/new-plug-in-saber-now-available-100-free), [Motion Array](https://motionarray.com/learn/post-production/video-copilots-free-saber-plug-in-review/)). Exact parameter list **(unverified)** | **Free** |
| **Optical Flares** | Video Copilot | Lens flares and light hits on impacts | Flare designer presets, Brightness, Scale, Position XY, Center Position, Source Type (Track Lights…) **(unverified names)** | Paid perpetual. Apple-Silicon / AE 27 compatibility **(unverified)**. Adobe warns at launch about plug-ins not ported to Apple silicon ([Adobe](https://helpx.adobe.com/ee/after-effects/desktop/get-started/technical-requirements/after-effects-apple-silicon.html)) |
| **Element 3D** | Video Copilot | GPU 3D models in AE: debris, shards, crystal meshes | Model groups, Particle Replicator, Render settings, Glow | Paid perpetual. Compatibility **(unverified)** |
| **Deep Glow / Deep Glow 2** | Plugin Everything (aescripts) | Physically based bloom | Radius, Exposure, Threshold, tonemapping, RGB radius multipliers, lens dirt (exact names **(unverified)**) ([aescripts](https://aescripts.com/deep-glow/?aff=50)) | Paid |
| **Plexus** | Rowbyte (aescripts) | Connected-points networks: tech/hologram/arcane constellations | Points, Lines (max distance), Triangulation, Renderers **(unverified)** | Paid |
| **Sheetah** | aescripts | Renders a comp straight to an optimized sprite atlas plus an engine data file ([aescripts](https://aescripts.com/sheetah-spritesheet-tools/) via [realtimevfx](https://realtimevfx.com/t/gray-backgrounds-for-flipbooks/1547)) | Packing/trim options **(unverified)** | Paid |

**Enhancer rule:** default to **native-only recipes**: Fractal Noise, Turbulent Displace, CC Particle World, Glow, CC Toner, Polar Coordinates and Vegas. These run on every AE install. Offer third-party "upgrade paths" only when the user confirms they own the plugin, and check from script that a matchName can be added (`canAddProperty`, §7) before using it.

---

## 4. Expressions for VFX

AE expressions use the modern JavaScript engine. **ExtendScript** (used for automation, §7) is ES3, so keep the two separate.

| Need | Expression | Notes |
|---|---|---|
| Organic jitter | `wiggle(8, 15)` | freq Hz, amplitude units |
| Loopable jitter | `freq=3; amp=20; loopTime=2; t=time%loopTime; w1=wiggle(freq,amp,1,0.5,t); w2=wiggle(freq,amp,1,0.5,t-loopTime); linear(t,0,loopTime,w1,w2)` | Classic seamless wiggle cross-fade |
| Loop keyframes | `loopOut("cycle")`, `loopOut("pingpong")`, `loopOut("offset")`, `loopIn(...)` | Use for looping flipbook motion |
| Time-offset copies | `valueAtTime(time - index*0.05)` | Trails, echo of transform, cascading runes |
| Deterministic randomness | `seedRandom(index, true); random(50,150)` | `timeless=true` gives a per-layer constant: same result every render |
| Remap | `linear(t, tMin, tMax, v1, v2)`, `ease(...)`, `easeIn`, `easeOut` | Drive intensity from a slider or time |
| Slider rig | `effect("Intensity")("Slider")` | Put Slider Control (`"ADBE Slider Control"`) on a control null and drive everything from it |
| Stepped / anime timing | `posterizeTime(12); wiggle(5,20)` | "Sets the frame rate for a property to be lower than the composition" ([ae-expressions](https://ae-expressions.docsforadobe.dev/general/global/)). 24 fps comp with posterizeTime(12) animates **on twos**; posterizeTime(8) animates on threes |
| Sample luminance | `sampleImage(point, radius=[.5,.5], postEffect=true, t=time)` → [r,g,b,a] | Point must be 2D. There is a bug report combining it with `posterizeTime(0)` ([Adobe manual](https://helpx.adobe.com/en/after-effects/using/expression-language-reference.html), [bug](https://community.adobe.com/bug-reports-528/ui-fails-to-display-correct-values-for-expressions-combining-posterizetime-0-and-sampleimage-1216185)) |
| Flicker | `seedRandom(Math.floor(time*24),true); random(70,100)` | Fire/torch/lightning flicker, stepped per frame |
| Burst decay | `t=time-inPoint; 100*Math.exp(-t*6)` | Exponential falloff for impact flashes |
| Overshoot scale | `amp=.08; freq=3; decay=6; n=nearestKey(time).index; ...` (classic inertial bounce) | Impact "pop" on rings and decals |

**Bake expressions to keyframes** before exporting to Lottie (Animation › Keyframe Assistant › Convert Expression to Keyframes) ([LottieFiles](https://docs.lottiefiles.com/en/integrations/after-effects/09_lottie-compatibility)).

---

## 5. Game VFX sprite / flipbook production in AE

### 5.1 Comp setup

- **Cell-sized, square, power-of-two comp.** Build at **2× the final cell size** and downsample at assembly for clean anti-aliasing. Example: an 8×8 sheet on a 1024 texture has 128 px cells, so build at 256 px. A 4×4 sheet on 1024 has 256 px cells, so build at 512 px.
- **Frame rate:** build at **30 fps**, which matches Roblox's flipbook maximum of 30 fps ([Roblox](https://create.roblox.com/docs/effects/particle-emitters)). Keep the comp duration **exactly** `frames / fps` (16 f at 30 fps = 0.5333 s). Script limits are frameRate 1–99 and size 4–30000 px ([ae-scripting addComp](https://ae-scripting.docsforadobe.dev/item/itemcollection/)).
- **Background:**
  - Additive targets: comp background black, and *render* on black.
  - Alpha targets: transparent. Never bake a background color.
- **Safe area:** keep the effect inside ~85–90% of the cell. Fade alpha to 0 before the cell edge so neighbouring frames don't bleed under mip-mapping, and so the edge of the particle card doesn't show ([vfxdoc – flipbooks](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/)).
- **Pivot:** keep the effect's anchor point (impact center or ground contact) on the same pixel in every frame. A bottom-center pivot suits ground effects ([UE answers via search](https://answers.unrealengine.com/questions/148988/view.html)).

### 5.2 Loopable effects (fire, aura, portal, idle energy)

1. Procedural layers: Fractal Noise and Turbulent Displace with **Cycle Evolution** on, and Evolution keyed to exactly N×360° over the comp duration.
2. Keyframed transforms: `loopOut("cycle")`, with the last key equal to the first key at `comp duration` (not at `duration - 1 frame`; render frames 0…N−1).
3. Particles (non-looping by nature):
   - Pre-run or pre-roll the system so it is "full" at frame 0. Particular has emission pre-run options **(exact name unverified)**. With CC Particle World, start the layer before 0.
   - Then use the **cross-fade loop**: render 2× length, overlap the second half over the first half with an opacity cross-fade, and trim to N frames.
4. Verify by rendering, placing frame N−1 next to frame 0, and checking that there is no pop.

### 5.3 Render settings

- **Format:** PNG sequence (8- or 16-bit) for sprites. EXR for 32-bpc compositing passes. ProRes 4444 / QuickTime Animation for video with alpha.
- **Output Module → Channels:** RGB (additive-on-black) or RGB + Alpha.
- **Output Module → Color:** **Straight (Unmatted)** or **Premultiplied (Matted)**:
  - **Straight**: what most engines and editors expect for alpha-blended sprites ([PVC](https://provideocoalition.com/?p=719)). Pair it with color dilation (§5.4).
  - **Premultiplied with black**: correct for additive or premultiplied-alpha shaders. If imported as straight, it produces dark fringes.
  - Choose per target pipeline ([realtimevfx thread](https://realtimevfx.com/t/gray-backgrounds-for-flipbooks/1547)).
- File naming: `fx_name_[####].png`. Scripts set it through `OutputModule.file` ([ae-scripting OutputModule](https://ae-scripting.docsforadobe.dev/renderqueue/outputmodule/)).
- **Removing black backgrounds** from stock or renders: native Unmult (26.0+), Red Giant Unmult, Knoll Unmult, or the Color Vibrance plugin ([realtimevfx](https://realtimevfx.com/t/gray-backgrounds-for-flipbooks/1547), [Maxon Unmult](https://help.maxon.net/rg/en-us/Content/html/Utilities_unmult.html)).

### 5.4 Edge padding / dilation

With straight alpha, the RGB values of fully transparent pixels are still sampled by bilinear filtering and mips. If they are black, you get **dark halos**.

- **Fix:** extend (dilate) the edge color outward into the transparent region while keeping the alpha. Houdini does this with Dilate/Erode COP plus an alpha mask ([realtimevfx](https://realtimevfx.com/t/gray-backgrounds-for-flipbooks/1547)).
- In AE: duplicate the layer, set it to "RGB only", spread it with Minimax (Maximum, Color, 4–8 px) or a heavy blur, put it under the original, and output alpha from the original only. This can be done with Set Matte **(technique; verify per project)**.
- Leave **≥ 2–4 px transparent gutter** per cell at final resolution, and more if the engine generates deep mips. vfxdoc notes that border coverage and mips are tricky, without giving fixed numbers ([vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/)).

### 5.5 Sprite sheet assembly

Frames are laid out left-to-right, top-to-bottom. Unreal's legacy SubUV docs follow the same order ([UE4.26 SubUV](https://docs.unrealengine.com/4.26/RenderingAndGraphics/ParticleSystems/Reference/Modules/SubUV)).

| Tool | How | Runs on Linux? |
|---|---|---|
| **ffmpeg `tile`** | `ffmpeg -i fx_%04d.png -vf "scale=256:256:flags=lanczos,format=rgba,tile=4x4" -frames:v 1 sheet.png`. The tile filter fills unused cells with `color` (default black), so set a transparent color for alpha sheets **(alpha behaviour unverified)** ([ffmpeg tile](https://ayosec.github.io/ffmpeg-filters-docs/7.1/Filters/Video/tile.html)) | Yes |
| **ImageMagick montage** | `magick montage fx_*.png -tile 4x4 -geometry 256x256+0+0 -background none sheet.png` | Yes |
| **Python/Pillow** | Paste frames into grid, then optional dilation and premultiply | Yes (best for an agent: deterministic, adds padding and dilation) |
| **Sheetah (AE script)** | Render-to-atlas plus a data file inside AE ([aescripts](https://aescripts.com/sheetah-spritesheet-tools/)) | No (AE host) |
| **TexturePacker / Slate Editor / Unity VFX Toolbox Image Sequencer** | Atlas packing, retiming, and motion vectors (Slate) ([vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/), [Unity](https://blog.unity.com/technology/experimental-feature-vfx-toolbox-image-sequencer)) | Mixed |

### 5.6 Grid / budget cheat-sheet

| Grid | Frames | Cell on 512 | Cell on 1024 | Duration @30fps | Typical use |
|---|---|---|---|---|---|
| 2×2 | 4 | 256 | 512 | 0.13 s | Flicker variants, hit sparks, muzzle flash variants |
| 4×4 | 16 | 128 | 256 | 0.53 s | Impacts, small explosions, puffs, slash, **default for Roblox** |
| 8×8 | 64 | 64 | 128 | 2.13 s | Smooth loops (fire, smoke, portals). Low per-frame resolution |
| Custom (e.g. 8×4, 6×6) | any | — | — | — | Roblox `Custom` via `FlipbookSizeX/Y` (client beta) ([devforum](https://devforum.roblox.com/t/client-beta-optimize-your-particle-animations-with-custom-flipbook-layouts/4005128)) |

Rules ([vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/)):
- Use power-of-two rows/columns and sheet sizes, with ratios of 1:1, 2:1, 4:1 or 8:1.
- More frames means lower per-frame resolution.
- Use motion-vector or frame blending to cut frame count. Unreal supports SubUV blending with motion vectors ([UE forum](https://forums.unrealengine.com/t/community-tutorial-level-up-your-flipbooks-with-motion-vectors-and-subuv-blending-unreal-5-tutorial/2694470)).
- Roblox has `FlipbookBlendFrames` ([Roblox API](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter)).

**Frame-count budgets by effect** (industry practice, **(guideline, not sourced)**):
- Hit spark: 4–8 f.
- Impact / explosion: 12–16 f.
- Slash: 6–12 f.
- Smoke puff: 16–32 f.
- Looping fire / aura: 16–64 f.
- Stylized anime impact: 8–12 drawings held on 2s.

### 5.7 Stylized / anime ("Japanese 2D FX", sakuga style)

- **Stepped timing:** hold drawings on 2s or 3s (`posterizeTime(12)` or `(8)` at 24 fps; at 30 fps use 15 or 10). Smooth sub-frame interpolation reads as "cheap motion graphics" in this style.
- **Hard-edged shapes, 2–3 tone cel shading:**
  1. Fractal Noise (high Contrast 300–600).
  2. Levels or **Posterize** to 2–3 values.
  3. CC Toner / Tint to a flat palette: dark outline color → body → white core.
  4. Optional Roughen Edges or Stroke for an ink line.
- **AE "hand-drawn" without drawing:** threshold animated noise plus displacement, held on 2s ([realtimevfx – stylized flipbooks](https://realtimevfx.com/t/stylized-flipbooks-vfx-using-after-effects-unity/27915)).
- **Smoke:**
  - Use puff shapes (circles plus Turbulent Displace Bulge) with posterized shading, with values in 2–3 bands.
  - Dissipate through **erosion**: a luma-matte noise threshold with Levels input-black animated upward, so the puff breaks into holes instead of fading.
- **Fire:**
  - Vertical teardrop/lick shapes.
  - Colors run from a white-yellow core to an orange body to a red-dark outline (`#FFF6C8 → #FFB020 → #E8400C → #5A0E0A`).
  - Licks detach and rise. Hold on 2s.
- **Lightning:**
  - Generate with Advanced Lightning (`ADBE Lightning 2` **(matchName unverified)**) or Saber on a jagged mask.
  - Make it **1–3 frames visible, 1–2 frames off**, and re-randomize the seed every 2 frames using `seedRandom(Math.floor(time*12))`.
  - Use a white core and a cyan/violet glow.
- **Impact frames (anime "flash frames"):**
  - Run 1–3 frames of **inverted / high-contrast silhouette** (black-and-white or a red/black duotone) at the moment of contact.
  - Add radial speed lines (§2.1 Polar trick) and a scale pop of 0 → 120% → 100% over 3–4 frames.
  - For gameplay sprites, keep impact frames *inside the effect*, not as full-screen flashes (photosensitivity, §10).
- **Smear frames:** 1–2 frames where the shape stretches along its motion vector (Directional Blur or a manually elongated shape) to sell speed in slashes.

---

## 6. VFX timing and design principles

### 6.1 Three-beat structure

1. **Anticipation / cast:** a rapid, brief wind-up such as gathering particles, an inward suck, or a charge glow.
2. **Impact / pop:** peak value and saturation, fully active within the **first quarter** of the lifetime.
3. **Dissipation / erosion:** a smooth fade that restores the ground. It should never linger "even a few frames past its mechanical usefulness".

Source: [VFX Apprentice – LoL VFX style guide](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips), [LoL VFX Style Guide PDF](https://nexus.leagueoflegends.com/wp-content/uploads/2017/10/VFX_Styleguide_final_public_hidpjqwx7lqyx0pjj3ss.pdf). Dissipation should be low-contrast and low-opacity ([80.lv](https://80.lv/articles/vfx-staples-shape-color-and-motion/)).

**Frame references (guideline):**

| Beat | 24 fps | 30 fps | 60 fps |
|---|---|---|---|
| Anticipation | 3–8 f | 4–10 f | 8–20 f |
| Impact peak (hold) | 1–3 f | 2–4 f | 3–8 f |
| Dissipation | 6–18 f | 8–24 f | 15–45 f |

Total gameplay hit FX is roughly 0.3–0.8 s; ultimates run 1.5–3 s **(guideline)**.

### 6.2 Shape, value, color

- **Primary vs secondary elements.** Primary elements carry gameplay info: high value, clear silhouette, high opacity, sharp focal point. Secondary elements use lower value and opacity, are blurred and simpler, and move subtly ([VFX Apprentice](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)).
- **Silhouette first:** players perceive the silhouette first, and silhouettes should differ per weapon or ability ([Game Developer](https://gamedeveloper.com/design/vfx-as-game-design-tools-the-ludology-of-vfx-in-god-of-war-ragnarok-and-halo-infinite)).
- **Value range:** avoid pure 0% black and 100% white in the body. Reserve top values for the impact flash.
- **Saturation:** VFX may run more saturated than the environment, but use a **dominant:accent ratio**, with the complementary accent desaturated and small.
- **Shape language:**
  - Circles and spheres: holy, heal, magic, friendly.
  - Triangles, spikes and shards: aggressive, damage, ice, lightning.
  - Squares and hexes: tech, shields, sci-fi.
  - Spirals: arcane, wind, poison/curse.
  - Leading edge brightest and sharpest, trailing edge soft.
- **Scale of importance:** a basic attack is smaller and quieter than an ultimate.

### 6.3 Element color theory (starting palettes, hex)

| Element | Core (hot) | Body | Edge / shadow | Shape cues | Motion cues |
|---|---|---|---|---|---|
| Fire | `#FFF6C8` | `#FFA51F` | `#D9310B` → `#3A0A05` smoke | teardrop licks, rising | upward, flicker, turbulent |
| Ice / frost | `#FFFFFF` | `#9FE8FF` | `#2A6FD6` | shards, hexagonal crystals | sharp in, slow out, shatter |
| Lightning | `#FFFFFF` | `#B8E6FF` / `#C9A6FF` | `#3B2CFF` | jagged forks | 1–3 frame strobes, stepped |
| Poison / acid | `#F4FFB0` | `#7CFF3A` | `#2E7D1A` / purple accent `#6A2C91` | bubbles, drips, blobs | bubbling, oozing, slow |
| Holy / light | `#FFFFFF` | `#FFE89A` | `#FFB347` | circles, rays, halos, crosses | radial, slow bloom, shimmer |
| Shadow / void | `#E9D9FF` (rim) | `#5B2A86` | `#120818` | wisps, tendrils, inward spirals | inward suction, erosion |
| Heal / nature | `#F0FFF0` | `#5CFF8F` | `#138A4A` | leaves, plus signs, rising motes | gentle rise |
| Water | `#FFFFFF` | `#4FC3F7` | `#0D47A1` | arcs, droplets, rings | arcs, splash, gravity |
| Wind | `#FFFFFF` (low α) | `#D8F3F0` | — | crescent streaks | fast lateral, spirals |

Conventions: heal is green, frost is blue, gunpowder is orange-red ([VFX Apprentice](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)). The hex values are RGVFX defaults **(guideline)**.

---

## 7. Automation and headless control

### 7.1 Platform reality

- AE and `aerender` run **only on Windows and macOS**. Native Windows-on-ARM arrived in 26.0 ([Newsshooter](https://www.newsshooter.com/2026/01/22/whats-new-in-adobe-after-effects-26-0/)). A Linux agent **cannot run AE**.
- From Linux, the agent can:
  - write the VFX spec, ExtendScript snippets and expressions;
  - send them over the MCP bridge to the user's machine;
  - post-process returned frames with ffmpeg, ImageMagick or Pillow (sheets, padding, premultiply);
  - push assets onward to Roblox Studio via its MCP.
- Fallbacks when no bridge is available:
  - a generated `.jsx` the user runs via *File › Scripts › Run Script File*;
  - `AfterFX.exe -r script.jsx` (the `-noui` flag is reported as unreliable; `AfterFX.com` returns exit codes on Windows ([Adobe community](https://community.adobe.com/questions-529/running-script-file-without-ui-from-command-prompt-73464)));
  - Lottie for vector-only UI motion.

### 7.2 Scripting technology status (late 2026)

- **ExtendScript (.jsx, ES3)** is still the scripting API for automation in AE. Object-model reference: [ae-scripting.docsforadobe.dev](https://ae-scripting.docsforadobe.dev/).
- **UXP** for AE is in **public beta**: it targets AE **27.1+** with UXP Developer Tool 2.4. GA together with hybrid plugins is targeted for **Q2 2027** ([Adobe forum](https://forums.creativeclouddeveloper.com/t/after-effects-is-adding-uxp-plugin-support-public-beta-now-open/12446), [UXP migration center](https://developer.adobe.com/uxp/migration-center/)).
- UXP **scripting** (standalone scripts, as in Photoshop) was still a feature request in Oct 2026 ([forum](https://forums.creativeclouddeveloper.com/t/uxp-scripting-support-in-after-effects/12325.md)).
- **CEP**: AE Marketplace cutoff and default-disable are **Dec 2028**, removal from **Dec 2029** ([migration center](https://developer.adobe.com/uxp/migration-center/)).
- *Implication for RGVFX:* target ExtendScript through the MCP bridge now, and keep the spec layer engine-agnostic so a UXP backend can replace it later.

### 7.3 aerender (CLI)

Source: [Adobe – Automated rendering](https://helpx.adobe.com/ca/after-effects/desktop/render-and-export/automate-rendering/automated-rendering-network-rendering.html). The page returned 403 to my fetch, so flags were cross-checked via search snippets and the CS4 manual. Run `aerender -help` on the user's machine to confirm.

```
aerender -project "C:\fx\RGVFX_fireslash.aep" -comp "FX_FireSlash_Master"
         -RStemplate "Best Settings" -OMtemplate "RGVFX_PNG_RGBA_Straight"
         -output "C:\fx\out\fireslash_[####].png"
         -s 0 -e 15 -mfr ON 90 -log "C:\fx\out\render.log" -v ERRORS_AND_PROGRESS
```

| Flag | Meaning |
|---|---|
| `-project path` | .aep to render (uses the open project if omitted when run inside AE) |
| `-comp name` | comp to render. It is added to the RQ if not already queued |
| `-rqindex n` | render an existing render-queue item |
| `-RStemplate`, `-OMtemplate` | render-settings / output-module template names. Missing templates cause an error |
| `-output path` | output file path (`[####]` for sequences) |
| `-s`, `-e`, `-i` | start frame, end frame, increment |
| `-mfr ON|OFF max_cpu%` | Multi-Frame Rendering. CPU % is ignored when OFF ([Adobe community](https://community.adobe.com/t5/after-effects-beta/multi-frame-rendering-is-here-aka-the-multithreading-you-ve-been-asking-for/m-p/12332911)) |
| `-mem_usage img% max%` | memory limits |
| `-continueOnMissingFootage` | don't abort on missing footage. The description comes from translated pages **(partially unverified)** |
| `-sound ON`, `-close`, `-reuse`, `-log`, `-v`, `-version`, `-help` | misc. Exact list **(confirm with `-help`)** |

### 7.4 MCP-executable ExtendScript recipes (atomic steps)

Design rules for the bridge:
- Send **one small ES3 script per step**. Do not use `let`/`const`, arrow functions or template literals.
- Each step should **return JSON-able strings** (`ids`, indices, names) for later steps.
- Wrap each step in `app.beginUndoGroup("RGVFX: step")` and `app.endUndoGroup()`.
- Address layers by **name**, never by an index that may shift.
- Re-acquire property references after `addProperty`, because adding to an indexed group invalidates old references ([ae-scripting PropertyGroup](https://ae-scripting.docsforadobe.dev/property/propertygroup/)).

**Step 1: create comp**
```javascript
app.beginUndoGroup("RGVFX create comp");
var comp = app.project.items.addComp("FX_FireSlash", 512, 512, 1.0, 16/30, 30); // name,w,h,PAR,duration(s),fps
comp.bgColor = [0,0,0];
app.endUndoGroup();
comp.id; // return id to the agent
```
Signature: `addComp(name, width 4–30000, height 4–30000, pixelAspect 0.01–100, duration 0–10800 s, frameRate 1–99)` ([ae-scripting](https://ae-scripting.docsforadobe.dev/item/itemcollection/)).

**Step 2: add solid / shape / null**
```javascript
var comp = app.project.itemByID(COMP_ID);
var s = comp.layers.addSolid([1,1,1], "Noise_Core", comp.width, comp.height, 1.0, comp.duration);
s.blendingMode = BlendingMode.ADD;
var ctrl = comp.layers.addNull(comp.duration); ctrl.name = "CTRL";
```

**Step 3: apply effect by matchName (check first)**
```javascript
var L = comp.layer("Noise_Core");
var parade = L.property("ADBE Effect Parade");
if (!parade.canAddProperty("ADBE Fractal Noise")) { "ERR_NOT_AVAILABLE"; }
var fx = parade.addProperty("ADBE Fractal Noise");
fx.name = "FN_Core";
```

**Step 4: discover parameter matchNames at runtime** (display names are localized, so use matchNames)
```javascript
var fx = comp.layer("Noise_Core").property("ADBE Effect Parade").property("FN_Core");
var out = [];
for (var i = 1; i <= fx.numProperties; i++) {
  var p = fx.property(i);
  out.push(i + "|" + p.matchName + "|" + p.name + "|" + (p.propertyValueType));
}
out.join("\n");
```

**Step 5: set static values**
```javascript
fx.property("ADBE Fractal Noise-0002").setValue(0); // example index-style matchName: discover first!
// or by index from Step 4:  fx.property(4).setValue(300);  (Contrast)
```

**Step 6: keyframes + easing**
```javascript
var p = comp.layer("Noise_Core").property("ADBE Transform Group").property("ADBE Opacity");
p.setValueAtTime(0, 0);
p.setValueAtTime(3/30, 100);
p.setValueAtTime(comp.duration, 0);
var e = new KeyframeEase(0, 75); // speed, influence(%)
p.setTemporalEaseAtKey(2, [e], [e]); // 1-D property → arrays of length 1
p.setInterpolationTypeAtKey(1, KeyframeInterpolationType.HOLD); // stepped/anime
```

**Step 7: expressions and slider rig**
```javascript
var sl = comp.layer("CTRL").property("ADBE Effect Parade").addProperty("ADBE Slider Control");
sl.name = "Intensity";
comp.layer("Noise_Core").property("ADBE Transform Group").property("ADBE Opacity").expression =
  'thisComp.layer("CTRL").effect("Intensity")("Slider")';
```

**Step 8: precompose / mattes**
```javascript
var idx = [comp.layer("Noise_Core").index, comp.layer("Glow_Mid").index];
var pre = comp.layers.precompose(idx, "PRE_Core", true);
```

**Step 9: render queue**
```javascript
var rqi = app.project.renderQueue.items.add(comp);
rqi.applyTemplate("Best Settings");
var om = rqi.outputModule(1);
om.applyTemplate("RGVFX_PNG_RGBA_Straight"); // create once on the user's machine; check om.templates
om.file = new File("~/RGVFX/out/fireslash_[####].png");
app.project.save(new File("~/RGVFX/fireslash.aep"));
// then either app.project.renderQueue.render() (blocks UI) or call aerender on the saved project
```
- `OutputModule.templates` lists installed templates.
- `setSettings` can route output paths, but the **format is readable, not settable**. That is why a pre-made output-module template is the reliable way to get PNG + RGBA + Straight ([ae-scripting OutputModule](https://ae-scripting.docsforadobe.dev/renderqueue/outputmodule/)).
- RGVFX should ship a one-time "setup" step that checks `om.templates` and tells the user how to create `RGVFX_PNG_RGBA_Straight` and `RGVFX_PNG_RGB_Additive` if they are missing.

### 7.5 Key matchNames (native)

From [ae-scripting first-party matchnames](https://ae-scripting.docsforadobe.dev/matchnames/effects/firstparty/):

| Effect | matchName | Effect | matchName |
|---|---|---|---|
| Glow | `ADBE Glo2` | Fractal Noise | `ADBE Fractal Noise` |
| Turbulent Noise | `ADBE AIF Perlin Noise 3D` | Turbulent Displace | `ADBE Turbulent Displace` |
| Displacement Map | `ADBE Displacement Map` | Wave Warp | `ADBE Wave Warp` |
| Polar Coordinates | `ADBE Polar Coordinates` | Fast Box Blur | `ADBE Box Blur2` |
| Gaussian Blur | `ADBE Gaussian Blur 2` | Directional Blur | `ADBE Motion Blur` |
| Radial Blur | `ADBE Radial Blur` | CC Radial Fast Blur | `CC Radial Fast Blur` |
| CC Vector Blur | `CC Vector Blur` | CC Light Rays | `CC Light Rays` |
| CC Particle World | `CC Particle World` | CC Particle Systems II | `CC Particle Systems II` |
| Echo | `ADBE Echo` | Time Displacement | `ADBE Time Displacement` |
| Posterize Time | `ADBE Posterize Time` | Vegas | `APC Vegas` |
| Stroke | `ADBE Stroke` | Fill | `ADBE Fill` |
| Tint | `ADBE Tint` | Tritone | `ADBE Tritone` |
| CC Toner | `CC Toner` | Colorama | `APC Colorama` |
| Curves | `ADBE CurvesCustom` | Levels | `ADBE Easy Levels2` |
| Exposure | `ADBE Exposure2` | Gradient Ramp | `ADBE Ramp` |
| 4-Color Gradient | `ADBE 4ColorGradient` | Linear Wipe | `ADBE Linear Wipe` |
| Radial Wipe | `ADBE Radial Wipe` | Set Matte | `ADBE Set Matte3` |
| Shift Channels | `ADBE Shift Channels` | Minimax | `ADBE Minimax` |
| Simple Choker | `ADBE Simple Choker` | Matte Choker | `ADBE Matte Choker` |
| Roughen Edges | `ADBE Roughen Edges` | Optics Compensation | `ADBE Optics Compensation` |
| Slider Control | `ADBE Slider Control` | Color Control | `ADBE Color Control` |
| Bulge | `ADBE Bulge` | Trapcode Particular | `tc Particular` |
| Saber | `VIDEOCOPILOT 3DSaber` **(unverified)** | Optical Flares | `VIDEOCOPILOT OpticalFlares` **(unverified)** |

Layer/transform groups: `ADBE Effect Parade`, `ADBE Transform Group`, `ADBE Opacity`, `ADBE Position`, `ADBE Scale`, `ADBE Rotate Z`, `ADBE Anchor Point`, `ADBE Mask Parade`.

### 7.6 Lottie / Bodymovin

Lottie supports shape layers and transforms well. Expressions are partial at best (bake them), time remap only linear, and **native effects are not exported**: glow, noise and particles must become images ([LottieFiles compatibility](https://docs.lottiefiles.com/en/integrations/after-effects/09_lottie-compatibility), [aescripts Bodymovin](https://aescripts.com/bodymovin/), [Adobe community](https://community.adobe.com/questions-529/after-effects-expressions-breaking-with-time-remapped-pre-comps-in-bodymovin-export-60895)). Lottie is suitable only for flat vector UI motion. It is **not** a path for game particle VFX. Roblox has no native Lottie playback **(unverified)**.

### 7.7 Recent AE features relevant to VFX

AE **26.0** (Jan 2026) added:
- native parametric 3D meshes, spot/parallel shadows, and Substance 3D materials;
- SVG import;
- the **Unmult** effect;
- lossless compressed playback cache;
- Windows on ARM.

Later releases: **26.2** AI Object Matte, **26.3** Depth of Field in the Advanced 3D renderer, **26.5** OCIO 2.5 / ACES 2.0 ([Adobe blog](https://blog.adobe.com/en/publish/2026/01/20/new-ai-powered-video-editing-tools-premiere-major-motion-design-upgrades-after-effects), [Newsshooter](https://www.newsshooter.com/2026/01/22/whats-new-in-adobe-after-effects-26-0/), [Digital Production](https://digitalproduction.com/2026/01/23/adobe-after-effects-2026-lands-with-3d-text-and-performance-boosts/)). Per-version details beyond these **(unverified)**.

---

## 8. Export to game engines

### 8.1 Roblox

Sources: [Particle emitters guide](https://create.roblox.com/docs/effects/particle-emitters), [ParticleEmitter API](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter), [Flipbook release](https://devforum.roblox.com/t/particles%E2%80%99-flipbook-release/2029388).

| Property | Values / notes |
|---|---|
| `Texture` | `rbxassetid://…`. PNG with transparent background recommended. For grayscale with no alpha, set `LightEmission = 1` so dark areas vanish |
| `FlipbookLayout` | `None`, `Grid2x2` (4), `Grid4x4` (16), `Grid8x8` (64), `Custom` (uses `FlipbookSizeX`/`FlipbookSizeY`, client beta) |
| `FlipbookMode` | `Loop`, `OneShot`, `PingPong`, `Random` |
| `FlipbookFramerate` | NumberRange (min/max randomizes), **max 30 fps** |
| `FlipbookStartRandom` | random start frame (good for looping fire/smoke variety) |
| `FlipbookBlendFrames` | boolean frame blending |
| Flipbook texture size | Power-of-two square, 8…**1024** px per the flipbook release thread. The guide's example is 1024 × 1024 with 8 × 8 and transparent spacing per frame |
| `LightEmission` | 0 = normal alpha blending, 1 = **additive** |
| `LightInfluence` | how much world light tints particles (0 for self-lit FX) |
| `Brightness` | scales emitted light **only when LightInfluence = 0** |
| Others | `Color` (ColorSequence), `Size` / `Transparency` (NumberSequence), `Lifetime`, `Rate` (count ≈ Rate × Lifetime), `Speed`, `SpreadAngle`, `Drag`, `Rotation`/`RotSpeed`, `Squash`, `Orientation`, `ZOffset`, `LockedToPart`, `TimeScale` |
| Memory | Clients **auto-disable flipbooks when low on memory** (older phones). Reuse textures and keep them small |
| General image upload limit | Docs conflict: the en-us texture-spec page says up to 4096², while older docs and forums say 1024² with downscaling ([texture specs](https://create.roblox.com/docs/art/modeling/texture-specifications), [devforum](https://devforum.roblox.com/t/why-is-the-max-image-resolution-1024x1024/1679078)). **Treat 1024² as the safe flipbook ceiling** |

**AE → Roblox mapping:**
- Additive AE build (on black, Add mode) → RGB PNG on black or RGBA, plus `LightEmission = 1`, `LightInfluence = 0`.
- Smoke/dust → straight-alpha RGBA, `LightEmission = 0`, `LightInfluence` 0.3–1.
- **Bake only the shape and animation into the flipbook, and leave color white/grayscale** where possible, so Roblox's `Color` ColorSequence can tint it. One sheet then serves fire, poison and holy variants (memory budget).
- **UI VFX (ImageLabel sprite sheet):** animate `ImageRectOffset`/`ImageRectSize` across grid cells from a script at a fixed fps (e.g. 30). Use the same sheet layout (row-major) **(API names standard; verify)**.

### 8.2 Unity (brief)

Particle System → **Texture Sheet Animation** module: Tiles X/Y, Frame over Time (curve), Start Frame, Cycles, Time Mode (Lifetime curve or FPS) ([Unity manual](https://docs.unity3d.com/Manual/PartSysTexSheetAnimModule.html)). VFX Graph uses Flipbook Player and a flipbook-mode output. Use additive or premultiplied shaders according to how the sheet was rendered.

### 8.3 Unreal (brief)

In Niagara:
1. Add **Sub UV Animation** in Particle Update and set Start/End frame (0–63 for 8×8).
2. Set **Sub Image Size** on the Sprite Renderer.
3. Assign a material that samples the SubUV texture.

The built-in **Niagara Flipbook Baker** bakes simulations to sheets ([Epic docs](https://dev.epicgames.com/documentation/en-us/unreal-engine/niagara-flipbook-baker-quick-start-guide-in-unreal-engine)). Motion-vector SubUV blending is supported ([UE forum](https://forums.unrealengine.com/t/community-tutorial-level-up-your-flipbooks-with-motion-vectors-and-subuv-blending-unreal-5-tutorial/2694470)).

---

## 9. Glossary for the enhancer

- **Additive / Add blend**: light-accumulating blend (A+B). Used for emissive FX and engine "LightEmission".
- **Alpha-blended / Normal**: opacity-based blend for smoke, debris, dark FX.
- **Straight (unmatted) alpha**: RGB is stored independent of alpha.
- **Premultiplied (matted) alpha**: RGB is already multiplied by alpha, usually over black.
- **Unmult / unpremultiply**: derive alpha from luminance on black, or divide RGB by alpha.
- **Dilation / edge padding / bleed**: extending edge color into transparent pixels to stop mip/bilinear halos.
- **Gutter**: empty pixels between atlas cells.
- **Flipbook / SubUV / sprite sheet / texture atlas**: a grid of animation frames in one texture.
- **Cell / tile**: one frame of a flipbook.
- **Frame blending / motion vectors**: interpolation between flipbook frames to reduce frame count.
- **Loop / seamless loop / cycle evolution**: no visible pop between the last and first frame.
- **One-shot**: plays once (impacts, bursts).
- **Ping-pong**: plays forward then back.
- **Anticipation / wind-up / cast**: pre-impact build.
- **Impact / pop / hit frame**: the peak moment.
- **Dissipation / erosion / fade-out**: the decay. *Erosion* specifically means alpha thresholded by noise.
- **Hot core**: a near-white center of emissive FX.
- **Bloom / glow / halo**: light spread around bright regions.
- **Glow stack**: several glows with layered radii.
- **Falloff**: how intensity decays with distance.
- **Smear frame**: an elongated in-between frame to show speed.
- **Impact frame / flash frame**: a 1–3 frame high-contrast or inverted hit.
- **Speed lines**: radial or linear streaks (anime).
- **On 1s / 2s / 3s**: holding each drawing for 1, 2 or 3 frames (stepped timing). *Posterize time*.
- **Shockwave / ring wave**: an expanding ring, often refractive (displacement).
- **Heat haze / refraction / distortion pass**: displacement-map layer.
- **Primary / secondary / tertiary elements**: gameplay-critical vs flavor vs ambient layers.
- **Silhouette / readability / clarity**: recognisability at gameplay distance and speed.
- **Value range / contrast / saturation ceiling**: tonal budget of the effect.
- **Shape language**: geometric vocabulary that implies intent (round = friendly, spiky = hostile).
- **Color ramp / gradient map**: mapping luminance to a palette (CC Toner, Colorama).
- **Overdraw**: GPU cost of stacked transparent pixels. Big soft sprites are expensive.
- **Emission rate / burst / lifetime / spread / drag / velocity / turbulence / curl noise**: particle-system vocabulary.
- **Ribbon / trail / swoosh mesh**: a strip following motion (sword slash). Built in AE with Echo, Stroke or Vegas.
- **Precomp / subcomp**: nested composition.
- **Adjustment layer**: an effect layer affecting everything below.
- **Track matte (alpha/luma)**: one layer's alpha or luminance cutting another.
- **32-bpc float / linear / scene-referred / overbright (>1.0)**: HDR compositing terms.
- **OCIO / ACES / view transform / tonemapping**: color-pipeline terms.
- **Channel packing**: storing separate grayscale maps in the R/G/B/A channels.
- **Pivot / anchor / registration point**: the fixed reference pixel across frames.
- **Pre-roll / pre-run / warm-up**: simulating before frame 0 so particles are already present.
- **MFR (Multi-Frame Rendering)**: AE's parallel rendering.
- **Render queue / output module template**.

---

## 10. Common failure modes and patches

Each row is a candidate **enhancer patch**: a clause appended to the spec to prevent a known failure.

| # | Failure mode | Cause | Patch (fix to append to spec) |
|---|---|---|---|
| 1 | **Dark halo / black fringe** around sprites in-engine | Premultiplied-on-black rendered but read as straight, or straight alpha with black RGB in transparent pixels | "Render Straight (Unmatted) RGBA **and dilate edge color ≥ 4 px into transparent area**. For additive targets render RGB on black and use LightEmission=1." |
| 2 | **Effect looks dim/washed in engine vs AE** | Built with Screen or in linear 32-bpc, but the engine does gamma-space Add | "Preview with **Add** in sRGB (non-linearized) before export. Match the engine blend mode." |
| 3 | **Flat white blown-out core** | 32-bpc values > 1.0 clipped by 8-bit PNG | "Roll off highlights with Exposure/Curves before export. Keep a saturated body around the white core." |
| 4 | **Visible pop at the loop point** | Evolution not cycled, offset drift, particles not pre-rolled | "Cycle Evolution ON, Evolution = N×360° over exact comp length. Pre-roll particles. Cross-fade loop. Render frames 0…N−1." |
| 5 | **Frames bleed into neighbors / mip seams** | Content touches cell edge, no gutter | "Keep FX inside 85–90% of the cell. Fade alpha to 0 at edges. ≥ 2–4 px gutter at final res." |
| 6 | **Pivot jitter** (effect wobbles per frame) | Re-centered or cropped per frame | "Fixed anchor pixel across all frames. No per-frame trim unless the engine supports offsets." |
| 7 | **Muddy, soft, unreadable** | One big glow, low contrast, everything mid-value | "Primary/secondary hierarchy. 3-pass glow stack. Values from dark edge to white core. Clear silhouette." |
| 8 | **Too long / lingering** | Dissipation overstays gameplay | "Impact peak within the first 25% of the lifetime. Total ≤ gameplay window. Short, low-contrast dissipation." |
| 9 | **Linear, robotic motion** | Linear keyframes | "Ease-out on impact (fast start, slow end). Overshoot pop on rings. Exponential decay expressions." |
| 10 | **Anime FX look like cheap tweening** | Sub-frame interpolation | "Hold on 2s (`posterizeTime(12)` at 24 fps / 15 at 30 fps). Posterized 2–3 tone shading. Hard edges." |
| 11 | **Flipbook too low-res / blurry** | 64 frames at 1024 = 128 px cells | "Pick grid by effect: 4×4 for impacts, 8×8 only for loops. Build at 2× cell size, Lanczos downsample." |
| 12 | **Roblox flipbook plays wrong speed** | Built at 60 fps or > 30 fps assumption | "Build at 30 fps (Roblox FlipbookFramerate max 30). FlipbookMode OneShot for impacts, Loop for idle." |
| 13 | **Roblox flipbook disappears on mobile** | Memory pressure auto-disables flipbooks | "Reuse one grayscale sheet tinted via ColorSequence. ≤ 1024². Fewer unique animated textures." |
| 14 | **Texture downscaled / blurry after upload** | Exceeds platform limit | "Max 1024×1024 power-of-two for flipbooks." |
| 15 | **Color baked in, can't reuse** | RGB colored in AE | "Export grayscale/white shape where engine tinting is available. Bake color only for multi-hue hand-painted looks." |
| 16 | **Banding in gradients/glows** | 8-bpc project | "Build in 16/32-bpc. Add subtle noise/grain before 8-bit export." |
| 17 | **Aliased / crawling thin lines** (lightning, Vegas) | Rendered at final tiny cell size | "Build at 2× and downsample. Width ≥ 2 px at final res. Add a glow to thicken." |
| 18 | **Overdraw / perf hit** | Large soft sprites, many layers in engine | "Trim empty space. Fewer, smaller particles. Additive cores plus small alpha smoke." |
| 19 | **Effect unreadable over bright or busy backgrounds** | Relies only on additive light | "Add a dark alpha-blended underlay/outline or a desaturated smoke backing for contrast." |
| 20 | **Photosensitivity risk** | Full-screen flashing impact frames > 3 Hz | "Limit full-screen flashes. Keep impact frames local to the effect. Avoid > 3 flashes/sec." (WCAG three-flashes guidance) |
| 21 | **Script breaks on non-English AE** | Display names used | "Address effects and params by matchName. Enumerate params at runtime." |
| 22 | **Script references go stale** | Indexed group recreated after addProperty | "Re-acquire properties by name/matchName after each addProperty." |
| 23 | **Plugin missing on user machine** | Recipe assumes Trapcode/Saber | "Default to native recipe. Check `canAddProperty(matchName)` before using third-party." |
| 24 | **Wrong output format from script** | OM format not settable via setSettings | "Use a pre-saved OM template (PNG, RGB+Alpha, Straight). Verify `om.templates`." |
| 25 | **Nondeterministic re-renders** | `random()` without seed, particle random seeds unset | "`seedRandom(index,true)`. Fixed Random Seed values recorded in the spec." |
| 26 | **Native Unmult leaves residual alpha** | Known 26.0 issue | "Use build ≥ 26.3 or a third-party Unmult. Or render directly on transparent." |
| 27 | **Lottie export missing the FX** | Native effects not supported | "Lottie only for vector UI motion. Bake raster FX to PNG sprites." |
| 28 | **Element reads as the wrong element** | Palette or shape language mismatch | "Apply the element palette and shape cues table (§6.3)." |
| 29 | **Echo/trail doesn't appear** | Echo applied to a non-precomped animated layer | "Precompose the moving layer, then apply Echo to the precomp." |
| 30 | **Gradient-mapped noise looks 'CG'** | Low contrast, default Fractal settings | "Contrast 200–400, Turbulent Sharp/Dynamic, two-scale Turbulent Displace, hand-shaped mattes." |

---

## 11. Sources (primary first)

- Adobe – OCIO & ACES: https://helpx.adobe.com/after-effects/desktop/adjust-colors/opencolorio-and-aces-color-management/opencolorio-aces-color-management.html
- Adobe – Automated rendering (aerender): https://helpx.adobe.com/ca/after-effects/desktop/render-and-export/automate-rendering/automated-rendering-network-rendering.html
- Adobe – Color basics: https://helpx.adobe.com/dk/after-effects/desktop/adjust-colors/color-basics/color-basics.html
- Adobe – Expression language reference: https://helpx.adobe.com/en/after-effects/using/expression-language-reference.html
- Adobe – Apple silicon: https://helpx.adobe.com/ee/after-effects/desktop/get-started/technical-requirements/after-effects-apple-silicon.html
- Adobe blog – AE 26.0: https://blog.adobe.com/en/publish/2026/01/20/new-ai-powered-video-editing-tools-premiere-major-motion-design-upgrades-after-effects
- AE Scripting Guide: https://ae-scripting.docsforadobe.dev/ (ItemCollection, PropertyGroup, OutputModule, first-party matchnames)
- AE Expressions Guide: https://ae-expressions.docsforadobe.dev/general/global/
- Adobe UXP migration center: https://developer.adobe.com/uxp/migration-center/
- UXP AE public beta: https://forums.creativeclouddeveloper.com/t/after-effects-is-adding-uxp-plugin-support-public-beta-now-open/12446
- Maxon Trapcode help: https://help.maxon.net/rg/en-us/Content/html/Cat_TrapcodeParticluar.html
- Video Copilot Saber: https://videocopilot.net/blog/2016/03/new-plug-in-saber-now-available-100-free
- Deep Glow: https://aescripts.com/deep-glow/
- Roblox particle emitters: https://create.roblox.com/docs/effects/particle-emitters
- Roblox ParticleEmitter API: https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter
- Roblox flipbook release: https://devforum.roblox.com/t/particles%E2%80%99-flipbook-release/2029388
- Roblox custom flipbook layouts beta: https://devforum.roblox.com/t/client-beta-optimize-your-particle-animations-with-custom-flipbook-layouts/4005128
- Unity Texture Sheet Animation: https://docs.unity3d.com/Manual/PartSysTexSheetAnimModule.html
- Unreal Niagara Flipbook Baker: https://dev.epicgames.com/documentation/en-us/unreal-engine/niagara-flipbook-baker-quick-start-guide-in-unreal-engine
- vfxdoc flipbooks: https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/
- realtimevfx – gray backgrounds/alpha: https://realtimevfx.com/t/gray-backgrounds-for-flipbooks/1547
- realtimevfx – stylized flipbooks in AE: https://realtimevfx.com/t/stylized-flipbooks-vfx-using-after-effects-unity/27915
- LoL VFX style guide summary: https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips
- LottieFiles compatibility: https://docs.lottiefiles.com/en/integrations/after-effects/09_lottie-compatibility
- ffmpeg tile filter: https://ayosec.github.io/ffmpeg-filters-docs/7.1/Filters/Video/tile.html
