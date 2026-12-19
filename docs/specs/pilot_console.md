# Spec: prop_pilot_console (bridge pilot helm console)

## Asset Name & Category
- Exporter name `prop_pilot_console`, category `props`, room `bridge`. Replaces the boxy `build_helm_console` in `tools/blender/make_mvp_kit.py`.

## Reference Image
- `docs/art/reference/20_CONCEPT_pilot_cockpit.png` (**CONCEPT ART**, sole source). **Layout AND style** for the console only (centre unit + two angled wings). Canopy, seats, windows, ceiling, pedals-floor grating and the far co-pilot seat are ignored. Never traced; details are re-invented to the counts below.

## Observations (what the image shows; counts are the requirement)
Console reads as one faceted grey dash, stepped: a raised **centre unit** flanked by two **wings** angled back about 20-25 deg each (wing front faces turn toward the operator), then a short flat outer shoulder on each side. Orange trim strip runs under the screens along both wings. Surfaces tilt about 15-20 deg toward the operator.
- **Screens: 8 in the image, spec 8**, all flush/inset green with a thin framed lip: left-wing big nav-style screen (landscape, ~0.5 m wide), small round-gauge screen right of it, centre-top screen (map/radar, the biggest on the centre unit), centre-lower-left small status screen, right-wing small screen + right-wing radar screen (larger), far-right shoulder: one small and one medium (bar-graph) screen.
- **Levers:** centre unit has one **hazard-striped lever** (big, with a yellow/black chevron guard frame and a black/yellow striped base plate) standing mid-front; a **twin throttle pair** low-left of it on a gunmetal slot plate (two handles side by side, tilted back); a second, smaller twin-handle pair right of centre (static greeble, see parts).
- **Yoke:** one yoke on the left wing in front of the big screen: central column/hub on a base, wide two-handled butterfly grip with a red thumb button on each side. A second joystick (single stick on a collar) sits on the right wing (static).
- **Switch/button clusters:** left outer shoulder: toggle bank (2 large rocker switches under a bevelled hood) with 2 square pushbuttons (1 amber-lit) and a lower keypad (4x4 = 16 keys) with 3 small knobs and 2 amber lit buttons. Left wing between screens: 3x2 amber lit button block (6) above a row of 5 rotary knobs (second row: 3 knobs). Two big rotary knobs under the nav screen. Centre unit: 2 red buttons, 1 green indicator, a 3x1 small key row, 2 toggles. Right wing: amber button block 3x2, 4 knobs, 2 red buttons, 1 amber lamp. Right shoulder: keyboard (3 rows, flat keys), 3 knobs, 2 buttons.
- Wings differ: left = large single screen + orange strip + yoke + keypad; right = two mid screens + knobs + joystick + keyboard shoulder. **No mirrored copies.**

## Output Path
- Source `art/blender/props/pilot_console.blend`; export `assets/models/props/pilot_console.glb`; builder `tools/blender/pilot_console.py` (new, reuse `MeshBuilder` from `make_mvp_kit.py`).

## Bounding Box (Metres, Godot axes)
- **2.5 (X) x 1.2 (Y, top of dash highest point incl. centre hood) x 1.1 (Z depth)**. Centre unit depth 1.1; wings step back to about 0.8 at x = +-1.25 shoulders. Top of the dash surface 1.05 m on wings, 1.2 m at centre unit rear edge (the screen hood). Levers/yoke may rise to about 1.45 m (yoke grip top) and not count against the 1.2 dash height. Dash height base on standing/seated reach (consoles 0.85-1.2 m).

## Origin & Orientation
- Blender Z-up: origin on the floor at the footprint centre; operator stands/sits at **-Y** facing **+Y** (Godot: operator on **+Z**, back/forward side -Z toward the canopy). Console faces the operator; underside and back are built (kick toe-plate recess 0.12 m high, closed back panel).

## Triangle Budget
- Target **4,500 triangles** (cap 6,000, `tools/perf/budgets.json` `prop_`). Justified: ~8 screens, ~60 buttons/keys, 25 knobs, 4 levers. Surfaces <= 24, materials <= 12.

## Symmetry Rule
- **Not symmetric.** Silhouette (wing angles, unit step) is symmetric about X = 0 only to within +-5 deg; all clusters differ as listed above. Centre unit itself is symmetric in volume with asymmetric content (hazard lever at x = +0.08, throttle pair at x = -0.32).

## Shading & Bevels
- Flat shaded, no smoothing, no subdivision. One-segment 45 deg chamfers: main shell 20-25 mm, wing/centre plates 12-18 mm, hoods/lips 8 mm, screens frame lip 6 mm, buttons/keys/knobs 4 mm, levers 6 mm. No round fillets (knobs are 8-sided prisms).
- Screens: frame lip 12 mm wide, inset 6 mm, screen face flush with frame minus 1 mm; none free-standing.

## Parts, Hierarchy & Pivots
Root: `prop_pilot_console` (empty at origin). Child mesh objects (metres, Blender local, Y toward +Y forward):

| Part | Job | Material | Size (mm) | Attached to |
|---|---|---|---|---|
| `body_shell` | one fused mesh: base, kick plate, centre unit, left and right wings, shoulders, hoods, all buttons/keys/knobs/keypad/keyboard/toggles/greebles/hazard base plate, orange trim strips, static joystick, static second twin lever pair | grey/gunmetal/amber/hazard/red | 2500 x 1100 x 1200 | root; all small parts sunk 1-4 mm into panels |
| `screen_nav` | left wing big screen | `pal_screen_green` | 520 x 330 (local X x Z), 8 thick (local Y) | inset in left wing, tilted 18 deg |
| `screen_left` | left-wing round-gauge screen | screen_green | 170 x 150 x 8 | left wing, right of nav |
| `screen_status` | centre lower-left small screen | screen_green | 240 x 190 x 8 | centre unit, left of lever |
| `screen_main` | centre top map/radar | screen_green | 360 x 260 x 8 | centre unit hood |
| `screen_aux_l` | right-wing small screen | screen_green | 160 x 110 x 8 | right wing |
| `screen_right` | right-wing radar | screen_green | 340 x 260 x 8 | right wing |
| `screen_aux_r` | right shoulder small screen | screen_green | 180 x 130 x 8 | right shoulder |
| `screen_graph` | right shoulder bar-graph screen | screen_green | 260 x 170 x 8 | right shoulder, outermost |
| `lever_throttle_l` | left throttle handle | gunmetal + red tip | base 60 x 40, handle 280 long | pivot at slot floor, x -0.38, y -0.05 (centre-left slot), z 0.82; swings about local X, **-30 to +25 deg** |
| `lever_throttle_r` | right throttle handle | same | same | pivot x -0.26 (same slot, second handle), same range |
| `lever_emergency_jump` | hazard-striped lever, yellow/black grip with chevron guard | hazard_yellow/hazard_black + alert_red knob | handle 360 long, guard frame 200 x 160 | pivot x +0.08, y -0.12 (on striped base plate), z 0.95, swings about local X, **0 to 40 deg** (latched at 0) |
| `yoke` | butterfly yoke | gunmetal, red buttons | 420 wide, column 200 | pivot at the column base hub, x -0.85, y -0.28, z 0.98, pitches about X +-15 deg, rotates about its column axis +-45 deg |

Screens: each a thin box in own local space: local X across, local Z up, thin axis local Y facing out of the console surface (toward -Y). Pivot/origin at box centre, mesh named exactly as listed.

All moving parts: origin exactly on the joint (see pivots, coordinates are in Blender console frame relative to the root), mesh solid around it, sunk 4 mm into the slot or hub so it is connected, per `tools/blender/attach_check.py`.

**Required names the game/tests look up:** `prop_pilot_console` (root), `body_shell`, `lever_throttle_l`, `lever_throttle_r`, `lever_emergency_jump`, `yoke`, `screen_nav`, `screen_left`, `screen_status`, `screen_main`, `screen_aux_l`, `screen_right`, `screen_aux_r`, `screen_graph`. CRT styling is **not** baked in: the screen meshes are plain palette green boxes the game replaces with a shader. Collision stays in code.

## Material Slots (palette entries, `palette.json`)
- Hull_Primary -> `pal_metal_grey` #6b6e70 (panels, wings)
- Hull_Dark -> `pal_gunmetal` #3a3f44 (frames, levers, slots, yoke, base)
- Hull_Trim -> `pal_amber` #e8891c (orange trim strips, knob caps)
- Screen_Main/Aux -> `pal_screen_green` #3bd16f (all screens)
- Warning lamps -> `pal_amber_glow` #ff9a2e (lit buttons); `pal_alert_red` #d63a2f (red buttons, lever tips)
- Hazard -> `pal_hazard_yellow` #e0b32a / `pal_hazard_black` #1c1c1e; `pal_teal_glow` #2ec4b6 for the one green indicator lamp.
- Light_Cyan, Light_Amber, Glass_Canopy: unused (no palette entry needed). No `void_*`. Total 9 materials (<= 12).

## Wear & Verify Views
- Wear: scuffed palm areas = darker `gunmetal` flats under the yoke hands and lever bases only (no texture). Close-ups: front 3/4 of left wing (yoke + screen_nav), centre unit (hazard lever, base plate, throttles), right wing + shoulder, top plan view, side view showing tilt, back/underside.

## Acceptance Checklist
- Bounds 2.5 x 1.1 x 1.2 m (+-2%, levers/yoke excluded from height); origin floor-centred, operator -Y.
- One connected component per `attach_check.py`; no floating parts.
- All required names exist; pivots at the joints; screens are thin boxes with local X across/Z up/Y thin, 8 screens exactly, flush in frame lips.
- <= 4,500 tris (hard 6,000); <= 24 surfaces; only the palette materials above; flat shading; no subdivision.
- Counts: 3 levers + yoke movable; 1 static joystick, 1 static twin lever pair; ~16-key keypad, 1 keyboard, >= 2 toggle switches, >= 20 knobs; wings visibly different from each other.
- Back and underside built.

## Open Questions
- Image shows a second twin lever pair and a right-hand joystick; spec keeps them static in `body_shell` (only one throttle pair, one yoke are interactive). Say if the co-pilot stick should move.
- Image has 8 screens; names `screen_left`, `screen_aux_l/r`, `screen_graph` are my assignment; confirm role names.
- Exact lever count of the throttle (twin handles read as two) and the wing angle (~22 deg) are estimated.
- Palette has no light grey/khaki trim distinct from `metal_grey`; used `metal_grey` and `gunmetal` only, no new colours invented.
- Bridge docs/spec referenced by the agent role (PROP_PROCESS, BRIDGE_ROOM_BRIEF, 18_bridge_3d_spec) are absent on this branch; no 1 m grid blockout was checked, so the footprint (2.5 x 1.1) follows the task brief only.
- Frame note: role definition says Godot Y-up with `+Z` operator; Blender coordinates above use Z-up with operator at -Y, as the task requires.
