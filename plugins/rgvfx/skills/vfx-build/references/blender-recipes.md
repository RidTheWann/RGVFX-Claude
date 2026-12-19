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
| `cfg.samples`, `cfg.engine` | Cycles samples (default 16), `CYCLES` or `BLENDER_EEVEE` |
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

For a single frame (`frames: 1`) pick the moment with `cfg.t` (0..1), or `cfg.frame` for `star_flash`.

## Fixed settings (do not change)

30 fps; orthographic camera, content inside 90% of the cell; view transform `Standard` (AgX would wash out game textures); 8-bit RGBA PNG; frame 0 in the top-left cell, row-major; 2 px transparent (or black) padding per cell.

Other helpers: `check_version()`, `setup_scene(cfg)`, `build_<element>(cfg)`, `render_frames(out_dir, effect_id)`, `pack_sheet(paths, grid, out_path, bg=...)`, `clear_effect(effect_id)`.
