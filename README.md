# RGVFX

A plugin for Claude Code that turns a short game-VFX request into a professional VFX brief and builds it in your own apps: **Blender**, **After Effects** and **Roblox Studio**.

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

## Publishing

The plugin folder is `plugins/rgvfx` - that folder, not the repository root, is the plugin path to give when submitting to a plugin directory (the root only holds the marketplace manifest). Before submitting:

```
claude plugin validate --strict ./plugins/rgvfx
claude plugin validate .
python3 -m pytest -q
```

`tests/test_structure.py` guards the things a directory review checks: manifest fields, icon, licence, README disclosure, text-only files and no network or process calls in shipped code. Raise `version` in `plugins/rgvfx/.claude-plugin/plugin.json` with every release.

RGVFX is an independent project, not affiliated with Anthropic, Roblox Corporation, the Blender Foundation or Adobe.

License: MIT.
