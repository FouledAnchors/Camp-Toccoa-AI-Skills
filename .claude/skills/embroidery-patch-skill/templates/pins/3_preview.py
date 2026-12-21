"""blender -b --python 3_preview.py -- OUT : renders of the exported FBX with the final maps."""
import bpy,sys,os,math
from mathutils import Vector
OUT=sys.argv[sys.argv.index('--')+1]; os.makedirs(OUT+'/previews',exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; bpy.ops.import_scene.fbx(filepath=OUT+'/meshes/Insignia_All.fbx'); MM=0.18273308873176575/35
m=bpy.data.materials.new('M'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
def tex(n,cs): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f"{OUT}/textures/Insignia_{n}.png"); t.image.colorspace_settings.name=cs; return t.outputs[0]
nt.links.new(tex('Color','sRGB'),b.inputs['Base Color']); nt.links.new(tex('Roughness','Non-Color'),b.inputs['Roughness']); nt.links.new(tex('Metalness','Non-Color'),b.inputs['Metallic']); nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal','Non-Color'),nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal'])
for o in list(sc.objects): o.data.materials.clear(); o.data.materials.append(m); print('IMPORTED',o.name,[round(v/MM,1) for v in o.dimensions],len(o.data.polygons))
bpy.ops.mesh.primitive_plane_add(size=600*MM,location=(0,0,-.02*MM)); g=bpy.data.materials.new('cloth'); g.use_nodes=True; p=g.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(.045,.047,.03,1); p.inputs['Roughness'].default_value=.95; bpy.context.object.data.materials.append(g)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.82,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.35
def area(x,y,z,size,e,tx=0,ty=0):
    l=bpy.data.lights.new('a','AREA'); l.size=size*MM; l.energy=e*MM*MM; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=(x*MM,y*MM,z*MM); o.rotation_euler=(Vector((tx,ty,0))*MM-o.location).to_track_quat('-Z','Y').to_euler()
area(-160,190,200,130,1.6e6); area(200,40,160,90,5e5); area(0,-220,160,120,3e5)
sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.cycles.use_denoising=False; sc.view_settings.view_transform='Standard'
try:
    c=bpy.context.preferences.addons['cycles'].preferences; c.compute_device_type='OPTIX'; c.get_devices(); [setattr(d,'use',d.type=='OPTIX') for d in c.devices]; sc.cycles.device='GPU'
except Exception as e: print('cpu',e)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=85; cam.clip_start=.001
def shot(n,x,y,width,rx,ry,tilt=18):
    d=width*85/36; a=math.radians(tilt); co.location=(x*MM,(y-d*math.sin(a))*MM,d*math.cos(a)*MM); co.rotation_euler=(a,0,0); sc.render.resolution_x,sc.render.resolution_y=rx,ry; sc.render.filepath=f'{OUT}/previews/{n}.png'; bpy.ops.render.render(write_still=True)
shot('AllInsignia',6,0,176,1800,1000); shot('Closeup_ID_Badge',-50,14,60,1300,1300); shot('Closeup_General_Staff',-50,-30,32,1300,1300); shot('Closeup_Officer',30,17,112,1800,900); shot('Closeup_Enlisted',34,-27,118,1800,560,24)
