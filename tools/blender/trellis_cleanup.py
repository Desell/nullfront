"""Mandatory cleanup pass for a raw TRELLIS.2 GLB (steps 1-5 and 7 of CLAUDE.md).

    blender -b --python tools/blender/trellis_cleanup.py -- \
        --input assets/models/raw/<name>_raw.glb --name crew_<name> \
        --category crew --height 1.80 [--tris 10000] [--keep-facing] [--material Suit_Primary]

Step 6 (hard-surface add-ons built in bpy) is asset specific and done afterwards.
Writes assets/models/<category>/<name>.glb, art/blender/<category>/<name>.blend and
front + 3/4 check renders (--renders <dir>).
"""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))


def parse() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--category", required=True)
    p.add_argument("--height", type=float, required=True, help="metres")
    p.add_argument("--tris", type=int, default=10000)
    p.add_argument(
        "--keep-facing",
        action="store_true",
        help="skip the 180 deg Z turn (TRELLIS.2 faces -Y after import)",
    )
    p.add_argument(
        "--lowpoly",
        type=float,
        default=8.0,
        metavar="DEG",
        help="faceted look (default 8): merge near-coplanar faces, flat per-face colours instead of the texture; 0 = plain decimate + texture",
    )
    p.add_argument(
        "--palette-image",
        default="",
        help="with --lowpoly: take the colour palette from this concept image",
    )
    p.add_argument(
        "--clay-regions",
        action="store_true",
        help="single-tone (clay) input: colour by region (skin head/hands, boots, suit panels) from --palette-image",
    )
    p.add_argument("--material", default="Suit_Primary")
    p.add_argument("--renders", default="")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :])


def tri_count(o: bpy.types.Object) -> int:
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def bounds(o: bpy.types.Object) -> tuple[Vector, Vector]:
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (
        Vector(min(v[i] for v in pts) for i in range(3)),
        Vector(max(v[i] for v in pts) for i in range(3)),
    )


def render(obj: bpy.types.Object, out: Path, height: float) -> None:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    textured = any(n.type == "TEX_IMAGE" for m in obj.data.materials for n in m.node_tree.nodes)
    sc.display.shading.color_type = "TEXTURE" if textured else "VERTEX"
    sc.render.resolution_x, sc.render.resolution_y = 700, 900
    sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.75, 0.78, 0.82)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = height * 1.25
    for label, az in (("front", 0), ("three_quarter", 40)):
        d = height * 4
        a = math.radians(az)
        cam.location = (
            math.sin(a) * d,
            math.cos(a) * d,
            height * 0.5,
        )  # camera on the +Y (front) side
        cam.rotation_euler = (math.radians(90), 0, math.pi - a)
        sc.render.filepath = str(out / f"{label}.png")
        bpy.ops.render.render(write_still=True)


def main() -> None:
    a = parse()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=a.input)  # 1. import
    obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    for o in list(bpy.context.scene.objects):
        if o is not obj:
            bpy.data.objects.remove(o)
    obj.name = a.name
    obj.data.name = a.name
    obj.parent = None
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    if a.lowpoly:  # optional: big flat facets + flat palette colours (see trellis_lowpoly.py)
        import trellis_lowpoly as lp

        ref = lp.copy_obj(obj, "_ref")  # keeps the texture for colour lookups
        lp.collapse(obj, int(a.tris * 1.4))
        lp.dissolve_planar(obj, a.lowpoly)
        cols = lp.face_colors_from(ref, obj)
        pal = lp.source_palette(a.palette_image) if a.palette_image else None
        lp.apply_face_colors(obj, lp.map_to_palette(cols, pal) if pal else lp.quantise(cols, 5))
        bpy.data.objects.remove(ref)
    else:
        mod = obj.modifiers.new(
            "decimate", "DECIMATE"
        )  # 4. decimate first so the final size is exact
        mod.ratio = min(1.0, a.tris / max(tri_count(obj), 1))
        bpy.ops.object.modifier_apply(modifier=mod.name)

    if not a.keep_facing:  # 3. facing +Y
        obj.rotation_mode = "XYZ"  # glTF import leaves it on quaternion, which ignores Euler edits
        obj.rotation_euler[2] += math.pi
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    lo, hi = bounds(obj)  # 2. exact height, scale applied
    s = a.height / (hi.z - lo.z)
    obj.scale = (s, s, s)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    lo, hi = bounds(obj)  # 3. origin bottom-centre
    for v in obj.data.vertices:
        v.co.x -= (lo.x + hi.x) / 2
        v.co.y -= (lo.y + hi.y) / 2
        v.co.z -= lo.z
    obj.location = (0, 0, 0)

    if a.clay_regions:
        import trellis_lowpoly as lp

        lp.apply_face_colors(obj, lp.region_colors(obj, lp.source_palette(a.palette_image)))

    bpy.ops.object.shade_flat()  # 5. flat shading, standard slot name
    for m in obj.data.materials:
        m.name = a.material

    lo, hi = bounds(obj)
    print(
        f"CLEANUP tris={tri_count(obj)} height={hi.z - lo.z:.3f} min={tuple(round(x, 3) for x in lo)} max={tuple(round(x, 3) for x in hi)}"
    )

    glb = Path(f"assets/models/{a.category}/{a.name}.glb")  # 7. export
    glb.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(glb),
        export_format="GLB",
        use_selection=True,
        export_vertex_color="ACTIVE",
        export_vertex_color_name="Col",
    )
    blend = Path(f"art/blender/{a.category}/{a.name}.blend")
    blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    if a.renders:
        out = Path(a.renders)
        out.mkdir(parents=True, exist_ok=True)
        render(obj, out, a.height)


main()
