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


# ------------------------------------------------- directory submission guards

TEXT_SUFFIXES = {".md", ".json", ".py", ".jsx", ".luau", ""}
JUNK = {".DS_Store", "Thumbs.db", "desktop.ini", "__MACOSX"}
FORBIDDEN_CODE = re.compile(
    r"^\s*(?:import|from)\s+(?:urllib|requests|httpx|aiohttp|http|socket|subprocess"
    r"|ftplib|smtplib|webbrowser|ctypes)\b"
    r"|os\.system|os\.popen|\beval\(|\bexec\(|__import__"
    r"|system\.callSystem|\bSocket\(|loadstring|HttpService:(Get|Post|Request)",
    re.M,
)


def shipped_files(plugin_root):
    return [p for p in plugin_root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts]


def test_plugin_metadata_for_listing(plugin_root):
    data = json.loads((plugin_root / ".claude-plugin" / "plugin.json").read_text())
    assert re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,62}[a-z0-9])?", data["name"])
    assert data["name"] not in {"claude", "anthropic", "official", "plugin", "mcp", "test"}
    assert data["author"]["name"]
    assert data["homepage"].startswith("https://")
    assert data["repository"].startswith("https://")
    assert (plugin_root / "LICENSE").is_file()


def test_plugin_icon(plugin_root):
    icon = plugin_root / ".claude-plugin" / "icon.png"
    raw = icon.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")
    assert width == height and 512 <= width <= 2048
    assert len(raw) < 2 * 1024 * 1024


def test_readme_discloses_behaviour(plugin_root):
    text = (plugin_root / "README.md").read_text(encoding="utf-8")
    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    assert len(prose.split()) >= 40
    for heading in ("## What this plugin runs, sends and fetches", "## Data and privacy",
                    "## Support", "## Trademarks", "## License"):
        assert heading in text, heading
    for word in ("not affiliated", "Uploads are permanent", "no telemetry"):
        assert word in text, word


def test_only_inspectable_files_ship(plugin_root):
    files = shipped_files(plugin_root)
    assert len(files) <= 512
    for path in files:
        rel = path.relative_to(plugin_root)
        assert not path.is_symlink(), rel
        assert not JUNK & set(rel.parts), rel
        assert re.fullmatch(r"[A-Za-z0-9._-]+", path.name), rel
        if path.suffix == ".png":
            continue
        assert path.suffix in TEXT_SUFFIXES, rel
        assert path.stat().st_size <= 256 * 1024, rel
        path.read_text(encoding="utf-8")
    for extra in ("hooks", "bin", ".mcp.json", "package.json"):
        assert not (plugin_root / extra).exists(), extra


def test_shipped_code_has_no_network_or_process_calls(plugin_root):
    for path in shipped_files(plugin_root):
        if path.suffix not in {".py", ".jsx", ".luau"}:
            continue
        hit = FORBIDDEN_CODE.search(path.read_text(encoding="utf-8"))
        assert hit is None, f"{path.relative_to(plugin_root)}: {hit.group(0)}"


def test_build_skill_states_boundaries(skill_dir):
    text = (skill_dir("vfx-build") / "SKILL.md").read_text(encoding="utf-8")
    assert "## Boundaries" in text
    assert "## Confirmation points" in text
