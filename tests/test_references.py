import json
import re
import sys

import pytest

from conftest import ROOT

SKILL = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-enhance"
REFS = SKILL / "references"
SCRIPTS = SKILL / "scripts"
EXAMPLES = SCRIPTS / "examples"
sys.path.insert(0, str(SCRIPTS))

import check_spec as cs  # noqa: E402
import rgvfx_rules as rules  # noqa: E402

REF_NAMES = ["taxonomy", "timing", "elements", "tiers", "patches", "roblox-limits",
             "spec-schema", "examples", "style-profile"]


def read(name: str) -> str:
    path = REFS / f"{name}.md"
    assert path.is_file(), f"missing reference file {path}"
    return path.read_text(encoding="utf-8")


def table_rows(text: str) -> list[list[str]]:
    """Body rows of every Markdown table: cells stripped, header and separator rows dropped."""
    rows, prev_was_row = [], False
    for line in text.splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            prev_was_row = False
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        is_sep = all(re.fullmatch(r":?-{3,}:?", c) for c in cells)
        if is_sep:
            if rows and prev_was_row:
                rows.pop()  # the row above a separator is the header
        else:
            rows.append(cells)
        prev_was_row = not is_sep
    return rows


def bare(cell: str) -> str:
    return cell.replace("`", "").replace("*", "").strip()


def patch_ids() -> list[str]:
    return [bare(r[0]) for r in table_rows(read("patches"))]


def test_taxonomy_lists_every_branch():
    headings = re.findall(r"^### +`?([A-Za-z0-9_]+)`?\s*$", read("taxonomy"), flags=re.M)
    assert len(headings) == len(set(headings)), "duplicate branch heading"
    assert set(headings) == set(rules.BRANCHES)
    assert len(re.findall(r"^### ", read("taxonomy"), flags=re.M)) == len(rules.BRANCHES)
    known = set(patch_ids())
    for line in read("taxonomy").splitlines():
        if "**Patches:**" in line:
            used = set(re.findall(r"\b((?:U|B|R|BL|AE)\d{2})\b", line))
            assert used and used <= known, f"taxonomy.md references undefined patches {sorted(used - known)}"


def test_tiers_table_matches_rules():
    all_rows = table_rows(read("tiers"))
    for n, t in rules.TIERS.items():
        matching = [r for r in all_rows if bare(r[0]) == f"T{n}"]
        assert len(matching) == 1, f"tiers.md needs exactly one row starting with | T{n} |"
        row = matching[0]
        text = " | ".join(row).replace("-", "–")
        lo, hi = t["layers"]
        assert f"{lo}–{hi}" in text, f"T{n} row lacks layer range {lo}–{hi}"
        assert re.search(rf"(?<!\d){t['max_alive']}(?!\d)", text), f"T{n} row lacks max_alive"


def test_elements_cover_rules():
    first_cells = {bare(r[0]).lower() for r in table_rows(read("elements"))}
    missing = (set(rules.ELEMENTS) - {"neutral"}) - first_cells
    assert not missing, f"elements.md has no row for {sorted(missing)}"


def test_patch_ids_valid_and_unique():
    ids = patch_ids()
    bad = [i for i in ids if not re.match(rules.PATCH_ID_RE, i)]
    assert not bad, f"invalid patch ids {bad}"
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    assert not dupes, f"duplicate patch ids {dupes}"
    assert len(ids) >= 40
    for row in table_rows(read("patches")):
        assert len(row) == 4 and all(row), f"patch row must have 4 non-empty cells: {row}"


def test_example_specs_use_known_patches():
    known = set(patch_ids())
    for path in sorted(EXAMPLES.glob("*.json")):
        used = set(json.loads(path.read_text(encoding="utf-8"))["patches"])
        assert used <= known, f"{path.name} uses undefined patches {sorted(used - known)}"


def test_roblox_limits_mention_numbers():
    text = read("roblox-limits")
    for number in ("20", "1024", "30", "400", "100"):
        assert re.search(rf"(?<![\d.]){number}(?![\d.])", text), f"roblox-limits.md lacks {number}"
    assert re.search(r"\b20 keypoints\b", text)


def test_examples_md_embeds_valid_specs():
    text = read("examples")
    blocks = re.findall(r"```json\s*\n(.*?)```", text, flags=re.S)
    assert len(blocks) >= 3, "examples.md needs three worked examples with a json spec each"
    known = set(patch_ids())
    for i, block in enumerate(blocks):
        spec = json.loads(block)
        errors = [x for x in cs.check_spec(spec) if x.level == "error"]
        assert not errors, f"json block {i} ({spec.get('id')}): {errors}"
        assert set(spec["patches"]) <= known, f"json block {i} uses undefined patches"
    assert "tebasan pedang api" in text


@pytest.mark.parametrize("name", REF_NAMES)
def test_reference_size(name):
    words = len(read(name).split())
    assert words <= 2000, f"{name}.md has {words} words (limit 2,000)"
