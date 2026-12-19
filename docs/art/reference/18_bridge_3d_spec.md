# Nullfront 4-Player Bridge / Helm 3D Spec (from Michael; supersedes earlier 9.4 x 7.2 size)
Images: 18_CONCEPT_bridge_1m_grid_blockout.png (top/side/front orthographic), 19_CONCEPT_bridge_kit_pieces.png (six kit pieces). CONCEPT ART.

Scale: 1 Blender unit = 1 m, exported .glb for Godot 4. Axes in Blender: +Y forward (toward canopy), -Y aft (toward bulkhead door), +Z up, X: -X port, +X starboard.
Shading: flat-shaded low poly (shade_flat), single-segment 45 degree bevels 0.03-0.06 m, no smooth shading, no standalone CRT boxes (all displays are flush-inset planes with emissive materials).

Room: total interior length Y 9.0 m (Y=0 at aft bulkhead door to Y=+9.0 at canopy tip).
- Aft corridor and bulkhead zone Y 0-2 m, width 6.0 m.
- Mid-bridge tactical zone Y 2-6 m, width 6.0 m.
- Forward flight deck (tapered wedge) Y 6-9 m, tapers from 6.0 m to 2.8 m nose width.
- Interior height 3.2 m floor to ceiling (2.6 m clear under ceiling ribs).
- Forward platform step +0.25 m above main deck, Y 6.0-8.2 m.
- Min walkway clearance 1.4 m each side of the holo table (0.8 m player capsule).

Kit assets in assets/models/bridge/:
1 bridge_hull_rib.glb: wall/ceiling arch rib 0.4 m thick, 45 degree upper corners, recessed ceiling strip light slot.
2 bridge_canopy_frame.glb: faceted front window frame Y 6.2-9.0 m, sloped upper panes 35 degree pitch plus angled lower sightline panes.
3 bridge_console_angled.glb: base width 1.6 m, counter height 0.85 m, 45 degree display bezel (0.6 x 0.35 m flush emissive screen), lever/switch mounts. Instances: Pilot_Helm (X -1.1, Y 7.4), CoPilot_Drop (X +1.1, Y 7.4), Sensor_Array (X -2.4, Y 4.2, angled 45 deg inward), Power_Shields (X +2.4, Y 4.2, angled 45 deg inward).
4 bridge_flight_chair.glb: seat pan 0.48 m, total height 1.15 m, floor slide rails.
5 bridge_holo_table.glb: octagonal footprint 1.5 x 1.2 m, surface height 0.90 m, centred X 0, Y 3.8.
6 bridge_bulkhead_door.glb: beveled octagonal frame 2.2 m wide x 2.4 m tall at X 0, Y 0, clear opening 1.4 x 2.1 m.

Task: with Blender, generate the 6 .glb props at exact 1 m scale, then assemble the complete Bridge.tscn in Godot 4 with collision shapes and Marker3D interaction nodes for each of the 5 stations.
