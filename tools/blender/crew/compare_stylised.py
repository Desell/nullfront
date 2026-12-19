"""Sheets for the stylised crew figure: views sheet (front, 3/4 left, side, back) + close-ups, and a style check next to ref 50.
python3 compare_stylised.py <render_dir> <out_dir> <prefix>   (render_model.py --shade --style); prefix e.g. stylised, dressed"""

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_clay import REF, label  # noqa: E402

REFROOT = REF.parent / "reference"


def main():
    d, out, prefix = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    views = [
        label(Image.open(d / "style_front.png"), "front"),
        label(Image.open(d / "style_34_left.png"), "3/4 left"),
        label(
            Image.open(d / "studio_side.png")
            .resize((800, 800))
            .crop((60, 0, 740, 800))
            .resize((640, 800)),
            "side",
        ),
        label(
            Image.open(d / "studio_back.png")
            .resize((800, 800))
            .crop((60, 0, 740, 800))
            .resize((640, 800)),
            "back",
        ),
    ]
    sheet = Image.new("RGB", (sum(v.width for v in views), 800))
    x = 0
    for v in views:
        sheet.paste(v, (x, 0))
        x += v.width
    sheet.save(out / f"{prefix}_views.png")
    cl = [
        label(Image.open(d / f"{k}.png").resize((512, 512)), f"{prefix} {k}")
        for k in ("head_front", "head_side", "hand_L")
    ]
    top = [
        label(Image.open(REF / p).resize((512, 512)), t)
        for p, t in (
            ("ref42_head_front_plane.png", "CONCEPT 42"),
            ("ref43_head_side_plane.png", "CONCEPT 43"),
            ("ref44_hand_palm_plane.png", "CONCEPT 44"),
        )
    ]
    cs = Image.new("RGB", (1536, 1024))
    for i, im in enumerate(top):
        cs.paste(im, (512 * i, 0))
    for i, im in enumerate(cl):
        cs.paste(im, (512 * i, 512))
    cs.save(out / f"{prefix}_closeups.png")
    ref50 = Image.open(REFROOT / "50_CONCEPT_lowpoly_character_style.png").convert("RGB")
    ref50 = ref50.resize((int(ref50.width * 800 / ref50.height), 800))
    cols = [label(ref50, "CONCEPT 50 style target")] + [
        label(Image.open(d / f"{k}.png"), t)
        for k, t in (
            ("style_34_left", f"{prefix} 3/4 left"),
            ("style_front", f"{prefix} front"),
            ("style_34_right", f"{prefix} 3/4 right"),
        )
    ]
    st = Image.new("RGB", (sum(c.width for c in cols), 800))
    x = 0
    for c in cols:
        st.paste(c, (x, 0))
        x += c.width
    st.save(out / f"{prefix}_style_check.png")


if __name__ == "__main__":
    main()
