# Builds assets/hero/frog-arch-water.webp: 4 frog states (cols) x 8 water phases (rows), 123x117 each.
# Fixes the arch frame notch, then paints ripple rings, drifting shimmer, star reflections and a 1px pad bob.
# Usage: python -I scripts/make-water-sprite.py   (reads assets/hero/frog-arch-sprite.webp)
import numpy as np
from PIL import Image
from collections import deque
W,H,P=123,117,8
strip=np.asarray(Image.open('assets/hero/frog-arch-sprite.webp').convert('RGBA'))
def fix_notch(f):
    g=f.copy()
    for y in range(61,H):
        g[y,1:4]=f[y,0:3]; g[y,0]=0
        g[y,119:122]=f[y,120:123]; g[y,122]=0
    return g
frames=[fix_notch(strip[:,i*W:(i+1)*W]) for i in range(4)]
def er(m):
    o=m.copy()
    for dy in(-1,0,1):
        for dx in(-1,0,1): o&=np.roll(np.roll(m,dy,0),dx,1)
    return o
def flood(allowed,seeds):
    seen=np.zeros_like(allowed);q=deque()
    for s in seeds:
        if allowed[s[1],s[0]]: seen[s[1],s[0]]=1;q.append(s)
    while q:
        x,y=q.popleft()
        for dx,dy in((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
            X,Y=x+dx,y+dy
            if 0<=X<W and 0<=Y<H and allowed[Y,X] and not seen[Y,X]: seen[Y,X]=1;q.append((X,Y))
    return seen
def bgish(f):
    f=f.astype(int); return (f[...,0]<=22)&(f[...,1]<=78)&(f[...,2]<=60)&(f[...,3]>0)
def objmask(f):
    water=flood(er(bgish(f)),[(8,95),(60,112),(60,10),(25,35),(100,30),(112,60),(110,90)])
    o=~water; o[:,:4]=False; o[:,119:]=False; o[113:]=False; o[:89,98:]=False
    return flood(o,[(20,100),(60,104),(100,100)])
def ell(cx,cy,rx,ry):
    yy,xx=np.mgrid[0:H,0:W]; return ((xx-cx)/rx)**2+((yy-cy)/ry)**2<=1
RING=[(150,235,205),(104,198,168),(70,150,128),(44,100,88)]
def ring(stage):
    cx,cy=61,102; rx=40+6*stage; ry=10+2*stage
    return ell(cx,cy,rx,ry)&~ell(cx,cy,rx-1.6,ry-1.6), RING[stage]
LINES=[(90,12,9,1,'11010110'),(94,92,11,-1,'01101101'),(98,6,7,1,'10110011'),(101,104,8,-1,'11001011'),
       (108,40,12,1,'10111010'),(111,70,10,-1,'01110110'),(109,98,8,1,'11011001'),(90,60,8,-1,'10101101')]
SPARK=[(7,93,'10100110'),(9,101,'01011010'),(113,95,'01101001'),(115,103,'10010110'),(22,110,'11010010'),
       (100,110,'01001011'),(36,111,'10110100'),(86,111,'00110101'),(18,91,'01101100'),(104,91,'10011010')]
def effects(f,p,allowed):
    g=f.copy(); h,w=H,W
    def put(m,col,a=1.0):
        m=m&allowed
        for c in range(3): g[...,c]=np.where(m,(g[...,c]*(1-a)+col[c]*a).astype(np.uint8),g[...,c])
    st=p%4; m,col=ring(st); put(m,col)           # ring A phases 0-3 / ring B phases 4-7 (offset by half cycle)
    m2,col2=ring((st+2)%4); put(m2,col2,0.8)  # second ring offset by half a cycle
    for y,x0,n,d,bits in LINES:
        if bits[p]=='1':
            x=x0+d*p; mm=np.zeros((H,W),bool); mm[y,max(x,0):max(x+n,0)]=True; put(mm,(78,170,142),0.95)
    for x,y,bits in SPARK:
        if bits[p]=='1':
            mm=np.zeros((H,W),bool); mm[y,x:x+2]=True; put(mm,(170,168,96),0.85)
    return g
sheet=np.zeros((H*P,W*4,4),np.uint8)
for fi,f in enumerate(frames):
    mk=objmask(f)
    for p in range(P):
        up=(p%4) in (1,2)
        mu=np.zeros_like(mk); mu[:-1]=mk[1:]
        allowed=bgish(f)&~(mk|mu)&~np.pad(mk|mu,((0,0),(0,0)))
        allowed[:88]=False; allowed[113:]=False; allowed[:,:4]=False; allowed[:,119:]=False
        g=effects(f,p,allowed)
        if up:
            out=g.copy(); below=np.zeros_like(g); below[:-1]=g[1:]
            out[mk&~mu]=below[mk&~mu]; out[mu]=below[mu]; g=out
        sheet[p*H:(p+1)*H,fi*W:(fi+1)*W]=g
Image.fromarray(sheet).save('assets/hero/frog-arch-water.webp',lossless=True,quality=100,method=6)
