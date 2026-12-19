# Third-party sources used for the crew base comparison (2026-12-19)

Nothing third-party is committed. The downloads live outside the repo (`/run/media/michael/Code/_downloads/crew_bases/`).
`art/blender/crew/crew_male_base_{quaternius,mpfb}_L1.blend` are derived work (fitted, decimated, split, flat-shaded).

| Source | Version | Licence | URL | What we used |
|---|---|---|---|---|
| Quaternius Universal Base Characters, free "Standard" pack | zip dated 2025-12 (Superhero_Male_FullBody.gltf) | CC0 1.0 (`License_Standard.txt` in the zip) | https://quaternius.itch.io/universal-base-characters | the male body mesh only (no hair, eyebrows, eyes, textures, rig) |
| MPFB (MakeHuman Plugin For Blender), Blender extension `mpfb` | 2.0.18 | add-on code GPL-3.0-or-later (manifest); `data/3dobjs/base.obj` and the rig weight files in the zip carry CC0 | https://extensions.blender.org/add-ons/mpfb/ | generated base male (macro sliders), helper geometry removed, game-engine rig weights as vertex groups |

Caveats: the MPFB extension is installed in the local Blender user config (`~/.config/blender/5.2/extensions/user_default/mpfb`) and must not be redistributed with the game; only the generated mesh is ours to use. The MPFB zip has no single licence file for its target (shape) data in the places we looked, only the CC0 notes in `base.obj` and the weights, so confirm on the extension page before shipping. Quaternius also sells a paid Source version; we used only the free Standard download and paid nothing.

## Hybrid (2026-12-19)
`crew_male_hybrid_L1.blend` and `crew_male_hybrid_tunable.blend` combine the MPFB body and head with the Quaternius hands. Both are derived meshes only. Licence status is unchanged: Quaternius CC0; MPFB add-on GPL-3.0, base mesh and rig weights marked CC0, **MPFB shape (target) data licence not confirmed**. Check that before shipping the hybrid.

## Dressed figure (gear)
`build_gear.py` builds all gear parts from our own code (lofts) on the stylised body; no third-party geometry, textures or code. The white/yellow/cyan look is inspired by screenshots of a paid Unity sci-fi pack (refs 51-56, CONCEPT ART, style only): nothing from that pack is used. Body base licence caveats are unchanged (Quaternius CC0 hands; MPFB add-on GPL-3.0, CC0 base mesh and rig weights, shape/target data licence unconfirmed). Materials are provisional `pal_*` names only.

## Character asset provided by Michael (2026-12-19)
A single-mesh textured .glb (exported by THREE.GLTFExporter, no author or licence metadata) was provided by Michael as a candidate crew base. **Provenance and licence: to confirm.** Third-party content must be allowed for redistribution inside the game before it is used. The .glb and any derived .blend are kept outside the repo (scratch folder) and are not committed; only renders (`docs/art/crew/provided_*.png`) are.

### Provided asset, fitted (2026-12-19)
`tools/blender/crew/fit_provided.py` fits the provided .glb (scale to 1.80 m, part split, flat `pal_*` colours, planar dissolve, hair and beard shells). **Provenance and licence are unconfirmed, and nothing derived from it is committed**: the .glb and the fitted .blend files live only in `/run/media/michael/Code/_downloads/crew_bases/` (outside the repo). Only the script and renders (`docs/art/crew/provided_fit_*.png`) are in the repo.
