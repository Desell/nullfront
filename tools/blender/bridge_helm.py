"""The helm console, designed from the concept image (docs/art/bridge_room/CONCEPT_OBSERVATIONS.md).

Not the old boxy desk: a faceted U-shaped console. A back block, two wings that fold toward the
pilot with 45 degree outer facets and angled inner faces, a toe-kick recess, three sloped deck
facets, three upright screens (the game's DriveScreen label sits at local z -0.17 in front of the
centre glass), a pistol-grip stick, a throttle quadrant, a keyboard, a button strip, gauges, side
vent grilles, a hazard-striped front lip and a cable bundle running to the floor.

Frame: Godot axes, metres, origin on the floor at the footprint centre (1.6 x 0.8), the pilot
stands on +Z, the wall is at -Z. Collision is not here (the ship scene's HelmConsole body).
Own primitives only: it does not use bridge_kit's cabinet, crt or deck builders.
"""

from __future__ import annotations

import math

import bridge_kit as bk

BODY_TOP = 0.8
# Plan outline of the U (x, z): back block, wings with outer 45-degree facets, pocket between.
PLAN = [
    (-0.8, -0.4), (0.8, -0.4), (0.8, 0.26), (0.66, 0.4), (0.5, 0.4), (0.36, -0.04),
    (-0.36, -0.04), (-0.5, 0.4), (-0.66, 0.4), (-0.8, 0.26),
]  # fmt: skip


def _poly(k, pts, y0, h, mat, bevel=0.012) -> None:
    k.extrude([(x, y0, z) for x, z in pts], (0, h, 0), mat, bevel)


def screen(k, cx, cy, cz, w, h, yaw=0.0, pitch=0.0, glass="screen_green") -> None:
    """A flat panel: housing, chamfered bezel, glowing glass. (cx, cy, cz) is the glass centre."""
    r = (pitch, yaw, 0)
    s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))

    def at(d):  # a point `d` metres behind the glass plane, along the panel's own axis
        return (cx - s * d, cy, cz - c * d)

    with k.part("screen_housing"):
        k.box(at(0.045), (w, h, 0.09), "gunmetal", 0.02, rot=r)
    with k.part("screen_bezel"):
        k.box(at(0.012), (w + 0.04, h + 0.04, 0.028), "panel_light", 0.014, rot=r)
    with k.part("screen_glass"):
        k.box(at(-0.003), (w - 0.05, h - 0.05, 0.012), glass, 0.0, rot=r)


def build(k: bk.Kit) -> None:
    with k.part("plinth"):  # root: recessed toe-kick, dark
        _poly(
            k, [(x * 0.94, z * 0.94 if z < 0 else z - 0.06) for x, z in PLAN], 0.0, 0.1, "gunmetal"
        )
    with k.part("body"):
        _poly(k, PLAN, 0.09, BODY_TOP - 0.09, "metal_grey", 0.02)
        for sx in (-1, 1):  # panel-line trim along the wing facets
            k.box(
                (sx * 0.735, 0.5, 0.33),
                (0.016, 0.5, 0.2),
                "panel_light",
                0.006,
                rot=(0, -sx * 45, 0),
            )
    with k.part("deck"):
        k.box((0, 0.835, -0.22), (1.6, 0.05, 0.36), "panel_light", 0.018, rot=(9, 0, 0))
        for sx in (-1, 1):
            k.box(
                (sx * 0.66, 0.84, 0.18),
                (0.3, 0.05, 0.5),
                "panel_light",
                0.018,
                rot=(9, -sx * 14, 0),
            )
        k.box((0, 0.86, -0.05), (0.8, 0.03, 0.06), "metal_grey", 0.01)  # centre rail
    with k.part("riser"):  # wedge behind the screens
        k.extrude(
            [(-0.8, y, z) for y, z in ((0.82, -0.4), (1.38, -0.4), (1.38, -0.3), (0.98, -0.18))],
            (1.6, 0, 0),
            "metal_grey",
            0.02,
        )
        k.box((0, 1.4, -0.34), (1.5, 0.04, 0.14), "panel_light", 0.012)
    screen(k, 0.0, 1.2, -0.18, 0.84, 0.4)
    for sx in (-1, 1):
        screen(k, sx * 0.62, 1.12, -0.22, 0.3, 0.26, yaw=-sx * 28, pitch=-8, glass="teal_glow")
    with k.part("flight_stick"):  # pistol grip on a gimbal boot
        x, y, z = 0.65, 0.855, 0.12
        k.cyl((x, y, z), (x, y + 0.05, z), 0.07, "gunmetal", 10, 0.05)
        k.cyl((x, y + 0.04, z), (x, y + 0.2, z), 0.016, "gunmetal", 6)
        k.box((x, y + 0.26, z), (0.05, 0.12, 0.06), "hazard_black", 0.012, rot=(-8, 0, 0))
        k.box((x, y + 0.325, z + 0.008), (0.03, 0.02, 0.03), "alert_red", 0.004)
    with k.part("throttle"):  # slotted quadrant with two levers
        k.box((-0.65, 0.862, 0.14), (0.2, 0.025, 0.22), "gunmetal", 0.008, rot=(9, 0, 0))
        for i, col in enumerate(("amber", "alert_red")):
            lx = -0.7 + i * 0.1
            k.cyl((lx, 0.86, 0.1), (lx, 0.99, 0.06), 0.011, "gunmetal", 6)
            k.box((lx, 1.0, 0.055), (0.04, 0.05, 0.05), col, 0.01)
    with k.part("keyboard"):
        k.box((0.2, 0.862, -0.16), (0.34, 0.02, 0.15), "cream_plastic", 0.006, rot=(9, 0, 0))
        for r in range(3):
            for c in range(8):
                k.box(
                    (0.2 - 0.14 + c * 0.04, 0.874 - r * 0.0065, -0.2 + r * 0.04),
                    (0.032, 0.012, 0.032),
                    "panel_light",
                    0.004,
                    rot=(9, 0, 0),
                )
    with k.part("button_strip"):
        for i, col in enumerate(
            ("amber_glow", "leaf_green", "alert_red", "teal_glow", "amber_glow")
        ):
            k.box((-0.33 + i * 0.07, 0.862, -0.12), (0.05, 0.02, 0.05), col, 0.008, rot=(9, 0, 0))
    with k.part("gauges"):  # three dials on the wing tops
        for gx, zz in ((-0.67, 0.32), (0.66, 0.31), (0.6, -0.25)):
            k.cyl((gx, 0.84, zz), (gx, 0.89, zz), 0.045, "gunmetal", 12)
            k.cyl((gx, 0.88, zz), (gx, 0.895, zz), 0.036, "cream_plastic", 12)
    with k.part("vents"):  # louvres on the wing facets and in the knee pocket
        for sx in (-1, 1):
            for i in range(5):
                k.box(
                    (sx * 0.735 + sx * 0.004, 0.3 + i * 0.07, 0.33),
                    (0.2, 0.025, 0.006),
                    "gunmetal",
                    0.0,
                    rot=(0, -sx * 45, 0),
                )
        for i in range(5):
            k.box((0, 0.32 + i * 0.07, -0.045), (0.5, 0.025, 0.014), "gunmetal", 0.0)
    with k.part("hazard_strip"):  # on the wing front lips, not across the knee pocket
        for sx in (-1, 1):
            for i in range(4):
                k.box(
                    (sx * 0.58 + (i - 1.5) * 0.04 * 1, 0.805, 0.402),
                    (0.025, 0.014, 0.014),
                    "hazard_yellow",
                    0.0,
                )
    with k.part("cables"):  # bundle from the pocket wall down and out across the floor
        pts = [
            (0.28, 0.5, -0.03),
            (0.28, 0.12, -0.03),
            (0.28, 0.02, 0.1),
            (0.3, 0.015, 0.3),
            (0.34, 0.015, 0.4),
        ]
        for col, off in (("hazard_black", 0.0), ("alert_red", 0.03)):
            for a, b in zip(pts, pts[1:], strict=False):
                k.cyl((a[0] + off, a[1], a[2]), (b[0] + off, b[1], b[2]), 0.014, col, 6)
