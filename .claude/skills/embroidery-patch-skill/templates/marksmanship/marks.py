"""Everything you would tweak: badge shapes, bar names, sizes, finish. All shapes are in mm, origin at the badge centre, y down.
Measured on the reference photos at 1 inch across the Marksman and Sharpshooter crosses."""
import numpy as np,cv2
from scipy import ndimage as ndi
SS=4
SILVER,DARK,MID=np.float32([206,205,203]),np.float32([40,41,44]),np.float32([92,92,94])      # polished edges, blackened recesses, Marksman field
# --- bars: add a line here for a new category (24 slots on the sheet) ---------------------------------------
BARS={'Rifle':'RIFLE','Pistol':'PISTOL','Carbine':'CARBINE','Auto_Rifle':'AUTO. RIFLE','Machine_Gun':'MACHINE GUN','Grenade':'GRENADE','Hand_Grenade':'HAND GRENADE',
      'Expert':'EXPERT','Sharpshooter':'SHARPSHOOTER','Marksman':'MARKSMAN',                                    # the ten in the photos
      'Sub_Machine_Gun':'SUB MACHINE GUN','Bayonet':'BAYONET','Mortar':'MORTAR','Rocket_Launcher':'ROCKET LAUNCHER','Tank_Weapons':'TANK WEAPONS','Small_Bore':'SMALL BORE','Flamethrower':'FLAMETHROWER'}
BAR_W,BAR_H,BAR_RIM=25.1,5.25,.75
# --- hanging hardware: shared by every badge and bar --------------------------------------------------------
EYE_X,EYE_OUT,EYE_R,EYE_HOLE=8.4,1.25,1.62,.86      # eyelets sit at +-EYE_X, centred EYE_OUT beyond the edge; outer and hole radius
LINK_SPAN,LINK_R=3.4,.43                            # hole centre to hole centre, wire radius
MAX_BARS=5                                          # one combined link mesh is made for each bar count up to this
edt=ndi.distance_transform_edt; G=lambda a,s:ndi.gaussian_filter(np.asarray(a,np.float32),s); sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
dome=lambda d,D:np.sqrt(1-(1-np.clip(d/D,0,1))**2)
class Piece:
    """Canvas at SS times the sheet scale k (px per mm) over the box x0,y0,x1,y1 (mm). h = relief in sheet px, c = colour, r = roughness."""
    def __init__(s,k,box):
        s.k=k; s.q=k*SS; s.x0,s.y0,x1,y1=box; s.W,s.H=round((x1-s.x0)*s.q),round((y1-s.y0)*s.q); y,x=np.mgrid[:s.H,:s.W]; s.X,s.Y=np.float32((x+.5)/s.q+s.x0),np.float32((y+.5)/s.q+s.y0)
        s.h=np.zeros((s.H,s.W),np.float32); s.c=np.tile(SILVER,(s.H,s.W,1)); s.r=np.full((s.H,s.W),.3,np.float32); s.mask=np.zeros((s.H,s.W),bool); s.eyes=[]; s.edge=None
    def poly(s,P):
        z=np.zeros((s.H,s.W),np.uint8); cv2.fillPoly(z,[np.int32(np.round((np.asarray(P,float)-[s.x0,s.y0])*s.q*16-8))],1,shift=4); return z>0
    def put(s,z,h,col=None,r=None):
        s.h[z]=(h[z] if np.ndim(h) else h); s.mask|=z
        if col is not None: s.c[z]=col
        if r is not None: s.r[z]=r
    def field(s,z,h,col,seed=1,grain=.42):                                  # blackened, pebbled recess
        n=np.random.default_rng(seed).standard_normal(z.shape); n=G(n,.5*SS); n=np.clip(n/n.std(),-2,2); s.put(z,h+grain*n,None,.55); s.c[z]=(col*(1+.13*n[...,None]))[z]
rot=lambda P:[(-y,x) for x,y in P]
def four(P):
    out=[]
    for _ in range(4): out+=P; P=rot(P)
    return np.array(out,float)
def cross(p,P,rim,rings,field,up=0,dished=0):
    z=p.poly(P); d=edt(np.pad(z,1))[1:-1,1:-1]/p.q; p.field(z,up+dished*sm(d/5),field,1,.13 if dished else .27)
    e=z&(d<rim); p.put(e,up+1.7*dome(np.minimum(d,rim-d)+.12,rim*.5),SILVER,.28)
    for i,(a,b) in enumerate(rings):                                        # each ring clears its inside back to a field, outer ring first
        q=np.hypot(p.X,p.Y); p.field(q<a,up,field,i+5,.27); e=(q<a)&(q>b); p.put(e,up+.5*(i==0)+1.9*dome(np.minimum(a-q,q-b)+.12,(a-b)/2),SILVER,.26)
    return z
def straight_edge(P): return [np.asarray(P,float)]                         # exact corners, so the outline is not traced
U=25.4/191
MK=four([(-76,-95.5),(76,-95.5),(31,-36.5),(36.5,-31)])*U
SH=four([(-75,-95.5),(75,-95.5),(37.4,-45.6),(41.7,-41.7),(45.6,-37.4)])*U
def marksman(k):
    p=Piece(k,(-12.7,-12.7,12.7,12.7)); cross(p,MK,1.25,[],MID,dished=.8); p.edge=straight_edge(MK); p.eyes=[12.7]; return p
def sharpshooter(k):
    p=Piece(k,(-12.7,-12.7,12.7,12.7)); cross(p,SH,1.15,[(59*U,47*U),(36*U,24*U)],DARK); p.edge=straight_edge(SH); p.eyes=[12.7]; return p
# --- Expert: the small cross in a laurel wreath tied with a ribbon. Units below are roughly px of the photo it was measured on, about the cross centre ------
V=.1289                                                                   # mm per unit: 28 mm across the leaf tips
XP=four([(-41,-60),(41,-60),(19,-30.5),(25.4,-25.4),(30.5,-19)])*V
def leaf(p,x,y,a,L,W,up,bend=0,tone=1):
    """Laurel leaf from (x,y), pointing along a (radians), with a cut centre vein. Later leaves cover earlier ones."""
    dx,dy=p.X/V-x,p.Y/V-y; u=(dx*np.cos(a)+dy*np.sin(a))/L; v=-dx*np.sin(a)+dy*np.cos(a)-bend*L*u*(1-u)*4; w=W*np.sin(np.pi*np.clip(u,0,1)**.82)**.8; z=(u>0)&(u<1)&(abs(v)<w); t=abs(v)/np.maximum(w,1e-3)
    p.put(z,up+2.1*np.sqrt(np.clip(1-t*t,0,1))+.7*u-.85*np.exp(-(v/1.0)**2)*(u<.86),SILVER*tone,.3)
def ribbon(p,P,w0,w1,up,fold=0):
    """Flat ribbon along a smooth path, with a rolled edge; fold adds lengthwise pleats."""
    P=np.array(P,float); t=np.linspace(0,1,120); s=np.linspace(0,1,len(P)); from scipy.interpolate import CubicSpline; c=CubicSpline(s,P)(t); g=np.gradient(c,axis=0); g/=np.linalg.norm(g,axis=1)[:,None]; n=np.c_[-g[:,1],g[:,0]]; w=(w0+(w1-w0)*t)[:,None]/2
    z=p.poly(np.r_[c+n*w,(c-n*w)[::-1]]*V); d=edt(z)/p.q/V; h=up+1.5*dome(d,3.2)
    if fold: h=h+.5*np.cos(d*fold)
    p.put(z,h,SILVER,.27)
def expert(k):
    p=Piece(k,(-112*V,-102*V,112*V,131*V))
    stem=lambda th,r:(r*np.sin(th),r*np.cos(th))                            # th from straight down, positive to the right
    ths=np.radians(np.linspace(143,18,11))
    for sd in (1,-1):
        for i,th in enumerate(ths):                                         # top cluster first, each lower one overlaps its base
            f=np.clip(i/2,0,1); r0=78+2*f; tan=-th                          # direction of travel up the wreath, as an angle from +x on the right side
            for off,fan,L,W,up in ((13+3*f,.30,35,6.2,.2),(-12-4*f,-.34,35,6.2,.2),(0,.0,38,6.8,1.2)):
                x,y=stem(th,r0+off*.62); a=tan+fan; leaf(p,sd*x,y,a if sd>0 else np.pi-a,L,W,up,.05*sd*np.sign(-off or 0),.97+.03*((i*7+int(off))%3)/2)
            if i%2 and 0<i<10:
                x,y=stem(th-.05,r0+13); q=np.hypot(p.X/V-sd*x,p.Y/V-y); p.put(q<3.1,1.7+2.0*np.sqrt(np.clip(1-(q/3.1)**2,0,1)),SILVER,.24)
    for sd in (1,-1):                                                       # bow: one closed teardrop of ribbon each side, dark inside, open at its outer end
        T=[(1,107),(24,101),(46,95),(66,94),(80,100),(82,108),(75,117),(58,121),(38,119),(20,116),(1,112)]; from scipy.interpolate import splprep,splev; C=np.array(splev(np.linspace(0,1,160),splprep(np.array(T,float).T,s=4)[0])).T*[sd,1]
        ln=np.ones(p.mask.shape,np.uint8); cv2.polylines(ln,[np.int32(np.round((C*V-[p.x0,p.y0])*p.q*16-8))],False,0,1,cv2.LINE_8,4); d=edt(ln)/p.q/V; inn=p.poly(C*V); p.put(inn,.3,DARK*1.2,.5)
        gap=np.hypot((p.X/V-sd*64)/13,(p.Y/V-107.5)/8.5)<1; z=d<4.6; p.put(z,1.5+2.1*dome(4.6-d,4.2),SILVER,.27); p.mask&=~(gap&~z)
    ribbon(p,[(-50,99),(-26,84),(-4,87),(4,107)],9,17,2.6,1.15)            # the wrap across the tie
    q=np.hypot((p.X/V-3+.45*(p.Y/V-110))/8.5,(p.Y/V-110)/10); p.put(q<1,4+2.4*dome(1-q,.8)+.3*np.cos((p.X/V-3+.45*(p.Y/V-110))*1.5),SILVER,.27)     # knot
    cross(p,XP,.68,[(36*V,26*V),(16*V,7*V)],DARK,up=1.6)
    rel=p.h-G(np.where(p.mask,p.h,0),1.5*SS)/np.maximum(G(p.mask,1.5*SS),.05); q=p.poly(XP)|(np.hypot(p.X,p.Y)<36*V); t=(.10+.90*sm((rel+.75)/1.7))[...,None]; w=p.mask&~q; p.c[w]=(DARK+(p.c-DARK)*t)[w]; p.r[w]+=(.22*(1-t[...,0]))[w]   # oxide stays in the cuts, high spots are rubbed bright
    m=p.mask; l,n=ndi.label(~m); s=ndi.sum(~m,l,range(1,n+1)); m|=np.isin(l,[i+1 for i in range(n) if s[i]<110*SS*SS]); p.c[m&~p.mask]=DARK; m=G(m,1.0*SS)>.5; l,n=ndi.label(m); p.mask=l==1+np.argmax(ndi.sum(m,l,range(1,n+1))); p.eyes=[124.5*V]; m=p.mask; assert not (m[0].any() or m[-1].any() or m[:,0].any() or m[:,-1].any()),'wreath runs off its canvas'; return p
BADGES={'Marksman':marksman,'Sharpshooter':sharpshooter,'Expert':expert}
# --- lettering: single-line letters, (width, strokes) on a 1-high box -----------------------------------------
def arc(cx,cy,rx,ry,a,b): t=np.radians(np.linspace(a,b,14)); return [(cx+rx*np.cos(q),cy+ry*np.sin(q)) for q in t]
F={'A':(.8,[[(0,1),(.4,0),(.8,1)],[(.14,.66),(.66,.66)]]),'B':(.66,[[(0,0),(0,1)],[(0,0)]+arc(.38,.24,.25,.24,-90,90)+[(0,.48)],[(0,.48)]+arc(.4,.74,.26,.26,-90,90)+[(0,1)]]),
 'C':(.74,[arc(.4,.5,.4,.5,-48,-312)]),'D':(.72,[[(0,0)]+arc(.27,.5,.45,.5,-90,90)+[(0,1),(0,0)]]),'E':(.6,[[(.6,0),(0,0),(0,1),(.6,1)],[(0,.48),(.5,.48)]]),'F':(.58,[[(.58,0),(0,0),(0,1)],[(0,.48),(.48,.48)]]),
 'G':(.78,[arc(.4,.5,.4,.5,-48,-360)+[(.46,.52)]]),'H':(.7,[[(0,0),(0,1)],[(.7,0),(.7,1)],[(0,.5),(.7,.5)]]),'I':(.0,[[(0,0),(0,1)]]),'K':(.7,[[(0,0),(0,1)],[(.68,0),(0,.62)],[(.24,.42),(.7,1)]]),'L':(.56,[[(0,0),(0,1),(.56,1)]]),
 'M':(.88,[[(0,1),(0,0),(.44,.72),(.88,0),(.88,1)]]),'N':(.72,[[(0,1),(0,0),(.72,1),(.72,0)]]),'O':(.84,[arc(.42,.5,.42,.5,0,360)]),'P':(.64,[[(0,1),(0,0)]+arc(.36,.27,.28,.27,-90,90)+[(0,.54)]]),
 'R':(.68,[[(0,1),(0,0)]+arc(.38,.26,.27,.26,-90,90)+[(0,.52)],[(.34,.52),(.68,1)]]),'S':(.64,[arc(.32,.25,.30,.25,-25,-270)+arc(.32,.75,.32,.25,-90,155)]),'T':(.7,[[(0,0),(.7,0)],[(.35,0),(.35,1)]]),'U':(.72,[[(0,0)]+arc(.36,.64,.36,.36,180,0)+[(.72,0)]]),
 'W':(1.05,[[(0,0),(.26,1),(.525,.2),(.79,1),(1.05,0)]]),'X':(.72,[[(0,0),(.72,1)],[(.72,0),(0,1)]]),'Y':(.74,[[(0,0),(.37,.5),(.74,0)],[(.37,.5),(.37,1)]]),'.':(.0,[[(0,.97),(0,1)]]),' ':(.12,[])}
def bar(text,k,seed):
    p=Piece(k,(-BAR_W/2,-BAR_H/2,BAR_W/2,BAR_H/2)); z=np.ones_like(p.mask); d=np.minimum(BAR_W/2-abs(p.X),BAR_H/2-abs(p.Y)); p.field(z,0,DARK,seed,.25); e=d<BAR_RIM; p.put(e,1.7*dome(np.minimum(d,BAR_RIM-d)+.1,BAR_RIM*.5),SILVER,.28)
    Hh=2.35; room=BAR_W-2*BAR_RIM-2.0; w=[F[c][0]*Hh for c in text]; ink=sum(w); n=len(text)-1; gap=min(1.35,(room-ink)/n); sx=1.
    if gap<.88: gap=.88; sx=(room-gap*n)/ink; w=[a*sx for a in w]           # long names: narrow the letters, never the gaps
    x=-(sum(w)+gap*n)/2; ln=np.ones(p.mask.shape,np.uint8)
    for c,a in zip(text,w):
        for s in F[c][1]: q=np.array([(x+u*Hh*sx,(v-.5)*Hh) for u,v in s]); cv2.polylines(ln,[np.int32(np.round((q-[p.x0,p.y0])*p.q*16-8))],False,0,1,cv2.LINE_8,4)
        x+=a+gap
    r=.225; q=edt(ln)/p.q; z=q<r; p.put(z,1.75*dome(r-q+.05,r),SILVER*1.06,.24); s=(q>=r)&(q<r+.13)&~e; p.c[s]*=.6
    p.edge=straight_edge([(-BAR_W/2,-BAR_H/2),(BAR_W/2,-BAR_H/2),(BAR_W/2,BAR_H/2),(-BAR_W/2,BAR_H/2)]); p.eyes=[-BAR_H/2,BAR_H/2]; print('bar',text,'letter width x',round(sx,2)); return p
def eye(k):
    R=EYE_R+.12; p=Piece(k,(-R,-R,R,R)); q=np.hypot(p.X,p.Y); p.put(np.ones_like(p.mask),0,SILVER*.55,.42); z=(q<EYE_R)&(q>EYE_HOLE); p.put(z,1.9*dome(np.minimum(EYE_R-q,q-EYE_HOLE)+.05,(EYE_R-EYE_HOLE)/2),SILVER*.95,.3); return p
def wire(k): p=Piece(k,(-2.6,-.8,2.6,.8)); p.put(np.ones_like(p.mask),0,SILVER*1.0,.27); return p
