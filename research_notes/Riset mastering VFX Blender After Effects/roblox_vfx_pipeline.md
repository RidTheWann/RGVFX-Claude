# Roblox-side VFX pipeline: engine techniques, APIs, limits and community tooling (as of 19 Dec 2026)

Scope note: this complements `docs/research/vfx-pipeline-standards.md` §8 (emitter property cheat-sheet, Beam/Trail basics, EmitCount/EmitDelay convention, Open Cloud basics) and `docs/research/mcp-servers-blender-ae-roblox.md`. Those points are not repeated; where this file corrects them it says so.

Source conventions: "Docs" = Roblox Creator Hub pages, all fetched 19 Dec 2026 with `last_updated: 2026-12-18` in their front matter. "Community" = DevForum posts by non-staff; treat as unverified practice. "Staff" = DevForum reply by a Roblox employee.

Corrections to the existing project research, found in primary docs:
1. Highlight limit is **255**, not 31.
2. Images **can** be published from Luau in Studio (including from MCP-run code) via `AssetService:CreatePlatformContentAsync` with an `EditableImage`. §8.6 item 4 of the existing doc marked this unverified.
3. Open Cloud accepts `assetType: "Image"` directly, which avoids the decal-to-image ID problem.
4. `Decal`/`Texture` now have `UVOffset`, `UVScale`, `Rotation` and emissive properties in the API, but their production status is contested (see Mesh VFX).

---

## 1. Mesh VFX: display, texture scrolling, fades, tint, glow, double-sided, sorting

### Takeaway
There is still no general "scroll the UVs of a MeshPart" property that is safe to rely on. The dependable routes are (a) `Beam.TextureSpeed` for ribbon-like shapes, (b) `Texture.OffsetStudsU/V` tweens, which are projected and not UV-mapped, (c) per-frame `EditableMesh:SetUV`, and (d) baking motion into the mesh and tweening Size/CFrame/Transparency. Unlit "energy" looks come from the ForceField material or emissive masks; there is no additive blend mode for meshes.

### Cited Findings

**Ways to put an image on a mesh**
- `MeshPart.TextureContent` / `TextureID` can be changed at runtime, while the mesh itself cannot: "the MeshContent property cannot be directly changed during runtime but the texture can". It accepts asset URIs or an `EditableImage` (`Content.fromObject(editableImage)`), which live-updates. — [MeshPart docs](https://create.roblox.com/docs/reference/engine/classes/MeshPart)
- A mesh can only be textured if it was UV-mapped in an external tool. — [MeshPart docs](https://create.roblox.com/docs/reference/engine/classes/MeshPart)
- `MeshPart.DoubleSided` (boolean) "determines whether to render both faces of polygons in the mesh", intended for card-like geometry. — [MeshPart docs](https://create.roblox.com/docs/reference/engine/classes/MeshPart)
- `SpecialMesh` with `MeshType = FileMesh` takes `FileMesh.TextureId` and exposes `DataModelMesh.Scale` and `DataModelMesh.Offset`; only the look changes, the part's collision stays the same. — [SpecialMesh docs](https://create.roblox.com/docs/reference/engine/classes/SpecialMesh)
- `SurfaceAppearance`: "most SurfaceAppearance properties cannot be modified by scripts, as the necessary pre-processing is usually too expensive during runtime". Members listed: `AlphaMode`, `Color`, `ColorMap(Content)`, `EmissiveMaskContent`, `EmissiveStrength`, `EmissiveTint`, `MetalnessMap(Content)`, `NormalMap(Content)`, `RoughnessMap(Content)`, `ResampleMode`, `TexturePackContent`. — [SurfaceAppearance docs](https://create.roblox.com/docs/reference/engine/classes/SurfaceAppearance)
- `Enum.AlphaMode`: `Overlay` (0), `Transparency` (1), `TintMask` (2), `Opaque` (3). — [AlphaMode enum](https://create.roblox.com/docs/reference/engine/enums/AlphaMode)
- With `AlphaMode = Transparency`: at `MeshPart.Transparency = 0` opaque texels render fully opaque (better with depth effects and occlusion); at `Transparency >= 0.02` "a different blending method is used that can better represent smooth transparency gradients and soft edges. This combination does not support all effects and occlusion may not be perfect." — [SurfaceAppearance docs](https://create.roblox.com/docs/reference/engine/classes/SurfaceAppearance)
- Emissive: a grayscale mask (black = none, white = full); "the emissive contribution gets added to total lighting contribution across the surface, and the sum gets multiplied by the albedo texture". `EmissiveStrength` is a multiplier and is clamped at the dynamic-range limit, so large values go white. `SurfaceAppearance.Color` tints the colour map. — [SurfaceAppearance docs](https://create.roblox.com/docs/reference/engine/classes/SurfaceAppearance)
- A SurfaceAppearance can be built from script: `AssetService:CreateSurfaceAppearanceAsync(content: Dictionary)`, with EditableImages as maps (the doc sample builds colour and emissive maps from `CreateEditableImage`). Direct assignment of map properties needs the Plugin capability. — [AssetService docs](https://create.roblox.com/docs/reference/engine/classes/AssetService)

**Texture scrolling options**
- `Texture` properties: `OffsetStudsU`, `OffsetStudsV`, `StudsPerTileU`, `StudsPerTileV`; inherited from Decal: `Color3`, `Transparency`, `ZIndex`, `ColorMapContent`/`Texture`, `ResampleMode`, plus `UVOffset`, `UVScale`, `Rotation`, `EmissiveMaskContent`, `EmissiveStrength`, `EmissiveTint`. — [Texture docs](https://create.roblox.com/docs/reference/engine/classes/Texture)
- Official guidance: "Using TweenService, you can tween texture properties like OffsetStudsU and StudsPerTileV to achieve animated surfaces"; the sample layers two fog textures tweened at different rates. — [Textures and decals guide](https://create.roblox.com/docs/parts/textures-decals)
- Community: a `Texture` on a mesh does follow the curved surface, but "developers have no control over how exactly Texture instances map their image onto a mesh"; the poster's understanding is that it is projected orthographically per triangle normal, so radial/outward pulses and wobble are not achievable this way. — [DevForum feature request, Feb 2024](https://devforum.roblox.com/t/scrollable-textures-for-meshparts/2820890)
- Community: Decals and Textures are "projected onto one of the face normals" and do not read MeshPart UVs (feature request, Sept 2022). — [DevForum](https://devforum.roblox.com/t/allow-decalstextures-to-read-meshpart-uv-maps/1978587)
- `Decal.UVOffset` (Vector2, added to every UV), `Decal.UVScale` (Vector2, multiplied), `Decal.Rotation` (degrees, clockwise) are documented with no beta flag. — [Decal docs](https://create.roblox.com/docs/reference/engine/classes/Decal)
- Staff (9 Mar 2026): "UV Scale and UV Offset on Decals are not released yet outside of the avatar makeup beta." The bug report it answers says non-default `UVScale` decals did not render in live clients; the reporter adds it affects Decals, not Textures. — [DevForum bug report](https://devforum.roblox.com/t/decal-uv-scale-displays-incorrectly-in-studio-broken-live-broken-by-packages/4492233)
- Staff (1 Sep 2026) on a performance report: with UVOffset/UVScale decals "the large part's surface render over and over again making 40 layers of overlaying and computing each pixel 40 times ... the engine still runs everywhere for the transparent texels. We recommend continuing to use the old method." The reporter measured about 40 such decals on one part dropping to 20 fps in the Player, with no drop in Studio. — [DevForum](https://devforum.roblox.com/t/decal-uvoffset-uvscale-causes-significant-performance-impact/4802916)
- Community (Apr 2026): UV-offset/scaled decals show colour artefacts across the whole surface at some angles and distances. — [DevForum](https://devforum.roblox.com/t/decal-uvoffset-uvscale-distance-issue/4583944)
- `Beam.TextureSpeed` = texture cycles per second (default 1, negative reverses); `Beam:SetTextureOffset(offset)` sets cycle progress 0–1 and can reset it. — [Beam docs](https://create.roblox.com/docs/reference/engine/classes/Beam)
- Community: lower-end devices automatically reduce a Beam's `Segments`, and a Beam laid on a surface Z-fights unless offset. — [DevForum](https://devforum.roblox.com/t/scrollable-textures-for-meshparts/2820890)
- EditableMesh UV scrolling works: store each vertex UV, then call `SetUV(vertexId, startUV + Vector2.new(dx, 0))` every Heartbeat. Drawbacks noted: only visible while running, needs code. The 2024 sample uses a since-renamed creation call. — [DevForum, Feb 2024](https://devforum.roblox.com/t/scrollable-textures-for-meshparts/2820890)
- Animating `MeshPart.TextureID` through one unique image per frame "completely overflows your memory budget" (community opinion). — [DevForum](https://devforum.roblox.com/t/scrollable-textures-for-meshparts/2820890)
- `EditableImage` maximum size is 1024×1024, cannot be resized, and "only a single EditableImage can be updated per frame on the display side". Methods: `DrawImage`, `DrawImageTransformed`, `DrawImageProjected`, `DrawCircle`, `DrawLine`, `DrawRectangle`, `ReadPixelsBuffer`, `WritePixelsBuffer`. — [EditableImage docs](https://create.roblox.com/docs/reference/engine/classes/EditableImage)

**Glow / unlit / "additive-looking" materials**
- ForceField material (staff announcement, 2019; supports parts, CSG, MeshParts): fresnel-driven transparency; vertex-alpha-driven persistent opacity (alpha 1 = none, 0 = fully forced); vertex colour tinting; and for mesh parts with a custom texture, "the 'r' channel of texture is used to calculate visibility of force field parts over time (there's a sliding window of currently 'visible' range of values). The alpha channel controls how visible the texture pattern is." — [DevForum announcement](https://devforum.roblox.com/t/new-material-forcefield-v20/297785)
- Community recipe (May 2025): paint vertex alpha in Blender, export as **FBX** (stated as required), then set the material to ForceField for an "unlit" look or Glass for a "ghosting" look. A reply claims the unlit look also works on normal parts with ForceField and a large negative Transparency. Other replies report Glass variants rendering black on some setups and not working on transparent parts. — [DevForum](https://devforum.roblox.com/t/how-to-make-unlit-and-ghosting-materials/3667222)
- `BloomEffect` "causes brighter colors to glow, similar to applying the neon Material to everything"; `Threshold` 1 = only pure white blooms, 0 = everything; `Size` is a radius in pixels; multiple BloomEffects compose. — [BloomEffect docs](https://create.roblox.com/docs/reference/engine/classes/BloomEffect)
- `Decal` gained emissive: `EmissiveMaskContent` (grayscale), `EmissiveStrength` (default 1, clamped at dynamic range), `EmissiveTint`; "assigning an emissive mask makes the Decal a PBR surface". — [Decal docs](https://create.roblox.com/docs/reference/engine/classes/Decal)

**Sorting / overdraw**
- Community: "any slightly transparent part will always render on top of the particles"; `ZOffset` moves the rendered position rather than setting a sort order. — [DevForum](https://devforum.roblox.com/t/transparent-parts-within-particle-emitters-render-on-top/603955)
- `Decal.ZIndex` orders decals on the same face (lower renders first). — [Decal docs](https://create.roblox.com/docs/reference/engine/classes/Decal)
- "The more layers of transparent effects on screen, the more costly it is on the GPU" (overdraw); particle size costs fill-rate. — [Particle emitters guide](https://create.roblox.com/docs/effects/particle-emitters)

### Inferences
- For generated Luau, the safe default for a scrolling slash/shockwave/tornado mesh is: MeshPart (DoubleSided, CanCollide/CanQuery/CanTouch off, CastShadow off) + `Texture` children per face with `OffsetStudsU/V` tweens, accepting projected mapping; or a Beam ring/arc when true along-length scrolling matters. Use `EditableMesh:SetUV` only where a true UV scroll is essential and the experience has the Mesh/Image API toggle on.
- `Decal.UVOffset/UVScale` should be treated as experimental for VFX in 2026: documented, but staff said unreleased in March and discouraged the many-decal case in September. A single full-surface decal with a tweened `UVOffset` is a different case from 40 small ones, but it is untested here. Whether these properties are honoured on a `Texture` on a MeshPart using mesh UVs is unverified.
- "Additive" mesh layers have no direct equivalent to `ParticleEmitter.LightEmission`. Closest substitutes: ForceField material with an R-channel pattern texture, emissive mask + Bloom, or replacing the mesh layer with Beams/particles (which do have `LightEmission`).
- Because transparent parts sort over particles, a transparent mesh shell around a particle core will hide or dim the core. Layer order should be designed so particles sit outside/in front of transparent meshes, or the mesh uses `Transparency = 0` with alpha-tested textures.

### Gaps
- No primary doc states how `Texture`/`Decal` map onto MeshPart geometry (projection vs mesh UV); only community descriptions were found.
- No official release announcement for `Decal.UVOffset/UVScale` was found; current production status is unresolved between the docs and the March 2026 staff reply.
- Neon material behaviour (ignores lighting, blooms at quality levels) was not checked against a primary page beyond the BloomEffect sentence.
- `SpecialMesh.VertexColor` tinting and whether `Texture.OffsetStuds*` works on SpecialMesh were not confirmed in primary docs; one search summary says offsets do not work on SpecialMeshes ([DevForum](https://devforum.roblox.com/t/texture-offset-not-working-for-filemeshes/2966361), not read in full).
- Flipbooks on meshes: no engine feature found; only the sprite-sheet-via-offset idea in community threads.

---

## 2. MeshPart creation from script, EditableMesh/EditableImage, import limits, collision

### Takeaway
`MeshPart.MeshId` is read-only for scripts; meshes are instantiated with `AssetService:CreateMeshPartAsync(Content, options)` or swapped with `MeshPart:ApplyMesh()`. EditableMesh/EditableImage are generally available but gated by an experience-level toggle and asset-ownership rules, with caps of 60,000 vertices / 20,000 triangles and 1024² pixels.

### Cited Findings
- `AssetService:CreateMeshPartAsync(meshContent: Content, options?: Dictionary): MeshPart`. Yields, security None, capability Basic. "Because MeshPart.MeshId is read only, this method is for creating a mesh with any mesh ID through scripts, without having to clone an existing MeshPart. It throws errors if creation fails." Options: `CollisionFidelity` (default `Default`), `RenderFidelity` (default `Automatic`), `FluidFidelity` (default `Automatic`). — [AssetService docs](https://create.roblox.com/docs/reference/engine/classes/AssetService)
- `MeshPart:ApplyMesh()` overwrites MeshContent, TextureContent and collision geometry of an existing MeshPart. — [MeshPart docs](https://create.roblox.com/docs/reference/engine/classes/MeshPart)
- `Enum.CollisionFidelity`: `Default` (0), `Hull` (1), `Box` (2), `PreciseConvexDecomposition` (3), `Tunable` (4). — [CollisionFidelity enum](https://create.roblox.com/docs/reference/engine/enums/CollisionFidelity)
- `RenderFidelity.Automatic` LOD bands: under 250 studs highest, 250–500 medium, 500+ lowest. — [MeshPart docs](https://create.roblox.com/docs/reference/engine/classes/MeshPart)
- Import budget: "Individual meshes can not exceed 20,000 triangles"; also listed: watertight, no n-gons, non-zero volume; one animation track per FBX export. — [General mesh specifications](https://create.roblox.com/docs/art/modeling/specifications)
- EditableMesh: "currently has a limit of 60,000 vertices and 20,000 triangles" (a quad counts as 2). Creation: `AssetService:CreateEditableMesh(options?)` (blank, capability DynamicGeneration) or `CreateEditableMeshAsync(content, options?)` (capability AssetRead). Displayed by `CreateMeshPartAsync(Content.fromObject(editableMesh))` or `ApplyMesh`. — [EditableMesh docs](https://create.roblox.com/docs/reference/engine/classes/EditableMesh)
- Published-experience gate: "using EditableMesh fails by default in published games"; enable **Allow Mesh / Image APIs** (Experience Settings ⟩ Security) or **Enable Mesh / Image APIs** on the Creator Dashboard. Same rule for EditableImage. — [EditableMesh docs](https://create.roblox.com/docs/reference/engine/classes/EditableMesh); [EditableImage docs](https://create.roblox.com/docs/reference/engine/classes/EditableImage)
- Permissions: `CreateEditableMeshAsync` / `CreateEditableImageAsync` only load assets owned by or explicitly shared with the game owner, the logged-in Studio user, the logged-in player (client side), or a group where one of them can edit group assets; otherwise the call errors. — [EditableMesh docs](https://create.roblox.com/docs/reference/engine/classes/EditableMesh)
- Memory: "strict client-side memory budgets, although the server, Studio, and plugins operate with unlimited memory"; `FixedSize` and multi-referencing help; a finished editable can be frozen to opaque content with `AssetService:CreateDataModelContentAsync()` and the editable destroyed. — [EditableMesh docs](https://create.roblox.com/docs/reference/engine/classes/EditableMesh)
- EditableMesh methods relevant to VFX: `AddVertex`, `AddTriangle`, `AddFace`, `AddUV`/`SetUV`/`GetUV`, `AddColor` (with alpha), `AddNormal`, `SetPosition`, `GetVertices`, `RaycastLocal`, `MergeVertices`, `RemoveUnused`, `Triangulate`, batch variants. — [EditableMesh docs](https://create.roblox.com/docs/reference/engine/classes/EditableMesh)
- Runtime geometry generation: `GeometryService:SweepPartAsync(part, cframes, options?)` returns a MeshPart shaped as the input part dragged through a list of CFrames (union of convex hulls of adjacent pairs). Yields, capability CSG. — [GeometryService docs](https://create.roblox.com/docs/reference/engine/classes/GeometryService)
- GeometryService methods can run on the client only with objects created on the client, and results do not replicate to the server. — [Solid modeling guide](https://create.roblox.com/docs/parts/solid-modeling)

### Inferences
- For VFX meshes the generated options table should be `{CollisionFidelity = Enum.CollisionFidelity.Box, RenderFidelity = Enum.RenderFidelity.Automatic}` plus `CanCollide/CanQuery/CanTouch = false`, `Anchored = true`, `CastShadow = false`, `Massless = true`. Box is the cheapest collision model listed; this choice is a rule of thumb, not a documented recommendation.
- Simple VFX shapes (rings, arcs, cones, slash crescents, cylinders with gradient UVs) could be built procedurally with a blank `EditableMesh` and published as Mesh assets, removing the Blender round-trip for basic geometry. The 20,000-triangle cap is far above what such shapes need.
- `SweepPartAsync` is a possible route to a script-generated slash-trail solid along a weapon path. Not tested; output has no custom UVs documented.

### Gaps
- InsertService was not researched; `CreateMeshPartAsync` is the documented path.
- Exact client memory budget figures for editable assets are not published on the pages read.
- No age/ID-verification requirement for the Mesh/Image APIs appears on the current pages (earlier betas had one); absence on the page is not proof it was removed.
- Maximum mesh dimensions on import were not found.

---

## 3. Impact frames and screen effects

### Takeaway
Impact frames in Roblox are built from three ingredients used alone or together: an extreme `ColorCorrectionEffect`, `Highlight` instances in the opposite colour on the subjects that must stay readable, and/or a full-screen 2D image (drawn or edited frame) in a ScreenGui. Post-processing does not affect GUI and a darkening ColorCorrection darkens particles too, so bright accents that must survive the grade go into GUI space. There is no custom post shader, radial blur or distortion in the engine API.

### Cited Findings

**Highlight**
- Limit: "Studio only displays 255 simultaneous Highlight instances on the client at a time. If you exceed this limit, the additional instances are silently ignored." A disabled Highlight still takes a slot, so delete rather than disable. — [Highlight docs](https://create.roblox.com/docs/reference/engine/classes/Highlight)
- Properties: `Adornee`, `DepthMode` (`AlwaysOnTop` / `Occluded`), `Enabled`, `FillColor`, `FillTransparency`, `OutlineColor`, `OutlineTransparency`. Toggling `Enabled` has no performance impact. — [Highlight docs](https://create.roblox.com/docs/reference/engine/classes/Highlight)
- "Highlights on low-end devices may be more pixelated but will otherwise look the same." — [Highlighting guide](https://create.roblox.com/docs/effects/highlighting)
- Community: parenting a Highlight to Workspace turns the whole world black, but the sky is unaffected. — [DevForum, May 2024](https://devforum.roblox.com/t/in-game-silhouette-effect/2997599)
- Community reports of Highlights rendering on fully transparent parts in a model and a history of not rendering on semi-transparent parts (thread titles only, not read in full). — [DevForum](https://devforum.roblox.com/t/highlights-appear-on-all-parts-within-a-model-including-parts-with-transparency-of-1-on-roblox-client/4969127); [DevForum](https://devforum.roblox.com/t/highlight-should-render-on-transparent-basepart/1938056)

**ColorCorrectionEffect and friends**
- `ColorCorrectionEffect`: `Brightness` (−1 = all black, 1 = all white), `Contrast` (<0 reduces, >0 increases), `Saturation` (−1 = fully desaturated, above 1 more vivid), `TintColor` (multiplicative per channel). Multiple instances compose. — [ColorCorrectionEffect docs](https://create.roblox.com/docs/reference/engine/classes/ColorCorrectionEffect)
- Post effects work only when `Enabled` and parented to `Lighting` (all players) or `Workspace.CurrentCamera` (that player only). — [Post-processing guide](https://create.roblox.com/docs/environment/post-processing-effects)
- "They do not affect GuiObjects." Some effects "work differently or not at all" at low `QualityLevel`. — [PostEffect docs](https://create.roblox.com/docs/reference/engine/classes/PostEffect)
- `BlurEffect.Size` is a Gaussian radius in pixels; only one BlurEffect applies (largest Size wins). — [BlurEffect docs](https://create.roblox.com/docs/reference/engine/classes/BlurEffect)
- `DepthOfFieldEffect`: `FocusDistance` (studs), `InFocusRadius` (studs), `NearIntensity`, `FarIntensity`. — [DepthOfFieldEffect docs](https://create.roblox.com/docs/reference/engine/classes/DepthOfFieldEffect)
- `ColorGradingEffect` has one property, `TonemapperPreset` (`Default` = post-2019 look, `Retro` = pre-2019); must be parented to Lighting, instances cannot be combined. — [ColorGradingEffect docs](https://create.roblox.com/docs/reference/engine/classes/ColorGradingEffect); [TonemapperPreset enum](https://create.roblox.com/docs/reference/engine/enums/TonemapperPreset)
- The full list of insertable post effects is BloomEffect, BlurEffect, ColorCorrectionEffect, DepthOfFieldEffect, SunRaysEffect, ColorGradingEffect. — [Post-processing guide](https://create.roblox.com/docs/environment/post-processing-effects)
- `Atmosphere` properties: `Color`, `Decay`, `Density`, `Glare`, `Haze`, `Offset`, `StartDistance`. — [Atmosphere docs](https://create.roblox.com/docs/reference/engine/classes/Atmosphere)

**Community technique reports (unverified practice)**
- Frame-by-frame reading of showcase clips: speed-line particles, then a black ColorCorrection, then a white Highlight on the player, then more particles. — [DevForum, Jul 2023](https://devforum.roblox.com/t/advanced-impact-frames/2468478)
- Limitation reported by the same thread's author: with the ColorCorrection enabled "the effects stop showing"; only the character's Highlight remains visible, and setting the Highlight to Occluded did not bring particles back. — [DevForum](https://devforum.roblox.com/t/advanced-impact-frames/2468478)
- A later reply (Jul 2024) catalogues six approaches: (A) basic ColorCorrection + Highlight; (B) saturation push with lighting swapped between black and white, particles usable, Highlight to recolour physical objects; (C) hand-drawn frames; (D) screenshot a gameplay frame, desaturate and filter it in an image editor (Photopea "Sketch" filters such as Torn Edges; inverting helps), plan the frame count up front; (E) two ColorCorrection variants without fully flattening the background; (F) a marketplace "impact frame model" placed in the workspace. — [DevForum](https://devforum.roblox.com/t/advanced-impact-frames/2468478)
- "No matter how bright you make a particle, it will always display dark. This is because ColorCorrectionEffect's brightness changes the entire viewport's brightness"; contrast adjustments were suggested instead, and the asker found a `BillboardGui` with `AlwaysOnTop` "kind of worked". — [DevForum, May 2026](https://devforum.roblox.com/t/particleemitter-over-highlightcolorcorrection/4607752)
- Open-source ImpactFrame module (May 2024): `Create({HitType = "White"|"Black"|"Custom", HitList = {Instance}, CustomSettings = {Color, Saturation, Contrast}}, Duration = 0.1, PlayOnce)`; it puts a ColorCorrectionEffect in Lighting and recolours the HitList. Its example uses `Contrast = 5000`, `Saturation = -0.5`, duration 0.2 s. — [DevForum](https://devforum.roblox.com/t/open-source-impactframe-module/2963136)
- Search-snippet level claims, threads not read in full: one suggested setup is ColorCorrection `Contrast 80`, `Brightness -1`; "use a highlight that's the opposite color of your color correction's main color"; a full-screen ImageLabel is the simple route for a static frame; ViewportFrames are not affected by post-processing. — [DevForum](https://devforum.roblox.com/t/how-can-i-create-a-shader/3154598); [DevForum](https://devforum.roblox.com/t/how-do-i-make-these-type-of-impact-frames-and-what-programs-do-people-use-to-make/3539568)

**2D particles for screen-space layers (new, beta)**
- `ParticleEmitter2D`: "currently in beta. Enable through File ⟩ Beta Features ⟩ UI Particles" (docs dated 18 Dec 2026). Parents to any GuiObject in a ScreenGui, SurfaceGui or BillboardGui; particles render above the parent's strokes. Members: `Acceleration`, `Blend`, `Brightness`, `Color`, `Drag`, `EmissionAngle`, `EmissionMode` (Point / BoundingBox), `EmissionOffset`, `EmissionSpread`, `Enabled`, `Flipbook*`, `Lifetime`, `LightInfluence`, `LockedToParent`, `Rate`, `Rotation`, `RotSpeed`, `Size` (offset units, value = half rendered size), `Speed`, `SpreadAngle`, `Squash`, `TextureContent`, `TimeScale`, `Transparency`, `ZIndex`, `Clear()`, `Emit()`. `Blend` 0 = normal, 1 = additive. — [2D particle emitters guide](https://create.roblox.com/docs/ui/2D-particle-emitters); [ParticleEmitter2D docs](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter2D)

### Inferences
- A robust scripted impact frame (client-side, 1–3 frames at 0.03–0.1 s each) is: (1) ColorCorrectionEffect parented to `CurrentCamera` with extreme Contrast and Saturation −1, Brightness pushed to black or white; (2) Highlights with `FillTransparency = 0`, opposite `FillColor`, `DepthMode = AlwaysOnTop` on attacker, target and key VFX meshes; (3) a ScreenGui layer for speed lines, hand-drawn frame or white flash, since GUI is exempt from post-processing; (4) alternate black-on-white and white-on-black between frames. This is a synthesis of the community reports, not a documented recipe.
- Highlight is drawn as an overlay and stays visible under an extreme ColorCorrection, according to the community threads; particles and Beams do not. Any spark that must read during the impact frame should be a mesh with a Highlight, or a GUI element (ImageLabel, BillboardGui AlwaysOnTop, or ParticleEmitter2D once out of beta).
- Parenting screen grades to `Workspace.CurrentCamera` rather than `Lighting` keeps them per-player, which fits client-rendered VFX.
- Not possible natively as of the pages read: radial/zoom blur, chromatic aberration, screen-space distortion/refraction, colour inversion as a post effect, custom shaders. Approximations: FOV punch + BlurEffect for zoom blur; full-screen radial-streak image for speed lines; Glass material for local refraction; pre-rendered frames for anything else.
- The brief's "max 31 Highlights" figure is out of date; current docs say 255.

### Gaps
- No primary statement on how Highlight composites relative to post-processing; the behaviour above rests on community reports.
- The original tutorial videos referenced in the main impact-frame thread were taken down; method B–E details are thin.
- No primary source on whether ParticleEmitter2D will leave beta or its performance limits.
- Colour inversion ("negative") technique: only a link to an old thread was seen ([DevForum](https://devforum.roblox.com/t/inverting-colors/27175)), not read.

---

## 4. Cutscene camera

### Takeaway
All scripted cutscenes set `Camera.CameraType = Enum.CameraType.Scriptable` and write `Camera.CFrame` and `FieldOfView` each render step on the client. Moon Animator 2 is the dominant authoring tool; playing its saves in-game needs a third-party runtime such as Moon2Cutscene. Shake is layered on with spring/noise modules.

### Cited Findings
- "The default camera scripts will not move or update the camera if CameraType is set to CameraType.Scriptable." — [Camera docs](https://create.roblox.com/docs/reference/engine/classes/Camera)
- `Camera.FieldOfView` is vertical degrees, clamped 1–120, default 70. Related: `DiagonalFieldOfView`, `MaxAxisFieldOfView`, `FieldOfViewMode`. `Camera:Interpolate` is in the legacy method list. — [Camera docs](https://create.roblox.com/docs/reference/engine/classes/Camera)
- Moon2Cutscene v2.1 (June 2025, free, open source): `moon2Cutscene.new(file, map?)` where the file is under `ServerStorage.MoonAnimator2Saves`; `:replace(index, instance)` swaps an animated object (e.g. the player's character); `:waitForObjects()`, `:canFindObjects()`, `:stop()`, `:reset()`. Search summary says it handles rigs, BaseParts, Models, camera and FOV. — [DevForum](https://devforum.roblox.com/t/v2-moon2cutscene-play-moon-animator-2-files/3001411)
- Community (search summaries, threads not read in full): Moon Animator 2 "Export Files" exports camera movement, but playback must be scripted; it does not export property animations such as transparency; alternatives named are Moon2Module (paid, converts projects to ModuleScripts, supports CFrame, Size, FOV), MoonLite (free, WIP) and hand-written `RenderStepped` playback. — [DevForum](https://devforum.roblox.com/t/how-do-i-play-moon-2-files-effects-and-camera-movement/2878483); [DevForum](https://devforum.roblox.com/t/moon-animator-2-how-can-i-play-added-properties-in-game/3642565); [DevForum](https://devforum.roblox.com/t/moon2module-plugin-that-converts-your-moon-animator-projects-into-modulescripts/2975574)
- Sleitnick RbxUtil `Shake`: properties `Amplitude` (1), `Frequency` (1), `FadeInTime` (1), `FadeOutTime` (1), `SustainTime` (0), `Sustain` (false), `PositionInfluence` (Vector3.one), `RotationInfluence` (Vector3.one), `TimeFunction`; methods `Start`, `Stop`, `StopSustain`, `Update` (returns position offset, rotation offset, done flag), `OnSignal`, `BindToRenderStep(name, priority, fn)`, `Clone` (for presets), `InverseSquare(vector, distance)`, `NextRenderName`. The docs example binds at `Enum.RenderPriority.Last` with FadeInTime 0, Frequency 0.1, Amplitude 5, RotationInfluence (0.1, 0.1, 0.1) and multiplies `camera.CFrame` by the offsets. — [RbxUtil Shake API](https://sleitnick.github.io/RbxUtil/api/Shake)
- EZ Camera Shake port (`CameraShaker`, Sleitnick, 2019): `CameraShaker.new(Enum.RenderPriority.Camera.Value, function(shakeCf) camera.CFrame = camera.CFrame * shakeCf end)`, `:Start()`, `:Shake(CameraShaker.Presets.Explosion)`. — [DevForum](https://devforum.roblox.com/t/ez-camera-shake-ported-to-roblox/98482); [GitHub](https://github.com/Sleitnick/RbxCameraShaker)
- Newer alternatives exist (titles only): SpringShaker, ShakerService, GG Camera Shake. — [DevForum](https://devforum.roblox.com/t/v112-springshaker-easy-camera-shaking-manipulation-using-springs/4379144); [DevForum](https://devforum.roblox.com/t/gg-camera-shake-screenshake-that-doesnt-suck/4731267)
- Slow motion primitives: `ParticleEmitter.TimeScale` 0–1 (0 freezes); `AnimationTrack:AdjustSpeed(speed)` (0 pauses, negative reverses). — [ParticleEmitter docs](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter); [AnimationTrack docs](https://create.roblox.com/docs/reference/engine/classes/AnimationTrack)

### Inferences
- A generated cutscene player needs no plugin: store keyframes as `{t, CFrame (relative to an anchor), FOV, easing}`, switch to Scriptable, and on `RunService:BindToRenderStep` at `Enum.RenderPriority.Camera.Value + 1` evaluate `CFrame:Lerp` or a Catmull-Rom/Bezier through positions with slerped rotation, multiply by shake offset, then restore `CameraType = Custom` and the saved FOV. Keying the camera relative to the caster's root CFrame is what makes a skill cutscene reusable anywhere on the map.
- Letterbox bars are two black Frames in a ScreenGui (`IgnoreGuiInset = true`) tweened in; they are GUI, so unaffected by grades.
- Hit-stop has no global time-scale API in the pages read. It is assembled from `AnimationTrack:AdjustSpeed(0)` for 0.05–0.15 s on attacker and victim, `ParticleEmitter.TimeScale = 0`, pausing tweens, and optionally anchoring root parts, all on the client.
- Recommended shake dependency for generated code: RbxUtil Shake (documented API, Wally/npm), with a small built-in fallback (Perlin noise × decaying amplitude) so effects do not hard-depend on a package.

### Gaps
- Moon Animator 2's own documentation and export format were not read from a primary source; all statements are community.
- No primary or reliable source found on which Bezier/spline camera modules are most used.
- Hit-stop and time-slowdown practice: the search returned nothing specific; the approach above is inference.
- Letterbox conventions: no source.

---

## 5. Particles at mastery level, Beam and Trail

### Takeaway
The 3D ParticleEmitter API has not gained sub-emitters, collision, mesh particles or texture scrolling as of December 2026; the 2022–2026 additions are flipbooks, Squash, Shape, Orientation, Brightness, WindAffectsDrag, `FlipbookBlendFrames` and `TextureContent`. The genuinely new class is the beta `ParticleEmitter2D` for UI. `Rate` is scaled down by graphics quality, while `Emit()` is widely reported not to be, which is why burst-driven effects are the professional default.

### Cited Findings
- Full current property list: Acceleration, Brightness, Color, Drag, EmissionDirection, Enabled, FlipbookBlendFrames, FlipbookFramerate, FlipbookIncompatible, FlipbookLayout, FlipbookMode, FlipbookSizeX, FlipbookSizeY, FlipbookStartRandom, Lifetime, LightEmission, LightInfluence, LockedToPart, Orientation, Rate, Rotation, RotSpeed, Shape, ShapeInOut, ShapePartial, ShapeStyle, Size, Speed, SpreadAngle, Squash, Texture, TextureContent, TimeScale, Transparency, VelocityInheritance, WindAffectsDrag, ZOffset; deprecated VelocitySpread; methods `Clear()`, `Emit(particleCount = 16)`. No collision, sub-emitter or mesh members. — [ParticleEmitter docs](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter)
- `FlipbookBlendFrames`: frames are "blended between using a linear crossfade, or swapped instantly". `FlipbookLayout`: None, Grid2x2, Grid4x4, Grid8x8, Custom (with `FlipbookSizeX/Y`). — [ParticleEmitter docs](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter)
- `WindAffectsDrag`: particles follow `Workspace.GlobalWind`, only when `Drag > 0`. — [ParticleEmitter docs](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter)
- "A single particle emitter can create up to 400 particles per second (100 per second on mobile)"; flipbook framerate max 30 fps; clients "automatically deactivate flipbooks when they are low on memory". — [Particle emitters guide](https://create.roblox.com/docs/effects/particle-emitters)
- "Mobile devices have much lower limits than desktops. If particles flicker in the distance, reduce how many are on screen at once." — [Particle emitters guide](https://create.roblox.com/docs/effects/particle-emitters)
- Community formula from user testing: effective rate = `Rate × GraphicsLevel / 10`. — [DevForum](https://devforum.roblox.com/t/a-way-to-make-particleemitter-rate-ignore-graphics-quality/474762)
- Community: "emit() ignores clients quality level"; an effect built on `Enabled` emitters at Rate 50–100 was "basically not usable" at graphics 1 and fine at 6–10. — [DevForum, 2024](https://devforum.roblox.com/t/how-to-optimize-vfx-and-retain-quality-at-low-graphics/2804870)
- Beam full member list: Attachment0/1, Brightness, Color, CurveSize0/1, Enabled, FaceCamera, LightEmission, LightInfluence, Segments (default 10), Texture, TextureContent, TextureLength, TextureMode, TextureSpeed, Transparency, Width0/1, ZOffset; method `SetTextureOffset`. — [Beam docs](https://create.roblox.com/docs/reference/engine/classes/Beam)
- Trail full member list: Attachment0/1, Brightness, Color, Enabled, FaceCamera, Lifetime, LightEmission, LightInfluence, MaxLength, MinLength, Texture, TextureContent, TextureLength, TextureMode, Transparency, WidthScale; method `Clear`. — [Trail docs](https://create.roblox.com/docs/reference/engine/classes/Trail)
- `TextureContent` (type `Content`) exists on ParticleEmitter, Beam and Trail, alongside the string `Texture`. — [ParticleEmitter docs](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter); [Beam docs](https://create.roblox.com/docs/reference/engine/classes/Beam)
- Texture streaming applies to MeshPart, SurfaceAppearance, Texture, Decal, MaterialVariant, Beam and ParticleEmitter. — [Textures and decals guide](https://create.roblox.com/docs/parts/textures-decals)

### Inferences
- Because EditableImage can be used "in any Content property which takes an image", `ParticleEmitter.TextureContent = Content.fromObject(editableImage)` may allow unpublished, script-generated particle textures for previews. The EditableImage page names ImageLabel and MeshPart as examples, not ParticleEmitter, so this is untested.
- Lightning is not a particle feature. It is built from Beams between jittered attachments (re-randomised every 0.03–0.06 s), a Beam with a lightning flipbook-like texture and high TextureSpeed, or a pre-drawn flipbook particle with `Orientation = VelocityParallel`. No source confirms a dominant method.
- Speed lines in world space: particles with `Orientation = VelocityParallel`, high Speed, Squash stretched, short Lifetime, emitted from a Cylinder/Disc shape around the camera; in screen space: ScreenGui image or ParticleEmitter2D.
- With no sub-emitters or collision, "sparks that bounce" and "trails on particles" need parts with Trails, or are faked with flipbooks.
- Design rule: author one-shot effects with `Emit(n)` so counts hold at low quality; reserve `Enabled`/`Rate` for auras and loops and expect them to thin out.

### Gaps
- No staff or doc confirmation of the per-quality-level Rate scaling formula or that `Emit()` is exempt.
- No published global particle cap per quality level or per device.
- No 2026 release-notes entry about new ParticleEmitter features was found; absence was inferred from the API page.
- Beam `Segments` reduction on low-end devices is a community claim only.

---

## 6. Debris, environment reaction and replication

### Takeaway
Rock/crater effects are client-side modules that raycast to the ground, sample the hit material/colour, place pooled anchored parts in a ring, tween them in and out, and return them to a pool. The engine now also offers Voronoi fracture via `GeometryService:FragmentAsync`. The standard replication pattern is server validates then `FireAllClients` with a tiny payload, and each client renders.

### Cited Findings
- `GeometryService:FragmentAsync(part, sites, options?)`: "Breaks a BasePart into multiple MeshPart instances ... by using voronoi decomposition. Terrain is not supported." Returns `{Instance, Index}` entries with no Parent. Options: CollisionFidelity, RenderFidelity, FluidFidelity, `SplitApart` (default true). `GenerateFragmentSites(part, options?)` produces site positions for whole-part or localized destruction and is partly random. Yields, capability CSG. — [GeometryService docs](https://create.roblox.com/docs/reference/engine/classes/GeometryService)
- Client use of GeometryService: only with client-created objects, no client-to-server replication. — [Solid modeling guide](https://create.roblox.com/docs/parts/solid-modeling)
- PartCache (Xan_TheDragon): `PartCache.new(template: BasePart, precreatedParts = 5)`, `:GetPart()`; unused parts stay in Workspace and are CFramed far away, because "CFrame is the only property you can update every frame without heavy code kicking in" (the author's paraphrase of a staff post); claimed to roughly triple performance versus create/destroy. — [DevForum](https://devforum.roblox.com/t/partcache-for-all-your-quick-part-creation-needs/246641)
- Rocks Module (iPocketeer): client-only; `RocksModule.Ground(Position, Distance, PartSize, RaycastFilter, AmountOfRocks, IceEffect, DespawnTime)`, example `(pos, 35, Vector3.new(6, 4.5, 6), nil, 20, false, 3)`; uses PartCache; works over parts, MeshParts and unions only (not terrain); ground only. — [DevForum](https://devforum.roblox.com/t/rocks-module-useful-for-anime-games-skill-effects/1687374)
- Other modules (search summaries): Battlegrounds crater module (raycast + PartCache), "New rock effect module" (open source, PartCache, tween in/out, client only), Rock Module V1.0 (craters, explosions), Bezier Debris 1.0 (arcing debris in radial bursts or forward cones, with smoke and sound), VoxBreaker / VoxelDestruct (voxel destruction). — [DevForum](https://devforum.roblox.com/t/battlegrounds-crater-module/3370194); [DevForum](https://devforum.roblox.com/t/new-rock-effect-module/2706114); [DevForum](https://devforum.roblox.com/t/bezier-debris-10/4755754); [DevForum](https://devforum.roblox.com/t/voxbreaker-an-oop-voxel-destruction-module/2935099)
- Client replication guide (community, 2022): player fires a RemoteEvent, server relays with `:FireAllClients()`, each client builds the effect; server-side VFX "increases server load but also increases ping". — [DevForum](https://devforum.roblox.com/t/client-replication-101-the-guide-to-replicating-effects-to-clients/1789487)
- Community advice (search summaries): send only what identifies the effect and keep effect logic in ModuleScripts in ReplicatedStorage; `FireAllClients` does not reach players who join afterwards; keep tweens client-side because replicated transforms look laggy; remote-fired VFX sync only loosely with server hit detection. — [DevForum](https://devforum.roblox.com/t/how-do-i-handle-vfx-replication/2972980); [DevForum](https://devforum.roblox.com/t/synchronizing-client-effects/3642636)
- Staff: placing many small decals as separate invisible parts costs little overdraw ("only 2–3 layers for a pixel"), which is the recommended method for bullet-hole style marks. — [DevForum, Sep 2026](https://devforum.roblox.com/t/decal-uvoffset-uvscale-causes-significant-performance-impact/4802916)

### Inferences
- Ground cracks/scorch marks: a thin transparent anchored Part aligned to the raycast normal with a Decal on its top face, faded by tweening `Decal.Transparency`. This matches the staff-endorsed "separate invisible part" pattern.
- A generated crater routine: `Workspace:Raycast` down from N points on a ring; on hit, take a pooled Part, copy `result.Material` and `result.Instance.Color`, random rotation and size, start below the surface, tween up (Back/Out, 0.15 s), hold, tween down, return to pool. Flying debris: unanchored or CFrame-driven parts along a parabola with a Trail, CanCollide off.
- The fired payload should be `(effectId, casterCFrame or origin, targetPosition, seed, serverTime)`; a shared seed keeps random debris identical across clients, and server time lets late or laggy clients skip ahead.
- `FragmentAsync` suits pre-fractured props or one-off cinematic breaks; it yields and creates MeshParts, so it is unsuited to per-hit use.

### Gaps
- No primary Roblox guidance on VFX replication architecture was found; all of it is community.
- Licences of the rock modules were not checked.
- Terrain craters: none of the modules read support terrain.

---

## 7. Community tooling and workflow

### Takeaway
The current plugin landscape centres on emit-preview and sequence-editing tools that share the `EmitCount` / `EmitDelay` / `EmitDuration` attribute convention. Two open-source options with public repositories are VFX Editor (2024) and Effect Designer Suite (2026). Moon Animator 2 is used for timeline-style sequencing.

### Cited Findings
- VFX Editor (VirtualButFake, Aug 2024; Creator Store asset 18800449515, [GitHub](https://github.com/VirtualButFake/vfx-editor)): custom NumberSequence editor with easing styles and Bezier support, ColorSequence editor, texture storage with flipbook support, undo/redo, lightweight mode. Search summary: its changelog states attributes now use EmitCount and EmitDelay. — [DevForum](https://devforum.roblox.com/t/vfx-editor-all-your-vfx-needs-in-one/3103467)
- Effect Designer Suite (iGottic, Aug 2026; free, [GitHub](https://github.com/MiaGobble/Effect-Design-Suite), Creator Store asset 109890065116916): sets emit count, delay and duration "on any emittable object", emit once or repeat; "core emit properties for count, delay, and duration are compatible with other popular plugins"; "animation indicators" creating Bezier curves and tweens for attachments and base parts "so that you can animate meshes, trails, beams"; library of "almost 7000 open-source preset flipbooks and static textures"; colour sequences in Oklab; curve editor for number sequences; scaling "beyond Roblox-intended value limits"; runtime implementation resources. — [DevForum](https://devforum.roblox.com/t/effect-designer-suite-%E2%80%94-vfx-tooling-assets-and-more/4754553)
- VFX Animation Plugin with texture library (thread title cites 1000+ textures, 480 flipbooks) describes EmitCount, EmitDelay and EmitDuration as per-particle attributes (search summary). — [DevForum](https://devforum.roblox.com/t/vfx-animation-plugin-library-with-1000-textures-480-flipbooks/3547230)
- Jad's Emit Plugin is an earlier emit-preview plugin (thread title only). — [DevForum](https://devforum.roblox.com/t/dear-vfx-makers-i-present-to-you-jads-emit-plugin/1986838)
- Roblox's docs reference a Roblox-made Emit() plugin for testing bursts (search summary of the tutorial page). — [Roblox explosion tutorial](https://create.roblox.com/docs/tutorials/use-case-tutorials/vfx/use-particles-for-explosions)
- A user asked whether these attribute names are standardised across tools and the thread did not settle it (search summary). — [DevForum](https://devforum.roblox.com/t/vfx-editor-all-your-vfx-needs-in-one/3103467)
- A marketplace "impact frame model" pack exists and is used by dropping it into the workspace. — [DevForum](https://devforum.roblox.com/t/advanced-impact-frames/2468478)

### Inferences
- Extending the RGVFX convention beyond emitters would align with Effect Designer Suite's direction: `EmitCount/EmitDelay/EmitDuration` on ParticleEmitters, plus RGVFX-specific attributes on Beams, Trails, lights and meshes (e.g. `StartDelay`, `Duration`, `TweenTo*`) read by one play module. Only the three emit attributes are cross-plugin compatible; the rest would be project-specific.
- An Oklab-interpolated ColorSequence and Bezier-sampled NumberSequence (baked to at most 20 keypoints) can be generated in Luau directly, giving the same quality gain these plugins advertise without requiring the plugin.

### Gaps
- Typical folder structures of commercial VFX packs: no source found.
- Named professional artists' workflow write-ups: none retrieved; video descriptions were not accessible in this pass.
- Exact attribute semantics per plugin (e.g. whether EmitDuration toggles `Enabled` for that time) were not verified beyond what the existing project doc already cites.
- A site titled "Roblox VFX Tutorial" appeared in search results but was not read: [robloxvfxtutorial.pages.dev](https://robloxvfxtutorial.pages.dev/).

---

## 8. Animation and combat hooks (short)

### Takeaway
Sync VFX and hitboxes to named animation event markers with `AnimationTrack:GetMarkerReachedSignal(name)`. For hit detection use Shapecast-based modules or spatial queries, validated on the server.

### Cited Findings
- `AnimationTrack:GetMarkerReachedSignal(name: string): RBXScriptSignal` fires only when the named `KeyframeMarker` is reached; `KeyframeReached` fires for any keyframe not named "Keyframe". Markers are authored in the Animation Editor's event track and can carry an optional parameter string. — [AnimationTrack docs](https://create.roblox.com/docs/reference/engine/classes/AnimationTrack); [Animation events guide](https://create.roblox.com/docs/animation/events)
- `Animator` is "responsible for the playback and replication of Animations". — [Animator docs](https://create.roblox.com/docs/reference/engine/classes/Animator)
- WorldRoot query methods: `Raycast`, `Blockcast`, `Spherecast`, `Shapecast(part, direction, params?, cframeOverride?, sizeOverride?)`, `GetPartBoundsInBox`, `GetPartBoundsInRadius`, `GetPartsInPart`. Shapecast uses the part's real geometry; casts do not detect parts that initially intersect the shape. Limits: Blockcast size max 512 studs, shapecast distance max 1024 studs, raycast direction max 15,000 studs. — [WorldRoot docs](https://create.roblox.com/docs/reference/engine/classes/WorldRoot)
- ShapecastHitbox (TeamSwordphin, Aug 2025), successor to RaycastHitbox V4: Blockcast/Spherecast/Raycast, better performance with many hitboxes, hitboxes decoupled from instances, mesh deformation and bone support, resolution setting. Limitations: no hit when a cast starts inside a part, stationary hitboxes do not work, wide objects need many attachments. — [DevForum](https://devforum.roblox.com/t/shapecasthitbox-for-all-your-melee-needs/3624241)
- RaycastHitbox V4.01 (Sept 2021) "relies entirely on the framerate to determine hits" (search summary). — [DevForum](https://devforum.roblox.com/t/raycast-hitbox-401-for-all-your-melee-needs/374482)

### Inferences
- Marker naming for generated skills: `VFX_Start`, `Hit`, `ImpactFrame`, `CamShake`, `End`, with the marker parameter carrying an effect layer id. The client listens for cosmetic markers; the server runs the authoritative hitbox for the active window and fires the hit VFX to all clients.
- Stationary AoE (explosions, ground slams) should use `GetPartBoundsInRadius/Box` with `OverlapParams`, since cast-based modules miss stationary or initially-overlapping targets.

### Gaps
- MuchachoHitbox internals and any primary comparison of hitbox approaches were not found.
- Server-authority patterns are community practice; no primary source cited.

---

## 9. Uploading and assets

### Takeaway
There are now two automatable upload paths: Open Cloud Assets API over HTTP (images, FBX/glTF models, audio, video) and, inside Studio, `AssetService:CreatePlatformContentAsync` (Image from EditableImage, Mesh from EditableMesh, Model, Animation), which is explicitly allowed from MCP-run code when the user's Assistant permissions include `asset:write`.

### Cited Findings

**Open Cloud Assets API**
- One asset per call, file up to 20 MB. Types: Audio (.mp3 .ogg .wav .flac; up to 7 minutes; 100 uploads/month if ID-verified, 10 if not; no update); Decal/Image (.png .jpeg .bmp .tga; must be smaller than 8000×8000 px; no update); Model (.fbx .gltf .glb .rbxm .rbxmx; imported as a Model containing MeshParts; uploaded as packages); Mesh (Roblox-internal format only, re-upload of asset-delivery downloads; "use Importer to import meshes instead"); Video (.mp4 .mov; up to 5 minutes, 4096×2160, 3.75 GB; 20/day if 13+ and ID-verified). — [Open Cloud assets guide](https://create.roblox.com/docs/cloud/guides/usage-assets)
- "Upload as `Image` to use the asset ID in texture properties such as Decal.ColorMapContent. A Decal upload also creates a separate image asset, and texture properties need that image's ID." "The Properties window converts a decal ID for you, but scripts don't." — [Open Cloud assets guide](https://create.roblox.com/docs/cloud/guides/usage-assets)
- Create returns `{ "path": "operations/{operationId}" }`; poll `GET https://apis.roblox.com/assets/v1/operations/{operationId}` with `x-api-key` for the asset info or failure status. Content update is currently only for `.fbx`. — [Open Cloud assets guide](https://create.roblox.com/docs/cloud/guides/usage-assets)
- In scripts use `Content.fromAssetId(assetId)` for Content-typed properties, or `"rbxassetid://<id>"` for string properties. — [Open Cloud assets guide](https://create.roblox.com/docs/cloud/guides/usage-assets)

**In-Studio publishing from Luau**
- `AssetService:CreatePlatformContentAsync(object, assetType, options?): Content` "replaces CreateAssetAsync and CreateAssetVersionAsync. It doesn't prompt the user before it uploads." Supported new-asset types: Model (any Instance), Plugin, Animation (AnimationClip), Mesh (EditableMesh), Image (EditableImage), Audio (AudioTextToSpeech, Studio only). Returns Content pinned as `rbxassetid://<id>&version=<n>`. — [AssetService docs](https://create.roblox.com/docs/reference/engine/classes/AssetService)
- Options: `Name` (required for EditableMesh/EditableImage objects), `Description`, `CreatorId` (required for groups and Open Cloud Luau tasks), `CreatorType`, `IsPackage`, `UpdateTarget`. Unknown keys raise `InvalidArgument`. — [AssetService docs](https://create.roblox.com/docs/reference/engine/classes/AssetService)
- Access by caller: Command bar allowed; local plugins need the Studio setting **Allow Local Plugins To Create Assets** (off by default); Creator Store plugins need a one-time user Allow; **MCP "follows the user's Open Cloud `asset:write` permission in Assistant permissions for the current experience, which the default Balanced preset includes"**; Open Cloud Luau tasks allowed; running experiences and play tests raise `UnsupportedContext`. `UnsupportedContext` is "also raised for callers that run with an execution grant, such as some MCP executions". — [AssetService docs](https://create.roblox.com/docs/reference/engine/classes/AssetService)
- Errors are structured tables with `Code`: `UnsupportedContext`, `NotAllowed` (`Reason`: SettingOff / Prompted / Declined / Unavailable), `InvalidArgument`, `RateLimited` (`RetryAfter` seconds; Studio's per-minute limit is shared by all callers in the session), `TooLarge` (20 MiB in Open Cloud Luau tasks), `PermissionDenied`, `ContentRejected` (validation or moderation at upload; later moderation works as for any asset), `UploadFailed` (`Retryable`). Call with `pcall` and branch on `Code`. — [AssetService docs](https://create.roblox.com/docs/reference/engine/classes/AssetService)
- Publishing a Model whose tree holds EditableImages or EditableMeshes in Content properties publishes each as its own new Image/Mesh asset (identical images share one asset) and rewrites the references in the uploaded copy; the caller's own instances are not changed, and only the root Content is returned. Each nested asset counts against the per-minute limit. Non-PNG image data is skipped with a warning. — [AssetService docs](https://create.roblox.com/docs/reference/engine/classes/AssetService)
- The older `CreateAssetAsync(object, assetType, requestParameters)` remains; for new code the docs recommend `CreatePlatformContentAsync`. — [AssetService docs](https://create.roblox.com/docs/reference/engine/classes/AssetService)

### Inferences
- A no-API-key texture path may now exist for RGVFX: in Studio via MCP, create an `EditableImage` (≤1024²), fill it with `WritePixelsBuffer` from pixel data embedded in the Luau source (RGBA bytes, e.g. base64-decoded into a `buffer`), then `CreatePlatformContentAsync(img, Enum.AssetType.Image, {Name = ...})` and use the returned Content on `ParticleEmitter.TextureContent`. Constraints to expect: Luau source size limits for large images (a 1024² RGBA sheet is 4 MB raw), the shared per-minute upload limit, the "execution grant" `UnsupportedContext` case, and moderation. This path is assembled from documented pieces and has not been run.
- For large flipbook sheets the Open Cloud route with `assetType: "Image"` remains the more practical one; it now yields an ID usable directly in scripts.
- Blender meshes still need FBX/glTF upload (Open Cloud Model type or the Studio Importer); `CreatePlatformContentAsync` only makes Mesh assets from an EditableMesh, so it suits procedurally generated shapes, not arbitrary Blender files, unless vertex data is transferred and rebuilt.
- Generated code should store the returned pinned Content and handle `RateLimited.RetryAfter` and `NotAllowed` explicitly, reporting to the user which permission is missing.

### Gaps
- Numeric value of Studio's per-minute upload limit is not stated.
- Open Cloud request rate limits for the Assets API were not found on the guide page.
- Moderation latency and how a pending/rejected image behaves at runtime were not found.
- The exact name of the per-pixel buffer format for `WritePixelsBuffer` (RGBA8 assumed) was not re-read in this pass.
- Which MCP executions run "with an execution grant" is not explained on the page.
