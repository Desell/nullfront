"""Renders preview images of the MVP ship kit for pull requests and docs.

Builds the assets with make_mvp_kit (nothing is saved or exported), renders
each one on its own and a small assembled room, and writes PNGs to
docs/previews/mvp_kit/. The renders are Blender previews only; the game's
look comes from the flat-shaded palette materials in Godot.

    python tools/blender/render_mvp_previews.py            # bpy module, CPU
    python tools/blender/render_mvp_previews.py --samples 8 --scale 50
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_mvp_kit  # noqa: E402
import nullfront_export  # noqa: E402

OUT_DIR = nullfront_export.REPO_ROOT / "docs" / "previews" / "mvp_kit"


def _setup_render(samples: int, scale: int) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = scale
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("preview_world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.012, 0.016, 0.03, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    scene.world = world


def _light(
    name: str, kind: str, location, energy: float, colour, rotation=(0, 0, 0), size: float = 1.0
):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = colour
    if kind == "AREA":
        data.size = size
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    obj.rotation_euler = rotation
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _camera_for(objects, direction=(-1.0, -1.6, 0.9), lens: float = 50.0, margin: float = 1.15):
    """Places a camera looking at the objects' bounds from direction."""
    points = []
    for obj in objects:
        for part in (obj, *obj.children_recursive):
            if part.type == "MESH":
                points += [part.matrix_world @ Vector(c) for c in part.bound_box]
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2
    data = bpy.data.cameras.new("preview_cam")
    data.lens = lens
    cam = bpy.data.objects.new("preview_cam", data)
    bpy.context.scene.collection.objects.link(cam)
    fov = 2 * math.atan(data.sensor_width / (2 * lens)) * 0.75  # 4:3 frame, vertical fit
    distance = radius * margin / math.sin(fov / 2)
    d = Vector(direction).normalized()
    cam.location = centre + d * distance
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def _ground(size: float = 30.0) -> None:
    mesh = bpy.data.meshes.new("_ground")
    mesh.from_pydata(
        [
            (-size, -size, -0.101),
            (size, -size, -0.101),
            (size, size, -0.101),
            (-size, size, -0.101),
        ],
        [],
        [(0, 1, 2, 3)],
    )
    obj = bpy.data.objects.new("_ground", mesh)
    obj.data.materials.append(nullfront_export.ensure_palette_materials()["hazard_black"])
    bpy.context.scene.collection.objects.link(obj)


def _studio_lights() -> None:
    _light(
        "key",
        "SUN",
        (0, 0, 10),
        3.5,
        (1.0, 0.86, 0.7),
        rotation=(math.radians(50), 0, math.radians(-35)),
    )
    _light(
        "fill",
        "SUN",
        (0, 0, 10),
        0.8,
        (0.55, 0.85, 0.85),
        rotation=(math.radians(60), 0, math.radians(140)),
    )


def _render(path: Path) -> None:
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    _shrink_png(path)
    print(f"rendered {path}")


def _shrink_png(path: Path) -> None:
    """Quantizes to 192 colours (about 250 KB a preview) when Pillow exists."""
    try:
        from PIL import Image
    except ImportError:
        return
    with Image.open(path) as image:
        small = image.convert("RGB").quantize(colors=192, method=Image.Quantize.MEDIANCUT)
    small.save(path)


def render_single(builder, samples: int, scale: int, direction=(-1.0, -1.6, 0.9)) -> Path:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _setup_render(samples, scale)
    root = builder()
    _ground()
    _studio_lights()
    _camera_for([root], direction=direction)
    path = OUT_DIR / f"{root.name}.png"
    _render(path)
    return path


def _place(builder, location, rotation_z: float = 0.0):
    root = builder()
    root.location = location
    root.rotation_euler = (0, 0, math.radians(rotation_z))
    return root


def render_room(samples: int, scale: int) -> Path:
    """A 6 x 4 m bridge corner assembled from the kit, with a corridor."""
    k = make_mvp_kit
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _setup_render(samples, scale)
    roots = []
    for x in (-2, 0, 2):
        for y in (-1, 1):
            roots.append(
                _place(k.build_floor_grate if (x, y) == (0, -1) else k.build_floor, (x, y, 0))
            )
    for y in (3, 5):
        roots.append(_place(k.build_corridor, (0, y, 0)))
    # Back wall (y = 2): wall, door to the corridor, viewport.
    roots.append(_place(k.build_wall_viewport, (-2, 2, 0)))
    roots.append(_place(k.build_door, (0, 2, 0)))
    roots.append(_place(k.build_wall_viewport, (2, 2, 0)))
    # Side walls (x = +-3), rotated to run along Y.
    for y in (-1, 1):
        roots.append(_place(k.build_wall, (-3, y, 0), 90))
        roots.append(_place(k.build_wall, (3, y, 0), 90))
    roots.append(_place(k.build_helm_console, (-1.6, 1.3, 0)))
    roots.append(_place(k.build_star_map_table, (1.3, -0.2, 0)))
    roots.append(_place(k.build_suit, (2.4, 1.3, 0), 200))
    _light("cage_lamp", "POINT", (0.0, 0.0, 2.7), 300, (1.0, 0.72, 0.42))
    _light(
        "screen_bounce",
        "AREA",
        (-1.6, 0.4, 1.6),
        40,
        (0.3, 1.0, 0.85),
        rotation=(math.radians(90), 0, 0),
        size=1.0,
    )
    _light("corridor_lamp", "POINT", (0.0, 4.0, 2.4), 120, (1.0, 0.72, 0.42))
    _light(
        "storm",
        "AREA",
        (-2, 4, 1.6),
        400,
        (0.55, 0.3, 0.9),
        rotation=(math.radians(90), 0, math.radians(180)),
        size=3.0,
    )
    cam_data = bpy.data.cameras.new("room_cam")
    cam_data.lens = 18
    cam = bpy.data.objects.new("room_cam", cam_data)
    cam.location = (2.4, -4.6, 2.3)
    target = Vector((-0.4, 1.2, 1.0))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    path = OUT_DIR / "mvp_kit_room.png"
    _render(path)
    return path


def main(argv: list[str] | None = None) -> None:
    argv = argv or sys.argv
    args = argv[argv.index("--") + 1 :] if "--" in argv else argv[1:]
    parser = argparse.ArgumentParser(description="Render MVP kit previews")
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--scale", type=int, default=75, help="resolution percentage")
    parser.add_argument(
        "--only", nargs="*", default=[], help="builder names (e.g. build_wall) or 'room'"
    )
    opts = parser.parse_args(args)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    k = make_mvp_kit
    builders = [b for builders in k.ASSETS.values() for b in builders]
    for builder in builders:
        if not opts.only or builder.__name__ in opts.only:
            render_single(builder, opts.samples, opts.scale)
    if not opts.only or "room" in opts.only:
        render_room(opts.samples, opts.scale)


if __name__ == "__main__":
    main()
