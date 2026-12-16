"""The bridge shell's trim (docs/art/BRIDGE_ROOM_BRIEF.md rows 1, 16 to 22): what turns the
plain wall slabs into a room: baseboard, wall ribs and rails, window frames with cut
corners and struts, overhead lockers, pipe runs, ceiling ribs, cable tray, duct, strip
lights, a framed door, the sign plate and floor plates. Everything is built as connected
parts on the baseboard (the root part), in ship space. Collision stays in code
(ship_greybox.gd / ship_layout.tres): nothing here is solid except what the walls
already are; the lockers and pipes are above head height.

Parts are named, so tests and later looks can find them by name (see PARTS).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bridge_kit as bk  # noqa: E402
import bridge_layout as bl  # noqa: E402
import ship_bridge_spec as spec  # noqa: E402

PARTS = bl.TRIM_PARTS
H = spec.HEIGHT


def wb(k, i, s0, s1, y0, y1, d0, d1, mat, bevel=0.012):
    """Box on edge i: along s0..s1, height y0..y1, d0..d1 into the room from the wall face."""
    (px, pz), _, t, _, n = spec.edge(i)
    sm, dm = (s0 + s1) / 2, (d0 + d1) / 2
    phi = math.degrees(math.atan2(-t[1], t[0]))
    k.box(
        (px + t[0] * sm - n[0] * dm, (y0 + y1) / 2, pz + t[1] * sm - n[1] * dm),
        (s1 - s0, y1 - y0, d1 - d0),
        mat,
        bevel,
        rot=(0, phi, 0),
    )


def point(i, s, d, y):
    (px, pz), _, t, _, n = spec.edge(i)
    return (px + t[0] * s - n[0] * d, y, pz + t[1] * s - n[1] * d)


def edge_windows(i):
    return [w for w in spec.WINDOWS if w["edge"] == i]


def rib_positions(i, length):
    """Along-edge positions of the vertical ribs: window sides, then even spacing."""
    pos = set()
    for w in edge_windows(i):
        pos.add(round(w["along"] - w["width"] / 2 - 0.1, 3))
        pos.add(round(w["along"] + w["width"] / 2 + 0.1, 3))
    door = spec.DOOR if spec.DOOR["edge"] == i else None
    if door:
        c = length / 2 + door["center"]
        pos.add(round(c - door["width"] / 2 - 0.35, 3))
        pos.add(round(c + door["width"] / 2 + 0.35, 3))
    pts = sorted(p for p in pos if 0.15 < p < length - 0.15)
    out = sorted({0.12, length - 0.12, *pts})
    filled = []
    for a, b in zip(out, out[1:], strict=False):
        filled.append(a)
        n = int((b - a) // 1.5)
        filled += [a + (b - a) * (j + 1) / (n + 1) for j in range(n)]
    filled.append(out[-1])
    return filled


def build_trim(k: bk.Kit) -> None:
    n_edges = len(spec.OUTLINE)
    # baseboard (root part): a kick plate round the whole room
    with k.part("baseboard"):
        for i in range(n_edges):
            wb(k, i, 0.0, spec.edge(i)[3], 0.0, 0.16, 0.0, 0.06, "gunmetal")
    ribs_at = {i: rib_positions(i, spec.edge(i)[3]) for i in range(n_edges)}
    with k.part("ribs"):
        for i in range(n_edges):
            for s in ribs_at[i]:
                wb(k, i, s - 0.05, s + 0.05, 0.1, H - 0.08, 0.0, 0.07, "metal_grey", 0.01)
    with k.part("rails"):
        for i in range(n_edges):
            length = spec.edge(i)[3]
            wb(k, i, 0.0, length, 2.52, 2.62, 0.0, 0.1, "gunmetal", 0.01)  # above the windows
            wb(k, i, 0.0, length, H - 0.16, H - 0.04, 0.0, 0.12, "gunmetal", 0.01)  # cornice
    # window frames: stepped, with cut corners (gussets) and a centre mullion
    with k.part("window_frames"):
        for w in spec.WINDOWS:
            i = w["edge"]
            lo, hi = w["along"] - w["width"] / 2, w["along"] + w["width"] / 2
            y0, y1 = w["sill"], w["sill"] + w["height"]
            c = 0.28 if w["height"] > 1.0 else 0.14
            wb(k, i, lo - 0.14, hi + 0.14, y0 - 0.12, y0, 0.0, 0.13, "panel_light")  # sill
            wb(k, i, lo - 0.14, hi + 0.14, y1, y1 + 0.12, 0.0, 0.13, "panel_light")  # head
            wb(k, i, lo - 0.14, lo, y0 - 0.12, y1 + 0.12, 0.0, 0.13, "panel_light")
            wb(k, i, hi, hi + 0.14, y0 - 0.12, y1 + 0.12, 0.0, 0.13, "panel_light")
            for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):  # cut-corner gussets
                s0 = lo if sx == 0 else hi - c
                yy0 = y0 if sy == 0 else y1 - c
                wb(k, i, s0, s0 + c, yy0, yy0 + c, 0.0, 0.1, "gunmetal", 0.0)
    with k.part("window_struts"):
        for w in spec.WINDOWS:
            i = w["edge"]
            y0, y1 = w["sill"], w["sill"] + w["height"]
            if w["height"] < 1.0:
                continue  # the clerestory panes stay clear
            a = w["along"]
            wb(k, i, a - 0.04, a + 0.04, y0 - 0.02, y1 + 0.02, 0.0, 0.09, "gunmetal", 0.008)
            if w["width"] > 3.0:  # the big side windows get two braces
                for sgn in (-1, 1):
                    p0 = point(i, a + sgn * 1.55, 0.04, y0 + 0.05)
                    p1 = point(i, a + sgn * 0.05, 0.04, y1 - 0.05)
                    k.cyl(p0, p1, 0.028, "gunmetal", 6)
    # overhead lockers above head height on the aft side walls and the aft wall
    with k.part("overhead_lockers"):
        for i, y0, s_lo, s_hi in (
            (0, 2.3, 0.15, 3.85),
            (8, 2.3, 0.15, 3.85),
            (1, 2.62, 0.2, 3.8),
            (7, 2.62, 0.2, 3.8),
        ):
            n = max(1, round((s_hi - s_lo) / 0.95))
            w = (s_hi - s_lo) / n
            for j in range(n):
                a0 = s_lo + j * w
                wb(k, i, a0 + 0.01, a0 + w - 0.01, y0, 3.5, 0.0, 0.36, "gunmetal", 0.02)
                wb(
                    k,
                    i,
                    a0 + 0.06,
                    a0 + w - 0.06,
                    y0 + 0.06,
                    3.44,
                    0.36,
                    0.39,
                    "metal_grey",
                    0.012,
                )
                wb(
                    k,
                    i,
                    a0 + w / 2 - 0.1,
                    a0 + w / 2 + 0.1,
                    3.3,
                    3.34,
                    0.39,
                    0.41,
                    "panel_light",
                    0.0,
                )  # pocket
                wb(
                    k,
                    i,
                    a0 + 0.2,
                    a0 + w - 0.2,
                    y0 + 0.15,
                    y0 + 0.3,
                    0.39,
                    0.41,
                    "panel_light",
                    0.0,
                )  # vent
        # aft wall (edge 9, runs from x = 4 to -4): either side of the sign
        for s_lo, s_hi in ((0.1, 2.9), (5.1, 7.9)):
            n = round((s_hi - s_lo) / 0.95)
            w = (s_hi - s_lo) / n
            for j in range(n):
                a0 = s_lo + j * w
                wb(k, 9, a0 + 0.01, a0 + w - 0.01, 2.62, 3.5, 0.0, 0.36, "gunmetal", 0.02)
                wb(k, 9, a0 + 0.06, a0 + w - 0.06, 2.68, 3.44, 0.36, 0.39, "metal_grey", 0.012)
                wb(
                    k,
                    9,
                    a0 + w / 2 - 0.1,
                    a0 + w / 2 + 0.1,
                    3.3,
                    3.34,
                    0.39,
                    0.41,
                    "panel_light",
                    0.0,
                )
    # pipe runs on the fore side walls at y 3.35 (between the sill band and the clerestory)
    with k.part("pipes"):
        for i in (1, 2, 3, 5, 6, 7):
            length = spec.edge(i)[3]
            if i in (1, 7):
                continue  # lockers occupy this wall
            p0 = point(i, 0.05, 0.1, 3.35)
            p1 = point(i, length - 0.05, 0.1, 3.35)
            k.cyl(p0, p1, 0.06, "metal_grey", 8)
            k.cyl(point(i, 0.05, 0.1, 3.5), point(i, length - 0.05, 0.1, 3.5), 0.03, "amber", 6)
            for s in ribs_at[i]:
                if 0.2 < s < length - 0.2:
                    c = point(i, s, 0.1, 3.35)
                    k.cyl((c[0] - 0.0, 3.29, c[2]), (c[0], 3.41, c[2]), 0.085, "gunmetal", 8)
                    wb(k, i, s - 0.03, s + 0.03, 3.2, 3.5, 0.0, 0.12, "gunmetal", 0.004)
        # risers at the aft corners, floor rail to cornice
        for sx in (-1, 1):
            k.cyl((sx * 3.75, 0.2, -14.2), (sx * 3.75, H - 0.1, -14.2), 0.05, "metal_grey", 8)
            k.box((sx * 3.75, 1.6, -14.07), (0.14, 3.2, 0.14), "gunmetal", 0.004)
            k.box((sx * 3.75, 4.5, -14.07), (0.14, 0.7, 0.14), "gunmetal", 0.004)
    # ceiling: ribs across the room, a cable tray, a duct over the nose, strip lights
    with k.part("ceiling_ribs"):
        for z in (-25.0, -21.0, -17.0):
            half = _half_width(z) - 0.08
            k.box((0, H - 0.08, z), (2 * half, 0.16, 0.2), "panel_light", 0.012)
            k.box((0, H - 0.17, z), (2 * half, 0.04, 0.1), "gunmetal", 0.004)
    with k.part("cable_tray"):
        k.box((0, H - 0.2, -21.0), (0.34, 0.08, 8.2), "gunmetal", 0.01)
        for z in (-17.0, -21.0, -25.0):
            k.box((0, H - 0.1, z), (0.4, 0.14, 0.12), "gunmetal", 0.008)
        for j, m in enumerate(("amber", "rust_orange", "teal_paint")):
            k.cyl((-0.1 + j * 0.1, H - 0.2, -17.2), (-0.1 + j * 0.1, H - 0.2, -24.8), 0.025, m, 6)
    with k.part("duct"):
        k.box((0, H - 0.325, -27.6), (1.5, 0.65, 1.6), "gunmetal", 0.02)
        k.box((0, H - 0.4, -27.6), (1.62, 0.1, 1.72), "panel_light", 0.012)
        for j in range(4):
            k.box((-0.5 + j * 0.33, H - 0.66, -27.6), (0.14, 0.02, 1.0), "hazard_black", 0.0)
    with k.part("strip_lights"):
        for x in (-2.0, 2.0):
            for z0, z1 in ((-17.4, -20.6), (-21.4, -24.6)):
                zc = (z0 + z1) / 2
                k.box((x, H - 0.2, zc), (0.2, 0.06, abs(z1 - z0) + 0.1), "gunmetal", 0.008)
                k.box((x, H - 0.25, zc), (0.12, 0.04, abs(z1 - z0)), "teal_glow", 0.0)
                for zz in (z0, z1):
                    k.box((x, H - 0.1, zz), (0.24, 0.2, 0.08), "gunmetal", 0.006)
    # framed door (cut corners) and the sign plate behind the BridgeTag label
    with k.part("door_frame"):
        dw, dh, f = spec.DOOR["width"] / 2, spec.DOOR["height"], 0.14
        z = -14.0 - 0.06
        for sx in (-1, 1):
            k.box((sx * (dw + f / 2), (dh + 0.2) / 2, z), (f, dh + 0.2, 0.12), "panel_light", 0.012)
        k.box((0, dh + 0.1, z), (2 * dw + 2 * f - 0.5, f, 0.12), "panel_light", 0.012)
        for sx in (-1, 1):  # diagonal corner pieces
            k.box(
                (sx * (dw - 0.02), dh + 0.0, z),
                (0.42, f, 0.12),
                "panel_light",
                0.012,
                rot=(0, 0, -sx * 45),
            )
        k.box((0, dh + 0.3, z - 0.0), (0.3, 0.1, 0.12), "gunmetal", 0.01)  # status light housing
        k.box((0, dh + 0.3, z + 0.07), (0.12, 0.04, 0.02), "amber_glow", 0.0)
    with k.part("sign_plate"):
        k.box((0, 2.95, -14.06), (1.5, 0.34, 0.08), "gunmetal", 0.012)
        k.box((0, 2.95, -14.1), (1.4, 0.26, 0.02), "hazard_black", 0.0)
    with k.part("floor_plates"):
        for xi in range(-3, 4):
            for zi in range(0, 14):
                x, z = xi * 1.1, -14.7 - zi * 1.1
                if abs(x) > _half_width(z) - 0.6:
                    continue
                if z < -29.1:
                    continue
                bk.plate(k, x, z, 0.5, 0.5, "gunmetal", 0.0, 0.02, 0.1)
                k.box((x - 0.36, 0.02, z - 0.36), (0.04, 0.012, 0.04), "panel_light", 0.0)
                k.box((x + 0.36, 0.02, z + 0.36), (0.04, 0.012, 0.04), "panel_light", 0.0)


def _half_width(z: float) -> float:
    pts = spec.OUTLINE
    best = 0.0
    for (x0, z0), (x1, z1) in zip(pts, pts[1:], strict=False):
        if min(z0, z1) <= z <= max(z0, z1) and z0 != z1:
            t = (z - z0) / (z1 - z0)
            best = max(best, abs(x0 + (x1 - x0) * t))
    return best
