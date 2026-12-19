"""Shared loft helpers for the crew generators (Blender / bpy): rounded ring lofts, boxes, reference planes.
Rings are (centre, e1, e2, r1, r2); lofts are faceted (flat shading) and never use a subdivision modifier."""

import math
import os
import bpy
import bmesh
from mathutils import Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def ring_pts(c, e1, e2, r1, r2, n, exp, phase=0.0):
    pts = []
    for k in range(n):
        t = 2 * math.pi * (k + 0.5 + phase) / n
        ct, st = math.cos(t), math.sin(t)
        x = math.copysign(abs(ct) ** (2 / exp), ct)
        y = math.copysign(abs(st) ** (2 / exp), st)
        pts.append(c + e1 * (x * r1) + e2 * (y * r2))
    return pts


def refine(rings, step):
    out = [rings[0]]
    for a, b in zip(rings, rings[1:], strict=False):
        k = max(1, math.ceil((b[0] - a[0]).length / step))
        for i in range(1, k + 1):
            t = i / k
            out.append(
                (a[0].lerp(b[0], t), a[1], a[2], a[3] + (b[3] - a[3]) * t, a[4] + (b[4] - a[4]) * t)
            )
    return out


def loft_mesh(name, rings, n, exp, step, bevel=0.0, cap_top=False):
    """Closed loft through rings (bottom cap, top cap). bevel > 0 adds inset end rings (natural rounded edge)."""
    verts, faces = loft_geom(rings, n, exp, step, bevel, cap_top)
    return finish_mesh(name, verts, faces)


def loft_geom(rings, n, exp, step, bevel=0.0, cap_top=False, stagger=False):
    rings = refine(rings, step)
    seq = list(rings)
    if bevel > 0:
        c, e1, e2, r1, r2 = seq[0]
        ax = (seq[1][0] - c).normalized()
        seq = [(c, e1, e2, r1 * 0.8, r2 * 0.8), (c + ax * bevel, e1, e2, r1, r2)] + seq[1:]
        c, e1, e2, r1, r2 = seq[-1]
        ax = (c - seq[-2][0]).normalized()
        seq[-1] = (c - ax * bevel, e1, e2, r1, r2)
        seq.append((c, e1, e2, r1 * 0.8, r2 * 0.8))
    if cap_top:
        c, e1, e2, r1, r2 = seq[-1]
        ax = (c - seq[-2][0]).normalized()
        seq.append((c + ax * min(0.012, r1 * 0.3), e1, e2, r1 * 0.45, r2 * 0.45))
    pts = [ring_pts(*r, n, exp, 0.5 * (i % 2) if stagger else 0.0) for i, r in enumerate(seq)]
    return strip_geom(pts, stagger)


def strip_geom(pts, stagger=False):
    """Faces between consecutive point rings (n points each) plus fan-free end caps.
    stagger: alternate rings are rotated half a step, giving triangle facets instead of quads."""
    n = len(pts[0])
    verts = [tuple(p) for ring in pts for p in ring]
    faces = []
    for i in range(len(pts) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            if not stagger:
                faces.append((a, b, b + n, a + n))
            elif i % 2 == 0:
                faces += [(a, b, a + n), (b, b + n, a + n)]
            else:
                faces += [(a + n, a, b + n), (a, b, b + n)]
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range((len(pts) - 1) * n, len(pts) * n)))
    return verts, faces


def box_mesh(name, center, size):
    cx, cy, cz = center
    hx, hy, hz = (s / 2 for s in size)
    v = [
        (cx + sx * hx, cy + sy * hy, cz + sz * hz)
        for sx in (-1, 1)
        for sy in (-1, 1)
        for sz in (-1, 1)
    ]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return finish_mesh(name, v, f)


def finish_mesh(name, verts, faces):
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
    return me


def add_object(name, mesh, material, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if material is not None and not mesh.materials:
        mesh.materials.append(material)
    if parent is not None:
        o.parent = parent
    return o


def z_rings(rows, mirror=False):
    """[z, cx, hw, cy, hd] rows -> rings, bottom to top."""
    r = [(Vector((-cx if mirror else cx, cy, z)), X, Y, hw, hd) for z, cx, hw, cy, hd in rows]
    if r[0][0].z > r[-1][0].z:
        r.reverse()
    return r


def axis_rings(axis, rows):
    """[a, c1, c2, r1, r2] along axis 'x'|'y'|'z'; y: (x, z) centre, x: (y, z), z: (x, y)."""
    out = []
    for a, c1, c2, r1, r2 in rows:
        if axis == "y":
            out.append((Vector((c1, a, c2)), X, Z, r1, r2))
        elif axis == "x":
            out.append((Vector((a, c1, c2)), Y, Z, r1, r2))
        else:
            out.append((Vector((c1, c2, a)), X, Y, r1, r2))
    return out


def limb_rings(path, radii):
    path = [Vector(p) for p in path]
    out = []
    for i, (p, (rs, rd)) in enumerate(zip(path, radii, strict=False)):
        a = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        helper = Z if abs(a.dot(Y)) > 0.7 else Y
        e1 = a.cross(helper).normalized()
        e2 = e1.cross(a).normalized()
        out.append((p, e1, e2, rs, rd))
    return out


def add_planes(P, here):
    """True-scale semi-transparent reference planes; helper names start with '_' so export skips them."""
    PL = P["planes"]
    ppm = P["render"]["px_per_m"]
    for view, (loc, rot) in {
        "front": ((0, 0.6, 0), (math.radians(90), 0, 0)),
        "side": ((0.6, 0, 0), (math.radians(90), 0, math.radians(-90))),
        "back": ((0, -0.6, 0), (math.radians(90), 0, math.radians(180))),
    }.items():
        img = bpy.data.images.load(
            os.path.abspath(os.path.join(here, PL["dir"], f"{PL['prefix']}_plane_{view}.png"))
        )
        w, h = PL["w"] / ppm, PL["h"] / ppm
        bpy.ops.mesh.primitive_plane_add(size=1)
        o = bpy.context.object
        o.name = f"_ref_{view}"
        o.rotation_euler = rot
        o.location = (loc[0], loc[1], PL["z0"] + h / 2)
        o.scale = (w, h, 1)
        m = bpy.data.materials.new(f"_ref_{view}_mat")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        em = nt.nodes.new("ShaderNodeEmission")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = PL["alpha"]
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
        m.diffuse_color = (1, 1, 1, PL["alpha"])
        o.data.materials.append(m)
        o.hide_select = True
        o.hide_render = True


def join_geoms(name, geoms):
    """Merge several (verts, faces) lists into one mesh (overlapping shells stay separate islands)."""
    verts, faces = [], []
    for v, f in geoms:
        off = len(verts)
        verts += v
        faces += [tuple(i + off for i in face) for face in f]
    return finish_mesh(name, verts, faces)
