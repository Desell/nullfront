"""Geometry checks for prop assemblies: floating parts, attachment, thickness, hollowness, scale.

Works on the part objects of a prop (custom props written by cnb_prop.Prop.add), so it can run
on a saved .blend alone (check_prop.py) and again as an independent review.
"""
import json

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MM = 0.001
TOUCH = 1.0 * MM  # surfaces closer than this count as touching (overlap counts too)


def _islands(obj):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop()
            comp.append(a.index)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        out.append(set(comp))
    verts = [v.co.copy() for v in bm.verts]
    polys = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    res = []
    for comp in out:
        ps = [p for p in polys if p[0] in comp]
        if not ps:
            continue
        idx = sorted(comp)
        remap = {i: n for n, i in enumerate(idx)}
        vs = [verts[i] for i in idx]
        bvh = BVHTree.FromPolygons(vs, [[remap[i] for i in p] for p in ps])
        lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        res.append({"part": obj.name, "bvh": bvh, "verts": vs, "lo": lo, "hi": hi})
    return res


def _touch(a, b):
    if any(a["lo"][i] - TOUCH > b["hi"][i] or b["lo"][i] - TOUCH > a["hi"][i] for i in range(3)):
        return False
    if a["bvh"].overlap(b["bvh"]):
        return True
    for src, dst in ((a, b), (b, a)):
        step = max(1, len(src["verts"]) // 150)
        for v in src["verts"][::step]:
            hit = dst["bvh"].find_nearest(v)
            if hit[0] is not None and hit[3] < TOUCH:
                return True
    return False


def _components(isl, edges):
    parent = list(range(len(isl)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, j in edges:
        parent[find(i)] = find(j)
    comps = {}
    for i in range(len(isl)):
        comps.setdefault(find(i), []).append(i)
    return list(comps.values())


def check(parts, contract=None):
    """parts: {name: mesh object}. Returns {"ok", "errors", "warnings", "stats"}."""
    err, warn, stats = [], [], {}
    contract = contract or {}
    for r in contract.get("required", []):
        if r not in parts:
            err.append(f"required part missing: {r}")

    # 1. declared attachments refer to real parts; roots
    roots = [n for n, o in parts.items() if o.get("cnb_root")]
    if len(roots) != 1:
        err.append(f"exactly one root part required, found {roots}")
    for n, o in parts.items():
        for t in o.get("cnb_attach", []):
            if t not in parts:
                err.append(f"{n}: attach target '{t}' does not exist")
        if not o.get("cnb_root") and not list(o.get("cnb_attach", [])):
            err.append(f"{n}: not the root and declares no attachment (what is it fixed to?)")

    # 2. island level contact graph: the real floating-part detector
    isl = []
    for o in parts.values():
        isl += _islands(o)
    edges = []
    for i in range(len(isl)):
        for j in range(i + 1, len(isl)):
            if _touch(isl[i], isl[j]):
                edges.append((i, j))
    comps = _components(isl, edges)
    stats["islands"] = len(isl)
    stats["components"] = len(comps)
    if len(comps) > 1:
        comps.sort(key=len, reverse=True)
        for c in comps[1:]:
            names = sorted({isl[i]["part"] for i in c})
            err.append(f"FLOATING: {len(c)} loose piece(s) of {names} touch nothing in the main assembly")

    # 3. declared attachments are real contacts
    by_part = {}
    for i, s in enumerate(isl):
        by_part.setdefault(s["part"], []).append(i)
    for n, o in parts.items():
        for t in o.get("cnb_attach", []):
            if t not in parts:
                continue
            if not any(_touch(isl[i], isl[j]) for i in by_part.get(n, []) for j in by_part.get(t, [])):
                err.append(f"{n}: declared attached to '{t}' but the surfaces do not touch")

    # 4. per part: closed mesh, thickness, hollow
    for n, o in parts.items():
        me = o.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        if bad and not o.get("cnb_open"):
            err.append(f"{n}: {bad} open/non-manifold edges (not a solid)")
        mt = o.get("cnb_min_thick", 3 * MM)
        if o.get("cnb_open"):
            bm.free()
            continue
        bvh = BVHTree.FromBMesh(bm)
        thin = 1e9
        for f in bm.faces:
            c = f.calc_center_median()
            nrm = f.normal
            hit = bvh.ray_cast(c - nrm * 0.0002, -nrm, 1.0)
            if hit[0] is not None:
                thin = min(thin, hit[3] + 0.0002)
        if thin < mt - 1e-6:
            err.append(f"{n}: wall only {thin / MM:.1f} mm thick somewhere (min {mt / MM:.1f} mm)")
        stats.setdefault("thin_mm", {})[n] = round(thin / MM, 1) if thin < 1e8 else None
        hol = list(o.get("cnb_hollow", []))
        if hol:
            cx, cy, depth = hol
            zmax = max(v.co.z for v in bm.verts)
            hit = bvh.ray_cast(Vector((cx, cy, zmax + 0.05)), Vector((0, 0, -1)), 1.0)
            d = (zmax - hit[0].z) if hit[0] is not None else 0
            stats.setdefault("hollow_depth_mm", {})[n] = round(d / MM, 1)
            if d < depth:
                err.append(f"{n}: should be hollow {depth / MM:.0f} mm deep from the top, found {d / MM:.0f} mm")
        bm.free()

    # 5. standing on the ground and overall size
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for s in isl:
        for k in range(3):
            lo[k] = min(lo[k], s["lo"][k])
            hi[k] = max(hi[k], s["hi"][k])
    dims = [(hi[k] - lo[k]) / MM for k in range(3)]
    stats["size_mm"] = [round(d) for d in dims]
    if abs(lo.z) > 1.5 * MM:
        warn.append(f"lowest point at z={lo.z / MM:.1f} mm (props should rest on z=0)")
    exp = contract.get("size_mm")
    if exp:
        for d, e, ax in zip(dims, exp, "xyz"):
            if e and not (0.7 * e <= d <= 1.3 * e):
                err.append(f"size {ax}: {d:.0f} mm, expected about {e} mm")
    return {"ok": not err, "errors": err, "warnings": warn, "stats": stats}


def check_scene(scene=None):
    scene = scene or bpy.context.scene
    contract = json.loads(scene.get("cnb_prop", "{}"))
    parts = {o.name: o for o in scene.objects if o.type == "MESH" and "cnb_mat" in o.keys()}
    rep = check(parts, contract)
    rep["prop"] = contract.get("name")
    rep["parts"] = len(parts)
    return rep
