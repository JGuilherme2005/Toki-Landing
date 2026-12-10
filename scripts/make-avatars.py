# Generates assets/pixel-avatars.png: four original 24x24 anime-style avatars x (open, blink) frames.
from PIL import Image
OUT='assets/pixel-avatars.png'
SK='#f4d9b1'; SKS='#d9b283'; INK='#0b1f17'; WH='#fff6d6'; BL='#e58f7a'; BG='#17402f'
def P(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16) for i in (0,2,4))+(255,)
def ell(im,cx,cy,rx,ry,c,ymax=24):
    for y in range(ymax):
        for x in range(24):
            if ((x+.5-cx)/rx)**2+((y+.5-cy)/ry)**2<=1: im.putpixel((x,y),P(c))
def rect(im,x0,y0,x1,y1,c):
    for y in range(y0,y1+1):
        for x in range(x0,x1+1):
            if 0<=x<24 and 0<=y<24: im.putpixel((x,y),P(c))
def px(im,pts,c):
    for x,y in pts: im.putpixel((x,y),P(c))
def eyes(im,blink,col,wide=False):
    for ex in (6,14):
        if blink:
            rect(im,ex,13,ex+3,13,INK); px(im,[(ex,12),(ex+3,12)],INK)
        else:
            rect(im,ex,10,ex+3,14,INK); rect(im,ex+1,11,ex+2,13,col); px(im,[(ex+1,11)],WH); px(im,[(ex+3,14)],WH)
def base(hair,hair2,shirt,style):
    im=Image.new('RGBA',(24,24),P(BG))
    # shoulders / shirt
    ell(im,12,25,10,6,shirt); rect(im,10,19,13,20,SKS)
    # back hair for long styles
    if style in ('long',): rect(im,3,8,20,21,hair2)
    # face
    ell(im,12,12.5,7.5,8,SK)
    px(im,[(5,18),(18,18)],SK)
    # hair cap + bangs
    ell(im,12,8,9,7,hair,ymax=8)
    for x in range(5,19):
        h={'short':[2,3,3,4,3,4,5,4,4,5,4,3,4,3,3,2],'spiky':[1,3,2,4,2,4,3,5,3,4,2,4,2,3,1,2],'long':[2,3,4,4,5,4,3,4,4,3,4,5,4,4,3,2],'round':[3,3,4,4,4,5,4,4,4,4,5,4,4,4,3,3]}[style][x-3 if x-3<16 else 15]
        rect(im,x,5,x,5+max(1,h-2),hair)
    return im
def face(im,blink,eyecol):
    eyes(im,blink,eyecol)
    px(im,[(4,15),(5,15),(18,15),(19,15)],BL) if False else None
    px(im,[(5,15),(6,15),(17,15),(18,15)],BL)
def avatar(i,blink):
    if i==0: # calm, dark-green short hair, teal eyes
        im=base('#1f5a3f','#143d2b','#6fa24a','short'); face(im,blink,'#3d8f6b'); px(im,[(11,17),(12,17),(13,17)],'#8a4a3a')
    elif i==1: # gold spiky hair, big grin
        im=base('#e8b63c','#b88a1f','#f1e3a0','spiky'); face(im,blink,'#7a4a1f'); rect(im,10,16,14,16,INK); rect(im,11,17,13,17,'#c55a4a')
        px(im,[(3,3),(4,2),(19,2),(20,3)],'#e8b63c')
    elif i==2: # brown hair + round glasses, robotics student
        im=base('#7a4a2a','#5a3820','#2f6a52','round'); face(im,blink,'#2a6a8a')
        for ex in (5,13):
            rect(im,ex,9,ex+5,9,'#f3dc7c'); rect(im,ex,15,ex+5,15,'#f3dc7c'); rect(im,ex,9,ex,15,'#f3dc7c'); rect(im,ex+5,9,ex+5,15,'#f3dc7c')
        rect(im,11,12,12,12,'#f3dc7c'); px(im,[(11,17),(12,17),(13,17)],'#8a4a3a')
    else: # long hair, hairpin, gentle smile
        im=base('#264f3a','#183626','#d98a6a','long'); face(im,blink,'#c0457a')
        px(im,[(17,5),(18,5),(18,4),(17,4)],'#f3dc7c'); px(im,[(10,17),(14,17)],'#8a4a3a'); rect(im,11,18,13,18,'#8a4a3a')
    return im
sheet=Image.new('RGBA',(24*8,24))
for i in range(4):
    for b in (0,1): sheet.paste(avatar(i,b),(24*(i*2+b),0))
sheet.save(OUT,optimize=True)
sheet.resize((sheet.width*8,sheet.height*8),Image.NEAREST).save('C:/Users/regob/orca/sylviae-qa/pixel-site-v5/avatars-preview.png')
