"""Authoring script (not run at build time): cut the Sylviae mascot out of the
auth pond art, convert it to real pixel art on a 4x grid (limited palette, hard
edges, 1px outline) and compose the pose sheet used by /auth/callback/.

Usage: python -I scripts/make-auth-frog.py <pond-wide-src.webp> <out-dir>
Needs numpy, Pillow and opencv-python. Source = the original baked-frog pond art.
"""
import sys, cv2, numpy as np
from PIL import Image
_src=Image.open(sys.argv[1]).convert("RGB"); img=cv2.cvtColor(np.asarray(_src),cv2.COLOR_RGB2BGR)
sys.argv=[sys.argv[0],None,None]+sys.argv[2:3]

X0,Y0,X1,Y1=320,270,880,740   # multiples of 4 -> aligned grid
crop=img[Y0:Y1,X0:X1].copy()
mask=np.full(crop.shape[:2],cv2.GC_PR_BGD,np.uint8)
poly=np.array([[100,200],[120,130],[180,40],[240,10],[340,20],[400,90],[410,230],[520,330],[555,400],[540,445],[380,450],[130,445],[40,430],[5,400],[0,360],[40,330]],np.int32)
t=np.zeros_like(mask);cv2.fillPoly(t,[poly],1);mask[t==1]=cv2.GC_PR_FGD
core=np.array([[180,60],[330,40],[380,110],[380,300],[240,340],[140,330],[170,200]],np.int32)
t=np.zeros_like(mask);cv2.fillPoly(t,[core],1);mask[t==1]=cv2.GC_FGD
mask[:5,:]=cv2.GC_BGD;mask[:,:4]=cv2.GC_BGD;mask[:,-4:]=cv2.GC_BGD;mask[-3:,:]=cv2.GC_BGD
cv2.grabCut(crop,mask,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK)
m=((mask==1)|(mask==3)).astype(np.uint8)
f=4
h,w=crop.shape[0]//f,crop.shape[1]//f
small=cv2.resize(crop,(w,h),interpolation=cv2.INTER_AREA)
ms=cv2.resize(m.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)>0.5
ms=ms.astype(np.uint8)
ms=cv2.morphologyEx(ms,cv2.MORPH_OPEN,np.ones((2,2),np.uint8))
n,lab,st,_=cv2.connectedComponentsWithStats(ms)
big=1+np.argmax(st[1:,4]);ms=(lab==big).astype(np.uint8)
# fill holes
ff=ms.copy();hh=np.zeros((h+2,w+2),np.uint8);cv2.floodFill(ff,hh,(0,0),2);ms=((ff!=2)|(ms==1)).astype(np.uint8)
# quantize
px=small[ms==1].reshape(-1,3).astype(np.float32)
lab_=cv2.cvtColor(px.reshape(-1,1,3).astype(np.uint8),cv2.COLOR_BGR2LAB).reshape(-1,3).astype(np.float32)
K=26
crit=(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,50,0.5)
_,lbl,cent=cv2.kmeans(lab_,K,None,crit,5,cv2.KMEANS_PP_CENTERS)
cb=cv2.cvtColor(cent.reshape(-1,1,3).astype(np.uint8),cv2.COLOR_LAB2BGR).reshape(-1,3)
q=np.zeros((h,w,4),np.uint8)
idx=np.argwhere(ms==1)
for (y,x),l in zip(idx,lbl.ravel()):
    b,g,r=cb[l];q[y,x]=(r,g,b,255)

base=q.copy()
H,W=base.shape[:2]
OX=20
def hexc(h): return tuple(int(h[i:i+2],16) for i in (1,3,5))
OUT=hexc('#10241a'); SKIN=hexc('#90b137'); SKING=hexc('#7da530'); SKIND=hexc('#5a842b'); CREAM=hexc('#f9db89')
SW=hexc('#10492d'); SWD=hexc('#083b26'); SWL=hexc('#1d5427'); CUFF=hexc('#256226'); LINE=hexc('#1a3113'); HL=hexc('#b8cf37')
PUP=hexc('#03231a')
# ---- clean base: drop pad ripple/reflection (teal/yellow) pixels
rgb=base[...,:3].astype(int)
teal=(rgb[...,2]>rgb[...,0]+10)&(rgb[...,1]>100)&(rgb[...,0]<90)
yel=(np.arange(H)[:,None]>=108)&(rgb[...,0]>200)
base[(teal|yel)&(np.arange(H)[:,None]>=95)]=0
base[108:]=0
# ---- raised original arm (wave) cut
armcut=np.zeros((H,W),bool); armcut[38:71,:24+OX]=True
arm_wave=base.copy(); arm_wave[~armcut]=0
body=base.copy(); body[armcut]=0
def newlayer(): return np.zeros((H,W,4),np.uint8)
def put(a,mask,col): a[mask,:3]=col; a[mask,3]=255
def poly(a,pts,col):
    m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.array([(x+OX,y) for x,y in pts],np.int32)],1,lineType=cv2.LINE_8); put(a,m==1,col); return m==1
def rect(a,x0,y0,x1,y1,col): m=np.zeros((H,W),bool); m[y0:y1+1,x0+OX:x1+OX+1]=True; put(a,m,col); return m
# ---- thumbs-up arm
th=newlayer()
poly(th,[(8,62),(18,62),(25,57),(25,69),(17,70),(8,67)],SW)        # elbow / upper arm
rect(th,9,53,18,63,SW)                                              # forearm
rect(th,16,54,18,66,SWD); rect(th,9,57,10,62,SWL)
rect(th,9,53,18,55,CUFF); rect(th,9,53,18,53,SWL)
poly(th,[(18,62),(25,60),(25,68),(18,68)],SWD)
# closed fist: 4 stacked finger knuckles on the right, thumb up on the left
rect(th,7,41,19,52,SKIN); rect(th,7,50,19,52,SKING)
for y in (44,47,50): rect(th,13,y,19,y,SKIND)                       # knuckle separations
rect(th,13,41,19,41,HL)
rect(th,8,31,12,41,SKIN); rect(th,12,32,12,40,SKING)               # thumb pointing up
rect(th,9,30,11,30,SKIN); rect(th,9,31,10,33,HL)
rect(th,13,35,13,41,LINE)                                           # gap between thumb and fingers
rect(th,7,44,12,44,SKIND)                                           # thumb base crease
# ---- resting arm: sleeve bends out at the elbow, hand rests on the left knee
rs=newlayer()
poly(rs,[(24,50),(27,52),(27,72),(21,73),(15,70),(14,62),(18,56)],SW)
rect(rs,25,56,27,72,SWD); rect(rs,15,60,16,68,SWL)
poly(rs,[(14,68),(22,66),(26,70),(26,72),(16,73)],CUFF)
poly(rs,[(15,72),(25,71),(29,75),(26,79),(15,79),(12,75)],SKIN)
rect(rs,15,77,26,79,SKING)
for x in (18,21,24): rect(rs,x,74,x,77,SKIND)
# ---- faces
def eye_masks(img):
    cream=(np.abs(img[...,:3].astype(int)-np.array(CREAM)).sum(-1)<45)&(img[...,3]>0)
    sub=np.zeros_like(cream); sub[8:33,20+OX:60+OX]=True
    cream&=sub
    L=cream.copy(); L[:,41+OX:]=False
    R=cream.copy(); R[:,:41+OX]=False
    return L,R
def worried(img):
    out=img.copy()
    L,R=eye_masks(out)
    # slanted lids: inner end high. left eye: line from (24,22) low-outer to (41,13) high-inner
    for M,(xa,ya,xb,yb) in ((L,(21+OX,23,41+OX,15)),(R,(58+OX,22,41+OX,12))):
        ys,xs=np.nonzero(M)
        for y,x in zip(ys,xs):
            t=(x-xa)/(xb-xa); ly=ya+t*(yb-ya)
            if y<ly: out[y,x,:3]=SKIN
            elif y<ly+1.0: out[y,x,:3]=LINE
    # small mouth: clear the big cream grin, draw small frown
    box=np.zeros((H,W),bool); box[33:44,26+OX:68+OX]=True
    cr=(np.abs(out[...,:3].astype(int)-np.array(CREAM)).sum(-1)<80)&(out[...,3]>0)&box
    dk=(out[...,:3].astype(int).sum(-1)<330)&(out[...,0]>40)&(out[...,3]>0)&box&(np.arange(H)[:,None]<44)
    anyhead=(out[...,:3].astype(int).sum(-1)>330)&(out[...,3]>0)&box
    out[cr|dk|anyhead,:3]=SKIN
    for x,y in [(43+OX,41),(44+OX,40),(45+OX,40),(46+OX,40),(47+OX,40),(48+OX,40),(49+OX,40),(50+OX,41)]: out[y,x,:3]=LINE
    # sweat drop
    for x,y,c in [(63,12,'#c8f1f5'),(62,13,'#c8f1f5'),(63,13,'#5cc0d0'),(64,13,'#5cc0d0'),(62,14,'#5cc0d0'),(63,14,'#5cc0d0'),(64,14,'#5cc0d0'),(63,15,'#5cc0d0')]:
        out[y,x+OX,:3]=hexc(c); out[y,x+OX,3]=255
    return out
def eyes_clean(img):
    # one thin dark outline: ring = 1px just outside the cream; any 2nd olive ring -> skin
    out=img.copy()
    L,R=eye_masks(out)
    for M in (L,R):
        m=M.astype(np.uint8)
        d1=cv2.dilate(m,np.ones((3,3),np.uint8))>0
        d2=cv2.dilate(m,np.ones((5,5),np.uint8))>0
        ring=d1&~M; ring2=d2&~d1
        olive=(out[...,:3].astype(int).sum(-1)<420)&(out[...,3]>0)&(out[...,1]>out[...,2]+20)
        out[ring2&olive&(out[...,0]<150),:3]=SKIN
        out[ring&(out[...,3]>0),:3]=LINE
    return out
def comp(layers):
    out=newlayer()
    for l in layers:
        m=l[...,3]>0; out[m]=l[m]
    return out
def outline(img):
    a=img[...,3]>0
    d=cv2.dilate(a.astype(np.uint8),np.array([[0,1,0],[1,1,1],[0,1,0]],np.uint8))>0
    o=d&~a
    img=img.copy(); img[o,:3]=OUT; img[o,3]=255; return img
def blink_overlay(img):
    L,R=eye_masks(img); out=newlayer()
    for M in (L,R):
        M=cv2.dilate(M.astype(np.uint8),np.ones((3,3),np.uint8))>0
        er=cv2.erode(M.astype(np.uint8),np.ones((3,3),np.uint8))>0
        out[M,:3]=SKIN; out[M,3]=255
        ys,xs=np.nonzero(M)
        # closed lid: dark arc along lower third
        yl=ys.min()+(ys.max()-ys.min())*0.62
        for x in np.unique(xs):
            col=ys[xs==x]; yy=int(round(yl+ ( (x-xs.mean())/ (xs.max()-xs.min()+1) )**2*5*-1 + 0))
            yy=int(round(col.min()+(col.max()-col.min())*0.62 + abs(x-xs.mean())*-0.0))
            out[yy,x,:3]=LINE
    return out
b0=eyes_clean(body)
def pupils(img):  # crisp 4x4 pupils with a 1px highlight dropped
    return img
calm=outline(comp([b0,rs]))
thumbs=outline(comp([b0,th]))
bw=worried(eyes_clean(body))
conc=outline(comp([bw,arm_wave]))
bl=blink_overlay(body); blinkC=blinkT=blinkW=bl
# the worried eyes keep their slanted lids when blinking: reuse generic closed-lid
poses=[calm,thumbs,conc]; blinks=[blinkC,blinkT,blinkW]

# ---- outputs
import os, sys
OUT_DIR=sys.argv[3] if len(sys.argv)>3 else "."
poses=[calm,thumbs,conc]; blinks=[blinkC,blinkT,blinkW]
sheet=np.zeros((H*2,W*3,4),np.uint8)
for i,(p,b) in enumerate(zip(poses,blinks)):
    sheet[0:H,i*W:(i+1)*W]=p; sheet[H:2*H,i*W:(i+1)*W]=b
Image.fromarray(sheet).save(os.path.join(OUT_DIR,"frog-poses.png"),optimize=True)
print("sprite",W,H,"colors",len(set(map(tuple,sheet[sheet[...,3]>0][:,:3]))))
