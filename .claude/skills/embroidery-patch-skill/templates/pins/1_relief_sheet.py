"""python 1_relief_sheet.py REF_DIR WORK OUT : draw every pin, nest them on one 512 sheet, write the four maps and the outlines.
All faces are shaded flat by the mesh, so the normal map comes straight from the relief: no bake, no stray rays."""
import sys,json,os,numpy as np,cv2
from scipy.signal import fftconvolve
from pins import *
REF,WORK,OUT=sys.argv[1:4]; RES=512; N=RES*SS; GAP=1.5; SKIRT=1.3     # GAP = half the clear space between pins, SKIRT = bevel outside the outline, sheet px
# --- nest the silhouettes: try rotations, orders and scales, keep the largest that fits ----------------
src={k:f(REF,200*s).mask for k,(f,mm,s) in PINS.items()}; Q=256; q=Q/RES
def shape(k,scale,ang):
    m=src[k]; e=4; f=scale*PINS[k][2]*q*e/m.shape[1]; h,w=m.shape; pad=(GAP+SKIRT)*q*e; D=(int(np.hypot(h,w)*f/e+2*pad/e)+5)*e; M=cv2.getRotationMatrix2D((w/2,h/2),ang,f); M[:,2]+=D/2-np.array([w/2,h/2])
    a=cv2.warpAffine(cv2.GaussianBlur(np.float32(m),(0,0),.4/f),M,(D,D))>.25; a=(edt(~a)<=pad).reshape(D//e,e,D//e,e).any((1,3)); D/=e     # a cell counts if any part of it is used, so thin points are never lost
    ys,xs=np.nonzero(a); return a[ys.min():ys.max()+1,xs.min():xs.max()+1],D/2-xs.min(),D/2-ys.min()
def nest(scale,order,angs,rng):
    occ=np.zeros((Q,Q),np.float32); pos={}; wx,wy=rng.uniform(.0,1,2)
    for k in order:
        best=None
        for ang in ([0] if k=='Disc' else [0,90,180,270] if k=='Officer_US' else angs):
            s,ox,oy=shape(k,scale,ang); h,w=s.shape
            if h>Q or w>Q: continue
            c=fftconvolve(occ,s[::-1,::-1].astype(np.float32),'valid') if occ.any() else np.zeros((Q-h+1,Q-w+1)); ys,xs=np.nonzero(c<.5)
            if not len(ys): continue
            v=np.maximum(ys+h,(xs+w)*(.6+.4*wx))+.25*(ys+h/2)*wy+.15*(xs+w/2); i=v.argmin()
            if best is None or v[i]<best[0]: best=(v[i],ys[i],xs[i],ang,s,ox,oy)
        if best is None: return None
        _,y,x,ang,s,ox,oy=best; occ[y:y+s.shape[0],x:x+s.shape[1]]+=s; pos[k]=(float((x+ox)/q),float((y+oy)/q),float(ang))
    return pos,float((occ>0).mean())
def search(seed):
    import time; rng=np.random.default_rng(seed); scale,lay,t0=225.,None,time.time()
    while time.time()-t0<200:
        o=sorted(PINS,key=lambda k:-src[k].sum()*rng.uniform(.45,1.6)); r=nest(scale,o,list(np.arange(0,360,15)+rng.integers(0,15)),rng)
        if r: lay=dict(scale=scale,pos=r[0],fill=r[1]); scale*=1.01
    return lay
def layout():
    from concurrent.futures import ProcessPoolExecutor
    cache=f'{WORK}/layout.json'; key=json.dumps([{k:v[1:] for k,v in PINS.items()},GAP,SKIRT])
    for c in (cache,os.path.join(os.path.dirname(os.path.abspath(__file__)),'layout.json')):     # reuse a finished layout while the set, its sizes and the gaps are unchanged
        if os.path.exists(c) and json.load(open(c)).get('key')==key: return json.load(open(c))
    print('nesting, about 4 minutes')
    with ProcessPoolExecutor(5) as ex: lay=max(filter(None,ex.map(search,range(5))),key=lambda l:l['scale'])
    lay['key']=key; json.dump(lay,open(cache,'w')); return lay
def main():
    lay=layout(); scale=lay['scale']; print('layout scale',round(scale,1),'fill',round(lay['fill'],3))
    # --- draw at final size ---------------------------------------------------------------------------------
    def offset(p,e):
        a=p-np.roll(p,1,0); b=np.roll(p,-1,0)-p; na,nb=(np.c_[v[:,1],-v[:,0]]/np.linalg.norm(v,axis=1)[:,None] for v in (a,b)); s=na+nb; return p+s*e/np.maximum(1+(na*nb).sum(1),.55)[:,None]
    def loops(m,eps,small=14):
        cs,hi=cv2.findContours(np.pad(m,2).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
        for c,h in zip(cs,hi[0]):
            if cv2.contourArea(c)<small*SS*SS: continue
            p=cv2.approxPolyDP(c,eps*SS,True)[:,0].astype(float)-1.5; A_=np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]); out.append((p if (A_>0)==(h[3]<0) else p[::-1])/SS)
        return out
    Z={'h':np.zeros((N,N),np.float32),'c':np.zeros((N,N,3),np.float32),'m':np.ones((N,N),np.float32),'r':np.full((N,N),.3,np.float32)}; own=np.zeros((N,N),np.uint8); J={}
    for i,(k,(f,mm,s)) in enumerate(PINS.items(),1):
        p=f(REF,scale*s); X,Y,ang=lay['pos'][k]; P=int(5*SS); cov=edt(~np.pad(p.mask,P))<=SKIRT*1.25*SS; full=np.pad(p.mask,P); iy,ix=edt(~full,return_distances=False,return_indices=True); d=edt(cov)/SS
        F={c:np.pad(getattr(p,c),((P,P),(P,P))+(((0,0),) if c=='c' else ()))[iy,ix] for c in 'hcmr'}; F['h']=F['h']+3.2*dome(d,2.0)
        h,w=cov.shape; M=cv2.getRotationMatrix2D((w/2,h/2),ang,1); M[:,2]+=np.array([X*SS-w/2,Y*SS-h/2])
        wa=lambda a:cv2.warpAffine(a,M,(N,N),flags=cv2.INTER_CUBIC if ang else cv2.INTER_LINEAR); cv=wa(np.float32(cov))>.5; assert not (own[cv]>0).any(),('overlap',k); own[cv]=i
        for c_ in 'hcmr': e=edt(~cov,return_distances=False,return_indices=True); Z[c_][cv]=wa(F[c_][e[0],e[1]])[cv]
        uv=lambda L:((L+P/SS)*SS@M[:,:2].T+M[:,2])/N
        ls=loops(p.mask,.22 if k=='Disc' else .65 if k in('ID_Badge','Officer_Medical') else .5); lay_=lambda ls,e:dict(outer=[offset(a,e).tolist() for a in ls],inner=[a.tolist() for a in ls],uv_outer=[uv(offset(a,e)).tolist() for a in ls],uv_inner=[uv(a).tolist() for a in ls])
        J[k]=dict(k=scale*s/mm,size=[p.W/SS,p.H/SS],width=[float(np.ptp(np.nonzero(p.mask)[1]))/SS],base=lay_(ls,SKIRT),raised=[lay_(loops(E,1.0,160),.35) for E in p.layers])
        print('pin',k,'px',[round(p.W/SS),round(p.H/SS)],'px/mm',round(J[k]['k'],2),'verts',sum(map(len,ls)))
    json.dump(dict(pins=J,enlisted=ENLISTED),open(f'{WORK}/pins.json','w'))
    # --- maps ------------------------------------------------------------------------------------------------
    body=own>0; H=Z['h']; iy,ix=edt(~body,return_distances=False,return_indices=True); H=H[iy,ix]; gy,gx=np.gradient(H*SS); g=np.hypot(gx,gy); t=np.minimum(1,1.25/np.maximum(g,1e-6)); gx,gy=gx*t,gy*t     # cap at 51 degrees
    n=np.dstack([-gx,gy,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=-1,keepdims=True); ao=np.ones_like(H)
    for s_,a_ in ((.7,.30),(1.8,.20),(4.5,.10)): b=G(body,s_*SS); ao*=1-a_*np.clip(G(np.where(body,Z['h'],0),s_*SS)/np.maximum(b,.05)-H,0,2)
    bf=body.astype(np.float32); down=lambda a:cv2.resize(a,(RES,RES),interpolation=cv2.INTER_AREA); cv=down(bf); solid=cv>.35; iy,ix=edt(~solid,return_distances=False,return_indices=True); far=edt(~solid)
    def finish(a,flat): v=down(a*(bf[...,None] if a.ndim==3 else bf))/np.maximum(cv[...,None] if a.ndim==3 else cv,1e-3); v=v[iy,ix]; v[far>6]=flat; return v     # 6 px of bleed for mipmaps, then a flat fill
    os.makedirs(f'{OUT}/textures',exist_ok=True); save=lambda nm,a:cv2.imwrite(f'{OUT}/textures/Insignia_{nm}.png',np.uint8(np.clip(a*255+.5,0,255)))
    col=finish(np.clip(Z['c']/255,0,1)*(.35+.65*ao)[...,None],GOLD/255); nn=finish(n.astype(np.float32),np.float32([0,0,1])); nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
    save('Color',col[...,::-1]); save('Normal',(nn/2+.5)[...,::-1]); save('Roughness',finish(np.clip(Z['r'],.08,1),.3)); save('Metalness',finish(Z['m'],1.)); print('CHECK sheet covered',round(float(solid.mean()),3))

if __name__=='__main__': main()
