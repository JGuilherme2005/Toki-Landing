"""Cut the portrait pond's lower water into a compact atlas and patch the base.

Run from the repo root. The source revision is the unmodified portrait art; --source
can point to another original. --markup-out writes the corresponding HTML fragment.
This script deliberately leaves the frog's top pad.
"""
import argparse
import io
import subprocess

import numpy as np
import cv2
from PIL import Image

SOURCE_REVISION = "3c020e6ace1df111c145813c438149836170e83d"
PORTRAIT = "assets/auth/pond-portrait.webp"
ATLAS = "assets/auth/water-portrait-sprites.webp"

parser = argparse.ArgumentParser()
parser.add_argument("--source")
parser.add_argument("--markup-out")
args = parser.parse_args()
raw = (open(args.source, "rb").read() if args.source else subprocess.check_output(
    ["git", "show", f"{SOURCE_REVISION}:{PORTRAIT}"]))
img = np.array(Image.open(io.BytesIO(raw)).convert("RGB"), dtype=np.uint8)
base = img.copy()
height, width = img.shape[:2]

# Art pixel coordinates. A little water around each pad is retained for the rings.
pads = [
    ("flower-right", (595, 575, 749, 655)),
    ("flower-left", (46, 622, 256, 712)),
    ("middle-right", (529, 661, 724, 731)),
    ("middle-left", (20, 775, 233, 846)),
    ("flower-low", (420, 883, 715, 992)),
    ("low-left", (69, 981, 274, 1076)),
]
reflections = [
    ("moon", (281, 613, 436, 756)),
    ("flower-left", (107, 702, 198, 769)),
    ("flower-right", (649, 637, 706, 689)),
    ("flower-low", (550, 978, 657, 1034)),
]

def water_rows(box):
    x0, y0, x1, y1 = box
    colors = []
    for y in range(y0, y1):
        strips = []
        for a, b in ((x0 - 30, x0 - 4), (x1 + 4, x1 + 30)):
            if b > 0 and a < width:
                strips.append(img[y, max(0, a):min(width, b)])
        colors.append(np.median(np.concatenate(strips), axis=0))
    return np.asarray(colors, dtype=np.uint8)

items = []
excluded = np.zeros((height, width), bool)
for name, box in pads + reflections:
    x0, y0, x1, y1 = box
    region = img[y0:y1, x0:x1]
    bg = water_rows(box)
    if (name, box) in pads:
        yy, xx = np.ogrid[:y1 - y0, :x1 - x0]
        radius = ((xx - (x1 - x0 - 1) / 2) / ((x1 - x0) * .49)) ** 2 + \
                 ((yy - (y1 - y0 - 1) / 2) / ((y1 - y0) * .49)) ** 2
        mask = radius < 1
    else:
        delta = np.abs(region.astype(np.int16) - bg[:, None].astype(np.int16)).sum(axis=2)
        mask = delta > 17
    rgba = np.dstack((region, mask.astype(np.uint8) * 255))
    excluded[y0:y1, x0:x1] |= mask
    items.append((name, box, rgba))

base = cv2.inpaint(img, excluded.astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA)

# Three independent glint bands. Sample a vertical median to separate thin
# horizontal highlights from the underlying water; exclude pads/reflections.
for n, (y0, y1) in enumerate(((742, 870), (870, 1080), (1080, 1240))):
    x0, x1 = 28, 720
    region = img[y0:y1, x0:x1]
    padded = np.pad(region, ((12, 12), (0, 0), (0, 0)), mode="edge")
    med = np.median(np.stack([padded[i:i + y1 - y0] for i in range(25)]), axis=0).astype(np.uint8)
    delta = region[..., 1].astype(np.int16) - med[..., 1].astype(np.int16)
    mask = (delta > 8) & ~excluded[y0:y1, x0:x1]
    rgba = np.zeros((*region.shape[:2], 4), dtype=np.uint8)
    rgba[..., :3] = np.array([39, 128, 105], dtype=np.uint8)
    rgba[..., 3] = mask.astype(np.uint8) * 175
    base[y0:y1, x0:x1][mask] = med[mask]
    items.append((f"glint-{n}", (x0, y0, x1, y1), rgba))

atlas_width = max(a.shape[1] for _, _, a in items)
atlas_height = sum(a.shape[0] + 2 for _, _, a in items)
atlas = np.zeros((atlas_height, atlas_width, 4), dtype=np.uint8)
offset = 0
metadata = {}
for name, (x0, y0, x1, y1), rgba in items:
    h, w = rgba.shape[:2]
    atlas[offset:offset + h, :w] = rgba
    # CSS background positions are percentages of the *remaining* image space.
    print(name, (x0, y0, x1, y1),
          f"size:{atlas_width / w * 100:.4f}% {atlas_height / h * 100:.4f}%;",
          f"position:0 {offset / (atlas_height - h) * 100:.4f}%")
    metadata[name] = (offset, (x0, y0, x1, y1))
    offset += h + 2

Image.fromarray(atlas).save(ATLAS, quality=82, alpha_quality=100, method=6)
Image.fromarray(base).save(PORTRAIT, quality=88, method=6)

def sprite_style(name, row=0, row_height=None):
    ay, (x0, y0, x1, y1) = metadata[name]
    w, h = x1 - x0, (row_height or y1 - y0)
    return (f"background-size:{atlas_width / w * 100:.4f}% {atlas_height / h * 100:.4f}%;"
            f"background-position:0 {(ay + row) / (atlas_height - h) * 100:.4f}%")

def pos(box):
    x0, y0, x1, y1 = box
    return (f"left:{x0 / width * 100:.4f}%;top:{y0 / height * 100:.4f}%;"
            f"width:{(x1 - x0) / width * 100:.4f}%;height:{(y1 - y0) / height * 100:.4f}%")

parts = ['<div class="lw portrait-water">']
for i, (name, box) in enumerate(pads):
    parts.append(f'<span class="pd" style="{pos(box)};--dr:{[13, 11, 15, 12, 17, 14][i]}s;--do:-{i + 1}.3s">'
                 f'<i class="ps" style="{sprite_style(name)};--bb:{[4.3, 5.1, 3.7, 5.9, 4.7, 6.1][i]}s;'
                 f'--bo:-{i + 1}.7s;--tl:{[9.1, 12.7, 8.3, 10.9, 13.3, 11.7][i]}s;--to:-{i + 2}.1s"></i></span>')
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * .77
    for j in range(2):
        rw, rh = (x1 - x0) * (.86 if j == 0 else .55), (y1 - y0) * (.42 if j == 0 else .25)
        parts.append(f'<i class="wr{" wr2" if j else ""}" style="left:{cx / width * 100:.4f}%;'
                     f'top:{cy / height * 100:.4f}%;width:{rw / width * 100:.4f}%;'
                     f'height:{rh / height * 100:.4f}%;--t:{(6.4 + i * .7) if j == 0 else (17 + i * 4)}s;'
                     f'--o:-{i * 2 + j * 5}.2s"></i>')
for i, (name, box) in enumerate(reflections):
    x0, y0, x1, y1 = box
    parts.append(f'<span class="rg" style="--g:{4.9 + i * 1.7:.1f}s">')
    for row in range(0, y1 - y0, 8):
        h = min(8, y1 - y0 - row)
        row_box = (x0, y0 + row, x1, y0 + row + h)
        parts.append(f'<i class="rr" style="{pos(row_box)};{sprite_style(name, row, h)};'
                     f'--a:{(-2, 1, -1, 2)[(row // 8 + i) % 4]};'
                     f'--s:{2.8 + (row // 8 * 7 + i * 3) % 19 / 6:.2f}s;'
                     f'--o:-{.5 + (row // 8 * 5 + i * 2) % 23 / 4:.2f}s"></i>')
    parts.append('</span>')
for i in range(3):
    name = f'glint-{i}'
    _, box = metadata[name]
    style = sprite_style(name)
    parts.append(f'<span class="gb" style="{pos(box)};--g:{7.3 + i * 1.8:.1f}s">'
                 f'<span class="gs" style="--s:{[460, 300, 190][i]}s"><i style="{style}"></i>'
                 f'<i style="{style}"></i></span></span>')
parts.append('<span class="sweep"></span></div>')
if args.markup_out:
    with open(args.markup_out, 'w', encoding='utf-8') as output:
        output.write('\n'.join(parts))
