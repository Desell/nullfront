"""Female L2 fit: rings per marked height from the traced reference-23 masks -> crew_params_female_L2.json.
python3 fit_crew_female_L2.py <mask_dir>   (same generator as the male: make_crew_L2.py with this params file)"""

import json
import os
import sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
B = json.load(open(os.path.join(here, "crew_params_female_base.json")))
M0 = json.load(open(os.path.join(here, "crew_params_L2.json")))
R = B["render"]
ppm, gy = R["px_per_m"], R["ground_y"]
md = sys.argv[1]
M = {
    v: np.asarray(Image.open(os.path.join(md, f"mask_ref_{v}.png"))) > 0
    for v in ("front", "side", "back")
}


def runs(v, z):
    y = int(gy - z * ppm)
    xs = np.nonzero(M[v][y])[0]
    r = []
    if len(xs):
        s = p = xs[0]
        for x in xs[1:]:
            if x != p + 1:
                r.append((s, p))
                s = x
            p = x
        r.append((s, p))
    return [((a - R["view_cx"][v]) / ppm, (b + 1 - R["view_cx"][v]) / ppm) for a, b in r]


def side(z):
    r = runs("side", z)
    a, b = r[0][0], r[-1][1]
    return -(a + b) / 2, (b - a) / 2


def leg(z):
    rr = [r for r in runs("front", z) if (r[0] + r[1]) / 2 > 0.05]
    return rr[-1]


def ring(z, cx, hw, zs=None):
    cy, hd = side(z if zs is None else zs)
    return [round(z, 3), round(cx, 3), round(hw, 3), round(cy, 3), round(hd, 3)]


def legring(z):
    r = leg(z)
    return ring(z, (r[0] + r[1]) / 2, (r[1] - r[0]) / 2)


torso = [
    ring(0.93, 0, 0.19),
    ring(1.0, 0, 0.152),
    ring(1.07, 0, 0.16),
    ring(1.13, 0, 0.17),
    ring(1.22, 0, 0.185),
    ring(1.31, 0, 0.225),
    ring(1.345, 0, 0.18),
    [1.385, 0, 0.11, 0.0, 0.085],
]
torso[-1][3] = 0.01
pelvis = [ring(0.62, 0, 0.22), ring(0.74, 0, 0.228), ring(0.84, 0, 0.215), ring(0.945, 0, 0.205)]
upper = [ring(0.86, 0.125, 0.10), legring(0.55), legring(0.46)]
lower = [legring(0.46), legring(0.36), legring(0.28)]
boot = [legring(0.28)] + [
    ring(z, (leg(z)[0] + leg(z)[1]) / 2, max((leg(z)[1] - leg(z)[0]) / 2, 0.055))
    for z in (0.21, 0.15, 0.09, 0.035)
]
boot.append([0.0] + boot[-1][1:])
neck = [[1.32, 0, 0.065, 0.0, 0.07], [1.38, 0, 0.056, 0.0, 0.065], [1.44, 0, 0.052, -0.005, 0.062]]
hair = {
    "mat": "hair",
    "cap_top": True,
    "bevel_bottom": False,
    "rings": [
        [1.375, 0, 0.12, 0.02, 0.077],
        [1.44, 0, 0.122, 0.005, 0.092],
        [1.50, 0, 0.118, 0.0, 0.1],
        [1.58, 0, 0.108, -0.012, 0.106],
        [1.65, 0, 0.085, -0.012, 0.102],
        [1.69, 0, 0.04, -0.01, 0.058],
    ],
}
head = {
    "mat": "head",
    "rings": [
        [1.415, 0, 0.045, -0.045, 0.058],
        [1.46, 0, 0.066, -0.04, 0.085],
        [1.51, 0, 0.085, -0.035, 0.098],
        [1.57, 0, 0.09, -0.03, 0.104],
        [1.60, 0, 0.088, -0.03, 0.1],
    ],
}
bl = [[0.925, 0, 0.212, -0.015, 0.128], [0.995, 0, 0.212, -0.015, 0.128]]
P2 = {
    "name": "crew_female_L2",
    "sides": 16,
    "max_step": 0.05,
    "bevel": 0.012,
    "exponent": 2.6,
    "colors": dict(M0["colors"], hair=[0.35, 0.25, 0.2]),
    "planes": {
        "dir": "../../../docs/art/crew",
        "prefix": "ref23",
        "w": 460,
        "h": 620,
        "z0": round((gy - 690) / ppm, 4),
        "alpha": 0.45,
    },
    "z_parts": {
        "hair": hair,
        "head": head,
        "neck": {"mat": "neck", "rings": neck},
        "ear_L": {
            "mat": "belt",
            "rings": [
                [1.50, 0.108, 0.013, 0.0, 0.036],
                [1.535, 0.112, 0.015, 0.0, 0.045],
                [1.57, 0.108, 0.013, 0.0, 0.036],
            ],
            "bevel": 0.006,
        },
        "ear_R": {
            "mat": "belt",
            "rings": [
                [1.50, -0.108, 0.013, 0.0, 0.036],
                [1.535, -0.112, 0.015, 0.0, 0.045],
                [1.57, -0.108, 0.013, 0.0, 0.036],
            ],
            "bevel": 0.006,
        },
        "torso": {"mat": "torso", "rings": torso},
        "pelvis": {"mat": "pelvis", "rings": pelvis},
        "belt": {"mat": "belt", "rings": bl, "bevel": 0.008},
        "leg_upper": {"mat": "leg", "mirror": True, "rings": upper},
        "leg_lower": {"mat": "leg", "mirror": True, "rings": lower},
        "boot": {"mat": "boot", "mirror": True, "rings": boot, "bevel": 0.01},
    },
    "limb_parts": {},
    "render": R,
    "landmarks": B["landmarks"],
}


def arm(sg, cE, cW, cH, tip):
    S = (0.18 * sg, 0.0, 1.30)
    E = (cE, -0.01, 1.10)
    W = (cW, -0.02, 0.89)
    H = (cH, -0.024, 0.80)
    T = (tip, -0.03, 0.70)
    return {
        "arm_upper": {
            "path": [S, ((S[0] + E[0]) / 2, -0.005, 1.20), E],
            "radii": [[0.07, 0.07], [0.066, 0.066], [0.062, 0.06]],
            "mat": "arm",
        },
        "arm_lower": {
            "path": [E, ((E[0] + W[0]) / 2, -0.015, 0.995), W],
            "radii": [[0.066, 0.062], [0.052, 0.05], [0.038, 0.038]],
            "mat": "arm",
        },
        "glove": {
            "path": [W, H],
            "radii": [[0.04, 0.03], [0.046, 0.027]],
            "mat": "glove",
            "bevel": 0.006,
        },
        "fingers": {
            "path": [H, ((H[0] + T[0]) / 2, -0.028, 0.75), T],
            "radii": [[0.044, 0.024], [0.04, 0.022], [0.026, 0.016]],
            "mat": "glove",
            "bevel": 0.005,
        },
        "thumb": {
            "path": [(H[0] - 0.028 * sg, -0.042, 0.85), (H[0] - 0.032 * sg, -0.047, 0.78)],
            "radii": [[0.014, 0.014], [0.011, 0.011]],
            "mat": "glove",
            "bevel": 0.003,
        },
    }


for sg, suf, cE, cW, cH, tip in (
    (1, "L", 0.27, 0.4, 0.425, 0.447),
    (-1, "R", -0.28, -0.397, -0.432, -0.452),
):
    for k, v in arm(sg, cE, cW, cH, tip).items():
        P2["limb_parts"][f"{k}_{suf}"] = v
P2["limb_parts"]["mic_boom"] = {
    "path": [(-0.114, 0.0, 1.51), (-0.112, -0.06, 1.485), (-0.055, -0.118, 1.46)],
    "radii": [[0.007, 0.007], [0.006, 0.006], [0.011, 0.011]],
    "mat": "belt",
    "bevel": 0.003,
}
json.dump(P2, open(os.path.join(here, "crew_params_female_L2.json"), "w"), indent=1)
print("ok")
