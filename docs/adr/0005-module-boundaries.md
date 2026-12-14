# ADR 0005: Modules in layers, dependencies checked by CI

* **Status:** Proposed (2026-12-14)
* **Owner:** architect
* **Decided by:** Michael (pending: set to Accepted once he confirms, PR #42)

## Context

All game code is in `systems/<module>/` folders, but nothing stopped a low
level module from reaching into a higher one, or game code from loading a
file under `tools/`, which is excluded from exported builds (PR #7 showed
how export filters and runtime paths can disagree).

## Decision

* Modules are grouped into layers: foundation (`art`), framework
  (`interaction`), domain (`ship`, `player`, `exterior`), presentation
  (`ui`), composition (`boot`, `dev`). Dependencies point down the layers.
* The allowed dependencies are listed in `tools/ci/architecture.json`;
  `tools/ci/check_repo.py` fails a PR that uses a module (by `class_name`
  or `res://` path) not in the list, adds a module that isn't listed, or
  makes anything depend on a composition module.
* Game code never references `res://tests/`, `res://tools/` or
  `res://addons/gut/`.
* A new module, or a new allowed dependency, needs an ADR.

## Consequences

The dependency graph stays acyclic and readable from one JSON file. The
class-name scan is a text match, so a comment or string naming another
module's class can trip it: comments are stripped, strings are not. In
that rare case, rename the string or record the dependency.
