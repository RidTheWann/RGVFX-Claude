# RGVFX Plugin Implementation Plan

**Goal:** Build the RGVFX Claude Code plugin: skill `vfx-enhance` (turns a vague VFX request into a premium brief + machine-checked `spec.json`) and skill `vfx-build` (builds in-scope effects through Blender, After Effects and Roblox Studio MCP servers), distributed from this repo as a plugin marketplace.

**Architecture:** Knowledge lives in Markdown reference files the skills load on demand; every hard rule (Roblox limits, tier budgets, timing rules) lives once in `rgvfx_rules.py` and is enforced by a deterministic checker `check_spec.py`, which is the enhancer's stage-5 self-check and the build gate. App-side code is deterministic: a Python generator turns `spec.json` into Luau, parametric bpy recipes render flipbooks, and ExtendScript templates are filled with a CFG block. Claude orchestrates; generated code does the precise work.

**Tech Stack:** Markdown skills (Claude Code plugin format), Python 3.10+ stdlib (+ numpy, only inside Blender or for sheet packing), Blender 5.2+ `bpy`, ExtendScript (ES3) for AE, Luau for Roblox. Dev-only: pytest, Node 22 + `acorn` (ES3 parse check), Luau CLI `luau-compile` (syntax check), Blender 5.3.1 headless at `/usr/local/bin/blender`.

**Spec:** `docs/design/2026-12-19-rgvfx-enhancer-design.md` (research backing: `docs/research/*.md`)

## Global Constraints

- Plugin source root: `plugins/rgvfx/`. Repo root holds `.claude-plugin/marketplace.json`, `tests/`, `evals/`, `docs/`. Only `plugins/rgvfx/` ships.
- Shipped Python is stdlib-only, except `rgvfx_sheet.py` (numpy, available in Blender's bundled Python). Python ≥3.10 syntax.
- Blender floor 5.2.0 (`bpy.app.version >= (5, 2, 0)`); use 5.x API: `scene.compositing_node_group` (not `scene.node_tree`), `image_settings.media_type` set before `file_format`, GN inputs via `mod.properties`. View transform `Standard` for game textures.
- ExtendScript must parse as ES3; effects/properties are addressed by **matchName** only; every script is find-or-create, idempotent, and returns a JSON report string.
- Roblox limits (verbatim from spec §3): flipbook ≤30 fps; layouts Grid2x2/4x4/8x8 (+Custom); texture ≤1024², size an exact multiple of the grid; Lifetime ≤20 s; Rate ≤400/s desktop, ≤100/s mobile; Number/ColorSequence ≤20 keypoints; `LightEmission=1` = additive; image ID not decal ID; no true distortion.
- Timing: authoring fps = 30. One-shot impact phase must start within the first 25% of `total_f`.
- Tiers (rule of thumb from research §6): T1 2–3 layers ≤3 emitters 0 lights ≤40 alive; T2 4–5, ≤5, 0, ≤80; T3 6–8, ≤8, 1, ≤150; T4 9–14, ≤12, 2, ≤250; T5 15–24, ≤20, 3, ≤400. Default tier T3.
- v1 build scope: branches `slash, projectile, aoe, aura, hit_spark`, tiers 1–3. Everything else stops at brief + spec.
- Roblox output = rig under `ReplicatedStorage/RGVFX/<id>` + ModuleScript `ReplicatedStorage/RGVFX/Play` with `play(template, cframe, parent?)`. No gameplay wiring.
- Confirmation required before: first write in each app, Roblox upload, enabling AE eval/JSX, renders > ~2 min, deleting outside the handoff folder.
- **All documentation is English** (SKILL.md files, references, READMEs, docs, code comments). Only the runtime VFX Brief the skill writes for a user follows that user's language; `spec.json`, file names and code are English.
- Commit messages end with the session attribution lines (see repo convention in git log).

## Review Focus

1. **User-stated values that break a branch default** (e.g. "tebasan es 2 detik"): the user's value must survive; `check_spec` reports a *warning* for out-of-range branch duration, never an error. → test in Task 2.
2. **Non-English / mixed-language requests**: locked terms kept verbatim in `locked_terms`, brief in the user's language. → eval cases in Task 4.
3. **Out-of-scope spec handed to build** (T4 slash, explosion T2): `is_buildable` is false and `vfx-build` says what it can build instead, without erroring. → test in Task 2, instruction + test in Task 9.
4. **Re-running a build step** (MCP timeout then retry): no duplicate instances/objects/layers. → tests in Tasks 5, 7, 8.
5. **No texture uploaded yet**: Luau uses the placeholder image and tags `NeedsTexture=true`; the report lists the files the user must upload. → test in Task 5.

---

## File Structure

```
.claude-plugin/marketplace.json                 # marketplace manifest (repo = marketplace)
plugins/rgvfx/.claude-plugin/plugin.json        # plugin manifest
plugins/rgvfx/README.md                         # user-facing: prerequisites, install, usage
plugins/rgvfx/skills/vfx-enhance/
  SKILL.md                                      # the enhancer (6-stage pipeline, core rules, output format)
  references/taxonomy.md  timing.md  elements.md  tiers.md
             patches.md   roblox-limits.md  spec-schema.md  examples.md  style-profile.md
  scripts/rgvfx_rules.py                        # single source of hard rules/constants
  scripts/check_spec.py                         # stage-5 checker + build gate (CLI + API)
  scripts/examples/*.json                       # canonical example specs (also test fixtures)
plugins/rgvfx/skills/vfx-build/
  SKILL.md                                      # MCP detection, order, confirmations, fallback ladder
  references/mcp-contract.md  handoff.md  blender-recipes.md  ae-recipes.md  roblox-recipes.md
  scripts/spec_to_luau.py                       # spec.json -> Luau build script
  scripts/render_jsx.py                         # AE recipe + CFG -> self-contained .jsx
  recipes/roblox/RGVFXPlay.luau                 # play() ModuleScript source
  recipes/blender/rgvfx_bl.py                   # scene setup, recipes, render, pack (bpy)
  recipes/blender/rgvfx_sheet.py                # numpy-only sheet packing + edge dilation
  recipes/ae/rgvfx_lib.jsx                      # ES3 helpers
  recipes/ae/hitspark.jsx  glow_grade.jsx  sheet_comp.jsx
tests/                                          # pytest (not shipped)
  conftest.py  test_structure.py  test_check_spec.py  test_references.py  test_enhance_skill.py
  test_spec_to_luau.py  test_sheet.py  test_blender_recipes.py  test_render_jsx.py  test_build_skill.py
  js/parse_es3.mjs
evals/enhance_cases.json  evals/score_specs.py  # LLM eval set for vfx-enhance
tools/fetch_dev_tools.sh                        # installs luau CLI + acorn into tools/ (gitignored)
package.json                                    # devDependency acorn
pytest.ini  .gitignore
```

---

### Task 1: Plugin scaffold, dev tooling, structure test

**Files:**
- Create: `.claude-plugin/marketplace.json`, `plugins/rgvfx/.claude-plugin/plugin.json`, `plugins/rgvfx/skills/vfx-enhance/SKILL.md` (stub), `plugins/rgvfx/skills/vfx-build/SKILL.md` (stub), `pytest.ini`, `.gitignore`, `package.json`, `tools/fetch_dev_tools.sh`, `tests/conftest.py`, `tests/test_structure.py`

**Interfaces:**
- Produces: `tests/conftest.py` fixtures `repo_root() -> Path`, `plugin_root() -> Path`, `skill_dir(name: str) -> Path`, `luau_compile() -> Path` (fails the test, not skips, if `tools/luau/luau-compile` missing), `node_parse_es3(path: Path) -> subprocess.CompletedProcess`. Helper `read_frontmatter(path: Path) -> dict` (parses the `---` YAML block of simple `key: value` lines, stdlib only).

- [ ] **Step 1: Write failing tests** in `tests/test_structure.py`:
  - `test_marketplace_manifest`: JSON loads; `name == "rgvfx"`; `plugins[0].name == "rgvfx"`, `plugins[0].source == "./plugins/rgvfx"`.
  - `test_plugin_manifest`: `name == "rgvfx"`, has `version` matching `^\d+\.\d+\.\d+$`, `description`, `license == "MIT"`.
  - `test_skill_frontmatter[vfx-enhance|vfx-build]`: frontmatter `name` equals the folder name, `description` 50–1024 chars.
- [ ] **Step 2: Run** `pytest tests/test_structure.py -v` → FAIL (files missing).
- [ ] **Step 3: Create manifests and stubs.** Check current field names against the Claude Code plugin docs (code.claude.com/docs, "plugin marketplaces") before writing; keep only documented fields. Stub SKILL.md files carry real frontmatter (final descriptions come in Tasks 4/9). `.gitignore`: `tools/luau/`, `node_modules/`, `__pycache__/`, `.pytest_cache/`, `tests/_out/`. `tools/fetch_dev_tools.sh`: download `https://github.com/luau-lang/luau/releases/latest/download/luau-ubuntu.zip` into `tools/luau/`, then `npm install` (acorn ^8). `pytest.ini`: `testpaths = tests`, marker `slow: runs headless Blender`.
- [ ] **Step 4: Run** `bash tools/fetch_dev_tools.sh && pytest tests/test_structure.py -v` → PASS.
- [ ] **Step 5: Commit** `git add .claude-plugin plugins pytest.ini .gitignore package.json package-lock.json tools/fetch_dev_tools.sh tests && git commit -m "Scaffold RGVFX plugin and dev tooling"`

---

### Task 2: Rules constants + `check_spec` (stage-5 self-check and build gate)

**Files:**
- Create: `plugins/rgvfx/skills/vfx-enhance/scripts/rgvfx_rules.py`, `.../scripts/check_spec.py`, `.../scripts/examples/{fire_slash_t3,ice_projectile_t2,poison_aoe_t3,heal_aura_t2,lightning_hitspark_t1}.json`
- Test: `tests/test_check_spec.py`

**Interfaces:**
- Produces (`rgvfx_rules.py`):
  - `FPS = 30`, `IMPACT_MAX_FRACTION = 0.25`
  - `BRANCHES: dict[str, dict]` keys exactly `slash, projectile, aoe, aura, explosion, beam, summon, heal, ambience, ui_screen, hit_spark, death_dissolve`; each `{"duration_s": (min, max), "loop": "one_shot"|"loop"|"mixed"}` with durations: slash (0.3,0.6), projectile (0.3,2.0), aoe (0.5,3.0), aura (1.0,3.0), explosion (0.6,2.5), beam (0.3,3.0), summon (0.5,4.0), heal (0.6,1.5), ambience (1.0,10.0), ui_screen (0.1,0.5), hit_spark (0.15,0.4), death_dissolve (0.6,2.0)
  - `TIERS: dict[int, dict]` = `{"layers": (min,max), "max_emitters", "max_lights", "max_alive"}` per Global Constraints
  - `ROLES = {"telegraph","payoff","state","feedback","ambience"}`; `ELEMENTS` (fire, ice, lightning, poison, water, earth, wind, holy, shadow, arcane, nature, tech, neutral); `STYLES` (stylized_toon, anime, semi_real, realistic, pixel, low_poly); `PHASES` (telegraph, anticipation, impact, sustain, dissipation); `LAYER_ROLES` (core, body, glow, secondary, smoke, shockwave, decal, light, camera, telegraph, trail, beam); `SOURCES` (roblox_native, blender_flipbook, blender_mesh, ae_flipbook, ae_texture); `ROBLOX_CLASSES` (ParticleEmitter, Beam, Trail, PointLight, MeshPart, CameraShake)
  - `ROBLOX = {"max_lifetime": 20, "max_rate_pc": 400, "max_rate_mobile": 100, "max_keypoints": 20, "max_texture_px": 1024, "grids": {"1x1":1,"2x2":2,"4x4":4,"8x8":8}, "max_flipbook_fps": 30}`
  - `BUILD_SCOPE = {"branches": {"slash","projectile","aoe","aura","hit_spark"}, "max_tier": 3}`
  - `PATCH_ID_RE = r"^(U|B|R|BL|AE)\d{2}$"`
- Produces (`check_spec.py`): `@dataclass Issue(rule: str, level: Literal["error","warning"], path: str, message: str)`; `check_spec(spec: dict) -> list[Issue]`; `is_buildable(spec: dict) -> tuple[bool, str]` (reason string); CLI `python check_spec.py SPEC.json [--json]` → exit 0 no errors, 1 errors, 2 unreadable/invalid JSON. `--json` prints `{"ok": bool, "buildable": bool, "buildable_reason": str, "issues": [Issue...]}`.
- Spec JSON shape (copy into `references/spec-schema.md` in Task 3): top-level `rgvfx_spec` (=1), `id` (`^[a-z0-9_]{3,48}$`), `purpose`, `branch`, `role`, `element`, `style`, `tier` (1–5), `loop` (bool), `locked_terms` [str], `timing` {`fps`, `total_f`, `phases` [{`name`,`start_f`,`end_f`}]}, `palette` {`core`,`mid`,`edge`,`smoke`|null} hex `#RRGGBB`, `hitbox` {`shape`,`size_studs`}, `camera` {`distance`,`shake`: none|micro|light|medium|heavy}, `layers` [{`id`,`role`,`primary`,`start_f`,`dur_f`,`blend`: additive|alpha,`source`,`texture`|null {`file`,`grid`,`frames`,`size_px`,`bg`: black|rgba,`mode`: OneShot|Loop|PingPong|Random},`roblox` {`class`,`emit_count`?,`props` {...}}}], `budget` {`devices`,`max_emitters`,`max_alive`}, `patches` [id], `assumptions` [{`field`,`value`,`reason`}], `acceptance` [str]. Roblox prop encoding: NumberRange `[min,max]`; NumberSequence `[[t,v,env?],...]`; ColorSequence `[[t,"#RRGGBB"],...]`; Vector2/3 arrays; enums as their item name string.

- [ ] **Step 1: Write failing tests** in `tests/test_check_spec.py` (a fixture loads `fire_slash_t3.json`; each test mutates a deep copy):
  - `test_examples_pass[all 5]`: no `error` issues; `is_buildable` true for all five.
  - `test_S01_missing_field`: delete `layers` → error rule `S01`, path `layers`.
  - `test_S01_bad_enum`: `branch="laser"` → `S01`.
  - `test_S02_exactly_one_primary`: two layers `primary=True` → `S02`; zero → `S02`.
  - `test_T01_duration_out_of_branch_range_is_warning`: slash `total_f=60` (2.0 s) → issue `T01` level `warning`, and `check_spec` has no errors (Review Focus 1).
  - `test_T02_impact_late`: impact `start_f` = 30% of `total_f`, `loop=False` → error `T02`; same with `loop=True` → no `T02`.
  - `test_T03_layer_past_end`: layer `start_f+dur_f > total_f` → error `T03`.
  - `test_L01_loop_needs_sustain` / `oneshot_needs_impact` → error `L01`.
  - `test_B01_too_many_layers_for_tier`: tier 1 with 4 layers → error `B01`; tier 3 with 5 layers → warning `B01`.
  - `test_B02_emitters_and_lights`: tier 2 with 1 PointLight → error `B02`.
  - `test_B03_alive_estimate`: one-shot sum of `emit_count` 200 at tier 3 → error `B03`; loop estimate = Σ `Rate × Lifetime[1]`.
  - `test_R01_keypoints`: 21-point `Size` → error `R01`; times not starting 0 / ending 1 / not ascending → `R01`.
  - `test_R02_lifetime_cap`: `Lifetime=[0.5,21]` → `R02`.
  - `test_R03_rate`: `Rate=500` → error `R03`; aggregate `Rate` 150 with `"mobile"` in devices → warning `R03`.
  - `test_R04_texture`: `size_px=1536` → `R04`; `size_px=1000, grid="8x8"` → `R04`; `frames=20, grid="4x4"` → `R04`.
  - `test_R05_flipbook_fps`: `FlipbookFramerate=[24,40]` → `R05`.
  - `test_R06_blend_light_emission`: additive layer with `LightEmission=0` → error `R06`.
  - `test_P01_popping`: ParticleEmitter `Transparency` last value < 1 → error `P01`.
  - `test_V01_white_body`: role `body` `Color` keypoint `#FFFFFF` → warning `V01`.
  - `test_patch_ids`: patch `"X9"` → error `S01`.
  - `test_not_buildable`: tier 4 slash → `(False, reason mentions "tier")`; `explosion` tier 2 → `(False, reason mentions "branch")` (Review Focus 3).
  - `test_cli_exit_codes(tmp_path)`: valid → 0; invalid spec → 1; non-JSON file → 2; `--json` output parses and has keys `ok, buildable, buildable_reason, issues`.
- [ ] **Step 2: Run** `pytest tests/test_check_spec.py -v` → FAIL (module missing).
- [ ] **Step 3: Implement** `rgvfx_rules.py` constants and `check_spec.py` rules S01, S02, T01–T03, L01, B01–B03, R01–R06, P01, V01 as listed (rule IDs and levels exactly as in the tests). Write the five example specs as complete, realistic specs using research palettes (`docs/research/vfx-pipeline-standards.md` §5) and branch anatomy (§1.1); `fire_slash_t3` must match the design doc example (§5.6: 17 frames, 9 layers… trim to ≤8 layers to fit T3 by merging camera micro-shake into `camera.shake`).
- [ ] **Step 4: Run** `pytest tests/test_check_spec.py -v` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Add rules constants and spec checker"` (add the three paths).

---

### Task 3: `vfx-enhance` reference knowledge

**Files:**
- Create: `plugins/rgvfx/skills/vfx-enhance/references/{taxonomy,timing,elements,tiers,patches,roblox-limits,spec-schema,examples,style-profile}.md`
- Test: `tests/test_references.py`

**Interfaces:**
- Consumes: `rgvfx_rules.BRANCHES`, `TIERS`, `ELEMENTS`, `ROBLOX`, `PATCH_ID_RE`; example specs from Task 2.
- Produces: `patches.md` table rows `| <ID> | <failure> | <patch text> | <applies to> |` with IDs matching `PATCH_ID_RE` (U = universal, B = branch, R = Roblox, BL = Blender, AE = After Effects); `taxonomy.md` has one `### <branch_id>` heading per branch; `tiers.md` has one row per tier `| T<n> |`.

Content source: condense (don't copy wholesale) `docs/research/vfx-pipeline-standards.md` §1–6, §8.5, §9; `blender-vfx-advanced.md` §10; `after-effects-vfx-advanced.md` §6.3, §10. Each file ≤ ~1,500 words, tables over prose, drop source URLs and "(unverified)" items that are not needed for decisions. `style-profile.md` defines `RGVFX/style.json` fields: `style`, `palette_overrides`, `team_colors`, `shape_rules`, `noise_density` (low|medium|high), `outline` (none|thin|bold), `references` [str], and the rule "explicit user words beat the profile".

- [ ] **Step 1: Write failing tests** in `tests/test_references.py`:
  - `test_taxonomy_lists_every_branch`: set of `### ` headings == `set(BRANCHES)`.
  - `test_tiers_table_matches_rules`: for each tier, the row contains its `layers` range and `max_alive` from `TIERS`.
  - `test_elements_cover_rules`: every element in `ELEMENTS` except `neutral` has a row.
  - `test_patch_ids_valid_and_unique`: all IDs match `PATCH_ID_RE`, no duplicates, ≥ 40 rows.
  - `test_example_specs_use_known_patches`: every patch ID in `scripts/examples/*.json` exists in `patches.md`.
  - `test_roblox_limits_mention_numbers`: file contains `20` keypoints, `1024`, `30` fps, `400`, `100`.
  - `test_examples_md_embeds_valid_specs`: every ```json block in `examples.md` parses and passes `check_spec` with no errors.
  - `test_reference_size`: each file ≤ 2,000 words.
- [ ] **Step 2: Run** `pytest tests/test_references.py -v` → FAIL.
- [ ] **Step 3: Write the nine reference files.** `examples.md` holds three worked examples (input → brief → spec), written in English; one has an Indonesian user input (`tebasan pedang api`, quoted verbatim with an English gloss) and one has a user-stated out-of-range value.
- [ ] **Step 4: Run** `pytest tests/test_references.py tests/test_check_spec.py -v` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Add vfx-enhance reference knowledge"`

---

### Task 4: `vfx-enhance` SKILL.md (the premium enhancer) + eval set

**Files:**
- Modify: `plugins/rgvfx/skills/vfx-enhance/SKILL.md`
- Create: `evals/enhance_cases.json`, `evals/score_specs.py`
- Test: `tests/test_enhance_skill.py`

**Interfaces:**
- Consumes: references (Task 3), `scripts/check_spec.py` (Task 2).
- Produces: `evals/score_specs.py` CLI `python evals/score_specs.py CASES.json SPECS_DIR` → per case `{id, spec_found, check_ok, branch_ok, tier_ok, element_ok, locked_terms_ok}` and a total; exit 0 if all pass. Case shape: `{"id", "prompt", "expect": {"branch", "tier", "element", "locked_terms": [..]}}`; spec file `SPECS_DIR/<id>.json`.

SKILL.md must contain, in this order (keep body ≤ 400 lines; details live in references):
1. When to use (any request to design/describe/improve a game VFX; also called by `vfx-build`).
2. Core rules (design §5.2, all 7, verbatim meaning).
3. The 6-stage pipeline (design §5.1) with, per stage, which reference file to read.
4. Clarifying-question rule: at most one, only if the answer changes the branch, or for T4+.
5. Style profile: read `RGVFX/style.json` in the project if present; offer to create it on the first effect.
6. Output format: **VFX Brief** with sections *Purpose, Summary (branch · tier · duration · loop), Timeline, Layers, Palette & shape, Patches, What I assumed* — SKILL.md is written in English and instructs Claude to write the brief (including these headings) in the user's language; then write `spec.json` to `RGVFX/<id>/spec.json` (or show it inline when no project folder), then run `python <this skill dir>/scripts/check_spec.py <path> --json` and fix every error before showing the result; report warnings under "What I assumed".
7. Scope note: if `is_buildable` is false, say the brief is complete and that `vfx-build` v1 builds slash/projectile/AoE/aura/hit-spark at T1–T3.
8. Frontmatter `description`: states it turns short or vague VFX requests (any language) into a professional VFX brief and spec for Roblox, and triggers on words like VFX, effect, efek, particle, slash, aura, explosion, magic, skill effect.

- [ ] **Step 1: Write failing tests** in `tests/test_enhance_skill.py`:
  - `test_frontmatter`: `name == "vfx-enhance"`; description contains `VFX` and `Roblox` and ≤1024 chars.
  - `test_body_length`: ≤ 400 lines.
  - `test_links_resolve`: every `references/*.md` and `scripts/*.py` path mentioned exists; every file in `references/` is mentioned.
  - `test_required_sections`: contains the strings `What I assumed`, `user's language`, `check_spec.py`, `locked_terms`, `T3`, `style.json`.
  - `test_eval_cases_shape`: ≥ 20 cases; ≥ 6 Indonesian prompts; every `expect.branch` in `BRANCHES`; covers all 5 build-scope branches and at least 3 out-of-scope branches; includes the cases `tebasan es 2 detik` (user value wins) and `aura api tapi simpel` (tier ≤ 2).
  - `test_score_specs_cli(tmp_path)`: with the five example specs copied as specs for matching synthetic cases → exit 0; break one `branch` → exit 1.
- [ ] **Step 2: Run** `pytest tests/test_enhance_skill.py -v` → FAIL.
- [ ] **Step 3: Write SKILL.md, `enhance_cases.json`, `score_specs.py`.**
- [ ] **Step 4: Run** `pytest tests/test_enhance_skill.py -v` → PASS.
- [ ] **Step 5: LLM eval.** Dispatch one fresh subagent with: "Load and follow `plugins/rgvfx/skills/vfx-enhance/SKILL.md`. For each case in `evals/enhance_cases.json`, produce the spec and save it to `tests/_out/evals/<id>.json`." Then run `python evals/score_specs.py evals/enhance_cases.json tests/_out/evals`. Expected: ≥ 18/20 pass; for each failure, fix SKILL.md or a reference (not the case) and rerun the failing cases. Record the final score in the commit message.
- [ ] **Step 6: Commit** `git commit -m "Write vfx-enhance skill and eval set (eval: N/20)"`

---

### Task 5: `spec_to_luau` generator + `play()` module

**Files:**
- Create: `plugins/rgvfx/skills/vfx-build/scripts/spec_to_luau.py`, `plugins/rgvfx/skills/vfx-build/recipes/roblox/RGVFXPlay.luau`
- Test: `tests/test_spec_to_luau.py`

**Interfaces:**
- Consumes: `rgvfx_rules` (imported via `sys.path` insert of `Path(__file__).resolve().parents[2] / "vfx-enhance" / "scripts"`), example specs.
- Produces: `generate_build_script(spec: dict, asset_ids: dict[str, str] | None = None, play_source: str | None = None) -> str`; `PLACEHOLDER_TEXTURE = "rbxassetid://6101261905"`; CLI `python spec_to_luau.py SPEC.json [--assets asset_ids.json] [--out build.luau]` (default embeds `RGVFXPlay.luau` as `play_source`). Generated script contract:
  - Plain Luau (run in Studio Edit context via `execute_luau`, or pasted into the Command Bar as fallback) that: gets/creates `ReplicatedStorage.RGVFX` Folder; **destroys any existing child named `<id>`** then creates Model `<id>` with attributes `Branch, Tier, TotalSeconds, SpecVersion, CameraShake` (from `camera.shake`), `RGVFX=true`;
  - Layer class `CameraShake` creates no instance (it only feeds the `CameraShake` attribute); class `MeshPart` is created only when `asset_ids` has its mesh file, otherwise skipped with a report warning `mesh_missing:<file>`; creates `Root` Part (Anchored, CanCollide/CanQuery/CanTouch false, Transparency 1, Size 0.2³); per layer an Attachment named after the layer id (Beam/Trail: `<id>_A0`, `<id>_A1` offset ±`hitbox.size_studs/2` on X); the Roblox instance with props applied; attributes `EmitCount`, `EmitDelay = start_f/30`, `ActiveTime = dur_f/30`, `SourceFile` (texture file), `NeedsTexture` (bool).
  - ParticleEmitter: `Enabled=false` for one-shot specs, `true` for loop specs.
  - Creates/updates ModuleScript `ReplicatedStorage.RGVFX.Play` with `Source = play_source` (find-or-create, never duplicated).
  - Ends with `return HttpService:JSONEncode(report)` where report = `{id, instances: <count>, needs_texture: [files], warnings: [..]}`.
- `RGVFXPlay.luau` exports `Play.play(template: Instance, cf: CFrame, parent: Instance?): Instance` — clones, positions `Root`, emits each ParticleEmitter after its `EmitDelay` with `EmitCount`, enables Beams/Trails for `ActiveTime`, tweens PointLight `Brightness` to 0 over `ActiveTime`, applies a camera shake only when `RunService:IsClient()` and the model attribute `CameraShake` (none|micro|light|medium|heavy) is not `none`, and `Debris:AddItem` after `max(EmitDelay + Lifetime.Max, ActiveTime) + 0.1` (never destroys right after `Emit`).

- [ ] **Step 1: Write failing tests** in `tests/test_spec_to_luau.py`:
  - `test_compiles[each example]`: write output to `tests/_out/<id>.luau`; `luau-compile --text <file>` exit 0. Same for `RGVFXPlay.luau`.
  - `test_idempotent_rebuild`: output contains `:FindFirstChild("<id>")` followed by `:Destroy()` before `Instance.new("Model")`; ModuleScript `Play` created via find-or-create (Review Focus 4).
  - `test_emitter_props`: for `fire_slash_t3`, output contains `LightEmission = 1` for additive layers, `NumberSequence.new`, `ColorSequence.new`, `Color3.fromHex("FFF7D6")`, `Enabled = false`.
  - `test_placeholder_when_no_asset` (Review Focus 5): no `asset_ids` → every texture uses `PLACEHOLDER_TEXTURE`, `NeedsTexture` attribute `true`, report lists files; with `asset_ids={"slash_arc_4x4.png": "123"}` → `rbxassetid://123` and `NeedsTexture` false for that layer.
  - `test_flipbook_props`: texture grid `4x4` → `Enum.ParticleFlipbookLayout.Grid4x4` and `Enum.ParticleFlipbookMode.OneShot`.
  - `test_beam_two_attachments`: a spec layer with class `Beam` → two attachments named `<id>_A0`/`<id>_A1` and `Attachment0`/`Attachment1` assigned.
  - `test_rejects_invalid_spec`: spec failing `check_spec` → raises `ValueError` listing rule IDs; out-of-scope spec → `ValueError` mentioning the `is_buildable` reason.
  - `test_play_module_contract`: `RGVFXPlay.luau` contains `function Play.play(`, `Debris`, `EmitDelay`, `IsClient`, and no `:Destroy()` directly after `:Emit(`.
- [ ] **Step 2: Run** `pytest tests/test_spec_to_luau.py -v` → FAIL.
- [ ] **Step 3: Implement** the generator with a `PROP_TYPES: dict[str, str]` map (prop name → `number|bool|string|enum:<EnumType>|NumberRange|NumberSequence|ColorSequence|Vector2|Vector3|Color3`) driving value emission; unknown props → generator `ValueError`. Write `RGVFXPlay.luau`.
- [ ] **Step 4: Run** `pytest tests/test_spec_to_luau.py -v` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Add spec-to-Luau generator and play() module"`

---

### Task 6: Flipbook sheet packing (numpy core)

**Files:**
- Create: `plugins/rgvfx/skills/vfx-build/recipes/blender/rgvfx_sheet.py`
- Test: `tests/test_sheet.py`

**Interfaces:**
- Produces: `pack_frames(frames: list[np.ndarray], grid: int, pad_px: int = 2) -> np.ndarray` (frames are HxWx4 float32 0–1, top-down rows; frame 0 at **top-left**, row-major; each frame is downscaled by box filter if needed to fit `cell = size // grid` minus padding; output `(grid*cell, grid*cell, 4)`); `dilate_rgb(img: np.ndarray, px: int = 4) -> np.ndarray` (copies nearest opaque RGB into transparent pixels up to `px` away, alpha unchanged); `fit_report(frames) -> dict` with `max_extent_fraction` (largest non-transparent bbox / frame size).

- [ ] **Step 1: Write failing tests** in `tests/test_sheet.py`:
  - `test_frame_order_top_left`: 16 frames each filled with value `i/15` in R, grid 4 → sheet cell (row 0, col 0) R≈0, cell (row 3, col 3) R≈1, cell (row 0, col 1) R≈1/15.
  - `test_padding_transparent`: pad 2 → alpha of the 2-px border of every cell is 0.
  - `test_too_many_frames`: 17 frames, grid 4 → `ValueError`.
  - `test_dilate_fills_rgb_not_alpha`: red opaque dot on transparent black → after `dilate_rgb(px=4)` pixels within 4 px have R=1, alpha still 0; pixels 6 px away unchanged.
  - `test_fit_report`: disc covering 50% width → `max_extent_fraction` ≈ 0.5.
- [ ] **Step 2: Run** `pytest tests/test_sheet.py -v` → FAIL.
- [ ] **Step 3: Implement** with numpy only (no PIL, no bpy).
- [ ] **Step 4: Run** `pytest tests/test_sheet.py -v` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Add flipbook sheet packing core"`

---

### Task 7: Blender recipes (scene setup, procedural elements, render, pack)

**Files:**
- Create: `plugins/rgvfx/skills/vfx-build/recipes/blender/rgvfx_bl.py`
- Test: `tests/test_blender_recipes.py` (all marked `@pytest.mark.slow`), helper script `tests/blender_runner.py` (run inside Blender: reads a JSON job from argv after `--`, calls `rgvfx_bl`, writes a JSON result)

**Interfaces:**
- Consumes: `rgvfx_sheet.pack_frames`, `dilate_rgb`, `fit_report` (Task 6), imported from the same folder.
- Produces (all return JSON-serializable dicts; all objects tagged `obj["rgvfx"] = "<effect_id>:<element>"`):
  - `check_version(min_version=(5, 2, 0)) -> dict` → `{"ok", "version"}`
  - `setup_scene(cfg: dict) -> dict`; cfg keys `effect_id`, `cell_px` (default 256), `frames` (default 16), `bg` (`"black"`|`"rgba"`), `engine` (`"CYCLES"` default, `"BLENDER_EEVEE"`); sets fps 30, frame range 1..frames, orthographic camera at (0,0,10) looking −Z with `ortho_scale = 2.0`, view transform `Standard`, film transparent iff `bg == "rgba"`, world color black, PNG RGBA 8-bit output.
  - `clear_effect(effect_id: str) -> int` (deletes tagged objects, returns count)
  - Element builders, each `build_<name>(cfg: dict) -> dict` returning `{"objects": [names]}`, all content kept inside a radius of 0.9 (≤ 90% of the cell), grayscale emission (color comes from Roblox `ColorSequence`): `slash_arc` (crescent sweep 0→`arc_deg`, default 150, leading edge brightest, fades over last 40% of frames), `shockwave_ring` (ring scale 0.2→0.9 with ease-out, alpha fade), `glow_orb` (soft radial falloff, static or pulse), `spark_streak` (thin stretched streak, single frame), `star_flash` (4-point star, peaks frame 2, gone by frame 6), `erosion_puff` (noise-textured disc eroded by animated threshold, for smoke/dissipation).
  - `render_frames(out_dir: str) -> list[str]` (renders the frame range to `out_dir/####.png`)
  - `pack_sheet(frame_paths: list[str], grid: int, out_path: str, pad_px: int = 2, dilate_px: int = 4) -> dict` (loads via `bpy.data.images`, flips to top-down, calls `pack_frames` → `dilate_rgb`, saves PNG; returns `{"path", "size_px", "frames", "max_extent_fraction"}`)
  - `run_job(job: dict) -> dict`: `{"effect_id", "element", "cfg", "out_dir", "grid"}` → setup → clear → build → render → pack; the single entry point the MCP chunk calls.

- [ ] **Step 1: Write failing tests** in `tests/test_blender_recipes.py` (each runs `blender -b --factory-startup -P tests/blender_runner.py -- <job.json>` with `cell_px=128`, `frames=16`, Cycles 8 samples):
  - `test_version_check`: `ok` true, version starts with `5.`.
  - `test_slash_arc_sheet`: produces 16 frames and a 512² sheet (`4x4` at 128); `max_extent_fraction ≤ 0.9`; first frame and last frame mean alpha differ (animated).
  - `test_star_flash_black_bg`: `bg="black"` → sheet alpha all 1, RGB max > 0.8 at frame 2 cell.
  - `test_idempotent_rerun`: running the same job twice in one Blender session leaves the same tagged object count (Review Focus 4).
  - `test_each_element_renders[shockwave_ring, glow_orb, spark_streak, erosion_puff]`: non-empty sheet, extent ≤ 0.9.
- [ ] **Step 2: Run** `pytest -m slow tests/test_blender_recipes.py -v` → FAIL.
- [ ] **Step 3: Implement `rgvfx_bl.py`** (geometry via bmesh / mesh primitives + emission materials with attribute or keyframed strength; no Mantaflow in v1) and `tests/blender_runner.py`.
- [ ] **Step 4: Run** `pytest -m slow tests/test_blender_recipes.py -v` → PASS. Open two produced sheets with the Read tool and confirm they look like the named element.
- [ ] **Step 5: Commit** `git commit -m "Add Blender flipbook recipes"`

---

### Task 8: After Effects ExtendScript library, recipes, and renderer

**Files:**
- Create: `plugins/rgvfx/skills/vfx-build/recipes/ae/{rgvfx_lib.jsx,hitspark.jsx,glow_grade.jsx,sheet_comp.jsx}`, `plugins/rgvfx/skills/vfx-build/scripts/render_jsx.py`, `tests/js/parse_es3.mjs`
- Test: `tests/test_render_jsx.py`

**Interfaces:**
- Produces:
  - `rgvfx_lib.jsx` (ES3): `RGVFX_json(value): string`; `RGVFX_findOrCreateComp(name, w, h, durSec, fps): CompItem`; `RGVFX_findLayer(comp, tag): Layer|null` (matches `layer.comment == tag`); `RGVFX_tagLayer(layer, tag)`; `RGVFX_addEffect(layer, matchName): PropertyGroup|null` (checks `canAddProperty`, records missing matchName in report); `RGVFX_report: {created: [], updated: [], missing_effects: [], warnings: []}`.
  - Each recipe: first line `var CFG = /*@CFG@*/null;`; body wrapped in `(function(){ app.beginSuppressDialogs(); try { ... } finally { app.endSuppressDialogs(false); } return RGVFX_json(RGVFX_report); })();`; tags `RGVFX:<effect_id>:<role>`. `hitspark.jsx`: comp `RGVFX_<id>_hitspark` (CFG `cell_px`, `frames`, `fps`=30), shape-layer 4-point star + radial streak burst, Glow stack (`ADBE Glo2` ×2, verify name at runtime), stepped timing via `posterizeTime(15)` expression. `glow_grade.jsx`: imports PNG sequence at `CFG.frames_dir`, applies glow stack + Curves (`ADBE CurvesCustom`), places in comp `RGVFX_<id>_grade`. `sheet_comp.jsx`: comp `RGVFX_<id>_sheet` sized `grid*cell_px`, N×N copies of `CFG.source_comp` each offset by `-i/fps` seconds and positioned row-major from top-left, adds to render queue as a single frame with output path `CFG.out_path` and output-module template `CFG.om_template` (default `"RGVFX PNG RGBA Straight"`; if absent, report warning `om_template_missing` and do not render).
  - `render_jsx.py`: `render_jsx(recipe: str, cfg: dict) -> str` (returns lib + recipe with `/*@CFG@*/null` replaced by `json.dumps(cfg)`; raises `KeyError` naming missing required CFG keys per recipe: hitspark `effect_id, cell_px, frames`; glow_grade `effect_id, frames_dir, cell_px, frames`; sheet_comp `effect_id, source_comp, grid, cell_px, frames, out_path`); CLI `python render_jsx.py RECIPE --cfg cfg.json --out OUT.jsx`.

- [ ] **Step 1: Write failing tests** in `tests/test_render_jsx.py`:
  - `test_lib_and_recipes_parse_es3[each file]`: `node tests/js/parse_es3.mjs <file>` exit 0 (`acorn.parse(src, {ecmaVersion: 3})`; ExtendScript-only syntax is not allowed).
  - `test_render_replaces_cfg[each recipe]`: rendered output has no `/*@CFG@*/`, includes lib functions, parses as ES3.
  - `test_missing_cfg_key`: hitspark without `cell_px` → `KeyError` mentioning `cell_px`.
  - `test_matchnames_only`: recipes never call `addProperty(` with a string lacking the `ADBE ` / `CC ` prefix except via `RGVFX_addEffect`.
  - `test_idempotent_shape`: each recipe calls `RGVFX_findLayer` before creating a tagged layer and `RGVFX_findOrCreateComp` for comps (Review Focus 4).
  - `test_cli_writes_handoff(tmp_path)`: CLI writes `OUT.jsx`, exit 0.
- [ ] **Step 2: Run** `pytest tests/test_render_jsx.py -v` → FAIL.
- [ ] **Step 3: Implement** the library, three recipes, the renderer and `parse_es3.mjs`. Use matchNames from `docs/research/after-effects-vfx-advanced.md` §7.5; for any marked unverified, resolve at runtime through `RGVFX_addEffect` and report.
- [ ] **Step 4: Run** `pytest tests/test_render_jsx.py -v` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Add After Effects recipes and renderer"`

---

### Task 9: `vfx-build` SKILL.md + references

**Files:**
- Modify: `plugins/rgvfx/skills/vfx-build/SKILL.md`
- Create: `plugins/rgvfx/skills/vfx-build/references/{mcp-contract,handoff,blender-recipes,ae-recipes,roblox-recipes}.md`
- Test: `tests/test_build_skill.py`

**Interfaces:**
- Consumes: everything from Tasks 2, 5–8 by their CLI/entry names.

SKILL.md must contain, in order (≤ 400 lines):
1. Prerequisites: Claude Code on the same machine as Blender, After Effects, Roblox Studio, each connected via MCP; one-time AE output-module template `RGVFX PNG RGBA Straight`.
2. Step 0 — get a spec: if none, run `vfx-enhance` first. Gate: `check_spec.py --json`; if `buildable` is false, stop and say what is buildable (Review Focus 3).
3. Step 1 — detect MCP servers by tool-name suffix (table from `references/mcp-contract.md`), searching deferred tools first; per app choose dedicated tool → exec tool → ask to enable → script hand-off.
4. Step 2 — handoff folder `<root>/RGVFX/<id>/{spec.json, blender/, ae/, roblox/}`; ask for `<root>` once and store it in `RGVFX/style.json`.
5. Step 3 — per-layer routing by `source`: `blender_flipbook` → `rgvfx_bl.run_job` (one MCP call per job; if a job may exceed the server timeout, use the CLI/background path); `ae_flipbook`/`ae_texture` → `render_jsx.py` then the AE exec tool one recipe at a time, then read back state and a frame; `roblox_native` → no asset work.
6. Step 4 — Roblox: confirm before upload (permanent); upload via `open_cloud_invoke` or ask the user to upload and paste IDs into `roblox/asset_ids.json`; then `spec_to_luau.py --assets`, run via `execute_luau` (Edit), verify with the returned report + `screen_capture`.
7. Confirmation points (Global Constraints list) and "never retry after a timeout before reading state".
8. Final message format: what was built where, IDs/files, what the user must still do (uploads, quality tests on mobile).
9. Frontmatter `description`: builds a VFX spec into real assets through Blender, After Effects and Roblox Studio MCP servers; v1 scope stated.

- [ ] **Step 1: Write failing tests** in `tests/test_build_skill.py`:
  - `test_frontmatter`: `name == "vfx-build"`, description mentions `Blender`, `After Effects`, `Roblox`.
  - `test_links_resolve`: every referenced `references/`, `scripts/`, `recipes/` path exists; every reference file is mentioned.
  - `test_mentions_gate_and_scope`: contains `check_spec.py`, `buildable`, `slash`, `hit_spark`, `T1`, `T3`.
  - `test_confirmation_points`: contains the words `upload`, `confirm`, `timeout`.
  - `test_mcp_contract_tool_names`: `mcp-contract.md` contains `execute_luau`, `screen_capture`, `execute_blender_code`, `run_jsx`, `ae_do`, `execute-script`.
- [ ] **Step 2: Run** `pytest tests/test_build_skill.py -v` → FAIL.
- [ ] **Step 3: Write SKILL.md and the five references** (condense `docs/research/mcp-servers-blender-ae-roblox.md` §3–7 and the recipe interfaces above).
- [ ] **Step 4: Run** `pytest tests/test_build_skill.py -v` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Write vfx-build skill and references"`

---

### Task 10: README, end-to-end dry run, release check

**Files:**
- Create: `plugins/rgvfx/README.md`, `tests/test_e2e.py`
- Modify: root `README.md` (create if absent: what the repo is, how to add the marketplace)

**Interfaces:**
- Consumes: all CLIs.

- [ ] **Step 1: Write failing test** `tests/test_e2e.py::test_fire_slash_pipeline` (`@pytest.mark.slow`): copy `fire_slash_t3.json` to `tmp/RGVFX/fire_sword_slash_t3/spec.json` → `check_spec.py --json` ok + buildable → for each `blender_flipbook` layer run the Blender job → sheet exists at the spec's `texture.file` name and `size_px` → `render_jsx.py hitspark` writes a parseable `.jsx` → `spec_to_luau.py --assets` with fake IDs for the produced files writes `build.luau` that compiles and has no `NeedsTexture` true.
- [ ] **Step 2: Run** `pytest -m slow tests/test_e2e.py -v` → FAIL until wiring gaps are fixed; fix them in the owning files.
- [ ] **Step 3: Write READMEs**: prerequisites (Claude Code local; Blender ≥5.2 + Blender MCP; AE + one of Engine Room / kumoproductions MCP with script execution enabled; Roblox Studio built-in MCP), install (`/plugin marketplace add RidTheWann/RGVFX-Claude`, `/plugin install rgvfx@rgvfx` — confirm exact commands in current docs), usage examples (English text; one example shows an Indonesian request to demonstrate multilingual input), v1 scope, known limits (no true distortion; AE/Roblox recipes verified only by the user's run reports).
- [ ] **Step 4: Run full suite** `pytest -v && pytest -m slow -v` → all PASS. Run `claude plugin validate .` if the CLI offers it; otherwise validate with the `plugin-dev:plugin-validator` agent.
- [ ] **Step 5: Commit and push** `git commit -m "Add READMEs and end-to-end pipeline test" && git push -u origin claude/exciting-bohr-rfwhec`
