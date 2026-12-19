"""Turn an RGVFX spec.json into a Luau build script for Roblox Studio (stdlib only).

The generated script is plain Luau meant for the Studio *Edit* data model: run it
with the Studio MCP tool `execute_luau` (datamodel_type "Edit") or paste it into the
Command Bar. It is safe to re-run: the effect model is destroyed and rebuilt, the
`RGVFX` folder and the `Play` ModuleScript are find-or-create.

    python spec_to_luau.py SPEC.json [--assets asset_ids.json] [--out build.luau]

`asset_ids.json` maps exported file names to uploaded Roblox asset ids, e.g.
{"slash_arc_4x4.png": "123456789"}. Textures without an id use PLACEHOLDER_TEXTURE
and are tagged `NeedsTexture=true`; the script's JSON report lists those files.
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vfx-enhance" / "scripts"))

import rgvfx_rules as R  # noqa: E402
from check_spec import check_spec, is_buildable  # noqa: E402

PLACEHOLDER_TEXTURE = "rbxassetid://6101261905"
PLAY_MODULE_PATH = Path(__file__).resolve().parents[1] / "recipes" / "roblox" / "RGVFXPlay.luau"

# Property types per Roblox class. A value type is one of:
#   number | bool | string | enum:<EnumType> | NumberRange | NumberSequence |
#   ColorSequence | Vector2 | Vector3 | Color3
# Texture, Enabled, Attachment0/1, Name and Parent are set by the generator and are
# deliberately absent: a spec must not set them through `props`.
CLASS_PROP_TYPES: dict[str, dict[str, str]] = {
    "ParticleEmitter": {
        "Acceleration": "Vector3",
        "Brightness": "number",
        "Color": "ColorSequence",
        "Drag": "number",
        "EmissionDirection": "enum:NormalId",
        "FlipbookFramerate": "NumberRange",
        "FlipbookLayout": "enum:ParticleFlipbookLayout",
        "FlipbookMode": "enum:ParticleFlipbookMode",
        "FlipbookStartRandom": "bool",
        "Lifetime": "NumberRange",
        "LightEmission": "number",
        "LightInfluence": "number",
        "LockedToPart": "bool",
        "Orientation": "enum:ParticleOrientation",
        "Rate": "number",
        "RotSpeed": "NumberRange",
        "Rotation": "NumberRange",
        "Shape": "enum:ParticleEmitterShape",
        "ShapeInOut": "enum:ParticleEmitterShapeInOut",
        "ShapePartial": "number",
        "ShapeStyle": "enum:ParticleEmitterShapeStyle",
        "Size": "NumberSequence",
        "Speed": "NumberRange",
        "SpreadAngle": "Vector2",
        "Squash": "NumberSequence",
        "TimeScale": "number",
        "Transparency": "NumberSequence",
        "VelocityInheritance": "number",
        "WindAffectsDrag": "bool",
        "ZOffset": "number",
    },
    "Beam": {
        "Brightness": "number",
        "Color": "ColorSequence",
        "CurveSize0": "number",
        "CurveSize1": "number",
        "FaceCamera": "bool",
        "LightEmission": "number",
        "LightInfluence": "number",
        "Segments": "number",
        "TextureLength": "number",
        "TextureMode": "enum:TextureMode",
        "TextureSpeed": "number",
        "Transparency": "NumberSequence",
        "Width0": "number",
        "Width1": "number",
        "ZOffset": "number",
    },
    "Trail": {
        "Brightness": "number",
        "Color": "ColorSequence",
        "FaceCamera": "bool",
        "Lifetime": "number",
        "LightEmission": "number",
        "LightInfluence": "number",
        "MaxLength": "number",
        "MinLength": "number",
        "TextureLength": "number",
        "TextureMode": "enum:TextureMode",
        "Transparency": "NumberSequence",
        "WidthScale": "NumberSequence",
    },
    "PointLight": {
        "Brightness": "number",
        "Color": "Color3",
        "Range": "number",
        "Shadows": "bool",
    },
    "MeshPart": {
        "CastShadow": "bool",
        "Color": "Color3",
        "Material": "enum:Material",
        "Reflectance": "number",
        "Size": "Vector3",
        "Transparency": "number",
    },
}

# Flat view: prop name -> type. Where a name exists on several classes with different
# types (Lifetime, Color, Size, Transparency) the ParticleEmitter type is listed here;
# CLASS_PROP_TYPES is what the generator actually resolves against.
PROP_TYPES: dict[str, str] = {}
for _cls in ("MeshPart", "PointLight", "Trail", "Beam", "ParticleEmitter"):
    PROP_TYPES.update(CLASS_PROP_TYPES[_cls])
PROP_TYPES = dict(sorted(PROP_TYPES.items()))

# Valid items for the enums the generator knows. Enums not listed here (Material)
# are only checked to be identifiers.
ENUM_ITEMS = {
    "NormalId": {"Top", "Bottom", "Front", "Back", "Left", "Right"},
    "ParticleFlipbookLayout": {"None", "Grid2x2", "Grid4x4", "Grid8x8", "Custom"},
    "ParticleFlipbookMode": {"Loop", "OneShot", "PingPong", "Random"},
    "ParticleOrientation": {"FacingCamera", "FacingCameraWorldUp", "VelocityParallel",
                            "VelocityPerpendicular"},
    "ParticleEmitterShape": {"Box", "Sphere", "Cylinder", "Disc"},
    "ParticleEmitterShapeInOut": {"Outward", "Inward", "InAndOut"},
    "ParticleEmitterShapeStyle": {"Volume", "Surface"},
    "TextureMode": {"Stretch", "Wrap", "Static"},
}

GRID_TO_LAYOUT = {"2x2": "Grid2x2", "4x4": "Grid4x4", "8x8": "Grid8x8"}
TEXTURE_PROP = {"ParticleEmitter": "Texture", "Beam": "Texture", "Trail": "Texture",
                "MeshPart": "TextureID"}
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_ASSET_RE = re.compile(r"^(?:rbxassetid://)?(\d+)$")


# ------------------------------------------------------------- Luau literals

def lua_str(s: str) -> str:
    """A double-quoted Luau string literal; anything outside printable ASCII is \\xNN."""
    out = []
    for b in str(s).encode("utf-8"):
        ch = chr(b)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif 0x20 <= b <= 0x7E:
            out.append(ch)
        else:
            out.append(f"\\x{b:02X}")
    return '"' + "".join(out) + '"'


def lua_long_str(s: str) -> str:
    """A long-bracket literal whose level cannot collide with the content.

    Level 0 is never used: content ending in `]` would close a `]]` early.
    """
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    level = 1
    while "]" + "=" * level + "]" in s:
        level += 1
    eq = "=" * level
    # Luau drops one newline right after the opening bracket; add it so content is exact.
    return f"[{eq}[\n{s}]{eq}]"


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def lua_num(x) -> str:
    if not _is_num(x):
        raise ValueError(f"expected a finite number, got {x!r}")
    if isinstance(x, int) or float(x).is_integer():
        return str(int(x))
    return format(x, ".10g")


def _hex(v) -> str:
    if not (isinstance(v, str) and re.match(R.HEX_RE, v)):
        raise ValueError(f"expected a #RRGGBB color, got {v!r}")
    return f"Color3.fromHex({lua_str(v[1:].upper())})"


def _nums(v, n) -> list[str]:
    if not (isinstance(v, list) and len(v) == n):
        raise ValueError(f"expected a list of {n} numbers, got {v!r}")
    return [lua_num(x) for x in v]


def _keypoints(v) -> list:
    if not (isinstance(v, list) and len(v) >= 2 and all(isinstance(k, list) for k in v)):
        raise ValueError(f"expected a list of at least 2 keypoints, got {v!r}")
    return v


def lua_value(ptype: str, v) -> str:
    """Emit a Luau expression for value `v` of declared type `ptype`."""
    if ptype == "number":
        return lua_num(v)
    if ptype == "bool":
        if not isinstance(v, bool):
            raise ValueError(f"expected true/false, got {v!r}")
        return "true" if v else "false"
    if ptype == "string":
        if not isinstance(v, str):
            raise ValueError(f"expected a string, got {v!r}")
        return lua_str(v)
    if ptype.startswith("enum:"):
        enum = ptype[5:]
        if not (isinstance(v, str) and _IDENT_RE.match(v)):
            raise ValueError(f"expected an Enum.{enum} item name, got {v!r}")
        if enum in ENUM_ITEMS and v not in ENUM_ITEMS[enum]:
            raise ValueError(f"{v!r} is not an Enum.{enum} item ({', '.join(sorted(ENUM_ITEMS[enum]))})")
        return f"Enum.{enum}.{v}"
    if ptype == "NumberRange":
        if _is_num(v):
            return f"NumberRange.new({lua_num(v)})"
        lo, hi = _nums(v, 2)
        if v[0] > v[1]:
            raise ValueError(f"NumberRange min must be <= max, got {v!r}")
        return f"NumberRange.new({lo}, {hi})"
    if ptype == "NumberSequence":
        if _is_num(v):
            return f"NumberSequence.new({lua_num(v)})"
        keys = []
        for k in _keypoints(v):
            if len(k) not in (2, 3):
                raise ValueError(f"malformed NumberSequence keypoint {k!r}")
            keys.append("NumberSequenceKeypoint.new(" + ", ".join(lua_num(x) for x in k) + ")")
        return "NumberSequence.new({" + ", ".join(keys) + "})"
    if ptype == "ColorSequence":
        if isinstance(v, str):
            return f"ColorSequence.new({_hex(v)})"
        keys = []
        for k in _keypoints(v):
            if len(k) != 2:
                raise ValueError(f"malformed ColorSequence keypoint {k!r}")
            keys.append(f"ColorSequenceKeypoint.new({lua_num(k[0])}, {_hex(k[1])})")
        return "ColorSequence.new({" + ", ".join(keys) + "})"
    if ptype == "Vector2":
        return "Vector2.new(" + ", ".join(_nums(v, 2)) + ")"
    if ptype == "Vector3":
        return "Vector3.new(" + ", ".join(_nums(v, 3)) + ")"
    if ptype == "Color3":
        return _hex(v)
    raise ValueError(f"unknown property type {ptype!r}")


# ------------------------------------------------------------------ helpers

def _asset_uri(file: str, value) -> str:
    m = _ASSET_RE.match(str(value).strip()) if isinstance(value, (str, int)) and not isinstance(value, bool) else None
    if not m:
        raise ValueError(f"asset id for {file!r} must be digits or rbxassetid://<digits>, got {value!r}")
    return f"rbxassetid://{m.group(1)}"


def _hitbox_size(spec) -> tuple[float, float, float]:
    """Hitbox extents in studs as (x, y, z); a scalar is a radius, so the extent is twice it."""
    size = spec["hitbox"].get("size_studs") if isinstance(spec.get("hitbox"), dict) else None
    if _is_num(size):
        flat = spec["hitbox"].get("shape") not in ("sphere", "point", "box")
        full = 2.0 * float(size)
        return (full, 0.2 if flat else full, full)
    if isinstance(size, list) and len(size) == 3 and all(_is_num(x) for x in size):
        return tuple(float(x) for x in size)
    if isinstance(size, list) and len(size) == 2 and all(_is_num(x) for x in size):
        return (2.0 * float(size[0]), float(size[1]), 2.0 * float(size[0]))  # [radius, height]
    return (1.0, 1.0, 1.0)


def _mesh_file(layer) -> str:
    rb = layer["roblox"]
    f = rb.get("mesh_file")
    return f if isinstance(f, str) and f else f"{layer['id']}.fbx"


def _mesh_motion_lines(layer, var="inst") -> list[str]:
    """Pose A to pose B: Play scales, spins and fades the mesh over ActiveTime.

    The template is built invisible; MeshTransparency keeps the authored value."""
    rb = layer["roblox"]
    motion = rb.get("motion") or {}
    shown = (rb.get("props") or {}).get("Transparency", 0)
    return [
        f'{var}:SetAttribute("MeshTransparency", {lua_num(shown)})',
        f'{var}:SetAttribute("MeshScaleFrom", {lua_num(motion.get("scale_from", 1))})',
        f'{var}:SetAttribute("MeshScaleTo", {lua_num(motion.get("scale_to", 1))})',
        f'{var}:SetAttribute("MeshSpin", {lua_num(motion.get("spin_deg", 0))})',
        f'{var}:SetAttribute("MeshFadeOut", {lua_num(motion.get("fade_out", 0.5))})',
        f'{var}:SetAttribute("MeshEase", {lua_str(motion.get("ease", "out_cubic"))})',
        f"{var}.Transparency = 1",
    ]


def _prop_lines(layer, cls, var="inst") -> list[str]:
    types = CLASS_PROP_TYPES[cls]
    props = dict(layer["roblox"].get("props") or {})
    tex = layer.get("texture")
    if cls == "ParticleEmitter" and isinstance(tex, dict):
        # The texture's grid is the source of truth when props leave the flipbook unset.
        layout = GRID_TO_LAYOUT.get(tex.get("grid"))
        if layout and "FlipbookLayout" not in props:
            props["FlipbookLayout"] = layout
            props.setdefault("FlipbookMode", tex.get("mode", "OneShot"))
    lines = []
    for name, value in props.items():
        if name not in types:
            hint = ("set by the generator, remove it from props" if name in
                    ("Texture", "TextureID", "Enabled", "Attachment0", "Attachment1", "Name", "Parent")
                    else f"known {cls} props: {', '.join(sorted(types))}")
            raise ValueError(f"layer {layer['id']!r}: unknown {cls} prop {name!r} ({hint})")
        try:
            lines.append(f"{var}.{name} = {lua_value(types[name], value)}")
        except ValueError as e:
            raise ValueError(f"layer {layer['id']!r}: prop {name!r}: {e}") from None
    return lines


def _attr_lines(layer, source_file, needs_texture, var="inst") -> list[str]:
    emit = layer["roblox"].get("emit_count") or 0
    lines = [
        f'{var}:SetAttribute("EmitCount", {lua_num(emit)})',
        f'{var}:SetAttribute("EmitDelay", {lua_num(layer["start_f"] / R.FPS)})',
        f'{var}:SetAttribute("ActiveTime", {lua_num(layer["dur_f"] / R.FPS)})',
        # The community's emit tools read EmitDelay / EmitCount / EmitDuration, where
        # EmitDuration is how long the emitter stays Enabled at its Rate: the same as
        # ActiveTime for a Rate-driven layer, 0 for a burst.
        f'{var}:SetAttribute("EmitDuration", {lua_num(0 if emit else layer["dur_f"] / R.FPS)})',
    ]
    if source_file:
        lines.append(f'{var}:SetAttribute("SourceFile", {lua_str(source_file)})')
    lines.append(f'{var}:SetAttribute("NeedsTexture", {"true" if needs_texture else "false"})')
    return lines


SCREEN_FX_PROPS = {
    "impact_frame": {"Style": "str"},
    "flash": {"Color": "Color3", "Intensity": "number"},
    "grade": {"Color": "Color3", "Saturation": "number", "Contrast": "number",
              "Brightness": "number", "FadeIn": "number", "FadeOut": "number"},
    "fov_punch": {"FovDelta": "number"},
    "overlay": {"Color": "Color3", "Transparency": "number", "FadeOut": "number", "Fps": "number"},
}


def _screen_fx_block(layer, asset_ids=None) -> list[str]:
    """A ScreenFx layer becomes a Configuration whose attributes the Play module reads."""
    lid = layer["id"]
    props = dict(layer["roblox"].get("props") or {})
    kind = props.pop("Kind", None)
    if kind not in SCREEN_FX_PROPS:
        raise ValueError(f"layer {lid!r}: unknown ScreenFx Kind {kind!r}")
    allowed = SCREEN_FX_PROPS[kind]
    lines = [
        'local inst = Instance.new("Configuration")',
        f"inst.Name = {lua_str(lid)}",
        'inst:SetAttribute("ScreenFx", true)',
        f'inst:SetAttribute("Kind", {lua_str(kind)})',
        f'inst:SetAttribute("EmitDelay", {lua_num(layer["start_f"] / R.FPS)})',
        f'inst:SetAttribute("ActiveTime", {lua_num(layer["dur_f"] / R.FPS)})',
    ]
    for name, value in props.items():
        if name not in allowed:
            raise ValueError(f"layer {lid!r}: unknown ScreenFx {kind} prop {name!r} "
                             f"(known: {', '.join(sorted(allowed)) or 'none'})")
        try:
            if allowed[name] == "str":
                if value not in R.SCREEN_FX["styles"]:
                    raise ValueError(f"expected one of {sorted(R.SCREEN_FX['styles'])}, got {value!r}")
                lua = lua_str(value)
            elif allowed[name] == "Color3":
                lua = _hex(value)
            else:
                lua = lua_num(value)
        except ValueError as e:
            raise ValueError(f"layer {lid!r}: prop {name!r}: {e}") from None
        lines.append(f'inst:SetAttribute({lua_str(name)}, {lua})')
    if kind == "overlay":
        tex = layer.get("texture") or {}
        file = tex.get("file")
        if not file:
            raise ValueError(f"layer {lid!r}: a ScreenFx overlay needs a texture")
        ids = asset_ids or {}
        uri = _asset_uri(file, ids[file]) if file in ids else PLACEHOLDER_TEXTURE
        lines += [
            f'inst:SetAttribute("Image", {lua_str(uri)})',
            f'inst:SetAttribute("TextureFile", {lua_str(file)})',
            f'inst:SetAttribute("NeedsTexture", {"false" if file in ids else "true"})',
            f'inst:SetAttribute("Grid", {R.ROBLOX["grids"][tex["grid"]]})',
            f'inst:SetAttribute("Frames", {int(tex["frames"])})',
            f'inst:SetAttribute("SheetPx", {int(tex["size_px"])})',
        ]
    lines.append("inst.Parent = model")
    label = lid if _IDENT_RE.match(lid) else json.dumps(lid)
    return [f"do -- layer {label} (ScreenFx)", *("\t" + ln for ln in lines), "end", ""]


CAMERA_SHOT_PROPS = {"From": "Vector3", "To": "Vector3", "LookAt": "Vector3", "LookAtTo": "Vector3",
                     "Fov": "number", "FovTo": "number", "Ease": "str"}


def _camera_shot_block(layer) -> list[str]:
    """A CameraShot layer becomes a Configuration the Play module reads in cutscene mode."""
    lid = layer["id"]
    lines = [
        'local inst = Instance.new("Configuration")',
        f"inst.Name = {lua_str(lid)}",
        'inst:SetAttribute("CameraShot", true)',
        f'inst:SetAttribute("EmitDelay", {lua_num(layer["start_f"] / R.FPS)})',
        f'inst:SetAttribute("ActiveTime", {lua_num(layer["dur_f"] / R.FPS)})',
    ]
    for name, value in (layer["roblox"].get("props") or {}).items():
        kind = CAMERA_SHOT_PROPS.get(name)
        if kind is None:
            raise ValueError(f"layer {lid!r}: unknown CameraShot prop {name!r} "
                             f"(known: {', '.join(sorted(CAMERA_SHOT_PROPS))})")
        try:
            if kind == "Vector3":
                lua = f"Vector3.new({', '.join(_nums(value, 3))})"
            elif kind == "str":
                if value not in R.CAMERA_SHOT["eases"]:
                    raise ValueError(f"expected one of {sorted(R.CAMERA_SHOT['eases'])}, got {value!r}")
                lua = lua_str(value)
            else:
                lua = lua_num(value)
        except ValueError as e:
            raise ValueError(f"layer {lid!r}: prop {name!r}: {e}") from None
        lines.append(f'inst:SetAttribute({lua_str(name)}, {lua})')
    lines.append("inst.Parent = model")
    label = lid if _IDENT_RE.match(lid) else json.dumps(lid)
    return [f"do -- layer {label} (CameraShot)", *("\t" + ln for ln in lines), "end", ""]


def _event_blocks(spec) -> list[str]:
    """spec.events become Configurations under an Events folder; Play reports them to the game."""
    events = spec.get("events") or []
    if not events:
        return []
    out = ["do -- timeline events", '\tlocal events = Instance.new("Folder")', '\tevents.Name = "Events"']
    for e in events:
        out += [
            '\tlocal ev = Instance.new("Configuration")',
            f"\tev.Name = {lua_str(e['name'])}",
            '\tev:SetAttribute("TimelineEvent", true)',
            f"\tev:SetAttribute(\"Kind\", {lua_str(e['kind'])})",
            f"\tev:SetAttribute(\"EmitDelay\", {lua_num(e['f'] / R.FPS)})",
            f"\tev:SetAttribute(\"Note\", {lua_str(e.get('note', ''))})",
            "\tev.Parent = events",
        ]
    out += ["\tevents.Parent = model", "end", ""]
    return out


# ---------------------------------------------------------------- generator

def generate_build_script(spec: dict, asset_ids: dict[str, str] | None = None,
                          play_source: str | None = None) -> str:
    """Return the Luau build script for `spec`.

    Raises ValueError when the spec has check_spec errors (rule IDs listed), is
    outside the v1 build scope, or uses a property the generator does not know.
    `play_source=None` embeds the shipped RGVFXPlay.luau.
    """
    errors = [i for i in check_spec(spec) if i.level == "error"]
    if errors:
        detail = "; ".join(f"{i.rule} {i.path}: {i.message}" for i in errors)
        raise ValueError(f"spec has {len(errors)} check_spec error(s): {detail}")
    ok, reason = is_buildable(spec)
    if not ok:
        raise ValueError(f"spec is not buildable: {reason}")

    asset_ids = asset_ids or {}
    if play_source is None:
        play_source = PLAY_MODULE_PATH.read_text(encoding="utf-8")

    sid = spec["id"]
    loop = spec.get("loop") is True
    enabled = "true" if loop else "false"
    hx, hy, hz = _hitbox_size(spec)
    half_x = lua_num(hx / 2)
    shake = spec["camera"].get("shake", "none") if isinstance(spec.get("camera"), dict) else "none"

    # Camera shake fires with a CameraShake layer if there is one, else on the impact phase.
    shake_f = next((ly["start_f"] for ly in spec["layers"] if ly["roblox"]["class"] == "CameraShake"), None)
    if shake_f is None:
        shake_f = next((p["start_f"] for p in spec["timing"]["phases"] if p.get("name") == "impact"), 0)

    needs_texture: list[str] = []
    warnings: list[str] = []
    body: list[str] = []
    uses_mesh = False

    for layer in spec["layers"]:
        cls = layer["roblox"]["class"]
        lid = layer["id"]
        if cls == "CameraShake":
            continue  # no instance; it only feeds the model's CameraShake attribute
        if cls == "ScreenFx":
            body += _screen_fx_block(layer, asset_ids)
            overlay = (layer.get("texture") or {}).get("file")
            if overlay and overlay not in asset_ids and overlay not in needs_texture:
                needs_texture.append(overlay)
            continue
        if cls == "CameraShot":
            body += _camera_shot_block(layer)
            continue
        if cls not in CLASS_PROP_TYPES:
            raise ValueError(f"layer {lid!r}: unsupported roblox.class {cls!r}")
        name = lua_str(lid)
        if cls == "MeshPart" and _mesh_file(layer) not in asset_ids:
            warnings.append(f"mesh_missing:{_mesh_file(layer)}")
            continue  # nothing to build until the mesh is uploaded
        tex = layer.get("texture") if isinstance(layer.get("texture"), dict) else None
        file = tex.get("file") if tex else None
        tex_lines, needs = [], False
        if file and cls in TEXTURE_PROP:
            if file in asset_ids:
                uri = _asset_uri(file, asset_ids[file])
            else:
                uri, needs = PLACEHOLDER_TEXTURE, True
                if file not in needs_texture:
                    needs_texture.append(file)
            tex_lines = [f"inst.{TEXTURE_PROP[cls]} = {lua_str(uri)}"]
        props = _prop_lines(layer, cls)
        attrs = _attr_lines(layer, file if cls in TEXTURE_PROP else None, needs)
        blk: list[str] = []

        if cls == "MeshPart":
            mesh = _mesh_file(layer)
            uses_mesh = True
            mesh_uri = lua_str(_asset_uri(mesh, asset_ids[mesh]))
            blk += [
                f"local inst = createMeshPart({mesh_uri})",
                "if inst then",
                f"\tinst.Name = {name}",
                "\tinst.Anchored = true",
                "\tinst.CanCollide = false",
                "\tinst.CanQuery = false",
                "\tinst.CanTouch = false",
                "\tinst.CastShadow = false",
                *("\t" + ln for ln in tex_lines + props + attrs + _mesh_motion_lines(layer)),
                "\tinst:PivotTo(root.CFrame)",
                "\tinst.Parent = model",
                "else",
                f"\ttable.insert(report.warnings, {lua_str('mesh_failed:' + mesh)})",
                "end",
            ]
        elif cls in ("Beam", "Trail"):
            blk += [
                'local a0 = Instance.new("Attachment")',
                f"a0.Name = {lua_str(lid + '_A0')}",
                f"a0.Position = Vector3.new(-{half_x}, 0, 0)",
                *(['a0:SetAttribute("At", "start")'] if cls == "Beam" else []),
                "a0.Parent = root",
                'local a1 = Instance.new("Attachment")',
                f"a1.Name = {lua_str(lid + '_A1')}",
                f"a1.Position = Vector3.new({half_x}, 0, 0)",
                *(['a1:SetAttribute("At", "end")'] if cls == "Beam" else []),
                "a1.Parent = root",
                f'local inst = Instance.new("{cls}")',
                f"inst.Name = {name}",
                *tex_lines, *props,
                "inst.Attachment0 = a0",
                "inst.Attachment1 = a1",
                f"inst.Enabled = {enabled}",
                *attrs,
                "inst.Parent = root",
            ]
        else:  # ParticleEmitter, PointLight
            if cls == "ParticleEmitter" and "Shape" in (layer["roblox"].get("props") or {}):
                # Emitter shapes only apply to BasePart parents (an Attachment emits from
                # a point), so shaped emitters get an invisible holder part sized to the hitbox.
                blk += [
                    'local holder = Instance.new("Part")',
                    f"holder.Name = {name}",
                    f"holder.Size = Vector3.new({lua_num(max(hx, 0.05))}, {lua_num(max(hy, 0.05))}, {lua_num(max(hz, 0.05))})",
                    "holder.Transparency = 1",
                    "holder.Anchored = true",
                    "holder.CanCollide = false",
                    "holder.CanQuery = false",
                    "holder.CanTouch = false",
                    "holder.CastShadow = false",
                    "holder.CFrame = root.CFrame",
                    "holder.Parent = model",
                ]
            else:
                at = layer["roblox"].get("at", "center")
                sign = {"start": "-", "end": ""}.get(at)
                blk += [
                    'local holder = Instance.new("Attachment")',
                    f"holder.Name = {name}",
                    *([f"holder.Position = Vector3.new({sign}{half_x}, 0, 0)",
                       f'holder:SetAttribute("At", {lua_str(at)})'] if sign is not None else []),
                    "holder.Parent = root",
                ]
            blk += [
                f'local inst = Instance.new("{cls}")',
                f"inst.Name = {name}",
                *tex_lines, *props,
                f"inst.Enabled = {enabled}",
                *attrs,
                "inst.Parent = holder",
            ]
        # Plain ids stay greppable; anything else is JSON-escaped to keep the comment on one line.
        label = lid if _IDENT_RE.match(lid) else json.dumps(lid)
        body.append(f"do -- layer {label} ({cls})")
        body += ["\t" + ln for ln in blk]
        body += ["end", ""]
    body += _event_blocks(spec)

    q_id = lua_str(sid)
    out: list[str] = [
        f"-- RGVFX build script for {json.dumps(sid)}. Generated by spec_to_luau.py; do not edit.",
        "-- Run in Roblox Studio's Edit data model (MCP execute_luau, or paste into the Command Bar).",
        "-- Safe to re-run: the effect model is rebuilt, the RGVFX folder and Play module are reused.",
        'local ReplicatedStorage = game:GetService("ReplicatedStorage")',
        'local HttpService = game:GetService("HttpService")',
        'local ChangeHistoryService = game:GetService("ChangeHistoryService")',
        "",
        "local report = {",
        f"\tid = {q_id},",
        "\tinstances = 0,",
        "\tneeds_texture = {" + ", ".join(lua_str(f) for f in needs_texture) + "},",
        "\twarnings = {" + ", ".join(lua_str(w) for w in warnings) + "},",
        "}",
        "",
        f"pcall(function() ChangeHistoryService:SetWaypoint({lua_str('RGVFX build ' + sid + ' (before)')}) end)",
        "",
        'local folder = ReplicatedStorage:FindFirstChild("RGVFX")',
        "if not folder then",
        '\tfolder = Instance.new("Folder")',
        '\tfolder.Name = "RGVFX"',
        "\tfolder.Parent = ReplicatedStorage",
        "end",
        "",
        "-- Rebuild from scratch so a retry never leaves duplicates.",
        f"local existing = folder:FindFirstChild({q_id})",
        "if existing then",
        "\texisting:Destroy()",
        "end",
        "",
        'local model = Instance.new("Model")',
        f"model.Name = {q_id}",
        'model:SetAttribute("RGVFX", true)',
        f'model:SetAttribute("Branch", {lua_str(spec["branch"])})',
        f'model:SetAttribute("Tier", {lua_num(spec["tier"])})',
        f'model:SetAttribute("TotalSeconds", {lua_num(spec["timing"]["total_f"] / R.FPS)})',
        f'model:SetAttribute("SpecVersion", {lua_num(spec["rgvfx_spec"])})',
        f'model:SetAttribute("CameraShake", {lua_str(shake)})',
        f'model:SetAttribute("CameraShakeDelay", {lua_num(shake_f / R.FPS)})',
        f'model:SetAttribute("Loop", {enabled})',
        "",
        'local root = Instance.new("Part")',
        'root.Name = "Root"',
        "root.Size = Vector3.new(0.2, 0.2, 0.2)",
        "root.Transparency = 1",
        "root.Anchored = true",
        "root.CanCollide = false",
        "root.CanQuery = false",
        "root.CanTouch = false",
        "root.CastShadow = false",
        "root.CFrame = CFrame.new()",
        "root.Parent = model",
        "model.PrimaryPart = root",
        "",
    ]
    if uses_mesh:
        out += [
            "-- MeshPart.MeshId cannot be assigned from a script; the mesh has to be created from its asset.",
            "local function createMeshPart(uri)",
            "\tlocal ok, part = pcall(function()",
            '\t\treturn game:GetService("AssetService"):CreateMeshPartAsync(Content.fromUri(uri))',
            "\tend)",
            "\tif not (ok and part) then",
            "\t\tok, part = pcall(function()",
            '\t\t\treturn game:GetService("InsertService"):CreateMeshPartAsync(',
            "\t\t\t\turi, Enum.CollisionFidelity.Box, Enum.RenderFidelity.Automatic)",
            "\t\tend)",
            "\tend",
            "\treturn if ok then part else nil",
            "end",
            "",
        ]
    out += body
    out += [
        "model.Parent = folder",
        "report.instances = #model:GetDescendants() + 1",
        "",
        "-- Play module: find-or-create, Source refreshed only when it changed.",
        f"local PLAY_SOURCE = {lua_long_str(play_source)}",
        "",
        'local play = folder:FindFirstChild("Play")',
        'if play and not play:IsA("ModuleScript") then',
        "\tplay:Destroy()",
        "\tplay = nil",
        "end",
        "if not play then",
        '\tplay = Instance.new("ModuleScript")',
        '\tplay.Name = "Play"',
        "\tplay.Parent = folder",
        "end",
        "local sourceOk, sourceErr = pcall(function()",
        "\tif play.Source ~= PLAY_SOURCE then",
        "\t\tplay.Source = PLAY_SOURCE",
        "\tend",
        "end)",
        "if not sourceOk then",
        '\ttable.insert(report.warnings, "play_source_failed:" .. tostring(sourceErr))',
        "end",
        "",
        f"pcall(function() ChangeHistoryService:SetWaypoint({lua_str('RGVFX build ' + sid)}) end)",
        "",
        "local json = HttpService:JSONEncode(report)",
        "print(json)",
        "return json",
        "",
    ]
    return "\n".join(out)


# ------------------------------------------------------------------------ CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Generate the Roblox Luau build script for an RGVFX spec.json")
    ap.add_argument("spec", help="path to spec.json")
    ap.add_argument("--assets", help="JSON file mapping exported file names to Roblox asset ids")
    ap.add_argument("--out", help="write the script here instead of stdout")
    args = ap.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        assets = json.loads(Path(args.assets).read_text(encoding="utf-8")) if args.assets else None
    except (OSError, ValueError) as e:
        print(f"cannot read input: {e}", file=sys.stderr)
        return 2
    if assets is not None and not isinstance(assets, dict):
        print("--assets must be a JSON object of file name -> asset id", file=sys.stderr)
        return 2
    try:
        script = generate_build_script(spec, assets)
    except ValueError as e:
        print(f"cannot build: {e}", file=sys.stderr)
        return 1
    if args.out:
        Path(args.out).write_text(script, encoding="utf-8")
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(script)
    return 0


if __name__ == "__main__":
    sys.exit(main())
