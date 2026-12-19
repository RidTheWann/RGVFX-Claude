# MCP contract

`vfx-build` never depends on one specific server. It looks for capabilities by tool-name suffix (the prefix `mcp__<server>__` varies) and searches deferred tools before concluding a server is absent.

## Tool names

| App | Server | Execute code (C1) | See result (C3) | Notes |
|---|---|---|---|---|
| Roblox Studio | Built-in Studio MCP (official) | `execute_luau` (`datamodel_type`: Edit) | `screen_capture` | uploads through `open_cloud_invoke` when the Open Cloud add-on is set up |
| Blender | MCP for Blender (community) | `execute_blender_code` | `look` | socket timeout about 180 s |
| Blender | Blender Lab MCP (official) | `execute_blender_code` | `get_screenshot_of_*`, `render_*_to_path` | timeout about 300 s; `execute_blender_code_for_cli` for background runs |
| After Effects | kumoproductions/mcp-aftereffects | `ae_do` with `op: "eval.run"` (opt-in) | `ae_render_frame` | |
| After Effects | Engine-Room-Games/after-effects-mcp | `run_jsx` (opt-in) | `screenshot_frame` | |
| After Effects | other community servers | `run_jsx`, `execute-script` | `preview_frame` | check the server's own description |

There is no official Adobe server. After Effects servers differ a lot, so only two things are assumed: one tool that runs an ExtendScript string or file, and some way to look at a frame.

## Capabilities

| ID | Capability | Needed for |
|---|---|---|
| C1 | execute code | everything (minimum) |
| C2 | read state back | verifying after a timeout |
| C3 | see the result (screenshot or rendered frame) | visual check (minimum) |
| C4 | long background render | renders over the timeout |
| C5 | import frames | `glow_grade`, `cel_finish` |
| C6 | upload texture | Roblox step 1 |
| C7 | save | keeping the work |

Minimum per app: C1 + C3. C2 is always available through C1 because every RGVFX script returns a JSON report. Where C3 is missing, read the output file from disk instead (sheets are PNG files in the handoff folder).

## Fallback ladder (per app)

1. dedicated tool
2. generic code tool
3. ask the user to enable execution, then retry
4. script hand-off: the script is written to the handoff folder, the user runs it and pastes the JSON report back

## Rules

- No file transfer exists between MCP servers. All hand-off is through the shared local folder, with absolute paths.
- All three servers execute arbitrary code. Keep to the scripts shipped with this skill, and honour the confirmation points in SKILL.md.
- One concern per call. After a timeout, read state before retrying.
