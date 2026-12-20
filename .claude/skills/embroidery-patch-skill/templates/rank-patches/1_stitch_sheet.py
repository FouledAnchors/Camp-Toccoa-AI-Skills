"""Rank art -> low-poly outlines + stitch height/albedo fields on one shared sheet (4x supersampled)."""
import sys, json, numpy as np, cv2
from scipy import ndimage as ndi
REF, WORK = sys.argv[1], sys.argv[2]
SS=4; RES=1024; N=RES*SS; PW=246; U=PW*SS/960.0     # U: sheet px per 960-wide art unit
EPS=float(sys.argv[3]) if len(sys.argv)>3 else 1.0    # outline tolerance in final px
rng=np.random.default_rng(1942)
SRC={r:r for r in 'PFC CPL SGT SSGT TSGT FSGT T5 T4 T3'.split()}     # rank -> REF_DIR/<name>.png
COLS=[['SSGT','SGT','PFC'],['T4','T5','CPL'],['MSGT','FSGT'],['TSGT','T3']]

def load(i):
    a=cv2.imread(f"{REF}/{i}.png",cv2.IMREAD_UNCHANGED).astype(np.float32)/255
    h=round(a.shape[0]*PW*SS/a.shape[1])
    tan=a[...,2]*a[...,3]                      # red channel separates tan from navy
    k=dict(dsize=(PW*SS,h),interpolation=cv2.INTER_CUBIC)
    al=cv2.GaussianBlur(cv2.resize(a[...,3],**k),(0,0),1.5)>.5
    t=cv2.GaussianBlur(cv2.resize(tan,**k),(0,0),1.5)>.53
    return al,t
def msgt():
    """No art supplied for M/SGT: T/SGT plus a third, flatter rocker as on the reference board."""
    al,t=load(SRC['TSGT']); k=PW*SS/500; H=round(938*k); W=PW*SS
    A=np.zeros((H,W),bool); T=A.copy(); A[:al.shape[0]]=al; T[:t.shape[0]]=t
    x=(np.arange(W)+.5)/k-250; y=((np.arange(H)+.5)/k)[:,None]
    arc=lambda e,c,hw: c-(c-e)*(x/hw)**2
    A|=(y>700)&(y<arc(884,937,250))
    T|=(y>arc(790,854,221.5))&(y<arc(858,906,221.5))&(abs(x)<221.5)
    return A,T
def outline(al):
    """Symmetric simplified outline, clockwise on screen from the tip."""
    c=max(cv2.findContours(al.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0].astype(float)
    W=al.shape[1]; cx=(W-1)/2
    tip=np.argmin(c[:,1]+abs(c[:,0]-cx)*.01); c=np.roll(c,-tip,0)
    if c[len(c)//4,0]<cx: c=np.roll(c[::-1],1,0)
    lower=np.where((abs(c[:,0]-cx)<2)&(np.arange(len(c))>len(c)*.25))[0][0]
    half=c[:lower+1]; half[0,0]=half[-1,0]=cx
    p=cv2.approxPolyDP(half.astype(np.float32)[:,None],EPS*SS,False)[:,0].astype(float)
    m=p[1:-1][::-1].copy(); m[:,0]=2*cx-m[:,0]
    return np.vstack([p,m])
def inset(p,d):
    a=p-np.roll(p,1,0); b=np.roll(p,-1,0)-p
    na=np.c_[-a[:,1],a[:,0]]/np.linalg.norm(a,axis=1)[:,None]; nb=np.c_[-b[:,1],b[:,0]]/np.linalg.norm(b,axis=1)[:,None]
    return p+(na+nb)*d/(1+(na*nb).sum(1))[:,None]
def edge_param(mask,pitch):
    """Distance inside the mask and a thread coordinate that runs along its edge."""
    m=np.pad(mask,2); lab=np.zeros(m.shape,np.float32); on=np.zeros(m.shape,bool); off=0
    for c in cv2.findContours(m.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)[0]:
        c=c[:,0]
        if len(c)<20: continue
        s=ndi.gaussian_filter1d(c.astype(float),5,axis=0,mode='wrap')
        L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s,axis=0),axis=1))]
        n=max(1,round(L[-1]/pitch)); on[c[:,1],c[:,0]]=True; lab[c[:,1],c[:,0]]=off+L/L[-1]*n; off+=n+7
    _,(iy,ix)=ndi.distance_transform_edt(~on,return_indices=True)
    return ndi.distance_transform_edt(m)[2:-2,2:-2], lab[iy,ix][2:-2,2:-2]
def noise(shape,s): 
    n=ndi.gaussian_filter(rng.standard_normal(shape),s); return n/n.std()
def thread(phase): return np.sqrt(np.clip(1-(2*(phase%1)-1)**2,0,1))   # round cross-section
TAB=np.clip(rng.standard_normal(65536),-1.5,1.5)
def rnd(i,salt=0): return TAB[(i.astype(np.int64)*7919+salt*104729)%65536]
def smooth(x): x=np.clip(x,0,1); return x*x*(3-2*x)

def stitch(body,tan):
    Hh,Ww=body.shape; y,x=np.mgrid[0:Hh,0:Ww].astype(np.float32); px=SS
    # --- ground: wool twill, fine diagonal ribs with fuzz
    wob=noise(body.shape,10)*.10
    r=(x+y*.62)/(2.9*px)+wob; w=(x*.5-y)/(2.6*px)
    rib=thread(r)*(.72+.28*thread(w+.5*np.floor(r)))
    fuzz=noise(body.shape,(1.2,3))*.5+noise(body.shape,(3,1.2))*.5
    h=.55*rib+.10*fuzz; tone=.80+.20*rib+.045*fuzz+.03*rnd(np.floor(r)); kind=np.zeros(body.shape,np.uint8)
    # --- merrowed (overlocked) edge
    MW=6.0*px; d,s=edge_param(body,3.1*px); z=body&(d<MW)
    ph=s+d/(MW)*.9; t=thread(ph); dome=np.sqrt(np.clip(1-((d-MW*.42)/(MW*.60))**2,0,1))
    hh=1.25*dome*(.55+.45*t)+.1; tt=(.60+.40*t)*(1+.07*rnd(np.floor(ph),1))
    h=np.where(z,np.maximum(hh,h*.6),h); tone=np.where(z,tt,tone); kind[z]=1
    # shadow/pull where embroidery bites into the cloth
    do=ndi.distance_transform_edt(~tan); pull=np.exp(-do/(1.3*px)); h=h-.45*pull*~tan; tone=tone*(1-.30*pull*~tan)
    # --- tatami fill, near-vertical threads leaning towards the centre line
    lean=np.where(x<Ww/2,.20,-.20); ph=(x+lean*y)/(2.9*px)+noise(body.shape,14)*.06
    i=np.floor(ph); L=17*px; v=(y+rnd(i,2)*L)/L; t=thread(ph); end=np.abs(v%1-.5)*2
    notch=smooth((end-.86)/.14); cell=i*31+np.floor(v)
    hh=1.45+.62*t*(1-.40*notch)+.06*rnd(cell,3); tt=(.63+.37*t)*(1-.10*notch)*(1+.055*rnd(cell,4)+.03*rnd(i,5))
    h=np.where(tan,hh,h); tone=np.where(tan,tt,tone); kind[tan]=2
    # --- satin outline, threads square to the edge
    BW=4.6*px; d,s=edge_param(tan,2.7*px); z=tan&(d<BW); ph=s+d/BW*.35; t=thread(ph)
    dome=np.sqrt(np.clip(1-((d-BW*.5)/(BW*.56))**2,0,1))
    hh=.75+1.75*dome*(.72+.28*t); tt=(.58+.42*t)*(.74+.26*dome)*(1+.06*rnd(np.floor(ph),6))
    h=np.where(z,hh,h); tone=np.where(z,tt,tone); kind[z]=3
    tone=tone*(1+.025*noise(body.shape,60))                     # gentle uneven fading
    return h.astype(np.float32),tone.astype(np.float32),kind

BEV,TH=5.0,6.0      # bevel width and thickness in final px
Hs=np.zeros((N,N),np.float32); To=np.ones((N,N),np.float32); Ki=np.zeros((N,N),np.uint8); Bo=np.zeros((N,N),bool); out={}
gx=(RES-4*PW)/5
for ci,col in enumerate(COLS):
    items=[(r,)+(msgt() if r=='MSGT' else load(SRC[r])) for r in col]
    gy=(N-sum(a.shape[0] for _,a,_ in items))/(len(items)+1); assert gy>=6*SS,(col,gy/SS)
    X=round((gx+ci*(PW+gx))*SS); Y=gy
    for r,al,tan in items:
        Y0=round(Y); p=outline(al); body=np.zeros(al.shape,np.uint8)
        cv2.fillPoly(body,[np.round(p*16).astype(np.int32)],1,shift=4); body=body>0; tan&=ndi.binary_erosion(body,iterations=6*SS)
        h,t,k=stitch(body,tan)
        d=ndi.distance_transform_edt(body)/SS; q=np.clip(d/BEV,0,1); h=h*smooth(d/1.5)+TH*np.sqrt(1-(1-q)**2)
        sl=np.s_[Y0:Y0+al.shape[0],X:X+al.shape[1]]
        Hs[sl]=np.where(body,h,0); To[sl]=np.where(body,t,1); Ki[sl]=np.where(body,k,0); Bo[sl]|=body
        o=np.array([X,Y0]); ip=inset(p,BEV*SS)
        out[r]=dict(outer=((p+o+.5)/SS).tolist(),inner=((ip+o+.5)/SS).tolist(),size=[al.shape[1]/SS,al.shape[0]/SS])
        Y+=al.shape[0]+gy
n={r:3*len(v['outer'])-2 for r,v in out.items()}; print('tris',n,'total',sum(n.values()))
json.dump(dict(res=RES,thickness=TH,patches=out),open(f"{WORK}/patches.json",'w'))
np.savez(f"{WORK}/fields.npz",tone=To,kind=Ki,body=Bo); np.save(f"{WORK}/height.npy",cv2.resize(Hs,(N//2,N//2),interpolation=cv2.INTER_AREA)); np.save(f"{WORK}/bodyhalf.npy",Bo[::2,::2]&Bo[1::2,1::2]&Bo[::2,1::2]&Bo[1::2,::2])
pal=np.array([[34,33,62],[27,26,52],[206,195,165],[190,178,147]],np.float32)[Ki]*To[...,None]; pal[~Bo]=110
q=cv2.resize(pal,(RES,RES),interpolation=cv2.INTER_AREA); cv2.imwrite(f"{WORK}/draft.png",np.clip(q[...,::-1],0,255).astype(np.uint8))
