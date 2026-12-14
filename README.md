# Nullfront

One-directional, 1–4 player co-op space simulation: a persistent, deeply
mechanical ship outrunning The Nothing. Faceted low poly, first person, Godot.

* Design: [docs/GDD.md](docs/GDD.md) · Plan: `docs/PLAN.md` · **Where we are: [docs/STATUS.md](docs/STATUS.md)**
* Workflow: [docs/WORKFLOW.md](docs/WORKFLOW.md) · Blender pipeline: [docs/BLENDER_PIPELINE.md](docs/BLENDER_PIPELINE.md) · Performance: [docs/PERFORMANCE.md](docs/PERFORMANCE.md)

## Requirements

| Tool | Version | Notes |
|---|---|---|
| Godot | **4.8-stable** (standard, not .NET) | pinned in `.godot-version`; [download](https://godotengine.org/download) |
| Git LFS | any 3.x | `git lfs install` once, before cloning; `.blend` sources use LFS |
| Blender | 5.3 | only for making models |
| Python + `bpy` | 3.13 + `bpy==5.3.1` | optional, to run the Blender tools without the Blender UI |

## Open and run

1. `git lfs install` then clone the repo.
2. Start Godot 4.8, **Import**, pick `project.godot`. The first import takes a minute.
3. Press **F5** (Run Project). You get the M0 pipeline test bay: the Blender
   test cube and one swatch per palette colour, all flat-shaded. **F10** quits.

From the command line:

```sh
godot --path .                     # run the game
godot -e --path .                  # open the editor
godot --headless --path . --import # import assets only (CI does this)
```

## Tests

```sh
godot --headless --path . -s res://addons/gut/gut_cmdln.gd   # Godot unit tests (GUT)
python -m unittest discover -s tools/blender/tests            # Blender pipeline tests (needs bpy)
```

In the editor, GUT also has a panel at the bottom (GUT tab → Run All).

## Performance

```sh
godot --headless --path . -s res://tools/godot/check_budgets.gd                        # models, scenes, textures vs budgets
godot --path . -s res://tools/godot/profile_scene.gd -- --scene=res://scenes/main.tscn  # frame time and counters
```

Budgets, the proposed min-spec and the full profiler options: [docs/PERFORMANCE.md](docs/PERFORMANCE.md).

## Builds

Install the 4.8 export templates (Editor → Manage Export Templates), then:

```sh
godot --headless --path . --export-release "Linux"   build/linux/nullfront.x86_64
godot --headless --path . --export-release "Windows" build/windows/nullfront.exe
```

CI (`.github/workflows/ci.yml`) runs on every pull request: Blender export
check, Godot import, palette check, GUT tests, performance budgets and scene
profiling, a boot smoke test, and Linux +
Windows exports (downloadable from the run's artifacts).

## Layout

```
project.godot              Godot project (Forward+, Jolt physics)
scenes/                    .tscn scenes; main.tscn is the boot scene
systems/                   game code (GDScript) by system: boot/, art/, ...
assets/materials/          flat_shaded.gdshader, palette/ (palette.json + .tres)
assets/models/<category>/  exported .glb models (from art/blender/)
data/                      content as Resource files (items, biomes, ...)
art/blender/<category>/    Blender sources, always committed (LFS)
tests/                     GUT tests
tools/blender/             Blender export + validation scripts
tools/godot/               headless Godot tools (palette generator, budget check, profiler)
tools/perf/budgets.json    performance budgets (docs/PERFORMANCE.md)
tools/ci/                  CI helpers
addons/gut/                GUT 9.7.1 (vendored, MIT)
addons/nullfront_pipeline/ editor plugin: palette materials on import
docs/                      GDD, plan, status, workflow, pipeline
```

## Input map

| Action | Keyboard / mouse | Gamepad |
|---|---|---|
| move_forward / back / left / right | W / S / A / D | left stick |
| look_up / down / left / right | mouse | right stick |
| jump | Space | A |
| crouch | Ctrl or C | B |
| sprint | Shift | left stick click |
| interact | E or left click | X |
| interact_alt | F or right click | Y |
| flashlight | L | D-pad up |
| pause | Esc | Start |
| debug_overlay | F3 | — |
| debug_quit (test bay only) | F10 | — |

Keys are bound by physical position, so WASD stays put on AZERTY and other layouts.
