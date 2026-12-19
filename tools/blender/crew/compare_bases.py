"""Sheets for the free-base comparison: clay reference | A | B | error maps, face and hand close-ups, IoU json.
python3 compare_bases.py <dirA> <labelA> <dirB> <labelB> <out_dir>   (dirs from render_model.py --shade)"""

import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_clay import REF, VIEWS, alpha, errmap, iou, label, paste_row, refmask  # noqa: E402


def main():
    da, la, db, lb, out = (
        Path(sys.argv[1]),
        sys.argv[2],
        Path(sys.argv[3]),
        sys.argv[4],
        Path(sys.argv[5]),
    )
    out.mkdir(parents=True, exist_ok=True)
    res = {la: {}, lb: {}}
    for v in VIEWS:
        r = refmask(v)
        ma, mb = alpha(da / f"flat_{v}.png"), alpha(db / f"flat_{v}.png")
        res[la][v], res[lb][v] = round(iou(ma, r), 3), round(iou(mb, r), 3)
        cols = [
            label(Image.open(REF / f"ref37_plane_{v}.png"), f"CONCEPT ref {v}"),
            label(Image.open(da / f"studio_{v}.png"), f"{la} IoU {res[la][v]}"),
            label(Image.open(db / f"studio_{v}.png"), f"{lb} IoU {res[lb][v]}"),
            label(errmap(ma, r, da / f"studio_{v}.png"), f"{la} error (red extra, blue missing)"),
            label(errmap(mb, r, db / f"studio_{v}.png"), f"{lb} error"),
        ]
        paste_row(cols, 640).save(out / f"bases_{v}.png")
    for k in res:
        res[k]["mean"] = round(sum(res[k][v] for v in VIEWS) / 3, 3)
    sheets = [Image.open(out / f"bases_{v}.png") for v in VIEWS]
    full = Image.new("RGB", (sheets[0].width, sum(s.height for s in sheets)))
    y = 0
    for s in sheets:
        full.paste(s, (0, y))
        y += s.height
    full.save(out / "bases_all.png")

    def closeup(name, refs, keys):
        rows = [paste_row([label(Image.open(REF / p), f"CONCEPT {t}") for p, t in refs], 512)]
        for who, d in ((la, da), (lb, db)):
            rows.append(
                paste_row([label(Image.open(d / f"{k}.png"), f"{who} {k}") for k in keys], 512)
            )
        sheet = Image.new("RGB", (rows[0].width, 512 * 3))
        for i, rw in enumerate(rows):
            sheet.paste(rw, (0, 512 * i))
        sheet.save(out / name)

    closeup(
        "bases_face_closeup.png",
        [
            ("ref42_head_front_plane.png", "42 head front"),
            ("ref43_head_side_plane.png", "43 head side"),
        ],
        ["head_front", "head_side"],
    )
    closeup("bases_hand_closeup.png", [("ref44_hand_palm_plane.png", "44 hand palm")], ["hand_L"])
    json.dump(res, open(out / "bases_iou.json", "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
