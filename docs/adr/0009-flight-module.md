# ADR 0009: In-system flight lives in its own `flight` module

* **Status:** Accepted (2026-12-14)
* **Owner:** architect / lead developer
* **Decided by:** Michael (accepted with the merge of PR #11, 2026-12-14)

## Context

M2 adds real-time flight of the main ship (GDD §2 "Real Time by Default",
§3): a rigid-body flight model, the bridge helm, propellant, collisions with
asteroids and the steering hook for The Nothing (GDD §3, PLAN Q12).
ARCHITECTURE.md §9 A2 asked where it lives: in `exterior` (which shows the
ship's pose), in `ship` (which owns the helm console), or in a module of its
own. PR #11 builds it; docs/FLIGHT_MODEL.md explains the model.

## Decision

* Flight is a domain module, `systems/flight/`: `FlightModel` (data),
  `FlightBody` (pure, deterministic fixed-step integrator), `FlightInput`,
  `FuelTank`, `ObstacleField`, `ShipFlight` (runs the body on the server each
  physics tick, steering modifiers) and `HelmControl` (the helm interactable
  and pilot input).
* `flight` may use `art` and `interaction` (HelmControl is an Interactable).
  It does **not** use `ship` or `exterior`: anything it needs from them is
  pushed in by its users. Ship sets `ShipFlight.drive_powered` from its
  power grid; Main hands it the universe's `ObstacleField`.
* `ship` (helm screen, power wiring), `exterior` (pose for the universe
  camera, asteroid field as an `ObstacleField`) and `ui` (debug flight panel)
  may use `flight`.
* The ship's pose comes from `ShipFlight` (server-owned, ADR 0002);
  `ExteriorView.ship_transform` follows it, interpolated between ticks, and
  the interior stays at the origin (ADR 0003).
* Flight is not a Jolt body: a custom integrator gives bit-identical replay
  on one build and platform, no tunnelling, and no physics bodies against the
  performance budget (docs/PERFORMANCE.md).

## Consequences

* The flight model can be tested headless without a scene
  (`tests/unit/test_flight_model.gd`) and benchmarked
  (`tools/godot/bench_flight.gd`).
* Fast travel, the Time & Fuel Planner and jumps (rest of M2) draw from the
  same `FuelTank` and read `ShipFlight`; they belong to `ship` or a new
  module that may use `flight`, not the other way round.
* M7 replicates `FlightBody` state from the server; clients only send
  `FlightInput`.
* The floating-origin re-centre (ARCHITECTURE §9 A3) will touch `flight`
  (`FlightBody.position`, `ObstacleField`) and `exterior` together.
* Enforced by `tools/ci/architecture.json` and `tools/ci/check_repo.py`.
