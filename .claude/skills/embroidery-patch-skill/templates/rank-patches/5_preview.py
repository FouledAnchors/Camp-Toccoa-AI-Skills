"""blender -b --python 5_preview.py -- OUT : flat straight-on renders of the exported FBX + textures."""
import bpy,sys,math
OUT=sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
bpy.ops.import_scene.fbx(filepath=OUT+'/meshes/RankPatches_All.fbx'); ob={o.name:o for o in sc.objects}
print('IMPORTED TRIS',{k:len(o.data.polygons) for k,o in ob.items()},sum(len(o.data.polygons) for o in ob.values()))
m=bpy.data.materials.new('P'); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']
def tex(n,cs):
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f"{OUT}/textures/RankPatches_{n}.png"); t.image.colorspace_settings.name=cs; return t
col={n:tex(n+'_Color','sRGB') for n in ('Khaki','OliveDrab')}
nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal','Non-Color').outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],bs.inputs['Normal'])
nt.links.new(tex('Roughness','Non-Color').outputs[0],bs.inputs['Roughness']); bs.inputs['Specular IOR Level'].default_value=.3
order=[['PFC','T5','CPL','T4','SGT'],['T3','SSGT','TSGT','FSGT','MSGT']]
for j,row in enumerate(order):
    for i,r in enumerate(row):
        o=ob['Rank_'+r]; o.data.materials.clear(); o.data.materials.append(m)
        vs=[o.matrix_world@v.co for v in o.data.vertices]; cx=(min(v.x for v in vs)+max(v.x for v in vs))/2; top=max(v.y for v in vs)
        o.matrix_world.translation.x+=(i-2)*.092-cx; o.matrix_world.translation.y+=(.168 if j==0 else .035)-top
bg=bpy.data.meshes.new('bg'); bg.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]); b=bpy.data.objects.new('bg',bg); sc.collection.objects.link(b)
bm=bpy.data.materials.new('bg'); bm.use_nodes=True; bm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.19,.17,.10,1); bm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1; bg.materials.append(bm)
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); s.data.energy=3; s.data.angle=.15; s.rotation_euler=(math.radians(-38),math.radians(-38),0); sc.collection.objects.link(s)
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55; sc.world=w
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); c.data.type='ORTHO'; c.location=(0,0,1); sc.collection.objects.link(c); sc.camera=c
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.view_settings.view_transform='Standard'
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices(); sc.cycles.device='GPU'
except Exception: pass
def shot(n,x,y,scale,rx,ry): c.location=(x,y,1); c.data.ortho_scale=scale; sc.render.resolution_x=rx; sc.render.resolution_y=ry; sc.render.filepath=f"{OUT}/previews/{n}.png"; bpy.ops.render.render(write_still=True)
for n,t in col.items():
    nt.links.new(t.outputs[0],bs.inputs['Base Color']); shot(f"AllRanks_{n}",0,.0255,.47,1600,1010); shot(f"Closeup_T5_{n}",-.092,.1165,.118,1000,1000)
