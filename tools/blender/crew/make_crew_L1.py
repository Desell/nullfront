"""Level 1 crew body: lofted rounded rings (no subdivision modifier), faceted flat shading.
blender -b --python make_crew_L1.py -- [params.json] [out.blend]
Character faces -Y (left hand = +X), Z-up, 1 unit = 1 m, scale applied, every part origin at the feet (0,0,0)."""

import json
import math
import sys
import os
import bpy
import bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
here = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(argv[0] if argv else os.path.join(here, "crew_params_L1.json")))
out_blend = (
    argv[1]
    if len(argv) > 1
    else os.path.join(here, "..", "..", "..", "art", "blender", "crew", "crew_male_L1.blend")
)
N, EXP, BEV, STEP = P["sides"], P["exponent"], P["bevel"], P["max_step"]


def ring_pts(c, e1, e2, r1, r2):
    pts = []
    for k in range(N):
        t = 2 * math.pi * (k + 0.5) / N
        ct, st = math.cos(t), math.sin(t)
        x = math.copysign(abs(ct) ** (2 / EXP), ct)
        y = math.copysign(abs(st) ** (2 / EXP), st)
        pts.append(c + e1 * (x * r1) + e2 * (y * r2))
    return pts


def refine(rings):
    """rings: list of (centre, e1, e2, r1, r2). Insert interpolated rings so no step is longer than STEP."""
    out = [rings[0]]
    for a, b in zip(rings, rings[1:], strict=False):
        n = max(1, math.ceil((b[0] - a[0]).length / STEP))
        for i in range(1, n + 1):
            t = i / n
            out.append(
                (a[0].lerp(b[0], t), a[1], a[2], a[3] + (b[3] - a[3]) * t, a[4] + (b[4] - a[4]) * t)
            )
    return out


def build(name, rings, mat, bevel, cap_top=False, bevel_bottom=True):
    rings = refine(rings)
    # natural bevel: inset rings at both ends
    axis0 = (rings[1][0] - rings[0][0]).normalized()
    axis1 = (rings[-1][0] - rings[-2][0]).normalized()
    c, e1, e2, r1, r2 = rings[0]
    seq = []
    if bevel_bottom:
        seq.append((c, e1, e2, r1 * 0.78, r2 * 0.78))
        seq.append((c + axis0 * bevel, e1, e2, r1 * 0.97, r2 * 0.97))
        seq += rings[1:]
    else:
        seq += rings
    c, e1, e2, r1, r2 = seq[-1]
    if cap_top:
        seq[-1] = (c, e1, e2, r1, r2)
        seq.append((c + axis1 * 0.01, e1, e2, r1 * 0.5, r2 * 0.5))
    else:
        seq[-1] = (c - axis1 * bevel, e1, e2, r1 * 0.97, r2 * 0.97)
        seq.append((c, e1, e2, r1 * 0.78, r2 * 0.78))
    verts, faces = [], []
    for r in seq:
        verts += [tuple(p) for p in ring_pts(*r)]
    for i in range(len(seq) - 1):
        for k in range(N):
            a, b = i * N + k, i * N + (k + 1) % N
            faces.append((a, b, b + N, a + N))
    faces.append(tuple(reversed(range(N))))
    faces.append(tuple(range((len(seq) - 1) * N, len(seq) * N)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat not in MATS:
        m = bpy.data.materials.new("blk_" + mat)
        m.diffuse_color = (*P["colors"][mat], 1.0)
        MATS[mat] = m
    me.materials.append(MATS[mat])
    return o


bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {}
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def mirror_x(v):
    return Vector((-v.x, v.y, v.z))


for name, s in P["z_parts"].items():
    ring_specs = [(Vector((cx, cy, z)), X, Y, hw, hd) for z, cx, hw, cy, hd in s["rings"]]
    # loft goes upward: reorder if listed top-down
    if ring_specs[0][0].z > ring_specs[-1][0].z:
        ring_specs.reverse()
    sides = [("", 1)] if not s.get("mirror") else [("_L", 1), ("_R", -1)]
    for suf, sg in sides:
        rs = (
            ring_specs
            if sg == 1
            else [(mirror_x(c), e1, e2, r1, r2) for c, e1, e2, r1, r2 in ring_specs]
        )
        build(
            name + suf,
            rs,
            s["mat"],
            s.get("bevel", BEV),
            cap_top=s.get("cap_top", False),
            bevel_bottom=s.get("bevel_bottom", True),
        )

for name, s in P["limb_parts"].items():
    path = [Vector(p) for p in s["path"]]
    for suf, sg in (("_L", 1), ("_R", -1)):
        rings = []
        for i, (p, (rs, rd)) in enumerate(zip(path, s["radii"], strict=False)):
            a = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            e2 = Y
            e1 = a.cross(Y).normalized()
            pp = p if sg == 1 else mirror_x(p)
            if sg == -1:
                e1 = mirror_x(e1)
            rings.append((pp, e1, e2, rs, rd))
        build(name + suf, rings, s["mat"], s.get("bevel", BEV))

objs = [o for o in bpy.data.objects if o.type == "MESH"]
tris = sum(len(o.data.polygons) for o in objs)
zs = [c[2] for o in objs for c in o.bound_box]
os.makedirs(os.path.dirname(out_blend), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_blend))
print("OBJECTS", len(objs), "TRIS", tris, "ZRANGE", min(zs), max(zs))
