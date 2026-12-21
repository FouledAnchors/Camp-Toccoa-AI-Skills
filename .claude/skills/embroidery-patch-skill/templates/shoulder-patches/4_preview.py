"""blender -b --python 4_preview.py -- OUT : straight-on renders of the exported meshes at true relative size."""
import bpy,sys,math
OUT=sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; bpy.ops.import_scene.fbx(filepath=OUT+'/meshes/ShoulderPatches_All.fbx'); MM=0.18273308873176575/35
m=bpy.data.materials.new('P'); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']
def tex(n,cs): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f"{OUT}/textures/ShoulderPatches_{n}.png"); t.image.colorspace_settings.name=cs; return t.outputs[0]
nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal','Non-Color'),nm.inputs['Color']); nt.links.new(nm.outputs[0],bs.inputs['Normal'])
for n,i,c in (('Roughness','Roughness','Non-Color'),('Color','Base Color','sRGB')): nt.links.new(tex(n,c),bs.inputs[i])
POS={'Airborne_Tab':(-105,75),'101st_Airborne':(-105,32),'3rd_Infantry':(-38,42),'2nd_Armored':(44,46),'SHAEF':(125,42),'3rd_Ranger_Bn':(-80,-45),'Pathfinder':(18,-45),'OSS':(-80,-118),'Kiska_Task_Force':(0,-118),'First_Special_Service_Force':(105,-70)}
new=0     # patches without a spot in POS go in a row underneath
for k,o in {o.name[6:]:o for o in sc.objects if o.name.startswith('Patch_')}.items(): o.data.materials.clear(); o.data.materials.append(m); x,y=POS.get(k,(-100+new*70,-200)); new+=k not in POS; o.location=(x*MM,y*MM,0)
bg=bpy.data.meshes.new('bg'); bg.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]); sc.collection.objects.link(bpy.data.objects.new('bg',bg)); bm=bpy.data.materials.new('bg'); bm.use_nodes=True; b=bm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.20,.19,.12,1); b.inputs['Roughness'].default_value=1; bg.materials.append(bm)
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); s.data.energy=1.7; s.data.angle=.2; s.rotation_euler=(math.radians(-38),math.radians(-38),0); sc.collection.objects.link(s)
w=bpy.data.worlds.new('w'); w.use_nodes=True; sc.world=w; t=w.node_tree; N=t.nodes; g=N.new('ShaderNodeTexCoord'); dt=N.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; dt.inputs[1].default_value=(-.45,.65,.61); r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements   # simple sky for the metal to reflect
e[0].position=0; e[0].color=(.05,.05,.06,1); e[1].position=1; e[1].color=(.8,.8,.8,1); q=e.new(.45); q.color=(.17,.17,.18,1); t.links.new(g.outputs['Generated'],dt.inputs[0]); mp=N.new('ShaderNodeMapRange'); mp.inputs[1].default_value=-1; t.links.new(dt.outputs['Value'],mp.inputs[0]); t.links.new(mp.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],N['Background'].inputs[0])
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); c.data.type='ORTHO'; sc.collection.objects.link(c); sc.camera=c; c.data.clip_start=.01; sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.view_settings.view_transform='Standard'
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices(); sc.cycles.device='GPU'
except Exception: pass
def shot(n,x,y,k,rx,ry): c.location=(x*MM,y*MM,1); c.data.ortho_scale=k*MM; sc.render.resolution_x=rx; sc.render.resolution_y=ry; sc.render.filepath=f"{OUT}/previews/{n}.png"; bpy.ops.render.render(write_still=True)
shot('AllShoulderPatches',10,-25-40*(new>0),330+40*(new>0),1800,1500+440*(new>0)); shot('Closeup_Airborne_3rdInf',-76,45,145,1500,1150); shot('Closeup_Armored_SHAEF',80,43,160,1500,1000); shot('Closeup_Ranger_Pathfinder',-32,-46,200,1700,720); shot('Closeup_OSS_Kiska',-39,-118,155,1400,900); shot('Closeup_FSSF',105,-70,105,700,1050)
