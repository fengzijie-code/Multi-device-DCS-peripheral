"""
RHG Back-Saddle Phone Dock (v0.2) - low-CoG landscape phone saddle for TEDAC RHG.

Design rationale (why v0.1 was replaced):
  * v0.1 hung a 168x190 cantilever plate + PhoneStick jaws off 4 cover screws with
    phone center at y=226 mm (58 mm above RHG top) and 10 mm EVA foam between phone
    and plate -> hammerhead CoG (y=169 mm), high pitch inertia, spongy IMU coupling,
    M3x16 screws bottoming out in cover pilot holes.
  * v0.2 hugs RHG head from the side with two flat cheek plates clamped by four
    M4x8 thumbscrews (tool-free quick release; back cover screws never touched).
    Phone sits behind RHG back cover in a rigid bottom-ledge + backer + top-bar pocket:
    phone center y = 149.9 mm (only ~17.8 mm of phone above RHG top y=168), screen
    facing +Z (away from user), all front switches and PSP thumbstick untouched.
  * Phone screen faces +Z, USB-C (-y_dev) toward +X (right end) -> device axes align
    with stick axes: push/pull = rv[1], roll tilt = rv[2], shaft twist = rv[0].

Coordinates (mm) = TEDAC RHG coordinates:
  X right in CAD, Y up, Z back (front face z=0, body z 0..30, cover back z=32.8).

Run:  python cad/rgh_phone_dock.py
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

# ---- TEDAC RHG interface (matches tEDAC_grips.py: HEAD w=86, DEPTH=30, COVER_T=2.8) ----
RHG_HALF_X = 43.0
COVER_BACK_Z = 32.8
RHG_TOP_Y = 168.0

# ---- side cheek plates (clamp RHG head flanks) ----
SIDE_GAP = 0.2                         # per-side slip clearance on 86 mm head -> inner x = 43.2
XS_IN = RHG_HALF_X + SIDE_GAP          # 43.2
SIDE_T = 6.0
XS_OUT = XS_IN + SIDE_T                # 49.2
SIDE_Y0, SIDE_Y1 = 94.0, 225.0
SIDE_Z0, SIDE_Z1 = 4.0, 46.2           # stops 4 mm behind front face -> never near switch caps

# ---- back plate + side rails + cross slats + bottom shelf (one piece) ----
BK_HALF_W = XS_IN                      # 43.2 -> back plate fits between side cheeks
BK_Y0, BK_Y1 = 96.0, 224.0
BK_Z0, BK_Z1 = 35.2, 40.2              # 2.4 mm behind cover back 32.8 (clears cover screw heads)
BK_T = BK_Z1 - BK_Z0                   # 5.0

RAIL_X0, RAIL_X1 = 30.0, BK_HALF_W     # side rails occupy |x| in 30..43.2 (leave room for slots)
RAIL_Y0, RAIL_Y1 = 96.0, 222.0
RAIL_Z1 = 47.4                         # rail top below seat plane (SEAT_Z)

SLATS_Y = [(115.0, 127.0), (148.0, 160.0)]   # cross beams supporting backer
SEAT_Z = 48.6                          # phone backer support plane (top of cross slats)

# 4 structural M4 bolts along X joining side cheeks to side rails
BOLT_YS = (104.0, 212.0)
BOLT_Z = 41.2
BOLT_HOLE_D = 4.5
BOLT_NUT_SHOULDER_X = 38.5             # nut bears against shoulder from x=35.3..38.5
BOLT_POCKET_X0 = 30.0                  # pocket opens on inner X face of side rail

# top-bar adjustment slots in back plate (nut center travel y = 182..210 -> S = 60..88)
SLOT_X = 23.5
SLOT_W = 4.8
SLOT_YC, SLOT_LEN = 196.0, 32.8        # spans y 179.6..212.4, centers 182..210
CB_SLOT_W, CB_DEPTH = 9.2, 1.6         # head counterbore from z=35.2 to 36.8 (button head <=2.4mm)

# ---- phone pocket ----
Y_FLOOR = 114.0                        # hard bottom ledge plane (Pixel 6a: y 114..185.8, center 149.9)
SHELF_Y0 = Y_FLOOR - 5.0               # 109.0
SHELF_X = 42.8                         # 0.4 mm clearance to side cheek inner faces
LIP_OVERLAP_BOT = 6.0                  # bottom front lip overlap on phone screen margin
LIP_OVERLAP_TOP = 7.0                  # top bar front lip overlap
Z_LIP = 62.7                           # lip inner face (phone screen plane + 0.4 mm pad crush)
LIP_T = 4.4
Z_LIP_OUT = Z_LIP + LIP_T              # 67.1
# backer on SEAT_Z=48.6: t=4.8 -> phone back at 53.4, 8.9mm phone screen at 62.3 (0.4 pad to 62.7)
BACKER_T_DEFAULT = 4.8
BACKER_T_CASE = 2.2
BACKER_X = 38.0                        # 76 mm wide
BACKER_Y0, BACKER_Y1 = Y_FLOOR, 164.0  # 50 mm tall, bottom sits on shelf datum y=114
PHONE_BACK_Z = SEAT_Z + BACKER_T_DEFAULT   # 53.4
PHONE_NOM_T = 8.9                      # Pixel 6a bare thickness
PHONE_NOM_SHORT = 71.8                 # Pixel 6a short side
PHONE_NOM_LONG = 152.2                 # Pixel 6a long side
Y_TOP_NOM = Y_FLOOR + PHONE_NOM_SHORT  # 185.8
Y_TOP_MIN, Y_TOP_MAX = 174.0, 202.0    # phone short side 60..88 mm

# ---- top bar ----
TOPBAR_X = 29.6                        # half-width (fits between side rails at |x|=30)
TB_FOOT_H = 16.0                       # foot height in Y
TB_BEAM_H = 12.0                       # pressing beam height in Y
TB_FOOT_Z1 = 46.2                      # foot front face (6 mm thick)
TB_NUT_DEPTH = 3.3                     # pocket from TB_FOOT_Z1 down -> floor = 2.7 mm
TB_NUT_X = SLOT_X
NUT_AF = 7.0
NUT_POCKET_AF = 7.3
D_HEX = NUT_POCKET_AF / math.sqrt(3.0) * 2.0
TB_FINGER_X0, TB_FINGER_X1 = -17.0, -2.0   # finger window to phone volume rocker (above lip)

# ---- thumbscrews (4x M4x8 onto RHG side walls) ----
THUMB_HOLES = [(122.0, 18.0), (148.0, 18.0)]   # (y, z) - both on flat side wall y 100..152, z 0..30
THUMB_NUT_DEPTH = 3.2                  # pocket opens on inner face XS_IN; closed floor toward XS_OUT (2.8 mm web)
THUMB_CLEAR_D = 4.5


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").workplane(offset=z0)
            .moveTo((x0 + x1) / 2.0, (y0 + y1) / 2.0).rect(x1 - x0, y1 - y0)
            .extrude(z1 - z0))


def rbox(x0, x1, y0, y1, r, z0, z1):
    s = box(x0, x1, y0, y1, z0, z1)
    return s.edges("|Z").fillet(r)


def cyl_z(r, x, y, z0, z1):
    return (cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(z1 - z0))


def cyl_x(r, y, z, x0, x1):
    if x1 < x0:
        x0, x1 = x1, x0
    return cq.Workplane(obj=cq.Solid.makeCylinder(r, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0)))


def hex_x(y, z, x0, x1):
    if x1 < x0:
        x0, x1 = x1, x0
    p = cq.Workplane("XY").workplane(offset=0).polygon(6, D_HEX).extrude(x1 - x0)
    # rotate +Z extrusion -> +X; hex now has AF along Y, corner-to-corner along Z
    p = p.rotate((0, 0, 0), (0, 1, 0), 90)
    return p.translate((x0, y, z))


def hex_z(x, y, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).polygon(6, D_HEX).extrude(z1 - z0)


def union_all(base, parts):
    for p in parts:
        base = base.union(p)
    return base


# ============================================================================
# 1. Back plate + side rails + cross slats + bottom shelf  (x1)
# ============================================================================
def build_back_plate():
    body = box(-BK_HALF_W, BK_HALF_W, BK_Y0, BK_Y1, BK_Z0, BK_Z1)
    adds = []
    for sx in (1.0, -1.0):
        x0, x1 = sorted((sx * RAIL_X0, sx * RAIL_X1))
        adds.append(box(x0, x1, RAIL_Y0, RAIL_Y1, BK_Z1 - 0.5, RAIL_Z1))
    for (y0, y1) in SLATS_Y:
        adds.append(box(-BK_HALF_W, BK_HALF_W, y0, y1, BK_Z1 - 0.5, SEAT_Z))
    # bottom shelf floor + front lip (overlapping 0.5 mm into each other for clean union)
    adds.append(box(-SHELF_X, SHELF_X, SHELF_Y0, Y_FLOOR, BK_Z1 - 0.5, Z_LIP_OUT))
    adds.append(box(-SHELF_X, SHELF_X, Y_FLOOR - 0.5, Y_FLOOR + LIP_OVERLAP_BOT, Z_LIP, Z_LIP_OUT))
    body = union_all(body, adds)

    cuts = []
    # vertical slots for top bar M4 bolts (x = +-23.5)
    for sx in (1.0, -1.0):
        cuts.append(rbox(sx * SLOT_X - SLOT_W / 2, sx * SLOT_X + SLOT_W / 2,
                         SLOT_YC - SLOT_LEN / 2, SLOT_YC + SLOT_LEN / 2,
                         SLOT_W / 2 - 0.05, BK_Z0 - 1.0, BK_Z1 + 1.0))
        # counterbored head pocket from spine back so screw heads stay off RHG cover back
        cuts.append(rbox(sx * SLOT_X - CB_SLOT_W / 2, sx * SLOT_X + CB_SLOT_W / 2,
                         SLOT_YC - (SLOT_LEN + CB_SLOT_W - SLOT_W) / 2,
                         SLOT_YC + (SLOT_LEN + CB_SLOT_W - SLOT_W) / 2,
                         CB_SLOT_W / 2 - 0.05, BK_Z0 - 0.5, BK_Z0 + CB_DEPTH))
    # structural rail bolts along X: clearance hole from |x|=29.8 outward (never touch slots),
    # hex nut pocket from inner rail face (|x|=30.0) out to shoulder at |x|=38.5
    for y in BOLT_YS:
        for sx in (1.0, -1.0):
            x_in0, x_in1 = sorted((sx * BOLT_POCKET_X0, sx * BOLT_NUT_SHOULDER_X))
            cuts.append(hex_x(y, BOLT_Z, x_in0, x_in1))
            h0, h1 = sorted((sx * (RAIL_X0 - 0.2), sx * (XS_OUT + 1.0)))
            cuts.append(cyl_x(BOLT_HOLE_D / 2, y, BOLT_Z, h0, h1))
    body = cut_all(body, cuts)
    return body.clean()


def cut_all(base, parts):
    for p in parts:
        base = base.cut(p)
    return base


# ============================================================================
# 2. Side cheek plates (L / R mirror pair) - inner face at |x| = XS_IN
# ============================================================================
def build_side_cheek(hand="R"):
    """hand='R' builds right cheek at x = +43.2..+49.2; 'L' mirrors it to negative X."""
    body = rbox(XS_IN, XS_OUT, SIDE_Y0, SIDE_Y1, 2.0, SIDE_Z0, SIDE_Z1)
    cuts = []
    for y in BOLT_YS:
        cuts.append(cyl_x(BOLT_HOLE_D / 2, y, BOLT_Z, XS_IN - 1.0, XS_OUT + 1.0))
    for (y, z) in THUMB_HOLES:
        cuts.append(cyl_x(THUMB_CLEAR_D / 2, y, z, XS_IN - 1.0, XS_OUT + 1.0))
        # Captive nut sits against the CLOSED outer floor (XS_IN+depth .. XS_OUT): bolt head is
        # outside (larger |x|), so tightening pulls nut outward (+X toward head); floor blocks it.
        # Nut loads from inner face flush at XS_IN (never protrudes onto RHG wall).
        cuts.append(hex_x(y, z, XS_IN - 1.0, XS_IN + THUMB_NUT_DEPTH))
    body = cut_all(body, cuts)
    if hand == "L":
        body = body.mirror("YZ")
    return body.clean()


# ============================================================================
# 3. Top clamp bar (x1) - adjustable along slots, 2x M4x10 from back of spine
# ============================================================================
def build_top_bar(y_top=Y_TOP_NOM):
    foot = box(-TOPBAR_X, TOPBAR_X, y_top, y_top + TB_FOOT_H, BK_Z1, TB_FOOT_Z1)
    beam = box(-TOPBAR_X, TOPBAR_X, y_top, y_top + TB_BEAM_H, BK_Z1, Z_LIP_OUT)
    lip = box(-TOPBAR_X, TOPBAR_X, y_top - LIP_OVERLAP_TOP, y_top + 1.0, Z_LIP, Z_LIP_OUT)
    body = union_all(foot, [beam, lip])

    cuts = []
    nut_z0 = TB_FOOT_Z1 - TB_NUT_DEPTH
    for sx in (1.0, -1.0):
        x = sx * TB_NUT_X
        cuts.append(hex_z(x, y_top + TB_FOOT_H / 2.0, nut_z0, TB_FOOT_Z1 + 0.5))
        cuts.append(cyl_z(2.3, x, y_top + TB_FOOT_H / 2.0, BK_Z1 - 0.5, nut_z0 + 0.05))
    # finger window to phone volume rocker - stops below front lip so lip stays continuous
    cuts.append(box(TB_FINGER_X0, TB_FINGER_X1, y_top - 0.5, y_top + TB_BEAM_H + 1.0,
                    PHONE_BACK_Z - 3.0, Z_LIP - 0.4))
    body = cut_all(body, cuts)
    return body.clean()


# ============================================================================
# 4. Rigid phone backer plate (x1; two thickness options exported)
# ============================================================================
def build_backer(t=BACKER_T_DEFAULT):
    b = rbox(-BACKER_X, BACKER_X, BACKER_Y0, BACKER_Y1, 3.0, SEAT_Z, SEAT_Z + t)
    # fingernail notch on top edge for removal when phone is off
    b = b.cut(cyl_z(4.0, 0.0, BACKER_Y1 + 1.0, SEAT_Z - 1.0, SEAT_Z + t + 1.0))
    # center witness mark on front (shallow 0.6 mm groove)
    b = b.cut(box(-0.6, 0.6, BACKER_Y0 + 3.0, BACKER_Y0 + 10.0,
                  SEAT_Z + t - 0.6, SEAT_Z + t + 0.5))
    return b.clean()


# ============================================================================
# Print-ready transforms (every STL exported with zmin = 0, no supports)
# ============================================================================
def _on_bed(shape):
    bb = shape.val().BoundingBox()
    return shape.translate((-bb.xmin, -bb.ymin, -bb.zmin))


def print_back():
    # rotate about Y by -90 maps model X -> print Z: X-extruded profile lies flat on bed
    return _on_bed(build_back_plate().rotate((0, 0, 0), (0, 1, 0), -90.0))


def print_cheek(hand):
    # inner face (smaller |x|) on bed, outer nut pockets open upward
    ang = -90.0 if hand == "R" else 90.0
    return _on_bed(build_side_cheek(hand).rotate((0, 0, 0), (0, 1, 0), ang))


def print_topbar():
    # front lip outer face (z=Z_LIP_OUT) flat on bed; nut pockets bridge <=8.4 mm
    return _on_bed(build_top_bar(Y_TOP_NOM).rotate((0, 0, 0), (0, 1, 0), 180.0))


def print_backer(t):
    return _on_bed(build_backer(t))


def export(shape, name):
    stl_path = os.path.join(STL_DIR, name + ".stl")
    step_path = os.path.join(STEP_DIR, name + ".step")
    exporters.export(shape, stl_path, tolerance=0.12, angularTolerance=0.2)
    exporters.export(shape, step_path)
    bb = shape.val().BoundingBox()
    print("exported %-26s size %6.1f x %6.1f x %6.1f  zmin=%.2f" % (
        name, bb.xlen, bb.ylen, bb.zlen, bb.zmin))


def main():
    export(print_back(), "saddle_back")
    export(print_cheek("R"), "saddle_side_right")
    export(print_cheek("L"), "saddle_side_left")
    export(print_topbar(), "saddle_top_bar")
    export(print_backer(BACKER_T_DEFAULT), "phone_backer_4p8")
    export(print_backer(BACKER_T_CASE), "phone_backer_2p2")
    print("done")


if __name__ == "__main__":
    main()
