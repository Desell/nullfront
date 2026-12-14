# Status

*Updated: 2026-12-14 · Update this file at the end of every task (see docs/WORKFLOW.md).*

## Current milestone

**M0 — Foundations & Pipeline:** in review (pull request open on branch `claude/project-thread-d2l7gl`).
Plan: `docs/PLAN.md` (in PR #2, not merged yet).

M0 done-when: *a test cube modelled in Blender is exported by script, appears
flat-shaded in Godot in the correct palette, and CI is green on a PR.*
Locally all of this works; waiting for the first CI run on GitHub.

## Done

* GDD and CLAUDE.md on `main`.
* Art direction (GDD Appendix A + `docs/art/` references): PR #1, open.
* Project plan (`docs/PLAN.md`): PR #2, open.
* M0 (this PR):
  * Godot **4.8-stable** project (Forward+ renderer, Jolt physics), pinned in `.godot-version`.
  * Folder layout: `scenes/`, `systems/`, `assets/`, `data/`, `tests/`, `tools/`, `art/blender/`, `addons/`.
  * Palette from Appendix A in `assets/materials/palette/palette.json` (12 entries) and flat-shaded `.tres` materials.
  * Flat-shading shader `assets/materials/flat_shaded.gdshader`.
  * Blender export script with validation (`tools/blender/nullfront_export.py`), test cube, 12 Blender tests.
  * Godot import plugin that swaps `pal_*` materials for palette materials.
  * Input map: move, look (gamepad), jump, crouch, sprint, interact, interact_alt, flashlight, pause, debug_overlay.
  * Main scene: pipeline test bay (test cube + palette swatches).
  * GUT 9.7.1 with 15 tests; GitHub Actions CI: Blender export, Godot import, palette check, tests, boot smoke test, Linux + Windows export.
  * Blender sources live in the repo (`art/blender/`, Git LFS for `.blend`).
  * Credit-saving workflow (`docs/WORKFLOW.md`, CLAUDE.md section) and this file.

## Next

1. Merge PR #1 (art direction) and PR #2 (plan), then this M0 PR. Expect a small
   CLAUDE.md merge conflict with PR #1 (both add rules at the end); keep both.
2. Start **M1 — Ship Interior & First-Person Movement**: greybox of the 4 rooms,
   first-person controller, server-authoritative interactables, decoupled
   interior/exterior. Prove the moving-ship/no-jitter setup first.

## Open questions

From `docs/PLAN.md` §6 (still open unless noted):

1. CLAUDE.md cites "Section 5 (AI-First Production Guardrails)" and "Section 6 (Scope Guardrails)"; the GDD has Scope Guardrails as Section 5 and no AI-First section.
2. ~~Godot version~~ decided (below). Renderer: Forward+ chosen for now; min-spec / Steam Deck target still open.
3. Networking backend (ENet vs Steam), host migration.
4. Target platforms and min-spec.
5. Combat: any, and against what?
6. Vehicles (the rover in `docs/art/05`)?
7. Who rigs and animates suited crew?
8. Star Command's role; the expedition's end goal.
9. Team, budget, timeline.
10. Cloud sessions can't reach `lfs.github.com` yet, so they can't push new `.blend` files through LFS until that host is allowed in the environment's network settings.

## Key decisions

| Date | Decision | By |
|---|---|---|
| 2026-12-14 | Godot **4.8-stable** (latest stable, released 2026-12-10), Forward+ renderer, Jolt physics | Claude (M0), open for review |
| 2026-12-14 | Palette lives in one JSON shared by Blender and Godot; materials are generated from it | Claude (M0) |
| 2026-12-14 | Flat shading is done in the shader (face normals from derivatives), not by mesh normals | Claude (M0) |
| 2026-12-14 | All Blender sources are committed to the repo in `art/blender/`, `.blend` via Git LFS | Michael |
| 2026-12-14 | Credit-saving workflow: small commits, `/clear` between tasks, STATUS.md updated every task | Michael |
| 2026-12-14 | Unit tests with GUT 9.7.1 (vendored in `addons/gut/`); Blender tests use the `bpy` 5.3.1 module | Claude (M0) |
