"""Chunky separate gear parts on the stylised crew body (white hull panels, yellow accent, cyan trim) in the look of the
sci-fi pack style concept (refs 51-56, STYLE ONLY). Provisional pal_* palette materials; flat shading; no subdivision.
blender -b --python build_gear.py -- <crew_male_stylised_L2.blend> <out.blend>
Parts (looked up by name via GEAR_PARTS): boot_L/R, gauntlet_L/R, belt, pouch_L/R (one mesh, instanced), chest_plate,
chest_strip, collar, shoulder_pad_L/R (one mesh, instanced), knee_pad_L/R (one mesh, instanced), backpack, backpack_strip."""

import json
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew_loft as L  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
GEAR_PARTS = (
    "boot_L", "boot_R", "gauntlet_L", "gauntlet_R", "belt", "pouch_L", "pouch_R", "chest_plate", "chest_strip",
    "collar", "shoulder_pad_L", "shoulder_pad_R", "knee_pad_L", "knee_pad_R", "backpack", "backpack_strip",
)  # fmt: skip
INSTANCED = {"pouch_R": "pouch_L", "shoulder_pad_R": "shoulder_pad_L", "knee_pad_R": "knee_pad_L"}
MATS = ("pal_star_white", "pal_hazard_yellow", "pal_teal_glow", "pal_gunmetal")
V = Vector
YC = 0.025  # torso centre y (character faces -Y)


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    pal = json.load(open(os.path.join(ROOT, "assets", "materials", "palette", "palette.json")))[
        "colors"
    ]
    e = pal[name[4:]]
    h = e["hex"].lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*[c**2.2 for c in rgb], 1)
    m.roughness = e["roughness"]
    m.metallic = e["metallic"]
    return m


def part(name, geoms, loc=(0, 0, 0), rot=(0, 0, 0), mesh=None):
    """geoms: [(verts, faces, material name)] merged into one object with per-face material slots."""
    if mesh is None:
        verts, faces, idx = [], [], []
        used = []
        for v, f, mn in geoms:
            if mn not in used:
                used.append(mn)
            off = len(verts)
            verts += [tuple(p) for p in v]
            faces += [tuple(i + off for i in fc) for fc in f]
            idx += [used.index(mn)] * len(f)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        for mn in used:
            mesh.materials.append(material(mn))
        for p, i in zip(mesh.polygons, idx, strict=True):
            p.material_index = i
            p.use_smooth = False
    o = bpy.data.objects.new(name, mesh)
    o.location, o.rotation_euler = loc, Euler(rot)
    bpy.context.scene.collection.objects.link(o)
    return o


def chunk(rows, axis, n=8, exp=3.4, bevel=0.0, cap_top=False):
    return L.loft_geom(L.axis_rings(axis, rows), n, exp, 0.08, bevel, cap_top)


def boot(cx, cy, s):
    sh = chunk(
        [
            (0.03, cx, cy + 0.012, 0.073, 0.080),
            (0.16, cx, cy + 0.012, 0.070, 0.074),
            (0.27, cx, cy + 0.012, 0.078, 0.082),
        ],
        "z",
        10,
        3.2,
    )
    toe = chunk(
        [
            (cy + 0.10, cx, 0.060, 0.074, 0.046),
            (cy - 0.01, cx, 0.062, 0.078, 0.048),
            (cy - 0.12, cx, 0.056, 0.080, 0.044),
            (cy - 0.21, cx, 0.046, 0.062, 0.032),
        ],
        "y",
        10,
        3.2,
    )
    cuff = chunk(
        [(0.255, cx, cy + 0.012, 0.086, 0.092), (0.315, cx, cy + 0.012, 0.090, 0.096)], "z", 10, 3.2
    )
    cap = chunk(
        [(cy - 0.12, cx, 0.052, 0.074, 0.030), (cy - 0.235, cx, 0.040, 0.056, 0.022)], "y", 8, 3.2
    )
    sole = chunk(
        [(cy + 0.11, cx, 0.012, 0.064, 0.014), (cy - 0.22, cx, 0.012, 0.070, 0.014)], "y", 10, 3.6
    )
    heel = chunk(
        [(cy + 0.11, cx, 0.044, 0.070, 0.030), (cy + 0.075, cx, 0.044, 0.072, 0.030)], "y", 8, 3.2
    )
    return [
        (*sh, "pal_star_white"),
        (*toe, "pal_star_white"),
        (*cuff, "pal_hazard_yellow"),
        (*cap, "pal_gunmetal"),
        (*sole, "pal_gunmetal"),
        (*heel, "pal_gunmetal"),
    ]


def gauntlet(sh, wr, s):
    d = (wr - sh).normalized()
    p0, p1 = sh + d * (wr - sh).length * 0.50, sh + d * (wr - sh).length * 0.97
    tube = L.limb_rings(
        [p0, p0.lerp(p1, 0.5), p1], [(0.066, 0.066), (0.060, 0.060), (0.056, 0.056)]
    )
    g = [(*L.loft_geom(tube, 8, 3.2, 0.06, 0.006, False), "pal_star_white")]
    band = L.limb_rings([p0, p0.lerp(p0 + d * 0.05, 1)], [(0.074, 0.074), (0.074, 0.074)])
    g.append((*L.loft_geom(band, 8, 3.2, 0.06), "pal_hazard_yellow"))
    cuff = L.limb_rings([p1 - d * 0.045, p1 + d * 0.005], [(0.064, 0.064), (0.060, 0.060)])
    g.append((*L.loft_geom(cuff, 8, 3.2, 0.06), "pal_gunmetal"))
    # cyan light strip along the outer face of the forearm
    out = V((s, 0, 0)) - d * (V((s, 0, 0)).dot(d))
    out.normalize()
    sp = [p0 + d * 0.05 + out * 0.060, p1 - d * 0.06 + out * 0.054]
    g.append(
        (
            *L.loft_geom(L.limb_rings(sp, [(0.010, 0.006), (0.010, 0.006)]), 4, 2.0, 0.06),
            "pal_teal_glow",
        )
    )
    return g


def pouch_geom():
    box = chunk([(-0.028, 0, 0, 0.040, 0.055), (0.028, 0, 0, 0.040, 0.055)], "y", 8, 3.6)
    flap = chunk([(-0.032, 0, 0.030, 0.043, 0.022), (-0.020, 0, 0.030, 0.043, 0.022)], "y", 8, 3.6)
    return [(*box, "pal_gunmetal"), (*flap, "pal_hazard_yellow")]


def pad_geom():
    dome = chunk(
        [(0.0, 0, 0, 0.115, 0.125), (0.05, 0, 0, 0.125, 0.135), (0.09, 0, 0, 0.100, 0.108)],
        "z",
        8,
        3.0,
        cap_top=True,
    )
    rim = chunk([(0.012, 0, 0, 0.130, 0.140), (0.036, 0, 0, 0.134, 0.144)], "z", 8, 3.0)
    return [(*dome, "pal_star_white"), (*rim, "pal_hazard_yellow")]


def knee_geom():
    plate = chunk(
        [(0.0, 0, 0, 0.070, 0.090), (0.030, 0, 0, 0.075, 0.095), (0.070, 0, 0, 0.060, 0.080)],
        "z",
        6,
        3.2,
    )
    ridge = chunk([(0.03, 0, 0, 0.010, 0.012), (0.012, 0, 0.0, 0.012, 0.014)], "z", 4, 2.0)
    return [(*plate, "pal_star_white"), (*ridge, "pal_hazard_yellow")]


def main():
    a = sys.argv[sys.argv.index("--") + 1 :]
    bpy.ops.wm.open_mainfile(filepath=a[0])
    ob = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
    pts = lambda n: np.array([(ob[n].matrix_world @ v.co)[:] for v in ob[n].data.vertices])  # noqa: E731
    for n in ("body", "foot_L", "foot_R"):  # undersuit reads dark so the white hull gear stands out
        ob[n].data.materials.clear()
        ob[n].data.materials.append(material("pal_gunmetal"))
    out = {}
    for s, side in ((1.0, "L"), (-1.0, "R")):
        F = pts(f"foot_{side}")
        cx, cy = (F[:, 0].min() + F[:, 0].max()) / 2, (F[:, 1].min() + F[:, 1].max()) / 2 + 0.044
        out[f"boot_{side}"] = part(f"boot_{side}", boot(cx, cy, s))
        H = pts(f"hand_{side}")
        shd = V((s * 0.19, 0.0, 1.40))
        dist = np.linalg.norm(H - np.array(shd), axis=1)
        wr = V(H[dist < dist.min() + 0.02].mean(axis=0))
        out[f"gauntlet_{side}"] = part(f"gauntlet_{side}", gauntlet(shd, wr, s))
        out[f"knee_pad_{side}"] = None
    # belt: ring at the waist + buckle block + the instanced pouch
    belt = chunk(
        [(0.985, 0, YC - 0.005, 0.180, 0.130), (1.045, 0, YC - 0.005, 0.182, 0.132)], "z", 14, 3.2
    )
    buckle = chunk(
        [(-0.118, 0, 1.015, 0.040, 0.040), (-0.150, 0, 1.015, 0.036, 0.036)], "y", 6, 3.4
    )
    bar = chunk([(-0.130, 0, 1.015, 0.012, 0.030), (-0.158, 0, 1.015, 0.008, 0.026)], "y", 6, 3.4)
    out["belt"] = part(
        "belt", [(*belt, "pal_gunmetal"), (*buckle, "pal_hazard_yellow"), (*bar, "pal_gunmetal")]
    )
    pm = part("pouch_L", pouch_geom(), loc=(0.185, YC - 0.01, 0.955), rot=(0, 0, 0.35))
    out["pouch_L"] = pm
    out["pouch_R"] = part(
        "pouch_R", None, loc=(-0.185, YC - 0.01, 0.955), rot=(0, 0, -0.35), mesh=pm.data
    )
    # chest plate, cyan strip, collar
    plate = chunk(
        [
            (1.09, 0, YC - 0.003, 0.185, 0.130),
            (1.16, 0, YC - 0.003, 0.212, 0.148),
            (1.27, 0, YC - 0.003, 0.226, 0.152),
            (1.37, 0, YC - 0.003, 0.200, 0.134),
        ],
        "z",
        12,
        3.2,
    )
    side = chunk(
        [(1.10, 0, YC - 0.003, 0.192, 0.136), (1.13, 0, YC - 0.003, 0.198, 0.140)], "z", 12, 3.2
    )
    out["chest_plate"] = part(
        "chest_plate", [(*plate, "pal_star_white"), (*side, "pal_hazard_yellow")]
    )
    strip = chunk([(-0.130, 0, 1.255, 0.150, 0.014), (-0.160, 0, 1.255, 0.140, 0.010)], "y", 6, 2.4)
    out["chest_strip"] = part("chest_strip", [(*strip, "pal_teal_glow")])
    col = chunk(
        [(1.385, 0, YC - 0.01, 0.105, 0.100), (1.435, 0, YC - 0.01, 0.092, 0.088)], "z", 10, 3.2
    )
    out["collar"] = part("collar", [(*col, "pal_hazard_yellow")])
    # shoulder pads (one dome mesh, mirrored by rotation)
    sp = part("shoulder_pad_L", pad_geom(), loc=(0.255, YC - 0.005, 1.36), rot=(0, 0.55, 0))
    out["shoulder_pad_L"] = sp
    out["shoulder_pad_R"] = part(
        "shoulder_pad_R", None, loc=(-0.255, YC - 0.005, 1.36), rot=(0, -0.55, 0), mesh=sp.data
    )
    kp = part("knee_pad_L", knee_geom(), loc=(0.19, -0.075, 0.50), rot=(-1.45, 0, 0))
    out["knee_pad_L"] = kp
    out["knee_pad_R"] = part(
        "knee_pad_R", None, loc=(-0.19, -0.075, 0.50), rot=(-1.45, 0, 0), mesh=kp.data
    )
    # backpack
    pk = chunk(
        [
            (0.155, 0, 1.20, 0.150, 0.185),
            (0.230, 0, 1.20, 0.160, 0.195),
            (0.310, 0, 1.20, 0.135, 0.170),
        ],
        "y",
        8,
        3.6,
    )
    lid = chunk([(1.345, 0, 0.235, 0.150, 0.100), (1.395, 0, 0.235, 0.130, 0.090)], "z", 8, 3.6)
    tank = [
        chunk(
            [(0.93, sx * 0.095, 0.27, 0.040, 0.040), (1.10, sx * 0.095, 0.27, 0.042, 0.042)],
            "z",
            8,
            2.2,
        )
        for sx in (1, -1)
    ]
    g = [(*pk, "pal_star_white"), (*lid, "pal_hazard_yellow")] + [
        (*t, "pal_gunmetal") for t in tank
    ]
    out["backpack"] = part("backpack", g)
    st = chunk([(0.298, 0, 1.19, 0.020, 0.150), (0.322, 0, 1.19, 0.016, 0.140)], "y", 6, 2.4)
    out["backpack_strip"] = part("backpack_strip", [(*st, "pal_teal_glow")])
    for n in GEAR_PARTS:
        assert n in out, n
    tris = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in out.items()}
    bpy.ops.wm.save_as_mainfile(filepath=a[1])
    body = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ob.values())
    uniq = {n: t for n, t in tris.items() if n not in INSTANCED}
    print(
        "GEAR tris",
        tris,
        "gear unique",
        sum(uniq.values()),
        "body",
        body,
        "total",
        body + sum(tris.values()),
    )


main()
