"""The style bay is built from real, attached parts (tools/blender/make_ship_style_bay.py).

python -m unittest discover -s tools/blender/tests
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import attach_check  # noqa: E402
import make_ship_style_bay as bay  # noqa: E402


class StyleBayTests(unittest.TestCase):
    def test_no_part_floats_free_of_the_rest_of_the_model(self) -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        acc = bay.Acc()
        bay.build(acc)
        floating = attach_check.find_floating([p[0] for p in acc.parts], anchors=[0], eps=0.002)
        report = [f"build() line {acc.parts[i][2]}: {acc.parts[i][1]}" for i in floating]
        self.assertEqual(floating, [], "floating parts:\n" + "\n".join(report))


if __name__ == "__main__":
    unittest.main()
