"""Runs a generated build script and the Play module against a mock of the Roblox API.

This is the closest the suite gets to Studio: the Luau is executed, not only compiled.
The mock (tests/luau/mock_roblox.luau) models instances, attributes, a 60 Hz virtual
clock, tweens, Debris and render steps; it does not model rendering.
"""
import json
import subprocess
import sys

import pytest

from conftest import ROOT

BUILD = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-build"
EXAMPLES = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-enhance" / "scripts" / "examples"
sys.path.insert(0, str(BUILD / "scripts"))
import spec_to_luau as s2l  # noqa: E402

LUAU = ROOT / "tools" / "luau" / "luau"
MOCK = (ROOT / "tests" / "luau" / "mock_roblox.luau").read_text(encoding="utf-8")
PLAY = (BUILD / "recipes" / "roblox" / "RGVFXPlay.luau").read_text(encoding="utf-8")

SCENARIO = r"""
local RS = game:GetService("ReplicatedStorage")
local template = RS:FindFirstChild("RGVFX"):FindFirstChild(EFFECT_ID)
assert(template, "the build script created the template")
assert(RS:FindFirstChild("RGVFX"):FindFirstChild("Play"), "the Play module was installed")

local function cameraChildren(name)
	local n = 0
	for _, child in camera:GetChildren() do
		if child.Name == name then
			n += 1
		end
	end
	return n
end
local function near(a, b)
	return math.abs(a - b) < 0.035
end
local function check(cond, message)
	if not cond then
		error(message .. " (t=" .. string.format("%.3f", NOW) .. ")", 2)
	end
end
"""

CUTSCENE = SCENARIO + r"""
local subject = Instance.new("Model")
subject.Parent = workspace
local player = Instance.new("Player")
local playerGui = Instance.new("PlayerGui")
playerGui.Name = "PlayerGui"
playerGui.Parent = player
game:GetService("Players").LocalPlayer = player
local events = {}
local clone = Play.play(template, CFrame.new(0, 0, 0), nil, {
	cutscene = true,
	subjects = { subject },
	onEvent = function(name, kind, effect, note)
		table.insert(events, { name = name, kind = kind, at = NOW, sameClone = effect ~= nil, note = note })
	end,
})

advance(0.2)
check(camera.CameraType == Enum.CameraType.Scriptable, "the cutscene took the camera")
check(cameraChildren("RGVFXGrade") == 1, "the grade is on")
check(camera.CFrame.Position.Z < 16 and camera.CFrame.Position.Z > 9, "the first shot is pushing in")
check(camera.FieldOfView < 60 and camera.FieldOfView > 48, "the first shot narrows the field of view")

advance(0.49) -- t = 0.69, two frames after the hit at 0.667
check(cameraChildren("RGVFXImpactFrame") == 1, "the impact frame is on screen")
check(subject:FindFirstChild("RGVFXImpactFrame") ~= nil, "the subject is drawn as a silhouette")
check(camera.CFrame.Position.X >= 14, "the camera cut to the wide shot on the hit frame")
local overlay = playerGui:FindFirstChild("RGVFXOverlay")
check(overlay ~= nil, "speed lines are drawn in the player's GUI, above the impact frame")
local lines = overlay:FindFirstChild("Image")
check(lines.ImageRectSize.X == 512 and lines.ImageTransparency == 0.15, "the overlay shows one 512 px cell of the sheet")
local firstCell = lines.ImageRectOffset
advance(0.07)
check(lines.ImageRectOffset ~= firstCell, "the speed lines redraw (flipbook steps at 15 fps)")
-- t = 0.76
check(cameraChildren("RGVFXImpactFrame") == 0, "the impact frame lasted two frames")
check(subject:FindFirstChild("RGVFXImpactFrame") == nil, "the silhouette is gone")
check(camera.FieldOfView > 75, "the field-of-view punch is added on top of the shot")

advance(0.3) -- t = 1.06, the shots ended at 0.933
check(camera.CameraType == Enum.CameraType.Custom, "the camera was handed back")
advance(0.2) -- t = 1.26, the punch ended at 1.067
check(near(camera.FieldOfView, 70), "the field of view is the player's own again, got " .. camera.FieldOfView)
check(cameraChildren("RGVFXGrade") == 0, "the grade was removed")
check(playerGui:FindFirstChild("RGVFXOverlay") == nil, "the overlay was removed")

check(#events == 4, "four events, got " .. #events)
check(events[1].name == "cast" and events[1].kind == "anim" and near(events[1].at, 0), "cast at f0")
check(events[3].name == "nova_hit" and events[3].kind == "hit" and near(events[3].at, 20 / 30), "hit at f20")
check(events[4].name == "recover" and near(events[4].at, 28 / 30), "recover at f28")
check(events[3].note ~= "" and events[3].sameClone, "events carry the note and the clone")

advance(6)
check(clone.Parent == nil, "the one-shot cleaned itself up")
check(#camera:GetChildren() == 0, "nothing is left on the camera")
check(#LOG.emits > 0, "particles were emitted")
check(#LOG.errors == 0, "no runtime error: " .. tostring(LOG.errors[1]))
"""

GAMEPLAY = SCENARIO + r"""
-- No cutscene asked for, screen effects switched off: the camera is never touched.
Play.screenFxEnabled = false
local fired = 0
local clone = Play.play(template, CFrame.new(0, 0, 0), nil, { onEvent = function()
	fired += 1
	error("game code may fail without stopping the effect")
end })
for _ = 1, 60 do
	advance(1 / 30)
	check(camera.CameraType == Enum.CameraType.Custom, "the camera stays with the player")
	check(#camera:GetChildren() == 0, "no screen effect is created")
	check(near(camera.FieldOfView, 70), "the field of view is untouched")
end
check(fired == 4, "events still fire, got " .. fired)
advance(6)
check(clone.Parent == nil, "the one-shot cleaned itself up")
check(#LOG.emits > 0, "particles were emitted")

-- A server never runs client-only parts.
IS_CLIENT = false
Play.screenFxEnabled = true
local onServer = Play.play(template, CFrame.new(0, 0, 0), nil, { cutscene = true })
advance(1)
check(camera.CameraType == Enum.CameraType.Custom and #camera:GetChildren() == 0, "nothing client-side on the server")
advance(6)
check(onServer.Parent == nil, "server clone cleaned up")
"""


def run_scenario(tmp_path, example, scenario):
    spec = json.loads((EXAMPLES / f"{example}.json").read_text(encoding="utf-8"))
    build = s2l.generate_build_script(spec)
    play = PLAY.replace("export type", "type")
    assert "return Play" in play
    source = "\n".join([
        MOCK,
        f"local EFFECT_ID = {json.dumps(spec['id'])}",
        "local buildReport = (function()", build, "end)()",
        "local Play = (function()", play, "end)()",
        scenario,
        'print("SCENARIO_OK")',
    ])
    # The mock rebinds `print`; report through the real one captured before the mock.
    source = "local realPrint = print\n" + source.replace('print("SCENARIO_OK")', 'realPrint("SCENARIO_OK")')
    path = tmp_path / "scenario.luau"
    path.write_text(source, encoding="utf-8")
    return subprocess.run([str(LUAU), str(path)], capture_output=True, text=True, timeout=120)


BEAM = SCENARIO + r"""
local origin, target = Vector3.new(0, 5, 0), Vector3.new(0, 5, -40)
local clone = Play.play(template, CFrame.new(0, 5, 0), nil, { target = target })
local root = clone:FindFirstChild("Root", true)
check(clone._pivot.Position == Vector3.new(0, 5, -20), "the effect sits at the midpoint")
check(near(clone._pivot.Right.Z, -1), "its length axis points at the target")
local starts, ends = 0, 0
for _, inst in clone:GetDescendants() do
	if inst:IsA("Attachment") then
		local at = inst:GetAttribute("At")
		if at == "start" then
			starts += 1
			check(inst.Position.X == -20, "start points sit at the caster")
		elseif at == "end" then
			ends += 1
			check(inst.Position.X == 20, "end points sit at the target")
		end
	end
end
check(starts == 3 and ends == 3, "two beams, the flare and the splash are anchored, got " .. starts .. "/" .. ends)
local core = clone:FindFirstChild("core", true)
check(core.Enabled == false, "the beam waits for the tell")
advance(0.3)
check(core.Enabled == true, "the beam is on after 8 frames")
advance(0.75)
check(core.Enabled == false, "the beam is off after its 22 frames")
advance(6)
check(clone.Parent == nil, "cleaned up")
"""


@pytest.fixture
def luau_cli():
    if not LUAU.exists():
        pytest.fail(f"{LUAU} is missing; run tools/fetch_dev_tools.sh")


def test_cutscene_screen_fx_and_events(tmp_path, luau_cli):
    r = run_scenario(tmp_path, "ice_nova_ultimate_t4", CUTSCENE)
    assert r.returncode == 0 and "SCENARIO_OK" in r.stdout, r.stdout + r.stderr


def test_gameplay_mode_leaves_the_camera_alone(tmp_path, luau_cli):
    r = run_scenario(tmp_path, "ice_nova_ultimate_t4", GAMEPLAY)
    assert r.returncode == 0 and "SCENARIO_OK" in r.stdout, r.stdout + r.stderr


@pytest.mark.parametrize("example", ["fire_slash_t3", "grenade_explosion_t1", "heal_burst_t2", "poison_aoe_t3",
                                     "lightning_strike_t3"])
def test_plain_effects_play_and_clean_up(tmp_path, luau_cli, example):
    scenario = SCENARIO + r"""
local clone = Play.play(template, CFrame.new(0, 5, 0))
advance(12)
check(clone.Parent == nil, "the one-shot cleaned itself up")
check(#LOG.emits > 0, "particles were emitted")
check(camera.CameraType == Enum.CameraType.Custom and #camera:GetChildren() == 0, "the camera is as it was")
check(#LOG.errors == 0, "no runtime error: " .. tostring(LOG.errors[1]))
"""
    r = run_scenario(tmp_path, example, scenario)
    assert r.returncode == 0 and "SCENARIO_OK" in r.stdout, r.stdout + r.stderr


def test_beam_stretches_to_the_target(tmp_path, luau_cli):
    r = run_scenario(tmp_path, "lightning_beam_t2", BEAM)
    assert r.returncode == 0 and "SCENARIO_OK" in r.stdout, r.stdout + r.stderr


SHAKE = SCENARIO + r"""
-- Worst case for drift: nothing rewrites the camera between frames, so any offset
-- the shake leaves behind would stay. After the shake the camera must be back.
local home = CFrame.new(0, 5, 20)
camera.CFrame = home
local clone = Play.play(template, CFrame.new(0, 0, 0))
local moved = false
for _ = 1, 90 do
	advance(1 / 60)
	if (camera.CFrame.Position - home.Position).Magnitude > 0.01 then
		moved = true
	end
end
check(moved, "the camera shook")
advance(1)
check((camera.CFrame.Position - home.Position).Magnitude < 1e-6, "no offset is left behind")
"""


def test_camera_shake_leaves_no_drift(tmp_path, luau_cli):
    r = run_scenario(tmp_path, "lightning_strike_t3", SHAKE)
    assert r.returncode == 0 and "SCENARIO_OK" in r.stdout, r.stdout + r.stderr


INK = SCENARIO + r"""
-- The ink impact frame thresholds the scene instead of flattening it.
local configs = 0
for _, inst in template:GetDescendants() do
	if inst:GetAttribute("Kind") == "impact_frame" then
		inst:SetAttribute("Style", "ink_inverse")
		configs += 1
	end
end
check(configs > 0, "the example has an impact frame")
local subject = Instance.new("Model")
subject.Parent = workspace
Play.play(template, CFrame.new(0, 0, 0), nil, { subjects = { subject } })
local contrast, brightness, whiteFill = 0, nil, false
for _ = 1, 120 do
	advance(1 / 60)
	for _, child in camera:GetChildren() do
		if child.Name == "RGVFXImpactFrame" then
			contrast, brightness = child.Contrast, child.Brightness
		end
	end
	for _, child in subject:GetChildren() do
		if child.Name == "RGVFXImpactFrame" and child.FillColor.R == 1 then
			whiteFill = true
		end
	end
end
check(contrast == -25000, "inverse ink pushes contrast negative, got " .. tostring(contrast))
check(brightness == 0, "ink keeps the scene's own values")
check(whiteFill, "subjects turn white against the inverted world")
"""


def test_ink_impact_frame(tmp_path, luau_cli):
    r = run_scenario(tmp_path, "ice_nova_ultimate_t4", INK)
    assert r.returncode == 0 and "SCENARIO_OK" in r.stdout, r.stdout + r.stderr


MESH = SCENARIO + r"""
-- A mesh layer: pose A to pose B with a fade, built invisible.
local mesh = Instance.new("MeshPart")
mesh.Name = "arc"
mesh.Size = Vector3.new(10, 2, 10)
mesh.CFrame = CFrame.new(0, 0, 0)
mesh.Transparency = 1
mesh:SetAttribute("EmitDelay", 0.1)
mesh:SetAttribute("ActiveTime", 0.5)
mesh:SetAttribute("MeshTransparency", 0.2)
mesh:SetAttribute("MeshScaleFrom", 0.5)
mesh:SetAttribute("MeshScaleTo", 1.5)
mesh:SetAttribute("MeshSpin", 90)
mesh:SetAttribute("MeshFadeOut", 0.4)
mesh:SetAttribute("MeshEase", "out_cubic")
mesh.Parent = template
local clone = Play.play(template, CFrame.new(0, 0, 0))
local arc = clone:FindFirstChild("arc")
check(arc.Transparency == 1, "hidden before its delay")
advance(0.05)
check(arc.Transparency == 1, "still hidden at 0.05 s")
advance(0.1)
check(arc.Transparency < 0.25, "shown after its delay, got " .. arc.Transparency)
check(arc.Size.X > 5 and arc.Size.X < 15, "grows from half size, got " .. arc.Size.X)
advance(0.2)
check(arc.Size.X > 12, "most of the growth is early (ease out), got " .. arc.Size.X)
advance(0.15)
check(arc.Transparency > 0.3 and arc.Transparency < 1, "fading in its last 40%, got " .. arc.Transparency)
advance(0.2)
check(arc.Transparency == 1 and near(arc.Size.X, 15), "ends hidden at full size")
check(template:FindFirstChild("arc").Size.X == 10, "the template is untouched")
"""


def test_mesh_layer_poses_and_fades(tmp_path, luau_cli):
    r = run_scenario(tmp_path, "fire_slash_t3", MESH)
    assert r.returncode == 0 and "SCENARIO_OK" in r.stdout, r.stdout + r.stderr
