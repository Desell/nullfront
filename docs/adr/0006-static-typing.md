# ADR 0006: Static typing required; typing warnings are errors

* **Status:** Proposed (2026-12-14)
* **Owner:** lead developer
* **Decided by:** Michael (pending: set to Accepted once he confirms, PR #42)

## Context

Typed GDScript catches mistakes at load time, runs faster and makes code
readable for the next agent. Most M0/M1 code was typed by habit, but 30
for-loop variables and some helpers were not, and nothing checked it.

## Decision

* Every variable, constant, parameter, return value and for-loop variable
  has a static type, written or inferred with `:=` from a typed value.
* `project.godot` `[debug]` makes these GDScript warnings errors:
  untyped declarations, unassigned and unused variables and parameters,
  unused private members and local constants, shadowing, unreachable code,
  standalone expressions, incompatible ternaries, narrowing conversions,
  enum/int mix-ups, deprecated keywords, confusable identifiers, redundant
  await and constant asserts. Unsafe property/method access, unsafe casts
  and arguments, and missing `await` stay warnings (they flag duck typing
  that is sometimes needed). Vendored GUT is excluded.
* `tools/godot/check_scripts.gd` compiles every project script in CI, so
  tools no test loads are covered too.

## Consequences

Untyped code doesn't load, in the editor or in CI. Loops over untyped
arrays or dictionaries need an explicit type (`for id: StringName in ids:`).
Code that must use duck typing casts with `as` and checks for null.
