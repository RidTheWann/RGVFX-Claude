"""Score specs produced by the vfx-enhance skill against the eval cases.

    python evals/score_specs.py CASES.json SPECS_DIR

For each case the spec is read from SPECS_DIR/<id>.json. Exit 0 if every
case passes every check, else 1. In a case's `expect`, `tier` is a list of
accepted tiers and `element: null` means "not checked".
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "rgvfx" / "skills" / "vfx-enhance" / "scripts"))
from check_spec import check_spec  # noqa: E402

CHECKS = ("spec_found", "check_ok", "branch_ok", "tier_ok", "element_ok", "locked_terms_ok")


def score_case(case, specs_dir):
    row = {"id": case["id"], **{name: False for name in CHECKS}}
    path = Path(specs_dir) / f"{case['id']}.json"
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return row
    if not isinstance(spec, dict):
        return row
    expect = case["expect"]
    row["spec_found"] = True
    row["check_ok"] = not any(i.level == "error" for i in check_spec(spec))
    row["branch_ok"] = spec.get("branch") == expect["branch"]
    tiers = expect["tier"] if isinstance(expect["tier"], list) else [expect["tier"]]
    row["tier_ok"] = spec.get("tier") in tiers
    row["element_ok"] = expect.get("element") is None or spec.get("element") == expect["element"]
    locked = " | ".join(str(t) for t in spec.get("locked_terms") or []).lower()
    row["locked_terms_ok"] = all(term.lower() in locked for term in expect.get("locked_terms", []))
    return row


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__)
        return 2
    cases = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    rows = [score_case(case, argv[1]) for case in cases]
    passed = sum(all(row[name] for name in CHECKS) for row in rows)
    for row in rows:
        failed = [name for name in CHECKS if not row[name]]
        print(json.dumps(row) if failed else json.dumps({"id": row["id"], "pass": True}))
    print(f"total: {passed}/{len(rows)}")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
