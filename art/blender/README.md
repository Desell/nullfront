# Blender sources

Every Blender model for Nullfront lives here, committed to the repo (through
Git LFS), never only on someone's desktop. One `.blend` per asset, in the
category folder that matches its prefix:

| Folder       | Prefix      | What                                          |
|--------------|-------------|-----------------------------------------------|
| `ship/`      | `ship_`     | Hull kit, room kits, corridors, hatches        |
| `props/`     | `prop_`     | Breakers, valves, levers, lockers, crates      |
| `crew/`      | `crew_`     | Fully suited, helmeted crew (hard-surface)     |
| `equipment/` | `equip_`    | Tools, Bio-Core, Recall Drone                  |
| `terrain/`   | `terrain_`  | Faceted terrain chunks, rocks, ice, basalt     |
| `world/`     | `world_`    | Planets, asteroids, rigs, storm debris         |
| `fx/`        | `fx_`       | Meshes for VFX (storm clouds, lightning)       |
| `test/`      | `test_`     | Pipeline test assets                           |

`art/blender/props/prop_valve.blend` exports to `assets/models/props/prop_valve.glb`.
See [docs/BLENDER_PIPELINE.md](../../docs/BLENDER_PIPELINE.md) for the full workflow.
Godot ignores this folder (`art/.gdignore`), so it never tries to import `.blend` files directly.
