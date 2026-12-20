"""Shared sizes. Units are studs, taken from Workspace.RibbonGuide; px are on the 512 sheet."""
import math
GW,GH,GT=0.18273308873176575,0.05055522918701172,0.011500284075737
BH,BD=.0085,.0075            # bevel: height down the face, depth towards the back
SEG=2                        # bevel segments on the game mesh
RES,FW,CAP,RH=512,240,4,60   # sheet, face width px, end-cap strip px, unfolded height px
NAMES=['American Campaign Medal','American Defense Medal','Army Commendation Medal','Army Good Conduct Medal','Asiatic-Pacific Campaign Medal',
 'Bronze Star','Distinguished Service Cross','Distinguished Service Medal','European African Middle Eastern Campaign Medal','Legion of Merit',
 'Medal of Honor','Purple Heart','Silver Star',"Soldier's Medal",'WW1 Victory Medal']
slot=lambda i:(4+CAP+256*(i%2),2+64*(i//2))        # top-left px of the face strip
def profile(seg):
    """(y,z,ny,nz,arc 0..1) from the top back edge, over the front, to the bottom back edge."""
    a=[(GH/2-BH+BH*math.cos(t),GT-BD+BD*math.sin(t),math.cos(t)/BH,math.sin(t)/BD) for t in (math.pi/2*k/seg for k in range(seg+1))]
    h=[(GH/2,0,1,0)]+a; h=[(y,z,ny/math.hypot(ny,nz),nz/math.hypot(ny,nz)) for y,z,ny,nz in h]
    p=h+[(-y,z,-ny,nz) for y,z,ny,nz in h[::-1]]; s=[0]
    for q,r in zip(p,p[1:]): s.append(s[-1]+math.hypot(q[0]-r[0],q[1]-r[1]))
    return [(*q,t/s[-1]) for q,t in zip(p,s)]
