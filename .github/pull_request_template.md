## What and why

<!-- What changed and why, in a few lines. -->

Closes #<!-- issue number; merging moves it to Done on the board -->

## How it was checked

<!-- Tests run, scenes played, screenshots, profiler lines. -->

## After-merge check

<!-- Only when the PR changes a workflow that runs only from main
(workflow_run, issues, schedule, workflow_dispatch, push to main): the first
run after merge that exercises it, what starts it and what a good result
looks like (docs/REPO.md §8). Otherwise delete this section. -->

## Review routing (docs/PROCESS.md §2)

The labeler adds `area:*` and `review:*` labels from the changed paths. Tick
every lens this PR needs, including any the paths miss. Size: XS / S / M / L.

- [ ] **Code** (`systems/`, `scenes/`, `data/`, `tests/`, `*.gd`, `*.tscn`, shaders, `project.godot`)
- [ ] **Architecture** (architecture/standards docs; tick by hand for a new autoload, module dependency or network-authority change)
- [ ] **Performance** (scenes, models, materials, shaders; tick by hand for scripts that affect rendering, physics, networking or per-frame cost): docs/PERFORMANCE.md §6
- [ ] **Asset** (`art/blender/`, `assets/models/`, `assets/materials/`, `tools/blender/`): GDD Appendix A, docs/BLENDER_PIPELINE.md
- [ ] **UX** (UI, HUD, diegetic screens, input, prompts, branding): docs/WORKFLOW.md "UX review checklist"
- [ ] **Design fidelity** (`docs/GDD.md`, `docs/PLAN.md`, `docs/art/`): docs/PROCESS.md §2.1
- [ ] **Lead dev** (CI, tooling, `.github/`, `addons/`, process docs)

Every PR also gets the base review (docs/WORKFLOW.md, Reviewer checklist),
or, for a trivial doc edit (docs/PROCESS.md §6), the shorter trivial check:
then write "Trivial doc edit (PROCESS §6)" here.

## Developer checklist

- [ ] `tools/lint.sh` passes locally (gdformat, gdlint, repo naming/layout checks; the pre-commit hook runs it)
- [ ] Follows docs/CODING_STANDARDS.md: static types, no hard-coded content, server-only guards with `push_error` not `assert`
- [ ] Respects docs/ARCHITECTURE.md module dependencies and authority; any new rule or exception has an ADR in `docs/adr/`
- [ ] Generated sidecars committed (`.uid` for new scripts, `.import` for new imported assets)
- [ ] Tests cover the new behaviour; CI green
- [ ] Blender sources in `art/blender/` (`.blend` via LFS) when assets changed
- [ ] GDD guardrails: hard-surface only, no cut features (GDD §5), Appendix A art direction
- [ ] Done line in `docs/done/` and any decision files in `docs/decisions/` added, written as they read after merge
- [ ] A change to a workflow that runs only from `main` names its After-merge check above (docs/REPO.md §8)
- [ ] Overlapping open PRs are on the merge-order list, issue #83 (docs/PROCESS.md §4.7)
