"""Sheets for the hybrid crew base: clay ref | hybrid | error maps (front/side/back), face/hand close-ups against refs 42/43/44,
and a style check sheet next to reference 50. python3 compare_hybrid.py <render_dir> <out_dir>  (render_model.py --shade --style)"""

import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_clay import REF, VIEWS, alpha, errmap, iou, label, paste_row, refmask  # noqa: E402


def main():
    d, out = Path(sys.argv[1]), Path(sys.argv[2])
    res = {}
    rows = []
    for v in VIEWS:
        r = refmask(v)
        m = alpha(d / f"flat_{v}.png")
        res[v] = round(iou(m, r), 3)
        rows.append(
            paste_row(
                [
                    label(Image.open(REF / f"ref37_plane_{v}.png"), f"CONCEPT ref {v}"),
                    label(Image.open(d / f"studio_{v}.png"), f"hybrid IoU {res[v]}"),
                    label(errmap(m, r, d / f"studio_{v}.png"), "error (red extra, blue missing)"),
                ],
                640,
            )
        )
    res["mean"] = round(sum(res[v] for v in VIEWS) / 3, 3)
    sheet = Image.new("RGB", (rows[0].width, 640 * 3))
    for i, rw in enumerate(rows):
        sheet.paste(rw, (0, 640 * i))
    sheet.save(out / "hybrid_clay_sheet.png")
    # close-ups: reference row over hybrid row
    top = paste_row(
        [
            label(Image.open(REF / "ref42_head_front_plane.png"), "CONCEPT 42 head front"),
            label(Image.open(REF / "ref43_head_side_plane.png"), "CONCEPT 43 head side"),
            label(Image.open(REF / "ref44_hand_palm_plane.png"), "CONCEPT 44 hand palm"),
        ],
        512,
    )
    bot = paste_row(
        [
            label(Image.open(d / f"{k}.png"), f"hybrid {k}")
            for k in ("head_front", "head_side", "hand_L")
        ],
        512,
    )
    cl = Image.new("RGB", (top.width, 1024))
    cl.paste(top, (0, 0))
    cl.paste(bot, (0, 512))
    cl.save(out / "hybrid_closeups.png")
    # style check: reference 50 | 3/4 left | front | 3/4 right
    ref50 = Image.open(REF.parent / "reference" / "50_CONCEPT_lowpoly_character_style.png").convert(
        "RGB"
    )
    ref50 = ref50.resize((int(ref50.width * 800 / ref50.height), 800))
    cols = [label(ref50, "CONCEPT 50 style target")] + [
        label(Image.open(d / f"{k}.png"), t)
        for k, t in (
            ("style_34_left", "hybrid 3/4 left"),
            ("style_front", "hybrid front"),
            ("style_34_right", "hybrid 3/4 right"),
        )
    ]
    st = Image.new("RGB", (sum(c.width for c in cols), 800))
    x = 0
    for c in cols:
        st.paste(c, (x, 0))
        x += c.width
    st.save(out / "hybrid_style_check.png")
    json.dump(res, open(out / "hybrid_iou.json", "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
