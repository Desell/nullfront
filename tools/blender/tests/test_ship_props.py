"""Tests for the M1 ship interior props kit. Needs Blender's Python (bpy).

python -m unittest discover -s tools/blender/tests
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_ship_props  # noqa: E402
import nullfront_export  # noqa: E402

# Godot's glTF importer turns names ending in these into special nodes.
GODOT_IMPORT_HINTS = re.compile(
    r"[-_](col|colonly|convcolonly|navmesh|rigid|vehicle|wheel|occ|occonly|noimp)$"
)
MOVING_PARTS = {
    "prop_breaker": "breaker_handle",
    "prop_drive_lever": "lever_handle",
    "prop_valve": "valve_handwheel",
    "prop_push_button": "button_cap",
    "prop_cage_lamp": "lamp_bulb",
}


class ShipPropsKitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        make_ship_props.build_kit()
        cls.palette = nullfront_export.load_palette()
        cls.roots = nullfront_export.root_objects(bpy.context.scene)

    def test_every_prop_passes_validation_without_warnings(self) -> None:
        self.assertEqual(len(self.roots), len(make_ship_props.PROPS))
        for root in self.roots:
            report = nullfront_export.validate(root, self.palette)
            self.assertEqual(report.errors, [], root.name)
            self.assertEqual(report.warnings, [], root.name)

    def test_props_are_faceted(self) -> None:
        for obj in bpy.context.scene.objects:
            if obj.type == "MESH":
                self.assertFalse(any(p.use_smooth for p in obj.data.polygons), obj.name)

    def test_moving_parts_are_children_with_safe_names(self) -> None:
        for root_name, child_name in MOVING_PARTS.items():
            root = bpy.data.objects[root_name]
            self.assertIn(child_name, [c.name for c in root.children], root_name)
        for obj in bpy.context.scene.objects:
            self.assertIsNone(
                GODOT_IMPORT_HINTS.search(obj.name), f"{obj.name} ends in a Godot import hint"
            )

    def test_every_export_is_committed(self) -> None:
        out = nullfront_export.default_out_dir(make_ship_props.KIT_BLEND)
        for root in self.roots:
            self.assertTrue((out / f"{root.name}.glb").is_file(), root.name)


if __name__ == "__main__":
    unittest.main()
