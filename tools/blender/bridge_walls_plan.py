"""Wall-by-wall plan for the blueprint bridge (docs/art/BRIDGE_ROOM_BRIEF.md section 9).

Pure Python. Frame: aft wall z=0, nose z=-9.4, +x starboard. Every wall is one run of
modular bays that join edge to edge; the sum of bay widths must equal the wall length.
`python3 -I tools/blender/bridge_walls_plan.py` draws the sketch and the elevations to
docs/art/bridge_room/.
"""

import math
import sys
from pathlib import Path

# code -> (label, body height m, upper detail, colour, depth m)
UNITS = {
    "SCAN": ("scanner console", 1.0, "screens", (60, 120, 170), 0.6),
    "TAC": ("tactical console", 1.0, "screens", (60, 120, 170), 0.6),
    "SYS": ("systems read-out", 1.0, "screens", (60, 120, 170), 0.6),
    "PLOT": ("plotting desk", 0.95, "screens", (70, 130, 160), 0.6),
    "COMMS": ("comms rack", 1.9, "dials", (90, 110, 140), 0.6),
    "MACH": ("machine bank", 1.9, "dials", (110, 100, 130), 0.6),
    "CAB": ("cabinet", 1.0, "drawers", (120, 120, 110), 0.6),
    "PNL": ("breaker panel", 1.9, "breakers", (100, 110, 100), 0.6),
    "VENT": ("vent and pipe riser", 1.9, "pipes", (90, 90, 90), 0.6),
    "LKRH": ("wall locker", 1.9, "doors", (125, 115, 95), 0.3),
    "SEATBAY": ("seat bay (harness panel)", 1.9, "harness", (150, 110, 60), 0.3),
    "LKRT": ("tall locker", 2.6, "doors", (125, 115, 95), 0.6),
    "MACHT": ("life-support bank", 2.6, "dials", (110, 100, 130), 0.6),
    "STNMAP": ("star map station", 1.0, "screens", (60, 120, 170), 0.8),
    "STNPLAN": ("planner station", 1.0, "screens", (70, 130, 160), 0.8),
    "STNHELM": ("helm station", 1.0, "screens", (60, 150, 120), 0.8),
    "CONW": ("sill console under canopy", 0.95, "screens", (60, 130, 110), 0.6),
    "PILOT": ("pilot station", 1.0, "screens", (60, 150, 120), 0.6),
    "COPILOT": ("co-pilot / shields station", 1.0, "screens", (60, 150, 120), 0.6),
    "CENTRE": ("centre pillar", 1.9, "pipes", (90, 90, 90), 0.6),
    "GAP": ("open canopy wall beside the helm", 0.0, "glass", (20, 30, 50), 0.0),
    "FILL": ("filler panel", 1.9, "panel", (100, 100, 100), 0.3),
}
OVERHEAD = "overhead lockers 1.95 to 2.6 m, strip light 2.8 m, pipe run and cable tray 2.9 to 3.1 m"

# Beam is the labelled 7.2 m (Michael chose it over the drawing's ratio, 2026-12-16).
HALF = 3.6
NOSE_HALF = 0.8
BULK = -5.5
NOSE = -9.4
_SL = math.hypot(HALF - NOSE_HALF, BULK - NOSE)
_ux, _uz = (NOSE_HALF - HALF) / _SL, (NOSE - BULK) / _SL
_nb = (-abs(_uz), abs(_ux))  # inward normal of the starboard slope (-x, +z)

# name -> (start (x, z), end (x, z), inward normal (x, z), bays). Bays are listed from the start.
# STN bays are the three gameplay stations (their own models and nodes in ship.tscn).
RUNS = {
    "starboard wall": (
        (HALF, BULK),
        (HALF, 0.0),
        (-1, 0),
        [
            ("STNPLAN", 1.6),
            ("MACH", 0.9),
            ("SYS", 1.1),
            ("LKRH", 0.6),
            ("SEATBAY", 0.7),
            ("LKRH", 0.6),
        ],
    ),
    "port wall": (
        (-HALF, BULK),
        (-HALF, 0.0),
        (1, 0),
        [
            ("STNMAP", 1.6),
            ("COMMS", 0.9),
            ("TAC", 1.1),
            ("LKRH", 0.6),
            ("SEATBAY", 0.7),
            ("LKRH", 0.6),
        ],
    ),
    # The 1.8 m door to the fore corridor sits in the middle of the aft wall (no bay there).
    "aft wall, port": (
        (-3.3, 0.0),
        (-0.9, 0.0),
        (0, -1),
        [("LKRT", 0.8), ("MACHT", 0.8), ("LKRT", 0.8)],
    ),
    "aft wall, starboard": (
        (0.9, 0.0),
        (3.3, 0.0),
        (0, -1),
        [("LKRT", 0.8), ("MACHT", 0.8), ("LKRT", 0.8)],
    ),
    "bulkhead aft face, port": (
        (-2.8, BULK),
        (-0.9, BULK),
        (0, 1),
        [("CAB", 0.9), ("PNL", 0.5), ("VENT", 0.5)],
    ),
    "bulkhead aft face, starboard": (
        (0.9, BULK),
        (2.8, BULK),
        (0, 1),
        [("VENT", 0.5), ("PNL", 0.5), ("CAB", 0.9)],
    ),
    "bulkhead nose face, port": (
        (-2.3, BULK),
        (-0.9, BULK),
        (0, -1),
        [("CAB", 0.5), ("MACH", 0.9)],
    ),
    "bulkhead nose face, starboard": (
        (0.9, BULK),
        (2.3, BULK),
        (0, -1),
        [("MACH", 0.9), ("CAB", 0.5)],
    ),
    "canopy slope, port": (
        (-HALF, BULK),
        (-NOSE_HALF, NOSE),
        (-_nb[0], _nb[1]),
        [("GAP", 0.5)] + [("CONW", 1.1)] * 3 + [("GAP", _SL - 3.8)],
    ),
    "canopy slope, starboard": (
        (HALF, BULK),
        (NOSE_HALF, NOSE),
        (_nb[0], _nb[1]),
        [("GAP", 0.5)] + [("CONW", 1.1)] * 3 + [("GAP", _SL - 3.8)],
    ),
    "nose face": ((-NOSE_HALF, NOSE), (NOSE_HALF, NOSE), (0, 1), [("STNHELM", 1.6)]),
}
# x, z, width across, depth along the ship, yaw (the chair faces -Z at yaw 0)
FREE = {
    "holo table": (0.0, -3.0, 1.8, 1.9, 0),
    "pilot seat": (0.7, -7.5, 0.6, 0.6, 0),
    "co-pilot seat": (-0.7, -7.5, 0.6, 0.6, 0),
    "crew seat 3": (2.85, -1.15, 0.7, 0.7, 90),
    "crew seat 4": (-2.85, -1.15, 0.7, 0.7, -90),
}
# Partition stubs that frame the console bays on the aft section (blueprint): z, length into the room, thickness.
PARTITIONS = []


def length(name: str) -> float:
    a, b = RUNS[name][0], RUNS[name][1]
    return math.hypot(b[0] - a[0], b[1] - a[1])


def check() -> list[str]:
    errs = []
    for n, (_, _, _, bays) in RUNS.items():
        total = sum(w for _, w in bays)
        if abs(total - length(n)) > 0.06:
            errs.append(f"{n}: bays add to {total:.2f} m, wall is {length(n):.2f} m")
    return errs


def draw(out: Path) -> None:
    from PIL import Image, ImageDraw

    S = 90
    W, H = int(9.4 * S) + 140, int(2 * HALF * S) + 120
    im = Image.new("RGB", (W, H), (18, 28, 44))
    d = ImageDraw.Draw(im)

    def P(x, z):
        return (70 + (9.4 + z) * S, 60 + (HALF - x) * S)

    hull = [
        (-NOSE_HALF, NOSE),
        (NOSE_HALF, NOSE),
        (HALF, BULK),
        (HALF, 0),
        (-HALF, 0),
        (-HALF, BULK),
    ]
    d.polygon([P(x, z) for x, z in hull], fill=(40, 52, 70), outline=(200, 220, 255), width=3)
    for n, (a, b, nrm, bays) in RUNS.items():
        ln = length(n)
        ux, uz = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
        t = 0.0
        for code, w in bays:
            lab, _, _, col, dep = UNITS[code]
            p0 = (a[0] + ux * t, a[1] + uz * t)
            p1 = (a[0] + ux * (t + w), a[1] + uz * (t + w))
            q = [
                p0,
                p1,
                (p1[0] + nrm[0] * dep, p1[1] + nrm[1] * dep),
                (p0[0] + nrm[0] * dep, p0[1] + nrm[1] * dep),
            ]
            d.polygon([P(x, z) for x, z in q], fill=col, outline=(255, 255, 255))
            mx, mz = (p0[0] + p1[0]) / 2 + nrm[0] * dep / 2, (p0[1] + p1[1]) / 2 + nrm[1] * dep / 2
            d.text(P(mx, mz), code, fill=(255, 255, 255), anchor="mm")
            t += w
    for n, (x, z, w, dp, _yaw) in FREE.items():
        d.rectangle(
            [
                P(x - w / 2, z - dp / 2)[0],
                P(x + w / 2, z - dp / 2)[1],
                P(x + w / 2, z + dp / 2)[0],
                P(x - w / 2, z + dp / 2)[1],
            ],
            fill=(60, 170, 190) if "holo" in n else (150, 110, 60),
            outline=(255, 255, 255),
        )
        d.text(
            P(x, z), n.split()[0] if "seat" not in n else "seat", fill=(255, 255, 255), anchor="mm"
        )
    for z, ln, th in PARTITIONS:
        for sx in (1, -1):
            x0, x1 = sorted((sx * HALF, sx * (HALF - ln)))
            d.rectangle(
                [P(x0, z - th / 2)[0], P(x1, z)[1], P(x0, z + th / 2)[0], P(x0, z)[1]],
                fill=(220, 220, 220),
            )
    d.text(
        (70, 14),
        "Walls filled end to end (bay codes in the table). Nose left, aft wall right, top = starboard.",
        fill=(255, 255, 255),
    )
    im.save(out / "walls_topdown.png")

    # Elevations: one strip per run, looking at the wall from inside the room.
    strips = list(RUNS.items())
    K = 140  # px per metre
    EH = int(3.1 * K) + 50
    Wd = int(7.4 * K) + 40
    sheet = Image.new("RGB", (Wd, EH * len(strips)), (18, 28, 44))
    sd = ImageDraw.Draw(sheet)
    for i, (n, (_, _, _, bays)) in enumerate(strips):
        y0 = i * EH + 30
        sd.text(
            (10, i * EH + 8), f"{n}  ({length(n):.2f} m)  view from inside", fill=(255, 255, 255)
        )
        floor = y0 + int(3.1 * K)
        sd.rectangle([20, y0, 20 + int(length(n) * K), floor], outline=(120, 140, 170))
        x = 20
        for code, w in bays:
            lab, h, det, col, _ = UNITS[code]
            wp = int(w * K)
            sd.rectangle([x, floor - int(h * K), x + wp, floor], fill=col, outline=(255, 255, 255))
            if h < 1.2:
                sd.rectangle(
                    [x + 4, floor - int((h + 0.5) * K), x + wp - 4, floor - int(h * K) - 2],
                    fill=(30, 50, 45),
                    outline=(120, 200, 160),
                )
            if code in ("CONW", "PILOT", "COPILOT"):
                sd.rectangle(
                    [x + 2, floor - int(2.7 * K), x + wp - 2, floor - int(1.6 * K)],
                    fill=(10, 20, 40),
                    outline=(150, 190, 230),
                )
            elif h < 2.0 and code not in ("AIRLOCK",):
                sd.rectangle(
                    [x + 2, floor - int(2.6 * K), x + wp - 2, floor - int(1.95 * K)],
                    fill=(105, 100, 85),
                    outline=(200, 200, 200),
                )
            sd.text((x + wp // 2, floor - 6), code, fill=(255, 255, 255), anchor="ms")
            x += wp
        sd.rectangle([20, y0, 20 + int(length(n) * K), y0 + int(0.2 * K)], fill=(230, 220, 160))
    sheet.save(out / "walls_elevations.png")


if __name__ == "__main__":
    e = check()
    print("\n".join(e) or "all runs add up")
    if e:
        sys.exit(1)
    draw(Path(__file__).resolve().parents[2] / "docs" / "art" / "bridge_room")
