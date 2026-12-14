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
* M0, Foundations & Pipeline (PR #3): Godot 4.8 project and layout, palette JSON + flat-shaded materials, Blender export script with validation and test cube, palette import plugin, input map, test bay scene, GUT + Blender tests, CI (LFS pointer check, Blender export, import, tests, boot, Linux/Windows export), Blender sources in `art/blender/`, credit-saving workflow docs.
* GDD design directions: Combat leaning (slower FPS) and Nothing proximity steering; PLAN updated (PR #4).

## Next

1. **M1:** greybox of the 4 rooms, first-person controller, server-authoritative
   interactables, decoupled interior/exterior. Prove the moving-ship/no-jitter
   setup first.
2. **Set a min-spec target** early in M1 (PLAN risk table asked for it in M0;
   moved here). Decide renderer (Forward+ now) and whether Steam Deck is a target.
3. The M0 test bay is temporary: replace `scenes/main.tscn` with the ship in M1.
   `pause` is unbound in code; `debug_quit` (F10) quits the test bay.

## Open questions

From `docs/PLAN.md` §6 (still open unless noted):

1. CLAUDE.md cites "Section 5 (AI-First Production Guardrails)" and "Section 6 (Scope Guardrails)"; the GDD has Scope Guardrails as Section 5 and no AI-First section.
2. ~~Godot version~~ decided (below). Renderer: Forward+ for now; min-spec / Steam Deck target to set in M1.
3. Networking backend (ENet vs Steam), host migration.
4. Target platforms and min-spec.
5. Combat: leaning slower-paced FPS (GDD §4); whether, against what, weapons and pacing still open.
6. Vehicles (the rover in `docs/art/05`)?
7. Who rigs and animates suited crew?
8. Star Command's role; the expedition's end goal.
9. Team, budget, timeline.
10. Cloud sessions can't reach `lfs.github.com` yet, so they can't push new `.blend` files through LFS until that host is allowed in the environment's network settings.
11. Caught by The Nothing / proximity steering (PLAN Q12): escape is real-time flying (decided below); still open: how control degrades, what "near" means, escape costs, what losing the ship means for the run.

## Key decisions

| Date | Decision | By |
|---|---|---|
| 2026-12-14 | Godot **4.8-stable** (latest stable, released 2026-12-10), Forward+ renderer, Jolt physics | Claude (M0), open for review |
| 2026-12-14 | Palette lives in one JSON shared by Blender and Godot; materials are generated from it | Claude (M0) |
| 2026-12-14 | Flat shading is done in the shader (face normals from derivatives), not by mesh normals | Claude (M0) |
| 2026-12-14 | All Blender sources are committed to the repo in `art/blender/`, `.blend` via Git LFS | Michael |
| 2026-12-14 | Required PR flow: developer PR → unbiased reviewer agent (runs game/tests) → developer answers every finding → Michael merges | Michael |
| 2026-12-14 | Credit-saving workflow: small commits, `/clear` between tasks, STATUS.md updated every task | Michael |
| 2026-12-14 | Design directions (details TBD): combat leans slower-paced FPS; near The Nothing the ship gets harder to steer until torn apart, a skilled pilot can escape at a cost | Michael |
| 2026-12-14 | Real time by default: chunked time costs only for fast travel; in-system flying and The Nothing closing in are real time, no quick-time events; jumps are the exception and may get their own mechanics (TBD) | Michael |
| 2026-12-14 | Unit tests with GUT 9.7.1 (vendored in `addons/gut/`); Blender tests use the `bpy` 5.3.1 module | Claude (M0) |
