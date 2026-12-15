# Status

*Updated: 2026-12-15 · Done lines and decisions are files of their own (`docs/done/`, `docs/decisions/`); the project manager rewrites Current milestone and Next (docs/WORKFLOW.md "End of every task").*

## Current milestone

**M2 — Bridge: Flight, Star Map & Time/Fuel Planner:** in progress. The
flight core is done (PR #11): take the bridge helm and fly the ship in real
time, 6 degrees of freedom, Newtonian with flight assist, through a
placeholder asteroid field, burning propellant, with collisions and hull
damage. The flight model is a **proposal for Michael** to try and tune
(`docs/FLIGHT_MODEL.md`). Still to build in M2: holo star map, system
countdown, Time & Fuel Planner, scans, fast travel, emergency jump lever.
Plan: `docs/PLAN.md`.

## Done

Milestones: M0 done (PR #3), M1 done (PR #6), M2 in progress (flight core,
PR #11). One file per merged task in `docs/done/`, named
`<date>-pr<number>-<topic>.md`; `ls docs/done` lists them in order
(`docs/WORKFLOW.md` "End of every task").

## Next

1. **M2, rest of the milestone (#14),** split into backlog items (build order in
   #14): first #69 star system data, #71 console focus and #79 floating
   origin; then #70 clock and countdown; then #72 star map, #73 planner, #74
   scan, #78 helm CRT readout; then #75 fast travel, #76 jump; #77 QA bot
   scenario last. `ShipFlight` (ship pose, velocity, fuel) and `HelmControl`
   are the hooks to build on.
2. **Verify the confirmed PC min-spec (#28)** (GTX 1060 6 GB / RX 580, 1080p at
   30–60 fps, `docs/PERFORMANCE.md` §1) by profiling on a real min-spec machine.
   Still open: Steam Deck, and whether any console tier (§8) is wanted. The
   exterior is a second full-resolution 3D render updated every frame; measure
   it on min-spec and add a resolution scale if needed.
3. **Stress tests ST1 (2 km² Landing Zone, #24), ST2 (4-player network, #25) and ST3
   (The Nothing in the space view, #26)** from `docs/PLAN.md`: M1 is merged, so all
   three can start now.
4. Player movement is owned by its peer and interactables by the server; M7
   adds replication (player transforms, `Interactable.state` on join) and
   sends the flight state to clients (the server already runs `ShipFlight`
   from the pilot's input).
5. **Helm follow-ups:** restyle the helm readout as light CRT text on dark
   glass; add a floating-origin re-centre (the ship's universe position and
   `FlightBody` are single precision and grow without bound; at 1,000 km a
   1 m/s drift no longer moves the ship). Also replace the debug flight panel
   (ship state in the corner HUD, a tuning-only exception to docs/UX.md) with
   the diegetic helm screens.
6. Ship props in `scenes/ship/ship.tscn` and the walkthrough test's waypoints
   use absolute interior coordinates: only the shell follows
   `ship_layout.tres`. Moving or resizing a room means moving its props too.
7. When PR #5's modular kit replaces greybox parts, keep one hatch door
   (`ship_door_2m` or `prop_hatch_door`) and delete the other.
8. Visual pass on the greybox when final ship art starts (the greybox is
   generated from data, so the layout can still change cheaply).

## Open questions

From `docs/PLAN.md` §6 (still open unless noted). Each open one is a `type:decision` issue (#27–#39); close the issue when it's decided.

1. ~~CLAUDE.md GDD section numbers~~ decided (`docs/decisions/`): CLAUDE.md cites Section 5 (Scope Guardrails) and Appendix A.
2. ~~Godot version~~ decided (`docs/decisions/`). Renderer: Forward+ for now; PC min-spec decided (`docs/PERFORMANCE.md` §1); Steam Deck open.
3. Networking backend (ENet vs Steam), host migration.
4. Target platforms and min-spec: PC first, mobile out, consoles a maybe (decided by Michael); min-spec decided: GTX 1060 / RX 580, 1080p at 30–60 fps (`docs/PERFORMANCE.md` §1).
5. Combat: leaning slower-paced FPS (GDD §4); whether, against what, weapons and pacing still open.
6. Vehicles (the rover in `docs/art/05`)?
7. Who rigs and animates suited crew?
8. Star Command's role; the expedition's end goal.
9. Team, budget, timeline.
10. ~~Cloud sessions can't push `.blend` files through LFS~~ resolved: `lfs.github.com` is reachable now; M1 pushed `prop_ship_interior_kit.blend` through LFS.
11. The ship layout (rooms in a fore-to-aft line, room sizes, hatch placement) is Claude's greybox proposal, not a GDD decision. Review it in play before M5 builds systems into it.
12. Drop ship docking: M1 only reserves a marked floor area in the cargo bay; how it docks is still open (PLAN Open Question 14).
13. Caught by The Nothing / proximity steering (PLAN Q12): escape is real-time flying (decided, `docs/decisions/`); still open: how control degrades, what "near" means, escape costs, what losing the ship means for the run. Deferred to M9 (decided, `docs/decisions/`); in M2 the countdown at zero ends the run with a placeholder.
14. Architecture questions the GDD doesn't settle (network backend, floating origin, session autoload, save format, Landing Zone loading, event bus, game clock): `docs/ARCHITECTURE.md` §9, A1–A8 (A2, where M2 flight code lives: ADR 0009, `systems/flight/`).
15. Flight feel (docs/FLIGHT_MODEL.md): Newtonian with flight assist and every number in data is Claude's proposal; Michael to fly it and tune or redirect (default assist on with drift cancel, 400 m/s assist cap, mouse as a spring-back virtual stick).
16. Agent sessions can't read third-party action repos (#65). The pinned actions' `action.yml` files are snapshotted in `tools/ci/actions/` (`docs/REPO.md` §3); Michael to decide whether the environment may also read public action repos read-only (for their code and READMEs).

## Action points

From town halls (`docs/PROCESS.md` §6): rework to avoid, each with an owner.
December 2026 town hall (`docs/retro/2026-12-town-hall.md`), approved by
Michael on 2026-12-15; one issue each, #52–#65:

* A1 #52 done (PR #84): Done lines and decisions are one file each (`docs/done/`, `docs/decisions/`); only the PM rewrites Next.
* A2 #53 done (PR #84): merge-order list in issue #83, `docs/PROCESS.md` §4.7.
* A3 #54 done (PR #90): nightly Workflow health job, `docs/REPO.md` §3.
* A4 #55 done (PR #84): `docs/PROCESS.md` §3.4.
* A5 #56 each process rule stated once (lead developer).
* A6 #57 brief templates (project manager).
* A7 #58 done (PR #90): superseded runs pass `CI result` with a notice, `docs/REPO.md` §3.
* A8 #59 done (PR #84): `docs/WORKFLOW.md` step 3.
* A9 #60 deferred findings filed as issues (project manager, developers).
* A10 #61 pause and key-conflict invariants in the bot harness (QA lead).
* A11 #62 done (PR #66): #69–#79.
* A12 #63 digest posted; Michael decided items 1–3, items 4–14 wait for him.
* A13 #64 process budget until M2 ships: decided, `docs/decisions/2026-12-15-town-hall-action-points-a1-a14.md`.
* A14 #65 done (PR #90): After-merge check (`docs/REPO.md` §8) and `action.yml` snapshots in `tools/ci/actions/`; read access to public action repos waits for Michael (Open questions 16).

## Key decisions

One file per decision in `docs/decisions/`, named
`<date>-<topic>.md`, each with the date and who decided; `ls docs/decisions`
lists them in order and `head -qn1 docs/decisions/*.md` prints their titles. Michael's decisions and agents' proposals open for
review are both there (`docs/WORKFLOW.md` "End of every task").
