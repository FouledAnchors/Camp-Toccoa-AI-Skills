"""python 3_compose.py WORK OUT : final 512 colour / normal / roughness / metalness."""
import sys,numpy as np,cv2
from scipy import ndimage as ndi
W,OUT=sys.argv[1:3]; N=512; f=np.load(W+'/fields.npz'); down=lambda a:cv2.resize(a.astype(np.float32),(N,N),interpolation=cv2.INTER_AREA)
rd=lambda n:(lambda a:a.astype(np.float32)/np.iinfo(a.dtype).max)(cv2.imread(f"{W}/{n}.png",cv2.IMREAD_UNCHANGED))
ao=rd('bake_ao'); ao=ao[...,0] if ao.ndim==3 else ao; nrm=rd('bake_normal')[...,:3]; cov=down(f['body']); solid=cov>.6
good=(cov>.97)&(ao>.04)&(nrm[...,0]>.64)                      # edge texels whose rays missed are refilled from their neighbours
own=f['piece'].reshape(N,4,N,4).max((1,3)); ao,nrm=ao.copy(),nrm.copy()
for i in range(1,own.max()+1):                                  # never borrow from the badge next door
    q=own==i; g=ndi.distance_transform_edt(~(good&q),return_distances=False,return_indices=True); ao[q]=ao[g[0],g[1]][q]; nrm[q]=nrm[g[0],g[1]][q]
v=nrm*2-1; xy=np.linalg.norm(v[...,1:],axis=-1); t=np.minimum(1,.87/np.maximum(xy,1e-6)); v[...,1:]*=t[...,None]; v[...,0]=np.sqrt(np.clip(1-(v[...,1:]**2).sum(-1),0,1)); nrm=v/2+.5     # cap the tilt at 60 degrees so thin rims don't glint
idx=ndi.distance_transform_edt(~solid,return_distances=False,return_indices=True); fill=lambda a:a[idx[0],idx[1]]; save=lambda n,a:cv2.imwrite(f"{OUT}/textures/Badges_{n}.png",np.clip(a*255+.5,0,255).astype(np.uint8))
b=f['body'].astype(np.float32); av=lambda a:down(a*(b[...,None] if a.ndim==3 else b))/np.maximum(cov[...,None] if a.ndim==3 else cov,1e-3)       # average inside the shape only
m=av(f['m']); save('Color',fill(av(f['c'].astype(np.float32)/255)*(.5+.5*ao)[...,None])[...,::-1]); save('Normal',fill(nrm)); save('Roughness',fill(av(f['r']))); save('Metalness',fill(m))
print('ao',ao[solid].min(),ao[solid].mean(),'normal',nrm[solid].mean(0)[::-1],'metal share',(m[solid]>.5).mean())
