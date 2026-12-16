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
def build(a: Acc) -> None:
    # Floor slab, plates, hazard stripe, vent
    a.box((0, -0.1, 1.35), (3.5, 0.2, 2.7), "gunmetal", 0.03)
    for px in (-0.88, 0.0, 0.88):
        for pz in (0.55, 1.45):
            a.box((px, 0.012, pz), (0.82, 0.026, 0.84), "metal_grey", 0.012)
    for i in range(10):  # diagonal hazard stripes along the front edge
        x0 = -1.7 + i * 0.34
        quad = [
            (x0, 0.027, 2.4),
            (x0 + 0.17, 0.027, 2.4),
            (x0 + 0.37, 0.027, 2.68),
            (x0 + 0.2, 0.027, 2.68),
        ]
        a.extrude(quad, (0, 0.006, 0), "hazard_yellow" if i % 2 == 0 else "hazard_black")
    for i in range(6):  # floor vent slats
        a.box((0.0, 0.03, 1.1 + i * 0.075), (0.8, 0.012, 0.04), "hazard_black", 0.0)

    # Kick plate with vent slots
    a.box((0, 0.2, 0.05), (2.7, 0.4, 0.1), "gunmetal", 0.02)
    for i in range(6):
        a.box((-0.95 + i * 0.07, 0.2, 0.108), (0.035, 0.22, 0.02), "hazard_black", 0.0)

    # Back wall: backing, lower seamed panels, upper leaning panels
    a.box((0, 1.2, -0.02), (2.7, 2.4, 0.04), "gunmetal", 0.0)
    for px in (-0.9, 0.0, 0.9):
        a.box((px, 1.2, 0.03), (0.86, 1.52, 0.06), "metal_grey", 0.03)
        for sx in (-1, 1):  # rivets at the panel corners
            for sy in (0.55, 1.75):
                a.box((px + sx * 0.37, sy, 0.065), (0.03, 0.03, 0.02), "gunmetal", 0.0)
    slope_len = math.hypot(SLOPE_TOP[0] - SLOPE_BASE[0], SLOPE_TOP[1] - SLOPE_BASE[1])
    seg = (slope_len - 0.06) / 2  # two stacked cabinet panels per bay column, seam between
    for px in (-0.9, 0.0, 0.9):
        for k in range(2):
            m = on_slope((k * (seg + 0.03) + seg / 2 + 0.03) / slope_len) + Vector((0.04, 0))
            a.box(
                (px, m.y, m.x),
                (0.86, seg - 0.02, 0.07),
                "metal_grey" if k == 0 else "panel_light",
                0.03,
                rot=(SLOPE_DEG, 0, 0),
            )
            h = m + Vector((0.05, 0))
            a.box(
                (px, h.y - 0.05, h.x), (0.3, 0.05, 0.05), "gunmetal", 0.012, rot=(SLOPE_DEG, 0, 0)
            )
    # Pipe run along the lower wall, with brackets
    a.cyl((-1.3, 0.62, 0.1), (1.3, 0.62, 0.1), 0.04, "gunmetal", 6)
    for bx in (-0.9, 0.0, 0.9):
        a.box((bx, 0.62, 0.075), (0.08, 0.1, 0.05), "gunmetal", 0.01)

    # Ribs: stepped chamfer frames at both sides, wall to ceiling, following the lean
    for sx in (-1, 1):
        for width, depth, xin in ((0.3, 0.2, 1.35), (0.17, 0.42, 1.35)):
            x0 = sx * xin if sx > 0 else sx * (xin + width)
            pts = [
                (x0, 0.0, 0.0),
                (x0, 0.0, depth),
                (x0, SLOPE_BASE[1], depth),
                (x0, SLOPE_TOP[1], SLOPE_TOP[0] + depth),
                (x0, SLOPE_TOP[1] + 0.0, SLOPE_TOP[0]),
                (x0, SLOPE_BASE[1], 0.0),
            ]
            a.extrude(pts, (width, 0, 0), "panel_light", 0.02)
        # handle rail on the rib face
        hx = sx * 1.35
        a.cyl((hx, 0.95, 0.45), (hx, 1.75, 0.45), 0.03, "gunmetal", 6)
        for y in (1.0, 1.7):
            a.cyl((hx, y, 0.42), (hx, y, 0.5), 0.04, "gunmetal", 6)

    # Ceiling slab with the strip-light housing and the glowing strips
    a.box((0, 3.3, 0.55), (3.3, 0.14, 1.2), "metal_grey", 0.03)
    a.box((0, 3.2, 0.4), (2.5, 0.07, 0.3), "gunmetal", 0.015)
    a.box((0, 3.158, 0.4), (2.3, 0.025, 0.16), "teal_glow", 0.0)
    a.box((0.55, 2.04, 0.16), (0.9, 0.035, 0.05), "amber_glow", 0.0)  # warm strip under the ledge
    a.box((-0.9, 2.04, 0.16), (0.5, 0.035, 0.05), "amber_glow", 0.0)

    # Wall screens above the console: gunmetal frame, glowing screen, dark trace bars
    for sx, sy, w, h in ((-0.72, 1.72, 0.7, 0.46), (0.05, 1.7, 0.58, 0.4), (-0.4, 1.2, 0.5, 0.34)):
        a.box((sx, sy, 0.1), (w + 0.1, h + 0.1, 0.07), "gunmetal", 0.02)
        a.box((sx, sy, 0.142), (w, h, 0.012), "teal_glow", 0.0)
        for k in range(3):
            a.box(
                (sx - w * 0.12, sy - h * 0.3 + k * h * 0.28, 0.152),
                (w * (0.6 - 0.12 * k), 0.02, 0.006),
                "gunmetal",
                0.0,
            )

    # Junction box with warm indicator lights and hanging cables
    a.box((0.85, 1.62, 0.1), (0.5, 0.5, 0.12), "gunmetal", 0.025)
    for k in range(3):
        a.box((0.72 + k * 0.13, 1.74, 0.17), (0.06, 0.06, 0.02), "amber_glow", 0.0)
    cable_pts = [
        [(0.75, 1.4, 0.15), (0.74, 1.2, 0.28), (0.7, 1.0, 0.45), (0.62, 0.82, 0.6)],
        [(0.85, 1.4, 0.15), (0.88, 1.15, 0.32), (0.9, 0.95, 0.5), (0.9, 0.8, 0.62)],
        [(0.95, 1.4, 0.15), (1.02, 1.2, 0.26), (1.1, 1.0, 0.34), (1.12, 0.82, 0.5)],
    ]
    for pts in cable_pts:
        for p, q in zip(pts, pts[1:], strict=False):
            a.cyl(p, q, 0.028, "rust_orange", 5)

    # Console: body, sloped top, controls
    body = [
        (0.0, 0.0, 0.05),
        (0.0, 0.0, 0.78),
        (0.0, 0.82, 0.78),
        (0.0, 1.14, 0.38),
        (0.0, 1.14, 0.05),
    ]
    a.extrude([(-1.05, y, z) for _, y, z in body], (2.1, 0, 0), "metal_grey", 0.03)
    a.box((0, 0.3, 0.45), (2.1, 0.12, 0.62), "gunmetal", 0.0)  # toe recess
    slope_a, slope_b = Vector((0.78, 0.82)), Vector((0.38, 1.14))  # (z, y)
    tilt = math.degrees(math.atan2(0.32, 0.4))

    def sp(u: float, x: float, lift: float = 0.0) -> tuple[float, float, float]:
        p = slope_a + (slope_b - slope_a) * u
        n = Vector((0.32, 0.4)).normalized()
        return (x, p.y + n.y * lift, p.x + n.x * lift)

    for x0, x1, mat in ((-0.98, -0.1, "panel_light"), (0.1, 0.98, "panel_light")):
        a.box(sp(0.5, (x0 + x1) / 2, 0.012), ((x1 - x0), 0.025, 0.5), mat, 0.012, rot=(tilt, 0, 0))
    for row in range(3):  # keypad
        for col in range(4):
            c = sp(0.2 + row * 0.2, -0.88 + col * 0.12, 0.03)
            a.box(c, (0.07, 0.035, 0.07), "gunmetal", 0.01, rot=(tilt, 0, 0))
    for k, mat in enumerate(("amber_glow", "teal_glow", "rust_orange", "amber_glow")):
        a.box(sp(0.8, -0.3 + k * 0.1, 0.03), (0.06, 0.04, 0.06), mat, 0.01, rot=(tilt, 0, 0))
    n = Vector((0.32, 0.4)).normalized()
    for k, gx in enumerate((0.3, 0.6, 0.9)):  # gauges: rim, glowing face
        p = Vector(sp(0.55, gx, 0.012))
        q = p + Vector((0, n.y, n.x)) * 0.03
        a.cyl(p, q, 0.1, "gunmetal", 8)
        a.cyl(
            q, q + Vector((0, n.y, n.x)) * 0.012, 0.075, "teal_glow" if k != 1 else "amber_glow", 8
        )
    for k in range(3):  # slider track and caps
        a.box(
            sp(0.2, 0.25 + k * 0.28, 0.02), (0.05, 0.015, 0.34), "gunmetal", 0.0, rot=(tilt, 0, 0)
        )
        a.box(
            sp(0.25 + k * 0.1, 0.25 + k * 0.28, 0.04),
            (0.1, 0.03, 0.05),
            "panel_light",
            0.01,
            rot=(tilt, 0, 0),
        )
    a.cyl(sp(0.9, 0.62, 0.02), sp(0.9, 0.62, 0.2), 0.022, "gunmetal", 6)  # joystick
    a.ico(sp(0.9, 0.62, 0.22), 0.05, "rust_orange")

    # Crate with strap against the front-left rib
    a.box((-1.0, 0.28, 1.2), (0.7, 0.5, 0.5), "rust_orange", 0.035)
    a.box((-1.0, 0.285, 1.2), (0.08, 0.52, 0.52), "gunmetal", 0.01)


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
