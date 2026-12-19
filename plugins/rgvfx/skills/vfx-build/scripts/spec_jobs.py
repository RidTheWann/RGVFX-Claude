"""Turn a checked spec.json into the per-app job list vfx-build executes.

    python spec_jobs.py SPEC.json --root <project root> [--out jobs.json]

Output (JSON):
  handoff   <root>/RGVFX/<id>
  blender   [job, ...]            each is the argument of rgvfx_bl.run_job
  ae        [{recipe, cfg, jsx}]  each is rendered with render_jsx.py, in order
  roblox    {textures, asset_ids, build}

Layers with source ``roblox_native`` that name a texture get a "basic"
Blender job (a single generic sprite guessed from the file name), marked
``"basic": true``; the user may replace those files with their own.
Stdlib only.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-enhance" / "scripts"))
import rgvfx_rules  # noqa: E402
from check_spec import check_spec, is_buildable  # noqa: E402

# File-name keyword -> (element, cfg) for basic single-frame sprites.
BASIC_SPRITES = (
    (("bolt", "lightning", "zap"), "lightning", {"t": 0.1}),
    (("crack",), "ground_crack", {"t": 1.0}),
    (("scorch", "burn"), "scorch", {}),
    (("rune", "sigil", "circle"), "magic_circle", {"t": 1.0}),
    (("speedline", "speed_line", "focus"), "speed_lines", {}),
    (("glint", "twinkle"), "glint", {"t": 0.5}),
    (("streak", "tail", "trail", "shard", "slash"), "spark_streak", {}),
    (("ring", "shock", "edge"), "shockwave_ring", {"t": 0.55}),
    (("smoke", "wisp", "cloud", "fill", "puff", "dust"), "erosion_puff", {"t": 0.12}),
    (("star", "sparkle", "plus", "flash"), "star_flash", {"frame": 2}),
)


def _basic_sprite(file_name):
    lowered = file_name.lower()
    for keywords, element, cfg in BASIC_SPRITES:
        if any(k in lowered for k in keywords):
            return element, dict(cfg)
    return "glow_orb", {"pulse": False}


def plan_jobs(spec, root):
    errors = [i for i in check_spec(spec) if i.level == "error"]
    if errors:
        raise ValueError("spec fails check_spec: " + ", ".join(sorted({i.rule for i in errors})))
    buildable, reason = is_buildable(spec)
    if not buildable:
        raise ValueError(f"spec is out of the v1 build scope: {reason}")

    effect_id = spec["id"]
    handoff = Path(root) / "RGVFX" / effect_id
    blender_dir, ae_dir, roblox_dir = handoff / "blender", handoff / "ae", handoff / "roblox"
    blender, ae, textures, seen = [], [], [], set()

    def blender_job(element, tex, out_dir, file_name, extra=None, basic=False):
        grid = rgvfx_rules.ROBLOX["grids"][tex["grid"]]
        cfg = {"cell_px": tex["size_px"] // grid, "frames": tex["frames"], "bg": tex["bg"]}
        cfg.update(extra or {})
        return {"effect_id": effect_id, "element": element, "cfg": cfg,
                "out_dir": str(out_dir), "grid": grid, "file": file_name, "basic": basic}

    for layer in spec["layers"]:
        tex = layer.get("texture")
        if not tex or tex["file"] in seen:
            continue
        seen.add(tex["file"])
        source, recipe, name = layer["source"], tex.get("recipe"), tex["file"]
        stem = Path(name).stem
        grid = rgvfx_rules.ROBLOX["grids"][tex["grid"]]
        cell = tex["size_px"] // grid
        final = None
        if source == "blender_flipbook":
            blender.append(blender_job(recipe, tex, blender_dir, name))
            final = blender_dir / name
        elif source in ("ae_flipbook", "ae_texture"):
            source_comp = None
            if recipe == "hitspark":
                ae.append({"recipe": "hitspark", "jsx": str(ae_dir / f"{stem}_hitspark.jsx"),
                           "cfg": {"effect_id": effect_id, "cell_px": cell,
                                   "frames": tex["frames"], "fps": rgvfx_rules.FPS}})
                source_comp = f"RGVFX_{effect_id}_hitspark"
            elif recipe == "glow_grade":
                # Grade a Blender-rendered source sequence in After Effects.
                src = blender_job("glow_orb", tex, blender_dir, f"{stem}_src.png",
                                  {"pulse": tex["frames"] > 1})
                blender.append(src)
                ae.append({"recipe": "glow_grade", "jsx": str(ae_dir / f"{stem}_glow_grade.jsx"),
                           "cfg": {"effect_id": effect_id, "cell_px": cell, "frames": tex["frames"],
                                   "frames_dir": str(blender_dir / f"{stem}_src_frames")}})
                source_comp = f"RGVFX_{effect_id}_grade"
            if source_comp or recipe == "sheet_comp":
                ae.append({"recipe": "sheet_comp", "jsx": str(ae_dir / f"{stem}_sheet_comp.jsx"),
                           "cfg": {"effect_id": effect_id, "grid": grid, "cell_px": cell,
                                   "frames": tex["frames"], "fps": rgvfx_rules.FPS,
                                   "source_comp": source_comp or f"RGVFX_{effect_id}_source",
                                   "out_path": str(ae_dir / name)}})
            final = ae_dir / name
        elif source == "roblox_native":
            element, extra = _basic_sprite(name)
            blender.append(blender_job(element, tex, blender_dir, name, extra, basic=True))
            final = blender_dir / name
        if final is not None:
            textures.append({"file": name, "path": str(final), "layer": layer["id"],
                             "source": source})

    return {"id": effect_id, "handoff": str(handoff), "blender": blender, "ae": ae,
            "roblox": {"textures": textures,
                       "asset_ids": str(roblox_dir / "asset_ids.json"),
                       "build": str(roblox_dir / "build.luau")}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("spec")
    parser.add_argument("--root", default=".")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        plan = plan_jobs(spec, args.root)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(plan, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
