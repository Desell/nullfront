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
            b(lo, hi, "hull_light", frame)
        self.screens.append((name, frame, w, h))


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
            entry if i % 4 else "hull_light",
            segments=6,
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


# name: (stem length, grip (w, d, h), grip colour) - each lever its own proportions.
LEVER_SHAPES = {
    "lever_throttle_l": (0.3, (0.04, 0.06, 0.09), "hull_light"),
    "lever_throttle_r": (0.28, (0.04, 0.06, 0.09), "hull_light"),
    "lever_emergency_jump": (0.2, (0.1, 0.07, 0.14), "hazard_yellow"),
}


def _lever_mesh(c: _Build, name: str):
    """A lever with its origin on the hinge: hub, stem, then a grip box. The
    hazard lever's grip is striped on a black stem."""
    arm, (gw, gd, gh), entry = LEVER_SHAPES[name]
    m = c.kit.MeshBuilder()
    base = "hazard_black" if entry == "hazard_yellow" else "gunmetal"
    m.prism((0, 0, 0), 0.03, 0.07, base, segments=6, axis="X")
    m.box((-0.014, -0.014, 0.0), (0.014, 0.014, arm), base, bevel=0.003, trim=base)
    if entry == "hazard_yellow":
        m.hazard_band((-gw / 2, -gd / 2, arm), (gw / 2, gd / 2, arm + gh), 2, 5)
    else:
        m.box((-gw / 2, -gd / 2, arm), (gw / 2, gd / 2, arm + gh), entry, bevel=0.006, trim=entry)
    return m


SHELF_Z = 0.8  # height of the control shelf above the floor
LEAN = 32.0  # the screen face leans back this far from vertical, degrees
FACE_H = 0.44  # slope length of the screen face


def _module(c: _Build, f: Matrix, half: float, shelf_depth: float = 0.0):
    """One run of the dash: cabinet, light-grey screen face that leans back,
    an orange band at its foot, a brow along its top and a sloped control
    shelf in front. Returns (shelf frame, face frame). `shelf_depth` pushes
    the shelf (and a pedestal under it) toward the operator."""
    c.box((-half, -0.36, 0.0), (half, 0.34, 0.72), "hull_light", f, 0.03, "gunmetal")
    c.box((-half + 0.04, -0.4, 0.0), (half - 0.04, -0.36, 0.1), "hazard_black", f)  # kick
    c.box((-half, 0.12, 0.7), (half, 0.36, 1.12), "hull_light", f)  # behind face
    face = f @ _t(0, -0.03, SHELF_Z + 0.0) @ _rx(-LEAN)
    c.box((-half, 0.0, 0.0), (half, 0.1, FACE_H), "hull_light", face, 0.02, "gunmetal")
    c.box((-half - 0.01, -0.02, 0.0), (half + 0.01, 0.014, 0.06), "amber", face)  # orange band
    c.box((-half - 0.012, -0.03, FACE_H), (half + 0.012, 0.16, FACE_H + 0.05), "gunmetal", face, 0.015)
    if shelf_depth:
        c.box((-half + 0.1, -0.36 - shelf_depth, 0.0), (half - 0.1, -0.3, 0.74), "hull_light", f, 0.03, "gunmetal")
    d = f @ _t(0, -0.2 - shelf_depth * 0.5, SHELF_Z - 0.02) @ _rx(10)
    depth = 0.17 + shelf_depth * 0.5
    c.box((-half - 0.02, -depth - 0.04, -0.05), (half + 0.02, 0.17, 0.03), "hull_light", d, 0.018, "gunmetal")
    c.box((-half - 0.02, -depth - 0.06, -0.045), (half + 0.02, -depth - 0.03, 0.045), "gunmetal", d, 0.008)
    return d, face


def _centre(c: _Build) -> tuple[Matrix, Matrix]:
    """Centre unit: main screen, status screen, key column, a long pedestal
    with the hazard lever, twin throttle and a second static twin pair."""
    f = Matrix.Identity(4)
    d, face = _module(c, f, 0.42, 0.22)
    c.screen("screen_main", face @ _t(0.0, 0, 0.255), 0.44, 0.3)
    c.screen("screen_status", face @ _t(-0.335, 0, 0.12), 0.15, 0.13, riser=0.05)
    for i, entry in enumerate(("gunmetal", "hull_light", "gunmetal", "gunmetal")):
        c.box((0.26, -0.012, 0.02 + i * 0.05), (0.4, 0.006, 0.055 + i * 0.05), entry, face)
    c.box((0.3, -0.016, 0.065), (0.34, 0.006, 0.075), "amber_glow", face)
    c.box((0.26, -0.014, 0.215), (0.3, 0.006, 0.245), "alert_red", face)
    c.box((0.32, -0.014, 0.215), (0.36, 0.006, 0.245), "alert_red", face)
    # Hazard plate: striped rails, chevron guard, then the lever on it.
    x0 = 0.1
    c.box((x0 - 0.12, -0.3, ON - 0.004), (x0 + 0.12, 0.1, ON + 0.01), "gunmetal", d, 0.004)
    _stripes(c, d, (x0 - 0.12, -0.3, ON + 0.008), (x0 - 0.09, 0.1, ON + 0.016), 1, 9)
    _stripes(c, d, (x0 + 0.09, -0.3, ON + 0.008), (x0 + 0.12, 0.1, ON + 0.016), 1, 9)
    for sx in (-1, 1):  # guard: two posts and a hazard bar behind the lever
        c.box(
            (x0 + sx * 0.1 - 0.014, 0.05, ON),
            (x0 + sx * 0.1 + 0.014, 0.09, ON + 0.17),
            "hazard_yellow", d, 0.004,
        )
    _stripes(c, d, (x0 - 0.114, 0.05, ON + 0.17), (x0 + 0.114, 0.09, ON + 0.2), 0, 9)
    # Twin throttle on a slot plate, left of the lever; a second static pair on the right.
    c.box((-0.4, -0.26, ON - 0.004), (-0.17, 0.08, ON + 0.01), "gunmetal", d, 0.005)
    for x in (-0.33, -0.23):
        c.box((x - 0.018, -0.2, ON + 0.008), (x + 0.018, 0.03, ON + 0.012), "hazard_black", d)
    for i, x in enumerate((0.31, 0.39)):
        c.box((x - 0.02, -0.24, ON), (x + 0.02, -0.1 + 0.02 * i, ON + 0.012), "gunmetal", d)
        c.box((x - 0.011, -0.19, ON), (x + 0.011, -0.16, ON + 0.14 + 0.02 * i), "hull_light", d)
        top = ON + 0.14 + 0.02 * i
        c.box((x - 0.024, -0.215, top), (x + 0.024, -0.135, top + 0.06), "gunmetal", d, 0.006)
    _toggle(c, d, 0.31, 0.08, 0.0, "hull_light")
    _toggle(c, d, 0.38, 0.08, 0.012, "amber")
    for x in (0.28, 0.34):
        c.box((x, 0.0, ON - 0.002), (x + 0.04, 0.034, ON + 0.016), "alert_red", d)
    c.parts.append(("lever_throttle_l", None, d @ _t(-0.33, -0.1, ON + 0.01)))
    c.parts.append(("lever_throttle_r", None, d @ _t(-0.23, -0.1, ON + 0.01)))
    c.parts.append(("lever_emergency_jump", None, d @ _t(x0, -0.12, ON + 0.012)))
    return d, face


def _chain(sign: int, specs, start):
    """Frames for dash modules laid end to end from the centre, each yawed a
    little more toward the operator. specs: (width, yaw degrees)."""
    x, y = start
    frames = []
    for width, yaw in specs:
        a = math.radians(yaw)
        dx, dy = math.cos(a), math.sin(a)
        cx, cy = x + sign * width / 2 * dx, y - width / 2 * dy
        frames.append(_t(cx, cy, 0) @ _rz(sign * yaw))
        x, y = x + sign * width * dx, y - width * dy
    return frames


def _left_wing(c: _Build, f: Matrix) -> Matrix:
    """Pilot wing: big nav screen and gauge, orange band, buttons and knobs."""
    d, face = _module(c, f, 0.35)
    c.screen("screen_nav", face @ _t(-0.07, 0, 0.235), 0.5, 0.31)
    c.screen("screen_left", face @ _t(0.265, 0, 0.2), 0.13, 0.13, riser=0.05)
    _buttons(c, d, -0.3, -0.02, 3, 2, 0.05, {(0, 0), (1, 2)})
    _knobs(c, d, [(-0.3 + i * 0.045, 0.12) for i in range(5)], 0.014, "amber")
    _knobs(c, d, [(-0.28 + i * 0.05, -0.12) for i in range(3)], 0.011, "hull_light")
    _knobs(c, d, [(0.12, -0.02), (0.22, 0.0)], 0.026, "gunmetal")  # two big rotaries
    c.box((0.2, 0.1, ON), (0.3, 0.14, ON + 0.01), "alert_red", d)
    return d


def _right_wing(c: _Build, f: Matrix) -> Matrix:
    """Co-pilot wing: radar and a small screen, knobs, a joystick, red buttons."""
    d, face = _module(c, f, 0.35)
    c.screen("screen_right", face @ _t(0.08, 0, 0.23), 0.32, 0.29)
    c.screen("screen_aux_l", face @ _t(-0.25, 0, 0.17), 0.14, 0.1, riser=0.05)
    _buttons(c, d, 0.02, -0.02, 3, 2, 0.045, {(1, 1)})
    _knobs(c, d, [(0.02 + i * 0.05, 0.12) for i in range(4)], 0.013, "hull_light")
    for x in (0.26, 0.31):
        c.box((x, 0.1, ON - 0.002), (x + 0.032, 0.135, ON + 0.015), "alert_red", d)
    c.box((0.24, -0.04, ON), (0.3, 0.0, ON + 0.012), "amber_glow", d)
    # Static co-pilot joystick: boot, shaft, grip, hat.
    c.mb.prism((-0.16, -0.05, ON + 0.015), 0.045, 0.03, "gunmetal", segments=8, frame=d)
    c.mb.prism((-0.16, -0.05, ON + 0.09), 0.012, 0.14, "hull_light", segments=8, frame=d)
    c.box((-0.185, -0.075, ON + 0.16), (-0.135, -0.025, ON + 0.26), "gunmetal", d, 0.007)
    c.box((-0.17, -0.06, ON + 0.26), (-0.15, -0.05, ON + 0.272), "alert_red", d)
    return d


def _left_shoulder(c: _Build, f: Matrix) -> None:
    """Outer left: rocker switches under a hood, pushbuttons, 16-key keypad."""
    d, face = _module(c, f, 0.2)
    for i in range(5):  # vent slots in the blank face
        c.box((-0.12 + i * 0.05, -0.014, 0.12), (-0.095 + i * 0.05, 0.004, 0.3), "gunmetal", face)
    c.box((-0.18, 0.06, 0.03), (0.18, 0.16, 0.14), "gunmetal", d, 0.01)  # hood
    for x in (-0.1, 0.0):  # two rocker switches under it
        c.box((x - 0.03, 0.07, 0.14), (x + 0.03, 0.12, 0.16), "hull_light", d)
        c.box((x - 0.022, 0.075, 0.16), (x + 0.022, 0.1, 0.18), "alert_red" if x else "gunmetal", d)
    for x, e in ((0.08, "gunmetal"), (0.14, "amber_glow")):
        c.box((x, 0.07, ON - 0.002), (x + 0.04, 0.11, ON + 0.014), e, d)
    _buttons(c, d, -0.16, -0.14, 4, 4, 0.04, {(0, 3), (3, 0)})
    _knobs(c, d, [(0.09, -0.14), (0.12, -0.07), (0.15, -0.1)], 0.012, "amber")


def _right_shoulder(c: _Build, f: Matrix) -> None:
    """Outer right: two small screens above a flat 3-row keyboard."""
    d, face = _module(c, f, 0.2)
    c.screen("screen_graph", face @ _t(0.0, 0, 0.3), 0.3, 0.13, riser=0.05)
    c.screen("screen_aux_r", face @ _t(-0.03, 0, 0.14), 0.22, 0.1, riser=0.05)
    for row, count in enumerate((9, 8, 7)):  # keyboard: each row a different length
        for k in range(count):
            x = -0.185 + k * 0.042 + 0.02 * (row == 1)
            y = -0.13 + row * 0.045
            e = "gunmetal" if (k + row) % 5 else "hull_light"
            c.box((x, y, ON - 0.002), (x + 0.032, y + 0.036, ON + 0.01), e, d)
    _knobs(c, d, [(-0.12, 0.1), (-0.07, 0.12), (-0.02, 0.1)], 0.013, "hull_light")
    c.box((0.05, 0.08, ON - 0.002), (0.09, 0.11, ON + 0.014), "alert_red", d)
    c.box((0.11, 0.08, ON - 0.002), (0.15, 0.11, ON + 0.014), "amber_glow", d)

def _yoke(c: _Build, _root, d: Matrix) -> None:
    """Butterfly yoke on a hub, in front of the nav screen."""
    m = c.kit.MeshBuilder()
    m.prism((0, 0, 0.0), 0.04, 0.05, "gunmetal", segments=8, trim="gunmetal")
    m.box((-0.014, -0.014, 0.0), (0.014, 0.014, 0.17), "hull_light", bevel=0.003)  # column
    m.box((-0.07, -0.03, 0.16), (0.07, 0.03, 0.21), "gunmetal", bevel=0.008)  # hub
    for sx in (-1, 1):
        wing = Matrix.Translation((sx * 0.13, 0.0, 0.215)) @ Matrix.Rotation(sx * 0.35, 4, "Y")
        m.box((-0.07, -0.016, -0.02), (0.07, 0.016, 0.02), "gunmetal", bevel=0.005, frame=wing)
        grip = Matrix.Translation((sx * 0.21, 0.0, 0.215))
        m.box((-0.022, -0.03, -0.1), (0.022, 0.03, 0.06), "hull_light", bevel=0.006, frame=grip)
        m.box((sx * 0.0 - 0.01, -0.034, 0.02), (0.01, -0.03, 0.045), "alert_red", frame=grip)
    c.parts.append((YOKE, m, d))



def build_pilot_console() -> bpy.types.Object:
    c = _Build()
    # Dash plan: centre, then wing and shoulder on each side, each yawed more.
    start_l, start_r = (-0.42, 0.04), (0.42, 0.04)
    left = _chain(-1, ((0.7, 18), (0.4, 38)), start_l)
    right = _chain(1, ((0.7, 18), (0.4, 38)), start_r)
    _centre(c)
    left_deck = _left_wing(c, left[0])
    _right_wing(c, right[0])
    _left_shoulder(c, left[1])
    _right_shoulder(c, right[1])
    _yoke(c, None, left_deck @ _t(-0.02, -0.1, ON + 0.01) @ _rx(-8))
    body = c.mb.to_object(ROOT)
    for name, mesh, pivot in c.parts:
        if mesh is None:
            mesh = _lever_mesh(c, name)
        mesh.to_object(name, parent=body, matrix=pivot)
    for name, frame, w, h in c.screens:
        m = c.kit.MeshBuilder()
        m.box((-w / 2, -0.006, -h / 2), (w / 2, 0.0, h / 2), "screen_green", bevel=0.0)
        m.to_object(name, parent=body, matrix=frame)
    return body
