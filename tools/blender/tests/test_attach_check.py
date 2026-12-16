"""Tests for the floating-part check (tools/blender/attach_check.py).

python -m unittest discover -s tools/blender/tests
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import attach_check  # noqa: E402


def box(x: float, y: float, z: float, size: float = 1.0) -> attach_check.Box:
    return ((x, y, z), (x + size, y + size, z + size))


class FindFloatingTests(unittest.TestCase):
    def test_a_chain_of_touching_parts_is_attached(self) -> None:
        parts = [box(0, 0, 0), box(1, 0, 0), box(2, 0, 0)]
        self.assertEqual(attach_check.find_floating(parts, [0]), [])

    def test_a_handle_hovering_in_front_of_a_drawer_is_found(self) -> None:
        drawer = box(0, 0, 0)
        handle = ((0.3, 0.3, 1.05), (0.7, 0.4, 1.1))  # 5 cm gap
        self.assertEqual(attach_check.find_floating([drawer, handle], [0]), [1])

    def test_a_part_buried_in_its_parent_is_attached(self) -> None:
        parts = [box(0, 0, 0, 2.0), box(0.5, 0.5, 0.5, 0.2)]
        self.assertEqual(attach_check.find_floating(parts, [0]), [])

    def test_tolerance_closes_hairline_gaps(self) -> None:
        parts = [box(0, 0, 0), box(1.0015, 0, 0)]
        self.assertEqual(attach_check.find_floating(parts, [0]), [])


if __name__ == "__main__":
    unittest.main()
