import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def read_frontmatter(path: Path) -> dict:
    """Parse the leading '---' block of simple 'key: value' lines."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    assert lines and lines[0].strip() == "---", f"{path}: no frontmatter"
    out = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return out
        if ":" in line and not line.startswith((" ", "\t")):
            key, _, value = line.partition(":")
            out[key.strip()] = value.strip().strip("'\"")
    raise AssertionError(f"{path}: unterminated frontmatter")


@pytest.fixture
def repo_root() -> Path:
    return ROOT


@pytest.fixture
def plugin_root() -> Path:
    return ROOT / "plugins" / "rgvfx"


@pytest.fixture
def skill_dir(plugin_root):
    def _skill_dir(name: str) -> Path:
        return plugin_root / "skills" / name
    return _skill_dir


@pytest.fixture
def luau_compile() -> Path:
    p = ROOT / "tools" / "luau" / "luau-compile"
    if not p.exists():
        pytest.fail(f"{p} missing; run tools/fetch_dev_tools.sh")
    return p


@pytest.fixture
def node_parse_es3():
    def _parse(path: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["node", str(ROOT / "tests" / "js" / "parse_es3.mjs"), str(path)],
            capture_output=True, text=True,
        )
    return _parse
