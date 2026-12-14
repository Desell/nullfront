"""Builds the M0 pipeline test cube and exports it with nullfront_export.

A 1 m chamfered crate: metal_grey faces, gunmetal chamfers and a hazard_yellow
lid, single-segment bevels so it stays faceted. It exists to prove that a
Blender asset reaches Godot flat-shaded and in the palette.

Saves the source to art/blender/test/test_cube.blend (committed, like every
Blender source) and exports assets/models/test/test_cube.glb.

    blender -b --factory-startup --python tools/blender/make_test_cube.py
    python tools/blender/make_test_cube.py   # bpy module
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy  # must come before bmesh when using the bpy module
import bmesh  # noqa: I001

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nullfront_export  # noqa: E402

BEVEL_WIDTH_M = 0.08
SIZE_M = 1.0


def build_test_cube() -> bpy.types.Object:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials = nullfront_export.ensure_palette_materials()

    mesh = bpy.data.meshes.new("test_cube")
    obj = bpy.data.objects.new("test_cube", mesh)
    bpy.context.scene.collection.objects.link(obj)
    for entry in ("metal_grey", "gunmetal", "hazard_yellow"):
        obj.data.materials.append(materials[entry])

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=SIZE_M)
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=BEVEL_WIDTH_M,
        offset_type="OFFSET",
        segments=1,
        profile=0.5,
        affect="EDGES",
    )
    # Sit the crate on the ground (origin at the base centre).
    bmesh.ops.translate(bm, verts=list(bm.verts), vec=(0.0, 0.0, SIZE_M / 2.0))
    bm.normal_update()
    for face in bm.faces:
        n = face.normal
        axis_aligned = max(abs(n.x), abs(n.y), abs(n.z)) > 0.999
        if axis_aligned and n.z > 0.999:
            face.material_index = 2  # hazard_yellow lid
        elif axis_aligned:
            face.material_index = 0  # metal_grey panels
        else:
            face.material_index = 1  # gunmetal chamfers
        face.smooth = False
    bm.to_mesh(mesh)
    bm.free()
    return obj


def main(argv: list[str] | None = None) -> None:
    argv = argv or sys.argv
    args = argv[argv.index("--") + 1 :] if "--" in argv else argv[1:]
    parser = argparse.ArgumentParser(description="Build and export the M0 test cube")
    parser.add_argument(
        "--blend",
        default=str(nullfront_export.BLENDER_SOURCE_ROOT / "test" / "test_cube.blend"),
        help="where to save the .blend source",
    )
    blend = Path(parser.parse_args(args).blend).resolve()
    build_test_cube()
    blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
    nullfront_export.export_scene(nullfront_export.default_out_dir(blend))


if __name__ == "__main__":
    main()
