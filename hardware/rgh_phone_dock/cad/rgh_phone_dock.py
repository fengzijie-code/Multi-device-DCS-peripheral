"""
RHG Phone Dock (v0.1) - detachable landscape phone clamp that bolts onto the back
of the TEDAC RHG (AH-64D CPG right handgrip) using its 4 upper cover screws.
Phone lies HORIZONTALLY above the RHG head (clamped by short side, 60-88 mm);
reuses the PhoneStick jaw part (jaw_right.stl x2, rotated +/-90 deg).

Coordinates = TEDAC RHG project coordinates (mm):
  X right, Y up, Z depth: RHG front face (controls) at z=0, body z 0..30,
  RHG back cover z 30..32.8. Dock plate z 32.8..37.8; phone/jaws on the -z side
  (same side as the RHG control face), i.e. phone sits above the RHG head.
Run: python cad/rgh_phone_dock.py
"""
import os
import math
import cadquery as cq
from cadquery import exporters

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STL_DIR = os.path.join(ROOT, "stl")
STEP_DIR = os.path.join(ROOT, "step")
PREVIEW_DIR = os.path.join(ROOT, "preview")
for d in (STL_DIR, STEP_DIR, PREVIEW_DIR):
    os.makedirs(d, exist_ok=True)

# ---- TEDAC RHG interface (must match hardware/tEDAC_grips/cad/tEDAC_grips.py) ----
COVER_BACK_Z = 32.8            # TEDAC: DEPTH 30 + COVER_T 2.8
DOCK_T = 5.0                   # dock plate thickness (matches PhoneStick plate 5)
Z0, Z1 = COVER_BACK_Z, COVER_BACK_Z + DOCK_T
# upper 4 cover screws of TEDAC RHG (COVER_SCREWS[2:]+top two):
MOUNT_HOLES = [(-24.0, 162.2), (24.0, 162.2), (-37.2, 112.0), (37.2, 112.0)]

# ---- dock outline ----
FLANGE_W, FLANGE_Y0, FLANGE_Y1, FLANGE_R = 86.0, 96.0, 172.0, 12.0
CLAMP_W, CLAMP_Y0, CLAMP_Y1, CLAMP_R = 168.0, 156.0, 286.0, 14.0

# ---- landscape phone clamp (jaws reuse PhoneStick jaw_right geometry) ----
CENTER_Y = 226.0               # clamp centre (bottom jaw foot clears RHG head up to 88 mm phones)
JAW_MIN, JAW_MAX = 30.0, 44.0  # phone short side 60..88 mm  (clamped dimension)
JAW_HALF_LEN = 46.0            # jaw bar length 92 mm, centred on x=0
NUT_X_TOP, NUT_X_BOT = -24.0, 24.0
SLOT_W, SLOT_LEN = 4.8, 18.0
SLOT_TOP = (NUT_X_TOP, CENTER_Y + (JAW_MIN + JAW_MAX) / 2 + 6.0)   # 261
SLOT_BOT = (NUT_X_BOT, CENTER_Y - (JAW_MIN + JAW_MAX) / 2 - 6.0)   # 175
FOAM_X, FOAM_Y = 0.0, 226.0
FOAM_W, FOAM_H = 120.0, 48.0   # 10 mm EVA foam pad on plate front (z 22.8..32.8)
PHONE_FRONT_Z = Z0 - (5.0 + 10.0 + 0.45)   # phone front plane = jaw lip rear face (17.35)


def rrect(w, h, r, cx, cy, z0, z1):
    s = cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(w, h).extrude(z1 - z0)
    rr = min(r, w / 2 - 0.05, h / 2 - 0.05)
    return s.edges("|Z").fillet(rr) if rr > 0.05 else s


def box(w, h, cx, cy, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(w, h).extrude(z1 - z0)


def cyl(r, x, y, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(z1 - z0)


def build_dock():
    flange = rrect(FLANGE_W, FLANGE_Y1 - FLANGE_Y0, FLANGE_R, 0.0, (FLANGE_Y0 + FLANGE_Y1) / 2, Z0, Z1)
    clamp = rrect(CLAMP_W, CLAMP_Y1 - CLAMP_Y0, CLAMP_R, 0.0, (CLAMP_Y0 + CLAMP_Y1) / 2, Z0, Z1)
    body = flange.union(clamp)
    cuts = []
    # mount holes: through + counterbore from back (+z side)
    for (x, y) in MOUNT_HOLES:
        cuts.append(cyl(1.7, x, y, Z0 - 1.0, Z1 + 1.0))
        cuts.append(cyl(3.1, x, y, Z1 - 1.6, Z1 + 1.0))
    # vertical clamp screw slots (through)
    for (x, yc) in (SLOT_TOP, SLOT_BOT):
        cuts.append(box(SLOT_W, SLOT_LEN, x, yc, Z0 - 1.0, Z1 + 1.0))
    # small weight-relief / cable notch at clamp plate top? skip
    for c in cuts:
        body = body.cut(c)
    return body.clean()


def export(shape, name, step=True):
    exporters.export(shape, os.path.join(STL_DIR, name + ".stl"), tolerance=0.12, angularTolerance=0.2)
    if step:
        exporters.export(shape, os.path.join(STEP_DIR, name + ".step"))
    bb = shape.val().BoundingBox()
    print("exported", name, [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], "z", round(bb.zmin, 2), round(bb.zmax, 2))


if __name__ == "__main__":
    export(build_dock(), "RHG_phone_dock")
    print("done")
