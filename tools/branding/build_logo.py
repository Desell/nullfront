"""Build the Nullfront logo SVGs from hand-placed geometry.

Every letter, cut and shard below is a hand-built shape (rectangles, rounded
rectangles and polygons), placed against the draft logo
(`assets/branding/previews/original-draft.png`, 1344 x 756). Coordinates are
that image's pixels, so the vector can be overlaid on the draft to check
fidelity. Nothing is auto-traced and no font is used: the output is outlines
only.

Outputs (written to assets/branding/):
  nullfront-logo.svg              full colour, flat (no filters), for dark backgrounds
  nullfront-logo-glow.svg         same, plus an optional blurred glow layer
  nullfront-logo-mono-white.svg   one colour, for dark backgrounds
  nullfront-logo-mono-dark.svg    one colour, for light backgrounds
  nullfront-mark.svg              arrow mark only, full colour, flat
  nullfront-mark-glow.svg         arrow mark with glow layer
  nullfront-mark-mono-white.svg   arrow mark, one colour, dark backgrounds
  nullfront-mark-mono-dark.svg    arrow mark, one colour, light backgrounds
and preview sources to tools/branding/build/ (gitignored), which
render_previews.cjs turns into PNGs.

Run:  pip install shapely  &&  python tools/branding/build_logo.py
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from shapely.geometry import MultiPolygon, Polygon, box
from shapely.ops import unary_union

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "branding")
BUILD = os.path.join(os.path.dirname(__file__), "build")

# Brand colours (sampled from the draft; see docs/BRANDING.md).
CYAN = "#3CE3EA"
WHITE = "#FFFFFF"
ORANGE = "#F05D19"
INK = "#0F1317"  # background of the draft; one-colour ink on light backgrounds

# Type metrics (draft pixels).
TOP = 381.5  # cap top
BASE = 480.5  # baseline
OUTLINE = 4.0  # width of the NULL outline
CUT_SLOPE = -0.55  # dy/dx of the slices through NULL (rising to the right)


# --------------------------------------------------------------------------
# Primitive helpers
# --------------------------------------------------------------------------


def rect(x0, y0, x1, y1):
    return box(x0, y0, x1, y1)


def rrect(x0, y0, x1, y1, tl=0.0, tr=0.0, br=0.0, bl=0.0, seg=10):
    """Rectangle with an individual radius per corner (polygonised arcs)."""
    import math

    def arc(cx, cy, r, a0, a1):
        if r <= 0:
            return [(cx, cy)]
        return [
            (
                cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / seg)),
                cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / seg)),
            )
            for i in range(seg + 1)
        ]

    pts = []
    pts += arc(x0 + tl, y0 + tl, tl, 180, 270) if tl else [(x0, y0)]
    pts += arc(x1 - tr, y0 + tr, tr, 270, 360) if tr else [(x1, y0)]
    pts += arc(x1 - br, y1 - br, br, 0, 90) if br else [(x1, y1)]
    pts += arc(x0 + bl, y1 - bl, bl, 90, 180) if bl else [(x0, y1)]
    return Polygon(pts)


def poly(*pts):
    return Polygon(pts)


def band(x0, x1, y_at_x0_top, y_at_x1_top, y_at_x0_bot, y_at_x1_bot):
    """Quad between two lines, spanning x0..x1."""
    return poly((x0, y_at_x0_top), (x1, y_at_x1_top), (x1, y_at_x1_bot), (x0, y_at_x0_bot))


def slice_band(cx, cy, gap, slope=CUT_SLOPE, x0=150, x1=700):
    """A straight cut of vertical thickness `gap` through (cx, cy)."""

    def y(x, off):
        return cy + slope * (x - cx) + off

    return band(x0, x1, y(x0, -gap / 2), y(x1, -gap / 2), y(x0, gap / 2), y(x1, gap / 2))


def streak(xa, xb, cx, cy, width=1.6, slope=CUT_SLOPE):
    """Thin light streak along a cut line, from x=xa to x=xb."""

    def y(x, off):
        return cy + slope * (x - cx) + off

    return band(xa, xb, y(xa, -width / 2), y(xb, -width / 2), y(xa, width / 2), y(xb, width / 2))


def parts(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    return [g for g in geom.geoms if isinstance(g, Polygon)]


def outline(geom, width=OUTLINE):
    """Ring of `width` just inside each part's edge (mitred corners)."""
    rings = []
    for p in parts(geom):
        inner = p.buffer(-width, join_style="mitre", mitre_limit=4)
        rings.append(p.difference(inner))
    return unary_union(rings)


# --------------------------------------------------------------------------
# Letters
# --------------------------------------------------------------------------


def glyph_n(x0, x1, stem):
    return unary_union(
        [
            rect(x0, TOP, x0 + stem, BASE),
            rect(x1 - stem, TOP, x1, BASE),
            poly((x0, TOP), (x0 + stem, TOP), (x1, BASE), (x1 - stem, BASE)),
        ]
    )


def glyph_l(x0, x1, stem=21.0, bar=18.5):
    return unary_union([rect(x0, TOP, x0 + stem, BASE), rect(x0, BASE - bar, x1, BASE)])


def glyph_u(x0, x1, stem=21.0, bar=18.0):
    outer = rrect(x0, TOP, x1, BASE, br=28, bl=28)
    inner = rrect(x0 + stem, TOP - 2, x1 - stem, BASE - bar, br=8, bl=8)
    return outer.difference(inner)


def word_null():
    """NULL: four outlined letters, sliced, with shards breaking off the N."""
    letters = unary_union(
        [
            glyph_n(228, 320, 22),
            glyph_u(338, 428),
            glyph_l(446, 520.5),
            glyph_l(534, 607.5),
        ]
    )
    cuts = unary_union(
        [
            # N: a thin slice through the diagonal, widening into erased chunks
            # where it crosses the two stems.
            slice_band(275, 434, 5, slope=-0.34),
            poly((220, 430), (253, 423), (253, 454), (220, 471)),  # left stem
            poly((295, 412), (325, 405), (325, 422), (295, 431)),  # right stem
            slice_band(350, 402, 5),  # U, top of left stem
            slice_band(388, 466, 5),  # U, bottom-left
            slice_band(457, 418, 5),  # first L, stem
            slice_band(458, 466, 8),  # first L, corner
            slice_band(545, 425, 5),  # second L, stem
            slice_band(546, 471, 5, slope=-0.75),  # second L, corner
        ]
    )
    fragments = [p for p in parts(letters.difference(cuts)) if p.area > 30]
    lines = outline(MultiPolygon(fragments))
    streaks = unary_union(
        [
            streak(334, 382, 350, 402),
            streak(340, 440, 388, 466),
            streak(474, 500, 457, 418),
            streak(432, 503, 458, 466),
            streak(526, 580, 545, 425),
        ]
    )
    # Shards flying off the N to the left: (polygon, opacity).
    shards = [
        (poly((235, 439), (232, 447), (220, 455), (223, 444)), 0.65),
        (poly((215, 465), (210, 471), (203, 474), (207, 468)), 0.6),
        (poly((213, 435.5), (211, 439.5), (201, 438.5)), 0.5),
        (poly((193, 453.5), (187, 459.5), (180, 461)), 0.3),
    ]
    return lines, streaks, shards


def word_front():
    f = unary_union(
        [
            poly((623, TOP), (702.5, TOP), (693, 400), (623, 400)),
            poly((623, 423), (691, 423), (691, 441.5), (643.5, 441.5), (643.5, BASE), (623, BASE)),
        ]
    )
    bowl = rrect(714, TOP, 798, 447.5, tr=27, br=27).difference(
        rrect(700, 400, 778, 429, tr=8, br=8)
    )
    r = unary_union(
        [
            bowl,
            rect(714, 429, 733.5, BASE),
            poly((750.5, 440), (772, 440), (801.5, BASE), (779, BASE)),
        ]
    )
    o = rrect(814, TOP, 908, BASE, 30, 30, 30, 30).difference(
        rrect(834.5, 400, 887.5, 462, 10, 10, 10, 10)
    )
    n = glyph_n(925, 1015, 19.5)
    fron = unary_union([f, r, o, n])
    t = unary_union(
        [
            poly((1030, TOP), (1123, TOP), (1113.5, 400), (1030, 400)),
            poly((1064, 399), (1083.5, 399), (1083.5, 463), (1064, 482.5)),
        ]
    )
    # Orange T behind the white T, offset up and to the right.
    t_accent = poly(
        (1048, 376),
        (1136, 376),
        (1115, 406),
        (1089.5, 406),
        (1089.5, 465),
        (1057.5, 497),
        (1057.5, 406),
        (1048, 406),
    )
    return fron, t, t_accent


def arrow():
    """Forward chevron whose tail dissolves into shards. Symmetric about y=265."""
    main = poly(
        (750, 265),
        (621, 338),
        (632, 316),
        (643, 309),
        (652, 296),
        (708, 265),
        (652, 234),
        (643, 221),
        (632, 214),
        (621, 192),
    )
    white_shards = [
        poly((626, 223), (649, 234), (660, 255), (637, 245)),
        poly((626, 307), (637, 285), (660, 275), (649, 296)),
        poly((613, 242), (631, 251), (618, 251.5)),
        poly((615, 281), (624, 273), (638, 269), (631, 279)),
        poly((595, 222), (606, 228), (596, 226.5)),
        poly((599, 305.5), (603, 300.5), (614, 297), (608, 302)),
    ]
    dim_shards = [
        (poly((593, 260), (611, 267), (598, 268.5)), 0.45),
        (poly((566, 250), (578, 254), (570, 255.5)), 0.3),
    ]
    return main, white_shards, dim_shards


# --------------------------------------------------------------------------
# SVG writing
# --------------------------------------------------------------------------


def fmt(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def path_d(geom, dx, dy):
    out = []
    for p in parts(geom):
        for ring in [p.exterior, *p.interiors]:
            pts = list(ring.coords)[:-1]
            out.append("M" + " L".join(f"{fmt(x + dx)} {fmt(y + dy)}" for x, y in pts) + "Z")
    return "".join(out)


@dataclass
class Layer:
    id: str
    geom: object
    fill: str
    opacity: float = 1.0


@dataclass
class Art:
    layers: list = field(default_factory=list)

    def add(self, id, geom, fill, opacity=1.0):
        self.layers.append(Layer(id, geom, fill, opacity))

    def bounds(self):
        return unary_union([layer.geom for layer in self.layers]).bounds


def logo_layers(mono=None):
    lines, streaks, shards = word_null()
    fron, t, t_accent = word_front()
    main, wshards, dshards = arrow()

    def c(col):
        return mono or col

    a = Art()
    a.add("mark", unary_union([main, *wshards]), c(WHITE))
    for i, (g, op) in enumerate(dshards):
        a.add(f"mark-shard-{i}", g, c(CYAN), 1.0 if mono else op)
    a.add("null", lines, c(CYAN))
    a.add("null-streaks", streaks, c(CYAN), 1.0 if mono else 0.55)
    for i, (g, op) in enumerate(shards):
        a.add(f"null-shard-{i}", g, c(CYAN), 1.0 if mono else op)
    if mono:
        # One colour: the accent T becomes an offset outline around the T.
        accent = t_accent.difference(t.buffer(2.5, join_style="mitre"))
        a.add("t-accent", accent, mono)
    else:
        a.add("t-accent", t_accent, ORANGE)
    a.add("front", unary_union([fron, t]), c(WHITE))
    return a


def mark_layers(mono=None):
    main, wshards, dshards = arrow()
    a = Art()
    a.add("mark", unary_union([main, *wshards]), mono or WHITE)
    for i, (g, op) in enumerate(dshards):
        a.add(f"mark-shard-{i}", g, mono or CYAN, 1.0 if mono else op)
    return a


GLOW = {WHITE: "#7FE9F0", CYAN: CYAN, ORANGE: ORANGE}


def svg(art, title, pad=4.0, glow=False, origin=None, background=None):
    """Return SVG text. origin=(x, y) keeps draft coordinates (for overlays)."""
    x0, y0, x1, y1 = art.bounds()
    if glow:
        pad = max(pad, 28.0)
    if origin is None:
        dx, dy = pad - x0, pad - y0
        w, h = (x1 - x0) + 2 * pad, (y1 - y0) + 2 * pad
    else:
        dx, dy = 0.0, 0.0
        w, h = origin
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {fmt(w)} {fmt(h)}" width="{fmt(w)}" height="{fmt(h)}">',
        f"  <title>{title}</title>",
    ]
    if background:
        lines.append(f'  <rect width="100%" height="100%" fill="{background}"/>')
    if glow:
        lines += [
            "  <defs>",
            '    <filter id="glow" x="-20%" y="-60%" width="140%" height="220%">',
            '      <feGaussianBlur stdDeviation="7"/>',
            "    </filter>",
            "  </defs>",
            "  <!-- Optional glow layer: delete this group for the flat logo. -->",
            '  <g id="glow" filter="url(#glow)" opacity="0.8">',
        ]
        for layer in art.layers:
            col = GLOW.get(layer.fill, layer.fill)
            lines.append(
                f'    <path fill="{col}" opacity="{fmt(layer.opacity * 0.9)}" d="{path_d(layer.geom, dx, dy)}"/>'
            )
        lines.append("  </g>")
    lines.append('  <g id="logo">')
    for layer in art.layers:
        op = f' opacity="{fmt(layer.opacity)}"' if layer.opacity < 1 else ""
        lines.append(
            f'    <path id="{layer.id}" fill="{layer.fill}"{op} d="{path_d(layer.geom, dx, dy)}"/>'
        )
    lines.append("  </g>")
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", os.path.relpath(path, ROOT))


def main():
    write(os.path.join(OUT, "nullfront-logo.svg"), svg(logo_layers(), "Nullfront logo"))
    write(
        os.path.join(OUT, "nullfront-logo-glow.svg"),
        svg(logo_layers(), "Nullfront logo (glow)", glow=True),
    )
    write(
        os.path.join(OUT, "nullfront-logo-mono-white.svg"),
        svg(logo_layers(WHITE), "Nullfront logo, one colour (dark backgrounds)"),
    )
    write(
        os.path.join(OUT, "nullfront-logo-mono-dark.svg"),
        svg(logo_layers(INK), "Nullfront logo, one colour (light backgrounds)"),
    )
    write(os.path.join(OUT, "nullfront-mark.svg"), svg(mark_layers(), "Nullfront mark"))
    write(
        os.path.join(OUT, "nullfront-mark-glow.svg"),
        svg(mark_layers(), "Nullfront mark (glow)", glow=True),
    )
    write(
        os.path.join(OUT, "nullfront-mark-mono-white.svg"),
        svg(mark_layers(WHITE), "Nullfront mark, one colour (dark backgrounds)"),
    )
    write(
        os.path.join(OUT, "nullfront-mark-mono-dark.svg"),
        svg(mark_layers(INK), "Nullfront mark, one colour (light backgrounds)"),
    )

    # Fidelity check sources: the vector drawn in draft coordinates, alone and
    # over the draft as a red outline-only overlay.
    art = logo_layers()
    write(
        os.path.join(BUILD, "draft-coords-glow.svg"),
        svg(art, "vector in draft coordinates", glow=True, origin=(1344, 756), background=INK),
    )
    overlay = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'viewBox="0 0 1344 756" width="1344" height="756">',
        '  <g fill="none" stroke="#FF2D55" stroke-width="0.8">',
    ]
    for layer in art.layers:
        overlay.append(f'    <path d="{path_d(layer.geom, 0, 0)}"/>')
    overlay += ["  </g>", "</svg>"]
    write(os.path.join(BUILD, "overlay.svg"), "\n".join(overlay) + "\n")


if __name__ == "__main__":
    main()
