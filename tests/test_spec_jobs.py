"""Tests for the per-app job planner used by vfx-build."""
import copy
import json
import subprocess
import sys

import pytest

from conftest import ROOT

BUILD = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-build"
EXAMPLES = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-enhance" / "scripts" / "examples"
sys.path.insert(0, str(BUILD / "scripts"))
import spec_jobs  # noqa: E402


def load(name):
    return json.loads((EXAMPLES / f"{name}.json").read_text())


@pytest.mark.parametrize("name", sorted(p.stem for p in EXAMPLES.glob("*.json")))
def test_every_texture_gets_exactly_one_producer(name, tmp_path):
    spec = load(name)
    plan = spec_jobs.plan_jobs(spec, tmp_path)
    wanted = {l["texture"]["file"] for l in spec["layers"] if l.get("texture")}
    produced = [t["file"] for t in plan["roblox"]["textures"]]
    assert sorted(produced) == sorted(wanted)
    files = [j["file"] for j in plan["blender"]]
    assert len(files) == len(set(files))
    for job in plan["blender"]:
        assert job["cfg"]["frames"] <= job["grid"] ** 2
        assert job["cfg"]["cell_px"] * job["grid"] in (256, 512, 1024)


def test_fire_slash_routes(tmp_path):
    plan = spec_jobs.plan_jobs(load("fire_slash_t3"), tmp_path)
    by_file = {j["file"]: j for j in plan["blender"]}
    assert by_file["slash_arc_4x4.png"]["element"] == "slash_arc"
    assert by_file["slash_arc_4x4.png"]["basic"] is False
    assert by_file["spark_dot_1x1.png"]["basic"] is True
    assert [a["recipe"] for a in plan["ae"]] == ["hitspark", "sheet_comp"]
    sheet = plan["ae"][1]["cfg"]
    assert sheet["source_comp"] == "RGVFX_fire_slash_hitspark".replace("fire_slash", load("fire_slash_t3")["id"])
    assert sheet["out_path"].endswith("hitspark_2x2.png")
    assert plan["handoff"].endswith(f"RGVFX/{load('fire_slash_t3')['id']}")


def test_glow_grade_gets_blender_source(tmp_path):
    plan = spec_jobs.plan_jobs(load("heal_aura_t2"), tmp_path)
    assert any(j["file"] == "soft_glow_1x1_src.png" for j in plan["blender"])
    grade = next(a for a in plan["ae"] if a["recipe"] == "glow_grade")
    assert grade["cfg"]["frames_dir"].endswith("soft_glow_1x1_src_frames")


def test_rejects_out_of_scope_and_invalid(tmp_path):
    spec = load("fire_slash_t3")
    bad = copy.deepcopy(spec)
    bad["branch"] = "summon"
    with pytest.raises(ValueError, match="scope"):
        spec_jobs.plan_jobs(bad, tmp_path)
    del spec["layers"]
    with pytest.raises(ValueError, match="S01"):
        spec_jobs.plan_jobs(spec, tmp_path)


def test_cli(tmp_path):
    out = tmp_path / "jobs.json"
    proc = subprocess.run([sys.executable, str(BUILD / "scripts" / "spec_jobs.py"),
                           str(EXAMPLES / "ice_projectile_t2.json"), "--root", str(tmp_path),
                           "--out", str(out)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(out.read_text())["blender"]


def test_blender_to_after_effects_chain(tmp_path):
    """cel_finish: Blender draws texture.base, After Effects finishes it, then packs the sheet."""
    plan = spec_jobs.plan_jobs(load("lightning_strike_t3"), tmp_path)
    src = {j["file"]: j["element"] for j in plan["blender"]}
    assert src["lightning_4x4_src.png"] == "lightning" and src["impact_splat_4x4_src.png"] == "impact_splat"
    recipes = [(a["recipe"], a["cfg"]["effect_id"]) for a in plan["ae"]]
    assert recipes == [("cel_finish", "lightning_strike_lightning_4x4"),
                       ("sheet_comp", "lightning_strike_lightning_4x4"),
                       ("cel_finish", "lightning_strike_impact_splat_4x4"),
                       ("sheet_comp", "lightning_strike_impact_splat_4x4")]
    finish, sheet = plan["ae"][0], plan["ae"][1]
    assert finish["cfg"]["frames_dir"].endswith("lightning_4x4_src_frames") and finish["cfg"]["glow"] is True
    assert sheet["cfg"]["source_comp"] == "RGVFX_lightning_strike_lightning_4x4_cel"
    final = {t["file"]: t["path"] for t in plan["roblox"]["textures"]}
    assert "/ae/" in final["lightning_4x4.png"].replace("\\", "/")
    assert "/blender/" in final["ring_toon_4x4.png"].replace("\\", "/")


def test_single_after_effects_texture_keeps_the_plain_effect_id(tmp_path):
    plan = spec_jobs.plan_jobs(load("fire_slash_t3"), tmp_path)
    assert {a["cfg"]["effect_id"] for a in plan["ae"]} == {"fire_slash"}


def _mesh_layer(s):
    ly = s["layers"][1]
    ly["source"] = "blender_mesh"
    ly["mesh"] = {"recipe": "slash_arc", "params": {"sweep_deg": 150}}
    ly["texture"] = {"file": "arc_streaks_1x1.png", "grid": "1x1", "frames": 1, "size_px": 512,
                     "bg": "black", "mode": "OneShot", "recipe": "tile_streaks"}
    ly["roblox"] = {"class": "MeshPart", "props": {"Transparency": 0.2},
                    "motion": {"scale_from": 0.6, "scale_to": 1.3}}
    return ly


def test_mesh_layer_gets_a_mesh_export_and_its_texture(tmp_path):
    s = load("fire_slash_t3")
    ly = _mesh_layer(s)
    plan = spec_jobs.plan_jobs(s, tmp_path)
    (mesh,) = plan["meshes"]
    assert mesh["mesh"] == "slash_arc" and mesh["params"] == {"sweep_deg": 150}
    assert mesh["file"] == f"{ly['id']}.fbx" and mesh["out_dir"].endswith("blender")
    assert plan["roblox"]["meshes"][0]["file"] == mesh["file"]
    tex = [j for j in plan["blender"] if j["file"] == "arc_streaks_1x1.png"]
    assert len(tex) == 1 and tex[0]["element"] == "tile_streaks" and not tex[0]["basic"]
