"""python 4_compose.py WORK OUT : final colour / normal / roughness sheets from the stitch fields and the bake."""
import sys,os,numpy as np,cv2
from scipy import ndimage as ndi
W,OUT=sys.argv[1:3]; N=1024; f=np.load(W+'/fields.npz'); kind=f['kind']; body=f['body']; tone=f['tone']
rd=lambda n:(lambda a:a.astype(np.float32)/np.iinfo(a.dtype).max)(cv2.imread(f"{W}/{n}.png",cv2.IMREAD_UNCHANGED))
ao=rd('bake_ao'); ao=ao[...,0] if ao.ndim==3 else ao; nrm=rd('bake_normal')[...,:3]
down=lambda a:cv2.resize(a.astype(np.float32),(N,N),interpolation=cv2.INTER_AREA)
cov=down(body); solid=cov>.98; idx=ndi.distance_transform_edt(~solid,return_distances=False,return_indices=True)
fill=lambda a:a[idx[0],idx[1]]                         # bleed edge colours outward so mips never show a seam
def save(n,a): cv2.imwrite(f"{OUT}/textures/{n}.png",np.clip(a*255+.5,0,255).astype(np.uint8))
PAL=dict(Khaki=[[36,35,66],[29,28,55],[208,198,168],[193,182,150]],OliveDrab=[[27,28,38],[21,22,31],[122,121,82],[102,101,66]])
for n,p in PAL.items():
    c=(np.array(p,np.float32)/255)[kind]*tone[...,None]; c=cv2.resize(c,(N,N),interpolation=cv2.INTER_AREA)
    save(f"RankPatches_{n}_Color",fill(c*(.45+.55*ao)[...,None])[...,::-1])
r=np.array([.95,.82,.62,.56],np.float32)[kind]+.12*(1-tone); save('RankPatches_Roughness',fill(down(r)))
save('RankPatches_Normal',fill(nrm)); print('ao',ao[solid].min(),ao[solid].mean(),'normal mean',nrm[solid].mean(0)[::-1])
