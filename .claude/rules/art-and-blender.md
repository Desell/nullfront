---
paths:
  - "art/**"
  - "assets/models/**"
  - "assets/materials/**"
  - "tools/blender/**"
  - "scenes/**"
  - "**/*.gdshader"
---

# Art, models, scenes and shaders

Loaded only when working on these files. Sources: docs/GDD.md Appendix A
(Art Direction) and docs/BLENDER_PIPELINE.md; read them before making or
changing an asset.

- Match Appendix A and the reference images in docs/art/: faceted low poly,
  flat-shaded, hard edges. No subdivision surfaces, organic sculpting or
  photoreal textures; detail comes from silhouette, panels, greebles, hazard
  stripes and colour blocking.
- Hard-surface only: ship, props, terrain, suits (crew always suited and
  helmeted). No organic creatures.
- Palette and lighting follow Appendix A. Materials are `pal_<entry>` from
  `assets/materials/palette/palette.json`; purple `void_*` entries are only
  for The Nothing and its effects.
- Blender files are always committed: sources in `art/blender/<category>/`
  (Git LFS), exports in `assets/models/<category>/`, the `.blend` and `.glb`
  in the same commit. Naming, scale and the export script:
  docs/BLENDER_PIPELINE.md.
