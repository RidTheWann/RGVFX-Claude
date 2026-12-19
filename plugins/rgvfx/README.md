# RGVFX plugin

RGVFX turns a short game-VFX request ("fire sword slash") into a professional VFX brief and a machine-checked `spec.json`, and can then build that spec as flipbook textures and a Roblox particle rig inside apps you already run. It is an independent community project; see [Trademarks](#trademarks).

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
- `small grenade explosion, basic`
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

## How the three apps share the work

- **Blender** draws the shapes: procedural flipbooks and tiling textures (arcs, rings, bolts, cracks, runes, cel fire and smoke, speed lines).
- **After Effects** finishes the hero shapes: a hand-drawn pass on Blender's frames (line boil, rough edges, held drawings, glow), soft glows, and hand-timed hit-stars.
- **Roblox Studio** assembles and times everything: emitters, beams, trails, lights, colour, screen effects, camera shots and events.

A texture can pass through all three, or only the ones it needs. Without After Effects the plugin still builds; the hand-drawn finish is left out.

## Scope (v1)

- **Brief and spec:** all 12 effect types (slash, projectile, AoE, aura, explosion, beam, summon, heal, ambience, UI/screen, hit-spark, death/dissolve), tiers T1-T5.
- **Build:** slash, projectile, AoE, aura, hit-spark, explosion, heal and beam at tiers T1-T4. A beam stretches from the caster to the target you pass to `play()`. Tier 4 adds screen effects (impact frame, flash, colour grade, FOV punch, full-screen image overlays such as speed lines), cutscene camera shots and timeline events your game listens to for damage, animation and sound. Other requests stop at the brief and spec.
- **Roblox output:** a rig and `play()`. The effect reports `hit`, `anim` and `sound` events at the right frame; applying damage, playing the animation and the sound is your game's code.
- **Flashing:** full-screen effects are limited to three per second and can be switched off with `Play.screenFxEnabled = false`. Offer that as a setting in your game.

## Known limits

- Roblox has no true distortion or refraction; the brief will not promise it.
- The Blender recipes are tested headless on Blender 5.3.1. The After Effects scripts are syntax-checked (ES3 parse). The generated Luau and the `play()` module are compiled and also executed against a mock of the Roblox API (instances, timing, camera, events), which does not render anything. None of it has been run inside After Effects or Studio during development. Every script returns a JSON report so problems show up immediately - please report what you see.
- Textures for plain particles (dots, streaks, soft glows) are generic sprites rendered in Blender; swap in your own for a distinctive look.
- Meshes (`blender_mesh` layers) are exported from Blender, but uploading the FBX to Roblox is a manual step.
- A `Trail` only draws while the effect moves.
- Flipbooks can be disabled on low-memory phones; test on a device.

## What this plugin runs, sends and fetches

The plugin is two skills (instructions for Claude) plus plain-text scripts. It has **no hooks, no bundled MCP server, no background process and no installer**, and it never changes Claude's settings or permissions.

**Runs on your machine**

| What | When | Effect |
|---|---|---|
| `check_spec.py` | every brief, and before every build | reads one `spec.json`, prints a report |
| `spec_jobs.py`, `render_jsx.py`, `spec_to_luau.py` | during a build | read the spec, write `jobs.json`, `.jsx` and `build.luau` into the handoff folder |

These four scripts use the Python standard library only. They make no network calls, start no other programs and write only the output file you name.

**Runs inside your apps, through MCP servers you installed** (only in `vfx-build`, only after you confirm the first write in each app)

| App | Code | Effect |
|---|---|---|
| Blender | `recipes/blender/*.py` | renders sprite sheets in a separate scene `RGVFX_<id>`; writes PNG files into the handoff folder; uses the `numpy` that ships with Blender |
| After Effects | `recipes/ae/*.jsx` | creates or updates comps named `RGVFX_<id>_*`; imports the frames rendered by Blender; renders PNG sheets into the handoff folder |
| Roblox Studio | generated `build.luau` | creates or replaces `ReplicatedStorage.RGVFX.<id>` and `ReplicatedStorage.RGVFX.Play` |

All source is readable text in this folder; nothing is minified, downloaded or generated at install time.

**Sends**

- Nothing, by itself. No script in this plugin opens a network connection, and there is no telemetry.
- **Roblox texture upload (optional, asks first every time):** to show custom textures, the PNG sheets must be uploaded to *your* Roblox account. Either you upload them in Studio, or - if your Studio MCP server offers Open Cloud - Claude uploads them after you confirm. Uploads are permanent and go to Roblox only.

**Fetches**

- Nothing. The plugin downloads no code, models or assets.

**Writes**

- Files only under the handoff folder `<root>/RGVFX/` that you choose.
- App content only under the `RGVFX` names listed above. Deleting anything else needs your confirmation.

**Asks before**

- the first write in each app, any Roblox upload, turning on script execution in an After Effects MCP server (a setting of that server, which you change yourself), and any render expected to take over about 2 minutes.

## Data and privacy

RGVFX collects no personal data, has no account, server or analytics, and keeps nothing outside the handoff folder on your machine. What Claude itself and the MCP servers you connect do with data is governed by their own terms.

## Support

Questions and bug reports: <https://github.com/RidTheWann/RGVFX-Claude/issues>

## Trademarks

RGVFX is not affiliated with, sponsored or endorsed by Roblox Corporation, the Blender Foundation or Adobe. Roblox and Roblox Studio are trademarks of Roblox Corporation; Blender is a trademark of the Blender Foundation; Adobe and After Effects are trademarks of Adobe. The names are used only to say which apps the plugin works with. The MCP servers for those apps are separate projects that you install yourself; none is included here.

## License

MIT - see [LICENSE](LICENSE).
