"""Tests for the fitted free human bases (art/blender/crew/crew_male_base_{quaternius,mpfb}_L1.blend). Needs bpy."""

from __future__ import annotations

import unittest
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
PARTS = ("body", "head", "hand_L", "hand_R", "foot_L", "foot_R")
TRI_CAP = 12000  # tools/perf/budgets.json "crew_"


class CrewBaseTests(unittest.TestCase):
    def _open(self, name):
        bpy.ops.wm.open_mainfile(
            filepath=str(ROOT / "art" / "blender" / "crew" / f"crew_male_base_{name}_L1.blend")
        )
        return {o.name: o for o in bpy.data.objects if o.type == "MESH"}

    def test_each_base(self):
        for name in ("quaternius", "mpfb"):
            with self.subTest(base=name):
                objs = self._open(name)
                for part in PARTS:
                    self.assertIn(part, objs)
                tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs.values())
                self.assertLessEqual(tris, TRI_CAP)
                zs = [(o.matrix_world @ v.co).z for o in objs.values() for v in o.data.vertices]
                self.assertAlmostEqual(min(zs), 0.0, delta=0.01)
                self.assertAlmostEqual(max(zs), 1.80, delta=0.01)
                for o in objs.values():
                    self.assertFalse(o.modifiers, o.name)
                    self.assertAlmostEqual(o.scale.x, 1.0)
                    self.assertTrue(all(not p.use_smooth for p in o.data.polygons), o.name)


if __name__ == "__main__":
    unittest.main()
