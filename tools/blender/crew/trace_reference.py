"""Segment the filled figure from reference 22 (dark grid background) and measure cross-sections.
python3 trace_reference.py <out_masks_dir>  -> writes masks_ref22.npz-like PNGs + prints/writes silhouette JSON"""

import sys
import os
import json
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

here = os.path.dirname(os.path.abspath(__file__))
# usage: trace_reference.py <out_dir> [reference.png] [params.json] [measurements_out.json]  (defaults: male sheet 22)
_a = sys.argv[1:]
_PP = json.load(open(_a[2] if len(_a) > 2 else os.path.join(here, "crew_params_male.json")))
P = _PP["render"]
TR = _PP.get("trace", {})  # optional per-sheet overrides: win (x ranges per view), ymin, thr
REF = (
    _a[1]
    if len(_a) > 1
    else os.path.join(here, "../../../docs/art/reference/22_CONCEPT_crew_onboard_male.png")
)
WIN = (
    {k: tuple(v) for k, v in TR["win"].items()}
    if "win" in TR
    else {"front": (128, 520), "side": (560, 790), "back": (860, 1260)}
)


def fill_holes(m):
    im = Image.fromarray((m * 255).astype(np.uint8))
    pad = Image.new("L", (im.width + 2, im.height + 2), 0)
    pad.paste(im, (1, 1))
    inv = Image.eval(pad, lambda v: 255 - v)
    ImageDraw.floodfill(inv, (0, 0), 0, thresh=0)
    holes = np.asarray(inv)[1:-1, 1:-1] > 0
    return m | holes


def segment(view):
    a = Image.open(REF).convert("L")
    g = np.asarray(a)
    x0, x1 = WIN[view]
    m = np.zeros(g.shape, bool)
    sub = g[:, x0:x1] > TR.get("thr", 68)
    sub[: TR.get("ymin", 75)] = False
    sub[686:] = False
    im = Image.fromarray((sub * 255).astype(np.uint8))
    _c0 = TR.get("close0", 9)
    im = im.filter(ImageFilter.MaxFilter(_c0)).filter(
        ImageFilter.MinFilter(_c0)
    )  # close gaps between clay facets / fingers
    if os.environ.get(
        "TRACE_LINEOPEN"
    ):  # sheet 23: brighter dashed lines; open along each axis separately
        b = np.asarray(im) > 0

        def opn(b, ax, n=7):
            e = b.copy()
            for k in range(n):
                e &= np.roll(b, k - n // 2, ax)
            o = e.copy()
            for k in range(n):
                o |= np.roll(e, k - n // 2, ax)
            return o

        def opn2(b, ax, n):
            return opn(b, ax, n)

        b = opn2(opn2(b, 1, 7), 0, 13)
        im = Image.fromarray((b * 255).astype(np.uint8))
    else:
        im = im.filter(ImageFilter.MinFilter(7)).filter(
            ImageFilter.MaxFilter(7)
        )  # open: drop grid lines, dashed markers and text
    _c = TR.get("close", 13)
    im = im.filter(ImageFilter.MaxFilter(_c)).filter(ImageFilter.MinFilter(_c))
    s = np.asarray(im) > 0
    s = fill_holes(s)
    m[:, x0:x1] = s
    # keep the largest 4-connected blob via simple labeling
    np.zeros(m.shape, int)
    n = 0
    best = (0, 0)
    ys, xs = np.nonzero(m)
    seen = np.zeros(m.shape, bool)
    for y, x in zip(ys, xs, strict=False):
        if seen[y, x]:
            continue
        n += 1
        st = [(y, x)]
        seen[y, x] = True
        cnt = 0
        pts = []
        while st:
            cy, cx = st.pop()
            pts.append((cy, cx))
            cnt += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < m.shape[0] and 0 <= nx < m.shape[1] and m[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    st.append((ny, nx))
        if cnt > best[0]:
            best = (cnt, pts)
    out = np.zeros(m.shape, bool)
    for y, x in best[1]:
        out[y, x] = True
    return out


if __name__ == "__main__":
    od = sys.argv[1]
    os.makedirs(od, exist_ok=True)
    ppm, gy = P["px_per_m"], P["ground_y"]
    res = {}
    for v in WIN:
        m = segment(v)
        if v == "side" and _PP.get(
            "flip_side"
        ):  # mirror about the body axis so +x is forward in every sheet
            c2 = 2 * P["view_cx"]["side"]
            k = np.arange(m.shape[1])
            src = np.clip(c2 - k, 0, m.shape[1] - 1)
            m = m[:, src.astype(int)]
        Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(od, f"mask_ref_{v}.png"))
        cx = P["view_cx"][v]
        rows = {}
        for y in range(80, 684, 3):
            xs = np.nonzero(m[y])[0]
            if len(xs) == 0:
                continue
            # runs
            runs = []
            s = xs[0]
            p = xs[0]
            for x in xs[1:]:
                if x != p + 1:
                    runs.append((s, p))
                    s = x
                p = x
            runs.append((s, p))
            rows[round((gy - y) / ppm, 3)] = [
                [round((a - cx) / ppm, 3), round((b - cx) / ppm, 3)] for a, b in runs
            ]
        res[v] = rows
    json.dump(res, open(os.path.join(od, "ref22_profile.json"), "w"))
    # cross-sections at landmark heights (metres from figure axis; side view +x = forward)
    L = {
        "crown": 1.78,
        "eyes": 1.60,
        "chin": 1.50,
        "shoulders": 1.40,
        "chest": 1.25,
        "elbows": 1.15,
        "waist": 1.05,
        "belt": 1.00,
        "hips": 0.92,
        "crotch": 0.85,
        "mid_thigh": 0.68,
        "knees": 0.50,
        "calf": 0.35,
        "ankles": 0.17,
        "sole": 0.03,
    }
    meas = {}
    for name, z in L.items():
        meas[name] = {"z": z}
        for v in res:
            k = min(res[v], key=lambda kk: abs(float(kk) - z))
            meas[name][v] = res[v][k]
    json.dump(
        {
            "source": os.path.basename(REF) + " (CONCEPT ART), filled-figure mask, %.1f px/m" % ppm,
            "note": "front/back: x runs left-right; side: x runs back..front (+x = facing direction). Arms merge with torso in side view.",
            "sections": meas,
        },
        open((_a[3] if len(_a) > 3 else os.path.join(here, "crew_ref22_measurements.json")), "w"),
        indent=1,
    )
    print({v: len(r) for v, r in res.items()})
