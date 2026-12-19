"""Normalise the clay reference views (37 front, 40 side, 41 back; CONCEPT ART, no height markers) onto one pixel frame.
Each view is scaled so crown-to-sole = 1.80 m (ground z=0), centred on the body axis, side view mirrored so +x = forward.
Writes planes + figure masks to docs/art/crew/ and crew_params_clay_base.json.
python3 prep_clay_views.py"""

import json
import os

import numpy as np
from PIL import Image, ImageFilter

here = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(here, "../../../docs/art/reference")
OUT = os.path.join(here, "../../../docs/art/crew")
FILES = {
    "front": "37_CONCEPT_trellis_input_male_candidate.png",
    "side": "40_CONCEPT_clay_male_side.png",
    "back": "41_CONCEPT_clay_male_back.png",
}
PPM, W, H, GROUND, CX = 300.0, 640, 640, 600, 320


def figure_mask(img):
    g = np.asarray(img.convert("L")).astype(int)
    m = g < 190
    im = (
        Image.fromarray((m * 255).astype(np.uint8))
        .filter(ImageFilter.MaxFilter(5))
        .filter(ImageFilter.MinFilter(5))
    )
    return np.asarray(im) > 0


def main():
    info = {}
    for view, f in FILES.items():
        img = Image.open(os.path.join(REF, f)).convert("RGB")
        m = figure_mask(img)
        ys, xs = np.nonzero(m)
        top, bot = ys.min(), ys.max()
        ppm_src = (bot - top) / 1.8
        if view == "side":
            r = np.nonzero(m[int(bot - 1.0 * ppm_src)])[0]
            axis = (r.min() + r.max()) / 2
        else:
            r = np.nonzero(m[int(bot - 0.03 * ppm_src)])[0]
            axis = (r.min() + r.max()) / 2
        s = PPM / ppm_src
        # affine: output (x, y) <- source: x_src = axis + (x - CX) / s ; y_src = bot + (y - GROUND) / s
        coeffs = (1 / s, 0, axis - CX / s, 0, 1 / s, bot - GROUND / s)
        plane = img.transform(
            (W, H), Image.AFFINE, coeffs, resample=Image.BILINEAR, fillcolor=(214, 214, 214)
        )
        mask = Image.fromarray((m * 255).astype(np.uint8)).transform(
            (W, H), Image.AFFINE, coeffs, resample=Image.NEAREST
        )
        if view == "side":  # source faces left; mirror so +x is forward like every other sheet
            plane = plane.transpose(Image.FLIP_LEFT_RIGHT)
            mask = mask.transpose(Image.FLIP_LEFT_RIGHT)
        plane.save(os.path.join(OUT, f"ref37_plane_{view}.png"))
        mask.save(os.path.join(OUT, f"ref37_mask_{view}.png"))
        info[view] = {
            "source": f,
            "ppm_src": round(ppm_src, 1),
            "axis_src": round(float(axis), 1),
            "top": int(top),
            "bottom": int(bot),
        }
    json.dump(
        {
            "name": "crew_male_clay_base_frame",
            "render": {
                "px_per_m": PPM,
                "w": W,
                "h": H,
                "ground_y": GROUND,
                "view_cx": {v: CX for v in FILES},
            },
            "views": info,
        },
        open(os.path.join(here, "crew_params_clay_frame.json"), "w"),
        indent=1,
    )
    print(json.dumps(info))


if __name__ == "__main__":
    main()
