"""Hybrid crew base: MPFB body + head, Quaternius hands grafted at the wrists, simplified toward bold planar facets.
blender -b --python build_hybrid.py -- <mpfb_dense.blend> <quaternius_dense.blend> <out_dir> [--head N --body N --hand N --foot N]
Inputs are dense (undecimated) fits from build_human_base.py (--tris 100000), registered with register_clay.py.
Writes <out_dir>/crew_male_hybrid_tunable.blend (collapse Decimate modifier per part, ratio exposed, seams protected by a
'protect' vertex group) and <out_dir>/crew_male_hybrid_L1.blend (modifiers applied, dissolved, triangulated, flat shaded).
Parts: body, head, hand_L, hand_R, foot_L, foot_R. Third-party source meshes are not stored; see docs/art/crew/LICENSES.md."""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1 :]
MPFB, QUAT, OUT = a[0], a[1], a[2]


def arg(name, default):
    return int(a[a.index(name) + 1]) if name in a else default


TARGETS = {
    "head": arg("--head", 650),
    "body": arg("--body", 1300),
    "hand": arg("--hand", 1000),
    "foot": arg("--foot", 140),
}
CLAY_ELBOW_Y, CLAY_WRIST_Y = (
    -0.02,
    -0.045,
)  # clay front/side: elbow and wrist sit about on the body plane
HAND_TOTAL = 0.19  # wrist (MPFB hand start) to fingertip, metres (clay hand ~0.18-0.20)
PROTECT_W = 0.01  # decimate strength on seam vertices (0 would disable decimation entirely)
WRIST_NECK = (
    0.02  # the Quaternius hand part is cut this far from its start, on the narrow wrist neck
)
CUT_BACK = 0.012  # the body arm is cut this far before the wrist ring so the hand overlaps cleanly


def smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def verts(o):
    return np.array([v.co for v in o.data.vertices]).reshape(-1, 3)


def setv(o, P):
    for v, p in zip(o.data.vertices, P, strict=True):
        v.co = Vector(p)
    o.data.update()


def rot_axis(P, pivot, axis, ang, w):
    axis = axis / np.linalg.norm(axis)
    c, s = math.cos(ang), math.sin(ang)
    d = P - pivot
    R = d * c + np.cross(axis, d) * s + np.outer(d @ axis, axis) * (1 - c)
    Q = R + pivot
    return P + (Q - P) * w[:, None]


def boundary_verts(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    idx = {v.index for e in bm.edges if e.is_boundary for v in e.verts}
    bm.free()
    return sorted(idx)


def seg_t_d(P, A, B):
    ab = B - A
    t = np.clip(((P - A) @ ab) / (ab @ ab), 0, 1)
    d = np.linalg.norm(P - (A + t[:, None] * ab), axis=1)
    return t, d


def ring_axes(R, axis):
    """Principal axes of a ring in its plane: returns centre, major dir, minor dir, radii."""
    c = R.mean(axis=0)
    X = R - c
    X = X - np.outer(X @ axis, axis)
    u, s, vt = np.linalg.svd(X, full_matrices=False)
    m1 = vt[0] / np.linalg.norm(vt[0])
    m2 = np.cross(axis, m1)
    r1 = np.abs(X @ m1).max()
    r2 = np.abs(X @ m2).max()
    return c, m1, m2, r1, r2


def graft_side(side, body, hand_m, hand_q):
    """Pose-fix the MPFB arm to the clay, keep the MPFB wrist + palm base as part of the body arm, and graft the
    Quaternius hand (fingers) on a planar cut where the MPFB palm width matches the Quaternius palm width."""
    s = 1.0 if side == "L" else -1.0
    B, HM = verts(body), verts(hand_m)
    S = np.array([s * 0.19, 0.0, 1.36])
    ring_m = boundary_verts(hand_m)
    W = HM[ring_m].mean(axis=0)
    t, d = seg_t_d(B, S, W)
    near = d < 0.075
    cl = []
    for tt in (0.35, 0.5, 0.65):
        sel = near & (np.abs(t - tt) < 0.06)
        cl.append(B[sel].mean(axis=0) if sel.any() else S + tt * (W - S))
    E = cl[1]
    X = np.array([1.0, 0.0, 0.0])

    def angle_to_y(P, pivot, target_y):
        v = P - pivot
        L = math.hypot(v[1], v[2])
        cur = math.atan2(v[1], -v[2])
        tgt = math.asin(np.clip((target_y - pivot[1]) / L, -1, 1))
        return tgt - cur

    wt = smooth(t, 0.0, 0.2)
    wa = 1 - smooth(d, 0.055, 0.095)
    one = np.ones(len(HM))
    a1 = angle_to_y(E, S, CLAY_ELBOW_Y)
    B1 = rot_axis(B, S, X, a1, wa * wt)
    H1 = rot_axis(HM, S, X, a1, one)
    E1 = rot_axis(E[None], S, X, a1, np.ones(1))[0]
    W1 = rot_axis(W[None], S, X, a1, np.ones(1))[0]
    a2 = angle_to_y(W1, E1, CLAY_WRIST_Y)
    B2 = rot_axis(B1, E1, X, a2, smooth(t, 0.38, 0.55) * wa)
    H2 = rot_axis(H1, E1, X, a2, one)
    W2 = rot_axis(W1[None], E1, X, a2, np.ones(1))[0]
    axis = (W2 - E1) / np.linalg.norm(W2 - E1)

    # ---- Quaternius hand: align its axis to the forearm axis, cut a clean ring on its narrow wrist neck
    HQ = verts(hand_q)
    ring_q = boundary_verts(hand_q)
    cq = HQ[ring_q].mean(axis=0)
    aq = (HQ.mean(axis=0) - cq) / np.linalg.norm(HQ.mean(axis=0) - cq)
    HQ = (
        HQ - cq
    )  # keep the hand's own orientation (it was posed to the clay); only translate and scale
    axis_q = aq
    t0 = float((HQ @ axis_q).min())
    setv(hand_q, HQ)
    bmq = bmesh.new()
    bmq.from_mesh(hand_q.data)
    bmesh.ops.bisect_plane(
        bmq,
        geom=bmq.verts[:] + bmq.edges[:] + bmq.faces[:],
        plane_co=Vector(axis_q * (t0 + WRIST_NECK)),
        plane_no=Vector(axis_q),
        clear_inner=True,
    )
    for vv in [vv for vv in bmq.verts if not vv.link_faces]:
        bmq.verts.remove(vv)
    bmq.to_mesh(hand_q.data)
    bmq.free()
    HQ = verts(hand_q)
    ring_h = [i for i in range(len(HQ)) if abs(HQ[i] @ axis_q - (t0 + WRIST_NECK)) < 1e-5]
    HQ = HQ - HQ[ring_h].mean(axis=0)
    len_raw = float((HQ @ axis_q).max())
    sc = HAND_TOTAL / len_raw

    def flat_normal(P):
        X = P - P.mean(axis=0)
        X = X - np.outer(X @ axis_q, axis_q)
        _, _, vt = np.linalg.svd(X, full_matrices=False)
        return vt[-1], vt[0]

    n_q, w_q = flat_normal(HQ)
    n_m, w_m = flat_normal(H2)
    # forearm pronation: twist the MPFB arm (ramped from the elbow) so its hand plane matches the Quaternius hand plane
    twist = 0.0  # forearm twist not needed: the grafted hand keeps its own palm-forward pose
    tw = smooth(t, 0.45, 1.0) * wa
    B3 = rot_axis(B2, W2, axis, twist, tw)
    # Quaternius palm must face forward (-Y); flip about the axis by 180 degrees if it does not
    n_after = n_q
    palm_dir = n_after if n_after[1] < 0 else -n_after
    # cut the body arm at the wrist plane (just before the MPFB hand start), snap the new boundary onto the plane
    P_cut = W2 - CUT_BACK * axis
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for vv, p in zip(bm.verts, B3, strict=True):
        vv.co = Vector(p)
    bm.faces.ensure_lookup_table()
    tb, db = seg_t_d(B3, S, W2)
    beyond = ((B3 - P_cut) @ axis > 0) & (db < 0.1) & (tb > 0.5) & (s * B3[:, 0] > 0.25)
    kill = [f for f in bm.faces if all(beyond[vv.index] for vv in f.verts)]
    killed_verts = {vv for f in kill for vv in f.verts}
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    snap = [vv for vv in killed_verts if vv.is_valid and vv.link_faces]
    for vv in [vv for vv in bm.verts if not vv.link_faces]:
        bm.verts.remove(vv)
    for vv in snap:
        vv.co = Vector(np.array(vv.co) - ((np.array(vv.co) - P_cut) @ axis) * axis)
    ring_pts_b = np.array([np.array(vv.co) for vv in snap])
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()
    cB, b1, b2, rb1, rb2 = ring_axes(ring_pts_b, axis)
    # hand: scale, rotate so the palm faces forward and its ring axes meet the body ring, ring match over 1.5 cm
    HQ = HQ * sc
    ringc = HQ[[i for i in range(len(HQ)) if abs(HQ[i] @ axis_q) < 1e-4]]
    cH2, g1, g2, gr1, gr2 = ring_axes(ringc, axis_q)
    # isotropic ring match (the wrist rings are nearly round): ease the hand's neck to the body ring over 1.5 cm
    ratio = float(np.clip((rb1 + rb2) / max(gr1 + gr2, 1e-6), 0.8, 2.4))
    wgt = np.clip(1 - (HQ @ axis_q) / 0.015, 0, 1)
    p1, p2 = HQ @ g1, HQ @ g2
    f1 = f2 = 1 + (ratio - 1) * wgt
    HQ = HQ + np.outer(p1 * (f1 - 1), g1) + np.outer(p2 * (f2 - 1), g2) + P_cut
    setv(hand_q, HQ)
    hand_q.name = f"hand_{side}"
    print(
        "GRAFT",
        side,
        "hand scale",
        round(float(sc), 3),
        "ring radii body",
        round(float(rb1), 3),
        round(float(rb2), 3),
        "hand",
        round(float(gr1), 3),
        round(float(gr2), 3),
        "twist",
        round(math.degrees(twist), 1),
        "snap",
        len(snap),
        "palm_y",
        round(float(palm_dir[1]), 2),
    )
    return body, hand_q


def main():
    bpy.ops.wm.open_mainfile(filepath=MPFB)
    objs = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
    # merge nothing: keep parts, replace hands
    hm = {sd: objs.pop(f"hand_{sd}") for sd in ("L", "R")}
    for sd, o in hm.items():
        o.name = f"mpfb_hand_{sd}"
    with bpy.data.libraries.load(QUAT) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("hand_L", "hand_R")]
    hq = {}
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
        hq[o.name[-1]] = o
    body = objs["body"]
    for sd in ("L", "R"):
        graft_side(sd, body, hm[sd], hq[sd])
        bpy.data.objects.remove(hm[sd])
    parts = {
        n: bpy.data.objects[n] for n in ("body", "head", "hand_L", "hand_R", "foot_L", "foot_R")
    }
    # protect group: 0 on open boundaries (seams), 1 elsewhere
    for _name, o in parts.items():
        o.vertex_groups.clear()
        vg = o.vertex_groups.new(name="protect")
        bset = set(boundary_verts(o))
        for v in o.data.vertices:
            vg.add([v.index], PROTECT_W if v.index in bset else 1.0, "REPLACE")
    # tunable variant: Decimate (collapse) per part, ratio chosen to hit the targets
    dense = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in parts.items()}
    target = {
        "body": TARGETS["body"],
        "head": TARGETS["head"],
        "hand_L": TARGETS["hand"],
        "hand_R": TARGETS["hand"],
        "foot_L": TARGETS["foot"],
        "foot_R": TARGETS["foot"],
    }
    mat = bpy.data.materials.get("pal_metal_grey") or bpy.data.materials.new("pal_metal_grey")
    mat.diffuse_color = (0.55, 0.57, 0.6, 1)
    for n, o in parts.items():
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        o.data.materials.clear()
        o.data.materials.append(mat)
        m = o.modifiers.new("Simplify", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.use_collapse_triangulate = True
        m.vertex_group = "protect"
        m.vertex_group_factor = 1.0
        ratio = min(1.0, target[n] / max(dense[n], 1))
        for _ in range(6):
            m.ratio = ratio
            got = len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
            if abs(got - target[n]) < max(20, target[n] * 0.04):
                break
            ratio = min(1.0, ratio * target[n] / max(got, 1))
        for p in o.data.polygons:
            p.use_smooth = False
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "crew_male_hybrid_tunable.blend"))
    # applied variant
    tris = {}
    for n, o in parts.items():
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier="Simplify")
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.dissolve_limit(
            bm, angle_limit=math.radians(6.0), verts=bm.verts, edges=bm.edges, delimit={"MATERIAL"}
        )
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        o.vertex_groups.clear()
        for p in o.data.polygons:
            p.use_smooth = False
        tris[n] = len(o.data.polygons)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    print("HYBRID dense", dense, "tris", sum(tris.values()), tris)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "crew_male_hybrid_L1.blend"))


main()
