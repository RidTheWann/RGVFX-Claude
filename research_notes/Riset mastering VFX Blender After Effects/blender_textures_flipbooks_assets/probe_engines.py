import bpy, addon_utils
s=bpy.context.scene
print("engine default", s.render.engine)
try:
    s.render.engine='CYCLES'; print("cycles ok")
except Exception as e:
    print("cycles fail", e)
    try:
        addon_utils.enable("cycles"); s.render.engine='CYCLES'; print("cycles ok after enable")
    except Exception as e2: print("fail2", e2)
print([n for n in dir(bpy.types) if 'Time' in n and 'Node' in n])
print([n for n in dir(bpy.types) if n.startswith('ShaderNode') and n not in ()][:200])
vs=s.view_settings
print(vs.view_transform, vs.look)
try:
    vs.view_transform='Standard'; print('std ok')
except Exception as e: print(e)
print(s.display_settings.display_device)
print([p.identifier for p in bpy.types.NodeTreeInterface.bl_rna.functions])
print([n for n in dir(bpy.types) if n.startswith("GeometryNode") and any(k in n for k in("Resample","SetPosition","Simulation","Repeat","Trim","Random","Spline","SetCurve","Join","Subdivide","ForEach","Sample"))])
print([n for n in dir(bpy.types) if n.startswith("CompositorNode")][:150])
