"""Assembly checks for RHG Phone Dock v0.1.  Run: python cad/check_dock.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HW = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HW, "phone_stick", "cad"))
sys.path.insert(0, os.path.join(HW, "tEDAC_grips", "cad"))
import cadquery as cq
import rgh_phone_dock as D
import phone_stick as PS
import tEDAC_grips as T

PASS, FAIL = [], []


def ok(name, cond, detail=""):
    (PASS if cond else FAIL).append(f"{name} {detail}".strip())


def ivol(a, b):
    try:
        return a.val().intersect(b.val()).Volume()
    except Exception:
        return -1.0


def jaw_top(xi):
    return (PS.build_jaw(+1, xi).rotate((0, 0, 0), (0, 0, 1), -90)
            .rotate((0, 0, 0), (1, 0, 0), 180).translate((-52.0, D.CENTER_Y, D.Z1)))


def jaw_bot(xi):
    return (PS.build_jaw(+1, xi).rotate((0, 0, 0), (0, 0, 1), 90)
            .rotate((0, 0, 0), (1, 0, 0), 180).translate((52.0, D.CENTER_Y, D.Z1)))


def main():
    dock = D.build_dock()
    jt, jb = jaw_top(PS.JAW_NOM), jaw_bot(PS.JAW_NOM)

    # dock geometry
    bb = dock.val().BoundingBox()
    ok("dock fits 220x220 bed", bb.xlen <= 220 and bb.ylen <= 220, f"{bb.xlen:.0f}x{bb.ylen:.0f}")
    ok("dock is valid single solid", dock.val().isValid() and len(dock.solids().vals()) == 1)
    ok("dock plate z = 32.8..37.8", abs(bb.zmin - D.COVER_BACK_Z) < 0.1 and abs(bb.zmax - (D.COVER_BACK_Z + D.DOCK_T)) < 0.1,
       f"z {bb.zmin:.2f}..{bb.zmax:.2f}")

    # mounting holes align with TEDAC RHG cover screws (subset of COVER_SCREWS) and are clear
    for (x, y) in D.MOUNT_HOLES:
        ok(f"mount hole ({x},{y}) matches a TEDAC cover screw", (x, y) in T.COVER_SCREWS)
        probe = cq.Workplane("XY").workplane(offset=D.Z0).center(x, y).circle(1.4).extrude(D.DOCK_T)
        ok(f"mount hole ({x},{y}) is through", abs(ivol(dock, probe)) < 1e-3)
        cb = cq.Workplane("XY").workplane(offset=D.Z1 - 1.5).center(x, y).circle(2.9).extrude(1.4)
        ok(f"mount counterbore ({x},{y})", abs(ivol(dock, cb)) < 1e-3)
    # RHG cover still has matching holes (so screwing through dock+cover works)
    cov = T.build_cover("R")
    for (x, y) in D.MOUNT_HOLES:
        h = cq.Workplane("XY").workplane(offset=T.DEPTH - 0.2).center(x, y).circle(1.3).extrude(T.COVER_T + 0.4)
        ok(f"RHG cover hole ({x},{y}) aligns", abs(ivol(cov, h)) < 1e-3)

    # jaws over travel: inner faces at CENTER_Y +/- xi, nut centres inside slots
    for xi in (D.JAW_MIN, PS.JAW_NOM, D.JAW_MAX):
        top, bot = jaw_top(xi), jaw_bot(xi)
        bbt, bbb = top.val().BoundingBox(), bot.val().BoundingBox()
        ok(f"xi={xi}: jaws stay within dock plate x-range",
           bbt.xlen <= 2 * D.JAW_HALF_LEN + 1.0 and bbb.xlen <= 2 * D.JAW_HALF_LEN + 1.0,
           f"{bbt.xlen:.1f}/{bbb.xlen:.1f}")
        # probe just outside the inner face (wall material) and just inside (phone cavity empty at z 20..25)
        def box_at(y0, y1):
            return cq.Workplane("XY").workplane(offset=20.0).rect(60.0, y1 - y0).translate((0, 0, 0)).extrude(5.0)
        # build probe with explicit center
        def slab(cy, h):
            return cq.Workplane("XY").workplane(offset=20.0).center(0.0, cy).rect(60.0, h).extrude(5.0)
        ytop = D.CENTER_Y + xi; ybot = D.CENTER_Y - xi
        ok(f"xi={xi}: top jaw wall just outside inner face", ivol(top, slab(ytop + 2.0, 2.0)) > 50, f"V={ivol(top, slab(ytop + 2.0, 2.0)):.0f}")
        ok(f"xi={xi}: top jaw clear just inside inner face", abs(ivol(top, slab(ytop - 2.0, 2.0))) < 1e-2, f"I={ivol(top, slab(ytop - 2.0, 2.0)):.3f}")
        ok(f"xi={xi}: bottom jaw wall just outside inner face", ivol(bot, slab(ybot - 2.0, 2.0)) > 50, f"V={ivol(bot, slab(ybot - 2.0, 2.0)):.0f}")
        ok(f"xi={xi}: bottom jaw clear just inside inner face", abs(ivol(bot, slab(ybot + 2.0, 2.0))) < 1e-2, f"I={ivol(bot, slab(ybot + 2.0, 2.0)):.3f}")
        # nut centre inside slot
        for nm, jaw_x, ny in (("top", D.NUT_X_TOP, D.CENTER_Y + xi + 6.0), ("bot", D.NUT_X_BOT, D.CENTER_Y - xi - 6.0)):
            sx, syc = D.SLOT_TOP if nm == "top" else D.SLOT_BOT
            ok(f"xi={xi}: {nm} nut x={jaw_x} matches slot x={sx}", abs(jaw_x - sx) < 1e-6)
            ok(f"xi={xi}: {nm} nut y={ny:.1f} inside slot [{syc - D.SLOT_LEN/2:.1f},{syc + D.SLOT_LEN/2:.1f}]",
               abs(ny - syc) <= D.SLOT_LEN / 2 - 2.0)
        ok(f"xi={xi}: phone bottom edge clears RHG head top (168.1)", D.CENTER_Y - xi > 170.0, f"phone bottom y={D.CENTER_Y - xi:.1f}")

    # jaw vs dock and vs RHG body/cover (nominal)
    body = T.build_body(T.RHG_LAYOUT)
    ok("top jaw vs dock no interference", abs(ivol(jt, dock)) < 1e-2, f"I={ivol(jt, dock):.3f}")
    ok("bottom jaw vs dock no interference", abs(ivol(jb, dock)) < 1e-2, f"I={ivol(jb, dock):.3f}")
    ok("top jaw vs RHG body no interference", abs(ivol(jt, body)) < 1e-2, f"I={ivol(jt, body):.3f}")
    ok("bottom jaw vs RHG body no interference", abs(ivol(jb, body)) < 1e-2, f"I={ivol(jb, body):.3f}")
    ok("top jaw vs RHG cover no interference", abs(ivol(jt, cov)) < 1e-2, f"I={ivol(jt, cov):.3f}")
    ok("bottom jaw vs RHG cover no interference", abs(ivol(jb, cov)) < 1e-2, f"I={ivol(jb, cov):.3f}")
    ok("dock vs RHG body no interference (behind cover)", abs(ivol(dock, body)) < 1e-2, f"I={ivol(dock, body):.3f}")
    ok("dock vs RHG cover no interference (touching face)", abs(ivol(dock, cov)) < 1e-2, f"I={ivol(dock, cov):.3f}")

    # phone fit: landscape 152.2 x 8.9 (Pixel 6a) at xi for width 71.8 (xi=35.9)
    xi = 35.9
    phone = cq.Workplane("XY").workplane(offset=D.PHONE_FRONT_Z).center(0.0, D.CENTER_Y).rect(152.2, 71.8).extrude(8.9)
    ok("phone clears RHG head top", phone.val().BoundingBox().ymin > 168.2, f"ymin={phone.val().BoundingBox().ymin:.1f}")
    ok("phone inside dock plate width", phone.val().BoundingBox().xlen < 168.0)
    # phone thickness vs foam: back of phone vs foam pad
    for t in (7.0, 8.9, 11.0, 12.0):
        foam_need = (D.Z0 - (D.PHONE_FRONT_Z + t))
        ok(f"phone t={t}: foam compressed thickness 1.5-9.5", 1.5 <= foam_need <= 9.5, f"need {foam_need:.1f} mm (pad 10)")
    # foam strip must stay between the jaw-foot sweeps (feet extend outward only)
    fy0, fy1 = D.FOAM_Y - D.FOAM_H / 2, D.FOAM_Y + D.FOAM_H / 2
    ok("foam strip clear of bottom jaw foot sweep", fy0 >= D.CENTER_Y - D.JAW_MIN + 2.0,
       f"foam ymin {fy0} >= {D.CENTER_Y - D.JAW_MIN + 2.0}")
    ok("foam strip clear of top jaw foot sweep", fy1 <= D.CENTER_Y + D.JAW_MIN - 2.0,
       f"foam ymax {fy1} <= {D.CENTER_Y + D.JAW_MIN - 2.0}")
    ok("jaw foot has no material under the phone back (FOOT_IN == 0)", PS.FOOT_IN == 0.0)
    ok("dock fits 220x220 bed", bb.ylen <= 220.0, f"ylen={bb.ylen:.1f}")
    for xi in (D.JAW_MIN, PS.JAW_NOM, D.JAW_MAX):
        t2, b2 = jaw_top(xi), jaw_bot(xi)
        ok(f"xi={xi}: jaws vs RHG body clear", abs(ivol(t2, body)) < 1e-2 and abs(ivol(b2, body)) < 1e-2,
           f"I={ivol(t2, body):.2f}/{ivol(b2, body):.2f}")
        ok(f"xi={xi}: jaws vs RHG cover clear", abs(ivol(t2, cov)) < 1e-2 and abs(ivol(b2, cov)) < 1e-2,
           f"I={ivol(t2, cov):.2f}/{ivol(b2, cov):.2f}")
    print("=" * 66)
    for x in PASS: print("PASS ", x)
    for x in FAIL: print("FAIL ", x)
    print("=" * 66)
    print(f"PASS {len(PASS)}  FAIL {len(FAIL)}")
    with open(os.path.join(ROOT, "assembly_check.txt"), "w", encoding="utf-8") as f:
        f.write("RHG Phone Dock v0.1 assembly check\n")
        for x in PASS: f.write("PASS  " + x + "\n")
        for x in FAIL: f.write("FAIL  " + x + "\n")
        f.write(f"\nPASS {len(PASS)}  FAIL {len(FAIL)}\n")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
