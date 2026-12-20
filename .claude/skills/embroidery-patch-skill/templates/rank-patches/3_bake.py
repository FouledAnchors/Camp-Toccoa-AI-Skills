"""blender -b WORK/lowpoly.blend --python 3_bake.py -- WORK : high-to-low normal + AO bake in Cycles."""
import bpy,sys
W=sys.argv[sys.argv.index('--')+1]; sc=bpy.context.scene; sc.render.engine='CYCLES'
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices()
    for d in p.devices: d.use=d.type=='OPTIX'
    sc.cycles.device='GPU'
except Exception as e: print('cpu',e)
low=[o for o in sc.objects if o.type=='MESH']; bpy.ops.object.select_all(action='DESELECT')
for o in low: o.select_set(True)
bpy.context.view_layer.objects.active=low[0]; bpy.ops.object.join(); L=bpy.context.object
bpy.ops.import_scene.fbx(filepath=W+'/high.fbx'); H=bpy.context.selected_objects[0]
print('dims',L.dimensions[:],H.dimensions[:])
w=bpy.data.worlds.new('w'); sc.world=w; w.light_settings.distance=.0025
nt=L.data.materials[0].node_tree; H.data.materials.clear(); H.data.materials.append(bpy.data.materials.new('h'))
bpy.ops.object.select_all(action='DESELECT'); H.select_set(True); L.select_set(True); bpy.context.view_layer.objects.active=L
for t,n in (('NORMAL',32),('AO',128)):
    im=bpy.data.images.new(t,1024,1024,float_buffer=True); im.colorspace_settings.name='Non-Color'
    nd=nt.nodes.new('ShaderNodeTexImage'); nd.image=im; nt.nodes.active=nd; sc.cycles.samples=n
    bpy.ops.object.bake(type=t,use_selected_to_active=True,cage_extrusion=.0025,max_ray_distance=.006,margin=8,normal_space='TANGENT')
    im.filepath_raw=f"{W}/bake_{t.lower()}.png"; im.file_format='PNG'; im.save(); print('baked',t)
