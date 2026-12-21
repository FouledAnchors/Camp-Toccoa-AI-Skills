"""Shapes, stitches and colours of every shoulder patch. Each function returns a Patch whose fields are SS times the sheet scale.
Coordinates are pixels of the reference photo, so a shape can be checked against its photo directly."""
import numpy as np,cv2
from scipy import ndimage as ndi
SS=4; edt=ndi.distance_transform_edt; G=lambda a,s:ndi.gaussian_filter(np.asarray(a,np.float32),s)
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1)); thread=lambda p:np.sqrt(np.clip(1-(2*(p%1)-1)**2,0,1)); dome=lambda d,D:np.sqrt(1-(1-np.clip(d/D,0,1))**2)
TAB=np.clip(np.random.default_rng(1944).standard_normal(65536),-1.6,1.6); rnd=lambda i,s=0:TAB[(np.floor(i).astype(np.int64)*7919+s*104729)%65536]
A=lambda *p:np.array(p,float).reshape(-1,2); C=lambda *c:np.float32(c)
def mirror(P,cx): P=np.asarray(P,float); Q=P[::-1].copy(); Q[:,0]=2*cx-Q[:,0]; return np.vstack([P,Q[abs(Q[:,0]-cx)>.5]])     # right half, top to bottom -> whole outline
def curve(P,closed=False,n=10):
    """Catmull-Rom through the traced points."""
    P=np.asarray(P,float); Q=np.vstack([P[-1],P,P[:2]]) if closed else np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); t=np.linspace(0,1,n,endpoint=False)[:,None]; o=[]
    for a,b,c,d in zip(Q,Q[1:],Q[2:],Q[3:]): o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    return np.vstack(o+([] if closed else [P[-1:]]))
def ellipse(cx,cy,rx,ry,deg=0,n=40): t=np.arange(n)*2*np.pi/n; a=np.radians(deg); x,y=rx*np.cos(t),ry*np.sin(t); return np.c_[cx+x*np.cos(a)-y*np.sin(a),cy+x*np.sin(a)+y*np.cos(a)]
class Patch:
    """Canvas of w sheet pixels covering the box (x0,y0,x1,y1) of the reference."""
    def __init__(s,box,w):
        s.x0,s.y0,x1,y1=box; s.W=round(w)*SS; s.k=s.W/(x1-s.x0); s.H=int(np.ceil((y1-s.y0)*s.k/SS))*SS; s.y,s.x=np.mgrid[:s.H,:s.W].astype(np.float32)+.5; s.X,s.Y=s.x/s.k+s.x0,s.y/s.k+s.y0
        s.h=np.zeros((s.H,s.W),np.float32); s.c=np.zeros((s.H,s.W,3),np.float32); s.r=np.full((s.H,s.W),.8,np.float32); s.n=0
    def poly(s,P): z=np.zeros((s.H,s.W),np.uint8); cv2.fillPoly(z,[np.int32(np.round((np.asarray(P,float)-[s.x0,s.y0])*s.k*16-8))],1,shift=4); return z>0
    def blob(s,P): return s.poly(curve(P,True))
    def sink(s,z,a=1): d=edt(~z); q=np.exp(-d/(1.1*SS))*~z*a; s.h-=.4*q; s.c*=(1-.36*q)[...,None]        # cloth pulled in and shaded where stitching bites
    def put(s,z,h,c,shade,r): s.h[z]=np.broadcast_to(h,z.shape)[z]; s.c[z]=(np.float32(c)*np.asarray(shade,np.float32)[...,None])[z]; s.r[z]=r
    def outline(s,P,smooth=False): s.mask=s.blob(P) if smooth else s.poly(P); s.edge=edt(np.pad(s.mask,2))[2:-2,2:-2]; return s.mask
    # --- stitches
    def felt(s,c):
        f=lambda q,n:(lambda a:a/a.std())(G(np.random.default_rng(n).standard_normal((s.H,s.W)),q)); z=.5*f((2,6),1)+.5*f((6,2),2)+.35*f((1.5,1.5),3); s.put(s.mask,.16*z,c,1+.085*np.clip(z,-2,2),.95)
    def fill(s,z,c,deg=0,pitch=2.6,L=13,up=.2,r=.64,step=None):
        """Offset rows of thread running at deg (0 = level). step lines the thread ends up in ribs, as machine-made patches do."""
        s.n+=10; a=np.radians(deg); v=s.x*np.cos(a)+s.y*np.sin(a); u=s.y*np.cos(a)-s.x*np.sin(a); ph=u/(pitch*SS); i=np.floor(ph); q=(v+(rnd(i,s.n) if step is None else step*(i%2)+.07*rnd(i,s.n))*L*SS)/(L*SS); t=thread(ph); e=sm((abs(q%1-.5)*2-.80)/.20)
        s.put(z,up+.62*t*(1-(.16 if step is None else .30)*e),c,(.63+.37*t)*(1-(.035 if step is None else .15)*e)*(1+.018*rnd(i*31+np.floor(q),s.n+1)+.03*rnd(i,s.n+2)),r)
    def satin(s,z,c,deg,pitch=2.5,up=.7,r=.52,wide=4,sink=True):
        """Solid shape covered by side-by-side threads at deg."""
        s.n+=10; a=np.radians(deg); ph=(s.y*np.cos(a)-s.x*np.sin(a))/(pitch*SS); t=thread(ph); dm=dome(edt(z),wide*SS)
        if sink: s.sink(z)
        s.put(z,up+1.5*dm+.45*t*dm,c,(.60+.40*t)*(.78+.24*dm)*(1+.05*rnd(ph,s.n)),r)
    def border(s,c,w,pitch=2.6,r=.62,z=None,up=.3):
        """Overlocked edge, w reference pixels wide."""
        s.n+=10; B=w*s.k; m=np.pad(s.mask,2); on=np.zeros(m.shape,bool); lab=np.zeros(m.shape,np.float32); q=max(cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0]; f=ndi.gaussian_filter1d(q.astype(float),6,axis=0,mode='wrap')
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(f,axis=0),axis=1))]; on[q[:,1],q[:,0]]=True; lab[q[:,1],q[:,0]]=l/l[-1]*round(l[-1]/(pitch*SS)); iy,ix=edt(~on,return_distances=False,return_indices=True); ph=lab[iy,ix][2:-2,2:-2]+s.edge/B*.4; t=thread(ph)
        z=s.mask&(s.edge<B*(1+.04*rnd(ph,s.n))); dm=dome(np.minimum(s.edge,np.maximum(B-s.edge,0))+1,B*.45); s.sink(z|~s.mask); s.put(z,up+1.6*dm+.45*t*dm,c,(.58+.42*t)*(.74+.28*dm)*(1+.05*rnd(ph,s.n)),r)
    def strokes(s,L,c,w,pitch=2.4,up=.8,r=.52,smooth=True,high=1.5,sink=1,rough=.07):
        """Satin lines: threads square to each path. A path is points, or (points, widths along it)."""
        out=[]; tot=np.zeros((s.H,s.W),bool); s.n+=10
        for j,P in enumerate(L):
            P,ws=P if isinstance(P,tuple) else (P,(w,w)); P=curve(P) if smooth and len(P)>2 else np.asarray(P,float); q=(P-[s.x0,s.y0])*s.k; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; t=np.arange(0,d[-1]+.5,.7); X=np.interp(t,d,q[:,0]); Y=np.interp(t,d,q[:,1])
            m=int(max(ws)*s.k)+4; x0,y0=max(int(X.min())-m,0),max(int(Y.min())-m,0); x1,y1=min(int(X.max())+m,s.W),min(int(Y.max())+m,s.H); on=np.ones((y1-y0,x1-x0),bool); lab=np.zeros(on.shape,np.float32); a,b=np.clip(Y.astype(int)-y0,0,y1-y0-1),np.clip(X.astype(int)-x0,0,x1-x0-1); on[a,b]=False; lab[a,b]=t
            D,(iy,ix)=edt(on,return_indices=True); l=lab[iy,ix]; n=max(1,round(d[-1]/(pitch*SS))); ph=l/max(d[-1],1)*n; hw=np.interp(l/max(d[-1],1),np.linspace(0,1,len(ws)),ws)*s.k/2*(1+rough*rnd(ph,s.n+j)); z=np.zeros_like(tot); z[y0:y1,x0:x1]=D<hw; F=lambda v:(lambda o:(o.__setitem__(np.s_[y0:y1,x0:x1],v),o)[1])(np.zeros((s.H,s.W),np.float32)); tot|=z; out.append((z,F(ph),F(np.clip(1-D/np.maximum(hw,1),0,1))))
        if sink: s.sink(tot,sink)
        for j,(z,ph,e) in enumerate(out): t=thread(ph); dm=dome(e,.9); s.put(z,up+high*dm+.45*t*dm,c,(.60+.40*t)*(.74+.28*dm)*(1+.05*rnd(ph,s.n+j)),r)
        return tot
BLACK,OD=C(40,38,40),C(98,88,62)

def airborne(w):
    p=Patch((40,34,502,212),w); p.outline(curve(mirror(A(271,36,330,40,390,54,442,76,490,101),271)[np.r_[5:9,0:5]],n=6).tolist()+[[497,150],[492,203],[482,208]]+curve(A(474,199,430,166,380,145,330,133,271,129,212,133,162,145,112,166,68,199),n=6).tolist()+[[60,208],[50,203],[45,150]])
    p.fill(p.mask,BLACK,0); p.border(C(46,44,46),13)
    p.strokes([A(94,99,74,163),A(96,99,117,146),A(83,135,108,127),A(131,80,140,134),A(156,72,163,119),A(156,71,180,67,190,79,182,92,161,96),A(177,95,193,114),A(213,62,213,106),A(213,62,239,62,247,73,238,83,215,84),A(236,84,249,95,240,106,213,106),np.vstack([ellipse(290,86,18,21,n=14),ellipse(290,86,18,21,n=14)[:1]]),
        A(337,68,331,113),A(337,68,358,69,366,82,355,93,334,92),A(349,95,364,117),A(394,79,383,122),A(395,80,411,138),A(427,91,414,138),A(446,101,436,148),A(446,102,470,118),A(441,124,464,139),A(436,148,463,168)],C(232,146,40),13.5); return p
def eagle(w):
    p=Patch((52,220,488,722),w); p.outline(mirror(np.vstack([A(270,222,400,228,476,231),curve(A(486,244,468,276,453,305,447,340,450,400,452,500,450,560,440,604,415,637,380,659,330,671,300,688,285,708),n=5),A(270,721)]),270)); p.fill(p.mask,BLACK,0); p.border(C(46,44,46),23)
    head=p.poly(A(192,280,200,270,225,266,265,267,295,275,320,290,340,315,355,350,370,380,383,402,405,418,425,432,418,452,405,466,390,468,372,461,384,480,386,522,375,520,351,499,356,520,353,553,338,543,321,531,330,555,328,587,315,578,301,561,299,580,296,600,285,616,276,600,268,573,260,591,245,611,235,613,229,606,236,570,240,530,250,495,257,470,255,440,245,420,230,360,200,300))
    beak=p.poly(A(187,275,205,300,225,335,245,365,257,385,259,405,248,425,238,430,215,418,180,408,150,400,135,382,165,385,200,386,228,384,225,370,200,358,165,340,145,330,110,331,112,312,130,292,160,280,180,273)); tongue=p.poly(A(154,357,180,351,200,361,229,372,228,388,200,387,175,376))
    p.sink(head|beak|tongue); p.fill(head,C(240,230,214),0,up=1.0,r=.55,L=11); p.satin(tongue,C(214,36,40),80,up=.7,wide=3); p.satin(beak,C(236,162,50),68,up=1.3,wide=5); p.satin(p.blob(A(221,309,240,300,256,305,271,320,259,326,248,332,235,328,228,318)),C(34,32,34),80,up=1.2,wide=3); return p
def third(w):
    p=Patch((0,0,320,320),w); p.outline(A(0,0,320,0,320,320,0,320)); u=((p.X-21)+(p.Y-21))/278; i=sum((u>b).astype(int) for b in (.345,.585,.88,1.15,1.44,1.675)); p.fill(p.mask&(i%2==0),C(38,64,156),90,L=15); p.fill(p.mask&(i%2==1),C(236,228,212),90,L=15)
    e=edt(i%2==0)*(i%2==0)+edt(i%2==1)*(i%2==1); g=np.exp(-e/(.7*SS)); p.c*=(1-.28*g)[...,None]; p.h-=.35*g; p.border(OD,21); return p
def armored(w):
    p=Patch((3,13,347,335),w); p.outline(mirror(A(175,14,181,18,345,326,342,334),175)); lo=p.Y>np.where(p.X<175,186+(p.X-92)*.62,186+(258-p.X)*.62); y=~lo
    for z,c in ((y,C(250,206,60)),(lo&(p.X<175),C(48,92,200)),(lo&(p.X>=175),C(212,34,48))): p.fill(p.mask&z,c,0,L=10,step=0)
    for z in (y,lo&(p.X<175)): g=np.exp(-np.minimum(edt(z)+999*~z,edt(~z)+999*z)/(.7*SS)); p.c*=(1-.28*g)[...,None]; p.h-=.3*g
    p.border(OD,15); K=C(36,32,36)
    ln=lambda x,y,a,b,d:np.vstack([ellipse(x,y,a,b,d,14),ellipse(x,y,a,b,d,14)[:1]])
    p.strokes([ln(*q) for q in ((108,188,12,6,-38),(168,182,12,5.5,0),(211,187,12,6,2),(238,190,11,6,38),(253,216,15,6,88),(241,246,13,6,-42),(214,252,13,6,2),(188,252,13,6,0),(161,252,13,6,0),(134,249,13,6,-8),(107,242,13,6,42),(93,216,16,6,90))],K,5.2,pitch=2.1,high=1.0,up=.9)
    p.strokes([ln(122,218,17,17,0),ln(122,218,6,6,0)]+[A(122+7*np.cos(a),218+7*np.sin(a),122+16*np.cos(a),218+16*np.sin(a)) for a in np.arange(6)*np.pi/3+.3]+[A(212,203,226,199,240,206,246,219,242,234,234,243)],K,4.8,pitch=2.1,high=1.0,up=.9)
    a0,a1=np.float64([120,187]),np.float64([227,228]); ax=(a1-a0)/np.linalg.norm(a1-a0); up=np.array([-ax[1],ax[0]]); R=13.5; arc=lambda c,d,t:c+np.outer(np.cos(t),ax)*d+np.outer(np.sin(t),up)*R; t=np.linspace(np.pi/2,-np.pi/2,15)      # straight barrel: parallel sides, round ends
    p.satin(p.poly(np.vstack([arc(a1,6,t),arc(a0,-3,-t)])),K,np.degrees(np.arctan2(ax[1],ax[0])),up=1.5,wide=7); p.strokes([arc(a1-ax*1.5,-6,t[1:-1])],C(62,58,62),3,up=2.6,high=.5,sink=.6)
    p.satin(p.poly(A(221,141,221,161,204,188,200,183,192,203,187,191,164,221,158,229,150,246,148,231,109,279,103,278,144,222,152,206,156,217,183,178,193,162,197,172,215,144)),C(222,44,52),-50,up=2.4,wide=3.5)
    p.strokes([A(159,106,164,97,175,93,185,98,186,110,178,124,163,139),A(154,141.5,191,141.5)],K,10,up=1.0); return p
def shaef(w):
    p=Patch((69,34,593,758),w); p.outline(mirror(curve(A(331,36,400,41,480,61,560,93,582,106,591,126,588,180,575,280,548,400,505,520,440,630,380,705,345,748,331,756),n=5),331)); p.fill(p.mask,BLACK*.86,0); inn=p.mask&(p.edge>33*p.k); v=p.Y-54*((p.X-331)/226)**2
    b=[74,117,138,153,169,184,200]; p.sink(inn&(v>b[0])&(v<b[-1])); p.fill(inn&(v>b[0])&(v<b[1]),C(172,200,204),0,up=.4,L=9)
    for j,c in enumerate((C(224,66,36),C(226,186,66),C(232,216,48),C(150,206,120),C(48,44,150)),1): z=inn&(v>=b[j])&(v<b[j+1]); e=np.minimum(v-b[j],b[j+1]-v)*p.k; dm=dome(np.maximum(e,0)+.8,(b[j+1]-b[j])*p.k*.5); ph=p.x/(2.4*SS)+.5*j; t=thread(ph); p.put(z,.5+.95*dm+.4*t*dm,c,(.62+.38*t)*(.80+.22*dm)*(1+.05*rnd(ph,900+j)),.55)
    p.border(C(40,38,40),31); R=C(226,62,40); T=lambda a,*q:(A(*q),a)
    f=(10,18,21); p.satin(p.blob(A(318,372,322,580,300,572,300,520,296,470,304,420))|p.blob(A(350,340,346,584,368,574,372,520,372,460,366,400,362,350)),R,0,up=.9,wide=4)
    p.strokes([T(f,300,286,308,320,318,368),T(f,287,328,290,360,318,396),T(f,289,395,298,420,322,446),T(f,294,444,304,466,322,488),T(f,284,474,296,502,324,534),T(f,287,530,300,554,322,574),T(f,360,282,359,320,350,366),T((8,14,17),371,314,372,345,360,390),T(f,386,353,380,390,356,436),T(f,390,424,376,452,356,500),T(f,390,485,374,514,356,546),T(f,390,540,376,562,356,580)],R,14,up=.95,high=1.2)
    p.strokes([(A(331,214,333,240,336,400,338,582),(6,22,23,23))],C(206,206,198),22,up=1.5); p.strokes([(A(334,238,336,400,339,578),(4,8,8))],C(112,114,110),8,up=2.6,high=.4,sink=.5,pitch=2.2); Y=C(234,206,74)
    p.strokes([A(264,553,277,572,300,586,338,588,376,586,400,571,412,551)],Y,13,up=1.7); p.strokes([(A(338,594,340,640,342,672),(22,28,34))],Y,28,up=1.7,smooth=False); p.strokes([A(327,671,356,671)],Y,24,up=1.9); return p
def oss(w):
    p=Patch((8,6,246,348),w); p.outline(ellipse(127,177,118.5,170.5,n=96)); p.fill(p.mask,C(40,37,56),0,L=9,step=0); g=C(236,166,44); S=p.poly(mirror(np.vstack([curve(A(127,24,134,42,142,63,153,87,171,113,191,139,200,156,202,172,199,188,191,203,177,214),n=8),curve(A(176,213,171,198,160,185,148,179.5,141,179),n=5),A(143,214,149,262,155,312,157,341)]),127))
    p.sink(S); p.fill(S,g,90,up=1.0,L=10,r=.55,step=0); e=np.exp(-edt(S)/(1.2*SS))*S; p.c*=(1-.22*e)[...,None]; p.h-=.5*e; p.strokes([A(112,216,146,216)],g*1.03,8.5,up=1.5); p.strokes([A(104,312,151,312)],g*1.03,10,up=1.5); p.border(g*.98,14.5); return p
def pathfinder(w):
    p=Patch((14,62,338,310),w); p.outline(curve(A(17,125,24,102,40,83,66,73,100,67,125,64,152,70,178,78,194,86,225,82,260,82,290,86,318,82,331,76,336,86,333,108,322,128,315,146,303,168,285,190,262,207,238,216,220,228,185,236,168,248,126,252,120,275,106,300,84,308,62,306,46,294,38,270,32,240,24,205,18,165),True,5)); p.felt(C(36,33,42)); g,n,R=C(232,158,46),C(34,60,104),C(206,46,44)
    red=p.poly(curve(A(47,150,45,141,52,126,64,110,80,98,94,91,95,99,88,114,104,112,122,104,145,105,156,101,160,92,157,84,164,87,171,98,168,112,158,121,150,123,160,131,172,143,164,150,150,145,135,141,127,141,134,153,118,150,98,151),True,5)); p.satin(red,R,72,up=.9); p.satin(p.poly(curve(A(60,151,64,138,74,129,92,127,113,121,115,126,104,133,108,137,118,136,117,140,104,144,97,151),True,5)),C(140,146,116),55,up=1.5,wide=3)
    p.satin(p.poly(curve(A(213,186,222,177,238,170,258,171,270,167,279,169,270,181,255,191,240,195,222,192),True,5)),R,35,up=.9)
    t=p.poly(A(50,152,56,150,108,150,114,158,112,168,104,184,97,205,98,225,100,240,97,261,100,264,100,273,96,276,91,279,90,284,84,287,78,285,74,279,67,276,64,270,65,264,69,261,64,225,58,180,53,170)); p.satin(t,g,0,up=1.0,wide=6)
    N=dict(pitch=2.2,up=1.9,high=.55,sink=.8,r=.6,smooth=False); p.strokes([A(51,160,112,159),A(54,172,110,169),A(60,187,84,172),A(62,202,108,176),A(64,220,100,198),A(66,235,98,214),A(68,251,99,230),A(80,259,99,245),A(69,262,98,261),A(69,277,96,276)],n,2.9,**N)
    wing=p.poly(A(97,204,104,192,150,175,180,140,200,134,285,122,284,128,272,145,262,156,232,168,214,178,209,188,186,209,165,219,120,228,100,216)); p.sink(wing); p.satin(wing,n,30,up=.5,sink=False)
    F=(7,9,8.4); Q=lambda *q:(A(*q),F); p.strokes([Q(200,160,245,164),Q(194,165,226,172),Q(199,153.5,264,155),Q(196,146,278,141.5),Q(190,139.5,286,128)]+[Q(*q) for q in ((104,206,113,227),(111,204,125,228),(121,203,138,225),(131,201,148,222),(141,198,158,219),(151,194,170,217),(160,189,182,213),(169,183,190,206),(178,177,199,199),(186,170,211,189),(191,166,216,181))],g,8,up=1.2,high=1.5,sink=0)
    p.strokes([(A(*q),(6.4,7.8,6.8)) for q in ((106,196,111,207),(115,193,120,205),(124,190,130,202),(133,187,140,199),(142,183,150,195),(151,178,160,191),(159,171,169,185),(167,163,178,177),(174,154,187,169),(181,145,195,160))],g*1.02,7,up=2.1,high=1.2,sink=.9)
    p.strokes([(A(101,216,96,206,97,195,106,188,125,182,146,172,163,156,176,138,190,128,220,126,255,122,276,115,290,110),(7,10,11,11.5,11.5,11,5))],g,11,up=2.0,high=1.8); return p
def ranger(w):
    p=Patch((17,6,493,274),w); p.outline(mirror(np.vstack([curve(A(255,9,305,13,350,25,392,41,420,57),n=4),A(429,82,489,124,489,165,482,266,476,270),curve(A(440,240,405,214,362,192,349,178,341,153),n=3),curve(A(340,153,300,145,255,142),n=4)]),255)); p.felt(C(40,39,39)); R=C(176,36,46)
    top=A(102,76,107,67,130,56,170,43,210,36,255,33,300,36,340,43,380,56,403,67,408,76); 
    fl=lambda q,m:[ (lambda P:np.c_[2*255-P[:,0],P[:,1]] if m else P)(A(*a)) for a in q]
    p.strokes([top,A(106,152,140,137,180,123,220,116,255,114,290,116,330,123,370,137,404,152)],R,7.4); half=((102,74,102,100,105,152),(101,96,38,135,42,226,142,170,142,158,106,152),(142,160,142,139)); p.strokes(fl(half,0)+fl(half,1),R,7.4,smooth=False); T=C(222,190,134)
    p.strokes([A(117,78,123,132),A(112,81,128,72,146,71,155,82,151,95,140,102,124,107),A(137,103,147,115,162,112),A(117,134,131,131),A(184,54,171,115),A(186,54,206,106),A(177,94,200,91),A(165,117,179,114),A(200,108,212,106),A(217,50,220,105),A(217,50,247,103),A(246,46,248,104),A(212,51,221,49),A(214,107,226,106),
        A(294,60,285,49,272,49,261,62,260,80,266,97,277,104,289,97,293,79),A(278,76,298,78),A(309,53,309,108),A(305,52,340,61),A(309,83,331,84),A(305,109,338,112),A(355,62,349,122),A(349,60,370,68,384,82,381,96,368,102,354,100),A(366,103,375,120,384,131,396,130),A(343,120,356,126)],T,7.4,pitch=2.2)
    p.strokes([A(47,154,53,142,66,136),A(66,137,58,157),A(58,158,71,165,76,178,72,191,62,195,53,187),A(417,118,413,181),A(414,118,428,125,430,137,417,146),A(418,146,433,156,435,172,427,184,413,182,400,175)],T,6.8,pitch=2.2); p.strokes([A(70,129,75,155),A(70,130,80,127,82,136,73,143),A(76,143,86,152),A(87,119,92,146),A(86,119,95,118,99,130,97,142,91,146),A(445,138,443,170),A(446,139,456,178),A(461,148,457,178)],T,4.9,pitch=2.2); return p
def fssf(w):
    p=Patch((37,33,341,692),w); P=mirror(A(189,35,203,39,240,88,275,148,305,220,325,300,333,400,337,480,338,542,330,564,306,578,286,573,264,548,252,550,251,566,262,640,264,678,252,689,189,690),189); p.outline(curve(P,True,4)); c=C(178,42,40); p.fill(p.mask,c,0,L=11); p.border(c*1.02,20); W=C(238,236,234)
    a=lambda x,y,h=45,q=19:[A(x,y,x-q,y+h),A(x,y,x+q,y+h),A(x-q*.62,y+h*.70,x+q*.62,y+h*.70)]
    p.strokes([A(129,172,130,200,142,213,154,200,155,172),A(203,180,189,171,174,180,179,191,196,197,202,207,189,215,172,209)]+a(234,172,43,17)+[A(206,265,189,255,172,263,167,277,174,290,190,296,206,288)]+a(189,310)+[A(171,368,171,410),A(171,368,207,410),A(207,368,207,410)]+a(189,421)+[A(171,480,171,520),A(171,480,192,480,208,491,207,509,192,520,171,520)]+a(189,532),W,10.5,pitch=2.2); return p
def kiska(w):
    p=Patch((264,40,1158,934),w); p.outline(ellipse(711,487,445,445,n=96)); p.fill(p.mask,C(40,76,178),90,L=8); p.border(C(208,202,194),48); K,W=C(38,38,44),C(230,226,218)
    p.satin(p.poly(A(655,145,670,128,763,128,778,148,774,185,760,208,758,382,757,402,800,406,830,424,840,448,832,472,800,454,757,446,761,520,772,620,767,700,751,760,721,840,697,880,685,872,672,800,650,742,620,706,640,660,655,600,662,500,666,448,632,430,626,396,646,390,666,400,665,210,652,185)),K,0,up=.8,wide=5)
    p.satin(p.poly(A(677,446,700,448,718,472,745,480,750,560,757,650,750,720,725,800,703,860,696,858,690,790,674,728,650,710,661,650,672,560,676,500)),W,0,up=1.6,wide=4); p.strokes([A(690,518,691,600,683,676,670,714)],K,13,up=2.0,high=.8,sink=.7); p.strokes([A(680,221,742,221)],W,17,up=1.6,high=1); p.strokes([A(677,375,742,376)],W,12,up=1.6,high=1); p.strokes([A(641,412,700,427,790,429,828,452)],W,15,up=1.6); return p
# name: (function, real width in mm, width on the sheet in px before the layout scales everything together)
PATCHES={'101st_Airborne':(eagle,57,142),'Airborne_Tab':(airborne,60,160),'3rd_Infantry':(third,57,112),'2nd_Armored':(armored,92,196),'SHAEF':(shaef,60,134),'OSS':(oss,51,100),'Pathfinder':(pathfinder,76,186),'3rd_Ranger_Bn':(ranger,108,252),'First_Special_Service_Force':(fssf,45,92),'Kiska_Task_Force':(kiska,60,118)}
