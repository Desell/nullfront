"""Single-model evaluation: sheet (reference | model | 50% ghost | error map) + silhouette IoU per view.
python3 evaluate_crew_subject.py <params.json> <reference.png> <mask_dir> <render_dir> <out_dir> <prefix>"""

import sys
import os
import json
import numpy as np
from PIL import Image, ImageDraw

P = json.load(open(sys.argv[1]))
R = P["render"]
ppm, gy = R["px_per_m"], R["ground_y"]
ref = Image.open(sys.argv[2]).convert("RGB")
mask_d, rd, od, pre = sys.argv[3:7]
os.makedirs(od, exist_ok=True)
CR = P.get("crop", {"hw": 230, "y0": 70, "y1": 690})
HW, Y0, Y1 = CR["hw"], CR["y0"], CR["y1"]
iou = {}
tiles = []
for v, cx in R["view_cx"].items():
    m = np.asarray(Image.open(os.path.join(mask_d, f"mask_ref_{v}.png"))) > 0
    box = (int(cx - HW), Y0, int(cx + HW), Y1)
    a_img = Image.open(os.path.join(rd, f"render_{v}.png")).convert("RGBA")
    s = Image.new("RGBA", a_img.size, (0, 0, 0, 0))
    s.paste(a_img, (int(cx - R["w"] // 2), 0))
    a = np.asarray(s)[..., 3] > 128
    iou[v] = round(float((a & m).sum() / (a | m).sum()), 3)
    bg = Image.new("RGBA", s.size, (30, 33, 40, 255))
    bg.alpha_composite(s)
    fc, mc = ref.crop(box), bg.convert("RGB").crop(box)
    if v == "side" and P.get("flip_side"):
        fc = fc.transpose(Image.FLIP_LEFT_RIGHT)
    ims = [fc, mc, Image.blend(fc, mc, 0.5)]
    e = np.zeros(a.shape + (3,), np.uint8)
    e[a & m] = (90, 90, 100)
    e[a & ~m] = (230, 60, 60)
    e[~a & m] = (60, 110, 230)
    ims.append(Image.fromarray(e).crop(box))
    for im in ims[:3]:
        d = ImageDraw.Draw(im)
        for k, z in P["landmarks"].items():
            y = gy - z * ppm - box[1]
            d.line([(0, y), (im.width, y)], fill=(255, 200, 0))
            d.text((4, y - 11), f"{k} {z:.2f}", fill=(255, 200, 0))
    t = Image.new("RGB", (HW * 2 * 4 + 30, Y1 - Y0), (20, 20, 24))
    for i, im in enumerate(ims):
        t.paste(im, (i * (HW * 2 + 10), 0))
    t.save(os.path.join(od, f"{pre}_sheet_{v}.png"))
    tiles.append(t)
full = Image.new("RGB", (tiles[0].width, (Y1 - Y0) * 3))
[full.paste(t, (0, i * (Y1 - Y0))) for i, t in enumerate(tiles)]
full.save(os.path.join(od, f"{pre}_sheet.png"))
json.dump(iou, open(os.path.join(od, f"{pre}_iou.json"), "w"), indent=1)
print(json.dumps(iou))
