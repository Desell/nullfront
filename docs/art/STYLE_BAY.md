# Style test: one wall bay in the concept-art look

Quality gate before any room or hull is rebuilt. Source: `tools/blender/make_ship_style_bay.py`
(`art/blender/ship/ship_style_bay.blend` → `assets/models/ship/ship_style_bay.glb`).
Shots: `docs/art/style_bay/` (`compare.png` is the reference next to the game render).
Reproduce: `xvfb-run -a -s "-screen 0 1600x900x24" godot --path . -s res://tools/godot/capture_style_bay.gd`.

## What carries the look (revised to Michael's in-game target images)
- **Detailed but low poly:** recessed octagonal window in stepped frames, framed wall panels with corner rivets, cabinets with handles, desk with CRT, shelf, books, plant, stool, cargo case, pipe runs, tube-light housings. Everything beveled.
- **Soft, moody light:** low ambient, SSAO, teal tube light as the main source and a small warm lamp for contrast. No heavy outlines: the ink pass (`assets/materials/ink_outline.gdshader`) stays available but is off by default.
- **Palette:** greenish-grey panels (`panel_light` now `#a2a79f`), darker `gunmetal` floor plates with lighter seams, teal and amber only as light, hazard yellow stripe. New entries: `panel_light`, `teal_paint`, `rust_orange`, `glass_teal`, `leaf_green`.
- **Painted feel:** `assets/materials/painted_flat.gdshader` adds world-space paint blotches and floor dirt over the flat facets (dev override for now, not yet in the palette materials).

## Where it still falls short
Surfaces are still too clean and too evenly lit; the target has darker, greener walls, visible teal tubes washing the cabinets, soft smoothed shading on soft items (bedding) and subtle grime in panel edges. Colours are flat per palette entry, so the cream CRT and the blue blanket need more palette entries (the ship_ budget allows 8 materials per file, this bay uses all 8).
