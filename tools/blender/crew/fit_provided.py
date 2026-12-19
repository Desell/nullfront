"""Fit a user-provided single-mesh character .glb as the crew base: scale to 1.80 m (feet at z=0), split into body / head / hand_L /
hand_R / foot_L / foot_R on clean planar cuts (neck, wrists, ankles; the shared seam edges are identical), flat pal_* colours, optional
planar dissolve on the body, and chunky hair / beard facet shells derived from the head faces. The model file is third-party with unconfirmed
licence: outputs go to a scratch folder OUTSIDE the repo; only this script and renders are committed.
blender -b --python fit_provided.py -- <in.glb> <out.blend> [--dissolve DEG] [--hair-push M] [--hair-angle DEG] [--no-planar]"""

import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1 :]
SRC, OUT = a[0], a[1]


def arg(name, default):
    return float(a[a.index(name) + 1]) if name in a else default


DISSOLVE = 0.0 if "--no-planar" in a else arg("--dissolve", 14.0)
HAIR_PUSH, HAIR_ANGLE = arg("--hair-push", 0.022), arg("--hair-angle", 16.0)
BEARD_PUSH = arg("--beard-push", 0.016)
NECK_Z, ANKLE_Z = arg("--neck-z", 1.54), arg("--ankle-z", 0.085)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SKIN, SUIT, DARK = "pal_amber", "pal_olive_khaki", "pal_gunmetal"


def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    e = json.load(open(os.path.join(ROOT, "assets/materials/palette/palette.json")))["colors"][
        name[4:]
    ]
    h = e["hex"].lstrip("#")
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*[(int(h[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], 1)
    m.roughness, m.metallic = e["roughness"], 0.0
    return m


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    bm = bmesh.new()
    for o in ms:  # bake the node transforms (0.7 parent scale) into the geometry
        t = bmesh.new()
        t.from_mesh(o.data)
        t.transform(o.matrix_world)
        me = bpy.data.meshes.new("t")
        t.to_mesh(me)
        t.free()
        bm.from_mesh(me)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    zs = [v.co.z for v in bm.verts]
    s = 1.8 / (max(zs) - min(zs))
    z0 = min(zs)
    for v in bm.verts:
        v.co = Vector((v.co.x * s, v.co.y * s, (v.co.z - z0) * s))
    return bm


def wrist_plane(bm, sx):
    """Narrowest cross-section along the shoulder->hand axis on side sx; returns (point, axis)."""
    P = np.array([v.co for v in bm.verts if sx * v.co.x > 0.28])
    tip = P[np.argmax(sx * P[:, 0])]
    sh = np.array([sx * 0.25, 0.04, 1.33])
    ax = (tip - sh) / np.linalg.norm(tip - sh)
    t = (P - sh) @ ax
    L = np.linalg.norm(tip - sh)
    best = None
    for tt in np.arange(0.70 * L, 0.82 * L, 0.005):
        q = P[np.abs(t - tt) < 0.012]
        if len(q) < 6:
            continue
        r = q - sh - np.outer((q - sh) @ ax, ax)
        w = np.linalg.norm(r.max(0) - r.min(0))
        if best is None or w < best[0]:
            best = (w, tt)
    return sh + ax * best[1], ax


def bisect(bm, co, no):
    g = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, dist=1e-6)


def part_mesh(bm, keep, name):
    b = bm.copy()
    b.faces.ensure_lookup_table()
    drop = [f for i, f in enumerate(b.faces) if not keep[i]]
    bmesh.ops.delete(b, geom=drop, context="FACES")
    for v in [v for v in b.verts if not v.link_faces]:
        b.verts.remove(v)
    me = bpy.data.meshes.new(name)
    b.to_mesh(me)
    b.free()
    return me


def link(name, me, m):
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def planar(me, deg):
    """Dissolve near-coplanar faces on interior geometry only (seam vertices/edges stay), then triangulate."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bset = {v for e in bm.edges if e.is_boundary for v in e.verts}
    verts = [v for v in bm.verts if v not in bset]
    edges = [e for e in bm.edges if not any(v in bset for v in e.verts)]
    if deg > 0:
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(deg), verts=verts, edges=edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()


def shell(head_me, name, pick, push, deg):
    bm = bmesh.new()
    bm.from_mesh(head_me)
    bm.faces.ensure_lookup_table()
    drop = [f for f in bm.faces if not pick(f.calc_center_median(), f.normal)]
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    for v in bm.verts:
        v.co += v.normal * push
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    planar(me, deg)
    return me


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def main():
    bm = load()
    cuts = [((0, 0, NECK_Z), (0, 0, 1)), ((0, 0, ANKLE_Z), (0, 0, 1))]
    p1, ax1 = wrist_plane(bm, 1.0)  # the model is symmetric: mirror so both seams match exactly
    wr = {1.0: (p1, ax1), -1.0: (p1 * np.array([-1, 1, 1]), ax1 * np.array([-1, 1, 1]))}
    for co, no in cuts:
        bisect(bm, Vector(co), Vector(no))
    for p, ax in wr.values():
        bisect(bm, Vector(p), Vector(ax))
    bm.faces.ensure_lookup_table()
    side = {"head": [], "foot": [], "hand_L": [], "hand_R": [], "body": []}
    keep = {k: [] for k in side}
    for f in bm.faces:
        c = f.calc_center_median()
        k = "body"
        if c.z > NECK_Z:
            k = "head"
        elif c.z < ANKLE_Z:
            k = "foot"
        else:
            for sx, nm in ((1.0, "hand_L"), (-1.0, "hand_R")):
                p, ax = wr[sx]
                if sx * c.x > 0.28 and (np.array(c) - p) @ ax > 0:
                    k = nm
        for kk in keep:
            keep[kk].append(kk == k or (kk == "foot" and k == "foot"))
    parts = {}
    parts["body"] = part_mesh(bm, keep["body"], "body")
    parts["head"] = part_mesh(bm, keep["head"], "head")
    parts["hand_L"] = part_mesh(bm, keep["hand_L"], "hand_L")
    parts["hand_R"] = part_mesh(bm, keep["hand_R"], "hand_R")
    fm = part_mesh(bm, keep["foot"], "foot")
    # split the feet by x sign
    for nm, sx in (("foot_L", 1.0), ("foot_R", -1.0)):
        b = bmesh.new()
        b.from_mesh(fm)
        bmesh.ops.delete(
            b, geom=[f for f in b.faces if sx * f.calc_center_median().x < 0], context="FACES"
        )
        for v in [v for v in b.verts if not v.link_faces]:
            b.verts.remove(v)
        me = bpy.data.meshes.new(nm)
        b.to_mesh(me)
        b.free()
        parts[nm] = me
    before = (
        tris(parts["body"]) if False else sum(len(p.vertices) - 2 for p in parts["body"].polygons)
    )
    body_before = parts["body"].copy()
    planar(parts["body"], DISSOLVE)
    hm = parts["head"]
    P = np.array([v.co for v in hm.vertices])
    cy, top = P[:, 1].mean(), P[:, 2].max()

    def pick_h(c, n):
        return c.z > top - 0.095 or (c.z > top - 0.17 and c.y > cy + 0.01 and abs(c.x) < 0.098)

    def pick_b(c, n):
        return top - 0.245 < c.z < top - 0.175 and c.y < cy - 0.04 and abs(c.x) < 0.085

    parts["hair"] = shell(hm, "hair", pick_h, HAIR_PUSH, HAIR_ANGLE)
    parts["beard"] = shell(hm, "beard", pick_b, BEARD_PUSH, 10.0)
    mats = {
        "body": SUIT,
        "head": SKIN,
        "hand_L": SKIN,
        "hand_R": SKIN,
        "foot_L": DARK,
        "foot_R": DARK,
        "hair": DARK,
        "beard": DARK,
    }
    for nm, me in parts.items():
        link(nm, me, mat(mats[nm]))
    bo = bpy.data.objects.new("_body_before_planar", body_before)
    bo.hide_render = bo.hide_viewport = True
    bpy.context.scene.collection.objects.link(bo)
    tri = {nm: tris(me) for nm, me in parts.items()}
    print(
        "FIT tris",
        tri,
        "total",
        sum(tri.values()),
        "body before planar",
        before,
        "dissolve",
        DISSOLVE,
        "head top",
        round(top, 3),
    )
    print("FIT wrist", {k: (v[0].round(3).tolist(), v[1].round(3).tolist()) for k, v in wr.items()})
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)


main()
