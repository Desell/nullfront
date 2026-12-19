"""EVA suit outfit (Level 1) as a separate part set on the crew skeleton landmarks.
blender -b --python make_crew_eva_L1.py -- <params.json> <out.blend>
Faceted lofts, no subdivision. Z-up, 1 unit = 1 m, scale applied, character faces -Y (left hand = +X).
Origin: ordinary parts at the feet (0,0,0); instanced gear (pads, pouches) keeps its own anchor as origin so one
mesh datablock serves both sides. Materials are provisional `pal_<entry>` placeholders (palette.json is not edited)."""

import json
import os
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew_loft as L  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def build(params_path, out_blend=None):
    P = json.load(open(params_path))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pal = json.load(open(os.path.join(ROOT, P["palette"])))["colors"]
    mats = {}
    for key, entry in P["materials"].items():
        m = bpy.data.materials.new("pal_" + entry)
        h = pal[entry]["hex"].lstrip("#")
        m.diffuse_color = (*[(int(h[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], 1.0)
        mats[key] = m
    N, EXP, STEP, BEV = P["sides"], P["exponent"], P["max_step"], P["bevel"]

    def loft(name, rings, mat, n=None, bevel=None, cap_top=False, parent=None, loc=(0, 0, 0)):
        me = L.loft_mesh(name, rings, n or N, EXP, STEP, BEV if bevel is None else bevel, cap_top)
        return L.add_object(name, me, mats[mat], loc, parent)

    objs = {}
    parent = None
    if P.get("pack_parent"):
        parent = bpy.data.objects.new(P["pack_parent"], None)
        bpy.context.scene.collection.objects.link(parent)
    for name, s in P["z_parts"].items():
        for suf, mir in (("_L", False), ("_R", True)) if s.get("mirror") else (("", False),):
            objs[name + suf] = loft(
                name + suf,
                L.z_rings(s["rings"], mir),
                s["mat"],
                s.get("sides"),
                s.get("bevel"),
                s.get("cap_top", False),
            )
    for name, s in P["limb_parts"].items():
        objs[name] = loft(
            name, L.limb_rings(s["path"], s["radii"]), s["mat"], s.get("sides"), s.get("bevel")
        )
    for name, s in P["boxes"].items():
        me = L.box_mesh(name, s["center"], s["size"])
        objs[name] = L.add_object(name, me, mats[s["mat"]])
    for name, s in P["axis_lofts"].items():
        for suf, sg in (("_L", 1), ("_R", -1)) if s.get("mirror") else (("", 1),):
            rows = [
                [r[0], r[1] * sg if s["axis"] != "x" else r[1], r[2], r[3], r[4]]
                for r in s["rings"]
            ]
            objs[name + suf] = loft(
                name + suf,
                L.axis_rings(s["axis"], rows),
                s["mat"],
                s.get("sides"),
                s.get("bevel"),
                s.get("cap_top", False),
                parent if s.get("pack") else None,
            )
    # instanced gear: ONE mesh datablock per part kind, one object per anchor
    for kind, s in P["instanced"].items():
        me = (
            L.loft_mesh(
                kind, L.z_rings(s["rings"]), s.get("sides", N), EXP, STEP, s.get("bevel", BEV)
            )
            if "rings" in s
            else L.box_mesh(kind, (0, 0, 0), s["size"])
        )
        me.materials.append(mats[s["mat"]])
        for oname, loc in s["at"].items():
            objs[oname] = L.add_object(oname, me, None, loc)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if P.get("planes"):
        L.add_planes(P, HERE)
    for o in meshes:
        o.name  # noqa: B018 (names are final)
    if out_blend:
        os.makedirs(os.path.dirname(os.path.abspath(out_blend)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_blend))
    return objs


def stats():
    objs = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("_")]
    tris = sum(len(o.data.polygons) for o in objs)
    zs = [(o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box]
    return {
        "objects": len(objs),
        "tris": tris,
        "z": (min(zs), max(zs)),
        "materials": len({m.name for o in objs for m in o.data.materials}),
    }


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1 :]
    build(a[0], a[1] if len(a) > 1 else None)
    print("EVA", stats())
