"""Pairs each blockout render with the matching view of reference 22, plus height markers and a 50% ghost.
python3 compare_crew.py <render_dir> <out_dir>"""

import sys
import json
import os
from PIL import Image, ImageDraw
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(here, "crew_params_male.json")))
R = P["render"]
ppm, gy = R["px_per_m"], R["ground_y"]
rd, od = sys.argv[1], sys.argv[2]
os.makedirs(od, exist_ok=True)
ref = Image.open(
    os.path.join(here, "../../../docs/art/reference/22_CONCEPT_crew_onboard_male.png")
).convert("RGB")
HW = 230


def markers(im, cx0):
    d = ImageDraw.Draw(im)
    for k, z in P["landmarks"].items():
        y = gy - z * ppm
        d.line([(0, y), (im.width, y)], fill=(255, 200, 0), width=1)
        d.text((4, y - 11), f"{k} {z:.2f}", fill=(255, 200, 0))


def sil(im):  # reference silhouette: bright figure vs dark background
    a = np.asarray(im.convert("L")).astype(int)
    return a > 95


report = {}
tiles = []
for view, cx in R["view_cx"].items():
    box = (cx - HW, 70, cx + HW, 690)
    r = Image.open(os.path.join(rd, f"render_{view}.png")).convert("RGBA")
    # render is centred on x=0 at image centre; shift so figure axis sits at cx like the sheet
    shifted = Image.new("RGBA", r.size, (0, 0, 0, 0))
    shifted.paste(r, (cx - R["w"] // 2, 0))
    bg = Image.new("RGBA", r.size, (30, 33, 40, 255))
    bg.alpha_composite(shifted)
    rc, fc = bg.convert("RGB").crop(box), ref.crop(box)
    ghost = Image.blend(fc, rc, 0.5)
    for im in (rc, fc, ghost):
        d = ImageDraw.Draw(im)
        for k, z in P["landmarks"].items():
            y = gy - z * ppm - box[1]
            d.line([(0, y), (im.width, y)], fill=(255, 200, 0), width=1)
            d.text((4, y - 11), f"{k} {z:.2f}", fill=(255, 200, 0))
    sheet = Image.new("RGB", (HW * 6 + 20, 620), (20, 20, 24))
    for i, im in enumerate((fc, rc, ghost)):
        sheet.paste(im, (i * (HW * 2 + 10), 0))
    sheet.save(os.path.join(od, f"compare_{view}.png"))
    tiles.append(sheet)
    # silhouette metrics inside crop, excluding grid: compare horizontal extents per height band
    alpha = np.asarray(shifted.crop(box))[..., 3] > 128
    rs = sil(ref.crop(box))
    rows = {}
    for z in (1.70, 1.45, 1.30, 1.15, 1.0, 0.85, 0.5, 0.15):
        y = int(gy - z * ppm - box[1])

        def ext(m, y=y):
            xs = np.where(m[y])[0]
            return (xs.min(), xs.max()) if len(xs) else None

        rows[z] = (ext(alpha), ext(rs))
    report[view] = {str(z): v for z, v in rows.items()}
full = Image.new("RGB", (tiles[0].width, sum(t.height for t in tiles)))
y = 0
for t in tiles:
    full.paste(t, (0, y))
    y += t.height
full.save(os.path.join(od, "compare_all.png"))
print(json.dumps(report, default=int))
