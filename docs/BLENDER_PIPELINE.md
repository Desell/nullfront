# Blender → Godot Pipeline

How a hard-surface low poly model gets from Blender into the game. Applies to
every model: ship, props, crew suits, equipment, terrain, world kits.

## Rules

1. **Sources live in the repo.** Every `.blend` is committed under
   `art/blender/<category>/`, never kept only on a desktop. `.blend` files go
   through Git LFS (`.gitattributes`); run `git lfs install` once per machine.
2. **Exports live in the repo.** The exporter writes `.glb` files to the
   mirrored `assets/models/<category>/` folder. Commit the `.blend` and the
   `.glb` together, in the same commit.
3. **Hard-surface, faceted low poly only** (GDD guardrails, Appendix A). No
   Subdivision Surface modifiers, no organic sculpting, no photoreal textures.
4. **Palette materials only.** Every material slot is a `pal_<entry>` material
   from `assets/materials/palette/palette.json`. Purple `void_*` entries are
   reserved for The Nothing and void artifacts.

## Folder layout

```
art/blender/<category>/<asset>.blend     source (LFS)
assets/models/<category>/<asset>.glb     export (normal git blob)
assets/materials/palette/palette.json    the palette, shared by Blender and Godot
assets/materials/palette/<entry>.tres    flat-shaded Godot materials
tools/blender/nullfront_export.py        validate + export
tools/blender/make_test_cube.py          M0 pipeline test asset
```

Categories: `ship`, `props`, `crew`, `equipment`, `terrain`, `world`, `fx`,
`test` (see `art/blender/README.md`).

## Naming and scale

| Thing | Convention | Example |
|---|---|---|
| `.blend` file | `<prefix><name>.blend`, lowercase snake_case | `prop_breaker_wall.blend` |
| Root object | same as the file; becomes `<name>.glb` | `prop_breaker_wall` |
| Prefixes | `ship_` `prop_` `crew_` `equip_` `terrain_` `world_` `fx_` `test_` | |
| Child objects | any name; exported inside their root | `lever_handle` |
| Helpers | start with `_`, never exported | `_reference_human` |
| Materials | `pal_<entry>` | `pal_hazard_yellow` |
| Units | 1 Blender unit = 1 metre, scale applied (1,1,1) | a 2 m door is 2 units tall |
| Origin | at the base centre for things that sit on the floor | |
| Up axis | model Z-up in Blender; the glTF exporter converts to Godot's Y-up | |

One `.blend` may hold several root objects (a kit); each exports to its own `.glb`.

## Workflow

1. **Open or create** the `.blend` in `art/blender/<category>/`.
2. **Get palette materials** into the file. From a terminal, this opens
   Blender with every `pal_*` material added (then save as usual):
   ```sh
   blender art/blender/props/prop_valve.blend --python tools/blender/nullfront_export.py -- --materials-only
   ```
   Or, with the file already open, in Blender's Python Console:
   ```python
   import sys; sys.path.append("<repo>/tools/blender")
   import nullfront_export; nullfront_export.ensure_palette_materials()
   ```
3. **Model** hard-surface, chamfer with 1-segment bevels, assign `pal_*` materials.
   Apply scale (Ctrl+A → Scale). Save.
4. **Export** (validates first; nothing is written if any check fails):
   ```sh
   blender -b art/blender/props/prop_valve.blend --python tools/blender/nullfront_export.py
   ```
   or with the `bpy` module (`pip install bpy==5.3.1`, Python 3.13):
   ```sh
   python tools/blender/nullfront_export.py art/blender/props/prop_valve.blend
   ```
5. **Open Godot.** It imports the `.glb`; the Nullfront Pipeline plugin swaps
   every `pal_*` material for the flat-shaded palette material. Unknown
   materials show an import warning.
6. **Commit** the `.blend` and `.glb` together.

## What the exporter checks

| Check | Result |
|---|---|
| Root name is snake_case with a category prefix | error |
| Object scale applied (1,1,1) | error |
| Largest dimension 0.01–2000 m (catches cm/mm modelling) | error |
| Every material slot is a palette `pal_*` material | error |
| Subdivision Surface modifier | error |
| Uses a reserved `void_*` colour | warning |
| Over 20,000 triangles | warning |

## Changing the palette

Edit `assets/materials/palette/palette.json`, then rebuild the Godot materials:

```sh
godot --headless --path . -s res://tools/godot/generate_palette.gd
```

CI fails if the `.tres` files don't match the JSON. Blender picks the new
colours up the next time `ensure_palette_materials()` runs.

## Why flat shading lives in the shader

`assets/materials/flat_shaded.gdshader` rebuilds each pixel's normal from the
triangle it belongs to, so every facet is lit as one flat plane whatever
normals the mesh carries. Artists don't need to split edges or mark sharp for
the faceted look.

## Proof (M0)

`tools/blender/make_test_cube.py` builds `art/blender/test/test_cube.blend`
and exports `assets/models/test/test_cube.glb`. Godot tests check that it
imports at 1 m, sitting on the ground, with the three expected palette
materials; CI re-exports it and fails if the committed `.glb` is out of date.

That check compares bytes, so it only holds for the exact exporter CI uses:
**re-export the test cube only with `bpy==5.3.1`** (Blender 5.3.1), via
`python tools/blender/make_test_cube.py`. When the project moves to a newer
Blender, bump `BPY_VERSION` in `.github/workflows/ci.yml` and re-export in the
same commit. Other assets have no byte check, so any Blender 5.x works for them.

## Ship interior props kit (M1)

`tools/blender/make_ship_props.py` builds `art/blender/props/prop_ship_interior_kit.blend`
(15 props: breaker, drive lever, valve, push button, hatch door, console bank,
reactor core, Reconstitution Pod, bunk, locker, crate, cage lamp, galley
counter, floodlight, archive terminal) and exports one `.glb` per prop. Parts
that move in game are child objects pivoted at their origin (`breaker_handle`,
`lever_handle`, `valve_handwheel`, `button_cap`, `lamp_bulb`); Godot scenes in
`scenes/props/` animate them by name.

**Don't end object names in a Godot import hint** (`_wheel`, `_col`,
`_rigid`, `_navmesh`, `_vehicle`, `_occ`, `_noimp`...): Godot turns them into
special nodes (`valve_wheel` imported as a VehicleWheel3D).
`tools/blender/tests/test_ship_props.py` checks this.

## Git LFS check

CI fails if any `.blend` (or other LFS-tracked file) was committed as a raw
blob instead of an LFS pointer, which happens when `git lfs install` was never
run on the machine that committed it. Fix: `git lfs install`, then
`git rm --cached <file> && git add <file>` and commit again.
