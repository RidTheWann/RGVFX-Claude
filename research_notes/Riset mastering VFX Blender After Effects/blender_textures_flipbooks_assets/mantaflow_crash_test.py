import bpy, time, os, sys
sys.path.insert(0,'.')
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=16
s.frame_start=1; s.frame_end=24
bpy.ops.mesh.primitive_cube_add(size=2, location=(0,0,1)); dom=bpy.context.object
bpy.ops.object.modifier_add(type='FLUID'); dom.modifiers[-1].fluid_type='DOMAIN'
d=dom.modifiers[-1].domain_settings
d.domain_type='GAS'; d.resolution_max=32; d.cache_type='ALL'; d.cache_directory=os.path.abspath('out/manta_cache'); d.cache_frame_start=1; d.cache_frame_end=24
d.use_dissolve_smoke=True; d.dissolve_speed=12; d.vorticity=0.3
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(0,0,0.35)); fl=bpy.context.object
bpy.ops.object.modifier_add(type='FLUID'); fl.modifiers[-1].fluid_type='FLOW'
f=fl.modifiers[-1].flow_settings; f.flow_type='SMOKE'; f.flow_behavior='INFLOW'; f.density=1.0; f.temperature=2.0
fl.hide_render=True
bpy.context.view_layer.objects.active=dom
t=time.time()
with bpy.context.temp_override(object=dom, active_object=dom, selected_objects=[dom]):
    r=bpy.ops.fluid.bake_all()
print("BAKE", r, round(time.time()-t,1),"s", os.listdir('out/manta_cache'))
# toon volume material: density -> hard step
m=bpy.data.materials.new("v"); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
out=nt.nodes.new("ShaderNodeOutputMaterial"); em=nt.nodes.new("ShaderNodeEmission"); vi=nt.nodes.new("ShaderNodeVolumeInfo")
st=nt.nodes.new("ShaderNodeMath"); st.operation='GREATER_THAN'; st.inputs[1].default_value=0.08
mu=nt.nodes.new("ShaderNodeMath"); mu.operation='MULTIPLY'; mu.inputs[1].default_value=6.0
nt.links.new(vi.outputs["Density"],st.inputs[0]); nt.links.new(st.outputs[0],mu.inputs[0]); nt.links.new(mu.outputs[0],em.inputs["Strength"]); nt.links.new(em.outputs[0],out.inputs["Volume"])
dom.data.materials.clear(); dom.data.materials.append(m)
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); s.collection.objects.link(cam); cam.data.type='ORTHO'; cam.data.ortho_scale=2.0
cam.location=(0,-5,1); cam.rotation_euler=(1.5708,0,0); s.camera=cam
w=bpy.data.worlds.new("w"); s.world=w; w.color=(0,0,0)
s.render.resolution_x=s.render.resolution_y=128; s.view_settings.view_transform='Standard'
s.render.image_settings.file_format='PNG'
t=time.time()
for fr in (6,12,18,24):
    s.frame_set(fr); s.render.filepath=os.path.abspath(f'out/manta_{fr:02d}.png'); bpy.ops.render.render(write_still=True)
print("RENDER 4 frames", round(time.time()-t,1),"s")
import recipes_test as R
R.save(np.concatenate([R.load(os.path.abspath(f'out/manta_{fr:02d}.png')) for fr in (6,12,18,24)],1), os.path.abspath('out/manta_strip.png'))
