# Spec: bridge_console_angled (one straight 1.6 m angled control-station unit)

Source of truth for size, axes, bevels, output path and placements: `docs/art/reference/18_bridge_3d_spec.md` (kit asset 3). Where this file disagrees, that spec wins.

## Asset Name & Category
- Exporter name: `bridge_console_angled` (kit asset 3). Category folder: `bridge`. Room: `bridge`.
- Role: a stand-and-sit flight/ops desk bay, one of the kit modules the bridge wall runs and nose stations are built from. Straight unit only (no wrap corners). Units butt end to end along X.

## Reference Image
- `docs/art/reference/19_CONCEPT_bridge_kit_pieces.png`, piece 3 "ANGLED CONSOLE" only (CONCEPT ART, strictly single source).
- Layout and proportion only: a deep cabinet base, a stepped desk (low sloped control deck in front, tilted screen tier behind, tall rear block), end cheeks, one large central screen (0.6 x 0.35 m flush emissive), small wing screens, one joystick, two throttle levers, button clusters and switch banks. Style (outline, grey wash) is inspiration only, never traced or used as a texture.

### Observations (from the image)
1. Footprint reads wider than deep (about 2:1). Three vertical bands: base cabinet (about 55 % of height), desk body, screen tier.
2. Base: recessed plinth narrower than the desk top (a visible step at both ends), 2 large panels with chamfered frames, a toe kick, a small vent grille at lower right.
3. Desk front: low sloped deck (about 10 degrees) carrying controls; a chamfered lip at the front edge.
4. Behind the deck a tilted tier (45 degrees bezel per the bridge spec; the image looks steeper, spec wins) holds the large central screen in a raised bezel; the tier steps up to a tall flat-topped rear block.
5. Wings (left and right of the centre bay): lower tilted tier, each with one small framed screen; cheek plates at the ends drop as chamfered slopes.
6. Deck, left: grid of square buttons (about 4 x 3) on a plate, two amber-lit. Deck centre-left: joystick on a boot. Deck centre-right: slotted quadrant with 2 throttle levers. Deck, right: toggle switches, small levers/sliders, 2 amber buttons, a small status screen on the right wing.
7. Everything is flat faces with 45 degree chamfers; no curves; screens flush inside a lipped frame; no free-standing CRT.
8. Not visible: back, underside, knee bay (none: the base is solid cabinet).

## Output Path
- Source: `art/blender/bridge/bridge_console_angled.blend`
- Export: `assets/models/bridge/bridge_console_angled.glb`
- Builder script: `tools/blender/bridge_console_angled.py` (uses `tools/blender/bridge_kit.py` `Kit`/`Deck`).

## Bounding Box (Metres)
- **1.60 (X) x 0.80 (depth) x 1.20 (height)** m. Base width 1.6 m and counter height 0.85 m come from the bridge spec; 0.8 m depth matches the existing 1.6 x 0.8 x 1.0 collider box; about 1.2 m overall height (rear block top). Desk front lip 0.86 m.
- Main body extents: z -0.40 .. +0.40; base cabinet is 1.48 wide (0.06 step at each end).

## Origin & Orientation
- Authored in Blender: 1 unit = 1 m, **+Y forward (toward the canopy), -Y aft, +Z up, -X port, +X starboard**. The **console front (deck, lip, screen) faces -Y**; the user stands at -Y facing +Y. The back (wall side) is +Y. Origin on the floor at the footprint centre.
- Exported to Godot (glTF, Y up) the front faces +Z; below, "depth z" values are in that Godot frame (+Z = user side, -Z = back). Left/right are as the user sees it (-X left, +X right).

## Triangle Budget
- Target **under 4,000** (default prop under 2,000 does not fit honestly: about 40 keycaps, 6 toggles, 2 levers, stick, 3 framed screens and cabinet panels). Hard cap: `prop_` 40,000 (`tools/perf/budgets.json`).

## Symmetry Rule
- Shell (base, desk body, tiers, cheeks, rear block, bezels): **strict X-axis left-to-right symmetry** so units tile and mirror.
- Controls are asymmetric, listed with exact X offsets in the parts table. Do not mirror them.

## Shading & Bevels
- Flat shaded (shader facets each triangle), no smooth shading, no Subdivision Surface. One-segment 45 degree chamfers, no round fillets.
- Bevels are within the spec's 0.03 to 0.06 m range for structural edges: desk front lip 50 mm; main shell edges and end cheeks 40 mm; base cabinet and plinth step 30 mm; screen bezel 30 mm. Small parts (wing frames, panel insets, keycaps, switches, vent slots, stick grip) are below that range, 3 to 6 mm, so they stay readable at their size.
- Screens are **flush-inset or tilted flush with a framed lip**: pane set 6 mm into the tier, frame lip proud 6 mm. No CRT box.

## Parts, Hierarchy & Pivots
Profile (side, y over z in the Godot frame, extruded along X): kick plate z -0.38..+0.24, y 0..0.10; base cabinet z -0.40..+0.30, y 0.10..0.78; desk shelf z -0.40..+0.40, y 0.78..0.86 front lip; lower deck rises 10 degrees from the lip (z +0.40, y 0.86); central tier is the 45 degree bezel, rising from (z +0.20, y 0.895) to (z -0.105, y 1.20); rear block top y 1.20 at z -0.105..-0.40 (centre bay), wing top y 1.05. The lower deck runs from the lip back to z +0.20.
Bays along X: left wing -0.80..-0.42, centre -0.42..+0.42, right wing +0.42..+0.80. Deck height at depth z: y = 0.86 + (0.40 - z) x 0.1763.

| Part (name) | Job | Material | Size (mm) / thickness | Attached to (how) | Kind |
|---|---|---|---|---|---|
| `Console_Body` (ROOT) | Desk shell: shelf, deck, tiers, wings, rear block, end cheeks | Hull_Primary | 1600 x 800 x 1200; walls 40 | root | static |
| `Base_Cabinet` | Plinth cabinet under the desk | Hull_Primary | 1480 x 700 x 680 | sunk 4 into Console_Body underside | static |
| `Kick_Plate` | Recessed toe kick | Hull_Dark | 1440 x 620 x 100 | sunk 4 into Base_Cabinet | static |
| `Base_Panel_L`, `Base_Panel_R` | Raised-frame front panels, inset 4 | Hull_Trim | 620 x 450 x 6 each, x centres -350 / +350, y 0.15..0.60 | sunk 2 into Base_Cabinet front (z +0.30) | static |
| `Vent_Grille` | 6 slots (180 x 12 x 6 deep, pitch 22) lower right of `Base_Panel_R`, dark | Hull_Dark | 180 x 130 x 6 | cut into Base_Panel_R | static |
| `Cheek_L`, `Cheek_R` | End plates, chamfered slope top | Hull_Trim | 800 x 40 x 700..1000 | sunk 3 into Console_Body ends (x +-0.78..0.80) | static |
| `Rear_Panel` | Back (-Z) face: 2 bolted access plates 400 x 300 x 5, 8 corner bolts 10 dia x 3 | Hull_Trim, Hull_Dark | 1500 x 40 x 620 | sunk 3 into Console_Body and Base_Cabinet back | static |
| `Deck_Lip` | Chamfered front edge strip | Hull_Trim | 1600 x 30 x 30 | fused into Console_Body front | static |
| `Bezel_Main` | Frame for central screen, lip 6 proud | Hull_Trim | 660 x 390 x 12; centre (0, 1.05, +0.05) on the 45 degree tier | sunk 3 into tier | static |
| `Screen_Main` | Large flush screen, centre bay | Screen_Main | 600 x 350 x 6 inset (0.6 x 0.35 m flush emissive) | sunk into `Bezel_Main` | static |
| `Bezel_Wing_L`, `Bezel_Wing_R` | Frames for wing screens | Hull_Trim | 230 x 180 x 10; centres x -610 / +610 on wing tier (y 0.95) | sunk 3 into wing tier | static |
| `Screen_Wing_L`, `Screen_Wing_R` | Small flush screens | Screen_Aux | 200 x 150 x 5 inset | sunk into wing bezels | static |
| `Status_Strip` | 5 small lights (10 x 10) over the main bezel: 3 Light_Cyan, 2 Light_Amber | Light_Cyan / Light_Amber | 160 x 12 x 6 | sunk 2 into rear block face above `Bezel_Main` | static |
| `Keypad_L` | 4 x 3 keycaps 18 x 18 x 5 proud, pitch 30, on a plate 140 x 100 x 4; plate centre (-0.64, deck, v 0.20 from lip); 2 caps amber | Hull_Dark plate, Hull_Trim caps, 2 Light_Amber | -- | plate sunk 2 into deck; caps sunk 2 into plate | static |
| `Switch_Bank_R` | 3 toggle switches (guards 14 x 14 x 8 in Hull_Dark, stem 5 dia x 14 in Hull_Trim) at x +0.58, +0.64, +0.70, v 0.22; 2 slider slots (80 x 10 x 3) at x +0.52, +0.58, v 0.08; 2 amber square buttons 18 x 18 at x +0.66, +0.72, v 0.08 | as listed | plate 260 x 120 x 4 centre (+0.62, deck, v 0.15) | plate sunk 2 into deck; parts sunk 2 into plate | static |
| `Interactive_Joystick` | Flight stick: octagonal boot 70 dia x 25 high, shaft 20 dia (8-gon) to 140, grip 35 x 35 x 70 chamfer 4, thumb hat 12 x 12 x 6, trigger 10 x 6 x 14 | Hull_Dark (boot, grip), Hull_Trim (hat), Light_Amber (hat tip) | 70 x 70 x 180 total above deck | boot sunk 3 into deck on a 100 x 100 x 6 base plate (Hull_Trim) sunk 2 into deck | child, **pivot (-0.22, 0.889, 0.28)**, rotates about X and Z, +-20 deg, rest 0 |
| `Throttle_Quadrant` | Slot plate 180 x 140 x 6 centre (+0.18, deck, z 0.22) with 2 slots 12 x 100 deep 3 | Hull_Dark | 180 x 140 x 6 | sunk 2 into deck | static |
| `Interactive_Throttle_L` | Lever: stem 20 x 20 x 100 + knob 30 x 30 x 30 chamfer 4 | Hull_Trim stem, Hull_Dark knob | 30 x 30 x 130 | stem base sunk 4 into slot floor; child of Throttle_Quadrant | child, **pivot (0.14, 0.895, 0.22)**, axis X, -25..+25 deg (positive = toward user), rest 0 |
| `Interactive_Throttle_R` | Same | same | same | same | child, **pivot (0.22, 0.895, 0.22)**, axis X, -25..+25 deg |

Required-parts list (tests look these up): `Console_Body`, `Base_Cabinet`, `Screen_Main`, `Screen_Wing_L`, `Screen_Wing_R`, `Keypad_L`, `Switch_Bank_R`, `Interactive_Joystick`, `Interactive_Throttle_L`, `Interactive_Throttle_R`, `Rear_Panel`, `Vent_Grille`.
Moving parts must still overlap their base geometry at rest (stem inside slot floor, boot on plate) so `tools/blender/attach_check.py` sees one connected component. Collision is not in the model: use the existing 1.6 x 0.8 x 1.0 box in code/data.

## Instance Placements (bridge spec; Blender X, Y, room frame)
| Instance | X | Y | Rotation |
|---|---|---|---|
| `Pilot_Helm` | -1.1 | 7.4 | none |
| `CoPilot_Drop` | +1.1 | 7.4 | none |
| `Sensor_Array` | -2.4 | 4.2 | 45 deg inward |
| `Power_Shields` | +2.4 | 4.2 | 45 deg inward |

The asset is built once and instanced; placement lives in the Bridge scene, not the model.

## Material Slots (all `pal_<entry>` from `assets/materials/palette/palette.json`)
| Role | Entry | Hex |
|---|---|---|
| Hull_Primary | `pal_metal_grey` | #6b6e70 |
| Hull_Trim | `pal_panel_light` | #a2a79f |
| Hull_Dark | `pal_gunmetal` | #3a3f44 |
| Screen_Main | `pal_screen_green` | #3bd16f |
| Screen_Aux | `pal_teal_glow` | #2ec4b6 |
| Light_Cyan | `pal_teal_glow` | #2ec4b6 |
| Light_Amber | `pal_amber_glow` | #ff9a2e |
| Glass_Canopy | `pal_glass_teal` (unused here; reserved for a future screen cover) | #1d4d57 |
Extra: `pal_alert_red` (#d63a2f) for one master-alarm cap in `Keypad_L` (optional), `pal_hazard_black` (#1c1c1e) for the stick boot and grip if gunmetal reads too light. No `void_*`. Max 7 materials.
Missing from the palette (not invented): a dark "screen off" tone and a cool light-grey/blue-grey like the image. Placeholder: gunmetal for dead screens' frames only.

## Wear & Verify Views
- Wear (palette-only, painted shader, no new colours): scuffed 12 mm chamfers along the deck lip and cheeks, dark smudging around keycaps and the throttle slot, slightly worn panel_light on the stick grip. Hand wear goes on joystick, throttle knobs, keypad.
- Verify: (1) front 3/4 from the user side (+Z, right) and mirrored left; (2) pure side profile (profile above, deck 10 degrees, tier 45 degrees); (3) top-down (control layout and X offsets); (4) close-up deck with stick and throttles; (5) close-up of one wing screen and the main bezel (flush inset, lip 6 mm); (6) back view (-Z) and underside; (7) human scale check next to a 1.75 m figure (deck at hip height).

## Acceptance Checklist
- Bounding box 1.60 x 0.80 x 1.20 m (+-0.01); origin on the floor at footprint centre; user side +Z.
- Exported to `assets/models/bridge/`, front faces -Y in Blender.
- Exactly one root `Console_Body`; one connected component, no floating parts (`attach_check.py` passes), moving parts included at rest.
- All 12 required parts exist, named as above; pivots at the listed coordinates (+-2 mm).
- Triangles under 4,000 (hard cap 40,000).
- Materials are only palette `pal_*` entries; at most 7; none is `void_*`.
- Flat shading, 45 degree one-segment chamfers (0.03 to 0.06 m structural, smaller on small parts), no subsurf, no round fillets.
- Main screen 0.6 x 0.35 m and two wing screens, flush-inset emissive planes in a 6 mm lip frame; no CRT box; no knee bay (solid base).
- Shell strictly mirror-symmetric in X; controls match the listed offsets.
- Back (-Z) panel, underside and kick plate are built.
- Chamfered/panel detail visible at 1 m viewing distance, no duplicated-looking keycap pattern (two caps differ in colour, rows not all identical).

## Open Questions
1. Applied `18_bridge_3d_spec.md` (screen 0.6 x 0.35 m, 45 degree bezel, about 1.2 m height, 0.03 to 0.06 m bevels, axes, path, placements). It overrides the earlier 1.40 m height and 65 degree tier. `docs/art/STYLE_GUIDE.md` was not found. Not in the spec: 1 m grid blockout notes beyond the image itself.
2. Image shows a taller right end block and different wing contents; I made the shell strictly symmetric so bays tile and mirror (placeholder). Controls keep the image's left/right asymmetry.
3. Image is a 3/4 view with no scale; 1.6 x 0.8 chosen from the existing collider box and kit grid, height 1.2 m and the 45 degree tier from the bridge spec. Deck angle (10 degrees) is an estimate from the drawing.
4. Screen colour: image is blue-grey, project rule is green/teal CRT-style readouts (GDD Appendix A), so `pal_screen_green` / `pal_teal_glow` were used.
5. Image control details (exact key counts, toggle count) are approximate; counts above are the chosen placeholders.
6. Levers' ranges and the stick's range are placeholders; no game mechanic is defined here (visual only unless the helm station adopts the unit).
7. Is the joystick/throttle layout right for a pilot unit vs an ops unit? A non-helm variant would drop the stick and quadrant for more keypad; not specified here.
