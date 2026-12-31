"""Render simple isometric previews (SVG) of LHG and RHG assemblies."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
from cadquery import exporters
import tEDAC_grips as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREV = os.path.join(ROOT, "preview")

def placed(shape, x=0, y=0, z=0, flip=False):
    s = shape
    if flip:
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    return s.translate((x, y, z))

def assembly(layout):
    parts = []
    body = T.build_body(layout)
    cover = T.build_cover(layout["hand"])
    parts += [body, cover]
    parts += [T.build_trigger_module(), T.build_trigger()[0]]
    if layout["thumb"]:
        parts += [T.build_thumb_bezel(layout["thumb"])]
    btn = T.build_cap_button(); hat15 = T.build_cap_hat(15.5); hat17 = T.build_cap_hat(17.0)
    rock = T.build_cap_rocker(); knob = T.build_cap_toggle()
    for name, x, y, kind in layout["nav"]:
        cap = {"hat": hat15, "hat17": hat17, "rocker": rock}[kind]
        parts.append(placed(cap, x, y, 0.0))
        if kind == "rocker":
            pass
    for name, x, y in layout["tact"]:
        parts.append(placed(btn, x, y, 0.0))
    for name, x, y in layout["toggle"]:
        parts.append(placed(knob, x, y, -3.0))
    return parts

def export_view(parts, path, proj):
    comp = cq.Compound.makeCompound([p.val() if hasattr(p, "val") else p for p in parts])
    exporters.export(comp, path, opt={
        "width": 900, "height": 900, "marginLeft": 8, "marginTop": 8,
        "showAxes": False, "projectionDir": proj, "strokeWidth": 0.8,
        "strokeColor": (0.92, 0.95, 0.92), "showHidden": False,
        "hiddenColor": (0.5, 0.5, 0.5),
    })

def main():
    for layout, name in ((T.LHG_LAYOUT, "LHG"), (T.RHG_LAYOUT, "RHG")):
        parts = assembly(layout)
        export_view(parts, os.path.join(PREV, f"{name}_front.svg"), (-0.9, 0.45, -1.0))
        export_view(parts, os.path.join(PREV, f"{name}_back.svg"), (0.9, 0.45, 1.0))
        print("svg", name)

if __name__ == "__main__":
    main()
