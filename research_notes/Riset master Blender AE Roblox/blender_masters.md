# Blender masters: stylized game-VFX textures, flipbooks and VFX meshes (as of 2026-12-19)

Scope: what named Blender artists and official Blender sources do that can be turned into bpy shader-node or mesh code. This file deliberately does **not** repeat `../Riset mastering VFX Blender After Effects/blender_mesh_vfx.md`, `blender_textures_flipbooks.md` or the 23 recipes already in `rgvfx_bl.py`; it adds (a) attributable written sources that the earlier notes lacked, (b) a mesh kit that was actually run and exported, (c) measured checks of the "quality details" experts insist on, and (d) Blender 4.2–5.3 facts confirmed against `bpy 5.3.1`.

Markers: **[RUN]** = executed here with `bpy 5.3.1` (Cycles CPU, background) and the observation is stated; **[SNIPPET]** = known only from a search-result summary, page not read; **[SYN]** = my synthesis, not a quote.

Files next to this note (`blender_masters_assets/`):
- `mesh_kit_verified.py` — the kit (direct vertex/UV arrays, no modifiers) + measurement + FBX export.
- `kit_report.json` — its measured output.
- `node_probe_verified.py` / `node_probe_report.json` — node-availability probe and three measurement renders.

**Honest headline:** the node graphs of the video-based teachers (Gabriel Aguiar, Kristof Dedene, Lightning Boy Studio, CGMatter/Default Cube, Pierrick Picaut, Polygon Runway, Ducky 3D, CG Boost, Erindale, Cartesian Caramel) could **not** be extracted. Their technique lives in videos and paid .blend files; YouTube watch pages returned HTTP 429 from this environment, a probe of third-party transcript mirrors was blocked by the session's permission system (not retried), and every article about them that could be read (80.lv, BlenderNation, Gumroad, itch.io) describes the result but not the nodes. What is attributable is listed below; everything else is in *Gaps*, not invented.

---

## 1. What concrete node setups do the named teachers use (fire/smoke, trails, slashes, shockwaves, lightning, erosion, toon ramps, polar tricks, looping, tiling)?

### Takeaway
Only a handful of setups are documented in text precisely enough to implement: Maxime Garcia's toon-ramp chain, Celestialmaze's 10-node flame (time drivers `frame/30`, `frame/150` on a vector Subtract), eeeeelord's pixel fire (4D noise → Mapping → gradients → ColorRamp, pixelated by a Voronoi *Position* output), the "power-stretch the coordinate so the flame top moves faster" trick from Simon Thommes' course thread, and two Roblox-community slash recipes. For the big video names, only the existence and scope of their material is confirmable.

### Cited Findings
**Toon ramp / cel shading**
- Maxime Garcia's written NPR breakdown (EEVEE): Diffuse BSDF with white albedo → **Shader to RGB** → **Separate HSV, use Value only** → **ColorRamp set to Constant** for hard bands → multiply by surface colour. Band softness is a *second* ColorRamp set to Linear, blended with the constant one through a Mix node driven by a "smoothness" parameter. Light falloff is a Map Range mapping `[0, b]→[0, 1]`. Outline alternative: Fresnel → ColorRamp threshold, or inverted hull. Rim: normal·view dot product via Vector Math, normal transformed to view space, sharpened by ColorRamps — [Maxime Garcia, "Making a NPR Shader in Blender"](https://typhomnt.github.io/post/blender_npr)
- Another written tutorial gives the same core chain "(Principled BSDF)→(Shader to RGB)→(ColorRamp)→(Material Output)" with the ramp on Constant, and suggests a Map Range with Stepped Linear between the two to move the cutoff — **[SNIPPET]** [TehMerow, "Toon Shading with Eevee"](https://github.com/TehMerow/Tutorials/wiki/Toon-Shading-with-Eevee), [gskinner blog, "Shader to RGB Node"](https://blog.gskinner.com/archives/2020/05/shader-rgb-node.html)
- Lightning Boy Studio: the Lightning Boy Shader 2.1 is "a layer-based system that allows you to create any kind of NPR style in Blender", built with Kolupsy for their series *Dinomancers*; layers behave "like sheets of acetate stacked on top of each other"; current 2.1.4 targets Blender 3.4 and "is not compatible with Blender 3.5 and upwards" — **[SNIPPET]** [Gumroad listing](https://lightningboystudio.gumroad.com/l/aYbiH). The page itself returned only its title ("Lightning Boy Shader 2.1 - Make Any NPR Style (Blender 3.4 / EEVEE)") when fetched, so no node-level detail is confirmed.
- Shader to RGB is EEVEE-only; in 5.1 it gained transparency evaluation ("Added transparency evaluation for Shader To RGB node") — [Blender 5.1 EEVEE release notes](https://developer.blender.org/docs/release_notes/5.1/eevee/). **[RUN]** `ShaderNodeShaderToRGB` exists in 5.3.1 with outputs `Color`, `Alpha`.

**Stylized fire**
- Celestialmaze (@cmzw_), "Simple flame effect in 50s with 10 nodes": animation comes from a vector **Subtract** node whose inputs are driven — "The driver values are frame/30 & frame/150 for the y and z on the subtract node (30 fps)"; pixelated variant = add a **Vector Math ▸ Snap** right after the input vector; "The only other setting is the bloom parameters" — [BlenderNation, 2022-06-24](https://www.blendernation.com/2022/06/24/creating-a-flame-effect-using-shader-nodes/). (The full graph is only a screenshot; the other 9 nodes are not listed in text.)
- eeeeelord, procedural pixelated fire: one **4D Noise Texture** through a **Mapping** node, shaped by **multiple gradients**, refined by a **ColorRamp**; pixelation by a **Voronoi** texture placed between Texture Coordinate and Mapping, with Randomness lowered, using "the position socket and not the color or distance sockets" — [80.lv](https://80.lv/articles/procedural-pixelated-fire-shader-set-up-with-blender)
- Simon Thommes' *Procedural Shading: Fundamentals and Beyond* (Blender Studio, CC-BY example files) has an "Animated volumetric fire" lesson; in its comment thread users work through *why raising the 0–1 coordinate to a power stretches the animation*: with `y = x²`, the step 0→0.1 covers 0.01 but 0.9→1 covers 0.19, "so top of fire animation is faster than bottom" — [Blender Studio lesson page](https://studio.blender.org/training/procedural-shading/5f52635f6a8a7b3ac5015582/). Simon's own remark there: timing differences come from "the time mapping in the nodes itself… make sure the same values are used for the math in there", i.e. time is an explicit math mapping, not keyframes.
- Simon Thommes on method: "For shading specifically, I am always trying to keep my workflow as procedural as possible… it does give me the power to change parameters on the fly", and he automates with Python ("working on Sprite Fright I'm really seeing the potential of Blender's Python API") — [Blender Studio blog, 2021-04-06](https://studio.blender.org/blog/one-thing-ive-learned-from-sprite-fright-shading-edition/)
- Blender Studio *Charge* production logs: Simon Thommes "worked on FX assets for fire and explosions using geometry nodes", later "revisited the explosion fx to investigate how we can best integrate smoke clouds", and "worked on the muzzle flash fx" — [log 203](https://studio.blender.org/projects/charge/production-log/203/), [log 204](https://studio.blender.org/projects/charge/production-log/204/), [log 209](https://studio.blender.org/films/charge/production-log/209). No node detail is given in the logs.
- *Wing It!* has FX asset files named "Smoke Plumes", "Engine Fire", "Speed Lines", "Smoke Trails", plus a "2D Smoke Simulation Setup", all behind the Blender Studio subscription — **[SNIPPET]** [Wing It! project page](https://studio.blender.org/projects/wing-it/3be5a9b950d606/)
- Kristof Dedene: an anime-style procedural fire tutorial using Akira's fire as reference, "using only procedural methods in Blender's Shader Editor"; his Gumroad file is "a procedural shader for Anime style Fire in Blender. Included are 5 presets." — **[SNIPPET]** [Gumroad](https://kdedene.gumroad.com/l/MYBVD), [lesterbanks](https://lesterbanks.com/?p=60469) (403 when fetched)
- A general (unattributed, no numbers) write-up lists the same pattern: Gradient Texture → ColorRamp on object coordinates, three colour zones (dark red/orange outside, yellow middle, near-white core), Constant interpolation for anime bands, large-scale noise for motion + small-scale for flicker, Mapping scroll upward, Emission mixed with Transparent, loop lengths 2–6 s — [yelzkizi.org](https://yelzkizi.org/stylized-fire-in-blender-cartoon-flames/). Weak source (aggregator, no named artist); included only because it agrees with the attributable items.

**Slash textures (Blender → Roblox)**
- PotatoFortniteLOL's Blender-only animated slash: "Create a mesh with simple deform to make the circular shape of a slash. Add shaders with voronoi texture and gradient texture. **Animate markers position in color ramps** connected to each texture. Render every frame with png output format and background being completely black… padding size 0… set the flipbook to 4x4. Make the flipbook oneshot type." — [DevForum, 2022-05-16](https://devforum.roblox.com/t/how-to-make-animated-slash-effects-with-only-blender/1794034)
- ImaginePowerq's crescent slash: mesh = "a squashed sphere"; texture = a few straight lines of varying "thickness, opacity/transparency, and maybe even color", edges erased, then GIMP **Filters ▸ Distorts ▸ Polar Coordinates**; UV = one face per side of the squashed sphere matched to the texture; in Studio use **two `Texture` objects** inside the mesh rather than `TextureId` so the mesh itself can be transparent — [DevForum, 2021-03-16](https://devforum.roblox.com/t/crecent-sword-slash-effect/1113871). In the same thread Maxx_J: "beams lose their curvature on lower graphic levels. it is not a good substitute".

**Lightning / explosion / slices (Geometry Nodes)**
- Cartesian Caramel (Bbbn192): stylized lightning as "a fully simulated version of the effect" in Blender 4.1 Simulation Nodes; "Geometry Nodes-powered claw slices that leave actual marks on the surface"; the Blender 5.0 release notes credit the shader repeat-zone demo "Fractal with new repeat zone. File by Cartesian Caramel." — [80.lv lightning](https://80.lv/articles/stylized-lightning-simulation-with-blender-s-geometry-nodes), [80.lv claw slices](https://80.lv/articles/creating-procedural-claw-slices-with-blender-s-geometry-nodes/), [Blender 5.0 rendering notes](https://developer.blender.org/docs/release_notes/5.0/rendering/). Algorithm not described in text.
- Hiroshi Kanazawa: anime-inspired "2D-style 3D explosion generator" in Geometry Nodes, placed "by tracing it with a pen", lighter than his earlier modifier version — [80.lv](https://80.lv/articles/2d-style-3d-explosion-created-in-blender-with-geometry-nodes)
- Simon3D: procedural anime explosion smoke "from Geometry nodes setup through material creation and finishing with some modifiers" — [BlenderNation](https://www.blendernation.com/2022/04/10/anime-explosion-smoke/)

**Looping**
- Gurlaldeep's "ultimate guide to seamless looping animations in Blender 4.2" covers "noise modifiers, Ocean modifiers, procedural noise, cloth simulations, particle simulations" — [BlenderNation, 2024-08-08](https://www.blendernation.com/2024/08/08/the-ultimate-guide-to-seamless-looping-animations-in-blender-4-2/) (page gives scope only, no formulas).
- The 4D-circle method in plain words: "to make smoothly looping 2D noise using 4D noise, you use two of the dimensions for your rendering and the other two to loop in a 'circle'" (cos/sin of time·τ) — **[SNIPPET]** [bit-101, "Looping noise"](https://bit-101.com/blog/posts/2025-09-28/looping-noise)
- **[RUN]** Verified in 5.3.1: Noise Texture 4D, XY = object coords, `Z = R·cos(2π·phase)`, `W = R·sin(2π·phase)`, R = 0.5, scale 4. Frame 0 vs frame N: max pixel difference **5.96e-08** (exact loop). Control with linear `W = phase`: mean difference **0.081** between first and wrap frame (visible pop). One step of 1/16 phase changes the image by mean 0.087, half a period by 0.079 — i.e. with R = 0.5 at scale 4 a 16-frame loop already decorrelates per frame; lower R (or scale) for calmer motion.

### Inferences
- **[SYN]** The documented fire recipes all reduce to one sentence that is directly codable: *coordinate → (optional snap/pixelate) → subtract a time vector with two different rates on two axes → noise → multiply/add a vertical gradient → ColorRamp (Constant)*. Celestialmaze's two rates (`frame/30`, `frame/150`, ratio 5:1) are the only published numbers; using two axes at different speeds is what stops the flame from reading as a plain scroll.
- **[SYN]** "Animate the ColorRamp stop positions" (PotatoFortniteLOL) is the Blender-native form of threshold erosion: the gradient and the Voronoi stay static while the cut level moves. In `rgvfx_bl.py` terms it is `smooth(th, th+soft, field)` with `th` driven by `t` — already the library's pattern, so the community method confirms the approach rather than adding a node.
- **[SYN]** The power-stretch trick from the Thommes course thread is a one-node quality gain for every vertical/axial effect: remap the flow coordinate `v' = v^p` (p≈2) *before* adding the time offset, so features accelerate toward the tip. Applies to `_i_toon_fire`, `_i_trail_fire`, tornado and beam textures.
- **[SYN]** ImaginePowerq's "draw straight streaks, then Polar Coordinates" equals the library's `_polar()` approach (author in strip space, wrap by atan2); it confirms that slash/ring textures should be designed as a **straight strip first** (U = along the swing), which also yields the tiling/strip variant for meshes for free.

### Gaps
- No node graph, parameter or transcript could be obtained for: Gabriel Aguiar Prod, Kristof Dedene, Lightning Boy Studio (user guide not reachable), CGMatter/Default Cube, Pierrick Picaut (his Grease Pencil 2D-VFX post is by "Pierrick… blender foundation certified trainer", page has scope only — [BlenderNation](https://www.blendernation.com/2023/02/18/creating-2d-vfx-with-grease-pencil/)), Polygon Runway, Ducky 3D, CG Boost, Erindale. Nothing in this file should be presented as "Gabriel Aguiar's method" etc.
- Blender Studio *Sprite Fright* / *Wing It!* / *Charge* FX files are subscription assets; only titles and one-line log entries are public.
- Shockwave, dissolve and energy-trail node setups from a named Blender teacher: none found in text. The existing library recipes remain unsourced syntheses for those.

---

## 2. Which quality-raising details do experts insist on, and do they measurably matter?

### Takeaway
The attributable list is short (constant-interpolation ramps, a second linear ramp for softness, two time rates, power-stretched coordinates, shape gradients multiplied into noise, snap for pixel styles), but three of the commonly repeated claims were measured here and hold: circular 4D time gives an exact loop, a ~1.5-pixel smoothstep is what anti-aliases a hard cel edge when samples are low, and coordinate warping changes the outline rather than the fill.

### Cited Findings
- Hard bands: ColorRamp **Constant**; softness as a *blend between a Constant and a Linear ramp* rather than by moving stops — [Maxime Garcia](https://typhomnt.github.io/post/blender_npr)
- Use only the **Value** channel of the lit result before the ramp, then re-apply colour by multiplication — [Maxime Garcia](https://typhomnt.github.io/post/blender_npr)
- Two different animation rates on two axes of the noise offset (`frame/30`, `frame/150`) — [Celestialmaze via BlenderNation](https://www.blendernation.com/2022/06/24/creating-a-flame-effect-using-shader-nodes/)
- Shape comes from gradients combined with a single noise, then one ColorRamp — [eeeeelord via 80.lv](https://80.lv/articles/procedural-pixelated-fire-shader-set-up-with-blender)
- Pixel/retro look: quantise the *coordinate* (Vector Snap, or Voronoi Position with low randomness), not the output colour — [BlenderNation](https://www.blendernation.com/2022/06/24/creating-a-flame-effect-using-shader-nodes/), [80.lv](https://80.lv/articles/procedural-pixelated-fire-shader-set-up-with-blender)
- Non-linear coordinate (`x^2`) so the far end of the shape moves faster — [Blender Studio course thread](https://studio.blender.org/training/procedural-shading/5f52635f6a8a7b3ac5015582/)
- Slash streaks: vary "line thickness, opacity/transparency, and maybe even color", erase the edges — [ImaginePowerq](https://devforum.roblox.com/t/crecent-sword-slash-effect/1113871)
- Slow smoke without a flipbook: "you can often just get away with two static images panning against one another" — [tharlevfx, realtimevfx](https://realtimevfx.com/t/smoke-spirte-sheet/10838)
- Official node facts: Noise Texture `Detail` accepts fractions ("a Detail of 2.5 results in a 50% blend between 2 and 3 octaves"); higher dimensions cost render time "so lower dimensions should be used unless higher dimensions are necessary" — [Blender manual, Noise Texture](https://docs.blender.org/manual/en/latest/render/shader_nodes/textures/noise.html). Gabor noise gives "random interleaved bands whose direction and width can be controlled" (Frequency scales only perpendicular to the direction; Anisotropy 1 = fully directional) — [Blender manual, Gabor Texture](https://docs.blender.org/manual/en/latest/render/shader_nodes/textures/gabor.html)

**Measured here [RUN]** (128×128, emission plane, orthographic, Standard view transform; script `node_probe_verified.py`)

| Check | Setup | Observation |
|---|---|---|
| Exact loop | 4D noise, (Z,W) on a circle of radius 0.5 | frame0 vs frameN max diff 5.96e-08; linear-W control mean diff 0.081 |
| Anti-aliased hard edge, 1 sample, pixel filter 0.01 | `LESS_THAN` step on a circle r=0.6 | 0 partially covered pixels, neighbour jump 1.0 (staircase) |
| same | Map Range **SMOOTHSTEP** over a band of **1.5 px** (`±0.75·2/res` in object units) | 300 partial pixels, max neighbour jump 0.846 |
| Anti-aliased hard edge, 16 samples, filter 1.5 | step | 378 partial pixels, jump 0.875 |
| same | smoothstep 1.5 px | 520 partial pixels, jump 0.693 |
| Domain warp | spherical gradient thresholded at 0.4, coordinate offset by `amp·(noise.rgb−0.5)`, noise scale 2 | area 4628 → 4712 → 4657 px for amp 0 / 0.3 / 0.8 (≤2 % change); outline length 261 → 267 → 285 px (+9 %) |

### Inferences
- **[SYN]** Pixel-accurate widths: on the library's −1..1 plane one pixel is `2/res` object units. Express every edge softness and line thickness as `k_px · 2/res` (k≈1.5 for an AA edge, k = wanted line width) instead of constants like `0.02`/`0.04`; then a 256-px flipbook cell and a 1024-px single texture get the same *pixel* crispness. The measurement shows the 1.5-px smoothstep still helps even at 16 samples (max jump 0.875 → 0.693), so it should stay on in final renders, not only in previews.
- **[SYN]** Warping the *coordinate* keeps the silhouette's area almost constant while lengthening its outline — which is why experts warp before sampling: the mask keeps its readable mass and only the edge gets character. Warping amplitude 0.3–0.8 (in units of the shape radius) is the measured useful range at noise scale 2; larger breaks the shape apart.
- **[SYN]** Checklist to enforce in the enhance-prompt/spec layer, each traceable to an item above: (1) constant ramp + separate softness control; (2) two noise scales and two time rates; (3) shape gradient × noise before the threshold; (4) power-stretched flow coordinate; (5) asymmetric shape (fat head, long tail); (6) secondary core shape = same field, higher threshold; (7) erosion threshold driven by the along-flow gradient so it dies from the tail; (8) widths in pixels.
- **[SYN]** Items (5)–(7) are standard real-time VFX teaching but no *Blender-specific named* written source for them was found in this pass; they are supported by the earlier notes' Cyanilux/realtimevfx citations, not by new ones.

### Gaps
- No published numbers from the video teachers for band counts, core/outer ratios or line thickness.
- The warp measurement used one noise scale and one shape; it shows direction and rough magnitude, not a tuned optimum.

---

## 3. How do experts construct VFX meshes, and does a script-built kit hold up? (build-and-verify)

### Takeaway
Written expert practice is consistent: build the ribbon straight, UV it while straight, then bend it (Array + Curve modifier with the Curve modifier temporarily disabled; or curve + bevel object, whose UVs are lost on conversion). Building the bent shape directly from a (u,v) grid in Python gives the same result with no UV repair. The seven-shape kit was built, measured and FBX-exported in `bpy 5.3.1` background mode; every shape has UVs exactly in 0–1 and re-imports with identical vertex counts, triangulated, scale 1 and vertex alpha intact.

### Cited Findings
- Ribbon mesh in Blender, the problem: curve for the path + a second curve (a line or an "X") as **bevel object** → convert to mesh → taper the end by hand; "converting from curve to mesh means losing the curve controls and having to manually place the UVs, which are tricky to evenly space out" — [Dave_Lindb, realtimevfx 2023-04-24](https://realtimevfx.com/t/ribbon-style-mesh-question-blender/22990)
- The fix given there: "add plane, use modify 'array', modify 'curve'… when you get the good looking result **disable the curve modify (monitor icon) then you can start mapping the UVs**" (UV on the straight strip, re-enable the bend) — [Rasto, same thread](https://realtimevfx.com/t/ribbon-style-mesh-question-blender/22990)
- Paulina (real-time VFX artist), "5 Blender tips for real-time VFX artists" (Dec 2025): (1) **Mio3 UV** add-on — "navigate to the side bar in the UV window, click *Gridify* and *Normalize*" to get an even 0–1 grid; (2) trails/swooshes: "import the character animation, add a curve, match it to the character movement, 'extrude' and convert it to a mesh" (curve Data ▸ Geometry ▸ Depth; *Extra Curve Objects* extension for more shapes); (3) **QRemeshify** (by Ksami) to decimate to quads; (4) **Cell Fracture** (Object ▸ Quick Effects) for debris; (5) Array modifier + the paid *Fit Curve* tool so the mesh stays live on the curve — [paulinavfx.com](https://paulinavfx.com/5-blender-tips-for-real-time-vfx-artists/), announced on [realtimevfx](https://realtimevfx.com/t/5-blender-tips-for-real-time-vfx-artists/30123). In the thread raytheonly adds: with bevel type *Object* "another curve can be used as profile", and Hovl points to **UV Squares** as an equivalent of Gridify.
- Roblox community slash meshes: "a mesh with simple deform to make the circular shape of a slash" ([PotatoFortniteLOL](https://devforum.roblox.com/t/how-to-make-animated-slash-effects-with-only-blender/1794034)); "a squashed sphere… the texture will wrap around" with one UV face per side ([ImaginePowerq](https://devforum.roblox.com/t/crecent-sword-slash-effect/1113871)).
- Gabriel Aguiar's published packs confirm the asset *types* he ships, not how they are modelled: "Unique Sword Slashes Vol.1" = 20 stylized slashes (Water, Fire, Ice, Earth, Ink, Void, Galaxy, Electricity, Poison, Blood, Nature…), contents "textures and shaders" plus a colour-controller script, "fully optimized and work on any platform" — [itch.io](https://gabrielaguiarprod.itch.io/unique-sword-slashes-vol1). His Unity course lists "Blender knowledge: Basic" as a prerequisite — **[SNIPPET]** [course listing](https://market.tutorialspoint.com/course/visual-effects-for-games-in-unity-beginner-to-intermediate/index.asp).
- Official FBX exporter options used below (enum meanings) — [bpy.ops.export_scene](https://docs.blender.org/api/current/bpy.ops.export_scene.html); Roblox asks for Apply Scalings = FBX Unit Scale — [Roblox export requirements](https://create.roblox.com/docs/art/modeling/export-requirements) (both already cited in the earlier notes; repeated only because the call was now run).

**Mesh kit — measured [RUN]** (`mesh_kit_verified.py`, `bpy 5.3.1`, `bpy.app.background == True`, factory-empty scene; one mesh per FBX)

| Shape (function) | Defaults | Grid nu×nv | Verts | Tris | U range | V range | U means | Boundary edges | Degenerate faces | FBX bytes |
|---|---|---|---|---|---|---|---|---|---|---|
| (a) crescent slash `slash_arc` | sweep 160°, R 3, width 1, cup 0.25, asym 0.35 | 24×2 | 75 | 96 | 0–1 | 0–1 | along the swing (0 tail → 1 tip) | 52 | 0 | 15,276 |
| (b) ring `ring` | r 0.6–1.0 | 32×1 | 66 | 64 | 0–1 | 0–1 | around the ring | 66 | 0 | 13,292 |
| (b′) ring, radial flow `ring(radial_u=True)` | same | 32×1 | 66 | 64 | 0–1 | 0–1 | inner → outer (expanding wave) | 66 | 0 | 13,292 |
| (c) dome `dome` | R 1, latitude 0–90° | 24×6 | 175 | 288 | 0–1 | 0–1 | base → top | 60 | 0 | 18,476 |
| (d) spike `spike` | R 0.35, H 2, power 1.4 | 8×3 | 36 | 48 | 0–1 | 0–1 | base → tip | 22 | 0 | 13,116 |
| (e) tornado `tornado` | r 0.25→1.2, H 3, twist 0.25 turn, UV shear 1.0 | 24×8 | 225 | 384 | 0–1 | 0–1 | around (sheared by V) | 64 | 0 | 20,796 |
| (f) helix ribbon `helix_ribbon` | 2 turns, r 0.9→0.5, H 2.5, width 0.35 | 32×1 | 66 | 64 | 0–1 | 0–1 | along the helix | 66 | 0 | 14,412 |
| (g) shard `shard` | 4 sides, L 1, seed 1, flat shaded | — | 24 | 8 | 0–1 | 0–1 | around the belt | 24 | 0 | 12,524 |

Bounding boxes confirm pivots: slash pivot at the arc centre (bbox y 0.52…3.0, x ±2.954); ring/dome/spike/tornado/helix start at z = 0 with the axis through the origin; shard recentred on its centroid.

Exact FBX call that returned `{'FINISHED'}` for all eight files in 5.3.1:

```python
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(
    filepath=path, use_selection=True, object_types={"MESH"},
    use_mesh_modifiers=True, mesh_smooth_type="OFF", use_triangles=True,
    colors_type="SRGB", prioritize_active_color=True,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
    axis_forward="-Z", axis_up="Y", bake_space_transform=False,
    add_leaf_bones=False, bake_anim=False, path_mode="AUTO", embed_textures=False)
```

Round-trip **[RUN]**: each FBX was re-imported with both `bpy.ops.wm.fbx_import` (the C++ importer) and `bpy.ops.import_scene.fbx` (Python importer). Both gave: same vertex counts as exported (seam vertices not merged), all polygons triangles, UV min/max exactly 0 and 1, colour attribute `Col` (`BYTE_COLOR`, `CORNER`) present, the slash/helix tip alpha ramp preserved (values 0.0 / 0.35 / 0.69 / 1.0 on the slash), object scale (1,1,1), rotation 0, and world-space bounding boxes identical to the source (e.g. tornado ±1.2, 0…3).

Operators present in the pip module **[RUN]**: `export_scene.fbx`, `export_scene.gltf`, `wm.obj_export`, `wm.fbx_import`, `import_scene.fbx`, `wm.stl_export`, `wm.ply_export`, `wm.usd_export` — **none missing**. No `bpy.ops.mesh.*`/`object.modifier_apply` calls are needed by the kit, so it does not depend on a UI context.

### Inferences
- **[SYN]** The kit's construction rule replaces the experts' manual "UV while straight, then bend": positions are a function of (u,v) and UVs are (u,v) itself, so the strip is straight in UV space by construction. Design decisions that came out of the run and should be kept:
  - Closed shapes keep **duplicate seam vertices** (ring 33×2 = 66 verts) so U reaches exactly 1.0 without a wrap-around quad; the FBX round trip keeps them separate.
  - Tornado: UV shear is applied as `U = (u + shear·v)/(1 + shear)` so the sheared strip still fits 0–1 (texture must tile in U). A small geometric twist (0.25 turn) is added on top; the spiral read comes mainly from the UV shear, as the earlier-cited tutorials advise.
  - Slash: asymmetric taper (`sin(π·u^k)^0.6`, widest point at u≈0.675 for asym 0.35), outer edge held on the radius so the silhouette's leading edge is a clean arc, inner edge cupped upward (`cup·width`) so it reads from a low camera, and vertex-alpha fade over the outer 12 % at both ends.
  - Two ring variants are needed because "flow" differs by use: around (spinning energy ring) vs. outward (shockwave); the same applies to dome/spike (`flow_up`).
  - Shard uses unique vertices per face (24 verts for 8 tris) to get flat shading without custom normals.
- **[SYN]** Triangle budgets that fall out (48–384 tris per piece) sit in the range the earlier notes cited for mobile-capable effects; none approaches Roblox's 20,000-triangle cap.
- **[SYN]** Lightning, crack and debris *meshes* still have no attributable modelling source; for debris the attributable expert route is Cell Fracture (Paulina), which is an operator-based add-on and was **not** run here — the seeded bipyramid shard is the script-safe substitute.

### Gaps
- Not tested in Roblox Studio: actual stud size after import, whether vertex alpha is honoured, double-sided rendering. `axis_forward='-Z', axis_up='Y'` are Blender's defaults, verified only for a Blender→Blender round trip.
- No named expert source gives segment counts for slash/tornado/ring meshes; the counts above are the kit's own defaults.
- `Cell Fracture`, `Mio3 UV`, `QRemeshify`, `UV Squares`, `Fit Curve` were not installed or run.

---

## 4. Flipbook practice from Blender users who author for game engines

### Takeaway
The written practice is modest but concrete: 4×4 one-shot for simple stylized slashes, 8×8 at ~15 fps for simulated explosions, render at the final square cell size, never let the packer auto-crop frames, and power-of-two sheets. Additive-on-black is the community default on Roblox; nobody in the readable sources documents a Blender motion-vector workflow in text.

### Cited Findings
- Stylized slash flipbook: PNG frames on a **completely black background**, packed with padding 0, black removed afterwards in an image editor, Roblox flipbook **4×4**, mode **OneShot** — [PotatoFortniteLOL](https://devforum.roblox.com/t/how-to-make-animated-slash-effects-with-only-blender/1794034)
- Simulated explosion flipbook (aehser, 2024): rendered in **Cycles with transparent background**; cropped to **512×512** per frame; "an 8x8 sprite sheet at about 15 fps ended up working"; packed with the Photoshop Spritesheet Generator script; advice: "It's probably a good idea to render the scene itself with the final resolution and aspect ratio in mind" (not doing so caused artifacts); pitfall: Photoshop's contact-sheet tool "cut those pixels out and resize the non-transparent pixels to fit the frame", making the explosion start large and shrink — [DevForum](https://devforum.roblox.com/t/2-free-realistic-flipbook-particle-explosions/3035597)
- Sheet layout freedom: "as long as you keep the texture power of 2, you can add as many subUV's into it as you want… 2x2… or even go 4x1"; packer used: GlueIT — [Luos_83, realtimevfx](https://realtimevfx.com/t/how-do-you-make-your-own-subuv-texture/11147)
- Frames vs. resolution: "Add more frames, if you need smooth animation, but resolution of frames will be lower… Some techniques (like motion vectors) can add smoothness… if you have little number of frames, but add new texture" — [ChivaTateo, same thread](https://realtimevfx.com/t/how-do-you-make-your-own-subuv-texture/11147)
- A 2025 Blender tutorial exists that covers "simulate, render, make motion vectors and use it in a game engine" for an explosion flipbook, and a second on making looping flipbooks from video — [mammad, realtimevfx](https://realtimevfx.com/t/create-flipbook-textures-tutorial/28873), [looping flipbooks](https://realtimevfx.com/t/make-seamless-looping-flipbooks-tutorial/29109) (video-only; steps not retrieved).
- Stylized splashes: "people tend to hand draw them, or make a stylised shader and fake the splash with a masked dissolve" — [Jack_o, realtimevfx](https://realtimevfx.com/t/how-to-create-a-water-splash-flipbook/23750)
- Blender-side tooling that exists: *Sprite Sheet Generator* and *Sprite Sheet Maker* on extensions.blender.org, *Spritify*, *SpriteAtlasAddon*, *Sequenced Bake* (bakes material sequences to sprite sheets, in the approval queue), and the paid *VFX Export Studio* (flipbook sheets and other baked textures for Unity/Unreal, plus "a UV scroll mesh generator") — **[SNIPPET]** [search listing](https://extensions.blender.org/add-ons/sprite-sheet-generator/), [Spritify](https://www.github.com/DreadKnight/Spritify), [VFX Export Studio](https://superhivemarket.com/products/vfx-export-studio-realtime-vfx-textures) (product page returned 403)

### Inferences
- **[SYN]** The auto-crop pitfall is the one rule here that the project's packer must guarantee by construction: every frame is rendered on the same fixed canvas and placed uncropped (which `pack_sheet` already does by slicing equal cells). Worth stating in the brief so a later AE or Photoshop step does not re-introduce trimming.
- **[SYN]** "Render at final cell size" + the pixel-width rule from §2 belong together: cell resolution should be an input to the shader recipe, not only to the renderer.
- **[SYN]** Community evidence supports two defaults for Roblox: 4×4 one-shot for drawn/stylized shapes, 8×8 for simulated-looking motion at ~15 fps (≈4.3 s of unique frames; usually played faster).

### Gaps
- No readable source states a colour-management setting (Standard vs Filmic/AgX) for flipbook rendering from a named Blender VFX author. **[RUN]** only confirms that `scene.view_settings.view_transform = "Standard"` is accepted in 5.3.1; the recommendation to use Standard for data-like sprites remains the earlier notes' inference.
- Motion-vector flipbooks from Blender: workflow steps not retrieved (video only); Roblox has no motion-vector blending for ParticleEmitter flipbooks per the earlier notes, so priority is low.
- Add-on source code (how Spritify / Sprite Sheet Maker pack) was not read.

---

## 5. Blender 4.2–5.3 specifics that matter for these scripts

### Takeaway
Three renames can break scripts (`BLENDER_EEVEE_NEXT` in 4.2–4.5 → `BLENDER_EEVEE` again in 5.0; `blend_method` → `surface_render_method`; Geometry Nodes modifier inputs moved to `modifier.properties.inputs…` in 5.2), and several additions are directly useful for stylized VFX shaders: Gabor texture (4.3), shader Repeat zones / closures / bundles / Radial Tiling / Menu Switch (5.0), Raycast node (5.1). All node names below were instantiated in `bpy 5.3.1`.

### Cited Findings
- 4.2 EEVEE rewrite: "Material > Blend Mode was replaced by Material > Render Method. Blended corresponds to the former Alpha Blend"; Dithered = former Alpha Hashed; Alpha Clip must be rebuilt "by adding a Math node with mode Greater Than"; Bloom deprecated; Python: "EEVEE identifier has been changed to BLENDER_EEVEE_NEXT", `Material.blend_method => Material.surface_render_method`, `show_transparent_back` → `use_transparency_overlap` — [4.2 EEVEE](https://developer.blender.org/docs/release_notes/4.2/eevee/), [4.2 Python API](https://developer.blender.org/docs/release_notes/4.2/python_api/)
- 4.2: Khronos PBR Neutral view transform added — [4.2 rendering](https://developer.blender.org/docs/release_notes/4.2/rendering/). 4.2 I/O: exporters can be attached to **Collections** (re-export with one click; add-ons expose `bl_export_operator` and a `collection` string property; "See the FBX and glTF add-ons"); glTF gained "Option to export Vertex Color even if not use in material node tree" — [4.2 pipeline/I-O](https://developer.blender.org/docs/release_notes/4.2/pipeline_assets_io/), [4.2 Python API](https://developer.blender.org/docs/release_notes/4.2/python_api/)
- 4.2 Geometry Nodes: matrix socket type; Align Rotation to Vector replaces Align Euler to Vector; Repeat/Simulation/Bake socket lists moved to the properties panel — [4.2 geometry nodes](https://developer.blender.org/docs/release_notes/4.2/geometry_nodes/)
- 4.3: "A new **For Each Element** zone" (with the caveat that plain field evaluation is far faster for simple math); Bake node / Simulation zone bakes can be **packed into the .blend**; new Integer Math node — [4.3 geometry nodes](https://developer.blender.org/docs/release_notes/4.3/geometry_nodes/). "A new **Gabor Noise** texture node… random interleaved bands"; new Metallic BSDF — [4.3 rendering](https://developer.blender.org/docs/release_notes/4.3/rendering/)
- 4.5: new experimental C++ FBX **importer** (ufbx-based, "3x-15x faster", ASCII FBX supported); glTF "Add a new option to export Vertex Color of a given name"; Vector Math gains Power and Sign; default Bump/Displacement distances reduced to 1 mm / 1 cm — [4.5 pipeline/I-O](https://developer.blender.org/docs/release_notes/4.5/pipeline_assets_io/), [4.5 geometry nodes](https://developer.blender.org/docs/release_notes/4.5/geometry_nodes/), [4.5 rendering](https://developer.blender.org/docs/release_notes/4.5/rendering/)
- 5.0: "EEVEE's engine identifier was changed from BLENDER_EEVEE_NEXT to BLENDER_EEVEE"; many render passes renamed; deprecated combine/separate nodes and deprecated compositor nodes removed — [5.0 Python API](https://developer.blender.org/docs/release_notes/5.0/python_api/). Shaders: "repeat zones can be used to execute shader nodes multiple times"; closures and bundles in shader nodes (enabling "blended box mapping, tiling and texture bombing"); Menu Switch in shader nodes; "The new **Radial Tiling** node is a building block for creating shapes and tilings"; Voronoi several times faster with a new hash (pattern differs from earlier versions); Point Density texture removed — [5.0 rendering](https://developer.blender.org/docs/release_notes/5.0/rendering/). Geometry Nodes: bundles, closures, volume-grid/SDF nodes — [5.0 geometry nodes](https://developer.blender.org/docs/release_notes/5.0/geometry_nodes/)
- 5.1 (released 2026-03-17): shader **Raycast** node; Shader to RGB evaluates transparency; UV Unwrap node gets Minimum Stretch (SLIM); Pack UV Islands node gets a custom pack region — [5.1 EEVEE](https://developer.blender.org/docs/release_notes/5.1/eevee/), [5.1 geometry nodes](https://developer.blender.org/docs/release_notes/5.1/geometry_nodes/)
- 5.2 LTS (2026-07-14): "The API for accessing Geometry Nodes modifier properties has changed": old `modifier["identifier"] = 5.0` → `modifier.properties.inputs.identifier.value = 5.0` (`.type = "ATTRIBUTE"`, `.attribute_name = …`); socket identifiers of Compare and Random Value changed; evaluated GN meshes no longer inherit the original mesh name — [5.2 Python API](https://developer.blender.org/docs/release_notes/5.2/python_api/), [5.2 overview](https://developer.blender.org/docs/release_notes/5.2/)
- 5.3 (2026-11-10): Get Vector Component node "also supported in shader and compositor nodes"; Bake node path templates; Shadow Raycast; Vulkan default on Windows/Linux — [5.3 geometry nodes](https://developer.blender.org/docs/release_notes/5.3/geometry_nodes/), [5.3 EEVEE](https://developer.blender.org/docs/release_notes/5.3/eevee/)

**Confirmed in `bpy 5.3.1` [RUN]** (`node_probe_report.json`)
- Exist: `ShaderNodeRadialTiling` (inputs `Vector, Sides, Roundness`; outputs `Segment Coordinates, Segment ID, Segment Width, Segment Rotation`; has a `normalize` property, default False), `ShaderNodeTexGabor` (`Value, Phase, Intensity`; types 2D/3D), `ShaderNodeRaycast`, `ShaderNodeMix` (data types FLOAT/VECTOR/RGBA/ROTATION), `ShaderNodeShaderToRGB`, `ShaderNodeSeparateColor`, and in a **shader** tree `GeometryNodeRepeatInput/Output`, `NodeClosureInput`, `NodeEvaluateClosure`, `NodeCombineBundle`, `GeometryNodeMenuSwitch`.
- Legacy `ShaderNodeMixRGB` still instantiates (inputs `Factor, Color1, Color2`). Removed: `ShaderNodeTexMusgrave`, `ShaderNodeSeparateRGB`.
- Noise Texture: output named `Factor`; `noise_type` ∈ `MULTIFRACTAL, RIDGED_MULTIFRACTAL, HYBRID_MULTIFRACTAL, FBM, HETERO_TERRAIN`; `normalize` defaults True; inputs include `Offset`, `Gain`, `Distortion`.
- Map Range `interpolation_type` ∈ `LINEAR, STEPPED, SMOOTHSTEP, SMOOTHERSTEP`; ColorRamp interpolation ∈ `EASE, CARDINAL, LINEAR, B_SPLINE, CONSTANT`.
- Material still exposes both `blend_method` and `surface_render_method`, plus `use_transparency_overlap`.
- The Get Vector Component node could **not** be created under the two idnames tried (`ShaderNodeGetVectorComponent`, `NodeGetVectorComponent`) — its real idname is unknown to me; do not use it without checking.
- A Radial Tiling graph rendered on Cycles CPU without error; my test threshold was not meaningful (whole frame passed), so its output ranges are **not** characterised here.

### Inferences
- **[SYN]** Engine selection must be version-gated: `'BLENDER_EEVEE_NEXT'` for 4.2–4.5, `'BLENDER_EEVEE'` otherwise. The project renders with Cycles CPU headless anyway, which sidesteps this and the Shader-to-RGB (EEVEE-only) limitation — so toon ramps for flipbooks should keep being built as pure math on emission (as `rgvfx_bl.py` does), with Shader-to-RGB reserved for interactive Blender previews.
- **[SYN]** Candidates worth one experiment each in the recipe library: `RIDGED_MULTIFRACTAL` noise for lightning/cracks/energy veins (ridges without an `abs()` chain), Gabor (anisotropy 1) for directional streaks in slash and speed-line textures, Map Range `STEPPED` as a one-node posteriser, Radial Tiling for magic-circle polygons and star shapes, shader Repeat zone for iterated domain warping.
- **[SYN]** Any Geometry-Nodes-based mesh recipe must branch on `bpy.app.version >= (5, 2)` for modifier inputs; the direct-array kit in §3 avoids the issue completely, which is a second reason to prefer it.
- **[SYN]** Collection exporters (4.2+) are the expert-flagged way to re-export a kit repeatedly from the UI; for headless scripts the plain operator call in §3 is sufficient and verified.

### Gaps
- The 5.0 "nodes_physics" release-notes URL returns 404 (the section is named differently in 5.x); the Radial Tiling and Shader-to-RGB manual pages returned no body text here, so their parameters are from the probe, not the manual.
- Not verified: EEVEE behaviour (EEVEE aborts in this environment), Raycast usefulness for VFX, and whether 5.x Voronoi's new hashing changes the look of the library's existing Voronoi-based recipes relative to 4.x.

---

## Appendix: source-access log (for the report writer)
- Read in full or in substantial part: typhomnt.github.io NPR article; BlenderNation (Celestialmaze flame, Simon3D, Gurlaldeep, p2design posts — the last three only give scope); 80.lv (eeeeelord, Cartesian Caramel ×2, Hiroshi Kanazawa); Blender Studio blog + Charge logs 203/204/209 + procedural-shading lesson pages (public text and comments only); developer.blender.org release notes 4.2–5.3; docs.blender.org manual (Noise, Gabor, Raycast); realtimevfx threads 22990, 30123, 10838, 11147, 23750, 28873, 29109, 5265; DevForum threads 1794034, 1113871, 3035597; paulinavfx.com; itch.io (Gabriel Aguiar pack page).
- Blocked or empty: superhivemarket.com (403), lesterbanks.com (403), Lightning Boy Gumroad (title only), YouTube watch pages (429), transcript mirrors (not permitted in this session).
