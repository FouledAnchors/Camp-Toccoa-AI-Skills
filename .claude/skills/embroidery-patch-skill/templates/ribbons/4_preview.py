"""blender -b --python 4_preview.py -- OUT : checks the exported FBXs and renders them."""
import bpy,sys,math,glob,os
OUT=sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
for f in sorted(glob.glob(OUT+'/meshes/Ribbon_*.fbx')):
    bpy.ops.import_scene.fbx(filepath=f); o=bpy.context.selected_objects[0]; bpy.context.view_layer.update()
    me=o.data; uv=me.uv_layers[0].data; us=[c for l in uv for c in l.uv]; ar=min(p.area for p in me.polygons)
    ua=[abs((uv[p.loop_indices[1]].uv-uv[p.loop_indices[0]].uv).cross(uv[p.loop_indices[2]].uv-uv[p.loop_indices[0]].uv))/2 for p in me.polygons]
    print('CHECK',o.name,'tris',len(me.polygons),'size',[round(v,5) for v in o.dimensions],'uv',round(min(us),3),round(max(us),3),'minarea',ar>1e-9,'minuv',min(ua)>1e-9,'mats',len(me.materials))
    bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=OUT+'/meshes/Ribbons_All.fbx'); obs=list(sc.objects); print('ALL',len(obs),sum(len(o.data.polygons) for o in obs))
m=bpy.data.materials.new('P'); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']; bs.inputs['Specular IOR Level'].default_value=.3
def tex(n,cs): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f"{OUT}/textures/Ribbons_{n}.png"); t.image.colorspace_settings.name=cs; return t.outputs[0]
nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal','Non-Color'),nm.inputs['Color']); nt.links.new(nm.outputs[0],bs.inputs['Normal']); nt.links.new(tex('Roughness','Non-Color'),bs.inputs['Roughness']); nt.links.new(tex('Color','sRGB'),bs.inputs['Base Color'])
R=['MedalofHonor','DistinguishedServiceCross','DistinguishedServiceMedal','SilverStar','LegionofMerit','SoldiersMedal','BronzeStar','PurpleHeart','ArmyCommendationMedal','ArmyGoodConductMedal','WW1VictoryMedal','AmericanDefenseMedal','AmericanCampaignMedal','AsiaticPacificCampaignMedal','EuropeanAfricanMiddleEasternCampaignMedal']
W,H=.18273,.05056
for i,k in enumerate(R):
    o=bpy.data.objects['Ribbon_'+k]; o.data.materials.clear(); o.data.materials.append(m); o.location=((i%3-1)*(W+.002),(2-i//3)*(H+.001),0)
bg=bpy.data.meshes.new('bg'); z=-.00575; bg.from_pydata([(-2,-2,z),(2,-2,z),(2,2,z),(-2,2,z)],[],[(0,1,2,3)]); sc.collection.objects.link(bpy.data.objects.new('bg',bg))
bm=bpy.data.materials.new('bg'); bm.use_nodes=True; b=bm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.07,.065,.04,1); b.inputs['Roughness'].default_value=1; bg.materials.append(bm)
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); s.data.energy=3; s.data.angle=.15; s.rotation_euler=(math.radians(-38),math.radians(-25),0); sc.collection.objects.link(s)
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55; sc.world=w
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); c.data.type='ORTHO'; sc.collection.objects.link(c); sc.camera=c; c.data.clip_start=.01
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.view_settings.view_transform='Standard'
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices(); sc.cycles.device='GPU'
except Exception: pass
def shot(n,loc,rot,sc_,rx,ry): c.location=loc; c.rotation_euler=rot; c.data.ortho_scale=sc_; sc.render.resolution_x=rx; sc.render.resolution_y=ry; sc.render.filepath=f"{OUT}/previews/{n}.png"; bpy.ops.render.render(write_still=True)
shot('AllRibbons',(0,0,1),(0,0,0),.60,1800,870); shot('Closeup',(-.0925,.0775,1),(0,0,0),.215,1400,800)
a=math.radians(50); shot('Bevel_Angle',(-.06,-math.sin(a)-.09,math.cos(a)),(a,0,0),.2,1400,700)
