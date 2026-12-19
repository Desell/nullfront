"""Head-to-head sheets: clay reference | TRELLIS | hand-built | error maps, plus face/hand close-ups and IoU json.
python3 compare_clay.py <hand_dir> <trellis_dir> <out_dir> [extra_dir=label ...]
Dirs hold render_model.py output. Error maps: red = model outside reference, blue = reference missing from model."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REF = Path(__file__).resolve().parents[3] / "docs" / "art" / "crew"
VIEWS = ("front", "side", "back")


def alpha(p):
    return np.array(Image.open(p).convert("RGBA"))[..., 3] > 127


def refmask(v):
    return np.array(Image.open(REF / f"ref37_mask_{v}.png").convert("L")) > 127


def iou(a, b):
    return float((a & b).sum() / (a | b).sum())


def errmap(m, r, base):
    im = np.array(Image.open(base).convert("L").convert("RGB")).astype(float) * 0.25 + 190
    im[m & r] = (150, 150, 150)
    im[m & ~r] = (220, 40, 40)
    im[r & ~m] = (40, 80, 220)
    return Image.fromarray(im.astype(np.uint8))


def label(im, text):
    im = im.convert("RGB").copy()
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 18), fill=(0, 0, 0))
    d.text((4, 3), text, fill=(255, 255, 255))
    return im


def paste_row(ims, size):
    out = Image.new("RGB", (size * len(ims), size))
    for i, im in enumerate(ims):
        out.paste(im.convert("RGB").resize((size, size)), (size * i, 0))
    return out


def main():
    hand, tr, out = (Path(x) for x in sys.argv[1:4])
    out.mkdir(parents=True, exist_ok=True)
    res = {"trellis": {}, "hand": {}}
    for v in VIEWS:
        r = refmask(v)
        ref_plane = Image.open(REF / f"ref37_plane_{v}.png")
        mt, mh = alpha(tr / f"flat_{v}.png"), alpha(hand / f"flat_{v}.png")
        res["trellis"][v], res["hand"][v] = round(iou(mt, r), 3), round(iou(mh, r), 3)
        cols = [
            label(ref_plane, f"CONCEPT ref {v}"),
            label(Image.open(tr / f"studio_{v}.png"), f"TRELLIS  IoU {res['trellis'][v]}"),
            label(Image.open(hand / f"studio_{v}.png"), f"hand-built  IoU {res['hand'][v]}"),
            label(errmap(mt, r, tr / f"studio_{v}.png"), "TRELLIS error (red extra, blue missing)"),
            label(errmap(mh, r, hand / f"studio_{v}.png"), "hand-built error"),
        ]
        paste_row(cols, 640).save(out / f"clay_h2h_{v}.png")
    for k in res:
        res[k]["mean"] = round(sum(res[k][v] for v in VIEWS) / 3, 3)
    sheets = [Image.open(out / f"clay_h2h_{v}.png") for v in VIEWS]
    full = Image.new("RGB", (sheets[0].width, sum(s.height for s in sheets)))
    y = 0
    for s in sheets:
        full.paste(s, (0, y))
        y += s.height
    full.save(out / "clay_h2h_all.png")

    # close-ups: face (refs 42/43) and hands (ref 44 + the front image)
    def closeup(name, refs, key):
        rows = []
        for who, d in (("reference", None), ("TRELLIS", tr), ("hand-built", hand)):
            if d is None:
                ims = [label(Image.open(REF / p), f"CONCEPT {t}") for p, t in refs]
            else:
                ims = [label(Image.open(d / f"{k}.png"), f"{who} {k}") for k in key]
            rows.append(paste_row(ims, 512))
        sheet = Image.new("RGB", (rows[0].width, 512 * 3))
        for i, rw in enumerate(rows):
            sheet.paste(rw, (0, 512 * i))
        sheet.save(out / name)

    closeup(
        "clay_face_closeup.png",
        [
            ("ref42_head_front_plane.png", "42 head front"),
            ("ref43_head_side_plane.png", "43 head side"),
        ],
        ["head_front", "head_side"],
    )
    closeup(
        "clay_hand_closeup.png",
        [
            ("ref44_hand_palm_plane.png", "44 hand palm"),
            ("ref44_hand_palm_plane.png", "44 hand palm"),
        ],
        ["hand_L", "hand_L"],
    )
    json.dump(res, open(out / "clay_h2h_iou.json", "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
