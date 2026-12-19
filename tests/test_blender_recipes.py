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
