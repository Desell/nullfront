"""Hull-first silhouette study for the main ship (not exported to the game).

Builds three exterior options in Godot ship space (x right, y up, -z bow) and
renders each from outside plus a cutaway showing the four room volumes inside.
Room volumes are the real ones from data/ship/ship_layout.tres, so every hull is
sized around them, not the other way round.

    blender -b --factory-startup --python tools/blender/ship_silhouette_study.py -- OUT_DIR [A|B|C]
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

PAL = {
    "hull": "#6b6e70",
    "dark": "#3a3f44",
    "olive": "#6e6b4f",
    "amber": "#e8891c",
    "hazard": "#e0b32a",
    "glass": "#2c7f8c",
    "glow": "#ff9a2e",
    "bridge": "#4aa3c2",
    "galley": "#d6a34a",
    "engine": "#c8503c",
    "cargo": "#7fb35c",
}
HULL_MATS = ("hull", "dark", "olive")


def g(v):
    return (v[0], -v[2], v[1])


def hexrgb(h):
    h = h.lstrip("#")
    return tuple((int(h[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)


_MATS: dict = {}


def mat(name: str, alpha: float = 1.0, emit: float = 0.0):
    key = (name, alpha, emit)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(f"{name}_{alpha}_{emit}")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    col = hexrgb(PAL[name])
    if emit:
        sh = nt.nodes.new("ShaderNodeEmission")
        sh.inputs["Color"].default_value = col
        sh.inputs["Strength"].default_value = emit
    else:
        sh = nt.nodes.new("ShaderNodeBsdfPrincipled")
        sh.inputs["Base Color"].default_value = col
        sh.inputs["Roughness"].default_value = 0.7
        sh.inputs["Metallic"].default_value = 0.15
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(sh.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(sh.outputs[0], out.inputs["Surface"])
    _MATS[key] = m
    return m


def make_obj(name, bm, matname, alpha=1.0, emit=0.0):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat(matname, alpha, emit))
    return ob


class Study:
    def __init__(self, cutaway: bool):
        self.alpha = 0.16 if cutaway else 1.0

    def _a(self, matname):
        return self.alpha if matname in HULL_MATS else 1.0

    def loft(self, name, sections, matname="hull", glow=False):
        """sections: (z, half_w_top, half_w_bot, y_top, y_bot) rectangles, bow to stern."""
        bm = bmesh.new()
        rings = []
        for z, wt, wb, yt, yb in sections:
            pts = [(-wb, yb, z), (wb, yb, z), (wt, yt, z), (-wt, yt, z)]
            rings.append([bm.verts.new(g(v)) for v in pts])
        for a, b in zip(rings, rings[1:], strict=False):
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        return make_obj(name, bm, matname, self._a(matname), 1.5 if glow else 0.0)

    def box(self, name, c, s, matname="hull"):
        x, y, z = c
        sx, sy, sz = s
        ob = self.loft(
            name,
            [
                (z - sz / 2, sx / 2, sx / 2, y + sy / 2, y - sy / 2),
                (z + sz / 2, sx / 2, sx / 2, y + sy / 2, y - sy / 2),
            ],
            matname,
        )
        ob.location.x = x
        return ob

    def cyl(self, name, c, r1, r2, length, matname="hull", segs=8, glow=False, rot=0.0):
        """Faceted cylinder along z (r1 at the bow end, r2 at the stern end)."""
        x, y, z = c
        bm = bmesh.new()
        rings = []
        for zz, r in ((z - length / 2, r1), (z + length / 2, r2)):
            ring = []
            for i in range(segs):
                ang = rot + 2 * math.pi * i / segs
                ring.append(bm.verts.new(g((x + r * math.cos(ang), y + r * math.sin(ang), zz))))
            rings.append(ring)
        a, b = rings
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], b[i], b[j], a[j]))
        bm.faces.new(a[::-1])
        bm.faces.new(b)
        return make_obj(name, bm, matname, self._a(matname), 1.8 if glow else 0.0)

    def slab(self, name, pts_xz, y0, y1, matname="hull"):
        """Extrude a polygon given in (x, z) between heights y0 and y1."""
        bm = bmesh.new()
        lo = [bm.verts.new(g((x, y0, z))) for x, z in pts_xz]
        hi = [bm.verts.new(g((x, y1, z))) for x, z in pts_xz]
        n = len(pts_xz)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bm.faces.new(lo[::-1])
        bm.faces.new(hi)
        return make_obj(name, bm, matname, self._a(matname))

    def rooms(self, layout):
        for rid, (x0, x1, z0, z1, y0, y1, colour) in layout.items():
            hw = (x1 - x0) / 2
            self.loft(f"room_{rid}", [(z0, hw, hw, y1, y0), (z1, hw, hw, y1, y0)], colour)


# Room volumes from data/ship/ship_layout.tres: (x0, x1, z0, z1, y0, y1, colour)
ROOMS = {
    "bridge": (-4, 4, -29.5, -14, -1.0, 4.0, "bridge"),
    "galley": (-5, 5, -10, -2, -1.0, 2.0, "galley"),
    "engineering": (-6, 6, 2, 12, -1.0, 2.8, "engine"),
    "cargo": (-6, 6, 15, 28, -1.0, 5.0, "cargo"),
}


def bells(s, xs, z, y, r, length=4.0, segs=8):
    for i, x in enumerate(xs):
        s.cyl(f"bell{i}_{x}", (x, y, z + length / 2), r, r * 1.35, length, "dark", segs)
        s.cyl(
            f"glow{i}_{x}",
            (x, y, z + length + 0.3),
            r * 1.05,
            r * 0.7,
            0.6,
            "glow",
            segs,
            glow=True,
        )


# Option A: hauler. Cockpit head, fat low-slung body, twin engine nacelles.
def option_a(s: Study):
    s.loft(
        "body",
        [
            (-40, 0.9, 1.2, 1.4, -1.2),
            (-36, 2.2, 2.8, 2.9, -1.6),
            (-30, 3.8, 4.4, 4.6, -1.8),
            (-24, 4.6, 5.2, 5.0, -2.0),
            (-15, 4.6, 5.4, 5.0, -2.0),
            (-12, 5.4, 6.6, 3.6, -2.4),
            (0, 6.0, 7.4, 3.6, -2.6),
            (14, 6.0, 8.2, 6.4, -2.6),
            (29, 5.4, 8.2, 6.4, -2.6),
            (33, 4.6, 7.0, 5.4, -2.2),
        ],
    )
    s.loft(
        "canopy",
        [
            (-35, 0.8, 1.4, 3.4, 2.4),
            (-29, 2.0, 3.0, 5.4, 4.2),
            (-20, 2.6, 3.4, 5.6, 4.6),
            (-16, 2.8, 3.6, 4.8, 4.2),
        ],
        "glass",
        glow=True,
    )
    for sgn in (-1, 1):
        s.slab(
            f"wing{sgn}",
            [(sgn * 5, 0), (sgn * 12, 4), (sgn * 12, 18), (sgn * 5, 18)],
            0.2,
            1.2,
            "olive",
        )
        s.cyl(f"nac{sgn}", (sgn * 11.2, 1.6, 11), 2.6, 3.4, 24, "hull", 8)
        s.cyl(f"nacband{sgn}", (sgn * 11.2, 1.6, 7), 3.5, 3.5, 1.6, "hazard", 8)
        s.cyl(f"intake{sgn}", (sgn * 11.2, 1.6, -1.4), 1.2, 2.4, 2.0, "dark", 8)
        s.cyl(f"bell{sgn}", (sgn * 11.2, 1.6, 24.5), 3.4, 2.6, 2.4, "dark", 8)
        s.cyl(f"glow{sgn}", (sgn * 11.2, 1.6, 26.0), 2.4, 1.6, 0.8, "glow", 8, glow=True)
        s.slab(
            f"fin{sgn}",
            [(sgn * 11, 22), (sgn * 15.5, 26), (sgn * 15.5, 28.5), (sgn * 11, 26)],
            1.0,
            1.4,
            "olive",
        )
    s.loft(
        "hump",
        [
            (-11, 4.0, 5.0, 4.8, 3.4),
            (-2, 4.4, 5.4, 5.0, 3.4),
            (10, 4.6, 5.6, 5.4, 3.4),
            (14, 4.6, 5.6, 6.6, 6.4),
        ],
        "olive",
    )
    s.loft("ramp", [(29, 4.6, 6.2, 5.6, -2.4), (36, 4.2, 5.2, 1.6, -2.4)], "dark")
    s.box("dorsal_fin", (0, 7.6, 24), (0.6, 4.0, 8), "olive")
    bells(s, (-3.5, 3.5), 29.4, -0.2, 1.7)


# Option B: wedge gunship. Flat delta, command tower, row of rear engines.
def option_b(s: Study):
    s.slab(
        "delta",
        [
            (0, -44),
            (7, -30),
            (24, 12),
            (24, 26),
            (18, 30),
            (-18, 30),
            (-24, 26),
            (-24, 12),
            (-7, -30),
        ],
        -2.4,
        0.2,
        "hull",
    )
    s.slab(
        "deltaplate",
        [(0, -38), (5.5, -28), (20, 8), (20, 24), (-20, 24), (-20, 8), (-5.5, -28)],
        0.2,
        0.9,
        "olive",
    )
    s.loft(
        "spine",
        [
            (-42, 0.8, 1.4, 1.4, -1.2),
            (-34, 2.4, 3.4, 3.4, -1.6),
            (-29.5, 3.6, 4.6, 4.8, -1.8),
            (-14, 4.0, 5.0, 4.8, -1.8),
            (-10, 5.4, 6.2, 4.0, -1.8),
            (-2, 5.4, 6.2, 3.4, -1.8),
            (2, 6.6, 7.0, 3.6, -2.2),
            (12, 6.6, 7.0, 3.6, -2.2),
            (15, 6.6, 7.0, 6.2, -2.2),
            (29, 6.6, 7.0, 6.2, -2.2),
            (31, 6.0, 6.4, 5.6, -1.8),
        ],
    )
    s.loft(
        "tower",
        [(-26, 1.6, 2.6, 7.6, 4.6), (-18, 2.0, 3.0, 8.0, 4.6), (-13, 2.4, 3.2, 6.4, 4.6)],
        "hull",
    )
    s.loft(
        "glass",
        [(-27.4, 1.0, 2.0, 7.2, 6.0), (-26, 1.4, 2.2, 7.6, 6.0), (-24, 1.8, 2.4, 7.6, 6.2)],
        "glass",
        glow=True,
    )
    for sgn in (-1, 1):
        s.cyl(f"pod{sgn}", (sgn * 22, -1.0, 16), 1.0, 1.3, 14, "dark", 8)
        s.cyl(f"podtip{sgn}", (sgn * 22, -1.0, 8), 0.4, 1.0, 2.4, "dark", 8)
        s.slab(
            f"fin{sgn}",
            [(sgn * 8, 22), (sgn * 12, 30), (sgn * 11, 30), (sgn * 7, 26)],
            3.0,
            3.4,
            "olive",
        )
        s.box(f"vfin{sgn}", (sgn * 7, 6.5, 28.5), (0.4, 5.0, 5), "hazard")
    bells(s, (-15, -9.6, 9.6, 15), 30.2, -0.6, 2.0, segs=8)
    bells(s, (-4.2, 4.2), 31.0, 1.0, 1.6)


# Option C: pod ship. Central keel with room pods, big aft engine cluster.
def option_c(s: Study):
    r8 = math.pi / 8
    s.loft(
        "keel",
        [
            (-39, 0.7, 0.9, 1.4, -0.4),
            (-36, 1.3, 1.6, 1.8, -0.8),
            (-14, 2.0, 2.4, 1.8, -1.0),
            (30, 2.0, 2.4, 1.8, -1.0),
        ],
        "dark",
    )
    s.cyl("head", (0, 1.5, -22), 2.2, 5.4, 15.5, "hull", 8, rot=r8)
    s.cyl("headtip", (0, 1.5, -33.5), 0.9, 2.2, 6.0, "hull", 8, rot=r8)
    s.loft(
        "headglass",
        [
            (-36, 0.7, 1.4, 3.0, 2.4),
            (-30, 1.8, 3.0, 5.0, 4.2),
            (-23, 2.0, 3.2, 6.2, 5.6),
            (-18, 2.0, 3.0, 6.0, 5.6),
        ],
        "glass",
        glow=True,
    )
    s.cyl("headring", (0, 1.5, -17), 5.8, 5.8, 1.4, "hazard", 8, rot=r8)
    s.cyl("crew", (0, 0.5, -6), 6.2, 6.2, 9.5, "olive", 8, rot=r8)
    s.cyl("crewband", (0, 0.5, -1.0), 6.6, 6.6, 1.2, "hazard", 8, rot=r8)
    s.cyl("eng", (0, 0.9, 7), 7.2, 7.2, 12.5, "hull", 8, rot=r8)
    s.cyl("engcap", (0, 0.9, 14.2), 7.2, 5.4, 2.0, "dark", 8, rot=r8)
    for sgn in (-1, 1):
        s.slab(
            f"rad{sgn}",
            [(sgn * 7, 2), (sgn * 15, 6), (sgn * 15, 12), (sgn * 7, 12)],
            0.6,
            1.0,
            "amber",
        )
        s.slab(
            f"radmast{sgn}",
            [(sgn * 15, 5), (sgn * 16, 5), (sgn * 16, 13), (sgn * 15, 13)],
            -1.6,
            3.6,
            "dark",
        )
    s.cyl("cargo", (0, 2.0, 21.5), 7.6, 7.6, 13.5, "hull", 8, rot=r8)
    s.cyl("cargoband", (0, 2.0, 15.4), 7.9, 7.9, 1.2, "hazard", 8, rot=r8)
    s.loft("ramp", [(28, 3.0, 5.6, 5.6, -3.6), (32, 2.8, 4.6, 1.4, -3.6)], "dark")
    s.cyl("enghub", (0, 0.2, 34), 3.4, 3.4, 4.0, "dark", 8)
    for i, (x, y) in enumerate(((0, 2.4), (-3.4, -1.6), (3.4, -1.6))):
        s.cyl(f"mot{i}", (x, y, 38), 2.0, 2.6, 5.0, "hull", 8)
        s.cyl(f"bell{i}", (x, y, 41.8), 2.8, 3.4, 2.6, "dark", 8)
        s.cyl(f"glow{i}", (x, y, 43.4), 2.4, 1.6, 0.8, "glow", 8, glow=True)
    s.loft("mast", [(-12, 0.15, 0.15, 12.0, 6.4), (-11.7, 0.15, 0.15, 12.0, 6.4)], "dark")


OPTIONS = {"A": option_a, "B": option_b, "C": option_c}


def setup_scene(res=(1600, 900)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.012, 0.02, 0.045, 1)
    bg.inputs["Strength"].default_value = 1.0
    sc.world = w
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for name, rot, energy, col in (
        ("key", (math.radians(50), 0, math.radians(35)), 4.0, (1.0, 0.93, 0.82)),
        ("fill", (math.radians(70), 0, math.radians(-120)), 1.3, (0.55, 0.7, 1.0)),
        ("rim", (math.radians(110), 0, math.radians(160)), 2.4, (0.8, 0.5, 0.95)),
    ):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.color = col
        ob = bpy.data.objects.new(name, ld)
        ob.rotation_euler = rot
        sc.collection.objects.link(ob)
    return sc, cam


def aim(cam, loc_godot, target_godot=(0, 0, -2), lens=35):
    cam.location = g(loc_godot)
    cam.data.lens = lens
    d = Vector(g(target_godot)) - Vector(g(loc_godot))
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    which = argv[1:] or list(OPTIONS)
    for key in which:
        for view in ("ext", "side", "top", "cut"):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            _MATS.clear()
            sc, cam = setup_scene()
            s = Study(cutaway=(view == "cut"))
            OPTIONS[key](s)
            if view == "cut":
                s.rooms(ROOMS)
                aim(cam, (-58, 38, -56), (0, 0, 0), 36)
            elif view == "ext":
                aim(cam, (-58, 24, -62), (0, 0, 0), 36)
            elif view == "side":
                aim(cam, (-98, 5, 0), (0, 1, 0), 36)
            else:
                aim(cam, (0, 100, 0.1), (0, 0, 0), 36)
            sc.render.filepath = str(out / f"option_{key}_{view}.png")
            bpy.ops.render.render(write_still=True)
            print("rendered", sc.render.filepath)


main()
