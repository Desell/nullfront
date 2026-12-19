"""Tests for the crew EVA suit outfit (tools/blender/crew/make_crew_eva_L1.py). Needs Blender's Python (bpy).

python -m unittest discover -s tools/blender/tests
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import bpy

CREW = Path(__file__).resolve().parents[1] / "crew"
sys.path.insert(0, str(CREW))
import make_crew_eva_L1  # noqa: E402

TRI_CAP = 8000  # tools/perf/budgets.json "crew_"
MATERIAL_CAP = 8
PROVISIONAL_PALETTE = {
    "pal_amber",
    "pal_star_white",
    "pal_gunmetal",
    "pal_amber_glow",
    "pal_olive_khaki",
    "pal_metal_grey",
}
CORE_PARTS = {
    "helmet",
    "visor",
    "neck_ring",
    "antenna_L",
    "antenna_R",
    "chest_panel",
    "harness_strap_L",
    "harness_strap_R",
    "shoulder_pad_L",
    "shoulder_pad_R",
    "elbow_pad_L",
    "elbow_pad_R",
    "knee_pad_L",
    "knee_pad_R",
    "belt",
    "pouch_L",
    "pouch_R",
    "glove_L",
    "glove_R",
    "boot_L",
    "boot_R",
    "backpack_eva",
    "backpack_eva_frame",
    "backpack_eva_tank_L",
    "backpack_eva_nozzle_L",
    "torso",
    "pelvis",
    "arm_upper_L",
    "arm_lower_R",
    "leg_upper_L",
    "leg_lower_R",
}


class CrewEvaTest(unittest.TestCase):
    def build(self, sex: str) -> None:
        make_crew_eva_L1.build(str(CREW / f"crew_params_eva_{sex}.json"))
        self.params = json.loads((CREW / f"crew_params_eva_{sex}.json").read_text())

    def test_required_parts_exist_by_name(self) -> None:
        for sex in ("male", "female"):
            self.build(sex)
            names = {o.name for o in bpy.data.objects}
            self.assertFalse(CORE_PARTS - set(self.params["required_parts"]), sex)
            missing = set(self.params["required_parts"]) - names
            self.assertFalse(missing, f"{sex}: missing parts {sorted(missing)}")

    def test_budget_and_materials(self) -> None:
        for sex, height in (("male", 1.80), ("female", 1.70)):
            self.build(sex)
            stats = make_crew_eva_L1.stats()
            self.assertLess(stats["tris"], TRI_CAP, sex)
            self.assertLessEqual(stats["materials"], MATERIAL_CAP, sex)
            self.assertAlmostEqual(stats["z"][0], 0.0, places=3)
            self.assertAlmostEqual(stats["z"][1], height, delta=0.02, msg=sex)
            used = {
                m.name
                for o in bpy.data.objects
                if o.type == "MESH"
                for m in o.data.materials
                if not m.name.startswith("_")
            }
            self.assertTrue(used <= PROVISIONAL_PALETTE, used)

    def test_instanced_gear_shares_one_mesh(self) -> None:
        self.build("male")
        for kind in ("knee_pad", "elbow_pad", "shoulder_pad", "pouch", "thigh_pouch"):
            left, right = bpy.data.objects[f"{kind}_L"], bpy.data.objects[f"{kind}_R"]
            self.assertIs(left.data, right.data, kind)

    def test_scale_applied_and_helpers_prefixed(self) -> None:
        self.build("female")
        for o in bpy.data.objects:
            if o.type == "MESH" and not o.name.startswith("_"):
                self.assertEqual(tuple(round(s, 6) for s in o.scale), (1.0, 1.0, 1.0), o.name)
                self.assertEqual(
                    tuple(round(a, 6) for a in o.rotation_euler), (0.0, 0.0, 0.0), o.name
                )


if __name__ == "__main__":
    unittest.main()
