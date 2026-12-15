# Project Nullfront — Engineering & Design Rules

Before implementing any feature, scene, shader, or Blender asset, read and follow our Game Design Document:
@docs/GDD.md

## Read this first: engineering standards (all code, scenes, data, tooling)
- Run `tools/setup_dev.sh` once per clone/session (pinned linters + pre-commit hook); run `tools/lint.sh` (`--fix` formats) before every push.
- Code follows docs/CODING_STANDARDS.md: static typing everywhere (untyped code doesn't compile), signals up / calls down, server-owned shared state with visuals from state, `push_error` + `return` (never `assert`) for guards, no hard-coded content or keys, tests for every behaviour.
- Structure follows docs/ARCHITECTURE.md: modules in `systems/` only use what `tools/ci/architecture.json` allows; new modules or rule changes need an ADR (docs/adr/README.md).

## Key Architectural Rules
- Follow the GDD's Appendix A (Hard-Surface Only): hard-surface geometry only, no organic creature sculpting.
- Follow GDD Section 5 (Scope Guardrails): do not implement cut features.
- Follow the GDD's Art Direction appendix and match the reference images in docs/art/: faceted low poly, flat-shaded, with its palette and lighting.
- All 2D graphic design (menus, HUD, UI, splash, signage) follows the logo standard in docs/BRANDING.md.
- Blender files are always committed to the repo: sources in `art/blender/`, exports in `assets/models/` (see docs/BLENDER_PIPELINE.md).

## Working Workflow (saves credits; details in docs/WORKFLOW.md)
- Start by reading docs/STATUS.md; read only the other files the task needs.
- Commit small and often, with clear messages.
- One task per session; when it is done, suggest `/clear` before the next.
- Before a task's PR is final, add its Done line and decision files (docs/WORKFLOW.md "End of every task").

## PR Flow (required; details and reviewer checklist in docs/WORKFLOW.md)
- Developer opens the PR; a separate unbiased reviewer agent (no access to the developer's reasoning) reviews it, running the game/tests when behaviour changed. Trivial doc edits get a shorter check instead (docs/PROCESS.md §6).
- Reviewer posts findings as PR comments only: never approves, merges or edits the branch.
- Developer replies to every finding with the fix or the reason it isn't fixed. Michael merges, or the merger agent does under his standing approval once a PR meets the readiness bar (docs/PROCESS.md §5).
- Which reviewers a PR needs (by what it touches), roles, the board and Definition of Ready/Done: docs/PROCESS.md.

## Project Quick Reference
- Engine: Godot 4.8-stable (pinned in `.godot-version`). Setup, layout and commands: README.md.
- Repo settings, branch rules, CI, LFS, PR titles (`<Scope>: <summary>`) and releases: docs/REPO.md.
- Tests: `godot --headless -s res://addons/gut/gut_cmdln.gd`; Blender: `python -m unittest discover -s tools/blender/tests`.
