"""Builds ONE interior wall bay in the concept-art style and exports it.

Style test (docs/art/STYLE_BAY.md): a ribbed, angled wall bay with a console,
wall screens, cabinet panels, strip lights, floor plates and a hazard stripe.
Hard-surface faceted low poly, palette materials only, one mesh per material.

Root `ship_room_style_bay`, origin on the floor at the bay's centre. In Godot space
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
import attach_check  # noqa: E402
import nullfront_export  # noqa: E402

BLEND = nullfront_export.BLENDER_SOURCE_ROOT / "ship" / "ship_room_style_bay.blend"

SLOPE_TOP = (0.55, 3.2)  # (z, y) where the upper wall meets the ceiling
SLOPE_BASE = (0.0, 2.0)  # (z, y) where the wall starts to lean into the room
SLOPE_DEG = math.degrees(math.atan2(SLOPE_TOP[0] - SLOPE_BASE[0], SLOPE_TOP[1] - SLOPE_BASE[1]))


def conv(p) -> tuple[float, float, float]:
    """Godot (x, y, z) -> Blender (x, -z, y)."""
    return (p[0], -p[2], p[1])


class Acc:
    def __init__(self) -> None:
        self.b: dict[str, bmesh.types.BMesh] = {}
        self.parts: list[tuple[attach_check.Box, str, int]] = []

    def add(self, mat: str, bm, bevel: float) -> None:
        """Merges a part into the material's mesh. Bevel faces get vertex colour 1 (edge wear
        mask, read by painted_flat.gdshader); everything else gets 0."""
        layer = bm.loops.layers.color.new("wear")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        worn = set()
        if bevel > 0:
            res = bmesh.ops.bevel(
                bm,
                geom=list(bm.edges),
                offset=bevel,
                segments=1,
                affect="EDGES",
                profile=0.5,
                clamp_overlap=True,
            )
            worn = set(res["faces"])
        for f in bm.faces:
            v = 1.0 if f in worn else 0.0
            for loop in f.loops:
                loop[layer] = (v, v, v, 1.0)
        xs = [(v.co.x, v.co.z, -v.co.y) for v in bm.verts]  # back to Godot axes
        lo = tuple(min(p[i] for p in xs) for i in range(3))
        hi = tuple(max(p[i] for p in xs) for i in range(3))
        frame = sys._getframe(1)
        while frame and frame.f_code.co_name != "build":
            frame = frame.f_back
        self.parts.append(((lo, hi), mat, frame.f_lineno if frame else 0))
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
XW = 2.4  # half of the clear bay width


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
                    (cx + sx * (w / 2 - 0.12), cy + sy * (h / 2 - 0.12), 0.07),
                    (0.035, 0.035, 0.03),
                    "gunmetal",
                    0.0,
                )


def lumpy(a: Acc, c, size, nx, nz, amp, mat, seed=1) -> None:
    """A soft, lumpy slab (blanket, rug) made of a displaced grid, closed underneath."""
    bm = bmesh.new()
    sx, sy, sz = size
    top = []
    for i in range(nx + 1):
        row = []
        for j in range(nz + 1):
            h = math.sin(i * 1.7 + seed) * math.cos(j * 2.3 + seed * 2) * amp
            h += math.sin(i * 0.9 + j * 1.3 + seed) * amp * 0.6
            edge = 1.0 if 0 < i < nx and 0 < j < nz else 0.5
            x = c[0] - sx / 2 + sx * i / nx
            z = c[2] - sz / 2 + sz * j / nz
            row.append(bm.verts.new(conv((x, c[1] + sy / 2 + h * edge, z))))
        top.append(row)
    bot = [
        [
            bm.verts.new(
                conv((c[0] - sx / 2 + sx * i / nx, c[1] - sy / 2, c[2] - sz / 2 + sz * j / nz))
            )
            for j in range(nz + 1)
        ]
        for i in range(nx + 1)
    ]
    for i in range(nx):
        for j in range(nz):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            bm.faces.new((bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j], bot[i][j]))
    for i in range(nx):
        bm.faces.new((top[i][0], bot[i][0], bot[i + 1][0], top[i + 1][0]))
        bm.faces.new((top[i + 1][nz], bot[i + 1][nz], bot[i][nz], top[i][nz]))
    for j in range(nz):
        bm.faces.new((top[0][j + 1], bot[0][j + 1], bot[0][j], top[0][j]))
        bm.faces.new((top[nx][j], bot[nx][j], bot[nx][j + 1], top[nx][j + 1]))
    a.add(mat, bm, 0.0)


def plate(a: Acc, cx, cz, w, d, mat, y0=0.0, h=0.026, ch=0.12) -> None:
    pts = [
        (cx - w + ch, y0, cz - d),
        (cx + w - ch, y0, cz - d),
        (cx + w, y0, cz - d + ch),
        (cx + w, y0, cz + d - ch),
        (cx + w - ch, y0, cz + d),
        (cx - w + ch, y0, cz + d),
        (cx - w, y0, cz + d - ch),
        (cx - w, y0, cz - d + ch),
    ]
    a.extrude(pts, (0, h, 0), mat, 0.008)


def handle(a: Acc, p, n, d, length: float, mat: str = "metal_grey") -> None:
    """A real handle: two posts buried in the surface at p (normal n) and a bar across them."""
    p, n, d = Vector(p), Vector(n).normalized(), Vector(d).normalized()
    top = p + n * 0.04
    for sgn in (-1, 1):
        base = p + d * (sgn * length / 2) - n * 0.012
        a.cyl(base, base + n * 0.052, 0.012, mat, 6)
    a.cyl(top - d * length / 2, top + d * length / 2, 0.014, mat, 6)


def build(a: Acc) -> None:
    # ---- Floor: slab, chamfered dark plates with light seams and bolts, hazard stripe, vents, rug
    a.box((0, -0.1, 1.45), (5.2, 0.2, 2.9), "metal_grey", 0.03)
    for px in (-2.0, -1.0, 0.0, 1.0, 2.0):
        for pz in (0.55, 1.5):
            plate(a, px, pz, 0.44, 0.44, "gunmetal")
            for sx in (-1, 1):
                a.box((px + sx * 0.3, 0.03, pz + 0.3), (0.04, 0.014, 0.04), "metal_grey", 0.0)
    for i in range(14):
        if i % 2 == 0:
            x0 = -2.45 + i * 0.36
            a.extrude(
                [
                    (x0, 0.0, 2.5),
                    (x0 + 0.18, 0.0, 2.5),
                    (x0 + 0.38, 0.0, 2.8),
                    (x0 + 0.2, 0.0, 2.8),
                ],
                (0, 0.006, 0),
                "hazard_yellow",
            )
    for i in range(6):
        a.box((-0.3, 0.032, 1.15 + i * 0.075), (0.8, 0.012, 0.04), "hazard_black", 0.0)
    lumpy(a, (1.4, 0.035, 1.75), (1.1, 0.02, 0.6), 4, 3, 0.004, "blue_cloth", 3)  # rug

    # ---- Back wall: backing, kick plate, framed panels, pipes
    a.box((0, 1.2, -0.02), (2 * XW, 2.4, 0.04), "gunmetal", 0.0)
    a.box((0, 0.2, 0.05), (2 * XW, 0.4, 0.1), "gunmetal", 0.02)
    for i in range(10):
        a.box((-2.2 + i * 0.07, 0.2, 0.108), (0.035, 0.22, 0.02), "hazard_black", 0.0)
    framed_panel(a, -1.8, 1.25, 1.2, 1.5)
    framed_panel(a, -0.45, 0.62, 1.12, 0.46)
    framed_panel(a, 0.2, 1.52, 0.3, 0.9, rivets=False)
    a.cyl((-2.35, 0.45, 0.15), (0.45, 0.45, 0.15), 0.035, "gunmetal", 6)
    for bx in (-2.0, -1.0, 0.0):
        a.box((bx, 0.45, 0.1), (0.07, 0.09, 0.06), "gunmetal", 0.01)
    # wall unit left of the window: small screen and keypad, like the target
    a.box((-1.12, 1.28, 0.08), (0.2, 0.34, 0.06), "gunmetal", 0.02)
    a.box((-1.12, 1.36, 0.115), (0.12, 0.1, 0.012), "screen_green", 0.0)
    for k in range(3):
        a.box((-1.12, 1.2 - k * 0.06, 0.115), (0.12, 0.035, 0.01), "metal_grey", 0.005)

    # ---- Window: stepped octagonal frames, dark glass, stars, a nebula smudge
    a.box((-0.45, 1.52, 0.0), (1.22, 0.96, 0.01), "glass_teal", 0.0)
    ring(a, -0.45, 1.52, 0.0, 0.07, (0.66, 0.54, 0.18), (0.56, 0.44, 0.13), "metal_grey")
    ring(a, -0.45, 1.52, 0.07, 0.06, (0.76, 0.64, 0.2), (0.6, 0.48, 0.14), "panel_light")
    for sx, sy in (
        (-0.3, 1.7),
        (0.1, 1.45),
        (0.35, 1.62),
        (-0.1, 1.38),
        (0.25, 1.35),
        (-0.35, 1.5),
        (0.0, 1.62),
        (-0.2, 1.3),
    ):
        a.box((-0.45 + sx, sy, 0.012), (0.016, 0.016, 0.006), "teal_glow", 0.0)
    a.box((-0.45, 0.99, 0.15), (1.1, 0.04, 0.3), "wood_brown", 0.01)  # sill ledge
    for k, bm in enumerate(("book_red", "book_blue", "wood_brown", "cream_plastic")):
        a.box((-0.8 + k * 0.1, 1.04, 0.15), (0.07, 0.06, 0.07), bm, 0.01)

    # ---- Leaning upper wall: backing plate, then two rows of cabinets mounted on it
    slope_len = math.hypot(SLOPE_TOP[0] - SLOPE_BASE[0], SLOPE_TOP[1] - SLOPE_BASE[1])
    seg = (slope_len - 0.08) / 2
    tan = Vector(
        (SLOPE_TOP[0] - SLOPE_BASE[0], SLOPE_TOP[1] - SLOPE_BASE[1])
    ).normalized()  # (z, y)
    nrm = Vector((tan.y, -tan.x))  # points into the room (z, y)
    mid = on_slope(0.5)
    a.box((0, mid.y, mid.x), (2 * XW, slope_len, 0.08), "gunmetal", 0.0, rot=(SLOPE_DEG, 0, 0))
    for px in (-1.8, -0.6, 0.6, 1.8):
        for k in range(2):
            u = (k * (seg + 0.03) + seg / 2 + 0.04) / slope_len
            c = on_slope(u) + nrm * 0.075
            a.box(
                (px, c.y, c.x),
                (1.16, seg - 0.02, 0.08),
                "panel_light" if k else "metal_grey",
                0.035,
                rot=(SLOPE_DEG, 0, 0),
            )
            face = on_slope(u) + nrm * 0.115
            edge = tan * (seg / 2 - 0.1)
            hp = face - edge if k else face + edge
            handle(a, (px, hp.y, hp.x), (0, nrm.y, nrm.x), (1, 0, 0), 0.3, "gunmetal")
            for sx in (-1, 1):
                for sy in (-1, 1):
                    rp = face + tan * (sy * (seg / 2 - 0.05)) + nrm * 0.006
                    a.box(
                        (px + sx * 0.52, rp.y, rp.x),
                        (0.03, 0.03, 0.025),
                        "gunmetal",
                        0.0,
                        rot=(SLOPE_DEG, 0, 0),
                    )

    # ---- Ribs with handle rail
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

    # ---- Ceiling: slab, panel seams, two tube lights, conduits
    a.box((0, 3.25, 0.55), (2 * XW + 0.3, 0.14, 1.2), "metal_grey", 0.03)
    for cx in (-1.6, -0.5, 0.6, 1.7):
        a.box((cx, 3.176, 0.85), (1.0, 0.012, 0.01), "gunmetal", 0.0)
    for cx, ln in ((-0.9, 2.3), (1.45, 1.8)):
        a.box((cx, 3.215, 0.42), (ln, 0.08, 0.3), "gunmetal", 0.02)
        a.box((cx, 3.165, 0.42), (ln - 0.3, 0.03, 0.18), "teal_glow", 0.0)
        for sx in (-1, 1):
            a.box((cx + sx * (ln / 2 - 0.04), 3.19, 0.42), (0.08, 0.1, 0.32), "gunmetal", 0.015)
    for ax in (-1.6, -0.6, 0.5, 1.5):
        a.box((ax, 2.04, 0.13), (0.7, 0.035, 0.05), "amber_glow", 0.0)
    a.cyl((-2.3, 3.12, 1.05), (2.3, 3.12, 1.05), 0.04, "gunmetal", 6)
    a.cyl((-2.3, 3.12, 1.125), (2.3, 3.12, 1.125), 0.035, "metal_grey", 6)
    for bx in (-1.8, -0.4, 1.0, 2.2):
        a.box((bx, 3.15, 1.1), (0.06, 0.1, 0.16), "gunmetal", 0.008)

    # ---- Desk corner: top with edge band, support with vent, stool, old computer, keyboard, mug, shelf, books, plant
    top = [
        (-2.38, 0.9, 0.02),
        (-1.2, 0.9, 0.02),
        (-1.2, 0.9, 0.52),
        (-1.5, 0.9, 0.8),
        (-2.38, 0.9, 0.8),
    ]
    a.extrude(top, (0, 0.05, 0), "panel_light", 0.02)
    a.extrude([(x, 0.885, z) for x, _, z in top], (0, 0.018, 0), "wood_brown", 0.0)
    a.box((-1.95, 0.45, 0.36), (0.75, 0.9, 0.66), "metal_grey", 0.025)
    for i in range(7):
        a.box((-1.95, 0.52 + i * 0.05, 0.695), (0.42, 0.02, 0.012), "gunmetal", 0.0)
    a.box((-1.75, 1.05, 0.3), (0.52, 0.12, 0.4), "cream_plastic", 0.02)
    a.box((-1.75, 1.28, 0.32), (0.44, 0.38, 0.36), "cream_plastic", 0.04)
    a.box((-1.75, 1.26, 0.08), (0.3, 0.28, 0.2), "cream_plastic", 0.03)
    a.box((-1.75, 1.3, 0.505), (0.32, 0.25, 0.012), "screen_green", 0.0)
    for k in range(3):
        a.box((-1.83, 1.24 + k * 0.07, 0.514), (0.16 - k * 0.03, 0.02, 0.005), "gunmetal", 0.0)
    for k in range(3):  # floppy slot, buttons
        a.box((-1.9 + k * 0.1, 1.05, 0.499), (0.06, 0.012, 0.005), "gunmetal", 0.0)
    a.box((-1.65, 0.945, 0.64), (0.42, 0.03, 0.15), "cream_plastic", 0.01, rot=(-8, 0, 0))
    for r in range(3):
        for c in range(9):
            a.box(
                (-1.82 + c * 0.04, 0.962 + r * 0.004, 0.585 + r * 0.04),
                (0.03, 0.01, 0.03),
                "gunmetal",
                0.0,
                rot=(-8, 0, 0),
            )
    a.box((-1.42, 0.935, 0.5), (0.07, 0.025, 0.1), "cream_plastic", 0.01)  # mouse
    a.cyl((-1.38, 0.935, 0.3), (-1.38, 1.02, 0.3), 0.04, "cream_plastic", 8)  # mug
    a.cyl((-1.38, 1.02, 0.3), (-1.38, 1.025, 0.3), 0.032, "wood_brown", 8)
    a.cyl((-1.55, 0.0, 1.2), (-1.55, 0.5, 1.2), 0.045, "gunmetal", 6)  # stool
    a.cyl((-1.55, 0.5, 1.2), (-1.55, 0.58, 1.2), 0.18, "metal_grey", 8)
    a.cyl((-1.55, 0.58, 1.2), (-1.55, 0.6, 1.2), 0.16, "cream_plastic", 8)
    a.box(
        (-1.8, 1.82, 0.13), (1.1, 0.035, 0.24), "wood_brown", 0.01
    )  # shelf with brackets and books
    for sx in (-1.3, -2.3):
        a.box((sx, 1.76, 0.1), (0.03, 0.12, 0.18), "gunmetal", 0.005)
    for k, (bw, bh, bm) in enumerate(
        (
            (0.05, 0.26, "book_red"),
            (0.07, 0.3, "book_blue"),
            (0.06, 0.24, "hazard_yellow"),
            (0.05, 0.28, "cream_plastic"),
            (0.06, 0.22, "book_red"),
        )
    ):
        a.box((-2.25 + k * 0.08, 1.84 + bh / 2, 0.12), (bw, bh, 0.15), bm, 0.008)
    a.box((-1.75, 1.885, 0.13), (0.14, 0.1, 0.12), "wood_brown", 0.01)
    a.cyl((-1.25, 0.95, 0.4), (-1.25, 1.05, 0.4), 0.065, "gunmetal", 7, r2=0.085)  # plant
    for k in range(8):
        ang = k * 45.0
        lx = -1.25 + 0.05 * math.cos(math.radians(ang))
        lz = 0.4 + 0.05 * math.sin(math.radians(ang))
        a.box(
            (lx, 1.13 + (k % 2) * 0.04, lz),
            (0.06, 0.24, 0.02),
            "leaf_green",
            0.0,
            rot=(22 * math.sin(math.radians(ang)), ang, -22 * math.cos(math.radians(ang))),
        )
    # pinned photos and notes beside the screen
    for px, py, mt in (
        (-2.3, 1.55, "cream_plastic"),
        (-2.18, 1.45, "book_blue"),
        (-2.3, 1.38, "book_red"),
    ):
        a.box((px, py, 0.062), (0.09, 0.11, 0.006), mt, 0.0)

    # ---- Bunk niche: end panels, lintel, back shelf lamp, drawers, bed, pillow, blanket
    a.box((0.55, 0.9, 0.5), (0.1, 1.8, 1.0), "metal_grey", 0.02)
    a.box((2.3, 0.9, 0.5), (0.1, 1.8, 1.0), "metal_grey", 0.02)
    a.box((1.425, 1.62, 0.5), (1.85, 0.22, 1.0), "panel_light", 0.03)
    a.box((1.425, 0.9, 0.02), (1.75, 1.35, 0.04), "panel_light", 0.02)  # niche back
    ring(a, 1.425, 0.9, 0.98, 0.04, (0.98, 0.92, 0.28), (0.9, 0.84, 0.22), "metal_grey")
    # base: dark cavity core, face frame (stiles, rails) and two inset drawers with real handles
    a.box((1.425, 0.2, 0.46), (1.75, 0.4, 0.88), "gunmetal", 0.0)
    for fx, fw in ((0.575, 0.05), (1.425, 0.07), (2.275, 0.05)):
        a.box((fx, 0.2, 0.94), (fw, 0.4, 0.08), "metal_grey", 0.012)
    a.box((1.425, 0.38, 0.94), (1.75, 0.04, 0.08), "metal_grey", 0.012)
    a.box((1.425, 0.025, 0.94), (1.75, 0.05, 0.08), "metal_grey", 0.012)
    for dx in (1.0, 1.85):
        a.box(
            (dx, 0.205, 0.93), (0.75, 0.29, 0.06), "metal_grey", 0.015
        )  # drawer front, 2 cm behind the frame
        handle(a, (dx, 0.27, 0.96), (0, 0, 1), (1, 0, 0), 0.26)
    a.box((1.425, 0.46, 0.5), (1.65, 0.12, 0.85), "cream_plastic", 0.03)  # mattress
    lumpy(a, (1.62, 0.55, 0.52), (1.2, 0.08, 0.8), 8, 5, 0.025, "blue_cloth", 5)  # folded blanket
    a.box((0.88, 0.56, 0.5), (0.34, 0.1, 0.5), "cream_plastic", 0.04, rot=(0, 0, 4))  # pillow
    a.box((1.42, 1.1, 0.08), (0.34, 0.16, 0.12), "gunmetal", 0.02)  # little reading light cove
    a.box((1.42, 1.07, 0.145), (0.24, 0.03, 0.012), "amber_glow", 0.0)
    a.box((2.1, 1.0, 0.08), (0.34, 0.26, 0.1), "gunmetal", 0.02)  # wall cubby with a tin
    a.box((2.1, 0.94, 0.12), (0.2, 0.08, 0.08), "rust_orange", 0.015)
    a.box((0.75, 0.82, 0.06), (0.16, 0.2, 0.05), "metal_grey", 0.01)  # headboard plate

    # ---- Cargo case, small floor props
    a.box((0.1, 0.2, 1.95), (0.7, 0.4, 0.46), "panel_light", 0.05)
    for sx in (-0.18, 0.18):
        a.box((0.1 + sx, 0.205, 1.95), (0.06, 0.42, 0.48), "gunmetal", 0.01)
    a.box((0.1, 0.22, 2.185), (0.12, 0.1, 0.03), "metal_grey", 0.01)
    a.box((0.1, 0.25, 2.18), (0.2, 0.1, 0.012), "hazard_yellow", 0.0)


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = nullfront_export.ensure_palette_materials()
    acc = Acc()
    build(acc)
    floating = attach_check.find_floating([p[0] for p in acc.parts], anchors=[0], eps=0.002)
    for i in floating:
        (lo, hi), mat_name, line = acc.parts[i]
        print(
            f"FLOATING part from build() line {line}: {mat_name} at x {lo[0]:.2f}..{hi[0]:.2f} y {lo[1]:.2f}..{hi[1]:.2f} z {lo[2]:.2f}..{hi[2]:.2f}"
        )
    if floating:
        raise SystemExit(
            f"{len(floating)} floating parts: every part must touch the rest of the model"
        )
    root = bpy.data.objects.new("ship_room_style_bay", None)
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
