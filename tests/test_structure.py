import json
import re

import pytest

from conftest import read_frontmatter


def test_marketplace_manifest(repo_root):
    data = json.loads((repo_root / ".claude-plugin" / "marketplace.json").read_text())
    assert data["name"] == "rgvfx"
    assert data["plugins"][0]["name"] == "rgvfx"
    assert data["plugins"][0]["source"] == "./plugins/rgvfx"


def test_plugin_manifest(plugin_root):
    data = json.loads((plugin_root / ".claude-plugin" / "plugin.json").read_text())
    assert data["name"] == "rgvfx"
    assert re.fullmatch(r"\d+\.\d+\.\d+", data["version"])
    assert data["description"]
    assert data["license"] == "MIT"


@pytest.mark.parametrize("name", ["vfx-enhance", "vfx-build"])
def test_skill_frontmatter(skill_dir, name):
    fm = read_frontmatter(skill_dir(name) / "SKILL.md")
    assert fm["name"] == name
    assert 50 <= len(fm["description"]) <= 1024
