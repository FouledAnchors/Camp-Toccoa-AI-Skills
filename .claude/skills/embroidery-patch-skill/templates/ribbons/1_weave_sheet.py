"""python 1_weave_sheet.py REF_DIR WORK : stripe layouts + woven height/tone fields, 4x supersampled."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from scipy import ndimage as ndi
from ribbon_common import *
REF,WORK=sys.argv[1:3]; SS=4; N=RES*SS; rng=np.random.default_rng(1941)
# stripe edges on the 112 px art; M = mirrored about the centre (edges listed up to the centre stripe)
M=lambda *e:[*e,*[112-x for x in e[::-1]]]
EDGE={'American Campaign Medal':M(11,17,23,29,35,50,54),'American Defense Medal':M(15.5,19,22,25.3),
 'Army Commendation Medal':M(7,38.8,41.2,46.8,49.2,54.8),'Army Good Conduct Medal':M(3.3,8.8,13.4,19.2,24.1,29.4),
 'Asiatic-Pacific Campaign Medal':M(13.6,19,24.3,29.6,51.5,54.5),'Bronze Star':M(3,48.4,51),'Distinguished Service Cross':M(7.3,14),
 'Distinguished Service Medal':M(24,29.7),'European African Middle Eastern Campaign Medal':[12,18,23.2,28.8,50,54,58,62,83,88,93.2,99],
 'Legion of Merit':M(6),'Medal of Honor':[],'Purple Heart':M(8.3),'Silver Star':M(6.2,9.9,27.5,46.4),
 "Soldier's Medal":M(28,32,36.4,40.8,45.2,49.6,54)}
STARS=[(11.7,18.5),(33.7,13.2),(55.8,15.8),(77.8,13.2),(99.9,18.5)]
thread=lambda p:np.sqrt(np.clip(1-(2*(p%1)-1)**2,0,1))
smooth=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
def noise(sh,s): n=ndi.gaussian_filter(rng.standard_normal(sh),s); return n/n.std()
H,W=RH*SS,FW*SS; y,x=np.mgrid[0:H,0:W].astype(np.float32); y+=.5; x+=.5
# grosgrain: fat horizontal ribs, fine warp threads running over them
PITCH=4*SS; r=y/PITCH; rib=thread(r); n=np.floor(r).astype(int)
wp=1.6*SS; wi=np.floor(x/wp).astype(int); warp=thread(x/wp)
A=np.clip(rng.standard_normal((H//PITCH+1,int(W/wp)+2)),-1.6,1.6); B=np.clip(rng.standard_normal(H//PITCH+1),-1.6,1.6); C=np.clip(rng.standard_normal(int(W/wp)+2),-1.6,1.6)
base_h=.95*rib+.22*warp*rib+.05*A[n,wi]
base_t=(.60+.40*rib)*(.88+.12*warp)*(1+.035*A[n,wi]+.025*B[n]+.015*C[wi])*(1+.02*noise((H,W),30))
prof=profile(24); arc=np.array([p[4] for p in prof]); Yp=np.interp(y[:,0]/H,arc,[GH/2-p[0] for p in prof])   # planar height of every row
Col=np.zeros((N,N,3),np.float32); Hh=np.zeros((N,N),np.float32); To=np.ones((N,N),np.float32); St=np.zeros((N,N),bool); Bo=np.zeros((N,N),bool)
for i,nm in enumerate(NAMES):
    ref=cv2.imread(f"{REF}/{nm}.png",cv2.IMREAD_UNCHANGED)[3:-3,:,2::-1].astype(np.float32); med=np.median(ref,0)
    # each rib shifts the stripe edge a hair, like real weft
    u=x/W*112+.10*np.where(n%2,1,-1)+.05*B[n]
    if nm in EDGE:
        e=[0,*EDGE[nm],112]; pal=[]
        for a,b in zip(e,e[1:]):
            lo,hi=int(np.ceil(a+(a>0)*.8)),int(np.floor(b-(b<112)*.8)); hi=max(hi,lo+1); pal.append(np.median(ref[:,lo:hi].mean(0),0))
        c=np.array(pal,np.float32)[np.searchsorted(np.array(e[1:-1],np.float32),u)]
    else:
        m=(med+med[::-1])/2; c=np.stack([np.interp(u,np.arange(112)+.5,m[:,k]) for k in range(3)],-1)
    h=base_h.copy(); t=base_t/base_t.mean(); star=np.zeros((H,W),bool)
    if nm=='Medal of Honor':
        for cx,cy in STARS:
            X=(x/W*112-cx)*GW/112; Y=Yp[:,None]-cy/31*GH; R=.0074; th=np.arctan2(X,-Y); rad=np.hypot(X,Y)
            a=abs((th+np.pi/5)%(2*np.pi/5)-np.pi/5); d=R*np.sin(np.pi/10)/np.sin(np.pi-np.pi/10-a)*1.0   # five-point star edge
            d=R*np.sin(np.radians(18))/np.sin(np.radians(162)-a); s=rad<d; q=np.clip((d-rad)/(.35*R),0,1)
            tt=thread((X+.35*Y)*FW*SS/GW/(1.7*SS)); h=np.where(s,1.1+1.1*np.sqrt(1-(1-q)**2)+.25*tt,h); t=np.where(s,.86+.16*tt,t)
            ring=np.exp(-np.clip(rad-d,0,None)/.0011)*~s; t=t*(1-.28*ring); star|=s
        c=np.where(star[...,None],np.float32([243,243,238]),c)
    X0,Y0=slot(i); a=np.s_[Y0*SS:Y0*SS+H,X0*SS:X0*SS+W]; Col[a]=c; Hh[a]=h; To[a]=t; St[a]=star; Bo[a]=True
    for s_,e_ in ((np.s_[Y0*SS:Y0*SS+H,(X0-CAP)*SS:X0*SS],4),(np.s_[Y0*SS:Y0*SS+H,X0*SS+W:(X0+CAP)*SS+W],W-5)):
        Col[s_]=c[:,e_:e_+1]; To[s_]=t.mean(1,keepdims=True)*.85; Bo[s_]=True
np.savez(f"{WORK}/fields.npz",col=Col,tone=To,star=St,body=Bo); np.save(f"{WORK}/height.npy",Hh)
