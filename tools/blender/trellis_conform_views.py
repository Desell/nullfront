"""Conform one main TRELLIS.2 mesh to the other two views, then score silhouettes.

    blender -b --python tools/blender/trellis_conform_views.py -- \
        --main front.glb --back back.glb --side side.glb \
        --img-front f.png --img-side s.png --img-back b.png \
        [--halves merged_halves.glb] --out conformed.glb --renders dir

Main = front result. Back half is shrinkwrapped (projected along Y) onto the back result,
weighted by a ramp from the mid-plane; the side result pulls the whole depth profile
half way. Colour comes from the source textures (front texture on the face side, back
texture on the far side) onto vertex colours. All results share TRELLIS.2's canonical frame
(face toward -Y), normalised to 1.80 m with origin at bottom-centre.
"""

import argparse
import json
import math
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

H = 1.80


def parse():
    p = argparse.ArgumentParser()
    for k in ("main", "back", "side", "img-front", "img-side", "img-back", "out", "renders"):
        p.add_argument("--" + k, required=True)
    p.add_argument("--halves", default="")
    p.add_argument("--side-weight", type=float, default=0.5)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :])


def load(path, name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [x for x in bpy.data.objects if x not in before]
    o = next(x for x in new if x.type == "MESH")
    for x in new:
        if x is not o:
            bpy.data.objects.remove(x)
    o.parent = None
    o.name = name
    o.rotation_mode = "XYZ"
    o.matrix_world.identity()
    c = np.array([v.co[:] for v in o.data.vertices])
    lo, hi = c.min(0), c.max(0)
    s = H / (hi[2] - lo[2])
    for v in o.data.vertices:
        v.co = Vector(
            (
                (v.co.x - (lo[0] + hi[0]) / 2) * s,
                (v.co.y - (lo[1] + hi[1]) / 2) * s,
                (v.co.z - lo[2]) * s,
            )
        )
    return o


def sampler(o):
    mat = o.data.materials[0]
    img = next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    uv = bm.loops.layers.uv.active

    def f(p):
        loc, n, idx, d = bvh.find_nearest(p)
        face = bm.faces[idx]
        a, b, c = [lp.vert.co for lp in face.loops][:3]
        v0, v1, v2 = b - a, c - a, loc - a
        d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
        den = d00 * d11 - d01 * d01 or 1e-12
        bv, cv = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
        ws = (1 - bv - cv, bv, cv)
        u = sum(w_ * lp[uv].uv.x for w_, lp in zip(ws, face.loops, strict=True))
        v_ = sum(w_ * lp[uv].uv.y for w_, lp in zip(ws, face.loops, strict=True))
        return tuple(px[min(max(int(v_ * h), 0), h - 1), min(max(int(u * w), 0), w - 1), :3])

    return f


def shrinkwrap(o, target, vg_name, weights, wrap_method, axis=None, offset=0.0):
    vg = o.vertex_groups.new(name=vg_name)
    for i, w in enumerate(weights):
        vg.add([i], float(w), "REPLACE")
    m = o.modifiers.new(vg_name, "SHRINKWRAP")
    m.target = target
    m.vertex_group = vg_name
    m.wrap_method = wrap_method
    if wrap_method == "PROJECT":
        m.use_project_x = m.use_project_z = False
        m.use_project_y = True
        m.use_negative_direction = m.use_positive_direction = True
        m.project_limit = 0.15
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=m.name)


def mask_from_render(o, view, path):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = 400, 600
    sc.render.image_settings.color_mode = "RGBA"
    cam = sc.camera
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = H * 1.25
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            ob.hide_render = ob is not o
    x, y, rz = {"front": (0, -6, 0), "side": (6, 0, math.pi / 2), "back": (0, 6, math.pi)}[view]
    cam.location = (x, y, H / 2)
    cam.rotation_euler = (math.pi / 2, 0, rz)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return np.array(Image.open(path))[:, :, 3] > 128


def image_mask(path):
    im = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    bg = np.median(np.concatenate([im[:20].reshape(-1, 3), im[-20:].reshape(-1, 3)]), axis=0)
    return np.linalg.norm(im - bg, axis=2) > 28


def norm(mask, size=(400, 600)):
    ys, xs = np.where(mask)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    hgt = y1 - y0 + 1
    scale = 540 / hgt  # normalise height to 540 px, centre by bbox x, feet at row 570
    img = Image.fromarray((mask * 255).astype(np.uint8)).crop((x0, y0, x1 + 1, y1 + 1))
    img = img.resize((max(1, round((x1 - x0 + 1) * scale)), 540), Image.NEAREST)
    out = Image.new("L", size, 0)
    out.paste(img, (size[0] // 2 - img.width // 2, 570 - 540))
    return np.array(out) > 128


def iou(a, b):
    return float((a & b).sum() / max((a | b).sum(), 1))


def overlay(m, ref, path):
    o = np.zeros(m.shape + (3,), np.uint8)
    o[m & ref] = (230, 230, 230)
    o[m & ~ref] = (255, 60, 60)  # model only
    o[~m & ref] = (60, 200, 255)  # image only
    Image.fromarray(o).save(path)


def main():
    a = parse()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    main_o, back_o, side_o = load(a.main, "main"), load(a.back, "back"), load(a.side, "side")
    sf, sb = sampler(main_o), sampler(back_o)
    refs = {v: image_mask(getattr(a, "img_" + v)) for v in ("front", "side", "back")}
    refs = {k: norm(v) for k, v in refs.items()}
    results = {}

    def score(label, o):
        results[label] = {}
        for v in ("front", "side", "back"):
            m = norm(mask_from_render(o, v, f"{a.renders}/mask_{label}_{v}.png"))
            results[label][v] = round(iou(m, refs[v]), 4)
            overlay(m, refs[v], f"{a.renders}/overlay_{label}_{v}.png")

    score("before", main_o)

    co = [v.co.copy() for v in main_o.data.vertices]
    ramp = [min(max(c.y / 0.06, 0.0), 1.0) for c in co]  # 0 on the face side, 1 once past mid-plane
    shrinkwrap(main_o, back_o, "back_pull", ramp, "PROJECT")
    shrinkwrap(main_o, side_o, "side_pull", [a.side_weight] * len(co), "PROJECT")
    sm = main_o.modifiers.new("smooth", "CORRECTIVE_SMOOTH")
    sm.iterations = 8
    sm.factor = 0.4
    bpy.context.view_layer.objects.active = main_o
    bpy.ops.object.modifier_apply(modifier=sm.name)

    ca = main_o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    orig = {i: c for i, c in enumerate(co)}
    for i, v in enumerate(main_o.data.vertices):
        t = min(max(orig[i].y / 0.12 + 0.5, 0.0), 1.0)  # blend colours across the mid-plane
        r1, g1, b1 = sf(orig[i]) if t < 1 else (0, 0, 0)
        r2, g2, b2 = sb(v.co) if t > 0 else (0, 0, 0)
        # texture pixels are sRGB-encoded; the colour attribute is linear
        ca.data[i].color = tuple(
            q**2.2 for q in (r1 * (1 - t) + r2 * t, g1 * (1 - t) + g2 * t, b1 * (1 - t) + b2 * t)
        ) + (1,)
    main_o.data.color_attributes.active_color = ca
    main_o.data.color_attributes.render_color_index = 0
    mat = bpy.data.materials.new("Suit_Primary")  # vertex-colour material so the colour exports
    mat.use_nodes = True
    attr = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = ca.name
    mat.node_tree.links.new(
        attr.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
    )
    main_o.data.materials.clear()
    main_o.data.materials.append(mat)
    score("conformed", main_o)
    disp = np.array([(v.co - c).length for v, c in zip(main_o.data.vertices, co, strict=True)])
    results["displacement_m"] = {
        "mean": round(float(disp.mean()), 4),
        "max": round(float(disp.max()), 4),
    }

    if a.halves:
        h = load(a.halves, "halves")
        score("halves", h)

    for o in (back_o, side_o):
        bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    main_o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=a.out,
        export_format="GLB",
        use_selection=True,
        export_vertex_color="ACTIVE",
        export_vertex_color_name="Col",
        export_all_vertex_colors=True,
    )
    print("RESULTS", json.dumps(results))
    json.dump(results, open(f"{a.renders}/scores.json", "w"), indent=1)


main()
