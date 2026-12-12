# Cuts the lower-pond water out of assets/auth/pond-wide.webp into one transparent atlas
# (assets/auth/water-sprites.webp) and patches the base art with sampled water, so the layers
# in auth/callback/index.html can animate pads, rings, moon-reflection rows and glints.
# Usage (run once on the art from main; to re-run: git checkout main -- assets/auth/pond-wide.webp):
#   python -I scripts/make-auth-water-sprites.py   -> writes the atlas + a CSS-ready HTML snippet to stdout/--out
import sys, json
import numpy as np
from PIL import Image

def binary_dilation(m, structure=None, iterations=1):
    st = np.ones((3, 3), bool) if structure is None else structure
    for _ in range(iterations):
        o = m.copy(); sh, sw = st.shape
        p = np.pad(m, ((sh // 2,) * 2, (sw // 2,) * 2))
        for dy in range(sh):
            for dx in range(sw):
                if st[dy, dx]: o |= p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
        m = o
    return m

def median_filter(a, size, mode='nearest'):
    sh, sw = size; assert sw == 1
    p = np.pad(a, ((sh // 2, sh // 2), (0, 0)), mode='edge')
    return np.median(np.stack([p[i:i + a.shape[0]] for i in range(sh)]), 0).astype(a.dtype)

SRC = 'assets/auth/pond-wide.webp'
W, H = 1920, 1080
img = np.asarray(Image.open(SRC).convert('RGB')).astype(int)
base = img.copy()

PADS = [  # name, x0, y0, x1, y1 (art px, whole box incl. ring)
    ('a', 1325, 612, 1580, 738),
    ('c', 785, 806, 1050, 880),
    ('d', 1205, 806, 1425, 880),
    ('f', 1150, 928, 1372, 1002),
]
RFL = [  # reflection boxes (moon column + dark streaks under the two flower pads), row height 10
    ('m', 410, 723, 775, 930),
    ('p', 990, 733, 1058, 800),
    ('q', 1205, 733, 1262, 800),
]
GBOX = (440, 650, 1540, 1070)       # glint region (x0,y0,x1,y1); tile wraps inside it
GBANDS = [(650, 800), (800, 930), (930, 1070)]  # far -> near

def rowbg(x0, y0, x1, y1, m=14, left_only=False):
    """Per-row median water colour sampled left+right of the box."""
    out = np.zeros((y1 - y0, 3), int)
    for i, y in enumerate(range(y0, y1)):
        s = img[y, x0 - m:x0 - 2] if left_only else np.concatenate([img[y, x0 - m:x0 - 2], img[y, x1 + 2:x1 + m]])
        out[i] = np.median(s, 0)
    return out

atlas_items = []  # (name, rgba array, meta)
objmask_all = np.zeros((H, W), bool)

def cut_box(x0, y0, x1, y1, thr, left_only=False, it=1):
    bg = rowbg(x0, y0, x1, y1, left_only=left_only)
    reg = img[y0:y1, x0:x1]
    d = np.abs(reg - bg[:, None, :]).sum(2)
    m = d > thr
    m = binary_dilation(m, iterations=it)
    return m, bg

for name, x0, y0, x1, y1 in PADS:
    m, bg = cut_box(x0, y0, x1, y1, 15, left_only=(name == 'd'), it=2)
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = img[y0:y1, x0:x1]; rgba[..., 3] = m * 255
    base[y0:y1, x0:x1][m] = np.broadcast_to(bg[:, None, :], (y1 - y0, x1 - x0, 3))[m]
    objmask_all[y0:y1, x0:x1] = True
    atlas_items.append((f'pad-{name}', rgba, (x0, y0, x1, y1)))

for name, x0, y0, x1, y1 in RFL:
    m, bg = cut_box(x0, y0, x1, y1, 22)
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = img[y0:y1, x0:x1]; rgba[..., 3] = m * 255
    base[y0:y1, x0:x1][m] = np.broadcast_to(bg[:, None, :], (y1 - y0, x1 - x0, 3))[m]
    objmask_all[y0:y1, x0:x1] = True
    atlas_items.append((f'rfl-{name}', rgba, (x0, y0, x1, y1)))

# glints: thin brighter-than-water lines, found against a tall vertical median
gx0, gy0, gx1, gy1 = GBOX
excl = objmask_all.copy()
# keep the dark moon "hole", flower pads and their rings out of the glint pass
excl[600:800, 880:1340] = True
excl[600:735, 380:930] = True
reg = img[gy0:gy1, gx0:gx1].astype(np.uint8)
med = np.stack([median_filter(reg[..., c], size=(25, 1), mode='nearest') for c in range(3)], 2).astype(int)
exc = reg[..., 1].astype(int) - med[..., 1]
gm = (exc > 9) & ~excl[gy0:gy1, gx0:gx1]
gm = binary_dilation(gm, structure=np.array([[0], [1], [0]], bool), iterations=1) & ~excl[gy0:gy1, gx0:gx1]
base[gy0:gy1, gx0:gx1][gm] = med[gm]
gl = np.zeros((gy1 - gy0, gx1 - gx0, 4), np.uint8)
gl[..., :3] = reg[gm & (exc > 28)].mean(0).astype(np.uint8); gl[..., 3] = gm * 255
for i, (ya, yb) in enumerate(GBANDS):
    atlas_items.append((f'glint-{i}', gl[ya - gy0:yb - gy0], (gx0, ya, gx1, yb)))

# pack atlas: simple vertical stack, left aligned
AW = max(a.shape[1] for _, a, _ in atlas_items)
AH = sum(a.shape[0] + 2 for _, a, _ in atlas_items)
atlas = np.zeros((AH, AW, 4), np.uint8)
y = 0; meta = {}
for name, a, box in atlas_items:
    atlas[y:y + a.shape[0], :a.shape[1]] = a
    meta[name] = dict(box=box, ay=y); y += a.shape[0] + 2
Image.fromarray(atlas).save('assets/auth/water-sprites.webp', quality=82, alpha_quality=100, method=6)
Image.fromarray(base.astype(np.uint8)).save(SRC, quality=88, method=6)
json.dump(dict(aw=AW, ah=AH, items=meta), open(sys.argv[1] if len(sys.argv) > 1 else 'water-meta.json', 'w'))
print('atlas', AW, AH)
