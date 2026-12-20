"""python 1_stitch_sheet.py WORK : felt + satin bar height/tone fields, 4x supersampled."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,cv2
from scipy import ndimage as ndi
from stripe_common import *
WORK=sys.argv[1]; SS=4; N=RES*SS; rng=np.random.default_rng(1944); sx,sy=KX*SS,KY*SS
thread=lambda p:np.sqrt(np.clip(1-(2*(p%1)-1)**2,0,1)); sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
def noise(s,seed): n=ndi.gaussian_filter(np.random.default_rng(seed).standard_normal((N,N)).astype(np.float32),s); return n/n.std()
# felt: thousands of short curly wool fibres laid over each other
F=np.full((N,N),110,np.uint8)
for _ in range(170000):
    x,y=rng.uniform(0,N,2); a=rng.uniform(0,2*np.pi); k=rng.normal(0,.35); p=[]
    for _ in range(5): p.append((x,y)); x+=np.cos(a)*.4*sx; y+=np.sin(a)*.4*sy; a+=k
    cv2.polylines(F,[np.int32(np.array(p)*16)],False,int(np.clip(rng.normal(125,48),10,245)),int(rng.integers(1,4)),cv2.LINE_AA,4)
F=ndi.gaussian_filter(F.astype(np.float32),1.1)/255; F=(F-F.mean())/F.std()
fh=.045*F+.05*noise(14,1); ft=1+.13*F+.045*noise(12,2)+.03*noise(70,3)
Hh=np.zeros((N,N),np.float32); To=np.ones((N,N),np.float32); Ki=np.zeros((N,N),np.uint8); Bo=np.zeros((N,N),bool)
yy,xx=np.mgrid[0:N,0:N].astype(np.float32); yy+=.5; xx+=.5
for n in range(1,7):
    ox,oy=origin(n); H=height(n); X=(xx/SS-ox)/KX; Y=(yy/SS-oy)/KY; body=(X>=0)&(X<=PW)&(Y>=0)&(Y<=H)
    h,t=fh.copy(),ft.copy()
    for b in range(n):
        r=np.random.default_rng(n*10+b); dy=Y-EDGE-b*PITCH-r.normal(0,.12); dx=X-PW/2-r.normal(0,.15); dy=dy+dx*r.normal(0,.004)   # hand-fed, never perfectly level
        near=(abs(dy)<BH)&(abs(dx)<BW/2+2)
        ph=(dx+.07*dy+BW/2)/.74+.07*noise(14,50+n); i=np.clip(np.floor(ph),-1,80).astype(int)+1; th=thread(ph); J=r.normal(0,1,(82,4)).clip(-1.7,1.7)
        top=BH/2+.13*J[i,0]-.30*(1-th); bot=BH/2+.13*J[i,1]-.30*(1-th); s=np.where(dy<0,-dy/top,dy/bot)
        ins=near&(s<1)&(abs(dx)<BW/2+.1*J[0,0]); q=np.clip((1-s)/.30,0,1); endc=np.clip((BW/2-abs(dx))/.8,0,1)
        dome=np.sqrt(1-(1-q)**2)*(.45+.55*np.sqrt(1-(1-endc)**2))
        rim=sm((s-.60+.07*J[i,2])/.10)                                  # edge-run stitches sit over the filling
        hh=.25+1.15*dome+.30*th*dome+.14*rim*dome+.05*J[i,3]; tt=(.64+.36*th)*(.80+.20*dome)*(1+.05*J[i,3])*(1+.06*rim)*(1.04-.10*abs(s-.3))
        d=ndi.distance_transform_edt(~ins,sampling=(1/sy,1/sx)); pull=np.exp(-d/.55)*~ins
        h=np.where(ins,hh,h-.28*pull); t=np.where(ins,tt,t*(1-.38*pull)); Ki[ins&body]=1
    e=np.minimum(np.minimum(X,PW-X),np.minimum(Y,H-Y)); q=np.clip(e/BEV,0,1); h=h*sm(e/.5)+TH*np.sqrt(1-(1-q)**2)
    Hh[body]=h[body]; To[body]=t[body]; Bo|=body
np.savez(f"{WORK}/fields.npz",tone=To,kind=Ki,body=Bo); np.save(f"{WORK}/height.npy",Hh); np.save(f"{WORK}/body.npy",Bo)
