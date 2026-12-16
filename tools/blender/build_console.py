"""Build prop_bridge_console_angled: profile-sweep model -> attach check -> palette materials -> .blend -> .glb.

    blender -b --factory-startup --python-exit-code 1 -P tools/blender/build_console.py [-- --no-render]

The geometry comes from bridge_console_angled.py (cnb_prop kit: a side profile extruded along X, flush screens
cut into tilted faces, controls as separate parts). Checks: cnb_propcheck (floating parts, declared attachments,
solid walls, size). Export goes through nullfront_export (pal_* materials, budgets) so the game can restyle it.
"""
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy  # noqa: E402
import cnb_prop as cp  # noqa: E402
import cnb_propcheck as chk  # noqa: E402
import nullfront_export as nx  # noqa: E402

NAME = "prop_bridge_console_angled"
ROOT = HERE.parents[1]

# cnb look-material -> palette entry (assets/materials/palette/palette.json)
PAL = {"putty": "metal_grey", "trim": "panel_light", "panel_dark": "gunmetal", "machine": "gunmetal", "bolt": "gunmetal",
       "keycap": "panel_light", "keycap_dark": "gunmetal", "cable": "hazard_black", "bare": "panel_light",
       "red_paint": "alert_red", "amber": "amber_glow", "screen_teal": "teal_glow", "glass_dark": "glass_teal",
       "led_red": "alert_red", "screen_dim": "glass_teal"}
# our part -> exported (spec) part name; several of ours may merge into one named part
GROUPS = {
    "Console_Body": ["dash_c"], "Console_Wing_L": ["dash_l"], "Console_Wing_R": ["dash_r"],
    "Base_Cabinet_L": ["leg_l"], "Base_Cabinet_R": ["leg_r"], "Base_Panel_R": ["leg_r_panel"], "Base_Panel_C": ["knee_panel"],
    "Vent_Grille": ["vents"],
    "Screen_Main": ["glass_dash_c"], "Screen_Wing_L": ["glass_dash_l"], "Screen_Wing_R": ["glass_dash_r"],
    "Screen_Display": ["ui"],
    "Keypad_L": ["key_plate_l", "keys_l", "keys_dark_l", "keys_lit_l"],
    "Keypad_C": ["key_plate_c", "keys_c", "keys_dark_c", "keys_lit_c"],
    "Switch_Bank_R": ["toggle_plates", "toggle_collars", "toggle_levers", "guard", "key_plate_r", "keys_r", "keys_dark_r", "keys_lit_r"],
    "Dials": ["gauges", "gauge_glass", "gauge_needles"],
    "Throttle_Quadrant": ["throttle_plate"],
    "Interactive_Throttle_L": ["throttle_slider_l", "throttle_stem_l", "throttle_knob_l"],
    "Interactive_Throttle_R": ["throttle_slider_r", "throttle_stem_r", "throttle_knob_r"],
    "Interactive_Joystick": ["stick_base", "stick_boot", "stick_shaft", "stick_grip", "stick_trigger", "stick_hat"],
}

bpy.ops.wm.read_factory_settings(use_empty=True)
spec = importlib.util.spec_from_file_location("bridge_console_angled", HERE / "bridge_console_angled.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
prop = mod.build()
prop.seal()
report = chk.check_scene()
print("CNB_PROP_REPORT " + json.dumps({k: report[k] for k in ("ok", "errors", "parts")}))
if not report["ok"]:
    print("CNB_PROP_FAIL " + "; ".join(report["errors"]))
    sys.exit(1)
focus = prop.focus

# ---- palette materials, named parts, one root --------------------------------------------------------------
mats = nx.ensure_palette_materials()
unused = {n for g in GROUPS.values() for n in g}
missing = [n for n in prop.parts if n not in unused]
assert not missing, f"parts without an export name: {missing}"
root = bpy.data.objects.new(NAME, None)
bpy.context.scene.collection.objects.link(root)
for gname, members in GROUPS.items():
    objs = [prop.parts[m] for m in members if m in prop.parts]
    if not objs:
        continue
    for o in objs:
        for a in list(o.data.color_attributes):
            o.data.color_attributes.remove(a)
        o.data.materials.clear()
        o.data.materials.append(mats[PAL[o["cnb_mat"]]])
        for p in o.data.polygons:
            p.material_index = 0
            p.use_smooth = False
    if len(objs) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active if len(objs) > 1 else objs[0]
    ob.name = gname
    ob.data.name = gname
    ob.parent = root
bpy.context.view_layer.update()
blend = ROOT / "art/blender/props" / f"{NAME}.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
rep = nx.validate(root, nx.load_palette())
print("NX_VALIDATE", rep.errors, rep.warnings if hasattr(rep, "warnings") else "")
if rep.errors:
    sys.exit(1)
out = nx.export_object(root, ROOT / "assets/models/props")
if "--no-render" not in sys.argv:
    from types import SimpleNamespace
    view = SimpleNamespace(name=NAME, parts={o.name: o for o in root.children}, focus=focus)
    cp.render_views(view, ROOT / "art/blender/props/out" / NAME)
print("CNB_PROP_OK", out)
