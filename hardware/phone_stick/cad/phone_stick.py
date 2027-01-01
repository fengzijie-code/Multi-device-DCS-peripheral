"""
PhoneStick Grip (v0.1) - handheld stick that clamps a phone in portrait and uses
the phone's own gyro (existing Android app TiltSource/YokeController) for pitch.

Coordinates (mm):
  X = right, Y = up, Z = front (phone/user side); backplate back face at z=0.
Print orientation / bed fit (target >= 220x220 mm):
  grip_back_lower : 192 x 112 x 20.6  -> as modeled (back on bed, z up)
  grip_back_upper :  86 x 112 x  5    -> as modeled
  splice_plate    :  90 x  30 x  3    -> as modeled (exported shifted to z>=0)
  grip_front      :  38 x 110 x 16.1  -> flip 180 deg about X (button face on bed)
  jaws            :  exported rotated so the long axis is vertical Z
  cap_button      :  exported print-ready (top face on bed)
Run:  python cad/phone_stick.py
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

# ============================================================================
# CONFIG
# ============================================================================
WALL = 2.6
PLATE_T = 5.0
PLATE_W = 112.0
PLATE_Y0, PLATE_Y1 = -26.0, 150.0
PLATE_R = 14.0
SPLIT_Y = 64.0                 # backplate split (lower/upper) so every part fits a 220 mm bed
SPLICE_W, SPLICE_H, SPLICE_T = 90.0, 38.0, 3.0
SPLICE_SCREWS = [(-22.0, SPLIT_Y - 10.0), (22.0, SPLIT_Y - 10.0),
                 (-22.0, SPLIT_Y + 10.0), (22.0, SPLIT_Y + 10.0)]
PIN_X = 35.0
PIN_R = 2.0
PIN_LEN = 6.0

# phone retention
PHONE_FRONT_Z = 20.5           # plane where phone front touches clamp lips (= max phone front)
LIP_T = 4.0
FOAM_T = 10.0                  # EVA foam on backplate (z 5..15 uncompressed)
FOAM_W, FOAM_Y0, FOAM_Y1 = 40.0, 4.0, 134.0

# clamp jaws
JAW_MIN, JAW_MAX, JAW_NOM = 30.0, 44.0, 37.0     # 60..88 mm phone width
JAW_WALL_T = 4.0
LIP_W = 5.0
JAW_Y0, JAW_Y1 = 6.0, 98.0
LIP_Y0, LIP_Y1 = 8.0, 96.0
FOOT_Y0, FOOT_Y1 = 20.0, 36.0
FOOT_Z0, FOOT_Z1 = PLATE_T, 9.5
FOOT_IN, FOOT_OUT = 0.0, 12.0   # foot outward only: nothing under the phone back
NUT_OFF_X = 6.0
NUT_Y = 28.0
SLOT_Y, SLOT_H = 28.0, 4.8
SLOT_X0, SLOT_X1 = 33.0, 52.0
NUT_AF = 7.0
NUT_DEPTH = 3.2

# handle (two shells split at z = SPLIT_Z)
HW = 38.0
HY0, HY1 = -128.0, -18.0       # handle 110 mm long
HR = 16.0
HD = 32.0
SPLIT_Z = 16.0
HANDLE_IN_W = HW - 2 * WALL
HANDLE_IN_Y0, HANDLE_IN_Y1 = HY0 + WALL, -28.0
HANDLE_IN_R = HR - WALL
POSTS = [(-13.0, -114.0), (13.0, -114.0), (-13.0, -34.0), (13.0, -34.0)]
POST_R = 3.4
POST_PILOT_R = 1.35
POST_PILOT_Z0, POST_PILOT_Z1 = 8.0, 16.5

# 3 buttons on front face
BUTTONS = [("B1", 0.0, -36.0), ("B2", -9.5, -58.0), ("B3", 9.5, -58.0)]
TACT_BODY, TACT_BOSS, TACT_HOLE = 6.5, 10.6, 4.8
SW_POCKET, BOSS_H = 4.2, 4.9

# button caps (same numbers as TEDAC project)
STEM_PROTRUDE = 3.45
CAP_PRETRAVEL = 0.35
SOCKET_D = STEM_PROTRUDE - CAP_PRETRAVEL
BORE_R = 1.9                   # bore dia 3.8 -> fits 3.2-3.6 mm stems
CAP_D = 11.4
CAP_H = 5.8
DISH_D = 0.8                   # thumb dish depth (keeps >=1.8 mm floor above the bore)

# base interface (reserved)
BASE_BOSS_XY_BACK = [(-13.0, 8.0), (13.0, 8.0)]     # (x, z) in back shell
BASE_BOSS_XY_FRONT = [(-13.0, 24.0), (13.0, 24.0)]  # (x, z) in front shell
BASE_BOSS_Y0, BASE_BOSS_Y1 = HY0, HY0 + 12.0
CABLE_PORT_W, CABLE_PORT_H, CABLE_PORT_YC = 12.0, 9.0, HY0 + 1.0


# ============================================================================
# primitives
# ============================================================================
def rrect(w, h, r, cx, cy, z0, z1):
    if z1 < z0:
        z0, z1 = z1, z0
    s = cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(w, h).extrude(z1 - z0)
    rr = min(r, w / 2 - 0.05, h / 2 - 0.05)
    return s.edges("|Z").fillet(rr) if rr > 0.05 else s


def box(w, h, cx, cy, z0, z1):
    if z1 < z0:
        z0, z1 = z1, z0
    return cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(w, h).extrude(z1 - z0)


def cyl(r, x, y, z0, z1, n=32):
    if z1 < z0:
        z0, z1 = z1, z0
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(z1 - z0)


def cyl_between(r, p0, p1):
    v0, v1 = cq.Vector(*p0), cq.Vector(*p1)
    d = v1 - v0
    return cq.Workplane(obj=cq.Solid.makeCylinder(r, d.Length, v0, d))


def union_all(base, parts):
    for p in parts:
        base = base.union(p)
    return base


def cut_all(base, parts):
    for p in parts:
        base = base.cut(p)
    return base


def _plate_slab(y0, y1, round_bottom=True, round_top=True):
    """Plate slab x +-PLATE_W/2, y0..y1, z 0..PLATE_T; optionally square off top/bottom 16 mm."""
    h = y1 - y0
    cy = (y0 + y1) / 2
    p = rrect(PLATE_W, h, PLATE_R, 0.0, cy, 0.0, PLATE_T)
    sq_h = PLATE_R + 2.0
    if not round_bottom:
        p = p.union(box(PLATE_W, sq_h, 0.0, y0 + sq_h / 2, 0.0, PLATE_T))
    if not round_top:
        p = p.union(box(PLATE_W, sq_h, 0.0, y1 - sq_h / 2, 0.0, PLATE_T))
    return p.clean()


# ============================================================================
# grip_back_lower : lower plate + shelf + handle back shell + clamp slots
# ============================================================================
def build_grip_back_lower():
    plate = _plate_slab(PLATE_Y0, SPLIT_Y, round_bottom=True, round_top=False)
    shelf = box(98.0, 8.0, 0.0, -4.0, PLATE_T, PHONE_FRONT_Z)
    hback = rrect(HW, HY1 - HY0, HR, 0.0, (HY0 + HY1) / 2, 0.0, SPLIT_Z)
    body = union_all(plate, [shelf, hback])

    cav = rrect(HANDLE_IN_W, HANDLE_IN_Y1 - HANDLE_IN_Y0, HANDLE_IN_R, 0.0,
                (HANDLE_IN_Y0 + HANDLE_IN_Y1) / 2, WALL, SPLIT_Z + 0.5)
    body = body.cut(cav)

    adds, cuts = [], []
    cuts.append(box(15.0, 16.0, 0.0, -4.0, 8.5, 19.5))              # shelf USB-C notch
    for sx in (1.0, -1.0):                                          # clamp screw slots
        cuts.append(box(SLOT_X1 - SLOT_X0, SLOT_H, sx * (SLOT_X0 + SLOT_X1) / 2, SLOT_Y,
                        -1.0, PLATE_T + 1.0))
    for (x, y) in POSTS:                                            # front-shell posts
        adds.append(cyl(POST_R, x, y, WALL, SPLIT_Z))
        cuts.append(cyl(POST_PILOT_R, x, y, POST_PILOT_Z0, POST_PILOT_Z1))
    for (x, z) in BASE_BOSS_XY_BACK:                                # base puck bosses
        adds.append(cyl_between(POST_R, (x, BASE_BOSS_Y0, z), (x, BASE_BOSS_Y1, z)))
        cuts.append(cyl_between(POST_PILOT_R, (x, BASE_BOSS_Y0, z), (x, BASE_BOSS_Y0 + 10.0, z)))
    cuts.append(box(CABLE_PORT_W, CABLE_PORT_H, 0.0, CABLE_PORT_YC, -1.0, HD + 1.0))
    for sx in (-1.0, 1.0):                                          # alignment pin holes
        cuts.append(cyl_between(PIN_R + 0.25, (sx * PIN_X, SPLIT_Y - PIN_LEN - 0.3, 2.5),
                                (sx * PIN_X, SPLIT_Y + 0.5, 2.5)))
    for (x, y) in SPLICE_SCREWS[:2]:                                # splice-screw pilots
        cuts.append(cyl(1.35, x, y, -0.2, 4.5))

    body = union_all(body, adds)
    body = cut_all(body, cuts)
    return body.clean()


# ============================================================================
# grip_back_upper : upper plate + alignment pins
# ============================================================================
def build_grip_back_upper():
    plate = _plate_slab(SPLIT_Y, PLATE_Y1, round_bottom=False, round_top=True)
    adds, cuts = [], []
    for sx in (-1.0, 1.0):
        adds.append(cyl_between(PIN_R, (sx * PIN_X, SPLIT_Y - PIN_LEN, 2.5), (sx * PIN_X, SPLIT_Y + 0.5, 2.5)))
    for (x, y) in SPLICE_SCREWS[2:]:
        cuts.append(cyl(1.35, x, y, -0.2, 4.5))
    body = union_all(plate, adds)
    body = cut_all(body, cuts)
    return body.clean()


def build_splice_plate():
    """Back-side doubler bridging the SPLIT_Y seam (4 x M3x8 self-tap into the plate)."""
    p = rrect(SPLICE_W, SPLICE_H, 6.0, 0.0, SPLIT_Y, -SPLICE_T, 0.0)
    cuts = []
    for (x, y) in SPLICE_SCREWS:
        cuts.append(cyl(1.7, x, y, -SPLICE_T - 1.0, 1.0))
        cuts.append(cyl(3.1, x, y, -SPLICE_T - 1.0, -SPLICE_T + 1.4))
    return cut_all(p, cuts).clean()


# ============================================================================
# grip_front : handle front shell with 3 button pockets on front face
# ============================================================================
def build_grip_front():
    outer = rrect(HW, HY1 - HY0, HR, 0.0, (HY0 + HY1) / 2, SPLIT_Z, HD)
    cav = rrect(HANDLE_IN_W, HANDLE_IN_Y1 - HANDLE_IN_Y0, HANDLE_IN_R, 0.0,
                (HANDLE_IN_Y0 + HANDLE_IN_Y1) / 2, SPLIT_Z - 0.5, HD - WALL)
    body = outer.cut(cav)

    adds, cuts = [], []
    for (x, y) in POSTS:
        cuts.append(cyl(1.65, x, y, HD - WALL - 1.0, HD + 1.0))
        cuts.append(cyl(3.1, x, y, HD - 1.6, HD + 1.0))
    inner_z = HD - WALL
    for name, x, y in BUTTONS:
        adds.append(box(TACT_BOSS, TACT_BOSS, x, y, inner_z - BOSS_H, inner_z))
    body = union_all(body, adds)
    body = cut_all(body, cuts)
    for name, x, y in BUTTONS:
        body = body.cut(box(TACT_BODY, TACT_BODY, x, y, inner_z - SW_POCKET - 1.0, inner_z + 0.05))
        body = body.cut(cyl(TACT_HOLE / 2, x, y, inner_z - 0.4, HD + 1.0))
    for (x, z) in BASE_BOSS_XY_FRONT:
        body = body.union(cyl_between(POST_R, (x, BASE_BOSS_Y0, z), (x, BASE_BOSS_Y1, z)))
        body = body.cut(cyl_between(POST_PILOT_R, (x, BASE_BOSS_Y0, z), (x, BASE_BOSS_Y0 + 10.0, z)))
    body = body.cut(box(CABLE_PORT_W, CABLE_PORT_H, 0.0, CABLE_PORT_YC, -1.0, HD + 1.0))
    return body.clean()


# ============================================================================
# clamp jaws
# ============================================================================
def build_jaw(side=1, nominal=JAW_NOM):
    x0 = nominal * side
    wall = box(JAW_WALL_T, JAW_Y1 - JAW_Y0, x0 + side * JAW_WALL_T / 2, (JAW_Y0 + JAW_Y1) / 2,
               PLATE_T, PHONE_FRONT_Z + LIP_T)
    lip = box(LIP_W, LIP_Y1 - LIP_Y0, x0 - side * LIP_W / 2, (LIP_Y0 + LIP_Y1) / 2,
              PHONE_FRONT_Z, PHONE_FRONT_Z + LIP_T)
    foot = box(FOOT_IN + FOOT_OUT, FOOT_Y1 - FOOT_Y0, x0 + side * (FOOT_OUT - FOOT_IN) / 2,
               (FOOT_Y0 + FOOT_Y1) / 2, FOOT_Z0, FOOT_Z1)
    j = union_all(wall, [lip, foot])
    hex_d = NUT_AF / math.sqrt(3.0) * 2.0 + 0.25
    # hex pocket opens AWAY from the plate (phone side, z = FOOT_Z1); the remaining floor
    # at the plate side is what the M4 screw pulls on -> jaw is clamped onto the plate
    hexp = (cq.Workplane("XY").workplane(offset=FOOT_Z1 - NUT_DEPTH).center(x0 + side * NUT_OFF_X, NUT_Y)
            .polygon(6, hex_d).extrude(NUT_DEPTH + 0.1))
    j = j.cut(hexp)
    j = j.cut(cyl(2.3, x0 + side * NUT_OFF_X, NUT_Y, FOOT_Z0 - 0.05, FOOT_Z1 - NUT_DEPTH + 0.2))
    return j.clean()


def jaw_print_ready(j):
    return j.rotate((0, 0, 0), (1, 0, 0), 90.0)


# ============================================================================
# button cap (top dish + sink bore; centred on the switch stem)
# ============================================================================
def cap_installed():
    H = CAP_H
    c = cyl(CAP_D / 2, 0, 0, -H, 0.0)
    dish = (cq.Workplane("XY").workplane(offset=-H + DISH_D).circle(1.6)
            .workplane(offset=-H - 0.4).circle(CAP_D / 2 + 2.0).loft())
    c = c.cut(dish)
    c = c.cut(cyl(BORE_R, 0, 0, -SOCKET_D, 0.1))
    try:
        c = c.faces(">Z").edges().chamfer(0.6)
    except Exception:
        pass
    return c.clean()


def cap_print_ready():
    # base on the bed (large flat ring), body rising; bore bridges 3.8 mm at z~3.1
    return cap_installed().rotate((0, 0, 0), (1, 0, 0), 180.0)


# ============================================================================
# optional base puck (reserved base interface)
# ============================================================================
def build_base_puck():
    plate = rrect(90.0, 90.0, 10.0, 0.0, 0.0, 0.0, 8.0)
    cuts = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cuts.append(cyl(2.3, sx * 13.0, sy * 8.0, -1.0, 9.0))   # M4 clearance (grip mount)
            cuts.append(cyl(4.0, sx * 13.0, sy * 8.0, -0.5, 3.0))   # head counterbore (bottom)
            cuts.append(cyl(2.8, sx * 36.0, sy * 36.0, -1.0, 9.0))  # corner holes (future base)
    cuts.append(cyl(4.25, 0.0, 0.0, -1.0, 9.0))                     # centre hole
    return cut_all(plate, cuts).clean()


# ============================================================================
# export
# ============================================================================
def export(shape, name, stl=True, step=False, translate=None):
    if translate:
        shape = shape.translate(translate)
    if stl:
        exporters.export(shape, os.path.join(STL_DIR, name + ".stl"), tolerance=0.15, angularTolerance=0.25)
    if step:
        exporters.export(shape, os.path.join(STEP_DIR, name + ".step"))
    bb = shape.val().BoundingBox()
    print("exported", name, [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)])


def main():
    export(build_grip_back_lower(), "grip_back_lower", step=True)
    export(build_grip_back_upper(), "grip_back_upper", step=True)
    export(build_splice_plate(), "splice_plate", translate=(0, 0, SPLICE_T))
    export(build_grip_front(), "grip_front", step=True)
    export(jaw_print_ready(build_jaw(+1, JAW_NOM)), "jaw_right", step=True)
    export(jaw_print_ready(build_jaw(-1, JAW_NOM)), "jaw_left", step=True)
    export(cap_print_ready(), "cap_button")
    export(build_base_puck(), "base_puck", step=True)
    print("done")


if __name__ == "__main__":
    main()
