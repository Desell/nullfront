# Style test: one wall bay in the concept-art look

Quality gate before any room or hull is rebuilt. Source: `tools/blender/make_ship_style_bay.py`
(`art/blender/ship/ship_style_bay.blend` → `assets/models/ship/ship_style_bay.glb`).
Shots: `docs/art/style_bay/` (`compare.png` is the reference next to the game render).
Reproduce: `xvfb-run -a -s "-screen 0 1600x900x24" godot --path . -s res://tools/godot/capture_style_bay.gd`.

## What carries the look (second pass, after Michael said the first was not detailed enough)
- **Detail:** a small crew-cabin corner: recessed window in stepped frames, desk with an old computer (green screen), keyboard keys, mug, plant, shelf of coloured books, pinned photos, stool, a bunk alcove with drawers, mattress, pillow and a lumpy blanket, rug, cargo case, framed wall panels with rivets, cabinets, pipes, two tube lights, chamfered floor plates with bolts. About 40 coloured parts merged into one mesh per palette colour.
- **Light and paint:** low ambient, SSAO, teal tube light plus a small warm lamp. `painted_flat.gdshader` adds paint blotches, dirt toward the floor and warm-brown drip stains and scuffs. The ink outline (`ink_outline.gdshader`) stays available but is off by default.
- **Palette:** greenish-grey panels, dark gunmetal floor plates, plus new entries `panel_light`, `teal_paint`, `rust_orange`, `glass_teal`, `leaf_green`, `cream_plastic`, `blue_cloth`, `wood_brown`, `book_red`, `book_blue`.

## Budget
The old 8-material, 12-surface, 6,000-triangle limit was the repeated modular-kit budget (docs/PERFORMANCE.md §3), not a technical limit. Models named `ship_room_*` now get 24 materials, 24 surfaces and 30,000 triangles. See that file for the numbers.

## Where it still falls short
Detail is hand-placed boxes, so it reads as blocky next to painted-in detail: soft items (blanket, pillow) are coarse, there is no real baked ambient occlusion, edge wear or fine panel texture, and light is flat per face. The next step for that is a baked AO and wear pass, not more boxes.
