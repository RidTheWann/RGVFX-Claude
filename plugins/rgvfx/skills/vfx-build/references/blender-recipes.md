# Blender recipes

Module: `recipes/blender/rgvfx_bl.py` (needs `rgvfx_sheet.py` beside it). Blender 5.2+. Grayscale output: colour comes from the Roblox `ColorSequence`.

## Run one job through MCP

Send this through `execute_blender_code`, with one job object copied from `jobs.json`:

```python
import sys, json, importlib
sys.path.insert(0, r"<skill>/recipes/blender")
import rgvfx_bl; importlib.reload(rgvfx_bl)
result = rgvfx_bl.run_job(JOB)        # JOB = one entry of jobs.json "blender"
print(json.dumps(result))
```

`run_job` does: version check, scene setup, build, render frames, pack sheet. It works in its own scene `RGVFX_<effect_id>`; the user's scene and render settings are untouched. Re-running replaces the previous build.

Report: `{"ok", "element", "frames", "frames_dir", "sheet": {"path", "size_px", "grid", "frames", "bg", "max_extent_fraction"}, "fits"}`. `fits` false means content is too close to the cell edge and will clip. On failure: `{"ok": false, "error": ...}`.

## Meshes

Each entry of `jobs.json` `meshes` is one call:

```python
import sys; sys.path.insert(0, r"<skill>/recipes/blender")
import rgvfx_mesh, json
print(json.dumps(rgvfx_mesh.run_mesh_job(JOB)))   # JOB = one entry of jobs.json "meshes"
```

The mesh is built from vertex and UV arrays in the scene `RGVFX_<effect_id>`, exported as FBX (Y up, triangulated, vertex colour `Col` with alpha on the soft tips) and removed again. The report gives `ok`, `file`, `verts`, `tris`, `uv_in_01` and the bounding box. Parameters a shape does not take are listed in `ignored_params`. In Studio, import with double-sided rendering on; `Size` in the spec sets the final size, so the import scale does not matter.

## Run in the background (long jobs or no MCP)

```
blender -b --factory-startup --python-expr "import sys,json; sys.path.insert(0, r'<skill>/recipes/blender'); import rgvfx_bl; print(json.dumps(rgvfx_bl.run_job(json.load(open(r'<job.json>')))))"
```

## Job fields

| Field | Meaning |
|---|---|
| `effect_id`, `element` | spec id; one of the elements below |
| `grid` | 1, 2, 4 or 8 cells per side |
| `file` | sheet file name (from `texture.file`) |
| `out_dir` | absolute folder, normally `<handoff>/blender` |
| `cfg.cell_px` | `size_px / grid` |
| `cfg.frames` | frames to render, at most `grid * grid` |
| `cfg.bg` | `black` (additive, opaque sheet) or `rgba` (alpha blend, straight alpha, edge-dilated) |
| `cfg.samples`, `cfg.engine` | Cycles samples (default 16); `CYCLES` (default) or `BLENDER_EEVEE`. A background run always uses Cycles: EEVEE without a display can abort Blender |
| `cfg.seed`, `cfg.hold` | shape variation; hold each drawing for N frames (`lightning`, `speed_lines`, `toon_fire`, `impact_splat`) |
| `cfg.gain` | intensity multiplier |

## Elements

| Element | Looks like | Animation | Extra cfg |
|---|---|---|---|
| `slash_arc` | crescent, brightest at the leading edge | sweeps in over the first half, erodes from the tail over the last 40%, last frame empty | `arc_deg` (150) |
| `shockwave_ring` | thin ring, crisp outer edge | radius 0.2 to 0.85 ease-out, thins and fades | - |
| `glow_orb` | soft radial glow | gentle seamless pulse | `pulse` (true) |
| `spark_streak` | thin tapered streak along X, bright head | static | - |
| `star_flash` | four-point star with a core | frame-based: peak on frame 2, gone by frame 6 | - |
| `erosion_puff` | noisy puff that grows and erodes away | threshold erosion, last frame empty | `seed`, `noise_scale` |

Toon and tiling elements (all rendered and inspected headless on Cycles CPU):

| Element | Looks like | Animation | Extra cfg |
|---|---|---|---|
| `ring_toon` | hard-edged ring | expands ease-out, breaks into gaps | `seed` |
| `glint` | sharp four-point twinkle | grows and shrinks, empty at both ends | - |
| `impact_splat` | spiky cel burst | grows, hollows out to flying tips | `spikes` (16), `seed`, `hold` (1) |
| `toon_smoke` | two-tone cel puff | grows and erodes, last frame nearly empty | `seed` |
| `toon_fire` | three-tone cel flame | exact loop | `hold` (1; 2 = on twos) |
| `lightning` | jagged bolt, two branches | redrawn every `hold` frames, thins out; every fourth cell from the third is blank (flicker) | `seed`, `hold` (1), `blank` (true) |
| `ground_crack` | cracks from the centre | spread outward, stay | `seed` |
| `magic_circle` | rings, hexagram, rune band | draws itself round, complete at 64% | `seed` |
| `aura_loop` | banded energy blob | exact loop | `loop_radius` (0.35) |
| `ripple_loop` | concentric rings | exact loop, travel outward | `rings` (3) |
| `scorch` | ragged burnt patch | static | - |
| `trail_fire` | flame strip, head at the right edge | static, fills the cell | `seed` |
| `tile_streaks`, `tile_bands`, `tile_caustic` | scroll textures that tile along U | static, fill the cell | `seed` (`tile_streaks`) |
| `lightning_tile` | jagged bolt that tiles along U | one variant per frame | `seed` |
| `speed_lines` | radial focus lines | redrawn every `hold` frames, fills the cell | `lines` (56), `hold` (2) |

Elements that fill the cell skip the 90% mask and always report `fits: true`. The tiling ones are packed without padding, so the left and right edges still join. Use cells of 256 px or more for `magic_circle`, `speed_lines` and `impact_splat`.

Do not add simulation bakes (smoke, fluid) to a recipe: a failed bake can abort Blender with no Python error. Every recipe here is a shader expression.

For a single frame (`frames: 1`) pick the moment with `cfg.t` (0..1), or `cfg.frame` for `star_flash`.

## Fixed settings (do not change)

30 fps; orthographic camera, content inside 90% of the cell; view transform `Standard` (AgX would wash out game textures); 8-bit RGBA PNG; frame 0 in the top-left cell, row-major; 2 px transparent (or black) padding per cell.

Other helpers: `check_version()`, `setup_scene(cfg)`, `build_<element>(cfg)`, `render_frames(out_dir, effect_id)`, `pack_sheet(paths, grid, out_path, bg=...)`, `clear_effect(effect_id)`.
