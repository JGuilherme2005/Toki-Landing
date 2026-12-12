"""Authoring script: build assets/auth/frog-poses.png from the owner's ChatGPT pixel-art
mascot sprites (assets/auth/sprites/frog-*.png, 128x128, no pad) plus a pixel-art lily pad.

Frame = 140x132 (sprite px). Columns: reading, thumbs-up, concerned, waving. Row 0 eyes open, row 1 blink.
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
sheet = np.zeros((H * 2, W * len(names), 4), np.uint8)   # row 0: open eyes, row 1: blink

def blink(s):
    """Closed-eyes copy of a sprite: each big eye (the pale-yellow disc inside its dark ring, pupil
    included) is filled with the sprite's own skin green and gets one 1 px dark curved lid line."""
    s = s.copy(); a = s[..., 3] > 0
    rgb = s[..., :3].astype(int)
    yel = a & (rgb[..., 0] > 200) & (rgb[..., 1] > 170) & (rgb[..., 2] < 170)
    n, lab = cv2.connectedComponents(yel.astype(np.uint8), connectivity=4)
    k3 = np.ones((3, 3), np.uint8)
    for k in range(1, n):
        comp = lab == k
        ys, xs = np.nonzero(comp)
        h, w = np.ptp(ys) + 1, np.ptp(xs) + 1
        if comp.sum() < 120 or not (0.75 < h / w < 1.35):   # eye discs only (the mouth is wide)
            continue
        hull = cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32))   # disc incl. a pupil touching the ring
        eye = np.zeros(comp.shape, np.uint8); cv2.fillConvexPoly(eye, hull, 1); eye = eye > 0
        ring = cv2.dilate(eye.astype(np.uint8), k3, iterations=4) > 0
        ring &= ~(cv2.dilate(eye.astype(np.uint8), k3, iterations=1) > 0)
        ring &= a & ~yel & (rgb.sum(-1) > 250)
        skin = np.median(s[ring][:, :3], axis=0).astype(np.uint8) if ring.sum() else np.array(TOP, np.uint8)
        s[eye, :3] = skin
        # lid line: shallow arc, ends lower than the middle - reads as a closed, smiling lid
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        cx, cy, half = (x0 + x1) / 2, y0 + (y1 - y0) * 0.5, (x1 - x0) / 2
        for x in range(x0, x1 + 1):
            t = (x - cx) / half
            y = int(round(cy + 2.5 * t * t))
            if eye[y, x]:
                s[y, x, :3] = OUT
    return s

for i, n in enumerate(names):
    s = np.asarray(Image.open(f"assets/auth/sprites/frog-{n}.png").convert("RGBA"))
    for row, spr in enumerate((s, blink(s))):
        f = base.copy()
        ys, xs = np.nonzero(spr[..., 3] > 0)
        f[ys + OY, xs + OX] = spr[ys, xs]
        sheet[row * H:(row + 1) * H, i * W:(i + 1) * W] = f
Image.fromarray(sheet).save("assets/auth/frog-poses.png", optimize=True)
print("sheet", sheet.shape)
