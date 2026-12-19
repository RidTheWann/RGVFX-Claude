# Advanced Blender for VFX — studio-standard reference for the RGVFX enhancer

> Scope: Blender 4.2 LTS → 5.3 (current stable as of Dec 2026), aimed at **game / real-time VFX texture and mesh production** plus offline previews.
> Audience: the RGVFX enhancer (to expand vague requests into production specs) and the build agent (to drive Blender via an MCP server or headless `bpy`).
> Convention: every version-specific claim carries a source URL. Anything not confirmed against a primary source is marked **(unverified)**. Rules of thumb that come from craft practice and not from documentation are marked **(heuristic)**.

---

## 0. Version landscape (what "current Blender" means in late 2026)

| Version | Date | Status | VFX-relevant headline |
|---|---|---|---|
| 4.2 LTS | 2024-07-16 | supported until 2026-07 | EEVEE Next replaces legacy EEVEE; **Bloom removed** → compositor Glare "Bloom"; Blend Mode → Render Method |
| 4.5 LTS | 2025-07-15 | supported until 2027-07 | last 4.x |
| 5.0 | 2025-11-18 | unsupported | GN **volume grids**, bundles, closures; compositor becomes a node-group data-block; EEVEE id `BLENDER_EEVEE_NEXT` → `BLENDER_EEVEE`; working color space (ACEScg etc.) |
| 5.1 | 2026-03-17 | unsupported | Raycast shader node (EEVEE), grid dilate/erode/clip, compositor Mask→SDF |
| 5.2 LTS | 2026-07-14 | supported until 2028-07 | experimental GN **XPBD** cloth/hair physics, GN Lists, geometry bundles, **GN modifier Python API changed**, `gpu.init()` for background mode |
| 5.3 | 2026-11-10 | **current stable** | compositor **Effects Stack** + one-click **Bloom** asset, grid Poisson solver / Rasterize Points ("building blocks for custom fluid sims"), EEVEE Material Lighting nodes, Vulkan default on Win/Linux |

Source: release-notes index https://developer.blender.org/docs/release_notes/ ; per-version pages linked in each section below.

**Enhancer rule:** target **5.2 LTS as the compatibility floor** for studio pipelines and 5.3 for "latest features". Always have scripts check `bpy.app.version` and branch on the few APIs that changed (EEVEE engine id, compositor tree, GN modifier inputs — see §7.4).

---

## 1. Simulation systems for VFX

### 1.1 Mantaflow (Physics ▸ Fluid) — gas, fire, liquid

**Status.** Still shipped and documented in the 5.x manual, but effectively in maintenance mode: the original maintainer left the Blender Institute, the `extern/mantaflow` repository on projects.blender.org was archived on 2023-10-09, and 2025–2026 roadmaps do not name it (https://devtalk.blender.org/t/is-mantaflow-still-being-developed/15322 ; https://projects.blender.org/archive/blender-archive/src/commit/405d32bc80c8aeb671b2fbb84635dc05decdb87e/extern/mantaflow). Meanwhile 5.0–5.3 added Geometry-Nodes volume-grid nodes explicitly "with future custom fluid simulations in mind" (Advect Grid, Grid Curl/Divergence/Gradient, Poisson Solver, Rasterize Points) (https://developer.blender.org/docs/release_notes/5.0/geometry_nodes/ ; https://developer.blender.org/docs/release_notes/5.3/geometry_nodes/). **Reading:** Mantaflow is the only turnkey smoke/fire solver in vanilla Blender today; GN grid solvers are the strategic future but are still DIY.

**Domain (gas) — key parameters** (Python names from `bpy.types.FluidDomainSettings`, ranges/defaults from https://docs.blender.org/api/current/bpy.types.FluidDomainSettings.html; behaviour from https://docs.blender.org/manual/en/latest/physics/fluid/type/domain/settings.html):

| UI | bpy | Range / default | VFX guidance |
|---|---|---|---|
| Resolution Divisions | `resolution_max` | 6–10000, def 32 | Applies to the **longest** domain side; a 2 m domain needs 2× the divisions of a 1 m one. Preview 32–64, flipbook final 96–192 for a 128–256 px frame (heuristic). |
| Time Scale | `time_scale` | def 1.0 | <1 = slow-mo; use to stretch a short sim to fill a flipbook. |
| Adaptive Time Steps / CFL | `use_adaptive_timesteps`, `cfl_condition` | CFL 0–10, def 2.0 | Lower CFL + raise `timesteps_max` (def 4) for fast explosions. |
| Buoyancy Density / Heat | `alpha`, `beta` | −5…5, def 1.0 | Heat buoyancy drives fire rise. |
| Vorticity | `vorticity` | 0–4, def 0.0 | Small swirls; 0.1–0.3 typical for stylized smoke (heuristic; manual shows 0.2). |
| Dissolve / Time / Slow | `use_dissolve_smoke`, `dissolve_speed`, `use_dissolve_smoke_log` | speed 1–10000 frames, def 5 | **Essential for game VFX** so smoke fades inside the flipbook window. |
| Empty Space | `clipping` | def 1e-6 | Raise slightly to shrink VDB caches. |
| Adaptive Domain | `use_adaptive_domain` | off | Speeds sims that occupy a small part of the domain. |
| Fire: Reaction Speed | `burning_rate` | 0.01–4, def 0.75 | Higher = smaller flames. |
| Fire: Flame Smoke | `flame_smoke` | 0–8, def 1.0 | Set ~0 for "clean magic fire". |
| Fire: Flame Vorticity | `flame_vorticity` | 0–2, def 0.5 | |
| Fire: Temperature Max/Min | `flame_max_temp`, `flame_ignition` | 1–10 def 3.0 / 0.5–5 def 1.5 | Higher = faster rising flames. |

**Noise (wavelet-turbulence upres)** — `use_noise`, `noise_scale` ("Upres Factor", 1–100, def 2), `noise_strength` (0–10, def 1), `noise_pos_scale` (vortex scale, def 2), `noise_time_anim` (acts as a seed). Noise adds detail **without changing the base motion**; low base res + high upres reads as large-scale pyroclastic plumes (https://docs.blender.org/manual/en/latest/physics/fluid/type/domain/gas/noise.html).

**Flow objects** (`bpy.types.FluidFlowSettings`, https://docs.blender.org/manual/en/latest/physics/fluid/type/flow.html): `flow_type` SMOKE / BOTH (Fire+Smoke) / FIRE / LIQUID; `flow_behavior` INFLOW / OUTFLOW / GEOMETRY; `fuel_amount` (0–10), `temperature` (−10…10, relative to ambient), `density`, `smoke_color`, `surface_distance` (in voxels — emitters thinner than a voxel emit nothing), `volume_density`, `subframes` (0–200; **raise for fast-moving emitters such as sword swings** to avoid puff-gaps), `use_initial_velocity`, `use_plane_init` (for planes / non-manifold meshes).

**Cache** (https://docs.blender.org/manual/en/latest/physics/fluid/type/domain/cache.html): `cache_type` REPLAY (bakes during viewport playback; only with "Play Every Frame") / MODULAR (separate Bake Data, Noise, Mesh…) / ALL (single Bake All, not resumable). `cache_directory` (`//` relative OK), `cache_frame_start/end` (sim only runs for positive frames in that range — **default end 250**), `cache_data_format` OPENVDB (default) or UNI, VDB compression Blosc/Zip/None, precision Full/Half/Mini. Operators: `bpy.ops.fluid.bake_all`, `bake_data`, `bake_noise`, `bake_mesh`, `free_all`, … (https://docs.blender.org/api/current/bpy.ops.fluid.html). Quick setup: `bpy.ops.object.quick_smoke(style='SMOKE'|'FIRE'|'BOTH')`, `quick_liquid()`, `quick_explode()` (https://docs.blender.org/api/current/bpy.ops.object.html).

**Liquid**: `FLIP` (splashy) vs `APIC` (energetic, better vortex preservation); FLIP Ratio, Particle Radius (raise if liquid "disappears"), narrow band width (manual, domain settings page above). For stylized game water, liquids are usually meshed once and baked to flipbooks or vertex-animation textures — rarely shipped as sims.

**Rendering sim volumes**: Principled Volume with `Density Attribute = density`, `Color Attribute = color`, `Temperature Attribute = temperature`, `Blackbody Intensity = 1` for physically scaled fire (https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/volume_principled.html). For stylized fire, drive Emission Color through a ColorRamp from the `flame` or `heat` attribute instead of physical blackbody (heuristic).

### 1.2 Legacy particle system vs Geometry Nodes simulation zones

- The legacy Particle System (Particle tab, `ParticleSystem` modifier) still exists and is still documented (https://docs.blender.org/manual/en/latest/physics/particles/introduction.html) but is effectively frozen; Blender developers state GN will eventually replace it, and a removal task exists (https://projects.blender.org/blender/blender/issues/105316 — marked "needs agreement"; final timeline **unverified**).
- **Simulation Zone** (GN, since 3.6 — https://developer.blender.org/docs/release_notes/3.6/nodes_physics/): `Simulation Input` / `Simulation Output` pair; state passed frame-to-frame; `Delta Time` output (= 1/fps) must drive all rate-based math so playback is frame-rate independent; `Skip` input bypasses; cached during playback (purple timeline line), bakeable to disk or packed. **Anonymous attributes are not propagated unless explicitly stored in the simulation state** — a classic "my color attribute vanished" bug (https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/simulation/simulation_zone.html).
- **Bake node** (4.1+): bake any intermediate geometry, Still or Animation, Packed or Disk, custom frame range; volumes bake as OpenVDB (https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/geometry/operations/bake.html ; https://developer.blender.org/docs/release_notes/4.1/nodes_physics/). 5.3 adds path-template support for bake paths (https://developer.blender.org/docs/release_notes/5.3/geometry_nodes/).
- **Recommendation for RGVFX:** build all *new* particle-like VFX (sparks, embers, debris, magic motes, trails) in GN simulation zones: points with `age`, `lifetime`, `velocity`, `seed` attributes, kill when `age > lifetime`, emit with Distribute Points / Points nodes gated by frame. This gives attribute-driven color/size over life that maps 1:1 to engine particle curves (Size/Transparency/Color NumberSequences in Roblox).

### 1.3 Rigid body, fracture, cloth

- Rigid Body (Physics ▸ Rigid Body) is unchanged and fine for debris. **Cell Fracture** moved from bundled add-on to a community extension on extensions.blender.org ("limited support", 4.2+), reviewers report incomplete splits and interior-material bugs (https://extensions.blender.org/add-ons/cell-fracture/). For game debris, prefer pre-fractured chunks (Cell Fracture or GN Voronoi-style booleans) baked to keyframes/Alembic, then exported as mesh flipbook or engine physics.
- **5.2 LTS experimental GN physics**: "Cloth Dynamics" and "Hair Dynamics" modifiers/node groups built on a new **XPBD Solver** node; effectors (Collider modifier, Custom Force, Custom Effector via closures) passed through **geometry bundles**; tag-based filters. Marked experimental — design may break (https://developer.blender.org/docs/release_notes/5.2/physics/). VFX use: capes/banners in hero cinematics, ribbon tails for trails. Legacy Cloth/Soft Body remain for production-stable work.

---

## 2. Geometry Nodes for VFX

### 2.1 Zones and data model (version map)

| Feature | Version | Use in VFX |
|---|---|---|
| Simulation zone | 3.6 | particles, growth, crawling corruption, accumulation |
| Repeat zone | 4.0 (https://developer.blender.org/docs/release_notes/4.0/geometry_nodes/) | recursive branching lightning, fractal magic circles, relaxation passes |
| Bake node | 4.1 | freeze expensive procedural meshes/volumes |
| For Each Element zone | 4.3 (https://developer.blender.org/docs/release_notes/4.3/geometry_nodes/) | per-rune / per-bolt variations |
| Bundles, Closures, Volume grids, Viewer rework | 5.0 (https://developer.blender.org/docs/release_notes/5.0/geometry_nodes/) | reusable "effect modules", SDF shockwaves, advected smoke |
| Grid Dilate/Erode, Clip Grid, Grid to Points, Get/Store Bundle Item | 5.1 (https://developer.blender.org/docs/release_notes/5.1/geometry_nodes/) | |
| Lists, Geometry Bundles, Sample Sound Frequencies, GN on Empties, Mesh Bevel, Capture Attribute selection, Scene Frame default input | 5.2 (https://developer.blender.org/docs/release_notes/5.2/geometry_nodes/) | audio-reactive VFX, effector objects |
| Rasterize Points, Poisson Solver, Grid Topology Boolean, Construct Curves, Curve-to-Mesh Miter Scale | 5.3 (https://developer.blender.org/docs/release_notes/5.3/geometry_nodes/) | custom smoke solvers, clean ribbon trails |

Key 5.0 grid nodes: Store/Get Named Grid, Mesh to SDF Grid, Points to SDF Grid, Mesh to Density Grid, Field to Grid, Grid to Mesh, Sample Grid, SDF Grid Boolean/Offset/Fillet/Mean/Median, **Advect Grid** (move voxel values along a velocity field). The legacy **Point Density** shader texture was removed in 5.0 — use GN point→volume instead (https://developer.blender.org/docs/release_notes/5.0/rendering/).

### 2.2 Procedural VFX recipes (node-level)

All recipes end in **attributes the shader reads** (`fx_age`, `fx_mask`, `fx_u`, `fx_v`, `fx_seed`) via the Attribute shader node — this is what makes renders controllable and engine-mappable.

1. **Slash / sword arc (mesh ribbon)** — `Arc` (Curve primitive, sweep 90–220°) → `Resample Curve` (32–64) → store `fx_u = Spline Parameter.Factor` → `Curve to Mesh` with a profile line (or `Set Curve Radius` with a taper float curve: 0 at tail, 1 at ~70%, 0.2 at head) → UV via stored `fx_u` and a cross-section `fx_v`. Shader: gradient along `fx_u` minus animated threshold = erosion; noise on `fx_v` for streak breakup. Use **Miter Scale** on Curve to Mesh (5.3) to keep width constant in tight arcs.
2. **Trail / ribbon from motion** — sample a moving empty's position into a simulation zone, append points each frame, trim to N points, `Points to Curves`/`Construct Curves` (5.3) → Curve to Mesh.
3. **Shockwave ring** — `Curve Circle` → Curve to Mesh with a flat profile → scale over time by a float curve (fast-out ease) → `fx_v` radial gradient for a thin bright leading edge, soft tail. Alternatively an SDF ring grid (Mesh to SDF Grid → Grid to Mesh) for volumetric shock.
4. **Lightning** — `Curve Line` A→B → Resample → `Set Position` offset by `Noise Texture` (high detail, W driven by stepped frame so it "flickers" every 2–3 frames) → **Repeat zone** to spawn branches at random points with decreasing radius → Curve to Mesh with thin profile, or render as curves with emission. Step the seed: `floor(frame/2)`.
5. **Magic circle** — `Curve Circle`s at multiple radii + `String to Curves` (5.1 sockets incl. Font) for runes + `Instance on Points` around a circle (For Each Element for per-rune rotation/offset) + `Radial Tiling` shader node (5.0) for ornament (https://developer.blender.org/docs/release_notes/5.0/rendering/). Animate reveal via `fx_u` (angular param) threshold.
6. **Ground crack / decal** — Voronoi F1/Distance-to-edge on a plane, threshold animated outward.
7. **Noise fields** — Noise Texture (4D: vector + W). **Perfect loop trick:** drive W with `sin/cos` of `2π·frame/N` (i.e. move on a circle in an extra dimension) so frame N == frame 0 (heuristic, well-known technique). Voronoi was made faster in 5.0 **but its pattern changed** — old files look different (https://developer.blender.org/docs/release_notes/5.0/rendering/).
8. **Audio-reactive** — 5.2 `Sample Sound Frequencies` node drives scale/emission from an imported sound (https://developer.blender.org/docs/release_notes/5.2/geometry_nodes/).

### 2.3 Baking GN for render/export
- `bpy.ops.object.simulation_nodes_cache_bake(selected=True)` bakes sim zones; `bpy.ops.object.geometry_node_bake_single(session_uid=…, modifier_name=…, bake_id=…)` bakes one Bake node (https://docs.blender.org/api/current/bpy.ops.object.html). `NodesModifier.bake_target` default `'PACKED'`; set Disk for large caches (https://docs.blender.org/api/current/bpy.types.NodesModifier.html).
- Bake data is **not** guaranteed readable across Blender versions (Bake node manual page). Re-bake after upgrading.

---

## 3. Shading for VFX

### 3.1 Core shader patterns
- **Additive look in Blender:** `Add Shader(Emission, Transparent BSDF[white])` on a **Blended** material. The Transparent BSDF passes 100% of the background; Emission adds light → the render behaves like additive blending. This is how to preview what an engine's additive particle will look like.
- **Alpha-blend look:** `Mix Shader(Transparent, Emission/Principled, fac = alpha)`.
- **Fresnel / rim:** `Layer Weight` (Facing/Fresnel, blend 0.1–0.4) → ColorRamp → multiply emission; for shields/bubbles/auras. Rim-only shells on an inflated duplicate mesh read as "energy field".
- **Lifetime color ramp:** Attribute node (`fx_age` normalized 0–1) → ColorRamp (white-hot → saturated hue → dark desaturated) → Emission Color; same attribute → Float Curve → alpha. This exactly mirrors a `ColorSequence`/`NumberSequence` in engines.
- **Erosion/dissolve:** `alpha = smoothstep(threshold, threshold+softness, noise)` where threshold animates 0→1 over the dissipation phase; softness 0.02–0.15 (heuristic). Emit a bright "burn edge" from the band between two thresholds.
- **Blackbody** converts Kelvin to RGB; use for physically grounded fire (≈1000–1500 K deep red, ≈3000 K orange, ≈6500 K white — physical values; game fire is usually stylized hotter/more saturated) (heuristic).
- **Principled Volume** for sim volumes (attributes `density`, `color`, `temperature`, `flame`; see §1.1).
- 5.0 added **Repeat zones, Bundles, Closures and Menu Switch in shader nodes** (Cycles: fixed iteration count only; EEVEE dynamic) (https://developer.blender.org/docs/release_notes/5.0/rendering/). 5.2 added a shader **Time** node (https://developer.blender.org/docs/release_notes/5.2/rendering/). 5.1 added the **Raycast** node (EEVEE, screen-space) for NPR effects (https://developer.blender.org/docs/release_notes/5.1/eevee/). 5.3 adds EEVEE **Material Lighting** nodes (Light Accumulation, Light Info, Light Evaluation, Shadow Raycast) for toon/stylized lighting (https://developer.blender.org/docs/release_notes/5.3/eevee/).

### 3.2 EEVEE (Next) vs Cycles for VFX

| | EEVEE (4.2+ "Next") | Cycles |
|---|---|---|
| Speed | real-time-ish; best for stylized flipbooks, iteration | slow; best for physically correct smoke/fire volumes |
| Transparency | Material **Render Method**: `DITHERED` (default, works with passes/raytracing) or `BLENDED` (colored transparency, per-**object** sorting only, no render passes/raytracing) (https://docs.blender.org/manual/en/latest/render/eevee/material_settings.html) | true per-sample transparency, any number of layers |
| Volumes | froxel grid: `volumetric_tile_size` (def '8'), `volumetric_samples` (1–256, def 64), `volumetric_start/end`, `use_volumetric_shadows` (expensive) (https://docs.blender.org/api/current/bpy.types.SceneEEVEE.html) — low tile size needed for crisp small volumes | accurate, noisy at low samples |
| Headless | needs a GPU + EGL/Vulkan context (§7) | CPU fallback always available |
| Engine id | `BLENDER_EEVEE` (5.0+); `BLENDER_EEVEE_NEXT` in 4.2–4.5 (https://developer.blender.org/docs/release_notes/5.0/python_api/) | `CYCLES` |

Migration notes from 4.2: Blend Mode replaced by Render Method; legacy Alpha Clip must be rebuilt with a `Greater Than` math node; Shadow Mode → Object ▸ Visibility ▸ Ray Visibility ▸ Shadow; **Bloom removed** (https://developer.blender.org/docs/release_notes/4.2/eevee_migration/). Per-material `use_transparency_overlap` can fix blended sorting issues (https://docs.blender.org/api/current/bpy.types.Material.html).

**Enhancer default:** EEVEE + Blended for stylized flipbooks/sprites; Cycles (CPU-safe) for realistic smoke/explosion flipbooks or when no GPU is present.

### 3.3 Color management — the silent killer of game textures
- Views available: Standard, ACES 1.3, ACES 2.0, Khronos PBR Neutral, **AgX (default)**, Filmic (deprecated), False Color… AgX "desaturates highly exposed colors" (https://docs.blender.org/manual/en/latest/render/color_management/displays_views.html).
- **For textures that a game engine will re-light/tint/add, render with `view_settings.view_transform = 'Standard'`, `look = 'NONE'`, exposure 0.** AgX bakes a tone curve + highlight desaturation into the PNG; the engine then applies its own tonemapping → double-tonemapped, washed-out, pastel fire. (Use AgX/ACES only for final cinematic frames.)
- 5.0 introduced a selectable **working color space** (Linear Rec.709 / Rec.2020 / ACEScg); exporters should convert to Linear Rec.709 for consistency (https://developer.blender.org/docs/release_notes/5.0/python_api/). 5.3 adds `colorspace_settings.interop_id` (e.g. `'srgb_rec709_display'`, `'data'`) for config-independent scripting (https://developer.blender.org/docs/release_notes/5.3/python_api/).
- Mask/erosion/normal/motion-vector textures must be saved and loaded as **Non-Color data** (`interop_id='data'`).

---

## 4. Game-VFX texture production in Blender

### 4.1 Flipbook (sprite sheet) fundamentals
- **Grid math:** frame px = sheet px / columns. At a 1024² sheet: 2×2 → 512 px/frame (4 frames), 4×4 → 256 px (16), 8×8 → 128 px (64). At 2048²: 8×8 → 256 px.
- **Frame order:** every major engine reads **left→right, top→bottom** (Unreal: "sub-images are ordered from left-to-right, top-to-bottom" — https://docs.unrealengine.com/4.26/RenderingAndGraphics/ParticleSystems/Reference/Modules/SubUV). **Blender image pixel buffers start bottom-left**, so a naive numpy assembler writes frame 0 at the bottom row — flip rows when composing.
- **Padding:** leave transparent/black gutters between frames; mip filtering bleeds neighbours (Roblox docs explicitly recommend spacing: https://create.roblox.com/docs/effects/particle-emitters). 2–8 px gutters at 1024² (heuristic); scale the render camera so the effect never touches the frame border (else hard edge "clipping box" visible in-engine).
- **Frame counts by element (heuristic):** impact flash 4–9 frames; explosion/smoke puff 16–36; looping fire/aura 16–64; slash 8–16 (often done as a mesh + scrolling texture instead of a flipbook).
- **Choosing a frame rate:** sim/render at the engine's playback rate × (frames/lifetime). E.g. OneShot 16-frame flipbook on a 0.5 s particle = 32 fps effective. Roblox caps `FlipbookFramerate` at 30 fps (Loop/PingPong) — see §8.

### 4.2 Loop seams
- **Procedural loops** (GN noise, scrolling): drive all time-dependent inputs with periodic functions of `frame/N` (circular W-noise, `fract()` scrolls) → mathematically seamless.
- **Simulated loops** (fire, smoke): simulate long (e.g. 200 frames), skip the warm-up, pick a window of N frames, then **cross-fade** the last k frames (k≈N/4) onto the first k (compositor Mix by frame-driven factor, or in a post script). Verify by playing frame N-1 → 0.
- Cameras must be **static** and the emitter fixed; any drift breaks the loop.

### 4.3 Background & alpha — additive vs alpha-blend (most important section for correctness)
- **Additive (engine Add / Roblox `LightEmission=1`)**: render **on pure black**, `film_transparent = False`, world color black, emission-only materials. Output RGB (alpha optional/ignored). Black = "no contribution". Brightness lives in RGB.
- **Alpha-blend (Roblox `LightEmission=0`, Unity Alpha)**: render with `scene.render.film_transparent = True`, PNG RGBA. Needed for anything that must **darken** (smoke, dust, shadow magic, debris).
- **Premultiplied vs straight:** renders are naturally premultiplied (EXR stores premultiplied); PNG/TGA store straight. **Converting a glowing semi-transparent render to straight alpha loses the "emits light but lets background through" component** — a transparent fire render becomes dull/grey (Blender glossary, "Alpha Channel": https://docs.blender.org/manual/en/latest/glossary/index.html). Therefore: emissive, glowy elements → additive-on-black; occluding elements → straight-alpha PNG.
- **Hybrid ("premultiplied/alpha-add") textures:** RGB on black + a separate alpha = coverage; engines with a Premultiply blend mode (Unity URP Particles "Premultiply": https://docs.unity.com/en-us/engine/6000.0/manual/materials-and-shaders/built-in/shaders-in-universalrp/reference/particles-unlit-shader) can show both a dark smoke body and an additive core from one texture. Roblox has **no premultiplied-alpha support** (staff statement in https://devforum.roblox.com/t/particles-have-black-outlines/2685170).
- **Edge dilation / color bleed:** engines that bilinear-filter straight alpha blend in the RGB of fully transparent pixels → **black halos** (Roblox thread above). Fix: dilate edge colors into the transparent area (Pixelfix/"Value Propagate"/compositor dilate) while keeping alpha = 0.

### 4.4 Channel packing, masks, distortion
- **Grayscale + tint is the default**: author white/grey textures and color them in-engine (Color over life) — maximal reuse (https://80.lv/articles/vfx-staples-shape-color-and-motion/).
- **Packing convention (one common scheme, not a standard):** R = main shape/color mask, G = emission/secondary mask (or erosion noise), B = alpha or a second noise, A = dissolve/erosion gradient. 80.lv example uses R=color(LUT index), G=emission, B=alpha (same source). In Blender, render each mask as a separate pass/AOV or separate render, then combine with Separate/Combine Color nodes in the compositor or with numpy. Save packed maps **Non-Color**, 8-bit PNG or TGA.
- **Erosion mask:** a grayscale gradient/noise where the engine's alpha-test threshold rises over life → "burn away". Render from Blender with a ramp along the effect's direction + noise breakup.
- **Distortion (heat haze, shockwave refraction):** tangent-space normal map of a ring/noise; render by baking (`bpy.ops.object.bake(type='NORMAL')`) a height-displaced plane, or compose from the Normal pass of an orthographic render. Engines: Unity URP Particles "Distortion" (link above), Roblox has no particle refraction (unverified for 2026; plan a fallback).
- **Motion vectors / optical-flow flipbooks:** store per-pixel UV offset to next frame so the shader warps between frames → 4–8× fewer frames for smooth slow playback. Vectors can be **half resolution** of the color flipbook; blending fails when consecutive frames differ too much (https://realtimevfx.com/t/motion-vectors-for-animated-textures-how-do-you-generate-them/575). Blender has **no built-in optical-flow flipbook exporter**: the render **Vector pass** (Cycles & EEVEE) gives screen-space motion for *surfaces* only and is disabled when render motion blur is on (https://docs.blender.org/manual/en/latest/render/layers/passes.html); volumes don't write it reliably (unverified). Practical route: render color flipbook in Blender → generate vectors with an external tool (e.g. TFlow for Unreal: https://realtimevfx.com/t/tflow-motion-vector-generator/18214). Roblox does not consume motion vectors; it only has `FlipbookBlendFrames` crossfade (behaviour inferred, see §8).
- **Tileable textures:** for scrolling noise/trail textures, use 4D noise mapped on a torus (`cos/sin(2πu)`, `cos/sin(2πv)` → needs 4 dims; Blender noise supports vector+W) for exact tiling in one axis + W loop, or render a plane with seamless "Wrap" mapping and verify with an offset-by-half check (heuristic).
- **Trim sheets for slashes/trails:** one texture holding several horizontal strips (thin streak, thick arc, wispy tail, sparkle line) at full width; mesh UVs pick a strip. Saves texture memory versus unique slash textures (heuristic; common practice).

### 4.5 Texture budgets (heuristic unless sourced)
- Roblox: **1024×1024 max** per uploaded image (https://create.roblox.com/docs/art/modeling/texture-specifications), larger uploads are downscaled.
- Mobile/web games: 256–512 px for most particle textures; 1024 for hero flipbooks. PC/console: 1024–2048 flipbooks, 4096 only for hero sheets.
- Fewer, reused textures beat many unique ones: Roblox notes "reusing textures costs less memory" and clients **disable flipbooks under memory pressure** (https://create.roblox.com/docs/effects/particle-emitters).

---

## 5. Animation & design principles of VFX timing

- **Three-stage lifetime curve** (League of Legends VFX style guide): **Anticipation/Cast** (brief wind-up that warns) → **Impact/Pop** (peak value & saturation, reached **within the first quarter** of the lifespan) → **Dissipation/Erosion** (smooth, clean fade, ground restored). Non-linear, front-loaded (https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips ; original PDF: https://nexus.leagueoflegends.com/wp-content/uploads/2017/10/VFX_Styleguide_final_public_hidpjqwx7lqyx0pjj3ss.pdf).
- Anticipation timing is a **game-design** decision (e.g. a meteor tell 0.5–2 s); climax shows the maximum element count; dissipation is short, "Low Contrast, Low Opacity". Build phases as separate layers so durations can change without breaking the effect (https://80.lv/articles/vfx-staples-shape-color-and-motion/).
- **Frame heuristics @30 fps (heuristic):** anticipation 3–10 f; impact flash 1–3 f at max brightness (a single white frame "hit-flash" reads strongly); main body 6–15 f; dissipation 10–30 f. Use **ease-out** (fast start, slow end) for expansion/scale; **ease-in** for fade-outs of alpha; avoid linear.
- **Primary vs secondary elements:** primary carries gameplay info — high value, clear silhouette, high opacity, sharp focal point; secondary (embers, mist) lower value/opacity, simpler shapes (LoL guide, link above).
- **Value range:** avoid 0% and 100% value in the body; reserve the top spike for the impact core (LoL guide).
- **Scale to importance:** a basic attack must not look like an ultimate; keep short — lingering transparent layers cost overdraw (LoL guide).
- **Saturation by discipline:** environment low, UI controlled, VFX widest (LoL guide).
- **Shape language (heuristic, widely taught):** triangles/spikes/sharp shards = danger, damage, aggression; circles/soft blobs = healing, safety, buffs; squares/hex grids = shields, tech, stability; spirals = magic, arcane, vortex. Leading edge brightest and sharpest, trailing values darker and low-frequency so the eye tracks direction (LoL guide tip 8).
- **Elemental color conventions** (LoL guide gives healing=green, frost=blue, gunpowder=orange-red; rest heuristic):

| Element | Palette (core → edge) | Shape / motion cues | Blending |
|---|---|---|---|
| Fire | white-yellow → orange → red → dark smoke | rising, flickering, tongues, embers | additive core + alpha smoke |
| Ice / frost | white → cyan → deep blue | sharp crystalline shards, slow drift, sparkle | alpha shards + additive glints |
| Lightning | white core → electric blue/violet glow | jagged, 1–3 frame flicker, branching | additive only |
| Poison / acid | acid yellow-green → dark green, purple accent | bubbles, drips, sinking, lingering clouds | alpha (needs darkening) |
| Holy / light | white → gold → warm yellow | radial rays, circles, upward motion | additive |
| Shadow / void | black-purple body, magenta/violet rim | inward pull, smoky tendrils | **alpha-blend dark body** + additive rim (black cannot be additive) |
| Nature / heal | white → green → teal, leaves | soft circles, spirals upward | additive + alpha leaves |
| Water | white foam → cyan → deep blue | arcs, splashes, droplets | alpha |
| Wind | near-white, low saturation | curved streaks, spirals | alpha, low opacity |
| Arcane | magenta → purple → blue | runes, circles, orbiting motes | additive |

- Complementary balance: one dominant hue, opposing accent only in small highlights or secondary particles (LoL guide tip 6).

---

## 6. Compositor for VFX

- **Glare node** types: Bloom, Ghosts, Streaks, Fog Glow, Simple Star, **Sun Beams** (5.0), **Kernel** (5.0, convolve highlights with a custom kernel image). Inputs: Threshold, Smoothness, Clamp/Maximum, Strength, Saturation, Tint, Size (Bloom/Fog Glow/Sun Beams; 1 = whole image), Streaks, Streaks Angle, Iterations, Color Modulation, Fade, Diagonal, Sun Position, Jitter; outputs Image, **Glare** (isolated), **Highlights** (https://docs.blender.org/manual/en/latest/compositing/types/filter/glare.html ; https://developer.blender.org/docs/release_notes/5.0/compositor/). Since 4.4 the old node options are **input sockets** (animatable/linkable; the old properties are deprecated) and Bloom size became linear/relative to image size (https://developer.blender.org/docs/release_notes/4.4/compositor/). Exact socket identifiers for the glare type menu are (unverified) — look them up via `node.inputs.keys()` at runtime.
- **Bloom history:** removed from EEVEE in 4.2 → Glare "Bloom" mode (https://developer.blender.org/docs/release_notes/4.2/compositor/); 5.3 ships a one-click **Bloom** built-in asset in the new **Effects Stack** (https://developer.blender.org/docs/release_notes/5.3/compositor/).
- **Game-texture rule:** do **not** bake bloom/glow into flipbooks destined for engines with their own post-processing (double bloom, glow clipped at frame edges, wasted texture range). Bake a *soft falloff* into the shape instead; use compositor bloom only for previews/cinematics or for engines without bloom (Roblox has a Bloom post-effect in Lighting — so usually skip).
- **Built-in assets (5.0+):** Chromatic Aberration, Vignette, Sensor Noise, Split Toning, Tune Image, Unsharp Mask, Retime…; 5.2: Film Grain, 3D↔Screen space (https://developer.blender.org/docs/release_notes/5.0/compositor/ ; https://developer.blender.org/docs/release_notes/5.2/compositor/). Lens Distortion node still provides distortion + dispersion.
- **Viewport (real-time) compositor:** Viewport Shading ▸ Compositor = Always/Camera; supported in EEVEE/Workbench/Cycles viewport — lets the agent screenshot "final look" without full renders. 5.3 adds playback caching (up to 2× faster GPU playback) (5.3 compositor notes).
- Useful nodes for texture prep: **Dilate/Erode**, **Blur**, **Mask to SDF** (5.1), **Convolve** (5.0), Separate/Combine Color (packing), Alpha Over (now Disjoint/Conjoint modes, 5.0), File Output (multi-pass EXR/PNG; 5.3 default name `{blend_name}`).

---

## 7. Automation: headless + MCP-driven `bpy`

### 7.1 Command line essentials (https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html)
```
blender -b scene.blend -P build.py -- --effect fire_slash          # run script; args after `--` go to sys.argv
blender -b -P build.py --python-exit-code 1                         # non-zero exit on Python exception (CI-safe)
blender -b scene.blend -E CYCLES -o //out/fx_#### -F PNG -s 1 -e 32 -a -- --cycles-device CPU
blender -b --factory-startup --python-expr "import bpy; print(bpy.app.version_string)"
```
- Argument **order matters** (processed left-to-right): `-b` and the `.blend` before `-E/-o/-F`, render flag `-a`/`-f` last. `-f` accepts lists/ranges (`-f 1,5,10..20`). `#` in `-o` = zero-padded frame number. `-E help` lists engines. Cycles device via `-- --cycles-device CPU|CUDA|OPTIX|HIP|ONEAPI|METAL` (append `+CPU` for hybrid). `--gpu-backend vulkan|opengl|metal`; Vulkan is default on Windows/Linux since 5.3 (https://developer.blender.org/docs/release_notes/5.3/eevee/). `-c/--command` runs sub-commands (implies `-b`).
- Python `bpy.ops.render.render(animation=True, write_still=True)`; 5.0 added `frame_start/frame_end` args to the render operator (https://developer.blender.org/docs/release_notes/5.0/python_api/).

### 7.2 Headless gotchas
1. **EEVEE needs a GPU context.** Linux headless works via EGL surfaceless since 3.4 (https://lists.blender.org/pipermail/bf-blender-cvs/2022-August/176810.html); without a GPU driver it falls back to Mesa/llvmpipe software GL — extremely slow or crashes. Headless Windows EEVEE is unsupported per a 2026 render-farm guide citing the manual (https://irendering.net/ko/eevee-next-headless-dilemma-cloud-render-farm-guide/ — secondary source). **Policy:** probe first (`blender -b --python-expr` rendering a 16×16 EEVEE frame); on failure switch to Cycles CPU automatically.
2. 5.2 added `gpu.init()` to initialize the GPU backend in `--background` for scripts using the `gpu` module (offscreen drawing) (https://developer.blender.org/docs/release_notes/5.2/python_api/).
3. **Cycles CPU**: set `scene.cycles.device = 'CPU'`; reduce `scene.cycles.samples` (32–128 for flipbooks) and enable denoising; volumes: lower `volume_step_rate` cost (unverified naming in 5.3).
4. **Bake paths**: use `//`-relative cache dirs and **save the .blend first** — relative paths resolve against the saved file; an unsaved file bakes to temp or fails (heuristic, long-standing behaviour). Fluid `cache_frame_end` defaults to 250; set it explicitly. Free old caches before re-baking (`bpy.ops.fluid.free_all()`), otherwise stale frames are reused.
5. Fluid bake operators must run with the **domain as active object** (use `bpy.context.temp_override(active_object=domain, object=domain, selected_objects=[domain])`). Called from Python (exec, not invoke) they run synchronously in background mode (unverified for 5.3; verify by checking that cache files exist afterwards).
6. API breakages to guard: EEVEE id (`BLENDER_EEVEE_NEXT` ≤4.5 → `BLENDER_EEVEE` 5.0+); `scene.node_tree` removed in 5.0 → `scene.compositing_node_group` (itself **deprecated in 5.3** in favour of `scene.compositor_effects`, a stack of `SceneCompositorEffect` with `.node_group`, `enable_for_render`) (https://docs.blender.org/api/current/bpy.types.Scene.html ; https://docs.blender.org/api/current/bpy.types.SceneCompositorEffect.html); `material.use_nodes`/`world.use_nodes` deprecated (always nodes) in 5.0; `ImageFormatSettings.media_type` must be set **before** `file_format` (5.0); GN modifier inputs: `mod["Socket_2"] = x` (≤5.1) → `mod.properties.inputs.<identifier>.value = x` (5.2+) (https://developer.blender.org/docs/release_notes/5.2/python_api/); render pass names de-abbreviated in 5.0 ('Z' → 'Depth').

### 7.3 Making recipes MCP-friendly (Blender driven live through an MCP server)
The production skill will usually talk to the user's running Blender through an MCP server that exposes roughly three capabilities: **scene inspection**, **execute Python**, **viewport/render screenshot**. Design every build step for that loop:

1. **Chunk by stage, one MCP call each**: `00_probe` → `01_scene_setup` (units, fps, frame range, camera, world black, color management) → `02_geometry` (GN trees) → `03_sim` (domain/flows or sim zone) → `04_bake` → `05_materials` → `06_preview` (viewport screenshot) → `07_render_frames` → `08_pack_sheet` → `09_export`/report. Each chunk ≤ ~150 lines so errors are localized and retries cheap.
2. **Idempotent "get-or-create"**: every object/material/node-group/collection name is prefixed (`RGVFX_<effect>_<role>`). Re-running a chunk must update in place, never duplicate. Clear and rebuild node trees inside a group rather than creating `Material.001`.
3. **Return structured JSON** from each chunk (`print(json.dumps({...}))` or the MCP's return channel): created names, frame range, resolution, engine, cache path, warnings. The agent reasons over this, not over screenshots alone.
4. **Never depend on UI context**: avoid `bpy.ops` that need an area (or wrap in `temp_override`); prefer data-API (`bpy.data`, node `.new()`, property sets). Avoid modal/invoke operators.
5. **Long operations** (fluid bake, 64-frame render): run as a separate call; report progress by polling cache-file counts in a follow-up call instead of blocking past the MCP timeout. In an interactive session, `bpy.app.timers.register` can step work per tick (heuristic).
6. **Visual checkpoints**: after geometry and after materials, take a viewport screenshot (Material Preview / Rendered shading, camera view) and a single-frame low-res render of the *peak* frame; compare against the spec (silhouette readable at 128 px? background pure black for additive?).
7. **Version gate in chunk 00**: return `bpy.app.version`, GPU backend, available engines, `cycles` devices, and whether EEVEE can render; later chunks branch on it.
8. **Save checkpoints** (`bpy.ops.wm.save_as_mainfile(filepath=…, copy=True)`) before destructive steps (bakes, free caches).

### 7.4 Reference chunks (Blender 5.2/5.3; version-guarded)

```python
# 00_probe.py — inspection only, safe to run any time
import bpy, json
eng = [e.bl_idname for e in bpy.types.RenderEngine.__subclasses__()]
print(json.dumps({
  "version": bpy.app.version_string, "background": bpy.app.background,
  "engines": eng, "scene": bpy.context.scene.name,
  "objects": [o.name for o in bpy.data.objects if o.name.startswith("RGVFX_")],
}))
```

```python
# 01_scene_setup.py — idempotent
import bpy
S = bpy.context.scene
EEVEE = 'BLENDER_EEVEE' if bpy.app.version >= (5, 0, 0) else 'BLENDER_EEVEE_NEXT'
S.render.engine = EEVEE            # agent switches to 'CYCLES' if probe failed
S.render.fps = 30
S.frame_start, S.frame_end = 1, 32
S.render.resolution_x = S.render.resolution_y = 256      # one flipbook frame
S.render.resolution_percentage = 100
S.view_settings.view_transform = 'Standard'               # never AgX for game textures
S.view_settings.look = 'NONE'; S.view_settings.exposure = 0.0
MODE = 'ADDITIVE'                                          # or 'ALPHA'
S.render.film_transparent = (MODE == 'ALPHA')
w = S.world or bpy.data.worlds.new("RGVFX_World"); S.world = w
if bpy.app.version < (5, 0, 0): w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
if bg: bg.inputs["Color"].default_value = (0, 0, 0, 1); bg.inputs["Strength"].default_value = 0.0
img = S.render.image_settings
if hasattr(img, "media_type"): img.media_type = 'IMAGE'  # 5.0+: set before file_format
img.file_format = 'PNG'; img.color_mode = 'RGBA' if MODE == 'ALPHA' else 'RGB'; img.color_depth = '8'
# orthographic, locked camera
cam = bpy.data.objects.get("RGVFX_Cam")
if cam is None:
    cam = bpy.data.objects.new("RGVFX_Cam", bpy.data.cameras.new("RGVFX_Cam"))
    S.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.2        # effect must fit with margin
cam.location = (0, -5, 0); cam.rotation_euler = (1.5708, 0, 0)
S.camera = cam
```

```python
# 05_materials.py — additive-preview emission material driven by attributes
import bpy
def get_mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0): m.use_nodes = True
    m.surface_render_method = 'BLENDED'
    nt = m.node_tree; nt.nodes.clear(); return m, nt
m, nt = get_mat("RGVFX_FX_Additive")
N, L = nt.nodes, nt.links
out = N.new("ShaderNodeOutputMaterial")
age = N.new("ShaderNodeAttribute"); age.attribute_name = "fx_age"   # 0..1 over life
ramp = N.new("ShaderNodeValToRGB")                                   # color over life
ramp.color_ramp.elements[0].color = (1, 0.95, 0.8, 1)                # white-hot
ramp.color_ramp.elements[1].color = (0.9, 0.2, 0.02, 1)              # deep orange
emis = N.new("ShaderNodeEmission"); emis.inputs["Strength"].default_value = 4.0
transp = N.new("ShaderNodeBsdfTransparent")
add = N.new("ShaderNodeAddShader")
L.new(age.outputs["Fac"], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], emis.inputs["Color"])
L.new(emis.outputs[0], add.inputs[0]); L.new(transp.outputs[0], add.inputs[1])
L.new(add.outputs[0], out.inputs["Surface"])
```

```python
# 04_bake_fluid.py — run as its own MCP call
import bpy, os
dom = bpy.data.objects["RGVFX_Domain"]
fs = dom.modifiers["Fluid"].domain_settings
fs.cache_directory = "//cache_fluid"; fs.cache_type = 'ALL'
fs.cache_frame_start, fs.cache_frame_end = bpy.context.scene.frame_start, bpy.context.scene.frame_end
bpy.ops.wm.save_mainfile()                          # relative cache paths need a saved file
with bpy.context.temp_override(active_object=dom, object=dom, selected_objects=[dom]):
    bpy.ops.fluid.free_all(); bpy.ops.fluid.bake_all()
d = bpy.path.abspath(fs.cache_directory)
print({"cache_files": sum(len(f) for _, _, f in os.walk(d))})
```

```python
# 08_pack_sheet.py — assemble rendered frames into a flipbook (frame 0 = TOP-LEFT)
import bpy, numpy as np, glob, os
cols = rows = 4; src = sorted(glob.glob(bpy.path.abspath("//out/fx_*.png")))[:cols*rows]
first = bpy.data.images.load(src[0], check_existing=False); fw, fh = first.size
sheet = np.zeros((rows*fh, cols*fw, 4), dtype=np.float32)
for i, p in enumerate(src):
    im = bpy.data.images.load(p, check_existing=False)
    px = np.empty(fw*fh*4, dtype=np.float32); im.pixels.foreach_get(px)
    px = px.reshape(fh, fw, 4)                      # Blender rows are bottom-up
    r, c = divmod(i, cols); r_from_bottom = rows - 1 - r
    sheet[r_from_bottom*fh:(r_from_bottom+1)*fh, c*fw:(c+1)*fw] = px
    bpy.data.images.remove(im)
out = bpy.data.images.new("RGVFX_Sheet", cols*fw, rows*fh, alpha=True)
out.pixels.foreach_set(sheet.ravel())
out.filepath_raw = bpy.path.abspath("//out/RGVFX_sheet_4x4.png"); out.file_format = 'PNG'; out.save()
```
Caveat: verify color-space round-trip with a known test pixel (byte PNGs loaded as sRGB return display-referred values; the new image must be saved without re-encoding) — (unverified across 5.x; alternatively use the 5.2 `imbuf` API with buffer-protocol pixel access: https://developer.blender.org/docs/release_notes/5.2/python_api/). Existing add-ons also do this: Sprite Sheet Maker, Sprite Sheet Generator (extensions.blender.org, 5.x-compatible per listings), Spritify (https://extensions.blender.org/add-ons/sprite-sheet-maker/ ; https://extensions.blender.org/add-ons/sprite-sheet-generator/).

GN modifier input (version-safe):
```python
def set_gn_input(mod, ident, value):
    if bpy.app.version >= (5, 2, 0): getattr(mod.properties.inputs, ident).value = value
    else: mod[ident] = value
```

Compositor tree (version-safe):
```python
def comp_tree(scene, name="RGVFX_Comp"):
    if bpy.app.version >= (5, 3, 0):
        fx = scene.compositor_effects
        e = next((e for e in fx if e.name == name), None) or fx.new(name)
        e.enable_for_render = True
        e.node_group = e.node_group or bpy.data.node_groups.new(name, "CompositorNodeTree")
        return e.node_group
    if bpy.app.version >= (5, 0, 0):
        scene.compositing_node_group = scene.compositing_node_group or bpy.data.node_groups.new(name, "CompositorNodeTree")
        return scene.compositing_node_group
    scene.use_nodes = True; return scene.node_tree
```
(5.3 default compositor group = Group Input → Group Output, no Render Layers node: https://developer.blender.org/docs/release_notes/5.3/compositor/.)

---

## 8. Export to game engines

### 8.1 Roblox (primary target)

**ParticleEmitter** (https://create.roblox.com/docs/effects/particle-emitters ; class ref https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter):
- `Texture` (ContentId) / `TextureContent`. Grayscale texture without alpha → set `LightEmission = 1` to hide dark areas.
- `LightEmission` 0 = normal (alpha) blending, **1 = additive**. `LightInfluence` 0 = unlit. `Brightness` scales emitted light when `LightInfluence = 0`.
- `Color` (ColorSequence), `Size`, `Transparency`, `Squash` (NumberSequence over 0–1 lifetime), `Lifetime` (NumberRange, **capped at 20 s**), `Rate` (**max 400/s per emitter; 100/s on mobile**), `Speed`, `SpreadAngle`, `Rotation`, `RotSpeed`, `Acceleration`, `Drag`, `VelocityInheritance`, `LockedToPart`, `TimeScale`, `ZOffset` (layering in studs), `Shape`, `ShapeStyle`, `ShapeInOut`, `ShapePartial`, `WindAffectsDrag`, `Emit(n)` for bursts.
- `Orientation`: FacingCamera (default), FacingCameraWorldUp, VelocityParallel (good for sparks/streaks), VelocityPerpendicular (ground rings).
- **Flipbooks:** `FlipbookLayout` = `None`, `Grid2x2` (4), `Grid4x4` (16), `Grid8x8` (64), `Custom` (uses `FlipbookSizeX/Y`) (https://create.roblox.com/docs/reference/engine/enums/ParticleFlipbookLayout). Old script names TwoByTwo/FourByFour/EightByEight were renamed. Original requirement: **square power-of-two textures 8–1024 px** (https://devforum.roblox.com/t/particles%E2%80%99-flipbook-release/2029388). **Custom layouts** (client beta announced 2025-10-13): `FlipbookSizeX/Y` 1–64, non-square sheets allowed (https://devforum.roblox.com/t/client-beta-optimize-your-particle-animations-with-custom-flipbook-layouts/4005128) — beta status in Dec 2026 **(unverified)**; default to standard grids for portability.
- `FlipbookMode` (https://robloxapi.github.io/ref/enum/ParticleFlipbookMode.html): **Loop** (cycle), **OneShot** (plays once across the particle's lifetime — framerate derived from lifetime, `FlipbookFramerate` ignored; use for explosions/puffs), **PingPong** (forward then reverse — hides loop seams in non-looping sims), **Random** (random frames with crossfade — twinkles, organic variation).
- `FlipbookFramerate` NumberRange, **max 30 fps**; `FlipbookStartRandom` (desync instances); `FlipbookBlendFrames` (bool; appears to crossfade frames — inferred from forum discussion, (unverified) official description).
- Memory: clients auto-disable flipbooks when low on memory; reuse textures.
- **Black fringes**: Roblox bilinear filtering uses colors of transparent pixels; no premultiplied alpha → dilate colors into transparent areas (https://devforum.roblox.com/t/particles-have-black-outlines/2685170).

**Beam** (https://create.roblox.com/docs/reference/engine/classes/Beam): Attachment0/1, `Texture`, `TextureMode` Wrap/Stretch/Static, `TextureLength`, `TextureSpeed` (scroll), `Width0/1`, `CurveSize0/1` (Bézier), `Segments`, `FaceCamera`, `LightEmission`, `LightInfluence`, `Brightness`, `Color`, `Transparency` (along length), `ZOffset`. Use for lasers, lightning bolts (swap textures/flicker), tethers. Beam textures should tile horizontally for Wrap.
**Trail** (https://create.roblox.com/docs/reference/engine/classes/Trail): Attachment0/1 (width = distance), `Lifetime`, `MinLength`, `MaxLength`, `WidthScale`, `Texture`, `TextureMode`, `TextureLength`, `FaceCamera`, `LightEmission`, `LightInfluence`, `Brightness`, `Color`, `Transparency`. Sword slashes = Trail on blade attachments + a Blender-made gradient/streak texture (horizontal: head at one end, fade at the other).
- Image upload cap **1024×1024**; larger is downscaled (https://create.roblox.com/docs/art/modeling/texture-specifications).
- Mesh-based VFX (slash arcs, shockwave rings) export from Blender as FBX/OBJ MeshParts; animate via TweenService on Size/Transparency or SurfaceAppearance/Decals with scrolling offsets (Roblox details out of this doc's scope; (unverified) specifics).

### 8.2 Unity (brief)
- Built-in Particle System **Texture Sheet Animation** module: Tiles X/Y, Animation (Whole Sheet / Single Row), Time Mode (Lifetime curve / Speed / FPS), Frame over Time curve, Start Frame, Cycles (https://docs.unity3d.com/Manual/PartSysTexSheetAnimModule.html).
- URP **Particles Unlit** shader: Blending Mode Alpha / **Premultiply** / Additive / Multiply; Advanced: **Flip-Book Blending**, Soft Particles, Camera Fading, Distortion (needs Depth Texture) (https://docs.unity.com/en-us/engine/6000.0/manual/materials-and-shaders/built-in/shaders-in-universalrp/reference/particles-unlit-shader). VFX Graph has its own flipbook player (unverified specifics).

### 8.3 Unreal (brief)
- Niagara **Sprite Renderer ▸ Sub Image Size** (columns×rows) + **SubUV Animation** module (driven by normalized age by default); mesh renderers need a Particle SubUV-aware material (https://forums.unrealengine.com/t/niagara-mesh-renderer-sub-uv/249944). Frame order left→right, top→bottom. Motion-vector flipbook blending via custom material or tools like TFlow.

---

## 9. Glossary (terms the enhancer should use)

- **Additive blending** — color added to background; black = invisible; can only brighten.
- **Alpha blending** — lerp by alpha; can darken/occlude.
- **Premultiplied alpha** — RGB already multiplied by A; allows emissive+transparent in one texture. **Straight alpha** — RGB independent of A (PNG).
- **Alpha erosion / dissolve** — alpha-test threshold rising over life against a noise/gradient mask.
- **Anticipation / Impact (Pop/Climax) / Dissipation** — three-stage lifetime curve.
- **Hit-flash / impact frame** — 1–3 frame max-brightness frame at contact.
- **Flipbook / sprite sheet / SubUV / texture sheet animation** — grid of frames played over time.
- **Frame blending / motion-vector (optical-flow) blending** — interpolating between flipbook frames.
- **Loop seam / seamless loop / ping-pong**.
- **Channel packing** — storing different grayscale masks in R, G, B, A.
- **Gradient map / color-over-life / LUT** — mapping grayscale to palette in-engine.
- **Emissive / HDR intensity / bloom threshold**.
- **Overdraw / fill-rate** — cost of stacked transparent pixels; large particles are expensive.
- **Soft particles / depth fade** — fade where particles intersect geometry.
- **Billboard / camera-facing / velocity-aligned / stretched billboard**.
- **Mesh particle / VFX mesh / swoosh mesh** — hand-made geometry with scrolling textures.
- **Trail / ribbon / beam** — strip geometry along a path.
- **UV scrolling / panning**, **UV distortion / flowmap**.
- **Erosion mask, noise mask, shape mask, dissolve edge / burn edge.**
- **Shockwave / ground decal / impact ring.**
- **Primary / secondary / tertiary elements** (gameplay core vs flavor).
- **Read / readability / silhouette / value structure / focal point.**
- **Shape language.**
- **Timing chart / spacing / ease-in / ease-out / hold.**
- **Voxel / domain resolution / upres / vorticity / dissipation (sim terms).**
- **Bake / cache / VDB.**
- **Trim sheet** — atlas of reusable strips.
- **Texel density / texture budget / mip bleeding / gutter (padding) / edge dilation.**
- **Tonemapping / view transform (Standard vs AgX/ACES).**
- **LOD / emission rate scalability / mobile budget.**

---

## 10. Failure modes → patches (feed these to the enhancer)

| # | Failure mode (Blender → game) | Patch (what the enhanced spec must say) |
|---|---|---|
| 1 | Washed-out, pastel fire; colors differ in engine | "Render with **View Transform = Standard**, Look None, Exposure 0; no AgX/Filmic for game textures." |
| 2 | Glow becomes grey/dull after PNG export | "Emissive elements: render **on pure black, RGB, additive**; never straight-alpha PNG for semi-transparent glow." (§4.3) |
| 3 | Black halos/fringes around sprites in engine | "Dilate edge colors into transparent pixels; keep alpha 0; no black RGB under transparent areas." |
| 4 | Dark smoke/shadow magic invisible | "Darkening layers use **alpha blend** (Roblox LightEmission 0); additive only for light." |
| 5 | Effect cut off by a visible square edge | "Ortho camera framed with ≥10% margin; nothing touches frame border on any frame; 2–8 px gutters." |
| 6 | Frames bleed into neighbours at distance | "Power-of-two sheet, gutters between frames; test at lowest mip." |
| 7 | Flipbook plays in wrong order | "Frame 0 top-left, row-major left→right, top→bottom; flip Blender's bottom-up pixel rows." |
| 8 | Visible pop at loop point | "Loop via periodic time (circular noise W) or crossfade last N/4 frames into first; or PingPong mode." |
| 9 | Smoke never fades inside the clip | "Enable Dissolve (`use_dissolve_smoke`), dissolve speed ≈ clip length; end frame fully transparent/black." |
| 10 | Sim looks the same/empty: stale cache | "Free cache, set cache_frame_start/end to scene range, save .blend before bake, verify file count." |
| 11 | Emitter moving fast leaves puffs/gaps | "Raise flow `subframes` (3–10) and domain CFL steps." |
| 12 | Sim too blobby / too noisy | "Low base resolution + Noise upres for detail; vorticity 0.05–0.3." |
| 13 | Linear, boring timing | "Three-stage curve: short anticipation, peak within first 25% of life, ease-out dissipation." |
| 14 | Effect unreadable at gameplay size | "Test at final on-screen size (e.g. 64–128 px); one clear silhouette; primary vs secondary elements." |
| 15 | Muddy colors, too many hues | "One dominant hue + small complementary accent; avoid 0% and 100% value in body; white only at impact core." |
| 16 | Baked-in bloom doubles in engine | "No compositor bloom/glare in game textures; soft falloff in shape only." |
| 17 | Texture too big / memory | "Max 1024² (Roblox); 128–256 px frames; reuse textures; grayscale + tint in engine." |
| 18 | Too many frames for a short effect | "Frames = duration × fps actually seen; Roblox FlipbookFramerate ≤ 30; OneShot for single-play." |
| 19 | Over-bright additive stacks to white | "Keep texture peak < 0.9; control intensity in engine Brightness; limit particle count/overdraw." |
| 20 | Lingering, cluttering effect | "Keep it short; dissipation short and low-contrast; no long-lived large transparent quads." |
| 21 | Masks/normal maps look wrong | "Save masks/normals/vectors as **Non-Color** (interop_id 'data'), 8-bit lossless." |
| 22 | Headless EEVEE crash / blank frames | "Probe GPU; fall back to Cycles CPU; `--python-exit-code 1`." |
| 23 | Script breaks across Blender versions | "Version-gate: EEVEE id, compositor tree API, GN modifier inputs, media_type before file_format." |
| 24 | Duplicate objects/materials on retry (`.001`) | "Idempotent get-or-create with `RGVFX_` prefix; rebuild node trees in place." |
| 25 | Attribute missing in sim-zone output | "Store custom attributes explicitly in the Simulation state." |
| 26 | Lightning looks like noodles | "Step-change shape every 2–3 frames, jagged noise, branching, 1–3 frame white flash, additive." |
| 27 | Slash has no direction | "Brightest, sharpest leading edge; tapering, darker, low-frequency tail; directional motion blur/streaks." |
| 28 | Volumetric fire noisy in EEVEE | "Lower `volumetric_tile_size` (2–4), more `volumetric_samples`, tight custom volume range; or Cycles." |
| 29 | Blended EEVEE layers sort wrongly | "Per-object sorting only: separate layers into objects, or disable Transparency Overlap." |
| 30 | Old file looks different after upgrade | "Re-check Voronoi (5.0 pattern change), Glare Fog Glow/Bloom (revamped), re-bake GN bakes." |

---

## 11. Sources (primary first)
- Blender release notes 4.0–5.3: https://developer.blender.org/docs/release_notes/
- Blender manual (5.3): fluid domain/flow/noise/cache, simulation zone, bake node, Glare node, EEVEE materials & volumes, passes, color management, command line — URLs inline above.
- Blender Python API (current = 5.3): FluidDomainSettings, FluidFlowSettings, bpy.ops.fluid, bpy.ops.object, SceneEEVEE, ImageFormatSettings, NodesModifier, Material, Scene, SceneCompositorEffect — URLs inline.
- Roblox Creator Docs & DevForum: particle emitters, ParticleFlipbookLayout/Mode, Beam, Trail, texture specifications, flipbook release, custom layouts beta, black-outline thread.
- Unity URP Particles Unlit; Unity Texture Sheet Animation module; Unreal SubUV/Niagara forums.
- Design: League of Legends VFX style guide (via VFX Apprentice summary + original PDF), 80.lv "VFX Staples: Shape, Color and Motion", RealTimeVFX motion-vector thread.
- Secondary/caveated: iRender headless-EEVEE guide (2026), devtalk Mantaflow thread, extensions.blender.org listings.
