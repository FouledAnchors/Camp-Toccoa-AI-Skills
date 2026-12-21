"""blender -b --python 2_build_and_bake.py -- WORK OUT : one mesh per patch (FBX), relief high-poly, normal + AO bake."""
import bpy,sys,json,numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
WORK,OUT=sys.argv[sys.argv.index('--')+1:][:2]; RES=512; ST=0.18273308873176575/35   # studs per mm, same as the ribbons
J=json.load(open(WORK+'/patches.json')); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
mat=bpy.data.materials.new('ShoulderPatches'); mat.use_nodes=True; objs=[]; V3=[];F3=[];U3=[]
def fbx(path,sel):
    bpy.ops.object.select_all(action='DESELECT')
    for o in sel: o.select_set(True)
    bpy.context.view_layer.objects.active=sel[0]
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',add_leaf_bones=False,bake_anim=False,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y')
def mesh(name,V,F,U):
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(mat); ul=me.uv_layers.new(name='UVMap')
    for l in me.loops: ul.data[l.index].uv=U[l.vertex_index]
    me.shade_smooth(); assert not me.validate(verbose=True); me.normals_split_custom_set_from_vertices([(0,0,1)]*len(V))   # every edge is shaded by the normal map
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o
tr={}
for nm,d in J.items():
    P=[];F=[]; ring=[]; X,Y,turn=d['place']; ww,hh=d['size']       # P = patch px x,y + height px; S = the same point on the sheet after its quarter turns
    S=lambda p:(X+(p[0],p[1],ww-p[0],hh-p[1])[turn],Y+(p[1],ww-p[0],hh-p[1],p[0])[turn])
    for ls,z in d['rings']:
        ids=[]
        for q in ls: ids.append(list(range(len(P),len(P)+len(q)))); P+=[(*a,z) for a in q]
        ring.append(ids)
    for A,B in zip(ring,ring[1:]):
        for a,b in zip(A,B):
            for i in range(len(a)): j=(i+1)%len(a); F+=[(a[i],a[j],b[j]),(a[i],b[j],b[i])]
    top=ring[-1]; ids=[i for l in top for i in l]; loc={v:k for k,v in enumerate(ids)}; E=[(loc[l[i]],loc[l[(i+1)%len(l)]]) for l in top for i in range(len(l))]; pts=[Vector(P[i][:2]) for i in ids]
    vo,_,fo,ov,_,_=delaunay_2d_cdt(pts,E,[],0,1e-6); assert len(vo)==len(pts),(nm,'outline crosses itself')
    mp=[ids[o[0]] for o in ov]; A=np.array([[pts[a],pts[b]] for a,b in E])
    def inside(x,y): a,b=A[:,0],A[:,1]; c=(a[:,1]>y)!=(b[:,1]>y); return (x<(b[c,0]-a[c,0])*(y-a[c,1])/(b[c,1]-a[c,1])+a[c,0]).sum()%2
    for f in fo:
        c=sum((Vector(vo[i]) for i in f),Vector((0,0)))/3
        if inside(*c): F.append(tuple(mp[i] for i in f))
    W=lambda p:Vector((p[0],-p[1],p[2]))
    def up(f): a,b,c=(W(P[i]) for i in f); return f if (b-a).cross(c-a).z>0 else f[::-1]
    F=[up(f) for f in F]; sp=[S(p) for p in P]; U=[(a/RES,1-b/RES) for a,b in sp]; xs,ys=zip(*[(p[0],p[1]) for p in P]); cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2; s=ST/d['k']
    o=mesh('Patch_'+nm,[((p[0]-cx)*s,(cy-p[1])*s,p[2]*s) for p in P],F,U); fbx(f"{OUT}/meshes/{o.name}.fbx",[o]); objs.append(o); tr[nm]=len(F)
    n=len(V3); V3+=[(a*.001,-b*.001,p[2]*.001) for (a,b),p in zip(sp,P)]; F3+=[tuple(i+n for i in f) for f in F]; U3+=U
    o['home']=((X+ww/2)*ST/1.9,-(Y+hh/2)*ST/1.9)
for o in objs: o.location=(*o['home'],0); del o['home']
fbx(f"{OUT}/meshes/ShoulderPatches_All.fbx",objs); bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/source/ShoulderPatches_lowpoly.blend",compress=True); print('TRIS',tr,sum(tr.values()))
for o in objs: bpy.data.objects.remove(o)
L=mesh('Low',V3,F3,U3); C=mesh('Cage',[(x,y,z+.02) for x,y,z in V3],F3,U3); C.hide_render=True     # cage straight above, so no ray leans into the patch next door
Hh=np.load(WORK+'/height.npy')[::2,::2]; B=np.load(WORK+'/fields.npz')['body'][::2,::2]; n=Hh.shape[0]; k=RES/n
q=B[:-1,:-1]&B[1:,:-1]&B[:-1,1:]&B[1:,1:]; y,x=np.nonzero(q); a=y*n+x; fa=np.stack([a,a+n,a+n+1,a+1],1); us,inv=np.unique(fa,return_inverse=True); fa=inv.reshape(-1,4).astype(np.int32); Y,X=np.divmod(us,n)
co=(np.stack([(X+.25)*k,-(Y+.25)*k,Hh.ravel()[us]],1)*.001).astype(np.float32); me=bpy.data.meshes.new('High'); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel()); me.loops.add(fa.size); me.loops.foreach_set('vertex_index',fa.ravel())
me.polygons.add(len(fa)); me.polygons.foreach_set('loop_start',np.arange(0,fa.size,4,dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); H=bpy.data.objects.new('High',me); sc.collection.objects.link(H); me.materials.append(bpy.data.materials.new('h')); print('HIGH',len(co))
sc.render.engine='CYCLES'
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices()
    for d in p.devices: d.use=d.type=='OPTIX'
    sc.cycles.device='GPU'
except Exception as e: print('cpu',e)
w=bpy.data.worlds.new('w'); sc.world=w; w.light_settings.distance=.006; bpy.ops.object.select_all(action='DESELECT'); H.select_set(True); L.select_set(True); bpy.context.view_layer.objects.active=L; nt=mat.node_tree
for t,sp in (('NORMAL',32),('AO',128)):
    im=bpy.data.images.new(t,RES,RES,float_buffer=True); im.colorspace_settings.name='Non-Color'; nd=nt.nodes.new('ShaderNodeTexImage'); nd.image=im; nt.nodes.active=nd; sc.cycles.samples=sp
    bpy.ops.object.bake(type=t,use_selected_to_active=True,use_cage=True,cage_object='Cage',max_ray_distance=.05,margin=2,normal_space='TANGENT')
    im.filepath_raw=f"{WORK}/bake_{t.lower()}.png"; im.file_format='PNG'; im.save(); print('baked',t)
