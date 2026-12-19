# Assembles locked shell (+ optional additive nose extras) with props, plus views. Units m; rear wall y=0, nose y=L.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_cockpit_shell import build_shell
from gen_cockpit_props import build_props


def build(p, extras=None, props=True):
    L, Wd, Ht = p["L"], p["W"], p["H"]

    def r(v):
        return int(v * 100)

    mats = {
        "floor": [0.05, 0.05, 0.06],
        "dash": [0.3, 0.32, 0.34],
        "ped": [0.2, 0.22, 0.24],
        "seat": [0.3, 0.15, 0.07],
        "frame": [0.18, 0.2, 0.21],
        "glass": [0.2, 0.15, 0.35],
        "roof": [0.12, 0.14, 0.15],
        "hull": [0.22, 0.24, 0.26],
        "screen": [0.1, 1, 0.5, 2.5],
        "hazard": [0.7, 0.55, 0],
        "dark": [0.03, 0.035, 0.04],
        "lamp": [0.9, 0.95, 1, 6],
        "red": [0.8, 0.05, 0.03, 1],
    }
    objs = build_shell(p, extras)
    parts, inst = build_props(p) if props else ({}, [])

    def ort(pos, rot, res, sc):
        return {"ortho": sc, "pos": pos, "rot": rot, "res": res}

    def iso(**k):
        return dict(
            {
                "fov": 30,
                "pos": [-7, L + 6, 5.5],
                "look": [0, L / 2, 1.2],
                "rot": [0, 0, 0],
                "res": [960, 540],
            },
            **k,
        )

    V = {
        "top": dict(ort([0, L / 2, 6], [0, 0, -90], [r(L), r(Wd)], L), hide_tags=["roof"]),
        "side": dict(
            ort([-8, L / 2, Ht / 2], [90, 0, -90], [r(L), r(Ht)], L), hide_tags=["portwall"]
        ),
        "front": ort([0, L + 8, Ht / 2], [90, 0, 180], [r(Wd), r(Ht)], Wd),
        "rear": dict(ort([0, -8, Ht / 2], [90, 0, 0], [r(Wd), r(Ht)], Wd), hide_tags=["rear"]),
        "iso": iso(hide_tags=["roof", "portwall"]),
        "iso_structure_only": iso(hide_layers=["prop"]),
        "iso_props_only": iso(hide_layers=["structure"]),
    }
    return {
        "object": "cockpit (blueprint)",
        "materials": mats,
        "objects": objs,
        "parts": parts,
        "instances": inst,
        "views": V,
        "light_pos": [0, L / 2, 4],
        "light": 300,
        "anchors": {i["name"]: i["anchor"] for i in inst},
    }
