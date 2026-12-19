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

Model attributes: `RGVFX`, `Branch`, `Tier`, `TotalSeconds`, `SpecVersion`, `CameraShake`, `Loop`. Per instance: `EmitCount`, `EmitDelay`, `ActiveTime`, `EmitDuration` (the community's name: how long a Rate layer stays enabled, 0 for a burst), `SourceFile`, `NeedsTexture`.

The script returns (and prints) a JSON report: `{"id", "instances", "needs_texture": [files], "warnings": [...]}`.

| Warning | Meaning |
|---|---|
| `mesh_missing:<file>` | a `MeshPart` layer was skipped: its FBX has no asset id yet in `asset_ids.json` |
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

`Play.play(template, cframe, parent?, options?)` clones the template, places it, fires each layer after its `EmitDelay`, and cleans up afterwards. For a looping effect it returns the clone and leaves it running; end it with `Play.stop(clone)`. Camera shake, screen effects and cutscene shots run only on a client. The shake is smooth noise with a little roll that fades out; it takes its last offset back out before the default camera scripts run each frame, so it never drifts. The `ink` and `ink_inverse` impact frames push Contrast to ±25000 the way community impact-frame modules do; if Studio clamps that, they fall back to the flat frame.

Tier 4 effects can carry screen effects, cutscene shots and timeline events. From a LocalScript:

```lua
Play.play(RS.RGVFX["<id>"], hitCFrame, nil, {
    cutscene = true,                         -- play the CameraShot layers, then hand the camera back
    subjects = { casterCharacter, target },  -- drawn as silhouettes during an impact frame
    onEvent = function(name, kind, clone, note)
        if kind == "hit" then
            -- ask the server to apply damage here
        elseif kind == "anim" then
            -- play the animation track that belongs to `name`
        end
    end,
})
```

- Without `cutscene = true` the camera is never taken; the rest of the effect plays as usual.
- `options.target` (a `Vector3`) stretches the effect from `cframe.Position` to the target: beams span the whole distance, layers marked `at: start` stay at the caster and `at: end` move to the target. Use it for every beam.
- `Play.screenFxEnabled = false` skips every screen effect (offer it as a "reduce flashing" setting).
- Events are only reported; the effect never deals damage, plays an animation or a sound. Decide damage on the server.
- In Studio's Edit mode (no running client) screen effects, shots and shake do not play: preview them in a Play Solo test.

## Limits to tell the user

- No gameplay wiring: the hitbox size is guidance and `events` only report frames; damage, animation and sound are the game's code.
- Screen effects (including the GUI overlay), cutscene shots and events have been compiled and run against a mock of the Roblox API, not inside Studio.
- A `ScreenFx` overlay is an `ImageLabel` in the local player's `PlayerGui`; it needs its texture uploaded like any other, and shows the placeholder until then.
- A `Trail` only draws while the effect moves; a static preview shows none.
- Roblox has no true distortion or refraction.
- Flipbooks can be disabled on low-memory devices: test on a phone.
- This code has been syntax-checked, not run inside Studio during development: read the report after every run.
