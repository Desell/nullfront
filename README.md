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
3. Press **F5** (Run Project). You start in the ship's galley (M1). Walk the
   four rooms, press **E** on hatches, breakers (Engineering), the drive lever
   (Bridge), the coolant valve (crouch into the crawlway; **E** opens, **F**
   closes) and hold **E** on the cargo floodlight switch (up the ladder).
   Pull the drive lever and watch the stars through the windows. **Esc**
   pauses, **F3** shows the debug overlay, **F10** quits.

The M0 pipeline test bay is still there as a dev scene:
`godot --path . res://scenes/dev/pipeline_test_bay.tscn`.

From the command line:

```sh
godot --path .                     # run the game
godot -e --path .                  # open the editor
godot --headless --path . --import # import assets only (CI does this)
```

## Standards and linting

Read [docs/CODING_STANDARDS.md](docs/CODING_STANDARDS.md) and
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) before writing code. Once per clone:

```sh
tools/setup_dev.sh        # pinned linters (gdtoolkit, ruff, shellcheck) + pre-commit hook
tools/lint.sh             # format check, lint, repository rules (CI runs this)
tools/lint.sh --fix       # format GDScript and Python in place
godot --headless --path . -s res://tools/godot/check_scripts.gd   # every script compiles, fully typed
```

## Tests

```sh
godot --headless --path . -s res://addons/gut/gut_cmdln.gd   # Godot unit tests (GUT)
python -m unittest discover -s tools/blender/tests            # Blender pipeline tests (needs bpy)
```

In the editor, GUT also has a panel at the bottom (GUT tab → Run All).
`tests/unit/test_m1_walkthrough.gd` is the M1 "done when" as a test: a bot
walks all four rooms, pulls the drive lever and flips a breaker.

A scripted bot also plays the real game: scenarios in `tests/scenarios/`
and seeded random "monkey" runs, with invariant checks (`docs/QA.md` §4):

```sh
godot --headless --fixed-fps 60 --path . -s res://tools/godot/qa/play.gd -- \
    --scenarios res://tests/scenarios --monkey 120 --seeds 1,2,3
godot --path . -s res://tools/godot/qa/play.gd -- --record /tmp/run.json  # record your play
```

What runs on every PR, nightly and by hand, and how bugs are triaged:
`docs/QA.md`.

Review screenshots (`docs/screenshots/`) are rendered with:

```sh
xvfb-run -s "-screen 0 1600x900x24" godot --path . -s res://tools/godot/capture_screenshots.gd
```

## Performance

```sh
godot --headless --path . -s res://tools/godot/check_budgets.gd                        # models, scenes, textures vs budgets
godot --path . -s res://tools/godot/profile_scene.gd -- --scene=res://scenes/main.tscn  # frame time and counters
```

Budgets, the system requirements and the full profiler options: [docs/PERFORMANCE.md](docs/PERFORMANCE.md).

## Builds

Install the 4.8 export templates (Editor → Manage Export Templates), then:

```sh
godot --headless --path . --export-release "Linux"   build/linux/nullfront.x86_64
godot --headless --path . --export-release "Windows" build/windows/nullfront.exe
```

CI (`.github/workflows/ci.yml`) runs on every pull request: standards
(format, lint, repository rules), Blender export check, Godot import, palette check, GUT tests, performance budgets and scene
profiling, a boot smoke test, and Linux +
Windows exports (downloadable from the run's artifacts).

## Layout

```
project.godot              Godot project (Forward+, Jolt physics)
scenes/                    .tscn scenes; main.tscn is the boot scene (ship + player)
  ship/ props/ player/       the ship interior, interactable props, the crew member
  exterior/ ui/ dev/         universe outside the windows, HUD, dev-only scenes
systems/                   game code (GDScript) by system:
  interaction/               server-authoritative interactables (press/toggle/hold/valve)
  player/                    first-person controller, ladders
  ship/                      layout data types, greybox builder, power grid, hatches
  exterior/                  decoupled interior/exterior view, universe, asteroid field
  flight/                    flight model (FlightBody), helm, fuel, obstacles (docs/FLIGHT_MODEL.md)
  boot/ ui/ art/ dev/
assets/materials/          flat_shaded.gdshader, palette/ (palette.json + .tres)
assets/models/<category>/  exported .glb models (from art/blender/)
assets/branding/           logo SVGs + PNG previews (docs/BRANDING.md)
data/                      content as Resource files (ship layout, circuits, ...)
art/blender/<category>/    Blender sources, always committed (LFS)
tests/                     GUT tests
tools/blender/             Blender export + validation scripts
tools/godot/               headless Godot tools (palette generator, budget check, profiler)
tools/perf/budgets.json    performance budgets (docs/PERFORMANCE.md)
tools/ci/                  CI helpers, repository rules (check_repo.py, architecture.json)
tools/lint.sh              all standards checks; tools/setup_dev.sh installs them + the hook
.githooks/                 pre-commit hook (runs tools/lint.sh --staged)
tools/branding/            logo SVG builder + preview renderer
addons/gut/                GUT 9.7.1 (vendored, MIT)
addons/nullfront_pipeline/ editor plugin: palette materials on import
docs/                      GDD, plan, status, workflow, pipeline, standards, adr/
```

## Input map

| Action | Keyboard / mouse | Gamepad |
|---|---|---|
| move_forward / back / left / right | W / S / A / D | left stick |
| look_up / down / left / right | mouse | right stick |
| jump | Space | A |
| crouch | Ctrl or C | B |
| sprint | Shift | left stick click |
| interact (hold for hold controls, valve open) | E or left click | X |
| interact_alt (valve close) | F or right click | Y |
| flashlight | L | D-pad up |
| pause | Esc | Start |
| debug_overlay | F3 | — |
| debug_free_camera (dev) | F4 | — |
| debug_quit (dev) | F10 | — |

At the bridge helm (take it with interact, M2), the `flight_*` actions fly the
ship: W/S forward/back, A/D strafe, Space/Ctrl up/down, mouse or arrows for
pitch/yaw, Q/E roll, Z flight assist, X full stop, F leave the helm (F9 resets the ship while tuning). Gamepad
bindings and the flight model: [docs/FLIGHT_MODEL.md](docs/FLIGHT_MODEL.md).

At a console (the star map and Time & Fuel Planner on the bridge, M2), interact
enters console focus: the camera faces the screen, W/S/A/D, arrows, Tab or the
D-pad and left stick move the screen's focus, E, Enter or A confirms, the mouse
clicks what it points at, and `console_leave` (F, gamepad B) goes back one
level on the screen and leaves from its top level. Esc stays
pause ([docs/UX.md](docs/UX.md) §1.4).

Keys are bound by physical position, so WASD stays put on AZERTY and other layouts.
