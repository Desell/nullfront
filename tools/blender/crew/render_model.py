"""Render a model (a .blend of crew parts, or an imported TRELLIS .glb) with the registered ortho cameras of the clay frame.
blender -b [model.blend] --python render_model.py -- <out_dir> <params.json> [--glb file.glb [--turn]] [--shade]
Writes flat_{front,side,back}.png (transparent, for masks), and with --shade studio_*.png plus head_{front,side}.png and
hand_L.png close-ups registered to reference planes 42/43/44 (3200 px/m head, 4133 px/m hand)."""

import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1 :]
out_dir, params_path = a[0], a[1]
glb = a[a.index("--glb") + 1] if "--glb" in a else None
TURN = "--turn" in a
os.makedirs(out_dir, exist_ok=True)
P = json.load(open(params_path))
R = P["render"]
ppm = R["px_per_m"]


def import_trellis(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in ms:
        o.parent = None
    bpy.context.view_layer.update()
    for o in ms:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ms[0]
    for o in ms[1:]:
        o.select_set(True)
    if len(ms) > 1:
        bpy.context.view_layer.objects.active = me
        bpy.ops.object.join()
    vs = me.data.vertices
    if TURN:  # rotate 180 deg about Z
        for v in vs:
            v.co.x, v.co.y = -v.co.x, -v.co.y
    zs = [v.co.z for v in vs]
    s = 1.80 / (max(zs) - min(zs))
    z0 = min(zs)
    for v in vs:
        v.co = Vector(((v.co.x) * s, v.co.y * s, (v.co.z - z0) * s))
    feet = [v.co for v in vs if v.co.z < 0.03]
    cx = (min(p.x for p in feet) + max(p.x for p in feet)) / 2
    band = [v.co for v in vs if 0.97 < v.co.z < 1.03]
    cy = (min(p.y for p in band) + max(p.y for p in band)) / 2
    for v in vs:
        v.co.x -= cx
        v.co.y -= cy
    me.data.update()
    me.name = "trellis"
    return me


if glb:
    import_trellis(glb)
sc = bpy.context.scene
for o in bpy.data.objects:
    if o.name.startswith("_"):
        o.hide_render = True
        o.hide_viewport = True
sc.render.engine = "BLENDER_WORKBENCH"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_percentage = 100
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "ORTHO"
cam.data.clip_start, cam.data.clip_end = 0.01, 100


def aim(pos, forward, up):
    f = Vector(forward).normalized()
    x = f.cross(Vector(up)).normalized()
    y = (-f).cross(x).normalized()
    m = Matrix(((x.x, y.x, -f.x), (x.y, y.y, -f.y), (x.z, y.z, -f.z)))
    cam.location = pos
    cam.rotation_euler = m.to_euler()


def render(path, flat, w, h, ortho):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cam.data.ortho_scale = ortho
    if flat:
        sc.display.shading.light = "FLAT"
        sc.display.shading.color_type = "SINGLE"
        sc.display.shading.single_color = (0.3, 0.3, 0.3)
        sc.render.film_transparent = True
    else:
        sc.display.shading.light = "STUDIO"
        sc.display.shading.color_type = "MATERIAL" if "--color" in a else "SINGLE"
        sc.display.shading.single_color = (0.62, 0.62, 0.62)
        sc.display.shading.show_cavity = False
        sc.render.film_transparent = False
        sc.world = bpy.data.worlds.new("w")
        sc.world.color = (0.84, 0.84, 0.84)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


zc = (R["ground_y"] - R["h"] / 2) / ppm
views = {
    "front": ((0, -10, zc), (0, 1, 0)),
    "side": ((-10, 0, zc), (1, 0, 0)),
    "back": ((0, 10, zc), (0, -1, 0)),
}
for flat in (True, False) if "--shade" in a else (True,):
    for v, (pos, fwd) in views.items():
        aim(Vector(pos), fwd, (0, 0, 1))
        render(
            os.path.join(out_dir, f"{'flat' if flat else 'studio'}_{v}.png"),
            flat,
            R["w"],
            R["h"],
            R["w"] / ppm,
        )
if "--shade" in a:
    zh = float(a[a.index("--head-zc") + 1]) if "--head-zc" in a else 1.661
    ho = float(a[a.index("--head-ortho") + 1]) if "--head-ortho" in a else 1024 / 3182.0
    for name, pos, fwd in (
        ("head_front", (0, -10, zh), (0, 1, 0)),
        ("head_side", (-10, 0, zh), (1, 0, 0)),
    ):
        aim(Vector(pos), fwd, (0, 0, 1))
        render(os.path.join(out_dir, f"{name}.png"), False, 1024, 1024, ho)
        render(os.path.join(out_dir, f"{name}_flat.png"), True, 1024, 1024, ho)
    # left hand close-up: camera along +Y, rolled so the forearm axis (wrist -> fingers) points up like the reference
    d = Vector((0.44 - 0.355, 0.0, 0.95 - 1.11)).normalized()
    centre = Vector((0.44, -0.045, 0.95)) + d * 0.09
    hp = bpy.data.objects.get("hand_L")
    if (
        hp is not None
    ):  # model with a separate left hand: frame its own hand (axis = shoulder -> hand centroid)
        pts = [hp.matrix_world @ v.co for v in hp.data.vertices]
        centre = sum(pts, Vector()) / len(pts)
        d = Vector((centre.x - 0.19, 0.0, centre.z - 1.36)).normalized()
        centre = centre + d * 0.045
    aim(Vector((centre.x, -10, centre.z)), (0, 1, 0), (d.x, 0, d.z))
    render(os.path.join(out_dir, "hand_L.png"), False, 1024, 1024, 1024 / 4133.0)
print("RENDERED", out_dir)
if (
    "--style" in a
):  # 3/4 view for the style check against reference 50 (grey clay, flat per-face shading)
    for name, az in (("style_34_left", -35.0), ("style_34_right", 35.0), ("style_front", 0.0)):
        t = math.radians(az)
        aim(
            Vector((math.sin(t) * 10, -math.cos(t) * 10, 0.9)),
            (-math.sin(t), math.cos(t), 0),
            (0, 0, 1),
        )
        render(os.path.join(out_dir, f"{name}.png"), False, 640, 800, 2.0)
