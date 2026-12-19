"""Headless Blender tests for the flipbook recipes (Task 7). Run with `pytest -m slow`."""
import json
import shutil
import subprocess

import pytest

from conftest import ROOT

pytestmark = pytest.mark.slow
BLENDER = shutil.which("blender")


def run_calls(tmp_path, calls):
    if BLENDER is None:
        pytest.fail("blender not on PATH (Blender 5.2+ is required for slow tests)")
    job = tmp_path / "job.json"
    result = tmp_path / "result.json"
    job.write_text(json.dumps({"calls": calls, "result_path": str(result)}))
    proc = subprocess.run(
        [BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "tests" / "blender_runner.py"),
         "--", str(job)], capture_output=True, text=True, timeout=600)
    assert result.exists(), proc.stdout[-2000:] + proc.stderr[-2000:]
    out = json.loads(result.read_text())
    assert out["ok"], out.get("error")
    return out["results"]


def job(tmp_path, element, bg="black", grid=4, **cfg):
    cfg = {"cell_px": 128, "bg": bg, "samples": 8, **cfg}
    return {"effect_id": f"test_{element}", "element": element, "cfg": cfg,
            "out_dir": str(tmp_path / "out"), "grid": grid}


def test_version_check(tmp_path):
    (res,) = run_calls(tmp_path, [{"fn": "check_version"}])
    assert res["ok"] and res["version"].startswith("5.")


def test_slash_arc_sheet(tmp_path):
    j = job(tmp_path, "slash_arc", bg="rgba")
    res, stats = run_calls(tmp_path, [
        {"fn": "run_job", "args": [j]},
        {"fn": "_sheet_stats", "args": [str(tmp_path / "out" / "slash_arc_4x4.png"), 4]}])
    assert res["ok"] and res["frames"] == 16
    assert res["sheet"]["size_px"] == 512 == stats["size_px"]
    assert 0.3 < res["sheet"]["max_extent_fraction"] <= 0.9
    cells = stats["cells"]
    assert cells[0]["mean_alpha"] != cells[5]["mean_alpha"]      # animated
    assert cells[15]["mean_alpha"] < 0.002                        # ends empty: no popping
    assert max(c["mean_alpha"] for c in cells) > 0.01


def test_star_flash_black_bg(tmp_path):
    j = job(tmp_path, "star_flash")
    res, stats = run_calls(tmp_path, [
        {"fn": "run_job", "args": [j]},
        {"fn": "_sheet_stats", "args": [str(tmp_path / "out" / "star_flash_4x4.png"), 4]}])
    assert res["ok"]
    assert stats["alpha_min"] == 1.0
    assert stats["cells"][1]["max_rgb"] > 0.8        # peak at frame 2
    assert stats["cells"][5]["max_rgb"] < 0.02       # gone by frame 6


def test_idempotent_rerun(tmp_path):
    j = job(tmp_path, "slash_arc")
    _, first, _, second = run_calls(tmp_path, [
        {"fn": "run_job", "args": [j]}, {"fn": "count_tagged"},
        {"fn": "run_job", "args": [j]}, {"fn": "count_tagged"}])
    assert first == second == 2      # camera + element


def test_clear_effect(tmp_path):
    j = job(tmp_path, "glow_orb")
    _, removed, left = run_calls(tmp_path, [
        {"fn": "run_job", "args": [j]},
        {"fn": "clear_effect", "args": ["test_glow_orb"]}, {"fn": "count_tagged"}])
    assert removed == 2 and left == 0


@pytest.mark.parametrize("element,bg,grid", [
    ("shockwave_ring", "rgba", 4), ("glow_orb", "black", 4),
    ("spark_streak", "black", 1), ("erosion_puff", "rgba", 4)])
def test_each_element_renders(tmp_path, element, bg, grid):
    (res,) = run_calls(tmp_path, [{"fn": "run_job", "args": [job(tmp_path, element, bg, grid)]}])
    assert res["ok"] and res["fits"]
    assert 0.3 < res["sheet"]["max_extent_fraction"] <= 0.9


def test_unknown_element_reports(tmp_path):
    (res,) = run_calls(tmp_path, [{"fn": "run_job", "args": [job(tmp_path, "nope")]}])
    assert res["ok"] is False and "slash_arc" in res["known"]


TOON = ["toon_fire", "toon_smoke", "lightning", "ground_crack", "scorch", "ring_toon",
        "ripple_loop", "glint", "magic_circle", "impact_splat", "aura_loop"]
FULL_CELL = ["tile_streaks", "tile_bands", "tile_caustic", "trail_fire", "lightning_tile",
             "speed_lines"]


@pytest.mark.parametrize("element", TOON)
def test_toon_element_renders(tmp_path, element):
    j = job(tmp_path, element, grid=2, cell_px=64)
    res, stats = run_calls(tmp_path, [
        {"fn": "run_job", "args": [j]},
        {"fn": "_sheet_stats", "args": [str(tmp_path / "out" / f"{element}_2x2.png"), 2]}])
    assert res["ok"] and res["fits"] and res["engine"] == "CYCLES"
    assert res["sheet"]["max_extent_fraction"] <= 0.92           # 64 px cells quantise the edge
    assert max(c["max_rgb"] for c in stats["cells"]) > 0.5       # something is drawn


@pytest.mark.parametrize("element", FULL_CELL)
def test_full_cell_element_renders(tmp_path, element):
    j = job(tmp_path, element, grid=1, cell_px=128)
    res, stats = run_calls(tmp_path, [
        {"fn": "run_job", "args": [j]},
        {"fn": "_sheet_stats", "args": [str(tmp_path / "out" / f"{element}_1x1.png"), 1]}])
    assert res["ok"] and res["fits"]
    assert 0.01 < stats["cells"][0]["mean_rgb"] < 0.9            # neither empty nor a flat fill


def test_tiling_texture_wraps(tmp_path):
    """The left and right columns differ no more than two neighbouring columns do."""
    j = job(tmp_path, "tile_streaks", grid=1, cell_px=128)
    _, wrap = run_calls(tmp_path, [
        {"fn": "run_job", "args": [j]},
        {"fn": "_wrap_stats", "args": [str(tmp_path / "out" / "tile_streaks_1x1.png")]}])
    assert wrap["wrap"] <= wrap["adjacent"] * 2.0 + 0.005


def test_fire_loop_closes(tmp_path):
    """Last-to-first frame step is no bigger than an ordinary frame step."""
    j = job(tmp_path, "toon_fire", grid=4, cell_px=64)
    _, loop = run_calls(tmp_path, [
        {"fn": "run_job", "args": [j]},
        {"fn": "_loop_stats", "args": [str(tmp_path / "out" / "toon_fire_4x4_frames")]}])
    assert loop["last_first"] <= loop["adjacent"] * 1.5 + 0.005


def test_background_run_never_uses_eevee(tmp_path):
    j = job(tmp_path, "glint", grid=2, cell_px=64, engine="BLENDER_EEVEE")
    (res,) = run_calls(tmp_path, [{"fn": "run_job", "args": [j]}])
    assert res["ok"] and res["engine"] == "CYCLES"


def test_lightning_flickers_through_blank_cells(tmp_path):
    """Cell 3 of a 2x2 lightning sheet is a blank flicker cell; cells 1-2 are drawn
    (the last cell has faded out by design)."""
    j = job(tmp_path, "lightning", grid=2, cell_px=64)
    _, stats = run_calls(tmp_path, [
        {"fn": "run_job", "args": [j]},
        {"fn": "_sheet_stats", "args": [str(tmp_path / "out" / "lightning_2x2.png"), 2]}])
    peaks = [c["max_rgb"] for c in stats["cells"]]
    assert peaks[2] < 0.02 and min(peaks[0], peaks[1]) > 0.3, peaks


def test_mesh_kit_exports_fbx(tmp_path):
    """Every mesh recipe exports an FBX with UVs in 0..1 and no degenerate faces,
    and leaves nothing behind in the file."""
    calls = [{"fn": "rgvfx_mesh.run_mesh_job", "args": [{"effect_id": "t", "mesh": name,
              "params": {"sweep_deg": 140}, "out_dir": str(tmp_path / "m"), "file": f"{name}.fbx"}]}
             for name in ("slash_arc", "ring", "ring_radial", "dome", "spike", "tornado",
                          "helix_ribbon", "shard")]
    for res in run_calls(tmp_path, calls):
        assert res["ok"] and res["uv_in_01"] and res["degenerate_faces"] == 0, res
        assert res["bytes"] > 1000 and res["tris"] >= 8
