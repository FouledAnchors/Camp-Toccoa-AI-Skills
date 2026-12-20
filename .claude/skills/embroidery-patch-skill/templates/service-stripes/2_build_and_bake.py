"""blender -b --python 2_build_and_bake.py -- WORK OUT : six patches (FBX), stitched high-poly, normal + AO bake."""
import bpy,sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Matrix,Vector
from stripe_common import *
WORK,OUT=sys.argv[sys.argv.index('--')+1:][:2]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
mat=bpy.data.materials.new('ServiceStripes'); mat.use_nodes=True; objs=[]
def fbx(path,sel):
    bpy.ops.object.select_all(action='DESELECT')
    for o in sel: o.select_set(True)
    bpy.context.view_layer.objects.active=sel[0]
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',add_leaf_bones=False,bake_anim=False,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y')
for n in range(1,7):
    ox,oy=origin(n); H=height(n); sq=lambda d:[(d,H-d),(PW-d,H-d),(PW-d,d),(d,d)]       # mm from top-left, counter-clockwise from the front
    P=sq(BEV)+sq(0); c=Vector(((ox/KX+PW/2)*ST,-(oy/KY+H/2)*ST,0))                       # sheet position doubles as bake layout
    V=[((x-PW/2)*ST,(H/2-y)*ST,TH*ST if k<4 else 0) for k,(x,y) in enumerate(P)]; F=[(0,1,2),(0,2,3)]
    for i in range(4): j=(i+1)%4; F+=[(i,4+i,4+j),(i,4+j,j)]
    me=bpy.data.meshes.new(f'ServiceStripes_{n}'); me.from_pydata(V,[],F); me.materials.append(mat); ul=me.uv_layers.new(name='UVMap')
    for l in me.loops: x,y=P[l.vertex_index]; ul.data[l.index].uv=((ox+x*KX)/RES,1-(oy+y*KY)/RES)
    me.shade_smooth(); assert not me.validate(verbose=True); k=.8/2**.5
    me.normals_split_custom_set_from_vertices([(0,0,1)]*4+[(sx*k,sy*k,.6) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))])
    o=bpy.data.objects.new(me.name,me); sc.collection.objects.link(o); objs.append(o); fbx(f"{OUT}/meshes/{o.name}.fbx",[o]); o.location=c
fbx(f"{OUT}/meshes/ServiceStripes_All.fbx",objs); bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/source/ServiceStripes_lowpoly.blend",compress=True)
print('TRIS',[len(o.data.polygons) for o in objs])
Hh=np.load(f"{WORK}/height.npy")[::2,::2]; B=np.load(f"{WORK}/body.npy")[::2,::2]; n=Hh.shape[0]; s=RES/n
q=B[:-1,:-1]&B[1:,:-1]&B[:-1,1:]&B[1:,1:]; y,x=np.nonzero(q); a=y*n+x; fa=np.stack([a,a+n,a+n+1,a+1],1); us,inv=np.unique(fa,return_inverse=True); fa=inv.reshape(-1,4).astype(np.int32)
Y,X=np.divmod(us,n); co=(np.stack([(X+.25)*s/KX,-(Y+.25)*s/KY,Hh.ravel()[us]],1)*ST).astype(np.float32)
me=bpy.data.meshes.new('High'); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel()); me.loops.add(fa.size); me.loops.foreach_set('vertex_index',fa.ravel()); me.polygons.add(len(fa)); me.polygons.foreach_set('loop_start',np.arange(0,fa.size,4,dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
H=bpy.data.objects.new('High',me); sc.collection.objects.link(H); me.materials.append(bpy.data.materials.new('h')); print('HIGH',len(co))
sc.render.engine='CYCLES'
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices()
    for d in p.devices: d.use=d.type=='OPTIX'
    sc.cycles.device='GPU'
except Exception as e: print('cpu',e)
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.join(); L=bpy.context.object
w=bpy.data.worlds.new('w'); sc.world=w; w.light_settings.distance=2.5*ST; H.select_set(True); bpy.context.view_layer.objects.active=L; nt=mat.node_tree
for t,sp in (('NORMAL',32),('AO',128)):
    im=bpy.data.images.new(t,RES,RES,float_buffer=True); im.colorspace_settings.name='Non-Color'; nd=nt.nodes.new('ShaderNodeTexImage'); nd.image=im; nt.nodes.active=nd; sc.cycles.samples=sp
    bpy.ops.object.bake(type=t,use_selected_to_active=True,cage_extrusion=2.5*ST,max_ray_distance=6*ST,margin=4,normal_space='TANGENT')
    im.filepath_raw=f"{WORK}/bake_{t.lower()}.png"; im.file_format='PNG'; im.save(); print('baked',t)
