"""Register a fitted base to the clay frame: find the x shift (front view) and y shift (side view) that maximise silhouette
IoU against the clay masks, then translate every part (origin stays at the feet, z untouched) and save.
python3 register_clay.py <model.blend> <render_dir> <params.json>
(500 px/m search window is +-0.08 m; image u = 320 + 300 x in front view and u = 320 - 300 y in the side view.)"""

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REF = HERE.parents[2] / "docs" / "art" / "crew"
PPM = 300.0


def mask(p):
    return np.array(Image.open(p).convert("RGBA"))[..., 3] > 127


def best_shift(m, r, rng=None):
    rng = rng or range(-30, 31)
    best = (-1.0, 0)
    for s in rng:
        mm = np.roll(m, s, axis=1)
        v = (mm & r).sum() / (mm | r).sum()
        if v > best[0]:
            best = (v, s)
    return best


def main():
    blend, rd, params = (Path(x) for x in sys.argv[1:4])
    rd.mkdir(parents=True, exist_ok=True)

    def render():
        subprocess.run(
            [
                "blender",
                "-b",
                str(blend),
                "--python",
                str(HERE / "render_model.py"),
                "--",
                str(rd),
                str(params),
            ],
            check=True,
            capture_output=True,
        )

    render()
    sx = best_shift(
        mask(rd / "flat_front.png"),
        np.array(Image.open(REF / "ref37_mask_front.png").convert("L")) > 127,
    )
    sy = best_shift(
        mask(rd / "flat_side.png"),
        np.array(Image.open(REF / "ref37_mask_side.png").convert("L")) > 127,
    )
    dx = sx[1] / PPM  # model must move +x by shift px / 300
    dy = -sy[1] / PPM
    print("REG shift px", sx, sy, "metres dx dy", round(dx, 4), round(dy, 4))
    expr = (
        "import bpy\n"
        f"for o in bpy.data.objects:\n    if o.type == 'MESH' and not o.name.startswith('_'):\n        o.location.x += {dx}\n        o.location.y += {dy}\n"
        "bpy.ops.object.select_all(action='SELECT')\n"
        "bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)\n"
        f"bpy.ops.wm.save_as_mainfile(filepath={str(blend)!r})\n"
    )
    subprocess.run(
        ["blender", "-b", str(blend), "--python-expr", expr], check=True, capture_output=True
    )
    render()


if __name__ == "__main__":
    main()
