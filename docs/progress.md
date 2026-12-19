# RGVFX — Implementation Progress

Last updated: 2026-12-19

- Design: `docs/design/2026-12-19-rgvfx-enhancer-design.md` (approved)
- Plan: `docs/plans/2026-12-19-rgvfx-plugin.md` (10 tasks)
- Research: `docs/research/` (Blender, After Effects, pro VFX standards, MCP servers)

## Status

| # | Task | Status |
|---|---|---|
| 1 | Plugin scaffold, dev tooling, structure test | ✅ Done, reviewed |
| 2 | `rgvfx_rules.py` + `check_spec.py` + 5 example specs | ✅ Done, reviewed (2 fix rounds) |
| 3 | `vfx-enhance` reference files | ⏸ Not started (an attempt was stopped before writing anything) |
| 4 | `vfx-enhance` SKILL.md + eval set | ⏳ Pending |
| 5 | `spec_to_luau.py` + `RGVFXPlay.luau` | ⏳ Pending |
| 6 | Flipbook sheet packing (numpy) | ⏳ Pending |
| 7 | Blender recipes (headless-tested) | ⏳ Pending |
| 8 | After Effects recipes + `render_jsx.py` | ⏳ Pending |
| 9 | `vfx-build` SKILL.md + references | ⏳ Pending |
| 10 | READMEs + end-to-end test | ⏳ Pending |

Test suite: 123 passing (`pytest -q`). Dev tools: `bash tools/fetch_dev_tools.sh` (Luau CLI + acorn).

## What exists

- `.claude-plugin/marketplace.json`, `plugins/rgvfx/.claude-plugin/plugin.json`
- `plugins/rgvfx/skills/vfx-enhance/SKILL.md` and `plugins/rgvfx/skills/vfx-build/SKILL.md` — **stubs** (frontmatter only)
- `plugins/rgvfx/skills/vfx-enhance/scripts/rgvfx_rules.py` — single source of hard rules (branches, tiers, Roblox limits, enums, recipes, build scope)
- `plugins/rgvfx/skills/vfx-enhance/scripts/check_spec.py` — deterministic spec checker and build gate. Rules: S01, S02, T01–T03, L01, B01–B03, R01–R07, P01, V01. CLI exit codes 0/1/2, `--json`.
- `plugins/rgvfx/skills/vfx-enhance/scripts/examples/` — fire_slash_t3, ice_projectile_t2, poison_aoe_t3, heal_aura_t2, lightning_hitspark_t1 (all pass with zero issues)

## Decisions made during implementation (binding for remaining tasks)

- **R1** — `texture.recipe` is required when a layer's source is `blender_flipbook` (slash_arc, shockwave_ring, glow_orb, spark_streak, star_flash, erosion_puff) or `ae_flipbook`/`ae_texture` (hitspark, glow_grade, sheet_comp).
- **R2** — `fire_slash_t3` has a primary `blender_flipbook` layer with texture `slash_arc_4x4.png`, grid `4x4`, recipe `slash_arc` (Task 5 tests depend on it).
- **R3** — Task 5's `PROP_TYPES` must cover every ParticleEmitter/Beam/Trail/PointLight prop used by the examples.
- **R4** — Task 6 `pack_frames`: cell size = input frame width; padding forces alpha 0 on each cell's outer `pad_px` border; no resampling.
- **R5** — Task 4 Step 5 (LLM eval on 20 cases) is run by the coordinator after the task review, not by the implementer.
- **R6** — Task 10 runs `claude plugin validate .` if available; otherwise run a plugin validator during the final review.
- **R7** — All documentation is English. Only the runtime VFX Brief follows the user's language (confirmed by the user).
- **R8** — `check_spec` R04 also requires power-of-two texture sizes (stricter than Roblox; standard for flipbooks).
- **R9** — Patch IDs (`U/B/R/BL/AE` + 2 digits, in `spec.patches`) and checker rule IDs (`S01`, `R01`, … in issues) are separate namespaces; `spec-schema.md` and `patches.md` must say so.
- **New checker rule R07** — OneShot flipbooks play all frames over the particle Lifetime, so `frames / Lifetime.min` must be ≤ 30 fps.

## Patch IDs already used by the example specs (Task 3 `patches.md` must define them)

- U01 impact within first 25% of total_f · U02 no pure-white body, peak value reserved for the core · U03 dissipate gracefully, Transparency ends at 1 · U04 grayscale/white textures tinted by ColorSequence · U05 stagger layer starts by 2–3 frames · U06 3-3-3 variation (rotation, size/lifetime ranges)
- B01 slash: arc follows swing path and hitbox, brightest leading edge, total ≤0.6 s · B02 projectile: brightest head, darker blurred tail, head size = collision radius · B03 AoE: hard outline = exact hitbox, telegraph ≥0.65 s if dodgeable, low-opacity fill · B04 aura: pulse <60 BPM, low noise, seamless loop · B05 hit-spark: synced to damage frame, ≤0.4 s, short stretched sparks
- R01 additive = LightEmission 1 (smoke/debris 0) · R02 flipbook limits (≤30 fps, ≤1024 px, power of two, multiple of grid) · R03 stretched sparks (VelocityParallel + Squash + Drag) · R04 dark alpha backing under additive · R05 mobile budget (aggregate Rate ≤100/s, single-frame fallback)
- BL01 Blender: additive flipbooks rendered on black, Standard view transform · AE01 After Effects: straight-alpha PNG export, dithered 8-bit

## How to resume

1. `bash tools/fetch_dev_tools.sh && pytest -q` (expect 123 passing).
2. Continue the plan at **Task 3**, applying the decisions above. Each task: implement test-first, then an independent review against the task text and Global Constraints, fix, commit.
3. Blender 5.2+ is needed for Task 7 tests (`blender` on PATH; headless with Cycles works without a GPU).
