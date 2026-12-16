"""Builds the bridge's wall bays (docs/art/BRIDGE_ROOM_BRIEF.md section 9), one .glb each.

Every bay of every wall run in tools/blender/bridge_walls_plan.py is its own model with its
own detail: gauges, breakers, lamps, sliders, vents, small screens, doors, labels, pipes,
cables, valves, overhead lockers. Widths and trim are shared so neighbours join; the detail is
drawn from a pool by a per-bay seed, and a bay is rebuilt with another seed until it is
clearly different from the bays next to it (`similarity` below; the report is printed).

Conventions (as make_bridge_props.py): Godot axes, metres, origin on the floor at the
footprint centre, the side people use faces +Z. Collision is NOT here (data/ship/bridge_props.tres).

    blender -b --factory-startup --python-exit-code 1 -P tools/blender/make_bridge_bays.py
"""

from __future__ import annotations

import json
import math
import random
import re
import sys
from pathlib import Path

import bpy  # must come before bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import attach_check  # noqa: E402
import bridge_kit as bk  # noqa: E402
import bridge_walls_plan as plan  # noqa: E402
import nullfront_export  # noqa: E402

BLEND = nullfront_export.BLENDER_SOURCE_ROOT / "props" / "prop_bridge_bays.blend"
MANIFEST = nullfront_export.MODEL_EXPORT_ROOT / "props" / "bridge_parts.json"
MAX_NEIGHBOUR_SIMILARITY = 0.34
CABLE_COLOURS = ["alert_red", "hazard_black", "teal_paint", "amber", "leaf_green", "cream_plastic"]
LAMP_COLOURS = ["alert_red", "amber_glow", "leaf_green", "teal_glow", "screen_green"]


def slug(s: str) -> str:
    return re.sub(r"_+", "_", "".join(c if c.isalnum() else "_" for c in s.lower())).strip("_")


class Ctx:
    """Per-bay drawing context: the kit, the front plane, a signature of what was drawn."""

    def __init__(self, k: bk.Kit, w: float, d: float, rng: random.Random) -> None:
        self.k, self.w, self.d, self.rng, self.fz = k, w, d, rng, d / 2
        self.sig: set = set()

    def log(self, name: str, x: float, y: float) -> None:
        self.sig.add((name, round(x / max(self.w, 0.3) * 4), round(y * 4)))

    def xr(self, margin=0.07) -> float:
        return self.w / 2 - margin


# ---------------------------------------------------------------- detail features
def gauges(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    cols = max(1, min(4, int((c.w - 0.1) / 0.17)))
    rows = 1 if yt - yb < 0.36 else rng.choice([1, 2])
    cols = rng.randint(1, cols)
    r = min(0.055, (c.w - 0.12) / cols / 2.4, (yt - yb) / rows / 2.4)
    with k.part("gauges"):
        for ry in range(rows):
            for cx_i in range(cols):
                x = (cx_i - (cols - 1) / 2) * (c.w - 0.12) / cols
                y = yb + (ry + 0.5) * (yt - yb) / rows
                k.cyl((x, y, c.fz - 0.004), (x, y, c.fz + 0.022), r + 0.012, "gunmetal", 8)
                k.cyl(
                    (x, y, c.fz + 0.02),
                    (x, y, c.fz + 0.03),
                    r,
                    rng.choice(["glass_teal", "cream_plastic"]),
                    8,
                )
                ang = rng.uniform(-60, 60)
                k.box(
                    (x, y, c.fz + 0.034),
                    (0.006, r * 1.5, 0.008),
                    rng.choice(["alert_red", "hazard_black"]),
                    0.0,
                    rot=(0, 0, ang),
                )
                c.log("gauge", x, y)


def big_dial(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    r = min(c.w / 2 - 0.08, (yt - yb) / 2 - 0.01, 0.16)
    y = (yb + yt) / 2
    with k.part("big_dial"):
        k.cyl((0, y, c.fz - 0.004), (0, y, c.fz + 0.03), r + 0.02, "gunmetal", 12)
        k.cyl((0, y, c.fz + 0.028), (0, y, c.fz + 0.04), r, "cream_plastic", 12)
        for i in range(9):
            a = math.radians(-120 + i * 30)
            k.box(
                (math.sin(a) * r * 0.82, y + math.cos(a) * r * 0.82, c.fz + 0.042),
                (0.008, 0.02, 0.006),
                "hazard_black",
                0.0,
                rot=(0, 0, -math.degrees(a)),
            )
        k.box(
            (0.0, y + r * 0.3, c.fz + 0.043),
            (0.01, r * 0.8, 0.008),
            "alert_red",
            0.0,
            rot=(0, 0, rng.uniform(-50, 50)),
        )
        c.log("bigdial", 0, y)


def breakers(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    cols = rng.randint(3, max(3, int((c.w - 0.1) / 0.06)))
    rows = rng.randint(1, max(1, int((yt - yb) / 0.08)))
    px = (c.w - 0.12) / cols
    py = (yt - yb) / rows
    with k.part("breakers"):
        k.box(
            (0, (yb + yt) / 2, c.fz + 0.004), (c.w - 0.08, yt - yb - 0.02, 0.012), "gunmetal", 0.004
        )
        for ry in range(rows):
            for cx_i in range(cols):
                x = (cx_i - (cols - 1) / 2) * px
                y = yb + (ry + 0.5) * py
                up = rng.random() < 0.5
                k.box(
                    (x, y + (0.012 if up else -0.012), c.fz + 0.018),
                    (px * 0.55, 0.034, 0.02),
                    rng.choice(["cream_plastic", "cream_plastic", "hazard_yellow", "alert_red"]),
                    0.003,
                )
        c.log("breakers", cols / 3, (yb + yt) / 2)


def lamps(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    n = rng.randint(3, max(3, int((c.w - 0.1) / 0.06)))
    y = (yb + yt) / 2
    with k.part("lamps"):
        k.box((0, y, c.fz + 0.004), (c.w - 0.08, 0.06, 0.012), "gunmetal", 0.004)
        for i in range(n):
            x = (i - (n - 1) / 2) * (c.w - 0.14) / max(n - 1, 1)
            k.cyl((x, y, c.fz + 0.008), (x, y, c.fz + 0.026), 0.017, rng.choice(LAMP_COLOURS), 6)
        c.log("lamps", n / 4, y)


def sliders(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    n = rng.randint(2, max(2, int((c.w - 0.1) / 0.07)))
    with k.part("sliders"):
        for i in range(n):
            x = (i - (n - 1) / 2) * (c.w - 0.14) / max(n - 1, 1)
            k.box(
                (x, (yb + yt) / 2, c.fz + 0.006), (0.022, yt - yb - 0.03, 0.014), "gunmetal", 0.004
            )
            k.box(
                (x, yb + 0.03 + rng.random() * (yt - yb - 0.1), c.fz + 0.022),
                (0.05, 0.026, 0.024),
                rng.choice(["cream_plastic", "hazard_yellow", "metal_grey"]),
                0.004,
            )
        c.log("sliders", n / 3, (yb + yt) / 2)


def vents(c: Ctx, yb: float, yt: float) -> None:
    n = c.rng.randint(4, 9)
    with c.k.part("vent"):
        c.k.box((0, (yb + yt) / 2, c.fz + 0.004), (c.w - 0.1, yt - yb, 0.012), "gunmetal", 0.004)
        bk.vent(c.k, 0, (yb + yt) / 2, c.fz + 0.012, c.w - 0.18, yt - yb - 0.05, n)
    c.log("vent", n / 3, (yb + yt) / 2)


def screens(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    n = 1 if c.w < 0.75 else rng.choice([1, 2])
    h = min(yt - yb - 0.02, rng.uniform(0.16, 0.26))
    sw = (c.w - 0.08) / n - 0.03
    for i in range(n):
        x = (i - (n - 1) / 2) * (c.w - 0.08) / n
        bk.crt(
            k,
            x,
            (yb + yt) / 2,
            c.fz + 0.1,
            sw,
            h,
            0.07,
            mat_screen=rng.choice(["screen_green", "screen_green", "teal_glow", "amber_glow"]),
        )
        c.log("screen", x / c.w, (yb + yt) / 2)


def doors(c: Ctx, yb: float, yt: float, vented: bool | None = None) -> None:
    k, rng = c.k, c.rng
    n = 1 if c.w < 0.75 else rng.choice([1, 2])
    vented = rng.random() < 0.5 if vented is None else vented
    dw = (c.w - 0.1) / n
    with k.part("doors"):
        for i in range(n):
            x = (i - (n - 1) / 2) * dw
            y = (yb + yt) / 2
            k.box((x, y, c.fz + 0.006), (dw - 0.025, yt - yb, 0.024), "panel_light", 0.012)
            k.box((x, y, c.fz + 0.019), (dw - 0.13, yt - yb - 0.1, 0.014), "metal_grey", 0.008)
            hx = x + dw * 0.32 * rng.choice([-1, 1])
            hy = y + (yt - yb) * rng.choice([0.28, 0.0, -0.1])
            if rng.random() < 0.5:
                k.box((hx, hy, c.fz + 0.03), (0.03, 0.12, 0.026), "gunmetal", 0.006)
            else:
                k.box((hx, hy, c.fz + 0.03), (0.12, 0.034, 0.026), "gunmetal", 0.006)
            if vented:
                bk.vent(
                    k,
                    x,
                    y - (yt - yb) * 0.2,
                    c.fz + 0.027,
                    dw - 0.3,
                    0.14,
                    rng.randint(3, 6),
                    "gunmetal",
                )
            c.log("door", x / c.w, y)


def labels(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    rows = rng.randint(1, max(1, int((yt - yb) / 0.045)))
    with k.part("labels"):
        for r in range(rows):
            y = yb + (r + 0.5) * (yt - yb) / rows
            wd = rng.uniform(0.18, c.w - 0.12)
            x = rng.uniform(-(c.w - 0.1 - wd) / 2, (c.w - 0.1 - wd) / 2)
            k.box((x, y, c.fz + 0.003), (wd, 0.03, 0.01), "panel_light", 0.002)
            k.box(
                (x - wd * 0.12, y, c.fz + 0.0085),
                (wd * rng.uniform(0.3, 0.6), 0.008, 0.006),
                "hazard_black",
                0.0,
            )
            c.log("label", x / c.w, y)


def hazard_patch(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    wd = rng.uniform(0.18, c.w - 0.14)
    x = rng.uniform(-(c.w - 0.12 - wd) / 2, (c.w - 0.12 - wd) / 2)
    y = (yb + yt) / 2
    with k.part("hazard_patch"):
        k.box((x, y, c.fz + 0.006), (wd, min(0.1, yt - yb), 0.012), "hazard_yellow", 0.003)
        for i in range(int(wd / 0.035)):
            k.box(
                (x - wd / 2 + 0.02 + i * 0.035, y, c.fz + 0.013),
                (0.012, min(0.1, yt - yb) - 0.01, 0.006),
                "hazard_black",
                0.0,
                rot=(0, 0, 30),
            )
    c.log("hazard", x / c.w, y)


def pipes(c: Ctx, y0: float, y1: float) -> None:
    k, rng = c.k, c.rng
    sides = rng.choice([(-1,), (1,), (-1, 1)])
    with k.part("pipes"):
        for sx in sides:
            x = sx * (c.w / 2 - rng.uniform(0.045, 0.1))
            r = rng.uniform(0.022, 0.04)
            mat = rng.choice(["gunmetal", "rust_orange", "teal_paint", "metal_grey"])
            k.cyl((x, y0, c.fz + 0.01), (x, y1, c.fz + 0.01), r, mat, 8)
            slots = [y0 + 0.2 + 0.25 * i for i in range(max(0, int((y1 - y0 - 0.3) / 0.25)))]
            for fy in rng.sample(slots, k=min(3, len(slots))):
                k.cyl((x, fy, c.fz + 0.01), (x, fy + 0.025, c.fz + 0.01), r + 0.012, "gunmetal", 8)
            c.log("pipe", x / c.w, (y0 + y1) / 2)


def cables(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    n = rng.randint(1, 3)
    with k.part("cables"):
        for _ in range(n):
            x0 = rng.uniform(-c.xr(), c.xr())
            x1 = rng.uniform(-c.xr(), c.xr())
            y0 = rng.uniform(yb, yt)
            y1 = rng.uniform(yb, yt)
            sag = rng.uniform(0.04, 0.12)
            pts = []
            for j in range(6):
                t = j / 5
                pts.append(
                    (
                        x0 + (x1 - x0) * t,
                        y0 + (y1 - y0) * t - math.sin(t * math.pi) * sag,
                        c.fz + 0.012,
                    )
                )
            col = rng.choice(CABLE_COLOURS)
            for a, b in zip(pts, pts[1:], strict=False):
                k.cyl(a, b, 0.007, col, 5)
            k.box((x0, y0, c.fz + 0.01), (0.04, 0.03, 0.02), "gunmetal", 0.004)
            k.box((x1, y1, c.fz + 0.01), (0.04, 0.03, 0.02), "gunmetal", 0.004)
            c.log("cable", (x0 + x1) / 2 / c.w, (y0 + y1) / 2)


def valve(c: Ctx, yb: float, yt: float) -> None:
    k, rng = c.k, c.rng
    r = min(c.w / 2 - 0.07, (yt - yb) / 2 - 0.01, 0.1)
    x = rng.uniform(-(c.w / 2 - r - 0.06), c.w / 2 - r - 0.06)
    y = (yb + yt) / 2
    with k.part("valve"):
        k.cyl((x, y, c.fz - 0.004), (x, y, c.fz + 0.05), 0.022, "gunmetal", 8)
        for i in range(8):
            a = math.radians(i * 45)
            k.box(
                (x + math.sin(a) * r, y + math.cos(a) * r, c.fz + 0.055),
                (0.035, 0.035, 0.022),
                rng.choice(["alert_red", "rust_orange"]),
                0.004,
                rot=(0, 0, -math.degrees(a)),
            )
        for a in (0, 45, 90, 135):
            k.box((x, y, c.fz + 0.05), (0.01, r * 2, 0.012), "gunmetal", 0.0, rot=(0, 0, a))
    c.log("valve", x / c.w, y)


FEATURES = {
    "gauges": gauges,
    "big_dial": big_dial,
    "breakers": breakers,
    "lamps": lamps,
    "sliders": sliders,
    "vents": vents,
    "screens": screens,
    "doors": doors,
    "labels": labels,
    "hazard": hazard_patch,
    "cables": cables,
    "valve": valve,
}
# Which features each kind of bay draws from (band height in metres). The detail character
# differs per kind and the per-bay seed decides the mix.
POOLS = {
    "MACH": [
        ("gauges", 0.32),
        ("big_dial", 0.34),
        ("breakers", 0.26),
        ("lamps", 0.1),
        ("sliders", 0.24),
        ("vents", 0.24),
        ("labels", 0.1),
        ("valve", 0.22),
        ("doors", 0.5),
    ],
    "MACHT": [
        ("gauges", 0.32),
        ("big_dial", 0.34),
        ("lamps", 0.1),
        ("vents", 0.3),
        ("labels", 0.1),
        ("valve", 0.24),
        ("doors", 0.6),
        ("hazard", 0.12),
    ],
    "COMMS": [
        ("screens", 0.22),
        ("sliders", 0.26),
        ("lamps", 0.1),
        ("breakers", 0.22),
        ("labels", 0.1),
        ("vents", 0.2),
        ("doors", 0.44),
    ],
    "PNL": [
        ("breakers", 0.3),
        ("lamps", 0.1),
        ("labels", 0.1),
        ("gauges", 0.22),
        ("hazard", 0.1),
        ("sliders", 0.22),
        ("breakers", 0.22),
    ],
    "VENT": [
        ("vents", 0.3),
        ("valve", 0.22),
        ("labels", 0.1),
        ("lamps", 0.1),
        ("hazard", 0.12),
        ("gauges", 0.2),
    ],
    "CAB": [("doors", 0.6), ("labels", 0.1), ("lamps", 0.1), ("hazard", 0.1), ("vents", 0.2)],
    "LKRH": [("doors", 0.9), ("labels", 0.1), ("vents", 0.24), ("hazard", 0.1)],
    "LKRT": [("doors", 0.8), ("labels", 0.1), ("vents", 0.26), ("hazard", 0.1), ("lamps", 0.1)],
    "SEATBAY": [("labels", 0.1), ("hazard", 0.12), ("lamps", 0.1)],
}


def stack_features(c: Ctx, code: str, ybot: float, ytop: float) -> None:
    """Fills ybot..ytop with a random mix from the pool, bottom to top, no overlap."""
    rng = c.rng
    pool = list(POOLS[code])
    rng.shuffle(pool)
    y = ybot
    used: set[str] = set()
    for name, band in pool:
        if y + band > ytop:
            continue
        if name in used and name not in ("labels", "lamps"):
            continue
        used.add(name)
        FEATURES[name](c, y, y + band)
        y += band + 0.04
    if rng.random() < 0.8:
        if rng.random() < 0.5:
            pipes(c, ybot, ytop)
        else:
            cables(c, ybot + 0.1, ytop - 0.1)


def overhead(c: Ctx) -> None:
    """Locker unit over a desk run: carcass, 1 to 3 doors, handles, a placard."""
    k, rng = c.k, c.rng
    n = 1 if c.w < 0.75 else rng.choice([1, 2, 3])
    depth = 0.34
    zc = -c.d / 2 + 0.03 + depth / 2
    with k.part("overhead_locker"):
        k.box((0, 2.275, zc), (c.w - 0.02, 0.65, depth), "gunmetal", 0.02)
        dw = (c.w - 0.08) / n
        for i in range(n):
            x = (i - (n - 1) / 2) * dw
            k.box((x, 2.275, zc + depth / 2 + 0.004), (dw - 0.025, 0.58, 0.02), "metal_grey", 0.01)
            k.box(
                (x + dw * rng.choice([-0.3, 0.3]), 2.12, zc + depth / 2 + 0.022),
                (0.1, 0.025, 0.02),
                "gunmetal",
                0.004,
            )
            if rng.random() < 0.5:
                bk.vent(
                    k,
                    x,
                    2.42,
                    zc + depth / 2 + 0.014,
                    dw - 0.2,
                    0.08,
                    rng.randint(2, 4),
                    "gunmetal",
                )
            c.log("lockerdoor", x / c.w, 2.3)
        if rng.random() < 0.6:
            k.box(
                (rng.uniform(-0.15, 0.15), 1.97, zc + depth / 2 - 0.02),
                (0.14, 0.024, 0.04),
                "hazard_yellow",
                0.004,
            )


# ---------------------------------------------------------------- bay kinds
def backbone(c: Ctx, h_body: float, h_back: float) -> None:
    bk.cabinet_body(c.k, c.w, c.d, h_body)
    with c.k.part("back_panel"):
        c.k.box(
            (0, h_back / 2 + 0.09, -c.d / 2 + 0.02),
            (c.w - 0.02, h_back - 0.09, 0.03),
            "metal_grey",
            0.006,
        )


def desk_bay(c: Ctx, sloped: bool) -> None:
    """A desk console 0.96 m high: framed lower doors, sloped deck, controls, screens above."""
    k, rng, w = c.k, c.rng, c.w
    backbone(c, 0.96, 2.6)
    bk.front_panels(k, w / 2, c.fz, 0.2, 0.86, splits=2 if w > 0.8 else 1)
    with k.part("deck"):
        d = bk.deck_slab(k, 0.06, 0.99, w, c.d - 0.12, 0.05, 10.0)
        k.box((0, 0.975, c.fz - 0.02), (w - 0.1, 0.035, 0.06), "gunmetal", 0.01)
    controls = ["keys", "switches", "knobs", "faders", "levers"]
    rng.shuffle(controls)
    xs = [-w * 0.3, 0.0, w * 0.3] if w > 0.9 else [-w * 0.2, w * 0.2]
    for slot, name in zip(xs, controls, strict=False):
        v = rng.uniform(-0.04, 0.12)
        if name == "keys":
            bk.keys(k, d, slot, v, rng.randint(4, 6), rng.randint(2, 3))
        elif name == "switches":
            bk.switch_bank(k, d, slot, v, rng.randint(3, 4), rng.randint(2, 3), name="switches")
        elif name == "knobs":
            bk.knobs(k, d, slot, v, rng.randint(2, 4))
        elif name == "faders":
            bk.faders(k, d, slot, v, rng.randint(3, 5))
        else:
            bk.lever(
                k,
                d,
                slot,
                v,
                rng.uniform(0.09, 0.16),
                rng.choice(["alert_red", "amber", "hazard_yellow"]),
                name="lever",
            )
        c.log(name, slot / w, 1.0)
    with k.part("riser"):
        k.box((0, 1.075, -0.2), (w - 0.04, 0.2, 0.2), "metal_grey", 0.02)
        k.box((0, 1.19, -0.2), (w - 0.14, 0.03, 0.18), "gunmetal", 0.01)
    if not sloped:
        n = 1 if w < 0.95 else rng.choice([1, 2])
        for i in range(n):
            sw = (w - 0.12) / n - 0.04
            x = (i - (n - 1) / 2) * (w - 0.12) / n
            bk.crt(
                k,
                x,
                rng.uniform(1.3, 1.36),
                -0.04,
                sw,
                rng.uniform(0.3, 0.42),
                0.14,
                mat_screen=rng.choice(["screen_green", "screen_green", "teal_glow", "amber_glow"]),
            )
            c.log("crt", x / w, 1.3)
        overhead(c)
    else:
        bk.crt(
            k,
            rng.uniform(-0.1, 0.1),
            1.25,
            -0.03,
            w - 0.34,
            0.26,
            0.12,
            mat_screen=rng.choice(["screen_green", "teal_glow"]),
        )
        c.log("crt", 0, 1.25)
    if rng.random() < 0.6:  # a small prop on the deck: tablet, mug or headset
        which = rng.choice(["tablet", "mug", "headset"])
        px = rng.uniform(-w * 0.35, w * 0.35)
        with k.part("desk_prop_" + which):
            if which == "tablet":
                d.box(k, px, 0.14, (0.16, 0.014, 0.11), "gunmetal", 0.004, 0.004)
                d.box(k, px, 0.14, (0.14, 0.016, 0.09), "teal_glow", 0.0, 0.0)
            elif which == "mug":
                d.cyl(
                    k,
                    px,
                    0.12,
                    0.034,
                    0.08,
                    rng.choice(["cream_plastic", "teal_paint", "hazard_yellow"]),
                    8,
                )
            else:
                d.box(k, px, 0.12, (0.15, 0.03, 0.04), "gunmetal", 0.006, 0.004)
                d.box(k, px - 0.06, 0.12, (0.04, 0.05, 0.05), "olive_khaki", 0.008, 0.004)
        c.log("deskprop_" + which, px / w, 1.0)
    if rng.random() < 0.4:
        cables(c, 0.3, 0.8)


def tall_bay(c: Ctx, code: str, h: float) -> None:
    k, rng, w = c.k, c.rng, c.w
    backbone(c, h, h)
    stack_features(c, code, 0.2, h - 0.25)
    if rng.random() < 0.7:
        k.box(
            (rng.uniform(-w / 4, w / 4), h - 0.05, c.fz + 0.005),
            (min(0.4, w - 0.14), 0.04, 0.012),
            "hazard_yellow",
            0.003,
        )  # header strip
        c.log("header", 0, h)


def shallow_bay(c: Ctx, code: str, h: float) -> None:
    k, rng, w = c.k, c.rng, c.w
    backbone(c, h, h)
    if code == "SEATBAY":
        with k.part("harness_panel"):
            k.box((0, 1.25, c.fz + 0.006), (w - 0.14, 0.7, 0.012), "gunmetal", 0.008)
            for _ in range(rng.randint(2, 3)):
                x = rng.uniform(-w / 2 + 0.12, w / 2 - 0.12)
                k.box(
                    (x, 1.3, c.fz + 0.014),
                    (0.045, 0.5, 0.016),
                    rng.choice(["olive_khaki", "blue_cloth"]),
                    0.004,
                )
                k.box((x, 1.02, c.fz + 0.02), (0.06, 0.05, 0.026), "metal_grey", 0.006)
                c.log("belt", x / w, 1.2)
            k.box(
                (rng.uniform(-0.1, 0.1), 1.5, c.fz + 0.014), (0.2, 0.12, 0.016), "alert_red", 0.004
            )  # emergency pull
        stack_features(c, code, 0.2, 0.9)
    else:
        stack_features(c, code, 0.2, h - 0.2)


CODE_H = {
    "MACH": 1.9,
    "COMMS": 1.9,
    "PNL": 1.9,
    "VENT": 1.9,
    "MACHT": 2.6,
    "LKRT": 2.6,
    "LKRH": 1.9,
    "SEATBAY": 1.9,
}


def build_bay(code: str, w: float, seed: int):
    k = bk.Kit()
    rng = random.Random(seed)
    depth = plan.UNITS[code][4]
    c = Ctx(k, w, depth, rng)
    if code in ("SYS", "TAC"):
        desk_bay(c, False)
    elif code == "CONW":
        desk_bay(c, True)
    elif code == "CAB":  # drawer cabinet under overhead lockers
        backbone(c, 0.96, 2.6)
        stack_features(c, "CAB", 0.15, 0.9)
        with k.part("worktop"):
            k.box((0, 0.99, 0.0), (w + 0.02, 0.04, depth + 0.04), "metal_grey", 0.012)
        overhead(c)
    elif code in ("LKRH", "SEATBAY"):
        shallow_bay(c, code, CODE_H[code])
    else:
        tall_bay(c, code, CODE_H[code])
    return k, c


def similarity(a: set, b: set) -> float:
    return len(a & b) / max(1, len(a | b))


def bay_list():
    out = []
    for run, (_, _, _, bays) in plan.RUNS.items():
        ids = []
        for i, (code, w) in enumerate(bays):
            if code.startswith("STN") or code == "GAP":
                continue
            ids.append((f"{slug(run)}_{i}", code, round(w, 3)))
        out.append(ids)
    return out


def build_all(mats: dict) -> dict:
    manifest = {}
    report = []
    for run_bays in bay_list():
        prev: list[set] = []
        for bid, code, w in run_bays:
            seed = sum(ord(ch) * (i + 3) for i, ch in enumerate(bid))
            best = None
            for attempt in range(60):
                k, c = build_bay(code, w, seed + attempt * 101)
                worst = max([similarity(c.sig, s) for s in prev] or [0.0])
                if best is None or worst < best[0]:
                    best = (worst, k, c)
                if worst <= MAX_NEIGHBOUR_SIMILARITY:
                    break
            worst, k, c = best
            prev.append(c.sig)
            report.append((worst, bid))
            manifest[f"prop_bridge_bay_{bid}"] = emit(f"bay_{bid}", k, mats)
    report.sort(reverse=True)
    print("bay neighbour similarity (worst first):", [(f"{s:.2f}", b) for s, b in report[:6]])
    over = [(round(s, 2), b) for s, b in report if s > MAX_NEIGHBOUR_SIMILARITY + 0.05]
    if over:
        raise SystemExit(f"bays too alike their neighbours: {over}")
    return manifest


def emit(name: str, k: bk.Kit, mats: dict) -> dict:
    floating = attach_check.find_floating([p[0] for p in k.parts], anchors=[0], eps=0.002)
    for i in floating:
        (lo, hi), mat_name, _ = k.parts[i]
        print(
            f"FLOATING in {name}: part '{k.tags[i]}' ({mat_name}) at x {lo[0]:.2f}..{hi[0]:.2f} y {lo[1]:.2f}..{hi[1]:.2f} z {lo[2]:.2f}..{hi[2]:.2f}"
        )
    if floating:
        raise SystemExit(f"{name}: {len(floating)} floating parts")
    root = bpy.data.objects.new(f"prop_bridge_{name}", None)
    bpy.context.scene.collection.objects.link(root)
    for mat, bm in k.b.items():
        me = bpy.data.meshes.new(f"{name}_{mat}")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = False
        me.materials.append(mats[mat])
        ob = bpy.data.objects.new(f"Part_{mat}", me)
        ob.parent = root
        bpy.context.scene.collection.objects.link(ob)
    return k.manifest()


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = nullfront_export.ensure_palette_materials()
    manifest = {}
    if MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text())
    manifest = {k: v for k, v in manifest.items() if not k.startswith("prop_bridge_bay_")}
    keep = {f"prop_bridge_bay_{b[0]}." for run in bay_list() for b in run}
    for f in (nullfront_export.MODEL_EXPORT_ROOT / "props").glob("prop_bridge_bay_*"):  # stale bays
        if not any(f.name.startswith(k) for k in keep):
            f.unlink()
    manifest.update(build_all(mats))
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    nullfront_export.export_scene(nullfront_export.default_out_dir(BLEND))
    MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
