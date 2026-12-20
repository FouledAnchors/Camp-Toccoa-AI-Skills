"""blender -b --python 2_build_and_bake.py -- WORK OUT : game meshes (FBX), woven high-poly, normal + AO bake."""
import bpy,sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from ribbon_common import *
WORK,OUT=sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
mat=bpy.data.materials.new('Ribbons'); mat.use_nodes=True
P=profile(SEG); n=len(P); objs=[]; where=lambda i:((i%3-1)*(GW+.03),-(i//3)*(GH+.03))
def fbx(path,sel):
    bpy.ops.object.select_all(action='DESELECT')
    for o in sel: o.select_set(True)
    bpy.context.view_layer.objects.active=sel[0]
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',add_leaf_bones=False,bake_anim=False,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y')
for i,nm in enumerate(NAMES):
    X0,Y0=slot(i); V=[];F=[];UV=[];NR=[]
    for s in (-1,1): V+=[(s*GW/2,p[0],p[1]-GT/2) for p in P]          # pivot at the centre, like the guide part
    uv=lambda px,a:(px/RES,1-(Y0+a*RH)/RES)
    def face(vs,uvs,ns): F.append(vs);UV.extend(uvs);NR.extend(ns)
    for k in range(n-1):
        a,b,c,d=k,k+1,n+k+1,n+k; q={a:(X0,k),b:(X0,k+1),c:(X0+FW,k+1),d:(X0+FW,k)}
        for tri in ((a,b,c),(a,c,d)): face(tri,[uv(q[v][0],P[q[v][1]][4]) for v in tri],[(0,P[q[v][1]][2],P[q[v][1]][3]) for v in tri])
    for s in (0,1):                                                   # end caps, unfolded outwards into their own strip
        e=lambda k:uv(X0+FW+CAP*(1-P[k][1]/GT) if s else X0-CAP*(1-P[k][1]/GT),P[k][4])
        lo,hi=0,n-1; tris=[]
        while hi-lo>1:
            tris.append((lo,lo+1,hi)); lo+=1
            if hi-lo>1: tris.append((lo,hi-1,hi)); hi-=1
        for t in tris:
            t=t if s else t[::-1]; face(tuple(v+s*n for v in t),[e(v) for v in t],[(1 if s else -1,0,0)]*3)
    me=bpy.data.meshes.new(nm); me.from_pydata(V,[],F); me.materials.append(mat); ul=me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv',np.array(UV,np.float32).ravel())
    me.shade_smooth(); assert not me.validate(verbose=True); me.normals_split_custom_set(NR)
    o=bpy.data.objects.new('Ribbon_'+nm.replace("'",'').replace(' ','').replace('-',''),me); sc.collection.objects.link(o); objs.append(o)
    fbx(f"{OUT}/meshes/{o.name}.fbx",[o])
for i,o in enumerate(objs): o.location=(*where(i),0)
fbx(f"{OUT}/meshes/Ribbons_All.fbx",objs); bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/source/Ribbons_lowpoly.blend",compress=True)
print('TRIS',{len(o.data.polygons) for o in objs},sum(len(o.data.polygons) for o in objs))
# high-poly: the same profile, fully rounded, pushed out by the weave height
Hh=np.load(f"{WORK}/height.npy"); SS=Hh.shape[0]//RES; fine=np.array(profile(24)); nr,nc=RH*SS//2+1,FW*SS//2+1; co=[];fa=[]
AMP=.00095; sv=np.linspace(0,1,nr); pr=np.stack([np.interp(sv,fine[:,4],fine[:,k]) for k in range(4)],1)
for i in range(len(NAMES)):
    X0,Y0=slot(i); sub=Hh[Y0*SS:(Y0+RH)*SS,X0*SS:(X0+FW)*SS]; sub=sub[np.clip(np.arange(nr)*2,0,RH*SS-1)][:,np.clip(np.arange(nc)*2,0,FW*SS-1)]
    wx,wy=where(i); d=(sub-.6)*AMP; xs=np.linspace(-GW/2,GW/2,nc); b=sum(len(c) for c in co)
    co.append(np.stack([np.broadcast_to(xs,d.shape)+wx,pr[:,:1]+pr[:,2:3]*d+wy,pr[:,1:2]-GT/2+pr[:,3:4]*d],-1).reshape(-1,3))
    a=(np.arange(nr-1)[:,None]*nc+np.arange(nc-1)).ravel()+b; fa.append(np.stack([a,a+nc,a+nc+1,a+1],1))
co=np.concatenate(co).astype(np.float32); fa=np.concatenate(fa).astype(np.int32); me=bpy.data.meshes.new('High'); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel())
me.loops.add(fa.size); me.loops.foreach_set('vertex_index',fa.ravel()); me.polygons.add(len(fa)); me.polygons.foreach_set('loop_start',np.arange(0,fa.size,4,dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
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
w=bpy.data.worlds.new('w'); sc.world=w; w.light_settings.distance=.003; H.select_set(True); bpy.context.view_layer.objects.active=L; nt=mat.node_tree
for t,s in (('NORMAL',32),('AO',128)):
    im=bpy.data.images.new(t,RES,RES,float_buffer=True); im.colorspace_settings.name='Non-Color'; nd=nt.nodes.new('ShaderNodeTexImage'); nd.image=im; nt.nodes.active=nd; sc.cycles.samples=s
    bpy.ops.object.bake(type=t,use_selected_to_active=True,cage_extrusion=.002,max_ray_distance=.005,margin=2,normal_space='TANGENT')
    im.filepath_raw=f"{WORK}/bake_{t.lower()}.png"; im.file_format='PNG'; im.save(); print('baked',t)
