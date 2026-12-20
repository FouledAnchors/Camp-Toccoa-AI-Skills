"""python 1_relief_sheet.py REF_DIR WORK : cloth and metal relief, colour, metalness, roughness + outlines for every badge on one sheet."""
import sys,json,numpy as np,cv2
from scipy import ndimage as ndi
REF,WORK=sys.argv[1:3]; RES=512; SS=4; N=RES*SS
SILVER,GOLD=np.float32([206,207,211]),np.float32([224,178,84])
#        x   y   width px, width mm
PLACE={'MUC':(4,4,158,50.8),'MUC_2':(166,4,158,50.8),'MUC_3':(328,4,158,50.8),'CIB':(4,166,312,76.2),'EIB':(4,278,312,76.2),'PUC':(320,166,188,41.6),
 'Wings_Basic':(337,247,154,38.1),'Wings_Senior':(4,336,180,38.1),'Wings_Master':(188,336,180,38.1),'Oval_RedWhiteBlue':(372,336,136,47),'Oval_FSSF':(372,424,136,47)}
disk=lambda r:np.hypot(*np.mgrid[-r:r+1,-r:r+1])<=r
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1)); thread=lambda p:np.sqrt(np.clip(1-(2*(p%1)-1)**2,0,1)); edt=ndi.distance_transform_edt
dome=lambda d,D:np.sqrt(1-(1-np.clip(d/D,0,1))**2); G=lambda a,s:ndi.gaussian_filter(a.astype(np.float32),s)
TAB=np.clip(np.random.default_rng(1944).standard_normal(65536),-1.6,1.6); rnd=lambda i,s=0:TAB[(np.floor(i).astype(np.int64)*7919+s*104729)%65536]
def noise(sh,s,seed): n=ndi.gaussian_filter(np.random.default_rng(seed).standard_normal(sh),s); return n/n.std()
def grid(h,w): y,x=np.mgrid[0:h,0:w].astype(np.float32); return y+.5,x+.5
rd=lambda n:cv2.imread(f'{REF}/{n}.png',-1); lum=lambda a:cv2.cvtColor(a[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32)/255
def warp(a,quad,w,h): return cv2.warpPerspective(a,cv2.getPerspectiveTransform(np.float32(quad),np.float32([[0,0],[w,0],[w,h],[0,h]])),(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def big(m,a=0):
    l,n=ndi.label(m); s=ndi.sum(m,l,range(1,n+1)); return np.isin(l,[i+1 for i in range(n) if (s[i]==max(s) if a==0 else s[i]>a)])
def blank(h,w): return dict(h=np.zeros((h,w),np.float32),c=np.zeros((h,w,3),np.float32),m=np.zeros((h,w),np.float32),r=np.ones((h,w),np.float32))
def put(p,z,h,c,m,r):
    for k,v in zip('hcmr',(h,c,m,r)): v=np.broadcast_to(np.float32(v),p[k].shape); p[k][z]=v[z]
# --- cloth -------------------------------------------------------------
def fill(u,v,pitch,L,seed):
    """Offset rows of thread. Returns relief 0..1 and shade."""
    ph=u/(pitch*SS); i=np.floor(ph); q=(v+rnd(i,seed)*L*SS)/(L*SS); t=thread(ph); notch=sm((abs(q%1-.5)*2-.82)/.18)
    return t*(1-.12*notch),(.64+.36*t)*(1-.04*notch)*(1+.022*rnd(i*31+np.floor(q),seed+1)+.03*rnd(i,seed+2))
def satin(s,pitch,seed): ph=s/(pitch*SS); t=thread(ph); return t,(.60+.40*t)*(1+.055*rnd(ph,seed))
def edge_run(mask,pitch):
    """Distance inside the mask and a thread coordinate running along its edge."""
    m=np.pad(mask,2); lab=np.zeros(m.shape,np.float32); on=np.zeros(m.shape,bool); off=0
    for c in cv2.findContours(m.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)[0]:
        c=c[:,0]
        if len(c)<20: continue
        s=ndi.gaussian_filter1d(c.astype(float),6,axis=0,mode='wrap'); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s,axis=0),axis=1))]
        n=max(1,round(l[-1]/(pitch*SS))); on[c[:,1],c[:,0]]=True; lab[c[:,1],c[:,0]]=off+l/l[-1]*n; off+=n+7
    iy,ix=edt(~on,return_distances=False,return_indices=True); return edt(m)[2:-2,2:-2],lab[iy,ix][2:-2,2:-2]*pitch*SS
def sink(p,z): d=edt(~z); q=np.exp(-d/(1.1*SS))*~z; p['h']-=.4*q; p['c']*=(1-.34*q)[...,None]
def muc(n):
    W=158*SS; y,x=grid(W,W); p=blank(W,W); od,gold=np.float32([80,80,52]),np.float32([240,184,42]); one=np.ones((W,W),bool)
    t,s=fill(y+.06*x,x,2.7,13,10+n); put(p,one,.5*t,od*s[...,None],0,.78)
    e=np.stack([y,W-x,W-y,x]); k=e.argmin(0); d=e.min(0); B=11.5*SS; z=d<B; t,s=satin(np.where(k%2==0,x,y),2.6,20+n); dm=dome(np.minimum(d,B-d)+1,B*.42)
    put(p,z,.3+1.7*dm+.35*t*dm,od*1.06*(s*(.72+.28*dm))[...,None],0,.70); g=abs(d-B)<.9*SS; p['c'][g]*=.62; p['h'][g]-=.5
    def gold_mask(a): a=a.astype(np.float32); return G((a[...,2]-a[...,0])/255,1.9)
    a=warp(rd('MUC_2'),[(414,217),(938,217),(947,764),(414,764)],W,W); gm=gold_mask(a); m=gm>.37; m[(d<.1*W)]=False; box=np.s_[int(.34*W):int(.67*W),int(.36*W):int(.63*W)]
    num=np.zeros_like(m); num[box]=gm[box]>.27; m[box]=False; leaves=big(m,60); hl,hn=ndi.label(~leaves); hs=ndi.sum(~leaves,hl,range(1,hn+1)); leaves|=np.isin(hl,[i+1 for i in range(hn) if hs[i]<20*SS*SS])
    if n:
        if n==3: b=warp(rd('MUC_3'),[(128,230),(608,232),(643,746),(108,744)],W,W); v=gold_mask(b)>.34; num[:]=False; num[box]=v[box]
        num=big(num); cy,cx=ndi.center_of_mass(num); num=ndi.shift(num.astype(float),(W*.497-cy,W*.497-cx),order=1)>.5; num=G(num,5)>.5
    lb,c=ndi.label(ndi.binary_erosion(leaves,iterations=3)); iy,ix=edt(lb==0,return_distances=False,return_indices=True); lb=lb[iy,ix]; u=np.zeros_like(y)
    for i in range(1,c+1):
        q=lb==i; yy,xx=np.nonzero(q&leaves)
        if len(yy)<30: continue
        w_,v_=np.linalg.eigh(np.cov(xx,yy)); ax=v_[:,1]; a=np.arctan2(ax[1],ax[0])+np.radians(22); u[q]=(x*np.cos(a)+y*np.sin(a))[q]
    dd=edt(leaves); t,s=satin(u,2.7,30+n); dm=dome(dd,4*SS); sink(p,leaves|num if n else leaves); put(p,leaves,.7+1.7*dm+.45*t*dm,gold*(s*(.80+.22*dm))[...,None],0,.50)
    if n: dd,u=edge_run(num,2.7); t,s=satin(u,2.7,40+n); dm=dome(dd,4.5*SS); put(p,num,.7+1.9*dm+.45*t*dm,gold*(s*(.80+.22*dm))[...,None],0,.50)
    return p,one
def oval(kind):
    W,H=136*SS,84*SS; y,x=grid(H,W); X,Y=(x-W/2)/(W/2),(y-H/2)/(H/2); body=abs(X)**2.45+abs(Y)**2.45<1; p=blank(H,W); white=np.float32([232,229,219]); d,u=edge_run(body,2.7)
    zig=1.1*SS*(2*abs((x/(2.7*SS))%1-.5)-.5)
    if kind=='Oval_RedWhiteBlue':
        t,s=fill(x+.05*y,y,2.7,12,50); c=np.where((x<.378*W)[...,None],np.float32([190,24,38]),np.where((x<.611*W)[...,None],white,np.float32([28,70,160]))); put(p,body,.55*t,c*s[...,None],0,.62)
        B,bc,r=10.5*SS,white,.62
    else:
        f=noise((H,W),(2,5),5)*.5+noise((H,W),(5,2),6)*.5; put(p,body,.12*f,white*(1+.035*f)[...,None],0,.95)
        t,s=fill(x+.05*y,y,2.7,12,60); top=y+zig<.375*H; bot=y+zig>.665*H; put(p,body&(top|bot),.35+.6*t,np.where(top[...,None],np.float32([36,44,126]),np.float32([206,32,44]))*s[...,None],0,.60)
        B,bc,r=7*SS,np.float32([232,170,44]),.55
    ph=np.floor(u/(2.7*SS)); B=B*(1+.05*rnd(ph,7)); z=body&(d<B); t,s=satin(u+.5*d*.3,2.7,55); dm=dome(np.minimum(d,B-d)+1,B*.45); sink(p,~body|z); put(p,z,.3+1.9*dm+.4*t*dm,bc*(s*(.76+.26*dm))[...,None],0,r)
    return p,body
# --- metal -------------------------------------------------------------
def engrave(L,lo,hi): return sm((L-lo)/(hi-lo))         # dark lines in the photo become cut lines; highlights are ignored
def metal(p,z,h,tone,base,rough=.27): put(p,z,h,base*tone[...,None],1,np.float32(rough)+.22*(1-np.clip(tone,0,1)))
def star(shape,cx,cy,Ro):
    y,x=grid(*shape); a=np.arctan2(x-cx,cy-y); r=np.hypot(x-cx,y-cy); b=abs((a+np.pi/5)%(2*np.pi/5)-np.pi/5); e=Ro*np.sin(np.radians(18))/np.sin(np.radians(162)-b); return r<e,1-r/e
def wings(nm):
    src=rd(nm); pad=10 if nm=='Wings_Senior' else 0; src=np.pad(src,((pad,0),(0,0),(0,0))); al=src[...,3].astype(np.float32)/255; al=cv2.medianBlur((al>.5).astype(np.uint8),3)>0; al=big(al)
    st={'Wings_Senior':(152.2,38+pad,40.7),'Wings_Master':(151.3,42.8,39.5)}.get(nm)
    if st: al|=star(al.shape,*st)[0]
    ys,xs=np.nonzero(al); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; W=PLACE[nm][2]*SS; k=W/(x1-x0); H=round((y1-y0)*k); sz=dict(dsize=(W,H),interpolation=cv2.INTER_CUBIC)
    L=lum(src); iy,ix=edt(~ndi.binary_erosion(al),return_distances=False,return_indices=True); L=L[iy,ix]
    m=G(cv2.resize(al[y0:y1,x0:x1].astype(np.float32),**sz),2.2)>.5; L=G(cv2.resize(L[y0:y1,x0:x1],**sz),1.8)
    for q in range(1,ndi.label(~m)[1]+1):                                        # close pinholes too small to model
        l=ndi.label(~m)[0]==q
        if l.sum()<26*SS*SS: m|=l
    p=blank(H,W); C=.55*engrave(L,.10,.50)+.45*engrave(L,.35,.85); bh=ndi.grey_closing(L,footprint=disk(3*SS))-L; C=np.clip(C-.9*G(bh,1),0,1); y,x=grid(H,W); d=edt(m); h=1.0+2.6*dome(d,9*SS)+2.4*C; tone=.36+.64*sm(C*1.15)
    ox,oy,f={'Wings_Basic':(505,145,1),'Wings_Senior':(504,336+pad*3.311,1.02),'Wings_Master':(507,410,1.02)}[nm]; vs=1000/src.shape[1]
    P=np.float32([(322,150),(326,100),(380,50),(505,12),(630,50),(688,100),(692,150),(668,155),(522,534),(488,534),(342,155)]); P=((P-[505,145])*f+[ox,oy])/vs; P=(P-[x0,y0])*k
    ch=np.zeros((H,W),np.uint8); cv2.fillPoly(ch,[np.int32(P)],1); ch=(ch>0)&m; h=np.where(ch,1.8+4.2*dome(edt(ch),16*SS)+1.5*C,h)
    metal(p,m,h,tone,SILVER)
    if st: z,q=star((H,W),(st[0]-x0)*k,(st[1]-y0)*k,st[2]*k); metal(p,z&m,2.2+5.5*q,np.full((H,W),1.,np.float32),SILVER,.22); e=(edt(z)<.8*SS)&z; p['c'][e]*=.72
    return p,m
def bar(W,H):
    y,x=grid(H,W); p=blank(H,W); one=np.ones((H,W),bool); d=np.minimum(np.minimum(x,W-x),np.minimum(y,H-y)); rim=3.0*SS
    a=warp(rd('EIB'),[(5.6,215.5),(493,213.5),(494,290.5),(5.6,290.5)],W,H).astype(np.float32); L=G(lum(a.astype(np.uint8)),1.5)
    put(p,one,.35*dome(d-rim,8*SS),np.float32([30,66,158]),0,.16)                # enamel, slightly pillowed
    r=G(a[...,0]-a[...,2],2)<52; r[d<rim*1.9]=False; r=big(r,120); r=G(r,2)>.5
    g=np.exp(-edt(~r)/(1.2*SS))*~r; p['c']*=(1-.35*g)[...,None]; C=engrave(L,.15,.62); metal(p,r,1.0+3.0*dome(edt(r),4*SS)+.8*C,.5+.5*C,SILVER)
    z=d<rim; metal(p,z,1.2+1.6*dome(np.minimum(d,rim-d)+.5,rim*.5),np.ones((H,W),np.float32),SILVER); g=(d>=rim)&(d<rim+1.2*SS); p['c'][g]*=.62
    return p
def eib(): H=round(47.5*SS); return bar(312*SS,H),np.ones((H,312*SS),bool)
def cib():
    W=312*SS; k=W/852.5; a=rd('CIB')[338:633,72:925]; H=round(a.shape[0]*k); a=cv2.resize(a,(W,H),interpolation=cv2.INTER_CUBIC); b0=round((423.4-338)*k); b1=round((548.8-338)*k); y,x=grid(H,W)
    mn=G(a[...,:3].min(-1),2)/255; w=(mn<.84)&((y<b0-1)|(y>b1+2)); w=ndi.binary_opening(w,iterations=round(1.9*k)); w=ndi.binary_fill_holes(ndi.binary_closing(w,iterations=4)); w=big(w,900)
    B=np.zeros((H,W),bool); B[b0:b1]=True; w&=~B; art=w.copy(); g=3*SS                 # run the leaves straight into the bar edge
    a_=w[b0-g:b0]; a_|=np.cumsum(a_,0)>0; a_=w[b1:b1+g]; a_|=(np.cumsum(a_[::-1],0)>0)[::-1]
    m=big(w|B); w&=m
    iy,ix=edt(~(ndi.binary_erosion(art,iterations=3)),return_distances=False,return_indices=True); L=G(lum(a)[iy,ix],2.6); C=engrave(L,.24,.66); p=blank(H,W)
    metal(p,w,.4+2.0*dome(edt(w|B),7*SS)+1.7*C,.36+.60*C,SILVER,.36)
    q=bar(W,b1-b0)
    for c in 'hcmr': p[c][b0:b1]=q[c]+(2.5 if c=='h' else 0)
    return p,m
def puc():
    W,H=188*SS,77*SS; y,x=grid(H,W); p=blank(H,W); v=lambda X,Y:(125+X/3.1111,245+Y/3.1111); a=warp(rd('PUC'),[v(60,74),v(1337,84),v(1330,612),v(56,608)],W,H); L=G(lum(a),1.8)
    fx,fy=.0705*W,.165*H; dx,dy=np.minimum(x,W-x)-fx,np.minimum(y,H-y)-fy; rr=2.5*SS; inside=np.where((dx<rr)&(dy<rr),rr-np.hypot(np.minimum(dx-rr,0),np.minimum(dy-rr,0)),np.minimum(dx,dy)); win=inside>0
    PIT=4*SS; yy=y+1.0*SS*np.sin(x/W*5.2+.6)+.4*SS*np.sin(x/W*13); r=yy/PIT; rib=thread(r); wp=thread(x/(1.7*SS)); t=(.58+.42*rib)*(.90+.10*wp)*(1+.03*rnd(np.floor(r)*997+np.floor(x/(1.7*SS)),3))
    put(p,np.ones((H,W),bool),-3+.95*rib+.2*wp*rib,np.float32([26,56,158])*(t*(.55+.45*sm(inside/(4*SS))))[...,None],0,.72)
    C=engrave(L,.16,.60); d=np.minimum(np.minimum(x,W-x),np.minimum(y,H-y)); fr=~win; lip=sm(1-np.minimum(d,-inside)/(1.5*SS)); C=np.maximum(C,lip*.9)
    metal(p,fr,.8+1.5*dome(np.minimum(d,-inside),5*SS)+1.9*C,.34+.66*C,GOLD,.25); p['window']=[fx/SS,fy/SS]
    return p,np.ones((H,W),bool)
# --- outlines ----------------------------------------------------------
def offset(q,e):
    a=q-np.roll(q,1,0); b=np.roll(q,-1,0)-q; na,nb=(np.c_[v[:,1],-v[:,0]]/np.linalg.norm(v,axis=1)[:,None] for v in (a,b)); s=na+nb
    return q+s*e/np.maximum(1+(na*nb).sum(1),.55)[:,None]
def loops(m,eps):
    """Simplified outline and hole loops, material kept on one side so offset() always points out of it."""
    cs,hi=cv2.findContours(np.pad(m,2).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
    for c,h in zip(cs,hi[0]):
        if cv2.contourArea(c)<20*SS*SS: continue
        q=cv2.approxPolyDP(c,eps*SS,True)[:,0].astype(float)-1.5; A=np.sum(q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1])
        q=q if (A>0)==(h[3]<0) else q[::-1]; out.append(q/SS)
    return out
Z=dict(h=np.zeros((N,N),np.float32),c=np.full((N,N,3),90,np.float32),m=np.zeros((N,N),np.float32),r=np.ones((N,N),np.float32)); Bo=np.zeros((N,N),bool); J={}; used=np.zeros((N,N),np.uint8)
for nm,(X,Y,w,mm) in PLACE.items():
    if nm.startswith('MUC'): p,m=muc(int(nm[4:] or 0))
    elif nm.startswith('Oval'): p,m=oval(nm)
    elif nm.startswith('Wings'): p,m=wings(nm)
    else: p,m=dict(CIB=cib,EIB=eib,PUC=puc)[nm]()
    H,W=m.shape; hh,ww=H/SS,W/SS; rect=lambda dx,dy:[[dx,dy],[ww-dx,dy],[ww-dx,hh-dy],[dx,hh-dy]]
    TH=6. if nm!='PUC' else 8.; BV=3.5
    if nm.startswith('MUC') or nm=='EIB': BV=BV if nm!='EIB' else 1.5; rings=[[[rect(0,0)],0],[[rect(BV,BV)],TH]]
    elif nm=='PUC': BV=1.5; fx,fy=p.pop('window'); rings=[[[rect(0,0)],0],[[rect(BV,BV)],TH],[[rect(fx-.6,fy-.6)],TH],[[rect(fx+.8,fy+.8)],TH-3.5]]
    elif nm.startswith('Oval'):
        a=(np.arange(20)+.5)/20*2*np.pi; c,s=np.cos(a),np.sin(a); f=(abs(c)**2.45+abs(s)**2.45)**(-1/2.45)*1.006; ov=lambda i:np.c_[ww/2+(ww/2-i)*c*f,hh/2+(hh/2-i)*s*f].tolist(); rings=[[[ov(0)],0],[[ov(BV)],TH]]
    else: BV=1.3; ls=loops(m,1.0); rings=[[[offset(q,BV).tolist() for q in ls],0],[[q.tolist() for q in ls],TH]]
    # cover everything the mesh can see: outermost ring, with the art stretched into any sliver outside it
    M=4; cv=np.zeros((H+2*M*SS,W+2*M*SS),np.uint8)
    for j,q in enumerate(rings[0][0]): cv2.fillPoly(cv,[np.int32((np.array(q)+M)*SS*16)],int(j==0),shift=4)
    cv=cv>0; full=np.pad(m,M*SS); iy,ix=edt(~full,return_distances=False,return_indices=True); P={c:np.pad(p[c],((M*SS,)*2,(M*SS,)*2)+(((0,0),) if c=='c' else ()))[iy,ix] for c in 'hcmr'}
    d=edt(cv)/SS; P['h']=P['h']*sm(d/1.2)+6*dome(d,max(BV,2.2))
    sl=np.s_[(Y-M)*SS:(Y-M)*SS+cv.shape[0],(X-M)*SS:(X-M)*SS+cv.shape[1]]; assert not (used[sl]&cv).any(),('overlap',nm)
    used[sl][cv]=len(J)+1; Bo[sl]|=cv
    for c in 'hcmr': Z[c][sl][cv]=P[c][cv]
    J[nm]=dict(k=w/mm,size=[ww,hh],rings=[[[[[a+X,b+Y] for a,b in q] for q in ls],z] for ls,z in rings]); n=sum(map(len,rings[0][0])); print('tris',nm,[round(X+ww),round(Y+hh)],'loops',len(rings[0][0]),'verts',n)
json.dump(J,open(f'{WORK}/badges.json','w')); np.savez(f'{WORK}/fields.npz',c=np.uint8(np.clip(Z['c'],0,255)),m=Z['m'],r=Z['r'],body=Bo,piece=used); np.save(f'{WORK}/height.npy',Z['h'])
cv2.imwrite(f'{WORK}/draft.png',cv2.resize(np.clip(Z['c'],0,255),(1024,1024),interpolation=cv2.INTER_AREA)[...,::-1]); cv2.imwrite(f'{WORK}/draft_h.png',cv2.resize(Z['h'],(1024,1024),interpolation=cv2.INTER_AREA)*18)
