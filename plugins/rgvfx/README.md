# RGVFX plugin

Two skills:

| Skill | Does | Needs |
|---|---|---|
| `vfx-enhance` | Turns a short or vague VFX request (any language) into a **VFX Brief** plus a machine-checked `spec.json`: effect type, timing in frames, layers, palette, performance budget, known-failure patches, and a list of everything it assumed. | nothing |
| `vfx-build` | Builds the spec: flipbook textures in Blender, glow and sprite sheets in After Effects, and a particle rig with a `play()` module in Roblox Studio. | the apps, connected through MCP |

## Prerequisites

`vfx-enhance` works anywhere Claude Code runs.

`vfx-build` needs Claude Code on the **same machine** as the apps (files are handed between apps through a local folder):

- Python 3.10+
- **Roblox Studio** with the built-in MCP server enabled (Assistant > Manage MCP Servers)
- **Blender 5.2+** with a Blender MCP server (MCP for Blender, or Blender Lab MCP)
- **After Effects** with a community MCP server that can run scripts (for example kumoproductions/mcp-aftereffects or Engine-Room-Games/after-effects-mcp), script execution enabled
- one-time After Effects output-module template named `RGVFX PNG RGBA Straight` (PNG, RGB + Alpha, straight)

A missing app does not block the others: the skill falls back to handing you a script to run.

## Install

```
/plugin marketplace add RidTheWann/RGVFX-Claude
/plugin install rgvfx@rgvfx
```

## Use

Just describe the effect:

- `fire sword slash`
- `simple heal aura, green, loops`
- `tebasan es 2 detik` (Indonesian: "ice slash lasting 2 seconds") - the brief comes back in Indonesian, and your 2 seconds are kept even though it is long for a slash.

You get the brief and `RGVFX/<id>/spec.json`. Correct any line under "What I assumed", then ask to build it:

- `build it`

The build asks before it writes to an app, before uploading to Roblox (uploads are permanent), before enabling After Effects script execution and before long renders.

Result in Studio: `ReplicatedStorage/RGVFX/<id>` and `ReplicatedStorage/RGVFX/Play`:

```lua
local RS = game:GetService("ReplicatedStorage")
local Play = require(RS.RGVFX.Play)
Play.play(RS.RGVFX.fire_sword_slash, CFrame.new(0, 5, 0))
```

A project style profile (`RGVFX/style.json`) keeps all effects of one game in the same family.

## Scope (v1)

- **Brief and spec:** all 12 effect types (slash, projectile, AoE, aura, explosion, beam, summon, heal, ambience, UI/screen, hit-spark, death/dissolve), tiers T1-T5.
- **Build:** slash, projectile, AoE, aura and hit-spark at tiers T1-T3. Other requests stop at the brief and spec.
- **Roblox output:** a rig and `play()`. Wiring into combat code, characters and hitboxes is up to you.

## Known limits

- Roblox has no true distortion or refraction; the brief will not promise it.
- The Blender recipes are tested headless on Blender 5.3.1. The After Effects scripts and the generated Luau are syntax-checked only (ES3 parse, `luau-compile`); they have not been run inside After Effects or Studio during development. Every script returns a JSON report so problems show up immediately - please report what you see.
- Textures for plain particles (dots, streaks, soft glows) are generic sprites rendered in Blender; swap in your own for a distinctive look.
- Meshes (`blender_mesh` layers) are not built.
- A `Trail` only draws while the effect moves.
- Flipbooks can be disabled on low-memory phones; test on a device.
