# TRELLIS.2 input images: what works, and a Gemini prompt

Based on the tests in `docs/art/trellis_test/` (single image, 3-view, 7-seed sweep, 4 input variants). TRELLIS.2 turns **one** image into a mesh; everything it cannot see is invented.

## What makes a good input
| Aspect | Do | Why / evidence |
|---|---|---|
| Subject | One character or object, full body, nothing cropped (feet and hands inside the frame) | Cropped limbs come out as stumps. Never a sheet, grid or labelled collage. |
| View | Straight-on front, eye level, orthographic-looking (no strong perspective) | Back and side photos are *not* used as back/side: TRELLIS turned the back image into a front-facing man with an invented face, and the side image into a front-facing figure. One view in, one front out. |
| Pose | A-pose: arms about 30 deg from the body, hands open, feet shoulder-width, legs not touching | Gaps between limbs and torso stop webbing. Hands held at the sides or in front fuse into the body. |
| Lighting | Soft, even, no hard cast shadows | A gradient or shadow background scored the same as flat (IoU 0.931 vs 0.925, noise), but baked-in shadows on the figure end up in the texture and in colour mapping. |
| Background | Plain, one flat colour, contrasting with the figure | It is cut out automatically; busy backgrounds and props touching the figure leak into the mesh. |
| Shading style | Low-poly flat shading, visible facets, 3 to 5 flat tones, dark seams at panel lines | The mesh and texture inherit softness: TRELLIS smooths facets, so start with strong facets. |
| Detail | Panel lines and facets are fine; do **not** expect small details (straps, buckles, antennae, text) to survive. Add those in `bpy` | Thin parts and fine lines are the first things lost; 2,400 tris or even 10,000 tris will not keep them. |
| Resolution | 1,000 px or more on the long side, figure filling 70 to 85 percent of the height | 432x576 lost the knee pads and scored lower (IoU 0.894 vs 0.925). A tight crop also did slightly worse (0.916). |
| Colour | Keep the palette limited and the suit clearly different from skin | `trellis_cleanup.py --palette-image` re-colours faces from the image's own tones; muddy or noisy palettes map badly. |

## What failed in the tests
- **Three views of the same model:** the three results are three different men. Back and side images do not constrain the front result. The only gain was conforming one main mesh to the others (side silhouette IoU 0.84 to 0.86). Do not expect a merged model to be better than the best single view.
- **Concept-art sheets with helmets, antennae and labels:** crops with label remnants and thin parts gave lumpy results. Generate or paint a clean, isolated figure instead of cropping a sheet.
- **Seeds:** each seed is a different body (silhouette IoU 0.90 to 0.926, and one seed had a face artefact). Run 4 to 6 seeds and pick; the same seed is not bit-identical across runs.
- **Dark texture:** the TRELLIS texture is much darker than the input. The low-poly cleanup step fixes this by using flat per-face colours.

## Gemini prompt template
Replace the bracketed parts. Generate several and keep the cleanest.

```
A single full-body [adult male crew member] in [a skin-tight dark blue-grey bodysuit with
subtle armour panel seams], standing in a neutral A-pose: arms angled away from the body,
hands open with fingers slightly spread, feet shoulder-width apart, looking straight at
the camera. Straight-on front view, eye-level camera, orthographic look, no perspective
distortion. Whole body visible with space around it, feet and hands fully inside the frame.
Low-poly 3D render style: faceted flat-shaded polygons, visible hard facets, 3 to 5 flat
colour tones, crisp dark panel lines. Soft even studio lighting, no cast shadows. Plain
flat light-grey background, nothing else in the image. High resolution, portrait 3:4.
Do not add: props, text, labels, multiple views, turnaround sheet, motion blur, dramatic
lighting, helmet or accessories that overlap the body.
```
For helmeted or EVA characters, generate the **bare suited body** this way and add the helmet, backpack and pouches in `bpy` (they are hard-surface and the TRELLIS part is only the organic body).

## Checklist before running
1. One figure, full body, A-pose, front view, plain background, 1,000+ px.
2. Run seeds 1 to 6 (and 42) through `scripts/trellis_generate.py`, score with `tools/blender/trellis_seed_sweep.py`, pick by eye (silhouette IoU alone is too flat to decide).
3. `tools/blender/trellis_cleanup.py ... --palette-image <the input image>`.
