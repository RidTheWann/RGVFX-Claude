# RGVFX

A Claude Code plugin that turns a short game-VFX request into a professional VFX brief and builds it in your own apps: **Blender**, **After Effects** and **Roblox Studio**.

This repository is also the plugin marketplace.

## Install

In Claude Code:

```
/plugin marketplace add RidTheWann/RGVFX-Claude
/plugin install rgvfx@rgvfx
```

Then ask for an effect, in any language:

> fire sword slash
>
> tebasan pedang api

See [`plugins/rgvfx/README.md`](plugins/rgvfx/README.md) for prerequisites, usage and limits.

## Repository layout

| Path | What |
|---|---|
| `plugins/rgvfx/` | the plugin (the only part that ships) |
| `docs/design/`, `docs/plans/`, `docs/research/` | design, implementation plan, research |
| `tests/`, `evals/` | pytest suite and the enhancer eval set |
| `tools/fetch_dev_tools.sh` | installs dev-only tools (Luau CLI, acorn) |

## Development

```
bash tools/fetch_dev_tools.sh
python3 -m pytest -q            # fast suite
python3 -m pytest -m slow -q    # needs Blender 5.2+ on PATH
```

License: MIT.
