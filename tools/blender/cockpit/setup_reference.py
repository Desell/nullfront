"""Sets up a Blender scene for modelling the cockpit against its reference: the blueprint views as orthographic image planes
at true scale (metres, aligned to the world grid), a 0.5 m floor grid helper, and optionally the generated shell/props.

    blender --python tools/blender/cockpit/setup_reference.py                 # open in the UI, then model against it
    blender -b --factory-startup --python tools/blender/cockpit/setup_reference.py -- --with-models --save out.blend

In the viewport use numpad 1 (front), 3 (side), 7 (top) and Ctrl+1/3 for the opposite views: each image plane lines up with
the grid, so a measurement on the drawing is a measurement in Blender (1 unit = 1 m). Image planes and the grid are
helper objects (names start with `_`), which the exporter never exports.
Orientation values in reference_views.json were derived by hand and must be checked visually after the first run.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
VIEWS_DIR = REPO / "docs" / "art" / "reference" / "cockpit_blueprint_views"


def add_image_plane(name: str, spec: dict) -> bpy.types.Object:
    img = bpy.data.images.load(str(VIEWS_DIR / spec["file"]))
    emp = bpy.data.objects.new(f"_ref_{name}", None)
    bpy.context.scene.collection.objects.link(emp)
    emp.empty_display_type = "IMAGE"
    emp.data = img
    w_m, h_m = spec["size_m"]
    iw, ih = img.size
    emp.empty_display_size = w_m  # landscape image: size = width in metres
    emp.scale = (1.0, h_m / (w_m * ih / iw), 1.0)  # stretch to the labelled height
    emp.empty_image_depth = "BACK"
    emp.show_empty_image_only_axis_aligned = False
    emp.empty_image_offset = (-0.5, -0.5)  # centre the image on the object origin
    emp.location = spec["pos"]
    emp.rotation_euler = [math.radians(a) for a in spec["rot_deg"]]
    return emp


def add_floor_grid(half: float = 3.0, step: float = 0.5) -> bpy.types.Object:
    n = int(half / step)
    verts, edges = [], []
    for i in range(-n, n + 1):
        a = i * step
        verts += [
            (a, -half, -0.05),
            (a, half + 2.0, -0.05),
            (-half, a + 2.0, -0.05),
            (half, a + 2.0, -0.05),
        ]
        k = len(verts)
        edges += [(k - 4, k - 3), (k - 2, k - 1)]
    me = bpy.data.meshes.new("_grid")
    me.from_pydata(verts, edges, [])
    obj = bpy.data.objects.new("_grid_floor", me)
    bpy.context.scene.collection.objects.link(obj)
    obj.display_type = "WIRE"
    return obj


def main(argv: list[str]) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cfg = json.loads((HERE / "reference_views.json").read_text())
    for name, spec in cfg["views"].items():
        add_image_plane(name, spec)
    add_floor_grid()
    if "--with-models" in argv:
        sys.path.insert(0, str(HERE))
        import build_cockpit_blend as b

        mats = b.nullfront_export.ensure_palette_materials()
        p = json.loads((HERE / "cockpit_shell_params.json").read_text())
        p.pop("_note", None)
        objs = b.build_shell(p, b.NOSE_EXTRAS)
        b.build_root(
            "ship_cockpit_shell",
            {
                "hull": [o for o in objs if o["mat"] != "glass"],
                "glow": [o for o in objs if o["mat"] == "glass"],
            },
            mats,
        )
    if "--save" in argv:
        out = Path(argv[argv.index("--save") + 1])
        out.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
