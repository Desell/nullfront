# ADR 0003: Interior fixed at the origin; the universe moves around it

* **Status:** Proposed (2026-12-14), recording the M1 decision (PR #6)
* **Owner:** architect
* **Decided by:** Michael (pending: set to Accepted once he confirms, PR #42)

## Context

GDD §3 "Ship Architecture" asks for a stable ship interior for smooth
multiplayer movement while the universe moves past the viewports. Moving
the whole interior through space would make physics on board jitter and
desync, and lose precision far from the origin.

## Decision

* The ship interior sits at the world origin and never moves. Players and
  props inside use ordinary physics.
* The universe lives in its own `World3D` inside a `SubViewport`.
  `ExteriorView` moves the ship through it and puts an exterior camera
  where the player's camera would be; viewport glass shows that render at
  the same screen pixels.
* Code that needs "where the ship is" reads `ExteriorView.ship_transform`
  (to become server-owned state, ADR 0002); nothing inside the ship reads
  universe coordinates.

## Consequences

The exterior is a second 3D render every frame (cost tracked in
docs/PERFORMANCE.md). The ship's universe position grows without bound; a
floating-origin re-centre is an open question (ARCHITECTURE §9, A3). Landing
the main ship (GDD Landing Tradeoff) will need a rule for when the interior
joins a planet's world; also open (A6).
