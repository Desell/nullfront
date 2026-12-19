"""Checks the fitted provided-character blend when it is present in the scratch folder (it is never committed: licence unconfirmed)."""

from __future__ import annotations

import unittest
from pathlib import Path

import bpy

BLEND = Path("/run/media/michael/Code/_downloads/crew_bases/michael_fit/provided_L3.blend")
PARTS = ("body", "head", "hair", "beard", "hand_L", "hand_R", "foot_L", "foot_R")


@unittest.skipUnless(BLEND.exists(), "fitted provided asset is not in the scratch folder")
class ProvidedFitTests(unittest.TestCase):
    def test_parts_height_flat(self):
        bpy.ops.wm.open_mainfile(filepath=str(BLEND))
        objs = {
            o.name: o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("_")
        }
        for p in PARTS:
            self.assertIn(p, objs)
        zs = [
            v.co.z for n, o in objs.items() if n not in ("hair", "beard") for v in o.data.vertices
        ]
        self.assertAlmostEqual(min(zs), 0.0, delta=0.01)
        self.assertAlmostEqual(max(zs), 1.80, delta=0.02)  # the hair shell adds ~2 cm on top
        self.assertLessEqual(
            sum(len(p.vertices) - 2 for o in objs.values() for p in o.data.polygons), 12000
        )
        for o in objs.values():
            self.assertTrue(all(not p.use_smooth for p in o.data.polygons), o.name)
            for m in o.data.materials:
                self.assertTrue(m.name.startswith("pal_"), m.name)
                self.assertEqual(m.metallic, 0.0)


if __name__ == "__main__":
    unittest.main()
