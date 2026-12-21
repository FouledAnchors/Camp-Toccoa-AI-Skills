"""blender -b --python 2_build_meshes.py -- WORK OUT : one FBX per pin. Enlisted pins are the disc with the officer device on it, sharing its texture space."""
import bpy,sys,json,os
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
WORK,OUT=sys.argv[sys.argv.index('--')+1:][:2]; D=json.load(open(WORK+'/pins.json')); PINS=D['pins']; ST=0.18273308873176575/35   # studs per mm, same as the ribbons and badges
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; mat=bpy.data.materials.new('Insignia')
for d in ('meshes','source'): os.makedirs(f'{OUT}/{d}',exist_ok=True)
def slab(L,z0,z1,cx,cy,s):
    """Bevelled slab: outer loops at z0, inner loops at z1, flat top. Returns verts (mm), faces, uvs."""
    V=[];F=[];U=[];ia=[];ib=[]
    for key,uk,z,ids in (('outer','uv_outer',z0,ia),('inner','uv_inner',z1,ib)):
        for p,u in zip(L[key],L[uk]): ids.append(range(len(V),len(V)+len(p))); V+=[((x-cx)*s,(cy-y)*s,z) for x,y in p]; U+=[(a,1-b) for a,b in u]
    for a,b in zip(ia,ib):
        for i in range(len(a)): j=(i+1)%len(a); F+=[(a[i],a[j],b[j]),(a[i],b[j],b[i])]
    ids=[i for l in ib for i in l]; loc={v:k for k,v in enumerate(ids)}; E=[(loc[l[i]],loc[l[(i+1)%len(l)]]) for l in ib for i in range(len(l))]; pts=[Vector(V[i][:2]) for i in ids]
    vo,_,fo,ov,_,_=delaunay_2d_cdt(pts,E,[],0,1e-7); assert len(vo)==len(pts),'outline crosses itself'; mp=[ids[o[0]] for o in ov]
    def inside(x,y): return sum(1 for a,b in E if (pts[a].y>y)!=(pts[b].y>y) and x<(pts[b].x-pts[a].x)*(y-pts[a].y)/(pts[b].y-pts[a].y)+pts[a].x)%2
    for f in fo:
        c=(vo[f[0]]+vo[f[1]]+vo[f[2]])/3
        if inside(c.x,c.y): F.append(tuple(mp[i] for i in f))
    def up(f): a,b,c=(Vector(V[i]) for i in f); return f if (b-a).cross(c-a).z>=0 else f[::-1]
    return V,[up(f) for f in F],U
def pin(k,z0=0,scale=1,th=1.3):
    d=PINS[k]; cx,cy=d['size'][0]/2,d['size'][1]/2; s=scale/d['k']; parts=[slab(d['base'],z0,z0+th*scale,cx,cy,s)]; parts+=[slab(L,z0+th*scale,z0+(th+.8)*scale,cx,cy,s) for L in d['raised']]; return parts
def build(name,parts):
    V=[];F=[];U=[]
    for v,f,u in parts: n=len(V); V+=v; U+=u; F+=[tuple(i+n for i in t) for t in f]
    lo=[min(v[i] for v in V) for i in range(2)]; hi=[max(v[i] for v in V) for i in range(2)]; V=[((x-(lo[0]+hi[0])/2)*ST,(y-(lo[1]+hi[1])/2)*ST,z*ST) for x,y,z in V]
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(mat); ul=me.uv_layers.new(name='UVMap')
    for l in me.loops: ul.data[l.index].uv=U[l.vertex_index]
    me.shade_smooth(); assert not me.validate(verbose=True); me.normals_split_custom_set_from_vertices([(0,0,1)]*len(V)); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o
def fbx(path,sel):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in sel]; bpy.context.view_layer.objects.active=sel[0]
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',add_leaf_bones=False,bake_anim=False,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y')
objs=[build('Insignia_'+k,pin(k)) for k in PINS if k!='Disc']
dk=PINS['Disc']; dia=dk['size'][0]/dk['k']
for k,(dev,f) in D['enlisted'].items(): w=PINS[dev]['size'][0]/PINS[dev]['k']; objs.append(build('Insignia_'+k,pin('Disc',th=1.0)+pin(dev,1.0,dia*f/w,1.0)))
tr={}
for o in objs: tr[o.name]=len(o.data.polygons); fbx(f'{OUT}/meshes/{o.name}.fbx',[o])
POS={'ID_Badge':(-50,14),'General_Staff':(-50,-30),'Officer_US':(-5,28),'Officer_Infantry':(30,28),'Officer_MP':(65,28),'Officer_Armor':(-5,6),'Officer_Medical':(34,3),'Enlisted_US':(-10,-27),'Enlisted_Infantry':(17,-27),'Enlisted_MP':(44,-27),'Enlisted_Armor':(71,-27),'Enlisted_Medical':(71,2)}
new=[o.name[9:] for o in objs if o.name[9:] not in POS]; POS.update({k:(-50+30*(i%5),-62-32*(i//5)) for i,k in enumerate(new)})     # pins without a place go in rows below
for o in objs: x,y=POS[o.name[9:]]; o.location=(x*ST,y*ST,0)
fbx(f'{OUT}/meshes/Insignia_All.fbx',objs); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/source/Insignia_lowpoly.blend',compress=True); print('TRIS',tr,sum(tr.values()))
