# Builds the hero frog sprite strip (4 native-res frames) from the original 4x-upscaled art.
# Usage: python -I scripts/make-frog-sprite.py <original frog-arch-v2.webp>
import sys, numpy as np
from PIL import Image
src=sys.argv[1]
a=np.asarray(Image.open(src).convert('RGB'))
n=a[::4,::4].astype(int)           # native 123x117 grid
H,W,_=n.shape
FR_OUT=(119,153,53); FR_MID=(193,228,95); FR_IN=(40,69,34); BGD=(4,23,18)
# --- arch mask (symmetric, even stair-steps) ---
cx=W/2; R=W/2-0.5; cy=R+0.5
yy,xx=np.mgrid[0:H,0:W]; px_=xx+.5; py_=yy+.5
inside=np.where(py_<cy,(px_-cx)**2+(py_-cy)**2<=R**2,np.abs(px_-cx)<=R)
def dist_to_edge(mask):
    m=np.pad(mask,1,constant_values=False); d=np.zeros(m.shape,int); cur=m.copy(); k=0
    while cur.any():
        d[cur]=k+1; er=cur.copy()
        er[1:]&=cur[:-1]; er[:-1]&=cur[1:]; er[:,1:]&=cur[:,:-1]; er[:,:-1]&=cur[:,1:]
        cur=er; k+=1
    return d[1:-1,1:-1]
d=dist_to_edge(inside)
# replace the old hand-drawn frame zone (d 4..6) by extending the clean interior outwards
art=n.copy()
for k in (6,5,4):
    ys,xs=np.nonzero(d==k)
    for y,x in zip(ys,xs):
        dy=int(np.sign(cy-y)); dx=int(np.sign(cx-x)); best=None
        for oy,ox in ((dy,dx),(0,dx),(dy,0)):
            y2,x2=y+oy,x+ox
            if 0<=y2<H and 0<=x2<W and d[y2,x2]==k+1: best=art[y2,x2]; break
        if best is None:
            for oy,ox in ((dy,0),(0,dx),(-dy,dx),(dy,-dx)):
                y2,x2=y+oy,x+ox
                if 0<=y2<H and 0<=x2<W and d[y2,x2]>k: best=art[y2,x2]; break
        if best is not None: art[y,x]=best
# paint the new ring: 1px olive (outer), 1px bright, 1px dark (inner)
base=np.zeros((H,W,4),np.uint8)
base[...,:3]=art; base[...,3]=255
base[~inside,3]=0
for k,col in ((1,FR_OUT),(2,FR_MID),(3,FR_IN)):
    m=inside&(d==k); base[m,:3]=col
# bottom strip: keep bright baseline as part of ring
def eyeMask(dy):
    m=np.zeros((H,W),bool)
    cream=((n[...,0]>=245)&(n[...,1]>=205)&(n[...,2]>=105)&(n[...,2]<=140))
    sub=np.zeros_like(cream); sub[36:53,44:75]=True
    m=cream&sub
    m[49:53,52:56]=True; m[48:53,60:64]=True
    if dy: m=np.roll(m,dy,0)
    return m
def shift_up(f):
    g=f.copy()
    g[29:56,39:93]=f[30:57,39:93]
    # inpaint vacated top rows from the row above where original was background
    return g
def glow(f):
    g=f.copy(); reg=g[62:96,28:72]
    pg=(reg[...,0]>225)&(reg[...,1]>195)&(reg[...,2]<185)&(reg[...,3]>0)
    reg[pg,0]=np.minimum(255,reg[pg,0]+4); reg[pg,1]=np.minimum(255,reg[pg,1]+14); reg[pg,2]=np.minimum(255,reg[pg,2]+40)
    return g
def blink(f,dy):
    g=f.copy(); m=eyeMask(dy)
    g[m,:3]=(148,181,59)
    for (x0,x1) in ((44,57),(57,74)):
        for x in range(x0,x1):
            col=m[:,x]
            if col.any():
                ys=np.nonzero(col)[0]; y=int((ys.min()+ys.max())//2)+3
                g[y,x,:3]=(2,7,7)
    return g
S0=base
S1=glow(shift_up(base))
S2=blink(S0,0)
S3=blink(S1,-1)
strip=np.concatenate([S0,S1,S2,S3],axis=1)
Image.fromarray(strip).save('assets/hero/frog-arch-sprite.webp',lossless=True,quality=100,method=6)
Image.fromarray(S0).save('assets/hero/frog-arch-clean.webp',lossless=True,quality=100,method=6)
Image.fromarray(strip).resize((strip.shape[1]*3,strip.shape[0]*3),Image.NEAREST).save('C:/Users/regob/orca/sylviae-qa/pixel-site-v5/sprite-preview.png')
