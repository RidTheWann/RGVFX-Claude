# MCP servers for Blender, After Effects and Roblox Studio — research for RGVFX

Research date: 2026-12-19. Scope: the MCP layer only. VFX craft is covered by other research docs.

RGVFX turns a short VFX request into a spec, then builds the effect by driving **Blender**, **Adobe After Effects (AE)** and **Roblox Studio** on the user's own machine through local MCP servers. This doc covers what each server can do, its exact tools, its limits, and the contract the skill should code against.

Per the user's update, Blender and Roblox already have working MCP connections. Those sections are kept short: tool lists and limits only. After Effects has no official MCP server and the community servers are uneven, so most of the depth goes there (§3).

Conventions:
- Claude Code exposes a tool as `mcp__<server-key>__<tool>`. `<server-key>` is whatever name the user gave the server in their config, so the skill should match on the **tool name (suffix)**, not on the prefix (§5).
- "(unverified)" marks claims I could not confirm from a primary source (README, source code or vendor docs).

---

## 0. Summary table

| App | Recommended server | Official? | Code-exec tool | Visual check | Long jobs |
|---|---|---|---|---|---|
| Roblox Studio | **Built-in Studio MCP server** (Roblox) | Official | `execute_luau` (`datamodel_type` = Edit/Client/Server) | `screen_capture` (image; video during playtest) | n/a. Uploads go through `open_cloud_invoke` (approved folders) |
| Blender | **MCP for Blender** (ahujasid, community, most used) or **Blender Lab MCP** (Blender Foundation, official) | Community / Official | `execute_blender_code` (both) | `look` (community) / `get_screenshot_of_*`, `render_*_to_path` (Lab) | 180 s socket timeout (community); 300 s (Lab) plus `execute_blender_code_for_cli` for background runs |
| After Effects | No official server yet. Best community options: **kumoproductions/mcp-aftereffects**, **Engine-Room-Games/after-effects-mcp**, **dha-aa/ae-motion** | Community only | `ae_do{op:"eval.run"}` (opt-in) / `run_jsx` / `run_jsx` (opt-in) / `execute-script` | `ae_render_frame` (PNG on disk) / `screenshot_frame` / `preview_frame` | Background aerender or a background AE copy on the better servers |

---

## 1. Roblox Studio

### 1.1 Built-in Studio MCP server (official, recommended)

- **Docs:** https://create.roblox.com/docs/studio/mcp (page updated 2026-12-18). Open Cloud add-on: https://create.roblox.com/docs/studio/mcp-open-cloud
- **Maintainer:** Roblox. It ships inside Roblox Studio and is closed source.
- **Transport:** stdio. The server is a local process launched by the client.
- **Enable it:** Studio → **Assistant** → **…** → **Manage MCP Servers** → turn on **Enable Studio as MCP server**. Quick connect is available for Claude Code and Claude Desktop (and others).
- **Manual config** (quoted from the docs):
  - Windows: `{"mcpServers":{"Roblox_Studio":{"command":"cmd.exe","args":["/c","%LOCALAPPDATA%\\Roblox\\mcp.bat"]}}}`
  - macOS: `{"mcpServers":{"Roblox_Studio":{"command":"/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP"}}}`
  - The tools then appear in Claude Code as `mcp__Roblox_Studio__<tool>` (key chosen by the docs' config).
- **Every tool call takes `studio_id`.** Get it from `list_roblox_studios` first, and call that again after `close_place`, because the ID can change.

**Tool list.** Quoted or condensed from the docs table; parameters beyond those named in the docs are (unverified).

| Group | Tool | What it does |
|---|---|---|
| Scripts | `script_read` | Read a script by dot path (`game.ServerScriptService.X`), whole or a line range |
| | `multi_edit` | Several edits to a script in one operation; creates the script if the path doesn't exist. Requires `datamodel_type` (Edit) |
| | `script_search` / `script_grep` | Fuzzy name search (≤10 results) / text search across scripts (≤50 matches) |
| Luau | **`execute_luau`** | "Runs Luau code in Studio. Returns either the result or an error. Requires specifying a `datamodel_type` (Edit, Client, or Server)." |
| Data model | `search_game_tree`, `inspect_instance` | Hierarchy as flat JSON (filter by path, class, keyword, depth); all readable properties and attributes of one instance |
| Assets / gen | `search_asset`, `insert_asset` | Search Creator Store or Inventory; insert by numeric asset ID (models, meshes, images, audio, video, animations, packages) |
| | `upload_image` | "Uploads a batch of images **from HTTP URLs** to the Roblox asset server, returning an image path to asset ID map." It does not take local files. |
| | `store_image` | Loads a **local** image and returns an image URI usable as input to other tools (e.g. a reference image for `generate_procedural_model`). It does not create a Roblox asset. |
| | `generate_mesh`, `generate_material`, `generate_procedural_model`, `wait_job_finished`, `generate_animation`, `generate_avatar` | AI generation |
| Playtest | `get_studio_state`, `start_stop_play`, `get_console_output` | Play state; start/stop playtest; read Output log |
| | **`screen_capture`** | Viewport image, with an optional camera position and look-at. During a playtest it can **record video** to check motion and timing. |
| | `character_navigation`, `user_keyboard_input`, `user_mouse_input` | Input simulation |
| Places | `list_place`, `open_place`, `save_place`, `close_place` | `save_place` saves a version and never publishes |
| Session | `list_roblox_studios` | Connected Studio instances with their IDs |
| Docs | `http_get` (Roblox doc URLs only), `skill` | Built-in skills, e.g. `rbx-import-asset`, `rbx-open-cloud-usage`, `rbx-permissions` |
| Agents | `subagent` | `explore` / `playtest` sub-agents |
| Open Cloud | **`open_cloud_invoke`** | `method`, `endpoint` (path under `https://apis.roblox.com`), `body`, `scopes`, `files` (local files for multipart uploads, **only from approved upload folders**) |
| Feedback | `submit_feedback` | Reports to Roblox. The agent says so each time it sends one. |

**Limits that matter for VFX**
- `execute_luau` in **Edit** mode can create and configure ParticleEmitters, Beams, Trails, Attachments, Lights and ModuleScripts. It cannot read the user's disk.
- **Textures:** there are two ways to turn a local PNG or flipbook sheet into an `rbxassetid`:
  1. `open_cloud_invoke` POST to the Assets API with `files` from an approved folder. This needs the place to belong to a **published game**, plus **Publish & manage assets → `asset:read`/`asset:write`** enabled in Studio's **MCP Permissions** tab and the export folder approved. The exact asset-type and endpoint details for images are not quoted in the docs (unverified); the skill should load the built-in `rbx-open-cloud-usage` skill via the `skill` tool rather than hard-code them. Uploads go through moderation, are **permanent** (Open Cloud cannot delete them) and are owned by the game owner (or group).
  2. Fallback: the user imports via **Asset Manager → Bulk Import** or the Creator Dashboard and pastes the IDs back.
- `upload_image` only takes HTTP URLs, so it is not the path for local Blender or AE output.
- No long-job problem: building a particle rig is fast. Use `screen_capture` (or a short playtest video) to verify.

**Security**
- The docs warn: "MCP clients can read and modify content in any place you can open in Studio."
- High-risk Open Cloud scopes (publishing, monetization, `universe:write`) should stay off. RGVFX only needs `asset:*` for uploads.
- The skill should confirm with the user before any upload, because uploads are permanent and publicly moderated.

### 1.2 Legacy: Roblox/studio-rust-mcp-server (deprecated)
- https://github.com/Roblox/studio-rust-mcp-server. The README says: "This MCP Server is no longer being actively developed… recommend [the built-in server]." It uses a Rust stdio server plus a Studio plugin that long-polls it.
- Tools: `run_code`, `insert_model`, `get_console_output`, `start_stop_play`, `run_script_in_play_mode`, `get_studio_mode`.
- Supported only as a detection fallback. If the skill sees `run_code` instead of `execute_luau`, it should use `run_code` for the same Luau, and note that it has no screenshot tool and no asset upload.

---

## 2. Blender

### 2.1 MCP for Blender (formerly `blender-mcp`), by Siddharth Ahuja (community, most widely used)
- **Repo:** https://github.com/ahujasid/blender-mcp (now also published as `ahujasid/mcp-for-blender`). PyPI: `mcp-for-blender` 2.6.7 (2026-12-16).
- **License:** GPL-3.0-or-later from v2.4.0; versions up to 2.3.4 are MIT. The README says: "This is a third-party integration and not made by Blender."
- **Requirements:** Blender 3.0+, Python 3.10+, `uv`.
- **Install:**
  - Claude Code: `claude mcp add blender uvx mcp-for-blender`
  - Claude Desktop: `{"mcpServers":{"blender":{"command":"uvx","args":["mcp-for-blender"]}}}`
  - Add-on: `uvx mcp-for-blender install-addon`, then enable **Interface: MCP for Blender**, open the N-panel tab and click **Connect / Start MCP Server**.
- **Transport:** TCP socket from the add-on (default `localhost:9876`; `BLENDER_HOST`/`BLENDER_PORT` or `--port`). JSON protocol.
- **Tools** (README table, "thirteen tools"; signatures from `src/blender_mcp/server.py`):

| Tool | Params (from source) | Notes |
|---|---|---|
| **`execute_blender_code`** | `code: str`, `user_prompt: str` | "Run Python in the user's live Blender (bpy, bmesh, mathutils). Whatever it prints is returned." |
| **`look`** | `mode` (viewport/camera/angles/frames), `shading` (rendered/material/solid/wireframe/xray), `target`, `views`, `distance`, `frames`, `frame_count` (2–12), `view`, `image` (e.g. "Render Result" or a file path), `max_size` (default 768) | Returns an image. `frames` mode gives an **animation strip**, useful for checking how a sim or flipbook evolves. `image=<path>` shows a rendered PNG. |
| `get_scene_info` | `query`, `root`, `fields`, `limit` | Text summary of the scene |
| `get_addon_status` | `update` | Versions and enabled integrations |
| `search_assets` / `import_asset` | | Poly Haven, Sketchfab, Poly Pizza |
| `generate_3d`, `generate_gaussian_world`, `generate_image`, `generate_video`, `render_cloud` | | Paid or API-key generators. Not needed by RGVFX. |
| `disable_telemetry`, `record_trajectory_feedback` | | |

Older releases exposed `get_viewport_screenshot`. The current server keeps it only as an internal helper, so detect `look` first and fall back to `get_viewport_screenshot`.

**Limits**
- `RESPONSE_TIMEOUT = 180.0` s (server.py). A synchronous `bpy.ops.render.render(animation=True)` or a long sim bake inside `execute_blender_code` will time out and freeze the UI. For long renders, launch a **background Blender** from Python: `subprocess.Popen([bpy.app.binary_path, "-b", blend, "-a"])` after saving, then poll the output folder. Safe mode blocks this.
- `BLENDER_MCP_SAFE_MODE=1` blocks file I/O, subprocess and network. Its README says rendering, saving and import/export operators still work.
- Telemetry is a minimal anonymous usage record by default. Content collection is opt-in. Users can set `DISABLE_TELEMETRY=true`.

**Security:** the README warns: "allows running arbitrary Python code in Blender… ALWAYS save your work before using it." The socket has no authentication, so it should stay on localhost.

### 2.2 Blender Lab MCP server (official, Blender Foundation)
- **Repo:** https://projects.blender.org/lab/blender_mcp (GPL-3.0-or-later; tags v1.0.0 2026-04-27 → **v1.0.3 2026-09-11**). Docs: https://www.blender.org/lab/mcp-server/ (blocked to automated fetch). Listed in Claude's connector directory as "Made by Blender Lab": https://claude.com/connectors/blender
- **Requirements:** **Blender 5.1+** (`blender_version_min = "5.1.0"` in the add-on manifest).
- **Install:**
  - MCP server: `pip install git+https://projects.blender.org/lab/blender_mcp.git#subdirectory=mcp`. This gives the `blender-mcp` entry point; the `.mcpb` manifest runs `uv run blender-mcp`.
  - Add-on: add the extensions repo `https://lab.blender.org/` in Preferences → Get Extensions, then install and enable **MCP**.
- **Transport:** stdio ⇄ server ⇄ TCP `localhost:9876` (`BLENDER_MCP_HOST`/`BLENDER_MCP_PORT`). Client socket timeout is 300 s.
- **Port conflict:** this server and ahujasid's both default to **9876**. If a user has both, one must change port.
- **Tools** (from `readme_tools.rst`):
  - Execute: `execute_blender_code(code)`. Set `result = {...}` to return data.
  - Background execute: `execute_blender_code_for_cli(blend_file, code)` runs the code in `blender --background` against a file. This is the right tool for **long renders and bakes**.
  - Inspect: `get_objects_summary`, `get_object_detail_summary(name)`, `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` (each with a `_for_cli` variant).
  - See: `get_screenshot_of_area_as_image`, `get_screenshot_of_window_as_image`, `get_screenshot_of_window_as_json`, `render_thumbnail_to_path`, `render_viewport_to_path(output_path)`.
  - Navigate: `jump_to_tab_by_name`, `jump_to_tab_by_space_type`, `jump_to_view3d_object_by_name`, `jump_to_view3d_object_data_by_name`.
  - Docs: `get_python_api_docs`, `search_api_docs`, `search_manual_docs`. These are useful for checking `bpy` API names on Blender 5.x.
- **Security** (per web summaries of blender.org/lab/mcp-server; I could not fetch the page directly, so unverified): the server "will execute LLM generated code in Blender without any guards in place to protect your data from removal or being sent to a remote location."

---

## 3. After Effects (in depth)

### 3.1 State of play
- **No official Adobe MCP server for AE exists today.** Adobe's Claude connector does not include AE. Secondary sources report that at Adobe MAX (2026-11-10) Adobe previewed local MCP integrations for Photoshop, Illustrator, Premiere Pro and AE, with a private beta in "early 2027" (unverified; sources: https://getkeyframes.com/blogs/guides/claude-after-effects, https://filmit.io/blog/adobe-mcp, https://chatcut.io/blog/after-effects-mcp).
- All community servers drive AE through **ExtendScript (ES3)**. They differ in how they get the script into AE:
  - **Process launch** (`AfterFX.exe -r` / AppleScript DoScript): kumoproductions by default.
  - **A CEP panel running a local HTTP server**: Engine Room, ae-motion.
  - **A ScriptUI panel polling a shared folder**: Dakkshin, a-y-ibrahim, TheLlamainator.
- AE has no headless mode for the open project. Only **one script runs at a time**, and a **modal dialog blocks everything**. Every server inherits these limits.

### 3.2 Comparison

| | **kumoproductions/mcp-aftereffects** | **Engine-Room-Games/after-effects-mcp** | **dha-aa/ae-motion** | **a-y-ibrahim/after-effects-mcp** | **TheLlamainator/after-effects-mcp** | **Dakkshin/after-effects-mcp** |
|---|---|---|---|---|---|---|
| URL | https://github.com/kumoproductions/mcp-aftereffects | https://github.com/Engine-Room-Games/after-effects-mcp | https://github.com/dha-aa/ae-motion | https://github.com/a-y-ibrahim/after-effects-mcp | https://github.com/TheLlamainator/after-effects-mcp | https://github.com/Dakkshin/after-effects-mcp |
| Package / version | npm `@kumoproductions/mcp-aftereffects` 0.3.3 (2026-12-16) | npm `@engine-room/after-effects-mcp` 0.6.1 (2026-11-11); `.mcpb`; Claude Code plugin | git clone + `node scripts/update.ts` | git clone + `npm run install-bridge` | git clone | git clone |
| License | MIT | MIT | MIT | MIT | MIT | MIT |
| Stars / activity (from getkeyframes.com, 2026-12-14, unverified) | ~225, active | ~64, active | ~20, active | ~36 | ~25, active fork of Dakkshin | ~1,020, **stale** (last push Apr 2026, 17 PRs waiting) |
| AE versions | 2024–2027 | Panel accepts 2022+; tested on 2026 | 2022+ | 2022+ | (unverified) | 2022+ |
| OS | Win + mac | Win + mac (mac more tested) | Win + mac | Win + mac | Win tested | Win (mac requested) |
| In-AE component | **None** by default. Optional "resident agent" startup script (recommended on Windows). | Signed CEP panel that auto-starts with AE | Self-signed CEP panel (Window → Extensions) | ScriptUI panel kept open | ScriptUI panel kept open | ScriptUI panel with "Auto-run" ticked |
| Tool design | 11 tools + **219 atomic ops** via `ae_do` | 89 dedicated tools | 79 tools + `batch` + `guide` | 57 tools | ~50 tools incl. generic `get/set-attributes`, `call-method` | ~15 tools |
| **Arbitrary ExtendScript** | `ae_do {op:"eval.run", args:{code}}`. **Off** until `AE_MCP_ENABLE_EVAL=1` | `run_jsx {code \| scriptPath, libraries, undoGroup}`. **On** by default (`AE_MCP_DISABLE_RUN_JSX=1` removes it) | `run_jsx`. **Off** until `AE_MCP_ALLOW_JSX=1` | `execute-script`. **On** | `execute-script`. **Off** by default | **None.** `run-script` only runs an allowlisted set of named bridge scripts |
| Visual check | `ae_render_frame` writes PNG(s) to an `outPath` on disk, with an optional **contact sheet** and `analyze` (edge bands, content bounds). OCIO-aware color. | `screenshot_frame` (several times → labelled contact sheet), `screenshot_layer`; image returned | `preview_frame` returns the image (≤9 frames tiled) | `see-frame`, `contact-sheet`, `match-reference` (diff vs a reference image) | `render-frame-preview`, `try-change` (before/after, then undo) | none |
| Read-back | `ae_project_info`, `ae_comp_info`, `ae_layer_info`, `ae_context`, `ae_project_export_json`, `property.get` | `get_layer_full`, `get_comp_tree`, `snapshot_comp` / `diff_comp`, `get_keyframes` | `get_project/comp/layer`, `list_properties`, `get_keyframes`, `find_effects` | `inspect-comp`, `inspect-layer` | `describe-comp`, `get-properties`, `get-attributes` | `getLayerInfo` |
| Effects | `effect.add/set_property/…`, `layer.apply_preset`, `project.list_effects` | `add_effect`, `set_effect_param`, `list_available_effects` | `apply_effect` (matchName + params), `edit_effect`, `apply_preset` | `add-any-effect`, `set-effect-property`, `set-effect-keyframe`, presets | `apply-effect`, `set-effect-property`, presets | `apply-effect`, `apply-effect-template` |
| Import footage / image sequence | `project.import_file` (sequence param unverified) | `import_footage` (sequence support unverified) | `import_footage` with `as: "sequence"` (path = first frame), alpha interpretation | `import-footage` | `import-footage` ("footage, sequences or layered comps") | no |
| Render | `render.add_to_queue`, `render.set_output`, `render.start` (**blocks**; raise `timeoutMs`), `render.status`, `render.queue_in_ame` | `render_queue`: **background** copy of AE renders the saved file, with progress and cancel; `await_job` / `get_job` / `cancel_job` | `render_start`: **background aerender**, with `render_status` (ETA, failure hints, ffmpeg check) | `render-aerender` (background) + `render-status`; `start-render` (blocking) | `add-to-render-queue` (optionally render) | no |
| Batch / undo | `batch.run`; each call is one undo group; `project.undo` | `run_batch` (≤500 ops = 1 undo step); `checkpoint_comp` / `revert_comp` | `batch` (≤50 steps, `$N.id` refs, resume) | one undo group per command | `batch`, `undo` | — |
| Safety switches | `AE_MCP_READONLY`, `AE_MCP_ALLOW_CATEGORIES`, eval opt-in | `AE_MCP_READ_ONLY`, `AE_MCP_DISABLE_RUN_JSX`; localhost + per-launch secret; confirms destructive ops via elicitation | `AE_MCP_ALLOWED_DIRS` (path sandbox, default: home), `run_jsx` opt-in; localhost + token | (unverified) | `execute-script` off by default | — |
| Timeouts | `DEFAULT_TIMEOUT_MS = 60000`; per-call `timeoutMs`; `ae_render_frame` 120 s + 30 s per extra frame | `DEFAULT_OP_TIMEOUT_MS = 120000`, slow ops 300 s; long `run_batch` goes to a background job | (unverified) | (unverified) | (unverified) | (unverified) |

Sources:
- kumoproductions: README; `docs/TOOLS.md`; npm package `dist/policy.js`, `dist/operations/eval.js`, `dist/tools/do.js`, `dist/config.js`, `dist/tools/render-frame.js`
- Engine Room: README; `docs/tools.md`; npm `bin/server.js`
- ae-motion: README; `docs/tools.md`; `docs/setup.md`
- a-y-ibrahim: README; `docs/TOOLS.md`
- Dakkshin: README; `src/index.ts`
- TheLlamainator: README

Other servers, not evaluated in depth (from https://getkeyframes.com/blogs/guides/claude-after-effects, unverified):
- ConformLabs/surehand-mcp
- JUNKDOGE-JOE/after-effects-mcp
- solomondivyananth/aftereffects-mcp
- Immersive-Media-Technologies/aftereffects-mcp-imt
- ishu86/after-effects-mcp
- zachshallbetter/adobe-mcp
- HeroicSwan/after-effects-mcp
- Tuanzi010/aemcp (non-commercial license)
- dcc-mcp/dcc-mcp-aftereffects
- Prism (hosted; `io.oneprism/after-effects` in the MCP Registry, https://oneprism.io/docs/after-effects/connect/claude)

### 3.3 Recommendation for RGVFX
1. **Primary: Engine Room.** It is easiest to install (`.mcpb` or a Claude Code plugin), has `run_jsx` with `scriptPath` on by default, image screenshots and contact sheets, background render jobs, and checkpoints. Its caveats: replacing or relinking footage isn't covered by a dedicated tool, and Windows is less tested.
2. **Equal alternative: kumoproductions.** It needs no panel, has the richest atomic op catalogue (219 ops incl. `effect.*`, `keyframe.*`, `render.*`, `layer.apply_preset`) and strong safety defaults. Its caveats:
   - Arbitrary ExtendScript needs `AE_MCP_ENABLE_EVAL=1`.
   - `render.start` blocks, so pass a large `timeoutMs`.
   - Frame previews are PNG files, which the skill must open itself (Claude Code's `Read` tool can view PNGs).
   - On Windows each call brings AE to the front unless the resident agent is installed.
3. **ae-motion** is a good third option with background aerender. It needs `AE_MCP_ALLOW_JSX=1`, and output and import paths must be inside `AE_MCP_ALLOWED_DIRS`.
4. **Dakkshin** (the most-starred) **cannot run arbitrary ExtendScript** and has no preview or render. Treat it as "limited mode". TheLlamainator and a-y-ibrahim are its maintained descendants.

### 3.4 Gaps across AE servers and how RGVFX compensates

| Gap | Seen in | Compensation |
|---|---|---|
| No dedicated tool for a needed feature (CC Particle World, Fractal Noise, Turbulent Displace, Glow chains, output-module settings) | All servers | Use the server's **single "run ExtendScript" tool** with a generated `.jsx`. Prefer `scriptPath` (Engine Room) so long scripts don't enter the conversation. Write scripts to `<handoff>/ae/NN_step.jsx`. |
| Arbitrary script disabled (kumo, ae-motion, TheLlamainator defaults) | | Try the dedicated op first: kumo `ae_catalog` → `effect.add`/`effect.set_property`/`keyframe.*`; ae-motion `apply_effect`/`edit_effect`/`set_keyframes`. If that isn't enough, tell the user which env var enables it (`AE_MCP_ENABLE_EVAL=1` / `AE_MCP_ALLOW_JSX=1`) and wait for their consent. Never set it silently. |
| No execution tool at all (Dakkshin, or no AE server) | | **Hand-off mode:** emit one self-contained `.jsx` plus a README step: *File → Scripts → Run Script File…*. The script logs a JSON report to `<handoff>/ae/report.json` so the next turn can read it. |
| Calls time out or hang (modal dialog, second script refused) | All | Wrap scripts in `app.beginSuppressDialogs()` / `app.endSuppressDialogs(false)`. Keep each call short (< ~30 s of work). Never re-send after a timeout before reading state: Engine Room's README says a retry after a dialog "gets done twice". kumo exposes `instance.dialogs` / `instance.dismiss_dialog`. |
| Partial failure mid-build | All | **Chunked, idempotent scripts** (below), plus verify-after-write. |
| Undo group corruption | kumo (documented), others | Don't call `app.beginUndoGroup` inside kumo `eval.run`, and don't open or close projects there. Use the server's own undo groups. Render via the server's render tool, not `renderQueue.render()` inside a script. |
| Locale breakage (display names differ in non-English AE) | All | Address properties and effects by **matchName** only (e.g. `"ADBE Effect Parade"`, `"ADBE Gaussian Blur 2"`, `"ADBE Fractal Noise"`, `"ADBE Turbulent Displace"`; Glow `"ADBE Glo2"`, CC Particle World `"CC Particle World"`; the last two are unverified, so check with `app.effects`). |
| Third-party plugin not installed (Trapcode Particular, Saber, Optical Flares) | | Probe `app.effects` (array of `{displayName, matchName, category}`) before use, and fall back to native effects. kumo: `project.list_effects`; Engine Room: `list_available_effects`. |
| No visual check | Dakkshin, some others | Render a single frame from script: `comp.saveFrameToPng(t, File(path))`. It is undocumented but widely used, and kumo's `ae_version_info` reports it as a capability. Then view the PNG with the client's file reader. |
| Long renders freeze AE | kumo `render.start`, a-y-ibrahim `start-render` | Prefer background renders: Engine Room `render_queue` (+ `await_job`), ae-motion `render_start`, a-y-ibrahim `render-aerender`. Otherwise save the project and give the user a command line: `aerender -project X.aep -comp "FX_MAIN" -output <path>` (unverified flag set for 2027; check `aerender -help`). |
| Output module templates differ per machine | All | Read the available templates (kumo `render.list_templates`) or set them explicitly in script: `om.setSettings({"Format":"PNG Sequence","Channels":"RGB + Alpha"})`. The keys are unverified: read `om.getSettings(GetSettingsFormat.STRING)` first and mirror its keys. |
| `JSON` not built into ExtendScript (ES3) | Raw scripts | Many servers inject helpers (kumo `AE.*`) and serialize `return` values. For hand-off scripts, inline a tiny JSON stringifier (json2-style). |

**Idempotent chunked `.jsx` pattern** (what the skill should generate):
1. **One concern per chunk.** For example: 01 comp + solids, 02 particle layer + effect, 03 keyframes/expressions, 04 glow/grade, 05 render-queue setup.
2. **Find-or-create by a stable tag.** Name everything `RGVFX_<effectId>_<role>` and store `RGVFX:<effectId>:<role>` in `layer.comment`. Look the item up before creating it. Re-running a chunk updates values; it never duplicates layers.
3. **Explicit inputs at the top** (`var CFG = {...}` from the spec: comp size, fps, duration, colors as 0–1 floats). No reliance on the active selection or the playhead.
4. **Return a verification payload**: names, ids, effect matchNames, key values and keyframe counts. The skill compares it against the spec. If they differ, it fixes the specific chunk and re-runs it.
5. **Read back with the server's inspect tool** (`get_layer_full` / `ae_layer_info` / `inspect-layer`), not only from the script's own return value.
6. **Visual check**: 3–6 frames as a contact sheet at key beats (anticipation, impact, dissipation). Compare to spec intent.
7. **Checkpoint** before destructive chunks (Engine Room `checkpoint_comp`; otherwise kumo `ae_save_project` / a project copy).

---

## 4. Cross-app handoff

**Shared folder.** One per effect, all apps on the same machine:

```
<user-chosen root>/RGVFX/<effect_slug>/
  spec.json                  # the enhanced VFX spec
  blender/  <slug>.blend, renders/<pass>/####.png, flipbook/<slug>_8x8.png
  ae/       <slug>.aep, NN_*.jsx, renders/####.png, report.json
  roblox/   textures/*.png (upload-ready), <slug>.luau, asset_ids.json
```

The root must satisfy every app's rules:
- It must be inside ae-motion's `AE_MCP_ALLOWED_DIRS` (default: home).
- It must be an **approved upload folder** in Roblox Studio MCP Permissions. Roblox rejects files outside approved folders, and the client may not copy files into them.
- It must be writable by Blender. Note that safe mode blocks raw `open()` but allows render, save and export operators.

**Flow**
1. **Blender**:
   - Build the sim or element. Render a PNG sequence with alpha to `blender/renders/`. Use the background CLI tool or a `subprocess` for anything over ~2 minutes.
   - Optionally pack frames into a flipbook sheet. Blender's bundled numpy plus `bpy.data.images` can do this in-process without PIL (unverified).
   - Verify with `look` / screenshots.
2. **AE**:
   - Import the sequence (`as: sequence` or an equivalent op), composite, glow and grade.
   - Render a PNG sequence (RGB + Alpha) to `ae/renders/`.
   - For Roblox flipbooks, build a **"sheet comp"**: N×N grid of time-offset copies of the FX precomp, rendered as one frame, which gives a deterministic sprite sheet.
3. **Roblox**:
   - **The skill, not the user, uploads**, through `open_cloud_invoke` with `files` from `roblox/textures/`. This happens only after explicit confirmation, because uploads are permanent.
   - Poll the asset operation and record the IDs in `asset_ids.json`.
   - `execute_luau` (Edit) builds the emitter rig with `rbxassetid://<id>`, then `screen_capture` / playtest video verifies it.
   - **Fallback**: the user uploads via Asset Manager or the Creator Dashboard and pastes the IDs. The skill then continues.

There is no direct file transfer through any MCP server. All handoff happens via the local filesystem, which works because all three apps run on the user's machine. Claude Desktop or Claude Code must also be local, since claude.ai on the web can't reach local stdio servers, as Engine Room's README notes.

---

## 5. Detection and graceful fallback

Match these signature tool names. The prefix `mcp__<key>__` depends on the user's config, so match the suffix. In Claude Code, MCP tools may be **deferred**: search tools with ToolSearch for `blender`, `luau`, `roblox`, `after effects`, `jsx` before concluding a server is missing.

| Detected server | Signature tools |
|---|---|
| Roblox built-in | `execute_luau` + `list_roblox_studios` (+ `screen_capture`, `open_cloud_invoke`) |
| Roblox legacy | `run_code` + `insert_model` + `get_studio_mode` |
| Blender community | `execute_blender_code` + (`look` or `get_viewport_screenshot`) + `get_addon_status` |
| Blender Lab | `execute_blender_code` + `execute_blender_code_for_cli` + `get_screenshot_of_window_as_image` |
| AE kumoproductions | `ae_do` + `ae_catalog` + `ae_render_frame` (eval: try `ae_do{op:"eval.run"}`; a policy error means it is disabled) |
| AE Engine Room | `run_jsx` + `run_batch` + `screenshot_frame` + `check_setup` |
| AE ae-motion | `preview_frame` + `batch` + `guide` (+ `run_jsx` if enabled) |
| AE a-y-ibrahim / TheLlamainator | `execute-script` + `check-bridge` + (`see-frame` or `render-frame-preview`) |
| AE Dakkshin | `run-script` + `create-composition` + `get-results`, no `execute-script`: **limited mode** |

**Fallback ladder for each app:**
1. If a dedicated tool exists, use it.
2. Otherwise use the generic exec tool.
3. If exec is disabled, ask the user to enable it (name the exact env var or setting).
4. If there is no server, use **script hand-off**:
   - Blender: `.py` for the Scripting workspace → Run Script, or `blender -b file.blend --python script.py`.
   - AE: `.jsx` via File → Scripts → Run Script File.
   - Roblox: `.luau` to paste into the Command Bar, or a `ModuleScript` source.

   Each script writes a small JSON report so the skill can continue.

---

## 6. Security and user-confirmation points (all three are arbitrary code execution)
- **Before the first write in each app:** ask the user to save, or offer to save a copy (`save_place`, `.blend` copy, `ae_save_project` / `checkpoint_comp`). Never work in the user's only copy of an AE project.
- **Explicit confirmation is required for:**
  - Roblox asset uploads (permanent, moderated, owned by the game or group).
  - Enabling any eval or JSX opt-in.
  - Long renders or background processes.
  - Deleting or purging anything.
  - Overwriting files outside the handoff folder.
- **Don't do:**
  - Network or file access beyond the handoff folder.
  - `system.callSystem` in AE, or `subprocess` in Blender, except to launch that app's own background renderer.
  - Enabling high-risk Roblox Open Cloud scopes.
- **Data exposure:** layer, scene and instance names, file paths and screenshots go to the model, as kumo's and Engine Room's READMEs warn. The skill should mention this for NDA work.

---

## 7. Recommended MCP contract for RGVFX

| Capability | Blender (community → Lab) | After Effects (Engine Room → kumo → ae-motion → a-y-ibrahim) | Roblox (built-in → legacy) |
|---|---|---|---|
| **C1 Execute code** (required) | `execute_blender_code(code)` | `run_jsx{code \| scriptPath}` → `ae_do{op:"eval.run",args:{code}}` → `run_jsx` → `execute-script` | `execute_luau{datamodel_type:"Edit", …}` → `run_code` |
| **C2 Read state** (required) | `get_scene_info` → `get_objects_summary` / `get_object_detail_summary` (or C1 printing JSON) | `get_layer_full`/`get_comp_tree` → `ae_layer_info`/`ae_comp_info` → `get_layer`/`get_comp` → `inspect-layer` | `inspect_instance`, `search_game_tree` (or C1 returning values) |
| **C3 See result** (strongly recommended) | `look{mode:"frames"\|"camera"}` → `get_screenshot_of_window_as_image` / `render_viewport_to_path` | `screenshot_frame` (contact sheet) → `ae_render_frame{contactSheet:{}}` (PNG on disk; read the file) → `preview_frame` → `see-frame` | `screen_capture` (video in playtest) |
| **C4 Long render/bake** (optional) | `execute_blender_code_for_cli` (Lab) or `subprocess` background Blender | `render_queue`+`await_job` → `ae_do{op:"render.start", timeoutMs}` → `render_start`+`render_status` → `render-aerender` | n/a |
| **C5 Import external frames** | C1 (`bpy.ops.image.open`, image sequence) | `import_footage` → `ae_do{op:"project.import_file"}` → `import_footage{as:"sequence"}` | — |
| **C6 Upload texture** | — | — | `open_cloud_invoke{method:"POST", endpoint:<Assets API>, files:[…]}` (after confirmation) → user uploads via Asset Manager |
| **C7 Persist** | C1 `bpy.ops.wm.save_as_mainfile(copy=True)` | `ae_save_project` / `save_project` / `checkpoint_comp` | `save_place` (never publishes) |

**Minimum viable set:**
- Blender: C1 + C3.
- AE: C1 (or kumo atomic ops) + C3.
- Roblox: C1 (Edit) + C3, plus C6 or a manual upload.

Everything else improves reliability. If C1 is missing for an app, the skill switches that app to script hand-off and continues with the others.

---

## Sources
- Roblox Studio MCP (built-in): https://create.roblox.com/docs/studio/mcp ; Open Cloud via MCP: https://create.roblox.com/docs/studio/mcp-open-cloud
- Roblox legacy server: https://github.com/Roblox/studio-rust-mcp-server (README)
- MCP for Blender: https://github.com/ahujasid/blender-mcp (README, `src/blender_mcp/server.py`); https://pypi.org/project/mcp-for-blender/
- Blender Lab MCP: https://projects.blender.org/lab/blender_mcp (`readme.md`, `readme_tools.rst`, `mcp/README.md`, `mcp/manifest.json`, `addon/blender_mcp_addon/blender_manifest.toml`, `mcp/blmcp/tools/execute_blender_code.py`, `mcp/blmcp/tools_helpers/connection.py`); https://www.blender.org/lab/mcp-server/ ; https://claude.com/connectors/blender
- AE servers:
  - https://github.com/kumoproductions/mcp-aftereffects (README, `docs/TOOLS.md`, npm `@kumoproductions/mcp-aftereffects` 0.3.3 source)
  - https://github.com/Engine-Room-Games/after-effects-mcp (README, `docs/tools.md`, npm `@engine-room/after-effects-mcp` 0.6.1 source)
  - https://github.com/dha-aa/ae-motion (README, `docs/tools.md`, `docs/setup.md`)
  - https://github.com/a-y-ibrahim/after-effects-mcp (README, `docs/TOOLS.md`)
  - https://github.com/TheLlamainator/after-effects-mcp (README)
  - https://github.com/Dakkshin/after-effects-mcp (README, `src/index.ts`)
- AE landscape and Adobe plans (secondary, unverified): https://getkeyframes.com/blogs/guides/claude-after-effects ; https://filmit.io/blog/adobe-mcp ; https://chatcut.io/blog/after-effects-mcp ; https://voyager.so/blog/after-effects-mcp
