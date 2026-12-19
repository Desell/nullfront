"""Low-poly look helpers for TRELLIS.2 meshes (imported by trellis_cleanup.py, run standalone for the variant sheet).

Standalone:
    blender -b --python tools/blender/trellis_lowpoly.py -- --input raw.glb --out-dir dir --height 1.80
"""

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def sample_face_colors(o):
    """Linear RGB per polygon, sampled from the baseColor texture at the face's UV centre."""
    mat = o.data.materials[0]
    img = next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    uv = o.data.uv_layers.active.data
    out = np.zeros((len(o.data.polygons), 3), np.float32)
    for p in o.data.polygons:
        u = sum(uv[i].uv.x for i in p.loop_indices) / p.loop_total
        v = sum(uv[i].uv.y for i in p.loop_indices) / p.loop_total
        out[p.index] = px[min(max(int(v * h), 0), h - 1), min(max(int(u * w), 0), w - 1)]
    return out


def quantise(cols, k, iters=12):
    """k-means palette in perceptual (gamma) space; returns the snapped colours."""
    g = cols ** (1 / 2.2)
    rng = np.random.default_rng(1)
    cen = g[rng.choice(len(g), k, replace=False)]
    for _ in range(iters):
        idx = np.argmin(((g[:, None] - cen[None]) ** 2).sum(2), axis=1)
        for j in range(k):
            if (idx == j).any():
                cen[j] = g[idx == j].mean(0)
    return cen[idx] ** 2.2


def _kmeans(g, k, iters=12):
    rng = np.random.default_rng(1)
    cen = g[rng.choice(len(g), min(k, len(g)), replace=False)]
    for _ in range(iters):
        idx = np.argmin(((g[:, None] - cen[None]) ** 2).sum(2), axis=1)
        for j in range(len(cen)):
            if (idx == j).any():
                cen[j] = g[idx == j].mean(0)
    return cen, idx


def _lum(c):
    return c @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def _skin(g):
    return g[:, 0] > g[:, 2] * 1.2  # skin is warm (R well above B); suit is cool


def source_palette(image_path, suit_k=4, skin_k=2):
    """Palette sampled from the concept image itself: (suit tones, skin tones) sorted dark -> light, in gamma space."""
    from PIL import Image

    im = np.asarray(Image.open(image_path).convert("RGB"), np.float32) / 255
    bg = np.median(np.concatenate([im[:20].reshape(-1, 3), im[-20:].reshape(-1, 3)]), axis=0)
    fg = im[np.linalg.norm(im - bg, axis=2) > 0.1]
    sk = _skin(fg)
    out = []
    for part, k in ((fg[~sk], suit_k), (fg[sk], skin_k)):
        cen, idx = _kmeans(part[:: max(1, len(part) // 20000)], k)
        order = np.argsort(_lum(cen))
        frac = np.bincount(idx, minlength=len(cen))[order] / len(idx)
        out.append((cen[order], frac))
    return out


def map_to_palette(cols, palette, suit_k=4, skin_k=2):
    """Cluster the (dark, noisy) TRELLIS face colours, then give each cluster the source tone found at the same
    cumulative area fraction (dark -> light). Keeps the model's shading structure, takes the concept art's colours."""
    g = cols ** (1 / 2.2)
    sk = _skin(g)
    out = np.zeros_like(g)
    for mask, k, pal in ((~sk, suit_k, palette[0]), (sk, skin_k, palette[1])):
        if not mask.any():
            continue
        tones, frac = pal
        cum = np.cumsum(frac) - frac / 2  # centre of each source tone on the 0..1 area axis
        cen, idx = _kmeans(g[mask], k)
        order = np.argsort(_lum(cen))
        share = np.bincount(idx, minlength=len(cen))[order] / len(idx)
        mid = np.cumsum(share) - share / 2
        pick = np.empty(len(cen), int)
        pick[order] = [int(np.argmin(np.abs(cum - m))) for m in mid]
        out[mask] = tones[pick[idx]]
    return out**2.2


def region_colors(o, palette, hand_x=0.72):
    """Colour a single-tone (clay) body by region. Run after scaling/origin/facing (+Y forward, Z up, origin at feet).

    skin  = head above the neck + hands (outer 28% of arm reach, below chest height)
    boots = lowest 8.5% of the height, darkest suit tone
    plates = lighter suit tone on shoulders, a chest plate, knees (front-facing faces only)
    rest  = mid-dark suit tone
    """
    suit, suit_frac = palette[0]
    skin, skin_frac = palette[1]
    c = np.array([v.co[:] for v in o.data.vertices])
    hz = c[:, 2].max()
    xmax = np.abs(c[:, 0]).max()
    out = np.zeros((len(o.data.polygons), 3), np.float32)
    dark, mid, light = suit[0], suit[len(suit) // 2 - 1], suit[-1]
    skin_c = skin[len(skin) // 2]
    for p in o.data.polygons:
        x, y, z = p.center
        nx, ny, nz = p.normal
        ax = abs(x)
        if z > 0.865 * hz or (ax > hand_x * xmax and z < 0.62 * hz):
            col = skin_c
        elif z < 0.085 * hz:
            col = dark
        elif (0.64 * hz < z < 0.79 * hz and ax < 0.075 * hz and ny > 0.3) or (
            0.22 * hz < z < 0.30 * hz and 0.03 * hz < ax < 0.12 * hz and ny > 0.2
        ):
            col = light  # chest plate, knee pads
        elif 0.78 * hz < z < 0.855 * hz and ax > 0.09 * hz and nz > 0.35:
            col = light  # shoulder tops
        else:
            col = mid
        out[p.index] = col
    return out**2.2


def apply_face_colors(o, cols):
    """Flat per-face colour on a corner colour attribute + a vertex-colour material."""
    for a in list(o.data.color_attributes):
        o.data.color_attributes.remove(a)
    ca = o.data.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for p in o.data.polygons:
        r, g, b = cols[p.index]
        for i in p.loop_indices:
            ca.data[i].color = (r, g, b, 1)
    o.data.color_attributes.active_color = ca
    mat = bpy.data.materials.new("Suit_Primary")
    mat.use_nodes = True
    n = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    n.layer_name = "Col"
    mat.node_tree.links.new(
        n.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
    )
    o.data.materials.clear()
    o.data.materials.append(mat)


def collapse(o, tris):
    m = o.modifiers.new("dec", "DECIMATE")
    m.ratio = min(1.0, tris / max(tri_count(o), 1))
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=m.name)


def dissolve_planar(o, degrees):
    """Merge near-coplanar faces into big flat facets (n-gons)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.dissolve_limit(
        bm, angle_limit=math.radians(degrees), verts=bm.verts[:], edges=bm.edges[:]
    )
    bm.to_mesh(o.data)
    bm.free()


def flat(o):
    for p in o.data.polygons:
        p.use_smooth = False


def copy_obj(o, name):
    c = o.copy()
    c.data = o.data.copy()
    c.name = name
    bpy.context.collection.objects.link(c)
    return c


def coarse_shrinkwrap(src, voxel, tris):
    """Coarse remesh, then re-project onto the TRELLIS surface so facets sit on the real shape."""
    c = copy_obj(src, "coarse")
    c.data.remesh_voxel_size = voxel
    bpy.context.view_layer.objects.active = c
    bpy.ops.object.voxel_remesh()
    collapse(c, tris)
    m = c.modifiers.new("sw", "SHRINKWRAP")
    m.target = src
    m.wrap_method = "NEAREST_SURFACEPOINT"
    bpy.ops.object.modifier_apply(modifier=m.name)
    return c


def face_colors_from(target, o):
    """Nearest-face colour of `target`'s sampled colours for every face of `o` (target keeps its texture)."""
    from mathutils.bvhtree import BVHTree

    cols = sample_face_colors(target)
    bm = bmesh.new()
    bm.from_mesh(target.data)
    bvh = BVHTree.FromBMesh(bm)
    out = np.zeros((len(o.data.polygons), 3), np.float32)
    for p in o.data.polygons:
        _, _, idx, _ = bvh.find_nearest(p.center)
        out[p.index] = cols[idx]
    bm.free()
    return out


def normalise(o, height):
    c = np.array([v.co[:] for v in o.data.vertices])
    lo, hi = c.min(0), c.max(0)
    s = height / (hi[2] - lo[2])
    for v in o.data.vertices:
        v.co = (
            (v.co.x - (lo[0] + hi[0]) / 2) * s,
            (v.co.y - (lo[1] + hi[1]) / 2) * s,
            (v.co.z - lo[2]) * s,
        )
    o.rotation_mode = "XYZ"
    o.rotation_euler[2] = math.pi  # TRELLIS.2 faces -Y; project convention is +Y
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)


def render(o, path, color_type, zoom=None):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = color_type
    sc.render.resolution_x, sc.render.resolution_y = 450, 700
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
        sc.world.color = (0.75, 0.78, 0.82)
    if sc.camera is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam = sc.camera
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0 if zoom is None else zoom[2]
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            ob.hide_render = ob is not o
    x, z = (0, 0.9) if zoom is None else zoom[:2]
    cam.location = (x, 6, z)
    cam.rotation_euler = (math.pi / 2, 0, math.pi)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--height", type=float, default=1.8)
    p.add_argument("--palette-image", default="")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=a.input)
    src = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    src.parent = None
    normalise(src, a.height)
    stats = {}

    def emit(name, o, textured):
        flat(o)
        render(o, out / f"{name}.png", "TEXTURE" if textured else "VERTEX")
        render(
            o, out / f"{name}_face.png", "TEXTURE" if textured else "VERTEX", zoom=(0, 1.62, 0.4)
        )
        stats[name] = tri_count(o)
        print("VARIANT", name, stats[name])

    emit("v0_raw", copy_obj(src, "v0"), True)
    v1 = copy_obj(src, "v1")
    collapse(v1, 10000)
    emit("v1_collapse10k", v1, True)  # current pipeline
    cols = face_colors_from(src, v1)
    v1q = copy_obj(v1, "v1q")
    apply_face_colors(v1q, quantise(cols, 5))
    emit("v2_collapse10k_flatpalette", v1q, False)
    pal = source_palette(a.palette_image) if a.palette_image else None
    for ang in (8, 15):
        v = copy_obj(src, f"d{ang}")
        collapse(v, 14000)
        dissolve_planar(v, ang)
        cols = face_colors_from(src, v)
        apply_face_colors(v, quantise(cols, 5))
        emit(f"v3_dissolve{ang}_flatpalette", v, False)
        if pal:
            vp = copy_obj(v, f"d{ang}p")
            apply_face_colors(vp, map_to_palette(cols, pal))
            emit(f"v6_dissolve{ang}_sourcepalette", vp, False)
    cw = coarse_shrinkwrap(src, 0.02, 6000)
    cols = face_colors_from(src, cw)
    apply_face_colors(cw, quantise(cols, 5))
    emit("v4_coarse_shrinkwrap_flatpalette", cw, False)
    cw2 = copy_obj(cw, "cw2")
    dissolve_planar(cw2, 10)
    emit("v5_coarse_shrinkwrap_dissolve10", cw2, False)
    (out / "stats.txt").write_text("\n".join(f"{k} {v}" for k, v in stats.items()))


if __name__ == "__main__":
    main()
