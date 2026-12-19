#!/usr/bin/env python3
"""RGVFX spec checker: stage-5 self-check of vfx-enhance and build gate of vfx-build.

CLI:  python check_spec.py SPEC.json [--json]
      exit 0 = no errors, 1 = errors, 2 = unreadable file / invalid JSON
API:  check_spec(spec) -> list[Issue]; is_buildable(spec) -> (bool, reason)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rgvfx_rules as R  # noqa: E402

REQUIRED = ("rgvfx_spec", "id", "purpose", "branch", "role", "element", "style", "tier",
            "loop", "locked_terms", "timing", "palette", "hitbox", "camera", "layers",
            "budget", "patches", "assumptions", "acceptance")
LAYER_REQUIRED = ("id", "role", "primary", "start_f", "dur_f", "blend", "source",
                  "texture", "roblox")
TEXTURE_REQUIRED = ("file", "grid", "frames", "size_px", "bg", "mode")
TEXTURE_SOURCES = ("blender_flipbook", "ae_flipbook", "ae_texture")
EMITTER_CLASSES = ("ParticleEmitter", "Beam", "Trail")
# Sequence-typed properties per class: "n" = NumberSequence, "c" = ColorSequence.
SEQ_PROPS = {
    "ParticleEmitter": {"Size": "n", "Transparency": "n", "Squash": "n", "Color": "c"},
    "Beam": {"Transparency": "n", "Color": "c"},
    "Trail": {"Transparency": "n", "WidthScale": "n", "Color": "c"},
}


@dataclass
class Issue:
    rule: str
    level: Literal["error", "warning"]
    path: str
    message: str


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _in(v, allowed) -> bool:
    """Hash-safe membership: lists/dicts/None are simply not members."""
    return isinstance(v, (str, int, float)) and not isinstance(v, bool) and v in allowed


def _hi(v):
    """Upper bound of a number or [min, max] range, else None."""
    if _num(v):
        return v
    if isinstance(v, list) and v and all(_num(x) for x in v):
        return max(v)
    return None


class _Ctx:
    def __init__(self):
        self.issues: list[Issue] = []

    def add(self, rule, level, path, message):
        self.issues.append(Issue(rule, level, path, message))

    def err(self, rule, path, message):
        self.add(rule, "error", path, message)

    def warn(self, rule, path, message):
        self.add(rule, "warning", path, message)


# ----------------------------------------------------------------- schema (S01)

def _enum(c, path, value, allowed, label=None):
    if not _in(value, allowed):
        c.err("S01", path, f"{label or path} must be one of {sorted(allowed)}, got {value!r}")


def _hex(c, path, value, nullable=False):
    if nullable and value is None:
        return
    if not (isinstance(value, str) and re.match(R.HEX_RE, value)):
        c.err("S01", path, f"{path} must be a '#RRGGBB' hex string, got {value!r}")


def _schema(c: _Ctx, s: dict):
    for key in REQUIRED:
        if key not in s:
            c.err("S01", key, f"missing required field '{key}'")
    if "rgvfx_spec" in s and s["rgvfx_spec"] != 1:
        c.err("S01", "rgvfx_spec", "rgvfx_spec must be 1")
    if "id" in s and not (isinstance(s["id"], str) and re.match(R.ID_RE, s["id"])):
        c.err("S01", "id", f"id must match {R.ID_RE}")
    if "purpose" in s and not (isinstance(s["purpose"], str) and s["purpose"].strip()):
        c.err("S01", "purpose", "purpose must be a non-empty string")
    for key, allowed in (("branch", R.BRANCHES), ("role", R.ROLES),
                         ("element", R.ELEMENTS), ("style", R.STYLES), ("tier", R.TIERS)):
        if key in s and (not _in(s[key], allowed) or (key == "tier" and not _int(s[key]))):
            c.err("S01", key, f"{key} must be one of {sorted(allowed, key=str)}, got {s[key]!r}")
    if "loop" in s and not isinstance(s["loop"], bool):
        c.err("S01", "loop", "loop must be true or false")
    for key in ("locked_terms", "acceptance"):
        if key in s and not (isinstance(s[key], list) and all(isinstance(x, str) for x in s[key])):
            c.err("S01", key, f"{key} must be a list of strings")
    _schema_timing(c, s.get("timing"), "timing" in s)
    _schema_small(c, s)
    _schema_layers(c, s.get("layers"), "layers" in s)
    for i, pid in enumerate(s.get("patches", []) if isinstance(s.get("patches"), list) else []):
        if not (isinstance(pid, str) and re.match(R.PATCH_ID_RE, pid)):
            c.err("S01", f"patches[{i}]", f"patch id {pid!r} must match {R.PATCH_ID_RE}")
    if "patches" in s and not isinstance(s["patches"], list):
        c.err("S01", "patches", "patches must be a list of ids")
    a = s.get("assumptions")
    if "assumptions" in s and not isinstance(a, list):
        c.err("S01", "assumptions", "assumptions must be a list")
    for i, item in enumerate(a if isinstance(a, list) else []):
        if not (isinstance(item, dict) and all(k in item for k in ("field", "value", "reason"))):
            c.err("S01", f"assumptions[{i}]", "assumption needs field, value, reason")


def _schema_timing(c, t, present):
    if not present:
        return
    if not isinstance(t, dict):
        return c.err("S01", "timing", "timing must be an object")
    if t.get("fps") != R.FPS:
        c.err("S01", "timing.fps", f"timing.fps must be {R.FPS} (authoring rate)")
    if not (_int(t.get("total_f")) and t["total_f"] > 0):
        c.err("S01", "timing.total_f", "timing.total_f must be a positive integer")
    phases = t.get("phases")
    if not (isinstance(phases, list) and phases):
        return c.err("S01", "timing.phases", "timing.phases must be a non-empty list")
    seen_phases = set()
    for i, p in enumerate(phases):
        path = f"timing.phases[{i}]"
        if not isinstance(p, dict):
            c.err("S01", path, "phase must be an object")
            continue
        _enum(c, path + ".name", p.get("name"), R.PHASES)
        if _in(p.get("name"), R.PHASES):
            if p["name"] in seen_phases:
                c.err("S01", path + ".name", f"duplicate phase name {p['name']!r}")
            seen_phases.add(p["name"])
        if not (_int(p.get("start_f")) and _int(p.get("end_f"))
                and 0 <= p["start_f"] < p["end_f"]):
            c.err("S01", path, "phase needs integer start_f < end_f, both >= 0")


def _schema_small(c, s):
    pal = s.get("palette")
    if "palette" in s:
        if not isinstance(pal, dict):
            c.err("S01", "palette", "palette must be an object")
        else:
            for k in ("core", "mid", "edge"):
                _hex(c, f"palette.{k}", pal.get(k))
            if "smoke" not in pal:
                c.err("S01", "palette.smoke", "palette.smoke is required (hex or null)")
            else:
                _hex(c, "palette.smoke", pal["smoke"], nullable=True)
    hb = s.get("hitbox")
    if "hitbox" in s:
        if not isinstance(hb, dict):
            c.err("S01", "hitbox", "hitbox must be an object")
        else:
            if not (isinstance(hb.get("shape"), str) and hb["shape"]):
                c.err("S01", "hitbox.shape", "hitbox.shape must be a non-empty string")
            sz = hb.get("size_studs")
            vals = sz if isinstance(sz, list) else [sz]
            if not (1 <= len(vals) <= 3 and all(_num(v) and v > 0 for v in vals)):
                c.err("S01", "hitbox.size_studs", "size_studs must be a positive number or 1-3 positive numbers")
    cam = s.get("camera")
    if "camera" in s:
        if not isinstance(cam, dict):
            c.err("S01", "camera", "camera must be an object")
        else:
            if not (isinstance(cam.get("distance"), str) and cam["distance"]):
                c.err("S01", "camera.distance", "camera.distance must be a non-empty string")
            _enum(c, "camera.shake", cam.get("shake"), R.SHAKES)
    b = s.get("budget")
    if "budget" in s:
        if not isinstance(b, dict):
            c.err("S01", "budget", "budget must be an object")
        else:
            d = b.get("devices")
            if not (isinstance(d, list) and d and all(_in(x, R.DEVICES) for x in d)):
                c.err("S01", "budget.devices", f"budget.devices must be a non-empty list from {sorted(R.DEVICES)}")
            for k in ("max_emitters", "max_alive"):
                if not (_int(b.get(k)) and b[k] >= 0):
                    c.err("S01", f"budget.{k}", f"budget.{k} must be a non-negative integer")


def _schema_layers(c, layers, present):
    if not present:
        return
    if not (isinstance(layers, list) and layers):
        return c.err("S01", "layers", "layers must be a non-empty list")
    seen = set()
    for i, ly in enumerate(layers):
        p = f"layers[{i}]"
        if not isinstance(ly, dict):
            c.err("S01", p, "layer must be an object")
            continue
        for k in LAYER_REQUIRED:
            if k not in ly:
                c.err("S01", f"{p}.{k}", f"layer missing required field '{k}'")
        lid = ly.get("id")
        if "id" in ly:
            if not (isinstance(lid, str) and lid):
                c.err("S01", f"{p}.id", "layer id must be a non-empty string")
            elif lid in seen:
                c.err("S01", f"{p}.id", f"duplicate layer id {lid!r}")
            else:
                seen.add(lid)
        if "role" in ly:
            _enum(c, f"{p}.role", ly["role"], R.LAYER_ROLES)
        if "blend" in ly:
            _enum(c, f"{p}.blend", ly["blend"], R.BLENDS)
        if "source" in ly:
            _enum(c, f"{p}.source", ly["source"], R.SOURCES)
        if "primary" in ly and not isinstance(ly["primary"], bool):
            c.err("S01", f"{p}.primary", "primary must be true or false")
        if "start_f" in ly and not (_int(ly["start_f"]) and ly["start_f"] >= 0):
            c.err("S01", f"{p}.start_f", "start_f must be an integer >= 0")
        if "dur_f" in ly and not (_int(ly["dur_f"]) and ly["dur_f"] >= 1):
            c.err("S01", f"{p}.dur_f", "dur_f must be an integer >= 1")
        _schema_texture(c, ly, p)
        rb = ly.get("roblox")
        if "roblox" in ly:
            if not isinstance(rb, dict):
                c.err("S01", f"{p}.roblox", "roblox must be an object")
            else:
                _enum(c, f"{p}.roblox.class", rb.get("class"), R.ROBLOX_CLASSES)
                if not isinstance(rb.get("props"), dict):
                    c.err("S01", f"{p}.roblox.props", "roblox.props must be an object")
                if "emit_count" in rb and not (_int(rb["emit_count"]) and rb["emit_count"] >= 0):
                    c.err("S01", f"{p}.roblox.emit_count", "emit_count must be an integer >= 0")
                _schema_mesh(c, ly, rb, p)
                if "at" in rb:
                    _enum(c, f"{p}.roblox.at", rb["at"], R.LAYER_AT)
                    shaped = isinstance(rb.get("props"), dict) and "Shape" in rb["props"]
                    if not _in(rb.get("class"), R.LAYER_AT_CLASSES) or shaped:
                        c.err("S01", f"{p}.roblox.at", "roblox.at is only for an unshaped "
                                                       "ParticleEmitter or a PointLight")


def _schema_mesh(c, ly, rb, p):
    cls, src = rb.get("class"), ly.get("source")
    if src == "blender_mesh":
        if cls != "MeshPart":
            c.err("S01", f"{p}.roblox.class", "source 'blender_mesh' needs roblox.class 'MeshPart'")
        mesh = ly.get("mesh")
        if not (isinstance(mesh, dict) and _in(mesh.get("recipe"), R.MESH_RECIPES)):
            c.err("S01", f"{p}.mesh.recipe",
                  f"source 'blender_mesh' needs mesh.recipe in {sorted(R.MESH_RECIPES)}")
        elif "params" in mesh and not isinstance(mesh["params"], dict):
            c.err("S01", f"{p}.mesh.params", "mesh.params must be an object")
    elif "mesh" in ly:
        c.err("S01", f"{p}.mesh", "mesh is only for source 'blender_mesh'")
    if "motion" in rb:
        motion = rb["motion"]
        if cls != "MeshPart":
            c.err("S01", f"{p}.roblox.motion", "roblox.motion is only for a MeshPart")
        elif not isinstance(motion, dict):
            c.err("S01", f"{p}.roblox.motion", "roblox.motion must be an object")
        else:
            for k, v in motion.items():
                if k == "ease":
                    _enum(c, f"{p}.roblox.motion.ease", v, R.MESH_EASES)
                elif k not in R.MESH_MOTION:
                    c.err("S01", f"{p}.roblox.motion.{k}",
                          f"unknown motion key; known: {sorted(R.MESH_MOTION) + ['ease']}")
                elif not (_num(v) and R.MESH_MOTION[k][0] <= v <= R.MESH_MOTION[k][1]):
                    lo, hi = R.MESH_MOTION[k]
                    c.err("S01", f"{p}.roblox.motion.{k}", f"{k} must be a number in {lo:g}..{hi:g}")
    tex = ly.get("texture")
    if cls == "MeshPart" and isinstance(tex, dict) and tex.get("grid") not in (None, "1x1"):
        c.err("S01", f"{p}.texture.grid", "a MeshPart texture is one image: grid '1x1'")
    if src == "blender_mesh" and isinstance(tex, dict) and tex.get("recipe") is not None \
            and not _in(tex.get("recipe"), R.BLENDER_RECIPES):
        c.err("S01", f"{p}.texture.recipe", "a mesh texture's recipe must be a Blender recipe")


def _schema_texture(c, ly, p):
    if "texture" not in ly:
        return
    tex, src = ly["texture"], ly.get("source")
    if tex is None:
        if src in TEXTURE_SOURCES:
            c.err("S01", f"{p}.texture", f"source {src!r} requires a texture object")
        return
    if not isinstance(tex, dict):
        return c.err("S01", f"{p}.texture", "texture must be an object or null")
    for k in TEXTURE_REQUIRED:
        if k not in tex:
            c.err("S01", f"{p}.texture.{k}", f"texture missing required field '{k}'")
    if "file" in tex and not (isinstance(tex["file"], str) and tex["file"]):
        c.err("S01", f"{p}.texture.file", "texture.file must be a non-empty string")
    if "grid" in tex:
        _enum(c, f"{p}.texture.grid", tex["grid"], R.ROBLOX["grids"])
    if "bg" in tex:
        _enum(c, f"{p}.texture.bg", tex["bg"], R.TEXTURE_BGS)
    if "mode" in tex:
        _enum(c, f"{p}.texture.mode", tex["mode"], R.FLIPBOOK_MODES)
    for k in ("frames", "size_px"):
        if k in tex and not (_int(tex[k]) and tex[k] >= 1):
            c.err("S01", f"{p}.texture.{k}", f"texture.{k} must be a positive integer")
    if _in(src, R.RECIPES_BY_SOURCE):
        allowed = R.RECIPES_BY_SOURCE[src]
        if not _in(tex.get("recipe"), allowed):
            c.err("S01", f"{p}.texture.recipe",
                  f"source {src!r} requires texture.recipe in {sorted(allowed)}, got {tex.get('recipe')!r}")
        base, recipe = tex.get("base"), tex.get("recipe")
        finishing = src in ("ae_flipbook", "ae_texture") and _in(recipe, R.AE_FINISH_RECIPES)
        if base is not None and not finishing:
            c.err("S01", f"{p}.texture.base",
                  f"texture.base is only for the After Effects recipes {sorted(R.AE_FINISH_RECIPES)}")
        elif base is not None and not _in(base, R.BLENDER_RECIPES):
            c.err("S01", f"{p}.texture.base", f"texture.base must be a Blender recipe, got {base!r}")
        elif base is None and finishing and _in(recipe, R.AE_BASE_REQUIRED):
            c.err("S01", f"{p}.texture.base",
                  f"recipe {recipe!r} finishes a Blender render: name the Blender recipe in texture.base")


# -------------------------------------------------------------- safe accessors

def _layers(s):
    ls = s.get("layers")
    return [(i, ly) for i, ly in enumerate(ls) if isinstance(ly, dict)] if isinstance(ls, list) else []


def _cls(ly):
    rb = ly.get("roblox")
    return rb.get("class") if isinstance(rb, dict) else None


def _props(ly):
    rb = ly.get("roblox")
    p = rb.get("props") if isinstance(rb, dict) else None
    return p if isinstance(p, dict) else {}


def _total_f(s):
    t = s.get("timing")
    v = t.get("total_f") if isinstance(t, dict) else None
    return v if _int(v) and v > 0 else None


def _phases(s):
    t = s.get("timing")
    ps = t.get("phases") if isinstance(t, dict) else None
    return [p for p in ps if isinstance(p, dict)] if isinstance(ps, list) else []


def _tier(s):
    t = s.get("tier")
    return t if _int(t) and _in(t, R.TIERS) else None


# ------------------------------------------------------------------ semantics

def _timing(c, s):
    total = _total_f(s)
    if total is None:
        return
    phases = _phases(s)
    br = s.get("branch")
    if _in(br, R.BRANCHES):
        lo, hi = R.BRANCHES[br]["duration_s"]
        secs = total / R.FPS
        if secs < lo - 1e-9 or secs > hi + 1e-9:
            c.warn("T01", "timing.total_f",
                   f"{secs:.2f}s is outside the typical {lo}-{hi}s for branch '{br}' "
                   "(kept: an explicit user value overrides the branch default)")
    names = {p["name"]: p for p in phases if _in(p.get("name"), R.PHASES)}
    loop = s.get("loop")
    if loop is False:
        imp = names.get("impact")
        if imp is None:
            c.err("L01", "timing.phases", "one-shot effect needs an 'impact' phase")
        elif _int(imp.get("start_f")) and imp["start_f"] > R.IMPACT_MAX_FRACTION * total:
            c.err("T02", "timing.phases", f"impact starts at f{imp['start_f']}, later than "
                  f"{int(R.IMPACT_MAX_FRACTION * 100)}% of total_f ({R.IMPACT_MAX_FRACTION * total:g})")
    elif loop is True and "sustain" not in names:
        c.err("L01", "timing.phases", "looping effect needs a 'sustain' phase")
    for i, p in enumerate(phases):
        if _int(p.get("end_f")) and p["end_f"] > total:
            c.err("T03", f"timing.phases[{i}]", f"phase ends at f{p['end_f']} past total_f {total}")
    for i, ly in _layers(s):
        if _int(ly.get("start_f")) and _int(ly.get("dur_f")) and ly["start_f"] + ly["dur_f"] > total:
            c.err("T03", f"layers[{i}]", f"layer ends at f{ly['start_f'] + ly['dur_f']} past total_f {total}")


def estimate_alive(s: dict) -> float:
    """Worst-case particles alive: emit_count + Rate x lifetime over all ParticleEmitter layers."""
    total = 0.0
    for _, ly in _layers(s):
        if _cls(ly) != "ParticleEmitter":
            continue
        rb, props = ly["roblox"], _props(ly)
        ec = rb.get("emit_count")
        if s.get("loop") is not True:  # loops count Rate x Lifetime only
            total += ec if _int(ec) else 0
        rate, life = props.get("Rate"), _hi(props.get("Lifetime"))
        if _num(rate) and rate > 0 and life is not None:
            if s.get("loop") is not True and _int(ly.get("dur_f")):
                life = min(life, ly["dur_f"] / R.FPS)
            total += rate * life
    return total


def _budget(c, s):
    tier = _tier(s)
    ls = _layers(s)
    if tier is None:
        return
    t = R.TIERS[tier]
    cams = sum(1 for _, ly in ls if _in(_cls(ly), R.CAMERA_CLASSES))
    if cams > R.MAX_CAMERA_LAYERS:
        c.err("B01", "layers", f"{cams} camera layers exceeds the maximum of {R.MAX_CAMERA_LAYERS}")
    n = len(ls) - cams  # camera layers have no visible instance and cost no layer slot
    lo, hi = t["layers"]
    if n > hi:
        c.err("B01", "layers", f"{n} layers exceeds the tier {tier} maximum of {hi}")
    elif n < lo:
        c.warn("B01", "layers", f"{n} layers is below the tier {tier} minimum of {lo}")
    emitters = sum(1 for _, ly in ls if _cls(ly) in EMITTER_CLASSES)
    lights = sum(1 for _, ly in ls if _cls(ly) == "PointLight")
    if emitters > t["max_emitters"]:
        c.err("B02", "layers", f"{emitters} emitters exceeds the tier {tier} maximum of {t['max_emitters']}")
    if lights > t["max_lights"]:
        c.err("B02", "layers", f"{lights} lights exceeds the tier {tier} maximum of {t['max_lights']}")
    alive = estimate_alive(s)
    if alive > t["max_alive"]:
        c.err("B03", "layers", f"estimated {alive:g} particles alive exceeds the tier {tier} maximum of {t['max_alive']}")


def _check_seq(c, path, val, kind):
    """Validate a Number/ColorSequence; return its points or None if malformed."""
    if kind == "n" and _num(val):
        return [[0, val], [1, val]]
    if not (isinstance(val, list) and val):
        c.err("R01", path, "sequence must be a non-empty list of keypoints")
        return None
    pts, ok = [], True
    for k in val:
        good = (isinstance(k, list) and len(k) >= 2 and _num(k[0]) and
                ((kind == "n" and _num(k[1]) and (len(k) == 2 or (len(k) == 3 and _num(k[2])))) or
                 (kind == "c" and len(k) == 2 and isinstance(k[1], str) and re.match(R.HEX_RE, k[1]))))
        if not good:
            c.err("R01", path, f"malformed keypoint {k!r}")
            ok = False
        else:
            pts.append(k)
    if not ok:
        return None
    if len(pts) > R.ROBLOX["max_keypoints"]:
        c.err("R01", path, f"{len(pts)} keypoints exceeds the limit of {R.ROBLOX['max_keypoints']}")
    times = [k[0] for k in pts]
    if times[0] != 0:
        c.err("R01", path, "first keypoint time must be 0")
    if times[-1] != 1:
        c.err("R01", path, "last keypoint time must be 1")
    if any(b <= a for a, b in zip(times, times[1:])):
        c.err("R01", path, "keypoint times must be strictly ascending")
    return pts


def _roblox(c, s):
    devices = s["budget"].get("devices") if isinstance(s.get("budget"), dict) else None
    if not isinstance(devices, list):
        devices = []
    rate_sum = 0.0
    for i, ly in _layers(s):
        cls, props, base = _cls(ly), _props(ly), f"layers[{i}].roblox.props"
        seqs = {}
        for name, kind in (SEQ_PROPS[cls] if _in(cls, SEQ_PROPS) else {}).items():
            if name in props:
                seqs[name] = _check_seq(c, f"{base}.{name}", props[name], kind)
        if cls in ("ParticleEmitter", "Trail"):
            life = _hi(props.get("Lifetime"))
            if life is not None and life > R.ROBLOX["max_lifetime"]:
                c.err("R02", f"{base}.Lifetime", f"Lifetime {life} exceeds the {R.ROBLOX['max_lifetime']}s cap")
        if cls == "ParticleEmitter":
            rate = props.get("Rate")
            if _num(rate):
                rate_sum += rate
                if rate > R.ROBLOX["max_rate_pc"]:
                    c.err("R03", f"{base}.Rate", f"Rate {rate} exceeds {R.ROBLOX['max_rate_pc']}/s")
            tr = seqs.get("Transparency")
            if "Transparency" not in props:
                c.warn("P01", f"{base}.Transparency", "no Transparency sequence; particles may pop out at end of life")
            elif tr and tr[-1][1] < 1:
                c.err("P01", f"{base}.Transparency",
                      f"Transparency ends at {tr[-1][1]}; end at 1 so particles fade instead of popping")
        fps = _hi(props.get("FlipbookFramerate"))
        if fps is not None and fps > R.ROBLOX["max_flipbook_fps"]:
            c.err("R05", f"{base}.FlipbookFramerate", f"FlipbookFramerate {fps} exceeds {R.ROBLOX['max_flipbook_fps']}")
        if cls in EMITTER_CLASSES and ly.get("blend") == "additive":
            le = props.get("LightEmission")
            if not (_num(le) and le >= 1):
                c.err("R06", f"{base}.LightEmission", f"additive layer needs LightEmission=1, got {le!r}")
        col = seqs.get("Color")
        if ly.get("role") == "body" and col and any(k[1].upper() == "#FFFFFF" for k in col):
            c.warn("V01", f"{base}.Color", "body layer uses pure white #FFFFFF; reserve peak value for the core")
        tier = _tier(s)
        flash = _hi(props.get("Lifetime")) is not None and _hi(props.get("Lifetime")) <= R.FLASH_MAX_S
        if (col and tier is not None and tier < R.WHITE_MIN_TIER and ly.get("primary") is not True
                and not flash and ly.get("role") != "body"
                and any(k[1].upper() == "#FFFFFF" for k in col)):
            c.warn("V02", f"{base}.Color",
                   f"below tier {R.WHITE_MIN_TIER} only the primary and a flash of at most "
                   f"{R.FLASH_MAX_S:g}s touch pure white; tint this layer toward its hue")
    if "mobile" in devices and rate_sum > R.ROBLOX["max_rate_mobile"]:
        c.warn("R03", "layers", f"aggregate Rate {rate_sum:g}/s exceeds the mobile guidance of {R.ROBLOX['max_rate_mobile']}/s")


def _flipbook_rate(c, s):
    """R07: OneShot flipbooks play all frames over Lifetime, so fps = frames / Lifetime.min."""
    for i, ly in _layers(s):
        tex = ly.get("texture")
        if not isinstance(tex, dict) or tex.get("mode") != "OneShot":
            continue
        frames, life = tex.get("frames"), _props(ly).get("Lifetime")
        lo = life if _num(life) else (min(life) if isinstance(life, list) and life
                                      and all(_num(x) for x in life) else None)
        if _int(frames) and frames > 1 and lo and lo > 0:
            fps = frames / lo
            if fps > R.ROBLOX["max_flipbook_fps"]:
                c.err("R07", f"layers[{i}].texture.frames",
                      f"OneShot flipbook of {frames} frames over Lifetime {lo}s plays at "
                      f"{fps:.0f} fps (> {R.ROBLOX['max_flipbook_fps']}); cut frames or lengthen Lifetime")


def _textures(c, s):
    for i, ly in _layers(s):
        tex = ly.get("texture")
        if not isinstance(tex, dict):
            continue
        p = f"layers[{i}].texture"
        size, n = tex.get("size_px"), R.ROBLOX["grids"].get(tex["grid"]) if _in(tex.get("grid"), R.ROBLOX["grids"]) else None
        if _int(size):
            if size > R.ROBLOX["max_texture_px"]:
                c.err("R04", f"{p}.size_px", f"size_px {size} exceeds {R.ROBLOX['max_texture_px']}")
            if size & (size - 1):
                c.err("R04", f"{p}.size_px", f"size_px {size} must be a power of two")
            if n and size % n:
                c.err("R04", f"{p}.size_px", f"size_px {size} is not an exact multiple of grid {tex['grid']}")
        if n and _int(tex.get("frames")) and tex["frames"] > n * n:
            c.err("R04", f"{p}.frames", f"{tex['frames']} frames do not fit grid {tex['grid']} ({n * n} cells)")


def _screen_fx(c, s):
    """C01: ScreenFx layer shape and scope. C02: full-screen flash frequency."""
    fx = R.SCREEN_FX
    flashes = []
    for i, ly in _layers(s):
        if _cls(ly) != "ScreenFx":
            continue
        p, props = f"layers[{i}]", _props(ly)
        kind = props.get("Kind")
        if not _in(kind, fx["kinds"]):
            c.err("C01", f"{p}.roblox.props.Kind", f"ScreenFx Kind must be one of {sorted(fx['kinds'])}")
            continue
        if ly.get("role") != "camera":
            c.err("C01", f"{p}.role", "a ScreenFx layer must have role 'camera'")
        if ly.get("primary") is True:
            c.err("C01", f"{p}.primary", "a ScreenFx layer cannot be the primary layer")
        tier = _tier(s)
        if tier is not None and tier < fx["min_tier"]:
            c.err("C01", f"{p}.roblox.class", f"ScreenFx needs tier {fx['min_tier']} or above (tier is {tier})")
        if s.get("loop") is True:
            c.err("C01", f"{p}.roblox.class", "ScreenFx is not allowed on a looping effect")
        dur = ly.get("dur_f")
        if kind == "impact_frame":
            if _int(dur) and dur > fx["max_impact_frame_f"]:
                c.err("C01", f"{p}.dur_f", f"an impact frame lasts at most {fx['max_impact_frame_f']} frames")
            if "Style" in props and not _in(props["Style"], fx["styles"]):
                c.err("C01", f"{p}.roblox.props.Style", f"Style must be one of {sorted(fx['styles'])}")
        if kind == "fov_punch":
            d = props.get("FovDelta")
            if not (_num(d) and d != 0 and abs(d) <= fx["max_fov_delta"]):
                c.err("C01", f"{p}.roblox.props.FovDelta",
                      f"FovDelta must be a non-zero number within +/-{fx['max_fov_delta']} degrees")
        if kind == "overlay":
            tex = ly.get("texture")
            if not isinstance(tex, dict):
                c.err("C01", f"{p}.texture", "a ScreenFx overlay needs a texture (the image it shows)")
            elif tex.get("bg") != "rgba":
                c.err("C01", f"{p}.texture.bg", "an overlay texture must have bg 'rgba'; "
                                                "a black background would cover the screen")
            tr = props.get("Transparency", 0)
            if not (_num(tr) and 0 <= tr < 1):
                c.err("C01", f"{p}.roblox.props.Transparency", "Transparency must be a number from 0 up to 1")
            fps = props.get("Fps", 15)
            if not (_num(fps) and 1 <= fps <= R.ROBLOX["max_flipbook_fps"]):
                c.err("C01", f"{p}.roblox.props.Fps", f"Fps must be 1-{R.ROBLOX['max_flipbook_fps']}")
        elif ly.get("texture") is not None:
            c.err("C01", f"{p}.texture", f"a ScreenFx {kind} takes no texture; use null")
        if kind in ("flash", "grade", "overlay") and "Color" in props:
            _hex(c, f"{p}.roblox.props.Color", props["Color"])
        short_overlay = kind == "overlay" and _int(dur) and dur <= fx["overlay_flash_max_f"]
        if (_in(kind, fx["flash_kinds"]) or short_overlay) and _int(ly.get("start_f")):
            flashes.append(ly["start_f"])
    flashes = sorted(set(flashes))      # effects that start on the same frame are one flash
    limit = fx["max_flashes_per_second"]
    for j in range(len(flashes) - limit):
        if flashes[j + limit] - flashes[j] < R.FPS:
            c.err("C02", "layers", f"more than {limit} full-screen flashes within one second "
                                   f"(frames {flashes[j]}-{flashes[j + limit]}); space them out")
            break


def _vec3(v) -> bool:
    return isinstance(v, list) and len(v) == 3 and all(_num(x) for x in v)


def _camera_shots(c, s):
    """C03: CameraShot layer shape, scope and ordering."""
    cfg, spans = R.CAMERA_SHOT, []
    for i, ly in _layers(s):
        if _cls(ly) != "CameraShot":
            continue
        p, props = f"layers[{i}]", _props(ly)
        if ly.get("role") != "camera":
            c.err("C03", f"{p}.role", "a CameraShot layer must have role 'camera'")
        if ly.get("primary") is True:
            c.err("C03", f"{p}.primary", "a CameraShot layer cannot be the primary layer")
        tier = _tier(s)
        if tier is not None and tier < cfg["min_tier"]:
            c.err("C03", f"{p}.roblox.class", f"CameraShot needs tier {cfg['min_tier']} or above (tier is {tier})")
        if s.get("loop") is True:
            c.err("C03", f"{p}.roblox.class", "CameraShot is not allowed on a looping effect")
        for key in ("From", "LookAt"):
            if not _vec3(props.get(key)):
                c.err("C03", f"{p}.roblox.props.{key}", f"{key} must be [x, y, z] in studs, relative to the effect")
        for key in ("To", "LookAtTo"):
            if key in props and not _vec3(props[key]):
                c.err("C03", f"{p}.roblox.props.{key}", f"{key} must be [x, y, z] in studs")
        if _vec3(props.get("From")) and _vec3(props.get("LookAt")) and props["From"] == props["LookAt"]:
            c.err("C03", f"{p}.roblox.props.LookAt", "LookAt must differ from From")
        lo, hi = cfg["fov"]
        for key in ("Fov", "FovTo"):
            if key in props and not (_num(props[key]) and lo <= props[key] <= hi):
                c.err("C03", f"{p}.roblox.props.{key}", f"{key} must be between {lo} and {hi} degrees")
        if "Ease" in props and not _in(props["Ease"], cfg["eases"]):
            c.err("C03", f"{p}.roblox.props.Ease", f"Ease must be one of {sorted(cfg['eases'])}")
        if _int(ly.get("start_f")) and _int(ly.get("dur_f")):
            spans.append((ly["start_f"], ly["start_f"] + ly["dur_f"], p))
    spans.sort()
    for (a0, a1, _), (b0, _b1, bp) in zip(spans, spans[1:]):
        if b0 < a1:
            c.err("C03", f"{bp}.start_f", f"camera shots overlap (a shot runs f{a0}-{a1}, the next starts at f{b0})")


def _events(c, s):
    """E01: timeline events."""
    if "events" not in s:
        return
    ev = s["events"]
    if not isinstance(ev, list):
        return c.err("E01", "events", "events must be a list")
    if len(ev) > R.MAX_EVENTS:
        c.err("E01", "events", f"at most {R.MAX_EVENTS} events")
    total, seen = _total_f(s), set()
    for i, e in enumerate(ev):
        p = f"events[{i}]"
        if not isinstance(e, dict):
            c.err("E01", p, "an event must be an object")
            continue
        name = e.get("name")
        if not (isinstance(name, str) and re.match(R.EVENT_NAME_RE, name)):
            c.err("E01", f"{p}.name", f"event name must match {R.EVENT_NAME_RE}")
        elif name in seen:
            c.err("E01", f"{p}.name", f"duplicate event name {name!r}")
        else:
            seen.add(name)
        if not _in(e.get("kind"), R.EVENT_KINDS):
            c.err("E01", f"{p}.kind", f"event kind must be one of {sorted(R.EVENT_KINDS)}")
        f = e.get("f")
        if not (_int(f) and f >= 0):
            c.err("E01", f"{p}.f", "event f must be an integer >= 0")
        elif total is not None and f > total:
            c.err("E01", f"{p}.f", f"event at f{f} is past total_f ({total})")
        if "note" in e and not isinstance(e["note"], str):
            c.err("E01", f"{p}.note", "event note must be a string")
        extra = set(e) - {"name", "kind", "f", "note"}
        if extra:
            c.err("E01", p, f"unknown event field(s): {sorted(extra)}")


def check_spec(spec: dict) -> list[Issue]:
    c = _Ctx()
    if not isinstance(spec, dict):
        c.err("S01", "", "spec must be a JSON object")
        return c.issues
    _schema(c, spec)
    ls = _layers(spec)
    if ls:
        n = sum(1 for _, ly in ls if ly.get("primary") is True)
        if n != 1:
            c.err("S02", "layers", f"exactly one layer must be primary, found {n}")
    _timing(c, spec)
    _budget(c, spec)
    _roblox(c, spec)
    _textures(c, spec)
    _flipbook_rate(c, spec)
    _screen_fx(c, spec)
    _camera_shots(c, spec)
    _events(c, spec)
    return c.issues


def is_buildable(spec: dict) -> tuple[bool, str]:
    """Whether vfx-build can construct this spec in v1; the reason says why not."""
    if not isinstance(spec, dict):
        return False, "spec is not a JSON object"
    scope, problems = R.BUILD_SCOPE, []
    br, tier = spec.get("branch"), spec.get("tier")
    if not _in(br, scope["branches"]):
        problems.append(f"branch {br!r} is outside the v1 build scope ({', '.join(sorted(scope['branches']))})")
    if not (_int(tier) and tier <= scope["max_tier"]):
        problems.append(f"tier {tier!r} is above the v1 build maximum of tier {scope['max_tier']}")
    if problems:
        return False, "; ".join(problems) + "; stops at brief + spec"
    n = sum(1 for i in check_spec(spec) if i.level == "error")
    if n:
        return False, f"spec has {n} error(s); fix them first"
    return True, "in v1 build scope"


# ------------------------------------------------------------------------ CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check an RGVFX spec.json")
    ap.add_argument("spec", help="path to spec.json")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"cannot read {args.spec}: {e}", file=sys.stderr)
        return 2
    if not isinstance(spec, dict):
        print("spec must be a JSON object", file=sys.stderr)
        return 2
    issues = check_spec(spec)
    ok = not any(i.level == "error" for i in issues)
    buildable, reason = is_buildable(spec)
    if args.json:
        print(json.dumps({"ok": ok, "buildable": buildable, "buildable_reason": reason,
                          "issues": [asdict(i) for i in issues]}, indent=2))
    else:
        for i in issues:
            print(f"{i.level.upper():7} {i.rule} {i.path}: {i.message}")
        print(f"{'OK' if ok else 'FAIL'}: {sum(i.level == 'error' for i in issues)} error(s), "
              f"{sum(i.level == 'warning' for i in issues)} warning(s); "
              f"buildable={'yes' if buildable else 'no'} ({reason})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
