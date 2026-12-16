"""Building blocks for the bridge props (docs/art/BRIDGE_ROOM_BRIEF.md).

A `Kit` is the style bay's `Acc` plus named parts: every real part of a prop is added
inside `with kit.part("name"):` so the manifest, the tests and the game can look it up
by name. Look (palette materials, chamfer, wear) lives here and in the painted shader,
the prop scripts only describe parts and how they attach.

Godot axes everywhere (x right, y up, +z toward the person using it). Props have their
origin on the floor at the centre of their footprint.
"""

from __future__ import annotations

import math
import sys
from contextlib import contextmanager
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_ship_style_bay as bay  # noqa: E402

CH = 0.012  # default chamfer for hardware
Acc = bay.Acc
handle = bay.handle
plate = bay.plate
octagon = bay.octagon


class Kit(Acc):
    """`Acc` that remembers which named part each primitive belongs to."""

    def __init__(self) -> None:
        super().__init__()
        self.tag = "root"
        self.tags: list[str] = []

    def add(self, mat: str, bm, bevel: float) -> None:  # noqa: D102
        super().add(mat, bm, bevel)
        self.tags.append(self.tag)

    @contextmanager
    def part(self, name: str):
        old, self.tag = self.tag, name
        try:
            yield
        finally:
            self.tag = old

    def manifest(self) -> dict:
        """Part name -> bounding box (Godot axes) and materials."""
        out: dict[str, dict] = {}
        for (box, mat, _line), tag in zip(self.parts, self.tags, strict=True):
            e = out.setdefault(tag, {"lo": list(box[0]), "hi": list(box[1]), "materials": []})
            e["lo"] = [min(a, b) for a, b in zip(e["lo"], box[0], strict=True)]
            e["hi"] = [max(a, b) for a, b in zip(e["hi"], box[1], strict=True)]
            if mat not in e["materials"]:
                e["materials"].append(mat)
        return out


class Deck:
    """A sloped plane (front edge lower) to mount controls on. `pt(x, v, h)` is the point
    at x across, v along the slope toward the front, h above the surface."""

    def __init__(self, z0: float, y0: float, ang: float) -> None:
        self.z0, self.y0, self.ang = z0, y0, ang
        self.c, self.s = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def pt(self, x: float, v: float, h: float = 0.0):
        return (
            x,
            self.y0 - v * self.s + h * self.c,
            self.z0 + v * self.c + h * self.s,
        )

    def box(self, k: Kit, x, v, size, mat, sink=0.004, bevel=CH) -> None:
        """Box on the deck, sunk `sink` into it so it is fused to the surface."""
        k.box(self.pt(x, v, size[1] / 2 - sink), size, mat, bevel, rot=(self.ang, 0, 0))

    def cyl(self, k: Kit, x, v, r, h, mat, segs=8, h0=-0.004) -> None:
        k.cyl(self.pt(x, v, h0), self.pt(x, v, h0 + h), r, mat, segs)


def deck_slab(
    k: Kit, cz: float, cy: float, w: float, depth: float, thick: float, ang: float, mat="metal_grey"
) -> Deck:
    """The sloped deck slab (centre cz, cy; front edge lower by `ang` degrees) and the Deck
    whose origin is the centre of its top surface."""
    k.box((0, cy, cz), (w, thick, depth), mat, 0.015, rot=(ang, 0, 0))
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return Deck(cz + thick / 2 * s, cy + thick / 2 * c, ang)


def crt(
    k: Kit,
    cx,
    cy,
    front_z,
    w,
    h,
    depth,
    bezel=0.045,
    mat_body="gunmetal",
    mat_screen="screen_green",
) -> None:
    """A CRT monitor: housing, four-bar bezel, recessed glowing glass, rear vents."""
    with k.part("crt_housing"):
        k.box((cx, cy, front_z - 0.045 - depth / 2), (w, h, depth), mat_body, 0.02)
        for i in range(3):
            k.box(
                (cx + (i - 1) * 0.07, cy + h / 2 - 0.02, front_z - 0.045 - depth - 0.004),
                (0.045, 0.01, 0.012),
                "hazard_black",
                0.0,
            )
    with k.part("crt_bezel"):
        for sy in (-1, 1):
            k.box(
                (cx, cy + sy * (h / 2 - bezel / 2), front_z - 0.025),
                (w + 0.02, bezel, 0.05),
                "panel_light",
                0.012,
            )
        for sx in (-1, 1):
            k.box(
                (cx + sx * (w / 2 - bezel / 2), cy, front_z - 0.025),
                (bezel, h - 0.01, 0.05),
                "panel_light",
                0.012,
            )
    with k.part("crt_glass"):
        k.box(
            (cx, cy, front_z - 0.042),
            (w - 2 * bezel + 0.01, h - 2 * bezel + 0.01, 0.014),
            mat_screen,
            0.0,
        )


def keys(k: Kit, d: Deck, x, v, cols, rows, pitch=0.034, base_mat="cream_plastic") -> None:
    with k.part("keyboard"):
        w, dd = cols * pitch + 0.03, rows * pitch + 0.03
        d.box(k, x, v, (w, 0.02, dd), base_mat, sink=0.006, bevel=0.004)
        for r in range(rows):
            for c in range(cols):
                kx = x - w / 2 + 0.03 + c * pitch
                kv = v - dd / 2 + 0.03 + r * pitch
                d.box(k, kx, kv, (pitch - 0.008, 0.014, pitch - 0.008), "panel_light", 0.004, 0.003)


def switch_bank(k: Kit, d: Deck, x, v, cols, rows, name="switch_bank") -> None:
    """Plate with chunky rocker switches and lamp buttons."""
    colours = ["amber", "alert_red", "screen_green", "hazard_yellow", "cream_plastic", "amber"]
    with k.part(name):
        pw, pd = cols * 0.05 + 0.04, rows * 0.05 + 0.04
        d.box(k, x, v, (pw, 0.02, pd), "gunmetal", sink=0.006, bevel=0.005)
        for r in range(rows):
            for c in range(cols):
                bx = x - pw / 2 + 0.045 + c * 0.05
                bv = v - pd / 2 + 0.045 + r * 0.05
                d.box(
                    k,
                    bx,
                    bv,
                    (0.034, 0.02, 0.034),
                    colours[(r * cols + c) % len(colours)],
                    0.004,
                    0.004,
                )


def stick(k: Kit, d: Deck, x, v, name="flight_stick") -> None:
    """Joystick on a collar: base box, collar, shaft, grip, hat button."""
    with k.part(name):
        d.box(k, x, v, (0.14, 0.035, 0.14), "gunmetal", sink=0.006, bevel=0.008)
        d.cyl(k, x, v, 0.045, 0.05, "metal_grey", 8, 0.02)
        d.cyl(k, x, v, 0.016, 0.15, "gunmetal", 6, 0.04)
        d.cyl(k, x, v, 0.03, 0.09, "hazard_black", 8, 0.17)
        d.cyl(k, x, v, 0.012, 0.03, "alert_red", 6, 0.255)


def lever(k: Kit, d: Deck, x, v, length=0.13, tip="alert_red", name="lever") -> None:
    with k.part(name):
        d.box(k, x, v, (0.1, 0.02, 0.05), "gunmetal", sink=0.006, bevel=0.005)
        d.box(k, x, v, (0.07, 0.04, 0.03), "metal_grey", sink=-0.005, bevel=0.005)
        k.cyl(
            d.pt(x, v, 0.03), d.pt(x, v - length * 0.5, 0.03 + length * 0.85), 0.011, "gunmetal", 6
        )
        k.cyl(
            d.pt(x, v - length * 0.5, 0.03 + length * 0.85 - 0.01),
            d.pt(x, v - length * 0.55, 0.03 + length * 0.85 + 0.04),
            0.02,
            tip,
            6,
        )


def faders(k: Kit, d: Deck, x, v, n=4, name="fader_strip") -> None:
    with k.part(name):
        w = n * 0.06 + 0.05
        d.box(k, x, v, (w, 0.02, 0.24), "gunmetal", sink=0.006, bevel=0.006)
        for i in range(n):
            fx = x - w / 2 + 0.055 + i * 0.06
            d.box(k, fx, v, (0.012, 0.01, 0.2), "hazard_black", 0.002, 0.0)
            d.box(k, fx, v - 0.05 + 0.03 * (i % 3), (0.04, 0.03, 0.028), "metal_grey", 0.004, 0.005)


def knobs(k: Kit, d: Deck, x, v, n=3, name="knobs") -> None:
    with k.part(name):
        for i in range(n):
            kx = x + (i - (n - 1) / 2) * 0.07
            d.cyl(k, kx, v, 0.025, 0.035, "gunmetal", 8)
            d.cyl(k, kx, v, 0.019, 0.045, "metal_grey", 8)
            d.box(k, kx, v - 0.008, (0.006, 0.047, 0.02), "amber", 0.0, 0.0)


def vent(k: Kit, cx, cy, z, w, h, n=5, mat="hazard_black") -> None:
    for i in range(n):
        k.box((cx, cy - h / 2 + (i + 0.5) * h / n, z), (w, h / n * 0.45, 0.012), mat, 0.0)


def front_panels(
    k: Kit, hw: float, z: float, y0: float, y1: float, splits=2, tag="front_panels"
) -> None:
    """Lower front of a cabinet: framed panel doors with cut-in finger pockets and vents."""
    with k.part(tag):
        w = (2 * hw - 0.08) / splits
        for i in range(splits):
            cx = -hw + 0.04 + w * (i + 0.5)
            k.box((cx, (y0 + y1) / 2, z), (w - 0.03, y1 - y0, 0.024), "panel_light", 0.012)
            k.box(
                (cx, (y0 + y1) / 2, z + 0.013),
                (w - 0.14, y1 - y0 - 0.1, 0.014),
                "metal_grey",
                0.008,
            )
            k.box((cx, y1 - 0.09, z + 0.02), (0.16, 0.035, 0.012), "gunmetal", 0.0)  # finger pocket
            if i % 2 == 1:
                vent(k, cx, (y0 + y1) / 2 - 0.02, z + 0.021, w - 0.3, 0.18, 6, "gunmetal")


def hex_bolts(k: Kit, pts, y_or_z="z", mat="gunmetal") -> None:
    for p in pts:
        k.box(p, (0.03, 0.03, 0.014) if y_or_z == "z" else (0.03, 0.014, 0.03), mat, 0.0)


def cabinet_body(k: Kit, w: float, d: float, h: float, tag="body") -> None:
    """Plinth + carcass shared by every console. The plinth is the root part."""
    with k.part("plinth"):
        k.box((0, 0.045, 0), (w - 0.08, 0.09, d - 0.1), "gunmetal", 0.012)
    with k.part(tag):
        k.box((0, h / 2 + 0.04, 0), (w, h - 0.08, d), "metal_grey", 0.02)
        for sx in (-1, 1):  # side ribs
            k.box(
                (sx * (w / 2 + 0.005), h / 2 + 0.04, 0),
                (0.018, h - 0.14, d - 0.1),
                "panel_light",
                0.006,
            )


def lumpy_cushion(k: Kit, c, size, mat, seed=1) -> None:
    bay.lumpy(k, c, size, 4, 4, 0.012, mat, seed)


def v3(*p) -> Vector:
    return Vector(p)
