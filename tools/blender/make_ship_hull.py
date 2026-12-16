"""Builds the ship's outer hull (docs/art/06-ship-in-flight.png) and exports it.

Hard-surface faceted low poly, palette materials only. Root `ship_hull` has the
ship's origin as its origin, in ship space (Godot: -Z bow, +Z stern, Y up), so
it drops into the ship scene unscaled. Two child meshes, looked up by name in
systems/ship/ship_hull.gd:

  Hull  -> every opaque part (body, bridge, nacelles, fins, engine bells, plates)
  Glow  -> lit parts (bridge glass, engine glow, nav and floodlight lenses)

Coordinates below are written in Godot ship space (x, y, z); `g()` turns them
into Blender's Z-up frame, and the glTF exporter turns them back.

Saves art/blender/ship/ship_hull.blend (LFS) and exports assets/models/ship/ship_hull.glb.

    blender -b --factory-startup --python tools/blender/make_ship_hull.py
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import bpy  # must come before bmesh
import bmesh  # noqa: I001

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nullfront_export  # noqa: E402

LAYOUT = Path(__file__).resolve().parents[2] / "data" / "ship" / "ship_layout.tres"
BLEND = nullfront_export.BLENDER_SOURCE_ROOT / "ship" / "ship_hull.blend"

SECTIONS = [
    [-27.3, 4.6, -0.3, 4.3, 0.6],
    [-21.5, 4.6, -0.7, 4.7, 0.6],
    [-13.0, 4.6, -0.8, 4.6, 0.6],
    [-12.9, 6.9, -0.8, 4.6, 1.5],
    [3.0, 6.9, -0.8, 4.9, 1.5],
    [3.1, 6.6, -0.8, 5.2, 1.5],
    [14.0, 6.6, -0.8, 5.2, 1.5],
    [14.1, 6.9, -0.8, 7.2, 1.5],
    [29.0, 6.9, -0.8, 7.2, 1.5],
    [34.0, 5.2, 0.0, 6.2, 1.5],
]
NX, NY, NR, NZ0, NZ1 = 11.6, 2.6, 3.3, 2.0, 38.0


def g(v):
    """Godot ship space (x, y, z) -> Blender (x, -z, y)."""
    return (v[0], -v[2], v[1])


class Part:
    def __init__(self, name: str, mats: dict):
        self.name, self.mats, self.slots = name, mats, []
        self.bm = bmesh.new()

    def slot(self, entry: str) -> int:
        if entry not in self.slots:
            self.slots.append(entry)
        return self.slots.index(entry)

    def solid(self, rings, entry: str) -> None:
        """Closed solid lofted through equal-length rings (Godot coords)."""
        n = len(rings[0])
        vs = [[self.bm.verts.new(g(p)) for p in ring] for ring in rings]
        faces = []
        for i in range(len(vs) - 1):
            for j in range(n):
                k = (j + 1) % n
                faces.append(self.bm.faces.new((vs[i][j], vs[i][k], vs[i + 1][k], vs[i + 1][j])))
        for idx in (0, len(vs) - 1):
            faces.append(self.bm.faces.new(vs[idx]))
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        for f in faces:
            f.material_index = self.slot(entry)

    def box(self, c, s, entry: str) -> None:
        x, y, z = c
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        r = lambda zz: [  # noqa: E731
            (x - hx, y - hy, zz),
            (x + hx, y - hy, zz),
            (x + hx, y + hy, zz),
            (x - hx, y + hy, zz),
        ]
        self.solid([r(z - hz), r(z + hz)], entry)

    def hazard(self, c, s, axis: str, count: int) -> None:
        i = 0 if axis == "x" else 2
        step = s[i] / count
        for n in range(count):
            cc, ss = list(c), list(s)
            cc[i] = c[i] - s[i] / 2 + step * (n + 0.5)
            ss[i] = step
            self.box(cc, ss, "hazard_yellow" if n % 2 == 0 else "hazard_black")

    def plate_x(self, x, t, outline, entry):
        self.solid([[(x, y, z) for z, y in outline], [(x + t, y, z) for z, y in outline]], entry)

    def plate_y(self, y, t, outline, entry):
        self.solid(
            [[(px, y, z) for px, z in outline], [(px, y + t, z) for px, z in outline]], entry
        )

    def build(self, parent):
        mesh = bpy.data.meshes.new(self.name)
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        for f in self.bm.faces:
            f.smooth = False
        self.bm.to_mesh(mesh)
        self.bm.free()
        for e in self.slots:
            mesh.materials.append(self.mats[e])
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = parent
        return obj


def ring(z, hw, y0, y1, ch):
    if ch < 0.01:
        return [(-hw, y1, z), (hw, y1, z), (hw, y0, z), (-hw, y0, z)]
    return [
        (-(hw - ch), y1, z), (hw - ch, y1, z), (hw, y1 - ch, z), (hw, y0 + ch, z),
        (hw - ch, y0, z), (-(hw - ch), y0, z), (-hw, y0 + ch, z), (-hw, y1 - ch, z),
    ]  # fmt: skip


def rings(sections):
    return [ring(*s) for s in sections]


def rnd(z, cx, cy, r):
    return [
        (
            cx + math.cos(math.tau * (i + 0.5) / 8) * r,
            cy + math.sin(math.tau * (i + 0.5) / 8) * r,
            z,
        )
        for i in range(8)
    ]


def model_hull(p: Part) -> None:
    p.solid(rings(SECTIONS), "metal_grey")
    p.box((0, -1.1, 0), (4.0, 0.7, 54.0), "gunmetal")
    p.box((0, 5.5, -2.0), (3.2, 0.5, 14.0), "olive_khaki")
    p.box((0, 7.5, 21.0), (5.6, 0.5, 14.0), "olive_khaki")
    for z in (-13.0, 3.05, 14.05, 24.0):
        top = 4.6 if z < 3.0 else (5.2 if z < 14.0 else 7.2)
        half = 6.4 if z < -13.0 else 6.9
        p.box((0, (top - 0.8) / 2, z), (half * 2 + 0.2, top + 0.9, 0.5), "gunmetal")
    for sx in (-1, 1):
        p.hazard((sx * 4.65, 0.0, -17.0), (0.2, 0.7, 6.0), "z", 8)
        p.box((sx * 8.1, 0.6, 9.0), (3.6, 2.4, 3.2), "gunmetal")
        p.box((sx * 8.1, 1.9, 9.0), (3.0, 0.3, 2.6), "hazard_yellow")
    # Canopy: raised bridge block with a sloped glazed front.
    p.solid(
        rings(
            [
                [-27.3, 3.6, 4.0, 5.9, 0.3],
                [-18.0, 4.2, 4.5, 6.3, 0.3],
                [-13.0, 4.4, 4.5, 5.6, 0.8],
            ]
        ),
        "gunmetal",
    )
    # Nacelles, pylons, hazard rings and plates.
    for sx in (-1, 1):
        cx = sx * NX
        p.box((sx * 8.7, NY, 14.0), (4.4, 1.2, 14.0), "gunmetal")
        p.box((sx * 8.4, NY + 1.6, 8.0), (3.8, 0.5, 6.0), "metal_grey")
        p.solid(
            [
                rnd(NZ0 - 4.0, cx, NY, NR * 0.45), rnd(NZ0, cx, NY, NR * 0.95),
                rnd(NZ0 + 2.0, cx, NY, NR), rnd(NZ1 - 7.0, cx, NY, NR),
                rnd(NZ1 - 6.9, cx, NY, NR * 1.12), rnd(NZ1 - 2.0, cx, NY, NR * 1.12),
                rnd(NZ1, cx, NY, NR * 0.85),
            ],
            "metal_grey",
        )  # fmt: skip
        p.solid([rnd(NZ0 - 5.0, cx, NY, NR * 0.25), rnd(NZ0 - 4.0, cx, NY, NR * 0.5)], "gunmetal")
        for z in (12.0, 22.0):
            p.hazard((cx, NY + NR * 0.98, z), (1.6, 0.2, 2.2), "z", 4)
        for z in (9.0, 17.0, 25.0):
            p.box((cx, NY + NR + 0.1, z), (1.8, 0.3, 4.0), "olive_khaki")
            p.box((cx + sx * (NR + 0.1), NY, z), (0.3, 1.2, 4.0), "amber")
        # Fins: swept nacelle fin, outboard stub wing, twin dorsal tail fins.
        top = NY + NR
        p.plate_x(
            cx - 0.2,
            0.4,
            [(16.0, top - 0.2), (38.0, top - 0.2), (43.0, top + 8.0), (31.0, top + 8.0)],
            "olive_khaki",
        )
        p.plate_y(
            NY - 0.2,
            0.4,
            [
                (cx + sx * 2.5, NZ0 + 8),
                (cx + sx * 2.5, NZ0 + 26),
                (cx + sx * 11.0, NZ0 + 30),
                (cx + sx * 11.0, NZ0 + 18),
            ],
            "gunmetal",
        )
        p.plate_x(
            sx * 3.0 - 0.2,
            0.4,
            [(17.0, 7.2), (32.0, 7.2), (36.0, 13.5), (27.0, 13.5)],
            "metal_grey",
        )
        # Nacelle nozzle, landing skids, floodlight housings.
        p.solid([rnd(NZ1 - 0.5, cx, NY, NR * 0.9), rnd(NZ1 + 1.6, cx, NY, NR * 1.25)], "gunmetal")
        for z in (22.0, -10.0):
            p.box((sx * 4.0, -1.6, z), (0.6, 1.0, 5.0), "gunmetal")
            p.box((sx * 4.0, -2.2, z), (1.4, 0.3, 7.0), "hazard_black")
        p.box((sx * 4.9, 1.2, -25.0), (0.7, 0.7, 1.0), "gunmetal")
    # Three stern engine bells.
    for x in (-4.4, 0.0, 4.4):
        p.solid(
            [rnd(33.5, x, 3.0, 1.7), rnd(35.0, x, 3.0, 1.9), rnd(36.5, x, 3.0, 2.3)], "gunmetal"
        )
    # Greebles: mast, spine vents, cargo plates, stern hazard strip.
    p.box((0, 6.9, -22.0), (0.2, 1.4, 0.2), "gunmetal")
    p.box((0, 7.7, -22.0), (1.4, 0.3, 1.0), "metal_grey")
    p.box((2.4, 6.8, -16.0), (0.15, 1.6, 0.15), "gunmetal")
    p.box((-2.4, 6.5, -16.0), (0.15, 1.0, 0.15), "gunmetal")
    for i in range(6):
        z = -10.0 + i * 4.0
        p.box((-2.2, 5.1, z), (1.8, 0.25, 2.4), "gunmetal")
        p.box((2.2, 5.1, z), (1.8, 0.25, 2.4), "olive_khaki")
    for i in range(4):
        z = 16.0 + i * 3.4
        p.box((-3.8, 7.35, z), (1.8, 0.3, 2.6), "gunmetal")
        p.box((3.8, 7.35, z), (1.8, 0.3, 2.6), "gunmetal")
    p.hazard((0, 1.0, 34.3), (6.0, 0.7, 0.3), "x", 10)
    model_details(p)


def model_details(p: Part) -> None:
    """Panel breakup: flank plates, deck armour, ribs, vents, intake rings."""
    mats = ("olive_khaki", "gunmetal", "metal_grey")
    for sx in (-1, 1):
        # Raised flank armour plates staggered along the hull.
        for i, z in enumerate(range(-10, 30, 5)):
            top = 4.4 if z < -13 else (4.8 if z < 14 else 6.8)
            p.box((sx * 6.95, top - 1.3 - (i % 2) * 0.9, z + 0.5), (0.35, 1.5, 3.6), mats[i % 3])
            p.box((sx * 6.95, 0.0 + (i % 2) * 0.5, z + 2.0), (0.3, 0.5, 1.4), "gunmetal")
        # Nacelle ribs, intake vents and hazard collars.
        cx = sx * NX
        for z in (6.0, 14.0, 20.0, 30.0, 34.0):
            p.solid([rnd(z, cx, NY, NR * 1.08), rnd(z + 0.8, cx, NY, NR * 1.08)], "gunmetal")
        for z in (-0.5, 2.0):
            p.solid(
                [rnd(z, cx, NY, NR * 1.0), rnd(z + 1.0, cx, NY, NR * 1.06)],
                "hazard_yellow" if z < 0 else "hazard_black",
            )
        for a in range(3):
            p.box(
                (cx + sx * (NR + 0.05), NY - 1.0 + a * 1.0, 28.0), (0.3, 0.5, 4.0), "hazard_black"
            )
    # Bow and cockpit deck armour, dorsal ridge, vents.
    for i in range(7):
        p.box((-5.0, 5.0, -10.0 + i * 3.6), (1.0, 0.4, 2.4), "olive_khaki")
        p.box((5.0, 5.0, -10.0 + i * 3.6), (1.0, 0.4, 2.4), "gunmetal")
    for i in range(5):
        p.box((-5.5, 7.4, 15.0 + i * 3.2), (1.2, 0.35, 2.4), "olive_khaki")
        p.box((5.5, 7.4, 15.0 + i * 3.2), (1.2, 0.35, 2.4), "olive_khaki")
    p.box((0, 7.9, 24.0), (2.6, 0.6, 8.0), "gunmetal")
    # Stern: bell surrounds and a hazard sill.
    p.box((0, 1.3, 33.8), (12.5, 0.5, 0.6), "gunmetal")
    p.box((0, 5.0, 33.8), (12.5, 0.5, 0.6), "gunmetal")


def model_glow(p: Part) -> None:
    p.solid(
        rings(
            [
                [-27.25, 3.75, 4.1, 6.1, 0.3],
                [-21.0, 4.3, 4.6, 6.45, 0.3],
            ]
        ),
        "teal_glow",
    )
    for x in (-4.4, 0.0, 4.4):
        p.solid([rnd(36.5, x, 3.0, 2.0), rnd(36.7, x, 3.0, 1.8)], "amber_glow")
    for sx in (-1, 1):
        cx = sx * NX
        p.solid([rnd(NZ1 + 1.6, cx, NY, NR), rnd(NZ1 + 1.9, cx, NY, NR * 0.9)], "amber_glow")
        p.box((sx * 4.9, 1.2, -25.6), (0.5, 0.5, 0.15), "amber_glow")
        p.box(
            (sx * (NX + 7.1), NY - 0.4, NZ0 + 10.5),
            (0.3, 0.3, 0.3),
            "amber_glow" if sx < 0 else "teal_glow",
        )
        p.box((sx * (NX + NR + 0.3), NY, 36.0), (0.1, 0.5, 3.0), "teal_glow")
        p.box((sx * 3.2, 6.4, -22.0), (0.6, 0.2, 2.0), "teal_glow")


SIDE_ALONG_X = (0, 1)  # NORTH/SOUTH walls run along x; WEST/EAST along z
CUT_OUT = 7.6  # window wells reach out past the flank armour


def load_layout(path: Path = LAYOUT) -> list[dict]:
    """Spaces and their windows from data/ship/ship_layout.tres (the one source)."""
    text = path.read_text()
    subs = {}
    for m in re.finditer(
        r'\[sub_resource type="Resource" id="(\w+)"\]\n(.*?)(?=\n\[|\Z)', text, re.S
    ):
        props = dict(re.findall(r"^(\w+) = (.+)$", m.group(2), re.M))
        subs[m.group(1)] = props
    layout = re.search(r"^spaces = .*$", text, re.M).group(0)
    spaces = []
    for sid in re.findall(r'SubResource\("(Space_\w+)"\)', layout):
        pr = subs[sid]
        x, z, w, d = (
            float(v) for v in re.search(r"Rect2\((.*?)\)", pr["rect"]).group(1).split(",")
        )
        wins = []
        for wid in re.findall(r'SubResource\("(Window_\d+)"\)', pr["windows"]):
            wp = subs[wid]
            wins.append({k: float(wp[k]) for k in ("side", "center", "width", "sill", "height")})
        spaces.append({"id": pr["id"], "x0": x, "z0": z, "x1": x + w, "z1": z + d,
                       "height": float(pr["height"]), "windows": wins})  # fmt: skip
    return spaces


def window_wells(spaces: list[dict], t: float = 0.2) -> list[dict]:
    """One well per window, Godot ship space: a box from the room's outer wall
    face out through the hull skin. `lo`/`hi` are x,y,z bounds."""
    wells = []
    for sp in spaces:
        for win in sp["windows"]:
            side, c, hw = int(win["side"]), win["center"], (win["width"] + 0.28) / 2
            y0, y1 = win["sill"] - 0.14, win["sill"] + win["height"] + 0.14
            wall = [sp["z0"] - t, sp["z1"] + t, sp["x0"] - t, sp["x1"] + t][side]
            out = -1 if side in (0, 2) else 1
            far = wall + out * (6.0 if side < 2 else CUT_OUT - abs(wall))
            near = wall - out * 0.05  # a hair inside the wall so the cap is clean
            a0, a1 = sorted((near, far))
            if side in SIDE_ALONG_X:
                lo, hi = (c - hw, y0, a0), (c + hw, y1, a1)
            else:
                lo, hi = (a0, y0, c - hw), (a1, y1, c + hw)
            wells.append(
                {"lo": lo, "hi": hi, "axis": 2 if side in SIDE_ALONG_X else 0, "cap": near}
            )
    return wells


def _godot(v):
    return (v.co.x, v.co.z, -v.co.y)


def _islands(bm):
    """Connected groups of faces (each part is a separate closed shell)."""
    seen, groups = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, group = [f], []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            group.append(cur)
            for e in cur.edges:
                for nb in e.link_faces:
                    if nb.index not in seen:
                        seen.add(nb.index)
                        stack.append(nb)
        groups.append(group)
    return groups


def _hits(group, wells, margin=0.01) -> bool:
    pts = [_godot(v) for f in group for v in f.verts]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return any(
        all(lo[i] < w["hi"][i] + margin and hi[i] > w["lo"][i] - margin for i in range(3))
        for w in wells
    )


def cut(obj, wells: list[dict]) -> None:
    """Boolean-subtract the wells from the shells they touch (the rest of the
    part is left alone, so the triangle count stays low), then open each
    well's inner end (delete the cap face) so the window looks into the room.
    Backfaces are culled, so the hull's hollow inside never shows."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.index_update()
    hit = [f for g in _islands(bm) if _hits(g, wells) for f in g]
    if not hit:
        bm.free()
        return
    # Move the shells that get cut into their own mesh.
    part = bmesh.new()
    vmap = {}
    for f in hit:
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = part.verts.new(v.co)
        nf = part.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = f.material_index
    bmesh.ops.delete(bm, geom=hit, context="FACES")
    pmesh = bpy.data.meshes.new("_part")
    part.to_mesh(pmesh)
    part.free()
    for m in obj.data.materials:
        pmesh.materials.append(m)
    pobj = bpy.data.objects.new("_part", pmesh)
    bpy.context.scene.collection.objects.link(pobj)

    cbm = bmesh.new()
    for w in wells:
        bmesh.ops.create_cube(cbm, size=1.0)
        for v in cbm.verts[-8:]:
            lo, hi = w["lo"], w["hi"]
            gx = lo[0] if v.co.x < 0 else hi[0]
            gy = lo[1] if v.co.y < 0 else hi[1]
            gz = lo[2] if v.co.z < 0 else hi[2]
            v.co = (gx, -gz, gy)
    cmesh = bpy.data.meshes.new("_cutter")
    cbm.to_mesh(cmesh)
    cbm.free()
    cutter = bpy.data.objects.new("_cutter", cmesh)
    bpy.context.scene.collection.objects.link(cutter)
    mod = pobj.modifiers.new("cut", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
    bpy.context.view_layer.objects.active = pobj
    pobj.select_set(True)
    bpy.ops.object.modifier_apply(modifier="cut")
    bpy.data.objects.remove(cutter)

    pb = bmesh.new()
    pb.from_mesh(pobj.data)
    eps = 1e-3
    caps = []
    for f in pb.faces:
        pts = [_godot(v) for v in f.verts]
        for w in wells:
            ax, lo, hi = w["axis"], w["lo"], w["hi"]
            if all(abs(pt[ax] - w["cap"]) < eps for pt in pts) and all(
                all(lo[i] - eps <= pt[i] <= hi[i] + eps for i in range(3)) for pt in pts
            ):
                caps.append(f)
                break
    bmesh.ops.delete(pb, geom=caps, context="FACES")
    pb.to_mesh(pobj.data)
    pb.free()
    bpy.data.objects.remove(pobj)
    bm.from_mesh(pmesh)  # appends the cut shells back
    bm.to_mesh(obj.data)
    bm.free()


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = nullfront_export.ensure_palette_materials()
    root = bpy.data.objects.new("ship_hull", None)
    bpy.context.scene.collection.objects.link(root)
    for name, fn in (("Hull", model_hull), ("Glow", model_glow)):
        part = Part(name, mats)
        fn(part)
        cut(part.build(root), window_wells(load_layout()))
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    nullfront_export.export_scene(nullfront_export.default_out_dir(BLEND))


if __name__ == "__main__":
    main()
