"""Isometric SVG previews for PhoneStick Grip (assembled, phone not shown)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
from cadquery import exporters
import phone_stick as P

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREV = os.path.join(ROOT, "preview")


def assembly():
    parts = [P.build_grip_back_lower(), P.build_grip_back_upper(), P.build_splice_plate(),
             P.build_grip_front()]
    parts.append(P.build_jaw(+1, P.JAW_NOM))
    parts.append(P.build_jaw(-1, P.JAW_NOM))
    cap = P.cap_installed().rotate((0, 0, 0), (1, 0, 0), 180)
    for name, x, y in P.BUTTONS:
        parts.append(cap.translate((x, y, P.HD)))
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
    parts = assembly()
    export_view(parts, os.path.join(PREV, "grip_front.svg"), (0.8, 0.5, 1.0))
    export_view(parts, os.path.join(PREV, "grip_back.svg"), (-0.8, 0.5, -1.0))
    print("svg done")


if __name__ == "__main__":
    main()
