# Bridge room brief (draft for approval, nothing modelled yet)

Process: `CopperAndBone/docs/art/STYLE_GUIDE.md` and `PROP_PROCESS.md` (object brief → connected parts → checker → independent review). Look targets: `docs/art/01-ship-bridge.png`, `02-helm-time-fuel-planner.png`, plus the cabin refs for shelves and cabinets.

## 1. What the room is for
The bridge is the flight and navigation room (GDD: helm flight controls, system star map, time/fuel planner, scanner, emergency jump lever; 1 to 4 players, solo-viable). Three stations already work and **stay where they are**: Helm (0, -23.4), Star map bank (-2.3, -23), Time & Fuel Planner bank (2.3, -23), both banks yawed 25° toward the centre. The room also has to read as a place a crew lives and works in: seats, shelves, pipes, wear, a view out.

## 2. Ship fit (hard constraints)
- **Outline** is `tools/blender/ship_bridge_spec.py` `OUTLINE` (also in `data/ship/ship_layout.tres`; `tools/blender/tests/test_ship_hull.py` keeps them equal): aft wall z = -14 (x ±4.0), tapering to a flat nose z = -29.5 (x ±1.6). Height 5.0 m, wall 0.2 m outward.
- **Windows** are `WINDOWS` in the same file and do not change: lower windows (sill 1.0, height 1.5) on edges 1, 2, 3 and 5, 6, 7; upper clerestory (sill 4.1, height 0.8) on edges 2, 4, 6; nose edge 4 has only the upper one. So **everything within 0.7 m of a lower window stays under 1.0 m tall**; tall items go on the aft wall and nose wall.
- **Door:** aft wall, centre, 1.8 wide x 2.5 high, to the fore corridor. Keep a 1.2 m clear walkway from door to helm.
- **Shell** is `ship_bridge.glb` (Shell + Glass children, ship space, origin = ship origin). The new look replaces it with the same node names and the same glass quads; the hull window wells and `ship_greybox.gd` keep working.
- **Split (project rule):** collision and room volume stay in code/data (`ship_layout.tres`, `StaticBody3D` boxes, layer 1). Each new solid prop gets its own collider box, separate from its visual model. Visual models are looked up by part name in one place, with a test that the required parts exist.
- **Keep working:** `Bridge/Helm`, `StarMap`, `Planner`, `DriveScreen` (Label3D), `BridgeTag`, `LampPort/Starboard/Fore` (`lights_bridge` circuit), `ScreenGlow`, console focus and screens, the three 1.6 x 0.8 x 1.0 collider boxes.

## 3. Object list (x = starboard +, z = fore -; metres; sizes W x D x H)
| # | Object | What it really is / why it is there | Position | Size | Solid |
|---|---|---|---|---|---|
| 1 | Bridge shell | Floor plates, framed wall panels, ceiling ribs, stepped hexagonal window frames, glass quads (existing names) | whole room | outline above | existing walls |
| 2 | Helm console | Pilot desk: sloped panel, flight stick, drive CRT (DriveScreen anchor), switch bank, keyboard; legs/kick plate, knee bay | (0, -23.4) | 1.6 x 0.8 x 1.0 | existing box |
| 3 | Throttle lever | Existing Helm lever on a floor pedestal, beside the pilot | (1.35, -22.4) | 0.3 x 0.3 x 1.0 | existing |
| 4 | Four station chairs (rev 2) | Fixed swivel seats on posts with belts and armrest controls, one row 1.0 m aft of the stations, all facing fore: **pilot** (-0.8, -22.3) and **co-pilot** (0.8, -22.3) at the helm; **star map seat** (-1.9, -22.1) behind bank 5; **planner seat** (1.9, -22.1) behind bank 6. Seats the 4 players the GDD allows | as listed | 0.55 x 0.55 x 1.1 each | base posts only |
| 5 | Star map bank | Existing console bank, new model: big CRT, keys, switch bank | (-2.3, -23), yaw 25° | 1.6 x 0.8 x 1.0 | existing box |
| 6 | Planner bank | Existing bank: wide CRT, fader strip, knobs, hazard-stripe lever plate | (2.3, -23), yaw -25° | 1.6 x 0.8 x 1.0 | existing box |
| 7 | Holo table | Octagonal chart table on a plinth: lipped edge, glowing grid top, small control pad. Ambient system hologram, no new mechanic | (0, -26.4) | 1.8 x 1.8 x 0.95 | box |
| 8 | Port wall console | Window-sill console run: 2 CRTs, key rows, switch banks, under the window | edge 1, z -18.4 to -21.6 | 3.2 x 0.45 x 0.95 | box |
| 9 | Starboard wall console | Mirror of 8 | edge 7 | same | box |
| 10 | Port fore console | Short run under the edge 3 window, one CRT, patch panel | edge 3 centre | 2.0 x 0.45 x 0.95 | box |
| 11 | Starboard fore console | Mirror of 10 | edge 5 | same | box |
| 12 | Nose scanner/comms station (rev) | Low console along the nose, 1.0 m max so the canopy stays clear: central CRT in a bezel, switch banks, guarded emergency jump lever (hazard plate, red tip). Jump lever is **visual only** until that feature exists | (0, -29.2) | 3.0 x 0.5 x 1.0 | box |
| 13 | (removed in rev 2) | Jump seats dropped: the four station chairs (4) seat everyone | - | - | - |
| 14 | Aft wall console + shelf (rev) | Standing crew console (CRT, switch bank) with an open shelf above it (binders, mug, plant), port of the door | (-2.9, -14.3) | 1.6 x 0.45 x 2.0 (console 1.0) | box |
| 15 | Suit locker / storage cabinet | Tall lockable cabinet with finger pockets and a vent, starboard of the door | (2.9, -14.3) | 1.2 x 0.5 x 2.1 | box |
| 16 | Door frame + hatch rim (rev) | Cut-corner (octagonal) bulkhead frame around the existing door opening, seal, status light | (0, -14) | 2.2 x 0.3 x 2.7 | none (existing opening) |
| 17 | Wall pipe runs | 8-sided pipes with clamp rings along both side walls, risers at the aft corners; cable bundles | walls, y 3.0 to 3.4 | run along walls | none |
| 18 | Ceiling kit | Rib beams every 3 m, cable tray, a duct box over the nose, the three existing cage lamps | y 4.4 to 5.0 | - | none |
| 19 | Strip lights (rev) | Teal tube lights along the ceiling (concept sheet) and under the lower windows (emissive, cool) | along edges 1 to 3, 5 to 7 | 0.04 high | none |
| 20 | Floor kit | Chamfered plates with bolts, painted walkway guide strips from door to helm and around the table, grating vent, a floor cable table → wall | floor | - | none |
| 22 | Overhead lockers (new) | Rows of panelled storage lockers above head height along the aft side walls and aft wall, above the window line (concept sheet) | edges 0 and 1, aft wall, y 2.7 to 3.5 | 0.4 deep x 0.8 high | none (above head) |
| 21 | Bridge sign | Plate behind `BridgeTag` over the door | (0, 2.95, -14.12) | 1.4 x 0.05 x 0.3 | none |

Small clutter (mug, binders, pinned notes, a plant) is placed from existing props and counts under 5, 8, 14.

## 4. Check against the concept images
- 01: curved consoles under the windows (8 to 11), central holo table (7), CRT clusters with keys and levers (2, 5, 6, 8 to 12), pipes and cables overhead (17, 18), hexagonal window frames (1), duct box top right (18), floor cable (20).
- 02: holo table with planets (7), big planner screen right (6), twin throttle levers and hazard-stripe lever (3, 6, 12), CRT in a bezel at the nose (12), switch banks (2, 5, 6).
- Cabin refs: shelves, cabinets with finger pockets, mug, plant (14, 15).
- Not in the images but needed: seats (4, 13), door frame (16).

## 5. Open choices for Michael
1. Pilot chair in front of the helm (4): adds a real seat; its post collides, so check the helm approach prompt range.
2. Emergency jump lever (12): visual only for now?
3. Holo table (7): ambient decoration now; later it could show the star map.

## 6. Revision after Michael's concept sheet (4 angles, 2026-12-16)
Treated as inspiration only (it is outlined and cartoon; our style is soft painted, no outlines). What it changed:
- **Two chairs** (4) instead of one, both behind the helm console, flanking the centreline; the holo table stays in front of the helm.
- **Canopy glazing:** the sheet shows a wide sloped canopy with diagonal struts. The window spec is fixed by PR 116, so by default the shell frames the existing windows with the same strut look. **Open choice A/B:** (A) keep the spec; (B) add a lower nose window on edge 4 (3.2 m wide, sill 1.0), which changes `WINDOWS`, the hull window wells and `test_ship_hull.py`. Row 12 is already kept 1.0 m tall so B works.
- **Overhead lockers** (22), **ceiling strip lights** (19), **octagonal door frame** (16), **walkway guide strips** (20), **aft wall console** (14) added or reshaped.
- Kept: central table, side consoles under side windows, storage cabinets, rear door.

## 7. Revision 2: four seats (Michael: up to 4 players must be able to sit at the helm)
| Seat | Station | Tied to the station? | Position (x, z) |
|---|---|---|---|
| Pilot | Helm | Visual only for now; the helm is still used standing | (-0.8, -22.3) |
| Co-pilot | Helm (throttle side) | Visual only | (0.8, -22.3) |
| Star map seat | Star map bank | Visual only; console focus camera unchanged | (-1.9, -22.1) |
| Planner seat | Planner bank | Visual only | (1.9, -22.1) |
- Seat row spans x ±2.2: 1.3 m walkways at each side wall, and a 1.05 m aisle between the two helm chairs (still above the 1.0 m minimum) for door-to-table access.
- Collision: each chair is a small base-post box only (0.35 x 0.35), so players can slide past the seat backs; the existing console boxes are unchanged.
- Check at build time: the helm and console "approach" prompts (range 1.6 m) still trigger when standing beside a chair.
- Later (not now): sitting down as a player action, which would be a new mechanic and needs the GDD first.

## 8. Revision for Michael's blueprint ("Multi-crew helm / bridge", option A, awaiting approval)

Not approved yet. No hull or layout change until he says so.

**Envelope.** 9.4 m long, 7.2 m beam, 3.1 m high (was 15.5 x 8 x 5). Keep the aft wall where it is (z = -14) so corridor joins stay; the nose ends at about z = -23.4 instead of -29.5. This replaces the PR 116 nose outline.

**Top-down sketch:** `docs/art/bridge_room/blueprint_layout.png` (local frame: aft wall z = 0, nose z = -9.4, +x = starboard).

| Zone | Object | Position (x, z) | Notes |
|---|---|---|---|
| Nose | Pilot station (helm) | (0.85, -8.5) | wraparound console, reuses the helm model's parts, keeps the drive controls |
| Nose | Co-pilot / shields station | (-0.85, -8.5) | read-out and shield controls |
| Nose | Pilot seat, co-pilot seat | (0.8, -7.2), (-0.8, -7.2) | seats 1 and 2 |
| Bulkhead | Access bulkhead, 1.8 m door | z = -5.5 | separates nose from aft section |
| Aft, starboard | Sensor and scanner console | (3.1, -5.0) | takes the star map |
| Aft, starboard | Systems and power console | (3.2, -2.6) | read-out only; reactor controls stay in Engineering |
| Aft, port | Tactical / comms console | (-3.1, -5.0) | |
| Centre | Holo table | (0, -3.0) | decoration |
| Aft corners | Crew seats 3 and 4 | (2.85, -1.15), (-2.85, -1.15) | four seats in total |
| Aft wall | Airlock doors to planning room | (0, 0) | 1.8 m wide, hazard striping |

Open choice: where the existing Time and Fuel Planner station goes (blueprint puts planning in the next room).
Rules unchanged: collision separate from visuals, parts looked up by name, required-parts test per prop.

## 9. Wall-by-wall plan (replaces the placement table in section 8; awaiting approval)

Michael's feedback: props placed one by one in an empty room is wrong. Every wall is a continuous run of modular bays that join edge to edge, leaving only the door and window openings. Only the holo table and the four seats stand free.

Beam and nose width now follow the blueprint drawing (5.0 m beam, 1.6 m flat nose); see BLUEPRINT_CHECK.md. Source of truth: `tools/blender/bridge_walls_plan.py` (bay table, adds up to each wall's length, checked). Images: `walls_topdown.png`, `walls_elevations.png` in `docs/art/bridge_room/`.

Rules: consoles 1.0 m high with screens above to 1.5 m; tall machine banks 1.9 m; overhead lockers 1.95 to 2.6 m over every run; strip light at 2.8 m; pipe run and cable tray 2.9 to 3.1 m. Bays are 0.6, 0.9 or 1.2 m wide with the same trim and plinth, so any two neighbours join. Seat bays hold a shallow harness panel behind each crew seat.

Open: aft bulkhead corner strip z -6.0 to -5.5 needs a filler panel; the existing Time and Fuel Planner becomes the plotting desk on the port wall unless Michael prefers it in the next room.

## 10. As built (wall bays)

Michael approved the wall plan (7.2 m beam, "good for an MVP") and said everything must feel handcrafted, with no copy-pasted detail.

- Shell: `tools/blender/ship_bridge_spec.py` (9.4 x 7.2 x 3.1 m, canopy glass on the slopes and nose). The hull canopy block was shortened to match.
- Bays: `tools/blender/make_bridge_bays.py` builds 32 separate models (`prop_bridge_bay_<run>_<n>.glb`), one per bay of `bridge_walls_plan.py`. Detail (gauges, breakers, lamps, sliders, vents, screens, doors, labels, pipes, cables, valves, desk props, locker doors) is drawn per bay from a pool by seed, and a bay is rebuilt until its detail differs from its neighbours (worst neighbour similarity 0.15 on a 0 to 1 scale; the build fails above 0.39). No two bays share a model (GUT test).
- Placement and collision: `bridge_layout.py` writes `data/ship/bridge_props.tres` (visual and collision are separate nodes). Stations keep their nodes in `ship.tscn`: helm at the nose, star map on the port wall, planner on the starboard wall.
- Not done: the blueprint's two stools, red extinguisher lockers, hazard stripes beside the door, the floor grating strip, and a holo table at 1.0 x 1.4 m (the existing model is 1.8 x 1.9 m). The canopy slopes leave 1 m of open wall beside the helm.

## 11. Reference-fidelity check against CONCEPT ART 17 (blueprint v2) and 14

Read from `docs/art/reference/17_CONCEPT_*` and `14_*`; sketch: `docs/art/reference/target-art/helm_sketch_v2.png`.

| Seen in the concept | Current build | Change |
|---|---|---|
| Pilot and co-pilot side by side on a stepped platform, centre pedestal with throttle and flip-guard Jump lever | Seats at x +/-0.7 on flat floor, no pedestal | Platform +0.2 m, pedestal with jump lever |
| Consoles wrap each seat along the nose and slopes, flush glass panels, angled desk, no CRT boxes | One boxy-ish 1.6 m nose console plus slope bays | Rebuild nose and wing consoles as wrap units with flush glass |
| Bulkhead is two short stubs with a very wide opening | 1.8 m door in a full bulkhead with bays | Open it to about 4.8 m |
| Sensor and comms alcove (port), power and shields alcove (starboard), recessed in angled ribs, 45 degrees inward, a seat each | Star map and planner stations on the side walls | Star map and planner leave the bridge; the two alcoves replace them |
| Holo table on the centreline, wide lanes, two stools | Table there, no stools | Keep, add stools |
| Aft wall lockers and machine bays, door | Done | Keep, re-detail |
| Ceiling pipes, strip lights, grating and hazard lines on the floor | Partly | Add grating and hazard lines |

Planning room: star map and planner must move there, but `ship_layout.tres` has no planning room (rooms: bridge, galley, engineering, cargo, corridors). Decision needed for where they go until it exists.
