"""Sheets for the planar crew body: colour + clay views, style check (ref 57 PRIMARY, then 50, then ours) and a face/hand crop sheet.
python3 compare_planar.py <colour_render_dir> <clay_render_dir> <out_dir>"""

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_clay import REF, label  # noqa: E402

RR = REF.parent / "reference"


def row(ims, h):
    ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
    out = Image.new("RGB", (sum(i.width for i in ims), h))
    x = 0
    for i in ims:
        out.paste(i, (x, 0))
        x += i.width
    return out


def views(d, tag):
    def side(k):
        return (
            Image.open(d / f"studio_{k}.png")
            .resize((800, 800))
            .crop((60, 0, 740, 800))
            .resize((640, 800))
        )

    return row(
        [
            label(Image.open(d / "style_front.png"), f"{tag} front"),
            label(Image.open(d / "style_34_left.png"), f"{tag} 3/4"),
            label(side("side"), f"{tag} side"),
            label(side("back"), f"{tag} back"),
        ],
        800,
    )


def main():
    col, clay, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    px = sys.argv[4] if len(sys.argv) > 4 else "planar"
    views(col, f"{px} colour").save(out / f"{px}_views_colour.png")
    views(clay, f"{px} clay").save(out / f"{px}_views_clay.png")
    r57 = Image.open(RR / "57_CONCEPT_lowpoly_character_PRIMARY_style.png").convert("RGB")
    r50 = Image.open(RR / "50_CONCEPT_lowpoly_character_style.png").convert("RGB")
    row(
        [
            label(r57, "CONCEPT 57 PRIMARY"),
            label(r50, "CONCEPT 50"),
            label(Image.open(col / "style_34_left.png"), f"{px} 3/4"),
            label(Image.open(col / "style_front.png"), f"{px} front"),
        ],
        800,
    ).save(out / f"{px}_style_check.png")
    crops = [
        label(Image.open(col / f"{k}.png").resize((512, 512)), f"{px} {k}")
        for k in ("head_front", "head_side", "hand_L")
    ]
    row(crops, 512).save(out / f"{px}_face_hand_crops.png")


if __name__ == "__main__":
    main()
