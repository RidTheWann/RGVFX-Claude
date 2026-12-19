# Blender mesh VFX authoring for real-time stylized effects (Roblox target) — research notes, 2026-12-19

Scope note: complements `docs/research/blender-vfx-advanced.md` (flipbook/simulation/shading focused; its §2.2 already lists GN node chains for slash/ring/lightning and §8.1 covers ParticleEmitter/Beam/Trail). Nothing there is repeated; this file covers the **mesh kit** only.

Verification status of this file:
- Blender API names/defaults below were read from the live `docs.blender.org/api/current/` pages on 2026-12-19. That build's change log covers "5.2 to 5.3", so "current" = **Blender 5.3**.
- **No Blender binary was available in the research sandbox. Every code snippet and recipe in the "Inferences" blocks is UNTESTED** and must be smoke-tested headless before being shipped as a recipe.
- Anything tagged **(unverified)** was not confirmed by a fetched source.

---

## 1. What are the standard shapes in a real-time VFX "mesh kit", and how is each built parametrically in Blender?

### Takeaway
Sources agree on a small kit — slash arc/ring, cone/tornado cylinder, hemisphere shell, open tube, ribbon/"soulercoaster" strip, shards — and on the principle that the mesh stays simple and evenly subdivided while the motion comes from UVs/texture, not geometry. No source gives a complete parametric Blender recipe per shape; the recipes in Inferences are a synthesis built on verified operator/modifier names.

### Cited Findings
- Tornado meshes: "the mesh can just be a subdivided conical shape"; the twist is usually done "on the shader side"; organic sculpting is fine but "just make sure not to add vertices" (Niels). A second poster also uses a conical base, wants "evenly distributed edges" and "a solid UV unwrap that is as square and even as possible" so one mesh is reusable across effects — [realtimevfx: How do you make your tornado meshes](https://realtimevfx.com/t/how-do-you-make-your-tonado-meshes/20420)
- A concrete Blender tornado-mesh walkthrough (for UE5, but engine-agnostic up to export): Cylinder `Vertices 50, Radius 1 m, Depth 2 m`, Cap Fill Type = None, Generate UVs on → 15 horizontal loop cuts → **Simple Deform (Taper, Z axis)** to pinch → **Smooth Corrective** with *Only Smooth* + *Pin Boundaries* to bow the middle → **shear the UVs** (pivot = 2D cursor snapped to the bottom UV row, Ctrl+Shift+Alt+S) so the spiral comes from UVs, not from twisting geometry → duplicate, apply modifiers top-to-bottom → Normals ▸ Set from Faces → origin moved to the bottom centre (cursor Z = −½ height, Origin to 3D Cursor), object location reset to 0,0,0 → freeze transforms → FBX. Factor/shear values are not given in the source — [Zenn (JP): Blender tornado VFX mesh](https://zenn.dev/animamococo5656/articles/264ebd9f7835c2)
- That same walkthrough writes vertex colour + alpha through a Geometry Nodes modifier template, then applies the GN modifier before FBX export — [Zenn](https://zenn.dev/animamococo5656/articles/264ebd9f7835c2)
- "Soulercoaster" (texture scrolled along a path mesh): start from a stretched poly plane with flat, straight UVs; "We want to scroll a texture along the mesh, not side to side". For tube-like paths a commenter recommends an open curved strip "about 1/3 the roundness of a cylinder" with a double-sided material to cut polycount and overdraw — [realtimevfx: VFX Basics – Mesh Soulercoasters](https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987)
- Sword slash as a **ring mesh** surrounding the character, with a texture panned along it and masked over time; edge fade hides the mesh silhouette. The author notes the size change could instead be baked into "a mesh shaped more like a slash" — [Cyanilux: Sword Slash Shader Breakdown](https://www.cyanilux.com/tutorials/sword-slash-shader-breakdown/)
- Kit shapes named as needing two-sided rendering because they are open/curved: hemisphere shells, open laser tubes, blade slashes, waterfall/ribbon meshes — [VibeUE VFX noise guide](https://www.vibeue.com/vfx/noise-textures)
- Roblox community practice: VFX meshes are simple Blender shapes (spheres, cones, "slashes") imported as MeshParts; a slash is commonly "a slashing flat sphere mesh with the slash texture on it"; tornado/wind meshes are rotated, scaled and faded with chained tweens — [Roblox VFX tutorial (third party)](https://robloxvfxtutorial.pages.dev/), [DevForum: Refined Slashing Visual Effect](https://devforum.roblox.com/t/refined-slashing-visual-effect/2740540), [DevForum: How to replicate that effect?](https://devforum.roblox.com/t/how-to-replicate-that-effect/1565684)
- A Roblox-specific Blender wind-streak recipe (modifier stack, all scriptable): cylinder rotated 90° and stretched, subdivided ×3 → **Vertex Weight Edit** (custom falloff curve, texture mask = Clouds, Global coords) → **Mask** modifier, threshold `0.419` (breaks the cylinder into streaks) → **Smooth**, Repeat `30` → **Simple Deform** above Smooth, Angle `360°`, Axis Z → export `.obj` → import as MeshPart — [DevForum: VFX Tutorial | ROBLOX](https://devforum.roblox.com/t/vfx-tutorial-roblox/872437)
- Verified primitive operators (Blender 5.3 docs), all with `calc_uvs=True` by default: `bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.0, depth=2.0, end_fill_type='NGON'|'NOTHING'|'TRIFAN')`, `primitive_cone_add(vertices=32, radius1=1.0, radius2=0.0, depth=2.0, end_fill_type=…)`, `primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0)`, `primitive_ico_sphere_add(subdivisions=2, radius=1.0)`, `primitive_circle_add(vertices=32, radius=1.0, fill_type='NOTHING')`, `primitive_torus_add(major_segments=48, minor_segments=12, major_radius=1.0, minor_radius=0.25, generate_uvs=True)`, `primitive_grid_add(x_subdivisions=10, y_subdivisions=10, size=2.0)` — [bpy.ops.mesh](https://docs.blender.org/api/current/bpy.ops.mesh.html)
- Verified modifier properties: `ScrewModifier`: `angle` (default 6.28319), `axis` ('Z'), `screw_offset` (0.0), `iterations` (1), `steps`/`render_steps` (16), `use_merge_vertices` (False; "screw offset must be zero"), `merge_threshold` (0.01), `use_smooth_shade` (True), `use_normal_calculate`, `use_normal_flip`, `use_object_screw_offset`, `object`, **`use_stretch_u` / `use_stretch_v`** ("Stretch the U/V coordinates between 0 and 1 when UVs are present") — [bpy.types.ScrewModifier](https://docs.blender.org/api/current/bpy.types.ScrewModifier.html)
- `SimpleDeformModifier`: `deform_method` in `'TWIST'|'BEND'|'TAPER'|'STRETCH'` (default TWIST), `deform_axis` (default 'X'), `angle` (default 0.785398 rad), `factor` (default 0.785398), `limits` (0.0, 1.0), `origin` (object), `lock_x/lock_y`, `vertex_group` — [bpy.types.SimpleDeformModifier](https://docs.blender.org/api/current/bpy.types.SimpleDeformModifier.html)
- Legacy curve object properties for curve+bevel ribbons: `bevel_depth` (0.0), `bevel_resolution` (default 4 = segments per quarter circle), `bevel_mode` `'ROUND'|'OBJECT'|'PROFILE'`, `bevel_object`, `extrude` (0.0, depth along local Z — a flat ribbon with `bevel_depth=0`), `taper_object`, `taper_radius_mode` `'OVERRIDE'|'MULTIPLY'|…`, `use_map_taper`, `use_fill_caps` (False), `fill_mode` `'FULL'|'BACK'|'FRONT'|'HALF'`, `resolution_u` (12), `twist_mode` `'Z_UP'|'MINIMUM'|'TANGENT'`, `bevel_factor_start/end`, `dimensions` `'2D'|'3D'` — [bpy.types.Curve](https://docs.blender.org/api/current/bpy.types.Curve.html)
- `bpy.ops.object.convert(target='MESH', keep_original=False, merge_customdata=True)` turns the curve into a mesh; `bpy.ops.object.modifier_apply(modifier='', merge_customdata=True, single_user=False)` — [bpy.ops.object](https://docs.blender.org/api/current/bpy.ops.object.html)
- `DecimateModifier`: `decimate_type` `'COLLAPSE'|'UNSUBDIV'|'DISSOLVE'`, `ratio` (1.0, collapse only), `angle_limit` (0.0872665 rad, planar only), `delimit` (set; lets UV seams be respected), `use_collapse_triangulate` — [bpy.types.DecimateModifier](https://docs.blender.org/api/current/bpy.types.DecimateModifier.html)

### Inferences
Shared method across all the sources: **every kit mesh is a deformed rectangular grid** (n_u segments along the flow direction × n_v segments across), kept evenly spaced, with the UV rectangle left un-deformed. That makes the whole kit one parametric function — the most robust headless route is to build vertices, faces, UVs and colours **directly in Python** (`mesh.from_pydata` + `uv_layers` + `color_attributes`) rather than via UI-oriented operators. Suggested recipes (all UNTESTED; counts are starting values of mine, not sourced):

| Shape | Position function for grid (u along flow, v across), u,v ∈ [0,1] | n_u × n_v start | Tris |
|---|---|---|---|
| Slash crescent (flat) | θ = θ0 + u·sweep (sweep 120–220°); r = R + (v−½)·W·taper(u), taper(u)=sin(πu)^0.6; z = 0 | 24 × 2 | 96 |
| Slash crescent (cupped/"bowl" slash) | as above plus z = H·(v−½)·… or tilt each cross-section 20–40° so it reads from the side | 24 × 3 | 144 |
| Full slash ring (Cyanilux style) | θ = 2πu, r = R + (v−½)·W; mask in texture/time | 32 × 1 | 64 |
| Shockwave disc (flat annulus) | θ = 2πu, r = lerp(R_in, R_out, v), z = 0 | 32 × 1 | 64 |
| Shockwave cylinder / flared band | θ = 2πu, z = v·H, r = R·(1 + flare·v²) | 32 × 2 | 128 |
| Dome / hemisphere shell | θ = 2πu, φ = v·π/2, p = R(cosφ cosθ, cosφ sinθ, sinφ) | 24 × 6 | ~276 |
| Cone / spike | θ = 2πu, z = v·H, r = R·(1−v)^k (k 1–2) | 8–12 × 3 | 48–72 |
| Tornado funnel | θ = 2πu, z = v·H, r = lerp(R_bot, R_top, v^k) + bulge; **shear UVs** (u += s·v, s 0.5–2) rather than twisting verts | 24 × 8 (Zenn uses 50 × 16 = 1,600 tris) | 384 |
| Spiral / helix ribbon | θ = 2π·turns·u, r = R(u), z = H·u; width W across v along the local Z or radial axis | (16·turns) × 1 | 32/turn |
| Open "⅓ tube" trail | path P(u) + arc of 120° cross-section | 16 × 3 | 96 |
| Lightning ribbon | polyline by midpoint displacement (4–5 levels), extruded to a strip; duplicate rotated 90° about the path ("cross strips") so it reads from any angle | 16 × 1 ×2 | 64 |
| Ground crack | 5–9 jagged strips radiating from the centre, each a tapered grid with u from centre outward; or a single quad carrying a crack alpha texture | 8 × 1 each | 16 each |
| Shard / rock chip | ico sphere `subdivisions=1` (20 tris) with seeded random per-vertex offset and non-uniform scale (e.g. 1 : 0.5 : 0.25); or a 3–5-sided cone/bicone | — | 6–40 |

Modifier-based alternatives (useful when a recipe should stay "Blender-native"):
- **Screw**: a single profile edge (2 verts along X, giving the ribbon width) + `ScrewModifier(axis='Z', angle=2π·turns, screw_offset=H, steps=16·turns, use_merge_vertices=False)` gives a helix ribbon; `screw_offset=0, angle=radians(180)` gives a slash arc; `angle=2π` gives a ring/disc/cylinder depending on profile orientation. Add a `SimpleDeformModifier('TAPER', deform_axis='Z')` for funnels.
- **Curve + extrude**: `curve.dimensions='3D'; curve.extrude=W/2; curve.bevel_depth=0` yields a flat ribbon along any spline; a `taper_object` curve gives tapered tips. Convert with `object.convert(target='MESH')`.
- **Geometry Nodes**: Arc / Spiral / Curve Circle → Resample Curve → Set Curve Radius → Curve to Mesh (see §3).
- Pivot rule of thumb (extends the Zenn step "origin to bottom centre"): slash → origin at the arc's centre of rotation (the character); ring/dome/tornado/crack → ground centre; spike → base centre; projectile cone/trail → head; shards → centroid. In direct-Python builds simply generate coordinates relative to the intended pivot so no `origin_set` call is needed.

### Gaps
- No fetched source publishes an itemised professional mesh kit with dimensions/segment counts (the Qbie Godot VFX kit page only says it contains "a number of meshes with different types of UV unwrapping and pivots" — [blog.sparkles.cafe](https://blog.sparkles.cafe/p/qbie-vfx-kit/)); the segment counts in the table are my own starting values.
- Gabriel Aguiar Prod, 1MAFX and VFX Apprentice material is video-only; no transcript or write-up with Blender mesh steps was found in search, so their specific methods are **not** represented here. The search only confirmed that Gabriel Aguiar has a Unity Shader Graph tornado tutorial, not a Blender mesh one.
- Whether legacy curve→mesh conversion and the Screw modifier emit a usable UV map on a faceless profile edge was not confirmed (see §2 Gaps).

---

## 2. How must UVs be laid out for scrolling textures, and how are tapered tips / soft edges achieved?

### Takeaway
Keep UVs as a straight, flat 0–1 rectangle with the flow direction on one axis (sources use either U or V — pick U-along-length and make it a project convention), put the seam where the texture tiles, and get tips/soft edges from the texture's alpha and a UV-space edge mask; vertex alpha is a secondary tool and, on Roblox specifically, does not affect texture transparency.

### Cited Findings
- UVs must be flat and straight along the mesh; fix for unwrapped meshes (Maya terms): 1) unitize UVs, 2) stitch edges, 3) lay out along U, 4) snap one side's vertices to the UV edge; "layout your uv's and then shrink them back down to fit in that 0-1 space" — [realtimevfx: Mesh Soulercoasters](https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987)
- For one-shot trails the texture is set to **clamp** rather than wrap and needs clean transparent borders, and the UV offset is animated from −1 to +1 over the lifetime so the streak enters and leaves the mesh — [realtimevfx: Mesh Soulercoasters](https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987)
- Slash mask maths on a 0–1 strip: `X = (UV.x − lerp(−Length, 1, Slash)) / Length`, sample a clamped slash texture with (X, UV.y), zero it outside 0 ≤ X ≤ 1. Edge fade: `saturate(1 − abs(UV − 0.5) · (2.7, 2))`, multiply the two components — the larger X factor makes the fade reach further along the ring. Noise is panned with offset X = −Time·NoiseSpeed (default 2) — [Cyanilux](https://www.cyanilux.com/tutorials/sword-slash-shader-breakdown/)
- "With one of them the width of the UV island is exactly 1 so it tiles perfectly"; spacing UV vertices further apart makes the texture repeat more often on that region and appear to move more slowly — i.e. UV density controls local scroll speed — [Math Roodhuizen: RiME-inspired waterfall breakdown](https://discover.therookies.co/2019/11/05/stylized-vfx-in-unity-a-rime-inspired-waterfall/)
- Slashes: use horizontal linear "1D U" UVs so a plain linear gradient can drive the slash; the tip falloff is `pow(gradient(U), TipFalloff)`; hemispheres and cylinders: scale UV islands slightly inside the 0–1 edges (Constrain to Image Bounds) to prevent edge clipping — [VibeUE VFX noise guide](https://www.vibeue.com/vfx/noise-textures)
- Tornado spiral via UV shear instead of geometric twist (pivot at the bottom row; whole island sheared) — [Zenn](https://zenn.dev/animamococo5656/articles/264ebd9f7835c2)
- Vertex-colour fade workflow: paint the vertices to fade black, export, multiply vertex colour into opacity in the material — [realtimevfx: Mesh fade in Maya to Unreal](https://realtimevfx.com/t/mesh-fade-in-maya-to-unreal/5079)
- Roblox: "Vertex color alpha just blends the vertex color with the underlying color of the MeshPart. It has no effect on texture colors or blending" (MaximumADHD, Dec 2023, community member, not staff) — [DevForum: Support per-vertex transparency in MeshParts](https://devforum.roblox.com/t/support-per-vertex-transparency-in-meshparts/1476120)
- Roblox EditableMesh stores normal, UV and colour (with transparency) per face corner, with `SetUV`, `SetVertexColor`, `SetVertexColorAlpha` — [Roblox EditableMesh reference](https://create.roblox.com/docs/reference/engine/classes/EditableMesh)
- Blender data API: `Mesh.uv_layers` (UV loop layers), `Mesh.color_attributes` (`AttributeGroupMesh`, `.new(name, type, domain)`, `active_color`, `active_color_name`, `default_color_name`, `render_color_index`); `Mesh.vertex_colors` is "Legacy… Deprecated, use color attributes instead" — [bpy.types.Mesh](https://docs.blender.org/api/current/bpy.types.Mesh.html), [bpy.types.AttributeGroupMesh](https://docs.blender.org/api/current/bpy.types.AttributeGroupMesh.html)

### Inferences
- Project convention to adopt (sources differ on axis: Cyanilux/VibeUE use U along the slash, the soulercoaster tutorial scrolls V): **U = along the flow/length, V = across the width, both exactly 0–1, row/column aligned.** With the grid construction of §1 this is free: `uv = (u·tilesU, v)`.
- Seams: on closed shapes (ring, cylinder, dome, tornado) the seam is the u=0/u=1 column. Because Blender stores UVs per face corner, vertices can stay welded while UVs are split, so no geometric gap. The seam is invisible only if the texture tiles in U; place it away from the default camera side (e.g. character's back).
- Three ways to get tapered tips / soft edges, in order of preference for Roblox:
  1. **Texture mask** — alpha fades to 0 at V=0 and V=1 and at the U ends (Cyanilux edge-fade formula can be baked into the texture). Works everywhere.
  2. **Geometric taper** — narrow the strip toward the ends (`taper(u)` in §1) while keeping UVs rectangular. The texture is squeezed with the geometry, giving a natural pointed tip. A fully pinched tip (width 0) produces degenerate triangles and affine-interpolation "zig-zag" distortion with only 1 cross segment; use n_v ≥ 2 or stop the taper at ~5 % width. (My reasoning, unsourced.)
  3. **Vertex alpha/colour gradient** — fine for engines with a vertex-colour-aware material; on Roblox treat it as tint only (see cited limitation) and bake the fade into the texture instead.
- Speed control: non-uniform u spacing (e.g. u' = u^1.5) makes a scrolling texture accelerate toward one end — a cheap way to get "fast head, slow tail" on slashes.
- For domes offer two UV variants as separate meshes, since Roblox mesh UV channel support beyond the first is unconfirmed: (a) cylindrical — U around, V pole→rim, for textures that sweep up/down the shell; (b) polar/top-down planar — for radial bursts.
- Minimal direct-Python builder (UNTESTED sketch; `'BYTE_COLOR'`/`'CORNER'` enum identifiers are from memory, **(unverified)** against the fetched pages):

```python
import bpy, math
def grid_mesh(name, nu, nv, pos, closed_u=False, tiles_u=1.0, alpha=lambda u, v: 1.0):
    verts, faces, cu = [], [], nu + (0 if closed_u else 1)
    for i in range(cu):
        for j in range(nv + 1):
            verts.append(pos(i / nu, j / nv))
    idx = lambda i, j: (i % cu) * (nv + 1) + j
    quads = [(i, j) for i in range(nu) for j in range(nv)]
    for i, j in quads:
        faces.append((idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    col = me.color_attributes.new("Col", 'BYTE_COLOR', 'CORNER')
    for poly, (i, j) in zip(me.polygons, quads):       # per-corner UVs: seam stays split
        corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        for li, (ci, cj) in zip(poly.loop_indices, corners):
            u, v = ci / nu, cj / nv
            uv.data[li].uv = (u * tiles_u, v)
            col.data[li].color = (1.0, 1.0, 1.0, alpha(u, v))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob
# slash crescent: 160 degree sweep, radius 3, width 1, tapered tips, pivot at arc centre
slash = grid_mesh("FX_Slash", 24, 2, lambda u, v: (
    (3 + (v - .5) * 1.0 * math.sin(math.pi * u) ** .6) * math.cos(math.radians(-80 + 160 * u)),
    (3 + (v - .5) * 1.0 * math.sin(math.pi * u) ** .6) * math.sin(math.radians(-80 + 160 * u)), 0.0))
```

### Gaps
- No source states a numeric UV inset for hemispheres/cylinders (VibeUE gives none).
- "UV pinching" (collapsing the UV island at the tip instead of the geometry) was asked about but no fetched source describes it; the VibeUE tip method is a shader power on U, not a UV edit.
- Whether Blender's legacy curve→mesh conversion writes a 0–1 UV map (U along the spline) automatically in 4.x/5.x was not confirmed; an older forum answer refers to a "Use UV for mapping" option on curves ([search summary of blenderartists thread](https://blenderartists.org/t/create-procedural-curb-with-sharp-corners-respecting-the-uv-map/1457879)). Treat as **(unverified)** and write UVs explicitly.
- `ScrewModifier.use_stretch_u/v` only act "when UVs are present"; whether a faceless profile edge can carry UVs into the screwed result is **(unverified)**.

---

## 3. Which Geometry Nodes / modifier setups generate these procedurally, how are they driven from bpy headless, and which 4.2–5.x API changes matter?

### Takeaway
Curve primitive → Resample → Set Curve Radius → Curve to Mesh (with a line profile) is the GN backbone for ribbons, and Screw/Simple Deform/Decimate cover the modifier route; from Python the important version facts are the 4.0 `NodeTree.interface` API, the 4.1 removal of mesh auto-smooth, `wm.obj_export` as the OBJ exporter, and that **FBX export is still `bpy.ops.export_scene.fbx` in 5.3 — there is no `wm.fbx_export`** (only `wm.fbx_import`).

### Cited Findings
- Curve to Mesh node inputs (current manual): `Curve`, `Profile Curve` ("When no profile is provided, each spline is converted into a chain of edges"), `Scale` (scales the profile at each curve point), `Fill Caps` (n-gon caps when the profile spline is cyclic), plus a **Miter Scale** panel with `Limit` (keeps apparent width around sharp turns). Output `Mesh` — [Blender manual: Curve to Mesh](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/curve/operations/curve_to_mesh.html)
- Arc node: inputs `Resolution`, `Radius`, `Start Angle`, `Sweep Angle`, `Connect Center`, `Invert Arc` (Radius mode); `Start/Middle/End`, `Offset Angle` (Points mode); property `mode` in `'POINTS'|'RADIUS'` (default RADIUS); output is a poly spline — [Blender manual: Arc node](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/curve/primitives/arc.html), [bpy.types.GeometryNodeCurveArc](https://docs.blender.org/api/current/bpy.types.GeometryNodeCurveArc.html)
- Set Curve Radius node: inputs `Curve`, `Selection`, `Radius` (per control point) — [Blender manual](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/curve/write/set_curve_radius.html)
- Node classes confirmed to exist in 5.3: `GeometryNodeCurveToMesh`, `GeometryNodeCurveSpiral`, `GeometryNodeCurveArc`, `GeometryNodeCurvePrimitiveCircle`, `GeometryNodeSetCurveRadius`, `GeometryNodeResampleCurve` (property `keep_last_segment`, default True), `GeometryNodeStoreNamedAttribute` (properties `data_type` default 'FLOAT', `domain` default 'POINT'), `GeometryNodeMeshCone` (`fill_type` default 'NGON'), `GeometryNodeMeshCylinder`, `GeometryNodeMeshUVSphere`, `GeometryNodeMeshIcoSphere`, `GeometryNodeMeshGrid`, `GeometryNodeTriangulate` — [Blender Python API (current)](https://docs.blender.org/api/current/bpy.types.GeometryNodeCurveToMesh.html), [StoreNamedAttribute](https://docs.blender.org/api/current/bpy.types.GeometryNodeStoreNamedAttribute.html)
- In the 5.3 docs `GeometryNodeTriangulate` no longer lists `quad_method`/`ngon_method` and `GeometryNodeResampleCurve` no longer lists `mode` as node properties (they were not found on the pages) — consistent with those options having moved to input sockets; scripts that set `node.mode = …` on these nodes will fail on 5.x — [GeometryNodeTriangulate](https://docs.blender.org/api/current/bpy.types.GeometryNodeTriangulate.html), [GeometryNodeResampleCurve](https://docs.blender.org/api/current/bpy.types.GeometryNodeResampleCurve.html)
- 4.0 breaking change: node group sockets moved from `tree.inputs/outputs.new()` to `tree.interface.new_socket(name=…, in_out='INPUT'|'OUTPUT', socket_type=…)`; "socket_type accepts only base socket type names, e.g. `NodeSocketFloat` but not `NodeSocketFloatFactor`"; also `interface.new_panel`, `interface.items_tree`, `item.item_type == 'SOCKET'` — [Blender 4.0 Python API release notes](https://developer.blender.org/docs/release_notes/4.0/python_api/), [bpy.types.NodeTreeInterface](https://docs.blender.org/api/current/bpy.types.NodeTreeInterface.html)
- Interface sockets expose a read-only `identifier` ("Unique identifier for mapping sockets"); 5.0 added lookup of tree interface items by identifier — [bpy.types.NodeTreeInterfaceSocket](https://docs.blender.org/api/current/bpy.types.NodeTreeInterfaceSocket.html), [Blender 5.0 Python API release notes](https://developer.blender.org/docs/release_notes/5.0/python_api/)
- `GeometryNodeTree.is_modifier` flag ("The node group is used as a geometry modifier", default False); `NodesModifier.node_group`, `.bakes`, `.bake_directory`, `.bake_target` (default 'PACKED'), `.node_warnings` (read-only collection — usable as a headless error check) — [bpy.types.GeometryNodeTree](https://docs.blender.org/api/current/bpy.types.GeometryNodeTree.html), [bpy.types.NodesModifier](https://docs.blender.org/api/current/bpy.types.NodesModifier.html)
- Bake operator: `bpy.ops.object.geometry_node_bake_single(session_uid=0, modifier_name='', bake_id=0)` — [bpy.ops.object](https://docs.blender.org/api/current/bpy.ops.object.html)
- 4.1 removed mesh Auto Smooth: `Mesh.use_auto_smooth` is absent from the 5.3 `Mesh` page; replacements are `Mesh.shade_smooth()`, `bpy.ops.object.shade_smooth(keep_sharp_edges=True)`, `bpy.ops.object.shade_smooth_by_angle(angle=0.523599)`, `bpy.ops.object.shade_auto_smooth(use_auto_smooth=True, angle=0.523599)` and a "Smooth By Angle" modifier — [Blender 4.1 Modeling release notes](https://developer.blender.org/docs/release_notes/4.1/modeling/), [bpy.ops.object](https://docs.blender.org/api/current/bpy.ops.object.html), [bpy.types.Mesh](https://docs.blender.org/api/current/bpy.types.Mesh.html)
- 5.0: several bundled Python modules were made private ("should not be used by scripts"); UV selection became shared across UV maps with new `.uv_select_vert/.uv_select_edge/.uv_select_face` attributes; `scene.node_tree` removed in favour of `scene.compositing_node_group` — [Blender 5.0 Python API release notes](https://developer.blender.org/docs/release_notes/5.0/python_api/)
- 4.5 added a new C++ FBX **importer** `bpy.ops.wm.fbx_import`; the old one was `bpy.ops.import_scene.fbx` and is planned for removal — [Blender 4.5 Pipeline & I/O release notes](https://developer.blender.org/docs/release_notes/4.5/pipeline_assets_io/)
- In the 5.3 `bpy.ops.wm` page `wm.obj_export`, `wm.ply_export` and `wm.fbx_import` exist; **`wm.fbx_export` does not**. `bpy.ops.export_scene.fbx` and `export_scene.gltf` are documented in 5.3 — [bpy.ops.wm](https://docs.blender.org/api/current/bpy.ops.wm.html), [bpy.ops.export_scene](https://docs.blender.org/api/current/bpy.ops.export_scene.html)
- A distro bug report shows a Blender 5.0 traceback `'ExportFBX' object has no attribute 'use_space_transform'`; cause (packaging vs general) is not established — [Red Hat Bugzilla 2452307](https://bugzilla.redhat.com/show_bug.cgi?id=2452307)

### Inferences
- GN chains per shape (node names verified above; socket wiring UNTESTED):
  - *Slash*: Arc (Radius mode, Resolution 24, Sweep 2.8 rad) → Set Curve Radius (Radius = float curve of Spline Parameter ▸ Factor) → Curve to Mesh (Profile = Curve Line from (0,0,−0.5) to (0,0,0.5), Scale = radius) — existing project doc §2.2 has the UV-capture part.
  - *Spiral/tornado ribbon*: Spiral node (rotations, start/end radius, height) → same tail.
  - *Ring/cylinder/dome/cone*: Mesh Circle/Cylinder/UV Sphere/Cone primitives (their `UV Map` output must be stored with Store Named Attribute, data type 2D vector, Face Corner domain, name `UVMap`) **(unverified socket details)**; for the dome delete the lower half by position.
  - *Shards*: Ico Sphere (subdivisions 1) → Set Position with Random Value offset → Transform with non-uniform scale; or Dual Mesh for chunkier facets ([Dual Mesh node](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/mesh/operations/dual_mesh.html)).
- Headless driving pattern: build the tree with `bpy.data.node_groups.new(name, 'GeometryNodeTree')`, set `tree.is_modifier = True`, add `interface.new_socket(...)` inputs/outputs, `ob.modifiers.new("GN", 'NODES').node_group = tree`, set inputs by socket identifier (`mod[item.identifier] = value` — long-standing pattern, **(unverified)** for 5.x where IDProperty handling changed), then realise with `ob.evaluated_get(depsgraph)` + `bpy.data.meshes.new_from_object(...)` rather than `bpy.ops.object.modifier_apply`, which needs an active object/context. Check `mod.node_warnings` afterwards.
- Because GN meshes carry UV/colour as generic attributes that must end up as a face-corner 2D-vector attribute and a colour attribute to be exported, and because node sockets/properties have shifted between 4.2 and 5.3 (see Triangulate/Resample finding), **direct mesh construction in Python (§2 sketch) is the lower-risk default for the mesh kit**; reserve GN for shapes that benefit from it (noise-displaced shards, branching lightning).
- Version guard recommendation: `if bpy.app.version >= (4, 0, 0)` use `tree.interface`; never touch `use_auto_smooth`; choose exporter by `hasattr(bpy.ops.wm, "fbx_export")` so a future C++ FBX exporter is picked up automatically, falling back to `export_scene.fbx`.

### Gaps
- The manual page for the Spiral curve primitive returned 404 at the guessed URL, so its socket names (Rotations, Start/End Radius, Height, Reverse) are from memory — **(unverified)**.
- I did not find a release note explicitly announcing a C++ FBX *exporter*; only its absence from the 5.3 operator list is verified.
- How GN modifier input values are best set from Python in 5.x (IDProperty changes in 5.0 "Update IDProperties") was not read in detail.
- `bmesh.ops.convex_hull` (a common way to make shard meshes from random points) was not verified against the 5.3 docs.

---

## 4. Recommended triangle counts for mobile-capable real-time use, and how to keep them low

### Takeaway
No source gives a numeric per-mesh VFX triangle budget; practitioner consensus is that overdraw and draw calls matter far more than triangles, so the practical rule is "as few segments as still look smooth at gameplay distance". Roblox's only hard number is 20,000 triangles per mesh — orders of magnitude above what a kit mesh needs.

### Cited Findings
- "Individual meshes can not exceed 20,000 triangles" — [Roblox Creator Hub: Mesh specifications](https://create.roblox.com/docs/art/modeling/specifications)
- Community reports put the 3D Importer per-mesh cap at ~20–21k triangles and 10k for older import paths; over-limit meshes may be auto-simplified by the importer — [DevForum: Exceed 10,000 triangle limit](https://devforum.roblox.com/t/exceed-10000-triangle-limit/1760555), [DevForum: 3D Importer full release](https://devforum.roblox.com/t/3d-importer-full-release/2057539)
- Realtime VFX forum view: polycount is not the main concern even on current mobile; draw calls and overdraw are. Rule of thumb: match the polygon density of the surrounding environment at similar distance and reduce until facets become visible — [realtimevfx: Vertex count in VFX](https://realtimevfx.com/t/vertex-count-in-vfx/17292)
- Godot's mobile guidance: don't worry about vertex count, but avoid concentrating vertices in a small screen area; overdraw = same pixel rendered more than once — [Godot docs: GPU optimization](https://docs.godotengine.org/en/stable/tutorials/performance/gpu_optimization.html)
- Mobile VFX practice: a mass of predictable particles can be replaced by one mesh with an animated noise texture; shape the mesh to the texture's silhouette to cut transparent area and overdraw — [PocketGamer.biz: VFX optimisation in midcore games](https://www.pocketgamer.biz/vfx-optimisation-in-midcore-games-commonly-overlooked-techniques-and-advanced-methods/)
- Open ⅓-round strips instead of full tubes reduce polycount and overdraw — [realtimevfx: Mesh Soulercoasters](https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987)
- Reference data point: the Zenn tornado cylinder is 50 × 16 quads = 1,600 triangles — [Zenn](https://zenn.dev/animamococo5656/articles/264ebd9f7835c2)
- Roblox importer's *Make Double Sided* is flagged as "more performance-intensive" — [Roblox Creator Hub: 3D Importer](https://create.roblox.com/docs/art/modeling/3d-importer)

### Inferences
- Proposed project budgets (mine, **unverified**, derived from the above): flat slash/ring/disc 50–150 tris; cylinder/tornado/dome 150–600; spike/cone 30–100; shard 6–40 each; whole effect's meshes together well under 5k. Angular smoothness is the driver: 24–32 segments per full circle, 12–16 per 180° arc.
- Keep counts low by: choosing n_u/n_v parametrically (no Subdivision Surface); 1 cross segment unless a taper/cup needs 2–3; no end caps (`end_fill_type='NOTHING'`); single-sided geometry + engine double-sided flag instead of duplicated back faces; `DecimateModifier('COLLAPSE', ratio=…)` only for organic shards (set `delimit={'UV'}` to protect seams — enum value **(unverified)**).
- Overdraw matters more for stacked additive shells (domes inside domes): limit concentric layers to 2–3 and trim mesh area to the visible part of the texture.

### Gaps
- No Roblox-published guidance on triangle or overdraw budgets for effect meshes on mobile was found.
- No vertex-count limit, file-size limit or bounding-size limit for imported meshes appears on the fetched Roblox pages.

---

## 5. Export settings (FBX/OBJ/glTF) and what Roblox Studio's importer accepts and requires

### Takeaway
Use `bpy.ops.export_scene.fbx` (or glTF) with modifiers applied, triangulation on, normals-only smoothing and "FBX Units Scale"; Roblox imports `.fbx`, `.obj`, `.gltf/.glb`, caps a mesh at 20,000 triangles, reads vertex colours from FBX/glTF, and — critically for this project — has **no native UV-scroll property for MeshParts**, so "scrolling texture on a mesh" must be re-thought for Roblox (spin/scale/fade the mesh, EditableMesh UV writes, or flipbook textures).

### Cited Findings
- FBX exporter signature in 5.3 (defaults): `bpy.ops.export_scene.fbx(filepath='', use_selection=False, use_visible=False, use_active_collection=False, collection='', global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', use_space_transform=True, bake_space_transform=False, object_types={'ARMATURE','CAMERA','EMPTY','LIGHT','MESH','OTHER'}, use_mesh_modifiers=True, use_mesh_modifiers_render=True, mesh_smooth_type='OFF', colors_type='SRGB', prioritize_active_color=False, use_subsurf=False, use_mesh_edges=False, use_tspace=False, use_triangles=False, use_custom_props=False, add_leaf_bones=True, …, bake_anim=True, …, path_mode='AUTO', embed_textures=False, batch_mode='OFF', use_metadata=True, axis_forward='-Z', axis_up='Y')` — [bpy.ops.export_scene](https://docs.blender.org/api/current/bpy.ops.export_scene.html)
- Enum meanings: `apply_scale_options` in `'FBX_SCALE_NONE'` (All Local), `'FBX_SCALE_UNITS'` (FBX Units Scale), `'FBX_SCALE_CUSTOM'`, `'FBX_SCALE_ALL'`; `mesh_smooth_type` `'OFF'` = "Normals Only" ("prefer 'Normals Only' option if your target importer understands custom normals"), `'FACE'`, `'EDGE'`, `'SMOOTH_GROUP'`; `colors_type` `'NONE'|'SRGB'|'LINEAR'`; `prioritize_active_color`: "Make sure active color will be exported first… some other software can discard other color attributes besides the first one"; `bake_space_transform` is flagged "experimental… known to be broken with armatures/animations"; `use_tspace` "will only work correctly with tris/quads only meshes" — [bpy.ops.export_scene](https://docs.blender.org/api/current/bpy.ops.export_scene.html)
- OBJ exporter: `bpy.ops.wm.obj_export(filepath='', forward_axis='NEGATIVE_Z', up_axis='Y', global_scale=1.0, apply_modifiers=True, apply_transform=True, export_eval_mode='DAG_EVAL_VIEWPORT', export_selected_objects=False, export_uv=True, export_normals=True, export_colors=False, export_materials=True, export_pbr_extensions=False, path_mode='AUTO', export_triangulated_mesh=False, export_curves_as_nurbs=False, export_object_groups=False, export_material_groups=False, export_vertex_groups=False, export_smooth_groups=False, smooth_group_bitflags=False, collection='')` — [bpy.ops.wm](https://docs.blender.org/api/current/bpy.ops.wm.html)
- glTF exporter (relevant args, 5.3 defaults): `export_format=''` (set `'GLB'`), `export_texcoords=True`, `export_normals=True`, `export_tangents=False`, `export_materials='EXPORT'`, `export_vertex_color='MATERIAL'`, `export_vertex_color_name='Color'`, `export_all_vertex_colors=True`, `export_active_vertex_color_when_no_material=True`, `export_attributes=False`, `use_selection=False`, `export_yup=True`, `export_apply=False` (modifiers), `export_animations=True`, `export_gn_mesh=False` — [bpy.ops.export_scene](https://docs.blender.org/api/current/bpy.ops.export_scene.html)
- Roblox's documented Blender FBX settings: Path Mode = Copy + Embed Textures; Transform ▸ **Apply Scalings = FBX Unit Scale**; Armature ▸ Add Leaf Bones off; Bake Animation off unless exporting animation. (A screenshot caption mentions Transform Scale `.01`, but the text does not prescribe it.) — [Roblox Creator Hub: Export requirements](https://create.roblox.com/docs/art/modeling/export-requirements)
- Roblox importer accepts meshes as `.fbx`, `.obj`, `.gltf` (and `.glb`); images `.png .jpg .gif .tga .bmp`. File settings and defaults: *Import Only As Model* (on), *Upload to Roblox* (on), *Add to Workspace* (on), *Insert Using Scene Position* (off), *Set Pivot to Scene Origin* (on), *Anchored* (off), *World Forward* = Front, *World Up* = Top, *Scale Unit* = Studs, *Merge Meshes* (off), *Invert Negative Faces* (off). Per-object: *Use Imported Pivot* (on), **Make Double Sided** (off), **Ignore Vertex Colors** (off). The page notes `.fbx` and `.gltf` support vertex colours — [Roblox Creator Hub: 3D Importer](https://create.roblox.com/docs/art/modeling/3d-importer)
- Roblox general mesh spec: ≤ 20,000 triangles per mesh; it also says geometry should be watertight with "no exposed holes or backfaces", avoid n-gons, and not be zero-thickness — written for props/avatars — [Roblox Creator Hub: Mesh specifications](https://create.roblox.com/docs/art/modeling/specifications)
- Image uploads are capped at 1024×1024 — [Roblox texture specifications](https://create.roblox.com/docs/art/modeling/texture-specifications)
- Vertex colours reach Roblox via FBX (community answer); multi-material meshes do not survive import — split, vertex-paint, or bake to one texture — [DevForum: Can you import a single mesh with different colours?](https://devforum.roblox.com/t/can-you-import-a-single-mesh-with-different-colours/357783)
- Scrolling a texture over a MeshPart's own UVs: a Feb 2024 feature request asks for a "UV offset" property because none exists. Options listed there: `Texture` instance offsets (projected by face normal, not by mesh UVs), `MeshPart.TextureID` (follows UVs, but animating needs one image per frame), Beams (z-fighting, segment limits), and **EditableMesh `SetUV` every frame** (the only method shown working on curved surfaces; scripted; API "subject to change"). No staff reply — [DevForum: Scrollable textures for MeshParts](https://devforum.roblox.com/t/scrollable-textures-for-meshparts/2820890)
- Posters disagree whether a `Texture` instance can use a MeshPart's custom UVs ("Textures cannot use the Meshpart's UV's, only the roblox-generated UVs"); `OffsetStudsU/V` do not work on SpecialMeshes — [DevForum: How can a mesh texture be animated?](https://devforum.roblox.com/t/how-can-a-mesh-texture-be-animated/1707980); contradicted in part by a third-party guide claiming texture Offset scripting scrolls a MeshPart texture — [robloxvfxtutorial.pages.dev](https://robloxvfxtutorial.pages.dev/)
- A SurfaceAppearance ColorMap was reported not to respect baked vertex colours in Overlay or Transparency alpha modes — [DevForum: SurfaceAppearance ColorMap does not respect baked vertex colors](https://devforum.roblox.com/t/surfaceappearence-colormap-does-not-respect-baked-vertex-colors/985602)
- Roblox can also export glTF from Studio (beta), including vertex colours but no animation — [Roblox Creator Hub: glTF export](https://create.roblox.com/docs/art/modeling/gltf-export)

### Inferences
- Suggested FBX call for kit meshes (UNTESTED; values chosen from the verified options plus Roblox's "FBX Unit Scale" instruction):
  `bpy.ops.export_scene.fbx(filepath=p, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', use_triangles=True, colors_type='SRGB', prioritize_active_color=True, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', add_leaf_bones=False, bake_anim=False, axis_forward='-Z', axis_up='Y', path_mode='COPY', embed_textures=True)`.
  Requires a selection → in background mode select via `ob.select_set(True)` and `bpy.context.view_layer.objects.active = ob`, or use the `collection=` argument.
- glTF alternative: `bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False)` — `'ACTIVE'` enum value **(unverified)**; default `'MATERIAL'` only exports colours a material uses.
- OBJ is the simplest and what Roblox tutorials use, but set `export_triangulated_mesh=True`, `export_materials=False`; OBJ vertex colours (`export_colors`) are a non-standard extension and the Roblox importer page only credits FBX/glTF with colour support, so don't rely on OBJ for colours.
- The Roblox "watertight / no zero thickness" rules conflict with standard VFX practice (open single-sided strips). The importer's *Make Double Sided* option and community slash meshes ("flat sphere mesh") indicate open meshes do import; treat the rule as guidance for solid props, but test one open strip early. **(unverified by an official statement)**
- Scale: with *Scale Unit = Studs* the mapping of Blender metres to studs depends on the FBX unit scale handling; calibrate once by exporting a 1 m cube and reading the imported MeshPart `Size`, then store the factor in the recipe config instead of hard-coding one.
- Design consequence for the project: since Roblox lacks a material-level UV pan, kit meshes for Roblox should be designed so that **object-space animation reads as texture flow** — rotate rings/tornados about their axis (a rotating cylinder with a spiral texture *is* a scrolling texture), sweep slash crescents by rotation + non-uniform scale, tween Transparency for fades, and swap `TextureID` across a few frames for erosion. Keep the strict 0–1 strip UVs anyway so the same meshes work with EditableMesh `SetUV` scrolling and in other engines.
- Bake colour/glow into the texture rather than vertex colours; use vertex colours only as a tint under a texture-less MeshPart.

### Gaps
- No official Roblox statement found on: number of UV channels kept on import, maximum mesh dimensions, vertex-count limits, or whether sRGB vs linear FBX vertex colours are expected (`colors_type`).
- Roblox's importer documentation does not state the Blender axis settings to use; `axis_forward='-Z', axis_up='Y'` is Blender's FBX default, not a Roblox-confirmed value.
- Whether `Decal`/`Texture`/`SurfaceAppearance` instances follow a MeshPart's custom UVs is disputed in the fetched threads and should be tested in Studio.
- Current (Dec 2026) status of EditableMesh publishing/permissions was not checked; the fetched posts are from 2023–2024.

---

## 6. How do professional real-time VFX tutorials build slash and tornado meshes? (shared method)

### Takeaway
The shared method is: simple evenly-subdivided base shape → flat 0–1 UV strip aligned with the motion → all animation (pan, erosion, twist, tip fade) in texture/shader space → clean normals, pivot at the effect's logical anchor, modifiers applied on a duplicate before export. Named-creator specifics (Gabriel Aguiar, 1MAFX, VFX Apprentice) could not be extracted because their content is video-only.

### Cited Findings
- Tornado: subdivided cone/cylinder, twist in shader or by UV shear, displacement in shader so one mesh is reusable — [realtimevfx tornado thread](https://realtimevfx.com/t/how-do-you-make-your-tonado-meshes/20420), [Zenn](https://zenn.dev/animamococo5656/articles/264ebd9f7835c2)
- Production hygiene from the Zenn workflow: keep the modifier stack live on a source object, **duplicate → apply modifiers → Set Normals from Faces → move origin → zero location → freeze transforms → export**; preview with a UV checker material (and a mirrored checker to catch flipped faces) — [Zenn](https://zenn.dev/animamococo5656/articles/264ebd9f7835c2)
- Slash: ring/arc mesh, U along the swing, clamped slash texture slid along U by a 0→1 "Slash" parameter, UV-space edge fade, panned noise for breakup, smoothstep cutoff (Step default (0, 0.1)), intensity ×20 into a two-colour lerp — [Cyanilux](https://www.cyanilux.com/tutorials/sword-slash-shader-breakdown/)
- Trails: flat strip, texture offset −1 → +1 over lifetime, clamp addressing, scale/squash the mesh for variation — [realtimevfx: Mesh Soulercoasters](https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987)
- An 80.lv feature on Gabriel Aguiar's Unity tornado and a UE5 Niagara community tutorial ("Torus Mesh, Erode & Dynamic Params") exist, confirming mesh + erosion + panning as the common pattern, but neither was fetched for details — [80.lv: Creating a tornado in Unity](https://80.lv/articles/creating-a-tornado-in-unity/), [Unreal forums community tutorial](https://forums.unrealengine.com/t/community-tutorial-simple-stylized-tornado-vfx-in-ue5-niagara-torus-mesh-erode-dynamic-params/2835257)

### Inferences
- Engine-agnostic checklist every kit recipe should enforce automatically: (1) grid topology, quads, even spacing; (2) UV strip exactly 0–1, U = flow; (3) seam on the far side; (4) no caps; (5) normals recalculated, smooth shading; (6) origin at anchor, transforms applied (`bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)`); (7) triangulate at export; (8) a self-check pass that asserts UV bounds, triangle count ≤ budget, no zero-area faces.
- For Roblox, the "shader" half of each tutorial has to be translated into texture authoring (bake the slash mask, edge fade and noise breakup into the PNG / a short flipbook) plus tweened transforms — this is where the project's existing flipbook pipeline and the mesh kit meet.

### Gaps
- No transcript/write-up source for Gabriel Aguiar Prod, 1MAFX, Jason Keyser/VFX Apprentice, CGHOW or Stylized Station mesh-modelling steps; their methods are unrepresented beyond the general pattern. A follow-up with video transcripts would be needed.
- Lightning-ribbon, ground-crack and debris meshes: no dedicated tutorial source was found; recipes for them in §1 are entirely my own inference.
