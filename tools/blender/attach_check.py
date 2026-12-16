"""Finds floating parts in a model built from many pieces (pure Python, no Blender).

Each part is an axis-aligned box ``((x0, y0, z0), (x1, y1, z1))``. Two parts are
attached when their boxes touch or overlap within ``eps`` metres. Everything must
be connected, through other parts, to an anchor part (the floor). Parts that are
not are returned, so a handle hovering in front of a drawer, or a shelf that
stops short of its bracket, fails the build instead of showing up in a close-up.
"""

from __future__ import annotations

Box = tuple[tuple[float, float, float], tuple[float, float, float]]


def touches(a: Box, b: Box, eps: float) -> bool:
    return all(a[0][i] <= b[1][i] + eps and b[0][i] <= a[1][i] + eps for i in range(3))


def find_floating(boxes: list[Box], anchors: list[int], eps: float = 0.002) -> list[int]:
    """Indices of boxes that are not connected to any anchor."""
    n = len(boxes)
    seen = set(anchors)
    stack = list(anchors)
    while stack:
        i = stack.pop()
        for j in range(n):
            if j not in seen and touches(boxes[i], boxes[j], eps):
                seen.add(j)
                stack.append(j)
    return [i for i in range(n) if i not in seen]
