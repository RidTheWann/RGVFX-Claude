import bpy
print("VER", bpy.app.version_string)
m=bpy.data.materials.new("m")
try: m.use_nodes=True
except Exception as e: print("use_nodes",e)
nt=m.node_tree
def dump(idn):
    try:
        n=nt.nodes.new(idn)
    except Exception as e:
        print("NO", idn, e); return
    props=[p.identifier+("="+str(getattr(n,p.identifier)) if p.type in('ENUM','BOOLEAN','INT','FLOAT') else '') + ("{"+",".join(i.identifier for i in p.enum_items)+"}" if p.type=='ENUM' else '') for p in n.bl_rna.properties if not p.is_readonly and p.identifier not in ('name','label','location','width','height','select','hide','mute','color','use_custom_color','show_options','show_preview','show_texture','parent','warning_propagation','location_absolute','width_hidden','bl_idname','bl_label','bl_description','bl_icon','bl_static_type','bl_width_default','bl_width_min','bl_width_max','bl_height_default','bl_height_min','bl_height_max','color_tag')]
    print("NODE",idn,"|",props)
    print("  IN",[(s.name,s.identifier,getattr(s,'default_value',None).__class__.__name__ if hasattr(s,'default_value') else None, (round(s.default_value,3) if isinstance(getattr(s,'default_value',None),float) else '')) for s in n.inputs])
    print("  OUT",[s.name for s in n.outputs])
for i in ["ShaderNodeTexNoise","ShaderNodeTexVoronoi","ShaderNodeTexWave","ShaderNodeTexGradient","ShaderNodeTexGabor","ShaderNodeTexMagic","ShaderNodeTexWhiteNoise","ShaderNodeMapping","ShaderNodeValToRGB","ShaderNodeMapRange","ShaderNodeMix","ShaderNodeEmission","ShaderNodeBsdfTransparent","ShaderNodeTexCoord","ShaderNodeVectorMath","ShaderNodeSeparateXYZ","ShaderNodeCombineXYZ","ShaderNodeFloatCurve","ShaderNodeClamp","ShaderNodeTime","ShaderNodeVectorRotate","ShaderNodeTexBrick","ShaderNodeTexChecker","ShaderNodeRadialTiling","ShaderNodeAttribute"]:
    dump(i)
print("MATH", [i.identifier for i in bpy.types.ShaderNodeMath.bl_rna.properties['operation'].enum_items])
print("VMATH", [i.identifier for i in bpy.types.ShaderNodeVectorMath.bl_rna.properties['operation'].enum_items])
print("MAT", [p.identifier for p in bpy.types.Material.bl_rna.properties if any(k in p.identifier for k in('blend','render_method','transp','backface','shadow','alpha','use_nodes'))])
print("surface_render_method", [i.identifier for i in bpy.types.Material.bl_rna.properties['surface_render_method'].enum_items])
s=bpy.context.scene
print("ENGINES",[i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items])
print("RENDER",[p.identifier for p in s.render.bl_rna.properties if any(k in p.identifier for k in('filter','film','dither','compositor','border','motion'))], s.render.filter_size)
print("EEVEE",[p.identifier for p in s.eevee.bl_rna.properties if any(k in p.identifier for k in('sample','filter','bloom','overscan','ray'))])
print("CYCLES",[p.identifier for p in s.cycles.bl_rna.properties if any(k in p.identifier for k in('filter','pixel','transparent','sample_clamp','max_bounces'))], s.cycles.pixel_filter_type, s.cycles.filter_width)
print("IMGSET",[p.identifier for p in s.render.image_settings.bl_rna.properties])
print("VIEW", [i.identifier for i in s.view_settings.bl_rna.properties['view_transform'].enum_items], [i.identifier for i in s.view_settings.bl_rna.properties['look'].enum_items][:5])
print("SCENE comp", [p.identifier for p in s.bl_rna.properties if 'node' in p.identifier or 'compos' in p.identifier])
print("GN nodes", [n for n in dir(bpy.types) if n.startswith("GeometryNode") and any(k in n for k in("Curve","Noise","Resample","SetPosition","Simulation","Repeat","Trim","Instance","Random","Spline","MeshToCurve","Points"))][:80])
