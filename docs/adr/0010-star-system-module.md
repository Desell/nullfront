# ADR 0010: Generated star systems live in their own `star_system` module

* **Status:** Proposed (2026-12-15)
* **Owner:** architect / lead developer
* **Decided by:** Michael (merge of the PR for #69)

## Context

M2 needs a generated star system (PLAN M2, GDD §2 Phase 1, issue #69):
a star, planets with a biome, an orbit position and landing windows,
anomalies, and the countdown until The Nothing arrives, all built from a
seed so every peer gets the same system. The rest of M2 reads it: the
clock and countdown (#70), the star map (#72), the Time & Fuel Planner
(#73), scans (#74), fast travel (#75) and the jump (#76). The exterior
universe draws its planets.

None of the existing modules fits. `exterior` only draws the universe and
is local to each peer; `flight` flies the ship and must not grow content
data; `ship` is the interior. ADR 0009 already expected the M2 travel
features to land in "a new module that may use `flight`".

## Decision

* New domain module `systems/star_system/`, using no other module:
  * data classes `StarSystemRules` (every range, in
    `data/star_systems/generation_rules.tres`), `Biome` (`data/biomes/`),
    and the generated `StarSystem`, `PlanetData` and `AnomalyData`;
  * `StarSystemGenerator.generate(rules, seed)`, a pure function: the same
    rules and seed always give the same system. Rules are checked by
    `StarSystemRules.get_problems()` before generating; broken rules give
    `null` and an error naming the file.
* `exterior` may use `star_system` (data types only): `Universe.show_system()`
  hands the system to `SystemBodies`, which draws the star and planets and
  lights them from the star's position.
* The server owns the seed (ADR 0002). Peers share only the seed and each
  generates the system; in M2 `Main` (boot) picks it and keeps
  `current_system`. Who owns the current system once there is a clock and a
  jump is for #70 and #76 to settle, inside this module or `boot`.
* Positions are in universe space with the ship arriving at the origin, so
  the exterior, flight and the star map share one frame.

## Consequences

* The generator is tested headless without a scene for determinism, ranges
  and reachability (`tests/unit/test_star_system.gd`).
* This ADR also approves two dependencies the rest of M2 will add, each in
  `tools/ci/architecture.json` with the PR that first needs it, citing this
  ADR: `ui → star_system` (star map #72, planner #73), and a future travel
  module (fast travel #75, jump #76) using `star_system` and `flight`. That
  travel module itself still needs its own ADR (ADR 0005). Any other new
  dependency on `star_system` needs a new ADR.
* `star_system` doesn't use `flight`: anything that combines the system with
  the ship's flight (fast travel, jump spool-up) lives in a module that may
  use both, not here.
* Floating origin (#79, ARCHITECTURE §9 A3) shifts universe positions; the
  generated positions stay the source of truth and are offset when drawn.
* Enforced by `tools/ci/architecture.json` and `tools/ci/check_repo.py`.
