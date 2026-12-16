# Branding: the Nullfront logo

The logo is Michael's draft (`assets/branding/previews/original-draft.png`),
rebuilt as clean vector art. It was not redesigned: the shapes, positions and
colours follow the draft.

* **NULL** in cyan outline, sliced and shedding shards to the left: reality
  being erased behind you.
* **FRONT** in solid white with an orange accent on the **T**: the crew and
  the ship holding the line.
* **The mark**, a forward chevron whose tail dissolves into shards:
  one-directional travel, always outrunning The Nothing.

## Files

All in `assets/branding/`. Every file is outlines only (no fonts, no strokes,
no masks), so it renders the same in browsers, design tools and Godot.

| File | Use |
|---|---|
| `nullfront-logo.svg` | **Master.** Full colour, flat, transparent background. Use on dark backgrounds. |
| `nullfront-logo-glow.svg` | Same, plus an optional glow layer (`<g id="glow">`, an SVG blur filter). For key art, store pages, trailers. Delete the group to get the flat logo back. |
| `nullfront-logo-mono-white.svg` | One colour (white) for dark backgrounds, photos and single-colour print. |
| `nullfront-logo-mono-dark.svg` | One colour (ink `#0F1317`) for light backgrounds. |
| `nullfront-mark.svg` | Arrow mark only, full colour, for dark backgrounds: app icon, favicon, avatar, loading spinner (see Clear space and size). |
| `nullfront-mark-glow.svg` | Mark with the optional glow layer. |
| `nullfront-mark-mono-white.svg` / `nullfront-mark-mono-dark.svg` | Mark in one colour, for dark / light backgrounds. |

`previews/` holds a PNG of each file and `compare-original-vs-vector.png`
(draft, vector and an edge overlay in the same coordinates).

`assets/branding/` has a `.gdignore` for now, so Godot does not import these
files. The task that first uses the logo in-game removes it (or moves the
file it needs) and commits the matching `.import` files.

Prefer the flat files everywhere. The glow is decoration and needs SVG filter
support. Where a filter is not supported the glow layer draws unblurred under
the logo: the shapes line up, but the translucent shards and streaks look
brighter. Deleting the glow group gives the flat artwork, on a canvas padded
for the glow (1012 x 361 instead of 964 x 313); use the flat file instead
when the size matters. For an in-game glow, use the flat SVG and add the glow
in the engine.

In the one-colour versions the orange T accent becomes an outline offset
around the T, and the dimmed shards are drawn at full strength.

## Colours

Sampled from the draft. They are brand colours for flat 2D use; they sit
close to the in-game palette (`assets/materials/palette/palette.json`) but
are not part of it.

| Name | Hex | Where | Related palette colour |
|---|---|---|---|
| Null cyan | `#3CE3EA` | NULL outline, streaks, NULL shards; dim arrow shards at 30 to 45 % opacity | `teal_glow` (screens, holograms), brighter |
| Front white | `#FFFFFF` | FRONT, the arrow | none |
| Accent orange | `#F05D19` | The T accent only | `amber` / `amber_glow` (warning, thrusters), redder |
| Glow | `#7FE9F0` | Only in the `-glow` files: the blurred halo behind the white shapes (cyan and orange shapes glow in their own colour) | none |
| Ink | `#0F1317` | Background of the draft; one-colour logo on light backgrounds | close to `hazard_black` |

Rules:

* **No purple in the logo.** Bruise-purple and magenta are reserved for The
  Nothing (GDD Appendix A).
* Orange is the accent: only on the T. Do not recolour NULL or FRONT.
* Don't add gradients, bevels, drop shadows or textures. The art style is
  flat and faceted.

## Clear space and size

Let **X** be the cap height of FRONT (the height of the F; 99 units in the
SVGs).

* **Clear space:** keep at least **0.5 X** empty on every side of the logo's
  bounding box (the box includes the arrow, the shards and the T's tail).
  For the mark alone, keep **0.25 of the mark's height** on every side.
* **Minimum size:** the full logo at **320 px wide** on screen (**60 mm** in
  print). There the NULL outline is about 1.3 px; it drops below 1 px near
  240 px, and the slices and shards stop reading. Below 320 px use the mark,
  down to **32 px** wide (**8 mm**). At that size the two dim shards are lost;
  that is acceptable.
* **The mark is not square** (192 x 154). For square uses (app icon, avatar,
  favicon) centre it on a square ink (`#0F1317`) tile with the clear space
  above. The full-colour mark is white, so on light backgrounds use
  `nullfront-mark-mono-dark.svg` or the ink tile.
* Scale proportionally only. Don't stretch, rotate, re-space or rearrange the
  arrow and the word; the arrow sits centred above the word as in the files.
* On busy art or photos, use the one-colour white logo, or place the full
  colour logo on an ink (`#0F1317`) panel.

## The logo as the graphic design standard

The logo is the reference for all 2D graphic design in the game: menus,
HUD, UI panels, splash and loading screens, icons, in-world signage and
decals, and store and marketing art. When a design choice is open, match the
logo. GDD Appendix A points here.

**Palette**

* Ink `#0F1317` for backgrounds and panels; white `#FFFFFF` for primary text
  and key shapes.
* Null cyan `#3CE3EA` for outlines, secondary text, selection and
  "system / scanner" information. Focus has its own treatment (see
  Accessibility).
* Accent orange `#F05D19` sparingly, for one thing at a time: the primary
  action, the selected item, a caution ("needs attention"). It plays the
  role the orange T plays in the logo. On a solid orange fill, text and
  icons are ink, never white (white on orange is 3.3:1).
* Critical alerts (failure, damage, low O₂) use alert red `#D63A2F`
  (`alert_red` in `palette.json`), in menus and HUD as on the in-world
  screens. Orange is caution, red is critical, and colour is never the only
  cue (see Accessibility). Red is 4.0:1 on ink, so red text is large text
  only; normal-size critical text is white on a red bar (4.7:1) or white
  next to a red icon.
* No purple or magenta anywhere in UI or graphics, except to show The Nothing
  and its effects (storm warnings, erased systems, void-corrupted items).
  Purple always means danger from the storm. Use `void_magenta` `#C13CFF`
  (4.8:1) for purple lines, outlines, icons and text; `void_purple`
  `#4A2470` (1.6:1) only for large fills and backgrounds, never for thin
  lines or text.
* Diegetic CRT screens keep their green and teal monospace readouts with red
  alert bars (Appendix A); their frames, headers and icons follow this
  standard.
* Cyan, teal and green are one colour family: never use them to tell two
  states apart.

**Shapes and type**

* Angular, squared letterforms like FRONT: straight stems, flat terminals,
  large rounded outer corners only on round letters (O, U, R bowl), and
  forward-leaning angled cuts on the right ends of top bars (as on the F
  and T). Use this logo-style type for titles, headers and short labels.
* Body text, numbers and timers use a plain angular sans that matches it
  (font still to choose), with unambiguous `0/O`, `1/l/I`, `5/S` and `8/B`,
  tabular figures for timers and counters, sentence case for anything
  longer than a label, and at least 18 px at 1080p (24 px for HUD text read
  in motion).
* Panels, buttons and frames use straight edges. Corners are square, cut
  at an angle (like the ends of the F and T bars), or use the one large
  radius of the logo's O, U and R. No small, soft rounding.
* Solid fill (like FRONT) for active, owned and confirmed states.
* Cyan outline (like NULL) for inactive or empty states.
* Unavailable or locked items use a dimmed cyan outline (`ui_cyan_dim`,
  still at least 3:1) with dimmed text, and show the reason when selected.
  They are whole, unsliced outlines; only something being lost is also
  sliced (below).
* The forward chevron from the mark is the arrow for "next", "go", "jump",
  "confirm" and heading indicators. It always points the way you travel.

**Motifs**

* **Sliced away:** straight diagonal cuts rising to the right (about 30°),
  with each fragment re-outlined, for things being lost or cut off: a signal
  or comms link dropping, a crew member's vitals lost, a system behind you
  vanishing from the map. Draw it in cyan for ordinary loss, and in the storm
  purple when The Nothing is the cause (a system it has erased, a
  void-corrupted item). Damage that can be repaired is not loss: show it with
  orange or red, not slices.
* **Shards:** small parallelograms and triangles trailing to the left,
  getting smaller and dimmer, for erasure, transitions and loading.
* Animated motifs follow the reduced-motion option: with it on, they appear
  in their end state without the trail or slide.
* Use the motifs to carry meaning, not as decoration on everything: a calm
  screen has none.

**Accessibility**

Contrast is checked as WCAG 2.x ratios on ink `#0F1317`: at least 4.5:1 for
normal text, and 3:1 for large text (24 px, or 19 px bold, at 1080p), icons,
outlines and focus.

* **Alert levels never rely on colour alone.** Each level has its own icon
  shape and word, plus its own sound where there is sound: caution is an
  orange triangle with "CAUTION", critical is a red square with cut corners
  with "CRITICAL", and The Nothing uses a magenta sliced shape. Orange and
  red look alike to many colour-blind players.
* **Focus** (gamepad and keyboard) is a thicker white outline (2 px wider
  than the normal outline) with the forward chevron as a marker on the
  left. It differs from selection and from unavailable items in shape, not
  only colour.
* **Flashing and motion:** nothing flashes more than 3 times a second,
  pulsing alerts have a reduced-flashing option, and animated motifs follow
  the reduced-motion option.

**UI colour tokens**

These live in one Godot `Theme` resource, `assets/ui/ui_theme.tres` (theme
type `Tokens`), the single source for UI colours (like `palette.json` for
materials). Scenes use the tokens, never raw hex values; the console screens
(`CrtScreen`) are the first UI built on them.

| Token | Hex | On ink | Use |
|---|---|---|---|
| `ui_ink` | `#0F1317` | | Backgrounds, panels; text on orange fills |
| `ui_text` | `#FFFFFF` | 18.7:1 | Text OK: primary text, solid shapes, focus |
| `ui_cyan` | `#3CE3EA` | 11.9:1 | Text OK: secondary text, outlines, selection |
| `ui_cyan_dim` | `#267B80` | 3.75:1 | Large text, icons and outlines only: unavailable items |
| `ui_accent` | `#F05D19` | 5.6:1 | Text OK: primary action, caution; ink text on it |
| `ui_critical` | `#D63A2F` | 4.0:1 | Large text, bars and icons only; white text on it |
| `ui_void_line` | `#C13CFF` | 4.8:1 | Text OK: The Nothing's lines, icons, labels |
| `ui_void_fill` | `#4A2470` | 1.6:1 | Fills and backgrounds only: The Nothing |

**Do**

* Keep layouts flat and readable: solid fills, hard edges, generous ink
  space, as in the faceted low poly style.
* Pair one cyan outline element with one solid white element, as the logo
  pairs NULL and FRONT. For example, a panel with a cyan frame and a white
  title, or an unchecked option (outline) next to a checked one (fill).
* Use the flat logo files from `assets/branding/` as they are (see Files and
  Clear space above).
* Glow is allowed only as a soft halo around emissive things (the logo on a
  splash, the active element on a screen, an alert icon), built in the
  engine. Never as a gradient fill, never behind text, and never the only
  sign of a state.
* On 3D surfaces (hatches, machinery) keep Appendix A's yellow-black hazard
  bands; signage and decals placed on them use this standard's type,
  symbols and colours.

**Don't**

* Don't use purple, magenta or violet for anything that isn't The Nothing.
* Don't use gradients, bevels, chrome, drop shadows or photo textures.
* Don't use soft, bubbly or script typefaces, or italic text for emphasis.
* Don't let orange become a second main colour; if everything is orange,
  nothing is the accent.
* Don't slice or shatter things that aren't being lost or cut off; it would
  teach players the wrong signal.

## Rebuilding the files

The SVGs are generated from hand-placed geometry in
`tools/branding/build_logo.py` (rectangles, rounded rectangles and polygons,
positioned in the draft's pixel coordinates). To change the logo, edit that
script, not the SVGs:

```
pip install shapely
python tools/branding/build_logo.py          # writes assets/branding/*.svg
node tools/branding/render_previews.cjs      # writes the PNG previews (needs Playwright + Chromium)
```

## Not done yet

Using the logo in Godot (boot splash, main menu, window icon) and building UI
to this standard are separate, later tasks.
