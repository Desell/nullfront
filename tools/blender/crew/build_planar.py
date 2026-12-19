"""Very low-poly planar crew body for the PRIMARY style concept (ref 57, then 50): a few dozen big flat planes per part, blank
face (nose wedge, brow, jaw planes), chunky hair and beard facets as separate parts. Method: collapse Decimate at a very low
ratio (seam-protected) + planar Decimate, applied, triangulated, flat shaded. No subdivision, no gear.
blender -b --python build_planar.py -- <crew_male_stylised_tunable.blend> <out_dir> [--body N --head N --hand N --boot N --angle DEG]
Writes crew_male_planar_tunable.blend (Decimate modifiers 'Simplify' + 'Planar' exposed per part) and crew_male_planar_L3.blend."""

import math
import os
import sys

import bmesh
import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1 :]
SRC, OUT = a[0], a[1]


def arg(name, default):
    return float(a[a.index(name) + 1]) if name in a else default


TARGET = {"body": arg("--body", 560), "head": arg("--head", 230), "hand_L": arg("--hand", 64), "hand_R": arg("--hand", 64),
          "foot_L": arg("--boot", 90), "foot_R": arg("--boot", 90), "hair": arg("--hair", 70), "beard": arg("--beard", 40)}  # fmt: skip
ANGLE = arg("--angle", 16.0)
PROTECT_W = arg("--prot", 0.15)
ANGLES = {"body": arg("--abody", 20.0), "head": arg("--ahead", 22.0)}
HAIR_PUSH = arg("--hairpush", 0.022)
SKIN, SUIT, DARK = "pal_amber", "pal_olive_khaki", "pal_gunmetal"
MAT_OF = {
    "body": SUIT,
    "head": SKIN,
    "hand_L": SKIN,
    "hand_R": SKIN,
    "foot_L": DARK,
    "foot_R": DARK,
    "hair": DARK,
    "beard": DARK,
}


def mat(name):
    import json

    m = bpy.data.materials.get(name)
    if m:
        return m
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    e = json.load(open(os.path.join(root, "assets/materials/palette/palette.json")))["colors"][
        name[4:]
    ]
    h = e["hex"].lstrip("#")
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*[(int(h[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], 1)
    m.roughness, m.metallic = e["roughness"], e["metallic"]
    return m


def tri_count(o):
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return sum(len(p.vertices) - 2 for p in me.polygons)


def boundary_set(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    s = {v.index for e in bm.edges if e.is_boundary for v in e.verts}
    bm.free()
    return s


def triangulate(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()


def add_decimation(o, target):
    """Seam-protected collapse + planar Decimate; the collapse ratio is bisected so the evaluated tris hit the target."""
    triangulate(o.data)
    vg = o.vertex_groups.new(name="protect")
    bset = boundary_set(o.data)
    for v in o.data.vertices:
        vg.add([v.index], PROTECT_W if v.index in bset else 1.0, "REPLACE")
    c = o.modifiers.new("Simplify", "DECIMATE")
    c.decimate_type, c.use_collapse_triangulate = "COLLAPSE", True
    c.vertex_group, c.vertex_group_factor = "protect", 1.0
    p = o.modifiers.new("Planar", "DECIMATE")
    p.decimate_type, p.angle_limit, p.use_dissolve_boundaries = (
        "DISSOLVE",
        math.radians(ANGLES.get(o.name.split(".")[0], ANGLE)),
        False,
    )
    p.delimit = {"NORMAL"}
    lo, hi = 0.002, 1.0
    for _ in range(14):
        c.ratio = (lo * hi) ** 0.5
        n = tri_count(o)
        if n > target:
            hi = c.ratio
        else:
            lo = c.ratio
    c.ratio = lo
    for pl in o.data.polygons:
        pl.use_smooth = False


def derive(head, name, pick, push):
    """Separate chunky shell from the dense head faces chosen by pick(face centre, normal), pushed outward along normals."""
    bm = bmesh.new()
    bm.from_mesh(head.data)
    keep = [f for f in bm.faces if pick(f.calc_center_median(), f.normal)]
    for f in bm.faces:
        f.select = False
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context="FACES")
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        v.co += v.normal * push
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    ob = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
    for o in ob.values():
        for m in list(o.modifiers):
            o.modifiers.remove(m)
        o.vertex_groups.clear()
    head = ob["head"]
    P = np.array([v.co for v in head.data.vertices])
    # blank face: flatten the eye band (lids, sockets) on the dense head before decimating; nose wedge and brow stay
    bm = bmesh.new()
    bm.from_mesh(head.data)
    zt = P[:, 2].max()
    eyes = [
        v
        for v in bm.verts
        if zt - 0.215 < v.co.z < zt - 0.160
        and v.co.y < P[:, 1].mean() - 0.04
        and abs(v.co.x) < 0.095
    ]
    for _ in range(25):
        bmesh.ops.smooth_vert(
            bm, verts=eyes, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True
        )
    bm.to_mesh(head.data)
    bm.free()
    P = np.array([v.co for v in head.data.vertices])
    cy, top = P[:, 1].mean(), P[:, 2].max()
    print("HEAD bbox", P.min(0).round(3), P.max(0).round(3))
    # hair: crown + back/sides above the ear line; beard: chin and jaw front. Chosen from the DENSE head, pushed out.
    hair = derive(
        head,
        "hair",
        lambda c, n: (
            c.z > top - 0.115 or (c.z > top - 0.205 and c.y > cy + 0.01 and abs(c.x) < 0.2)
        ),
        HAIR_PUSH,
    )
    beard = derive(
        head,
        "beard",
        lambda c, n: top - 0.325 < c.z < top - 0.235 and c.y < cy - 0.02 and abs(c.x) < 0.085,
        0.012,
    )
    ob["hair"], ob["beard"] = hair, beard
    # the head itself loses the hair-covered scalp only visually (hair sits on top); keep the full skull underneath
    mats = {n: mat(MAT_OF[n]) for n in ob}
    for n, o in ob.items():
        o.data.materials.clear()
        o.data.materials.append(mats[n])
    dense = {n: tri_count(o) for n, o in ob.items()}
    for n, o in ob.items():
        o.data.update()
        bpy.context.view_layer.objects.active = o
        add_decimation(o, TARGET[n])
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "crew_male_planar_tunable.blend"))
    tris = {}
    for n, o in ob.items():
        bpy.context.view_layer.objects.active = o
        for m in ("Simplify", "Planar"):
            bpy.ops.object.modifier_apply(modifier=m)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(
            bm, verts=bm.verts, dist=0.008
        )  # welds the sliver ring left at the collar seam
        bmesh.ops.dissolve_degenerate(bm, dist=0.004, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        for pl in o.data.polygons:
            pl.use_smooth = False
        o.vertex_groups.clear()
        tris[n] = len(o.data.polygons)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    zs = [v.co.z for o in ob.values() for v in o.data.vertices]
    print(
        "PLANAR dense",
        dense,
        "tris",
        sum(tris.values()),
        tris,
        "zmax",
        round(max(zs), 3),
        "zmin",
        round(min(zs), 3),
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "crew_male_planar_L3.blend"))


main()
