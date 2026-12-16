"""Nullfront Blender -> Godot export pipeline.

Validates hard-surface low poly assets against the project conventions and
exports each root object as its own binary glTF (.glb) for Godot.

Run inside Blender (5.x):

    blender -b art/blender/props/prop_valve.blend --python tools/blender/nullfront_export.py

or with the ``bpy`` module from PyPI (same Blender version):

    python tools/blender/nullfront_export.py art/blender/props/prop_valve.blend

Add the palette materials to a file (opens Blender with them ready to use;
in background mode (-b) the file is saved too):

    blender art/blender/props/prop_valve.blend --python tools/blender/nullfront_export.py -- --materials-only

Sources live in art/blender/<category>/ and exports land in the mirrored
assets/models/<category>/ folder unless --out is given.

Conventions (see docs/BLENDER_PIPELINE.md):
  * 1 Blender unit = 1 metre. Blender is Z-up; the glTF exporter converts to
    Godot's Y-up.
  * Root object names are lowercase snake_case with a category prefix, e.g.
    ``prop_breaker_wall``. The .glb file takes the same name.
  * Every material slot is a palette material named ``pal_<entry>`` from
    assets/materials/palette/palette.json. Godot swaps these for the
    flat-shaded palette materials on import.
  * Object scale is applied (1, 1, 1) before export.
  * No Subdivision Surface modifiers: faceted low poly only.
  * Objects whose names start with ``_`` are helpers and are never exported.
  * Triangles, surfaces (draw calls) and materials stay within the asset's
    performance budget in tools/perf/budgets.json (docs/PERFORMANCE.md).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy

REPO_ROOT = Path(__file__).resolve().parents[2]
PALETTE_JSON = REPO_ROOT / "assets" / "materials" / "palette" / "palette.json"
BLENDER_SOURCE_ROOT = REPO_ROOT / "art" / "blender"
MODEL_EXPORT_ROOT = REPO_ROOT / "assets" / "models"
BUDGETS_JSON = REPO_ROOT / "tools" / "perf" / "budgets.json"

PALETTE_PREFIX = "pal_"
NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
CATEGORY_PREFIXES = ("ship_", "prop_", "crew_", "equip_", "terrain_", "world_", "fx_", "test_")
# Largest dimension of a root object, in metres. Outside this range the asset
# was almost certainly modelled at the wrong scale (cm/mm or km).
MIN_SIZE_M = 0.01
MAX_SIZE_M = 2000.0


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def load_palette(path: Path = PALETTE_JSON) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)["colors"]


def load_asset_budgets(path: Path = BUDGETS_JSON) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)["assets"]


def asset_budget(name: str, budgets: dict | None = None) -> dict:
    """The budget for a root object, by its category prefix (same rule as
    tools/godot/perf/budget_checker.gd)."""
    budgets = budgets if budgets is not None else load_asset_budgets()
    for key, budget in budgets.items():
        if key.endswith("_") and name.startswith(key):
            return budget
    return budgets["default"]


def _srgb_to_linear(channel: float) -> float:
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(hex_color: str) -> tuple[float, float, float, float]:
    hex_color = hex_color.lstrip("#")
    srgb = [int(hex_color[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return (*(_srgb_to_linear(c) for c in srgb), 1.0)


def ensure_palette_materials(palette: dict | None = None) -> dict[str, bpy.types.Material]:
    """Creates or updates ``pal_<entry>`` materials so artists can pick from
    the palette in Blender. The colours are a viewport preview only; Godot
    replaces them with the real palette materials on import."""
    palette = palette or load_palette()
    materials = {}
    for entry, spec in palette.items():
        name = PALETTE_PREFIX + entry
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        rgba = hex_to_linear_rgba(spec["hex"])
        mat.diffuse_color = rgba
        mat.roughness = float(spec["roughness"])
        mat.metallic = float(spec["metallic"])
        # Blender 5 gives every new material a node tree with a Principled BSDF.
        bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Roughness"].default_value = float(spec["roughness"])
            bsdf.inputs["Metallic"].default_value = float(spec["metallic"])
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = rgba
                bsdf.inputs["Emission Strength"].default_value = float(spec["emission"])
        materials[entry] = mat
    return materials


def root_objects(scene: bpy.types.Scene) -> list[bpy.types.Object]:
    return [obj for obj in scene.objects if obj.parent is None and not obj.name.startswith("_")]


def _with_children(obj: bpy.types.Object) -> list[bpy.types.Object]:
    return [obj, *obj.children_recursive]


def validate(obj: bpy.types.Object, palette: dict, budgets: dict | None = None) -> Report:
    report = Report()
    if not NAME_PATTERN.match(obj.name):
        report.errors.append(f"'{obj.name}': name must be lowercase snake_case")
    if not obj.name.startswith(CATEGORY_PREFIXES):
        report.errors.append(
            f"'{obj.name}': name must start with one of {', '.join(CATEGORY_PREFIXES)}"
        )

    max_size = 0.0
    triangles = 0
    surfaces = 0
    materials: set[str] = set()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for part in _with_children(obj):
        if any(abs(s - 1.0) > 1e-4 for s in part.scale):
            report.errors.append(
                f"'{part.name}': scale is {tuple(part.scale)}, apply scale first (Ctrl+A)"
            )
        for mod in part.modifiers:
            if mod.type == "SUBSURF":
                report.errors.append(
                    f"'{part.name}': Subdivision Surface is not allowed (faceted low poly only)"
                )
        if part.type != "MESH":
            continue
        max_size = max(max_size, *part.dimensions)
        if not part.material_slots:
            report.errors.append(f"'{part.name}': has no material, assign a pal_* material")
        for slot in part.material_slots:
            mat_name = slot.material.name if slot.material else ""
            entry = (
                mat_name[len(PALETTE_PREFIX) :].split(".")[0]
                if mat_name.startswith(PALETTE_PREFIX)
                else ""
            )
            if entry not in palette:
                report.errors.append(
                    f"'{part.name}': material '{mat_name or '<empty slot>'}' is not a palette material"
                )
            elif palette[entry].get("group") == "void":
                report.warnings.append(
                    f"'{part.name}': uses reserved void colour '{entry}' (only for The Nothing and void artifacts)"
                )
        evaluated = part.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        mesh.calc_loop_triangles()
        triangles += len(mesh.loop_triangles)
        # Each material used by a mesh becomes one surface (one draw call).
        used = {tri.material_index for tri in mesh.loop_triangles}
        surfaces += len(used)
        for index in used:
            if index < len(part.material_slots) and part.material_slots[index].material:
                materials.add(part.material_slots[index].material.name.split(".")[0])
        evaluated.to_mesh_clear()

    if max_size and not (MIN_SIZE_M <= max_size <= MAX_SIZE_M):
        report.errors.append(
            f"'{obj.name}': largest dimension is {max_size:.4f} m; model in metres (1 unit = 1 m)"
        )
    budget = asset_budget(obj.name, budgets)
    for key, used in (
        ("triangles", triangles),
        ("surfaces", surfaces),
        ("materials", len(materials)),
    ):
        if key in budget and used > budget[key]:
            report.errors.append(
                f"'{obj.name}': {used} {key}, over the budget of {budget[key]} "
                "(tools/perf/budgets.json, docs/PERFORMANCE.md)"
            )
    return report


def export_object(obj: bpy.types.Object, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{obj.name}.glb"
    bpy.ops.object.select_all(action="DESELECT")
    for part in _with_children(obj):
        part.hide_set(False)
        part.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=str(target),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_normals=True,
        export_vertex_color="NAME",
        export_vertex_color_name="wear",
        export_all_vertex_colors=False,
        export_active_vertex_color_when_no_material=False,
        export_texcoords=True,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_animations=False,
    )
    return target


def export_scene(out_dir: Path, scene: bpy.types.Scene | None = None) -> list[Path]:
    """Validates every root object, then exports them. Raises SystemExit
    without exporting anything if any object fails validation."""
    scene = scene or bpy.context.scene
    palette = load_palette()
    budgets = load_asset_budgets()
    roots = root_objects(scene)
    if not roots:
        raise SystemExit("nullfront_export: nothing to export (no root objects)")

    failed = False
    for obj in roots:
        report = validate(obj, palette, budgets)
        for warning in report.warnings:
            print(f"WARNING: {warning}")
        for error in report.errors:
            print(f"ERROR: {error}")
        failed = failed or not report.ok
    if failed:
        raise SystemExit("nullfront_export: validation failed, nothing exported")

    exported = [export_object(obj, out_dir) for obj in roots]
    for path in exported:
        print(f"exported {path}")
    return exported


def default_out_dir(blend_path: Path) -> Path:
    """art/blender/<category>/x.blend exports to assets/models/<category>/."""
    blend_path = blend_path.resolve()
    try:
        relative = blend_path.parent.relative_to(BLENDER_SOURCE_ROOT)
    except ValueError:
        raise SystemExit(
            f"nullfront_export: {blend_path} is not under {BLENDER_SOURCE_ROOT}; "
            "keep Blender sources in the repo or pass --out"
        ) from None
    return MODEL_EXPORT_ROOT / relative


def _script_args(argv: list[str]) -> list[str]:
    # Inside Blender, our arguments follow "--". With the bpy module they are
    # the normal command line.
    return argv[argv.index("--") + 1 :] if "--" in argv else argv[1:]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("blend", nargs="?", help="a .blend file to open (bpy module only)")
    parser.add_argument(
        "--out", help="output folder (default: mirror of art/blender/ under assets/models/)"
    )
    parser.add_argument(
        "--materials-only",
        action="store_true",
        help="only add/update the pal_* palette materials, don't export",
    )
    args = parser.parse_args(_script_args(argv or sys.argv))
    if args.blend:
        bpy.ops.wm.open_mainfile(filepath=args.blend)
    if args.materials_only:
        ensure_palette_materials()
        print("nullfront_export: palette materials ready")
        if bpy.app.background and bpy.data.filepath:
            bpy.ops.wm.save_mainfile()
        return
    if args.out:
        out_dir = Path(args.out).resolve()
    elif bpy.data.filepath:
        out_dir = default_out_dir(Path(bpy.data.filepath))
    else:
        raise SystemExit("nullfront_export: unsaved file, save it under art/blender/ or pass --out")
    export_scene(out_dir)


if __name__ == "__main__":
    main()
