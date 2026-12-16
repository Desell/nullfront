"""Where the bridge props go (docs/art/BRIDGE_ROOM_BRIEF.md). Pure Python, no bpy.

Placements are worked out from the bridge outline (ship_bridge_spec.py) so they follow
the hull. `python3 tools/blender/bridge_layout.py` writes data/ship/bridge_props.tres,
which the game reads (collision and visuals are separate fields there); the test in
tools/blender/tests/test_bridge_layout.py checks overlaps, walkways and the window rule.

Yaw is Godot's rotation about +Y in degrees: a prop's local +Z (the side people use)
points to (sin yaw, cos yaw) in (x, z). Chairs face their local -Z.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ship_bridge_spec as spec  # noqa: E402

DATA = Path(__file__).resolve().parents[2] / "data" / "ship" / "bridge_props.tres"
# The named parts of the shell trim (bridge_shell_trim.py).
TRIM_PARTS = [
    "baseboard", "ribs", "rails", "window_frames", "window_struts", "overhead_lockers",
    "pipes", "ceiling_ribs", "cable_tray", "duct", "strip_lights", "door_frame",
    "sign_plate", "floor_plates",
]  # fmt: skip
GAP = 0.035  # clearance between a wall and the back of a console


def inward_yaw(edge_index: int) -> float:
    _, _, _, _, n = spec.edge(edge_index)
    return math.degrees(math.atan2(-n[0], -n[1]))


def on_edge(edge_index: int, along: float, depth: float, shift: float = 0.0):
    """Centre of a wall prop (x, z) and its yaw: `along` the edge, half its depth + a gap in."""
    (x0, z0), _, t, _, n = spec.edge(edge_index)
    off = depth / 2 + GAP
    a = along + shift
    return (x0 + t[0] * a - n[0] * off, z0 + t[1] * a - n[1] * off), inward_yaw(edge_index)


# id, model name, (x, z), yaw, collider size (x, y, z), collider centre y
def placements() -> list[dict]:
    out: list[dict] = []

    def add(pid, model, pos, yaw, size, tag=""):
        out.append(
            {
                "id": pid,
                "model": model,
                "x": round(pos[0], 3),
                "z": round(pos[1], 3),
                "yaw": round(yaw, 2),
                "size": size,
                "tag": tag,
            }
        )

    # seats: pilot and co-pilot behind the helm, one behind each station bank
    add("chair_pilot", "crew_chair", (-0.8, -22.3), 0.0, (0.4, 0.8, 0.4), "seat")
    add("chair_copilot", "crew_chair", (0.8, -22.3), 0.0, (0.4, 0.8, 0.4), "seat")
    add("chair_star_map", "crew_chair", (-1.88, -22.09), 25.0, (0.4, 0.8, 0.4), "seat")
    add("chair_planner", "crew_chair", (1.88, -22.09), -25.0, (0.4, 0.8, 0.4), "seat")
    add("holo_table", "holo_table", (0.0, -26.4), 0.0, (1.8, 0.95, 1.8), "table")
    # window-sill runs (heights stay under the 1.0 m sill)
    p, yw = on_edge(1, 2.0, 0.45)
    add("wall_console_port_aft", "wall_console_long", p, yw, (3.2, 0.95, 0.45), "sill")
    p, yw = on_edge(7, 2.0, 0.45)
    add("wall_console_starboard_aft", "wall_console_long", p, yw, (3.2, 0.95, 0.45), "sill")
    p, yw = on_edge(3, 1.15, 0.45)
    add("wall_console_port_fore", "wall_console_short", p, yw, (2.0, 0.95, 0.45), "sill")
    p, yw = on_edge(5, 1.77, 0.45)
    add("wall_console_starboard_fore", "wall_console_short", p, yw, (2.0, 0.95, 0.45), "sill")
    p, yw = on_edge(4, 1.6, 0.5)
    add("nose_station", "nose_station", p, yw, (3.0, 1.0, 0.5), "nose")
    # aft wall (outline edge 9, door in the middle)
    add("aft_console_shelf", "aft_console_shelf", (-2.9, -14.265), 180.0, (1.6, 2.2, 0.45), "aft")
    add("storage_locker", "storage_locker", (2.9, -14.28), 180.0, (1.2, 2.1, 0.5), "aft")
    return out


def corners(p: dict, size=None) -> list[tuple[float, float]]:
    """Footprint corners (x, z) of a placement's collider."""
    sx, _, sz = size or p["size"]
    c, s = math.cos(math.radians(p["yaw"])), math.sin(math.radians(p["yaw"]))
    pts = []
    for lx, lz in ((-sx / 2, -sz / 2), (sx / 2, -sz / 2), (sx / 2, sz / 2), (-sx / 2, sz / 2)):
        pts.append((p["x"] + lx * c + lz * s, p["z"] - lx * s + lz * c))
    return pts


def _axes(pts):
    out = []
    for i in range(4):
        (x0, z0), (x1, z1) = pts[i], pts[(i + 1) % 4]
        n = (z0 - z1, x1 - x0)
        ln = math.hypot(*n) or 1.0
        out.append((n[0] / ln, n[1] / ln))
    return out


def overlap(a: list, b: list, margin: float = 0.0) -> bool:
    """Separating axis test on two convex quads; `margin` demands that much clear space."""
    for ax in _axes(a) + _axes(b):
        pa = [ax[0] * x + ax[1] * z for x, z in a]
        pb = [ax[0] * x + ax[1] * z for x, z in b]
        if max(pa) + margin <= min(pb) or max(pb) + margin <= min(pa):
            return False
    return True


FIXED = [  # existing stations (ship.tscn): id, x, z, yaw, collider size
    {"id": "helm_console", "x": 0.0, "z": -23.4, "yaw": 0.0, "size": (1.6, 1.0, 0.8)},
    {"id": "console_port", "x": -2.3, "z": -23.0, "yaw": 25.0, "size": (1.6, 1.0, 0.8)},
    {"id": "console_starboard", "x": 2.3, "z": -23.0, "yaw": -25.0, "size": (1.6, 1.0, 0.8)},
]


def to_tres(items: list[dict]) -> str:
    lines = [
        '[gd_resource type="Resource" script_class="BridgeDressingData" format=3]',
        "",
        "; Generated by tools/blender/bridge_layout.py: edit that file, not this one.",
        "",
        '[ext_resource type="Script" path="res://systems/ship/bridge_dressing_data.gd" id="1_data"]',
        '[ext_resource type="Script" path="res://systems/ship/bridge_prop.gd" id="2_prop"]',
    ]
    models = sorted({p["model"] for p in items})
    for m in models:
        lines.append(
            f'[ext_resource type="PackedScene" path="res://assets/models/props/prop_bridge_{m}.glb" id="m_{m}"]'
        )
    lines.append("")
    for p in items:
        sx, sy, sz = p["size"]
        lines += [
            f'[sub_resource type="Resource" id="P_{p["id"]}"]',
            'script = ExtResource("2_prop")',
            f'id = &"{p["id"]}"',
            f'model = ExtResource("m_{p["model"]}")',
            f"position = Vector3({p['x']}, 0, {p['z']})",
            f"yaw_degrees = {p['yaw']}",
            f"collider_size = Vector3({sx}, {sy}, {sz})",
            f'role = &"{p["tag"]}"',
            "",
        ]
    refs = ", ".join(f'SubResource("P_{p["id"]}")' for p in items)
    lines += [
        "[resource]",
        'script = ExtResource("1_data")',
        f'props = Array[ExtResource("2_prop")]([{refs}])',
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    DATA.write_text(to_tres(placements()))
    print(f"wrote {DATA}")


if __name__ == "__main__":
    main()
