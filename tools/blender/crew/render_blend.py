"""Render registered orthographic front/side/back silhouettes+flat colour of a .blend onto the reference-22 pixel grid.
blender -b in.blend --python render_blend.py -- out_dir [params_json]"""

import json
import os
import sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1 :]
here = os.path.dirname(os.path.abspath(__file__))
R = json.load(
    open(
        next(
            (a for a in argv[1:] if a.endswith(".json")), os.path.join(here, "crew_params_L2.json")
        )
    )
)["render"]
od = argv[0]
os.makedirs(od, exist_ok=True)
ppm = R["px_per_m"]
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "FLAT"
sc.display.shading.color_type = "MATERIAL"
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = (
    R["w"],
    R["h"],
    100,
)
sc.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = R["w"] / ppm
zc = (R["ground_y"] - R["h"] / 2) / ppm
PLANES = (
    "planes" in argv
)  # render only the reference planes (registration check) instead of the model
if PLANES:
    sc.display.shading.color_type = "TEXTURE"
    sc.render.film_transparent = False
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = not o.name.startswith("_")
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0, 0, 0)
for view, pos in {
    "front": Vector((0, -10, zc)),
    "side": Vector((-10, 0, zc)),
    "back": Vector((0, 10, zc)),
}.items():
    fwd = (Vector((0, 0, zc)) - pos).normalized()
    cam.location = pos
    cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    if PLANES:
        for o in bpy.data.objects:
            if o.name.startswith("_ref_"):
                o.hide_render = o.name != f"_ref_{view}"
    sc.render.filepath = os.path.join(od, f"{'plane' if PLANES else 'render'}_{view}.png")
    bpy.ops.render.render(write_still=True)
