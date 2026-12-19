"""Structure tests for the vfx-build skill (Task 9)."""
import re

import pytest

from conftest import ROOT, read_frontmatter

SKILL = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-build"
BODY = (SKILL / "SKILL.md").read_text(encoding="utf-8")
REFS = sorted(p.name for p in (SKILL / "references").glob("*.md"))


def test_frontmatter():
    meta = read_frontmatter(SKILL / "SKILL.md")
    assert meta["name"] == "vfx-build"
    for word in ("Blender", "After Effects", "Roblox"):
        assert word in meta["description"]
    assert 50 <= len(meta["description"]) <= 1024


def test_body_length():
    assert len(BODY.splitlines()) <= 400


def test_links_resolve():
    paths = set(re.findall(r"(?:references|scripts|recipes)/[\w./-]+\.\w+", BODY))
    assert paths
    for rel in paths:
        if rel.startswith("scripts/check_spec"):
            continue      # lives in the vfx-enhance skill
        assert (SKILL / rel).exists(), rel
    for name in REFS:
        assert f"references/{name}" in BODY, name
    assert len(REFS) == 5


@pytest.mark.parametrize("ref", REFS)
def test_reference_paths_exist(ref):
    text = (SKILL / "references" / ref).read_text(encoding="utf-8")
    for rel in set(re.findall(r"(?:scripts|recipes)/[\w./-]+\.(?:py|jsx|luau)", text)):
        assert (SKILL / rel).exists(), f"{ref}: {rel}"
    assert len(text.split()) <= 2000


def test_mentions_gate_and_scope():
    for word in ("check_spec.py", "buildable", "slash", "hit_spark", "T1", "T3", "spec_jobs.py",
                 "spec_to_luau.py", "render_jsx.py", "run_job"):
        assert word in BODY, word


def test_confirmation_points():
    lowered = BODY.lower()
    for word in ("upload", "confirm", "timeout", "read state before retrying"):
        assert word in lowered, word


def test_mcp_contract_tool_names():
    text = (SKILL / "references" / "mcp-contract.md").read_text(encoding="utf-8")
    for tool in ("execute_luau", "screen_capture", "execute_blender_code", "run_jsx", "ae_do",
                 "execute-script"):
        assert tool in text, tool
