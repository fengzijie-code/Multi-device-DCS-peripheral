"""Assembly sanity checks for PhoneStick Grip v0.1.  Run: python cad/check_phone_stick.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import cadquery as cq
import phone_stick as P

PASS, FAIL = [], []


def ok(name, cond, detail=""):
    (PASS if cond else FAIL).append(f"{name} {detail}".strip())


def ivol(a, b):
    try:
        return a.val().intersect(b.val()).Volume()
    except Exception:
        return -1.0


def main():
    low = P.build_grip_back_lower()
    up = P.build_grip_back_upper()
    spl = P.build_splice_plate()
    front = P.build_grip_front()
    jr, jl = P.build_jaw(+1, P.JAW_NOM), P.build_jaw(-1, P.JAW_NOM)

    # 1. caps
    travel = P.STEM_PROTRUDE - P.SOCKET_D
    ok("cap: press travel 0.30-0.45", 0.30 <= travel <= 0.45, f"{travel:.2f} mm")
    ok("cap: base covers button hole", P.CAP_D > P.TACT_HOLE, f"cap dia {P.CAP_D} > hole {P.TACT_HOLE}")
    ok("cap: bore fits 3.2-3.6 mm stems", 3.2 <= 2 * P.BORE_R <= 4.0, f"bore dia {2*P.BORE_R:.1f}")
    ok("cap: top wall >= 2.0", P.CAP_H - P.SOCKET_D >= 2.0, f"{P.CAP_H - P.SOCKET_D:.2f}")
    ok("cap: floor over bore after dish >= 1.5", P.CAP_H - P.SOCKET_D - P.DISH_D >= 1.5,
       f"{P.CAP_H - P.SOCKET_D - P.DISH_D:.2f}")
    ok("cap: floor above bore (dish deepest point) >= 1.5", P.CAP_H - P.SOCKET_D - P.DISH_D >= 1.5,
       f"{P.CAP_H - P.SOCKET_D - P.DISH_D:.2f}")

    # 2. backplate split: coincidence at y=SPLIT_Y, pins fit, splice plate bridges
    ok("lower vs upper plate no interference", abs(ivol(low, up)) < 1e-2, f"I={ivol(low, up):.3f}")
    for sx in (-1.0, 1.0):
        probe = P.cyl_between(1.6, (sx * P.PIN_X, P.SPLIT_Y - P.PIN_LEN - 0.1, 2.5), (sx * P.PIN_X, P.SPLIT_Y - 0.1, 2.5))
        ok(f"pin hole at x={sx*P.PIN_X:.0f} is empty", abs(ivol(low, probe)) < 1e-3, f"I={ivol(low, probe):.3f}")
    ok("splice plate lies behind plate (z<=0)", spl.val().BoundingBox().zmax <= 1e-6)
    ok("splice plate covers >= 18 mm each side of seam",
       spl.val().BoundingBox().ymin <= P.SPLIT_Y - 18 and spl.val().BoundingBox().ymax >= P.SPLIT_Y + 18)
    ok("jaw foot has no material under the phone back (FOOT_IN == 0)", P.FOOT_IN == 0.0, f"FOOT_IN={P.FOOT_IN}")
    for (x, y) in P.SPLICE_SCREWS:
        part = low if y < P.SPLIT_Y else up
        probe = P.cyl(1.0, x, y, -0.5, 4.0)
        ok(f"splice pilot ({x:.0f},{y:.0f}) empty", abs(ivol(part, probe)) < 1e-3)
        ring = P.cyl(2.8, x, y, 0.2, 4.0)
        ok(f"splice pilot ({x:.0f},{y:.0f}) has material around", ivol(part, ring) > 20, f"V={ivol(part, ring):.0f}")
        hole = P.cyl(1.4, x, y, -P.SPLICE_T - 0.5, 1.0)
        ok(f"splice plate hole ({x:.0f},{y:.0f})", abs(ivol(spl, hole)) < 1e-3)

    # 3. shells
    ok("front shell vs lower no interference", abs(ivol(front, low)) < 1e-2, f"I={ivol(front, low):.3f}")
    ok("front shell vs upper no interference", abs(ivol(front, up)) < 1e-2, f"I={ivol(front, up):.3f}")
    for (x, y) in P.POSTS:
        probe = cq.Workplane("XY").workplane(offset=P.HD - P.WALL - 0.5).center(x, y).circle(1.2).extrude(P.WALL + 1.0)
        ok(f"front screw hole ({x},{y}) clear", abs(ivol(front, probe)) < 1e-3, f"I={ivol(front, probe):.3f}")
        pilot = cq.Workplane("XY").workplane(offset=9.0).center(x, y).circle(1.0).extrude(6.5)
        ok(f"back post pilot ({x},{y}) clear", abs(ivol(low, pilot)) < 1e-3)
        ring = cq.Workplane("XY").workplane(offset=10.0).center(x, y).circle(3.0).extrude(3.0)
        ok(f"back post material ({x},{y})", ivol(low, ring) > 30, f"V={ivol(low, ring):.0f}")

    # 4. jaws over travel
    for xi in (P.JAW_MIN, P.JAW_NOM, P.JAW_MAX):
        ok(f"jaw xi={xi}: nut x inside slot", P.SLOT_X0 <= xi + P.NUT_OFF_X <= P.SLOT_X1,
           f"nut +-{xi + P.NUT_OFF_X:.1f} in [{P.SLOT_X0},{P.SLOT_X1}]")
        ok(f"jaw xi={xi}: foot stays on plate", xi + P.FOOT_OUT <= P.PLATE_W / 2 + 1e-6,
           f"outer {xi + P.FOOT_OUT:.1f} <= {P.PLATE_W/2:.0f}")
        ok(f"jaw xi={xi}: foot clear of foam pad", xi - P.FOOT_IN >= P.FOAM_W / 2,
           f"foot inner {xi - P.FOOT_IN:.1f} >= foam {P.FOAM_W/2:.0f}")
    ok("clamp width range 60..88 mm", (2 * P.JAW_MIN, 2 * P.JAW_MAX) == (60.0, 88.0))
    ok("plate slots inside plate", P.SLOT_X1 <= P.PLATE_W / 2)
    for name, j in (("R", jr), ("L", jl)):
        ok(f"jaw {name} vs lower no interference", abs(ivol(j, low)) < 1e-2, f"I={ivol(j, low):.3f}")
        ok(f"jaw {name} vs upper no interference", abs(ivol(j, up)) < 1e-2, f"I={ivol(j, up):.3f}")
        ok(f"jaw {name} vs front shell no interference", abs(ivol(j, front)) < 1e-2, f"I={ivol(j, front):.3f}")

    # 5. phone thickness vs foam
    for t in (7.0, 8.9, 11.0, 12.0):
        need = (P.PHONE_FRONT_Z - P.PLATE_T) - t
        ok(f"phone t={t}: foam compressed thickness reasonable", 1.5 <= need <= 9.0,
           f"needed {need:.1f} mm (pad {P.FOAM_T})")

    # 6. buttons
    for name, x, y in P.BUTTONS:
        ok(f"button {name} inside handle front", abs(x) + 5.7 <= P.HW / 2, f"x={x}")
        ok(f"button {name} inside shell height", P.HY0 + 15 <= y <= P.HY1 - 8, f"y={y}")

    # 7. base bosses / puck
    for (x, z) in P.BASE_BOSS_XY_BACK:
        probe = P.cyl_between(1.0, (x, P.HY0 - 0.5, z), (x, P.HY0 + 9.0, z))
        ok(f"base boss back ({x},{z}) pilot empty", abs(ivol(low, probe)) < 1e-3)
        ring = P.cyl_between(2.8, (x, P.HY0 + 1.0, z), (x, P.HY0 + 6.0, z))
        ok(f"base boss back ({x},{z}) material", ivol(low, ring) > 20, f"V={ivol(low, ring):.0f}")
    for (x, z) in P.BASE_BOSS_XY_FRONT:
        probe = P.cyl_between(1.0, (x, P.HY0 - 0.5, z), (x, P.HY0 + 9.0, z))
        ok(f"base boss front ({x},{z}) pilot empty", abs(ivol(front, probe)) < 1e-3)
    puck = P.build_base_puck()
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            hole = cq.Workplane("XY").workplane(offset=-0.5).center(sx * 13.0, sy * 8.0).circle(1.6).extrude(9.0)
            ok(f"base puck M4 hole ({sx*13:.0f},{sy*8:.0f})", abs(ivol(puck, hole)) < 1e-3)

    # 8. valid single solids + bed footprint
    for nm, s in (("lower", low), ("upper", up), ("splice", spl), ("front", front), ("jawR", jr),
                  ("jawL", jl), ("puck", puck), ("cap", P.cap_installed())):
        ok(f"{nm} is valid single solid", s.val().isValid() and len(s.solids().vals()) == 1)
    for nm, s in (("lower", low), ("upper", up), ("splice", spl), ("front", front), ("puck", puck),
                  ("jawR_print", P.jaw_print_ready(jr)), ("jawL_print", P.jaw_print_ready(jl)),
                  ("cap_print", P.cap_print_ready())):
        bb = s.val().BoundingBox()
        ok(f"{nm} fits 220x220 bed footprint", bb.xlen <= 220.0 and bb.ylen <= 220.0,
           f"{bb.xlen:.0f} x {bb.ylen:.0f}")

    print("=" * 66)
    for x in PASS: print("PASS ", x)
    for x in FAIL: print("FAIL ", x)
    print("=" * 66)
    print(f"PASS {len(PASS)}  FAIL {len(FAIL)}")
    with open(os.path.join(ROOT, "assembly_check.txt"), "w", encoding="utf-8") as f:
        f.write("PhoneStick Grip v0.1 assembly check\n")
        for x in PASS: f.write("PASS  " + x + "\n")
        for x in FAIL: f.write("FAIL  " + x + "\n")
        f.write(f"\nPASS {len(PASS)}  FAIL {len(FAIL)}\n")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
