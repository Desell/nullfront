"""Tests for the hand-built clay male base (tools/blender/crew/make_crew_clay_L1.py). Needs Blender's Python (bpy).

python -m unittest discover -s tools/blender/tests
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import bpy

CREW = Path(__file__).resolve().parents[1] / "crew"
sys.path.insert(0, str(CREW))
import make_crew_clay_L1  # noqa: E402

TRI_CAP = 12000  # tools/perf/budgets.json "crew_"


class CrewClayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.params = json.load(open(CREW / "crew_params_clay_L1.json"))
        make_crew_clay_L1.build(
            str(CREW / "crew_params_clay_L1.json"), str(Path(tempfile.mkdtemp()) / "clay.blend")
        )

    def test_required_parts_exist(self):
        for name in self.params["required_parts"]:
            self.assertIn(name, bpy.data.objects, name)

    def test_fingers_are_separate_from_body(self):
        for name in ("hand_L", "hand_R"):
            self.assertGreaterEqual(len(bpy.data.objects[name].data.polygons), 100)

    def test_budget_and_scale(self):
        tris = sum(
            len(o.data.polygons)
            for o in bpy.data.objects
            if o.type == "MESH" and not o.name.startswith("_")
        )
        self.assertLessEqual(tris, TRI_CAP)
        top = max(
            (o.matrix_world @ v.co).z
            for o in bpy.data.objects
            if o.type == "MESH" and not o.name.startswith("_")
            for v in o.data.vertices
        )
        self.assertAlmostEqual(top, 1.80, delta=0.01)

    def test_no_subdivision(self):
        for o in bpy.data.objects:
            self.assertFalse([m for m in o.modifiers if m.type == "SUBSURF"], o.name)


if __name__ == "__main__":
    unittest.main()
