"""blender -b --python 3_preview.py -- OUT : renders the exported FBX files, hung together with hang.json, with the final maps."""
import bpy,sys,os,math,json
from mathutils import Vector
OUT=sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; bpy.ops.import_scene.fbx(filepath=OUT+'/meshes/Marksmanship_All.fbx'); ST=0.18273308873176575/35; HG=json.load(open(OUT+'/meshes/hang.json'))
m=bpy.data.materials.new('M'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
def tex(n,cs): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f"{OUT}/textures/Marksmanship_{n}.png"); t.image.colorspace_settings.name=cs; return t.outputs[0]
nt.links.new(tex('Color','sRGB'),b.inputs['Base Color']); nt.links.new(tex('Roughness','Non-Color'),b.inputs['Roughness']); nt.links.new(tex('Metalness','Non-Color'),b.inputs['Metallic']); nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal','Non-Color'),nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal'])
T={}
for o in list(sc.objects): o.data.materials.clear(); o.data.materials.append(m); print('IMPORTED',o.name,[round(v/ST,2) for v in o.dimensions],len(o.data.polygons)); T[o.name]=o; o.hide_render=True
def add(n,x,y): o=T[n].copy(); o.hide_render=False; sc.collection.objects.link(o); o.location=(x,y,0); return o
def stack(badge,bars,x,y):
    b='Badge_'+badge; add(b,x,y); l=f'Links_{len(bars)}'; add(l,x,y+HG['links_y'][b][l]); by=y+HG['first_bar_y'][b]
    for i,n in enumerate(bars): add('Bar_'+n,x,by-i*HG['bar_pitch'])
stack('Marksman',['Rifle','Carbine'],-40*ST,20*ST); stack('Sharpshooter',['Pistol','Machine_Gun'],0,20*ST); stack('Expert',['Rifle','Auto_Rifle','Sub_Machine_Gun'],40*ST,20*ST)
bars=[n for n in T if n.startswith('Bar_')]; [add(n,(200-29+29*(i%3))*ST,(33-11.5*(i//3))*ST) for i,n in enumerate(bars)]
five=['Rifle','Carbine','Pistol','Machine_Gun','Grenade']; [stack(b,five[:n],(-400+34*n)*ST,30*ST) for n,b in enumerate(['Marksman','Sharpshooter','Expert','Sharpshooter','Expert'],1)]
bpy.ops.mesh.primitive_plane_add(size=2000*ST,location=(0,0,-.02*ST)); g=bpy.data.materials.new('cloth'); g.use_nodes=True; p=g.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(.13,.12,.075,1); p.inputs['Roughness'].default_value=.95; bpy.context.object.data.materials.append(g)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.8,.86,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.45; L=[]
def area(x,y,z,size,e): l=bpy.data.lights.new('a','AREA'); l.size=size*ST; l.energy=e*ST*ST; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); L.append((o,Vector((x,y,z))))
area(-160,190,200,130,1.6e6); area(200,40,160,90,5e5); area(0,-220,160,120,3e5)
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.use_denoising=False; sc.view_settings.view_transform='Standard'
try:
    c=bpy.context.preferences.addons['cycles'].preferences; c.compute_device_type='OPTIX'; c.get_devices(); [setattr(d,'use',d.type=='OPTIX') for d in c.devices]; sc.cycles.device='GPU'
except Exception as e: print('cpu',e)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=85; cam.clip_start=.001
def shot(n,x,y,width,rx,ry,tilt=0,yaw=0):
    for o,v in L: o.location=(v+Vector((x,y,0)))*ST; o.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    d=width*85/36; a,c=math.radians(tilt),math.radians(yaw); v=Vector((d*math.sin(c),-d*math.sin(a),d*math.cos(a)*math.cos(c))); co.location=(Vector((x,y,0))+v)*ST; co.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler() if tilt or yaw else (0,0,0); sc.render.resolution_x,sc.render.resolution_y=rx,ry; sc.render.filepath=f'{OUT}/previews/{n}.png'; bpy.ops.render.render(write_still=True)
shot('Assembled',0,0,120,1800,1200); shot('AllBars',200,4,92,1800,1500); shot('Closeup_Expert',40,14,46,1300,1500); shot('Closeup_Link',-8.4,3.5,14,1100,1000,28,-28); shot('Links_1_to_5',-298,0,178,2000,1250)
