# Project Nullfront — Engineering & Design Rules

The Game Design Document, docs/GDD.md, is the source of truth for the game: read the sections a feature, scene, shader or asset touches before building it.

## Read this first: engineering standards (all code, scenes, data, tooling)
- Run `tools/setup_dev.sh` once per clone/session (pinned linters + pre-commit hook); run `tools/lint.sh` (`--fix` formats) before every push. Claude Code hooks in `.claude/settings.json` do both for Claude sessions and trim GUT test output (`tools/claude/claude_hooks.py`).
- Code follows docs/CODING_STANDARDS.md: static typing everywhere (untyped code doesn't compile), signals up / calls down, server-owned shared state with visuals from state, `push_error` + `return` (never `assert`) for guards, no hard-coded content or keys, tests for every behaviour.
- Structure follows docs/ARCHITECTURE.md: modules in `systems/` only use what `tools/ci/architecture.json` allows; new modules or rule changes need an ADR (docs/adr/README.md).

## Key Architectural Rules
- Follow the GDD's Appendix A (Hard-Surface Only): hard-surface geometry only, no organic creature sculpting.
- Follow GDD Section 5 (Scope Guardrails): do not implement cut features.
- Art direction, Blender and UI/branding rules load from `.claude/rules/` when you work on matching files; the sources are GDD Appendix A, docs/BLENDER_PIPELINE.md and docs/BRANDING.md.

## Working Workflow (saves credits; details in docs/WORKFLOW.md)
- Start by reading docs/STATUS.md; read only the other files the task needs.
- Commit small and often, with clear messages.
- One task per session; when it is done, suggest `/clear` before the next.
- Before a task's PR is final, add its Done line and decision files (docs/WORKFLOW.md "End of every task").

## PR Flow (required; details and reviewer checklist in docs/WORKFLOW.md)
- Developer opens the PR; a separate unbiased reviewer agent (no access to the developer's reasoning) reviews it, running the game/tests when behaviour changed. Trivial doc edits get a shorter check instead (docs/PROCESS.md §6).
- Reviewer posts findings as PR comments only: never approves, merges or edits the branch.
- Developer replies to every high and medium finding with the fix or the reason it isn't fixed (low ones are optional, docs/PROCESS.md §6 rule 5). Michael merges, or the merger agent does under his standing approval once a PR meets the readiness bar (docs/PROCESS.md §5).
- Which reviewers a PR needs (by what it touches), roles, the board and Definition of Ready/Done: docs/PROCESS.md.

## Project Quick Reference
- Engine: Godot 4.8-stable (pinned in `.godot-version`). Setup, layout and commands: README.md.
- Repo settings, branch rules, CI, LFS, PR titles (`<Scope>: <summary>`) and releases: docs/REPO.md.
- Tests: `godot --headless -s res://addons/gut/gut_cmdln.gd`; Blender: `python -m unittest discover -s tools/blender/tests`.

## Concept art and target art

- All concept images from Michael live in `docs/art/reference/` (read its README first). They are CONCEPT ART: label them so in file names, notes and docs, and never ship them as assets.
- Approved in-game target art (how the game should look) goes in `docs/art/reference/target-art/`, labelled TARGET ART.
- Before any art work, read the relevant reference images; before showing Michael, compare screenshots to them. A reviewer who has not looked at the images cannot approve art.
- **Spec first:** before modelling any ship or prop asset from a concept image, the `concept-to-spec` agent (`.claude/agents/concept-to-spec.md`) writes `docs/specs/<asset_name>.md`; the modeller must build from that spec, not from the image.
