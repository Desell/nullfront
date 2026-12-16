"""Bridge placements: no overlaps, clear walkways, windows stay clear. Pure Python.

python -m unittest discover -s tools/blender/tests
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bridge_layout as bl  # noqa: E402
import bridge_walls_plan as plan  # noqa: E402
import ship_bridge_spec as spec  # noqa: E402

MANIFEST = Path(__file__).resolve().parents[3] / "assets" / "models" / "props" / "bridge_parts.json"

# The required real parts of each prop (docs/art/BRIDGE_ROOM_BRIEF.md): looked up by name.
REQUIRED = {
    "helm_console": [
        "plinth",
        "body",
        "deck",
        "riser",
        "screen_housing",
        "screen_bezel",
        "screen_glass",
        "flight_stick",
        "throttle",
        "keyboard",
        "button_strip",
        "gauges",
        "vents",
        "hazard_strip",
        "cables",
    ],
    "station_bank_star_map": [
        "plinth",
        "body",
        "deck",
        "screen_housing",
        "keyboard",
        "trackball",
        "switch_bank",
    ],
    "station_bank_planner": [
        "plinth",
        "body",
        "deck",
        "screen_housing",
        "fader_strip",
        "hazard_lever_plate",
        "planner_lever",
        "button_bank",
    ],
    "crew_chair": [
        "floor_disc",
        "post",
        "seat_pan",
        "back",
        "headrest",
        "armrest_l",
        "armrest_r",
        "belt",
    ],
    "holo_table": [
        "foot",
        "column",
        "cap",
        "glass_field",
        "lip",
        "grid",
        "hologram",
        "control_pad",
    ],
    "wall_console_long": ["plinth", "body", "deck", "screen_0", "keyboard", "switch_bank_0"],
    "wall_console_short": ["plinth", "body", "deck", "screen_0", "keyboard"],
    "nose_station": ["plinth", "body", "deck", "main_screen", "jump_lever", "switch_bank_left"],
    "aft_console_shelf": [
        "plinth",
        "body",
        "deck",
        "screen_0",
        "shelf_back",
        "shelves",
        "binders",
        "mug",
        "plant",
    ],
    "storage_locker": ["plinth", "body", "doors", "handles", "label"],
}


class BridgeLayoutTests(unittest.TestCase):
    def test_wall_runs_add_up_to_their_walls(self) -> None:
        self.assertEqual(plan.check(), [])

    def test_nothing_overlaps(self) -> None:
        items = bl.placements() + bl.FIXED
        for a, b in combinations(items, 2):
            self.assertFalse(
                bl.overlap(bl.corners(a), bl.corners(b), -0.03), f"{a['id']} overlaps {b['id']}"
            )

    def test_seats_have_room(self) -> None:
        items = bl.placements()
        seats = [p for p in items if p.get("tag") == "seat"]
        self.assertEqual(len(seats), 4, "four players, four seats")
        for s in seats:
            for o in (p for p in items if p.get("tag") in ("seat", "table") and p is not s):
                self.assertFalse(
                    bl.overlap(bl.corners(s), bl.corners(o), 0.3), f"{s['id']} / {o['id']}"
                )

    def test_everything_is_inside_the_room(self) -> None:
        poly = spec.outer_outline(0.03)
        for p in bl.placements() + bl.FIXED:
            for x, z in bl.corners(p):
                self.assertTrue(
                    _inside(poly, x, z), f"{p['id']} corner ({x:.2f}, {z:.2f}) outside the outline"
                )

    def test_door_stays_clear(self) -> None:
        threshold = [(-0.9, -14.0), (0.9, -14.0), (0.9, -15.0), (-0.9, -15.0)]
        for p in bl.placements() + bl.FIXED:
            self.assertFalse(bl.overlap(threshold, bl.corners(p)), f"{p['id']} blocks the door")

    def test_bulkhead_opening_stays_clear(self) -> None:
        gap = [(-0.85, -19.0), (0.85, -19.0), (0.85, -20.0), (-0.85, -20.0)]
        for p in bl.placements() + bl.FIXED:
            self.assertFalse(bl.overlap(gap, bl.corners(p)), f"{p['id']} blocks the bulkhead door")

    def test_every_prop_has_its_required_parts(self) -> None:
        manifest = json.loads(MANIFEST.read_text())
        bay_parts = ["plinth", "body", "back_panel"]
        models = {p["model"] for p in bl.placements()} | {
            "helm_console",
            "station_bank_star_map",
            "station_bank_planner",
        }
        self.assertGreaterEqual(len([m for m in models if m.startswith("bay_")]), 30)
        for model in sorted(models):
            parts = manifest.get(f"prop_bridge_{model}", {})
            self.assertTrue(parts, f"prop_bridge_{model} is missing from the manifest")
            for name in bay_parts if model.startswith("bay_") else REQUIRED[model]:
                self.assertIn(name, parts, f"prop_bridge_{model} has no part '{name}'")


class BridgeStationTests(unittest.TestCase):
    def test_ship_scene_stations_match_the_plan(self) -> None:
        """ship.tscn holds the three station transforms by hand; they must sit on the plan's bays."""
        text = (MANIFEST.parents[3] / "scenes" / "ship" / "ship.tscn").read_text()
        for f in bl.FIXED:
            node = {
                "helm_console": "HelmConsole",
                "console_port": "ConsolePort",
                "console_starboard": "ConsoleStarboard",
            }[f["id"]]
            m = re.search(rf'\[node name="{node}"[^\n]*\ntransform = Transform3D\(([^)]*)\)', text)
            self.assertIsNotNone(m, node)
            v = [float(t) for t in m.group(1).split(",")]
            self.assertAlmostEqual(v[9], f["x"], 2, f"{node} x")
            self.assertAlmostEqual(v[11], f["z"], 2, f"{node} z")

    def test_neighbouring_bays_differ(self) -> None:
        manifest = json.loads(MANIFEST.read_text())
        runs: dict[str, list] = {}
        for b in bl.runs():
            if not b["code"].startswith("STN") and b["code"] != "GAP":
                runs.setdefault(b["run"], []).append(b["id"])
        for ids in runs.values():
            for a, b in zip(ids, ids[1:], strict=False):
                ma, mb = manifest[f"prop_bridge_bay_{a}"], manifest[f"prop_bridge_bay_{b}"]
                self.assertNotEqual(ma, mb, f"{a} and {b} have identical parts")


class BridgeTrimTests(unittest.TestCase):
    def test_trim_has_its_named_parts(self) -> None:
        parts = json.loads(MANIFEST.read_text()).get("ship_bridge_trim", {})
        for name in bl.TRIM_PARTS:
            self.assertIn(name, parts, f"ship_bridge trim has no part '{name}'")


def _seg_dist(pt, a, b) -> float:
    ax, az, bx, bz = a[0], a[1], b[0], b[1]
    dx, dz = bx - ax, bz - az
    u = max(0.0, min(1.0, ((pt[0] - ax) * dx + (pt[1] - az) * dz) / (dx * dx + dz * dz)))
    return ((pt[0] - ax - u * dx) ** 2 + (pt[1] - az - u * dz) ** 2) ** 0.5


def _inside(poly, x: float, z: float) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % n]
        if (z0 > z) != (z1 > z) and x < (x1 - x0) * (z - z0) / (z1 - z0) + x0:
            inside = not inside
    return inside


if __name__ == "__main__":
    unittest.main()
