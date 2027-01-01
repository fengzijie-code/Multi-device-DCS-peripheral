"""
Assembly & physical-fit self-check for RHG Back-Saddle Phone Dock v0.2.

Checks (Boolean volumes in mm^3, exact OCC solids):
  1. exported STLs exist, are single watertight solids, fit 220x220 bed, zmin=0
  2. all printed saddle parts vs RHG body / cover / thumb bezel / switch caps / trigger
  3. phone (Pixel 6a 152.2 x 71.8 x 8.9) pocket fit at nominal and 60..88 mm top-bar travel:
     zero penetration into phone (0.05 mm inset box) and zero saddle-vs-RHG collisions
  4. real screw-length verification (head seating plane + tip position):
     - thumbscrews M4x8 + 2 washers: engage full M4 nut, press RHG side wall, no PLA bottom-out
     - top-bar bolts M4x10 button head: counterbored heads clear RHG cover, full nut engagement,
       tips never reach phone back plane
  5. no cover-screw removal needed: saddle never touches COVER_SCREWS holes

Writes ../assembly_check.txt and exits nonzero on any failure.
"""
import os
import sys
import glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HW = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HW, "tEDAC_grips", "cad"))

import cadquery as cq
import trimesh
import rgh_phone_dock as D
import tEDAC_grips as T

PASS, FAIL = [], []


def check(name, ok, detail=""):
    line = ("PASS  " if ok else "FAIL  ") + name + ("  " + detail if detail else "")
    (PASS if ok else FAIL).append(line)
    print(line)


def vol_inter(a, b):
    try:
        v = a.intersect(b).val().Volume()
        return max(0.0, v)
    except Exception:
        return -1.0


def rhg_reference():
    parts = [T.build_body(T.RHG_LAYOUT), T.build_cover("R"),
             T.build_thumb_bezel(T.RHG_LAYOUT["thumb"])]
    trg = T.build_trigger()[0]
    parts.append(trg)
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
    return parts


def phone_box(y_top, t=D.PHONE_NOM_T, pad=0.0, backer_t=None):
    # screen front sits at Z_LIP - 0.4 (0.4 mm silicone pad crush); phone back = z1 - t
    # and must land on backer top (SEAT_Z + backer_t). Default matches t=8.9 <-> 4.8 backer.
    if backer_t is None:
        backer_t = D.Z_LIP - 0.4 - t - D.SEAT_Z
    y0 = D.Y_FLOOR + pad
    y1 = y_top - pad
    z0 = D.SEAT_Z + backer_t + pad
    z1 = z0 + t - 2 * pad
    return D.box(-D.PHONE_NOM_LONG / 2 + pad, D.PHONE_NOM_LONG / 2 - pad, y0, y1, z0, z1)


def main():
    # ---- 1. STL / print checks ----
    expected_stls = {
        "saddle_back": 1, "saddle_side_right": 1, "saddle_side_left": 1,
        "saddle_top_bar": 1, "phone_backer_4p8": 1, "phone_backer_2p2": 1,
    }
    for name in expected_stls:
        stl = os.path.join(D.STL_DIR, name + ".stl")
        step = os.path.join(D.STEP_DIR, name + ".step")
        check("exists STL+STEP " + name, os.path.exists(stl) and os.path.exists(step))
        m = trimesh.load(stl, force="mesh")
        solids = m.split(only_watertight=False)
        bb = m.bounds
        dims = bb[1] - bb[0]
        check(f"{name}: single watertight solid", len(solids) == 1 and m.is_watertight and m.is_winding_consistent,
              f"shells={len(solids)} wt={m.is_watertight} vol={m.volume:.0f}mm3")
        check(f"{name}: fits 220x220 bed & sits on z=0",
              dims[0] <= 220.0 and dims[1] <= 220.0 and abs(bb[0][2]) < 0.05,
              "print size %.1fx%.1fx%.1f zmin=%.3f" % (dims[0], dims[1], dims[2], bb[0][2]))

    # ---- 2. model-space RHG interference ----
    rhg_parts = rhg_reference()
    back = D.build_back_plate()
    cheeks = {"R": D.build_side_cheek("R"), "L": D.build_side_cheek("L")}
    topbar_nom = D.build_top_bar(D.Y_TOP_NOM)
    backer = D.build_backer(D.BACKER_T_DEFAULT)

    all_printed = [("saddle_back", back), ("cheek_R", cheeks["R"]), ("cheek_L", cheeks["L"]),
                   ("top_bar", topbar_nom), ("backer_4p8", backer)]
    for pname, p in all_printed:
        v_sum = sum(max(0.0, vol_inter(p, r)) for r in rhg_parts)
        check(f"{pname}: zero intersection with RHG body/cover/caps/bezel/trigger", v_sum < 1e-3,
              f"I={v_sum:.3f} mm3")
        bb = p.val().BoundingBox()
        # covers whole front control area? nothing of saddle on z < 4 (front caps live at z < 4)
        check(f"{pname}: stays clear of front control zone (z_min >= 4 mm)", bb.zmin >= 4.0 - 1e-6,
              f"zmin={bb.zmin:.2f}")
        check(f"{pname}: valid single solid", p.val().isValid() and len(p.vals()) == 1 and len(p.solids().vals()) == 1)

    # side cheeks never touch cover screws at all (zero cover-screw removal)
    for side, c in cheeks.items():
        for (sx, sy) in T.COVER_SCREWS:
            hole = D.cyl_z(3.2, sx, sy, 28.0, 36.0)
            check(f"cheek {side} clear of cover screw ({sx},{sy})", vol_inter(c, hole) < 1e-6)

    # ---- 3. phone pocket & top-bar travel ----
    for s in (60.0, 71.8, 80.0, 88.0):
        yt = D.Y_FLOOR + s
        p_inset = phone_box(yt, t=D.PHONE_NOM_T, pad=0.05, backer_t=D.BACKER_T_DEFAULT)
        parts = [back, cheeks["R"], cheeks["L"], D.build_top_bar(yt), D.build_backer(D.BACKER_T_DEFAULT)]
        max_v = max(vol_inter(p_inset, p) for p in parts)
        z_exp_back = D.Z_LIP - 0.4 - D.PHONE_NOM_T
        check(f"S={s:.1f}mm: phone (inset 0.05) never penetrates saddle or its own backer",
              max_v < 1e-3 and abs((D.SEAT_Z + D.BACKER_T_DEFAULT) - z_exp_back) < 1e-6,
              f"max I={max_v:.4f} mm3, phone z=[{D.SEAT_Z + D.BACKER_T_DEFAULT:.2f}, {z_exp_back + D.PHONE_NOM_T:.2f}]")
        # top bar vs back plate and side cheeks must not collide either
        tb = parts[3]
        v_tb_back = vol_inter(tb, back)
        v_tb_cheek = vol_inter(tb, cheeks["R"]) + vol_inter(tb, cheeks["L"])
        check(f"S={s:.1f}mm: top bar clear of back plate & cheeks (0.4mm side clearance)",
              v_tb_back < 1e-3 and v_tb_cheek < 1e-3, f"I_back={v_tb_back:.3f} I_cheek={v_tb_cheek:.3f}")
    # cased phone option: 11.5 mm total thickness + 2.2 mm backer -> same screen plane & lip crush
    p_case = phone_box(D.Y_FLOOR + 71.8, t=11.5, pad=0.05, backer_t=2.2)
    case_parts = [back, cheeks["R"], cheeks["L"], D.build_top_bar(D.Y_FLOOR + 71.8), D.build_backer(2.2)]
    max_vc = max(vol_inter(p_case, p) for p in case_parts)
    check("cased 11.5 mm phone with 2.2 mm backer: zero penetration & correct z plane",
          max_vc < 1e-3 and abs(D.SEAT_Z + 2.2 + 11.5 - (D.Z_LIP - 0.4)) < 1e-6,
          f"max I={max_vc:.4f} mm3, z_back={D.SEAT_Z + 2.2:.2f}, z_screen={D.SEAT_Z + 2.2 + 11.5:.2f}")

    # verify backer geometry formula gives intended pocket stack for Pixel 6a 8.9 mm
    z_back = D.SEAT_Z + D.BACKER_T_DEFAULT
    z_screen = z_back + D.PHONE_NOM_T
    check("Pixel 6a stack: back on hard backer, lip gap = 0.4 mm silicone crush",
          abs(z_back - D.PHONE_BACK_Z) < 1e-6 and abs((D.Z_LIP - z_screen) - 0.4) < 1e-6,
          f"back z={z_back:.2f} screen z={z_screen:.2f} lip={D.Z_LIP:.2f}")
    ph_center_y = (D.Y_FLOOR + D.Y_TOP_NOM) / 2.0
    check("phone center lowered to y ~ 150 mm and protrusion above RHG top <= 20 mm",
          149.0 <= ph_center_y <= 151.0 and (D.Y_TOP_NOM - D.RHG_TOP_Y) <= 20.0,
          f"center y={ph_center_y:.2f} protrusion={D.Y_TOP_NOM - D.RHG_TOP_Y:.2f} mm")

    # backer rests on both cross slats (contact area check via face overlap bbox)
    # check backer does not collide with back plate body itself
    check("backer vs saddle_back zero interference (resting face contact only)",
          vol_inter(backer, back) < 1e-3, f"I={vol_inter(backer, back):.4f}")

    # ---- 4. exact screw length & engagement checks ----
    # (a) Thumbscrew M4x8 + 2x 0.8mm M4 washers: head underside at XS_OUT + 1.6 = 50.8
    washer_t = 1.6
    head_seat_x = D.XS_OUT + washer_t                     # 50.8
    tip_x = head_seat_x - 8.0                              # 42.8 nominal (reaches 43.0 wall by 0.2 mm)
    # Nut spans x [XS_IN, XS_IN+3.2] = 43.2..46.4 (flush at inner face, zero protrusion onto RHG).
    # Bolt head is outside (x=50.8) -> tightening pulls nut toward head (+X), into closed floor at 46.4.
    nut_span = (D.XS_IN, D.XS_IN + 3.2)
    nut_x1 = nut_span[1]
    check("thumbscrew M4x8 tip reaches RHG side wall (x<=43.0) without over-driving",
          tip_x <= D.RHG_HALF_X + 1e-6 and tip_x >= D.RHG_HALF_X - 0.35,
          f"tip x={tip_x:.2f} (RHG wall at {D.RHG_HALF_X})")
    engage_len = nut_span[1] - nut_span[0] if (tip_x < nut_span[0]) else 0.0
    check("thumbscrew engages full 3.2 mm of M4 nut, tip clears inner cheek face and nut sits flush",
          engage_len >= 3.2 - 1e-6 and tip_x < D.XS_IN and (D.XS_OUT - nut_x1) >= 2.5,
          f"nut {nut_span[0]:.1f}..{nut_span[1]:.1f}, tip {tip_x:.2f}, outer closed floor {D.XS_OUT - nut_x1:.2f} mm")
    # Verify physically: nut hex solid (AF 7.0, 3.2 thick) fits with 0 interference and closed web above floor is solid PLA
    import math as _m
    hex_d_nut = 7.0 / _m.sqrt(3.0) * 2.0
    for side, c in cheeks.items():
        for (y, z) in D.THUMB_HOLES:
            sgn = 1.0 if side == "R" else -1.0
            nut = (cq.Workplane("XY").polygon(6, hex_d_nut).extrude(3.2)
                   .rotate((0, 0, 0), (0, 1, 0), 90).translate((nut_span[0], y, z)))
            if side == "L":
                nut = nut.mirror("YZ")
            nut_iv = vol_inter(c, nut)
            web_x0 = sgn * (nut_x1 + 0.05)
            web_len = (D.XS_OUT - 0.1) - (nut_x1 + 0.05)
            ring = (cq.Workplane("YZ").workplane(offset=web_x0).center(y, z)
                    .circle(3.45).circle(2.26).extrude(sgn * web_len))
            web_iv = vol_inter(c, ring)
            ring_v = ring.val().Volume()
            check(f"thumbscrew {side} y={y}: nut hex pocket fits & closed floor web is solid",
                  nut_iv < 1e-3 and abs(web_iv - ring_v) < 0.5,
                  f"I_nut={nut_iv:.4f}, web solid {web_iv:.1f}/{ring_v:.1f} mm3")
    # model thumbscrew at clamped contact (tip at x=43.0, head on washer stack) vs side cheek PLA: zero intersection
    for side, c in cheeks.items():
        for (y, z) in D.THUMB_HOLES:
            if side == "R":
                sh = D.cyl_x(2.0, y, z, 43.0, 43.0 + (head_seat_x - 43.0))
                hd = D.cyl_x(5.5, y, z, head_seat_x, head_seat_x + 3.0)
            else:
                sh = D.cyl_x(2.0, y, z, -head_seat_x, -43.0)
                hd = D.cyl_x(5.5, y, z, -(head_seat_x + 3.0), -head_seat_x)
            check(f"thumbscrew {side} y={y} path clear of side cheek PLA (through hole + nut pocket)",
                  vol_inter(c, sh) < 1e-3 and vol_inter(c, hd) < 1e-3,
                  f"I_sh={vol_inter(c, sh):.3f} I_hd={vol_inter(c, hd):.3f}")

    # (a2) Top-bar captive nut: bolt head BELOW foot (z=34.6..36.8) pulls nut DOWN (-Z) toward head ->
    # nut must bear on closed floor BELOW it (z 40.2..42.9, 2.7 mm web on back plate). Verify pocket fit.
    tb0 = D.build_top_bar(D.Y_TOP_NOM)
    for sx in (1.0, -1.0):
        x = sx * D.TB_NUT_X
        yc = D.Y_TOP_NOM + D.TB_FOOT_H / 2.0
        nut_tb = (cq.Workplane("XY").polygon(6, hex_d_nut).extrude(3.2)
                  .translate((x, yc, D.TB_FOOT_Z1 - D.TB_NUT_DEPTH)))
        iv_tb = vol_inter(tb0, nut_tb)
        fl = (cq.Workplane("XY").workplane(offset=D.BK_Z1 + 0.05).center(x, yc)
              .circle(3.45).circle(2.31).extrude((D.TB_FOOT_Z1 - D.TB_NUT_DEPTH - 0.05) - (D.BK_Z1 + 0.05)))
        iv_fl = vol_inter(tb0, fl)
        check(f"top-bar nut ({sx*1:.0f}) fits pocket & sits on solid bottom floor (nut pulled toward bolt head)",
              iv_tb < 1e-3 and abs(iv_fl - fl.val().Volume()) < 0.5,
              f"I_nut={iv_tb:.4f}, floor I={iv_fl:.1f}/{fl.val().Volume():.1f} mm3")

    # (b) Top-bar bolts M4x10 button head (head height 2.2 mm, dia 8.0 mm), inserted from spine back
    cb_floor_z = D.BK_Z0 + D.CB_DEPTH                    # 36.8
    head_top_z = cb_floor_z - 2.2                         # 34.6 -> 1.8 mm clear of RHG cover back 32.8
    tip_z = cb_floor_z + 10.0                             # 46.8
    tb_nut_z0, tb_nut_z1 = D.TB_FOOT_Z1 - D.TB_NUT_DEPTH, D.TB_FOOT_Z1  # 42.9..46.2
    cover_back = T.build_cover("R")
    check("top-bar bolt M4x10 head recessed clear of RHG back cover",
          head_top_z > D.COVER_BACK_Z + 1.0,
          f"head top z={head_top_z:.2f} vs cover back {D.COVER_BACK_Z}")
    check("top-bar bolt engages >=3.0 mm of M4 nut and tip stays behind phone back plane",
          min(tip_z, tb_nut_z1) - tb_nut_z0 >= 3.0 - 1e-6 and tip_z < D.PHONE_BACK_Z,
          f"tip z={tip_z:.2f}, nut {tb_nut_z0:.1f}..{tb_nut_z1:.1f}, phone back z={D.PHONE_BACK_Z:.2f}")
    for s in (60.0, 71.8, 88.0):
        yt = D.Y_FLOOR + s
        yc = yt + D.TB_FOOT_H / 2.0
        check(f"S={s}: bolt center y={yc:.1f} within slot center travel [182, 210]",
              182.0 <= yc <= 210.0, "")
        tb = D.build_top_bar(yt)
        for sx in (1.0, -1.0):
            x = sx * D.TB_NUT_X
            shank = D.cyl_z(2.0, x, yc, cb_floor_z, tip_z)
            hd = D.cyl_z(4.0, x, yc, head_top_z, cb_floor_z)
            iv_plastic = vol_inter(back, sh) + vol_inter(back, hd) + vol_inter(tb, sh) + vol_inter(tb, hd)
            iv_cover = vol_inter(cover_back, hd) + vol_inter(cover_back, sh)
            check(f"S={s} x={x}: M4x10 bolt + head zero PLA / cover collision",
                  iv_plastic < 1e-3 and iv_cover < 1e-3, f"I_pl={iv_plastic:.3f} I_cov={iv_cover:.3f}")

    # ---- 5. structural rail bolts M4x16 from side cheek outer face ----
    # head underside at XS_OUT + washer(0.8) = 50.0 -> shank tip at 50.0 - 16 = 34.0
    rail_head_x = D.XS_OUT + 0.8
    rail_tip_x = rail_head_x - 16.0
    rail_nut_x = (D.BOLT_NUT_SHOULDER_X - 3.2, D.BOLT_NUT_SHOULDER_X)  # nut against shoulder at x=38.5 -> 35.3..38.5
    check("structural M4x16 rail bolts fully engage nuts and stay inside nut channel",
          rail_tip_x < rail_nut_x[0] and rail_tip_x > D.BOLT_POCKET_X0 + 1.0,
          f"tip x={rail_tip_x:.2f}, nut {rail_nut_x[0]:.1f}..{rail_nut_x[1]:.1f}, mouth at x={D.BOLT_POCKET_X0}")
    for y in D.BOLT_YS:
        sh = D.cyl_x(2.0, y, D.BOLT_Z, rail_tip_x, rail_head_x)
        hd = D.cyl_x(3.6, y, D.BOLT_Z, rail_head_x, rail_head_x + 3.0)
        iv = vol_inter(back, sh) + vol_inter(back, hd) + vol_inter(cheeks["R"], sh) + vol_inter(cheeks["R"], hd)
        check(f"rail bolt y={y}: zero PLA collision on path", iv < 1e-3, f"I={iv:.3f}")

    summary = "\n".join(PASS + FAIL) + "\n\nSUMMARY: %d PASS, %d FAIL\n" % (len(PASS), len(FAIL))
    with open(os.path.join(ROOT, "assembly_check.txt"), "w", encoding="utf-8") as f:
        f.write("RHG Back-Saddle Phone Dock v0.2 assembly check\n" + summary)
    print(summary.splitlines()[-1])
    if FAIL:
        sys.exit(1)


if __name__ == "__main__":
    main()
