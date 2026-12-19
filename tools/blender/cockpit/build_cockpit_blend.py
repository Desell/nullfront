"""Builds the cockpit shell and the reusable cockpit props as .blend sources and exports .glb files.

Source of the geometry: gen_cockpit_shell.py (approved shell v2), gen_cockpit_props.py (parts) and the params JSON next to
them. Follows docs/BLENDER_PIPELINE.md: palette `pal_*` materials, metres, Z-up, scale applied, no Subdivision Surface,
helper-free roots named with a category prefix. Part geometry faces -Y in Blender (the seat is turned 180 degrees from its
generator frame, where it faces the nose).

    blender -b --factory-startup --python tools/blender/cockpit/build_cockpit_blend.py
    python tools/blender/cockpit/build_cockpit_blend.py         # bpy module, same Blender version

Writes art/blender/ship/ship_cockpit_shell.blend and art/blender/props/prop_cockpit_kit.blend, and the .glb files under
assets/models/. PROVISIONAL palette mapping (the palette has no brown or glass): seat -> pal_olive_khaki, glass -> pal_teal_glow.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy  # must come before bmesh
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import nullfront_export  # noqa: E402
from gen_cockpit_props import build_props  # noqa: E402
from gen_cockpit_shell import build_shell  # noqa: E402

PAL = {
    "floor": "gunmetal", "dash": "metal_grey", "ped": "gunmetal", "seat": "olive_khaki", "frame": "gunmetal",
    "glass": "teal_glow", "roof": "gunmetal", "hull": "metal_grey", "screen": "screen_green",
    "hazard": "hazard_yellow", "dark": "hazard_black", "red": "alert_red", "lamp": "star_white",
}  # fmt: skip
NOSE_EXTRAS = {
    "nose_corner": {"len": 0.16, "nose_w": 1.25},
    "nose_bottom": {"len": 0.45, "z": 0.46},
}


def make_object(d: dict, offset=(0.0, 0.0, 0.0)) -> bpy.types.Object:
    """One generator object (box, cyl or quad) as a mesh object with modifiers applied."""
    t = d["type"]
    off = Vector(offset)
    if t == "box":
        bpy.ops.mesh.primitive_cube_add(location=Vector(d["pos"]) + off)
        o = bpy.context.object
        o.scale = [s / 2 for s in d["size"]]
        bpy.ops.object.transform_apply(scale=True)
        if "taper" in d:
            for v in o.data.vertices:
                if v.co.z > 0:
                    v.co.x *= d["taper"][0]
                    v.co.y *= d["taper"][1]
        o.rotation_euler = [math.radians(a) for a in d.get("rot", [0, 0, 0])]
    elif t == "cyl":
        a, b = Vector(d["from"]), Vector(d["to"])
        bpy.ops.mesh.primitive_cylinder_add(
            location=(a + b) / 2 + off,
            radius=d["r"],
            depth=(b - a).length,
            vertices=d.get("verts", 12),
        )
        o = bpy.context.object
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(b - a)
    else:  # quad / polygon
        me = bpy.data.meshes.new("q")
        me.from_pydata(
            [tuple(Vector(p) + off) for p in d["pts"]], [], [tuple(range(len(d["pts"])))]
        )
        me.update()
        o = bpy.data.objects.new("q", me)
        bpy.context.scene.collection.objects.link(o)
        return o
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    if "bevel" in d:
        m = o.modifiers.new("bv", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = (
            d["bevel"],
            d.get("bevel_seg", 1),
            "ANGLE",
            math.radians(30),
        )
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return o


def build_root(
    name: str, groups: dict[str, list[dict]], mats: dict, rot_z: float = 0.0
) -> bpy.types.Object:
    """Root empty `name` with one joined child mesh per group (e.g. Hull, Glow), one material slot per palette entry."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for gname, items in groups.items():
        by_mat: dict[str, list[bpy.types.Object]] = {}
        for d in items:
            by_mat.setdefault(PAL[d["mat"]], []).append(make_object(d))
        parts = []
        for entry, objs in by_mat.items():
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            if len(objs) > 1:
                bpy.ops.object.join()
            o = bpy.context.object
            o.data.materials.clear()
            o.data.materials.append(mats[entry])
            parts.append(o)
        bpy.ops.object.select_all(action="DESELECT")
        for o in parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        if len(parts) > 1:
            bpy.ops.object.join()
            # join keeps the first object's slot; re-add the others by rebuilding from groups is not needed because
            # join merges material slots, preserving each face's material.
        child = bpy.context.object
        child.name = f"{name}_{gname}"
        child.parent = root
    root.rotation_euler[2] = math.radians(rot_z)
    return root


def fresh_scene() -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return nullfront_export.ensure_palette_materials()


def build_shell_blend() -> Path:
    mats = fresh_scene()
    p = json.loads((HERE / "cockpit_shell_params.json").read_text())
    p.pop("_note", None)
    objs = build_shell(p, NOSE_EXTRAS)
    groups = {
        "hull": [o for o in objs if o["mat"] != "glass"],
        "glow": [o for o in objs if o["mat"] == "glass"],
    }
    build_root("ship_cockpit_shell", groups, mats)
    out = nullfront_export.BLENDER_SOURCE_ROOT / "ship" / "ship_cockpit_shell.blend"
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    nullfront_export.export_scene(nullfront_export.default_out_dir(out))
    return out


def build_props_blend() -> Path:
    mats = fresh_scene()
    p = json.loads((HERE / "cockpit_params.json").read_text())
    parts, _ = build_props(p)
    seats_face_nose = {"crew_seat"}  # generator frame faces +Y; the pipeline wants fronts toward -Y
    for name, items in parts.items():
        build_root(
            f"prop_cockpit_{name}",
            {"body": items},
            mats,
            rot_z=180.0 if name in seats_face_nose else 0.0,
        )
    out = nullfront_export.BLENDER_SOURCE_ROOT / "props" / "prop_cockpit_kit.blend"
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    nullfront_export.export_scene(nullfront_export.default_out_dir(out))
    return out


if __name__ == "__main__":
    print(build_shell_blend())
    print(build_props_blend())
