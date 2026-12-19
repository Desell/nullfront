"""Builds prop_pilot_console: the bridge pilot's helm console.

Built to docs/specs/pilot_console.md (concept: docs/art/reference/
20_CONCEPT_pilot_cockpit.png): a centre unit with two angled wings and a
shoulder on each side, flush screens in lipped frames, a yoke, a twin
throttle, a hazard-striped lever and orange trim. Hand-placed clusters: the
wings, the centre unit and the shoulders each carry different controls.

Axes (Blender, Z up): the operator stands at -Y and the console faces -Y.
The root mesh is `prop_pilot_console` (everything that does not move is
fused into it); every moving part and every screen is a named child (PART_NAMES).
Screens are thin boxes in their own local space (X across, Z up, thin axis Y
facing the operator) so the game can swap in a CRT shader.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Matrix

# Names the game and the tests look up (mirrored in systems/ship/pilot_console.gd).
ROOT = "prop_pilot_console"
LEVERS = ("lever_throttle_l", "lever_throttle_r", "lever_emergency_jump")
YOKE = "yoke"
SCREENS = (
    "screen_nav",
    "screen_left",
    "screen_status",
    "screen_main",
    "screen_aux_l",
    "screen_right",
    "screen_aux_r",
    "screen_graph",
)
PART_NAMES = (*LEVERS, YOKE, *SCREENS)

LIP = 0.011  # frame lip width around a screen, metres
ON = 0.03  # top of a deck slab in its own frame (things sit above it)


def _t(x: float, y: float, z: float) -> Matrix:
    return Matrix.Translation((x, y, z))


def _rx(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, "X")


def _rz(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, "Z")


class _Build:
    """Holds the shared builder state while the console is assembled."""

    def __init__(self) -> None:
        import make_mvp_kit

        self.kit = make_mvp_kit
        self.mb = make_mvp_kit.MeshBuilder()
        self.screens: list[tuple[str, Matrix, float, float]] = []
        self.parts: list[tuple[str, object, Matrix]] = []  # moving parts: name, mesh, pivot

    # -- small shared helpers (each call site passes its own numbers) -------

    def box(self, lo, hi, entry, frame=None, bevel=0.0, trim=None) -> None:
        self.mb.box(lo, hi, entry, bevel=bevel, trim=trim or entry, frame=frame)

    def screen(self, name: str, frame: Matrix, w: float, h: float, riser: float = 0.06) -> None:
        """A flush screen: a lipped frame and backing in the body, the glass
        as its own named child. `frame` puts the panel centre at its origin."""
        b = self.box
        b((-w / 2, 0.0, -h / 2), (w / 2, riser, h / 2), "gunmetal", frame, 0.004)  # backing
        for lo, hi in (
            ((-w / 2 - LIP, -0.012, h / 2), (w / 2 + LIP, riser, h / 2 + LIP)),
            ((-w / 2 - LIP, -0.012, -h / 2 - LIP), (w / 2 + LIP, riser, -h / 2)),
            ((-w / 2 - LIP, -0.012, -h / 2), (-w / 2, riser, h / 2)),
            ((w / 2, -0.012, -h / 2), (w / 2 + LIP, riser, h / 2)),
        ):
            b(lo, hi, "metal_grey", frame, 0.003, "gunmetal")
        self.screens.append((name, frame, w, h))


def _wing_body(c: _Build, f: Matrix, half: float, top: float) -> None:
    c.box((-half, -0.38, 0.0), (half, 0.38, top), "metal_grey", f, 0.02, "gunmetal")
    c.box((-half + 0.03, -0.41, 0.0), (half - 0.03, -0.38, 0.1), "hazard_black", f)  # kick


def _deck(c: _Build, f: Matrix, half: float, y: float, z: float, tilt: float) -> Matrix:
    """A sloped control deck in frame f; returns the deck frame."""
    d = f @ _t(0, y, z) @ _rx(tilt)
    c.box(
        (-half - 0.02, -0.22, -0.05), (half + 0.02, 0.22, 0.03), "metal_grey", d, 0.014, "gunmetal"
    )
    c.box((-half - 0.02, -0.24, -0.04), (half + 0.02, -0.22, 0.04), "gunmetal", d, 0.006)  # lip
    return d


def _riser(c: _Build, f: Matrix, half: float, z: float, lean: float, y: float = 0.1) -> Matrix:
    """The tilted screen tier behind a deck; returns the tier frame."""
    r = f @ _t(0, y, z) @ _rx(-lean)
    c.box((-half, 0.0, -0.23), (half, 0.1, 0.23), "metal_grey", r, 0.016, "gunmetal")
    c.box((-half - 0.005, -0.02, -0.26), (half + 0.005, 0.02, -0.205), "amber", r)  # trim
    return r


def _stripes(c: _Build, frame: Matrix, lo, hi, axis: int, count: int) -> None:
    """Yellow and black blocks from lo to hi along axis, placed in a frame."""
    step = (hi[axis] - lo[axis]) / count
    for i in range(count):
        a, b = list(lo), list(hi)
        a[axis] = lo[axis] + i * step
        b[axis] = lo[axis] + (i + 1) * step
        entry = "hazard_yellow" if i % 2 == 0 else "hazard_black"
        c.box(tuple(a), tuple(b), entry, frame)


def _knobs(c: _Build, d: Matrix, spots, r: float, entry: str) -> None:
    for i, (x, y) in enumerate(spots):
        c.mb.prism(
            (x, y, ON + 0.012 + 0.002 * (i % 3)),
            r + 0.001 * (i % 2),
            0.024 + 0.003 * (i % 3),
            entry if i % 4 else "metal_grey",
            segments=8,
            frame=d,
            trim="gunmetal",
        )


def _buttons(c: _Build, d: Matrix, x0: float, y0: float, cols: int, rows: int, pitch: float, lit):
    for row in range(rows):
        for col in range(cols):
            x, y = x0 + col * pitch, y0 + row * pitch
            entry = "amber_glow" if (row, col) in lit else "gunmetal"
            c.box((x, y, ON - 0.002), (x + pitch * 0.72, y + pitch * 0.72, ON + 0.014), entry, d)


def _toggle(c: _Build, d: Matrix, x: float, y: float, lean: float, entry: str) -> None:
    c.box((x - 0.016, y - 0.014, ON - 0.002), (x + 0.016, y + 0.014, ON + 0.012), "gunmetal", d)
    c.box((x - 0.005, y - 0.005, ON), (x + 0.005, y + 0.005 + lean, ON + 0.038), entry, d)


def _lever(c: _Build, name: str, root, pivot: Matrix, arm: float, grip, entry: str) -> None:
    """A lever with its origin on the hinge: hub, stem, then a grip box
    (w, d, h) of its own proportions. The hazard lever's grip is striped."""
    m = c.kit.MeshBuilder()
    base = "hazard_black" if entry == "hazard_yellow" else "gunmetal"
    m.prism((0, 0, 0), 0.026, 0.06, base, segments=6, axis="X")
    m.box((-0.012, -0.012, 0.0), (0.012, 0.012, arm), base, bevel=0.003, trim=base)
    gw, gd, gh = grip
    if entry == "hazard_yellow":
        m.hazard_band((-gw / 2, -gd / 2, arm), (gw / 2, gd / 2, arm + gh), 2, 5)
    else:
        m.box((-gw / 2, -gd / 2, arm), (gw / 2, gd / 2, arm + gh), entry, bevel=0.006, trim=entry)
    c.parts.append((name, m, pivot))


def _centre(c: _Build, root) -> Matrix:
    """Centre unit: base, deck, hood with the main screen, status screen,
    hazard lever, twin throttle and a second twin pair. Returns the deck frame."""
    f = Matrix.Identity(4)
    c.box((-0.4, -0.5, 0.0), (0.4, 0.55, 0.76), "metal_grey", f, 0.025, "gunmetal")
    c.box((-0.36, -0.55, 0.0), (0.36, -0.5, 0.1), "hazard_black", f)  # recessed toe kick
    c.box((-0.4, 0.26, 0.7), (0.4, 0.55, 1.26), "metal_grey", f, 0.025, "gunmetal")  # rear block
    d = f @ _t(0, -0.2, 0.8) @ _rx(12)
    c.box((-0.43, -0.32, -0.06), (0.43, 0.32, 0.03), "metal_grey", d, 0.016, "gunmetal")
    c.box((-0.43, -0.35, -0.05), (0.43, -0.32, 0.045), "gunmetal", d, 0.007)

    # Main screen on the hood tier, status screen on a steeper mid tier.
    r = f @ _t(0, 0.06, 1.06) @ _rx(-24)
    c.box((-0.27, 0.0, -0.22), (0.27, 0.14, 0.22), "metal_grey", r, 0.018, "gunmetal")
    c.box((-0.275, -0.015, -0.235), (0.275, 0.025, -0.2), "amber", r)
    c.box((-0.3, -0.03, 0.225), (0.3, 0.2, 0.26), "gunmetal", r, 0.012)  # brow
    c.screen("screen_main", r @ _t(0, 0, 0.0), 0.36, 0.3)
    mid = f @ _t(-0.2, 0.1, 0.9) @ _rx(-45)
    c.box((-0.15, 0.0, -0.12), (0.15, 0.1, 0.12), "gunmetal", mid, 0.01)
    c.screen("screen_status", mid, 0.2, 0.15)
    # Right of the status screen: three small keys and an indicator lamp.
    for i, entry in enumerate(("gunmetal", "metal_grey", "gunmetal")):
        c.box((0.0 + i * 0.045, -0.012, -0.06), (0.032 + i * 0.045, 0.004, -0.03), entry, mid)
    c.box((0.17, -0.012, -0.06), (0.195, 0.004, -0.035), "amber_glow", mid)

    # Hazard plate: striped rails, chevron guard, then the lever on it.
    x0 = 0.08
    c.box((x0 - 0.1, -0.26, ON - 0.004), (x0 + 0.1, 0.12, ON + 0.01), "gunmetal", d, 0.004)
    _stripes(c, d, (x0 - 0.1, -0.26, ON + 0.008), (x0 - 0.075, 0.12, ON + 0.016), 1, 8)
    _stripes(c, d, (x0 + 0.075, -0.26, ON + 0.008), (x0 + 0.1, 0.12, ON + 0.016), 1, 8)
    for sx in (-1, 1):  # guard: two posts and a hazard bar behind the lever
        c.box(
            (x0 + sx * 0.085 - 0.012, 0.06, ON),
            (x0 + sx * 0.085 + 0.012, 0.09, ON + 0.13),
            "hazard_yellow",
            d,
            0.003,
        )
    _stripes(c, d, (x0 - 0.097, 0.06, ON + 0.13), (x0 + 0.097, 0.09, ON + 0.155), 0, 7)

    # Twin throttle on a slot plate, left of the lever (a deliberate offset).
    c.box((-0.43, -0.22, ON - 0.004), (-0.19, 0.08, ON + 0.01), "gunmetal", d, 0.005)
    for x in (-0.37, -0.25):
        c.box((x - 0.016, -0.17, ON + 0.008), (x + 0.016, 0.03, ON + 0.012), "hazard_black", d)
    # Second twin pair right of the hazard plate: static, shorter.
    for i, x in enumerate((0.27, 0.34)):
        c.box((x - 0.018, -0.2, ON), (x + 0.018, -0.1 + 0.02 * i, ON + 0.012), "gunmetal", d)
        c.box((x - 0.009, -0.15, ON), (x + 0.009, -0.13, ON + 0.1 + 0.02 * i), "metal_grey", d)
        c.box(
            (x - 0.02, -0.17, ON + 0.1 + 0.02 * i),
            (x + 0.02, -0.11, ON + 0.145 + 0.02 * i),
            "gunmetal",
            d,
            0.004,
        )
    # Small clusters: two red buttons, two toggles, a lamp.
    for x in (0.3, 0.355):
        c.box((x, 0.0, ON - 0.002), (x + 0.036, 0.034, ON + 0.016), "alert_red", d)
    _toggle(c, d, 0.31, 0.15, 0.0, "metal_grey")
    _toggle(c, d, 0.37, 0.15, 0.012, "amber")

    # Moving parts, hinge on the slot / plate floor.
    _lever(
        c,
        "lever_throttle_l",
        root,
        d @ _t(-0.37, -0.07, ON + 0.01),
        0.24,
        (0.034, 0.05, 0.07),
        "amber",
    )
    _lever(
        c,
        "lever_throttle_r",
        root,
        d @ _t(-0.25, -0.07, ON + 0.01),
        0.23,
        (0.034, 0.05, 0.07),
        "amber",
    )
    _lever(
        c,
        "lever_emergency_jump",
        root,
        d @ _t(x0, -0.1, ON + 0.012),
        0.14,
        (0.08, 0.06, 0.1),
        "hazard_yellow",
    )
    return d


def _left_wing(c: _Build, root) -> None:
    """Pilot wing: big nav screen and gauge, orange strip, yoke, 4 x 4 keypad."""
    f = _t(-0.7, -0.04, 0) @ _rz(22)
    _wing_body(c, f, 0.36, 0.76)
    c.box((-0.36, 0.2, 0.7), (0.36, 0.4, 1.0), "metal_grey", f, 0.02, "gunmetal")
    d = _deck(c, f, 0.36, -0.17, 0.78, 14)
    r = _riser(c, f, 0.36, 0.93, 28)
    c.screen("screen_nav", r @ _t(-0.075, 0, 0.0), 0.46, 0.3)
    c.screen("screen_left", r @ _t(0.265, 0, 0.0), 0.15, 0.15, riser=0.05)
    # Amber 3 x 2 block, a row of five knobs and a lower row of three.
    _buttons(c, d, -0.3, -0.05, 3, 2, 0.05, {(0, 0), (1, 2)})
    _knobs(c, d, [(-0.3 + i * 0.045, 0.1) for i in range(5)], 0.014, "amber")
    _knobs(c, d, [(-0.28 + i * 0.05, 0.15) for i in range(3)], 0.011, "metal_grey")
    _knobs(c, d, [(0.12, -0.02), (0.2, 0.0)], 0.026, "gunmetal")  # two big rotaries
    c.box((0.22, 0.08, ON), (0.3, 0.12, ON + 0.01), "alert_red", d)


def _right_wing(c: _Build, root) -> None:
    """Co-pilot wing: radar and a small screen, knobs, a joystick, red buttons."""
    f = _t(0.7, -0.04, 0) @ _rz(-22)
    _wing_body(c, f, 0.36, 0.74)
    c.box((-0.36, 0.2, 0.7), (0.36, 0.4, 0.98), "metal_grey", f, 0.02, "gunmetal")
    d = _deck(c, f, 0.36, -0.17, 0.77, 14)
    r = _riser(c, f, 0.36, 0.92, 26)
    c.screen("screen_right", r @ _t(0.08, 0, 0.0), 0.34, 0.26)
    c.screen("screen_aux_l", r @ _t(-0.27, 0.0, 0.03), 0.16, 0.11, riser=0.05)
    _buttons(c, d, 0.02, -0.02, 3, 2, 0.045, {(1, 1)})
    _knobs(c, d, [(0.02 + i * 0.05, 0.12) for i in range(4)], 0.013, "metal_grey")
    for x in (0.26, 0.31):
        c.box((x, 0.1, ON - 0.002), (x + 0.032, 0.135, ON + 0.015), "alert_red", d)
    c.box((0.24, -0.04, ON), (0.3, 0.0, ON + 0.012), "amber_glow", d)
    # Static co-pilot joystick: boot, shaft, grip, hat.
    c.mb.prism((-0.14, -0.03, ON + 0.015), 0.04, 0.03, "gunmetal", segments=8, frame=d)
    c.mb.prism((-0.14, -0.03, ON + 0.08), 0.011, 0.12, "metal_grey", segments=8, frame=d)
    c.box((-0.16, -0.05, ON + 0.14), (-0.12, -0.01, ON + 0.22), "gunmetal", d, 0.006)
    c.box((-0.15, -0.035, ON + 0.22), (-0.13, -0.025, ON + 0.232), "alert_red", d)


def _left_shoulder(c: _Build) -> None:
    """Outer left: rocker switches under a hood, pushbuttons, 16-key keypad."""
    f = _t(-1.08, 0.04, 0) @ _rz(8)
    c.box((-0.2, -0.3, 0.0), (0.2, 0.3, 0.7), "metal_grey", f, 0.018, "gunmetal")
    d = f @ _t(0, -0.06, 0.74) @ _rx(16)
    c.box((-0.22, -0.28, -0.05), (0.22, 0.28, 0.03), "metal_grey", d, 0.014, "gunmetal")
    c.box((-0.2, 0.1, 0.03), (0.2, 0.28, 0.17), "gunmetal", d, 0.01)  # hood
    for x in (-0.1, 0.0):  # two rocker switches under it
        c.box((x - 0.03, 0.12, 0.03), (x + 0.03, 0.17, 0.05), "metal_grey", d)
        c.box(
            (x - 0.022, 0.125, 0.05), (x + 0.022, 0.15, 0.07), "alert_red" if x else "gunmetal", d
        )
    for x, e in ((0.08, "gunmetal"), (0.14, "amber_glow")):
        c.box((x, 0.12, ON - 0.002), (x + 0.04, 0.16, ON + 0.014), e, d)
    _buttons(c, d, -0.16, -0.2, 4, 4, 0.04, {(0, 3), (3, 0)})
    _knobs(c, d, [(0.07, -0.18), (0.1, -0.09), (0.14, -0.14)], 0.012, "amber")
    c.box((0.045, -0.02, ON - 0.002), (0.085, 0.01, ON + 0.014), "amber_glow", d)
    c.box((0.1, -0.02, ON - 0.002), (0.14, 0.01, ON + 0.014), "gunmetal", d)


def _right_shoulder(c: _Build) -> None:
    """Outer right: two small screens above a flat 3-row keyboard."""
    f = _t(1.08, 0.04, 0) @ _rz(-8)
    c.box((-0.2, -0.3, 0.0), (0.2, 0.3, 0.7), "metal_grey", f, 0.018, "gunmetal")
    c.box((-0.2, 0.1, 0.65), (0.2, 0.3, 0.98), "metal_grey", f, 0.018, "gunmetal")
    d = f @ _t(0, -0.1, 0.74) @ _rx(14)
    c.box((-0.22, -0.2, -0.05), (0.22, 0.2, 0.03), "metal_grey", d, 0.014, "gunmetal")
    r = f @ _t(0, 0.1, 0.9) @ _rx(-24)
    c.box((-0.2, 0.0, -0.15), (0.2, 0.08, 0.15), "gunmetal", r, 0.01)
    c.box((-0.205, -0.012, -0.165), (0.205, 0.016, -0.145), "amber", r)
    c.screen("screen_graph", r @ _t(0.0, 0, 0.065), 0.27, 0.12, riser=0.04)
    c.screen("screen_aux_r", r @ _t(-0.045, 0, -0.07), 0.17, 0.08, riser=0.04)
    # Keyboard: three rows of flat keys, each row a different length.
    for row, count in enumerate((9, 8, 7)):
        for k in range(count):
            x = -0.185 + k * 0.042 + 0.02 * (row == 1)
            y = -0.17 + row * 0.047
            c.box(
                (x, y, ON - 0.002),
                (x + 0.032, y + 0.036, ON + 0.01),
                "gunmetal" if (k + row) % 5 else "metal_grey",
                d,
            )
    _knobs(c, d, [(-0.12, 0.12), (-0.07, 0.14), (-0.02, 0.12)], 0.013, "metal_grey")
    c.box((0.05, 0.1, ON - 0.002), (0.09, 0.13, ON + 0.014), "alert_red", d)
    c.box((0.11, 0.1, ON - 0.002), (0.15, 0.13, ON + 0.014), "amber_glow", d)


def _yoke(c: _Build, _root, d: Matrix) -> None:
    """Butterfly yoke on a hub, in front of the nav screen."""
    m = c.kit.MeshBuilder()
    m.prism((0, 0, 0.0), 0.04, 0.05, "gunmetal", segments=8, trim="gunmetal")
    m.box((-0.014, -0.014, 0.0), (0.014, 0.014, 0.17), "metal_grey", bevel=0.003)  # column
    m.box((-0.07, -0.03, 0.16), (0.07, 0.03, 0.21), "gunmetal", bevel=0.008)  # hub
    for sx in (-1, 1):
        wing = Matrix.Translation((sx * 0.13, 0.0, 0.215)) @ Matrix.Rotation(sx * 0.35, 4, "Y")
        m.box((-0.07, -0.016, -0.02), (0.07, 0.016, 0.02), "gunmetal", bevel=0.005, frame=wing)
        grip = Matrix.Translation((sx * 0.21, 0.0, 0.215))
        m.box((-0.022, -0.03, -0.1), (0.022, 0.03, 0.06), "metal_grey", bevel=0.006, frame=grip)
        m.box((sx * 0.0 - 0.01, -0.034, 0.02), (0.01, -0.03, 0.045), "alert_red", frame=grip)
    c.parts.append((YOKE, m, d))


def build_pilot_console() -> bpy.types.Object:
    c = _Build()
    root = None  # the moving parts are queued until the body mesh exists
    _centre(c, root)
    _left_wing(c, root)
    _right_wing(c, root)
    _left_shoulder(c)
    _right_shoulder(c)
    left_deck = _t(-0.7, -0.04, 0) @ _rz(22) @ _t(0, -0.17, 0.78) @ _rx(14)
    _yoke(c, root, left_deck @ _t(-0.02, -0.06, ON + 0.01) @ _rx(-10))
    body = c.mb.to_object(ROOT)
    for name, mesh, pivot in c.parts:
        mesh.to_object(name, parent=body, matrix=pivot)
    for name, frame, w, h in c.screens:
        m = c.kit.MeshBuilder()
        m.box((-w / 2, -0.006, -h / 2), (w / 2, 0.0, h / 2), "screen_green", bevel=0.0)
        m.to_object(name, parent=body, matrix=frame)
    return body
