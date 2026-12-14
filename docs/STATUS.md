# Status

*Updated: 2026-12-14 · Update in each task's PR, written as it reads after merge (see docs/WORKFLOW.md).*

## Current milestone

**M1 — Ship Interior & First-Person Movement:** not started.
M0 (Foundations & Pipeline) is done with PR #3: the Blender test cube is
exported by script, imports flat-shaded in the palette, and CI is green.
Plan: `docs/PLAN.md`.

## Done

* GDD and CLAUDE.md (initial commit).
* Art direction, GDD Appendix A + `docs/art/` references (PR #1).
* Project plan, `docs/PLAN.md` (PR #2).
* Performance budgets and checks: `docs/PERFORMANCE.md`, `tools/perf/budgets.json`, budget check on Blender export and in CI, scene profiler (`tools/godot/profile_scene.gd`) gated in CI on render counters, reviewer profiling step, stress tests ST1–ST3 in PLAN (PR #7).
* M0, Foundations & Pipeline (PR #3): Godot 4.8 project and layout, palette JSON + flat-shaded materials, Blender export script with validation and test cube, palette import plugin, input map, test bay scene, GUT + Blender tests, CI (LFS pointer check, Blender export, import, tests, boot, Linux/Windows export), Blender sources in `art/blender/`, credit-saving workflow docs.

## Next

1. **M1:** greybox of the 4 rooms, first-person controller, server-authoritative
   interactables, decoupled interior/exterior. Prove the moving-ship/no-jitter
   setup first.
2. **Confirm the proposed PC min-spec** (GTX 1660 class, 1080p 60 fps) in
   `docs/PERFORMANCE.md` §1, ideally by profiling on a real min-spec machine.
   Still open: Steam Deck, and whether any console tier (§8) is wanted.
3. **Stress tests ST1 (2 km² Landing Zone), ST2 (4-player network) and ST3
   (The Nothing in the space view)** from `docs/PLAN.md`: ST1 can start now in
   parallel with M1; ST2 and ST3 right after M1.
4. The M0 test bay is temporary: replace `scenes/main.tscn` with the ship in M1.
   `pause` is unbound in code; `debug_quit` (F10) quits the test bay.

## Open questions

From `docs/PLAN.md` §6 (still open unless noted):

1. CLAUDE.md cites "Section 5 (AI-First Production Guardrails)" and "Section 6 (Scope Guardrails)"; the GDD has Scope Guardrails as Section 5 and no AI-First section.
2. ~~Godot version~~ decided (below). Renderer: Forward+ for now; PC min-spec proposed in `docs/PERFORMANCE.md` (PR #7), to confirm; Steam Deck open.
3. Networking backend (ENet vs Steam), host migration.
4. Target platforms and min-spec: PC first, mobile out, consoles a maybe (decided by Michael); min-spec proposed in `docs/PERFORMANCE.md`, to confirm.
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
| 2026-12-14 | Required PR flow: developer PR → unbiased reviewer agent (runs game/tests) → developer answers every finding → Michael merges | Michael |
| 2026-12-14 | Credit-saving workflow: small commits, `/clear` between tasks, STATUS.md updated every task | Michael |
| 2026-12-14 | Platforms: mainly PC; mobile out; PS5/Xbox/Switch only a maybe, not targeted | Michael |
| 2026-12-14 | Performance budgets in `tools/perf/budgets.json`, enforced on Blender export and in CI; PC min-spec proposal (GTX 1660 class, 1080p 60 fps) | Claude, open for review |
| 2026-12-14 | Unit tests with GUT 9.7.1 (vendored in `addons/gut/`); Blender tests use the `bpy` 5.3.1 module | Claude (M0) |
