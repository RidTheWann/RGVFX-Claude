"""End-to-end dry run: spec -> job plan -> Blender sheets -> AE scripts -> Luau (Task 10)."""
import json
import shutil
import struct
import subprocess
import sys

import pytest

from conftest import ROOT

pytestmark = pytest.mark.slow
SKILLS = ROOT / "plugins" / "rgvfx" / "skills"
SCRIPTS = SKILLS / "vfx-build" / "scripts"
EXAMPLE = SKILLS / "vfx-enhance" / "scripts" / "examples" / "fire_slash_t3.json"


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)


def png_size(path):
    data = path.read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


def test_fire_slash_pipeline(tmp_path, luau_compile, node_parse_es3):
    blender = shutil.which("blender")
    assert blender, "blender not on PATH"
    spec = json.loads(EXAMPLE.read_text())
    handoff = tmp_path / "RGVFX" / spec["id"]
    handoff.mkdir(parents=True)
    spec_path = handoff / "spec.json"
    shutil.copy(EXAMPLE, spec_path)

    # Gate
    gate = run(SKILLS / "vfx-enhance" / "scripts" / "check_spec.py", spec_path, "--json")
    report = json.loads(gate.stdout)
    assert gate.returncode == 0 and report["ok"] and report["buildable"]

    # Plan
    jobs_path = handoff / "jobs.json"
    assert run(SCRIPTS / "spec_jobs.py", spec_path, "--root", tmp_path, "--out", jobs_path).returncode == 0
    plan = json.loads(jobs_path.read_text())

    # Blender: every job in one background session, at reduced samples for speed
    for job in plan["blender"]:
        job["cfg"]["samples"] = 4
    job_file, result_file = tmp_path / "bl_job.json", tmp_path / "bl_result.json"
    job_file.write_text(json.dumps({"result_path": str(result_file), "calls": [
        {"fn": "run_job", "args": [job]} for job in plan["blender"]]}))
    subprocess.run([blender, "-b", "--factory-startup", "-P", str(ROOT / "tests" / "blender_runner.py"),
                    "--", str(job_file)], capture_output=True, text=True, timeout=900)
    result = json.loads(result_file.read_text())
    assert result["ok"], result.get("error")
    assert all(r["ok"] and r["fits"] for r in result["results"])

    textures = {l["texture"]["file"]: l["texture"] for l in spec["layers"] if l.get("texture")}
    produced = {}
    for entry in plan["roblox"]["textures"]:
        if entry["source"].startswith("ae_"):
            continue
        path = handoff / "blender" / entry["file"]
        assert path.exists(), entry["file"]
        size = textures[entry["file"]]["size_px"]
        assert png_size(path) == (size, size)
        produced[entry["file"]] = "1000001"

    # After Effects: scripts render and parse (they cannot run here)
    assert plan["ae"]
    for step in plan["ae"]:
        cfg_path = tmp_path / "cfg.json"
        cfg_path.write_text(json.dumps(step["cfg"]))
        out = run(SCRIPTS / "render_jsx.py", step["recipe"], "--cfg", cfg_path, "--out", step["jsx"])
        assert out.returncode == 0, out.stderr
        assert node_parse_es3(step["jsx"]).returncode == 0
        if step["recipe"] == "sheet_comp":
            produced[step["cfg"]["out_path"].replace("\\", "/").rsplit("/", 1)[-1]] = "1000002"

    # Roblox: build script with IDs for every texture
    assert set(produced) == set(textures)
    assets = handoff / "roblox" / "asset_ids.json"
    assets.parent.mkdir()
    assets.write_text(json.dumps(produced))
    build = handoff / "roblox" / "build.luau"
    out = run(SCRIPTS / "spec_to_luau.py", spec_path, "--assets", assets, "--out", build)
    assert out.returncode == 0, out.stderr
    assert subprocess.run([str(luau_compile), "--text", str(build)], capture_output=True).returncode == 0
    text = build.read_text()
    assert "rbxassetid://1000001" in text and "rbxassetid://1000002" in text
    assert 'SetAttribute("NeedsTexture", true)' not in text
