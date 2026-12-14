# ADR 0004: Content is Resource data keyed by StringName ids

* **Status:** Proposed (2026-12-14), recording the PLAN ground rule and M1
* **Owner:** architect
* **Decided by:** Michael (pending: set to Accepted once he confirms, PR #42)

## Context

PLAN ground rules: "Items, biomes, planets, merits/flaws and modules are
Godot `Resource` files, not hard-coded." M1 did this for the ship layout and
power circuits. The M1 review found the limit: props and test waypoints at
absolute coordinates don't follow the layout data.

## Decision

* Each kind of content is a `Resource` class (`class_name`, typed
  `@export` fields, a `## doc comment`) in its module, with its `.tres`
  files under `data/<domain>/`.
* Every content entry has a stable `id: StringName`. Code, saves and the
  network refer to content by id, never by file path, node path or
  display name.
* Numbers a designer will tune (speeds, costs, timers) are `@export`ed or
  live in data, not buried as literals in logic.
* Generated output (greybox meshes, palette materials) is built from the
  data, never edited by hand; CI checks for drift where it can.

## Consequences

Adding content needs no code change. Each new domain adds a Resource class
and a `data/` folder. Enforced by review (lead developer checklist).
