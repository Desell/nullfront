"""Tests for the stylised crew base (art/blender/crew/crew_male_stylised_{L1,tunable}.blend). Needs bpy."""

from __future__ import annotations

import unittest
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
PARTS = ("body", "head", "hand_L", "hand_R", "foot_L", "foot_R")
TRI_CAP = 12000  # tools/perf/budgets.json "crew_"


def tris(o):
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return sum(len(p.vertices) - 2 for p in me.polygons)


class CrewStylisedTests(unittest.TestCase):
    def _open(self, name):
        bpy.ops.wm.open_mainfile(
            filepath=str(ROOT / "art" / "blender" / "crew" / f"crew_male_stylised_{name}.blend")
        )
        return {o.name: o for o in bpy.data.objects if o.type == "MESH"}

    def test_applied_variant(self):
        objs = self._open("L2")
        for part in PARTS:
            self.assertIn(part, objs)
        self.assertLessEqual(sum(tris(o) for o in objs.values()), TRI_CAP)
        zs = [(o.matrix_world @ v.co).z for o in objs.values() for v in o.data.vertices]
        self.assertAlmostEqual(min(zs), 0.0, delta=0.01)
        self.assertAlmostEqual(max(zs), 1.80, delta=0.01)
        for o in objs.values():
            self.assertFalse(o.modifiers, o.name)
            self.assertTrue(all(not p.use_smooth for p in o.data.polygons), o.name)

    def test_tunable_variant_has_decimate_per_part(self):
        objs = self._open("tunable")
        for part in PARTS:
            mods = [m for m in objs[part].modifiers if m.type == "DECIMATE"]
            self.assertEqual(len(mods), 1, part)
            self.assertEqual(mods[0].decimate_type, "COLLAPSE")
            self.assertLessEqual(mods[0].ratio, 1.0)
        self.assertLessEqual(sum(tris(o) for o in objs.values()), TRI_CAP)


if __name__ == "__main__":
    unittest.main()
