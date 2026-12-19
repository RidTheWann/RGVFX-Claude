# Handoff folder

```
<root>/RGVFX/
  style.json                 project style profile; also stores "root"
  <id>/
    spec.json                the checked spec (source of truth)
    jobs.json                output of scripts/spec_jobs.py
    blender/
      <file>.png             finished sheets (blender_flipbook and basic sprites)
      <stem>_frames/0001.png per-frame renders
    ae/
      <stem>_<recipe>.cfg.json
      <stem>_<recipe>.jsx    rendered recipe, self-contained
      <file>.png             finished sheets from After Effects
    roblox/
      asset_ids.json         {"<file>": "<image asset id>"}
      build.luau             output of scripts/spec_to_luau.py
```

Rules:

- `<id>` is the spec `id`. File names come from `texture.file` in the spec; never rename them, the Roblox rig looks textures up by file name.
- Use absolute paths in every job and CFG. Blender, After Effects and Claude Code may have different working directories.
- The folder is disposable: every file can be regenerated from `spec.json`. Deleting inside it needs no confirmation; deleting anywhere else does.
- `asset_ids.json` is the only file a human edits. Values may be a bare number or `rbxassetid://<n>`.
- If a spec changes, rerun `check_spec.py`, then `spec_jobs.py`, and re-run only the jobs whose texture entry changed.
