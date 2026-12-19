import copy
import json
import subprocess
import sys

import pytest

from conftest import ROOT

SCRIPTS = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-enhance" / "scripts"
EXAMPLES = SCRIPTS / "examples"
sys.path.insert(0, str(SCRIPTS))

import check_spec as cs  # noqa: E402
import rgvfx_rules as rules  # noqa: E402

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


def hits(issues, rule, level=None):
    return [i for i in issues if i.rule == rule and (level is None or i.level == level)]


def errors(issues):
    return [i for i in issues if i.level == "error"]


def layer(spec, role=None, source=None, cls=None):
    for ly in spec["layers"]:
        if role and ly["role"] != role:
            continue
        if source and ly["source"] != source:
            continue
        if cls and ly["roblox"]["class"] != cls:
            continue
        return ly
    raise AssertionError("layer not found")


def phase(spec, name):
    return next(p for p in spec["timing"]["phases"] if p["name"] == name)


# ---------------------------------------------------------------- constants

def test_rules_constants():
    assert rules.FPS == 30 and rules.IMPACT_MAX_FRACTION == 0.25
    assert set(rules.BRANCHES) == {
        "slash", "projectile", "aoe", "aura", "explosion", "beam", "summon",
        "heal", "ambience", "ui_screen", "hit_spark", "death_dissolve"}
    assert rules.BRANCHES["slash"]["duration_s"] == (0.3, 0.6)
    assert rules.TIERS[3] == {"layers": (6, 8), "max_emitters": 8, "max_lights": 1, "max_alive": 150}
    assert rules.BUILD_SCOPE == {"branches": {"slash", "projectile", "aoe", "aura", "hit_spark",
                                                "explosion", "heal", "beam"}, "max_tier": 4}
    assert rules.ROBLOX["grids"] == {"1x1": 1, "2x2": 2, "4x4": 4, "8x8": 8}
    assert "slash_arc" in rules.BLENDER_RECIPES and "hitspark" in rules.AE_RECIPES


# ----------------------------------------------------------------- examples

@pytest.mark.parametrize("name", EXAMPLE_NAMES)
def test_examples_pass(name):
    s = load(name)
    issues = cs.check_spec(s)
    assert errors(issues) == []
    ok, reason = cs.is_buildable(s)
    assert ok, reason


@pytest.mark.parametrize("name", EXAMPLE_NAMES)
def test_examples_have_no_warnings(name):
    assert cs.check_spec(load(name)) == []


# ------------------------------------------------------------------- schema

def test_S01_missing_field(spec):
    del spec["layers"]
    issues = cs.check_spec(spec)
    assert any(i.rule == "S01" and i.level == "error" and i.path == "layers" for i in issues)


def test_S01_bad_enum(spec):
    spec["branch"] = "laser"
    issues = cs.check_spec(spec)
    assert any(i.rule == "S01" and i.path == "branch" for i in issues)


def test_S01_recipe_required(spec):
    ly = layer(spec, source="blender_flipbook")
    assert ly["texture"]["recipe"] == "slash_arc"
    i = spec["layers"].index(ly)
    path = f"layers[{i}].texture.recipe"
    del ly["texture"]["recipe"]
    assert [x.path for x in hits(cs.check_spec(spec), "S01", "error")] == [path]
    ly["texture"]["recipe"] = "laser"
    assert [x.path for x in hits(cs.check_spec(spec), "S01", "error")] == [path]
    ly["texture"]["recipe"] = "hitspark"  # AE recipe on a Blender layer
    assert [x.path for x in hits(cs.check_spec(spec), "S01", "error")] == [path]


def test_S01_ae_recipe_enum(spec):
    ly = layer(spec, source="ae_flipbook")
    i = spec["layers"].index(ly)
    ly["texture"]["recipe"] = "slash_arc"  # Blender recipe on an AE layer
    assert [x.path for x in hits(cs.check_spec(spec), "S01", "error")] == [f"layers[{i}].texture.recipe"]


def test_S01_garbage_does_not_crash():
    issues = cs.check_spec({"layers": "nope", "timing": 3, "palette": [], "tier": "x"})
    assert hits(issues, "S01", "error")


def _set(spec, path, value):
    cur = spec
    for k in path[:-1]:
        cur = cur[k]
    cur[path[-1]] = value


UNHASHABLE_SLOTS = [
    ["branch"], ["tier"], ["element"], ["role"], ["style"], ["camera", "shake"],
    ["timing", "phases", 0, "name"], ["layers", 0, "source"], ["layers", 0, "role"],
    ["layers", 0, "blend"], ["layers", 0, "roblox", "class"],
    ["layers", 0, "texture", "grid"], ["layers", 0, "texture", "recipe"],
    ["layers", 0, "texture", "bg"], ["layers", 0, "texture", "mode"],
    ["budget", "devices"],
]


@pytest.mark.parametrize("bad", [[], {}, [["mobile"]], {"a": 1}])
@pytest.mark.parametrize("slot", UNHASHABLE_SLOTS, ids=lambda s: ".".join(map(str, s)))
def test_S01_unhashable_values_do_not_crash(spec, slot, bad):
    _set(spec, slot, bad if slot != ["budget", "devices"] else [bad])
    issues = cs.check_spec(spec)
    assert hits(issues, "S01", "error")
    ok, reason = cs.is_buildable(spec)
    assert ok is False and isinstance(reason, str)


def test_cli_json_survives_malformed_spec(tmp_path, spec):
    spec["branch"] = ["slash"]
    spec["layers"][0]["roblox"]["class"] = {"x": 1}
    f = tmp_path / "m.json"
    f.write_text(json.dumps(spec))
    r = run_cli(tmp_path, str(f), "--json")
    assert r.returncode == 1
    assert json.loads(r.stdout)["ok"] is False


def test_S01_duplicate_phase_name(spec):
    spec["timing"]["phases"].append({"name": "impact", "start_f": 9, "end_f": 10})
    issues = cs.check_spec(spec)
    dup = [i for i in hits(issues, "S01", "error") if i.path == "timing.phases[3].name"]
    assert len(dup) == 1


def test_S02_exactly_one_primary(spec):
    spec["layers"][1]["primary"] = True
    assert hits(cs.check_spec(spec), "S02", "error")
    for ly in spec["layers"]:
        ly["primary"] = False
    assert hits(cs.check_spec(spec), "S02", "error")


def test_patch_ids(spec):
    spec["patches"] = ["U01", "X9"]
    issues = cs.check_spec(spec)
    assert any(i.rule == "S01" and i.path.startswith("patches") for i in issues)


# ------------------------------------------------------------------- timing

def test_T01_duration_out_of_branch_range_is_warning(spec):
    spec["timing"]["total_f"] = 60  # 2.0 s slash: user-stated length must survive
    issues = cs.check_spec(spec)
    assert hits(issues, "T01", "warning")
    assert errors(issues) == []


def test_T02_impact_late(spec):
    spec["timing"]["total_f"] = 20
    phase(spec, "impact")["start_f"] = 6  # 30% of 20
    assert hits(cs.check_spec(spec), "T02", "error")
    spec["loop"] = True
    assert hits(cs.check_spec(spec), "T02") == []


def test_T02_boundary(spec):
    spec["timing"]["total_f"] = 20
    phase(spec, "impact")["start_f"] = 5  # exactly 25%
    assert hits(cs.check_spec(spec), "T02") == []
    phase(spec, "impact")["start_f"] = 6
    assert hits(cs.check_spec(spec), "T02", "error")


def test_T03_layer_past_end(spec):
    spec["layers"][0]["dur_f"] = spec["timing"]["total_f"]
    assert hits(cs.check_spec(spec), "T03", "error")


def test_L01_loop_needs_sustain():
    s = load("heal_aura_t2")
    assert s["loop"] is True
    s["timing"]["phases"] = [p for p in s["timing"]["phases"] if p["name"] != "sustain"]
    assert hits(cs.check_spec(s), "L01", "error")


def test_L01_oneshot_needs_impact(spec):
    spec["timing"]["phases"] = [p for p in spec["timing"]["phases"] if p["name"] != "impact"]
    assert hits(cs.check_spec(spec), "L01", "error")


# ------------------------------------------------------------------- budget

def test_B01_too_many_layers_for_tier():
    s = load("lightning_hitspark_t1")
    extra = copy.deepcopy(s["layers"][-1])
    extra["id"] = "extra"
    s["layers"].append(extra)
    assert len(s["layers"]) == 4
    assert hits(cs.check_spec(s), "B01", "error")


def test_B01_too_few_layers_is_warning(spec):
    spec["layers"] = spec["layers"][:5]
    spec["layers"][0]["primary"] = True
    issues = cs.check_spec(spec)
    assert hits(issues, "B01", "warning")
    assert hits(issues, "B01", "error") == []


def test_B02_emitters_and_lights():
    s = load("ice_projectile_t2")  # tier 2, 5 emitters (at the cap), no light
    assert hits(cs.check_spec(s), "B02") == []
    s["layers"].append({
        "id": "lamp", "role": "light", "primary": False, "start_f": 2, "dur_f": 4,
        "blend": "additive", "source": "roblox_native", "texture": None,
        "roblox": {"class": "PointLight", "props": {"Brightness": 2, "Range": 10}}})
    b02 = hits(cs.check_spec(s), "B02", "error")
    assert len(b02) == 1 and "light" in b02[0].message


def test_B02_emitter_count(spec):
    spec["tier"] = 1
    assert any("emitter" in i.message for i in hits(cs.check_spec(spec), "B02", "error"))


def test_B03_alive_estimate_oneshot(spec):
    layer(spec, role="core")["roblox"]["emit_count"] = 200
    assert hits(cs.check_spec(spec), "B03", "error")


def test_R07_oneshot_effective_fps(spec):
    ly = layer(spec, source="blender_flipbook")
    props = ly["roblox"]["props"]
    ly["texture"]["frames"] = 12
    props["Lifetime"] = [0.1, 0.2]
    found = hits(cs.check_spec(spec), "R07", "error")
    assert found and found[0].path.endswith("texture.frames")
    ly["texture"]["frames"] = 6
    props["Lifetime"] = [0.2, 0.3]
    assert hits(cs.check_spec(spec), "R07") == []
    ly["texture"]["mode"] = "Loop"  # Loop uses FlipbookFramerate (R05), not R07
    ly["texture"]["frames"] = 12
    props["Lifetime"] = [0.1, 0.2]
    assert hits(cs.check_spec(spec), "R07") == []


def test_B03_loop_ignores_emit_count():
    s = load("heal_aura_t2")
    before = cs.estimate_alive(s)
    layer(s, role="secondary")["roblox"]["emit_count"] = 500
    assert cs.estimate_alive(s) == before
    assert hits(cs.check_spec(s), "B03") == []


def test_B03_alive_estimate_loop():
    s = load("heal_aura_t2")
    expected = sum(
        ly["roblox"]["props"]["Rate"] * ly["roblox"]["props"]["Lifetime"][1]
        for ly in s["layers"] if ly["roblox"]["class"] == "ParticleEmitter")
    assert cs.estimate_alive(s) == pytest.approx(expected)
    assert hits(cs.check_spec(s), "B03") == []
    layer(s, role="secondary")["roblox"]["props"]["Rate"] = 100
    assert hits(cs.check_spec(s), "B03", "error")


# ------------------------------------------------------------------- roblox

def test_R01_keypoints(spec):
    props = layer(spec, role="core")["roblox"]["props"]
    props["Size"] = [[i / 20, 1] for i in range(21)]
    assert hits(cs.check_spec(spec), "R01", "error")
    for bad in ([[0.1, 1], [1, 0]], [[0, 1], [0.9, 0]], [[0, 1], [0.6, 1], [0.5, 0], [1, 0]]):
        props["Size"] = bad
        assert hits(cs.check_spec(spec), "R01", "error"), bad
    props["Size"] = [[0, 1], [1, 0]]
    assert hits(cs.check_spec(spec), "R01") == []


def test_R01_color_sequence(spec):
    props = layer(spec, role="body")["roblox"]["props"]
    props["Color"] = [[0, "#FFC23A"], [0.8, "#FF6A13"]]
    assert hits(cs.check_spec(spec), "R01", "error")


def test_R02_lifetime_cap(spec):
    layer(spec, role="smoke")["roblox"]["props"]["Lifetime"] = [0.5, 21]
    assert hits(cs.check_spec(spec), "R02", "error")


def test_R03_rate(spec):
    smoke = layer(spec, role="smoke")["roblox"]["props"]
    smoke["Rate"] = 500
    assert hits(cs.check_spec(spec), "R03", "error")


def test_R03_mobile_aggregate_warning(spec):
    layer(spec, role="smoke")["roblox"]["props"]["Rate"] = 150
    assert "mobile" in spec["budget"]["devices"]
    issues = cs.check_spec(spec)
    assert hits(issues, "R03", "warning")
    assert hits(issues, "R03", "error") == []
    spec["budget"]["devices"] = ["desktop"]
    assert hits(cs.check_spec(spec), "R03") == []


@pytest.mark.parametrize("size_px, grid, frames", [
    (1536, "4x4", 12),   # over the 1024 cap
    (1000, "8x8", 40),   # not a power of two
    (1022, "4x4", 12),   # not a multiple of the grid
    (1024, "4x4", 20),   # more frames than cells
])
def test_R04_texture(spec, size_px, grid, frames):
    tex = layer(spec, source="blender_flipbook")["texture"]
    tex.update(size_px=size_px, grid=grid, frames=frames)
    assert hits(cs.check_spec(spec), "R04", "error")


def test_R05_flipbook_fps(spec):
    layer(spec, source="blender_flipbook")["roblox"]["props"]["FlipbookFramerate"] = [24, 40]
    assert hits(cs.check_spec(spec), "R05", "error")


def test_R06_blend_light_emission(spec):
    ly = layer(spec, role="core")
    assert ly["blend"] == "additive"
    ly["roblox"]["props"]["LightEmission"] = 0
    assert hits(cs.check_spec(spec), "R06", "error")


def test_P01_popping(spec):
    layer(spec, role="smoke")["roblox"]["props"]["Transparency"] = [[0, 1], [0.1, 0.3], [1, 0.4]]
    assert hits(cs.check_spec(spec), "P01", "error")


def test_V01_white_body(spec):
    layer(spec, role="body")["roblox"]["props"]["Color"] = [[0, "#FFFFFF"], [1, "#B3200A"]]
    assert hits(cs.check_spec(spec), "V01", "warning")


# -------------------------------------------------------------- build scope

def test_not_buildable(spec):
    spec["tier"] = 5
    ok, reason = cs.is_buildable(spec)
    assert ok is False and "tier" in reason
    s = load("ice_projectile_t2")
    s["branch"] = "summon"
    ok, reason = cs.is_buildable(s)
    assert ok is False and "branch" in reason


def test_not_buildable_when_spec_has_errors(spec):
    spec["branch"] = "slash"
    del spec["layers"]
    ok, reason = cs.is_buildable(spec)
    assert ok is False and "error" in reason


# ---------------------------------------------------------------------- CLI

def run_cli(cwd, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / "check_spec.py"), *args],
                          capture_output=True, text=True, cwd=cwd)


def test_cli_exit_codes(tmp_path, spec):
    good = tmp_path / "good.json"
    good.write_text(json.dumps(spec))
    assert run_cli(tmp_path, str(good)).returncode == 0

    del spec["layers"]
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(spec))
    r = run_cli(tmp_path, str(bad))
    assert r.returncode == 1 and "S01" in r.stdout

    junk = tmp_path / "junk.json"
    junk.write_text("not json {")
    assert run_cli(tmp_path, str(junk)).returncode == 2
    assert run_cli(tmp_path, str(tmp_path / "missing.json")).returncode == 2

    r = run_cli(tmp_path, str(good), "--json")
    out = json.loads(r.stdout)
    assert set(out) == {"ok", "buildable", "buildable_reason", "issues"}
    assert out["ok"] is True and out["buildable"] is True and out["issues"] == []

    out = json.loads(run_cli(tmp_path, str(bad), "--json").stdout)
    assert out["ok"] is False and out["issues"][0].keys() == {"rule", "level", "path", "message"}


# --------------------------------------------------------------------- fuzz

def _paths(node, prefix=()):
    yield prefix
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _paths(v, prefix + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _paths(v, prefix + (i,))


@pytest.mark.parametrize("name", EXAMPLE_NAMES)
def test_fuzz_every_node_never_raises(name):
    base = load(name)
    replacements = ([], {}, [[1]], None, {"a": []})
    for path in _paths(base):
        if not path:
            continue
        for rep in replacements:
            s = copy.deepcopy(base)
            _set(s, list(path), copy.deepcopy(rep))
            try:
                cs.check_spec(s)
                cs.is_buildable(s)
            except Exception as e:  # noqa: BLE001
                raise AssertionError(f"crash at {path} = {rep!r}: {e!r}") from e


# ------------------------------------------------- screen fx, camera shots, events

def _cam_layer(cls, start, dur, props, **extra):
    layer = {"id": f"cam_{start}_{dur}_{len(props)}", "role": "camera", "primary": False,
             "start_f": start, "dur_f": dur, "blend": "additive", "source": "roblox_native",
             "texture": None, "roblox": {"class": cls, "props": props}}
    layer.update(extra)
    return layer


def _rules(spec):
    return {(i.rule, i.level) for i in cs.check_spec(spec)}


def test_cinematic_example_is_clean_and_buildable():
    s = load("ice_nova_ultimate_t4")
    assert cs.check_spec(s) == []
    assert cs.is_buildable(s)[0] is True
    visual = [ly for ly in s["layers"] if ly["roblox"]["class"] not in rules.CAMERA_CLASSES]
    assert len(s["layers"]) > rules.TIERS[4]["layers"][1] >= len(visual)  # camera layers cost no slot


def test_screen_fx_rules():
    s = load("ice_nova_ultimate_t4")
    s["layers"].append(_cam_layer("ScreenFx", 30, 2, {"Kind": "wobble"}))
    assert ("C01", "error") in _rules(s)
    s = load("ice_nova_ultimate_t4")
    s["layers"].append(_cam_layer("ScreenFx", 40, 9, {"Kind": "impact_frame"}))
    assert ("C01", "error") in _rules(s)  # longer than 4 frames
    s = load("ice_nova_ultimate_t4")
    s["layers"].append(_cam_layer("ScreenFx", 40, 6, {"Kind": "fov_punch", "FovDelta": 90}))
    assert ("C01", "error") in _rules(s)
    s = load("fire_slash_t3")  # tier 3: no screen effects
    s["layers"].append(_cam_layer("ScreenFx", 4, 2, {"Kind": "impact_frame"}))
    assert ("C01", "error") in _rules(s)


def test_flash_frequency_limit():
    s = load("ice_nova_ultimate_t4")
    for start in (24, 30, 36):  # with the impact frame at f20: four flashes inside one second
        s["layers"].append(_cam_layer("ScreenFx", start, 2, {"Kind": "flash", "Intensity": 0.5 + start / 100}))
    assert ("C02", "error") in _rules(s)
    s = load("ice_nova_ultimate_t4")
    s["layers"].append(_cam_layer("ScreenFx", 60, 3, {"Kind": "flash"}))  # two flashes, 40 f apart
    assert ("C02", "error") not in _rules(s)


def test_camera_shot_rules():
    s = load("ice_nova_ultimate_t4")
    s["layers"].append(_cam_layer("CameraShot", 10, 20, {"From": [0, 5, 10], "LookAt": [0, 0, 0]}))
    assert ("C03", "error") in _rules(s)  # overlaps the existing shots
    s = load("ice_nova_ultimate_t4")
    s["layers"].append(_cam_layer("CameraShot", 40, 10, {"From": [0, 5, 10]}))
    assert ("C03", "error") in _rules(s)  # LookAt missing
    s = load("ice_nova_ultimate_t4")
    s["layers"].append(_cam_layer("CameraShot", 40, 10, {"From": [0, 5, 10], "LookAt": [0, 0, 0], "Fov": 500}))
    assert ("C03", "error") in _rules(s)


def test_event_rules():
    s = load("fire_slash_t3")  # events are allowed at every tier
    s["events"] = [{"name": "hit", "kind": "hit", "f": 4, "note": "apply damage"}]
    assert cs.check_spec(s) == []
    for bad in ({"name": "Hit!", "kind": "hit", "f": 4}, {"name": "hit", "kind": "boom", "f": 4},
                {"name": "hit", "kind": "hit", "f": 9999}, {"name": "hit", "kind": "hit", "f": 4, "damage": 50}):
        s["events"] = [bad]
        assert ("E01", "error") in _rules(s), bad
    s["events"] = [{"name": "hit", "kind": "hit", "f": 4}, {"name": "hit", "kind": "anim", "f": 6}]
    assert ("E01", "error") in _rules(s)  # duplicate name


# --------------------------------------------------------------- ScreenFx overlay

def _ids(s):
    return {i.rule for i in cs.check_spec(s)}


def _overlay(s):
    return next(ly for ly in s["layers"] if ly["roblox"]["props"].get("Kind") == "overlay")


def test_overlay_needs_an_alpha_texture():
    s = load("ice_nova_ultimate_t4")
    _overlay(s)["texture"]["bg"] = "black"
    assert "C01" in _ids(s)
    s = load("ice_nova_ultimate_t4")
    _overlay(s)["texture"] = None
    assert "C01" in _ids(s)


def test_overlay_props_are_bounded():
    s = load("ice_nova_ultimate_t4")
    _overlay(s)["roblox"]["props"]["Transparency"] = 1
    assert "C01" in _ids(s)
    s = load("ice_nova_ultimate_t4")
    _overlay(s)["roblox"]["props"]["Fps"] = 60
    assert "C01" in _ids(s)


def test_other_screen_fx_take_no_texture():
    s = load("ice_nova_ultimate_t4")
    fx = next(ly for ly in s["layers"] if ly["roblox"]["props"].get("Kind") == "flash"
              or ly["roblox"]["props"].get("Kind") == "impact_frame")
    fx["texture"] = dict(_overlay(s)["texture"])
    assert "C01" in _ids(s)


def test_short_overlays_count_as_flashes_but_same_frame_is_one():
    s = load("ice_nova_ultimate_t4")
    assert "C02" not in _ids(s)                 # overlay starts with the impact frame: one flash
    base = _overlay(s)
    import copy
    for n, start in enumerate((30, 36, 42)):
        extra = copy.deepcopy(base)
        extra["id"], extra["start_f"], extra["dur_f"] = f"pop_{n}", start, 2
        s["layers"].append(extra)
    assert "C02" in _ids(s)


# ------------------------------------------------------------------ texture.base

def _bolt(s):
    return next(ly for ly in s["layers"] if ly["id"] == "bolt")


def test_cel_finish_needs_a_blender_base():
    s = load("lightning_strike_t3")
    del _bolt(s)["texture"]["base"]
    assert "S01" in _ids(s)
    s = load("lightning_strike_t3")
    _bolt(s)["texture"]["base"] = "hitspark"          # not a Blender recipe
    assert "S01" in _ids(s)


def test_base_is_only_for_finishing_recipes():
    s = load("lightning_strike_t3")
    ring = next(ly for ly in s["layers"] if ly["id"] == "ring")
    ring["texture"]["base"] = "ring_toon"             # a Blender layer has no base
    assert "S01" in _ids(s)
    s = load("heal_aura_t2")                          # glow_grade without base still passes
    assert "S01" not in _ids(s)


def _layer(s, layer_id):
    return next(ly for ly in s["layers"] if ly["id"] == layer_id)


def test_V02_white_secondary_below_tier_4():
    s = load("lightning_strike_t3")
    _layer(s, "sparks")["roblox"]["props"]["Color"][0][1] = "#FFFFFF"
    assert "V02" in _ids(s)


def test_V02_spares_the_primary_a_flash_and_tier_4():
    s = load("lightning_strike_t3")
    assert _layer(s, "bolt")["primary"] is True
    assert "V02" not in _ids(s)                      # the primary bolt is pure white
    flash = _layer(s, "sparks")
    flash["roblox"]["props"]["Color"][0][1] = "#FFFFFF"
    flash["roblox"]["props"]["Lifetime"] = [0.08, 0.1]
    assert "V02" not in _ids(s)                      # a 3-frame flash may be white
    s = load("ice_nova_ultimate_t4")
    assert any(k[1] == "#FFFFFF" for ly in s["layers"] if not ly.get("primary")
               for k in ly["roblox"].get("props", {}).get("Color", []) if isinstance(k, list))
    assert "V02" not in _ids(s)                      # an ultimate may use white widely


def _mesh(s):
    ly = s["layers"][1]
    ly["source"] = "blender_mesh"
    ly["mesh"] = {"recipe": "slash_arc"}
    ly["texture"] = None
    ly["roblox"] = {"class": "MeshPart", "props": {"Transparency": 0.2},
                    "motion": {"scale_from": 0.6, "scale_to": 1.3, "spin_deg": 120,
                               "fade_out": 0.5, "ease": "out_quint"}}
    return ly


def test_mesh_layer_is_valid():
    s = load("fire_slash_t3")
    _mesh(s)
    assert "S01" not in _ids(s)


@pytest.mark.parametrize("change", [
    lambda ly: ly.update(mesh={"recipe": "teapot"}),
    lambda ly: ly.pop("mesh"),
    lambda ly: ly["roblox"].update({"class": "ParticleEmitter"}),
    lambda ly: ly["roblox"]["motion"].update(scale_to=-1),
    lambda ly: ly["roblox"]["motion"].update(wobble=1),
    lambda ly: ly["roblox"]["motion"].update(ease="bounce"),
    lambda ly: ly.update(texture={"file": "a_4x4.png", "grid": "4x4", "frames": 16, "size_px": 1024,
                                  "bg": "black", "mode": "OneShot"}),
])
def test_mesh_layer_errors(change):
    s = load("fire_slash_t3")
    change(_mesh(s))
    assert "S01" in _ids(s)


def test_mesh_recipes_match_the_blender_module():
    src = (ROOT / "plugins/rgvfx/skills/vfx-build/recipes/blender/rgvfx_mesh.py").read_text()
    block = src[src.index("MESHES = {"):src.index("}", src.index("MESHES = {"))]
    import re
    assert set(re.findall(r'"(\w+)":', block)) == rules.MESH_RECIPES
