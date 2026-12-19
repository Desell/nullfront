"""Silhouette IoU (render alpha vs reference-22 filled-figure mask, grid masked out) + before/after sheet.
python3 evaluate_crew.py <old_render_dir> <new_render_dir> <mask_dir> <out_dir>"""

import sys
import os
import json
import numpy as np
from PIL import Image, ImageDraw

here = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(here, "crew_params_L1.json")))
R = P["render"]
ppm, gy = R["px_per_m"], R["ground_y"]
old_d, new_d, mask_d, out_d = sys.argv[1:5]
os.makedirs(out_d, exist_ok=True)
ref = Image.open(
    os.path.join(here, "../../../docs/art/reference/22_CONCEPT_crew_onboard_male.png")
).convert("RGB")
HW = 230


def sil(d, v, cx):
    a = Image.open(os.path.join(d, f"render_{v}.png")).convert("RGBA")
    s = Image.new("RGBA", a.size, (0, 0, 0, 0))
    s.paste(a, (cx - R["w"] // 2, 0))
    return s


iou = {"old": {}, "new": {}}
tiles = []
for v, cx in R["view_cx"].items():
    m = np.asarray(Image.open(os.path.join(mask_d, f"mask_ref_{v}.png"))) > 0
    box = (cx - HW, 70, cx + HW, 690)
    ims = [ref.crop(box)]
    for tag, d in (("old", old_d), ("new", new_d)):
        s = sil(d, v, cx)
        a = np.asarray(s)[..., 3] > 128
        inter, uni = (a & m).sum(), (a | m).sum()
        iou[tag][v] = round(float(inter / uni), 3)
        bg = Image.new("RGBA", s.size, (30, 33, 40, 255))
        bg.alpha_composite(s)
        ims.append(bg.convert("RGB").crop(box))
    fc, newc = ims[0], ims[2]
    ims.append(Image.blend(fc, newc, 0.5))
    for im in ims:
        dr = ImageDraw.Draw(im)
        for k, z in P["landmarks"].items():
            y = gy - z * ppm - box[1]
            dr.line([(0, y), (im.width, y)], fill=(255, 200, 0))
            dr.text((4, y - 11), f"{k} {z:.2f}", fill=(255, 200, 0))
    # IoU error map for new: green overlap, red extra (model only), blue missing (reference only)
    s = sil(new_d, v, cx)
    a = np.asarray(s)[..., 3] > 128
    e = np.zeros(a.shape + (3,), np.uint8)
    e[a & m] = (90, 90, 100)
    e[a & ~m] = (230, 60, 60)
    e[~a & m] = (60, 110, 230)
    ims.append(Image.fromarray(e).crop(box))
    t = Image.new("RGB", (HW * 2 * 5 + 40, 620), (20, 20, 24))
    for i, im in enumerate(ims):
        t.paste(im, (i * (HW * 2 + 10), 0))
    tiles.append(t)
full = Image.new("RGB", (tiles[0].width, 620 * 3 + 40 * 0))
[full.paste(t, (0, i * 620)) for i, t in enumerate(tiles)]
full.save(os.path.join(out_d, "L1_before_after.png"))
for (v, _), t in zip(R["view_cx"].items(), tiles, strict=False):
    t.save(os.path.join(out_d, f"L1_before_after_{v}.png"))
json.dump(iou, open(os.path.join(out_d, "L1_iou.json"), "w"), indent=1)
print(json.dumps(iou))
