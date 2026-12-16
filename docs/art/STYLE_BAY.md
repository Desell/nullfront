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
Material and surface caps for visual models (`ship_`, `prop_`, `crew_`, `equip_`, `world_`) are lifted (Dec 16, 2026, Michael); the per-scene and per-frame budgets in docs/PERFORMANCE.md stay as the frame-time sanity check.

## Third pass: moodier light and edge wear
- Blender marks every bevel face in a `wear` vertex colour (exported as `COLOR_0` by `nullfront_export.py`); `painted_flat.gdshader` chips those edges to bright metal and rust in noisy patches.
- Light: SDFGI plus SSIL and SSAO for soft bounce and contact shadow, two teal spot lights from the tubes, a warm bunk lamp, lower ambient. Large-scale warm/cool drift keeps flat panels from reading as one colour.

## Where it still falls short
Still hand-placed boxes: soft items are coarse, panels have no fine surface texture or decals, and the global light is dynamic rather than baked. The remaining gap to the concept is texture and decal detail on panels (labels, scratches, stencils) and softer smoothed shading on soft items.
