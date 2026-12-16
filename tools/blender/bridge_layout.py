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
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bridge_walls_plan as plan  # noqa: E402

DATA = Path(__file__).resolve().parents[2] / "data" / "ship" / "bridge_props.tres"
# The named parts of the shell trim (bridge_shell_trim.py).
TRIM_PARTS = [
    "baseboard", "ribs", "rails", "window_frames", "window_struts",
    "pipes", "ceiling_ribs", "cable_tray", "strip_lights", "door_frame",
    "sign_plate", "floor_plates",
]  # fmt: skip
Z0 = -14.0  # ship z of the bridge's aft wall (the plan's z = 0)
COLLIDER_H = {"SYS": 1.0, "TAC": 1.0, "CAB": 1.0, "CONW": 0.95, "MACH": 1.9, "COMMS": 1.9, "PNL": 1.9,
              "VENT": 1.9, "LKRH": 1.9, "SEATBAY": 1.9, "LKRT": 2.6, "MACHT": 2.6}  # fmt: skip
STATIONS = {"STNMAP": "console_port", "STNPLAN": "console_starboard", "STNHELM": "helm_console"}


def bay_id(run: str, i: int) -> str:
    return (
        re.sub(r"_+", "_", "".join(c if c.isalnum() else "_" for c in run.lower())).strip("_")
        + f"_{i}"
    )


def runs() -> list[dict]:
    """Every bay of every wall run: id, code, width, depth, centre (x, z in ship space) and yaw."""
    out = []
    for run, ((x0, z0), (x1, z1), (nx, nz), bays) in plan.RUNS.items():
        ln = math.hypot(x1 - x0, z1 - z0)
        ux, uz = (x1 - x0) / ln, (z1 - z0) / ln
        yaw = math.degrees(math.atan2(nx, nz))
        t = 0.0
        for i, (code, w) in enumerate(bays):
            if code == "GAP":
                t += w
                continue
            depth = plan.UNITS[code][4]
            m = t + w / 2
            out.append(
                {
                    "id": bay_id(run, i), "code": code, "w": round(w, 3), "depth": depth, "run": run,
                    "x": round(x0 + ux * m + nx * depth / 2, 3),
                    "z": round(Z0 + z0 + uz * m + nz * depth / 2, 3),
                    "yaw": round(yaw, 2),
                }
            )  # fmt: skip
            t += w
    return out


def placements() -> list[dict]:
    """Props the dressing node builds: the wall bays and the free-standing chairs and table."""
    out: list[dict] = []
    for b in runs():
        if b["code"] in STATIONS:
            continue
        out.append(
            {
                "id": b["id"], "model": "bay_" + b["id"], "x": b["x"], "z": b["z"], "yaw": b["yaw"],
                "size": (b["w"], COLLIDER_H[b["code"]], b["depth"]), "tag": "bay",
            }
        )  # fmt: skip
    for name, (x, z, _w, _d, yaw) in plan.FREE.items():
        pid = name.replace(" ", "_").replace("-", "")
        if "seat" in name:
            out.append({"id": "chair_" + pid, "model": "crew_chair", "x": x, "z": Z0 + z, "yaw": float(yaw),
                        "size": (0.4, 0.8, 0.4), "tag": "seat"})  # fmt: skip
        else:
            out.append({"id": "holo_table", "model": "holo_table", "x": x, "z": Z0 + z, "yaw": 0.0,
                        "size": (1.8, 0.95, 1.9), "tag": "table"})  # fmt: skip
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


def _fixed() -> list[dict]:
    """The three gameplay stations (ship.tscn keeps their nodes); same footprint as their bays."""
    out = []
    for b in runs():
        if b["code"] in STATIONS:
            out.append(
                {
                    "id": STATIONS[b["code"]],
                    "x": b["x"],
                    "z": b["z"],
                    "yaw": b["yaw"],
                    "size": (1.6, 1.0, 0.8),
                }
            )
    return out


FIXED = _fixed()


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
