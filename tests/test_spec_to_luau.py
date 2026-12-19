import copy
import json
import re
import subprocess
import sys

import pytest

from conftest import ROOT

ENHANCE_SCRIPTS = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-enhance" / "scripts"
BUILD = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-build"
EXAMPLES = ENHANCE_SCRIPTS / "examples"
PLAY_LUAU = BUILD / "recipes" / "roblox" / "RGVFXPlay.luau"
OUT = ROOT / "tests" / "_out"
sys.path.insert(0, str(BUILD / "scripts"))

import spec_to_luau as s2l  # noqa: E402

EXAMPLE_NAMES = [
    "fire_slash_t3",
    "ice_projectile_t2",
    "poison_aoe_t3",
    "heal_aura_t2",
    "grenade_explosion_t1",
    "heal_burst_t2",
    "ice_nova_ultimate_t4",
    "lightning_strike_t3",
    "lightning_beam_t2",
    "lightning_hitspark_t1",
    "fire_slash_mesh_t3",
]


def load(name):
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture
def spec():
    return load("fire_slash_t3")


def compile_luau(luau_compile, path):
    return subprocess.run([str(luau_compile), "--text", str(path)], capture_output=True, text=True)


def layer_block(script, layer_id):
    """The generated `do ... end` block of one layer."""
    m = re.search(rf"^do -- layer {re.escape(layer_id)} .*?^end$", script, re.S | re.M)
    assert m, f"no block for layer {layer_id}"
    return m.group(0)


def beam_spec():
    s = load("fire_slash_t3")
    tail = next(ly for ly in s["layers"] if ly["id"] == "tail")
    tail["roblox"] = {"class": "Beam", "props": {
        "Width0": 1.2, "Width1": 0.2, "Segments": 10, "FaceCamera": True,
        "TextureMode": "Stretch", "TextureSpeed": 2,
        "Transparency": [[0, 0.2], [1, 1]],
        "Color": [[0, "#FFC23A"], [1, "#B3200A"]],
        "LightEmission": 1, "LightInfluence": 0,
    }}
    return s


# ------------------------------------------------------------------ compiling

@pytest.mark.parametrize("name", EXAMPLE_NAMES)
def test_compiles(name, luau_compile):
    spec = load(name)
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{spec['id']}.luau"
    path.write_text(s2l.generate_build_script(spec), encoding="utf-8")
    r = compile_luau(luau_compile, path)
    assert r.returncode == 0, r.stdout + r.stderr


def test_play_module_compiles(luau_compile):
    r = compile_luau(luau_compile, PLAY_LUAU)
    assert r.returncode == 0, r.stdout + r.stderr


def test_compiles_with_beam_and_assets(luau_compile):
    spec = beam_spec()
    OUT.mkdir(exist_ok=True)
    path = OUT / "fire_slash_beam.luau"
    path.write_text(s2l.generate_build_script(spec, {"slash_arc_4x4.png": "123"}), encoding="utf-8")
    r = compile_luau(luau_compile, path)
    assert r.returncode == 0, r.stdout + r.stderr


# ------------------------------------------------- Review Focus 4: idempotence

def test_idempotent_rebuild(spec):
    out = s2l.generate_build_script(spec)
    find = out.index(':FindFirstChild("fire_slash")')
    destroy = out.index(":Destroy()", find)
    model = out.index('Instance.new("Model")')
    assert find < destroy < model
    assert out.count('Instance.new("Model")') == 1
    # The RGVFX folder and the Play module are find-or-create, never duplicated.
    assert ':FindFirstChild("RGVFX")' in out
    assert out.count('Instance.new("Folder")') == 1
    assert ':FindFirstChild("Play")' in out
    assert out.count('Instance.new("ModuleScript")') == 1
    assert out.index(':FindFirstChild("Play")') < out.index('Instance.new("ModuleScript")')


def test_model_attributes_and_report(spec):
    out = s2l.generate_build_script(spec)
    for line in ('model:SetAttribute("Branch", "slash")', 'model:SetAttribute("Tier", 3)',
                 'model:SetAttribute("SpecVersion", 1)', 'model:SetAttribute("CameraShake", "micro")',
                 'model:SetAttribute("RGVFX", true)', 'model:SetAttribute("Loop", false)'):
        assert line in out
    assert re.search(r'model:SetAttribute\("TotalSeconds", 0\.5666', out)
    assert out.rstrip().endswith("return json")
    assert "HttpService:JSONEncode(report)" in out
    for key in ("id =", "instances", "needs_texture", "warnings"):
        assert key in out


# ---------------------------------------------------------------- emitter props

def test_emitter_props(spec):
    out = s2l.generate_build_script(spec)
    for ly in spec["layers"]:
        if ly["blend"] == "additive" and ly["roblox"]["class"] == "ParticleEmitter":
            assert "inst.LightEmission = 1\n" in layer_block(out, ly["id"])
    assert "NumberSequence.new" in out
    assert "NumberSequenceKeypoint.new(0, 4.2)" in out
    assert "ColorSequence.new" in out
    assert 'ColorSequenceKeypoint.new(0, Color3.fromHex("FFF7D6"))' in out
    assert "NumberRange.new(0.2, 0.2)" in out
    assert "Enum.ParticleOrientation.FacingCamera" in out
    core = layer_block(out, "arc_core")
    assert "inst.Enabled = false" in core
    assert 'inst:SetAttribute("EmitCount", 1)' in core
    assert 'inst:SetAttribute("EmitDelay", 0.1)' in core
    assert 'inst:SetAttribute("ActiveTime", 0.2)' in core
    assert 'inst:SetAttribute("SourceFile", "slash_arc_4x4.png")' in core


def test_loop_spec_enables_emitters():
    out = s2l.generate_build_script(load("heal_aura_t2"))
    rig = out.split("local PLAY_SOURCE")[0]  # the embedded Play module is not part of the rig
    assert rig.count("inst.Enabled = true") == 5
    assert "inst.Enabled = false" not in rig
    assert 'model:SetAttribute("Loop", true)' in out


def test_point_light_and_trail(spec):
    out = s2l.generate_build_script(spec)
    flash = layer_block(out, "flash")
    assert 'Instance.new("PointLight")' in flash
    assert "inst.Shadows = false" in flash
    assert re.search(r'inst\.Color = Color3\.fromHex\("[0-9A-F]{6}"\)', flash)
    assert "inst.Texture" not in flash and "SourceFile" not in flash
    assert 'inst:SetAttribute("NeedsTexture", false)' in flash
    assert "inst.Enabled = false" in flash
    tail = layer_block(out, "tail")
    assert 'Instance.new("Trail")' in tail
    assert "inst.Lifetime = 0.18" in tail          # Trail.Lifetime is a number
    assert "inst.Attachment0 = a0" in tail and "inst.Attachment1 = a1" in tail
    assert "Enum.TextureMode.Stretch" in tail


# ------------------------------------------ Review Focus 5: placeholder texture

def test_placeholder_when_no_asset(spec):
    assert s2l.PLACEHOLDER_TEXTURE == "rbxassetid://6101261905"
    out = s2l.generate_build_script(spec)
    textured = [ly for ly in spec["layers"] if ly.get("texture")]
    for ly in textured:
        block = layer_block(out, ly["id"])
        assert f'inst.Texture = "{s2l.PLACEHOLDER_TEXTURE}"' in block
        assert 'inst:SetAttribute("NeedsTexture", true)' in block
    needs = re.search(r"needs_texture = \{(.*?)\}", out).group(1)
    for ly in textured:
        assert f'"{ly["texture"]["file"]}"' in needs
    assert needs.count('"spark_dot_1x1.png"') == 1  # shared file listed once

    out = s2l.generate_build_script(spec, asset_ids={"slash_arc_4x4.png": "123"})
    core = layer_block(out, "arc_core")
    assert 'inst.Texture = "rbxassetid://123"' in core
    assert 'inst:SetAttribute("NeedsTexture", false)' in core
    assert s2l.PLACEHOLDER_TEXTURE not in core
    needs = re.search(r"needs_texture = \{(.*?)\}", out).group(1)
    assert "slash_arc_4x4.png" not in needs and "hitspark_2x2.png" in needs
    assert 'inst:SetAttribute("NeedsTexture", true)' in layer_block(out, "hit_star")


def test_asset_id_forms(spec):
    for value in (123, "123", "rbxassetid://123"):
        out = s2l.generate_build_script(spec, {"slash_arc_4x4.png": value})
        assert 'inst.Texture = "rbxassetid://123"' in out
    with pytest.raises(ValueError, match="slash_arc_4x4.png"):
        s2l.generate_build_script(spec, {"slash_arc_4x4.png": "not an id"})


# -------------------------------------------------------------------- flipbook

def test_flipbook_props(spec):
    core = layer_block(s2l.generate_build_script(spec), "arc_core")
    assert "Enum.ParticleFlipbookLayout.Grid4x4" in core
    assert "Enum.ParticleFlipbookMode.OneShot" in core


def test_flipbook_derived_from_texture_grid(spec):
    props = spec["layers"][0]["roblox"]["props"]
    del props["FlipbookLayout"], props["FlipbookMode"]
    out = s2l.generate_build_script(spec)
    core = layer_block(out, "arc_core")
    assert "Enum.ParticleFlipbookLayout.Grid4x4" in core
    assert "Enum.ParticleFlipbookMode.OneShot" in core
    assert "Flipbook" not in layer_block(out, "arc_body")  # 1x1 texture: no flipbook


def test_flipbook_framerate_is_number_range():
    out = s2l.generate_build_script(load("ice_projectile_t2"))
    head = layer_block(out, "head")
    assert "inst.FlipbookFramerate = NumberRange.new(24, 24)" in head
    assert "Enum.ParticleFlipbookMode.Loop" in head
    assert "inst.FlipbookStartRandom = false" in head


# ------------------------------------------------------------------ beam/trail

def test_beam_two_attachments():
    out = s2l.generate_build_script(beam_spec())
    tail = layer_block(out, "tail")
    assert 'Instance.new("Beam")' in tail
    assert 'a0.Name = "tail_A0"' in tail and 'a1.Name = "tail_A1"' in tail
    assert "a0.Position = Vector3.new(-2.5, 0, 0)" in tail
    assert "a1.Position = Vector3.new(2.5, 0, 0)" in tail
    assert "inst.Attachment0 = a0" in tail and "inst.Attachment1 = a1" in tail
    assert "inst.Width0 = 1.2" in tail


# ---------------------------------------------------- CameraShake and MeshPart

def test_camera_shake_layer_creates_no_instance(spec):
    spec["layers"][-1] = ({
        "id": "shake", "role": "camera", "primary": False, "start_f": 4, "dur_f": 4,
        "blend": "alpha", "source": "roblox_native", "texture": None,
        "roblox": {"class": "CameraShake", "props": {}},
    })
    out = s2l.generate_build_script(spec)
    assert "do -- layer shake" not in out
    assert re.search(r'model:SetAttribute\("CameraShakeDelay", 0\.1333', out)
    assert 'model:SetAttribute("CameraShake", "micro")' in out


def mesh_spec():
    s = load("fire_slash_t3")
    s["layers"][1]["source"] = "blender_mesh"
    s["layers"][1]["mesh"] = {"recipe": "slash_arc", "params": {"sweep_deg": 150}}
    s["layers"][1]["texture"] = {"file": "arc_streaks_1x1.png", "grid": "1x1", "frames": 1,
                                 "size_px": 512, "bg": "black", "mode": "OneShot",
                                 "recipe": "tile_streaks"}
    s["layers"][1]["roblox"] = {"class": "MeshPart", "mesh_file": "arc_mesh.fbx",
                                "props": {"Transparency": 0.2, "Color": "#FF6A13"},
                                "motion": {"scale_from": 0.6, "scale_to": 1.3, "spin_deg": 120,
                                           "fade_out": 0.6, "ease": "out_quint"}}
    return s


def test_mesh_part_skipped_without_asset():
    out = s2l.generate_build_script(mesh_spec())
    assert "do -- layer arc_body" not in out
    assert '"mesh_missing:arc_mesh.fbx"' in out


def test_mesh_part_created_with_asset(luau_compile):
    out = s2l.generate_build_script(mesh_spec(), {"arc_mesh.fbx": "777"})
    block = layer_block(out, "arc_body")
    assert 'createMeshPart("rbxassetid://777")' in block
    assert 'inst.Color = Color3.fromHex("FF6A13")' in block and "inst.Transparency = 0.2" in block
    assert "AssetService" in out and "CreateMeshPartAsync" in out
    assert "mesh_missing" not in out
    for line in ('SetAttribute("MeshScaleFrom", 0.6)', 'SetAttribute("MeshScaleTo", 1.3)',
                 'SetAttribute("MeshSpin", 120)', 'SetAttribute("MeshFadeOut", 0.6)',
                 'SetAttribute("MeshEase", "out_quint")', 'SetAttribute("MeshTransparency", 0.2)'):
        assert line in block, line
    assert block.index("inst.Transparency = 0.2") < block.index("inst.Transparency = 1")  # built hidden
    OUT.mkdir(exist_ok=True)
    path = OUT / "fire_slash_mesh.luau"
    path.write_text(out, encoding="utf-8")
    assert compile_luau(luau_compile, path).returncode == 0


# ------------------------------------------------------------------ rejection

def test_rejects_invalid_spec(spec):
    bad = copy.deepcopy(spec)
    bad["layers"][0]["roblox"]["props"]["Rate"] = 9999          # R03
    bad["layers"][0]["roblox"]["props"]["LightEmission"] = 0    # R06
    with pytest.raises(ValueError) as e:
        s2l.generate_build_script(bad)
    assert "R03" in str(e.value) and "R06" in str(e.value)

    out_of_scope = load("fire_slash_t3")
    out_of_scope["branch"] = "summon"
    sys.path.insert(0, str(ENHANCE_SCRIPTS))
    import check_spec as cs
    ok, reason = cs.is_buildable(out_of_scope)
    assert not ok
    with pytest.raises(ValueError) as e:
        s2l.generate_build_script(out_of_scope)
    assert reason in str(e.value)


def test_unknown_prop_raises(spec):
    spec["layers"][0]["roblox"]["props"]["Sparkliness"] = 3
    with pytest.raises(ValueError, match="Sparkliness"):
        s2l.generate_build_script(spec)


def test_prop_of_wrong_class_raises(spec):
    tail = next(ly for ly in spec["layers"] if ly["id"] == "tail")
    tail["roblox"]["props"]["Rate"] = 5  # ParticleEmitter-only
    with pytest.raises(ValueError, match="Rate"):
        s2l.generate_build_script(spec)


def test_bad_enum_value_raises(spec):
    spec["layers"][0]["roblox"]["props"]["Orientation"] = "Sideways"
    with pytest.raises(ValueError, match="Orientation"):
        s2l.generate_build_script(spec)


def test_prop_types_cover_examples():
    for name in EXAMPLE_NAMES:
        for ly in load(name)["layers"]:
            if ly["roblox"]["class"] in ("ScreenFx", "CameraShot"):
                continue  # attribute-only layers, covered by the camera tests below
            for prop in ly["roblox"]["props"]:
                assert prop in s2l.PROP_TYPES, f"{name}: {prop}"


# -------------------------------------------------------------- string safety

def test_strings_are_escaped(spec, luau_compile):
    spec["layers"][0]["id"] = 'we"ird\\id\n]]'
    spec["layers"][0]["texture"]["file"] = 'a"b]]=].png'
    out = s2l.generate_build_script(spec)
    assert 'we\\"ird\\\\id\\n]]' in out
    OUT.mkdir(exist_ok=True)
    path = OUT / "escaped.luau"
    path.write_text(out, encoding="utf-8")
    r = compile_luau(luau_compile, path)
    assert r.returncode == 0, r.stdout + r.stderr


def test_play_source_long_bracket_cannot_collide(spec, luau_compile):
    src = 'local s = [[x]] .. [=[y]=] .. "]==]"\nreturn s]'
    out = s2l.generate_build_script(spec, play_source=src)
    assert "[===[\n" + src + "]===]" in out
    OUT.mkdir(exist_ok=True)
    path = OUT / "bracket.luau"
    path.write_text(out, encoding="utf-8")
    r = compile_luau(luau_compile, path)
    assert r.returncode == 0, r.stdout + r.stderr


def test_default_play_source_is_embedded(spec):
    out = s2l.generate_build_script(spec)
    assert PLAY_LUAU.read_text(encoding="utf-8").strip() in out


# ----------------------------------------------------------------- play module

def test_play_module_contract():
    src = PLAY_LUAU.read_text(encoding="utf-8")
    for needle in ("function Play.play(", "Debris", "EmitDelay", "EmitCount", "ActiveTime",
                   "IsClient", "TweenService", "task.delay", "CameraShake", "return Play"):
        assert needle in src, needle
    assert "Debris:AddItem" in src
    # Never destroy right after Emit: no Destroy within the statements following an Emit call.
    for m in re.finditer(r":Emit\(", src):
        following = "\n".join(src[m.end():].splitlines()[:4])
        assert ":Destroy()" not in following
    for level in ("micro", "light", "medium", "heavy"):
        assert level in src


# ------------------------------------------------------------------------- CLI

def test_cli(tmp_path):
    script = BUILD / "scripts" / "spec_to_luau.py"
    spec_path = EXAMPLES / "fire_slash_t3.json"
    assets = tmp_path / "asset_ids.json"
    assets.write_text(json.dumps({"slash_arc_4x4.png": "4242"}), encoding="utf-8")
    out = tmp_path / "build.luau"
    r = subprocess.run([sys.executable, str(script), str(spec_path), "--assets", str(assets),
                        "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    text = out.read_text(encoding="utf-8")
    assert "rbxassetid://4242" in text and "function Play.play(" in text

    r = subprocess.run([sys.executable, str(script), str(spec_path)], capture_output=True, text=True)
    assert r.returncode == 0 and 'Instance.new("Model")' in r.stdout

    bad = load("fire_slash_t3")
    bad["tier"] = 5
    bad_path = tmp_path / "bad.json"
    bad_path.write_text(json.dumps(bad), encoding="utf-8")
    r = subprocess.run([sys.executable, str(script), str(bad_path)], capture_output=True, text=True)
    assert r.returncode == 1 and r.stdout == "" and r.stderr.strip()


def test_scalar_hitbox_is_a_radius():
    # spec-schema.md: one number is a radius, so the built extent is twice it.
    assert s2l._hitbox_size({"hitbox": {"shape": "sphere", "size_studs": 3}}) == (6.0, 6.0, 6.0)
    assert s2l._hitbox_size({"hitbox": {"shape": "cylinder", "size_studs": 7}}) == (14.0, 0.2, 14.0)
    assert s2l._hitbox_size({"hitbox": {"shape": "arc", "size_studs": [5, 0.5, 5]}}) == (5.0, 0.5, 5.0)


def test_overlay_becomes_an_image_configuration():
    spec = load("ice_nova_ultimate_t4")
    out = s2l.generate_build_script(spec)
    assert 'inst:SetAttribute("Kind", "overlay")' in out
    assert 'inst:SetAttribute("TextureFile", "speed_lines_2x2.png")' in out
    assert 'inst:SetAttribute("Grid", 2)' in out and 'inst:SetAttribute("SheetPx", 1024)' in out
    assert '"speed_lines_2x2.png"' in out.split("needs_texture")[1].split("\n")[0]
    with_id = s2l.generate_build_script(spec, {"speed_lines_2x2.png": "424242"})
    assert 'inst:SetAttribute("Image", "rbxassetid://424242")' in with_id


def test_emit_duration_follows_the_community_convention():
    spec = json.loads((EXAMPLES / "heal_aura_t2.json").read_text(encoding="utf-8"))
    text = s2l.generate_build_script(spec)
    rate_layer = next(ly for ly in spec["layers"] if ly["roblox"]["class"] == "ParticleEmitter"
                      and not ly["roblox"].get("emit_count"))
    burst = [ly for ly in spec["layers"] if ly["roblox"].get("emit_count")]
    assert f'SetAttribute("EmitDuration", {s2l.lua_num(rate_layer["dur_f"] / 30)})' in text
    if burst:
        assert 'SetAttribute("EmitDuration", 0)' in text
