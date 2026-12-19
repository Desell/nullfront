"""Stylise the hybrid crew base toward the low-poly style concept (CONCEPT ART ref 50): bigger head, thicker limbs, chunky
mitten hands with a hint of finger separation, boot-shaped feet; bold flat planes by decimate + dissolve. No subdivision.
blender -b --python stylise_crew.py -- <crew_male_hybrid_tunable.blend> <out_dir> [--head N --body N]
Writes <out_dir>/crew_male_stylised_tunable.blend (collapse Decimate per part, ratio exposed) and
<out_dir>/crew_male_stylised_L2.blend (applied, dissolved, triangulated, flat shaded). Parts: body, head, hand_L, hand_R,
foot_L, foot_R. Total height stays 1.80 m (the figure is scaled to fit after the head grows)."""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew_loft as L  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1 :]
SRC, OUT = a[0], a[1]


def arg(name, default):
    return int(a[a.index(name) + 1]) if name in a else default


TARGET = {"body": arg("--body", 1100), "head": arg("--head", 600)}
K_HEAD, K_LEG, K_ARM, K_LEGZ, K_TORSO = (
    1.30,
    1.26,
    1.32,
    0.86,
    1.12,
)  # head scale about the neck base; limb thickness factors
DISSOLVE_DEG = 9.0
PROTECT_W = 0.01


def smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def verts(o):
    return np.array([v.co for v in o.data.vertices]).reshape(-1, 3)


def setv(o, P):
    for v, p in zip(o.data.vertices, P, strict=True):
        v.co = Vector(p)
    o.data.update()


def boundary(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    idx = sorted({v.index for e in bm.edges if e.is_boundary for v in e.verts})
    bm.free()
    return idx


def seg_t(P, A, B):
    ab = B - A
    t = np.clip(((P - A) @ ab) / (ab @ ab), 0, 1)
    Q = A + t[:, None] * ab
    return t, Q, np.linalg.norm(P - Q, axis=1)


def warp(body, head):
    B, H = verts(body), verts(head)
    hb = boundary(head)
    c = H[hb].mean(axis=0)  # neck base centre
    pre_body = B.copy()
    H_orig = H.copy()
    # shorter legs: compress z below the pelvis, shift everything above down (stylised, shorter-legged proportions)
    z0 = 0.95
    zc = B[:, 2].copy()
    B[:, 2] = np.where(zc <= z0, zc * K_LEGZ, zc - z0 * (1 - K_LEGZ))
    c = c - np.array([0.0, 0.0, z0 * (1 - K_LEGZ)])
    H[:, 2] -= z0 * (1 - K_LEGZ)
    # neck: ease the body neck up to the enlarged head ring (radial weight about the neck axis)
    r = np.hypot(B[:, 0] - c[0], B[:, 1] - c[1])
    w = smooth(B[:, 2], c[2] - 0.14, c[2] - 0.02) * (1 - smooth(r, 0.075, 0.14))
    B[:, 0] = c[0] + (B[:, 0] - c[0]) * (1 + (K_HEAD - 1) * w)
    B[:, 1] = c[1] + (B[:, 1] - c[1]) * (1 + (K_HEAD - 1) * w)
    H.copy()
    H = c + (H - c) * K_HEAD
    # the two neck rings coincided before the warp: weld them exactly again
    hb_pts = {tuple(np.round(H_orig[i], 5)): i for i in hb}
    bset = boundary(body)
    nm = 0
    for i in bset:
        key = tuple(np.round(pre_body[i], 5))
        j = hb_pts.get(key)
        if j is not None:
            B[i] = H[j]
            nm += 1
    print("NECKWELD matched", nm, "of body boundary", len(bset), "head boundary", len(hb))
    # chunkier torso: widen chest/ribs/pelvis about the body axis (not the arms, not the neck)
    zt = B[:, 2]
    wt = (
        smooth(zt, 0.80, 1.0)
        * (1 - smooth(zt, 1.30, 1.42))
        * (1 - smooth(np.abs(B[:, 0]), 0.19, 0.27))
    )
    B[:, 0] *= 1 + (K_TORSO - 1) * wt
    B[:, 1] = c[1] + (B[:, 1] - c[1]) * (1 + (K_TORSO - 1) * 0.8 * wt)
    # legs: thicken about each leg's vertical axis (z < ~0.9)
    for s in (1.0, -1.0):
        sel = (s * B[:, 0] > 0.03) & (B[:, 2] > 0.3) & (B[:, 2] < 0.6)
        cx, cy = B[sel, 0].mean(), B[sel, 1].mean()
        d = np.hypot(B[:, 0] - cx, B[:, 1] - cy)
        w = smooth(0.98 - B[:, 2], 0.0, 0.2) * (1 - smooth(d, 0.1, 0.15)) * (s * B[:, 0] > 0.0)
        B[:, 0] = cx + (B[:, 0] - cx) * (1 + (K_LEG - 1) * w)
        B[:, 1] = cy + (B[:, 1] - cy) * (1 + (K_LEG - 1) * w)
    # arms: thicken about the shoulder->wrist segment
    wr = {}
    ring = np.array(boundary(body))
    for s in (1.0, -1.0):
        rs = [i for i in ring if s * B[i, 0] > 0.3]
        W = B[rs].mean(axis=0)
        S = np.array([s * 0.19, 0.0, 1.36 - 0.95 * (1 - K_LEGZ)])
        t, Q, d = seg_t(B, S, W)
        w = (1 - smooth(d, 0.06, 0.10)) * smooth(t, 0.12, 0.4) * (s * B[:, 0] > 0.15)
        B = Q + (B - Q) * (1 + (K_ARM - 1) * w)[:, None]
        wr[s] = rs
    # fit the figure to 1.80 m again
    top = max(B[:, 2].max(), H[:, 2].max())
    k = 1.8 / top
    return B * k, H * k, k


def hand_geom(P_w, E, s):
    a = (P_w - E) / np.linalg.norm(P_w - E)
    Lv = np.array([s, 0.0, 0.0])
    Lv = Lv - a * (Lv @ a)
    Lv /= np.linalg.norm(Lv)
    n = np.cross(a, Lv)
    n /= np.linalg.norm(n)
    if n[1] > 0:
        n = -n
    Lv = np.cross(n, a)  # re-orthogonalise (thumb side)
    if Lv[0] * s < 0:
        Lv = -Lv
    V = Vector

    def pt(u, v, w):
        return V(P_w + u * Lv + v * n + w * a)

    eL, eN = V(Lv), V(n)

    def ring(w, uc, hu, vc, hv):
        return (pt(uc, vc, w), eL, eN, hu, hv)

    geoms = []
    # palm / wrist (rings are (w, centre u, half width, centre v, half depth))
    palm = [
        ring(0.0, 0, 0.028, 0, 0.023),
        ring(0.020, 0, 0.046, 0, 0.028),
        ring(0.050, 0.004, 0.058, 0, 0.033),
        ring(0.080, 0.004, 0.060, 0, 0.034),
    ]
    geoms.append(L.loft_geom(palm, 10, 2.6, 0.04, 0.004))
    # four fused fingers, shoulder to shoulder (slight overlap leaves a groove between them), short and thick
    fingers = [(0.0455, 0.072), (0.0152, 0.082), (-0.0152, 0.076), (-0.0455, 0.060)]
    for u0, ln in fingers:
        r = [
            ring(0.078, u0, 0.0160, 0.0, 0.0200),
            ring(0.078 + ln * 0.55, u0, 0.0158, 0.002, 0.0190),
            ring(0.078 + ln, u0, 0.0125, 0.006, 0.0140),
        ]
        geoms.append(L.loft_geom(r, 6, 2.4, 0.05, 0.004))
    # chunky thumb, angled out and forward
    tp = [pt(0.050, 0.0, 0.026), pt(0.082, 0.016, 0.052), pt(0.098, 0.026, 0.078)]
    tr = L.limb_rings(tp, [(0.024, 0.021), (0.0195, 0.0175), (0.015, 0.0135)])
    geoms.append(L.loft_geom(tr, 6, 2.2, 0.05, 0.003))
    return geoms


def boot_geom(cx, cy):
    V = Vector
    geoms = []
    shaft = [
        (V((cx, cy + 0.012, z)), V((1, 0, 0)), V((0, 1, 0)), hw, hd)
        for z, hw, hd in ((0.05, 0.060, 0.068), (0.15, 0.058, 0.064), (0.255, 0.066, 0.070))
    ]
    geoms.append(L.loft_geom(shaft, 10, 3.0, 0.06, 0.006))
    foot = L.axis_rings(
        "y",
        [
            (cy + 0.08, cx, 0.060, 0.056, 0.040),
            (cy + 0.0, cx, 0.062, 0.066, 0.040),
            (cy - 0.10, cx, 0.056, 0.070, 0.036),
            (cy - 0.185, cx, 0.045, 0.054, 0.028),
        ],
    )
    geoms.append(L.loft_geom(foot, 10, 3.0, 0.09, 0.006))
    sole = L.axis_rings(
        "y",
        [
            (cy + 0.092, cx, 0.015, 0.058, 0.015),
            (cy - 0.01, cx, 0.015, 0.072, 0.015),
            (cy - 0.19, cx, 0.015, 0.060, 0.015),
        ],
    )
    geoms.append(L.loft_geom(sole, 10, 3.5, 0.1, 0.004))
    return geoms


def tidy(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.dissolve_limit(
        bm, angle_limit=math.radians(DISSOLVE_DEG), verts=bm.verts, edges=bm.edges
    )
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = False


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    objs = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
    for o in objs.values():
        for m in list(o.modifiers):
            o.modifiers.remove(m)
        o.vertex_groups.clear()
    body, head = objs["body"], objs["head"]
    for n in ("hand_L", "hand_R", "foot_L", "foot_R"):
        bpy.data.objects.remove(objs[n])
    B, H, k = warp(body, head)
    setv(body, B)
    setv(head, H)
    mat = bpy.data.materials.get("pal_metal_grey") or bpy.data.materials.new("pal_metal_grey")
    mat.diffuse_color = (0.55, 0.57, 0.6, 1)
    ring = np.array(boundary(body))
    new_parts = {}
    for s, side in ((1.0, "L"), (-1.0, "R")):
        rs = [i for i in ring if s * B[i, 0] > 0.3]
        Pw = B[rs].mean(axis=0)
        S = np.array([s * 0.19, 0.0, 1.36 - 0.95 * (1 - K_LEGZ)])
        t, Q, d = seg_t(B, S, Pw)
        sel = (np.abs(t - 0.5) < 0.06) & (d < 0.08)
        E = B[sel].mean(axis=0) if sel.any() else (S + Pw) / 2
        me = L.join_geoms(f"hand_{side}", hand_geom(Pw, E, s))
        new_parts[f"hand_{side}"] = L.add_object(f"hand_{side}", me, mat)
        # boots around the ankle (the body leg ends at the ankle cut)
        lo = (s * B[:, 0] > 0.03) & (B[:, 2] < 0.12)
        cx, cy = B[lo, 0].mean(), B[lo, 1].mean()
        bme = L.join_geoms(f"foot_{side}", boot_geom(cx, cy))
        new_parts[f"foot_{side}"] = L.add_object(f"foot_{side}", bme, mat)
    for o in (body, head):
        o.data.materials.clear()
        o.data.materials.append(mat)
    parts = {"body": body, "head": head, **new_parts}
    dense = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in parts.items()}
    # tunable variant: seam-protected collapse Decimate on every part (new parts start at ratio 1.0)
    for n, o in parts.items():
        bmx = bmesh.new()
        bmx.from_mesh(o.data)
        bmesh.ops.triangulate(bmx, faces=bmx.faces)
        bmx.to_mesh(o.data)
        bmx.free()
        vg = o.vertex_groups.new(name="protect")
        bset = set(boundary(o))
        for v in o.data.vertices:
            vg.add([v.index], PROTECT_W if v.index in bset else 1.0, "REPLACE")
        m = o.modifiers.new("Simplify", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.use_collapse_triangulate = True
        m.vertex_group = "protect"
        m.vertex_group_factor = 1.0
        ratio = 1.0
        if n in TARGET:
            ratio = min(1.0, TARGET[n] / max(dense[n], 1))
            for _ in range(6):
                m.ratio = ratio
                got = len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
                if abs(got - TARGET[n]) < max(20, TARGET[n] * 0.04):
                    break
                ratio = min(1.0, ratio * TARGET[n] / max(got, 1))
        m.ratio = ratio
        for p in o.data.polygons:
            p.use_smooth = False
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "crew_male_stylised_tunable.blend"))
    tris = {}
    for n, o in parts.items():
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier="Simplify")
        tidy(o)
        o.vertex_groups.clear()
        tris[n] = len(o.data.polygons)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    zs = [(o.matrix_world @ v.co).z for o in parts.values() for v in o.data.vertices]
    print(
        "STYLISED k",
        round(k, 3),
        "height",
        round(max(zs), 3),
        "dense",
        dense,
        "tris",
        sum(tris.values()),
        tris,
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "crew_male_stylised_L2.blend"))


main()
