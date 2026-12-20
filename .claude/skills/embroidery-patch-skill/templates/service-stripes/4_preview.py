"""blender -b --python 4_preview.py -- OUT : checks the exported FBXs and renders them straight on."""
import bpy,sys,math,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from stripe_common import *
OUT=sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; box=[]
for n in range(1,7):
    bpy.ops.import_scene.fbx(filepath=f"{OUT}/meshes/ServiceStripes_{n}.fbx"); o=bpy.context.selected_objects[0]; bpy.context.view_layer.update(); me=o.data; uv=[l.uv for l in me.uv_layers[0].data]
    b=(min(u.x for u in uv),min(u.y for u in uv),max(u.x for u in uv),max(u.y for u in uv)); box.append(b)
    print('CHECK',o.name,'tris',len(me.polygons),'size',[round(v,4) for v in o.dimensions],'uv',[round(v,3) for v in b],'mats',len(me.materials),'front',all(p.normal.z>0 for p in me.polygons)); bpy.data.objects.remove(o)
print('UV overlap',any(a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3] for i,a in enumerate(box) for b in box[i+1:]),'in bounds',all(min(b)>=0 and max(b)<=1 for b in box))
bpy.ops.import_scene.fbx(filepath=OUT+'/meshes/ServiceStripes_All.fbx'); print('ALL',len(sc.objects),sum(len(o.data.polygons) for o in sc.objects))
m=bpy.data.materials.new('P'); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']; bs.inputs['Specular IOR Level'].default_value=.3
def tex(n,cs): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f"{OUT}/textures/ServiceStripes_{n}.png"); t.image.colorspace_settings.name=cs; return t.outputs[0]
nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal','Non-Color'),nm.inputs['Color']); nt.links.new(nm.outputs[0],bs.inputs['Normal']); nt.links.new(tex('Roughness','Non-Color'),bs.inputs['Roughness']); nt.links.new(tex('Color','sRGB'),bs.inputs['Base Color'])
for n in range(1,7): o=bpy.data.objects[f'ServiceStripes_{n}']; o.data.materials.clear(); o.data.materials.append(m); o.location=((n-3.5)*50*ST,(height(n)-75)/2*ST,0)
bg=bpy.data.meshes.new('bg'); bg.from_pydata([(-5,-5,0),(5,-5,0),(5,5,0),(-5,5,0)],[],[(0,1,2,3)]); sc.collection.objects.link(bpy.data.objects.new('bg',bg))
bm=bpy.data.materials.new('bg'); bm.use_nodes=True; b=bm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.19,.17,.10,1); b.inputs['Roughness'].default_value=1; bg.materials.append(bm)
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); s.data.energy=3; s.data.angle=.15; s.rotation_euler=(math.radians(-38),math.radians(-38),0); sc.collection.objects.link(s)
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55; sc.world=w
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); c.data.type='ORTHO'; sc.collection.objects.link(c); sc.camera=c; c.data.clip_start=.01
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.view_settings.view_transform='Standard'
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices(); sc.cycles.device='GPU'
except Exception: pass
def shot(n,x,y,k,rx,ry): c.location=(x*ST,y*ST,1); c.data.ortho_scale=k*ST; sc.render.resolution_x=rx; sc.render.resolution_y=ry; sc.render.filepath=f"{OUT}/previews/{n}.png"; bpy.ops.render.render(write_still=True)
shot('AllServiceStripes',0,0,310,1800,530); shot('Closeup_4',25,-12,60,1000,1000)
