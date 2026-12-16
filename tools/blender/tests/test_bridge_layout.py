"""Bridge placements: no overlaps, clear walkways, windows stay clear. Pure Python.

python -m unittest discover -s tools/blender/tests
"""

from __future__ import annotations

import json
import sys
import unittest
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bridge_layout as bl  # noqa: E402
import ship_bridge_spec as spec  # noqa: E402

MANIFEST = Path(__file__).resolve().parents[3] / "assets" / "models" / "props" / "bridge_parts.json"

# The required real parts of each prop (docs/art/BRIDGE_ROOM_BRIEF.md): looked up by name.
REQUIRED = {
    "helm_console": [
        "plinth",
        "body",
        "front_panels",
        "deck",
        "riser",
        "crt_glass",
        "crt_bezel",
        "crt_housing",
        "flight_stick",
        "switch_bank",
        "keyboard",
        "knobs",
        "trim_lever",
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
    def test_nothing_overlaps_and_aisles_stay_open(self) -> None:
        items = bl.placements() + bl.FIXED
        for a, b in combinations(items, 2):
            self.assertFalse(
                bl.overlap(bl.corners(a), bl.corners(b), 0.0), f"{a['id']} overlaps {b['id']}"
            )
        seats = [p for p in items if p.get("tag") == "seat"]
        others = [p for p in items if p.get("tag") != "seat"]
        # 0.3 m between a seat and any other solid, so a player can slide past
        for s in seats:
            for o in others:
                if o["id"] in ("helm_console", "console_port", "console_starboard"):
                    continue  # chairs sit 1 m behind the consoles by design
                self.assertFalse(
                    bl.overlap(bl.corners(s), bl.corners(o), 0.3),
                    f"{s['id']} too close to {o['id']}",
                )

    def test_everything_is_inside_the_room(self) -> None:
        poly = spec.OUTLINE
        for p in bl.placements():
            for x, z in bl.corners(p):
                self.assertTrue(
                    _inside(poly, x, z), f"{p['id']} corner ({x:.2f}, {z:.2f}) outside the outline"
                )

    def test_door_aisle_is_clear(self) -> None:
        aisle = [(-0.6, -14.0), (0.6, -14.0), (0.6, -22.0), (-0.6, -22.0)]
        for p in bl.placements():
            self.assertFalse(bl.overlap(aisle, bl.corners(p)), f"{p['id']} blocks the door aisle")

    def test_window_sill_rule(self) -> None:
        # props whose footprint touches a lower window's wall zone must stay under the 1.0 m sill
        for p in bl.placements():
            if p["tag"] == "sill":
                self.assertLess(p["size"][1], 1.0)

    def test_every_prop_has_its_required_parts(self) -> None:
        manifest = json.loads(MANIFEST.read_text())
        models = {p["model"] for p in bl.placements()} | {
            "helm_console",
            "station_bank_star_map",
            "station_bank_planner",
        }
        for model in sorted(models):
            parts = manifest.get(f"prop_bridge_{model}", {})
            self.assertTrue(parts, f"prop_bridge_{model} is missing from the manifest")
            for name in REQUIRED[model]:
                self.assertIn(name, parts, f"prop_bridge_{model} has no part '{name}'")


class BridgeTrimTests(unittest.TestCase):
    def test_trim_has_its_named_parts(self) -> None:
        parts = json.loads(MANIFEST.read_text()).get("ship_bridge_trim", {})
        for name in bl.TRIM_PARTS:
            self.assertIn(name, parts, f"ship_bridge trim has no part '{name}'")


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
