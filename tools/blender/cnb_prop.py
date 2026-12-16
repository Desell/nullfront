"""Object-based prop modelling kit (see docs/art/PROP_PROCESS.md).

Props are assemblies of named, connected parts at real scale (metres, Z up, front = -Y).
Every part declares what it attaches to; cnb_propcheck.py proves it with geometry.
Look (palette, wear, lighting) lives here and in render code only, so it can be swapped
without touching the part logic in art/blender/props/*.py.
"""
import json
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MM = 0.001
ROOT = Path(__file__).resolve().parents[2]

# ---- look: one place (sRGB hex) ------------------------------------------------
PAL = {
    "putty": "#B3B3AA", "trim": "#8E8C84", "panel_dark": "#6F716F", "machine": "#4A4D4F",
    "enamel": "#CFC8B6", "rust": "#8A4B2E", "bare": "#9A9A94", "coffee": "#4A2C1A", "screen_dim": "#2F8F55",
    "crt_beige": "#CFC6AE", "keycap": "#A9A38F", "keycap_dark": "#6E6A5C", "bolt": "#6A6A66",
    "cable": "#3A3D3C", "wood_dark": "#5A4A3A", "teal": "#4FD6C4",
    "screen": "#5CFF8A", "amber": "#FFB347", "screen_teal": "#5FE8D2", "glass_dark": "#1D5553", "red_paint": "#B5402E", "led_red": "#FF5A3A", "led_green": "#7CFF8A",
}


def lin(hexcol: str):
    h = hexcol.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def auto_bevel(dim_min: float) -> float:
    return max(1.2 * MM, min(25 * MM, 0.06 * dim_min))


# ---- geometry builders (return a bmesh; positions are world metres) -------------

def _finish(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def box(size, center=(0, 0, 0), bevel=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0] + center[0], v.co.y * size[1] + center[1], v.co.z * size[2] + center[2]))
    if bevel is None:
        bevel = auto_bevel(min(size))
    if bevel > 0:
        do_bevel(bm, bevel)
    return _finish(bm)


def do_bevel(bm, off, edges=None):
    """One-segment chamfer; new faces get material_index 1 (edge highlight / wear)."""
    edges = edges if edges is not None else bm.edges[:]
    bmesh.ops.bevel(bm, geom=edges, offset=off, offset_type="OFFSET", segments=1,
                    affect="EDGES", clamp_overlap=True, material=1)


def hull(points, bevel=0.0):
    """Convex hull of points (tapered housings, wedges). Coplanar tris merged to quads."""
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(p)) for p in points]
    res = bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
    bmesh.ops.delete(bm, geom=res["geom_interior"] + res["geom_unused"], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts[:], edges=bm.edges[:])
    if bevel > 0:
        do_bevel(bm, bevel)
    return _finish(bm)


def prism_xz(pts, y0, y1, bevel=None):
    """Polygon (x, z points, CCW from front) extruded along Y from y0 to y1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    _finish(bm)
    if bevel is None:
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        bevel = auto_bevel(min(abs(y1 - y0), max(xs) - min(xs), max(zs) - min(zs)))
    if bevel > 0:
        do_bevel(bm, bevel)
    return _finish(bm)


def cut_poly(w, h, cut):
    """Rectangle (centred, x/z) with 45 degree cut corners, as prism_xz points."""
    x, z, c = w / 2, h / 2, cut
    return [(-x + c, -z), (x - c, -z), (x, -z + c), (x, z - c), (x - c, z), (-x + c, z), (-x, z - c), (-x, -z + c)]


def prism_xy(pts, z0, z1, bevel=None):
    """Polygon (x, y points, CCW from above) extruded along Z (desk tops, plates)."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in pts]
    b = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    _finish(bm)
    if bevel is None:
        bevel = auto_bevel(abs(z1 - z0))
    if bevel > 0:
        do_bevel(bm, bevel)
    return _finish(bm)


def cyl_y(r, y0, y1, cx, cz, seg=12, r_top=None, bevel=None):
    """Cylinder whose axis runs along Y (knobs on a front face)."""
    bm = cyl(r, y0, y1, seg, (cx, cz), r_top, bevel)
    for v in bm.verts:
        v.co = Vector((v.co.x, v.co.z, v.co.y))
    return _finish(bm)


def rot_x(bm, angle, move=(0, 0, 0)):
    """Rotate about the X axis through the origin, then translate."""
    c, s = math.cos(angle), math.sin(angle)
    for v in bm.verts:
        v.co = Vector((v.co.x + move[0], v.co.y * c - v.co.z * s + move[1], v.co.y * s + v.co.z * c + move[2]))
    return _finish(bm)


def lathe(profile, seg=14, center=(0, 0), rot=0.0):
    """Surface of revolution about Z. profile = [(r, z), ...] running along a closed section
    whose ends touch the axis (r == 0): outer bottom -> wall -> rim -> inner wall -> inner floor."""
    bm = bmesh.new()
    rings = []
    flags = [(pt[2] if len(pt) > 2 else 0) for pt in profile]
    for pt in profile:
        r, z = pt[0], pt[1]
        if r < 1e-9:
            v = bm.verts.new((center[0], center[1], z))
            rings.append([v] * seg)
        else:
            rings.append([bm.verts.new((center[0] + r * math.cos(rot + 2 * math.pi * j / seg),
                                        center[1] + r * math.sin(rot + 2 * math.pi * j / seg), z))
                          for j in range(seg)])
    for i in range(len(profile) - 1):
        for j in range(seg):
            k = (j + 1) % seg
            vs = [rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]]
            out = [v for n, v in enumerate(vs) if v is not vs[n - 1]]
            if len(out) >= 3 and len(set(out)) == len(out):
                bm.faces.new(out).material_index = flags[i]  # flag 1 on a point = chamfer segment
    return _finish(bm)


def cyl(r, z0, z1, seg=12, center=(0, 0), r_top=None, bevel=None, rot=0.0):
    r_top = r if r_top is None else r_top
    bm = lathe([(0, z0), (r, z0), (r_top, z1), (0, z1)], seg, center, rot)
    if bevel is None:
        bevel = auto_bevel(min(2 * min(r, r_top), abs(z1 - z0)))
    if bevel > 0:
        do_bevel(bm, bevel)
    return _finish(bm)


def sweep(path, section, bevel=0.0, up=(0, 1, 0)):
    """Extrude a 2D section [(u, v), ...] (u along `up`-ish normal, v across) along a 3D path.
    Ends are capped. Use many path points on curves (mitre error is not corrected)."""
    P = [Vector(p) for p in path]
    U0 = Vector(up)
    bm = bmesh.new()
    rings = []
    n = len(P)
    for i, p in enumerate(P):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = (U0 - t * U0.dot(t)).normalized()
        bn = t.cross(nrm).normalized()
        rings.append([bm.verts.new(p + nrm * u + bn * v) for u, v in section])
    m = len(section)
    for i in range(n - 1):
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    _finish(bm)
    if bevel > 0:
        do_bevel(bm, bevel)
    return _finish(bm)


def rect_section(w, t):
    return [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)]


def oct_section(r):
    return [(r * math.cos(a * math.pi / 4 + math.pi / 8), r * math.sin(a * math.pi / 4 + math.pi / 8)) for a in range(8)]


def pocket(bm, face, lip, depth, slope=None, widen_top=0.0):
    """Recess `face` by `depth`. `lip` is the flat border left around it (0 = slope starts at the face edge,
    as for finger grips); `slope` is the width of the angled wall (default = depth). widen_top > 0 flares the
    opening towards +Z (the trapezoid grips in the references). Returns the pocket floor face."""
    slope = depth if slope is None else slope
    if lip > 0:
        bmesh.ops.inset_region(bm, faces=[face], thickness=lip, depth=0.0, use_even_offset=True, use_boundary=True)
    res = bmesh.ops.inset_region(bm, faces=[face], thickness=slope, depth=-depth, use_even_offset=True,
                                 use_boundary=True)
    if widen_top:
        zs = [v.co.z for v in face.verts]
        z0, z1 = min(zs), max(zs)
        cx = sum(v.co.x for v in face.verts) / len(face.verts)
        for v in face.verts:
            f = 1.0 + widen_top * (v.co.z - z0) / max(z1 - z0, 1e-6)
            v.co.x = cx + (v.co.x - cx) * f
    for f in res["faces"]:
        f.material_index = 1
    return face


def cut_rect(bm, face, x0, x1, z0, z1):
    """Split a face lying in an XZ plane (normal +-Y) so that the rectangle [x0,x1] x [z0,z1] becomes
    its own face (for a pocket). Returns that face."""
    y = face.calc_center_median().y
    for axis, val in ((0, x0), (0, x1), (2, z0), (2, z1)):
        geom = [g for g in bm.verts[:] + bm.edges[:] + bm.faces[:]
                if all(abs(v.co.y - y) < 0.2 * MM for v in (g.verts if hasattr(g, "verts") else [g]))]
        no = Vector((1, 0, 0)) if axis == 0 else Vector((0, 0, 1))
        co = Vector((val, y, val)) if axis == 2 else Vector((val, y, 0))
        if axis == 2:
            co = Vector((0, y, val))
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=1e-6)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    best = min((f for f in bm.faces if abs(f.calc_center_median().y - y) < 0.2 * MM),
               key=lambda f: (f.calc_center_median() - Vector((cx, y, cz))).length)
    return best


def face_facing(bm, direction):
    d = Vector(direction).normalized()
    return max(bm.faces, key=lambda f: (f.normal.dot(d), f.calc_area()))


def hex_bolt(pos, normal=(0, -1, 0), r=6 * MM, h=2 * MM):
    """Hex bolt head seated in a surface: base is 0.6 mm below the surface so it overlaps."""
    n = Vector(normal).normalized()
    bm = bmesh.new()
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(a).normalized()
    v = n.cross(u).normalized()
    base = Vector(pos) - n * 0.8 * MM
    lo = [bm.verts.new(base + (u * math.cos(k * math.pi / 3) + v * math.sin(k * math.pi / 3)) * r) for k in range(6)]
    hi = [bm.verts.new(base + n * (h + 0.8 * MM) + (u * math.cos(k * math.pi / 3) + v * math.sin(k * math.pi / 3)) * r * 0.9)
          for k in range(6)]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    for k in range(6):
        j = (k + 1) % 6
        bm.faces.new((lo[k], lo[j], hi[j], hi[k]))
    return _finish(bm)


def merge(bms):
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("tmp")
        b.to_mesh(me)
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
        b.free()
    return _finish(out)


# ---- the prop container ---------------------------------------------------------

class Prop:
    def __init__(self, name, seed=1, size_mm=None, required=(), ao_dist=0.06):
        self.name = name
        self.rng = random.Random(seed)
        self.parts = {}
        self.size_mm = size_mm
        self.required = list(required)
        self.ao_dist = ao_dist
        self.focus = []  # (label, (x, y, z), radius_m) close-up targets
        self.coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self.coll)

    def add(self, name, bm, mat, attach=(), root=False, min_thick=None, hollow=None, emit=None,
            wear=0.0, wear_mat="bare", open_mesh=False, ao=True, ground=False):
        """attach: names of parts this one physically touches/fuses into (root has none).
        min_thick: thinnest allowed local wall (m); default 3 mm. hollow: (cx, cy, min_depth_m)
        for vessels that must be open from +Z. emit: strength for glowing parts."""
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = False
        obj = bpy.data.objects.new(name, me)
        self.coll.objects.link(obj)
        obj["cnb_mat"] = mat
        obj["cnb_attach"] = list(attach)
        obj["cnb_root"] = bool(root)
        obj["cnb_min_thick"] = 3 * MM if min_thick is None else float(min_thick)
        obj["cnb_hollow"] = list(hollow) if hollow else []
        obj["cnb_emit"] = float(emit) if emit else 0.0
        obj["cnb_wear"] = wear
        obj["cnb_wear_mat"] = wear_mat
        obj["cnb_open"] = bool(open_mesh)
        obj["cnb_ao"] = bool(ao)
        self.parts[name] = obj
        return obj

    def seal(self):
        """Write the contract into the scene so the checker can run on the saved .blend alone."""
        bpy.context.scene["cnb_prop"] = json.dumps({
            "name": self.name, "required": self.required, "size_mm": self.size_mm,
            "focus": self.focus, "ao_dist": self.ao_dist})


# ---- vertex-colour painting (palette, edge highlight, AO, wear) ------------------

def paint(prop: Prop, samples=14):
    objs = list(prop.parts.values())
    verts, polys, off = [], [], 0
    for o in objs:
        if not o["cnb_ao"]:
            continue
        me = o.data
        verts += [v.co.copy() for v in me.vertices]
        polys += [tuple(i + off for i in p.vertices) for p in me.polygons]
        off += len(me.vertices)
    bvh = BVHTree.FromPolygons(verts, polys)
    dirs = []
    for i in range(samples):  # fibonacci hemisphere
        z = (i + 0.5) / samples
        r = math.sqrt(1 - z * z)
        a = i * 2.399963
        dirs.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    zmax = max(max(v.co.z for v in o.data.vertices) for o in objs)
    light = Vector((-0.3, -0.5, 0.8)).normalized()
    rng = random.Random(7)
    for o in objs:
        me = o.data
        for a in list(me.color_attributes):
            me.color_attributes.remove(a)
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        emit = o["cnb_emit"] > 0
        base = lin(PAL[o["cnb_mat"]])
        wear_c = lin(PAL[o["cnb_wear_mat"]])
        for p in me.polygons:
            n = p.normal
            ft = rng.uniform(0.97, 1.03)
            edge = p.material_index == 1
            scuff = (not edge) and rng.random() < o["cnb_wear"] * 0.25
            for li in p.loop_indices:
                worn = edge and rng.random() < o["cnb_wear"]  # per corner: chips fade across the chamfer
                v = me.vertices[me.loops[li].vertex_index].co
                if emit:
                    attr.data[li].color = (*base, 1.0)
                    continue
                c = list(wear_c if worn else base)
                tone = 0.70 + 0.30 * max(0.0, n.dot(light)) + (0.0 if n.z > -0.5 else -0.08)
                tone *= 0.86 + 0.14 * min(1.0, max(0.0, v.z) / max(zmax, 1e-6))
                if edge:
                    tone *= 1.16
                if scuff:
                    tone *= 0.82
                ao = 1.0
                if o["cnb_ao"]:
                    org = v + n * 0.3 * MM
                    hits = 0
                    t = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
                    b = n.cross(t)
                    for d in dirs:
                        w = t * d.x + b * d.y + n * d.z
                        if bvh.ray_cast(org, w, prop.ao_dist)[0] is not None:
                            hits += 1
                    ao = 1.0 - hits / samples
                tone *= 0.50 + 0.50 * ao
                attr.data[li].color = (c[0] * tone * ft, c[1] * tone * ft, c[2] * tone * ft, 1.0)
        me.color_attributes.active_color = attr
        me.color_attributes.render_color_index = list(me.color_attributes).index(attr)


def make_materials(prop: Prop):
    base = bpy.data.materials.new("cnb_prop")
    base.use_nodes = True
    nt = base.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = nt.nodes["Material Output"]
    col = nt.nodes.new("ShaderNodeAttribute")
    col.attribute_name = "Col"
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.85
    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.2
    except KeyError:
        pass
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    for o in prop.parts.values():
        if o["cnb_emit"] > 0:
            m = bpy.data.materials.new("emit_" + o.name)
            m.use_nodes = True
            t = m.node_tree
            b = t.nodes["Principled BSDF"]
            c = t.nodes.new("ShaderNodeAttribute")
            c.attribute_name = "Col"
            t.links.new(c.outputs["Color"], b.inputs["Base Color"])
            t.links.new(c.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = o["cnb_emit"]
            b.inputs["Roughness"].default_value = 0.6
            o.data.materials.append(m)
        else:
            o.data.materials.append(base)


def save_blend(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


def export_glb(prop: Prop, path: Path):
    """Each part exported as its own named node, so Godot (and tests) look parts up by name."""
    path.parent.mkdir(parents=True, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in prop.parts.values():
        o.select_set(True)
    bpy.context.view_layer.objects.active = next(iter(prop.parts.values()))
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_normals=True, export_materials="EXPORT",
                              export_cameras=False, export_lights=False, export_extras=False,
                              export_vertex_color="ACTIVE")


# ---- preview rendering ----------------------------------------------------------

def _bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def render_views(prop: Prop, out_dir: Path, size=800, samples=48):
    """front / side / top / three-quarter, plus one close-up per focus target."""
    scene = bpy.context.scene
    objs = list(prop.parts.values())
    lo, hi = _bbox(objs)
    c = (lo + hi) / 2
    ext = max(hi - lo)
    # backdrop floor
    bm = bmesh.new()
    s = ext * 6
    vs = [bm.verts.new(p) for p in ((-s, -s, lo.z), (s, -s, lo.z), (s, s, lo.z), (-s, s, lo.z))]
    bm.faces.new(vs)
    me = bpy.data.meshes.new("floor")
    bm.to_mesh(me)
    floor = bpy.data.objects.new("_floor", me)
    scene.collection.objects.link(floor)
    fm = bpy.data.materials.new("floor")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin("#7C8088"), 1)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    me.materials.append(fm)
    # world: cool dim ambient
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*lin("#7E8FA6"), 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.22
    scene.world = w

    def light(name, loc, energy, colour, size_m):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.color, d.size = energy, colour, size_m
        o = bpy.data.objects.new(name, d)
        scene.collection.objects.link(o)
        o.location = loc
        t = o.constraints.new("TRACK_TO")
        tgt = bpy.data.objects.new(name + "_t", None)
        tgt.location = c
        scene.collection.objects.link(tgt)
        t.target, t.track_axis, t.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"

    k = ext
    for nm, off, e, col, sz in (("key", (-1.4, -1.8, 2.2), 22, "#FFF1DC", 1.6), ("fill", (2.2, -1.2, 0.9), 7, "#9DB6E0", 2.0),
                                ("rim", (0.6, 2.2, 1.4), 14, "#7FE8DA", 1.2)):
        pos = c + Vector(off) * k
        light(nm, pos, e * (pos - c).length ** 2, lin(col), sz * k)

    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        pref = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA"):
            try:
                pref.compute_device_type = t
                pref.get_devices()
                if any(d.type != "CPU" for d in pref.devices):
                    for d in pref.devices:
                        d.use = d.type != "CPU"
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        pass
    scene.render.resolution_x = scene.render.resolution_y = size
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass  # no OCIO config in this build: Standard
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.exposure = -0.3

    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_d.lens = 70
    cam_d.clip_start = 0.002
    cam_d.clip_end = 50.0

    def shoot(label, eye, target, fit):
        cam.location = eye
        ortho = label in ("front", "side", "top")
        cam_d.type = "ORTHO" if ortho else "PERSP"
        d = (Vector(target) - Vector(eye))
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        dist = d.length
        cam_d.lens = 36.0 * dist / (2 * fit)
        cam_d.ortho_scale = 2 * fit
        scene.render.filepath = str(out_dir / f"{prop.name}_{label}.png")
        bpy.ops.render.render(write_still=True)

    out_dir.mkdir(parents=True, exist_ok=True)
    fit = ext * 0.62
    big = ext * 4.0
    shoot("front", c + Vector((0, -big, 0)), c, fit)
    shoot("side", c + Vector((big, 0, 0)), c, fit)
    shoot("top", c + Vector((0, -0.01 * big, big)), c, fit)
    shoot("q34", c + Vector((-0.55, -0.7, 0.45)).normalized() * big, c, fit)
    for label, pos, rad in prop.focus:
        p = Vector(pos)
        shoot("close_" + label, p + Vector((-0.5, -0.75, 0.45)).normalized() * rad * 7, p, rad)
