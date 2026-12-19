"""Tests for the planar crew body (art/blender/crew/crew_male_planar_{L3,tunable}.blend). Needs bpy."""

from __future__ import annotations

import unittest
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
PARTS = ("body", "head", "hair", "beard", "hand_L", "hand_R", "foot_L", "foot_R")
TRI_CAP = 12000
RANGES = {
    "body": (250, 600),
    "head": (150, 300),
    "hand_L": (40, 80),
    "hand_R": (40, 80),
    "foot_L": (60, 120),
    "foot_R": (60, 120),
}


def tris(o):
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return sum(len(p.vertices) - 2 for p in me.polygons)


class CrewPlanarTests(unittest.TestCase):
    def _open(self, name):
        bpy.ops.wm.open_mainfile(
            filepath=str(ROOT / "art" / "blender" / "crew" / f"crew_male_planar_{name}.blend")
        )
        return {o.name: o for o in bpy.data.objects if o.type == "MESH"}

    def test_applied(self):
        objs = self._open("L3")
        for p in PARTS:
            self.assertIn(p, objs)
        for p, (lo, hi) in RANGES.items():
            self.assertTrue(lo <= tris(objs[p]) <= hi, (p, tris(objs[p])))
        self.assertLessEqual(sum(tris(o) for o in objs.values()), TRI_CAP)
        zs = [(o.matrix_world @ v.co).z for o in objs.values() for v in o.data.vertices]
        self.assertAlmostEqual(min(zs), 0.0, delta=0.01)
        self.assertAlmostEqual(max(zs), 1.80, delta=0.02)
        for o in objs.values():
            self.assertFalse(o.modifiers, o.name)
            self.assertTrue(all(not p.use_smooth for p in o.data.polygons), o.name)

    def test_tunable_exposes_decimate(self):
        objs = self._open("tunable")
        for p in PARTS:
            kinds = {m.name: m.decimate_type for m in objs[p].modifiers}
            self.assertEqual(kinds, {"Simplify": "COLLAPSE", "Planar": "DISSOLVE"}, p)


if __name__ == "__main__":
    unittest.main()
