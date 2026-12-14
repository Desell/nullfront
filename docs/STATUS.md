# Status

*Updated: 2026-12-14 · Update in each task's PR, written as it reads after merge (see docs/WORKFLOW.md).*

## Current milestone

**M1 — Ship Interior & First-Person Movement:** done (PR #6). The game boots
into the 4-room ship: walk, sprint, crouch, jump and climb; open hatches,
flip breakers, pull the drive lever, turn the coolant valve, hold for the
cargo floodlights; stars stream past the viewports while the interior stays
perfectly still. `tests/unit/test_m1_walkthrough.gd` plays the "done when".
Next milestone: **M2 — Bridge: Flight, Star Map & Time/Fuel Planner**.
Plan: `docs/PLAN.md`.

## Done

* GDD and CLAUDE.md (initial commit).
* Art direction, GDD Appendix A + `docs/art/` references (PR #1).
* Project plan, `docs/PLAN.md` (PR #2).
* M1, Ship Interior & First-Person Movement (PR #6): data-driven ship greybox (`data/ship/ship_layout.tres` → `ShipGreybox`) with Bridge, Quarters & Galley, Engineering & Reactor Bay, Airlock/Cargo/Armory, corridors, hatches, crawlway, catwalk and ladder; first-person controller; server-authoritative interactables (press, toggle, hold, valve) with breakers → power circuits → lamps and drive lever; decoupled exterior universe rendered behind viewport glass; Blender props kit (15 props, `art/blender/props/`); HUD (prompt, hold bar, F3 debug, Esc pause); walkthrough test and screenshots (`docs/screenshots/m1-*.png`).
* M0, Foundations & Pipeline (PR #3): Godot 4.8 project and layout, palette JSON + flat-shaded materials, Blender export script with validation and test cube, palette import plugin, input map, test bay scene, GUT + Blender tests, CI (LFS pointer check, Blender export, import, tests, boot, Linux/Windows export), Blender sources in `art/blender/`, credit-saving workflow docs.

## Next

1. **M2:** helm controls → orbital moves, holo star map, system countdown,
   Time & Fuel Planner screen, scans, emergency jump lever. The drive lever
   and `ExteriorView` (ship pose + speed) are the hooks to build on.
2. **Set a min-spec target** (still open from M0/M1). The exterior is a second
   full-resolution 3D render updated every frame; measure it on min-spec and
   add a resolution scale if needed.
3. Player movement is owned by its peer and interactables by the server; M7
   adds replication (player transforms, `Interactable.state` on join) and
   makes the exterior ship pose server-owned. Also for M7: the drive lever's
   "no power" refusal is a server-only signal; make it replicated feedback.
4. **M2 helm pass:** replace or rename the M1 placeholder "drive lever" (the
   GDD has flight controls and an emergency jump lever), restyle the helm
   readout as light CRT text on dark glass, and add a floating-origin
   re-centre for `ExteriorView` (the ship's universe position grows without
   bound and the star dust wraps in single precision).
5. Ship props in `scenes/ship/ship.tscn` and the walkthrough test's waypoints
   use absolute interior coordinates: only the shell follows
   `ship_layout.tres`. Moving or resizing a room means moving its props too.
6. When PR #5's modular kit replaces greybox parts, keep one hatch door
   (`ship_door_2m` or `prop_hatch_door`) and delete the other.
7. Visual pass on the greybox when final ship art starts (the greybox is
   generated from data, so the layout can still change cheaply).

## Open questions

From `docs/PLAN.md` §6 (still open unless noted):

1. CLAUDE.md cites "Section 5 (AI-First Production Guardrails)" and "Section 6 (Scope Guardrails)"; the GDD has Scope Guardrails as Section 5 and no AI-First section.
2. ~~Godot version~~ decided (below). Renderer: Forward+ for now; min-spec / Steam Deck target to set in M1.
3. Networking backend (ENet vs Steam), host migration.
4. Target platforms and min-spec.
5. Combat: any, and against what?
6. Vehicles (the rover in `docs/art/05`)?
7. Who rigs and animates suited crew?
8. Star Command's role; the expedition's end goal.
9. Team, budget, timeline.
10. ~~Cloud sessions can't push `.blend` files through LFS~~ resolved: `lfs.github.com` is reachable now; M1 pushed `prop_ship_interior_kit.blend` through LFS.
11. The ship layout (rooms in a fore-to-aft line, room sizes, hatch placement) is Claude's greybox proposal, not a GDD decision. Review it in play before M5 builds systems into it.
12. Drop ship docking: M1 only reserves a marked floor area in the cargo bay; how it docks is still open (PLAN Open Question 14).

## Key decisions

| Date | Decision | By |
|---|---|---|
| 2026-12-14 | Godot **4.8-stable** (latest stable, released 2026-12-10), Forward+ renderer, Jolt physics | Claude (M0), open for review |
| 2026-12-14 | Palette lives in one JSON shared by Blender and Godot; materials are generated from it | Claude (M0) |
| 2026-12-14 | Flat shading is done in the shader (face normals from derivatives), not by mesh normals | Claude (M0) |
| 2026-12-14 | All Blender sources are committed to the repo in `art/blender/`, `.blend` via Git LFS | Michael |
| 2026-12-14 | Required PR flow: developer PR → unbiased reviewer agent (runs game/tests) → developer answers every finding → Michael merges | Michael |
| 2026-12-14 | Credit-saving workflow: small commits, `/clear` between tasks, STATUS.md updated every task | Michael |
| 2026-12-14 | Interior/exterior decoupling: interior never moves; universe renders in its own `World3D` from a camera mirroring the player's, shown through viewport glass at screen UVs | Claude (M1), open for review |
| 2026-12-14 | Interactables are server-authoritative (clients send requests; server validates range and broadcasts state); player movement is owned by its own peer | Claude (M1), open for review |
| 2026-12-14 | Ship interior layout is data (`ShipLayout` resource); the greybox shell is generated from it at load, never saved in the scene | Claude (M1) |
| 2026-12-14 | New palette entry `star_white` (group `space`) for stars | Claude (M1) |
| 2026-12-14 | Unit tests with GUT 9.7.1 (vendored in `addons/gut/`); Blender tests use the `bpy` 5.3.1 module | Claude (M0) |
