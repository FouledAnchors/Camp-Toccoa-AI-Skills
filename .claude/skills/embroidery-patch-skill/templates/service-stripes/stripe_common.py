"""Shared sizes in mm. ST converts to studs at the same scale as the imported ranks and RibbonGuide."""
ST=0.18273308873176575/35     # ribbon is 35 mm wide in real life
PW,BW,BH,PITCH,EDGE=44,33.5,5.2,12,7.5   # patch width, bar width/height, bar spacing, bar centre to patch edge
TH,BEV=2.2,1.5                # thickness, bevel width
RES=512; KX,KY=162/PW,5.25    # px per mm; height gets extra px because the sheet has room
height=lambda n:2*EDGE+(n-1)*PITCH
GAPX=(RES-3*162)/4; GAPY=(RES-90*KY)/3
def origin(n):                # top-left px; pairs 6+1, 5+2, 4+3 fill one column each
    c=min(6-n,n-1); return GAPX+c*(162+GAPX), GAPY if n>3 else 2*GAPY+height(7-n)*KY
