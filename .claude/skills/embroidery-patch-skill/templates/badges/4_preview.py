"""blender -b --python 4_preview.py -- OUT : straight-on renders of the exported meshes at true relative size."""
import bpy,sys,math
OUT=sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; bpy.ops.import_scene.fbx(filepath=OUT+'/meshes/Badges_All.fbx'); MM=0.18273308873176575/35
m=bpy.data.materials.new('P'); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']
def tex(n,cs): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f"{OUT}/textures/Badges_{n}.png"); t.image.colorspace_settings.name=cs; return t.outputs[0]
nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal','Non-Color'),nm.inputs['Color']); nt.links.new(nm.outputs[0],bs.inputs['Normal'])
for n,i,c in (('Roughness','Roughness','Non-Color'),('Metalness','Metallic','Non-Color'),('Color','Base Color','sRGB')): nt.links.new(tex(n,c),bs.inputs[i])
POS={'MUC':(-58,44),'MUC_2':(0,44),'MUC_3':(58,44),'CIB':(-44,-2),'EIB':(-44,-27),'PUC':(26,-6),'Oval_RedWhiteBlue':(26,-38),'Oval_FSSF':(26,-72),'Wings_Basic':(68,-6),'Wings_Senior':(-64,-58),'Wings_Master':(-21,-58)}
for k,(x,y) in POS.items(): o=bpy.data.objects['Badge_'+k]; o.data.materials.clear(); o.data.materials.append(m); o.location=(x*MM,y*MM,0)
w2=bpy.data.objects['Badge_Wings_Basic'].copy(); sc.collection.objects.link(w2); ov=bpy.data.objects['Badge_Oval_RedWhiteBlue'].copy(); sc.collection.objects.link(ov); ov.location=(70*MM,-48*MM,0); w2.location=(70*MM,-48*MM,2.2*MM)   # wings worn on an oval
bg=bpy.data.meshes.new('bg'); bg.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]); sc.collection.objects.link(bpy.data.objects.new('bg',bg)); bm=bpy.data.materials.new('bg'); bm.use_nodes=True; b=bm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.17,.15,.09,1); b.inputs['Roughness'].default_value=1; bg.materials.append(bm)
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); s.data.energy=2.2; s.data.angle=.2; s.rotation_euler=(math.radians(-38),math.radians(-38),0); sc.collection.objects.link(s)
w=bpy.data.worlds.new('w'); w.use_nodes=True; sc.world=w; t=w.node_tree; N=t.nodes; g=N.new('ShaderNodeTexCoord'); dt=N.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; dt.inputs[1].default_value=(-.45,.65,.61); r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements   # simple sky for the metal to reflect
e[0].position=0; e[0].color=(.05,.05,.06,1); e[1].position=1; e[1].color=(1.25,1.25,1.25,1); q=e.new(.45); q.color=(.28,.28,.30,1); t.links.new(g.outputs['Generated'],dt.inputs[0]); mp=N.new('ShaderNodeMapRange'); mp.inputs[1].default_value=-1; t.links.new(dt.outputs['Value'],mp.inputs[0]); t.links.new(mp.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],N['Background'].inputs[0])
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); c.data.type='ORTHO'; sc.collection.objects.link(c); sc.camera=c; c.data.clip_start=.01; sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.view_settings.view_transform='Standard'
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices(); sc.cycles.device='GPU'
except Exception: pass
def shot(n,x,y,k,rx,ry): c.location=(x*MM,y*MM,1); c.data.ortho_scale=k*MM; sc.render.resolution_x=rx; sc.render.resolution_y=ry; sc.render.filepath=f"{OUT}/previews/{n}.png"; bpy.ops.render.render(write_still=True)
shot('AllBadges',2,-10,190,1800,1600); shot('Closeup_Metal',-43,-56,90,1400,620); shot('Closeup_MUC3_PUC',42,20,82,1200,1200)
