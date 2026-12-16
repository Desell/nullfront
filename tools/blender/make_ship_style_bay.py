"""Builds ONE interior wall bay in the concept-art style and exports it.

Style test (docs/art/STYLE_BAY.md): a ribbed, angled wall bay with a console,
wall screens, cabinet panels, strip lights, floor plates and a hazard stripe.
Hard-surface faceted low poly, palette materials only, one mesh per material.

Root `ship_style_bay`, origin on the floor at the bay's centre. In Godot space
the wall is the plane z = 0 and the room is on +Z (look toward -Z at the wall).

    blender -b --factory-startup --python tools/blender/make_ship_style_bay.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy  # must come before bmesh
from mathutils import Euler, Vector
import bmesh  # noqa: I001

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nullfront_export  # noqa: E402

BLEND = nullfront_export.BLENDER_SOURCE_ROOT / "ship" / "ship_style_bay.blend"

SLOPE_TOP = (0.55, 3.2)  # (z, y) where the upper wall meets the ceiling
SLOPE_BASE = (0.0, 2.0)  # (z, y) where the wall starts to lean into the room
SLOPE_DEG = math.degrees(math.atan2(SLOPE_TOP[0] - SLOPE_BASE[0], SLOPE_TOP[1] - SLOPE_BASE[1]))


def conv(p) -> tuple[float, float, float]:
    """Godot (x, y, z) -> Blender (x, -z, y)."""
    return (p[0], -p[2], p[1])


class Acc:
    def __init__(self) -> None:
        self.b: dict[str, bmesh.types.BMesh] = {}

    def add(self, mat: str, bm, bevel: float) -> None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel > 0:
            bmesh.ops.bevel(
                bm,
                geom=list(bm.edges),
                offset=bevel,
                segments=1,
                affect="EDGES",
                profile=0.5,
                clamp_overlap=True,
            )
        me = bpy.data.meshes.new("tmp")
        bm.to_mesh(me)
        bm.free()
        self.b.setdefault(mat, bmesh.new()).from_mesh(me)
        bpy.data.meshes.remove(me)

    def box(self, c, s, mat, bevel=0.025, rot=(0, 0, 0)) -> None:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        r = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
        for v in bm.verts:
            p = r @ Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2])) + Vector(c)
            v.co = conv(p)
        self.add(mat, bm, bevel)

    def extrude(self, pts, vec, mat, bevel=0.0) -> None:
        bm = bmesh.new()
        a = [bm.verts.new(conv(p)) for p in pts]
        b = [bm.verts.new(conv(Vector(p) + Vector(vec))) for p in pts]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(a[::-1])
        bm.faces.new(b)
        self.add(mat, bm, bevel)

    def cyl(self, p, q, r, mat, segs=6, r2=None, bevel=0.0) -> None:
        p, q = Vector(p), Vector(q)
        z = (q - p).normalized()
        ref = Vector((0, 1, 0)) if abs(z.y) < 0.9 else Vector((1, 0, 0))
        x = z.cross(ref).normalized()
        y = z.cross(x)
        bm = bmesh.new()
        rings = []
        for pt, rr in ((p, r), (q, r2 if r2 is not None else r)):
            rings.append(
                [
                    bm.verts.new(
                        conv(
                            pt
                            + rr
                            * (
                                math.cos(2 * math.pi * i / segs) * x
                                + math.sin(2 * math.pi * i / segs) * y
                            )
                        )
                    )
                    for i in range(segs)
                ]
            )
        a, b = rings
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(a[::-1])
        bm.faces.new(b)
        self.add(mat, bm, bevel)

    def ico(self, c, r, mat) -> None:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        for v in bm.verts:
            v.co += Vector(conv(c))
        self.add(mat, bm, 0.0)


def on_slope(u: float) -> Vector:
    """Point on the sloped wall plane, u in 0..1 from base to ceiling, as Godot (z, y)."""
    return Vector(
        (
            SLOPE_BASE[0] + (SLOPE_TOP[0] - SLOPE_BASE[0]) * u,
            SLOPE_BASE[1] + (SLOPE_TOP[1] - SLOPE_BASE[1]) * u,
        )
    )


# --------------------------------------------------------------------------
XW = 1.8  # half of the clear bay width


def octagon(w: float, h: float, c: float) -> list[tuple[float, float]]:
    return [
        (-w + c, -h),
        (w - c, -h),
        (w, -h + c),
        (w, h - c),
        (w - c, h),
        (-w + c, h),
        (-w, h - c),
        (-w, -h + c),
    ]


def ring(a: Acc, cx, cy, z0, depth, outer, inner, mat) -> None:
    """Closed octagonal frame ring facing +Z, back at z0, front at z0 + depth."""
    bm = bmesh.new()
    o = octagon(*outer)
    i = octagon(*inner)
    verts = {}
    for name, pts in (("o", o), ("i", i)):
        for k, z in (("b", z0), ("f", z0 + depth)):
            verts[name + k] = [bm.verts.new(conv((cx + x, cy + y, z))) for x, y in pts]
    n = 8
    for q in range(n):
        r = (q + 1) % n
        bm.faces.new((verts["of"][q], verts["of"][r], verts["if"][r], verts["if"][q]))  # front
        bm.faces.new((verts["ob"][r], verts["ob"][q], verts["ib"][q], verts["ib"][r]))  # back
        bm.faces.new((verts["ob"][q], verts["ob"][r], verts["of"][r], verts["of"][q]))  # outer side
        bm.faces.new((verts["ib"][r], verts["ib"][q], verts["if"][q], verts["if"][r]))  # inner side
    a.add(mat, bm, 0.0)


def framed_panel(
    a: Acc, cx, cy, w, h, mat_panel="panel_light", mat_frame="metal_grey", rivets=True
) -> None:
    """Wall panel with a raised chamfered frame, an inset face and corner rivets."""
    a.box((cx, cy, 0.03), (w, h, 0.06), mat_panel, 0.03)
    t = 0.05
    a.box((cx, cy + h / 2 - t / 2, 0.065), (w, t, 0.05), mat_frame, 0.015)
    a.box((cx, cy - h / 2 + t / 2, 0.065), (w, t, 0.05), mat_frame, 0.015)
    a.box((cx - w / 2 + t / 2, cy, 0.065), (t, h - 2 * t, 0.05), mat_frame, 0.015)
    a.box((cx + w / 2 - t / 2, cy, 0.065), (t, h - 2 * t, 0.05), mat_frame, 0.015)
    if rivets:
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.box(
                    (cx + sx * (w / 2 - 0.12), cy + sy * (h / 2 - 0.12), 0.095),
                    (0.035, 0.035, 0.03),
                    "gunmetal",
                    0.0,
                )


def build(a: Acc) -> None:
    # ---- Floor: slab, raised plates with seams, hazard stripe, vent
    a.box((0, -0.1, 1.4), (4.1, 0.2, 2.8), "metal_grey", 0.03)
    for px in (-1.35, -0.45, 0.45, 1.35):
        for pz in (0.6, 1.5):
            a.box((px, 0.012, pz), (0.82, 0.026, 0.82), "gunmetal", 0.012)
            for sx in (-1, 1):  # little corner notches read as bolts
                a.box((px + sx * 0.3, 0.028, pz + 0.3), (0.04, 0.012, 0.04), "metal_grey", 0.0)
    for i in range(11):
        x0 = -1.95 + i * 0.36
        quad = [
            (x0, 0.03, 2.45),
            (x0 + 0.18, 0.03, 2.45),
            (x0 + 0.38, 0.03, 2.73),
            (x0 + 0.2, 0.03, 2.73),
        ]
        if i % 2 == 0:
            a.extrude(quad, (0, 0.006, 0), "hazard_yellow")
    for i in range(6):  # floor vent
        a.box((0.0, 0.03, 1.15 + i * 0.075), (0.8, 0.012, 0.04), "gunmetal", 0.0)

    # ---- Back wall: backing, framed panels, pipe run
    a.box((0, 1.2, -0.02), (2 * XW, 2.4, 0.04), "gunmetal", 0.0)
    a.box((0, 0.2, 0.05), (2 * XW, 0.4, 0.1), "gunmetal", 0.02)  # kick plate
    for i in range(8):
        a.box((-1.55 + i * 0.07, 0.2, 0.108), (0.035, 0.22, 0.02), "gunmetal", 0.0)
    framed_panel(a, 0.0, 0.62, 1.12, 0.46)  # under the window
    framed_panel(a, 1.2, 1.2, 1.12, 1.5)
    framed_panel(a, -1.2, 1.2, 1.12, 1.5)
    a.cyl((-1.7, 0.45, 0.15), (1.7, 0.45, 0.15), 0.035, "gunmetal", 6)
    for bx in (-1.2, 0.0, 1.2):
        a.box((bx, 0.45, 0.1), (0.07, 0.09, 0.06), "gunmetal", 0.01)

    # ---- Window: stepped octagonal frames, dark glass, a few stars
    a.box((0, 1.52, 0.0), (1.22, 0.96, 0.01), "glass_teal", 0.0)
    ring(a, 0.0, 1.52, 0.0, 0.07, (0.66, 0.54, 0.18), (0.56, 0.44, 0.13), "metal_grey")
    ring(a, 0.0, 1.52, 0.07, 0.06, (0.76, 0.64, 0.2), (0.6, 0.48, 0.14), "panel_light")
    for sx, sy in (
        (-0.3, 1.7),
        (0.1, 1.45),
        (0.35, 1.62),
        (-0.1, 1.38),
        (0.25, 1.35),
        (-0.35, 1.5),
    ):
        a.box((sx, sy, 0.012), (0.018, 0.018, 0.006), "teal_glow", 0.0)

    # ---- Leaning upper wall: two rows of cabinets per column
    slope_len = math.hypot(SLOPE_TOP[0] - SLOPE_BASE[0], SLOPE_TOP[1] - SLOPE_BASE[1])
    seg = (slope_len - 0.08) / 2
    for px in (-1.2, 0.0, 1.2):
        for k in range(2):
            m = on_slope((k * (seg + 0.03) + seg / 2 + 0.04) / slope_len) + Vector((0.045, 0))
            a.box(
                (px, m.y, m.x),
                (1.12, seg - 0.02, 0.08),
                "panel_light" if k else "metal_grey",
                0.035,
                rot=(SLOPE_DEG, 0, 0),
            )
            h = m + Vector((0.07, 0))
            a.box(
                (px, h.y - 0.08, h.x), (0.3, 0.035, 0.05), "gunmetal", 0.012, rot=(SLOPE_DEG, 0, 0)
            )
            for sx in (-1, 1):
                r = m + Vector((0.09, 0))
                a.box(
                    (px + sx * 0.5, r.y + seg / 2 - 0.1, r.x + 0.06),
                    (0.03, 0.03, 0.025),
                    "gunmetal",
                    0.0,
                    rot=(SLOPE_DEG, 0, 0),
                )

    # ---- Ribs: stepped chamfer frames following the lean, with a handle rail
    for sx in (-1, 1):
        for width, depth in ((0.3, 0.2), (0.17, 0.42)):
            x0 = sx * XW if sx > 0 else sx * (XW + width)
            pts = [
                (x0, 0.0, 0.0),
                (x0, 0.0, depth),
                (x0, SLOPE_BASE[1], depth),
                (x0, SLOPE_TOP[1], SLOPE_TOP[0] + depth),
                (x0, SLOPE_TOP[1], SLOPE_TOP[0]),
                (x0, SLOPE_BASE[1], 0.0),
            ]
            a.extrude(pts, (width, 0, 0), "metal_grey" if width > 0.2 else "panel_light", 0.02)
        hx = sx * XW
        a.cyl((hx, 0.95, 0.46), (hx, 1.75, 0.46), 0.03, "gunmetal", 6)
        for y in (1.0, 1.7):
            a.cyl((hx, y, 0.42), (hx, y, 0.5), 0.04, "gunmetal", 6)

    # ---- Ceiling, tube-light housing with end caps, warm under-cabinet strips
    a.box((0, 3.3, 0.55), (2 * XW + 0.3, 0.14, 1.2), "metal_grey", 0.03)
    a.box((0, 3.215, 0.42), (3.3, 0.08, 0.3), "gunmetal", 0.02)
    a.box((0, 3.165, 0.42), (3.0, 0.03, 0.18), "teal_glow", 0.0)
    for sx in (-1, 1):
        a.box((sx * 1.62, 3.19, 0.42), (0.08, 0.1, 0.32), "gunmetal", 0.015)
    for ax in (-1.0, 0.0, 1.0):
        a.box((ax, 2.04, 0.13), (0.8, 0.035, 0.05), "amber_glow", 0.0)
    a.cyl((-1.7, 3.12, 1.05), (1.7, 3.12, 1.05), 0.04, "gunmetal", 6)  # ceiling conduit

    # ---- Desk corner: top, support with vent, stool, CRT, keyboard, shelf, books, plant
    a.extrude(
        [
            (-1.78, 0.9, 0.02),
            (-0.72, 0.9, 0.02),
            (-0.72, 0.9, 0.52),
            (-0.98, 0.9, 0.78),
            (-1.78, 0.9, 0.78),
        ],
        (0, 0.05, 0),
        "panel_light",
        0.02,
    )
    a.box((-1.4, 0.45, 0.36), (0.72, 0.9, 0.66), "metal_grey", 0.025)
    for i in range(6):
        a.box((-1.4, 0.55 + i * 0.05, 0.7), (0.4, 0.02, 0.012), "gunmetal", 0.0)
    a.box((-1.2, 1.05, 0.3), (0.52, 0.12, 0.4), "panel_light", 0.02)  # base unit
    a.box((-1.2, 1.28, 0.32), (0.44, 0.38, 0.36), "panel_light", 0.04)  # CRT body
    a.box((-1.2, 1.26, 0.08), (0.3, 0.28, 0.2), "panel_light", 0.03)  # CRT back
    a.box((-1.2, 1.3, 0.505), (0.32, 0.25, 0.012), "teal_glow", 0.0)
    for k in range(3):
        a.box((-1.28, 1.24 + k * 0.07, 0.514), (0.16 - k * 0.03, 0.02, 0.005), "gunmetal", 0.0)
    a.box((-1.12, 0.945, 0.62), (0.4, 0.03, 0.14), "panel_light", 0.01, rot=(-8, 0, 0))  # keyboard
    for r in range(3):
        a.box((-1.12, 0.968 + r * 0.004, 0.58 + r * 0.04), (0.36, 0.008, 0.025), "gunmetal", 0.0)
    a.cyl((-1.05, 0.0, 1.15), (-1.05, 0.5, 1.15), 0.045, "gunmetal", 6)  # stool
    a.cyl((-1.05, 0.5, 1.15), (-1.05, 0.58, 1.15), 0.18, "metal_grey", 8)
    a.box((-1.3, 1.82, 0.13), (1.0, 0.035, 0.24), "panel_light", 0.01)  # shelf + brackets
    for sx in (-0.7, -1.7):
        a.box((sx, 1.76, 0.1), (0.03, 0.12, 0.18), "gunmetal", 0.005)
    for k, (bw, bh, bm) in enumerate(
        (
            (0.05, 0.26, "gunmetal"),
            (0.07, 0.3, "hazard_yellow"),
            (0.06, 0.24, "panel_light"),
            (0.05, 0.28, "metal_grey"),
        )
    ):
        a.box((-1.68 + k * 0.08, 1.8 + bh / 2 + 0.01, 0.12), (bw, bh, 0.15), bm, 0.008)
    a.cyl((-0.82, 0.95, 0.45), (-0.82, 1.05, 0.45), 0.07, "gunmetal", 7, r2=0.09)  # plant pot
    for k in range(5):
        ang = k * 72.0
        lx = -0.82 + 0.05 * math.cos(math.radians(ang))
        lz = 0.45 + 0.05 * math.sin(math.radians(ang))
        a.box(
            (lx, 1.2, lz),
            (0.05, 0.22, 0.02),
            "leaf_green",
            0.0,
            rot=(20 * math.sin(math.radians(ang)), 0, -20 * math.cos(math.radians(ang))),
        )

    # ---- Right console: body, sloped top, controls, wall screen, junction box, cables
    body = [
        (0.0, 0.0, 0.05),
        (0.0, 0.0, 0.78),
        (0.0, 0.82, 0.78),
        (0.0, 1.14, 0.38),
        (0.0, 1.14, 0.05),
    ]
    a.extrude([(0.65, y, z) for _, y, z in body], (1.1, 0, 0), "metal_grey", 0.03)
    a.box((1.2, 0.3, 0.45), (1.1, 0.12, 0.62), "gunmetal", 0.0)
    slope_a, slope_b = Vector((0.78, 0.82)), Vector((0.38, 1.14))
    tilt = math.degrees(math.atan2(0.32, 0.4))
    n = Vector((0.32, 0.4)).normalized()

    def sp(u: float, x: float, lift: float = 0.0) -> tuple[float, float, float]:
        p = slope_a + (slope_b - slope_a) * u
        return (x, p.y + n.y * lift, p.x + n.x * lift)

    a.box(sp(0.5, 1.2, 0.012), (1.0, 0.025, 0.5), "panel_light", 0.012, rot=(tilt, 0, 0))
    for row in range(2):
        for col in range(3):
            a.box(
                sp(0.25 + row * 0.22, 0.85 + col * 0.12, 0.03),
                (0.07, 0.035, 0.07),
                "gunmetal",
                0.01,
                rot=(tilt, 0, 0),
            )
    for k, mat in enumerate(("amber_glow", "teal_glow", "amber_glow")):
        a.box(sp(0.82, 0.85 + k * 0.1, 0.03), (0.06, 0.04, 0.06), mat, 0.01, rot=(tilt, 0, 0))
    for k, gx in enumerate((1.3, 1.55)):
        p = Vector(sp(0.55, gx, 0.012))
        q = p + Vector((0, n.y, n.x)) * 0.03
        a.cyl(p, q, 0.09, "gunmetal", 8)
        a.cyl(
            q, q + Vector((0, n.y, n.x)) * 0.012, 0.065, "teal_glow" if k == 0 else "amber_glow", 8
        )
    for k in range(2):
        a.box(sp(0.2, 1.3 + k * 0.25, 0.02), (0.05, 0.015, 0.3), "gunmetal", 0.0, rot=(tilt, 0, 0))
        a.box(
            sp(0.3 + k * 0.12, 1.3 + k * 0.25, 0.04),
            (0.1, 0.03, 0.05),
            "panel_light",
            0.01,
            rot=(tilt, 0, 0),
        )
    a.box((1.12, 1.62, 0.1), (0.62, 0.42, 0.07), "gunmetal", 0.02)  # wall screen
    a.box((1.12, 1.62, 0.142), (0.5, 0.32, 0.012), "teal_glow", 0.0)
    for k in range(3):
        a.box((1.04, 1.52 + k * 0.1, 0.152), (0.3 - 0.06 * k, 0.018, 0.006), "gunmetal", 0.0)
    a.box((1.55, 1.6, 0.1), (0.3, 0.34, 0.1), "gunmetal", 0.02)  # junction box
    for k in range(3):
        a.box((1.47 + k * 0.08, 1.7, 0.155), (0.04, 0.04, 0.015), "amber_glow", 0.0)
    for pts in (
        [(1.5, 1.42, 0.15), (1.5, 1.2, 0.28), (1.45, 1.0, 0.42), (1.4, 0.86, 0.56)],
        [(1.6, 1.42, 0.15), (1.64, 1.2, 0.3), (1.65, 1.0, 0.46), (1.62, 0.86, 0.6)],
    ):
        for p, q in zip(pts, pts[1:], strict=False):
            a.cyl(p, q, 0.025, "gunmetal", 5)

    # ---- Cargo case with straps and latches on the floor
    a.box((1.2, 0.2, 1.7), (0.7, 0.4, 0.46), "panel_light", 0.05)
    for sx in (-0.18, 0.18):
        a.box((1.2 + sx, 0.205, 1.7), (0.06, 0.42, 0.48), "gunmetal", 0.01)
    a.box((1.2, 0.22, 1.935), (0.12, 0.1, 0.03), "metal_grey", 0.01)


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = nullfront_export.ensure_palette_materials()
    acc = Acc()
    build(acc)
    root = bpy.data.objects.new("ship_style_bay", None)
    bpy.context.scene.collection.objects.link(root)
    for name, bm in acc.b.items():
        me = bpy.data.meshes.new(f"Part_{name}")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = False
        me.materials.append(mats[name])
        ob = bpy.data.objects.new(f"Part_{name}", me)
        ob.parent = root
        bpy.context.scene.collection.objects.link(ob)
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    nullfront_export.export_scene(nullfront_export.default_out_dir(BLEND))


if __name__ == "__main__":
    main()
