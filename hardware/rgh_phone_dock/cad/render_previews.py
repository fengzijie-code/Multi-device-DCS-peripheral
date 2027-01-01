"""Previews for RHG + Phone Dock assembly (reuses TEDAC RHG + PhoneStick jaws)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HW = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HW, "tEDAC_grips", "cad"))
sys.path.insert(0, os.path.join(HW, "phone_stick", "cad"))
import cadquery as cq
from cadquery import exporters
import rgh_phone_dock as D
import tEDAC_grips as T
import phone_stick as PS
from check_dock import jaw_top, jaw_bot

PREV = os.path.join(ROOT, "preview")


def assembly(with_phone=False):
    parts = [T.build_body(T.RHG_LAYOUT), T.build_cover("R"), D.build_dock(),
             jaw_top(PS.JAW_NOM), jaw_bot(PS.JAW_NOM), T.build_thumb_bezel(T.RHG_LAYOUT["thumb"])]
    # caps on RHG controls
    cap15 = T._cap_installed("hat15").rotate((0, 0, 0), (1, 0, 0), 180)
    cap17 = T._cap_installed("hat17").rotate((0, 0, 0), (1, 0, 0), 180)
    capr = T._cap_installed("rocker").rotate((0, 0, 0), (1, 0, 0), 180)
    capb = T._cap_installed("button").rotate((0, 0, 0), (1, 0, 0), 180)
    capt = T._cap_installed("toggle").rotate((0, 0, 0), (1, 0, 0), 180)
    for name, x, y, kind in T.RHG_LAYOUT["nav"]:
        cap = {"hat": cap15, "hat17": cap17, "rocker": capr}[kind]
        parts.append(cap.translate((x, y, 0)))
    for name, x, y in T.RHG_LAYOUT["tact"]:
        parts.append(capb.translate((x, y, 0)))
    for name, x, y in T.RHG_LAYOUT["toggle"]:
        parts.append(capt.translate((x, y, -3.0)))
    if with_phone:
        phone = cq.Workplane("XY").workplane(offset=D.PHONE_FRONT_Z).center(0.0, D.CENTER_Y).rect(152.2, 71.8).extrude(8.9)
        parts.append(phone)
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
    base = assembly(False)
    export_view(base, os.path.join(PREV, "rhg_dock_front.svg"), (-0.8, 0.45, -1.0))
    withphone = assembly(True)
    export_view(withphone, os.path.join(PREV, "rhg_dock_with_phone.svg"), (-0.8, 0.45, -1.0))
    export_view(withphone, os.path.join(PREV, "rhg_dock_back.svg"), (0.8, 0.45, 1.0))
    print("svg done")


if __name__ == "__main__":
    main()
