"""Builds the bridge interior shell and exports it.

Hard-surface faceted low poly, palette materials only. Root `ship_bridge` has the
ship's origin as its origin, in ship space (Godot: -Z bow, Y up), so it drops
into the ship scene unscaled. Two child meshes, looked up by name in
systems/ship/ship_greybox.gd:

  Shell -> floor, walls (tapered to fit the hull nose), roof, frames, beams
  Glass -> one quad per window, facing into the room (the game puts the
           exterior-window material on it)

Shape and window list: tools/blender/ship_bridge_spec.py. Collision and room
volume stay in code (data/ship/ship_layout.tres); this is only the look.

Saves art/blender/ship/ship_bridge.blend and exports assets/models/ship/ship_bridge.glb.

    blender -b --factory-startup --python tools/blender/make_ship_bridge.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy  # must come before bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_ship_hull as hull  # noqa: E402
import nullfront_export  # noqa: E402
import ship_bridge_spec as spec  # noqa: E402

BLEND = nullfront_export.BLENDER_SOURCE_ROOT / "ship" / "ship_bridge.blend"
FRAME = 0.12


def lerp(a, b, s):
    return (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s)


def wall_piece(p, i: int, s0: float, s1: float, y0: float, y1: float, entry: str, grow=0.0):
    """A wall slab on edge i between along-distances s0..s1 and heights y0..y1."""
    length = spec.edge(i)[3]
    inner, outer = spec.OUTLINE, spec.outer_outline()
    a0, a1 = inner[i], inner[(i + 1) % len(inner)]
    b0, b1 = outer[i], outer[(i + 1) % len(outer)]

    def ring(s):
        k = s / length
        pi, po = lerp(a0, a1, k), lerp(b0, b1, k)
        n = spec.edge(i)[4]
        po = (po[0] + n[0] * grow, po[1] + n[1] * grow)
        return [(pi[0], y0, pi[1]), (po[0], y0, po[1]), (po[0], y1, po[1]), (pi[0], y1, pi[1])]

    p.solid([ring(s0), ring(s1)], entry)


def spans_at(windows, mid, height):
    """Wall height spans left at distance `mid` along an edge, after the windows."""
    spans = [[0.0, height]]
    for w in windows:
        if abs(mid - w["along"]) < w["width"] / 2:
            lo, hi = w["sill"], w["sill"] + w["height"]
            out = []
            for a, b in spans:
                if hi <= a or lo >= b:
                    out.append([a, b])
                    continue
                if lo > a:
                    out.append([a, lo])
                if hi < b:
                    out.append([hi, b])
            spans = out
    return spans


def model_shell(p: hull.Part) -> None:
    h, n_edges = spec.HEIGHT, len(spec.OUTLINE)
    outer = spec.outer_outline()
    # Floor and roof slabs, as the outer outline lofted between two heights.
    p.solid([[(x, -0.2, z) for x, z in outer], [(x, 0.0, z) for x, z in outer]], "metal_grey")
    p.solid([[(x, h, z) for x, z in outer], [(x, h + 0.2, z) for x, z in outer]], "gunmetal")
    for i in range(n_edges):
        length = spec.edge(i)[3]
        wins = [w for w in spec.WINDOWS if w["edge"] == i]
        holes = list(wins)
        if spec.DOOR["edge"] == i:
            door = dict(spec.DOOR, along=length / 2 + spec.DOOR["center"])
            holes.append(door)
        cuts = {0.0, length}
        for w in holes:
            cuts.add(max(0.0, w["along"] - w["width"] / 2))
            cuts.add(min(length, w["along"] + w["width"] / 2))
        cuts = sorted(cuts)
        for s0, s1 in zip(cuts, cuts[1:], strict=False):
            if s1 - s0 < 1e-3:
                continue
            for y0, y1 in spans_at(holes, (s0 + s1) / 2, h):
                wall_piece(p, i, s0, s1, y0, y1, "metal_grey")
        # Frames round windows and the door, proud of the wall.
        for w in holes:
            lo, hi = w["along"] - w["width"] / 2, w["along"] + w["width"] / 2
            y0, y1 = w["sill"], w["sill"] + w["height"]
            kind = "gunmetal" if w is not spec.DOOR else "hazard_black"
            wall_piece(p, i, lo - FRAME, lo, y0, y1, kind, grow=0.05)
            wall_piece(p, i, hi, hi + FRAME, y0, y1, kind, grow=0.05)
            wall_piece(p, i, lo - FRAME, hi + FRAME, y1, y1 + FRAME, kind, grow=0.05)
            if y0 > 0.01:
                wall_piece(p, i, lo - FRAME, hi + FRAME, y0 - FRAME, y0, kind, grow=0.05)
    # Ceiling beams across the room, and a kick plate round the floor.
    for z in (-27.0, -23.0, -19.0, -15.0):
        half = max(abs(x) for x, zz in spec.OUTLINE if abs(zz - z) < 4.5) - 0.2
        wd = min(half, 3.3 + (z + 27.0) * 0.02)
        p.box((0, h - 0.09, z), (2 * wd, 0.18, 0.16), "gunmetal")
    for i in range(n_edges):
        wall_piece(p, i, 0.0, spec.edge(i)[3], 0.0, 0.12, "gunmetal", grow=-spec.THICK + 0.04)


def model_glass(p: hull.Part) -> None:
    slot = p.slot("teal_glow")
    for w in spec.WINDOWS:
        (cx, cz), nrm, tan = spec.window_world(w)
        # The pane sits mid-wall; its normal faces into the room (against `nrm`).
        mx, mz = cx + nrm[0] * spec.THICK / 2, cz + nrm[1] * spec.THICK / 2
        hw = w["width"] / 2
        y0, y1 = w["sill"], w["sill"] + w["height"]
        pts = [
            (mx - tan[0] * hw, y0, mz - tan[1] * hw),
            (mx + tan[0] * hw, y0, mz + tan[1] * hw),
            (mx + tan[0] * hw, y1, mz + tan[1] * hw),
            (mx - tan[0] * hw, y1, mz - tan[1] * hw),
        ]
        verts = [p.bm.verts.new(hull.g(q)) for q in pts]
        face = p.bm.faces.new(verts)
        want = hull.g((-nrm[0], 0.0, -nrm[1]))
        face.normal_update()
        if face.normal.dot(want) < 0:
            face.normal_flip()
        face.material_index = slot


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = nullfront_export.ensure_palette_materials()
    root = bpy.data.objects.new("ship_bridge", None)
    bpy.context.scene.collection.objects.link(root)
    for name, fn in (("Shell", model_shell), ("Glass", model_glass)):
        part = hull.Part(name, mats)
        fn(part)
        part.build(root)
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    nullfront_export.export_scene(nullfront_export.default_out_dir(BLEND))


if __name__ == "__main__":
    main()
