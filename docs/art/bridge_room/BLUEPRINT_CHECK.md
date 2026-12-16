# Blueprint check (Michael's "Multi-crew helm / bridge" image)

Checked the wall plan (`tools/blender/bridge_walls_plan.py`) against the blueprint.

| # | Observation in the blueprint | First plan | Now |
|---|---|---|---|
| 1 | Drawn hull is about 2:1 (9.4 m long, about 4.8 m wide at the drawing's scale), but the label says beam 7.2 m | used 7.2 m | **Conflict.** Plan now uses 5.0 m beam (the drawing). 7.2 m is one constant (`HALF`) away. Needs Michael's call |
| 2 | Taper runs from the nose all the way to the bulkhead; no straight wall in between | taper stopped 0.5 m short | Fixed: taper ends at the bulkhead |
| 3 | Flat nose front is about 1.6 m wide | 2.4 m | Fixed: 1.6 m |
| 4 | Pilot and co-pilot seats sit between sloped side consoles, with a centre pedestal between them | present | kept (centre pillar 0.2 m) |
| 5 | Bulkhead has a wide central opening, red wall lockers beside it, stools just aft of it | 1.8 m opening, no stools | opening 1.8 m, two stools added; red extinguisher lockers still to add as bay detail |
| 6 | Aft section is split into console alcoves by partition stubs | none | Fixed: two stubs per side |
| 7 | Holo table is about 1.4 m along the ship by 1.0 m across | 1.4 x 2.0 (swapped) | Fixed: 1.4 along, 1.0 across |
| 8 | Crew seats sit in the aft corners beside the airlock, with storage beside them | present | kept |
| 9 | Airlock doors with hazard stripes on both sides, centred on the aft wall | present | kept (stripes are bay detail) |
| 10 | Floor has a grating strip down the middle aisle and panel grid | not planned | to add to the floor design |
| 11 | Side sections: sloped glazing from sill to roof over the nose, lockers over the aft bays, teal strip lights along the top | elevations showed lockers on the slopes | Fixed: slopes show windows, lockers only on the aft section |

Not checked: the earlier concept sheet (two pilot chairs, holo table, canopy). Michael's other images are not in this thread's current context; the same check should be run on them when he points to them.
