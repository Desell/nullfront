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

## 3D Asset Routing (Blender `bpy` vs. TRELLIS.2)
- `bpy` directly: hard-surface architecture, ship rooms, bulkheads, consoles, doors, headsets, pouches, EVA backpacks, mechanical props.
- Local TRELLIS.2 → Blender cleanup: organic/complex silhouettes (crew/EVA base bodies, rounded gear shells, alien flora, mineral artifacts, irregular relics). If the shape is describable as boxes, cylinders and bevels, use `bpy`.

## How to Run TRELLIS.2 (Nobara / RTX 5080 16GB)
- Check `nvidia-smi` first; if `ollama`/`llama-server` holds VRAM, run `sudo systemctl stop ollama` before generating.
- Conda env `trellis2` (`$HOME/ai-3d/TRELLIS.2`). No `flash_attn`: dense attention is `sdpa`, sparse is `xformers` (with `mslk`), `transformers==4.57.6`.
- Single: `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONNOUSERSITE=1 ATTN_BACKEND=sdpa SPARSE_ATTN_BACKEND=xformers conda run -n trellis2 python scripts/trellis_generate.py --input <img> --output assets/models/raw/<name>_raw.glb`
- Batch (one model load; skips existing, `--overwrite` to redo): same prefix, then `--batch-dir <folder> --out-dir assets/models/raw`. Optional `--seed 42 --decimation 15000 --texture-size 1024`.
- Measured (RTX 5080, weights cached): model load ~40 s, then ~30-45 s per image; the 3-image batch took 100 s total. Peak VRAM only ~3-4 GB above desktop use, so Ollama/llama-server need not be stopped unless they hold >10 GB. Output is ~1 m tall, Z-up, centred, **faces -Y** (any input view, even back/side shots, comes out as a front-facing figure). Same seed does not give identical geometry (GPU nondeterminism).
- `trellis2` is not pip-installed: the script adds `$TRELLIS2_HOME` (default `~/ai-3d/TRELLIS.2`) to `sys.path`. A bad image in a batch is reported as `[ERROR]` and the batch exits 1 after finishing the rest.
- Input: one isolated object/character on a plain background. Never multi-view sheets, grids or labeled collages: crop first.

## Mandatory Blender Cleanup Pass (after every TRELLIS.2 export)
Steps 1-5 and 7 are scripted: `blender -b --python tools/blender/trellis_cleanup.py -- --input <raw.glb> --name <asset> --category <cat> --height 1.80 --renders <dir>` (turns the model to face +Y; a glTF-imported object needs `rotation_mode = "XYZ"` before Euler edits). Decimating to 2,400 tris wrecked faces and hands, hence the 10,000 crew target. Faceted look is the default (`--lowpoly 8`; `0` = plain decimate + texture); add `--palette-image <concept.png>` to take colours from the concept art (planar-dissolve to big flat facets + flat per-face colours from the concept art's palette; variants compared in docs/art/trellis_test/lowpoly_variants.png). Multi-view merging experiment: `tools/blender/trellis_conform_views.py` (conform one main result to the others by shrinkwrap, then score silhouettes); results in docs/art/trellis_test/.
1. Import `assets/models/raw/<asset_name>_raw.glb`.
2. Scale to exact metric size (1 Blender unit = 1 m; e.g. 1.80 m male, 1.70 m female, or `docs/specs/<asset_name>.md`).
3. Origin at bottom-center (0, 0, 0), facing +Y, +Z up.
4. Decimate to budget: under 2,000 tris for props/modules; crew/EVA base meshes target ~10,000, hard cap 12,000 (`tools/perf/budgets.json`), flat-shaded so the faceted look holds.
5. `shade_flat()` (no smooth shading); standardize material slots (`Hull_Primary`, `Hull_Trim`, `Screen_Main`, `Screen_Aux`, `Light_Cyan`, `Light_Amber`, `Glass_Canopy`, or suit equivalents).
6. Add crisp hard-surface details (headsets, pouches, chest panels, backpacks, brackets) in `bpy` as clean child objects.
7. Export to `assets/models/<category>/<asset_name>.glb`; render front + 3/4 check views.
