"""Probe of Blender 5.3.1 shader-node facts used in blender_masters.md + three
tiny Cycles-CPU renders that measure expert claims (loop closure, AA edge, warp).
Run: python node_probe_verified.py"""
import bpy, math, json
import numpy as np
R = {"version": bpy.app.version_string}
bpy.ops.wm.read_factory_settings(use_empty=True)
mat = bpy.data.materials.new("p"); mat.use_nodes = True
nt = mat.node_tree
def probe(idname):
    try:
        n = nt.nodes.new(idname)
        d = {"in": [s.name for s in n.inputs], "out": [s.name for s in n.outputs]}
        for prop in ("noise_type", "interpolation_type", "data_type", "blend_type", "operation", "voronoi_dimensions", "gabor_type"):
            if hasattr(n, prop):
                d[prop] = [e.identifier for e in n.bl_rna.properties[prop].enum_items]
        if hasattr(n, "normalize"): d["normalize_default"] = n.normalize
        nt.nodes.remove(n); return d
    except Exception as e:
        return "MISSING: " + str(e)[:80]
for idn in ["ShaderNodeRadialTiling", "ShaderNodeTexGabor", "ShaderNodeRaycast", "ShaderNodeMix",
            "ShaderNodeMixRGB", "ShaderNodeShaderToRGB", "ShaderNodeTexNoise", "ShaderNodeMapRange",
            "ShaderNodeTexMusgrave", "ShaderNodeSeparateRGB", "ShaderNodeSeparateColor",
            "GeometryNodeRepeatInput", "GeometryNodeRepeatOutput", "NodeClosureInput", "NodeEvaluateClosure",
            "NodeCombineBundle", "ShaderNodeGetVectorComponent", "NodeGetVectorComponent",
            "GeometryNodeMenuSwitch", "ShaderNodeVectorMath", "ShaderNodeTexGradient"]:
    R[idn] = probe(idn)
cr = nt.nodes.new("ShaderNodeValToRGB")
R["ColorRamp.interpolation"] = [e.identifier for e in cr.color_ramp.bl_rna.properties["interpolation"].enum_items]
R["engines"] = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
R["view_transforms"] = [e.identifier for e in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] or "dynamic"
try: bpy.context.scene.view_settings.view_transform = "Standard"; R["Standard_ok"] = True
except Exception as e: R["Standard_ok"] = str(e)
R["material_props"] = {k: hasattr(mat, k) for k in ("blend_method", "surface_render_method", "use_transparency_overlap")}

# ---------- render harness: emission plane, ortho cam, Cycles CPU ----------
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.render.resolution_x = sc.render.resolution_y = 128; sc.render.resolution_percentage = 100
sc.render.film_transparent = False; sc.view_settings.view_transform = "Standard"
sc.cycles.use_denoising = False
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0, 0, 0)
me = bpy.data.meshes.new("pl"); me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)], [], [(0,1,2,3)])
ob = bpy.data.objects.new("pl", me); sc.collection.objects.link(ob); me.materials.append(mat)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 2.0
cam.location = (0, 0, 5); sc.collection.objects.link(cam); sc.camera = cam
def reset():
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0]); tc = nt.nodes.new("ShaderNodeTexCoord")
    return em, tc
def render(samples=1, filt=1.5):
    sc.cycles.samples = samples; sc.cycles.filter_width = filt
    p = "/tmp/claude-0/s/496732135787/scratchpad/probe.exr"
    sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p); a = np.array(im.pixels[:], dtype=np.float32).reshape(128, 128, 4)[:, :, 0].copy()
    bpy.data.images.remove(im); return a
def math_(op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    for s, v in zip(n.inputs, (a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): s.default_value = v
        else: nt.links.new(v, s)
    return n.outputs[0]

# (1) exact loop: 4D noise, XY = uv, (Z, W) = R*(cos, sin)(2*pi*phase)  vs linear W scroll
def noise_loop(phase, circular, radius=0.5):
    em, tc = reset()
    n = nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"; n.inputs["Scale"].default_value = 4
    a = 2 * math.pi * phase
    comb = nt.nodes.new("ShaderNodeCombineXYZ"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs[0], comb.inputs[0]); nt.links.new(sep.outputs[1], comb.inputs[1])
    if circular:
        comb.inputs[2].default_value = radius * math.cos(a); n.inputs["W"].default_value = radius * math.sin(a)
    else:
        n.inputs["W"].default_value = phase
    nt.links.new(comb.outputs[0], n.inputs["Vector"]); nt.links.new(n.outputs[0], em.inputs["Color"])
    return render()
c0, c1, ch, cq = noise_loop(0, True), noise_loop(1, True), noise_loop(0.5, True), noise_loop(1/16, True)
l0, l1 = noise_loop(0, False), noise_loop(1, False)
R["loop"] = {"circular_|f0-fN|_max": float(abs(c0 - c1).max()), "circular_|f0-fhalf|_mean": float(abs(c0 - ch).mean()),
             "circular_step_1/16_mean": float(abs(c0 - cq).mean()),
             "linearW_|f0-fN|_mean": float(abs(l0 - l1).mean())}

# (2) hard edge: GREATER_THAN step vs smoothstep over a 1.5-pixel band on a circle r=0.6
def edge(mode, samples, filt):
    em, tc = reset()
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; nt.links.new(tc.outputs["Object"], ln.inputs[0])
    r = ln.outputs["Value"]
    if mode == "step":
        v = math_("LESS_THAN", r, 0.6)
    else:
        px = 2.0 / 128.0
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
        nt.links.new(r, mr.inputs["Value"]); mr.inputs["From Min"].default_value = 0.6 + 0.75 * px
        mr.inputs["From Max"].default_value = 0.6 - 0.75 * px; v = mr.outputs[0]
    nt.links.new(v, em.inputs["Color"]); a = render(samples, filt)
    return {"partial_px": int(((a > 0.02) & (a < 0.98)).sum()), "max_neighbour_jump": float(np.abs(np.diff(a, axis=1)).max())}
R["edge"] = {"step_1spp_filter0.01": edge("step", 1, 0.01), "smoothstep1.5px_1spp_filter0.01": edge("smooth", 1, 0.01),
             "step_16spp_filter1.5": edge("step", 16, 1.5), "smoothstep1.5px_16spp_filter1.5": edge("smooth", 16, 1.5)}

# (3) domain warp: sample noise B at uv + amp*(noiseA.rgb-0.5). Measure how much the iso-line length grows.
def warp(amp):
    em, tc = reset()
    a = nt.nodes.new("ShaderNodeTexNoise"); a.inputs["Scale"].default_value = 2.0; a.inputs["Detail"].default_value = 0
    nt.links.new(tc.outputs["Object"], a.inputs["Vector"])
    sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; nt.links.new(a.outputs["Color"], sub.inputs[0]); sub.inputs[1].default_value = (.5, .5, .5)
    scl = nt.nodes.new("ShaderNodeVectorMath"); scl.operation = "SCALE"; nt.links.new(sub.outputs[0], scl.inputs[0]); scl.inputs["Scale"].default_value = amp
    add = nt.nodes.new("ShaderNodeVectorMath"); add.operation = "ADD"; nt.links.new(tc.outputs["Object"], add.inputs[0]); nt.links.new(scl.outputs[0], add.inputs[1])
    g = nt.nodes.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"; nt.links.new(add.outputs[0], g.inputs[0])
    v = math_("GREATER_THAN", g.outputs[0], 0.4); nt.links.new(v, em.inputs["Color"]); im = render(1, 0.01)
    edge_px = int((np.abs(np.diff(im, axis=0))[:, :-1] + np.abs(np.diff(im, axis=1))[:-1, :] > 0.5).sum())
    return {"area_px": int((im > 0.5).sum()), "edge_px": edge_px}
R["warp_circle"] = {f"amp_{a}": warp(a) for a in (0.0, 0.3, 0.8)}

# (4) Radial Tiling renders on CPU?
try:
    em, tc = reset(); rt = nt.nodes.new("ShaderNodeRadialTiling")
    nt.links.new(tc.outputs["Object"], rt.inputs[0])
    for s in rt.inputs:
        if s.name == "Sides": s.default_value = 5
    sepn = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(rt.outputs[0], sepn.inputs[0])
    nt.links.new(math_("LESS_THAN", sepn.outputs[1], 0.5), em.inputs["Color"]); im = render(1, 0.01)
    R["radial_tiling_pentagon"] = {"area_px": int((im > 0.5).sum()), "props": [p.identifier for p in rt.bl_rna.properties if not p.is_readonly][-6:]}
except Exception as e:
    R["radial_tiling_pentagon"] = "ERR " + str(e)[:200]
print("PROBE_JSON " + json.dumps(R))
