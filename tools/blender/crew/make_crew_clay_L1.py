"""Hand-built faceted clay male (crew_male_base_clay_L1): body, head, hand_L/R, foot_L/R as separate parts.
blender -b --python make_crew_clay_L1.py -- <params.json> <out.blend>
Faceted lofts only, no subdivision. Z-up, 1 unit = 1 m, scale applied, origin at the feet, faces -Y (left hand = +X)."""

import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew_loft as L  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def hf_geom(c):
    """Head as a polar height field: elliptic rings (rows: [z, cx, hw, cy, hd]) pushed in/out by Gaussian bumps
    (brow, eye sockets, nose, lips, chin, cheekbones...). angle 0 = straight ahead (-Y), positive toward +X."""
    rows = sorted(c["rows"])
    n, exp = c["sides"], c.get("exp", 2.3)
    zs = c["zs"]

    def interp(z):
        for a, b in zip(rows, rows[1:], strict=False):
            if a[0] <= z <= b[0]:
                t = (z - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0
                return [a[i] + (b[i] - a[i]) * t for i in range(1, 5)]
        r = rows[0] if z < rows[0][0] else rows[-1]
        return r[1:5]

    pts = []
    for i, z in enumerate(zs):
        cx, hw, cy, hd = interp(z)
        ring = []
        for k in range(n):
            phi = 2 * math.pi * (k + (0.5 if i % 2 else 0.0)) / n
            sp, cp = math.sin(phi), math.cos(phi)
            ex = math.copysign(abs(sp) ** (2 / exp), sp)
            ey = math.copysign(abs(cp) ** (2 / exp), cp)
            x, y = cx + hw * ex, cy - hd * ey
            amp = 0.0
            for bz, bphi, sz, sphi, a in c["bumps"]:
                d = (math.degrees(phi) - bphi + 180) % 360 - 180
                amp += a * math.exp(-(((z - bz) / sz) ** 2)) * math.exp(-((d / sphi) ** 2))
            v = Vector((x - cx, y - cy, 0))
            if v.length > 1e-9:
                v.normalize()
            ring.append((x + v.x * amp, y + v.y * amp, z))
        pts.append(ring)
    return L.strip_geom(pts, True)


def component_geom(c, exp0, step):
    kind = c["kind"]
    if kind == "hf":
        return hf_geom(c)
    n = c.get("sides", 12)
    exp = c.get("exp", exp0)
    if kind == "z":
        rings = L.z_rings(c["rows"], c.get("mirror", False))
    elif kind == "axis":
        rings = L.axis_rings(c["axis"], c["rows"])
    else:
        rings = L.limb_rings(c["path"], c["radii"])
    return L.loft_geom(
        rings,
        n,
        exp,
        c.get("step", step),
        c.get("bevel", 0.0),
        c.get("cap_top", False),
        c.get("stagger", False),
    )


def build(params_path, out_blend=None):
    P = json.load(open(params_path))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pal = json.load(open(os.path.join(ROOT, P["palette"])))["colors"][P["material"]]["hex"].lstrip(
        "#"
    )
    mat = bpy.data.materials.new("pal_" + P["material"])
    mat.diffuse_color = (*[(int(pal[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], 1.0)
    objs = {}
    for part, comps in P["components"].items():
        geoms = [component_geom(c, P["exponent"], P["max_step"]) for c in comps]
        me = L.join_geoms(part, geoms)
        objs[part] = L.add_object(part, me, mat)
    if P.get("planes"):
        L.add_planes(P, HERE)
        add_closeup_planes(P)
    if out_blend:
        os.makedirs(os.path.dirname(os.path.abspath(out_blend)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_blend))
    return objs


def add_closeup_planes(P):
    """Extra reference planes (helpers, '_' prefix) behind the head and next to the left hand."""
    docs = os.path.join(HERE, "..", "..", "..", "docs", "art", "crew")
    for key, loc, rot in (
        ("head_front", (0.0, 0.8, 1.66), (math.radians(90), 0, 0)),
        ("head_side", (0.8, 0.0, 1.66), (math.radians(90), 0, math.radians(-90))),
        ("hand_palm", (0.0, 0.8, 0.82), (math.radians(90), 0, 0)),
    ):
        c = P["closeups"][key]
        path = os.path.abspath(os.path.join(docs, c["image"]))
        if not os.path.exists(path):
            continue
        img = bpy.data.images.load(path)
        w, h = img.size[0] / c["ppm"], img.size[1] / c["ppm"]
        bpy.ops.mesh.primitive_plane_add(size=1)
        o = bpy.context.object
        o.name = f"_ref_{key}"
        o.rotation_euler = rot
        o.scale = (w, h, 1)
        o.location = (loc[0] + (0.7 if key == "hand_palm" else 0.0), loc[1], loc[2])
        m = bpy.data.materials.new(f"_ref_{key}_mat")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        em = nt.nodes.new("ShaderNodeEmission")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        m.diffuse_color = (1, 1, 1, 1)
        o.data.materials.append(m)
        o.hide_select = True
        o.hide_render = True


def stats():
    objs = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("_")]
    per = {o.name: len(o.data.polygons) for o in objs}
    zs = [(o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box]
    return {"tris": sum(per.values()), "per_part": per, "z": (round(min(zs), 4), round(max(zs), 4))}


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1 :]
    build(a[0], a[1] if len(a) > 1 else None)
    print("CLAY", stats())
