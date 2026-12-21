"""Shapes, relief and finish of every pin. Each function returns fields at SS times the sheet scale.
Coordinates are pixels of the reference photo, so a shape can be checked against its photo directly."""
import numpy as np,cv2
from scipy import ndimage as ndi
SS=4; GOLD,BRASS,SILVER=np.float32([226,180,88]),np.float32([206,164,86]),np.float32([208,209,212])
edt=ndi.distance_transform_edt; G=lambda a,s:ndi.gaussian_filter(np.asarray(a,np.float32),s); sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
dome=lambda d,D:np.sqrt(1-(1-np.clip(d/D,0,1))**2)
A=lambda *p:np.array(p,float).reshape(-1,2)
class Pin:
    """Canvas of w sheet pixels covering the box (x0,y0,x1,y1) of the reference."""
    def __init__(s,ref,box,w):
        s.x0,s.y0,x1,y1=box; s.k=w*SS/(x1-s.x0); s.W=round(w*SS); s.H=round((y1-s.y0)*s.k); y,x=np.mgrid[:s.H,:s.W]; s.X,s.Y=(x+.5)/s.k+s.x0,(y+.5)/s.k+s.y0
        s.img=cv2.imread(f'{ref[0]}/{ref[1]}.png')[...,:3] if ref else None; s.h=np.zeros((s.H,s.W),np.float32); s.c=np.zeros((s.H,s.W,3),np.float32); s.m=np.ones((s.H,s.W),np.float32); s.r=np.full((s.H,s.W),.26,np.float32); s.layers=[]
    def px(s,n): return n*SS                                                  # sheet pixels -> canvas pixels
    def poly(s,P,smooth=0):
        P=np.asarray(P,float)
        if smooth:                                                            # closed Catmull-Rom through the traced points
            t=np.linspace(0,1,8,endpoint=False)[:,None]; a,b,c,d=(np.roll(P,i,0)[:,None] for i in (1,0,-1,-2)); P=(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3)).reshape(-1,2)
        z=np.zeros((s.H,s.W),np.uint8); cv2.fillPoly(z,[np.int32(np.round((P-[s.x0,s.y0])*s.k*16-8))],1,shift=4); return z>0
    def disc(s,x,y,r): return np.hypot(s.X-x,s.Y-y)<r
    def box(s,x0,y0,x1,y1): return (s.X>x0)&(s.X<x1)&(s.Y>y0)&(s.Y<y1)
    def photo(s,M=None):
        T=np.float32([[s.k,0,-s.x0*s.k],[0,s.k,-s.y0*s.k]]); T=T if M is None else (T@np.vstack([M,[0,0,1]])); sc=np.sqrt(abs(np.linalg.det(T[:,:2]))); a=s.img.astype(np.float32)/255
        if sc<1: a=ndi.gaussian_filter(a,(.4/sc,.4/sc,0))
        return cv2.warpAffine(a,T.astype(np.float64),(s.W,s.H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)[...,::-1]
    def paint(s,z,c,metal=1,rough=.26): s.c[z]=c; s.m[z]=metal; s.r[z]=rough
def detail(L,mask,fine,coarse):
    """Local contrast of the photo, -1..1, ignoring the broad reflections a polished pin picks up."""
    w=mask.astype(np.float32); b=lambda a,q:G(a*w,q)/np.maximum(G(w,q),1e-3); a=b(L,fine*SS); lo=b(a,coarse*SS); v=np.sqrt(b((a-lo)**2,coarse*1.6*SS)); return np.tanh((a-lo)/(v+.035)*.8)*mask
def biggest(m): l,n=ndi.label(m); return l==1+np.argmax(ndi.sum(m,l,range(1,n+1)))
def close_holes(m,n): l,c=ndi.label(~m); s=ndi.sum(~m,l,range(1,c+1)); return m|np.isin(l,[i+1 for i in range(c) if s[i]<n*SS*SS])     # n = sheet pixels
def soften(m,s=.5): return G(m,s*SS)>.5
def cloud_stars(p,cx,cy,k,pts,blue,dot,star):
    ring=[(0,-1),(.866,-.5),(.866,.5),(0,1),(-.866,.5),(-.866,-.5)]; z=p.disc(cx,cy,k*1.02)
    for a,b in ring: z|=p.disc(cx+a*k,cy+b*k,k*.56)
    p.paint(z,blue,0,.14); d=np.zeros_like(z)
    for x,y in pts:
        if star: t=np.arange(10)*np.pi/5; r=np.where(np.arange(10)%2,.5,1.12)*dot; d|=p.poly(np.c_[x+r*np.sin(t),y-r*np.cos(t)])
        else: d|=p.disc(x,y,dot)
    return z,d
def shield(p,x0,y0,x1,y1,chief,n,cols,blue,frame,wire):
    c=(x1-x0)*.10; out=p.poly(A(x0-frame,y0-frame,x1+frame,y0-frame,x1+frame,y1-c,x1-c*.6,y1+frame,(x0+x1)/2,y1+frame*2.2,x0+c*.6,y1+frame,x0-frame,y1-c)); inn=edt(out)>frame*p.k
    ch=inn&(p.Y<chief); st=inn&(p.Y>chief+wire*2); q=(p.X-x0)/(x1-x0)*n; i=np.clip(np.floor(q),0,n-1).astype(int); gap=abs(q-np.round(q))*(x1-x0)/n<wire/2; st&=~gap
    p.paint(ch,blue,0,.14)
    for j in (0,1): p.paint(st&(i%2==j),cols[j],0,.16)
    return out,ch|st

# --- officer devices ----------------------------------------------------------
def officer_us(R,w):
    p=Pin((R,'Officer_US'),(155,196,1100,802),w); m=p.poly(A(163,204,288,204,287,625,297,658,325,677,370,679,410,672,434,645,440,620,440,204,566,204,562,712,482,782,236,782,163,706))
    m|=p.poly(A(716,204,968,204,1031,280,1031,383,925,383,905,342,768,341,752,356,752,438,768,456,962,456,1024,506,1024,708,955,786,702,786,632,730,632,624,751,624,752,656,768,671,880,671,895,656,895,584,878,568,708,568,636,488,636,290)); m=soften(m|p.box(550,728,629,786)|p.box(1022,712,1094,793)|p.box(535,728,648,757)|p.box(990,728,1030,757),.5)
    d=edt(m); B=28*p.k; dot=p.box(548,724,634,802)|p.box(1018,708,1100,802)
    p.h=G(2.6*np.clip(d/B,0,1)*np.where(G(dot,1.5*SS)>.5,.8,1),.45*SS); brushed=G(np.random.default_rng(3).standard_normal(m.shape),(.35*SS,9*SS)); brushed/=brushed.std(); p.paint(m,GOLD); p.r+=.02+.006*brushed; p.c*=(1+.005*brushed)[...,None]; p.mask=m; return p
def officer_infantry(R,w):
    p=Pin((R,'Officer_Infantry'),(18,58,1380,784),w); a=p.photo(); lum=a.mean(-1); sat=a.max(-1)-a.min(-1); m=biggest((sat>.22)|(lum<.55)); m=ndi.binary_opening(m,iterations=SS//2); m=soften(close_holes(biggest(m),30),.9)
    front=p.poly(A(20,50,100,72,510,226,700,299,735,317,800,350,868,340,1000,345,1380,600,1380,790,1250,790,900,545,870,470,800,418,690,371,610,336,480,292,20,150))&m
    D=detail(lum,m,.35,4.5); Ls=G(lum,.6*SS); back=m&~front; p.h=np.zeros_like(p.h)
    for z,up in ((back,0),(front,1.5)): p.h[z]=(up+3.0*dome(edt(z),7*SS))[z]
    p.h+=1.15*sm((Ls-.12)/.5)*m+.35*D; p.h=G(p.h,.35*SS); p.paint(m,GOLD); p.c*=(.80+.20*sm((Ls-.05)/.4)+.04*D)[...,None]; e=G(front,.8*SS)*back; p.c*=(1-.55*e)[...,None]; p.mask=m; return p
MP_FRONT=A(131,201,163,211,172,207,186,206,198,211,208,226,300,258,400,297,480,323,520,338,560,352,620,373,680,396,740,415,780,437,820,461,850,485,880,515,905,550,922,585,932,620,940,660,949,690,949,705,940,722,925,735,905,744,885,745,870,737,853,722,843,705,843,692,853,678,857,660,857,635,850,610,835,588,815,568,795,555,782,552,770,558,750,572,730,577,705,570,685,553,676,530,678,510,684,497,640,480,600,462,560,445,520,428,480,414,456,407,440,396,425,380,400,366,350,349,300,333,250,316,190,294,150,278,120,274,108,271,112,255,122,215)
MP_FRONT_LOCK=A(676,402,690,380,705,362,724,350,735,357,755,356,775,354,781,345,790,341,799,348,800,358,808,362,795,372,794,385,788,400,779,410,776,440,740,425)
MP_BACK=A(470,327,600,277,740,230,755,226,757,214,770,205,785,204,800,211,821,201,828,208,836,230,848,258,848,270,843,278,826,276,760,295,700,314,640,335,590,355,500,400,470,414,440,423,400,440,350,462,300,487,279,503,279,512,285,525,286,540,275,560,258,576,235,582,215,579,190,567,172,560,158,564,142,580,128,600,116,625,111,645,110,670,113,690,119,708,118,725,108,740,90,752,65,755,42,750,22,738,10,720,7,705,10,690,22,668,32,640,42,605,55,572,75,540,95,515,120,490,150,465,180,445,176,428,166,416,158,402,158,386,148,382,143,372,150,364,146,358,148,349,160,344,170,350,173,362,200,357,225,351,238,351,250,351,262,358,275,372,285,385,291,393,310,388,340,375,375,362,395,358)
def officer_mp(R,w):
    p=Pin((R,'Officer_MP'),(2,196,954,760),w); L=p.photo().mean(-1); f,k,b=p.poly(MP_FRONT),p.poly(MP_FRONT_LOCK),p.poly(MP_BACK); front=soften(f,.3); m=soften(f|k|b,.3); back=m&~front
    D=detail(L,m,.5,3.4); p.h=np.zeros_like(p.h)
    for z,up in ((back,0),(front,1.5)): p.h[z]=(up+3.2*dome(edt(z),8*SS))[z]
    p.h+=.7*D; p.h=G(p.h,.35*SS); p.paint(m,GOLD,1,.31); p.c*=(.88+.13*D)[...,None]; e=G(front,.8*SS)*back; p.c*=(1-.55*e)[...,None]; p.mask=m; return p
def officer_armor(R,w):
    p=Pin((R,'Officer_Armor'),(86,143,498,269),w); p.X=p.X-80; p.Y=p.Y-130; p.x0-=80; p.y0-=130     # from here on, units of the traced side view
    m=p.poly(A(7.5,60,9,52,16,44,30,37.5,60,29.5,100,21.5,150,16,200,14.5,250,15,278,19,312,29,346,45,380,62.5,404,79,414,94,412.5,105,400,114,350,121,300,126,250,131,200,136,172,134.5,150,128,120,114.5,90,102,50,87,21,75.5,11,68),1)
    U=p.k; d=edt(m); T=7.5*U; hull=d>T; h=np.zeros_like(p.h); ln=lambda q,w_:np.clip(1-abs(q)/(w_*U/1),0,1)
    c=cv2.findContours(np.uint8(m),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0][0][:,0].astype(float); s=ndi.gaussian_filter1d(c,4*SS,axis=0,mode='wrap'); q=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s,axis=0),axis=1))]; n=round(q[-1]/(7*U)); lab=np.zeros_like(h); on=np.zeros_like(m); ci=c.astype(int); lab[ci[:,1],ci[:,0]]=q/q[-1]*n; on[ci[:,1],ci[:,0]]=True; iy,ix=edt(~on,return_distances=False,return_indices=True); t=lab[iy,ix]%1
    track=m&~hull; cleat=sm((.5-abs(t-.5))/.14); h[track]=(1.1+1.2*dome(np.minimum(d,T-d)+1,T*.5)-.9*(1-cleat)*(d<T*.72))[track]
    h[hull]=.4; h+=1.5*sm(1-abs(d-T)/(1.5*U))                                  # hull plate and the bright lip around it
    ins=d>T+2*U; add=lambda z,v:h.__setitem__(z,np.maximum(h,v)[z]); riv=np.zeros_like(h)
    def rivet(x,y,r=1.35,v=.95): q=np.hypot(p.X-x,p.Y-y); riv[:]=np.maximum(riv,v*np.sqrt(np.clip(1-(q/r)**2,0,1)))
    def vs(x,y0,y1,riv_=True):
        z=p.box(x-1.5,y0,x+1.5,y1)&ins; add(z,.4+.75*np.sqrt(np.clip(1-((p.X-x)/1.5)**2,0,1)))
        if riv_: [rivet(x+o,y) for y in np.arange(y0+3,y1-1,5.6) for o in (-4.3,4.3)]
    def hs(y,x0,x1,riv_=True):
        z=p.box(x0,y-1.5,x1,y+1.5)&ins; add(z,.4+.75*np.sqrt(np.clip(1-((p.Y-y)/1.5)**2,0,1)))
        if riv_: [rivet(x,y+o) for x in np.arange(x0+5,x1-3,5.6) for o in (-4.3,4.3)]
    for x,y0,y1 in ((57.5,38,90),(83,32,100),(112,24,112),(154,99,125),(228,97,128),(249,18,128),(302,33,124),(342,54,120),(379,75,115)): vs(x,y0,y1)
    hs(60,249,302); hs(90,249,302); hs(84,236,249,False)
    riv*=ins; h=np.where(ins,np.maximum(h,.4+riv),h)
    sp=p.poly(A(146,25,236,25,236,86,228,97,162,97,146,81)); ds=edt(sp); h[sp]=(.5+1.0*sm(ds/(1.6*U)))[sp]; h-=.7*sm(1-abs(ds-4*U)/(1*U))*sp
    for x in np.arange(168,226,7): z=np.hypot(p.X-x,p.Y-90.5); h+=.8*np.sqrt(np.clip(1-(z/1.4)**2,0,1))
    bx=p.box(178,31,224,77); db=edt(bx); h[bx]=(1.5+2.4*sm(db/(3.2*U)))[bx]; sl=p.box(224,27,235,81); h[sl]=(3.6-2.2*(p.X-224)/11)[sl]
    for y0,y1 in ((30,38),(69,77)): z=p.box(150,y0,180,y1); h[z]=(1.5+1.6*dome(edt(z),3*U))[z]
    ma=p.poly(A(158,41,172,41,172,66,158,66,153,60,153,47)); h[ma]=(1.5+1.5*dome(edt(ma),6*U))[ma]
    gun=p.box(122,48.5,166,57.5); h[gun]=(1.0+3.4*np.sqrt(np.clip(1-((p.Y-53)/4.6)**2,0,1)))[gun]; z=p.box(122,48.5,125.5,57.5); h[z]+=.5
    for x,y,r in ((209,47,5.5),(283,73,5.5)): q=np.hypot(p.X-x,p.Y-y); h+=.9*sm(1-abs(q-r)/1.5); h+=.7*sm(1-abs((p.X-x)+(p.Y-y))/1.8)*(q<r)*(x>250)
    lv=p.box(303,55,341,90); h[lv]=(.5+1.3*sm(1-abs(edt(lv)/U-1.6)/1.6))[lv]; z=p.box(306.5,58.5,337.5,86.5); h[z]=(.3+1.5*np.abs(np.sin((p.Y-58.5)/28*np.pi*7)))[z]
    for x,y in ((32,59),(369,80),(392,97)): q=np.hypot(p.X-x,p.Y-y)/4.6; z=q<1; h[z]=(.5+1.7*np.sqrt(np.clip(1-q**2,0,1)))[z]
    p.h=G(h,.22*SS); p.paint(m,GOLD); cav=G(p.h,1.6*SS)-p.h; p.c*=(1-.30*np.clip(cav,0,1))[...,None]; p.mask=m; return p

def officer_medical(R,w):
    p=Pin((R,'Officer_Medical'),(22,408,551,856),w); a=p.photo(); L=a.mean(-1); m=biggest(((a.max(-1)-a.min(-1))>.15)|(L<.72)); m=soften(close_holes(ndi.binary_closing(np.pad(m,9*SS),iterations=2*SS)[9*SS:-9*SS,9*SS:-9*SS]&(close_holes(m,14)|(p.X<90)|(p.X>480)),26),.5)
    cx=287.; mx=np.float32(((2*cx-p.X)-p.x0)*p.k); Lm=cv2.remap(L,mx,np.float32((p.Y-p.y0)*p.k),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); f=sm((p.X-300)/14)*sm((552-p.Y)/10); D=detail(L,m,.4,3.6)*(1-f)+detail(Lm,m,.4,3.6)*f     # the right wing is full of glare: take its feathers from the left one
    p.h=3.0*dome(edt(m),7*SS)+.8*D; top=np.clip((p.Y-445)/20,0,1); rod=np.sqrt(np.clip(1-((p.X-287)/7.5)**2,0,1))*(p.Y>440)*(p.Y<592); ball=np.sqrt(np.clip(1-((p.X-288)**2+(p.Y-437)**2)/17.5**2,0,1)); z=((rod>0)|(ball>0))&m
    p.h=np.where(z,np.maximum(2.8+1.7*rod*(rod>0),2.2+3.6*ball),p.h); p.h=G(p.h,.3*SS); D=D*~z; p.paint(m,GOLD,1,.30); p.c*=(.89+.13*D)[...,None]; e=G(z,.7*SS)*~z; p.c*=(1-.35*e)[...,None]; p.mask=m; return p

# --- enlisted disc: plain, its device is the officer one set on top -----------
def disc(R,w):
    p=Pin(None,(-1,-1,1,1),w); r=np.hypot(p.X,p.Y); m=r<1; d=(1-r)*p.k; p.h=2.4*dome(d,.075*p.k)+1.1*np.clip(1-r**2,0,1); g=np.random.default_rng(8); b=G(g.standard_normal(m.shape),(.4*SS,12*SS)); b/=b.std(); q=G(g.standard_normal(m.shape),9*SS); q/=q.std()
    p.paint(m,GOLD); p.r+=.05+.006*b+.008*q; p.c*=(1+.004*b+.008*q)[...,None]; p.mask=m; return p

# --- enamel badges ------------------------------------------------------------
def general_staff(R,w):
    p=Pin((R,'General_Staff'),(0,17,500,480),w); a=p.photo(); L=a.mean(-1); cx,cy,Ro=248.5,271.5,252.; ang=np.arange(10)*np.pi/5; rr=np.where(np.arange(10)%2,.382,1)*Ro; star=p.poly(np.c_[cx+rr*np.sin(ang),cy-rr*np.cos(ang)])
    E=p.poly(A(250,75,268,78,285,90,300,108,307,135,304,165,325,167,350,177,367,195,368,230,357,262,375,255,395,260,406,285,404,315,390,337,350,352,328,370,318,393,300,385,290,378,285,395,265,410,240,415,222,412,205,398,190,400,170,385,165,372,150,381,128,378,115,358,100,335,93,310,97,290,108,262,122,256,132,265,127,230,125,195,130,175,150,163,165,165,172,172,187,165,188,135,192,105,210,85,230,78),1)
    ds=edt(star); B=11*p.k; p.h=2.6*np.clip(ds/B,0,1); br=G(np.random.default_rng(5).standard_normal(L.shape),(.4*SS,8*SS)); br/=br.std(); p.paint(star,SILVER); p.r+=.03+.006*br; p.c*=(1+.005*br)[...,None]
    slit=p.poly(A(188,204,201,206,212,222,221,252,216,262,206,256,202,228),1)|p.poly(A(309,207,296,210,284,222,276,244,281,261,290,260,288,240,295,222),1); D=detail(L,E,.42,3.4); de=edt(E); tone=.87+.15*D-.16*G(slit,2*SS)
    p.h[E]=(2.6+3.0*dome(de,9*SS)+.75*D)[E]; p.paint(E,GOLD,1,.31); p.c[E]*=tone[E][:,None]; p.h-=1.6*G(slit,.6*SS)*E; p.paint(slit,SILVER*.72)
    e=G(E,.9*SS)*star*~E; p.c*=(1-.5*e)[...,None]
    blue=np.float32([24,28,66]); z,dots=cloud_stars(p,249,145,24,A(249,120,223,130,238.5,130,258,130,273,130,232,142,249,142,266,142,223,154,238.5,154,258,154,273,154,249,168),blue,2.9,False); p.h[z]=4.6; p.h=np.where(dots,5.3,p.h); p.paint(dots,GOLD*1.06)
    out,en=shield(p,213,282,286,354,298,7,(np.float32([196,26,24]),np.float32([226,230,236])),blue,3.2,2.0); p.h[out]=(6.0+1.0*dome(edt(out),2*SS))[out]; fr=out&~en; p.paint(fr,GOLD*1.04); p.h-=.7*en
    p.h=G(p.h,.2*SS); p.mask=biggest(star|E); p.layers=[E]; return p
def id_badge(R,w):
    C,Ro=np.array([600.,600.]),555.; pol=lambda r,t:C+Ro*r*np.array([np.sin(np.radians(t)),-np.cos(np.radians(t))])
    p=Pin((R,'ID_Badge'),(40,40,1160,1160),w); v=1100/281; tips=A(541,38,1067,383,882,1030,203,1030,28,395); M,_=cv2.estimateAffine2D(tips,np.array([pol(1,72*i) for i in range(5)])); L=p.photo(M@np.diag([v,v,1])).mean(-1); T=lambda P:np.asarray(P,float)@M[:,:2].T+M[:,2]
    green,black,blue,wire=np.float32([11,56,44]),np.float32([13,13,16]),np.float32([26,34,158]),.0185*Ro*p.k; base=np.zeros((p.H,p.W),bool)
    def cell(z,col,up):
        d=edt(z); en=z&(d>wire); p.h[z]=(up+1.0*dome(np.minimum(d,wire*1.6),wire*.8))[z]; p.paint(z,BRASS*1.05); d2=edt(en); p.h[en]=(up+.45*dome(d2,7*SS))[en]; p.paint(en,col,0,.13); p.c[en]*=(.72+.28*sm(d2/(3*SS)))[en][:,None]; base[z]=True
    def leaf(t0,r0,t1,r1,wd):
        a,b=pol(r0,t0),pol(r1,t1); u=b-a; l=np.linalg.norm(u); u/=l; n=np.array([-u[1],u[0]]); s=np.linspace(0,1,40); f=np.interp(s,[0,.12,.3,.5,.68,.82,.92,.97,1],[.25,.45,.78,.97,1,.86,.58,.34,0]); f=ndi.gaussian_filter1d(f,1.2,mode='nearest'); f[-1]=0; q=a+np.outer(s*l,u); return p.poly(np.r_[q+np.outer(f*wd*Ro,n),(q-np.outer(f*wd*Ro,n))[::-1]])
    for g in range(5):
        t=36+72*g
        for o in (-1,1): cell(leaf(t+o*9,.40,t+o*25.5,.925,.118),green,1.2)
        for o in (-1,1): x,y=pol(.775,t+o*11.2); z=p.disc(x,y,.030*Ro); p.h[z]=(1.4+2.2*dome(edt(z),.030*Ro*p.k))[z]; p.paint(z,BRASS*1.08); base|=z
        cell(leaf(t,.38,t,.972,.122),green,1.6)
    a=np.arange(10)*36; star=p.poly([pol(1 if i%2==0 else .405,x) for i,x in enumerate(a)]); cell(star,black,2.2)
    loose=T(A(330,355,355,350,365,385,425,420,412,380,425,325,465,283,527,265,590,283,630,325,642,375,640,415,695,370,712,348,728,360,728,402,805,402,800,420,765,470,758,560,735,640,690,700,640,728,612,740,640,765,700,795,715,775,722,710,760,635,800,605,845,600,850,650,845,710,790,745,748,795,740,835,715,850,715,900,690,905,635,875,680,830,640,812,600,795,622,870,590,900,540,915,480,900,450,860,485,800,450,790,400,810,425,875,425,893,405,890,370,840,330,835,300,845,290,800,262,765,258,700,270,680,262,640,285,618,310,620,318,680,345,720,410,735,385,780,440,755,440,730,380,700,335,650,305,560,295,490,258,430,262,415,330,425))
    E=p.poly(loose); lit=G(L,.35*SS); E&=ndi.binary_closing(lit>.24,iterations=SS); dx,dy=T(A(527,380))[0]; E|=p.disc(dx,dy,114); q=T(A(450,613,610,790)); out0=p.box(q[0,0]-5,q[0,1]-5,q[1,0]+5,q[1,1]+4); E|=out0; E=soften(biggest(E),.35)
    D=detail(L,E,.25,2.6); p.h[E]=(3.4+2.4*dome(edt(E),5*SS)+.8*D)[E]; p.paint(E,BRASS,1,.33); p.c[E]*=(.86+.18*D)[E][:,None]; e=G(E,.8*SS)*~E; p.c*=(1-.4*e)[...,None]
    rr=np.hypot(p.X-dx,p.Y-dy); th=np.arctan2(p.Y-dy,p.X-dx); z=rr<114; p.h[z]=(4.8+1.5*np.sqrt(np.clip(1-((rr-101)/13)**2,0,1))*(1+.10*np.sin(th*30+rr*.12))+(rr<88)*(.2+.45*np.sin(th*44)))[z]; p.paint(z,BRASS*1.04,1,.28); p.c*=(1-.22*(z&(rr<88))*(np.sin(th*44)<-.2))[...,None]
    s0=A(0,-57,-45,-30,-16,-30,16,-30,45,-30,-30,-2,0,-2,30,-2,-45,26,-16,26,16,26,45,26,0,53); z,dots=cloud_stars(p,dx,dy,44,s0*.98+[dx,dy],blue,8.2,True); p.h[z]=4.9; p.h=np.where(dots,5.5,p.h); p.paint(dots,BRASS*1.12)
    out,en=shield(p,q[0,0]+4,q[0,1]+4,q[1,0]-4,q[1,1]-6,q[0,1]+52,13,(np.float32([222,224,226]),np.float32([118,26,30])),blue,6,1.2); p.h[out]=(6.4+.9*dome(edt(out),2*SS))[out]; p.paint(out&~en,BRASS*1.08); p.h-=.6*en
    p.h=G(p.h,.2*SS); p.mask=biggest(soften(base|E,.3)); p.layers=[E]; return p
#        builder           real width of the canvas in mm, share of the sheet width it asks for
PINS={'ID_Badge':(id_badge,51,1.0),'General_Staff':(general_staff,26,.86),'Officer_Infantry':(officer_infantry,32,1.02),'Officer_MP':(officer_mp,32,.92),'Officer_Armor':(officer_armor,31,.94),'Officer_Medical':(officer_medical,28,.88),'Officer_US':(officer_us,26,.66),'Disc':(disc,25.4,.40)}
ENLISTED={'Enlisted_Infantry':('Officer_Infantry',.84),'Enlisted_MP':('Officer_MP',.76),'Enlisted_Armor':('Officer_Armor',.80),'Enlisted_Medical':('Officer_Medical',.74),'Enlisted_US':('Officer_US',.80)}     # device width / disc width
