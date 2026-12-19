"""EVA suit params: a male template read off the sheet-24 masks (see crew_ref24_*_measurements.json), scaled for the
female by the height ratio and width ratio, then eyeballed against the sheet (silhouette IoU report).
python3 fit_crew_eva_L1.py  -> crew_params_eva_male.json, crew_params_eva_female.json"""

import json
import os

here = os.path.dirname(os.path.abspath(__file__))


def mirror_pt(p):
    return [-p[0], p[1], p[2]]


def T(sex, kz, kw, dx=0.0):
    def sz(z):
        return round(z * kz, 4)

    def sw(v):
        return round(v * kw, 4)

    def zrow(r):
        return [sz(r[0]), sw(r[1]), sw(r[2]), sw(r[3]), sw(r[4])]

    zp = {
        "helmet": {
            "mat": "shell",
            "sides": 10,
            "bevel": 0,
            "cap_top": True,
            "rings": [
                [1.47, 0, 0.115, -0.01, 0.11],
                [1.52, 0, 0.15, -0.012, 0.14],
                [1.60, 0, 0.168, -0.016, 0.16],
                [1.68, 0, 0.16, -0.016, 0.15],
                [1.75, 0, 0.12, -0.015, 0.12],
                [1.785, 0, 0.055, -0.015, 0.06],
            ],
        },
        "neck_ring": {
            "mat": "dark",
            "bevel": 0,
            "rings": [[1.425, 0, 0.125, 0, 0.12], [1.50, 0, 0.125, 0, 0.12]],
        },
        "torso": {
            "mat": "hull",
            "rings": [
                [0.93, 0, 0.205, 0, 0.17],
                [1.04, 0, 0.19, 0, 0.17],
                [1.15, 0, 0.19, 0, 0.17],
                [1.25, 0, 0.205, 0, 0.175],
                [1.33, 0, 0.22, -0.01, 0.17],
                [1.40, 0, 0.21, 0, 0.15],
                [1.45, 0, 0.15, 0, 0.12],
            ],
        },
        "pelvis": {
            "mat": "hull",
            "rings": [
                [0.66, 0, 0.225, 0, 0.14],
                [0.78, 0, 0.23, 0, 0.15],
                [0.9, 0, 0.215, 0, 0.16],
                [0.96, 0, 0.205, 0, 0.165],
            ],
        },
        "belt": {
            "mat": "dark",
            "bevel": 0.006,
            "rings": [[0.925, 0, 0.215, 0, 0.18], [1.0, 0, 0.215, 0, 0.18]],
        },
        "leg_upper": {
            "mat": "hull",
            "mirror": True,
            "rings": [
                [0.78, 0.13, 0.105, 0, 0.125],
                [0.62, 0.134, 0.107, 0, 0.12],
                [0.50, 0.134, 0.092, 0, 0.11],
            ],
        },
        "leg_lower": {
            "mat": "hull",
            "mirror": True,
            "rings": [
                [0.50, 0.134, 0.092, 0, 0.11],
                [0.39, 0.148, 0.088, 0.015, 0.10],
                [0.30, 0.152, 0.085, 0.045, 0.098],
            ],
        },
        "boot": {
            "mat": "hull",
            "mirror": True,
            "bevel": 0.008,
            "rings": [
                [0.30, 0.152, 0.085, 0.047, 0.098],
                [0.20, 0.157, 0.07, 0.065, 0.088],
                [0.12, 0.16, 0.068, 0.05, 0.088],
                [0.07, 0.175, 0.083, 0.004, 0.145],
                [0.0, 0.178, 0.088, 0, 0.148],
            ],
        },
    }
    zparts = {k: dict(v, rings=[zrow(r) for r in v["rings"]]) for k, v in zp.items()}

    def limb(path, radii, mat, **kw_):
        return dict(
            {
                "mat": mat,
                "path": [[sw(p[0]), sw(p[1]), sz(p[2])] for p in path],
                "radii": [[sw(a), sw(b)] for a, b in radii],
            },
            **kw_,
        )

    arms = {
        "arm_upper": (
            [[0.215, -0.005, 1.335], [0.262, -0.01, 1.20], [0.30, -0.015, 1.075]],
            [[0.085, 0.085], [0.082, 0.082], [0.078, 0.078]],
            "hull",
        ),
        "arm_lower": (
            [[0.30, -0.015, 1.075], [0.33, -0.015, 0.94], [0.355, -0.018, 0.80]],
            [[0.078, 0.078], [0.066, 0.066], [0.052, 0.052]],
            "hull",
        ),
        "glove": (
            [[0.355, -0.018, 0.80], [0.365, -0.02, 0.745]],
            [[0.055, 0.04], [0.05, 0.035]],
            "dark",
        ),
        "fingers": (
            [[0.365, -0.02, 0.745], [0.368, -0.03, 0.70], [0.37, -0.035, 0.655]],
            [[0.05, 0.03], [0.042, 0.026], [0.03, 0.02]],
            "dark",
        ),
        "thumb": (
            [[0.335, -0.05, 0.77], [0.33, -0.065, 0.72]],
            [[0.016, 0.016], [0.012, 0.012]],
            "dark",
        ),
    }
    lp = {}
    for k, (path, radii, mat) in arms.items():
        for suf, mir in (("_L", False), ("_R", True)):
            pth = [
                mirror_pt([p[0] - dx * (p[0] > 0.25), p[1], p[2]])
                if mir
                else [p[0] - dx * (p[0] > 0.25), p[1], p[2]]
                for p in path
            ]
            lp[k + suf] = limb(
                pth,
                radii,
                mat,
                sides=8 if k in ("arm_upper", "arm_lower", "glove") else 6,
                bevel=0.006 if k in ("glove", "fingers") else 0.008,
            )
    lp["thumb_L"]["sides"] = lp["thumb_R"]["sides"] = 5
    lp["thumb_L"]["bevel"] = lp["thumb_R"]["bevel"] = 0
    for suf, mir in (("_L", False), ("_R", True)):
        pth = [[0.09, -0.172, 1.42], [0.075, -0.185, 1.2], [0.06, -0.185, 1.0]]
        pth = [mirror_pt(p) if mir else p for p in pth]
        lp["harness_strap" + suf] = limb(
            pth, [[0.022, 0.012], [0.02, 0.012], [0.02, 0.012]], "dark", sides=4, bevel=0
        )
        a = [[0.165 * (-1 if mir else 1), -0.01, 1.68], [0.172 * (-1 if mir else 1), -0.01, 1.765]]
        lp["antenna" + suf] = {
            "mat": "dark",
            "path": [[sw(p[0]), sw(p[1]), sz(p[2])] for p in a],
            "radii": [[sw(0.012), sw(0.012)]] * 2,
            "sides": 4,
            "bevel": 0,
        }
    boxes = {
        "chest_panel": {
            "mat": "shell",
            "center": [0, sw(-0.175), sz(1.26)],
            "size": [sw(0.17), sw(0.048), sz(0.12)],
        },
        "backpack_eva_frame": {
            "mat": "pack",
            "center": [0, sw(0.235), sz(1.31)],
            "size": [sw(0.30), sw(0.15), sz(0.38)],
        },
    }
    ax = {
        "visor": {
            "mat": "visor",
            "axis": "y",
            "sides": 10,
            "bevel": 0,
            "cap_top": True,
            "rings": [
                [sw(-0.09), 0, sz(1.63), sw(0.15), sw(0.12)],
                [sw(-0.13), 0, sz(1.63), sw(0.14), sw(0.115)],
                [sw(-0.16), 0, sz(1.63), sw(0.105), sw(0.085)],
                [sw(-0.172), 0, sz(1.63), sw(0.06), sw(0.05)],
            ],
        },
        "backpack_eva_tank": {
            "mat": "pack",
            "axis": "z",
            "mirror": True,
            "pack": True,
            "sides": 8,
            "bevel": 0,
            "rings": [
                [sz(1.15), sw(0.085), sw(0.27), sw(0.045), sw(0.045)],
                [sz(1.45), sw(0.085), sw(0.27), sw(0.045), sw(0.045)],
            ],
        },
        "backpack_eva_nozzle": {
            "mat": "dark",
            "axis": "z",
            "mirror": True,
            "pack": True,
            "sides": 8,
            "bevel": 0,
            "rings": [
                [sz(1.03), sw(0.075), sw(0.25), sw(0.028), sw(0.028)],
                [sz(1.12), sw(0.075), sw(0.25), sw(0.045), sw(0.045)],
            ],
        },
    }

    def inst_rows(rows):
        return [[sz(r[0]), sw(r[1]), sw(r[2]), sw(r[3]), sw(r[4])] for r in rows]

    def both(n, x, y, z):
        return {n + "_L": [sw(x), sw(y), sz(z)], n + "_R": [sw(-x), sw(y), sz(z)]}

    inst = {
        "shoulder_pad": {
            "mat": "shell",
            "rings": inst_rows(
                [[-0.04, 0, 0.07, 0, 0.08], [0, 0, 0.098, 0, 0.105], [0.045, 0, 0.078, 0, 0.085]]
            ),
            "at": both("shoulder_pad", 0.195 - dx, 0, 1.37),
        },
        "elbow_pad": {
            "mat": "dark",
            "rings": inst_rows(
                [[-0.05, 0, 0.06, 0, 0.065], [0, 0, 0.075, 0, 0.08], [0.05, 0, 0.065, 0, 0.07]]
            ),
            "at": both("elbow_pad", 0.29 - dx, -0.035, 1.06),
        },
        "knee_pad": {
            "mat": "dark",
            "rings": inst_rows(
                [[-0.065, 0, 0.065, 0, 0.03], [0, 0, 0.08, 0, 0.035], [0.065, 0, 0.065, 0, 0.03]]
            ),
            "at": both("knee_pad", 0.136, -0.125, 0.50),
        },
        "pouch": {
            "mat": "strap",
            "size": [sw(0.09), sw(0.06), sz(0.10)],
            "at": both("pouch", 0.17, -0.19, 0.965),
        },
        "thigh_pouch": {
            "mat": "shell",
            "size": [sw(0.06), sw(0.13), sz(0.15)],
            "at": both("thigh_pouch", 0.2, -0.03, 0.80),
        },
    }
    req = sorted(
        set(
            list(zparts)
            + [k for k in lp]
            + list(boxes)
            + [k + s for k in ("visor",) for s in ("",)]
            + [
                "backpack_eva_tank_L",
                "backpack_eva_tank_R",
                "backpack_eva_nozzle_L",
                "backpack_eva_nozzle_R",
                "backpack_eva",
            ]
            + [o for v in inst.values() for o in v["at"]]
            + [k + s for k in ("leg_upper", "leg_lower", "boot") for s in ("_L", "_R")]
        )
        - set(["leg_upper", "leg_lower", "boot"])
    )
    return {
        "name": f"crew_{sex}_eva_L1",
        "sides": 8,
        "max_step": 0.2,
        "bevel": 0.008,
        "exponent": 2.6,
        "palette": "assets/materials/palette/palette.json",
        "materials": {
            "hull": "amber",
            "shell": "star_white",
            "dark": "gunmetal",
            "visor": "amber_glow",
            "strap": "olive_khaki",
            "pack": "metal_grey",
        },
        "pack_parent": "backpack_eva",
        "z_parts": zparts,
        "limb_parts": lp,
        "boxes": boxes,
        "axis_lofts": ax,
        "instanced": inst,
        "required_parts": req,
    }


for sex, kz, kw, h in (("male", 1.0, 1.0, 1.80), ("female", 0.944, 0.935, 1.70)):
    base = json.load(open(os.path.join(here, f"crew_params_eva_{sex}_base.json")))
    P = T(sex, kz, kw, 0.012 if sex == "female" else 0.0)
    R = base["render"]
    P["planes"] = {
        "dir": "../../../docs/art/crew",
        "prefix": f"ref24{sex[0]}",
        "w": 270,
        "h": 520,
        "z0": round((R["ground_y"] - 690) / R["px_per_m"], 4),
        "alpha": 0.45,
    }
    R2 = dict(R)
    R2["w"] = 1344
    P["render"] = R2
    P["landmarks"] = {
        "crown": h,
        "shoulders": 1.40 * kz,
        "elbows": 1.07 * kz,
        "belt": 0.96 * kz,
        "knees": 0.50 * kz,
    }
    P["crop"] = {"hw": 135, "y0": 170, "y1": 690}
    if sex == "female":
        P["flip_side"] = (
            True  # sheet 24 female side view faces left; mask, plane and sheet are mirrored to the shared +x-forward convention
        )
    json.dump(P, open(os.path.join(here, f"crew_params_eva_{sex}.json"), "w"), indent=1)
print("ok")
