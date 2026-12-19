# Blender procedural VFX textures and flipbooks for Roblox (Blender 4.2–5.3, headless bpy)

Scope note. This file adds to `docs/research/blender-vfx-advanced.md` and to the six existing recipes in `rgvfx_bl.py` (slash_arc, shockwave_ring, glow_orb, spark_streak, star_flash, erosion_puff); it does not repeat them.

How to read the evidence labels:

- **[LOCAL]** = I built and rendered it in this session with `bpy` 5.3.1 (pip module, Cycles CPU, headless, 128 px and 256 px cells, 16 spp) and looked at the result. Code: `research_notes/Riset mastering VFX Blender After Effects/blender_textures_flipbooks_assets/recipes_verified.py`. Contact sheets: `contact_sheet_0.png` (tiling textures, scorch, tiling lightning), `contact_sheet_1.png` (fire, aura, ripple, smoke, ring), `contact_sheet_2.png` (lightning, speed lines, cracks, glint, magic circle, splat) in the same folder.
  API/engine probes labelled "session test" are in the same folder: `probe_nodes.py`, `probe_engines.py`, `mantaflow_crash_test.py` (the last one aborts the interpreter; it imports the harness as `recipes_test`). The EEVEE, GN-modifier, F-curve and straight-alpha checks were run as inline one-off scripts and are not saved.
- **[SNIPPET]** = taken from a search-result summary only; the page itself was not opened or returned HTTP 403.
- **(unverified)** = my own design reasoning or common practice with no source and no test.

The numeric starting values in the recipes are **my own tuned values from the local renders**, not values from a published tutorial. Every published stylized-VFX tutorial I could reach was either a video, behind a 403, or gave no numbers (see Gaps).

All 18 new recipes use the same signature as `rgvfx_bl.ELEMENTS` functions, `fn(g, cfg, x, y, r, t, tl, f)`, where `x, y` are Object coordinates in −1..1, `r` is the radius, `t` is 0..1 over the frame range, `tl` is the loop phase `index/frames`, and `f` is the 1-based frame number. They plug into `_build()` unchanged, with one exception noted in section 2 (`SAFE_RADIUS`).

Shorthand used below: `u=(x+1)/2`, `v=(y+1)/2`, `θ=atan2(y,x)`, `a=θ/2π+0.5` (0..1 around the circle), `S(e0,e1,x)` = Map Range node with `interpolation_type='SMOOTHSTEP'` (the existing `g.smooth`), `step(e,x)` = Math `GREATER_THAN(x,e)`, `white(i,j)` = White Noise Texture node, `noise_dimensions='2D'`, Vector=(i,j,0), output `Value`.

---

## 1. Which node setup produces each texture type, and how is it animated?

### Takeaway
Every requested texture type can be built as a single emission plane whose strength is a pure Math/Noise/Voronoi/White-Noise expression, so it runs in Cycles on CPU without a GPU; 18 such recipes rendered correctly in bpy 5.3.1. Three reusable building blocks do most of the work: a **piecewise-linear "jag" noise** (true zig-zags for lightning), **per-wedge White Noise in polar space** (speed lines, splats, runes), and **posterised thresholds** `levels()` for cel bands.

### Cited Findings

**Building blocks [LOCAL]** — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)

- `jag(xs, seed)`: `i=floor(xs)`, `fr=xs−i`, result `= lerp(white(i,seed), white(i+1,seed), fr)`. This gives straight segments between random knots, which reads as hand-drawn lightning; fBM Noise Texture gives rounded wobble instead. Tiling variant: wrap both knot indices with Math `FLOORED_MODULO(i, K)` so knot K equals knot 0.
- `levels(d, edges, values, soft)`: sum of `S(e, e+soft, d) * (value − previous value)`. With `soft` 0.015–0.02 it gives flat cel bands with a 1–2 px antialiased edge at 128–256 px. Used values: edges (0.16, 0.36, 0.56) → grey levels (0.4, 0.7, 1.0).
- `on_twos(f, hold) = floor((f−1)/hold)`: integer that changes every `hold` frames; feed it as the seed or as quantised time.
- Polar wedge index: `idx = FLOORED_MODULO(floor(a*N), N)`, `fr = fract(a*N)`. The modulo is required: without it the wedge at θ=±π gets index N on one side and 0 on the other.
- Angular noise without a seam: sample noise at Vector `(k·cosθ, k·sinθ, z)`; `k` sets how many features go round (k=2.2 broad gaps, k=9 fine streaks).

**Recipes, each verified by render [LOCAL]** — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)

| Recipe | Core expression (starting values) | Animation |
|---|---|---|
| `tile_streaks` (energy streaks, tiles in U) | fBM on a cylinder: Vector `(R cos2πu, R sin2πu, 14·v)`, `R = 3/2π`, Detail 3, Roughness 0.55; intensity `= (0.5·S(0.52,0.62,n) + 0.5·S(0.62,0.70,n)) · sin(πv)^0.8` | static; engine scrolls it (`Beam.TextureSpeed`) |
| `tile_bands` (posterised noise bands) | same cylinder with `R = 2/2π`, z `= 3·v`, Detail 4, Roughness 0.6; `levels(n, (0.42,0.52,0.62), (0.35,0.7,1.0))` · `S(0,0.2,sin πv)` | static |
| `tile_caustic` | cylinder `R = 4/2π`, z `= 4·v`; warp the vector by `(NoiseColor(scale 1.2, detail 1) − 0.5)·0.7`; line `= (1 − S(0,0.22,Voronoi DISTANCE_TO_EDGE))^3`; add `0.5·(Voronoi F1)^3` | static; for motion scroll in engine |
| `trail_fire` (Trail/Beam Stretch, head at u=1) | noise Vector `(3u, 7v, seed)`, Detail 3, Roughness 0.6, Distortion 0.6; half-width `= 0.42·u^0.6 + 0.03`; profile `= clamp(1 − |v−0.5|/half)`; density `= profile·(0.15 + 1.5n)`; threshold `= 0.75·(1−u)^1.5`; body `= S(thr, thr+0.05, density)`, core `= S(thr+0.28, thr+0.33, density)`; out `= 0.55·body + 0.45·core` | static |
| `toon_fire` (loop) | two noise layers that scroll up on a circle (see section 2); height `h = clamp((y+0.8)/1.6)`; width `= 0.42·(1−h)^0.7 + 0.02`; sideways wobble `x += (nB−0.5)·0.35·h`; body `= clamp(1 − (|x|/width)^2)`; density `= body·(1−0.55h) + (n−0.5)·(0.5+1.3h)`, then `· S(0,0.1,h) · body`; `levels(density, (0.16,0.36,0.56), (0.4,0.7,1.0), soft 0.015)` | exact loop, 16 frames; `hold=2` variant animates on twos |
| `aura_loop` | 4D fBM, Vector `(2.2x, 2.2y, 0.35·cos2πtl)`, W `= 0.35·sin2πtl`, Detail 3, Roughness 0.55; `levels((1−S(0.1,0.9,r))·(0.4+n), (0.3,0.45,0.6), (0.35,0.7,1.0))` | exact loop |
| `ripple_loop` | `s = sin(2π(3r − tl))`; out `= S(0.55,0.62,s) · S(0.88,0.45,r) · S(0.05,0.25,r)` | exact loop (phase moves one period) |
| `toon_smoke` (one-shot) | blobs `= 1 − Voronoi SMOOTH_F1(scale 2.3, Smoothness 0.5)` on Vector `(x, y, 0.35t + seed)`; grow `= 0.55 + 0.3·(1−(1−t)^3)`; density `= (1 − S(0.2,1.0,r/grow))·(0.35 + blobs)`; threshold `= 0.22 + 0.6·t^1.6`; mask `= S(thr,thr+0.02,density)`; second mask from the same density sampled at coordinates shifted by (+0.09, −0.09) via a Mapping node; out `= mask·(0.55 + 0.45·mask_shifted)` → two-tone body with a crescent shadow | one-shot erosion |
| `lightning` (one-shot, x from −0.82 to 0.82) | `u=(x+0.82)/1.64`; envelope `= S(0,0.18,u)·S(0,0.18,1−u)`; displacement `= env·(0.55·(jag(6u,seed)−0.5) + 0.16·(jag(17u,seed+31)−0.5) + 0.05·(jag(43u,seed+57)−0.5))`; `d = |y − disp|`; core `= 1 − S(w/2, w, d)`, halo `= 0.4·(glow/(d+glow))^3` with glow 0.025; width `w = 0.035·(1−t)^0.8·(0.45 + 0.55·white(seed,3))`; two branches (below) | `seed = on_twos(f,2)`: a new bolt every 2 frames, flicker from the white-noise amplitude |
| `lightning_tile` (Beam Wrap) | `disp = 0.5·(jag(6u,seed,period 6)−0.5) + 0.14·(jag(18u,seed+31,period 18)−0.5)`; same core + halo, w 0.035 | re-seed every frame; 4 frames |
| `speed_lines` (focus lines, fills the square) | N=56 wedges; present `= step(0.4, white(idx,seed))`; inner start `r0 = 0.30 + 0.45·white(idx,seed+11)`; half-width (in wedge units) `= (0.15 + 0.33·white(idx,seed+23))·S(0,1,(r−r0)/0.9)`; line `= S(0, aa, half − |fr−0.5|)·present·step(r0,r)`, `aa = 0.006/(max(r,0.05)·2π/N)` | `seed = on_twos(f,2)`, 8 frames |
| `ground_crack` (one-shot grow) | warp coordinates by `(NoiseColor(scale 2, detail 2) − 0.5)·0.45`; `d = Voronoi DISTANCE_TO_EDGE, scale 2.4`; reach `= 0.8·(1−(1−t)^3) + 0.5·(noise(scale 3)−0.5)`; width `w = 0.11·clamp(reach − r)`; crack `= (1 − S(w/2, w+0.004, d))·S(0,0.01,w)` → thick at the centre, hair-thin at the tips | reach grows with ease-out |
| `scorch` (static decal) | edge `= r + 0.35·(fBM(scale 2.5, detail 4, rough 0.65) − 0.5) + 0.5·(angular noise k=2.5 − 0.5)`; out `= (1 − S(0.15,0.8,edge))^1.3` | static |
| `ring_toon` (broken toon shockwave) | radius `= 0.18 + 0.66·(1−(1−t)^3)`, thickness `= 0.22 − 0.14t`; crisp outer edge `1 − S(−0.008,0,r−radius)`; inner falloff modulated by angular streak noise (k=9); gaps `= S(g, g+0.03, angular noise k=2.2)` with `g = 0.75·t^1.5`; out `= (0.6·body + 0.4·rim)·gaps` | one-shot |
| `glint` (4-point anime sparkle) | astroid: `val = (√|x| + √|y|)^2`; shape `= 1 − S(0.82s, s, val)`, `s = 0.85·sin(πt) + 0.001`; plus the same shape rotated 45° at 0.45·s and 0.8 brightness | one-shot, 8 frames |
| `magic_circle` | rings: `1 − S(h, h+0.008, |r − c|)` at (c, h) = (0.86, 0.012), (0.79, 0.005), (0.58, 0.008), (0.20, 0.006); ticks `step(fract(48a), 0.18)` inside 0.79<r<0.86; n-gon outline `1 − S(h, h+0.008, |r·cos(FLOORED_MODULO(θ+rot, 2π/n) − π/n) − R·cos(π/n)|)` — two triangles (rot 0 and π/3, R 0.58) make a hexagram, one square at R 0.20; pseudo-runes: 18 cells round, each a 5×5 grid in the band 0.63<r<0.75, bit `= step(0.45, white(7·cell + col, row + seed))`, first column blank, 12 % gap between bits | angular wipe `S(a−0.03, a, 1.7t − 0.04)`; complete at t≈0.61 |
| `impact_splat` | N=16 wedges, wedge angle wobbled by `0.06·(angular noise − 0.5)`; tri `= 1 − 2|fr−0.5|`; spike length `= white(idx,seed)^2`; `r0 = 0.22 + 0.28·ease`, `ease = 1−(1−t)^2.5`; outline radius `= r0 + length·tri^0.8·(0.25 + 0.12·ease)`; solid `= S(0,0.012, outline − r)`; hollow centre grows: `S(0,0.012, r − 1.2·r0·S(0.1,1,t)·(0.8+0.4·wobble))` | re-seed per frame; solid star → hollow spiky ring → fragments over 8 frames |

- Lightning branches [LOCAL]: for a branch between `u0` and `u1`, `ub=(u−u0)/(u1−u0)`; branch displacement `= main_disp + 0.38·ub·sign + 0.22·S(0,0.3,ub)·(jag(5ub, seed+77)−0.5)`; width `= 0.6·w·(1−ub)`; mask `step(0,ub)·step(ub,1)`; `sign = 2·step(0.5, white(seed,11)) − 1`. Because the extra offset is zero at `ub=0`, the branch always starts exactly on the main bolt. Used (u0,u1) = (0.30,0.72) and (0.52,0.95) — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- Graph sizes and cost [LOCAL]: 25–110 nodes per recipe, lightning 196 nodes. Cycles CPU, 4 cores, 16 spp: ≈0.07–0.1 s per 128 px frame and ≈0.3 s per 256 px frame (three 16-frame recipes at 256 px took 14.1 s in total); 64 spp at 256 px ≈1.25 s per frame — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- **Cost trap [LOCAL]:** Voronoi `SMOOTH_F1` in **4D** made the 16-frame 128 px smoke recipe take 72 s; the same recipe with a 3D Voronoi and time placed in Z took 5 s. Use 3D + Z-as-time for Smooth F1 — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- A published Blender example builds a lightning bolt as "a procedural 3D texture applied to crossed planes" that is then baked to "a small sprite sheet", animated at 12 FPS with different elements on different intervals; its impact frames are black-and-white versions of rendered lightning frames, one with added speed lines and edge detection. The article gives no node names or values — [80.lv, krisp-xyz](https://80.lv/articles/stylized-lighting-vfx-created-in-blender-with-procedural-textures)
- A Blender 4.4 cartoon-flame tutorial uses a Voronoi Texture (Distance output) into two ColorRamps, an Invert Color node, Mapping nodes for scale, and Mix Shader(Emission, Transparent BSDF) [SNIPPET] — [jsabbott, ArtStation](https://jsabbott.artstation.com/blog/boDj0/tutorial-create-a-procedural-cartoon-animated-flame-in-blender-4-4)
- Kristof Dedene's anime fire shader tutorial (Akira reference) starts from Voronoi noise and builds up step by step [SNIPPET] — [Lester Banks](https://lesterbanks.com/?p=60469)
- Stylized VFX textures are normally authored black-and-white, with colour coming from the particle system or shader — [VFX Apprentice](https://www.vfxapprentice.com/blog/what-are-flipbooks-in-games)

### Inferences
- Every recipe outputs grayscale, which matches the project convention (colour from Roblox `ColorSequence`). The cel bands survive tinting as brightness bands only; a true two-hue core and rim needs either two stacked emitters (rim texture and core texture) or a coloured sheet.
- `magic_circle`, `speed_lines` and `impact_splat` use hard thresholds with a 1–2 px smoothstep, so they need ≥256 px cells to stay crisp; at 128 px the rune bits and thin rings alias (visible in contact_sheet_2).
- The existing `_build()` multiplies every recipe by a `SAFE_RADIUS` mask. Tiling textures and `speed_lines` must bypass it (the test harness sets `SAFE_RADIUS=10`); production code needs a per-element `nosafe` flag.
- Roblox `Beam` has no flipbook property in the properties listed in the existing project research, so `lightning_tile` frames have to be swapped by script or used singly with `TextureSpeed` (unverified against the 2026 Beam API).

### Gaps
- No reachable written source gave numeric node values for stylized fire, smoke or lightning in Blender; the ArtStation tutorial and Blender manual pages returned HTTP 403, and Gabriel Aguiar / CGHOW / Stylized Station material is video-only. All numbers above are locally tuned starting points.
- Recipes were judged on 128–256 px contact sheets by eye, not in Roblox Studio. In-engine look (tinting, additive stacking, FlipbookBlendFrames) is untested.
- `toon_fire` reads as a single stiff flame pillar; a wider camp-fire or wall-of-fire shape needs a different body mask (not built).

---

## 2. How to make textures tile seamlessly along U, and loop in time?

### Takeaway
Map the tiling axis onto a circle inside the noise's 3D vector (`u → (R cos2πu, R sin2πu)`, `R = features/2π`) and the texture tiles exactly; map time onto a second circle using Z and the 4D `W` input and a flipbook loops exactly. Scrolling loops (fire) put the scroll axis itself on the circle and scroll an integer number of periods per loop.

### Cited Findings
- The general method: an N-dimensional tiling texture needs the generator evaluated in 2N dimensions, mapping each coordinate to (sin, cos) — i.e. a torus in 4D for a 2D tile [SNIPPET] — [OpenGameArt](https://opengameart.org/forumtopic/seamlessly-tiled-procedural-texture-generation)
- Blender's Noise Texture has a 4D mode (Vector + `W`), but it does not loop by itself; users report a visible jump when simply cross-mixing two animated noises [SNIPPET] — [Blender Artists](https://blenderartists.org/t/how-to-loop-procedural-noise-seamlessly/1337153)
- **U-tiling by cylinder mapping works [LOCAL].** Measured on rendered pixels: mean absolute difference between the first and last pixel column (wrap neighbours) versus two adjacent columns: `tile_streaks` 0.0159 vs 0.0149, `tile_bands` 0.0278 vs 0.0374, `lightning_tile` 0.0060 vs 0.0049. The wrap step is the same size as an ordinary one-pixel step, i.e. no seam. `tile_caustic` measured 0.060 vs 0.038 (thin bright lines make column differences noisy); the side-by-side render shows no visible seam — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- **Feature-count rule [LOCAL]:** with noise `Scale=1`, a circle of radius `R = F/2π` gives F noise features per tile along U; the other axis is a plain multiplier (`z = K·v`). Streaks: F=3, K=14 (long horizontal streaks). Clouds: F=2, K=3. Caustic cells: F=4, K=4 — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- **Exact time loop for a non-tiling flipbook [LOCAL]:** Vector `(s·x, s·y, Rt·cos2πtl)`, `W = Rt·sin2πtl`, `noise_dimensions='4D'`. Measured on `aura_loop` (16 frames, Rt=0.35): last→first frame difference 0.0053 vs average adjacent-frame difference 0.0063. `Rt` sets how much the noise changes per loop (0.3–0.6 used) — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- **Exact loop for scrolling fire [LOCAL]:** put the scroll axis on the circle: phase `= 2π·(y/P − k·tl)` with P=2 (the cell height) and integer k; Vector `(sx·x + offset, Rc·cos(phase), Rc·sin(phase))`, `Rc = Fy/2π`. Two layers: (sx 1.6, Fy 3, k=1) weighted 0.6 and (sx 3.2, Fy 5, k=2, offset 7.3) weighted 0.4. Measured: last→first 0.0111 vs adjacent 0.0140 — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- Noise Texture node, verified identifiers in 5.3.1 [LOCAL]: `ShaderNodeTexNoise`, properties `noise_dimensions` {1D,2D,3D,4D}, `noise_type` {MULTIFRACTAL, RIDGED_MULTIFRACTAL, HYBRID_MULTIFRACTAL, FBM, HETERO_TERRAIN} (default FBM), `normalize` (default True); inputs Vector, W, Scale 5, Detail 2, Roughness 0.5, Lacunarity 2, Offset, Gain, Distortion; outputs **`Factor`** and `Color` — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- Beam textures should tile horizontally for `TextureMode` Wrap; Trail/Beam Stretch textures do not need to tile — [project research §8.1](../../docs/research/blender-vfx-advanced.md)

### Inferences
- Tiling in U **and** exact time loop **and** a free V axis would need 5 dimensions; Blender noise stops at 4. For scroll textures this does not matter because the engine supplies the motion. If an animated tiling flipbook is ever needed, the options are a cross-fade of two W-offset samples or using the V axis as the scroll circle (unverified).
- When the tile is not square (for example 512×128 for a beam), keep `F` and `K` in proportion to the pixel aspect so features are not stretched unintentionally.
- `toon_fire` repeats the noise every P=2 units vertically; this is hidden because the flame body mask is zero at the top and bottom.

### Gaps
- Cylinder mapping samples a curved slice of 3D noise; at very small F (1–2 features) the pattern can look slightly different in character from flat noise. Not quantified.
- I did not test the cross-fade loop method for simulated (non-procedural) sequences; the existing project doc describes it.

---

## 3. How do pros get the hand-drawn / cel look procedurally?

### Takeaway
Three levers produce most of the "drawn" read: **quantised time** (hold each drawing for 2–3 frames, 8–12 drawings per second), **posterised value bands** with hard edges, and a small **per-drawing coordinate wobble** (line boil). All three are single-node additions to any recipe above.

### Cited Findings
- A commercial Blender toon pack ("Boil") is built on a single clock that redraws textures every two frames and holds them in between, switchable to ones or threes; its "Boil Anything" node makes any procedural texture boil on twos [SNIPPET] — [Superhive, Boil](https://superhivemarket.com/products/boil-hand-drawn-toon-shaders)
- Mirza Beig's fully procedural stylized fire imitates hand-drawn flipbooks by adding colour layers and **quantised time** to simulate a low frame rate [SNIPPET] — [80.lv](https://80.lv/articles/check-out-this-fully-procedural-stylized-fire-vfx-made-with-shaders)
- Line boil in After Effects is done with a Turbulent Displace whose evolution changes at a fixed rate set by Posterize Time; common rates quoted are 6, 12 or 24 fps [SNIPPET] — [PremiumBeat](https://www.premiumbeat.com/blog/how-to-create-line-boil-animations)
- The krisp-xyz stylized lightning is animated at 12 FPS with different elements on different intervals — [80.lv](https://80.lv/articles/stylized-lighting-vfx-created-in-blender-with-procedural-textures)
- For anime-style explosions from simulation, shapes "need to remain quite simple", so a large voxel size and a high smoke-dilate value are used to make the smoke read as solid [SNIPPET] — [80.lv, Nello Fontani / EmberGen](https://80.lv/articles/making-anime-inspired-stylized-3d-explosions-with-jangafx-s-embergen)
- **Stepped time works as a node expression [LOCAL]:** `tl_step = floor((f−1)/hold)·hold/frames`. `toon_fire` with `hold=2` renders 8 unique drawings in 16 cells; measured average adjacent-frame difference halves (0.0076 vs 0.0140) because every second frame is a duplicate, and the loop stays closed — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- **Re-seeding per drawing [LOCAL]:** feeding `on_twos(f)` into White Noise as the second coordinate gives a completely new lightning bolt, speed-line set or splat every 2 frames — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- **Two-tone shading without lighting [LOCAL]:** evaluate the same density twice, once at coordinates shifted by (+0.09, −0.09); `mask·(0.55 + 0.45·mask_shifted)` leaves a darker crescent on the side away from the "light". Visible in `toon_smoke` on contact_sheet_1 — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- **Posterise nodes available [LOCAL]:** shader Map Range has `interpolation_type='STEPPED'` with a `Steps` input (default 4); the compositor has `CompositorNodePosterize` (input `Steps`, default 8), `CompositorNodeKuwahara` (inputs Size 6, Type menu default 'Anisotropic', Uniformity, Sharpness, Eccentricity) and `CompositorNodePixelate` — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- **Stepped keyframes in 5.3 [LOCAL]:** `Action.fcurves` no longer exists; F-curves are reached through `action.layers[0].strips[0].channelbag(action.slots[0]).fcurves`. Setting `keyframe_point.interpolation='CONSTANT'` works, and `fcurve.modifiers.new('STEPPED')` exposes `frame_step` and `frame_offset`; `fcurve.modifiers.new('NOISE')` exposes scale, strength, phase, offset, depth, lacunarity, roughness — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)

### Inferences
- Line boil recipe (unverified, not rendered): before any shape maths, add `(NoiseColor(Vector=(x,y), W = 7.31·on_twos(f), scale 3–6) − 0.5) · 0.01–0.02` to the coordinates. Amplitude ≈1–2 % of the cell keeps silhouettes alive without visible swimming.
- On twos inside a Roblox flipbook: either duplicate drawings in the sheet (16 cells, 8 drawings) or render only the unique drawings and lower `FlipbookFramerate`. With duplicates, frame cross-fading only affects every second transition, which keeps the stepped feel better than cross-fading between every unique drawing (unverified in engine).
- Because this project's recipes drive time through Value nodes set per frame (`_set_time`), they avoid the 5.x layered-action API entirely; stepped time is simply a `floor` in the graph.
- Squash and stretch, anticipation flashes and smear frames are timing choices already covered in §5 of the project doc; in a flipbook they translate to "few frames for the hit, many for the dissipation" (see section 7).

### Gaps
- No primary source for the frame-rate conventions of anime effects animation (ones for impacts, twos/threes for dissipation) was opened; the 12 FPS figure rests on one 80.lv article.
- Outline ("ink line") generation around shapes — e.g. `band = S(thr,thr+w) − S(thr+δ,thr+δ+w)` on the density — was not rendered.

---

## 4. Jagged lightning: shader versus Geometry Nodes, re-seeding, thickness, glow

### Takeaway
For flipbook textures the shader route (distance to a displaced centre line built from `jag` noise) is the better default: it is seamless to re-seed, tiles for beams, and costs 0.1–0.3 s per frame. Geometry Nodes (resampled curve + Set Position + Curve to Mesh) is worth it only when the bolt must be real 3D geometry or needs many true branches; it builds and evaluates headless in 5.3.1.

### Cited Findings
- Shader bolt, verified [LOCAL]: three `jag` octaves at 6, 17 and 43 knots with amplitudes 0.55, 0.16 and 0.05 (in half-cell units) inside an end-pinning envelope; core width 0.035 at full strength; halo `0.4·(g/(d+g))^3` with g=0.025. Two attached, tapering branches. See section 1 for the full expression — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- A first version with halo exponent 2 and g=0.03 produced visible vertical "fog columns", because distance is measured along y only; exponent 3, a smaller g and fading the bolt with `S(0,0.06,u·(1−u))` removed them [LOCAL] — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- Geometry Nodes bolt, verified to build and evaluate in 5.3.1 [LOCAL]: `GeometryNodeCurvePrimitiveLine` (inputs Start, End) → `GeometryNodeResampleCurve` (inputs Curve, Selection, **Mode** (menu socket), Count, Length; set Count 40) → `GeometryNodeSetPosition` (inputs Geometry, Selection, Position, Offset) with Offset from `ShaderNodeTexNoise` (4D, Scale 3, Detail 4, Roughness 0.75, `W` = seed) minus 0.5 → `GeometryNodeCurveToMesh` (inputs Curve, Profile Curve, **Scale**, Fill Caps, Miter Scale, Miter Scale Limit) with a `GeometryNodeCurvePrimitiveCircle` profile (Radius 0.012). `GeometryNodeSplineParameter` output `Factor` gives 0..1 along the bolt for the envelope and taper. Result: 1280 vertices; changing the seed changed the geometry — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- GN modifier inputs in 5.2+/5.3 [LOCAL]: `modifier[identifier] = value` raises `TypeError: this type doesn't support IDProperties`; the working form is `getattr(modifier.properties.inputs, socket.identifier).value = value` (socket identifiers look like `Socket_1`) — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)
- Community Geometry Nodes lightning workflows follow the order curve → thickness → noise distortion → branches (Joey Carlino, Blender 3.1) [SNIPPET] — [Blender Artists, Procedural Lightning](https://blenderartists.org/t/procedural-lightning/1580821)
- In an Unreal lightning breakdown, noise plus UV distortion animates the bolt and a gradient mask keeps the start of the lightning pinned [SNIPPET] — [80.lv](https://80.lv/articles/how-to-set-up-lightning-effects-with-unreal-engine-5)
- Stylized game lightning is often a hand-animated looping flipbook per arc placed on flat meshes [SNIPPET] — [Unreal forums](https://forums.unrealengine.com/t/how-to-make-lightning-vfx-material/1172552)

### Inferences
- Thickness and glow in a grayscale additive sheet: keep the core at 1.0 and the halo ≤0.4 so that Roblox `Brightness`/`LightEmission` can push the core to white while the halo takes the tint.
- For a strike that "holds" one shape and only flickers, keep the seed fixed and animate only the amplitude term; for crackling arcs re-seed every 1–2 frames.
- GN branching would be: Trim Curve copies of the main curve starting at random factors, each given extra noise offset scaled by its own Spline Parameter, joined with Join Geometry (unverified, not built).

### Gaps
- The GN bolt was only checked for build/evaluation, not rendered to a flipbook or compared visually with the shader bolt.
- No source with concrete numeric conventions for anime lightning (segment counts, branch angles) was found.

---

## 5. Simulation-to-flipbook: when is Mantaflow or a GN simulation worth it?

### Takeaway
For the anime/cel target, pure shader noise is the right default: it is deterministic, loops exactly, renders in a fraction of a second and already gives the simple, solid shapes that stylized smoke needs. Simulation earns its cost only for motion that noise cannot fake (rolling, mushrooming, collisions with shapes) — and in this headless environment the Mantaflow bake crashed outright.

### Cited Findings
- Artists who do simulate for anime-style explosions deliberately degrade the sim toward simple shapes (large voxels, strong dilation) before baking to flipbooks [SNIPPET] — [80.lv, EmberGen](https://80.lv/articles/making-anime-inspired-stylized-3d-explosions-with-jangafx-s-embergen)
- Another route is to render a smoke flipbook from a simulation and stylize it afterwards in a 2D tool [SNIPPET] — [Unreal community tutorial](https://forums.unrealengine.com/t/community-tutorial-procedural-stylized-smoke/593751)
- A fully procedural shader fire can imitate hand-drawn flipbooks without any simulation [SNIPPET] — [80.lv, Mirza Beig](https://80.lv/articles/check-out-this-fully-procedural-stylized-fire-vfx-made-with-shaders)
- Flipbook authoring guidance: render a source sequence longer than the target and retime it (example: 150 frames remapped to 32, linearly or non-linearly); "animation resolution decreases as the frame count increases" — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/)
- **Mantaflow in the pip `bpy` 5.3.1 module [LOCAL]:** a minimal gas domain (resolution 32) + inflow, baked with `bpy.ops.fluid.bake_all()` in background, aborted the whole process with `AttributeError: 'LevelsetGrid' object has no attribute 'setConst'` followed by `terminate called after throwing an instance of 'Manta::Error'`. It is a hard crash, not a Python exception — [recipes_verified.py folder / session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Shader-noise smoke (`toon_smoke`) took 5 s for 16 frames at 128 px on 4 CPU cores [LOCAL] — [recipes_verified.py](blender_textures_flipbooks_assets/recipes_verified.py)

### Inferences
- Decision rule (unverified, my synthesis): use shader noise for fire tongues, auras, puffs, wisps, erosion clouds; consider Mantaflow or 5.3 grid nodes only for hero explosions with a mushroom roll or smoke wrapping around an object, and then render with a hard `GREATER_THAN` on `Volume Info → Density` plus a 2–3 band ramp so it still reads as cel.
- Any simulation bake should run in a **separate process** from the MCP-driven Blender session, so a solver crash cannot take the session down.
- The Mantaflow crash may be specific to the pip module build (or its Python 3.13 binding) and may not occur in the official Blender binary; it needs a re-test there.

### Gaps
- No successful Mantaflow bake or volume render in this environment, so no timing or quality comparison.
- No source gave explicit criteria for choosing simulation over shader noise in stylized work; the rule above is judgment.
- GN simulation zones and the 5.3 grid nodes were not tested for flipbook use.

---

## 6. Render setup for VFX sprites

### Takeaway
Emission-only planes need no lighting, so Cycles on CPU at 16 spp is fast, deterministic and safe everywhere; EEVEE is not safe to call in a GPU-less container (it killed the process). Keep View Transform Standard, 8-bit PNG, render additive elements on black, and treat `film_transparent` PNGs as straight alpha that needs RGB dilation.

### Cited Findings
- **EEVEE without a GPU crashes [LOCAL]:** setting `render.engine='BLENDER_EEVEE'` and rendering in this container printed `Unable to initialize a Vulkan 1.1 instance` and `Couldn't open libEGL.so.1`, then the process died without raising a Python exception. A `try/except` cannot catch it — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Engine identifiers [LOCAL]: in 5.3.1 the engine enum lists `BLENDER_EEVEE`; `CYCLES` becomes selectable (it worked directly in the pip module). Default engine of a new scene is `BLENDER_EEVEE` — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Colour management [LOCAL]: a fresh scene defaults to View Transform `AgX`; `scene.view_settings.view_transform='Standard'` is accepted; display device is `sRGB` — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- **Alpha in PNG is straight, and transparent pixels keep colour [LOCAL]:** with `film_transparent=True` and Mix Shader(Transparent, white Emission, fac=intensity), pixels saved to 8-bit RGBA PNG read RGB=1.0 at alpha 0.157 and 0.518, and RGB≈0.92 at alpha 0 — i.e. un-premultiplied values. — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Antialiasing/filter properties [LOCAL]: Cycles `scene.cycles.pixel_filter_type` default `BLACKMAN_HARRIS`, `scene.cycles.filter_width` default 1.5 px; EEVEE `scene.render.filter_size` default 1.5 px; EEVEE samples `scene.eevee.taa_render_samples`; EEVEE has `use_overscan` / `overscan_size` — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Material transparency properties present in 5.3.1 [LOCAL]: `surface_render_method` {DITHERED, BLENDED}, `blend_method` (still present), `use_transparency_overlap`, `show_transparent_back`, `use_transparent_shadow`, `alpha_threshold` — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Roblox: for grayscale textures with no alpha channel set `LightEmission` to 1 to hide the dark regions; `LightEmission` 0 is normal blending and 1 is additive — [Roblox Creator Hub](https://create.roblox.com/docs/effects/particle-emitters)
- Roblox asks for spacing between flipbook frames and warns mip filtering may need more; the flipbook release post repeats "a little spacing around your frames" even after a border-clipping fix — [Roblox Creator Hub](https://create.roblox.com/docs/effects/particle-emitters); [DevForum](https://devforum.roblox.com/t/particles%E2%80%99-flipbook-release/2029388)
- General flipbook guidance: keep clear space around each animation so the engine does not cut off frame edges; power-of-two rows, columns and texture sizes avoid mip artefacts; edge fixing = fading alpha toward the card edge — [VFX Apprentice](https://www.vfxapprentice.com/blog/what-are-flipbooks-in-games); [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/)
- Black fringes in Roblox come from bilinear filtering of the RGB of transparent pixels; Roblox has no premultiplied alpha, so colours must be dilated into transparent areas — [project research §4.3](../../docs/research/blender-vfx-advanced.md)

### Inferences
- Bit depth: 8-bit PNG is enough because the destination is an 8-bit Roblox image; render dither is already set to 0 in `setup_scene`, which keeps flat cel bands clean (unverified whether Roblox compression re-introduces banding on soft glows).
- Sample count: 16 spp is adequate for hard-edged cel shapes at 256 px; the 64 spp test cost 4× the time for no visible change on the lightning sheet.
- Sharper sprites: lowering `cycles.filter_width` from 1.5 to about 1.0 tightens edges (not rendered for comparison). Thin features (lightning core, rune bits) should be ≥2 px wide in the final cell: at 128 px a width of 0.035 in −1..1 units is ≈2.2 px.
- Padding rule of thumb (unverified arithmetic): a gutter of g pixels protects g/2^m pixels at mip level m, so 4 px of black/transparent padding per cell protects two mip levels and 8 px three. The existing `SAFE_RADIUS = 0.9` already leaves a 5 % margin per side (≈6 px at 128 px cells, ≈13 px at 256 px); `pack_sheet(pad_px=2)` adds to that.
- Because EEVEE failure is a process abort, the engine choice must be made by probing in a subprocess (or simply defaulting to Cycles, as `setup_scene` already does).
- The compositor can add a baked glow (Glare) before packing, but a baked glow spills toward the cell border; prefer glow in the shader (halo term) where the safe-radius mask still applies.

### Gaps
- Blender manual and release-note pages returned HTTP 403, so official wording on Film ▸ Filter Size, overscan and PNG alpha conversion was not quoted; the property names above come from RNA introspection instead.
- No in-engine measurement of mip bleed versus padding in Roblox.
- EEVEE output was not compared with Cycles (no GPU available).

---

## 7. Packing: frame counts, frame choice, blending and motion vectors on Roblox

### Takeaway
Roblox fixes the practical choices: 4, 16 or 64 cells in a square power-of-two sheet up to 1024 px, at most 30 fps, with OneShot spreading the frames evenly over the particle lifetime. It has a boolean frame cross-fade but no motion-vector support, so smoothness must come from frame choice — and for cel-style sheets the cross-fade works against the look.

### Cited Findings
- `FlipbookLayout`: None, Grid2x2 (4 frames), Grid4x4 (16), Grid8x8 (64), Custom (`FlipbookSizeX` columns × `FlipbookSizeY` rows) — [Roblox Creator Hub](https://create.roblox.com/docs/effects/particle-emitters); [ParticleEmitter class](https://create.roblox.com/docs/en-us/reference/engine/classes/ParticleEmitter.md)
- "The flipbook texture size must be an exact multiple of the flipbook layout size" (`FlipbookIncompatible`) — [ParticleEmitter class](https://create.roblox.com/docs/en-us/reference/engine/classes/ParticleEmitter.md)
- Launch requirement: textures "squared and a power of two (minimum 8x8 and maximum 1024x1024)" — [DevForum flipbook release](https://devforum.roblox.com/t/particles%E2%80%99-flipbook-release/2029388)
- `FlipbookFramerate` is in frames per second, takes a min/max range, maximum 30 — [Roblox Creator Hub](https://create.roblox.com/docs/effects/particle-emitters)
- Modes, verbatim: **Loop** "Continuously play through all frames, starting back at the first frame after playing the last." **OneShot** "Play through the animation only once across the particle's lifetime… the framerate is determined by the particle's ParticleEmitter.Lifetime divided evenly by the number of frames". **PingPong** "Play from the first to the last frame, then in reverse from the last to the first". **Random** "Play the frames in a random order, blending/crossfading from one frame to the next… useful for organic particle textures at low framerates, such as stars slowly twinkling" — [ParticleFlipbookMode enum](https://create.roblox.com/docs/en-us/reference/engine/enums/ParticleFlipbookMode.md)
- `FlipbookBlendFrames` "determines whether the frames in the flipbook texture are blended between"; `FlipbookStartRandom` "determines whether each particle begins at a random frame of the animation" — [ParticleEmitter class](https://create.roblox.com/docs/en-us/reference/engine/classes/ParticleEmitter.md)
- Users asked at launch for a way to disable fading because "it doesn't always look good with cartoony sprites" — [DevForum](https://devforum.roblox.com/t/particles%E2%80%99-flipbook-release/2029388)
- Clients deactivate flipbooks automatically when memory is low; fewer unique effects, smaller textures and reused textures reduce cost — [Roblox Creator Hub](https://create.roblox.com/docs/effects/particle-emitters)
- Stylized games usually cap flipbooks at "4x4 (16 frames)… pretty much the maximum"; long effects such as slashes can use uneven grids (8×2); top-down games often use 512×512, side-scrollers and fighters at least 1024×1024 for large FX — [VFX Apprentice](https://www.vfxapprentice.com/blog/what-are-flipbooks-in-games)
- Frame blending and optical-flow blending are the standard ways to reduce frame count; a source sequence can be retimed non-linearly into the sheet — [vfxdoc](https://vfxdoc.readthedocs.io/en/latest/textures/flipbooks/)
- Roblox does not consume motion vectors; only the cross-fade exists — [project research §4.4](../../docs/research/blender-vfx-advanced.md)

### Inferences
- Frame-count choices for this project: 4 cells (2×2 at 512 px each) for re-seeded variants played in Random mode (lightning variants, glints, splat shapes); 16 cells (4×4 at 256 px) for almost everything one-shot or looping; 64 cells (8×8 at 128 px) only for soft, slow, low-detail loops where 128 px is enough.
- **Ease distribution:** OneShot plays cells at a uniform rate, so timing must be baked into which moments are rendered. Sample the effect at `t_i = (i/(N−1))^p` with p≈1.5–2 to spend more cells on the fast start, or the inverse for slow build-ups. In the recipe system this is a one-line change in `_set_time` (unverified, not implemented).
- For cel sheets set `FlipbookBlendFrames = false`; cross-fading two hard-edged drawings produces a double image. For soft loops (aura, smoke wisps) leave it on. Random mode cross-fades by definition, so use it only with soft shapes or accept the fade.
- Loop sheets must contain exactly one period with frame N+1 = frame 1 not stored (the recipes use `tl = index/frames`, which does this). PingPong is the fallback for sequences that cannot loop.
- A 16-cell loop at 30 fps lasts 0.53 s; fire usually looks better at 12–15 fps (1.1–1.3 s per loop), which also matches on-twos animation.

### Gaps
- The exact rendering behaviour of `FlipbookBlendFrames` (linear cross-fade duration, interaction with OneShot) is not documented beyond one sentence.
- Status of Custom layouts (non-square sheets) in December 2026 was not re-verified; the class reference lists `FlipbookSizeX/Y` as properties.
- Non-uniform frame sampling was not rendered or tested in engine.

---

## 8. What changed in Blender 4.2–5.x that affects these scripts?

### Takeaway
The node vocabulary these recipes need is stable from 4.2 to 5.3; the breakage is around it: EEVEE's engine id and blend settings, the compositor data model, layered actions, GN modifier inputs, and several deprecations that will bite in 6.0. One claim in the existing project doc could not be confirmed locally (a shader Time node).

### Cited Findings
- 4.0: Noise Texture gained Lacunarity and a Normalize option; Voronoi gained fractal inputs (Detail, Roughness, Lacunarity) and a Normalize property [SNIPPET] — [Blender 4.0 shading notes](https://developer.blender.org/docs/release_notes/4.0/shading/)
- 4.2: material Blend Mode replaced by Render Method (Blended ≈ former Alpha Blend); Alpha Clip must be rebuilt with a Greater Than Math node; Shadow Mode moved to object ray visibility; `blend_method` documented as deprecated in favour of `surface_render_method`; `Material.shadow_method` removed in 4.3 [SNIPPET] — [4.2 EEVEE migration](https://developer.blender.org/docs/release_notes/4.2/eevee_migration/); [Material API](https://docs.blender.org/api/4.2/bpy.types.Material.html); [issue 130822](https://projects.blender.org/blender/blender/issues/130822)
- 5.0: a Radial Tiling node was added "as a building block for creating shapes and tilings, with rounded corners" [SNIPPET] — [Blender 5.0 rendering notes](https://developer.blender.org/docs/release_notes/5.0/rendering/)
- Verified present in 5.3.1 [LOCAL]: `ShaderNodeRadialTiling` (property `normalize`; inputs Vector, Sides 5, Roundness 0; outputs Segment Coordinates, Segment ID, Segment Width, Segment Rotation), `ShaderNodeTexGabor` (`gabor_type` 2D/3D; inputs Scale, Frequency, Anisotropy, Orientation; outputs Value, Phase, Intensity), `ShaderNodeRaycast`, `ShaderNodeLightAccumulation` / `LightInfo` / `LightEvaluation` / `ShadowRaycast` — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- **No `ShaderNodeTime` in 5.3.1 [LOCAL]:** `nodes.new("ShaderNodeTime")` fails with "Node type ShaderNodeTime undefined"; the only time nodes found are `CompositorNodeSceneTime`, `CompositorNodeTime` and `GeometryNodeInputSceneTime`. This contradicts the statement in the project doc §3.1 that 5.2 added a shader Time node (it may exist under another identifier) — [session test](blender_textures_flipbooks_assets/recipes_verified.py); contradicted by [project research §3.1](../../docs/research/blender-vfx-advanced.md)
- Socket and property names verified in 5.3.1 [LOCAL]: Noise/Wave/Gradient/Magic textures output **`Factor`** (not `Fac`); ColorRamp (`ShaderNodeValToRGB`) input is shown as `Factor` with identifier `Fac`; `ShaderNodeMix` inputs are `Factor_Float`, `A_Float`, `B_Float`, `A_Color`, `B_Color`… with `data_type` {FLOAT, VECTOR, RGBA, ROTATION}, `blend_type`, `clamp_factor`, `clamp_result`; Emission and Transparent BSDF have a `Weight` input; Voronoi `feature` {F1, F2, SMOOTH_F1, DISTANCE_TO_EDGE, N_SPHERE_RADIUS}, `distance` {EUCLIDEAN, MANHATTAN, CHEBYCHEV, MINKOWSKI}, `normalize` default False; Wave `wave_type` {BANDS, RINGS}, `wave_profile` {SIN, SAW, TRI}; Gradient `gradient_type` {LINEAR, QUADRATIC, EASING, DIAGONAL, SPHERICAL, QUADRATIC_SPHERE, RADIAL}; Math operations include `FLOORED_MODULO`, `WRAP`, `SNAP`, `PINGPONG`, `SMOOTH_MIN`, `SMOOTH_MAX`, `COMPARE` — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Deprecation [LOCAL]: `Material.use_nodes = True` emits "DeprecationWarning: 'Material.use_nodes' is expected to be removed in Blender 6.0" — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Compositor in 5.3.1 [LOCAL]: Scene exposes `compositing_node_group`, `compositor_effects` and `use_nodes`; node options are now input sockets, e.g. `CompositorNodeGlare` inputs Type (menu, default 'Streaks'), Quality, Threshold 1.0, Smoothness 0.1, Clamp, Maximum 10, Strength 1, Saturation 1, Tint, Size 0.5, Streaks 4, Streaks Angle, Iterations 3, Fade 0.9, Color Modulation 0.25; `CompositorNodeBlur` inputs Size (vector), Type (menu 'Gaussian'), Extend Bounds, Separable; `CompositorNodeDilateErode` inputs Mask, Size, Type (menu 'Steps'), Falloff Size; also available: `CompositorNodeDisplace`, `CompositorNodeInpaint`, `CompositorNodeMaskToSDF`, `CompositorNodeConvolve` — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Image output [LOCAL]: `render.image_settings` has `media_type`, `file_format`, `color_mode`, `color_depth`, `compression`, `color_management`, `linear_colorspace_settings` — [session test](blender_textures_flipbooks_assets/recipes_verified.py)
- Layered actions and GN modifier inputs: see sections 3 and 4 for the verified 5.3 forms [LOCAL] — [session test](blender_textures_flipbooks_assets/recipes_verified.py)

### Inferences
- `ShaderNodeRadialTiling` could replace the hand-built polygon maths in `magic_circle` and wedge indexing in `speed_lines`/`impact_splat` on 5.0+, but the Math-node versions also run on 4.2 LTS, so they are the more portable choice.
- Gabor noise (oriented bands with controllable anisotropy) is a candidate for wind streaks and brushed "energy" textures; not rendered here.
- Version guards worth adding to the recipe library: socket lookups by name with a fallback (`"Factor"` vs `"Fac"`), `hasattr(mat, "surface_render_method")` (already done), and avoiding `use_nodes` once 6.0 lands.

### Gaps
- Release-note pages for 4.2, 5.0 and 4.0 returned HTTP 403 to direct fetches; statements marked [SNIPPET] come from search summaries and were only cross-checked against the 5.3.1 module where marked [LOCAL].
- When Gabor Texture was introduced was not confirmed (search found nothing; it exists in 5.3.1).
- Nothing was tested on 4.2/4.5 LTS; all local verification is 5.3.1 only.
- The official Blender binary may differ from the pip `bpy` module in Mantaflow and GPU behaviour.
