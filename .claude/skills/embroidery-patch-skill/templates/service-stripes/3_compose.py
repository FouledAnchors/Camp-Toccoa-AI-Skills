"""python 3_compose.py WORK OUT : final 512 colour / normal / roughness."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,cv2
from scipy import ndimage as ndi
from stripe_common import *
W,OUT=sys.argv[1:3]; f=np.load(W+'/fields.npz'); k=f['kind']; t=f['tone']
rd=lambda n:(lambda a:a.astype(np.float32)/np.iinfo(a.dtype).max)(cv2.imread(f"{W}/{n}.png",cv2.IMREAD_UNCHANGED))
ao=rd('bake_ao'); ao=ao[...,0] if ao.ndim==3 else ao; nrm=rd('bake_normal')[...,:3]
down=lambda a:cv2.resize(a.astype(np.float32),(RES,RES),interpolation=cv2.INTER_AREA)
solid=down(f['body'])>.98; idx=ndi.distance_transform_edt(~solid,return_distances=False,return_indices=True); fill=lambda a:a[idx[0],idx[1]]
save=lambda n,a:cv2.imwrite(f"{OUT}/textures/ServiceStripes_{n}.png",np.clip(a*255+.5,0,255).astype(np.uint8))
PAL=np.float32([[62,52,35],[232,202,84]])/255      # dark olive-brown wool, golden-yellow thread
save('Color',fill(down(PAL[k]*t[...,None])*(.45+.55*ao)[...,None])[...,::-1]); save('Normal',fill(nrm)); save('Roughness',fill(down(np.float32([.95,.48])[k]+.12*(1-t))))
print('ao',ao[solid].min(),ao[solid].mean(),'normal',nrm[solid].mean(0)[::-1])
