"""Level 0 crew blockout (primitives only). Run:
blender -b --python tools/blender/crew/make_crew_blockout.py -- [params.json] [out.blend] [render_dir]
Character faces -Y, Z-up, 1 unit = 1 m, scale applied, origin per part at its own centre."""

import json
import sys
import os
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
here = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(argv[0] if argv else os.path.join(here, "crew_params_male.json")))
out_blend = (
    argv[1]
    if len(argv) > 1
    else os.path.join(
        here, "..", "..", "..", "art", "blender", "crew", "crew_male_blockout_L0.blend"
    )
)
render_dir = argv[2] if len(argv) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
mats = {}


def mat(key):
    if key not in mats:
        m = bpy.data.materials.new("blk_" + key)
        c = P["colors"][key]
        m.diffuse_color = (*c, 1.0)
        mats[key] = m
    return mats[key]


def finish(o, name, key):
    o.name = name
    o.data.name = name
    o.data.materials.append(mat(key))
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.select_set(False)
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def box(name, key, center, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    o = bpy.context.object
    o.scale = size
    return finish(o, name, key)


def limb(name, key, a, b, r0, r1, sides=6):
    """Tapered 6-sided prism between joints a and b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(
        vertices=sides, radius1=r0, radius2=r1, depth=d.length, location=(a + b) / 2
    )
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(-d if False else d)
    # cone: radius1 at -Z end (joint a), radius2 at +Z end (joint b)
    return finish(o, name, key)


for side, s in (("L", 1), ("R", -1)):

    def m(v, s=s):
        return (v[0] * s, v[1], v[2])

    sh, el, wr = m(P["shoulder_joint"]), m(P["elbow_joint"]), m(P["wrist_joint"])
    ar = P["arm_radius"]
    limb(f"arm_upper_{side}", "arm", sh, el, ar[0], ar[0] * 0.85)
    limb(f"arm_lower_{side}", "arm", el, wr, ar[0] * 0.85, ar[1])
    d = (Vector(wr) - Vector(el)).normalized()
    g = P["glove"]
    c = Vector(wr) + d * g["len"] / 2
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = bpy.context.object
    o.scale = (g["size"][0], g["size"][1], g["len"])
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    finish(o, f"glove_{side}", "glove")
    hp, kn, an = m(P["hip_joint"]), m(P["knee_joint"]), m(P["ankle_joint"])
    lr = P["leg_radius"]
    limb(f"leg_upper_{side}", "leg", hp, kn, lr[0], lr[0] * 0.8)
    limb(f"leg_lower_{side}", "leg", kn, an, lr[0] * 0.8, lr[1])
    b = P["boot"]
    box(f"boot_{side}", "boot", (an[0], b["y"], b["h"] / 2), (b["size"][0], b["size"][1], b["h"]))

h = P["helmet"]
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.5, location=(0, 0, h["center_z"]))
o = bpy.context.object
o.scale = h["size"]
finish(o, "helmet", "helmet")
n = P["neck"]
bpy.ops.mesh.primitive_cylinder_add(
    vertices=6,
    radius=n["radius"],
    depth=n["z1"] - n["z0"],
    location=(0, 0, (n["z0"] + n["z1"]) / 2),
)
finish(bpy.context.object, "neck", "neck")
t = P["torso"]
box("torso", "torso", (0, t["y"], (t["z0"] + t["z1"]) / 2), (*t["size_xy"], t["z1"] - t["z0"]))
b = P["belt"]
box("belt", "belt", (0, 0, b["z"]), (*b["size_xy"], b["h"]))
p = P["pelvis"]
box("pelvis", "pelvis", (0, 0, (p["z0"] + p["z1"]) / 2), (*p["size_xy"], p["z1"] - p["z0"]))
k = P["backpack"]
box("backpack", "backpack", (0, k["y"], (k["z0"] + k["z1"]) / 2), (*k["size"], k["z1"] - k["z0"]))

objs = [o for o in bpy.data.objects if o.type == "MESH"]
assert len(objs) <= 20, len(objs)
os.makedirs(os.path.dirname(out_blend), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_blend))
print("OBJECTS", len(objs), sorted(o.name for o in objs))
zs = [(o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box]
print("HEIGHT", min(zs), max(zs))

if render_dir:
    R = P["render"]
    ppm = R["px_per_m"]
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "FLAT"
    sc.display.shading.color_type = "MATERIAL"
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = R["w"], R["h"]
    sc.render.resolution_percentage = 100
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = R["w"] / ppm
    zc = (R["ground_y"] - R["h"] / 2) / ppm
    for view in ("front", "side", "back"):
        # camera sits on the axis; pixel registered to the reference sheet (view centre x = 0)
        pos = {
            "front": Vector((0, -10, zc)),
            "side": Vector((-10, 0, zc)),
            "back": Vector((0, 10, zc)),
        }[view]
        fwd = (Vector((0, 0, zc)) - Vector((pos.x, pos.y, zc))).normalized()
        cam.location = pos
        cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(render_dir, f"render_{view}.png")
        bpy.ops.render.render(write_still=True)
