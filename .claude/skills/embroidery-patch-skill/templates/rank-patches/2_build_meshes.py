"""blender -b --python 2_build_meshes.py -- WORK OUT : low-poly patches (game) + displaced stitch mesh (bake source)."""
import bpy, bmesh, sys, json, numpy as np, os
from mathutils import Vector
WORK,OUT=sys.argv[sys.argv.index('--')+1:][:2]
J=json.load(open(f"{WORK}/patches.json")); RES=J['res']; S=0.079/246      # metres per px: patch is 7.9 cm wide
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
mat=bpy.data.materials.new('RankPatches'); mat.use_nodes=True
def fbx(path,objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,
        add_leaf_bones=False,bake_anim=False,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y')
pos=lambda p,z:(p[0]*S,(RES-p[1])*S,z)
objs=[]; info={}
for r,d in J['patches'].items():
    O,I=d['outer'],d['inner']; n=len(O); T=J['thickness']*S
    V=[pos(p,T) for p in I]+[pos(p,0) for p in O]; uv=[(p[0]/RES,1-p[1]/RES) for p in I+O]
    bm=bmesh.new(); bm.faces.new([bm.verts.new(v) for v in V[:n]]); bm.verts.index_update()
    bmesh.ops.triangulate(bm,faces=bm.faces[:],quad_method='BEAUTY',ngon_method='BEAUTY')
    F=[tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    for i in range(n):
        j=(i+1)%n; F+=[(i,n+i,n+j),(i,n+j,j)]
    def up(f):
        a,b,c=(Vector(V[k]) for k in f); return f if (b-a).cross(c-a).z>0 else f[::-1]
    F=[up(f) for f in F]
    me=bpy.data.meshes.new(r); me.from_pydata(V,[],F); me.materials.append(mat)
    ul=me.uv_layers.new(name='UVMap')
    for l in me.loops: ul.data[l.index].uv=uv[l.vertex_index]
    me.shade_smooth(); assert not me.validate(verbose=True)
    nr=[(0,0,1)]*n                                  # flat front, all rounding stays on the bevel
    for i in range(n):
        v=Vector(V[n+i])-Vector(V[i]); v.z=0; v.normalize(); nr.append((v.x*.8,v.y*.8,.6))
    me.normals_split_custom_set_from_vertices(nr)
    o=bpy.data.objects.new('Rank_'+r,me); sc.collection.objects.link(o); objs.append(o); info[r]=len(me.polygons)
print('TRIS',info,sum(info.values()))
os.makedirs(f"{OUT}/meshes",exist_ok=True)
fbx(f"{OUT}/meshes/RankPatches_All.fbx",objs)
home={}
for o in objs:                                        # single files: pivot at centre of the back
    xs=[v.co.x for v in o.data.vertices]; ys=[v.co.y for v in o.data.vertices]
    c=Vector(((min(xs)+max(xs))/2,(min(ys)+max(ys))/2,0))
    o.data.transform(__import__('mathutils').Matrix.Translation(-c)); home[o]=c
    fbx(f"{OUT}/meshes/{o.name}.fbx",[o]); o.location=c
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/lowpoly.blend")
H=np.load(f"{WORK}/height.npy"); M=np.load(f"{WORK}/bodyhalf.npy"); n=H.shape[0]; k=RES/n
idx=-np.ones(n*n,np.int64); q=M[:-1,:-1]&M[1:,:-1]&M[:-1,1:]&M[1:,1:]
yy,xx=np.nonzero(q); a=yy*n+xx; quad=np.stack([a,a+n,a+n+1,a+1],1); used=np.unique(quad); idx[used]=np.arange(len(used)); quad=idx[quad].astype(np.int32)
Y,X=np.divmod(used,n); co=np.stack([(X+.5)*k*S,(RES-(Y+.5)*k)*S,H.ravel()[used]*S],1).astype(np.float32)
me=bpy.data.meshes.new('High'); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel())
me.loops.add(quad.size); me.loops.foreach_set('vertex_index',quad.ravel()); me.polygons.add(len(quad))
me.polygons.foreach_set('loop_start',np.arange(0,quad.size,4,dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); me.materials.append(mat)
o=bpy.data.objects.new('High',me); sc.collection.objects.link(o); print('HIGH',len(co),len(quad))
fbx(f"{WORK}/high.fbx",[o])
