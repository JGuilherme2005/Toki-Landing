"""Authoring script: build assets/auth/frog-poses.png from the owner's ChatGPT pixel-art
mascot sprites (assets/auth/sprites/frog-*.png, 128x128, no pad) plus a pixel-art lily pad.

Frame = 140x132 (sprite px). Columns: reading, thumbs-up, concerned, waving. One row.
Usage: python -I scripts/build-auth-frog-sheet.py   (run from the repo root)
"""
import numpy as np, cv2
from PIL import Image

W, H = 140, 132
OX, OY = 5, 0            # sprite offset inside the frame (feet end on row 118)
CX, CY = 68, 113         # pad centre
def hx(h): return tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
TOP, TOPD, EDGE, SIDE, SIDED, UNDER, OUT = map(hx, ('#90b137', '#7da530', '#b8cf37', '#6e962e', '#5a842b', '#4e7428', '#10241a'))

def pad():
    img = np.zeros((H, W, 4), np.uint8)
    def ell(cy, ry, rx, col):
        m = np.zeros((H, W), np.uint8)
        cv2.ellipse(m, (CX, cy), (rx, ry), 0, 0, 360, 1, -1, lineType=cv2.LINE_8)
        img[m == 1, :3] = col; img[m == 1, 3] = 255
        return m == 1
    ell(CY + 9, 9, 62, UNDER)             # underside shadow
    ell(CY + 6, 9, 64, SIDED)             # thickness
    ell(CY + 3, 9, 64, SIDE)
    top = ell(CY, 9, 64, EDGE)            # bright rim
    inner = np.zeros((H, W), np.uint8); cv2.ellipse(inner, (CX, CY + 1), (62, 8), 0, 0, 360, 1, -1)
    img[inner == 1, :3] = TOP
    # radial leaf veins from a notch at the back
    for ang in range(0, 360, 28):
        x1 = int(CX + 62 * np.cos(np.radians(ang))); y1 = int(CY + 1 + 8 * np.sin(np.radians(ang)))
        m = np.zeros((H, W), np.uint8); cv2.line(m, (CX, CY - 1), (x1, y1), 1, 1, lineType=cv2.LINE_8)
        sel = (m == 1) & (inner == 1); img[sel, :3] = TOPD
    return img

def outline(a):
    al = a[..., 3] > 0
    d = cv2.dilate(al.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)) > 0
    o = d & ~al; a = a.copy(); a[o, :3] = OUT; a[o, 3] = 255; return a

base = outline(pad())
names = ["reading", "thumbs-up", "concerned", "waving"]
sheet = np.zeros((H, W * len(names), 4), np.uint8)
for i, n in enumerate(names):
    f = base.copy()
    s = np.asarray(Image.open(f"assets/auth/sprites/frog-{n}.png").convert("RGBA"))
    m = s[..., 3] > 0
    ys, xs = np.nonzero(m)
    f[ys + OY, xs + OX] = s[ys, xs]
    sheet[:, i * W:(i + 1) * W] = f
Image.fromarray(sheet).save("assets/auth/frog-poses.png", optimize=True)
print("sheet", sheet.shape)
