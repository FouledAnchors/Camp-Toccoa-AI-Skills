"""blender -b --python 2_build_meshes.py -- WORK OUT : one FBX per badge, bar and link, plus hang.json with the offsets for stacking them."""
import bpy,sys,json,os,math
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
WORK,OUT=sys.argv[sys.argv.index('--')+1:][:2]; D=json.load(open(WORK+'/pieces.json')); PC=D['pieces']; RES=D['res']; ST=0.18273308873176575/35; TH=1.3; EZ=.85   # studs per mm; body and eyelet height, mm
EX,EO,ER,EH=D['eye']; SPAN,LR=D['link']
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; mat=bpy.data.materials.new('Marksmanship')
def slab(L):
    V=[];F=[];U=[];ia=[];ib=[]
    for key,z,ids in (('outer',0,ia),('inner',TH,ib)):
        for p,u in zip(L[key],L['uv_'+key]): ids.append(range(len(V),len(V)+len(p))); V+=[(x,-y,z) for x,y in p]; U+=[(a,1-b) for a,b in u]
    for a,b in zip(ia,ib):
        for i in range(len(a)): j=(i+1)%len(a); F+=[(a[i],a[j],b[j]),(a[i],b[j],b[i])]
    ids=[i for l in ib for i in l]; loc={v:k for k,v in enumerate(ids)}; E=[(loc[l[i]],loc[l[(i+1)%len(l)]]) for l in ib for i in range(len(l))]; pts=[Vector(V[i][:2]) for i in ids]
    vo,_,fo,ov,_,_=delaunay_2d_cdt(pts,E,[],0,1e-7); assert len(vo)==len(pts),'outline crosses itself'; mp=[ids[o[0]] for o in ov]
    def inside(x,y): return sum(1 for a,b in E if (pts[a].y>y)!=(pts[b].y>y) and x<(pts[b].x-pts[a].x)*(y-pts[a].y)/(pts[b].y-pts[a].y)+pts[a].x)%2
    for f in fo:
        c=(vo[f[0]]+vo[f[1]]+vo[f[2]])/3
        if inside(c.x,c.y): F.append(tuple(mp[i] for i in f))
    return V,F,U,[(0,0,1)]*len(V)
def eyelet(x,edge):
    """Flat tab with a real six-sided hole: 13 tris. edge = y (down) of the badge or bar edge it grows from."""
    s=1 if edge>0 else -1; q=PC['eye']; cy=edge+s*EO; root=-s*(EO+.3)
    out=[(-ER*.7,root)]+[(-ER*math.cos(math.radians(a)),s*ER*math.sin(math.radians(a))) for a in (0,45,90,135,180)]+[(ER*.7,root)]; inn=[(EH*math.cos(math.radians(a)),EH*math.sin(math.radians(a))) for a in range(0,360,60)]
    pts=out+inn; E=[(i,(i+1)%7) for i in range(7)]+[(7+i,7+(i+1)%6) for i in range(6)]; vo,_,fo,ov,_,_=delaunay_2d_cdt([Vector(p) for p in pts],E,[],0,1e-7); mp=[o[0] for o in ov]
    F=[tuple(mp[i] for i in f) for f in fo if not all(mp[i]>=7 for i in f)]; lim=ER+.1
    return [(x+a,-(cy+b),EZ) for a,b in pts],F,[(q['uv0'][0]+a*q['k']/RES,1-(q['uv0'][1]+max(-lim,min(lim,b))*q['k']/RES)) for a,b in pts],[(0,0,1)]*13
def link(bent):
    """Six-sided wire, smooth shaded. The three sides that face the cloth are left out, like every other back face in the uniform set."""
    q=PC['wire']; V=[];F=[];U=[];Nn=[]; H=SPAN/2; R=[(-H,.45,52),(0,2.15,0),(H,.45,-52)] if bent else [(-H-.35,TH+.05,0),(H+.35,TH+.05,0)]
    for i,(y,z,a) in enumerate(R):
        a=math.radians(a); up=(0,-math.sin(a),math.cos(a))
        for j in range(4): t=math.radians(60*j); n=(math.cos(t),up[1]*math.sin(t),up[2]*math.sin(t)); V.append((n[0]*LR,y+n[1]*LR,z+n[2]*LR)); Nn.append(n); U.append((q['uv0'][0]+(-2.2+4.4*i/(len(R)-1))*q['k']/RES,1-(q['uv0'][1]+(-.6+.4*j)*q['k']/RES)))
    for i in range(len(R)-1):
        for j in range(3): a,b,c,d=i*4+j,i*4+j+1,i*4+j+5,i*4+j+4; F+=[(a,b,c),(a,c,d)]
    return V,F,U,Nn
def build(name,parts):
    V=[];F=[];U=[];Nn=[]
    for v,f,u,nn in parts:
        n=len(V); V+=v; U+=u; Nn+=nn
        for t in f:
            a,b,c=(Vector(v[i]) for i in t); t=t if (b-a).cross(c-a).z>=0 else t[::-1]; F.append(tuple(i+n for i in t))
    mid=[(min(v[i] for v in V)+max(v[i] for v in V))/2 for i in range(2)]; V=[((x-mid[0])*ST,(y-mid[1])*ST,z*ST) for x,y,z in V]
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(mat); ul=me.uv_layers.new(name='UVMap')
    for l in me.loops: ul.data[l.index].uv=U[l.vertex_index]
    me.shade_smooth(); assert not me.validate(verbose=True); me.normals_split_custom_set_from_vertices(Nn); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o,mid
def fbx(path,sel):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in sel]; bpy.context.view_layer.objects.active=sel[0]
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',add_leaf_bones=False,bake_anim=False,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y')
objs=[]; pitch=-PC['Bar_Rifle']['eyes'][0]*2+2*EO+SPAN; hang={'units':'studs, y up, from the badge pivot','bar_pitch':round(pitch*ST,5),'link_x':round(EX*ST,5),'link_above_bar_centre':round(pitch/2*ST,5),'first_bar_y':{},'first_link_y':{}}
for k,L in PC.items():
    if not k.startswith('B'): continue
    o,mid=build(k,[slab(L)]+[eyelet(x,e) for e in L['eyes'] for x in (-EX,EX)]); objs.append(o)
    if k.startswith('Badge'): e=-L['eyes'][0]-mid[1]; hang['first_link_y'][k]=round((e-EO-SPAN/2)*ST,5); hang['first_bar_y'][k]=0
for k,b in (('Link',True),('Link_Straight',False)): objs.append(build(k,[link(b)])[0])
for k in hang['first_bar_y']: hang['first_bar_y'][k]=round(hang['first_link_y'][k]-hang['link_above_bar_centre'],5)
json.dump(hang,open(f'{OUT}/meshes/hang.json','w'),indent=1); tr={}
for o in objs: tr[o.name]=len(o.data.polygons); fbx(f'{OUT}/meshes/{o.name}.fbx',[o])
nb=nl=0
for o in objs:
    if o.name.startswith('Badge'): x,y={'Badge_Marksman':(-34,0),'Badge_Sharpshooter':(0,0),'Badge_Expert':(34,0)}[o.name]
    elif o.name.startswith('Bar'): x,y=-30+30*(nb%3),-28-11*(nb//3); nb+=1
    else: x,y=55+5*nl,0; nl+=1
    o.location=(x*ST,y*ST,0)
fbx(f'{OUT}/meshes/Marksmanship_All.fbx',objs); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/source/Marksmanship_lowpoly.blend',compress=True); print('TRIS',tr,sum(tr.values()))
