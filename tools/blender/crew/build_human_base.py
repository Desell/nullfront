"""Fit a free human base mesh to the clay references (CONCEPT ART 37/40-44) and split it into game parts.
blender -b --python build_human_base.py -- <quaternius|mpfb> <out.blend> <scratch_dir> [--tris N]

quaternius: Universal Base Characters [Standard], CC0, Superhero_Male_FullBody.gltf unpacked under <scratch_dir>/q/.
mpfb: MPFB 2.0.18 (Blender extension 'mpfb', add-on GPL-3.0, base mesh and targets CC0) installed in the user Blender.
Third-party files stay out of the repo; this script only reads them. Steps: load, optional T-pose -> A-pose (own weighted
bone-group rotations: roll, arm abduction, finger spread), scale to 1.80 m / feet at z=0 / registered to the clay frame,
weighted collapse-decimate (more triangles kept on head and hands), flat shading, split into body/head/hand_L/hand_R/
foot_L/foot_R by region. No subdivision modifier. Z-up, 1 unit = 1 m, scale applied."""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1 :]
SRC, OUT, SCR = a[0], a[1], a[2]
TARGET = int(a[a.index("--tris") + 1]) if "--tris" in a else 9800
# decimation strength weights (body = 1.0): lower keeps more triangles. head / hands / feet
WH, WD, WF = (float(x) for x in (a[a.index("--w") + 1 :][:3] if "--w" in a else (1.0, 1.0, 1.0)))
# Fit parameters per source (found by sweeping against the clay masks: front/back IoU is highest here).
# arm = degrees from vertical (clay front view ~31 deg: shoulder (.19,1.36) -> wrist (.44,.95); the bases have longer arms),
# leg = leg abduction about the hip in degrees (negative narrows the stance).
FIT = {"quaternius": (27.0, 4.0), "mpfb": (29.0, -2.0)}
ARM_ANGLE = float(a[a.index("--arm") + 1]) if "--arm" in a else FIT[SRC][0]
MPFB_MACRO = {
    "gender": 1.0,
    "age": 0.5,
    "muscle": 0.5,
    "weight": 0.5,
    "proportions": 0.5,
    "height": 0.5,
    "race": {"african": 0.0, "asian": 0.0, "caucasian": 1.0},
}
LEG_ANGLE = float(a[a.index("--leg") + 1]) if "--leg" in a else FIT[SRC][1]
FINGERS = {
    "index": -8.0,
    "middle": -2.0,
    "ring": 5.0,
    "pinky": 14.0,
}  # spread about Z, left hand (mirrored right)


def load_quaternius():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = os.path.join(
        SCR,
        "q",
        "Universal Base Characters[Standard]",
        "Base Characters",
        "Godot - UE",
        "Superhero_Male_FullBody.gltf",
    )
    bpy.ops.import_scene.gltf(filepath=path)
    arm = bpy.data.objects["Armature"]
    ob = bpy.data.objects["SuperHero_Male"]
    joints = {b.name: np.array(arm.matrix_world @ b.head_local) for b in arm.data.bones}
    for o in list(bpy.data.objects):
        if o is not ob:
            bpy.data.objects.remove(o)
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    ob.parent = None
    bpy.context.view_layer.update()
    return ob, joints


def load_mpfb():
    import addon_utils

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=False)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService

    h = HumanService.create_human(
        mask_helpers=False,
        detailed_helpers=False,
        extra_vertex_groups=True,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=MPFB_MACRO,
    )
    HumanService.add_builtin_rig(h, "game_engine", import_weights=True)
    for m in list(h.modifiers):
        h.modifiers.remove(m)
    for o in list(bpy.data.objects):
        if o is not h:
            bpy.data.objects.remove(o)
    h.parent = None
    if h.data.shape_keys:
        bpy.context.view_layer.objects.active = h
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    bm = bmesh.new()
    bm.from_mesh(h.data)
    gi = h.vertex_groups["body"].index
    drop = [v for v in bm.verts if not any(g.group == gi for g in h.data.vertices[v.index].groups)]
    bmesh.ops.delete(bm, geom=drop, context="VERTS")
    bm.to_mesh(h.data)
    bm.free()
    return h, {}


def group_weights(ob):
    names = {vg.index: vg.name for vg in ob.vertex_groups}
    w = {}
    n = len(ob.data.vertices)
    for v in ob.data.vertices:
        for g in v.groups:
            w.setdefault(names[g.group], np.zeros(n))[v.index] = g.weight
    return w


def rot(axis, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 3, axis))


def blend_rot(P, w, pivot, R):
    """Move points by rotation R about pivot, blended by weights w (0..1)."""
    Q = (P - pivot) @ R.T + pivot
    return P + (Q - P) * w[:, None]


def pose_quaternius(ob, joints):
    V = np.array([v.co for v in ob.data.vertices])
    W = group_weights(ob)
    z = np.zeros(len(V))

    def g(*names):
        return np.clip(sum((W.get(n, z) for n in names), z), 0, 1)

    P = V.copy()
    for side, s in (("l", 1.0), ("r", -1.0)):
        fingers = {
            f: g(*(f"{f}_0{i}_{side}" for i in (1, 2, 3)), f"{f}_04_leaf_{side}")
            for f in ("index", "middle", "ring", "pinky", "thumb")
        }
        for f, ang in FINGERS.items():
            P = blend_rot(P, fingers[f], joints[f"{f}_01_{side}"], rot("Z", -s * ang))
        P = blend_rot(P, fingers["thumb"], joints[f"thumb_01_{side}"], rot("Z", -s * 25.0))
        hand = g(f"hand_{side}") + sum(fingers.values())
        lower = np.clip(g(f"lowerarm_{side}") + hand, 0, 1)
        upper = np.clip(g(f"upperarm_{side}") + lower, 0, 1)
        # palms: down in the T-pose -> forward (-Y): roll about the arm axis (+-X)
        P = blend_rot(P, lower, joints[f"lowerarm_{side}"], rot("X", -60.0))
        P = blend_rot(P, upper, joints[f"upperarm_{side}"], rot("X", -30.0))
        P = blend_rot(P, upper, joints[f"upperarm_{side}"], rot("Y", s * (90.0 - ARM_ANGLE)))
    for v, p in zip(ob.data.vertices, P, strict=True):
        v.co = Vector(p)
    ob.data.update()


def arm_pose_mpfb(ob):
    """MPFB base is already in a loose A-pose: only widen/narrow the arms to the clay angle about the shoulder."""
    V = np.array([v.co for v in ob.data.vertices])
    W = group_weights(ob)
    z = np.zeros(len(V))
    for side, s in (("l", 1.0), ("r", -1.0)):
        names = [
            n
            for n in W
            if n.endswith(f"_{side}")
            and any(
                n.startswith(p)
                for p in (
                    "upperarm",
                    "lowerarm",
                    "hand",
                    "index",
                    "middle",
                    "ring",
                    "pinky",
                    "thumb",
                )
            )
        ]
        wgt = np.clip(sum((W[n] for n in names), z), 0, 1)
        pts = V[wgt > 0.5]
        wrist_hint = pts[np.argmax(s * pts[:, 0])]
        sh = np.array([s * 0.19, 0.0, 1.36]) * (V[:, 2].max() / 1.8)
        d = wrist_hint - sh
        cur = math.degrees(math.atan2(abs(d[0]), -d[2]))
        V = blend_rot(V, wgt, sh, rot("Y", s * (cur - ARM_ANGLE)))
    for v, p in zip(ob.data.vertices, V, strict=True):
        v.co = Vector(p)
    ob.data.update()


def spread_legs(ob, deg):
    """Abduct both legs about the hip (thigh group top) to match the clay stance."""
    V = np.array([v.co for v in ob.data.vertices])
    W = group_weights(ob)
    z = np.zeros(len(V))
    for side, s in (("l", 1.0), ("r", -1.0)):
        wgt = np.clip(
            sum(
                (
                    W.get(n, z)
                    for n in (f"thigh_{side}", f"calf_{side}", f"foot_{side}", f"ball_{side}")
                ),
                z,
            ),
            0,
            1,
        )
        pts = V[wgt > 0.5]
        top = pts[pts[:, 2] > pts[:, 2].max() - 0.03]
        pivot = top.mean(axis=0)
        V = blend_rot(V, wgt, pivot, rot("Y", -s * deg))
    for v, p in zip(ob.data.vertices, V, strict=True):
        v.co = Vector(p)
    ob.data.update()


def normalise(ob):
    me = ob.data
    zs = [v.co.z for v in me.vertices]
    s = 1.80 / (max(zs) - min(zs))
    z0 = min(zs)
    for v in me.vertices:
        v.co = Vector((v.co.x * s, v.co.y * s, (v.co.z - z0) * s))
    feet = [v.co for v in me.vertices if v.co.z < 0.03]
    cx = (min(p.x for p in feet) + max(p.x for p in feet)) / 2
    band = [v.co for v in me.vertices if 0.97 < v.co.z < 1.03]
    cy = (min(p.y for p in band) + max(p.y for p in band)) / 2
    for v in me.vertices:
        v.co.x -= cx
        v.co.y -= cy
    me.update()
    return s


def decimate(ob, target):
    """Weighted collapse decimate: head and hands keep more triangles than the body."""
    W = group_weights(ob)
    n = len(ob.data.vertices)
    z = np.zeros(n)
    hand = sum(
        (
            w
            for k, w in W.items()
            if k.endswith(("_l", "_r"))
            and k.split("_")[0] in ("hand", "index", "middle", "ring", "pinky", "thumb")
        ),
        z,
    )
    zv = np.array([v.co.z for v in ob.data.vertices])
    keep = np.where(
        zv > 1.53, WH, np.where(np.clip(hand, 0, 1) > 0.05, WD, np.where(zv < 0.075, WF, 1.0))
    )
    vg = ob.vertex_groups.new(name="decimate_strength")
    for i in range(n):
        vg.add([i], float(keep[i]), "REPLACE")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    base = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    mod = ob.modifiers.new("dec", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.use_collapse_triangulate = True
    mod.vertex_group = "decimate_strength"
    mod.vertex_group_factor = 1.0
    ratio = target / base
    for _ in range(5):
        mod.ratio = min(1.0, ratio)
        dg = bpy.context.evaluated_depsgraph_get()
        got = len(ob.evaluated_get(dg).data.polygons)
        if abs(got - target) < 150:
            break
        ratio *= target / max(got, 1)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier="dec")
    for p in ob.data.polygons:
        p.use_smooth = False


def split_parts(ob, mat):
    me = ob.data
    W = group_weights(ob)
    n = len(me.vertices)
    z = np.zeros(n)

    def side_hand(side):
        names = [
            k
            for k in W
            if k.endswith(f"_{side}")
            and k.split("_")[0] in ("hand", "index", "middle", "ring", "pinky", "thumb")
        ]
        return sum((W[k] for k in names), z)

    hl, hr = side_hand("l"), side_hand("r")
    V = np.array([v.co for v in me.vertices])
    region = np.full(n, "body", dtype=object)
    region[V[:, 2] > 1.53] = "head"
    low = V[:, 2] < 0.075
    region[low & (V[:, 0] >= 0)] = "foot_L"
    region[low & (V[:, 0] < 0)] = "foot_R"
    region[(hl > 0.5)] = "hand_L"
    region[(hr > 0.5)] = "hand_R"
    parts = {}
    for name in ("body", "head", "hand_L", "hand_R", "foot_L", "foot_R"):
        fidx = [p.index for p in me.polygons if sum(region[v] == name for v in p.vertices) >= 2]
        parts[name] = fidx
    claimed = set()
    out = {}
    for name, fidx in parts.items():
        if name == "body":
            continue
        claimed.update(fidx)
    parts["body"] = [p.index for p in me.polygons if p.index not in claimed]
    for name, fidx in parts.items():
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        keep = set(fidx)
        drop = [f for f in bm.faces if f.index not in keep]
        bmesh.ops.delete(bm, geom=drop, context="FACES")
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)
        m2 = bpy.data.meshes.new(name)
        bm.to_mesh(m2)
        bm.free()
        for p in m2.polygons:
            p.use_smooth = False
        m2.materials.append(mat)
        o = bpy.data.objects.new(name, m2)
        bpy.context.scene.collection.objects.link(o)
        out[name] = o
    bpy.data.objects.remove(ob)
    return out


def main():
    ob, joints = load_quaternius() if SRC == "quaternius" else load_mpfb()
    if SRC == "quaternius":
        pose_quaternius(ob, joints)
    else:
        arm_pose_mpfb(ob)
    spread_legs(ob, LEG_ANGLE)
    before = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    scale = normalise(ob)
    decimate(ob, TARGET)
    mat = bpy.data.materials.new("pal_metal_grey")
    mat.diffuse_color = (0.55, 0.57, 0.6, 1)
    parts = split_parts(ob, mat)
    for o in parts.values():  # drop the source rig's skin weights: parts are static meshes
        o.vertex_groups.clear()
        for layer in list(o.data.attributes):
            if layer.name.startswith("Col") or layer.name == "UVMap":
                pass
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    tris = {k: len(o.data.polygons) for k, o in parts.items()}
    print(
        "BASE",
        SRC,
        "tris_before",
        before,
        "scale",
        round(scale, 4),
        "tris_after",
        sum(tris.values()),
        tris,
    )
    bpy.ops.wm.save_as_mainfile(filepath=OUT)


main()
