"""Tests for the MVP ship kit builder (tools/blender/make_mvp_kit.py).

python -m unittest discover -s tools/blender/tests
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_mvp_kit  # noqa: E402
import nullfront_export  # noqa: E402

# Root name -> expected bounds (x, y, z) in metres, children included.
EXPECTED_SIZE = {
    "ship_wall_2m": (2.0, 0.22, 3.0),
    "ship_wall_viewport_2m": (2.0, 0.25, 3.0),
    "ship_door_2m": (2.0, 0.3, 3.0),
    "ship_floor_2m": (2.0, 2.0, 0.108),
    "ship_floor_grate_2m": (2.0, 2.0, 0.1),
    "ship_corridor_2m": (2.0, 2.0, 2.8),
}
EXPECTED_CHILDREN = {
    "ship_door_2m": {"door_leaf"},
    "prop_pilot_console": {
        "lever_throttle_l",
        "lever_throttle_r",
        "lever_emergency_jump",
        "yoke",
        "screen_nav",
        "screen_left",
        "screen_status",
        "screen_main",
        "screen_aux_l",
        "screen_right",
        "screen_aux_r",
        "screen_graph",
    },
    "prop_star_map_table": {"hologram"},
}


def _bounds(root: bpy.types.Object):
    points = []
    for part in (root, *root.children_recursive):
        if part.type == "MESH":
            points += [part.matrix_world @ v.co for v in part.data.vertices]
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    return lo, hi


class MvpKitTest(unittest.TestCase):
    def setUp(self) -> None:
        cls = self
        cls.palette = nullfront_export.load_palette()
        cls.roots: dict[str, bpy.types.Object] = {}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for builders in make_mvp_kit.ASSETS.values():
            for build in builders:
                root = build()
                cls.roots[root.name] = root
        bpy.context.view_layer.update()

    def test_every_asset_passes_export_validation_without_warnings(self) -> None:
        for name, root in self.roots.items():
            with self.subTest(name):
                report = nullfront_export.validate(root, self.palette)
                self.assertEqual(report.errors, [])
                self.assertEqual(report.warnings, [], "no void colours, under the triangle budget")

    def test_every_face_is_flat_shaded(self) -> None:
        for root in self.roots.values():
            for part in (root, *root.children_recursive):
                with self.subTest(part.name):
                    self.assertFalse(any(p.use_smooth for p in part.data.polygons))

    def test_kit_pieces_fit_the_2m_grid(self) -> None:
        for name, size in EXPECTED_SIZE.items():
            with self.subTest(name):
                lo, hi = _bounds(self.roots[name])
                for axis in range(3):
                    self.assertAlmostEqual(hi[axis] - lo[axis], size[axis], delta=0.011)
                # Centred on the origin in X and Y.
                self.assertAlmostEqual(lo[0] + hi[0], 0.0, places=3)
                self.assertAlmostEqual(lo[1] + hi[1], 0.0, places=3)

    def test_walls_and_props_sit_on_the_floor(self) -> None:
        for name, root in self.roots.items():
            if name.startswith(("ship_floor", "ship_corridor")):
                continue
            with self.subTest(name):
                lo, _ = _bounds(root)
                self.assertAlmostEqual(lo[2], 0.0, places=3)

    def test_floors_have_their_walking_surface_at_zero(self) -> None:
        for name in ("ship_floor_2m", "ship_floor_grate_2m", "ship_corridor_2m"):
            with self.subTest(name):
                root = self.roots[name]
                lo, hi = _bounds(root)
                self.assertAlmostEqual(lo[2], -0.1, places=3)
                if name != "ship_corridor_2m":  # the corridor's top is its ceiling
                    self.assertLessEqual(hi[2], 0.0081, "only bolt heads may stand above z = 0")
                # The walkable top faces (normal up) are at z = 0.
                walk_area = sum(
                    p.area
                    for p in root.data.polygons
                    if p.normal.z > 0.999 and abs(p.center.z) < 1e-4 and abs(p.center.x) < 0.9
                )
                self.assertGreater(walk_area, 1.0)
                for p in root.data.polygons:
                    if p.normal.z > 0.999 and 0.0081 < p.center.z < 0.5:
                        self.fail(
                            f"{name}: an upward face at z = {p.center.z:.3f} would trip the player"
                        )

    def test_corridor_walking_clearance(self) -> None:
        """Nothing inside the documented 1.58 x 2.5 m walking clearance."""
        for v in self.roots["ship_corridor_2m"].data.vertices:
            inside = abs(v.co.x) < 0.79 - 1e-4 and 1e-4 < v.co.z < 2.5 - 1e-4
            self.assertFalse(inside, tuple(v.co))

    def test_console_details_sit_on_or_above_the_desk(self) -> None:
        """Every hazard stripe and control is up on the console, none at its feet
        (the kick plate is the only hazard_black part below the desk)."""
        console = self.roots["prop_pilot_console"]
        names = [m.name for m in console.data.materials]
        for p in console.data.polygons:
            entry = names[p.material_index]
            if entry == "pal_hazard_yellow" or (entry == "pal_hazard_black" and p.center.z > 0.11):
                self.assertGreater(p.center.z, 0.7, f"{entry} face at {tuple(p.center)}")

    def test_doorway_is_clear(self) -> None:
        """The closed leaf may fill the doorway; the frame must not."""
        door = self.roots["ship_door_2m"]
        half_w = make_mvp_kit.DOOR_WIDTH_M / 2.0
        for v in door.data.vertices:
            inside_x = -half_w + 1e-4 < v.co.x < half_w - 1e-4
            if inside_x and abs(v.co.y) < 0.06:
                self.assertTrue(
                    v.co.z <= 0.02 + 1e-4 or v.co.z >= make_mvp_kit.DOOR_HEIGHT_M - 1e-4,
                    tuple(v.co),
                )

    def test_moving_parts_are_children_with_unit_scale(self) -> None:
        for name, children in EXPECTED_CHILDREN.items():
            with self.subTest(name):
                root = self.roots[name]
                self.assertEqual({c.name for c in root.children}, children)
                for child in root.children:
                    self.assertEqual(tuple(round(s, 6) for s in child.scale), (1.0, 1.0, 1.0))

    def test_reasonable_low_poly_budgets(self) -> None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for name, root in self.roots.items():
            triangles = 0
            for part in (root, *root.children_recursive):
                mesh = part.evaluated_get(depsgraph).to_mesh()
                mesh.calc_loop_triangles()
                triangles += len(mesh.loop_triangles)
                part.evaluated_get(depsgraph).to_mesh_clear()
            with self.subTest(name, triangles=triangles):
                self.assertLess(triangles, 6000)

    def test_build_and_export_writes_blend_and_glbs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            old_src, old_out = (
                nullfront_export.BLENDER_SOURCE_ROOT,
                nullfront_export.MODEL_EXPORT_ROOT,
            )
            nullfront_export.BLENDER_SOURCE_ROOT = tmp / "art"
            nullfront_export.MODEL_EXPORT_ROOT = tmp / "models"
            try:
                paths = make_mvp_kit.build_and_export("ship/ship_kit.blend")
            finally:
                nullfront_export.BLENDER_SOURCE_ROOT, nullfront_export.MODEL_EXPORT_ROOT = (
                    old_src,
                    old_out,
                )
            self.assertTrue((tmp / "art" / "ship" / "ship_kit.blend").is_file())
            self.assertEqual(
                sorted(p.name for p in paths),
                sorted(f"{n}.glb" for n in EXPECTED_SIZE),
            )
            self.assertTrue(all(p.parent == tmp / "models" / "ship" for p in paths))


if __name__ == "__main__":
    unittest.main()
