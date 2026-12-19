"""Runs inside Blender: `blender -b --factory-startup -P tests/blender_runner.py -- JOB.json`.

JOB.json = {"calls": [{"fn": "<rgvfx_bl function>", "args": [...]}, ...], "result_path": "..."}
Special fn "_sheet_stats" (args: [path, grid]) returns per-cell statistics of a sheet.
Writes {"ok": bool, "results": [...], "error": str?} to result_path.
"""
import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "rgvfx" / "skills" / "vfx-build" / "recipes" / "blender"))


def _sheet_stats(path, grid):
    import rgvfx_bl
    px = rgvfx_bl._load_pixels(path)
    cell = px.shape[0] // grid
    cells = []
    for i in range(grid * grid):
        row, col = divmod(i, grid)
        tile = px[row * cell:(row + 1) * cell, col * cell:(col + 1) * cell]
        cells.append({"mean_alpha": float(tile[..., 3].mean()),
                      "max_rgb": float(tile[..., :3].max()),
                      "mean_rgb": float(tile[..., :3].mean())})
    return {"size_px": int(px.shape[0]), "alpha_min": float(px[..., 3].min()),
            "alpha_max": float(px[..., 3].max()), "cells": cells}


def main():
    job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
    out = {"ok": True, "results": []}
    try:
        import rgvfx_bl
        for call in job["calls"]:
            fn = _sheet_stats if call["fn"] == "_sheet_stats" else getattr(rgvfx_bl, call["fn"])
            out["results"].append(fn(*call.get("args", [])))
    except Exception:
        out["ok"] = False
        out["error"] = traceback.format_exc()
    Path(job["result_path"]).write_text(json.dumps(out))


main()
