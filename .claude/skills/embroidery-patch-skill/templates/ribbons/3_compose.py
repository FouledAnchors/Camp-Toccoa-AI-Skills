"""python 3_compose.py WORK OUT : final 512 colour / normal / roughness."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,cv2
from scipy import ndimage as ndi
from ribbon_common import *
W,OUT=sys.argv[1:3]; f=np.load(W+'/fields.npz'); body=f['body']
rd=lambda n:(lambda a:a.astype(np.float32)/np.iinfo(a.dtype).max)(cv2.imread(f"{W}/{n}.png",cv2.IMREAD_UNCHANGED))
ao=rd('bake_ao'); ao=ao[...,0] if ao.ndim==3 else ao; nrm=rd('bake_normal')[...,:3].copy()
down=lambda a:cv2.resize(a.astype(np.float32),(RES,RES),interpolation=cv2.INTER_AREA)
solid=down(body)>.98; face=np.zeros_like(solid)
for i in range(len(NAMES)): X,Y=slot(i); face[Y:Y+RH,X:X+FW]=True
cap=solid&~face; nrm[cap]=(1,.5,.5); ao[cap]=ao[face].mean()     # ends are plain cut ribbon: flat normal (BGR)
idx=ndi.distance_transform_edt(~solid,return_distances=False,return_indices=True); fill=lambda a:a[idx[0],idx[1]]
def save(n,a): cv2.imwrite(f"{OUT}/textures/Ribbons_{n}.png",np.clip(a*255+.5,0,255).astype(np.uint8))
shade=.55+.45*ao; shade/=shade[face].mean()
save('Color',fill(down(f['col']/255*f['tone'][...,None])*shade[...,None])[...,::-1])
save('Normal',fill(nrm)); save('Roughness',fill(down(np.where(f['star'],.55,.72)+.10*(1-f['tone']))))
print('ao',ao[face].min(),ao[face].mean(),'normal mean rgb',nrm[face].mean(0)[::-1],'std',nrm[face].std(0)[::-1])
