# Style test: one wall bay in the concept-art look

Quality gate before any room or hull is rebuilt. Source: `tools/blender/make_ship_style_bay.py`
(`art/blender/ship/ship_style_bay.blend` → `assets/models/ship/ship_style_bay.glb`).
Shots: `docs/art/style_bay/` (`compare.png` is the reference next to the game render).
Reproduce: `xvfb-run -a -s "-screen 0 1600x900x24" godot --path . -s res://tools/godot/capture_style_bay.gd`.

## What carries the look
- **Shape language:** stepped, chamfered ribs that lean in toward the ceiling; every edge beveled; cabinet panels with seams and slot handles; sloped consoles.
- **Palette:** cool grey panels (`metal_grey`, `panel_light`, `gunmetal`), teal light only from strips and screens (`teal_glow`), warm `amber_glow` as the second light, `rust_orange` and hazard stripes as the only loud colours. New entries: `panel_light`, `teal_paint`, `rust_orange`, `glass_teal`.
- **Ink line:** `assets/materials/ink_outline.gdshader`, a screen-space pass (no mesh cost, one place to tune or turn off).
- **Painted feel:** `assets/materials/painted_flat.gdshader`, world-space paint blotches, streaks and floor dirt on top of the flat facets. The capture script applies it as a dev override; it is not wired into the palette materials yet.

## Where it still falls short of the concept
Cleaner and more toy-like than the reference: no props or clutter (pinboard, plant, shelves, cables in recessed hatches), no rust or grime drawn into panel edges, line weight is uniform where the concept's is hand-varied, and the light is bluer than the concept's grey-green. Primitives with bevels give the structure; the grime and clutter need either more modelled detail or painted textures.
