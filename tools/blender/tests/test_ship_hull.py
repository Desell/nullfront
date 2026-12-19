"""Hull windows match the ship layout. Needs Blender's Python (bpy).

python -m unittest discover -s tools/blender/tests
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_ship_hull  # noqa: E402
import ship_bridge_spec  # noqa: E402
import nullfront_export  # noqa: E402


class ShipHullWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = nullfront_export.ensure_palette_materials()
        cls.spaces = make_ship_hull.load_layout()
        cls.wells = make_ship_hull.window_wells(cls.spaces) + make_ship_hull.bridge_wells()
        part = make_ship_hull.Part("Hull", mats)
        make_ship_hull.model_hull(part)
        cls.obj = part.build(None)
        make_ship_hull.cut(cls.obj, cls.wells)

    def test_layout_bridge_outline_matches_the_bridge_model(self) -> None:
        text = make_ship_hull.LAYOUT.read_text()
        nums = re.search(r"outline = PackedVector2Array\((.*?)\)", text).group(1).split(",")
        pts = [(float(nums[i]), float(nums[i + 1])) for i in range(0, len(nums), 2)]
        self.assertEqual(pts, [tuple(p) for p in ship_bridge_spec.OUTLINE])

    def test_every_layout_window_has_a_well(self) -> None:
        count = sum(len(sp["windows"]) for sp in self.spaces) + len(ship_bridge_spec.WINDOWS)
        self.assertGreaterEqual(count, 8)
        self.assertEqual(len(self.wells), count)

    def test_hull_skin_is_open_at_every_window(self) -> None:
        # Shoot a ray out of the middle of each window: it must leave the hull.
        for well in self.wells:
            lo, hi, ax = well["lo"], well["hi"], well["axis"]
            mid = [(lo[i] + hi[i]) / 2 for i in range(3)]
            mid[ax] = well["cap"]
            direction = [0.0, 0.0, 0.0]
            direction[ax] = 1.0 if mid[ax] < (lo[ax] + hi[ax]) / 2 else -1.0
            origin = Vector((mid[0], -mid[2], mid[1]))  # Godot -> Blender
            d = Vector((direction[0], -direction[2], direction[1]))
            hit, loc, nrm, idx = self.obj.ray_cast(origin, d, distance=hi[ax] - lo[ax])
            self.assertFalse(
                hit,
                f"hull blocks the window well at {lo}..{hi} at {tuple(loc)} n={tuple(nrm)} face {[tuple(round(c, 2) for c in (self.obj.data.vertices[i].co.x, self.obj.data.vertices[i].co.z, -self.obj.data.vertices[i].co.y)) for i in self.obj.data.polygons[idx].vertices]}",
            )


if __name__ == "__main__":
    unittest.main()
