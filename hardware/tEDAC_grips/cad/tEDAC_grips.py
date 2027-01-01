"""
TEDAC LHG / RHG functional grips - parametric CadQuery generator.

AH-64D CPG TEDAC left/right handgrips, 3D-printable functional replica
(controls per DCS AH-64D Flight Manual p131-135, figs 46/47).

Coordinate system (mm):
  X = right(+) / left(-)   (looking at the front face)
  Y = up
  Z = depth: front face at z = 0, body extends to z = +DEPTH (back side),
      caps / trigger module sit at z < 0 (outside / user side).

Print orientation notes:
  * body, cover, trigger module, bezel: flat face on the build plate (flip as needed)
  * caps: socket opening down is fine (short bridge), or flip with socket up
All layout / hardware dimensions live in the CONFIG section below. Change a number,
re-run `python cad/tEDAC_grips.py` and everything regenerates.
"""
import os
import math
import json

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
# CONFIG - verify against the parts you actually buy
# ============================================================================
WALL = 2.6          # shell wall thickness
DEPTH = 30.0        # body depth (front face z=0 .. back opening z=DEPTH)
COVER_T = 2.8       # back cover thickness

# --- 5-way navigation switch: XKB TM-2028 (10x10x10, through-hole, 6P) ---
# Body 10.2 x 10.2 x ~5.3 mm, actuator ~4.7 mm above body -> total 10 mm.
# The front-wall opening is phi 8.2 so the stem can tilt +/-15 deg without
# rubbing; the body sits in a square pocket behind the front wall.
NAV_BODY = 10.6     # square pocket inner size (10.2 + 0.4 clearance)
NAV_BOSS = 13.4     # square boss outer size (1.4 mm wall around pocket)
NAV_HOLE = 8.2      # circular hole through front wall (stem + tilt clearance)
NAV_POCKET = 6.0    # pocket depth behind front wall
NAV_BOSS_H = 7.4    # sleeve depth (1.4 mm solid back wall retains the switch)
# --- 6x6x9.5 long-stem tactile push button ---
TACT_BODY = 6.5
TACT_BOSS = 10.6
TACT_HOLE = 4.8
TACT_POCKET = 4.2
TACT_BOSS_H = 5.6   # 1.4 mm solid back wall
BOSS_H = TACT_BOSS_H

TOGGLE_HOLE = 6.4   # MTS-103 M6 bushing clearance
THUMB_HOLE = 20.0   # PSP thumbstick opening

# --- long-stem tact switches: how far the actuator pokes out of the front face ---
# 6x6x9.5 tact body sits in the TACT_POCKET behind the front wall -> ~3.45 mm.
# MEASURE after the parts arrive and update STEM_PROTRUDE if needed (cap bore
# depth and trigger bump gaps follow it automatically).
STEM_PROTRUDE = 3.45
# Cap rests ON the switch stem: its base floats CAP_PRETRAVEL above the panel so
# the switch can actually be pushed (if the base sat flush on the panel it would
# hit the panel face before the switch travels!). Socket ceiling depth below the
# cap base = STEM_PROTRUDE - CAP_PRETRAVEL.
CAP_PRETRAVEL = 0.35        # floating gap at rest = press travel (tact switch ~0.25-0.3)
SOCKET_D = STEM_PROTRUDE - CAP_PRETRAVEL
BORE_R = 1.9                # cap bore radius: dia 3.8 fits 3.2-3.6 mm stems

# --- TM-2028 5-way cap: raised on a nose so the hat can tilt +/-15 deg ---
# TM-2028 total height 10 mm, body ~5.3 mm -> stem ~4.7 mm above body, which
# sits at z=WALL -> stem tip at z = WALL - 4.7 = -2.1.
NAV_STEM_PROTRUDE = 2.1
NAV_CAP_LIFT = 2.6          # cap base floats 2.6 mm in front of the panel
NAV_NOSE_L = 3.1            # nose reaches +0.5 mm into the phi8.2 wall hole
NAV_NOSE_R = 3.4            # phi6.8 nose: 1.5 mm wall around phi3.8 bore
NAV_TILT_DEG = 15.0
# blind-bore ceiling local z (relative to cap base): stem tip is NAV_CAP_LIFT -
# NAV_STEM_PROTRUDE above the base, ceiling sits CAP_PRETRAVEL further out.
NAV_CEILING_Z = NAV_CAP_LIFT - NAV_STEM_PROTRUDE - CAP_PRETRAVEL

THUMB_SCREW_DY = 14.8       # bezel M3 screws above/below thumbstick centre (wall >=1.35mm)
DISH_D = 0.8                # thumb dish depth on hat/button caps

# --- silhouette (front view): three rounded rectangles united ---
HEAD = (86.0, 84.0, 16.0, 0.0, 126.0)    # w, h, corner r, cx, cy  (y 84..168)
NECK = (58.0, 44.0, 12.0, 0.0, 78.0)     # (y 56..100)
HANDLE = (36.0, 74.0, 12.0, 0.0, 39.0)   # (y 2..76)

COVER_SCREWS = [(-24.0, 162.2), (24.0, 162.2),
                (-37.2, 112.0), (37.2, 112.0),
                (-12.2, 12.0), (12.2, 12.0)]

# --- control layouts -------------------------------------------------------
# nav  : 5-way tactile switch   (name, x, y, cap_kind)
# tact : 6x6x5 tactile button   (name, x, y)
# long : 6x6x9.5 long-stem tact for 2-stage trigger (name, x, y)
# toggle: 3-position MTS-103    (name, x, y)
LHG_LAYOUT = dict(
    hand="L",
    nav=[
        ("IAT_OFS", -29.0, 146.5, "rocker"),
        ("FOV", 0.0, 153.0, "hat"),
        ("FCR_MODE", -29.0, 129.0, "hat"),
        ("CURSOR", 0.0, 127.0, "hat17"),
        ("WAS", 29.0, 129.0, "hat"),
        ("STORE_UPDT", 27.0, 101.0, "rocker"),
        ("FCR_SCAN", -14.0, 86.0, "rocker"),
    ],
    tact=[
        ("VIDEO_REC", -26.0, 103.0),
        ("CUR_DISP_SEL", 0.0, 106.0),
        ("LMC", 14.0, 86.0),
        ("CUED", -14.0, 68.0),
        ("CAGE", 14.0, 68.0),
    ],
    long=[("WEAPON_TRIG1", 0.0, 38.0), ("WEAPON_TRIG2", 0.0, 27.0)],
    toggle=[("SENSOR_SELECT", 29.0, 152.0)],
    thumb=None,
    trigger=dict(screws=[(-8.5, 22.0), (8.5, 22.0)]),
)

RHG_LAYOUT = dict(
    hand="R",
    nav=[
        ("SCAN_SIZE", -28.0, 146.5, "hat"),
        ("SIGHT_SELECT", -29.0, 129.0, "hat"),
        ("MTT_PROMOTE", -14.0, 86.0, "rocker"),
    ],
    tact=[
        ("C_SCOPE", 0.0, 153.0),
        ("FLIR_POLARITY", 28.0, 129.0),
        ("SIGHT_SLAVE", 0.0, 99.0),
        ("DISPLAY_ZOOM", 28.0, 102.0),
        ("CURSOR_ENTER", 14.0, 86.0),
        ("HDD_HOD", -15.0, 68.0),
        ("MISSILE_ADV", 15.0, 68.0),
    ],
    long=[("LRFD_TRIG1", 0.0, 38.0), ("LRFD_TRIG2", 0.0, 27.0)],
    toggle=[("LT_SWITCH", 28.0, 152.0), ("IAT_POLARITY", -28.0, 105.0)],
    thumb=(0.0, 126.0),
    trigger=dict(screws=[(-8.5, 22.0), (8.5, 22.0)]),
)

TRIGGER_PIVOT = (48.5, -8.6)   # (y, z) hinge axis (along X)
MODULE_T = 3.0                  # trigger module plate thickness
SPRING_SEAT = (0.0, 32.5)       # spring peg on module plate (x, y)
BUMP1_GAP = 0.375               # rest gap, 1st detent switch (y=38)
BUMP2_GAP = 1.60                # rest gap, 2nd detent switch (y=27)
STOP_Z = -8.3                   # front face of hard-stop block (limits full travel)


# ============================================================================
# basic primitives
# ============================================================================
def rrect(w, h, r, cx, cy, z0, z1):
    """Rounded rectangle prism from z0 to z1 (vertical edges filleted)."""
    if z1 < z0:
        z0, z1 = z1, z0
    s = (cq.Workplane("XY").workplane(offset=z0).center(cx, cy)
         .rect(w, h).extrude(z1 - z0))
    rr = min(r, w / 2 - 0.05, h / 2 - 0.05)
    if rr > 0.05:
        s = s.edges("|Z").fillet(rr)
    return s


def box(w, h, cx, cy, z0, z1):
    if z1 < z0:
        z0, z1 = z1, z0
    return (cq.Workplane("XY").workplane(offset=z0).center(cx, cy)
            .rect(w, h).extrude(z1 - z0))


def cyl(r, x, y, z0, z1, n=32):
    if z1 < z0:
        z0, z1 = z1, z0
    return (cq.Workplane("XY").workplane(offset=z0).center(x, y)
            .circle(r).extrude(z1 - z0))


def cyl_x(r, y, z, x0, x1):
    """Cylinder whose axis is along X (for hinge bores / pins)."""
    if x1 < x0:
        x0, x1 = x1, x0
    return (cq.Workplane("YZ").center(y, z).circle(r)
            .extrude(x1 - x0).translate((x0, 0, 0)))


def union_all(base, parts):
    for p in parts:
        base = base.union(p)
    return base


def cut_all(base, parts):
    for p in parts:
        base = base.cut(p)
    return base


def silhouette(inset=0.0, z0=0.0, z1=DEPTH):
    shapes = []
    for (w, h, r, cx, cy) in (HEAD, NECK, HANDLE):
        ww, hh = w - 2 * inset, h - 2 * inset
        if ww <= 0 or hh <= 0:
            continue
        shapes.append(rrect(ww, hh, max(r - inset, 0.8), cx, cy, z0, z1))
    s = shapes[0]
    for sh in shapes[1:]:
        s = s.union(sh)
    return s


# ============================================================================
# body shell
# ============================================================================
def switch_boss(x, y, kind):
    """Sleeve behind the front wall holding a TM-2028 5-way or 6x6 tact switch."""
    if kind == "nav":
        body, boss, hole = NAV_BODY, NAV_BOSS, NAV_HOLE
        pocket_d, boss_h = NAV_POCKET, NAV_BOSS_H
    else:
        body, boss, hole = TACT_BODY, TACT_BOSS, TACT_HOLE
        pocket_d, boss_h = TACT_POCKET, TACT_BOSS_H
    sleeve = box(boss, boss, x, y, WALL, WALL + boss_h)
    # pocket stops 1.4 mm short of the sleeve back so the switch cannot fall through
    pocket = box(body, body, x, y, WALL - 0.05, WALL + pocket_d)
    return sleeve.cut(pocket), cyl(hole / 2, x, y, -1.0, WALL + 0.2)


def build_body(layout):
    body = silhouette(0.0, 0.0, DEPTH).cut(silhouette(WALL, WALL, DEPTH + 1.0))

    adds, cuts = [], []
    for name, x, y, kind in layout["nav"]:
        b, h = switch_boss(x, y, "nav")
        adds.append(b)
        cuts.append(h)
    for name, x, y in list(layout["tact"]) + list(layout["long"]):
        b, h = switch_boss(x, y, "tact")
        adds.append(b)
        cuts.append(h)
    for name, x, y in layout["toggle"]:
        cuts.append(cyl(TOGGLE_HOLE / 2, x, y, -1.0, WALL + 0.2))

    # trigger module mounting bosses (screw from outside through module plate)
    for (x, y) in layout["trigger"]["screws"]:
        cuts.append(cyl(1.7, x, y, -1.0, WALL + 0.2))
        adds.append(cyl(4.0, x, y, WALL, WALL + 8.0)
                    .cut(cyl(1.35, x, y, WALL, WALL + 8.3)))

    # thumbstick bezel
    if layout["thumb"]:
        cx, cy = layout["thumb"]
        cuts.append(cyl(THUMB_HOLE / 2, cx, cy, -1.0, WALL + 0.2))
        for dx, dy in ((0.0, THUMB_SCREW_DY), (0.0, -THUMB_SCREW_DY)):
            x, y = cx + dx, cy + dy
            cuts.append(cyl(1.7, x, y, -1.0, WALL + 0.2))
            adds.append(cyl(4.0, x, y, WALL, WALL + 8.0)
                        .cut(cyl(1.35, x, y, WALL, WALL + 8.3)))

    # back cover screw pillars: full height from front wall to back rim (printable,
    # no floating overhang), r=4.4, pilot dia 2.7 x 9 deep from the back
    for (x, y) in COVER_SCREWS:
        adds.append(cyl(4.4, x, y, WALL, DEPTH))
        cuts.append(cyl(1.35, x, y, DEPTH - 9.0, DEPTH + 1.0))

    body = union_all(body, adds)
    body = cut_all(body, cuts)
    return body.clean()


def build_cover(hand):
    cov = silhouette(0.0, DEPTH, DEPTH + COVER_T)
    cuts = []
    for (x, y) in COVER_SCREWS:
        cuts.append(cyl(1.7, x, y, DEPTH - 0.5, DEPTH + COVER_T + 1))
        cuts.append(cyl(3.1, x, y, DEPTH + COVER_T - 1.7, DEPTH + COVER_T + 1))
    # cable exit notch at bottom
    if hand == "L":
        cuts.append(box(12.0, 10.0, 0.0, 4.0, DEPTH - 0.5, DEPTH + COVER_T + 1))
    else:
        cuts.append(box(8.0, 8.0, 0.0, 3.0, DEPTH - 0.5, DEPTH + COVER_T + 1))
    return cut_all(cov, cuts).clean()


# ============================================================================
# trigger module (bolted onto front face) + trigger lever
# ============================================================================
def build_trigger_module():
    z0, z1 = -MODULE_T, 0.0
    plate = rrect(26.0, 44.0, 5.0, 0.0, 36.0, z0, z1)   # y 14..58, wider for M3 wall

    adds, cuts = [], []
    # hinge ears
    for sx in (-1.0, 1.0):
        adds.append(box(3.3, 11.0, sx * 8.35, 48.5, -12.0, z0))
    # stop block (limits full travel)
    adds.append(box(10.0, 4.0, 0.0, 16.0, STOP_Z, z0))

    # screw clearance + counterbores for M3 x 12 (at +-8.5, 22)
    for (x, y) in ((-8.5, 22.0), (8.5, 22.0)):
        cuts.append(cyl(1.7, x, y, -10.0, 1.0))
        cuts.append(cyl(3.1, x, y, -10.0, z0 + 1.5))
    # clearance holes for the two long-stem trigger switches: dia 8.5 so the
    # 6 mm wide trigger bumps can enter and press the stems without hitting the plate
    for y in (38.0, 27.0):
        cuts.append(cyl(4.25, 0.0, y, -10.0, 1.0))

    mod = union_all(plate, adds)
    mod = cut_all(mod, cuts)
    # hinge bore through both ears
    mod = mod.cut(cyl_x(1.65, TRIGGER_PIVOT[0], TRIGGER_PIVOT[1], -12.0, 12.0))
    return mod.clean()


def build_trigger():
    px, pz = 0.0, 0.0
    py, pzf = TRIGGER_PIVOT   # py=48.5, pzf=-8.6

    # barrel around pivot
    barrel = cyl_x(4.2, py, pzf, -5.0, 5.0).cut(cyl_x(1.65, py, pzf, -6.0, 6.0))

    # blade profile in (Y, Z) plane
    pts = [
        (44.8, -6.2), (45.2, -9.8), (44.2, -11.0), (38.0, -11.8),
        (30.0, -12.6), (20.0, -13.0), (18.0, -12.9), (18.0, -11.2),
        (27.0, -9.8), (36.0, -8.7), (43.0, -6.9),
    ]
    blade = (cq.Workplane("YZ").moveTo(pts[0][0], pts[0][1])
             .polyline([(p[0], p[1]) for p in pts[1:]]).close()
             .extrude(11.0).translate((-5.5, 0, 0)))

    adds = []
    # bump 1 -> 1st trigger switch (y=38)
    tip_z = -STEM_PROTRUDE
    adds.append(box(6.0, 3.0, 0.0, 38.0, -8.4, tip_z - BUMP1_GAP))
    # bump 2 -> 2nd trigger switch (y=27)
    adds.append(box(6.0, 3.0, 0.0, 27.0, -9.9, tip_z - BUMP2_GAP))
    # spring guide tube on trigger back: short sleeve, keeps a 7-8 mm spring under
    # the blade without colliding with anything on the plate side
    tube = cyl(2.9, SPRING_SEAT[0], SPRING_SEAT[1], -9.7, -7.9)
    tube = tube.cut(cyl(2.05, SPRING_SEAT[0], SPRING_SEAT[1], -9.8, -7.8))
    adds.append(tube)

    trig = union_all(barrel, [blade] + adds)
    trig = cut_all(trig, [cyl_x(1.65, py, pzf, -6.5, 6.5)])
    return trig.clean(), barrel


# ============================================================================
# thumbstick bezel / clamp (RHG)
# ============================================================================
def build_thumb_bezel(center):
    cx, cy = center
    plate = cyl(19.25, cx, cy, -MODULE_T, 0.0)
    cuts = [cyl(THUMB_HOLE / 2, cx, cy, -10.0, 1.0)]
    adds = []
    for dy in (THUMB_SCREW_DY, -THUMB_SCREW_DY):
        x, y = cx, cy + dy
        cuts.append(cyl(1.7, x, y, -10.0, 1.0))
        cuts.append(cyl(3.1, x, y, -10.0, -MODULE_T + 1.5))
    # NB: thumbstick module is hot-glued to the bezel / body opening (no clamp posts,
    # they would collide with the solid front wall). A generic clamp ring is still
    # exported in case you prefer to sandwich the module behind the bezel.
    b = plate
    b = cut_all(b, cuts)
    b = b.faces(">Z").edges().chamfer(0.8) if False else b
    return b.clean()


def build_thumb_clamp(center):
    cx, cy = center
    ring = cyl(14.5, cx, cy, 0.0, 2.5).cut(cyl(7.5, cx, cy, -1.0, 3.5))
    cuts = []
    for dx in (12.5, -12.5):
        cuts.append(cyl(1.1, cx + dx, cy, -1.0, 3.5))
    ring = cut_all(ring, cuts)
    return ring.clean()


# ============================================================================
# caps (pushed onto switch stems)
# ============================================================================
CAP_PROFILES = {
    # kind: (outer diameter or (w,h), height, top style)
    # nav kinds carry a raised nose that enters the phi8.2 wall hole so the hat
    # sits NAV_CAP_LIFT above the panel and can tilt +/-15 deg without binding.
    "button": dict(d=11.4, h=5.8, top="dish", nose=False),
    "hat15": dict(d=15.5, h=6.6, top="dish", nose=True),
    "hat17": dict(d=17.0, h=6.6, top="dish", nose=True),
    "rocker": dict(w=11.0, h=19.0, r=4.5, height=6.4, top="flat", nose=True),
    "toggle": dict(d=8.4, h=7.0, top="flat", bore=1.55, skirt=False, nose=False),
}
NAV_CAP_KINDS = {k for k, p in CAP_PROFILES.items() if p.get("nose")}


def _cap_installed(kind):
    """Cap in installed orientation: base plane at z=0, body toward -z, skirt toward +z."""
    p = CAP_PROFILES[kind]
    bore_r = p.get("bore", BORE_R)
    skirt = p.get("skirt", True)
    H = p["height"] if "height" in p else p["h"]
    if "d" in p:
        body = cyl(p["d"] / 2, 0, 0, -H, 0.0)
    else:
        body = rrect(p["w"], p["h"], p["r"], 0, 0, -H, 0.0)

    if kind in ("hat15", "hat17"):
        # thumb dish: conical frustum cut (avoids the degenerate sphere pole in STL)
        dash = (cq.Workplane("XY").workplane(offset=-H + DISH_D).circle(1.6)
                .workplane(offset=-H - 0.4).circle(p["d"] / 2 + 2.0).loft())
        body = body.cut(dash)
        for i in range(8):
            ang = i * 45.0 + 22.5
            g = cyl(0.8, p["d"] / 2 + 0.2, 0, -H + 0.5, -3.2)
            body = body.cut(g.rotate((0, 0, 0), (0, 0, 1), ang))
        try:
            body = body.faces(">Z").edges().chamfer(0.6)   # base rim
        except Exception:
            pass
    elif kind == "button":
        dish = (cq.Workplane("XY").workplane(offset=-H + DISH_D).circle(1.6)
                .workplane(offset=-H - 0.4).circle(p["d"] / 2 + 2.0).loft())
        body = body.cut(dish)
        try:
            body = body.faces(">Z").edges().chamfer(0.7)
        except Exception:
            pass
    elif kind == "rocker":
        try:
            body = body.faces(">Z").edges().chamfer(0.8)
        except Exception:
            pass
        for yy in (-5.5, 0.0, 5.5):
            for sx in (-1, 1):
                body = body.cut(box(1.6, 1.2, sx * 5.55, yy, -H + 1.2, -1.8))

    if p.get("nose"):
        # raised nose enters the front-wall hole; blind bore ceiling sits at
        # NAV_CEILING_Z (local) so the stem has CAP_PRETRAVEL before actuation
        body = body.union(cyl(NAV_NOSE_R, 0, 0, -0.1, NAV_NOSE_L))
        body = body.cut(cyl(bore_r, 0, 0, NAV_CEILING_Z, NAV_NOSE_L + 0.2))
    else:
        # bore only (no thin skirt ring: a ring between a 3.5 mm stem and a 4.8 mm
        # hole leaves <0.5 mm wall - useless to print. The cap is centred by the
        # stem itself and stops cleanly when its base touches the panel after
        # CAP_PRETRAVEL.)
        bore_top = -SOCKET_D
        body = body.cut(cyl(bore_r, 0, 0, bore_top, 0.1))
    return body.clean()


def cap_print_ready(shape_installed, kind):
    """Orient for FDM: flat disc bottom on the bed, bore opening upward."""
    if kind in NAV_CAP_KINDS:
        H = CAP_PROFILES[kind].get("height", CAP_PROFILES[kind].get("h"))
        return shape_installed.translate((0, 0, H))
    return shape_installed.rotate((0, 0, 0), (1, 0, 0), 180.0)


def build_cap_button(print_ready=False):
    s = _cap_installed("button")
    return cap_print_ready(s, "button") if print_ready else s


def build_cap_hat(d=15.5, print_ready=False):
    kind = "hat17" if abs(d - 17.0) < 0.1 else "hat15"
    s = _cap_installed(kind)
    return cap_print_ready(s, kind) if print_ready else s


def build_cap_rocker(print_ready=False):
    s = _cap_installed("rocker")
    return cap_print_ready(s, "rocker") if print_ready else s


def build_cap_toggle(print_ready=False):
    s = _cap_installed("toggle")
    return cap_print_ready(s, "toggle") if print_ready else s


def build_installed_cap(kind):
    return _cap_installed(kind)


# ============================================================================
# test coupon (validate switch fits before printing full grips)
# ============================================================================
def build_test_coupon():
    # front wall only (same WALL as the real body); sleeves butt-join at z=WALL
    base = rrect(72.0, 40.0, 5.0, 0.0, 0.0, 0.0, WALL)
    adds, cuts = [], []
    # 5-way nav pocket + hole
    b, h = switch_boss(-22.0, 6.0, "nav")
    adds.append(b); cuts.append(h)
    # tact pocket + hole
    b, h = switch_boss(0.0, 6.0, "tact")
    adds.append(b); cuts.append(h)
    # long-stem tact pocket + hole
    b, h = switch_boss(22.0, 6.0, "tact")
    adds.append(b); cuts.append(h)
    # toggle hole
    cuts.append(cyl(TOGGLE_HOLE / 2, 0.0, -10.0, -1.0, WALL + 0.2))
    # label pocket
    cuts.append(box(40.0, 3.0, 0.0, -17.5, WALL - 0.5, WALL + 1.0))
    # M3 screw boss test tower (pilot dia 2.7 x 12 deep; M3x10 bottoms inside the pilot)
    adds.append(cyl(4.4, 30.0, -11.0, WALL, 25.0).cut(cyl(1.35, 30.0, -11.0, 13.0, 26.0)))
    s = union_all(base, adds)
    s = cut_all(s, cuts)
    return s.clean()


# ============================================================================
# export
# ============================================================================
def export_stl(shape, name, tol=0.15, ang=0.25):
    path = os.path.join(STL_DIR, name + ".stl")
    exporters.export(shape, path, tolerance=tol, angularTolerance=ang)
    return path


def export_step(shape, name):
    path = os.path.join(STEP_DIR, name + ".step")
    exporters.export(shape, path)
    return path


def main():
    manifest = {"parts": [], "notes": "all dims in mm"}

    def add(shape, name, stl=True, step=False):
        if stl:
            export_stl(shape, name)
        if step:
            export_step(shape, name)
        try:
            bb = shape.val().BoundingBox()
            size = [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)]
        except Exception:
            size = None
        manifest["parts"].append({"name": name, "bbox_mm": size})
        print("exported", name, size)

    # bodies + covers
    for layout, hand in ((LHG_LAYOUT, "L"), (RHG_LAYOUT, "R")):
        body = build_body(layout)
        add(body, f"TEDAC_{'LHG' if hand == 'L' else 'RHG'}_body", step=True)
        cover = build_cover(hand)
        add(cover, f"TEDAC_{'LHG' if hand == 'L' else 'RHG'}_cover", step=True)

    # trigger module + trigger (identical for both grips)
    mod = build_trigger_module()
    add(mod, "trigger_module", step=True)
    trig, _ = build_trigger()
    add(trig, "trigger_lever", step=True)

    # thumbstick bezel / clamp
    thumb_c = RHG_LAYOUT["thumb"]
    add(build_thumb_bezel(thumb_c), "RHG_thumb_bezel", step=True)

    # caps
    add(build_cap_button(True), "cap_button_d11", step=True)
    add(build_cap_hat(15.5, True), "cap_hat_d15")
    add(build_cap_hat(17.0, True), "cap_hat_d17", step=True)
    add(build_cap_rocker(True), "cap_rocker_11x19", step=True)
    add(build_cap_toggle(True), "cap_toggle_knob")

    # test coupon
    add(build_test_coupon(), "test_coupon", step=True)

    with open(os.path.join(ROOT, "parts_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("done")


if __name__ == "__main__":
    main()
