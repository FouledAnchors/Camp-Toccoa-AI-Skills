"""python 1_stitch_sheet.py WORK [sheet] : stitch every patch, nest them on one 512 sheet (quarter turns only), write height, colour, roughness and outlines."""
import sys,json,os,time,numpy as np,cv2
from scipy.signal import fftconvolve
from patches import *
WORK=sys.argv[1]; RES=512; N=RES*SS; GAP=1.5; Q=2; BV,TH=3.,4.5       # GAP = half the clear space between patches, Q = layout cell, BV/TH = bevel and thickness, all in sheet px
def cell(m): P=4*SS; a=edt(~np.pad(m,P))<=GAP*SS; h,w=a.shape; e=Q*SS; a=np.pad(a,((0,-h%e),(0,-w%e))); return a.reshape(a.shape[0]//e,e,a.shape[1]//e,e).any((1,3))
def search(seed):
    """Random orders and quarter turns, bottom-left placement; grow the set until nothing fits."""
    rng=np.random.default_rng(seed); scale,lay,t0=1.12,None,time.time(); M=RES//Q; base={k:f(w).mask for k,(f,mm,w) in PATCHES.items()}
    def shapes(sc):
        o={}
        for k,m in base.items(): w=round(PATCHES[k][2]*sc)*SS; h=int(np.ceil(m.shape[0]*w/m.shape[1]/SS))*SS; o[k]=cell(cv2.resize(m.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)>.2)
        return o
    S=shapes(scale)
    while time.time()-t0<150:
        occ=np.zeros((M,M),np.float32); pos={}; wx,wy=rng.uniform(0,1,2)
        for k in sorted(S,key=lambda k:-S[k].sum()*rng.uniform(.4,1.8)):
            best=None
            for q in range(4):
                s=np.rot90(S[k],q); h,w=s.shape
                if h>M or w>M: continue
                c=fftconvolve(occ,s[::-1,::-1].astype(np.float32),'valid') if occ.any() else np.zeros((M-h+1,M-w+1)); ys,xs=np.nonzero(c<.5)
                if not len(ys): continue
                v=np.maximum(ys+h,(xs+w)*(.6+.4*wx))+.25*(ys+h/2)*wy+.15*(xs+w/2)+rng.uniform(0,4); i=v.argmin()
                if best is None or v[i]<best[0]: best=(v[i],int(ys[i]),int(xs[i]),q,s)
            if best is None: break
            _,y,x,q,s=best; occ[y:y+s.shape[0],x:x+s.shape[1]]+=s; pos[k]=[x*Q,y*Q,q]
        else: lay=dict(scale=scale,pos=pos); scale+=.01; S=shapes(scale)
    return lay
def layout():
    from concurrent.futures import ProcessPoolExecutor
    key=json.dumps([{k:v[1:] for k,v in PATCHES.items()},GAP,Q]); cache=f'{WORK}/layout.json'
    for c in (cache,os.path.join(os.path.dirname(os.path.abspath(__file__)),'layout.json')):
        if os.path.exists(c) and json.load(open(c)).get('key')==key: return json.load(open(c))
    print('nesting, about 3 minutes',flush=True)
    with ProcessPoolExecutor(5) as ex: lay=max(filter(None,ex.map(search,range(5))),key=lambda l:l['scale'])
    lay['key']=key; json.dump(lay,open(cache,'w')); return lay
def offset(q,e): a=q-np.roll(q,1,0); b=np.roll(q,-1,0)-q; na,nb=(np.c_[v[:,1],-v[:,0]]/np.linalg.norm(v,axis=1)[:,None] for v in (a,b)); return q+(na+nb)*e/np.maximum(1+(na*nb).sum(1),.45)[:,None]
def tidy(o):
    """Merge points closer than 2 px, then any edge that would flip when the bevel is inset."""
    o=list(map(np.array,o))
    while len(o)>4:
        a=np.array(o); e=np.roll(a,-1,0)-a; f=np.roll(offset(a,-BV),-1,0)-offset(a,-BV); bad=(np.linalg.norm(e,axis=1)<2)|((e*f).sum(1)<=.02)
        if not bad.any(): break
        i=min(np.nonzero(bad)[0],key=lambda i:np.linalg.norm(e[i])); j=(i+1)%len(o); o[i]=(o[i]+o[j])/2; o.pop(j)
    return np.array(o)
def main():
    lay=layout(); print('CHECK layout scale',round(lay['scale'],2)); Z=dict(h=np.zeros((N,N),np.float32),c=np.full((N,N,3),90,np.float32),r=np.ones((N,N),np.float32)); own=np.zeros((N,N),np.uint8); J={}
    for i,(k,(f,mm,w)) in enumerate(PATCHES.items(),1):
        p=f(round(w*lay['scale'])); X,Y,q=lay['pos'][k]; m=p.mask; P=4*SS; M=np.pad(m,P)
        c=max(cv2.findContours(M.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); o=cv2.approxPolyDP(c,(.45 if k!='First_Special_Service_Force' else .6)*SS,True)[:,0].astype(float)+.5; ar=np.sum(o[:,0]*np.roll(o[:,1],-1)-np.roll(o[:,0],-1)*o[:,1]); o=tidy((o if ar>0 else o[::-1])/SS)
        cv_=np.zeros(M.shape,np.uint8); cv2.fillPoly(cv_,[np.int32(np.round(o*SS*16-8))],1,shift=4); cv_=cv_>0; iy,ix=edt(~M,return_distances=False,return_indices=True); F={n:np.pad(getattr(p,n),((P,P),(P,P))+(((0,0),) if n=='c' else ()))[iy,ix] for n in 'hcr'}; d=edt(cv_)/SS
        F['h']=F['h']*sm(d/1.2)+TH*dome(d,BV); R=lambda a:np.rot90(a,q); cr=R(cv_); sl=np.s_[Y*SS:Y*SS+cr.shape[0],X*SS:X*SS+cr.shape[1]]; assert own[sl].shape==cr.shape and not (own[sl][cr]>0).any(),('overlap',k); own[sl][cr]=i
        for n in 'hcr': Z[n][sl][cr]=R(F[n])[cr]
        J[k]=dict(k=p.W/SS/mm,place=[X,Y,q],size=[M.shape[1]/SS,M.shape[0]/SS],rings=[[[o.tolist()],0],[[offset(o,-BV).tolist()],TH]]); print('tris',k,'px',[p.W//SS,p.H//SS],'px/mm',round(J[k]['k'],2),'turn',q*90,'tris',3*len(o)-2)
    json.dump(J,open(f'{WORK}/patches.json','w')); np.savez(f'{WORK}/fields.npz',c=np.uint8(np.clip(Z['c'],0,255)),r=Z['r'],body=own>0,piece=own); np.save(f'{WORK}/height.npy',Z['h']); print('CHECK sheet used',round(float((own>0).mean()),3))
if __name__=='__main__': main()
