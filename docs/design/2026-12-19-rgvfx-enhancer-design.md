# RGVFX — Premium VFX Prompt Enhancer: Design

Date: 2026-12-19 · Status: approved by the user
Research sources: `docs/research/` (4 files, ~29k words, cited)

---

## 1. Intent and why

RGVFX is a **Claude Code plugin** (distributed through a plugin marketplace; this repository is also the marketplace) that helps users **create game VFX**. The user writes a short, vague request ("fire sword slash", "heal aura", in any language), and the plugin:

1. **Enhances** it into a VFX specification on par with a senior VFX artist's, so the final result is **better than what the user wrote**, without shifting the user's intent.
2. **Builds** the effect through MCP in the user's own applications: **Blender** (simulation, meshes, flipbooks), **After Effects** (stylized 2D effects, glow, sprite-sheet assembly), and **Roblox Studio** (ParticleEmitter/Beam/Trail rig + playback module).

Prerequisite: Claude Code runs **on the same machine** as Blender, After Effects and Roblox Studio, all three connected via MCP. Cross-app file handoff through a local folder depends on this; claude.ai on the web is not a target. The Roblox (built into Studio) and Blender MCP servers are mature; After Effects MCP servers are community-made and imperfect, so the plugin must compensate for their gaps.

The enhancer copies the principles of ForgeGUI's `enhance_prompt`, which was dissected earlier — **minimal edits, intent detection → branches, content separated from style, patches for known failures** — and raises the bar with professional VFX knowledge (Riot, realtimevfx, VFX Apprentice, Roblox docs).

## 2. Goals, non-goals, anti-goals

**Goals**
- From one sentence, produce a complete spec: effect branch, phases, layer anatomy, timing (frames @30 fps), palette, shape, intensity tier, performance budget, per-layer production route, and patches.
- The result feels "premium": clear hierarchy, sharp timing, readable in gameplay — not just more layers.
- Transparent: every value the skill **guessed** is marked, so the user can correct one line without redoing everything.
- Consistent across the effects of one game (a reusable project style profile).
- Still useful when one MCP server is not connected (fallback to scripts the user runs).

**Non-goals (v1)**
- Unity/Unreal (notes only; the v1 target is Roblox).
- Gameplay integration: client/server replication, attaching to characters/Tools, triggering from combat code, reading the real hitbox. v1 builds the rig + `play()` for previewing and for developers to call from their own code.
- Automatic builds for branches/tiers outside the v1 scope (see §6): the enhancer still produces a complete brief + spec for all of them.
- Generating general characters/3D models, music, SFX.
- Running After Effects in the cloud or a container (AE is Windows/macOS only, on the user's machine).

**Anti-goals (failure even if it "works")**
- The enhancer changes the user's intent (asked for fire → got ice; asked for simple → got a cinematic explosion).
- Effects that are too long, too busy, or unreadable ("if your FX feel long, they're way too long").
- Promising what Roblox cannot do (e.g. true distortion/refraction).
- Uploading assets to Roblox, enabling script execution, or running long renders **without user confirmation**.

## 3. Constraints (from research, verified)

- **Roblox**: flipbook ≤30 fps; layouts Grid2x2/4x4/8x8/Custom; practical texture size ≤1024², an exact multiple of the grid; Lifetime ≤20 s; Rate ≤400/s desktop and ≤100/s mobile; Number/ColorSequence ≤20 keypoints; `LightEmission=1` = additive; `LightInfluence` defaults to 0 via `Instance.new`; scripts need the **image ID, not the decal ID**; flipbooks are disabled on low-memory devices; no true distortion.
- **Blender**: minimum 5.2 LTS, latest 5.3. The 5.x API changed (`scene.node_tree` removed, `compositing_node_group`, GN modifier `mod.properties`, `media_type` before `file_format`) — checked against Blender 5.3.1. Render game textures with the **Standard** view transform, not AgX. MCP timeouts are 180 s (community) / 300 s (Lab), so long renders must run in a background Blender.
- **After Effects**: automation via ExtendScript (ES3); effects addressed by **matchName** (locale-safe); output format cannot be fully set by script, so an output-module template (PNG RGBA Straight) is needed; there is no official Adobe MCP server.
- **MCP**: no file transfer between MCP servers, so all handoff goes through a shared local folder. All three servers execute arbitrary code, so confirmation points are mandatory.

## 4. Approaches considered

| | Approach | Pros | Cons |
|---|---|---|---|
| **A** | One large skill (enhance + build) | Simple, one entry point | Fat SKILL.md; users without every MCP server can't use part of it; fuzzy triggering |
| **B** ⭐ | **One plugin, two skills**: `vfx-enhance` (standalone) + `vfx-build` (needs MCP) | Anyone can use the enhancer (even just for briefs); build is separate and testable per app; clean progressive disclosure | The two skill descriptions must not overlap |
| C | Enhancer as an external service/LLM call (like ForgeGUI) | Mirrors ForgeGUI | Needs hosting and API costs; unnecessary because the skill already runs inside Claude |

**Chosen by the user: B.**

## 5. Enhancer design (`vfx-enhance`)

### 5.1 Six-stage pipeline (one run inside Claude)

ForgeGUI claims "3 passes" but makes one call. RGVFX runs these stages in order, and the last stage is a real check.

| # | Stage | Content | ForgeGUI equivalent |
|---|---|---|---|
| 0 | **Lock the user's words** | Take the user's nouns and adjectives verbatim ("sword", "fire", "gold hilt") → *locked terms* that must not disappear or change meaning. Accept input in any language. | Minimal edits |
| 1 | **Classify** | Branch (12: slash, projectile, AoE, aura, explosion, beam, summon/portal, heal/pickup, ambience, UI/screen, hit-spark, death/dissolve), gameplay role (telegraph/payoff/state/feedback/ambience), element, tier T1–T5, style, loop vs one-shot. | Text detection / icon-vs-thumbnail mode |
| 2 | **Expand** | Phases (telegraph → anticipation → impact → sustain → dissipation), layer anatomy per branch + tier, timing in frames @30 fps, element gradient palette, shape language, motion character, 3-3-3 variation. | Material/detail additions |
| 3 | **Route production** | Per layer: `roblox_native` (particles + basic textures), `blender_flipbook`, `blender_mesh`, `ae_flipbook`, `ae_texture`. Adjusted to the connected MCP servers. | `type` routing |
| 4 | **Patch** | Universal + per-branch + Roblox platform + per-tool (Blender/AE) patches, drawn from the ~70 failure modes in the research. | `no text` + per-mode rules |
| 5 | **Self-check** | Mandatory rubric: exactly one primary; impact within 25% of the lifetime; duration within the branch range; budget within the tier; hitbox = visual; no distortion promised; every guess marked; locked terms still present. On failure, fix before showing. | (claimed by ForgeGUI, not real) |

### 5.2 Core rules (the "premium" principles)

1. **The user's intent wins.** Locked terms must not disappear; an element/branch the user named must not be replaced. Numbers the user gives (duration, color, size) are used as given.
2. **Add only what is missing**, and mark every addition as a *default* with its reason.
3. **Readability over spectacle.** Attention matches importance; one primary, the rest are dimmer/blurrier/more transparent secondaries.
4. **Premium = timing first, then layers.** Upgrade order: sharpen timing → secondary motion → grounding (decal, debris, light) → custom flipbooks → screen/camera response (T4+) → multi-stage structure (T5).
5. **Content separate from style.** Style comes from the *project style profile* (§5.5), not invented per effect.
6. **Platform limits are law**, not suggestions (§3).
7. **At most one question**, and only if the answer changes the branch, or for tier T4+. Otherwise proceed with defaults.

### 5.3 Intensity tiers (the "premium" lever)

| Tier | Example | Layers | Additions | Roblox budget |
|---|---|---|---|---|
| T1 Common | basic attack | 2–3 | – | ≤3 emitters, ≤40 particles alive |
| T2 Uncommon | standard skill | 4–5 | glow, sparks with drag, smoke, gradient | ≤5, ≤80 |
| T3 Rare (**default**) | signature skill | 6–8 | shockwave, decal, light flash, flipbook, 2–3 f staggered timing | ≤8 + 1 light, ≤150 |
| T4 Epic | ultimate, boss | 9–14 | charge phase, mesh debris, secondary motion, sub-bursts, screen FX | ≤12 + 2 lights, ≤250, mobile fallback |
| T5 Legendary | cinematic finisher | 15–20+ | intro → climax → outro, flipbooks from Blender sims, environment reaction, camera choreography | explicit LOD |

Keywords → tier: "simple/basic" → T1–T2; unspecified → T3; "ultimate/boss/epic" → T4; "legendary/cinematic/finisher" → T5.

### 5.4 Enhancer output

Two forms at once:

**(a) VFX Brief** — a compact card for humans, written in the **user's language** at runtime:
- one-sentence purpose; branch · tier · duration · loop/one-shot
- phase timeline (frames)
- layer table (role, blend, production source, color)
- palette, shape, readability notes
- list of patches applied
- **"What I assumed"**: defaults + reasons, ready to be corrected

**(b) `spec.json`** — the machine contract for the build stage (English, fixed schema; exact fields in the implementation plan and `references/spec-schema.md`).

### 5.5 Project style profile (equivalent of ForgeGUI's `style_brief`)

File `RGVFX/style.json` in the user's project folder: style (toon/anime/semi-real/pixel), faction/team palettes, shape rules, noise density, outline weight, references. Created once (asked on the first effect, or inferred and then confirmed), then **reused by every effect**, so a game's effects feel like one family. Explicit user words override the profile.

### 5.6 Example (target quality)

Input: `tebasan pedang api` (Indonesian for "fire sword slash")

- Branch: **slash** · role: payoff · element: fire · tier: **T3** (default) · one-shot · total **0.55 s** (17 f @30 fps)
- Phases: anticipation f0–2 (small glint on the blade) → arc f3–8 (leading edge brightest) → hit-spark f4–6 (synced to the damage frame) → dissipation f8–17 (rising embers, thin smoke)
- Layers: arc core (additive, Blender 4×4 flipbook) · arc soft body (additive) · fading tail · hit-spark star (1–3 f) · sparks with drag (VelocityParallel) · drifting embers · thin dark smoke (alpha, contrast backing) · light flash (PointLight 0.15 s) · micro camera shake
- Palette: `#FFF7D6 → #FFC23A → #FF6A13 → #B3200A`, smoke `#2B2220`
- Patches: arc follows the swing path and hitbox; impact within 25% of the lifetime; no 100% white in the body; grayscale textures tinted by ColorSequence; render on black for additive; 1024² flipbook, ≤30 fps; single-frame fallback for mobile
- What I assumed: tier T3, arc size 5 studs, toon style, third-person camera — correct anytime

## 6. Build design (`vfx-build`) — summary

**v1 build scope (chosen by the user):** branches **slash, projectile, AoE, aura, hit-spark** at tiers **T1–T3**. Other branches and tiers T4–T5 stop at brief + `spec.json` (the skill says so clearly and offers to build the in-scope parts).

**Roblox output (chosen by the user):** a rig at `ReplicatedStorage/RGVFX/<Effect>` + ModuleScript `play(template, cframe, parent)` for previewing in Studio and calling from the developer's own code. Hitbox and damage frame in the spec are **size/timing guidance** for the developer, not wired automatically.

- **MCP detection** by tool name (Roblox: `execute_luau`; Blender: `execute_blender_code`; AE: `run_jsx` / `ae_do` / `execute-script`), including a search of deferred tools before concluding a server is missing.
- **Capability contract**: C1 execute code, C2 read state, C3 see result (screenshot/render frame), C4 long background render, C5 import frames, C6 upload texture, C7 save. Minimum per app: C1 + C3.
- **Order**: Blender (sim/mesh → PNG/EXR render → flipbook) → AE (composite, glow, sheet comp → PNG RGBA Straight) → Roblox (upload after confirmation → `execute_luau` builds the rig at `ReplicatedStorage/RGVFX/<Effect>` + `play()` module → `screen_capture` to verify).
- **Chunked, idempotent scripts**: one concern per chunk, find-or-create by tag `RGVFX_<id>_<role>`, explicit inputs at the top, a verification payload returned, state read back, visual check at key frames.
- **AE MCP gaps covered** by: one "run ExtendScript" tool + one `.jsx` per step; probing third-party effects with fallback to native effects; `saveFrameToPng` for visual checks; `.jsx` + JSON-report handoff mode when no execution tool exists.
- **Handoff folder**: `<root>/RGVFX/<effect>/{spec.json, blender/, ae/, roblox/}`.
- **Confirmation points**: before the first write in each app (save a copy), before Roblox upload (permanent), before enabling AE script execution, before long renders.
- **Per-app fallback**: dedicated tool → generic execution tool → ask the user to enable it → hand over a script to run manually.

## 7. Package structure

```
.claude-plugin/marketplace.json          # this repo as a marketplace
plugins/rgvfx/
  .claude-plugin/plugin.json
  skills/vfx-enhance/
    SKILL.md                             # 6-stage pipeline + core rules (lean)
    references/  taxonomy, timing, elements, tiers, patches, roblox-limits, spec-schema, examples, style-profile
    scripts/     rgvfx_rules.py, check_spec.py, examples/
  skills/vfx-build/
    SKILL.md                             # MCP detection, order, confirmations, fallback
    references/  mcp-contract, handoff, blender-recipes, ae-recipes, roblox-recipes
    scripts/     spec_to_luau.py, render_jsx.py
    recipes/     blender/, ae/, roblox/
docs/research/                           # sources, not shipped
```

SKILL.md files stay lean; details load progressively from `references/` according to the detected branch.

## 8. Verification

- **Enhancer eval set**: ~20 requests (Indonesian + English; vague → detailed; every branch; every tier; trap cases such as "fire aura but simple", "ice slash lasting 2 seconds") scored with the stage-5 rubric + "locked terms intact" + "intent not shifted".
- **Blender recipes** tested for real in this container (Blender 5.3.1 headless installed; Cycles and EEVEE work).
- **AE and Roblox recipes** cannot run in the container; the user tests them on their machine, and every script must return a verification report.

## 9. Decided by the user vs left to the builder

**Decided by the user**: Roblox target; three apps via MCP; the enhancer must deliver more than the request; packaging = Claude Code plugin; Roblox v1 = rig + `play()` only; v1 build scope = slash/projectile/AoE/aura/hit-spark at T1–T3; approach B (two skills); **all documentation in English**.

**My calls (correctable)**: default tier T3; the runtime brief follows the user's language while `spec.json` is English; at most one clarifying question; default stylized/toon style for Roblox; project style profile.

**Left to the builder**: exact reference-file content (condensed from research); exact tool names matched; per-app script details; marketplace.json format per the current Claude Code plugin docs.
