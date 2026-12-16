"""The bridge's shape, shared by the bridge model, the hull's window wells and
the layout check. Pure Python (no bpy). Ship space (x, z in metres, y up).

The outline is the floor polygon, clockwise from the aft-left corner round the
tapered nose; the last edge is the aft wall (z = -14) with the door to the fore
corridor. data/ship/ship_layout.tres must carry the same outline
(tools/blender/tests/test_ship_hull.py checks it).
"""

from __future__ import annotations

import math

OUTLINE = [
    (-4.0, -14.0),
    (-3.9, -18.0),
    (-3.5, -22.0),
    (-3.1, -27.0),
    (-1.6, -29.5),
    (1.6, -29.5),
    (3.1, -27.0),
    (3.5, -22.0),
    (3.9, -18.0),
    (4.0, -14.0),
]
HEIGHT = 5.0  # floor to ceiling; the raised roof sits under the hull canopy
THICK = 0.2  # wall thickness (outward from the outline)
DOOR = {"edge": 9, "center": 0.0, "width": 1.8, "sill": 0.0, "height": 2.5}

# (edge, position along the edge from its start, width, sill, height), metres.
WINDOWS = [
    {"edge": 1, "along": 2.0, "width": 2.6, "sill": 1.0, "height": 1.5},
    {"edge": 2, "along": 2.55, "width": 3.2, "sill": 1.0, "height": 1.5},
    {"edge": 2, "along": 2.55, "width": 3.0, "sill": 4.1, "height": 0.8},
    {"edge": 3, "along": 1.46, "width": 1.8, "sill": 1.0, "height": 1.5},
    {"edge": 4, "along": 1.6, "width": 2.0, "sill": 4.1, "height": 0.8},
    {"edge": 5, "along": 1.46, "width": 1.8, "sill": 1.0, "height": 1.5},
    {"edge": 6, "along": 2.55, "width": 3.2, "sill": 1.0, "height": 1.5},
    {"edge": 6, "along": 2.55, "width": 3.0, "sill": 4.1, "height": 0.8},
    {"edge": 7, "along": 2.0, "width": 2.6, "sill": 1.0, "height": 1.5},
]


def edge(i: int):
    """Start, end, unit tangent, length and outward normal of outline edge i."""
    (x0, z0), (x1, z1) = OUTLINE[i], OUTLINE[(i + 1) % len(OUTLINE)]
    length = math.hypot(x1 - x0, z1 - z0)
    tx, tz = (x1 - x0) / length, (z1 - z0) / length
    # Clockwise seen from above (+Y down): the outward normal is the left of the tangent.
    return (x0, z0), (x1, z1), (tx, tz), length, (tz, -tx)


def window_world(w: dict):
    """Centre (x, z), outward normal and tangent of a window on its wall."""
    (x0, z0), _, t, _, n = edge(w["edge"])
    a = w["along"]
    return (x0 + t[0] * a, z0 + t[1] * a), n, t


def outer_outline(thick: float = THICK):
    """The outline offset outward by `thick` (mitred corners)."""
    pts = []
    for i in range(len(OUTLINE)):
        _, _, ta, _, na = edge(i - 1)
        _, _, tb, _, nb = edge(i)
        mx, mz = na[0] + nb[0], na[1] + nb[1]
        k = thick / (1.0 + na[0] * nb[0] + na[1] * nb[1])
        pts.append((OUTLINE[i][0] + mx * k, OUTLINE[i][1] + mz * k))
    return pts
