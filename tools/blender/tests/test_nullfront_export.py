"""Tests for the Blender export pipeline. Needs Blender's Python (bpy).

    python -m unittest discover -s tools/blender/tests          # bpy module
    blender -b --factory-startup --python-exit-code 1 \
        --python tools/blender/tests/test_nullfront_export.py   # inside Blender
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_test_cube  # noqa: E402
import nullfront_export  # noqa: E402


class ExportPipelineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.palette = nullfront_export.load_palette()
        self.cube = make_test_cube.build_test_cube()

    def test_test_cube_passes_validation(self) -> None:
        report = nullfront_export.validate(self.cube, self.palette)
        self.assertEqual(report.errors, [])

    def test_test_cube_is_faceted_and_uses_palette(self) -> None:
        names = {slot.material.name for slot in self.cube.material_slots}
        self.assertEqual(names, {"pal_metal_grey", "pal_gunmetal", "pal_hazard_yellow"})
        self.assertFalse(any(poly.use_smooth for poly in self.cube.data.polygons))

    def test_export_writes_glb(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = nullfront_export.export_scene(Path(tmp))
            self.assertEqual([p.name for p in paths], ["test_cube.glb"])
            self.assertGreater(paths[0].stat().st_size, 0)
            self.assertEqual(paths[0].read_bytes()[:4], b"glTF")

    def test_rejects_bad_name(self) -> None:
        self.cube.name = "Cube"
        errors = nullfront_export.validate(self.cube, self.palette).errors
        self.assertTrue(any("snake_case" in e for e in errors))
        self.assertTrue(any("start with" in e for e in errors))

    def test_rejects_unapplied_scale(self) -> None:
        self.cube.scale = (2.0, 2.0, 2.0)
        errors = nullfront_export.validate(self.cube, self.palette).errors
        self.assertTrue(any("apply scale" in e for e in errors))

    def test_rejects_wrong_units(self) -> None:
        for vert in self.cube.data.vertices:
            vert.co *= 0.001  # modelled in millimetres
        bpy.context.view_layer.update()
        errors = nullfront_export.validate(self.cube, self.palette).errors
        self.assertTrue(any("metres" in e for e in errors))

    def test_rejects_non_palette_material(self) -> None:
        self.cube.data.materials[0] = bpy.data.materials.new("Material.001")
        errors = nullfront_export.validate(self.cube, self.palette).errors
        self.assertTrue(any("not a palette material" in e for e in errors))

    def test_rejects_subdivision_surface(self) -> None:
        self.cube.modifiers.new("Subdivision", "SUBSURF")
        errors = nullfront_export.validate(self.cube, self.palette).errors
        self.assertTrue(any("Subdivision" in e for e in errors))

    def test_warns_on_reserved_void_colour(self) -> None:
        self.cube.data.materials[0] = nullfront_export.ensure_palette_materials()["void_purple"]
        report = nullfront_export.validate(self.cube, self.palette)
        self.assertEqual(report.errors, [])
        self.assertTrue(any("reserved" in w for w in report.warnings))

    def test_test_cube_is_within_its_budget(self) -> None:
        budget = nullfront_export.asset_budget("test_cube")
        self.assertEqual(budget, nullfront_export.load_asset_budgets()["test_"])
        report = nullfront_export.validate(self.cube, self.palette)
        self.assertFalse(any("budget" in e for e in report.errors))

    def test_budget_falls_back_to_default(self) -> None:
        budgets = {"default": {"triangles": 1}, "prop_": {"triangles": 2}}
        self.assertEqual(nullfront_export.asset_budget("prop_valve", budgets), {"triangles": 2})
        self.assertEqual(nullfront_export.asset_budget("unknown_thing", budgets), {"triangles": 1})

    def test_rejects_over_triangle_budget(self) -> None:
        budgets = {"default": {"triangles": 10}}
        errors = nullfront_export.validate(self.cube, self.palette, budgets).errors
        self.assertTrue(any("triangles, over the budget of 10" in e for e in errors), errors)

    def test_rejects_over_surface_and_material_budget(self) -> None:
        budgets = {"default": {"surfaces": 2, "materials": 2}}
        errors = nullfront_export.validate(self.cube, self.palette, budgets).errors
        self.assertTrue(any("3 surfaces, over the budget of 2" in e for e in errors), errors)
        self.assertTrue(any("3 materials, over the budget of 2" in e for e in errors), errors)

    def test_export_fails_without_writing_when_invalid(self) -> None:
        self.cube.scale = (2.0, 2.0, 2.0)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                nullfront_export.export_scene(Path(tmp))
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_default_out_dir_mirrors_art_blender(self) -> None:
        blend = nullfront_export.BLENDER_SOURCE_ROOT / "props" / "prop_valve.blend"
        self.assertEqual(
            nullfront_export.default_out_dir(blend),
            nullfront_export.MODEL_EXPORT_ROOT / "props",
        )

    def test_default_out_dir_refuses_files_outside_repo(self) -> None:
        with self.assertRaises(SystemExit):
            nullfront_export.default_out_dir(Path("/home/someone/Desktop/thing.blend"))

    def test_materials_only_adds_palette_without_exporting(self) -> None:
        for mat in list(bpy.data.materials):
            bpy.data.materials.remove(mat)
        with tempfile.TemporaryDirectory() as tmp:
            nullfront_export.main(["blender", "--", "--materials-only", "--out", tmp])
            self.assertEqual(list(Path(tmp).iterdir()), [])
        names = {m.name for m in bpy.data.materials}
        self.assertEqual(names, {"pal_" + e for e in self.palette})


if __name__ == "__main__":
    # Inside Blender, unittest must not parse Blender's own arguments.
    result = unittest.main(argv=[sys.argv[0]], exit=False).result
    if not result.wasSuccessful():
        sys.exit(1)
