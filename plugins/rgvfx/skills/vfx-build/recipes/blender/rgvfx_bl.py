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
    if engine != "CYCLES" and bpy.app.background:
        # Without a display EEVEE can abort the whole process (no exception to
        # catch), so background runs always use Cycles on the CPU.
        engine = "CYCLES"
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

def _fac(node):
    """Scalar output of a texture node ("Factor" in 4.x/5.x, "Fac" before)."""
    outs = node.outputs
    return outs["Factor"] if "Factor" in outs else outs["Fac"]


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

    # -- textures, vectors and cel helpers (used by the toon recipes) --

    def new(self, idname):
        return self.tree.nodes.new(idname)

    def vec(self, x=0.0, y=0.0, z=0.0):
        n = self.new("ShaderNodeCombineXYZ")
        for s, v in zip(n.inputs, (x, y, z)):
            self._feed(s, v)
        return n.outputs[0]

    def noise(self, vec, scale=1.0, detail=2.0, rough=0.5, w=None, lac=2.0,
              distortion=0.0, color=False):
        n = self.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D" if w is not None else "3D"
        n.noise_type = "FBM"
        n.normalize = True
        self.tree.links.new(vec, n.inputs["Vector"])
        if w is not None:
            self._feed(n.inputs["W"], w)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Lacunarity"].default_value = lac
        n.inputs["Distortion"].default_value = distortion
        return n.outputs["Color"] if color else _fac(n)

    def voronoi(self, vec, scale=1.0, feature="F1", w=None, randomness=1.0, smoothness=1.0):
        n = self.new("ShaderNodeTexVoronoi")
        n.voronoi_dimensions = "4D" if w is not None else "3D"
        n.feature = feature
        n.distance = "EUCLIDEAN"
        self.tree.links.new(vec, n.inputs["Vector"])
        if w is not None:
            self._feed(n.inputs["W"], w)
        n.inputs["Scale"].default_value = scale
        n.inputs["Randomness"].default_value = randomness
        if feature == "SMOOTH_F1":
            n.inputs["Smoothness"].default_value = smoothness
        return n.outputs["Distance"]

    def white(self, a, b=0.0):
        """Uniform random 0..1 from two scalars (2D white noise)."""
        n = self.new("ShaderNodeTexWhiteNoise")
        n.noise_dimensions = "2D"
        self.tree.links.new(self.vec(a, b, 0.0), n.inputs["Vector"])
        return n.outputs["Value"]

    def floor(self, a): return self.math("FLOOR", a)
    def fract(self, a): return self.math("FRACT", a)
    def step(self, edge, x): return self.math("GREATER_THAN", x, edge)   # 1 if x > edge
    def lerp(self, a, b, k): return self.add(a, self.mul(self.sub(b, a), k))
    def wrap(self, a, lo, hi): return self.math("WRAP", a, hi, lo)        # WRAP(value, max, min)

    def vadd(self, a, b):
        n = self.new("ShaderNodeVectorMath"); n.operation = "ADD"
        self.tree.links.new(a, n.inputs[0]); self.tree.links.new(b, n.inputs[1])
        return n.outputs[0]

    def vscale(self, a, k):
        n = self.new("ShaderNodeVectorMath"); n.operation = "SCALE"
        self.tree.links.new(a, n.inputs[0]); self._feed(n.inputs["Scale"], k)
        return n.outputs[0]

    def vsub_const(self, a, c):
        n = self.new("ShaderNodeVectorMath"); n.operation = "SUBTRACT"
        self.tree.links.new(a, n.inputs[0]); n.inputs[1].default_value = (c, c, c)
        return n.outputs[0]

    # piecewise-linear value noise: true zig-zag (straight segments between random knots)
    def jag(self, xs, seed, period=None):
        i = self.floor(xs)
        fr = self.sub(xs, i)
        i1 = self.add(i, 1.0)
        if period:                      # tile: knot K == knot 0
            i = self.math("FLOORED_MODULO", i, float(period))
            i1 = self.math("FLOORED_MODULO", i1, float(period))
        return self.lerp(self.white(i, seed), self.white(i1, seed), fr)

    def cyl(self, u, features, z, x_off=0.0):
        """u in 0..1 wrapped on a circle whose circumference = `features` noise units."""
        rad = features / TWO_PI
        a = self.mul(u, TWO_PI)
        return self.vec(self.add(self.mul(self.cos(a), rad), x_off), self.mul(self.sin(a), rad), z)

    def levels(self, d, edges, values, soft=0.02):
        """Posterise: sum of hard steps -> flat cel bands."""
        out, prev = 0.0, 0.0
        for e, val in zip(edges, values):
            out = self.add(out, self.mul(self.smooth(e, e + soft, d), val - prev))
            prev = val
        return out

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
# Toon and tiling recipes. Each one was rendered headless (Cycles, CPU) and
# inspected; tiling and looping were measured on pixels. They only use Math,
# Noise, Voronoi (3D) and White Noise nodes, so no GPU is needed.
#   cfg.seed  varies the shape        cfg.hold  holds each drawing N frames
# --------------------------------------------------------------------------

def _uv(g, x, y):
    return g.mul(g.add(x, 1.0), 0.5), g.mul(g.add(y, 1.0), 0.5)


def _polar(g, x, y):
    th = g.math("ARCTAN2", y, x)
    return th, g.add(g.div(th, TWO_PI), 0.5)          # theta, a in 0..1


def _on_twos(g, f, hold=2):
    return g.floor(g.div(g.sub(f, 1.0), float(hold)))  # 0,0,1,1,2,2...


# ---------------- tiling scroll textures (tile along U, engine scrolls them) -------------
def _i_tile_streaks(g, c, x, y, r, t, tl, f):
    u, v = _uv(g, x, y)
    n = g.noise(g.cyl(u, 3.0, g.mul(v, 14.0), c.get("seed", 0.0)), detail=3.0, rough=0.55)
    prof = g.pow(g.sin(g.mul(v, math.pi)), 0.8)
    return g.mul(g.add(g.mul(g.smooth(0.52, 0.62, n), 0.5), g.mul(g.smooth(0.62, 0.70, n), 0.5)), prof)


def _i_tile_bands(g, c, x, y, r, t, tl, f):
    u, v = _uv(g, x, y)
    n = g.noise(g.cyl(u, 2.0, g.mul(v, 3.0)), detail=4.0, rough=0.6)
    return g.mul(g.levels(n, (0.42, 0.52, 0.62), (0.35, 0.7, 1.0)), g.smooth(0.0, 0.2, g.sin(g.mul(v, math.pi))))


def _i_tile_caustic(g, c, x, y, r, t, tl, f):
    u, v = _uv(g, x, y)
    p = g.cyl(u, 4.0, g.mul(v, 4.0))
    warp = g.vscale(g.vsub_const(g.noise(p, scale=1.2, detail=1.0, color=True), 0.5), 0.7)
    p = g.vadd(p, warp)
    line = g.pow(g.inv(g.smooth(0.0, 0.22, g.voronoi(p, 1.0, "DISTANCE_TO_EDGE"))), 3.0)   # thin bright web
    fill = g.mul(g.pow(g.voronoi(p, 1.0, "F1"), 3.0), 0.5)                                   # faint glow toward cell borders
    return g.clamp01(g.add(line, fill))


def _i_trail_fire(g, c, x, y, r, t, tl, f):      # head at u=1, tail erodes toward u=0 (Trail/Stretch)
    u, v = _uv(g, x, y)
    p = g.vec(g.mul(u, 3.0), g.mul(v, 7.0), c.get("seed", 0.0))
    n = g.noise(p, detail=3.0, rough=0.6, distortion=0.6)
    half = g.add(g.mul(g.pow(u, 0.6), 0.42), 0.03)
    prof = g.clamp01(g.inv(g.div(g.abs(g.sub(v, 0.5)), half)))
    dens = g.mul(prof, g.add(0.15, g.mul(n, 1.5)))
    thr = g.mul(g.pow(g.inv(u), 1.5), 0.75)
    body = g.smooth(thr, g.add(thr, 0.05), dens)
    core = g.smooth(g.add(thr, 0.28), g.add(thr, 0.33), dens)
    return g.mul(g.add(g.mul(body, 0.55), g.mul(core, 0.45)), g.smooth(1.0, 0.97, u))


# ---------------- toon fire loop (exact loop: integer number of scroll periods) -----------
def _i_toon_fire(g, c, x, y, r, t, tl, f):
    step_tl = tl
    if c.get("hold", 1) > 1:                       # animate on 2s / 3s
        n_fr = float(c.get("frames", 16))
        step_tl = g.div(g.mul(_on_twos(g, f, c["hold"]), float(c["hold"])), n_fr)

    def layer(sx, fy, periods, xoff):
        ph = g.mul(g.sub(g.div(y, 2.0), g.mul(step_tl, float(periods))), TWO_PI)
        rad = fy / TWO_PI
        return g.noise(g.vec(g.add(g.mul(x, sx), xoff), g.mul(g.cos(ph), rad), g.mul(g.sin(ph), rad)),
                       detail=2.0, rough=0.5)
    na, nb = layer(1.6, 3.0, 1, 0.0), layer(3.2, 5.0, 2, 7.3)
    n = g.add(g.mul(na, 0.6), g.mul(nb, 0.4))
    h = g.clamp01(g.div(g.add(y, 0.8), 1.6))                       # 0 base .. 1 tip
    xs = g.add(x, g.mul(g.mul(g.sub(nb, 0.5), 0.35), h))           # sideways wobble grows with height
    wdt = g.add(g.mul(g.pow(g.inv(h), 0.7), 0.42), 0.02)
    body = g.clamp01(g.inv(g.pow(g.div(g.abs(xs), wdt), 2.0)))
    dens = g.add(g.mul(body, g.inv(g.mul(h, 0.55))), g.mul(g.sub(n, 0.5), g.add(0.5, g.mul(h, 1.3))))
    dens = g.mul(dens, g.mul(g.smooth(0.0, 0.1, h), body))
    return g.levels(dens, (0.16, 0.36, 0.56), (0.4, 0.7, 1.0), soft=0.015)


# ---------------- toon smoke puff one-shot, two-tone via offset-mask ----------------------
def _i_toon_smoke(g, c, x, y, r, t, tl, f):
    coords = g.tree.nodes.get("rgvfx_coords").outputs["Object"]
    seed = float(c.get("seed", 0.0))

    def dens(dx, dy):
        m = g.new("ShaderNodeMapping")
        m.inputs["Location"].default_value = (dx, dy, 0.0)
        g.tree.links.new(coords, m.inputs["Vector"])
        m.inputs["Location"].default_value = (dx, dy, 0.0)
        zt = g.new("ShaderNodeVectorMath"); zt.operation = "ADD"
        g.tree.links.new(m.outputs[0], zt.inputs[0]); g.tree.links.new(g.vec(0.0, 0.0, g.add(g.mul(t, 0.35), seed)), zt.inputs[1])
        blobs = g.inv(g.voronoi(zt.outputs[0], 2.3, "SMOOTH_F1", smoothness=0.5))
        sp = g.new("ShaderNodeSeparateXYZ"); g.tree.links.new(m.outputs[0], sp.inputs[0])
        rr = g.sqrt(g.add(g.mul(sp.outputs[0], sp.outputs[0]), g.mul(sp.outputs[1], sp.outputs[1])))
        grow = g.add(0.55, g.mul(g.inv(g.pow(g.inv(t), 3.0)), 0.3))
        base = g.inv(g.smooth(0.2, 1.0, g.div(rr, grow)))
        return g.mul(base, g.add(0.35, g.mul(blobs, 1.0)))
    thr = g.add(0.22, g.mul(g.pow(t, 1.6), 0.6))
    mask = g.smooth(thr, g.add(thr, 0.02), dens(0.0, 0.0))
    lit = g.smooth(thr, g.add(thr, 0.02), dens(0.09, -0.09))       # sample shifted away from light
    return g.mul(mask, g.add(0.55, g.mul(lit, 0.45)))


# ---------------- lightning ----------------------------------------------------------------
def _bolt(g, d, w, glow):
    core = g.inv(g.smooth(g.mul(w, 0.5), w, d))
    halo = g.mul(g.pow(g.div(glow, g.add(d, glow)), 3.0), 0.4)
    return g.max(core, g.mul(halo, g.smooth(0.0, 0.004, w)))


def _i_lightning(g, c, x, y, r, t, tl, f):
    # Drawn lightning is redrawn on every frame (hold 1) and flickers through
    # blank cells: every fourth cell from the third on is left empty.
    seed = g.add(_on_twos(g, f, c.get("hold", 1)), float(c.get("seed", 0.0)) * 13.0)
    idx = g.sub(f, 1.0)
    m4 = g.sub(idx, g.mul(g.floor(g.div(idx, 4.0)), 4.0))
    shown = g.inv(g.mul(g.mul(g.step(1.5, m4), g.step(m4, 2.5)), g.step(1.5, idx))) \
        if c.get("blank", True) else 1.0
    u = g.div(g.add(x, 0.82), 1.64)
    inside = g.mul(g.step(0.0, u), g.step(u, 1.0))
    env = g.mul(g.smooth(0.0, 0.18, u), g.smooth(0.0, 0.18, g.inv(u)))
    disp = g.mul(env, g.add(g.add(
        g.mul(g.sub(g.jag(g.mul(u, 6.0), seed), 0.5), 0.55),
        g.mul(g.sub(g.jag(g.mul(u, 17.0), g.add(seed, 31.0)), 0.5), 0.16)),
        g.mul(g.sub(g.jag(g.mul(u, 43.0), g.add(seed, 57.0)), 0.5), 0.05)))
    flick = g.add(0.45, g.mul(g.white(seed, 3.0), 0.55))
    amp = g.mul(g.pow(g.inv(t), 0.8), flick)
    w = g.mul(amp, 0.035)
    main = g.mul(_bolt(g, g.abs(g.sub(y, disp)), w, 0.025), g.smooth(0.0, 0.06, g.mul(u, g.inv(u))))

    def branch(u0, u1, k):
        ub = g.div(g.sub(u, u0), u1 - u0)
        m = g.mul(g.step(0.0, ub), g.step(ub, 1.0))
        sgn = g.sub(g.mul(g.step(0.5, g.white(seed, 11.0 + k)), 2.0), 1.0)
        db = g.add(disp, g.add(g.mul(g.mul(ub, 0.38), sgn),
                               g.mul(g.mul(g.smooth(0.0, 0.3, ub), 0.22),
                                     g.sub(g.jag(g.mul(ub, 5.0), g.add(seed, 77.0 + k)), 0.5))))
        wb = g.mul(g.mul(w, 0.6), g.inv(g.clamp01(ub)))
        return g.mul(_bolt(g, g.abs(g.sub(y, db)), wb, 0.02), m)
    out = g.max(main, g.max(branch(0.30, 0.72, 0.0), branch(0.52, 0.95, 5.0)))
    return g.mul(g.mul(g.mul(out, inside), g.smooth(0.0, 0.02, amp)), shown)


def _i_lightning_tile(g, c, x, y, r, t, tl, f):   # tiles in U for Beam TextureMode=Wrap
    seed = g.add(_on_twos(g, f, 1), float(c.get("seed", 0.0)) * 13.0)
    u, v = _uv(g, x, y)
    disp = g.add(g.mul(g.sub(g.jag(g.mul(u, 6.0), seed, period=6), 0.5), 0.5),
                 g.mul(g.sub(g.jag(g.mul(u, 18.0), g.add(seed, 31.0), period=18), 0.5), 0.14))
    return _bolt(g, g.abs(g.sub(y, disp)), 0.035, 0.035)


# ---------------- anime focus / speed lines --------------------------------------------------
def _i_speed_lines(g, c, x, y, r, t, tl, f):
    n_w = float(c.get("lines", 56))
    seed = _on_twos(g, f, c.get("hold", 2))
    th, a = _polar(g, x, y)
    idx = g.math("FLOORED_MODULO", g.floor(g.mul(a, n_w)), n_w)
    fr = g.fract(g.mul(a, n_w))
    present = g.step(0.4, g.white(idx, seed))
    r0 = g.add(0.30, g.mul(g.white(idx, g.add(seed, 11.0)), 0.45))
    hw = g.mul(g.mul(g.add(0.15, g.mul(g.white(idx, g.add(seed, 23.0)), 0.33)), g.smooth(0.0, 1.0, g.div(g.sub(r, r0), 0.9))), 1.0)
    edge = g.sub(hw, g.abs(g.sub(fr, 0.5)))
    aa = g.div(0.006, g.mul(g.max(r, 0.05), TWO_PI / n_w))  # ~constant-pixel AA in wedge units
    return g.mul(g.mul(g.smooth(0.0, aa, edge), present), g.step(r0, r))


# ---------------- ground crack + scorch ------------------------------------------------------
def _i_ground_crack(g, c, x, y, r, t, tl, f):
    coords = g.tree.nodes.get("rgvfx_coords").outputs["Object"]
    seed = float(c.get("seed", 0.0))
    m = g.new("ShaderNodeMapping"); m.inputs["Location"].default_value = (seed * 3.1, seed * 1.7, 0)
    g.tree.links.new(coords, m.inputs["Vector"])
    nc = g.noise(m.outputs[0], scale=2.0, detail=2.0, color=True)
    p = g.vadd(m.outputs[0], g.vscale(g.vsub_const(nc, 0.5), 0.45))
    d = g.voronoi(p, 2.4, "DISTANCE_TO_EDGE")
    nf = g.noise(m.outputs[0], scale=3.0, detail=2.0)
    reach = g.add(g.mul(g.inv(g.pow(g.inv(t), 3.0)), 0.8), g.mul(g.sub(nf, 0.5), 0.5))
    w = g.mul(g.clamp01(g.sub(reach, r)), 0.11)                    # widest at centre, hair-thin at tips
    crack = g.mul(g.inv(g.smooth(g.mul(w, 0.5), g.add(w, 0.004), d)), g.smooth(0.0, 0.01, w))
    return crack


def _i_scorch(g, c, x, y, r, t, tl, f):
    coords = g.tree.nodes.get("rgvfx_coords").outputs["Object"]
    n = g.noise(coords, scale=2.5, detail=4.0, rough=0.65)
    th, a = _polar(g, x, y)
    rays = g.noise(g.vec(g.mul(g.cos(th), 2.5), g.mul(g.sin(th), 2.5), 0.0), detail=2.0)   # angular streak noise
    edge = g.add(r, g.add(g.mul(g.sub(n, 0.5), 0.35), g.mul(g.sub(rays, 0.5), 0.5)))
    return g.pow(g.inv(g.smooth(0.15, 0.8, edge)), 1.3)


# ---------------- rings ------------------------------------------------------------------------
def _i_ring_toon(g, c, x, y, r, t, tl, f):
    th, a = _polar(g, x, y)
    cx, sy = g.cos(th), g.sin(th)
    ease = g.inv(g.pow(g.inv(t), 3.0))
    rad = g.add(0.18, g.mul(ease, 0.66))
    thick = g.sub(0.22, g.mul(t, 0.14))
    na = g.noise(g.vec(g.mul(cx, 2.2), g.mul(sy, 2.2), g.mul(r, 1.5)), detail=2.0, w=c.get("seed", 0.0))
    streak = g.noise(g.vec(g.mul(cx, 9.0), g.mul(sy, 9.0), g.mul(r, 0.6)), detail=1.0)
    d = g.sub(r, rad)
    outer = g.inv(g.smooth(-0.008, 0.0, d))                         # crisp leading edge
    inner = g.smooth(-1.0, -0.2, g.div(d, thick))                   # inside falloff
    body = g.mul(outer, g.smooth(g.sub(0.75, g.mul(streak, 0.5)), g.sub(0.8, g.mul(streak, 0.5)), inner))
    gaps = g.smooth(g.mul(g.pow(t, 1.5), 0.75), g.add(g.mul(g.pow(t, 1.5), 0.75), 0.03), na)
    rim = g.mul(outer, g.smooth(-0.3, -0.25, g.div(d, thick)))
    return g.mul(g.add(g.mul(body, 0.6), g.mul(rim, 0.4)), gaps)


def _i_ripple_loop(g, c, x, y, r, t, tl, f):
    k = float(c.get("rings", 3))
    s = g.sin(g.mul(g.sub(g.mul(r, k), tl), TWO_PI))
    return g.mul(g.smooth(0.55, 0.62, s), g.mul(g.smooth(0.88, 0.45, r), g.smooth(0.05, 0.25, r)))


# ---------------- glint --------------------------------------------------------------------------
def _i_glint(g, c, x, y, r, t, tl, f):
    # starts and ends small but visible, so a 4-frame sheet wastes no cell
    amp = g.sin(g.mul(g.add(g.mul(g.clamp01(t), 0.8), 0.1), math.pi))
    s = g.add(g.mul(amp, 0.85), 0.001)

    def astroid(a, b, size):
        val = g.pow(g.add(g.sqrt(g.abs(a)), g.sqrt(g.abs(b))), 2.0)     # (|x|^.5+|y|^.5)^2 = size on the edge
        return g.inv(g.smooth(g.mul(size, 0.82), size, val))
    c45 = math.sqrt(0.5)
    xr, yr = g.mul(g.add(x, y), c45), g.mul(g.sub(y, x), c45)
    return g.max(astroid(x, y, s), g.mul(astroid(xr, yr, g.mul(s, 0.45)), 0.8))


# ---------------- magic circle -----------------------------------------------------------------
def _i_magic_circle(g, c, x, y, r, t, tl, f):
    th, a = _polar(g, x, y)
    aa = 0.008

    def band(center, half):
        return g.inv(g.smooth(half, half + aa, g.abs(g.sub(r, center))))

    def polygon(n, circ, rot, half):
        seg = TWO_PI / n
        loc = g.sub(g.math("FLOORED_MODULO", g.add(th, rot), seg), seg / 2.0)
        dist = g.mul(r, g.cos(loc))                                   # = apothem on the edge
        return g.inv(g.smooth(half, half + aa, g.abs(g.sub(dist, circ * math.cos(math.pi / n)))))
    out = g.max(band(0.86, 0.012), g.max(band(0.79, 0.005), band(0.58, 0.008)))
    out = g.max(out, band(0.20, 0.006))
    ticks = g.mul(g.step(g.fract(g.mul(a, 48.0)), 0.18), g.mul(g.step(0.79, r), g.step(r, 0.86)))
    out = g.max(out, ticks)
    out = g.max(out, g.max(polygon(3, 0.58, 0.0, 0.006), polygon(3, 0.58, math.pi / 3.0, 0.006)))
    out = g.max(out, polygon(4, 0.20, 0.0, 0.005))
    # pseudo-rune ring: 18 glyph cells, each a 4x5 random bit grid with a blank column
    n_g = 18.0
    cu = g.mul(g.fract(g.mul(a, n_g)), 5.0)
    cv = g.mul(g.div(g.sub(r, 0.63), 0.12), 5.0)
    bit = g.step(0.45, g.white(g.add(g.mul(g.floor(g.mul(a, n_g)), 7.0), g.floor(cu)), g.add(g.floor(cv), float(c.get("seed", 0.0)))))
    cell = g.mul(g.mul(g.step(1.0, cu), g.mul(g.step(0.0, cv), g.step(cv, 5.0))),
                 g.mul(g.step(0.12, g.fract(cu)), g.step(0.12, g.fract(cv))))
    out = g.max(out, g.mul(bit, cell))
    wipe = g.smooth(g.sub(a, 0.03), a, g.sub(g.mul(t, 1.7), 0.04))                # angular reveal, done at t=0.64
    return g.mul(out, wipe)


# ---------------- impact splat -------------------------------------------------------------------
def _i_impact_splat(g, c, x, y, r, t, tl, f):
    n_w = float(c.get("spikes", 16))
    seed = g.add(_on_twos(g, f, c.get("hold", 1)), float(c.get("seed", 0.0)) * 7.0)
    th, a = _polar(g, x, y)
    wob = g.noise(g.vec(g.mul(g.cos(th), 1.5), g.mul(g.sin(th), 1.5), seed), detail=1.0)
    a2 = g.add(a, g.mul(g.sub(wob, 0.5), 0.06))
    idx = g.math("FLOORED_MODULO", g.floor(g.mul(a2, n_w)), n_w)
    tri = g.inv(g.mul(g.abs(g.sub(g.fract(g.mul(a2, n_w)), 0.5)), 2.0))
    ln = g.pow(g.white(idx, seed), 2.0)
    ease = g.inv(g.pow(g.inv(t), 2.5))
    r0 = g.add(0.22, g.mul(ease, 0.28))
    edge = g.add(r0, g.mul(g.mul(ln, g.pow(tri, 0.8)), g.add(0.25, g.mul(ease, 0.12))))
    solid = g.smooth(0.0, 0.012, g.sub(edge, r))
    hole = g.mul(r0, g.mul(g.smooth(0.1, 1.0, t), 1.2))          # hollow grows past r0 -> only spike tips survive
    hollow = g.smooth(0.0, 0.012, g.sub(r, g.mul(hole, g.add(0.8, g.mul(wob, 0.4)))))
    return g.mul(solid, hollow)


# ---------------- exact 4D loop aura noise ---------------------------------------------------------
def _i_aura_loop(g, c, x, y, r, t, tl, f):
    rt = float(c.get("loop_radius", 0.35))
    ang = g.mul(tl, TWO_PI)
    n = g.noise(g.vec(g.mul(x, 2.2), g.mul(y, 2.2), g.mul(g.cos(ang), rt)), detail=3.0, rough=0.55,
                w=g.mul(g.sin(ang), rt))
    base = g.inv(g.smooth(0.1, 0.9, r))
    return g.levels(g.mul(base, g.add(0.4, n)), (0.3, 0.45, 0.6), (0.35, 0.7, 1.0))


ELEMENTS.update({
    "tile_streaks": _i_tile_streaks,
    "tile_bands": _i_tile_bands,
    "tile_caustic": _i_tile_caustic,
    "trail_fire": _i_trail_fire,
    "toon_fire": _i_toon_fire,
    "toon_smoke": _i_toon_smoke,
    "lightning": _i_lightning,
    "lightning_tile": _i_lightning_tile,
    "speed_lines": _i_speed_lines,
    "ground_crack": _i_ground_crack,
    "scorch": _i_scorch,
    "ring_toon": _i_ring_toon,
    "ripple_loop": _i_ripple_loop,
    "glint": _i_glint,
    "magic_circle": _i_magic_circle,
    "impact_splat": _i_impact_splat,
    "aura_loop": _i_aura_loop,
})

# Elements that fill the whole cell on purpose: no safe-radius mask, no fit check.
FULL_CELL = {"tile_streaks", "tile_bands", "tile_caustic", "trail_fire", "lightning_tile",
             "speed_lines"}
# Elements that tile along U: packed without padding so the wrap stays seamless.
TILING = {"tile_streaks", "tile_bands", "tile_caustic", "lightning_tile"}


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

    cfg = dict(cfg, frames=frames)
    intensity = ELEMENTS[element](g, cfg, x, y, r, t, tl, f)
    if element in FULL_CELL:
        intensity = g.clamp01(intensity)
    else:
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
                       pad_px=int(job.get("pad_px", 0 if element in TILING else 2)),
                       dilate_px=int(job.get("dilate_px", 4)), bg=scene_info["bg"])
    return {"ok": True, "effect_id": job["effect_id"], "element": element,
            "blender": version["version"], "scene": scene_info["scene"],
            "objects": built["objects"], "frames_dir": frames_dir,
            "frames": len(paths), "sheet": sheet,
            "engine": scene_info["engine"],
            "fits": element in FULL_CELL or sheet["max_extent_fraction"] <= SAFE_RADIUS + 0.02}
