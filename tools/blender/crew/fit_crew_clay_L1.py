"""Fit the hand-built clay-reference male (crew_male_base_clay_L1) against the normalised clay views.
Torso, pelvis, neck, legs and arms are fitted from the front/side figure masks (ref37_mask_*.png, 300 px/m, ground row 600);
head features and hands are placed from the close-ups 42/43/44 (scale noted in the params). Writes crew_params_clay_L1.json.
python3 fit_crew_clay_L1.py"""

import json
import math
import os

import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.join(here, "../../../docs/art/crew")
FR = json.load(open(os.path.join(here, "crew_params_clay_frame.json")))
R = FR["render"]
PPM, GY, CX = R["px_per_m"], R["ground_y"], R["view_cx"]["front"]
M = {
    v: np.asarray(Image.open(os.path.join(DOC, f"ref37_mask_{v}.png"))) > 0
    for v in ("front", "side", "back")
}


def runs(v, z):
    y = int(round(GY - z * PPM))
    xs = np.nonzero(M[v][y])[0]
    out = []
    if len(xs):
        a = p = xs[0]
        for x in xs[1:]:
            if x != p + 1:
                out.append((a, p))
                a = x
            p = x
        out.append((a, p))
    return [((a - CX) / PPM, (b + 1 - CX) / PPM) for a, b in out]


def central(z):
    for a, b in runs("front", z):
        if a <= 0 <= b:
            return a, b
    return None


def leg(z):
    r = [q for q in runs("front", z) if (q[0] + q[1]) / 2 > 0.02]
    return r[0] if r else None


def side(z):
    r = runs("side", z)
    a, b = r[0][0], r[-1][1]
    return round(-(a + b) / 2, 4), round((b - a) / 2, 4)  # blender cy (+y = back), half depth


def zrow(z, cx, hw, depth=None):
    cy, hd = side(z) if depth is None else depth
    return [round(z, 3), round(cx, 4), round(hw, 4), cy, hd]


def build():
    comps = {"body": [], "head": [], "hand_L": [], "hand_R": [], "foot_L": [], "foot_R": []}
    # ---- torso: z 1.0..1.22 from the central run, shoulders/neck base hand-set against the mask outline
    rows = []
    for z in (1.0, 1.06, 1.12, 1.18, 1.24):
        a, b = central(z)
        rows.append(zrow(z, (a + b) / 2, (b - a) / 2))
    for z, hw in (
        (1.30, 0.25),
        (1.36, 0.268),
        (1.41, 0.255),
        (1.45, 0.2),
        (1.485, 0.125),
        (1.52, 0.085),
    ):
        rows.append(zrow(z, 0, hw))
    comps["body"].append(
        {
            "kind": "z",
            "rows": rows,
            "sides": 14,
            "exp": 2.4,
            "bevel": 0.01,
            "stagger": True,
            "step": 0.06,
            "name": "torso",
        }
    )
    # ---- pelvis
    rows = []
    for z, f in (
        (0.72, 0.6),
        (0.77, 0.85),
        (0.82, 1.0),
        (0.88, 1.0),
        (0.94, 1.0),
        (1.0, 1.0),
        (1.04, 1.0),
    ):
        c = central(z)
        rows.append(zrow(z, 0, f * (min((c[1] - c[0]) / 2, 0.21) if c else 0.2)))
    comps["body"].append(
        {
            "kind": "z",
            "rows": rows,
            "sides": 14,
            "exp": 2.4,
            "bevel": 0.01,
            "stagger": True,
            "step": 0.06,
            "name": "pelvis",
        }
    )
    # ---- neck
    comps["body"].append(
        {
            "kind": "z",
            "rows": [
                zrow(1.45, 0, 0.075, (0.02, 0.085)),
                zrow(1.50, 0, 0.07, (0.03, 0.08)),
                zrow(1.58, 0, 0.066, (0.025, 0.074)),
                zrow(1.62, 0, 0.062, (0.02, 0.07)),
            ],
            "sides": 12,
            "exp": 2.2,
            "bevel": 0.0,
            "stagger": True,
            "name": "neck",
        }
    )
    # ---- legs (+x leg fitted from the front/side masks, mirrored for -x)
    rows = []
    for z in (0.90, 0.84):
        rows.append(zrow(z, 0.105, 0.097))
    for z in list(np.arange(0.78, 0.099, -0.06)) + [0.085]:
        r = leg(z)
        if r:
            rows.append(zrow(float(z), (r[0] + r[1]) / 2, (r[1] - r[0]) / 2))
    rows.sort(key=lambda r: r[0])
    for suf, mir in (("L", False), ("R", True)):
        comps["body"].append(
            {
                "kind": "z",
                "rows": rows,
                "mirror": mir,
                "sides": 10,
                "exp": 2.1,
                "bevel": 0.006,
                "stagger": True,
                "step": 0.07,
                "name": f"leg_{suf}",
            }
        )
    # ---- arms: path from the front-mask arm runs, radii from the horizontal widths (x cos of the arm tilt)
    S, E, W = (0.19, 0.0, 1.36), (0.355, -0.02, 1.11), (0.44, -0.045, 0.95)
    for suf, sg in (("L", 1), ("R", -1)):
        mir = lambda p, sg=sg: [p[0] * sg, p[1], p[2]]  # noqa: E731
        up = [mir(S), mir(((S[0] + E[0]) / 2, -0.008, 1.235)), mir(E)]
        lo = [mir(E), mir(((E[0] + W[0]) / 2, -0.032, 1.03)), mir(W)]
        comps["body"].append(
            {
                "kind": "limb",
                "path": up,
                "radii": [[0.066, 0.06], [0.056, 0.05], [0.05, 0.045]],
                "sides": 8,
                "bevel": 0.0,
                "stagger": True,
                "step": 0.07,
                "name": f"arm_upper_{suf}",
            }
        )
        comps["body"].append(
            {
                "kind": "limb",
                "path": lo,
                "radii": [[0.05, 0.045], [0.04, 0.038], [0.03, 0.028]],
                "sides": 8,
                "bevel": 0.0,
                "stagger": True,
                "step": 0.07,
                "name": f"arm_lower_{suf}",
            }
        )
    # ---- feet (axis y: [y, cx, cz, half width, half height]; heel at +y, toes at -y; toe-out about 10 degrees)
    feet = [
        [0.125, 0.135, 0.042, 0.034, 0.042],
        [0.085, 0.14, 0.058, 0.042, 0.056],
        [0.03, 0.15, 0.05, 0.05, 0.05],
        [-0.03, 0.162, 0.035, 0.058, 0.035],
        [-0.085, 0.176, 0.022, 0.056, 0.022],
        [-0.12, 0.185, 0.014, 0.04, 0.014],
    ]
    for suf, sg in (("L", 1), ("R", -1)):
        comps[f"foot_{suf}"].append(
            {
                "kind": "axis",
                "axis": "y",
                "rows": [[r[0], r[1] * sg, r[2], r[3], r[4]] for r in feet],
                "sides": 10,
                "exp": 2.2,
                "bevel": 0.004,
                "cap_top": True,
                "name": "foot",
            }
        )
    # ---- head: one polar height-field loft (skull, jaw, brow, eye sockets, nose, lips, chin, cheekbones) + ears.
    # Close-up planes: 42/43 at 3182 px/m, crown 1.80, chin ~1.585, eyes ~1.69, nose tip ~1.655, mouth ~1.63.
    rows = [
        [1.555, 0.0, 0.028, -0.05, 0.036],
        [1.575, 0.0, 0.046, -0.036, 0.06],
        [1.595, 0.0, 0.06, -0.02, 0.078],
        [1.62, 0.0, 0.07, -0.008, 0.09],
        [1.66, 0.0, 0.079, 0.006, 0.098],
        [1.70, 0.0, 0.082, 0.008, 0.102],
        [1.74, 0.0, 0.08, 0.008, 0.098],
        [1.775, 0.0, 0.06, 0.006, 0.08],
        [1.80, 0.0, 0.004, 0.004, 0.01],
    ]
    zs = [1.555 + 0.011 * i for i in range(0, 17)] + [1.74, 1.762, 1.78, 1.793, 1.80]
    zs = sorted(set(round(z, 4) for z in zs))
    bumps = []

    def sym(z, phi, sz, sphi, a):
        bumps.extend([[z, phi, sz, sphi, a], [z, -phi, sz, sphi, a]])

    sym(
        1.708, 0, 0.0085, 34, 0.0
    )  # placeholder keeps the list shape; the brow ridge is added below as two bumps
    bumps.clear()
    bumps += [
        [1.708, 18, 0.008, 26, 0.010],
        [1.708, -18, 0.008, 26, 0.010],
        [1.708, 0, 0.008, 18, 0.008],
    ]  # brow ridge
    sym(1.690, 21, 0.012, 12, -0.007)  # eye sockets
    bumps += [[1.690, 0, 0.012, 7, 0.006], [1.676, 0, 0.024, 8, 0.009]]  # nose bridge
    bumps += [[1.655, 0, 0.012, 8, 0.02]]  # nose tip
    sym(1.649, 12, 0.008, 6, 0.008)  # nostril wings
    bumps += [
        [1.636, 0, 0.006, 15, 0.009],
        [1.619, 0, 0.0065, 15, 0.007],
        [1.604, 0, 0.007, 14, -0.006],
        [1.584, 0, 0.011, 16, 0.013],
    ]  # lips, chin
    sym(1.668, 44, 0.012, 15, 0.009)  # cheekbones
    sym(1.60, 62, 0.012, 14, 0.004)  # jaw angle
    sym(1.70, 78, 0.012, 14, -0.004)  # temples
    comps["head"].append(
        {
            "kind": "hf",
            "rows": rows,
            "zs": zs,
            "bumps": bumps,
            "sides": 24,
            "exp": 2.3,
            "name": "head_shell",
        }
    )
    for sg in (1, -1):
        comps["head"].append(
            {
                "kind": "axis",
                "axis": "x",
                "rows": [
                    [0.074 * sg, 0.004, 1.676, 0.02, 0.026],
                    [0.086 * sg, 0.0, 1.678, 0.022, 0.03],
                    [0.099 * sg, -0.003, 1.682, 0.008, 0.016],
                ],
                "sides": 8,
                "exp": 2.0,
                "bevel": 0.0,
                "name": "ear",
            }
        )
    # ---- hands (local frame: z toward the fingertips, x toward the thumb side, y = palm normal, palms forward)
    d = np.array(W) - np.array(E)
    zl = d / np.linalg.norm(d)
    yn = np.array([0.0, -1.0, 0.0])
    yn = yn - yn.dot(zl) * zl
    yn /= np.linalg.norm(yn)
    xl = np.array([1.0, 0.0, 0.0])
    xl = xl - xl.dot(zl) * zl - xl.dot(yn) * yn
    xl /= np.linalg.norm(xl)
    wrist = np.array(W)

    def P(x, y, z):
        return (wrist + xl * x + yn * y + zl * z).tolist()

    def finger(bx, theta_deg, segs, rad, curl_deg=8.0, z0=0.088):
        pts = [P(bx, 0.0, z0)]
        th = math.radians(theta_deg)
        x, y, z = bx, 0.0, z0
        c = 0.0
        for k, ln in enumerate(segs):
            c += math.radians(curl_deg * (k + 1) / 2)
            dxz = ln * math.cos(c)
            x += dxz * math.sin(th)
            z += dxz * math.cos(th)
            y += ln * math.sin(c)
            pts.append(P(x, y, z))
        return pts, rad

    hand = []
    hand.append(
        (
            "palm",
            [P(0.0, 0.0, 0.0), P(0.004, 0.0, 0.04), P(0.003, 0.0, 0.088)],
            [[0.028, 0.018], [0.04, 0.02], [0.044, 0.016]],
            10,
        )
    )
    hand.append(
        (
            "thenar",
            [P(0.018, 0.004, 0.006), P(0.03, 0.006, 0.036)],
            [[0.02, 0.018], [0.016, 0.014]],
            8,
        )
    )
    fingers = {
        "index": (0.033, 10, [0.03, 0.019, 0.017]),
        "middle": (0.011, 2, [0.034, 0.022, 0.019]),
        "ring": (-0.011, -8, [0.031, 0.02, 0.018]),
        "pinky": (-0.032, -20, [0.024, 0.016, 0.015]),
    }
    for name, (bx, th, segs) in fingers.items():
        pts, rad = finger(
            bx, th, segs, [[0.0105, 0.0098], [0.0095, 0.009], [0.0085, 0.008], [0.0068, 0.0062]]
        )
        hand.append((name, pts, rad, 8))
    th = math.radians(46)
    tp, x, y, z, c = [P(0.03, 0.006, 0.034)], 0.03, 0.006, 0.034, 0.0
    for ln in (0.036, 0.03, 0.025):
        c += math.radians(9)
        x += ln * math.cos(c) * math.sin(th)
        z += ln * math.cos(c) * math.cos(th)
        y += ln * math.sin(c)
        tp.append(P(x, y, z))
    hand.append(
        ("thumb", tp, [[0.0145, 0.0135], [0.0125, 0.012], [0.0105, 0.0095], [0.0078, 0.0072]], 8)
    )
    for suf, sg in (("L", 1), ("R", -1)):
        for name, pts, rad, sides in hand:
            comps[f"hand_{suf}"].append(
                {
                    "kind": "limb",
                    "path": [[p[0] * sg, p[1], p[2]] for p in pts],
                    "radii": rad,
                    "sides": sides,
                    "bevel": 0.0,
                    "name": name,
                }
            )
    return comps


def main():
    comps = build()
    P = {
        "name": "crew_male_base_clay_L1",
        "exponent": 2.3,
        "max_step": 0.055,
        "material": "metal_grey",
        "palette": "assets/materials/palette/palette.json",
        "planes": {
            "dir": "../../../docs/art/crew",
            "prefix": "ref37",
            "w": R["w"],
            "h": R["h"],
            "z0": round((GY - R["h"]) / PPM, 4),
            "alpha": 0.45,
        },
        "components": comps,
        "required_parts": ["body", "head", "hand_L", "hand_R", "foot_L", "foot_R"],
        "render": R,
        "landmarks": {"crown": 1.80},
        "flip_side": False,
        "closeups": {
            "head_front": {"image": "ref42_head_front_plane.png", "ppm": 3182.0, "crown_row": 70},
            "head_side": {"image": "ref43_head_side_plane.png", "ppm": 3182.0, "crown_row": 70},
            "hand_palm": {"image": "ref44_hand_palm_plane.png", "ppm": 4133.0},
        },
    }
    json.dump(P, open(os.path.join(here, "crew_params_clay_L1.json"), "w"), indent=1)
    print("ok", {k: len(v) for k, v in comps.items()})


if __name__ == "__main__":
    main()
