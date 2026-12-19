"""RGVFX Blender recipes: procedural flipbook elements for Roblox VFX.

Runs inside Blender 5.2+ (``bpy``). Every element is one plane with a
procedural emission shader, rendered through an orthographic camera in a
dedicated scene named ``RGVFX_<effect_id>``, so the user's own scene is
never modified. Textures are grayscale: the colour comes from the Roblox
``ColorSequence``.

Entry point for an MCP ``execute_blender_code`` call::

    import sys, importlib
    sys.path.insert(0, r"<plugin>/skills/vfx-build/recipes/blender")
    import rgvfx_bl; importlib.reload(rgvfx_bl)
    result = rgvfx_bl.run_job({
        "effect_id": "fire_sword_slash_t3", "element": "slash_arc",
        "cfg": {"cell_px": 256, "frames": 16, "bg": "black"},
        "out_dir": r"<root>/RGVFX/fire_sword_slash_t3/blender",
        "grid": 4, "file": "slash_arc_4x4.png",
    })

All public functions return JSON-serialisable values and are safe to
re-run: objects are tagged ``obj["rgvfx"] = "<effect_id>:<element>"`` and
replaced, never duplicated.
"""

import math
import os

import bpy
import numpy as np

import rgvfx_sheet

MIN_VERSION = (5, 2, 0)
TAG = "rgvfx"
ORTHO_SCALE = 2.0          # the camera sees x, y in [-1, 1]
SAFE_RADIUS = 0.9          # content stays inside 90% of the cell
TWO_PI = 2.0 * math.pi


# --------------------------------------------------------------------------
# Version and scene setup
# --------------------------------------------------------------------------

def check_version(min_version=MIN_VERSION):
    version = tuple(bpy.app.version)
    return {"ok": version >= tuple(min_version),
            "version": ".".join(str(v) for v in version),
            "min_version": ".".join(str(v) for v in min_version)}


def _scene_name(effect_id):
    return f"RGVFX_{effect_id}"


def _get_scene(effect_id, create=False):
    scene = bpy.data.scenes.get(_scene_name(effect_id))
    if scene is None and create:
        scene = bpy.data.scenes.new(_scene_name(effect_id))
    return scene


def _black_world():
    world = bpy.data.worlds.get("RGVFX_Black") or bpy.data.worlds.new("RGVFX_Black")
    world.color = (0.0, 0.0, 0.0)
    tree = getattr(world, "node_tree", None)
    if tree is not None:
        for node in tree.nodes:
            if node.type == "BACKGROUND":
                node.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
                node.inputs[1].default_value = 0.0
    return world


def _find_tagged(scene, tag_value):
    for obj in scene.objects:
        if obj.get(TAG) == tag_value:
            return obj
    return None


def setup_scene(cfg):
    """Find-or-create the effect's scene, camera and render settings."""
    effect_id = cfg["effect_id"]
    cell_px = int(cfg.get("cell_px", 256))
    frames = int(cfg.get("frames", 16))
    bg = cfg.get("bg", "black")
    engine = cfg.get("engine", "CYCLES")
    if bg not in ("black", "rgba"):
        raise ValueError(f"bg must be 'black' or 'rgba', got {bg!r}")
    if frames < 1 or cell_px < 8:
        raise ValueError("frames must be >= 1 and cell_px >= 8")

    scene = _get_scene(effect_id, create=True)
    scene[TAG] = effect_id
    scene.world = _black_world()

    render = scene.render
    render.engine = engine
    render.fps = 30
    render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = frames
    scene.frame_current = 1
    render.resolution_x = cell_px
    render.resolution_y = cell_px
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1.0
    render.film_transparent = (bg == "rgba")
    render.dither_intensity = 0.0
    render.use_file_extension = True

    settings = render.image_settings
    if hasattr(settings, "media_type"):      # 5.0+: must be set before file_format
        settings.media_type = "IMAGE"
    settings.file_format = "PNG"
    settings.color_mode = "RGBA"
    settings.color_depth = "8"
    settings.compression = 15

    # Game textures: no tone curve baked in (AgX would wash out the result).
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    if engine == "CYCLES":
        cycles = scene.cycles
        cycles.samples = int(cfg.get("samples", 16))
        cycles.use_denoising = False
        cycles.use_adaptive_sampling = False
        cycles.device = "CPU"

    cam_tag = f"{effect_id}:camera"
    cam = _find_tagged(scene, cam_tag)
    if cam is None:
        cam_data = bpy.data.cameras.new(f"RGVFX_{effect_id}_camera")
        cam = bpy.data.objects.new(f"RGVFX_{effect_id}_camera", cam_data)
        cam[TAG] = cam_tag
        scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ORTHO_SCALE
    cam.data.clip_start = 0.1
    cam.data.clip_end = 100.0
    cam.location = (0.0, 0.0, 10.0)
    cam.rotation_euler = (0.0, 0.0, 0.0)   # looks down -Z
    scene.camera = cam

    return {"scene": scene.name, "camera": cam.name, "cell_px": cell_px,
            "frames": frames, "bg": bg, "engine": engine}


def clear_effect(effect_id):
    """Delete every object tagged for this effect (camera included)."""
    prefix = f"{effect_id}:"
    doomed = [o for o in bpy.data.objects
              if isinstance(o.get(TAG), str) and o.get(TAG).startswith(prefix)]
    count = len(doomed)
    datas = [o.data for o in doomed if o.data is not None]
    for obj in doomed:
        bpy.data.objects.remove(obj, do_unlink=True)
    for data in datas:
        if data.users:
            continue
        if isinstance(data, bpy.types.Mesh):
            materials = [m for m in data.materials if m is not None]
            bpy.data.meshes.remove(data)
            for mat in materials:
                if mat.users == 0:
                    bpy.data.materials.remove(mat)
        elif isinstance(data, bpy.types.Camera):
            bpy.data.cameras.remove(data)
    return count


def count_tagged(effect_id=None):
    """Number of tagged objects (for one effect, or all effects)."""
    total = 0
    for obj in bpy.data.objects:
        tag = obj.get(TAG)
        if isinstance(tag, str) and (effect_id is None or tag.startswith(f"{effect_id}:")):
            total += 1
    return total


# --------------------------------------------------------------------------
# Shader graph helper
# --------------------------------------------------------------------------

class _Graph:
    """Tiny expression builder over shader Math / Map Range nodes.

    Arguments are either Python numbers or node output sockets.
    """

    def __init__(self, tree):
        self.tree = tree

    def _feed(self, socket, value):
        if isinstance(value, (int, float)):
            socket.default_value = float(value)
        else:
            self.tree.links.new(value, socket)

    def math(self, op, a, b=None, c=None, clamp=False):
        node = self.tree.nodes.new("ShaderNodeMath")
        node.operation = op
        node.use_clamp = clamp
        self._feed(node.inputs[0], a)
        if b is not None:
            self._feed(node.inputs[1], b)
        if c is not None:
            self._feed(node.inputs[2], c)
        return node.outputs[0]

    def add(self, a, b): return self.math("ADD", a, b)
    def sub(self, a, b): return self.math("SUBTRACT", a, b)
    def mul(self, a, b): return self.math("MULTIPLY", a, b)
    def div(self, a, b): return self.math("DIVIDE", a, b)
    def pow(self, a, b): return self.math("POWER", a, b)
    def min(self, a, b): return self.math("MINIMUM", a, b)
    def max(self, a, b): return self.math("MAXIMUM", a, b)
    def abs(self, a): return self.math("ABSOLUTE", a)
    def sqrt(self, a): return self.math("SQRT", a)
    def sin(self, a): return self.math("SINE", a)
    def cos(self, a): return self.math("COSINE", a)
    def clamp01(self, a): return self.math("ADD", a, 0.0, clamp=True)
    def inv(self, a): return self.math("SUBTRACT", 1.0, a)

    def smooth(self, edge0, edge1, x):
        """smoothstep(edge0, edge1, x) -> 0..1 (edges may be sockets)."""
        node = self.tree.nodes.new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        self._feed(node.inputs["Value"], x)
        self._feed(node.inputs["From Min"], edge0)
        self._feed(node.inputs["From Max"], edge1)
        node.inputs["To Min"].default_value = 0.0
        node.inputs["To Max"].default_value = 1.0
        return node.outputs[0]

    def value(self, name, static=0.0):
        node = self.tree.nodes.new("ShaderNodeValue")
        node.name = node.label = name
        node.outputs[0].default_value = float(static)
        return node


def _time_inputs(graph, frames, cfg):
    """Value nodes: t = 0..1 over the range, tl = loop phase, f = frame number.

    They are not keyframed: render_frames() sets them for every frame
    (see _set_time), which is deterministic and independent of the
    animation system. Single-frame jobs keep the static cfg values.
    """
    t = graph.value("rgvfx_t", cfg.get("t", 0.5))
    tl = graph.value("rgvfx_tl", 0.0)
    f = graph.value("rgvfx_f", cfg.get("frame", 2.0))
    return t.outputs[0], tl.outputs[0], f.outputs[0]


def _set_time(scene, frame):
    """Drive the time Value nodes of every tagged element in the scene."""
    frames = scene.frame_end - scene.frame_start + 1
    if frames <= 1:
        return
    index = frame - scene.frame_start
    values = {"rgvfx_t": index / (frames - 1), "rgvfx_tl": index / frames,
              "rgvfx_f": float(index + 1)}
    for obj in scene.objects:
        if not isinstance(obj.get(TAG), str) or obj.type != "MESH":
            continue
        for mat in obj.data.materials:
            if mat is None or mat.node_tree is None:
                continue
            for name, value in values.items():
                node = mat.node_tree.nodes.get(name)
                if node is not None:
                    node.outputs[0].default_value = value


# --------------------------------------------------------------------------
# Element intensity functions: I(x, y, time) in 0..1, zero outside SAFE_RADIUS
# --------------------------------------------------------------------------

def _i_slash_arc(g, cfg, x, y, r, t, tl, f):
    arc = math.radians(float(cfg.get("arc_deg", 150.0)))
    radius = 0.74
    start = math.pi / 2.0 + arc / 2.0          # sweep starts upper-left, runs clockwise
    theta = g.math("ARCTAN2", y, x)
    u = g.div(g.math("FLOORED_MODULO", g.sub(start, theta), TWO_PI), arc)  # 0 tail .. 1 tip

    sweep = g.clamp01(g.div(t, 0.5))                          # sweep done at 50%
    head = g.mul(g.inv(g.pow(g.inv(sweep), 2.0)), 1.03)        # ease-out
    in_arc = g.mul(g.smooth(0.0, 0.04, g.sub(head, u)),        # behind the head
                   g.smooth(0.0, 0.03, g.sub(1.0, u)))         # before the tip end
    lead = g.pow(g.clamp01(g.inv(g.div(g.sub(head, u), 0.8))), 1.5)  # brightest leading edge

    erode = g.mul(g.smooth(0.6, 1.0, t), 1.1)                  # fade over the last 40%
    tail = g.smooth(g.sub(erode, 0.1), erode, u)

    width = g.add(g.mul(g.pow(g.sin(g.mul(g.clamp01(u), math.pi)), 0.6), 0.2), 0.005)
    d = g.div(g.sub(r, radius), width)
    radial = g.mul(g.inv(g.smooth(0.0, 0.35, d)),              # crisp outer edge
                   g.inv(g.smooth(0.0, 1.0, g.mul(d, -1.0))))  # soft inner falloff
    return g.mul(g.mul(radial, in_arc), g.mul(lead, tail))


def _i_shockwave_ring(g, cfg, x, y, r, t, tl, f):
    ease = g.inv(g.pow(g.inv(t), 3.0))
    radius = g.add(0.2, g.mul(ease, 0.65))                     # 0.2 -> 0.85
    thick = g.sub(0.10, g.mul(t, 0.07))
    d = g.sub(r, radius)
    band = g.mul(g.inv(g.smooth(0.0, g.mul(thick, 0.5), d)),
                 g.inv(g.smooth(0.0, thick, g.mul(d, -1.0))))
    return g.mul(band, g.pow(g.inv(t), 1.2))


def _i_glow_orb(g, cfg, x, y, r, t, tl, f):
    base = g.pow(g.inv(g.smooth(0.0, 0.85, r)), 2.0)
    if cfg.get("pulse", True):
        return g.mul(base, g.add(0.85, g.mul(g.cos(g.mul(tl, TWO_PI)), 0.15)))
    return base


def _i_spark_streak(g, cfg, x, y, r, t, tl, f):
    length = 0.85
    along = g.div(g.abs(x), length)
    taper = g.clamp01(g.inv(along))
    half = g.add(g.mul(g.pow(taper, 0.7), 0.07), 0.003)
    core = g.inv(g.smooth(0.0, 1.0, g.div(g.abs(y), half)))
    grad = g.add(0.35, g.mul(g.clamp01(g.div(g.add(x, length), 2.0 * length)), 0.65))
    return g.mul(g.mul(core, grad), g.smooth(0.0, 0.05, g.inv(along)))


def _i_star_flash(g, cfg, x, y, r, t, tl, f):
    # Frame-based envelope: 0.5 at frame 1, peak at frame 2, gone by frame 6.
    amp = g.min(g.clamp01(g.div(f, 2.0)), g.clamp01(g.div(g.sub(6.0, f), 4.0)))
    length = g.add(g.mul(amp, 0.85), 0.001)

    def arm(a, b):
        ta = g.clamp01(g.inv(g.div(g.abs(a), length)))
        half = g.add(g.mul(g.mul(g.pow(ta, 1.5), amp), 0.09), 0.004)
        return g.mul(g.inv(g.smooth(0.0, 1.0, g.div(g.abs(b), half))), ta)

    star = g.max(arm(x, y), arm(y, x))
    core = g.pow(g.inv(g.smooth(0.0, g.add(g.mul(amp, 0.35), 0.01), r)), 2.0)
    return g.mul(g.max(star, core), g.pow(amp, 0.5))


def _i_erosion_puff(g, cfg, x, y, r, t, tl, f):
    noise = g.tree.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    coords = g.tree.nodes.get("rgvfx_coords")
    g.tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
    g._feed(noise.inputs["W"], g.add(g.mul(t, 0.4), float(cfg.get("seed", 0.0))))
    noise.inputs["Scale"].default_value = float(cfg.get("noise_scale", 2.6))
    noise.inputs["Detail"].default_value = 3.0
    n = noise.outputs[0]

    grow = g.add(0.65, g.mul(t, 0.3))
    base = g.inv(g.smooth(0.25, 0.9, g.div(r, grow)))          # zero beyond r = 0.855
    density = g.clamp01(g.mul(base, g.add(0.55, g.mul(n, 0.9))))
    threshold = g.mul(t, 0.95)
    eroded = g.smooth(threshold, g.add(threshold, 0.25), density)
    return g.mul(eroded, g.inv(g.smooth(0.7, 1.0, t)))


ELEMENTS = {
    "slash_arc": _i_slash_arc,
    "shockwave_ring": _i_shockwave_ring,
    "glow_orb": _i_glow_orb,
    "spark_streak": _i_spark_streak,
    "star_flash": _i_star_flash,
    "erosion_puff": _i_erosion_puff,
}


# --------------------------------------------------------------------------
# Builders
# --------------------------------------------------------------------------

def _build(element, cfg):
    effect_id = cfg["effect_id"]
    scene = _get_scene(effect_id)
    if scene is None:
        raise RuntimeError(f"scene for {effect_id!r} missing; call setup_scene first")
    bg = "rgba" if scene.render.film_transparent else "black"
    frames = scene.frame_end - scene.frame_start + 1
    tag = f"{effect_id}:{element}"
    name = f"RGVFX_{effect_id}_{element}"

    # Replace any previous build of this element (idempotent re-run).
    old = _find_tagged(scene, tag)
    if old is not None:
        mesh_old = old.data
        mats = [m for m in mesh_old.materials if m is not None]
        bpy.data.objects.remove(old, do_unlink=True)
        if mesh_old.users == 0:
            bpy.data.meshes.remove(mesh_old)
        for mat in mats:
            if mat.users == 0:
                bpy.data.materials.remove(mat)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj[TAG] = tag
    scene.collection.objects.link(obj)

    mat = bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes") and mat.node_tree is None:
        mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"      # EEVEE: smooth alpha, not dithered
    tree = mat.node_tree
    tree.nodes.clear()
    g = _Graph(tree)

    coords = tree.nodes.new("ShaderNodeTexCoord")
    coords.name = "rgvfx_coords"
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(coords.outputs["Object"], split.inputs[0])
    x, y = split.outputs[0], split.outputs[1]
    r = g.sqrt(g.add(g.mul(x, x), g.mul(y, y)))
    t, tl, f = _time_inputs(g, frames, cfg)

    intensity = ELEMENTS[element](g, cfg, x, y, r, t, tl, f)
    # Hard guarantee: nothing outside the safe radius, whatever the recipe does.
    intensity = g.clamp01(g.mul(intensity, g.inv(g.smooth(SAFE_RADIUS - 0.04, SAFE_RADIUS - 0.01, r))))
    intensity = g.mul(intensity, float(cfg.get("gain", 1.0)))

    out = tree.nodes.new("ShaderNodeOutputMaterial")
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    if bg == "rgba":
        emission.inputs["Strength"].default_value = 1.0
        transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
        mix = tree.nodes.new("ShaderNodeMixShader")
        tree.links.new(g.clamp01(intensity), mix.inputs[0])
        tree.links.new(transparent.outputs[0], mix.inputs[1])
        tree.links.new(emission.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], out.inputs["Surface"])
    else:
        tree.links.new(intensity, emission.inputs["Strength"])
        tree.links.new(emission.outputs[0], out.inputs["Surface"])
    mesh.materials.append(mat)
    return {"objects": [obj.name], "material": mat.name, "bg": bg, "frames": frames}


def build_slash_arc(cfg): return _build("slash_arc", cfg)
def build_shockwave_ring(cfg): return _build("shockwave_ring", cfg)
def build_glow_orb(cfg): return _build("glow_orb", cfg)
def build_spark_streak(cfg): return _build("spark_streak", cfg)
def build_star_flash(cfg): return _build("star_flash", cfg)
def build_erosion_puff(cfg): return _build("erosion_puff", cfg)


# --------------------------------------------------------------------------
# Render and pack
# --------------------------------------------------------------------------

def render_frames(out_dir, effect_id=None):
    """Render the scene's frame range to ``out_dir/####.png``.

    With ``effect_id`` the effect's own scene is rendered; without it, the
    current scene.
    """
    scene = _get_scene(effect_id) if effect_id else bpy.context.scene
    if scene is None:
        raise RuntimeError(f"scene for {effect_id!r} missing; call setup_scene first")
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    previous = scene.render.filepath
    try:
        for frame in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(frame)
            _set_time(scene, frame)
            path = os.path.join(out_dir, f"{frame:04d}.png")
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True, scene=scene.name)
            paths.append(path)
    finally:
        scene.render.filepath = previous
        scene.frame_set(scene.frame_start)
    return paths


def _load_pixels(path):
    """PNG -> H x W x 4 float32, rows top-down."""
    image = bpy.data.images.load(path, check_existing=False)
    try:
        width, height = image.size
        flat = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(flat)
    finally:
        bpy.data.images.remove(image)
    return flat.reshape(height, width, 4)[::-1].copy()


def _save_pixels(pixels, path):
    height, width = pixels.shape[:2]
    image = bpy.data.images.new("RGVFX_sheet_tmp", width, height, alpha=True)
    try:
        image.alpha_mode = "STRAIGHT"
        image.pixels.foreach_set(np.ascontiguousarray(pixels[::-1]).ravel())
        image.filepath_raw = path
        image.file_format = "PNG"
        image.save()
    finally:
        bpy.data.images.remove(image)


def pack_sheet(frame_paths, grid, out_path, pad_px=2, dilate_px=4, bg="rgba"):
    """Pack rendered frames into one flipbook sheet PNG (frame 0 top-left)."""
    frames = [_load_pixels(p) for p in frame_paths]
    report = rgvfx_sheet.fit_report(frames, bg=bg)
    sheet = rgvfx_sheet.pack_frames(frames, grid, pad_px=pad_px, bg=bg)
    if bg == "rgba" and dilate_px > 0:
        sheet = rgvfx_sheet.dilate_rgb(sheet, px=dilate_px)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    _save_pixels(sheet, out_path)
    return {"path": out_path, "size_px": int(sheet.shape[0]), "grid": int(grid),
            "frames": len(frames), "bg": bg,
            "max_extent_fraction": report["max_extent_fraction"]}


def run_job(job):
    """setup -> build -> render -> pack. The single entry point for MCP calls.

    job = {"effect_id", "element", "cfg": {...}, "out_dir", "grid",
           "file" (optional sheet file name), "pad_px"?, "dilate_px"?}
    """
    version = check_version()
    if not version["ok"]:
        return {"ok": False, "error": "blender_too_old", **version}
    element = job["element"]
    if element not in ELEMENTS:
        return {"ok": False, "error": f"unknown element {element!r}",
                "known": sorted(ELEMENTS)}
    grid = int(job["grid"])
    cfg = dict(job.get("cfg") or {})
    cfg["effect_id"] = job["effect_id"]
    cfg.setdefault("frames", grid * grid)
    if cfg["frames"] > grid * grid:
        return {"ok": False, "error": f"{cfg['frames']} frames do not fit a {grid}x{grid} grid"}

    scene_info = setup_scene(cfg)
    built = _build(element, cfg)
    file_name = job.get("file") or f"{element}_{grid}x{grid}.png"
    frames_dir = os.path.join(job["out_dir"], os.path.splitext(file_name)[0] + "_frames")
    paths = render_frames(frames_dir, effect_id=job["effect_id"])
    sheet = pack_sheet(paths, grid, os.path.join(job["out_dir"], file_name),
                       pad_px=int(job.get("pad_px", 2)),
                       dilate_px=int(job.get("dilate_px", 4)), bg=scene_info["bg"])
    return {"ok": True, "effect_id": job["effect_id"], "element": element,
            "blender": version["version"], "scene": scene_info["scene"],
            "objects": built["objects"], "frames_dir": frames_dir,
            "frames": len(paths), "sheet": sheet,
            "fits": sheet["max_extent_fraction"] <= SAFE_RADIUS + 0.02}
