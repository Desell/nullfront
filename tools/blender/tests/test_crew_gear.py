"""Tests for the dressed crew figure (art/blender/crew/crew_male_stylised_dressed_L2.blend). Needs bpy."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "blender" / "crew"))
BODY = ("body", "head", "hand_L", "hand_R", "foot_L", "foot_R")
GEAR = (
    "boot_L", "boot_R", "gauntlet_L", "gauntlet_R", "belt", "pouch_L", "pouch_R", "chest_plate", "chest_strip",
    "collar", "shoulder_pad_L", "shoulder_pad_R", "knee_pad_L", "knee_pad_R", "backpack", "backpack_strip",
)  # fmt: skip
TRI_CAP = 12000


class CrewGearTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bpy.ops.wm.open_mainfile(
            filepath=str(ROOT / "art/blender/crew/crew_male_stylised_dressed_L2.blend")
        )
        cls.objs = {o.name: o for o in bpy.data.objects if o.type == "MESH"}

    def test_parts_exist(self):
        for n in BODY + GEAR:
            self.assertIn(n, self.objs)

    def test_instanced_pairs_share_mesh(self):
        for a, b in (
            ("pouch_L", "pouch_R"),
            ("shoulder_pad_L", "shoulder_pad_R"),
            ("knee_pad_L", "knee_pad_R"),
        ):
            self.assertIs(self.objs[a].data, self.objs[b].data)

    def test_budget_materials_flat(self):
        total = 0
        for n in BODY + GEAR:
            o = self.objs[n]
            self.assertFalse(o.modifiers, n)
            self.assertTrue(all(not p.use_smooth for p in o.data.polygons), n)
            total += sum(len(p.vertices) - 2 for p in o.data.polygons)
        self.assertLessEqual(total, TRI_CAP)
        for n in GEAR:
            for m in self.objs[n].data.materials:
                self.assertTrue(m.name.startswith("pal_"), (n, m.name))

    def test_body_height_unchanged(self):
        zs = [
            (self.objs[n].matrix_world @ v.co).z for n in BODY for v in self.objs[n].data.vertices
        ]
        self.assertAlmostEqual(max(zs), 1.80, delta=0.01)


if __name__ == "__main__":
    unittest.main()
