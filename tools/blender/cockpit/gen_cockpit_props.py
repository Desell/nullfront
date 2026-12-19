# PROPS ONLY (separate reusable parts) placed at named anchors. Positions in params (blueprint-measured). Not approved by Michael yet (dash question open).


def B(pos, size, mat, region, rot=None, **k):
    o = {"type": "box", "pos": pos, "size": size, "mat": mat, "region": region}
    if rot:
        o["rot"] = rot
    o.update(
        {a: b for a, b in k.items() if a in ("bevel", "bevel_seg", "taper", "subsurf", "verts")}
    )
    return o


def C(a, b, r, mat, region, verts=14):
    return {"type": "cyl", "from": a, "to": b, "r": r, "mat": mat, "region": region, "verts": verts}


def SEG(p, q, th, dep, mat, region, bevel=0.02):
    """Box from p=(x,z) to q=(x,z) in the XZ plane at depth y given by caller via B pos; thickness th, depth dep."""
    import math

    dx, dz = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dz)
    ang = -math.degrees(math.atan2(dz, dx))
    return {
        "type": "box",
        "pos": [(p[0] + q[0]) / 2, 0.0, (p[1] + q[1]) / 2],
        "size": [L + th * 0.6, dep, th],
        "rot": [0, ang, 0],
        "mat": mat,
        "region": region,
        "bevel": bevel,
    }


def at_y(o, y):
    o["pos"] = [o["pos"][0], y, o["pos"][2]]
    return o


def seat_part():
    """FORM-REFINED crew seat: bevelled/tapered forms, softer silhouette (flat shaded). Stepped swivel base, rounded pan + bolsters, tapered reclined back, headrest on post, arm rests."""
    R = "seat"
    o = []
    o += [
        C([0, 0, 0.0], [0, 0, 0.07], 0.23, "dark", R, 18),
        C([0, 0, 0.07], [0, 0, 0.34], 0.11, "dark", R, 16),
        C([0, 0, 0.34], [0, 0, 0.39], 0.17, "dark", R, 18),
    ]
    o += [
        B([0, 0.0, 0.45], [0.56, 0.56, 0.11], "seat", R, bevel=0.045, bevel_seg=2),
        B([-0.25, 0.02, 0.52], [0.09, 0.5, 0.09], "seat", R, bevel=0.03, bevel_seg=2),
        B([0.25, 0.02, 0.52], [0.09, 0.5, 0.09], "seat", R, bevel=0.03, bevel_seg=2),
        B([0, 0.2, 0.5], [0.5, 0.14, 0.07], "seat", R, [8, 0, 0], bevel=0.03, bevel_seg=2),
    ]
    o += [
        B(
            [0, -0.27, 0.97],
            [0.5, 0.13, 0.78],
            "seat",
            R,
            [-9, 0, 0],
            bevel=0.05,
            bevel_seg=2,
            taper=[0.9, 1],
        ),
        B(
            [-0.27, -0.25, 0.93],
            [0.08, 0.18, 0.66],
            "seat",
            R,
            [-9, 0, 0],
            bevel=0.03,
            bevel_seg=2,
            taper=[0.9, 1],
        ),
        B(
            [0.27, -0.25, 0.93],
            [0.08, 0.18, 0.66],
            "seat",
            R,
            [-9, 0, 0],
            bevel=0.03,
            bevel_seg=2,
            taper=[0.9, 1],
        ),
    ]
    o += [
        C([0, -0.3, 1.36], [0, -0.31, 1.48], 0.035, "dark", R, 10),
        B(
            [0, -0.32, 1.58],
            [0.28, 0.1, 0.2],
            "seat",
            R,
            [-9, 0, 0],
            bevel=0.045,
            bevel_seg=3,
            taper=[0.9, 0.9],
        ),
    ]
    for sx in (-1, 1):
        o += [
            B([sx * 0.33, -0.02, 0.7], [0.07, 0.42, 0.055], "seat", R, bevel=0.02, bevel_seg=2),
            C([sx * 0.33, 0.1, 0.5], [sx * 0.33, 0.1, 0.68], 0.02, "dark", R, 10),
            C([sx * 0.3, -0.25, 0.62], [sx * 0.36, -0.25, 0.62], 0.06, "dark", R, 16),
        ]
    return o


def dash_station_part():
    """FORM-REFINED pilot/copilot station: chamfered cabinet, tapered hood, bevelled desk slope + screen bezel, button rows. Pilot at -y looking +y."""
    R = "dash"
    o = [
        B([0, 0, 0.475], [0.75, 0.6, 0.95], "dash", R, bevel=0.04),
        B([0, -0.17, 1.07], [0.75, 0.35, 0.06], "dash", R, [45, 0, 0], bevel=0.015),
        B([0, 0.12, 1.12], [0.75, 0.3, 0.34], "dash", R, bevel=0.04, taper=[0.92, 0.85]),
        B([0, 0.12, 1.3], [0.72, 0.27, 0.03], "dark", R, bevel=0.01),
        B([0, -0.305, 0.2], [0.7, 0.02, 0.3], "dark", R, bevel=0.008),
    ]  # kick panel / toe recess
    n = (0, -0.7071, 0.7071)
    d = (0, 0.7071, 0.7071)
    c = (0, -0.17 + n[1] * 0.034, 1.07 + n[2] * 0.034)

    def P(sx, sd):
        return [c[0] + sx, c[1] + d[1] * sd, c[2] + d[2] * sd]

    o.append(
        {
            "type": "quad",
            "pts": [P(-0.25, -0.12), P(0.25, -0.12), P(0.25, 0.12), P(-0.25, 0.12)],
            "mat": "screen",
            "region": R,
        }
    )
    for sd in (-0.14, 0.14):
        o.append(
            B(
                [0, c[1] + d[1] * sd, c[2] + d[2] * sd],
                [0.58, 0.04, 0.03],
                "dark",
                R,
                [45, 0, 0],
                bevel=0.008,
            )
        )
    for sx in (-1, 1):
        o.append(
            B([sx * 0.285, c[1], c[2]], [0.035, 0.36, 0.035], "dark", R, [45, 0, 0], bevel=0.008)
        )
    for i in range(5):
        for j in range(3):
            o.append(
                B(
                    [-0.28 + i * 0.14, -0.31, 0.55 + j * 0.11],
                    [0.09, 0.03, 0.07],
                    "screen" if (i * 3 + j) % 4 == 0 else "hazard",
                    R,
                    bevel=0.008,
                )
            )
    return o


def yoke_part():
    """FORM-REFINED v3 yoke: chunkier, faceted. Big tapered hub with bolt plate on the pilot side (-y), thick column, two U arms from 4 fat angled facets each, grips with red caps."""
    R = "dash"
    o = [
        C([0, -0.02, 0.7], [0, 0.08, 1.0], 0.065, "dark", R, 10),
        B([0, 0.1, 1.05], [0.36, 0.15, 0.32], "dash", R, bevel=0.04, taper=[0.8, 0.9]),
        B([0, 0.02, 1.05], [0.2, 0.025, 0.17], "dark", R, bevel=0.012),
    ]
    path = [(0.15, 0.98), (0.25, 0.93), (0.33, 1.03), (0.37, 1.2), (0.36, 1.32)]
    for sx in (-1, 1):
        pts = [(sx * x, z) for x, z in path]
        for a, b in zip(pts, pts[1:], strict=False):
            o.append(at_y(SEG(a, b, 0.105, 0.13, "dash", R, 0.03), 0.1))
        o += [
            B(
                [sx * 0.36, 0.1, 1.37],
                [0.13, 0.14, 0.12],
                "dark",
                R,
                bevel=0.035,
                taper=[0.85, 0.85],
            ),
            B([sx * 0.36, 0.03, 1.4], [0.05, 0.04, 0.04], "red", R, bevel=0.01),
        ]
    return o


def throttle_pedestal_part():
    """FORM-REFINED v3 throttle pedestal: tapered base + sloped deck; HAZARD HOUSING as a chunky arch (two tapered cheeks with striped faces + bridge), big angled lever with a fat knob; two throttle levers = block base, fat angled arm, tapered grip; side rails, button rows. Pilot side is -y."""
    R = "dash"
    o = [
        B([0, 0, 0.33], [0.56, 1.05, 0.66], "ped", R, bevel=0.04, taper=[0.92, 0.95]),
        B([0, 0.0, 0.69], [0.54, 1.0, 0.07], "dash", R, [-6, 0, 0], bevel=0.025),
    ]
    for sx in (-1, 1):
        o.append(
            B([sx * 0.14, 0.22, 0.86], [0.1, 0.42, 0.3], "dash", R, bevel=0.025, taper=[0.8, 0.8])
        )
        for k in range(4):
            o.append(
                B(
                    [sx * 0.14 + sx * 0.052, 0.22 - 0.15 + k * 0.1, 0.84],
                    [0.012, 0.05, 0.26],
                    "hazard" if k % 2 == 0 else "dark",
                    R,
                )
            )
    o += [
        B([0, 0.22, 1.03], [0.42, 0.44, 0.08], "dash", R, bevel=0.025, taper=[0.9, 0.9]),
        B([0, 0.22, 0.74], [0.2, 0.3, 0.04], "dark", R, bevel=0.01),
    ]
    o += [
        B([0, 0.2, 0.9], [0.09, 0.1, 0.34], "dark", R, [-22, 0, 0], bevel=0.025),
        B([0, 0.12, 1.1], [0.15, 0.15, 0.13], "dark", R, bevel=0.04, taper=[0.85, 0.85]),
        B([0, 0.075, 1.13], [0.06, 0.04, 0.05], "red", R, bevel=0.01),
    ]
    for sx in (-1, 1):
        o += [
            B([sx * 0.19, -0.22, 0.76], [0.14, 0.26, 0.1], "dark", R, bevel=0.025),
            B([sx * 0.19, -0.27, 0.9], [0.09, 0.09, 0.3], "dash", R, [-24, 0, 0], bevel=0.03),
            B(
                [sx * 0.19, -0.34, 1.06],
                [0.13, 0.15, 0.1],
                "dark",
                R,
                bevel=0.035,
                taper=[0.85, 0.85],
            ),
        ]
        o.append(B([sx * 0.3, 0, 0.77], [0.035, 0.95, 0.06], "dark", R, bevel=0.015))
        o += [
            B([sx * 0.3, 0.45, 0.74], [0.035, 0.04, 0.12], "dark", R),
            B([sx * 0.3, -0.45, 0.74], [0.035, 0.04, 0.12], "dark", R),
        ]
    for i in range(4):
        for j in range(2):
            o.append(
                B(
                    [-0.12 + i * 0.08, -0.43, 0.6 - j * 0.08],
                    [0.05, 0.02, 0.04],
                    "screen" if (i + j) % 3 == 0 else "hazard",
                    R,
                    bevel=0.006,
                )
            )
    return o


def side_console_part():
    """FORM-REFINED v3 side console: panelled cabinet + sloped strip with screen, knob row, toggle bank, keypad, lamp buttons; upper wall panel. Long axis y; the strip faces +x (port console; starboard is yawed 180)."""
    R = "dash"
    o = [
        B([0, 0, 0.42], [0.5, 1.9, 0.84], "dash", R, bevel=0.035, taper=[0.96, 1]),
        B([0.01, 0, 0.9], [0.48, 1.9, 0.1], "dash", R, [0, -14, 0], bevel=0.02),
    ]
    for k in range(5):
        o.append(B([0.255, -0.76 + k * 0.38, 0.42], [0.012, 0.012, 0.7], "dark", R))
    o.append(B([0.255, 0, 0.2], [0.012, 1.84, 0.012], "dark", R))
    o.append(
        {
            "type": "quad",
            "pts": [[0.1, -0.8, 0.95], [0.1, -0.3, 0.95], [0.2, -0.3, 0.9], [0.2, -0.8, 0.9]],
            "mat": "screen",
            "region": R,
        }
    )
    for i in range(5):
        o += [
            C([0.16, -0.2 + i * 0.1, 0.915], [0.16, -0.2 + i * 0.1, 0.95], 0.028, "dark", R, 8),
            B([0.16, -0.2 + i * 0.1, 0.965], [0.012, 0.02, 0.02], "hazard", R),
        ]
    for i in range(6):
        o += [
            B([0.22, 0.35 + i * 0.07, 0.9], [0.04, 0.04, 0.015], "dark", R),
            B([0.22, 0.35 + i * 0.07, 0.915], [0.014, 0.014, 0.04], "hazard", R),
        ]
    for i in range(3):
        for j in range(4):
            o.append(
                B(
                    [0.12 + i * 0.06, 0.7 + j * 0.06, 0.935 - i * 0.01],
                    [0.045, 0.045, 0.02],
                    "dark",
                    R,
                    bevel=0.006,
                )
            )
    for i in range(4):
        o.append(
            B(
                [0.12, -0.9 + i * 0.07, 0.935],
                [0.05, 0.05, 0.02],
                "screen" if i % 2 == 0 else "hazard",
                R,
                bevel=0.008,
            )
        )
    o += [
        B([-0.08, 0, 1.55], [0.1, 1.9, 0.5], "hull", "frame", bevel=0.025),
        B([-0.03, 0, 1.55], [0.02, 1.5, 0.28], "dark", "frame"),
    ]
    return o


def rear_cabinet_part():
    """Rear wall cabinet (blueprint side elevation: ~1.2 m storage block with a small monitor panel on top). Local +y is the front face (into the cockpit from the rear wall)."""
    R = "dash"
    o = [
        B([0, 0, 0.6], [0.9, 0.5, 1.2], "dash", R, bevel=0.04),
        B([0, 0.02, 1.26], [0.7, 0.4, 0.12], "dash", R, bevel=0.02, taper=[0.9, 0.9]),
    ]
    o += [
        {
            "type": "quad",
            "pts": [[-0.25, 0.2, 1.2], [0.25, 0.2, 1.2], [0.25, 0.22, 1.32], [-0.25, 0.22, 1.32]],
            "mat": "screen",
            "region": R,
        }
    ]
    for sx in (-1, 1):
        for z in (0.3, 0.8):
            o += [
                B([sx * 0.22, 0.255, z], [0.38, 0.012, 0.42], "dark", R),
                B([sx * 0.1, 0.265, z], [0.03, 0.03, 0.14], "hazard", R, bevel=0.008),
            ]
    return o


def ceiling_light_part():
    """Recessed ceiling light: housing + lens (blueprint side/rear elevations show two lamps on the flat roof)."""
    return [
        B([0, 0, -0.03], [0.34, 0.22, 0.06], "dark", "frame", bevel=0.015),
        B([0, 0, -0.07], [0.28, 0.16, 0.03], "lamp", "frame", bevel=0.008),
    ]


def build_props(p):
    L, Wd = p["L"], p["W"]
    # ---- PARTS (local frame: origin on floor, +y = toward nose) ----
    parts = {
        "crew_seat": [
            {
                "type": "cyl",
                "pos": [0, 0, 0.12],
                "size": [0.2, 0.2, 0.24],
                "mat": "dark",
                "region": "seat",
            },
            {
                "type": "box",
                "pos": [0, 0, 0.45],
                "size": [0.56, 0.56, 0.14],
                "mat": "seat",
                "region": "seat",
            },
            {
                "type": "box",
                "pos": [0, -0.27, 1.0],
                "size": [0.5, 0.13, 0.8],
                "rot": [-8, 0, 0],
                "mat": "seat",
                "region": "seat",
            },
            {
                "type": "box",
                "pos": [0, -0.3, 1.5],
                "size": [0.3, 0.1, 0.22],
                "mat": "seat",
                "region": "seat",
            },
            {
                "type": "box",
                "pos": [-0.31, 0, 0.65],
                "size": [0.07, 0.45, 0.07],
                "mat": "dark",
                "region": "seat",
            },
            {
                "type": "box",
                "pos": [0.31, 0, 0.65],
                "size": [0.07, 0.45, 0.07],
                "mat": "dark",
                "region": "seat",
            },
        ],
        "dash_station": [
            {
                "type": "box",
                "pos": [0, 0, 0.6],
                "size": [0.75, 0.6, 1.2],
                "mat": "dash",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [0, 0.0, 1.32],
                "size": [0.75, 0.64, 0.07],
                "rot": [-18, 0, 0],
                "mat": "dash",
                "region": "dash",
            },
            {
                "type": "quad",
                "pts": [
                    [-0.28, -0.2, 1.33],
                    [0.28, -0.2, 1.33],
                    [0.28, 0.15, 1.21],
                    [-0.28, 0.15, 1.21],
                ],
                "mat": "screen",
                "region": "dash",
            },
        ],
        "dash_centre": [
            {
                "type": "box",
                "pos": [0, 0, 0.45],
                "size": [0.64, 0.6, 0.9],
                "mat": "dash",
                "region": "dash",
            },
            {
                "type": "quad",
                "pts": [
                    [-0.24, -0.28, 0.95],
                    [0.24, -0.28, 0.95],
                    [0.24, 0.1, 0.85],
                    [-0.24, 0.1, 0.85],
                ],
                "mat": "screen",
                "region": "dash",
            },
        ],
        "yoke": [
            {
                "type": "cyl",
                "from": [0, 0, 0.75],
                "to": [0, 0.05, 1.0],
                "r": 0.035,
                "mat": "dark",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [0, 0.05, 1.02],
                "size": [0.22, 0.1, 0.12],
                "mat": "dash",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [-0.14, 0.05, 1.17],
                "size": [0.05, 0.06, 0.3],
                "mat": "dark",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [0.14, 0.05, 1.17],
                "size": [0.05, 0.06, 0.3],
                "mat": "dark",
                "region": "dash",
            },
        ],
        "throttle_pedestal": [
            {
                "type": "box",
                "pos": [0, 0, 0.35],
                "size": [0.52, 1.05, 0.7],
                "mat": "ped",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [0, 0.05, 0.76],
                "size": [0.5, 0.6, 0.07],
                "mat": "hazard",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [0, 0.05, 0.95],
                "size": [0.08, 0.08, 0.3],
                "rot": [-15, 0, 0],
                "mat": "dark",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [-0.14, 0.0, 0.9],
                "size": [0.06, 0.06, 0.22],
                "rot": [-15, 0, 0],
                "mat": "dark",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [0.14, 0.0, 0.9],
                "size": [0.06, 0.06, 0.22],
                "rot": [-15, 0, 0],
                "mat": "dark",
                "region": "dash",
            },
        ],
        "side_console": [
            {
                "type": "box",
                "pos": [0, 0, 0.45],
                "size": [0.5, 1.9, 0.9],
                "mat": "dash",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [0, 0, 1.12],
                "size": [0.52, 1.9, 0.06],
                "rot": [0, -12, 0],
                "mat": "dash",
                "region": "dash",
            },
            {
                "type": "box",
                "pos": [-0.08, 0, 1.55],
                "size": [0.1, 1.9, 0.45],
                "mat": "hull",
                "region": "frame",
            },
        ],
    }
    parts["crew_seat"] = seat_part()
    parts["dash_station"] = dash_station_part()
    parts["yoke"] = yoke_part()
    parts["throttle_pedestal"] = throttle_pedestal_part()
    parts["side_console"] = side_console_part()
    parts["rear_cabinet"] = rear_cabinet_part()
    parts["ceiling_light"] = ceiling_light_part()
    sy, dy, py = L - p["seat_from_nose"], L - p["dash_from_nose"], L - p["ped_from_nose"]
    sx = p["seat_x"]
    inst = [
        {"name": "seat_pilot", "part": "crew_seat", "anchor": [-sx, sy, 0]},
        {"name": "seat_copilot", "part": "crew_seat", "anchor": [sx, sy, 0]},
        {"name": "dash_pilot", "part": "dash_station", "anchor": [-sx, dy, 0]},
        {"name": "dash_copilot", "part": "dash_station", "anchor": [sx, dy, 0]},
        {"name": "dash_centre", "part": "dash_centre", "anchor": [0, dy, 0]},
        {"name": "yoke_pilot", "part": "yoke", "anchor": [-sx, dy - 0.45, 0]},
        {"name": "yoke_copilot", "part": "yoke", "anchor": [sx, dy - 0.45, 0]},
        {"name": "pedestal", "part": "throttle_pedestal", "anchor": [0, py, 0]},
        {"name": "side_port", "part": "side_console", "anchor": [-(Wd / 2 - 0.3), 1.15, 0]},
        {
            "name": "side_stbd",
            "part": "side_console",
            "anchor": [(Wd / 2 - 0.3), 1.15, 0],
            "yaw": 180,
        },
        {"name": "cabinet_port", "part": "rear_cabinet", "anchor": [-1.45, 0.3, 0]},
        {"name": "cabinet_stbd", "part": "rear_cabinet", "anchor": [1.45, 0.3, 0]},
        {"name": "light_port", "part": "ceiling_light", "anchor": [-0.7, 1.0, 2.8]},
        {"name": "light_stbd", "part": "ceiling_light", "anchor": [0.7, 1.0, 2.8]},
    ]
    return parts, inst
