"""Score a folder of TRELLIS.2 results (one per seed) against the source image.

    blender -b --python tools/blender/trellis_seed_sweep.py -- --glb-dir DIR --source img.jpeg \
        --palette-image img.jpeg --out-dir DIR [--tris 10000]

For each *.glb: low-poly look (as trellis_cleanup.py), front/side renders, front-view silhouette IoU
against the source image (both normalised to the same height), tri count. Writes scores.json.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trellis_lowpoly as lp  # noqa: E402


def mask_norm(mask, size=(450, 700)):
    ys, xs = np.where(mask)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    scale = 600 / (y1 - y0 + 1)
    img = Image.fromarray((mask * 255).astype(np.uint8)).crop((x0, y0, x1 + 1, y1 + 1))
    img = img.resize((max(1, round((x1 - x0 + 1) * scale)), 600), Image.NEAREST)
    out = Image.new("L", size, 0)
    out.paste(img, (size[0] // 2 - img.width // 2, 650 - 600))
    return np.array(out) > 128


def image_mask(path):
    im = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    bg = np.median(np.concatenate([im[:20].reshape(-1, 3), im[-20:].reshape(-1, 3)]), axis=0)
    return np.linalg.norm(im - bg, axis=2) > 28


def silhouette(o, path):
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    lp.render(o, path, "VERTEX")
    sc.render.film_transparent = False
    return np.array(Image.open(path))[:, :, 3] > 128


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--glb-dir", required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--palette-image", default="")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--tris", type=int, default=10000)
    p.add_argument("--height", type=float, default=1.8)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ref = mask_norm(image_mask(a.source))
    pal = lp.source_palette(a.palette_image) if a.palette_image else None
    scores = {}
    for glb in sorted(Path(a.glb_dir).glob("*.glb")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        o = next(x for x in bpy.context.scene.objects if x.type == "MESH")
        o.parent = None
        lp.normalise(o, a.height)
        r = lp.copy_obj(o, "_ref")
        lp.collapse(o, int(a.tris * 1.4))
        lp.dissolve_planar(o, 8)
        cols = lp.face_colors_from(r, o)
        lp.apply_face_colors(o, lp.map_to_palette(cols, pal) if pal else lp.quantise(cols, 5))
        lp.flat(o)
        bpy.data.objects.remove(r)
        m = mask_norm(silhouette(o, str(out / f"{glb.stem}_mask.png")))
        lp.render(o, out / f"{glb.stem}.png", "VERTEX")
        iou = float((m & ref).sum() / (m | ref).sum())
        scores[glb.stem] = {"iou": round(iou, 4), "tris": lp.tri_count(o)}
        print("SCORE", glb.stem, scores[glb.stem])
    (out / "scores.json").write_text(json.dumps(scores, indent=1))
    _ = math


main()
