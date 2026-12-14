# ADR 0008: Signals up, calls down; no event bus; autoloads only by ADR

* **Status:** Proposed (2026-12-14)
* **Owner:** architect
* **Decided by:** Michael (pending: set to Accepted once he confirms, PR #42)

## Context

Godot projects often slide into many autoload singletons and a global
event bus. Both make dependencies invisible to `architecture.json`, make
scenes impossible to test alone, and hide who owns replicated state. The
project has no autoloads today; `main.gd` wires modules together.

## Decision

* A node calls methods on nodes it owns (children, or nodes given to it
  through `@export` / `bind()`), and emits signals for its owner to hear.
  It never searches up the tree.
* Cross-module wiring happens in the composition root (`systems/boot`) or
  in the scene that owns both sides.
* No global event bus for gameplay.
* No autoload without an ADR that says why a node under `main` won't do,
  what state it owns and who has authority over it. Expected candidates:
  a network session service (M7) and player settings.

## Consequences

Scenes stay testable in isolation (tests instance them and call `bind()`).
Some wiring code in `main.gd` grows; when it gets large, split it into
per-area wiring nodes under `boot`, not into autoloads.
