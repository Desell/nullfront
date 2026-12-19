"""Render registered orthographic front/side/back silhouettes+flat colour of a .blend onto the reference-22 pixel grid.
blender -b in.blend --python render_blend.py -- out_dir [params_json]"""
import json, os, sys, bpy
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
here = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(argv[1] if len(argv) > 1 else os.path.join(here, "crew_params_L1.json")))["render"]
od = argv[0]; os.makedirs(od, exist_ok=True)
ppm = R["px_per_m"]; sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'MATERIAL'
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = R["w"], R["h"], 100
sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = R["w"] / ppm
zc = (R["ground_y"] - R["h"] / 2) / ppm
for view, pos in {"front": Vector((0, -10, zc)), "side": Vector((-10, 0, zc)), "back": Vector((0, 10, zc))}.items():
    fwd = (Vector((0, 0, zc)) - pos).normalized()
    cam.location = pos; cam.rotation_euler = fwd.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(od, f"render_{view}.png")
    bpy.ops.render.render(write_still=True)
