# STRUCTURE ONLY. Locked approved shape + optional additive nose extras from the blueprint. Props live in gen_cockpit_props.py.


def build_shell(p, extras=None):
    L, Wd, Ht = p["L"], p["W"], p["H"]
    ex = extras or {}

    def sect(y, override=True):
        t = max(0, (y - p["taper_y"]) / (L - p["taper_y"]))
        hw = (Wd / 2) * (1 - t * (1 - p["nose_w"] / Wd))
        top = (
            Ht
            if y <= p["roof_y"]
            else Ht - (Ht - p["nose_top"]) * (y - p["roof_y"]) / (L - p["roof_y"])
        )
        bot = p["nose_bot"] * t
        if override and abs(y - L) < 1e-9:
            if "nose_corner" in ex:
                hw = ex["nose_corner"]["nose_w"] / 2
            if "nose_bottom" in ex:
                bot = ex["nose_bottom"]["z"]
        k = hw / (Wd / 2)
        zs = [bot, bot + (p["shoulder_lo"] - bot), top - p["shoulder_hi_drop"] * (top / Ht), top]
        hws = [p["bot_hw"] * k, hw, hw, p["top_hw"] * k]
        return [(-hws[i], zs[i]) for i in range(4)] + [(hws[i], zs[i]) for i in reversed(range(4))]

    ys = [0, p["roof_y"], p["taper_y"], (p["taper_y"] + L) / 2, L]
    extra_y = sorted(
        {L - ex[k]["len"] for k in ("nose_corner", "nose_bottom") if k in ex}, reverse=False
    )
    ys = sorted(set(ys + extra_y))
    S = [sect(y) for y in ys]
    # in-between extra stations keep the ORIGINAL (unmodified) shape at that y so only the last segment changes
    objs = [
        {
            "type": "box",
            "pos": [0, L / 2, -0.05],
            "size": [Wd, L, 0.1],
            "mat": "floor",
            "region": "dash",
            "tags": ["floor"],
        }
    ]
    for si in range(len(ys) - 1):
        A, B = S[si], S[si + 1]
        ya, yb = ys[si], ys[si + 1]
        for e in range(7):
            a0, a1 = A[e], A[(e + 1) % 8]
            b0, b1 = B[e], B[(e + 1) % 8]
            g = (e in (2, 3, 4)) or (e in (1, 5) and p["side_glass"])
            if (
                ex.get("lower_nose_hull")
                and e in (1, 5)
                and yb > L - ex["lower_nose_hull"]["len"] - 1e-9
            ):
                g = False
            objs.append(
                {
                    "type": "quad",
                    "pts": [
                        [a0[0], ya, a0[1]],
                        [a1[0], ya, a1[1]],
                        [b1[0], yb, b1[1]],
                        [b0[0], yb, b0[1]],
                    ],
                    "mat": "glass" if g else "hull",
                    "region": "glass" if g else "frame",
                    "tags": ["canopy"]
                    + (["roof"] if e in (2, 3, 4) else [])
                    + (["portwall"] if e in (0, 1, 2) else []),
                }
            )
    nf_hull = ex.get("nose_face_hull", False)
    objs.append(
        {
            "type": "quad",
            "pts": [[x, L, z] for x, z in S[-1]],
            "mat": "hull" if nf_hull else "glass",
            "region": "frame" if nf_hull else "glass",
            "tags": ["canopy", "nose_face"],
        }
    )
    for k in range(8):
        for si in range(len(ys) - 1):
            a, b = S[si][k], S[si + 1][k]
            objs.append(
                {
                    "type": "cyl",
                    "from": [a[0], ys[si], a[1]],
                    "to": [b[0], ys[si + 1], b[1]],
                    "r": p["rib_r"],
                    "mat": "frame",
                    "region": "frame",
                    "tags": ["canopy"],
                }
            )
    for si, y in enumerate(ys):
        for k in range(8):
            a, b = S[si][k], S[si][(k + 1) % 8]
            objs.append(
                {
                    "type": "cyl",
                    "from": [a[0], y, a[1]],
                    "to": [b[0], y, b[1]],
                    "r": p["rib_r"],
                    "mat": "frame",
                    "region": "frame",
                    "tags": ["canopy"],
                }
            )
    objs.append(
        {
            "type": "box",
            "pos": [0, -0.1, Ht / 2],
            "size": [Wd, 0.2, Ht],
            "mat": "hull",
            "region": "frame",
            "tags": ["rear"],
        }
    )
    return objs
