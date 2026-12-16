"""Builds the bridge props (docs/art/BRIDGE_ROOM_BRIEF.md) and exports one .glb each.

Object briefs sit in each builder's docstring: what the real object is, its parts and
how they are fixed to each other. Every real part is added inside `kit.part(name)`;
the names land in assets/models/props/bridge_parts.json, which the tests read.

Conventions: Godot axes, metres, origin on the floor at the footprint centre, the side
people use faces +Z (chairs face -Z, like the crew facing the nose). Collision is NOT
here: it lives in data/ship/bridge_props.tres (the visual is swappable).

    blender -b --factory-startup --python-exit-code 1 -P tools/blender/make_bridge_props.py
    ... -- helm_console holo_table          # only these
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy  # must come before bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import attach_check  # noqa: E402
import bridge_kit as bk  # noqa: E402
import nullfront_export  # noqa: E402

BLEND = nullfront_export.BLENDER_SOURCE_ROOT / "props" / "prop_bridge_kit.blend"
MANIFEST = nullfront_export.MODEL_EXPORT_ROOT / "props" / "bridge_parts.json"

# ---------------------------------------------------------------------------
# Brief: helm console. A pilot's desk (1.6 x 0.8 x 1.0 m, sheet steel over a frame).
# Plinth, carcass with framed access panels, a sloped deck carrying a flight stick,
# a switch bank, a keyboard and a knob row; behind them a riser (the housing the
# screens grow from) with the main CRT (the game's DriveScreen label sits 1 cm in
# front of its glass at local z -0.17) and two small side CRTs.


def helm_console(k: bk.Kit) -> None:
    bk.cabinet_body(k, 1.6, 0.8, 0.96)
    bk.front_panels(k, 0.8, 0.4, 0.2, 0.86)
    with k.part("deck"):
        d = bk.deck_slab(k, 0.085, 0.99, 1.6, 0.58, 0.05, 10.0)
        k.box((0, 0.975, 0.38), (1.5, 0.035, 0.06), "gunmetal", 0.01)  # front lip
    with k.part("riser"):
        k.box((0, 1.075, -0.3), (1.56, 0.2, 0.2), "metal_grey", 0.02)
        k.box((0, 1.19, -0.3), (1.46, 0.03, 0.18), "gunmetal", 0.01)
        for sx in (-1, 1):
            k.box((sx * 0.79, 1.12, -0.3), (0.035, 0.14, 0.2), "panel_light", 0.01)
    bk.crt(k, 0.0, 1.22, -0.15, 0.82, 0.42, 0.22)
    for sx in (-1, 1):
        bk.crt(k, sx * 0.64, 1.3, -0.2, 0.26, 0.22, 0.12)
    bk.stick(k, d, 0.0, 0.2)
    bk.switch_bank(k, d, -0.5, 0.2, 5, 2)
    bk.keys(k, d, 0.48, 0.22, 7, 3)
    bk.knobs(k, d, 0.5, 0.0, 3)
    bk.knobs(k, d, -0.5, 0.25, 2, "knobs_left")
    bk.lever(k, d, -0.22, 0.1, name="trim_lever")
    with k.part("kick_vent"):
        bk.vent(k, -0.45, 0.12, 0.405, 0.4, 0.1, 4)
    bk.hex_bolts(
        k, [(-0.77, 0.9, 0.405), (0.77, 0.9, 0.405), (-0.77, 0.25, 0.405), (0.77, 0.25, 0.405)]
    )


# Brief: station bank (star map and planner). Same desk carcass; a wide screen housing at
# the back whose front face is where the game's Console screen and gunmetal bezel sit
# (local z -0.2). Star map: keyboard + trackball + switch bank. Planner: fader strip,
# knobs, hazard-striped lever plate and button banks (concept 02).


def station_bank(k: bk.Kit, kind: str) -> None:
    bk.cabinet_body(k, 1.6, 0.8, 0.96)
    bk.front_panels(k, 0.8, 0.4, 0.2, 0.86)
    with k.part("deck"):
        d = bk.deck_slab(k, 0.12, 0.99, 1.6, 0.56, 0.05, 12.0)
        k.box((0, 0.975, 0.38), (1.5, 0.035, 0.06), "gunmetal", 0.01)
    with k.part("screen_housing"):
        k.box((0, 1.225, -0.3), (1.52, 0.5, 0.2), "gunmetal", 0.02)
        for sx in (-1, 1):  # cheeks that frame the screen
            k.box((sx * 0.775, 1.23, -0.27), (0.06, 0.5, 0.26), "panel_light", 0.012)
        k.box((0, 1.48, -0.28), (1.6, 0.04, 0.3), "panel_light", 0.012)  # cap
        for i in range(4):
            k.box((-0.6 + i * 0.07, 1.1, -0.405), (0.04, 0.12, 0.01), "hazard_black", 0.0)
    if kind == "star_map":
        bk.keys(k, d, -0.35, 0.22, 9, 3)
        with k.part("trackball"):
            d.box(k, 0.2, 0.2, (0.14, 0.03, 0.14), "gunmetal", 0.006, 0.006)
            d.cyl(k, 0.2, 0.2, 0.05, 0.07, "cream_plastic", 8, 0.02)
        bk.switch_bank(k, d, 0.52, 0.16, 4, 3)
        bk.knobs(k, d, 0.0, 0.24, 4)
    else:
        bk.faders(k, d, -0.45, 0.12, 5)
        bk.knobs(k, d, 0.0, 0.24, 3)
        bk.switch_bank(k, d, 0.15, 0.14, 3, 3, "button_bank")
        with k.part("hazard_lever_plate"):
            d.box(k, 0.58, 0.1, (0.28, 0.02, 0.3), "hazard_yellow", 0.006, 0.006)
            for i in range(3):
                d.box(k, 0.58, 0.0 + i * 0.1, (0.28, 0.024, 0.04), "hazard_black", 0.006, 0.0)
        bk.lever(k, d, 0.58, 0.12, 0.16, "alert_red", "planner_lever")
    bk.hex_bolts(
        k, [(-0.77, 0.9, 0.405), (0.77, 0.9, 0.405), (-0.77, 0.25, 0.405), (0.77, 0.25, 0.405)]
    )


# Brief: crew chair. A fixed bolted-down swivel seat: floor disc, post, seat pan with a
# cushion on a mounting plate, back (leaned 8 deg), headrest, two armrests on posts with
# small control boxes, a lap belt. Faces -Z (toward the nose).


def crew_chair(k: bk.Kit) -> None:
    with k.part("floor_disc"):
        k.cyl((0, 0, 0), (0, 0.04, 0), 0.26, "gunmetal", 8, bevel=0.008)
    with k.part("post"):
        k.cyl((0, 0.03, 0), (0, 0.49, 0), 0.05, "metal_grey", 8)
        k.cyl((0, 0.2, 0), (0, 0.26, 0), 0.075, "gunmetal", 8)  # collar
    with k.part("seat_pan"):
        k.box((0, 0.485, 0), (0.46, 0.04, 0.42), "gunmetal", 0.012)  # mounting plate
        k.box((0, 0.535, 0.0), (0.5, 0.07, 0.46), "olive_khaki", 0.03)
        k.box((0, 0.575, -0.02), (0.44, 0.03, 0.38), "blue_cloth", 0.02)
    with k.part("back"):
        k.box((0, 0.89, 0.255), (0.5, 0.62, 0.08), "olive_khaki", 0.03, rot=(8, 0, 0))
        k.box((0, 0.89, 0.205), (0.42, 0.52, 0.03), "blue_cloth", 0.02, rot=(8, 0, 0))
        k.box((0, 0.6, 0.235), (0.36, 0.12, 0.06), "gunmetal", 0.012)  # back mount
        k.cyl((0, 0.56, 0.25), (0, 0.66, 0.255), 0.035, "gunmetal", 6)
    with k.part("headrest"):
        k.box((0, 1.28, 0.31), (0.3, 0.2, 0.08), "olive_khaki", 0.025, rot=(8, 0, 0))
        k.box((0, 1.28, 0.265), (0.25, 0.15, 0.03), "blue_cloth", 0.015, rot=(8, 0, 0))
        k.box((0, 1.18, 0.295), (0.08, 0.1, 0.05), "gunmetal", 0.01)  # headrest stem
    for sx in (-1, 1):
        with k.part("armrest_l" if sx < 0 else "armrest_r"):
            x = sx * 0.3
            k.box((x, 0.62, 0.06), (0.04, 0.2, 0.06), "gunmetal", 0.008)  # support post
            k.box((x, 0.72, -0.02), (0.07, 0.05, 0.38), "olive_khaki", 0.015)
            k.box((x, 0.755, -0.1), (0.06, 0.03, 0.12), "gunmetal", 0.008)  # control box
            k.box((x, 0.775, -0.1), (0.025, 0.015, 0.025), "amber", 0.003)
            k.box(
                (sx * 0.275, 0.6, 0.075), (0.09, 0.2, 0.07), "gunmetal", 0.008
            )  # side bracket to seat
    with k.part("belt"):
        for sx in (-1, 1):
            k.box((sx * 0.17, 0.592, 0.0), (0.045, 0.012, 0.44), "rust_orange", 0.003)
        k.box((0, 0.595, -0.19), (0.1, 0.03, 0.04), "metal_grey", 0.006)  # buckle


# Brief: holo table. An octagonal chart table (1.8 m across, 0.95 m high): stepped floor
# plates bolted down, a column, a flared cap, a glowing glass field framed by a raised lip,
# grid lines and a small hologram of the system held by tether lines, and a control pad
# on the +Z edge (sloped plate, small CRT, keys). Decoration only (brief 7).


def holo_table(k: bk.Kit) -> None:
    with k.part("foot"):
        bk.plate(k, 0, 0, 0.78, 0.78, "gunmetal", 0.0, 0.1, 0.22)
        bk.plate(k, 0, 0, 0.62, 0.62, "metal_grey", 0.09, 0.09, 0.2)
        for sx in (-1, 1):
            for sz in (-1, 1):
                k.box((sx * 0.66, 0.1, sz * 0.66), (0.05, 0.03, 0.05), "gunmetal", 0.0)
    with k.part("column"):
        bk.plate(k, 0, 0, 0.5, 0.5, "metal_grey", 0.17, 0.5, 0.16)
        for ang in range(0, 360, 90):
            k.box(
                (0.5 * math.cos(math.radians(ang)), 0.5, 0.5 * math.sin(math.radians(ang))),
                (0.04, 0.34, 0.04),
                "gunmetal",
                0.0,
                rot=(0, -ang, 0),
            )
    with k.part("cap"):
        bk.plate(k, 0, 0, 0.84, 0.84, "panel_light", 0.62, 0.22, 0.26)
    with k.part("glass_field"):
        bk.plate(k, 0, 0, 0.74, 0.74, "glass_teal", 0.84, 0.05, 0.22)
    with k.part("lip"):
        H, c, t = 0.88, 0.26, 0.07
        for sx in (-1, 1):
            k.box((sx * (H - t / 2), 0.93, 0), (t, 0.12, 2 * (H - c) + 0.06), "panel_light", 0.012)
            k.box((0, 0.93, sx * (H - t / 2)), (2 * (H - c) + 0.06, 0.12, t), "panel_light", 0.012)
        dl = c * math.sqrt(2) + 0.06
        for sx in (-1, 1):
            for sz in (-1, 1):
                a = 45 if sx * sz > 0 else -45
                k.box(
                    (sx * (H - c / 2 - t / 3), 0.93, sz * (H - c / 2 - t / 3)),
                    (dl, 0.12, t),
                    "panel_light",
                    0.012,
                    rot=(0, a, 0),
                )
    with k.part("grid"):
        for i in range(-3, 4):
            k.box((i * 0.2, 0.888, 0), (0.008, 0.01, 1.5), "teal_glow", 0.0)
            k.box((0, 0.888, i * 0.2), (1.5, 0.01, 0.008), "teal_glow", 0.0)
    with k.part("hologram"):
        k.cyl((0, 0.88, 0), (0, 0.96, 0), 0.07, "gunmetal", 8)  # projector lens
        k.cyl((0, 0.95, 0), (0, 1.14, 0), 0.004, "teal_glow", 4)
        k.ico((0, 1.17, 0), 0.07, "amber_glow")  # the star
        for x, z, y, r in (
            (0.3, 0.1, 1.06, 0.035),
            (-0.4, -0.2, 1.1, 0.045),
            (0.1, -0.45, 1.04, 0.03),
        ):
            k.cyl((x, 0.88, z), (x, y, z), 0.003, "teal_glow", 4)
            k.ico((x, y + r, z), r, "teal_glow")
    with k.part("control_pad"):
        k.box((0, 0.7, 0.86), (0.7, 0.22, 0.2), "metal_grey", 0.02)  # pad housing into the cap
        d = bk.Deck(0.76, 0.82, 22.0)
        k.box((0, 0.86, 0.9), (0.62, 0.05, 0.28), "gunmetal", 0.012, rot=(22, 0, 0))
        k.box((0.14, 0.905, 0.9), (0.3, 0.02, 0.18), "screen_green", 0.0, rot=(22, 0, 0))
        for i in range(3):
            k.box((-0.2 + i * 0.06, 0.9, 0.92), (0.04, 0.015, 0.04), "amber", 0.003, rot=(22, 0, 0))
        _ = d


# Brief: wall console run. A window-sill console: carcass 0.45 m deep, 0.86 m at the front
# to 0.95 m at the back (nothing higher: the windows start at 1.0 m), sloped deck with
# recessed CRTs, key rows and switch banks. `length` is the run length. Back face at z = -0.225.


def wall_console(k: bk.Kit, length: float, screens: int) -> None:
    hw = length / 2
    with k.part("plinth"):
        k.box((0, 0.045, 0), (length - 0.08, 0.09, 0.36), "gunmetal", 0.012)
    with k.part("body"):
        k.box((0, 0.46, 0), (length, 0.76, 0.45), "metal_grey", 0.02)
    bk.front_panels(k, hw, 0.225, 0.14, 0.78, max(2, round(length / 0.8)))
    with k.part("deck"):
        d = bk.deck_slab(k, 0.0, 0.9, length + 0.02, 0.5, 0.05, 14.0)
    span = length / (screens + 1)
    for i in range(screens):
        sx = -hw + span * (i + 1)
        with k.part(f"screen_{i}"):
            d.box(k, sx, -0.08, (0.5, 0.02, 0.3), "panel_light", 0.004, 0.006)
            d.box(k, sx, -0.08, (0.42, 0.024, 0.22), "screen_green", 0.004, 0.0)
        bk.keys(k, d, sx, 0.16, 8, 2)
    for i in range(screens + 1):
        bk.switch_bank(k, d, -hw + span * (i + 0.5), -0.05, 2, 2, f"switch_bank_{i}")
    with k.part("kick_vent"):
        bk.vent(k, -hw + 0.35, 0.12, 0.231, 0.4, 0.08, 3)


# Brief: nose station. The scanner/comms console on the nose wall: 3.0 m wide, 0.5 deep,
# nothing over 1.05 m so the canopy stays open. Big CRT in a bezel in the deck centre,
# switch banks, guarded emergency jump lever (visual only for now).


def nose_station(k: bk.Kit) -> None:
    with k.part("plinth"):
        k.box((0, 0.045, 0), (2.92, 0.09, 0.4), "gunmetal", 0.012)
    with k.part("body"):
        k.box((0, 0.46, 0), (3.0, 0.76, 0.5), "metal_grey", 0.02)
    bk.front_panels(k, 1.5, 0.25, 0.14, 0.78, 4)
    with k.part("deck"):
        d = bk.deck_slab(k, 0.0, 0.92, 3.02, 0.56, 0.05, 14.0)
    with k.part("main_screen"):
        d.box(k, 0.0, -0.02, (0.9, 0.025, 0.42), "panel_light", 0.004, 0.008)
        d.box(k, 0.0, -0.02, (0.78, 0.03, 0.32), "screen_green", 0.004, 0.0)
    bk.switch_bank(k, d, -0.9, 0.18, 5, 2, "switch_bank_left")
    bk.switch_bank(k, d, 0.9, 0.18, 5, 2, "switch_bank_right")
    bk.keys(k, d, -0.45, 0.2, 8, 2)
    bk.knobs(k, d, 0.45, 0.2, 3)
    bk.faders(k, d, -1.3, 0.1, 3, "fader_strip_left")
    with k.part("jump_lever"):
        d.box(k, 1.3, 0.1, (0.3, 0.02, 0.3), "hazard_yellow", 0.006, 0.006)
        for i in range(3):
            d.box(k, 1.3, -0.04 + i * 0.1, (0.3, 0.024, 0.04), "hazard_black", 0.006, 0.0)
        d.box(k, 1.3, 0.12, (0.1, 0.05, 0.1), "gunmetal", 0.006, 0.008)  # guard housing
        k.cyl(d.pt(1.3, 0.12, 0.05), d.pt(1.3, 0.06, 0.15), 0.014, "gunmetal", 6)
        k.cyl(d.pt(1.3, 0.06, 0.14), d.pt(1.3, 0.05, 0.19), 0.026, "alert_red", 6)
        for sx in (-1, 1):  # guard bars
            d.box(k, 1.3 + sx * 0.11, 0.06, (0.012, 0.1, 0.12), "metal_grey", 0.004, 0.003)


# Brief: aft wall console with a shelf above. A standing console (1.6 x 0.45 x 1.0, CRT
# and switches) with a wall-mounted open shelf (back panel, two boards on brackets) holding
# binders, a mug and a potted plant. Back face at z = -0.225.


def aft_console_shelf(k: bk.Kit) -> None:
    with k.part("plinth"):
        k.box((0, 0.045, 0), (1.52, 0.09, 0.36), "gunmetal", 0.012)
    with k.part("body"):
        k.box((0, 0.5, 0), (1.6, 0.84, 0.45), "metal_grey", 0.02)
    bk.front_panels(k, 0.8, 0.225, 0.14, 0.78, 2)
    with k.part("deck"):
        d = bk.deck_slab(k, 0.0, 0.94, 1.62, 0.5, 0.05, 14.0)
    with k.part("screen_0"):
        d.box(k, -0.3, -0.02, (0.5, 0.02, 0.32), "panel_light", 0.004, 0.006)
        d.box(k, -0.3, -0.02, (0.42, 0.024, 0.24), "screen_green", 0.004, 0.0)
    bk.switch_bank(k, d, 0.3, 0.1, 4, 2)
    bk.knobs(k, d, 0.3, 0.21, 3)
    with k.part("shelf_back"):
        k.box((0, 1.7, -0.2), (1.6, 0.9, 0.04), "gunmetal", 0.012)
        k.box((0, 1.15, -0.2), (1.6, 0.34, 0.07), "metal_grey", 0.012)  # joins the console
    with k.part("shelves"):
        for y in (1.5, 1.95):
            k.box((0, y, -0.11), (1.56, 0.035, 0.24), "wood_brown", 0.01)
            for sx in (-0.7, 0.0, 0.7):
                k.box((sx, y - 0.08, -0.17), (0.04, 0.13, 0.12), "gunmetal", 0.006)  # brackets
        for sx in (-1, 1):
            k.box((sx * 0.79, 1.7, -0.11), (0.03, 0.5, 0.24), "wood_brown", 0.008)
    with k.part("binders"):
        for i, m in enumerate(("book_red", "book_blue", "wood_brown", "book_blue", "book_red")):
            k.box(
                (-0.65 + i * 0.075, 1.5 + 0.0175 + 0.09, -0.12),
                (0.06, 0.18 - 0.02 * (i % 2), 0.17),
                m,
                0.005,
            )
    with k.part("mug"):
        k.cyl((0.4, 1.5175, -0.1), (0.4, 1.6, -0.1), 0.04, "cream_plastic", 8)
        k.box((0.45, 1.56, -0.1), (0.03, 0.05, 0.015), "cream_plastic", 0.003)
    with k.part("plant"):
        k.cyl((0.1, 1.9675, -0.1), (0.1, 2.05, -0.1), 0.06, "rust_orange", 8)
        k.ico((0.1, 2.14, -0.1), 0.1, "leaf_green")
    bk.hex_bolts(k, [(-0.77, 0.9, 0.23), (0.77, 0.9, 0.23)])


# Brief: suit locker / storage cabinet. 1.2 x 0.5 x 2.1: plinth, carcass, two framed doors
# with finger pockets and vents, handles on posts, a hazard label plate, a top cap. Back at -0.25.


def storage_locker(k: bk.Kit) -> None:
    with k.part("plinth"):
        k.box((0, 0.045, 0), (1.12, 0.09, 0.42), "gunmetal", 0.012)
    with k.part("body"):
        k.box((0, 1.05, 0), (1.2, 2.0, 0.5), "metal_grey", 0.02)
        k.box((0, 2.07, 0), (1.24, 0.06, 0.54), "panel_light", 0.012)
    with k.part("doors"):
        for sx in (-1, 1):
            cx = sx * 0.295
            k.box((cx, 1.08, 0.255), (0.56, 1.84, 0.03), "panel_light", 0.012)
            k.box((cx, 1.08, 0.272), (0.46, 1.74, 0.014), "metal_grey", 0.008)
            k.box((cx, 1.9, 0.282), (0.2, 0.04, 0.012), "gunmetal", 0.0)  # finger pocket
            bk.vent(k, cx, 1.62, 0.282, 0.34, 0.24, 6, "gunmetal")
        k.box((0, 1.08, 0.255), (0.03, 1.84, 0.03), "gunmetal", 0.004)  # seam
    with k.part("handles"):
        for sx in (-1, 1):
            bk.handle(k, (sx * 0.06, 1.1, 0.272), (0, 0, 1), (0, 1, 0), 0.22)
    with k.part("label"):
        k.box((-0.3, 1.25, 0.285), (0.2, 0.1, 0.01), "hazard_yellow", 0.0)
        k.box((0.3, 1.25, 0.285), (0.2, 0.1, 0.01), "hazard_black", 0.0)
    bk.hex_bolts(k, [(sx * 0.55, y, 0.275) for sx in (-1, 1) for y in (0.25, 1.95)])


PROPS: dict[str, dict] = {
    "helm_console": {"build": helm_console},
    "station_bank_star_map": {"build": lambda k: station_bank(k, "star_map")},
    "station_bank_planner": {"build": lambda k: station_bank(k, "planner")},
    "crew_chair": {"build": crew_chair},
    "holo_table": {"build": holo_table},
    "wall_console_long": {"build": lambda k: wall_console(k, 3.2, 2)},
    "wall_console_short": {"build": lambda k: wall_console(k, 2.0, 1)},
    "nose_station": {"build": nose_station},
    "aft_console_shelf": {"build": aft_console_shelf},
    "storage_locker": {"build": storage_locker},
}


def build_prop(name: str, mats: dict, root_parent=None):
    k = bk.Kit()
    PROPS[name]["build"](k)
    floating = attach_check.find_floating([p[0] for p in k.parts], anchors=[0], eps=0.002)
    for i in floating:
        (lo, hi), mat_name, _ = k.parts[i]
        print(
            f"FLOATING in {name}: part '{k.tags[i]}' ({mat_name}) at x {lo[0]:.2f}..{hi[0]:.2f}"
            f" y {lo[1]:.2f}..{hi[1]:.2f} z {lo[2]:.2f}..{hi[2]:.2f}"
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
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    names = argv or list(PROPS)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = nullfront_export.ensure_palette_materials()
    manifest = {}
    if MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text())
    for name in names:
        manifest[f"prop_bridge_{name}"] = build_prop(name, mats)
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    nullfront_export.export_scene(nullfront_export.default_out_dir(BLEND))
    MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
