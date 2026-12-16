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
        for i in (1, 2, 3):  # the other walls are covered by the bay runs
            for s in ribs_at[i]:
                wb(k, i, s - 0.05, s + 0.05, 0.1, H - 0.08, 0.0, 0.07, "metal_grey", 0.01)
    with k.part("rails"):
        for i in range(n_edges):
            length = spec.edge(i)[3]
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
    # pipe runs above the wall bays (their lockers top out at 2.6 m): along both side walls
    with k.part("pipes"):
        for sx in (-1, 1):
            k.cyl((sx * 3.5, 2.85, -14.15), (sx * 3.5, 2.85, -19.4), 0.06, "metal_grey", 8)
            k.cyl((sx * 3.5, 2.97, -14.15), (sx * 3.5, 2.97, -19.4), 0.03, "amber", 6)
            for z in (-15.0, -16.8, -18.6):
                k.cyl((sx * 3.5, 2.78, z), (sx * 3.5, 2.92, z), 0.085, "gunmetal", 8)
                k.box((sx * 3.5, 2.7, z), (0.12, 0.2, 0.06), "gunmetal", 0.004)
    # ceiling: ribs across the room, a cable tray, a duct over the nose, strip lights
    with k.part("ceiling_ribs"):
        for z in (-22.6, -19.0, -15.6):
            half = _half_width(z) - 0.08
            k.box((0, H - 0.08, z), (2 * half, 0.16, 0.2), "panel_light", 0.012)
            k.box((0, H - 0.17, z), (2 * half, 0.04, 0.1), "gunmetal", 0.004)
    with k.part("cable_tray"):
        k.box((0, H - 0.2, -18.8), (0.34, 0.08, 8.8), "gunmetal", 0.01)
        for z in (-15.6, -19.0, -22.6):
            k.box((0, H - 0.1, z), (0.4, 0.14, 0.12), "gunmetal", 0.008)
        for j, m in enumerate(("amber", "rust_orange", "teal_paint")):
            k.cyl((-0.1 + j * 0.1, H - 0.2, -14.6), (-0.1 + j * 0.1, H - 0.2, -23.0), 0.025, m, 6)
    with k.part("strip_lights"):
        for x in (-1.5, 1.5):
            for z0, z1 in ((-14.8, -18.2), (-18.8, -22.2)):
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
        k.box((0, 2.8, -14.06), (1.5, 0.34, 0.08), "gunmetal", 0.012)
        k.box((0, 2.8, -14.1), (1.4, 0.26, 0.02), "hazard_black", 0.0)
    with k.part("floor_plates"):
        for xi in range(-3, 4):
            for zi in range(0, 9):
                x, z = xi * 1.1, -14.7 - zi * 1.1
                if abs(x) > _half_width(z) - 0.6:
                    continue
                if z < -22.9:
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
