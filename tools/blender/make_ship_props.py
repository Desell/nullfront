"""Builds the M1 ship interior props kit and exports one .glb per prop.

Hard-surface, faceted low poly (GDD Appendix A): chunky chamfered boxes and
low-sided cylinders, palette materials only, no subdivision. Moving parts are
child objects with their pivot at the object origin, so Godot can turn them:

  prop_breaker        -> breaker_handle   (rotates about X)
  prop_drive_lever    -> lever_handle     (rotates about X)
  prop_valve          -> valve_handwheel      (spins about the wall normal)
  prop_push_button    -> button_cap       (presses in)
  prop_cage_lamp      -> lamp_bulb        (hidden when the circuit is off)

Conventions: metres, Z-up, the front of every prop faces -Y in Blender, which
is +Z in Godot. Child names must not end in a Godot import hint such as
"_wheel", "_col" or "_rigid" (a "valve_wheel" imports as a VehicleWheel3D).
Floor props have their origin at the base centre; wall props
have it at the centre of the back face, at the bottom.

Saves art/blender/props/prop_ship_interior_kit.blend (committed, through LFS)
and exports assets/models/props/<prop>.glb.

    python tools/blender/make_ship_props.py            # bpy module
    blender -b --factory-startup --python tools/blender/make_ship_props.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy  # must come before bmesh when using the bpy module
import bmesh  # noqa: I001
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nullfront_export  # noqa: E402

KIT_BLEND = nullfront_export.BLENDER_SOURCE_ROOT / "props" / "prop_ship_interior_kit.blend"
BEVEL = 0.015


class Part:
    """Accumulates primitives into one bmesh with palette material slots."""

    def __init__(self, name: str, materials: dict[str, bpy.types.Material]):
        self.name = name
        self.materials = materials
        self.slots: list[str] = []
        self.bm = bmesh.new()

    def _slot(self, entry: str) -> int:
        if entry not in self.slots:
            self.slots.append(entry)
        return self.slots.index(entry)

    def box(
        self, center, size, entry: str, bevel: float = BEVEL, chamfer: str | None = None
    ) -> None:
        """Axis-aligned box with single-segment chamfers."""
        result = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = result["verts"]
        bmesh.ops.scale(self.bm, vec=Vector(size), verts=verts)
        bmesh.ops.translate(self.bm, vec=Vector(center), verts=verts)
        faces = {f for v in verts for f in v.link_faces}
        for face in faces:
            face.material_index = self._slot(entry)
        if bevel > 0.0:
            edges = list({e for v in verts for e in v.link_edges})
            out = bmesh.ops.bevel(
                self.bm,
                geom=edges,
                offset=min(bevel, min(size) * 0.3),
                offset_type="OFFSET",
                segments=1,
                profile=0.5,
                affect="EDGES",
            )
            for face in out["faces"]:
                face.material_index = self._slot(chamfer or entry)

    def cylinder(
        self,
        center,
        radius: float,
        depth: float,
        entry: str,
        sides: int = 8,
        axis: str = "Z",
        radius_top: float | None = None,
    ) -> None:
        """Low-sided cylinder (or cone) along an axis."""
        rot = {
            "Z": Matrix.Identity(4),
            "X": Matrix.Rotation(math.pi / 2, 4, "Y"),
            "Y": Matrix.Rotation(math.pi / 2, 4, "X"),
        }[axis]
        matrix = Matrix.Translation(Vector(center)) @ rot @ Matrix.Rotation(math.pi / sides, 4, "Z")
        result = bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=sides,
            radius1=radius,
            radius2=radius if radius_top is None else radius_top,
            depth=depth,
            matrix=matrix,
        )
        for face in {f for v in result["verts"] for f in v.link_faces}:
            face.material_index = self._slot(entry)

    def stripes(self, center, size, count: int, axis: int = 2) -> None:
        """Yellow/black hazard band made of alternating boxes along an axis."""
        step = size[axis] / count
        for i in range(count):
            c = list(center)
            c[axis] = center[axis] - size[axis] / 2 + step * (i + 0.5)
            s = list(size)
            s[axis] = step
            self.box(c, s, "hazard_yellow" if i % 2 == 0 else "hazard_black", bevel=0.0)

    def build(self, parent: bpy.types.Object | None = None, location=(0, 0, 0)) -> bpy.types.Object:
        mesh = bpy.data.meshes.new(self.name)
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        for face in self.bm.faces:
            face.smooth = False
        self.bm.to_mesh(mesh)
        self.bm.free()
        for entry in self.slots:
            mesh.materials.append(self.materials[entry])
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = location
        if parent is not None:
            obj.parent = parent
        return obj


# --- Props ---------------------------------------------------------------------
# Front faces -Y. Wall props: back face on y = 0, so they extend to -Y.


def breaker(m) -> None:
    body = Part("prop_breaker", m)
    body.box((0, -0.08, 0.3), (0.32, 0.16, 0.6), "gunmetal", chamfer="metal_grey")
    body.box((0, -0.165, 0.52), (0.2, 0.02, 0.08), "metal_grey")  # label plate
    body.box((0, -0.17, 0.08), (0.24, 0.02, 0.06), "amber_glow", bevel=0.0)  # status lamp
    body.stripes((0, -0.163, 0.17), (0.3, 0.01, 0.05), 6, axis=0)
    root = body.build()
    handle = Part("breaker_handle", m)
    # Pivot at the hinge; the handle points up (on). Godot rotates it down for off.
    handle.box((0, -0.04, 0.0), (0.06, 0.08, 0.06), "gunmetal")
    handle.box((0, -0.07, 0.14), (0.05, 0.05, 0.26), "metal_grey", chamfer="gunmetal")
    handle.box((0, -0.08, 0.28), (0.14, 0.07, 0.06), "amber")
    handle.build(parent=root, location=(0, -0.16, 0.3))


def drive_lever(m) -> None:
    base = Part("prop_drive_lever", m)
    base.box((0, 0, 0.45), (0.5, 0.5, 0.9), "gunmetal", chamfer="metal_grey")
    base.box((0, 0, 0.93), (0.36, 0.5, 0.06), "metal_grey")
    base.box((0, 0, 0.965), (0.08, 0.42, 0.02), "hazard_black", bevel=0.0)  # slot
    base.stripes((0, -0.252, 0.82), (0.48, 0.01, 0.08), 8, axis=0)
    base.box((0.16, -0.18, 0.975), (0.06, 0.06, 0.03), "screen_green", bevel=0.0)
    root = base.build()
    handle = Part("lever_handle", m)
    handle.cylinder((0, 0, 0.0), 0.06, 0.16, "gunmetal", sides=6, axis="X")
    handle.box((0, 0, 0.3), (0.05, 0.05, 0.6), "metal_grey", chamfer="gunmetal")
    handle.cylinder((0, 0, 0.62), 0.07, 0.14, "amber", sides=6)
    handle.build(parent=root, location=(0, 0, 0.97))


def valve(m) -> None:
    body = Part("prop_valve", m)
    body.cylinder((0, -0.12, 0.6), 0.09, 0.24, "gunmetal", sides=8, axis="Y")
    body.box((0, -0.12, 0.6), (0.28, 0.16, 0.28), "metal_grey", chamfer="gunmetal")
    body.cylinder((0, -0.12, 0.25), 0.07, 0.5, "amber", sides=6)  # pipe down
    body.cylinder((0, -0.12, 0.95), 0.07, 0.5, "amber", sides=6)  # pipe up
    root = body.build()
    sides = 8
    r = 0.22
    wheel = Part("valve_handwheel", m)
    for i in range(sides):
        a = 2 * math.pi * i / sides
        res = bmesh.ops.create_cube(wheel.bm, size=1.0)
        verts = res["verts"]
        bmesh.ops.scale(
            wheel.bm,
            vec=Vector((2 * r * math.tan(math.pi / sides) + 0.02, 0.05, 0.05)),
            verts=verts,
        )
        bmesh.ops.rotate(
            wheel.bm,
            cent=Vector((0, 0, 0)),
            matrix=Matrix.Rotation(-a + math.pi / 2, 3, "Y"),
            verts=verts,
        )
        bmesh.ops.translate(
            wheel.bm, vec=Vector((math.cos(a) * r, 0, math.sin(a) * r)), verts=verts
        )
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = wheel._slot("alert_red")
    for i in range(4):  # spokes
        a = math.pi * i / 4
        res = bmesh.ops.create_cube(wheel.bm, size=1.0)
        verts = res["verts"]
        bmesh.ops.scale(wheel.bm, vec=Vector((2 * r, 0.03, 0.035)), verts=verts)
        bmesh.ops.rotate(
            wheel.bm, cent=Vector((0, 0, 0)), matrix=Matrix.Rotation(a, 3, "Y"), verts=verts
        )
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = wheel._slot("gunmetal")
    wheel.cylinder((0, -0.02, 0), 0.05, 0.08, "gunmetal", sides=6, axis="Y")
    wheel.build(parent=root, location=(0, -0.26, 0.6))


def push_button(m) -> None:
    box = Part("prop_push_button", m)
    box.box((0, -0.06, 0.2), (0.3, 0.12, 0.4), "gunmetal", chamfer="metal_grey")
    box.stripes((0, -0.122, 0.36), (0.26, 0.01, 0.05), 6, axis=0)
    box.box((0, -0.125, 0.06), (0.16, 0.01, 0.04), "screen_green", bevel=0.0)
    root = box.build()
    cap = Part("button_cap", m)
    cap.cylinder((0, -0.025, 0), 0.07, 0.05, "amber_glow", sides=8, axis="Y")
    cap.build(parent=root, location=(0, -0.12, 0.2))


def hatch_door(m) -> None:
    w, h, d = 1.8, 2.5, 0.1
    door = Part("prop_hatch_door", m)
    door.box((0, 0, h / 2), (w, d, h), "metal_grey", bevel=0.03, chamfer="gunmetal")
    for side in (-1, 1):  # raised panels on both faces
        door.box((0, side * 0.06, 1.55), (1.3, 0.03, 1.1), "olive_khaki", chamfer="gunmetal")
        door.box((0, side * 0.06, 0.62), (1.3, 0.03, 0.5), "gunmetal")
        door.stripes((0, side * 0.055, 0.15), (w - 0.04, 0.02, 0.2), 9, axis=0)
        door.box((0.7, side * 0.08, 1.1), (0.08, 0.05, 0.3), "amber")  # handle
        door.box((0, side * 0.075, 1.55), (0.5, 0.02, 0.3), "gunmetal", bevel=0.0)  # viewslot frame
    door.build()


def console_bank(m) -> None:
    """Generic workstation (screens + switch bank). The real helm console
    with its levers comes from the MVP kit (prop_helm_console)."""
    c = Part("prop_console_bank", m)
    c.box((0, 0, 0.42), (1.6, 0.7, 0.84), "gunmetal", chamfer="metal_grey")
    c.box((0, -0.36, 0.12), (1.5, 0.04, 0.24), "hazard_black", bevel=0.0)  # toe kick
    # slanted desk: a box rotated about X
    res = bmesh.ops.create_cube(c.bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(c.bm, vec=Vector((1.6, 0.6, 0.1)), verts=verts)
    bmesh.ops.rotate(
        c.bm, cent=Vector((0, 0, 0)), matrix=Matrix.Rotation(math.radians(-18), 3, "X"), verts=verts
    )
    bmesh.ops.translate(c.bm, vec=Vector((0, -0.05, 0.9)), verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = c._slot("metal_grey")
    # screens on the back riser
    c.box((0, 0.28, 1.2), (1.5, 0.14, 0.6), "gunmetal", chamfer="metal_grey")
    for x in (-0.48, 0.0, 0.48):
        c.box((x, 0.2, 1.22), (0.4, 0.02, 0.4), "screen_green", bevel=0.0)
    c.box((0.0, 0.2, 1.47), (1.4, 0.02, 0.04), "alert_red", bevel=0.0)
    for i in range(6):  # switch bank
        c.box(
            (-0.65 + i * 0.1, -0.15, 0.97),
            (0.04, 0.04, 0.06),
            "amber" if i % 2 else "metal_grey",
            bevel=0.0,
        )
    c.build()


def reactor_core(m) -> None:
    r = Part("prop_reactor_core", m)
    r.cylinder((0, 0, 0.2), 1.1, 0.4, "gunmetal", sides=8)
    r.cylinder((0, 0, 0.65), 0.85, 0.5, "metal_grey", sides=8)
    r.cylinder((0, 0, 1.55), 0.55, 1.3, "teal_glow", sides=8)
    for z in (1.0, 2.1):
        r.cylinder((0, 0, z), 0.72, 0.16, "hazard_yellow", sides=8)
    r.cylinder((0, 0, 2.55), 0.85, 0.7, "metal_grey", sides=8)
    r.cylinder((0, 0, 3.05), 0.6, 0.3, "gunmetal", sides=8)
    for i in range(4):  # feed pipes
        a = math.pi / 4 + i * math.pi / 2
        r.box((math.cos(a) * 0.8, math.sin(a) * 0.8, 1.55), (0.14, 0.14, 1.6), "amber", bevel=0.02)
    r.build()


def recon_pod(m) -> None:
    p = Part("prop_recon_pod", m)
    p.cylinder((0, 0, 0.15), 0.75, 0.3, "gunmetal", sides=8)
    p.cylinder((0, 0, 1.25), 0.6, 1.9, "metal_grey", sides=8)
    p.box((0, -0.5, 1.25), (0.7, 0.2, 1.5), "teal_glow", bevel=0.03, chamfer="gunmetal")
    p.cylinder((0, 0, 2.35), 0.7, 0.3, "gunmetal", sides=8)
    p.stripes((0, -0.57, 0.36), (0.8, 0.02, 0.1), 8, axis=0)
    p.build()


def bunk(m) -> None:
    b = Part("prop_bunk", m)
    for x in (-0.95, 0.95):
        for y in (-0.4, 0.4):
            b.box((x, y, 0.95), (0.08, 0.08, 1.9), "gunmetal")
    for z in (0.35, 1.25):
        b.box((0, 0, z), (1.98, 0.86, 0.08), "metal_grey", chamfer="gunmetal")
        b.box((0, 0, z + 0.1), (1.86, 0.76, 0.12), "olive_khaki")  # pad
        b.box((-0.75, 0, z + 0.2), (0.3, 0.6, 0.08), "olive_khaki")  # pillow block
    b.box((0, -0.41, 1.55), (1.9, 0.03, 0.12), "amber", bevel=0.0)  # rail
    b.build()


def locker(m) -> None:
    lk = Part("prop_locker", m)
    lk.box((0, -0.25, 1.0), (0.6, 0.5, 2.0), "olive_khaki", chamfer="gunmetal")
    lk.box((0, -0.505, 1.05), (0.5, 0.02, 1.7), "gunmetal", bevel=0.0)
    for z in (1.7, 1.62, 1.54):
        lk.box((0, -0.52, z), (0.36, 0.02, 0.03), "hazard_black", bevel=0.0)  # vents
    lk.box((0.18, -0.525, 1.05), (0.04, 0.03, 0.24), "amber", bevel=0.0)
    lk.box((0, -0.515, 0.08), (0.56, 0.02, 0.08), "hazard_yellow", bevel=0.0)
    lk.build()


def crate(m) -> None:
    c = Part("prop_crate", m)
    c.box((0, 0, 0.4), (1.2, 0.8, 0.8), "olive_khaki", bevel=0.05, chamfer="gunmetal")
    for x in (-0.35, 0.35):  # straps
        c.box((x, 0, 0.4), (0.08, 0.84, 0.84), "hazard_yellow", bevel=0.0)
    c.box((0, -0.41, 0.55), (0.3, 0.02, 0.15), "metal_grey", bevel=0.0)
    c.build()


def cage_lamp(m) -> None:
    lamp = Part("prop_cage_lamp", m)
    lamp.box((0, -0.03, 0.0), (0.22, 0.06, 0.22), "gunmetal")
    for x in (-0.08, 0.08):
        lamp.box((x, -0.14, 0.0), (0.02, 0.18, 0.2), "gunmetal", bevel=0.0)
    lamp.box((0, -0.14, 0.09), (0.18, 0.18, 0.02), "gunmetal", bevel=0.0)
    lamp.box((0, -0.14, -0.09), (0.18, 0.18, 0.02), "gunmetal", bevel=0.0)
    root = lamp.build()
    bulb = Part("lamp_bulb", m)
    bulb.cylinder((0, 0, 0), 0.06, 0.14, "amber_glow", sides=6, axis="Y")
    bulb.build(parent=root, location=(0, -0.13, 0))


def galley_counter(m) -> None:
    g = Part("prop_galley_counter", m)
    g.box((0, 0, 0.45), (2.4, 0.7, 0.9), "metal_grey", chamfer="gunmetal")
    g.box((0, 0, 0.92), (2.46, 0.76, 0.05), "gunmetal")
    for x in (0.5, 0.85):  # hot plates
        g.cylinder((x, -0.02, 0.955), 0.13, 0.02, "amber_glow", sides=6)
    g.box((-0.6, -0.02, 0.92), (0.6, 0.5, 0.06), "hazard_black", bevel=0.0)  # sink
    for x in (-0.8, -0.2, 0.4):
        g.box((x, -0.355, 0.45), (0.5, 0.02, 0.7), "olive_khaki", bevel=0.0)  # cupboard doors
    g.box((0, 0.3, 1.5), (2.4, 0.1, 0.7), "olive_khaki", chamfer="gunmetal")  # splashback
    g.box((0.9, 0.24, 1.55), (0.4, 0.02, 0.3), "screen_green", bevel=0.0)
    g.build()


def floodlight(m) -> None:
    f = Part("prop_floodlight", m)
    f.box((0, -0.1, 0.0), (0.12, 0.2, 0.12), "gunmetal")
    f.box((0, -0.3, -0.05), (0.5, 0.22, 0.3), "metal_grey", chamfer="gunmetal")
    f.box((0, -0.415, -0.05), (0.42, 0.02, 0.22), "amber_glow", bevel=0.0)
    f.build()


def archive_terminal(m) -> None:
    t = Part("prop_archive_terminal", m)
    t.box((0, 0, 0.5), (0.8, 0.6, 1.0), "gunmetal", chamfer="metal_grey")
    t.box((0, 0.05, 1.35), (0.8, 0.4, 0.7), "olive_khaki", chamfer="gunmetal")
    t.box((0, -0.16, 1.37), (0.6, 0.02, 0.46), "screen_green", bevel=0.0)
    t.box((0, -0.25, 1.0), (0.7, 0.2, 0.05), "metal_grey")  # keyboard ledge
    t.build()


PROPS = (
    breaker,
    drive_lever,
    valve,
    push_button,
    hatch_door,
    console_bank,
    reactor_core,
    recon_pod,
    bunk,
    locker,
    crate,
    cage_lamp,
    galley_counter,
    floodlight,
    archive_terminal,
)


def build_kit() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials = nullfront_export.ensure_palette_materials()
    for make in PROPS:
        make(materials)


def main() -> None:
    build_kit()
    KIT_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(KIT_BLEND), compress=True)
    nullfront_export.export_scene(nullfront_export.default_out_dir(KIT_BLEND))


if __name__ == "__main__":
    main()
