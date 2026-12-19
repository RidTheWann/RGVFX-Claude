"""Structure tests for the vfx-enhance skill and its eval set (Task 4)."""
import json
import re
import shutil
import subprocess
import sys

from conftest import ROOT, read_frontmatter

SKILL = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-enhance"
BODY = (SKILL / "SKILL.md").read_text(encoding="utf-8")
CASES = json.loads((ROOT / "evals" / "enhance_cases.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(SKILL / "scripts"))
import rgvfx_rules  # noqa: E402


def test_frontmatter():
    meta = read_frontmatter(SKILL / "SKILL.md")
    assert meta["name"] == "vfx-enhance"
    assert "VFX" in meta["description"] and "Roblox" in meta["description"]
    assert len(meta["description"]) <= 1024


def test_body_length():
    assert len(BODY.splitlines()) <= 400


def test_links_resolve():
    for rel in set(re.findall(r"(?:references|scripts)/[\w./-]+\.(?:md|py)", BODY)):
        assert (SKILL / rel).exists(), rel
    for ref in (SKILL / "references").glob("*.md"):
        assert f"references/{ref.name}" in BODY, ref.name


def test_required_sections():
    for text in ("What I assumed", "user's language", "check_spec.py", "locked_terms", "T3",
                 "style.json", "At most one question", "buildable"):
        assert text in BODY, text


def test_eval_cases_shape():
    assert len(CASES) >= 20
    assert len({c["id"] for c in CASES}) == len(CASES)
    assert sum(c["id"].startswith("id_") for c in CASES) >= 6
    branches = {c["expect"]["branch"] for c in CASES}
    assert branches <= set(rgvfx_rules.BRANCHES)
    assert rgvfx_rules.BUILD_SCOPE["branches"] <= branches
    assert len(branches - rgvfx_rules.BUILD_SCOPE["branches"]) >= 3
    by_prompt = {c["prompt"]: c for c in CASES}
    assert "2 detik" in by_prompt["tebasan es 2 detik"]["expect"]["locked_terms"]
    assert max(by_prompt["aura api tapi simpel"]["expect"]["tier"]) <= 2
    for case in CASES:
        element = case["expect"]["element"]
        assert element is None or element in rgvfx_rules.ELEMENTS


def test_score_specs_cli(tmp_path):
    cases, specs = [], tmp_path / "specs"
    specs.mkdir()
    for path in sorted((SKILL / "scripts" / "examples").glob("*.json")):
        spec = json.loads(path.read_text())
        cases.append({"id": path.stem, "prompt": "x", "expect": {
            "branch": spec["branch"], "tier": [spec["tier"]], "element": spec["element"],
            "locked_terms": spec["locked_terms"][:1]}})
        shutil.copy(path, specs / path.name)
    cases_path = tmp_path / "cases.json"
    cases_path.write_text(json.dumps(cases))
    cmd = [sys.executable, str(ROOT / "evals" / "score_specs.py"), str(cases_path), str(specs)]
    ok = subprocess.run(cmd, capture_output=True, text=True)
    assert ok.returncode == 0, ok.stdout
    cases[0]["expect"]["branch"] = "beam"
    cases_path.write_text(json.dumps(cases))
    assert subprocess.run(cmd, capture_output=True, text=True).returncode == 1
