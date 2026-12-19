# Roblox recipes

## Build

```
python <skill>/scripts/spec_to_luau.py <spec.json> --assets <asset_ids.json> --out <build.luau>
```

Run `build.luau` with `execute_luau` (Edit data model), or paste it into the Studio Command Bar. It refuses specs that fail `check_spec` or are out of build scope.

What it creates:

```
ReplicatedStorage
  RGVFX (Folder)
    Play (ModuleScript)         find-or-create, source refreshed
    <id> (Model)                destroyed and rebuilt on every run
      Root (Part)               anchored, invisible, PrimaryPart
        <layer> (Attachment)    one per layer; Beam and Trail get <layer>_A0 and <layer>_A1
          ParticleEmitter / PointLight / ...
```

Model attributes: `RGVFX`, `Branch`, `Tier`, `TotalSeconds`, `SpecVersion`, `CameraShake`, `Loop`. Per instance: `EmitCount`, `EmitDelay`, `ActiveTime`, `SourceFile`, `NeedsTexture`.

The script returns (and prints) a JSON report: `{"id", "instances", "needs_texture": [files], "warnings": [...]}`.

| Warning | Meaning |
|---|---|
| `mesh_missing:<file>` | a `MeshPart` layer was skipped (meshes are not built in v1) |
| `mesh_failed:<file>` | mesh creation failed in Studio |
| `play_source_failed:<error>` | the rig exists but `Play` could not be written; paste `recipes/roblox/RGVFXPlay.luau` into a ModuleScript named `Play` |

## Textures

- No asset ID for a file: the layer uses a placeholder image and `NeedsTexture = true`. The effect still plays, with the wrong picture.
- After uploading, add the IDs to `asset_ids.json` and rebuild. Use the **image** ID, not the decal ID.
- Roblox limits that the spec already respects: flipbook 30 fps or less, sheets 1024 px or less, grids 2x2, 4x4, 8x8.

## Preview

Run in the Command Bar, or through `execute_luau`, then take a `screen_capture`:

```lua
local RS = game:GetService("ReplicatedStorage")
local Play = require(RS.RGVFX.Play)
Play.play(RS.RGVFX["<id>"], CFrame.new(0, 5, 0))
```

`Play.play(template, cframe, parent?)` clones the template, places it, fires each layer after its `EmitDelay`, and cleans up afterwards. For a looping effect it returns the clone and leaves it running; end it with `Play.stop(clone)`. Camera shake runs only on a client.

## Limits to tell the user

- No gameplay wiring: hitbox size and damage frame in the spec are guidance for the developer.
- A `Trail` only draws while the effect moves; a static preview shows none.
- Roblox has no true distortion or refraction.
- Flipbooks can be disabled on low-memory devices: test on a phone.
- This code has been syntax-checked, not run inside Studio during development: read the report after every run.
