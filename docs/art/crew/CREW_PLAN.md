# Crew character plan (draft for Michael, no modelling started)

References (CONCEPT ART, saved in `docs/art/reference/`): 22 male onboard, 23 female onboard (orthographic, height markers: measurements), 24 EVA suit spec (style and spec target).

## 1. Proportions from the height markers (metres)
| Landmark | Male 1.80 | Female 1.70 |
|---|---|---|
| Crown | 1.80 | 1.70 |
| Eyes | 1.60 | 1.52 |
| Chin | 1.50 | 1.42 |
| Shoulders | 1.40 | 1.35 |
| Elbows | 1.15 | 1.10 |
| Belt / waist | 1.00 | 0.96 |
| Crotch | 0.85 | 0.80 |
| Knees | 0.50 | 0.46 |
Heads are about 0.30 m (male) and 0.28 m (female) crown to chin, about 6 heads tall. Widths and depths are measured per view in pixels against these markers (each sheet normalised on its own, as in the img2model process). Both genders share one skeleton layout; the female is a scaled and re-proportioned variant (shorter legs-to-torso ratio, narrower shoulders, wider hips), not a second rig.

## 2. Part split (each part a named, swappable object, looked up by name in one place, with a test that all required parts exist)
- `helmet` (shell, visor as its own part so gold/opaque and clear can swap), `head` (indoor variant only, see conflict below)
- `torso` (suit chest, chest diagnostic panel as a part), `pelvis`
- `arm_upper_L/R`, `arm_lower_L/R`, `glove_L/R`
- `leg_upper_L/R`, `leg_lower_L/R`, `boot_L/R`
- Gear: `belt`, `pouch_L/R` (one pouch part, instanced), `knee_pad` (one part, instanced), `elbow_pad`, `shoulder_pad`, `backpack` (modular life-support: frame, tanks, thruster nozzles as sub-parts)
Repeats are ONE part plus instances (pouches, pads, boots mirrored), never copy-pasted. Male and female share part geometry for gear, boots, gloves, helmet shell and backpack; torso, pelvis and legs are per-gender.

## 3. Budget
`tools/perf/budgets.json`: `crew_` max 8,000 tris, 12 surfaces, 8 materials per .glb. Targets from the sheet: EVA male about 2,400, female about 2,350 tris. Onboard flight suit target to agree (about 2,000 to 3,000). The 12-surface cap means gear is merged by material in the exported character glb; swappable parts export as their own glbs (`crew_*`), assembled in Godot. Palette: the current palette has no suit-orange or visor-gold entry (nearest `amber`, `hazard_yellow`); adding entries needs a palette change, so it is a decision for Michael.

## 4. Rig readiness
One humanoid skeleton (pelvis, spine x3, neck, head, clavicle, upper arm, forearm, hand, thigh, shin, foot, toe) in A-pose as in the references. Hard-surface rule: each segment is a separate rigid piece parented to one bone, with joints as visible hard gaps or articulated rings (the EVA sheet already does this), so no skinning weights beyond 1.0 per piece are needed. Backpack, helmet and gear parent to bones as attachments. Origin at the feet, Z-up in Blender, 1 unit = 1 m, scale applied.

## 5. What applies from img2model (`img2model/PROCESS.md`)
- Orthographic input is a measurement job: use the front/side/back views directly, no camera fit; compare with the ghost overlay per view (ortho_compare idea).
- Structure first, parts later: body base (skeleton-aligned segments) first, then gear parts as named instances at anchors.
- Level 0 blockout (primitives) must pass the silhouette overlay before Level 1/2; compare every level item by item.
- Lock an approved base (params file plus approved geometry plus regression test) before adding gear.
- Generator plus params JSON, parts looked up by name with an existence test.
- Cockpit lessons that carry over: chunky forms over thin sticks; render a review sheet per part; check from all views and in the game camera.
Does not apply: camera fitting and region-mask scoring (no perspective images here).

## 6. Conflicts and open questions (for Michael)
1. GDD says crew are always fully suited and helmeted. Sheets 22/23 show uncovered heads with headsets. Treat 22/23 as the indoor flight-suit variant (bare head allowed?) or helmeted only?
2. 22/23 are 1.80 m and 1.70 m. Is that final player height?
3. Tools and pipeline (see the decision card).
