"""python 1_relief_sheet.py WORK OUT : draw every piece on one 512 sheet, write the four maps and the outlines. Flat faces, so normals come straight from the relief: no bake."""
import sys,json,os,numpy as np,cv2
from marks import *
WORK,OUT=sys.argv[1:3]; RES=512; N=RES*SS; SKIRT=1.3; PAD=2.8; KB,KR,KE=6.2,6.55,7.0; EPS=1.4    # SKIRT = bevel width, PAD = space kept round a piece (sheet px); K = px per mm; EPS = outline tolerance, px: raise for fewer tris
Z={'h':np.zeros((N,N),np.float32),'c':np.zeros((N,N,3),np.float32),'r':np.full((N,N),.3,np.float32)}; own=np.zeros((N,N),np.uint8); J={}
def offset(p,e):
    a=p-np.roll(p,1,0); b=np.roll(p,-1,0)-p; na,nb=(np.c_[v[:,1],-v[:,0]]/np.linalg.norm(v,axis=1)[:,None] for v in (a,b)); s=na+nb; return p+s*e/np.maximum(1+(na*nb).sum(1),.55)[:,None]
def loops(m):
    cs,hi=cv2.findContours(np.pad(m,2).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
    for c,h in zip(cs,hi[0]):
        q=cv2.approxPolyDP(c,EPS*SS,True)[:,0].astype(float)-1.5; A=np.sum(q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1]); out.append((q if (A>0)==(h[3]<0) else q[::-1])/SS)
    return out
def place(name,p,x,y):
    """x,y = sheet px of the piece's top left, skirt space included."""
    P=int(PAD*SS); X,Y=round(x*SS),round(y*SS); full=np.pad(p.mask,P); cov=edt(~full)<=SKIRT*1.25*SS; iy,ix=edt(~full,return_distances=False,return_indices=True); h,w=cov.shape
    assert X>=0 and Y>=0 and X+w<=N+4 and Y+h<=N+4,('off the sheet',name,X+w,Y+h); h,w=min(h,N-Y),min(w,N-X); f=lambda a:np.pad(a,((P,P),(P,P))+(((0,0),) if a.ndim==3 else ()))[iy,ix][:h,:w]; cov=cov[:h,:w]
    H=f(p.h)+3.0*dome(edt(np.pad(cov,1))[1:-1,1:-1]/SS,2.); s=np.s_[Y:Y+h,X:X+w]; assert not (own[s][cov]>0).any(),('overlap',name); own[s][cov]=len(J)+1
    for c,a in (('h',H),('c',f(p.c)),('r',f(p.r))): Z[c][s][cov]=a[cov]
    ls=[(q-[p.x0,p.y0])*p.k for q in p.edge] if p.edge else loops(p.mask) if p.eyes else []; uv=lambda q:((q+PAD+[x,y])/RES).tolist(); mm=lambda q:(q/p.k+[p.x0,p.y0]).tolist()
    J[name]=dict(outer=[mm(offset(q,SKIRT)) for q in ls],inner=[mm(q) for q in ls],uv_outer=[uv(offset(q,SKIRT)) for q in ls],uv_inner=[uv(q) for q in ls],eyes=p.eyes,k=p.k,uv0=[(x+PAD-p.x0*p.k)/RES,(y+PAD-p.y0*p.k)/RES]); print('piece',name,'verts',sum(map(len,ls)))
x=0
for n,f in BADGES.items(): p=f(KB); place('Badge_'+n,p,x,0); x+=p.W/SS+2*PAD
assert len(BARS)<=24
for i,(n,t) in enumerate(BARS.items()): place('Bar_'+n,bar(t,KR,i+20),i%3*(BAR_W*KR+2*PAD+.2),192+i//3*(BAR_H*KR+2*PAD))
place('eye',eye(KE),4,163); place('wire',wire(KE),44,163)
json.dump(dict(pieces=J,res=RES,eye=[EYE_X,EYE_OUT,EYE_R,EYE_HOLE],link=[LINK_SPAN,LINK_R],max_bars=MAX_BARS),open(f'{WORK}/pieces.json','w'))
body=own>0; iy,ix=edt(~body,return_distances=False,return_indices=True); H=Z['h'][iy,ix]; gy,gx=np.gradient(H*SS); g=np.hypot(gx,gy); t=np.minimum(1,1.25/np.maximum(g,1e-6)); gx,gy=gx*t,gy*t
n=np.dstack([-gx,gy,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=-1,keepdims=True); ao=np.ones_like(H)
for s_,a_ in ((.7,.30),(1.8,.20)): b=G(body,s_*SS); ao*=1-a_*np.clip(G(np.where(body,Z['h'],0),s_*SS)/np.maximum(b,.05)-H,0,2)
bf=body.astype(np.float32); down=lambda a:cv2.resize(a,(RES,RES),interpolation=cv2.INTER_AREA); cv=down(bf); solid=cv>.35; iy,ix=edt(~solid,return_distances=False,return_indices=True); far=edt(~solid)
def finish(a,flat): v=down(a*(bf[...,None] if a.ndim==3 else bf))/np.maximum(cv[...,None] if a.ndim==3 else cv,1e-3); v=v[iy,ix]; v[far>6]=flat; return v
save=lambda nm,a:cv2.imwrite(f'{OUT}/textures/Marksmanship_{nm}.png',np.uint8(np.clip(a*255+.5,0,255)))
nn=finish(n.astype(np.float32),np.float32([0,0,1])); nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
save('Color',finish(np.clip(Z['c']/255,0,1)*(.35+.65*ao)[...,None],SILVER/255)[...,::-1]); save('Normal',(nn/2+.5)[...,::-1]); save('Roughness',finish(np.clip(Z['r'],.08,1),.3)); save('Metalness',np.ones((RES,RES),np.float32)); print('CHECK sheet covered',round(float(solid.mean()),3))
