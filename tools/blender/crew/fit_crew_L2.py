"""Fit ring parameters of the L2 body against the traced reference-22 masks and write crew_params_L2.json.
python3 fit_crew_L2.py <mask_dir>
Rings are evaluated at marked heights (z) from the front mask (centre x, half width) and side mask (centre y, half depth).
Hand-set rows (shoulders, arms, head) are taken from the template below, informed by the same masks."""

import json
import os
import sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(here, "crew_params_L1.json")))
R = P["render"]
ppm, gy = R["px_per_m"], R["ground_y"]
md = sys.argv[1]
M = {
    v: np.asarray(Image.open(os.path.join(md, f"mask_ref_{v}.png"))) > 0
    for v in ("front", "side", "back")
}


def runs(v, z):
    ys = [int(gy - (z + d) * ppm) for d in (-0.008, 0, 0.008)]
    out = []
    for y in ys:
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
        out.append([((a - R["view_cx"][v]) / ppm, (b + 1 - R["view_cx"][v]) / ppm) for a, b in r])
    return out[1]


def side(z):
    r = runs("side", z)
    a, b = r[0][0], r[-1][1]
    return -(a + b) / 2, (b - a) / 2  # blender cy (+y = back), half depth


def central(z):  # run of the front mask containing the body axis
    for a, b in runs("front", z):
        if a <= 0 <= b:
            return a, b


def leg(z):  # run of the +x leg below the crotch
    rr = [r for r in runs("front", z) if (r[0] + r[1]) / 2 > 0.05]
    return rr[-1] if rr else None


def ring(z, cx, hw, z_side=None):
    cy, hd = side(z if z_side is None else z_side)
    return [round(z, 3), round(cx, 3), round(hw, 3), round(cy, 3), round(hd, 3)]


torso = [
    ring(0.98, 0, sum(map(abs, central(0.98))) / 2),
    ring(1.05, 0, 0.19),
    ring(1.15, 0, 0.178),
    ring(1.25, 0, 0.185),
    ring(1.33, 0, 0.225),
    ring(1.385, 0, 0.245),
    ring(1.43, 0, 0.20),
    ring(1.465, 0, 0.14),
]
pelvis = [
    ring(0.69, 0, 0.215),
    ring(0.80, 0, 0.225),
    ring(0.90, 0, sum(map(abs, central(0.90))) / 2 + 0.01),
    ring(0.985, 0, 0.215),
]


def legring(z):
    r = leg(z)
    if r is None:
        return None
    return ring(z, (r[0] + r[1]) / 2, (r[1] - r[0]) / 2)


upper = [
    ring(0.86, 0.145, 0.105),
    ring(0.62, *[(leg(0.62)[0] + leg(0.62)[1]) / 2, (leg(0.62)[1] - leg(0.62)[0]) / 2]),
    legring(0.50),
]
lower = [legring(0.50), legring(0.38), legring(0.28)]
boot = [ring(0.30, *[(leg(0.30)[0] + leg(0.30)[1]) / 2, (leg(0.30)[1] - leg(0.30)[0]) / 2])]
for z in (0.22, 0.15, 0.09, 0.035):
    r = leg(z)
    c, hw = (r[0] + r[1]) / 2, max((r[1] - r[0]) / 2, 0.055)
    boot.append(ring(z, c, hw))
boot.append([0.0] + boot[-1][1:])
neck = [[1.385, 0, 0.075, 0.0, 0.08], [1.45, 0, 0.067, 0.0, 0.075], [1.51, 0, 0.062, -0.005, 0.07]]
P2 = {
    "name": "crew_male_L2",
    "sides": 16,
    "max_step": 0.05,
    "bevel": 0.012,
    "exponent": 2.6,
    "colors": dict(P["colors"]),
    "planes": {
        "dir": "../../../docs/art/crew",
        "w": 460,
        "h": 620,
        "z0": round((gy - 690) / ppm, 4),
        "alpha": 0.45,
    },
    "z_parts": {
        "helmet": P["z_parts"]["helmet"],
        "head": P["z_parts"]["head"],
        "neck": {"mat": "neck", "rings": neck},
        "ear_L": {
            "mat": "belt",
            "rings": [
                [1.585, 0.112, 0.014, 0.0, 0.04],
                [1.62, 0.116, 0.016, 0.0, 0.05],
                [1.655, 0.112, 0.014, 0.0, 0.04],
            ],
            "bevel": 0.006,
        },
        "ear_R": {
            "mat": "belt",
            "rings": [
                [1.585, -0.112, 0.014, 0.0, 0.04],
                [1.62, -0.116, 0.016, 0.0, 0.05],
                [1.655, -0.112, 0.014, 0.0, 0.04],
            ],
            "bevel": 0.006,
        },
        "torso": {"mat": "torso", "rings": torso},
        "pelvis": {"mat": "pelvis", "rings": pelvis},
        "belt": P["z_parts"]["belt"],
        "leg_upper": {"mat": "leg", "mirror": True, "rings": upper},
        "leg_lower": {"mat": "leg", "mirror": True, "rings": lower},
        "boot": {"mat": "boot", "mirror": True, "rings": boot, "bevel": 0.01},
    },
    "limb_parts": {},
    "render": R,
    "landmarks": P["landmarks"],
}


# per-side arm data read off the front mask: image-left (-x) is the character's right arm
def arm(sg, cE, cW, cH, tip):
    S = (0.205 * sg, 0.0, 1.335)
    E = (cE, -0.01, 1.115)
    W = (cW, -0.02, 0.935)
    H = (cH, -0.024, 0.85)
    T = (tip, -0.03, 0.735)
    return {
        "arm_upper": {
            "path": [S, ((S[0] + E[0]) / 2, -0.005, 1.23), E],
            "radii": [[0.082, 0.078], [0.08, 0.072], [0.077, 0.068]],
            "mat": "arm",
        },
        "arm_lower": {
            "path": [E, ((E[0] + W[0]) / 2, -0.015, 1.025), W],
            "radii": [[0.077, 0.068], [0.058, 0.055], [0.042, 0.042]],
            "mat": "arm",
        },
        "glove": {
            "path": [W, H],
            "radii": [[0.045, 0.034], [0.052, 0.03]],
            "mat": "glove",
            "bevel": 0.006,
        },
        "fingers": {
            "path": [H, ((H[0] + T[0]) / 2, -0.028, 0.79), T],
            "radii": [[0.05, 0.026], [0.046, 0.024], [0.03, 0.018]],
            "mat": "glove",
            "bevel": 0.005,
        },
        "thumb": {
            "path": [(H[0] - 0.03 * sg, -0.045, 0.9), (H[0] - 0.035 * sg, -0.05, 0.82)],
            "radii": [[0.016, 0.016], [0.012, 0.012]],
            "mat": "glove",
            "bevel": 0.003,
        },
    }


for sg, suf, cE, cW, cH, tip in (
    (1, "L", 0.331, 0.435, 0.458, 0.476),
    (-1, "R", -0.3375, -0.437, -0.462, -0.48),
):
    for k, v in arm(sg, cE, cW, cH, tip).items():
        P2["limb_parts"][f"{k}_{suf}"] = v
P2["limb_parts"]["mic_boom"] = {
    "path": [(-0.122, 0.0, 1.60), (-0.12, -0.06, 1.57), (-0.06, -0.125, 1.545)],
    "radii": [[0.008, 0.008], [0.007, 0.007], [0.012, 0.012]],
    "mat": "belt",
    "bevel": 0.003,
}
json.dump(P2, open(os.path.join(here, "crew_params_L2.json"), "w"), indent=1)
print("ok")
