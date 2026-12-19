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

## Round 2: seven male candidates + female (what changed the advice)
Each input ran with seeds 42, 1, 2 through the default low-poly step (`docs/art/trellis_test/male_candidates_sheet.png`).

| Rank | Input | Silhouette IoU (best seed) | Hands | Verdict |
|---|---|---|---|---|
| 1 | **G** clay, wide A-pose, open spread hands | 0.944 | Five separated fingers, open palm: the only input whose hands survive | Best base. Needs colouring afterwards. |
| 2 | A coloured, black hair, open palms | 0.927 (best of its 3: 0.928 but 11,200 tris) | Three to four fingers read | Good hands and hair, but black patches around the eyes and rough face |
| 3 | D coloured, chest plate + knee panels, no seams | 0.942 | Hand curls into a mitten | Best of the coloured suits: chest plate and knees survive |
| 4 | E clay, relaxed hands | 0.947 | Curled, fingers merge | Clean body, poor hands |
| 5 | B coloured, seams + knee pads | 0.926 | Curled | Seams vanish |
| 6 | C coloured, loose flight suit | 0.921 | Curled | Loose cloth merges the legs |
| 7 | F clay, relaxed hands | 0.902 | Curled | Worst: lumpy, face artefact |

What the winning image did right:
- **Hands held out, flat, fingers spread.** Fingers against the body or curled merge into one mass. This is the biggest single factor, bigger than clay vs coloured.
- **Wide A-pose** (legs apart, arms about 30 degrees) gives clean limb separation.
- **Clay (one uniform grey) is the best shape input**: the model puts its effort into form, not texture noise. The cost is that you must colour it afterwards.
- A suit with **large, simple panels** (D) keeps some of them; thin seam lines (B) and loose cloth (C) do not survive.
- Silhouette overlap barely separates candidates (0.90 to 0.947); judge hands, face and artefacts by eye.

## Colouring a clay result
`tools/blender/trellis_cleanup.py ... --clay-regions --palette-image <a coloured candidate>`: faces get colours by region (head above the neck and hands = skin, lowest 8.5 percent = boots, chest plate / knees / shoulder tops = light suit tone, rest = suit tone), with the tones taken from the palette image. Result on clay E and G: clean head, hands and boots in one pass, no texture needed, about 40 lines of code.
Limits: provisional palette (not yet the project `pal_` materials), tuned for an A-pose body (forearms can pick up skin colour in a relaxed pose, a dark facet appears under the chin), panel placement is approximate. Projecting colours from a coloured candidate image was not tried: the poses and proportions differ, so arms and hands would misalign.

## Female base (seed sweep, `female_seed_sweep.png`)
Six seeds at 1.70 m: IoU 0.914 to 0.935. Failure modes seen: whole suit coloured as skin (seed 1), dark mask over the face (seed 3), fused thumb, softer feminine face lost, skin darker than source. Use the clay + spread-hands prompt for women too and add features in Blender.

## Hosted trellis3d (Trellis v1) vs local TRELLIS.2: what actually differs
The hosted settings (texture 2048, sparse-structure guidance 7.5 / 12 steps, latent guidance 3 / 12 steps, simplification 0.95) are the TRELLIS v1 defaults. Local TRELLIS.2 defaults are already 7.5 / 12 steps for the sparse structure and 7.5 / 12 for the latents. Tested on clay input G (`docs/art/trellis_test/hosted_gap_raw.png`, `hosted_gap_decimation.png`), all at about 95k tris, texture 2048:
- **Triangle count is the gap, not the sampler settings.** At about 95k tris the local result is smooth and faithful: clear face, five separated fingers. Hosted simplification 0.95 keeps a big mesh. Our pipeline cut to 15,000 tris in TRELLIS and then to about 7,000 to 10,000 flat-shaded facets for the game, which is where the face and hands degrade.
- **Latent guidance 3 (hosted value) instead of 7.5** removes the beard-like artefact on the chin seen at the default and gives a softer, cleaner face.
- **Pipeline type:** 1536_cascade gave the cleanest face (about twice the run time of 1024_cascade), 512 is soft and loses fingertip detail, 1024 is in between.
- **Texture 2048** only matters for coloured inputs; clay is one tone.
- New flags on `scripts/trellis_generate.py`: `--pipeline-type`, `--ss-guidance`, `--ss-steps`, `--slat-guidance`, `--slat-steps`.
- Not tested: the TRELLIS v1 model itself (separate code, not installed locally), and the hosted output (not available here).

Recommended local run for a base body: clay input, `--decimation 100000 --texture-size 2048 --slat-guidance 3 --pipeline-type 1536_cascade`, then reduce to the game budget in Blender.
