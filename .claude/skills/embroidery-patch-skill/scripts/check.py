"""blender -b --python check.py -- OUT : re-imports every exported FBX and checks it and the textures. Exits 1 on a problem.
Add shared-uv for sets that nest or reuse texture space on purpose: it skips the box-overlap test, so the sheet script must check overlaps itself."""
import bpy,sys,glob,os,numpy as np
OUT,*opt=sys.argv[sys.argv.index('--')+1:]; bad=[]; seen={}; tot=0
for f in sorted(glob.glob(OUT+'/meshes/*.fbx')):
    nm=os.path.basename(f); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f); bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        m=o.data; uv=np.array([l.uv[:] for l in m.uv_layers[0].data]); tri=[uv[list(p.loop_indices)] for p in m.polygons]
        ua=[abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])) for a,b,c in tri]; t=len(tri); e=[]
        if any(len(p.vertices)!=3 for p in m.polygons): e.append('not triangulated')
        if uv.min()<0 or uv.max()>1: e.append('UV out of bounds')
        if min(ua)<1e-9: e.append('zero-area UV')
        if min(p.area for p in m.polygons)<1e-12: e.append('zero-area triangle')
        if any(p.normal.z<-1e-4 for p in m.polygons): e.append('face points backwards')
        if len(m.materials)!=1: e.append(f'{len(m.materials)} materials')
        if '_All' in nm: seen[o.name]=(uv.min(0),uv.max(0)); tot+=t
        else: print('CHECK',o.name,'tris',t,'size',[round(v,5) for v in o.dimensions],*e)
        bad+=[(nm,o.name,x) for x in e]
k=list(seen)
if 'shared-uv' not in opt: bad+=[('overlap',a,b) for i,a in enumerate(k) for b in k[i+1:] if (seen[a][0]<seen[b][1]-1e-6).all() and (seen[b][0]<seen[a][1]-1e-6).all()]
sizes=set()
for f in glob.glob(OUT+'/textures/*.png'): im=bpy.data.images.load(f); sizes.add(tuple(im.size))
if not k: bad.append('no *_All.fbx')
if len(sizes)!=1 or any(w!=h for w,h in sizes): bad.append(('texture sizes',sizes))
print('CHECK',len(k),'pieces, total tris',tot,'textures',sizes); print('FAIL' if bad else 'PASS',bad or ''); sys.exit(bool(bad))
