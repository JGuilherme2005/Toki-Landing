"""Authoring script (not run at build time): split the auth pond art into a clean
background plus small alpha layers (leaves, reeds, lily flowers) that the page
sways in whole-pixel steps, and remove the baked-in frog so the real pixel
mascot (frog-poses.png) can float on its own lily pad.

Usage: python -I scripts/make-auth-pond.py <pond-wide-src> <pond-portrait-src> <out-dir>
Needs numpy, Pillow and opencv-python. Sources = the original baked-frog art.
Note: the frog hole mask comes from the first-round pixelised frog sheet (git history of
assets/auth/frog-poses.png); the current sheet is built by build-auth-frog-sheet.py.
"""
import sys, os, cv2, numpy as np
from PIL import Image

OUT = sys.argv[3]
wide = cv2.cvtColor(np.asarray(Image.open(sys.argv[1]).convert("RGB")), cv2.COLOR_RGB2BGR)
por = cv2.cvtColor(np.asarray(Image.open(sys.argv[2]).convert("RGB")), cv2.COLOR_RGB2BGR)
sheet = np.asarray(Image.open(os.path.join(OUT, "frog-poses.png")))
W, H = 140, 117
union = np.zeros((H, W), bool)
for i in range(3):
    union |= sheet[0:H, i * W:(i + 1) * W, 3] > 0

def frog_hole(img, scale, ox, oy, water_y, srcfn):
    U = cv2.resize(union.astype(np.uint8), None, fx=4 * scale, fy=4 * scale, interpolation=cv2.INTER_NEAREST)
    M = np.zeros(img.shape[:2], np.uint8); h, w = U.shape; M[oy:oy + h, ox:ox + w] = U
    M[int(oy + (722 - 270) * scale):, :] = 0
    k = int(round(17 * scale)) | 1
    md = cv2.dilate(M, cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))
    r = cv2.inpaint(img, md, 5, cv2.INPAINT_TELEA)
    top = np.zeros(md.shape, np.float32); top[:water_y, :] = md[:water_y, :]
    f = np.clip(cv2.GaussianBlur(top, (0, 0), 3), 0, 1)[..., None]
    return (srcfn(img) * f + r * (1 - f)).astype(np.uint8)

def src_wide(img):
    s = np.zeros_like(img); s[:, :img.shape[1] - 540] = img[:, 540:]; return s
def src_por(img):
    xs = np.arange(img.shape[1]); return img[:, 600 + np.abs((xs % 296) - 148)]

def key_layer(img, box, pred, min_area, name):
    """Alpha-key pixels of `img` inside box; returns full-size mask and saves the cut-out."""
    x0, y0, x1, y1 = box
    sub = img[y0:y1, x0:x1]
    b, g, r = [sub[..., i].astype(int) for i in (0, 1, 2)]
    m = pred(r, g, b).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, 4] >= min_area: keep[lab == i] = 1
    keep = cv2.dilate(keep, np.ones((3, 3), np.uint8))
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = cv2.cvtColor(sub, cv2.COLOR_BGR2RGB); rgba[..., 3] = keep * 255
    ys, xs = np.nonzero(keep)
    cy0, cy1, cx0, cx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    Image.fromarray(rgba[cy0:cy1, cx0:cx1]).save(os.path.join(OUT, name + ".webp"), lossless=True, method=6)
    full = np.zeros(img.shape[:2], np.uint8); full[y0:y1, x0:x1] = keep
    print(name, "x", x0 + cx0, "y", y0 + cy0, "w", cx1 - cx0, "h", cy1 - cy0)
    return full

foliage = lambda r, g, b: (np.maximum(np.maximum(r, g), b) > 70)
reed = lambda r, g, b: ((g >= r) & (g > b + 10) & (g > 60)) | ((r > 190) & (b < 100) & (g > 90))
flower = lambda r, g, b: ((r > 190) & (g > 140)) | ((r > 200) & (b < 90))

# ---------- wide
bg = frog_hole(wide, 1, 320, 270, 604, src_wide)
masks = [
    key_layer(wide, (0, 0, 440, 280), foliage, 300, "leaves-l"),
    key_layer(wide, (1600, 0, 1920, 280), foliage, 300, "leaves-r"),
    key_layer(wide, (0, 480, 420, 1080), reed, 120, "reeds-l"),
    key_layer(wide, (1640, 630, 1920, 1080), reed, 120, "reeds-r"),
    key_layer(wide, (985, 678, 1056, 724), flower, 20, "flower-1"),
    key_layer(wide, (1197, 678, 1268, 724), flower, 20, "flower-2"),
    key_layer(wide, (1540, 748, 1652, 808), flower, 20, "flower-3"),
]
m = np.zeros(wide.shape[:2], np.uint8)
for k in masks: m |= k
m = cv2.dilate(m, np.ones((3, 3), np.uint8))
bg = cv2.inpaint(bg, m, 4, cv2.INPAINT_TELEA)
Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)).save(os.path.join(OUT, "pond-wide.webp"), quality=92, method=6)

# ---------- portrait (frog + corner leaves only; reeds stay baked)
s = 0.69
pbg = frog_hole(por, s, 247 - int(20 * 4 * s), 300, 534, src_por)
pm = key_layer(por, (0, 0, 270, 200), foliage, 200, "leaves-pl") | key_layer(por, (540, 0, 750, 200), foliage, 200, "leaves-pr")
pm = cv2.dilate(pm, np.ones((3, 3), np.uint8))
pbg = cv2.inpaint(pbg, pm, 4, cv2.INPAINT_TELEA)
Image.fromarray(cv2.cvtColor(pbg, cv2.COLOR_BGR2RGB)).save(os.path.join(OUT, "pond-portrait.webp"), quality=92, method=6)
