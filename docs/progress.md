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
| 3 | `vfx-enhance` reference files (9) | ✅ Done |
| 4 | `vfx-enhance` SKILL.md + eval set (22 cases) | ✅ Done (LLM eval: 22/22) |
| 5 | `spec_to_luau.py` + `RGVFXPlay.luau` | ✅ Done (syntax-checked with luau-compile; not run in Studio) |
| 6 | Flipbook sheet packing (numpy) | ✅ Done |
| 7 | Blender recipes | ✅ Done (headless-tested on Blender 5.3.1) |
| 8 | After Effects recipes + `render_jsx.py` | ✅ Done (ES3-parsed and run against a mock; not run in After Effects) |
| 9 | `vfx-build` SKILL.md + references + `spec_jobs.py` planner | ✅ Done |
| 10 | READMEs + end-to-end test | ✅ Done |

Test suite: 265 fast (`pytest -q`) + 11 slow (`pytest -m slow -q`, needs Blender 5.2+ on PATH). Dev tools: `bash tools/fetch_dev_tools.sh` (Luau CLI + acorn).

## Release 0.2.0 — directory submission readiness

- Plugin icon (`.claude-plugin/icon.png`, 512 px), `LICENSE` inside the plugin folder.
- Plugin README: opening summary, "What this plugin runs, sends and fetches", data and privacy, support, trademark notice.
- `vfx-build`: a Boundaries section (no downloads, nothing sent except a confirmed Roblox upload, no settings changes); the user, not Claude, turns on After Effects script execution.
- `tests/test_structure.py`: guards for the above.
- Submit `plugins/rgvfx` as the plugin path, not the repository root.

## Build scope extended (0.2.0)

- `vfx-build` now also builds `explosion` and `heal` at T1-T3. The generators were already branch-agnostic; both branches use only existing recipes (`erosion_puff`, `shockwave_ring`) and native sprites. New example specs `grenade_explosion_t1` and `heal_burst_t2` pass the checker, the job planner and `luau-compile`. Like the other branches, not yet run in the real apps.

## Enhancer prompt pass (0.2.0)

- `vfx-enhance/SKILL.md`: reads project context first, a five-point design pass, revising an existing spec (vague upgrades stay at the same tier), effect kits as one family, brief sections Production and How to check it.
- Four trial runs by separate agents following the skill as written (new effect, revision, a three-skill kit, then a confirmation run through `spec_jobs.py`, `spec_to_luau.py` and `luau-compile`): every spec passed the checker on the first run. Reported guess points fell from about 15-20 per run to 6 on the final prompt; the rulings are in the references.
- Found by those runs and fixed: `spec_to_luau.py` built a scalar `hitbox.size_studs` as a diameter while the references call it a radius; the ice projectile and poison AoE examples broke the sizing and primary-layer rules.
- Still open from the runs: U01 forces a telegraphed one-hit AoE to 80 f; no recipe for jagged bolts, spikes or runes; no spec field for projectile range or a screen flash. The 22-case eval has not been re-run.

## Cinematic foundation (0.3.0)

Reference: five showcase videos supplied by the owner on 2026-12-19 (Roblox skill cutscenes; one names its tools as Roblox, After Effects and Blender). They are tier 5 work: multi-shot cutscenes, impact frames, one-colour grades, mesh VFX (swirls, domes, crescents, shards, debris), speed lines, lightning, character animation and sound.

Built in 0.3.0:

- `ScreenFx` layers: `impact_frame`, `flash`, `grade`, `fov_punch`; checker rules C01 and C02 (at most three full-screen flashes per second, patch R17); `Play.screenFxEnabled` switch.
- `CameraShot` layers: cutscene shots relative to the effect, opt-in per call (`cutscene = true`), camera handed back afterwards; rule C03.
- `events`: `hit`, `anim`, `sound`, `custom` markers reported through `onEvent`; rule E01. The effect never deals damage or animates a character.
- Camera layers cost no layer slot (at most 10); build scope raised to tier 4; a two-number cylinder hitbox is `[radius, height]`.
- `tests/test_play_runtime.py`: the generated build script and the Play module are executed against `tests/luau/mock_roblox.luau` (virtual clock, tweens, Debris, render steps). Mutation-checked: breaking the camera hand-back or the field-of-view restore fails the test.

Gap to the references, largest first (none of this exists yet):

1. **Mesh VFX**: procedural meshes from Blender (crescent, swirl, dome, ring, spike, shard) with scrolling textures, tweened by Play. Needs FBX export, upload, and `MeshPart` build support. The single biggest visual difference.
2. **More flipbook recipes**: done in 0.4.0 (see below).
3. **Debris**: parts thrown and faded by script.
4. **Tier 5 build**: multi-stage structure with the above.
5. **Character animation**: out of the spec by design; `anim` events only say when. Authoring animations is a separate tool.
6. **Sound**: `sound` events only.
7. **Combat**: `hit` events only; hit detection, damage and replication are the game's code.

Nothing in 0.3.0 has run in Roblox Studio. Whether a `Highlight` silhouette survives a full-white `ColorCorrectionEffect` in the same frame is the first thing to check there.

## Research pass and toon recipes (0.4.0)

Research: `reports/Riset mastering VFX Blender After Effects.md` (written in Indonesian for the owner) with the five source notes in `research_notes/`. Every claim there is marked sourced, verified by a real render, or untested synthesis. The owner's note on the references: not every video is a full cutscene; several are skill effects.

What the research changed in our understanding:

- The texture side is not the bottleneck: cel textures are cheap shader expressions. The bottleneck is the Roblox side and testing in Studio.
- Roblox has no dependable UV scroll for `MeshPart` and no additive blend for meshes. Moving energy comes from `Beam.TextureSpeed` with a tiling texture, from tweening the mesh, or from flipbooks.
- A GUI image is not touched by post effects, so it is the durable carrier for speed lines and impact accents.
- Corrections to `docs/research/`: the `Highlight` limit is 255, not 31 (a disabled one still takes a slot); `ShaderNodeTime` does not exist in Blender 5.3; EEVEE without a display and a Mantaflow bake can abort Blender with no Python error; Open Cloud accepts `assetType: "Image"`; `AssetService:CreatePlatformContentAsync` may allow uploads from Studio (untested).

Built in 0.4.0:

- 17 Blender recipes: `ring_toon`, `glint`, `impact_splat`, `toon_smoke`, `toon_fire`, `lightning`, `ground_crack`, `magic_circle`, `aura_loop`, `ripple_loop`, `scorch`, `trail_fire`, `tile_streaks`, `tile_bands`, `tile_caustic`, `lightning_tile`, `speed_lines`. Full-cell elements skip the safe-radius mask; tiling ones are packed without padding. `cfg.seed`, `cfg.hold`.
- Background Blender runs always use Cycles.
- `ScreenFx` `Kind: overlay`: a full-screen `ImageLabel` in the player's GUI, flipbook-stepped; needs an `rgba` texture. A short overlay counts as a flash; same-frame flashes count once.
- Enhancer: `references/recipes.md` (catalogue and cel rules), a "Skill effect or cutscene" section, `hitstop` as a `custom` event.
- Examples: `lightning_strike_t3` (a skill effect made only of cel recipes), speed lines in `ice_nova_ultimate_t4`.

Three-app chain (owner's correction, 2026-12-19: the project is Blender plus After Effects plus Roblox Studio, not Blender alone):

- After Effects recipe `cel_finish`: imports the frames Blender rendered and adds line boil (Turbulent Displace), broken edges (Roughen Edges), held drawings (Posterize Time) and an optional glow stack. `texture.base` names the Blender recipe; `glow_grade` accepts it too.
- `spec_jobs.py` plans Blender job, finish, sheet in that order, and gives every After Effects texture its own comp names when an effect has more than one (before this, a second After Effects texture overwrote the first one's comps).
- `recipes.md` opens with who does what: Blender draws, After Effects finishes the one or two hero shapes, Roblox assembles and times.
- `lightning_strike_t3` sends its bolt and impact burst through all three apps.
- `cel_finish` runs against the After Effects mock only. Its parameter matchNames are now checked against two public property dumps of After Effects 26 (see `research_notes/Riset master Blender AE Roblox/after_effects_masters.md`): Roughen Edges' Evolution is `-0009` (`-0011` is the Evolution Options group, so the edge used to stay frozen); the rest were right. The amounts are still untested in After Effects; a wrong name is reported as `property_missing`, never thrown.

Checked: the slow suite ran for the first time in this line of work, against the pip `bpy` 5.3.1 module through a `blender` shim (31 passed, including the older recipes and the end-to-end test). Tiling and loop closure are measured on pixels. The overlay runs against the Roblox mock; breaking it fails the test. Not checked: the official Blender binary, 4.x LTS, anything in Roblox Studio or After Effects.

Next, in order: mesh kit (`grid_mesh` shapes written directly in Python, FBX export) with a `MeshPart` player; `beam` branch with the tiling textures; debris and ground decals; After Effects recipes (`focus_lines`, hand-drawn slash) once they can be run in After Effects; frame-by-frame measurement of the five reference videos to replace the synthesized timing tables.

## Open items

- The ambiguities the 22/22 LLM eval found in the references now have written rulings (0.2.0): implied element before the arcane/neutral default; `locked_terms` as phrases; tier words only when they describe scale; AoE primary by role; shake column as a cap (`hit_spark` none at T1-T2); a user value that breaks a patch clause; `hitbox.size_studs` meaning; `MeshPart` and `CameraShake` props; Beam/Trail strip textures; recording a skipped T4+ question; patch counts for T4-T5. The eval has not been re-run against the new wording.
- Directory portal: it blocks `command` hooks and may refuse other executable components for organizations that are not Verified (seen 2026-12-19 on another plugin of the same owner; `claude plugin validate` does not run that check). RGVFX stays skills-only for that reason: no hooks, no bundled MCP server.
- First real run on the user's machine: After Effects recipes and the generated Luau have never executed in the real apps. Uncertain API details are listed in the Task 5 and Task 8 notes below.
- Not built in v1: `blender_mesh` layers, T4-T5 and out-of-scope branches.

## Added beyond the plan

- `vfx-build/scripts/spec_jobs.py`: turns a spec into the Blender job list, the ordered After Effects recipe CFGs and the list of texture files the rig expects. Plain-particle textures (`roblox_native`) get a generic "basic" Blender sprite chosen from the file name.
- Blender recipes render in their own scene `RGVFX_<id>`; element time is set per frame from Python (no keyframes).
- `Play.stop(clone)` for looping effects; shaped emitters sit on an invisible Part instead of an Attachment.

## Second research pass: the masters (0.5.0)

Notes in `research_notes/Riset master Blender AE Roblox/`: real-time VFX leads, After Effects scripters, hand-drawn FX animators, Blender artists, Roblox VFX artists and code, and frame measurements of the owner's five reference videos.

- `vfx-enhance`: an importance ladder next to the tier; the five design points now carry the hitbox, one flash, the pre-impact beat, the fade order and reading without Bloom; the playing context is recorded; kits name three signature things; the quality bar is the five-principle gate with a nine-line check. New checker warning `V02`: below T4 only the primary and a flash touch pure white.
- `elements.md`: birth, motion and death per element. `recipes.md`: violence on every frame, settling shapes on twos, polarity-flip impact frames, glow as its own pass. `roblox-limits.md`: Brightness, spark Speed and Drag recalibrated against 1,911 shipped community effects.
- Build: `lightning` is redrawn every frame with blank flicker cells; `cel_finish` boils Roughen Edges' real Evolution (`-0009`); the camera shake no longer drifts and uses noise with roll; `ink` impact frames; `EmitDuration` is written for other tools.

Checked: fast suite, slow Blender suite, Luau runtime scenarios (a shake test fails when the offset is not taken back out). Not checked in Roblox Studio: whether ColorCorrection accepts Contrast ±25000, whether Particle `Size` is the full width or half of it (a tool author measured half; the API reference says full).

## Mesh layers (0.6.0)

All five reference videos carry their silhouette on meshes. `blender_mesh` layers are now built: `recipes/blender/rgvfx_mesh.py` makes eight shapes (slash arc, ring, radial ring, dome, spike, tornado, helix ribbon, shard) from vertex and UV arrays and exports FBX; `spec_jobs.py` plans one export per layer; the build script creates the MeshPart from its uploaded asset, hidden, with `roblox.motion` as attributes; `Play` eases its scale and spin and fades it over the layer's life. Example: `fire_slash_mesh_t3`.

Checked: every shape exports in bpy 5.3.1 with UVs in 0..1 and no degenerate faces; the runtime pose and fade run in the Luau mock (breaking the fade or the ease fails the test). Not checked: the FBX import into Studio (scale, vertex alpha, double-sided), and `CreateMeshPartAsync` from the build script.

## Unverified in the real apps

- Roblox: Cylinder emitter axis on a Part; writing `ModuleScript.Source` from `execute_luau`; mesh creation calls; what the placeholder image looks like with a flipbook layout.
- After Effects: shape-layer matchNames (Glow `ADBE Glo2-0002/3/4` are now confirmed by public property dumps, Threshold on a 0-255 script scale), the file name AE gives a one-frame PNG, sequence import details. All are guarded and reported, never thrown.

## What exists

- `.claude-plugin/marketplace.json`, `plugins/rgvfx/.claude-plugin/plugin.json`
- `plugins/rgvfx/skills/vfx-enhance/SKILL.md` and `plugins/rgvfx/skills/vfx-build/SKILL.md` — complete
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

1. `bash tools/fetch_dev_tools.sh && pytest -q` (all passing).
2. All 10 plan tasks are done. Next work is under "Open items".
3. Blender 5.2+ is needed for Task 7 tests (`blender` on PATH; headless with Cycles works without a GPU).
