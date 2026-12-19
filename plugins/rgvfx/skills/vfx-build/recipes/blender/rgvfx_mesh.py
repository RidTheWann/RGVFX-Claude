"""RGVFX mesh recipes for Blender: VFX meshes as FBX files for Roblox MeshParts.

Every shape is a deformed grid written directly as vertex, face and UV arrays (no
modifiers, no construction operators), so the result is the same in every Blender
version. UVs stay a 0..1 strip with U along the flow (the swing, the travel, the
direction a texture runs) and V across it. Vertex alpha in the colour attribute
"Col" softens the tips of slashes and ribbons.

Shapes are built in a scene of their own (RGVFX_<effect_id>), exported, and removed
again: the user's scene is never touched.

    import rgvfx_mesh
    report = rgvfx_mesh.run_mesh_job({"effect_id": "fire_slash", "mesh": "slash_arc",
                                      "params": {"sweep_deg": 150}, "out_dir": "...",
                                      "file": "arc.fbx"})

Verified with the bpy 5.3.1 module in background mode: every shape exports, and a
re-import gives the same counts, UVs in 0..1 and the vertex-alpha ramp intact.
"""
import inspect
import json
import math
import os
import random

import bpy
import bmesh

_TARGET = [None]   # collection that new shapes are linked into

TAU = 2.0 * math.pi


# --------------------------------------------------------------------------
# Core: grid -> mesh
# --------------------------------------------------------------------------

def grid_mesh(name, nu, nv, pos, uv=None, alpha=None, wrap_u=False):
    """Build a quad grid of nu x nv cells.

    pos(u, v)   -> (x, y, z)        u, v in 0..1
    uv(u, v)    -> (U, V)           default identity (0..1 strip)
    alpha(u, v) -> 0..1             stored in colour attribute "Col" (A)
    wrap_u      : geometry is closed along u. Vertices are NOT merged at the
                  seam (u=0 and u=1 keep separate verts) so the UV strip can
                  reach exactly 1.0 without a stretched wrap-around quad.
    """
    uv = uv or (lambda u, v: (u, v))
    verts, uvs, alphas = [], [], []
    for j in range(nv + 1):
        v = j / nv
        for i in range(nu + 1):
            u = i / nu
            verts.append(pos(u, v))
            uvs.append(uv(u, v))
            alphas.append(1.0 if alpha is None else alpha(u, v))
    row = nu + 1
    faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * row + i
            faces.append((a, a + 1, a + 1 + row, a + row))
    return _finish(name, verts, faces, uvs, alphas)


def _finish(name, verts, faces, uvs, alphas=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="UVMap")
    col = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    for loop in me.loops:
        vi = loop.vertex_index
        layer.data[loop.index].uv = uvs[vi]
        a = 1.0 if alphas is None else alphas[vi]
        col.data[loop.index].color = (1.0, 1.0, 1.0, a)
    for poly in me.polygons:
        poly.use_smooth = smooth
    me.update()
    me.validate()
    ob = bpy.data.objects.new(name, me)
    _TARGET[0].objects.link(ob)
    return ob


def _ends_alpha(fade=0.15):
    """Vertex alpha 0 at both U ends, 1 in the middle (soft tips)."""
    def f(u, v):
        return max(0.0, min(1.0, min(u, 1.0 - u) / fade))
    return f


# --------------------------------------------------------------------------
# (a) crescent / slash arc strip, tapered ends. Pivot = arc centre.
# --------------------------------------------------------------------------

def slash_arc(name="vfx_slash", sweep_deg=160.0, radius=3.0, width=1.0,
              nu=24, nv=2, taper_pow=0.6, tip_width=0.0, cup=0.25,
              asym=0.35):
    """u = 0 tail .. 1 leading tip along the swing; v = 0 inner .. 1 outer.

    asym shifts the widest point toward the leading end (experts' slashes
    are never symmetric: fat head, long thin tail).
    cup lifts the inner edge so the crescent reads from a low camera.
    """
    sweep = math.radians(sweep_deg)

    def taper(u):
        # remap u so the peak of sin() sits at 0.5 + asym/2
        k = math.log(0.5) / math.log(0.5 + asym * 0.5)
        return tip_width + (1.0 - tip_width) * math.sin(math.pi * (u ** k)) ** taper_pow

    def pos(u, v):
        th = math.pi / 2 + sweep / 2 - u * sweep          # clockwise swing
        w = width * taper(u)
        r = radius + (v - 1.0) * w                         # outer edge stays on the radius
        z = cup * w * (1.0 - v)
        return (r * math.cos(th), r * math.sin(th), z)

    return grid_mesh(name, nu, nv, pos, alpha=_ends_alpha(0.12))


# --------------------------------------------------------------------------
# (b) ring / annulus (flat shockwave disc). Pivot = centre, on the ground.
# --------------------------------------------------------------------------

def ring(name="vfx_ring", r_in=0.6, r_out=1.0, nu=32, nv=1, radial_u=False):
    """Default: U around the ring, V inner->outer.
    radial_u=True: U inner->outer (texture scrolls outward = shockwave)."""
    def pos(u, v):
        th = TAU * u
        r = r_in + (r_out - r_in) * v
        return (r * math.cos(th), r * math.sin(th), 0.0)
    uv = (lambda u, v: (v, u)) if radial_u else None
    return grid_mesh(name, nu, nv, pos, uv=uv, wrap_u=True)


# --------------------------------------------------------------------------
# (c) dome: hemisphere band. Pivot = centre of the base.
# --------------------------------------------------------------------------

def dome(name="vfx_dome", radius=1.0, lat0_deg=0.0, lat1_deg=90.0, nu=24, nv=6,
         flow_up=True):
    """flow_up: U runs base->top (a texture scrolled in U climbs the dome),
    V around. Otherwise U around, V up."""
    a0, a1 = math.radians(lat0_deg), math.radians(lat1_deg)

    def pos(u, v):
        th = TAU * u
        ph = a0 + (a1 - a0) * v
        return (radius * math.cos(ph) * math.cos(th),
                radius * math.cos(ph) * math.sin(th),
                radius * math.sin(ph))
    uv = (lambda u, v: (v, u)) if flow_up else None
    return grid_mesh(name, nu, nv, pos, uv=uv, wrap_u=True)


# --------------------------------------------------------------------------
# (d) cone / spike. Pivot = base centre, tip at +Z.
# --------------------------------------------------------------------------

def spike(name="vfx_spike", radius=0.35, height=2.0, nu=8, nv=3, power=1.4,
          flow_up=True):
    def pos(u, v):
        th = TAU * u
        r = radius * (1.0 - v) ** power
        return (r * math.cos(th), r * math.sin(th), height * v)
    uv = (lambda u, v: (v, u)) if flow_up else None
    return grid_mesh(name, nu, nv, pos, uv=uv, wrap_u=True)


# --------------------------------------------------------------------------
# (e) tornado: tapered cylinder, geometric twist + sheared UVs.
# --------------------------------------------------------------------------

def tornado(name="vfx_tornado", r_bottom=0.25, r_top=1.2, height=3.0,
            nu=24, nv=8, power=1.6, bulge=0.12, twist_turns=0.25,
            uv_shear=1.0):
    """U around (the direction the texture is scrolled / the mesh is spun),
    V bottom->top. uv_shear slants the texture into a spiral; because the
    unsheared strip is kept inside 0..1 the sheared U is scaled back by
    1/(1+shear) so UVs stay in range (texture must tile in U anyway)."""
    def pos(u, v):
        th = TAU * (u + twist_turns * v)
        r = r_bottom + (r_top - r_bottom) * v ** power + bulge * math.sin(math.pi * v)
        return (r * math.cos(th), r * math.sin(th), height * v)

    def uv(u, v):
        return ((u + uv_shear * v) / (1.0 + uv_shear), v)
    return grid_mesh(name, nu, nv, pos, uv=uv, wrap_u=True)


# --------------------------------------------------------------------------
# (f) helix ribbon. Pivot = axis base.
# --------------------------------------------------------------------------

def helix_ribbon(name="vfx_helix", turns=2.0, r0=0.9, r1=0.5, height=2.5,
                 width=0.35, seg_per_turn=16, nv=1, taper_pow=0.5,
                 vertical=True):
    nu = max(2, int(round(seg_per_turn * turns)))

    def pos(u, v):
        th = TAU * turns * u
        r = r0 + (r1 - r0) * u
        w = width * math.sin(math.pi * u) ** taper_pow
        off = (v - 0.5) * w
        if vertical:                       # ribbon stands up (width along Z)
            return (r * math.cos(th), r * math.sin(th), height * u + off)
        return ((r + off) * math.cos(th), (r + off) * math.sin(th), height * u)
    return grid_mesh(name, nu, nv, pos, alpha=_ends_alpha(0.1))


# --------------------------------------------------------------------------
# (g) low-poly shard: irregular bipyramid. Pivot = centroid. Flat shaded.
# --------------------------------------------------------------------------

def shard(name="vfx_shard", sides=4, length=1.0, radius=0.28, seed=1,
          jitter=0.35, flatten=0.55, mid=0.4):
    rng = random.Random(seed)
    top = (0.0, 0.0, length * (1.0 - mid))
    bot = (0.0, 0.0, -length * mid)
    belt = []
    for i in range(sides):
        th = TAU * (i + rng.uniform(-jitter, jitter) * 0.5) / sides
        r = radius * (1.0 + rng.uniform(-jitter, jitter))
        belt.append((r * math.cos(th), r * math.sin(th) * flatten,
                     length * rng.uniform(-0.12, 0.12)))
    # unique verts per face corner (flat shading + per-face UV islands)
    verts, faces, uvs = [], [], []
    for i in range(sides):
        a, b = belt[i], belt[(i + 1) % sides]
        u0, u1 = i / sides, (i + 1) / sides
        for apex, v_apex, flip in ((top, 1.0, False), (bot, 0.0, True)):
            base = len(verts)
            verts += [a, b, apex]
            uvs += [(u0, 0.5), (u1, 0.5), ((u0 + u1) * 0.5, v_apex)]
            faces.append((base + 1, base, base + 2) if flip else (base, base + 1, base + 2))
    ob = _finish(name, verts, faces, uvs, smooth=False)
    # recentre on the centroid so tumbling looks right
    me = ob.data
    n = len(me.vertices)
    c = [sum(v.co[k] for v in me.vertices) / n for k in range(3)]
    for v in me.vertices:
        v.co = (v.co[0] - c[0], v.co[1] - c[1], v.co[2] - c[2])
    me.update()
    return ob



def ring_radial(name="vfx_ring_radial", r_in=0.6, r_out=1.0, nu=32, nv=1):
    """A ring whose U runs inner -> outer: a texture scrolled in U travels outward."""
    return ring(name, r_in=r_in, r_out=r_out, nu=nu, nv=nv, radial_u=True)


MESHES = {
    "slash_arc": slash_arc,
    "ring": ring,
    "ring_radial": ring_radial,
    "dome": dome,
    "spike": spike,
    "tornado": tornado,
    "helix_ribbon": helix_ribbon,
    "shard": shard,
}

FBX_ARGS = dict(
    use_selection=True,
    object_types={"MESH"},
    use_mesh_modifiers=True,
    mesh_smooth_type="OFF",
    use_triangles=True,
    colors_type="SRGB",
    prioritize_active_color=True,
    apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_UNITS",
    global_scale=1.0,
    axis_forward="-Z",
    axis_up="Y",
    bake_space_transform=False,
    add_leaf_bones=False,
    bake_anim=False,
    path_mode="AUTO",
    embed_textures=False,
)


def _params(fn, params):
    """Keep only the parameters the shape function accepts; report the rest."""
    try:
        names = set(inspect.signature(fn).parameters)
    except (TypeError, ValueError):
        names = set()
    used = {k: v for k, v in (params or {}).items() if k in names and k != "name"}
    ignored = sorted(k for k in (params or {}) if k not in used)
    return used, ignored


def measure(ob):
    me = ob.data
    us = [d.uv[0] for d in me.uv_layers.active.data]
    vs = [d.uv[1] for d in me.uv_layers.active.data]
    bm = bmesh.new()
    bm.from_mesh(me)
    tris = len(bm.calc_loop_triangles())
    degenerate = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    bm.free()
    pts = [v.co for v in me.vertices]
    return {
        "verts": len(me.vertices), "tris": tris, "degenerate_faces": degenerate,
        "uv_in_01": min(us) >= -1e-6 and max(us) <= 1 + 1e-6 and min(vs) >= -1e-6 and max(vs) <= 1 + 1e-6,
        "bbox_min": [round(min(p[k] for p in pts), 4) for k in range(3)],
        "bbox_max": [round(max(p[k] for p in pts), 4) for k in range(3)],
    }


def run_mesh_job(job):
    """Build one mesh and export it as FBX. Returns a JSON-safe report."""
    name = job.get("mesh")
    if name not in MESHES:
        return {"ok": False, "error": f"unknown mesh {name!r}", "known": sorted(MESHES)}
    out_dir = job["out_dir"]
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, job.get("file") or f"{name}.fbx")
    scene_name = "RGVFX_" + str(job.get("effect_id", "mesh"))
    scene = bpy.data.scenes.get(scene_name) or bpy.data.scenes.new(scene_name)
    coll = bpy.data.collections.new(scene_name + "_mesh")
    scene.collection.children.link(coll)
    _TARGET[0] = coll
    params, ignored = _params(MESHES[name], job.get("params"))
    ob = None
    try:
        ob = MESHES[name](**params)
        report = measure(ob)
        layer = scene.view_layers[0]
        with bpy.context.temp_override(scene=scene, view_layer=layer, active_object=ob,
                                       selected_objects=[ob]):
            for other in scene.objects:
                other.select_set(other == ob, view_layer=layer)
            layer.objects.active = ob
            result = bpy.ops.export_scene.fbx(filepath=path, **FBX_ARGS)
        report.update({"ok": "FINISHED" in result and os.path.exists(path), "file": path,
                       "bytes": os.path.getsize(path) if os.path.exists(path) else 0,
                       "mesh": name, "ignored_params": ignored})
        return report
    except Exception as exc:                       # reported, never raised to the caller
        return {"ok": False, "mesh": name, "error": repr(exc)}
    finally:
        if ob is not None:
            me = ob.data
            bpy.data.objects.remove(ob)
            if me.users == 0:
                bpy.data.meshes.remove(me)
        bpy.data.collections.remove(coll)
        _TARGET[0] = None


if __name__ == "__main__":
    import sys
    args = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    print(json.dumps(run_mesh_job(json.loads(args[0])) if args else sorted(MESHES)))
