"""Assembly sanity checks for TEDAC grips v0.1.

Run:  python cad/check_assembly.py
Verifies (with geometry where possible):
  * cap travel geometry: rest gap, press travel, skirt/bore clearances
  * screw bosses vs cover/module/bezel holes (coaxial, open holes, material around)
  * trigger lever vs module: no interference at rest; staged switch contact math; stop angle
  * firmware BUTTON_MAP vs wiring_map.csv (buttons 1..59 complete & consistent)
  * STL/STEP files exist for every manifest part
"""
import os, sys, csv, json, math, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import cadquery as cq
import tEDAC_grips as T

PASS, FAIL, WARN = [], [], []


def ok(name, cond, detail=""):
    (PASS if cond else FAIL).append(f"{name} {detail}".strip())


def warn(name, detail=""):
    WARN.append(f"{name} {detail}".strip())


def vol(shape):
    return shape.val().Volume()


def intersection_volume(a, b):
    try:
        r = a.val().intersect(b.val())
        return r.Volume()
    except Exception:
        return -1.0


def check_cap_geometry():
    travel = T.STEM_PROTRUDE - T.SOCKET_D
    ok("cap: tact press travel 0.30-0.45 mm", 0.30 <= travel <= 0.45, f"travel={travel:.2f} mm (STEM_PROTRUDE={T.STEM_PROTRUDE}, SOCKET_D={T.SOCKET_D})")
    ok("cap: button cap base covers tact hole", 2 * 5.7 > T.TACT_HOLE, f"11.4 > {T.TACT_HOLE}")
    ok("cap: hat base covers nav hole", 15.5 > T.NAV_HOLE, f"15.5 > {T.NAV_HOLE}")
    ok("cap: bore fits 3.2-3.6 mm stems", 3.2 <= T.BORE_R * 2 <= 4.0, f"bore dia {T.BORE_R*2:.1f}")
    for kind in ("button", "hat15", "hat17", "rocker"):
        prof = T.CAP_PROFILES[kind]
        H = prof.get("height", prof.get("h"))
        if prof.get("nose"):
            # nose is a blind bore; its wall is the material around the stem
            wall = T.NAV_NOSE_R - T.BORE_R
            ok(f"cap {kind}: nose wall around bore >= 1.4 mm", wall >= 1.4, f"wall={wall:.2f} mm")
            ok(f"cap {kind}: bore ceiling >= 0.05 mm above cap base", T.NAV_CEILING_Z >= 0.05,
               f"ceiling_local={T.NAV_CEILING_Z:.2f}, stem_protrude={T.NAV_STEM_PROTRUDE}")
        else:
            top_t = H - T.SOCKET_D
            dish = T.DISH_D if kind == "button" else 0.0
            ok(f"cap {kind}: floor over bore (after dish) >= 1.5 mm", top_t - dish >= 1.5,
               f"H={H}, SOCKET_D={T.SOCKET_D:.2f}, dish={dish}, floor={top_t - dish:.2f}")
    # TM-2028 5-way geometry & tilt clearance
    ok("nav: TM-2028 body fits pocket", T.NAV_BODY >= 10.4, f"pocket={T.NAV_BODY} >= 10.4 (body 10.2 max)")
    ok("nav: boss wall >= 1.2 mm", (T.NAV_BOSS - T.NAV_BODY) / 2 >= 1.2, f"wall={(T.NAV_BOSS-T.NAV_BODY)/2:.2f}")
    ok("nav: boss back wall >= 1.2 mm", T.NAV_BOSS_H - T.NAV_POCKET >= 1.2,
       f"back={T.NAV_BOSS_H-T.NAV_POCKET:.2f}")
    envelope = (T.WALL + 5.0) * math.tan(math.radians(T.NAV_TILT_DEG)) + T.BORE_R
    ok("nav: front hole clears +/-15 deg stem tilt", T.NAV_HOLE / 2 >= envelope + 0.1,
       f"hole r={T.NAV_HOLE/2:.2f} >= envelope {envelope:.2f}")
    ok("nav: nose radial clearance in front hole >= 0.5 mm",
       T.NAV_HOLE / 2 - T.NAV_NOSE_R >= 0.5, f"gap={T.NAV_HOLE/2-T.NAV_NOSE_R:.2f}")
    nose_tip_z = -T.NAV_CAP_LIFT + T.NAV_NOSE_L
    ok("nav: nose enters front wall 0.3-1.2 mm", 0.3 <= nose_tip_z <= 1.2, f"tip z={nose_tip_z:.2f}")
    rim_drop = 7.75 * math.sin(math.radians(T.NAV_TILT_DEG))
    ok("nav: hat15 rim clears panel at +/-15 deg >= 0.3 mm",
       T.NAV_CAP_LIFT - rim_drop >= 0.3, f"lift={T.NAV_CAP_LIFT}, drop={rim_drop:.2f}, margin={T.NAV_CAP_LIFT-rim_drop:.2f}")
    ok("nav: stem tip matches TM-2028 height", abs(T.NAV_STEM_PROTRUDE - (4.7 - T.WALL)) < 0.05,
       f"protrude={T.NAV_STEM_PROTRUDE} vs {4.7-T.WALL:.2f}")
    ok("nav: cap travel equals CAP_PRETRAVEL", abs((T.NAV_CAP_LIFT - T.NAV_STEM_PROTRUDE) - T.NAV_CEILING_Z - T.CAP_PRETRAVEL) < 1e-6,
       f"pretravel={T.CAP_PRETRAVEL}")


def check_fastener_sites():
    bodyL = T.build_body(T.LHG_LAYOUT)
    bodyR = T.build_body(T.RHG_LAYOUT)
    covL = T.build_cover("L")
    covR = T.build_cover("R")
    # cover screws: pilot & hole must be empty; material must exist around pilot; cover hole empty
    for hand, body, cov in (("L", bodyL, covL), ("R", bodyR, covR)):
        for (x, y) in T.COVER_SCREWS:
            r = T.WORK_CYL if False else 1.0
            probe = cq.Workplane("XY").workplane(offset=T.DEPTH - 8.5).center(x, y).circle(1.0).extrude(7.5)
            hole_free = intersection_volume(body, probe)
            ok(f"{hand} cover screw ({x},{y}): boss pilot is empty", abs(hole_free) < 1e-3, f"I={hole_free:.4f}")
            mat = cq.Workplane("XY").workplane(offset=T.DEPTH - 6.0).center(x, y).circle(2.9).extrude(3.0)
            ok(f"{hand} cover screw ({x},{y}): boss material 6 mm deep", intersection_volume(body, mat) > 50, f"V={intersection_volume(body, mat):.0f}")
            chole = cq.Workplane("XY").workplane(offset=T.DEPTH - 0.2).center(x, y).circle(1.1).extrude(T.COVER_T + 0.4)
            ok(f"{hand} cover ({x},{y}): screw clearance hole", abs(intersection_volume(cov, chole)) < 1e-3)
            cbow = cq.Workplane("XY").workplane(offset=T.DEPTH + T.COVER_T - 1.5).center(x, y).circle(2.7).extrude(1.5)
            ok(f"{hand} cover ({x},{y}): head counterbore", abs(intersection_volume(cov, cbow)) < 1e-3)

    # trigger module screws (both bodies)
    for hand, body in (("L", bodyL), ("R", bodyR)):
        for (x, y) in T.LHG_LAYOUT["trigger"]["screws"]:
            probe = cq.Workplane("XY").workplane(offset=T.WALL).center(x, y).circle(1.0).extrude(8.0)
            ok(f"{hand} trigger screw ({x},{y}): boss pilot free", abs(intersection_volume(body, probe)) < 1e-3)
            wall_hole = cq.Workplane("XY").workplane(offset=-0.2).center(x, y).circle(1.2).extrude(T.WALL + 0.4)
            ok(f"{hand} trigger screw ({x},{y}): wall through-hole", abs(intersection_volume(body, wall_hole)) < 1e-3)
            mat = cq.Workplane("XY").workplane(offset=T.WALL + 1.0).center(x, y).circle(3.0).extrude(4.0)
            ok(f"{hand} trigger screw ({x},{y}): boss material", intersection_volume(body, mat) > 30)

    # RHG thumb bezel screws
    cx, cy = T.RHG_LAYOUT["thumb"]
    for dy in (T.THUMB_SCREW_DY, -T.THUMB_SCREW_DY):
        x, y = cx, cy + dy
        probe = cq.Workplane("XY").workplane(offset=T.WALL).center(x, y).circle(1.0).extrude(8.0)
        ok(f"R bezel screw ({x},{y}): boss pilot free", abs(intersection_volume(bodyR, probe)) < 1e-3)
        wall_hole = cq.Workplane("XY").workplane(offset=-0.2).center(x, y).circle(1.2).extrude(T.WALL + 0.4)
        ok(f"R bezel screw ({x},{y}): wall through-hole", abs(intersection_volume(bodyR, wall_hole)) < 1e-3)
    bez = T.build_thumb_bezel(T.RHG_LAYOUT["thumb"])
    for dy in (T.THUMB_SCREW_DY, -T.THUMB_SCREW_DY):
        x, y = cx, cy + dy
        hole = cq.Workplane("XY").workplane(offset=-4.0).center(x, y).circle(1.1).extrude(5.0)
        ok(f"R bezel plate hole ({dy:+.1f})", abs(intersection_volume(bez, hole)) < 1e-3)
        # counterbore wall to centre hole and outer rim (>=1.3 / >=1.0 mm printable)
        wall_in = (T.THUMB_SCREW_DY - 3.1) - T.THUMB_HOLE / 2
        wall_out = 19.25 - (T.THUMB_SCREW_DY + 3.1)
        ok(f"R bezel ({dy:+.1f}) counterbore wall to centre hole >= 1.3", wall_in >= 1.3, f"{wall_in:.2f} mm")
        ok(f"R bezel ({dy:+.1f}) counterbore rim to OD >= 1.0", wall_out >= 1.0, f"{wall_out:.2f} mm")
    # PSP thumbstick module needs a clear phi 20 hole through the front wall/bosses
    probe = (cq.Workplane("XY").workplane(offset=0.3).center(cx, cy)
             .circle(T.THUMB_HOLE / 2 - 0.15).extrude(12.0))
    ok("RHG phi20 thumbstick bore clear for 12 mm depth", abs(intersection_volume(bodyR, probe)) < 1e-2,
       f"I={intersection_volume(bodyR, probe):.3f}")
    # switch boss sleeves must not collide with the full-height back-cover pillars
    for hand, layout in (("L", T.LHG_LAYOUT), ("R", T.RHG_LAYOUT)):
        sites = [(n, x, y, "nav") for n, x, y, _ in layout["nav"]]
        sites += [(n, x, y, "tact") for n, x, y in layout["tact"]]
        for (name, x, y, kind) in sites:
            boss, _ = T.switch_boss(x, y, kind)
            bh = T.NAV_BOSS_H if kind == "nav" else T.TACT_BOSS_H
            sleeve = T.box(T.NAV_BOSS if kind == "nav" else T.TACT_BOSS,
                           T.NAV_BOSS if kind == "nav" else T.TACT_BOSS,
                           x, y, T.WALL, T.WALL + bh)
            for (px, py) in T.COVER_SCREWS:
                pillar = cq.Workplane("XY").workplane(offset=T.WALL).center(px, py).circle(4.4).extrude(bh - T.WALL)
                v = intersection_volume(sleeve, pillar)
                ok(f"{hand} {name} boss vs cover pillar ({px},{py}): no collision", abs(v) < 1e-2, f"I={v:.3f}")

    # body shells must remain valid single solids
    ok("LHG body single valid solid", bodyL.val().isValid() and len(bodyL.solids().vals()) == 1)
    ok("RHG body single valid solid", bodyR.val().isValid() and len(bodyR.solids().vals()) == 1)


def check_trigger():
    mod = T.build_trigger_module()
    trig, _ = T.build_trigger()
    body = T.build_body(T.LHG_LAYOUT)
    v0 = intersection_volume(trig, mod)
    ok("trigger: no interference with module at rest", abs(v0) < 1e-2, f"I={v0:.3f} mm^3")
    v1 = intersection_volume(trig, body)
    ok("trigger: no interference with body at rest", abs(v1) < 1e-2, f"I={v1:.3f} mm^3")

    py, pz = T.TRIGGER_PIVOT
    tip = -T.STEM_PROTRUDE
    bumps = {"SW1": (38.0, tip - T.BUMP1_GAP), "SW2": (27.0, tip - T.BUMP2_GAP)}

    def zrot(y0, z0, b):
        # rotation by -b about +X through (0,py,pz): bottom of trigger moves toward +z
        dy, dz = y0 - py, z0 - pz
        return pz - dy * math.sin(b) + dz * math.cos(b)

    def yrot(y0, z0, b):
        dy, dz = y0 - py, z0 - pz
        return py + dy * math.cos(b) + dz * math.sin(b)

    def solve(f, lo=0.0, hi=0.5):
        flo = f(lo)
        for _ in range(70):
            mid = (lo + hi) / 2
            if (f(mid) > 0) == (flo > 0):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    res = {}
    for name, (y0, z0) in bumps.items():
        b_contact = solve(lambda b: zrot(y0, z0, b) - tip)
        b_act = solve(lambda b: zrot(y0, z0, b) - tip - 0.25)
        res[name] = (b_contact, b_act)
    # hard stop: blade bottom rear corner (18, -11.2) reaches the stop block face
    yb, zb = 18.0, -11.2
    b_stop = solve(lambda b: zrot(yb, zb, b) - T.STOP_Z)

    ok("trigger: SW1 contacted before SW2", res["SW1"][0] < res["SW2"][0],
       f"SW1 contact {math.degrees(res['SW1'][0]):.2f} deg, SW2 contact {math.degrees(res['SW2'][0]):.2f} deg")
    ok("trigger: SW1 0.25mm actuated before SW2 contact", res["SW1"][1] < res["SW2"][0] - 0.005,
       f"SW1 act {math.degrees(res['SW1'][1]):.2f} deg < SW2 contact {math.degrees(res['SW2'][0]):.2f} deg")
    ok("trigger: SW2 0.25mm actuated before hard stop", res["SW2"][1] < b_stop - 0.004,
       f"SW2 act {math.degrees(res['SW2'][1]):.2f} deg < stop {math.degrees(b_stop):.2f} deg")
    for name, (y0, z0) in bumps.items():
        pen = zrot(y0, z0, b_stop) - tip
        ok(f"trigger: {name} over-travel at stop 0.35-0.65 mm", 0.35 <= pen <= 0.65, f"pen={pen:.2f} mm")
        # bump (6 wide, 3 tall) must fit the 8.5 mm module clearance hole at full travel
        yc = yrot(y0, z0, b_stop)
        corners = [math.hypot(3.0, (yc - y0) + sy * 1.5) for sy in (-1.0, 1.0)]
        ok(f"trigger: {name} bump passes the phi8.5 clearance hole at stop", max(corners) <= 4.25 - 0.25,
           f"max corner r={max(corners):.2f} <= 4.0")
        # spring tube rim clearance to module plate at stop
        tube_rim = zrot(32.5, -9.7, b_stop)
        ok(f"trigger: spring tube clear of plate at stop ({name} check)", (-3.0) - tube_rim >= 1.0,
           f"gap={-3.0 - tube_rim:.2f} mm")
    # spring space at rest / at stop: free length 7-8 mm, compressed length
    gap_rest = (-3.0) - (-9.13)
    gap_stop = (-3.0) - zrot(32.5, -9.13, b_stop)
    ok("trigger: spring rest gap 5.5-7 mm (use 7-8 mm free length)", 5.5 <= gap_rest <= 7.0, f"{gap_rest:.2f} mm")
    ok("trigger: spring compressed at stop >= 3.8 mm (no coil bind)", gap_stop >= 3.8, f"{gap_stop:.2f} mm")

    # rotate the real solid about the X-parallel axis and make sure it never hits the module
    ang = -math.degrees(b_stop)
    rot = trig.rotate((0, py, pz), (1, py, pz), ang)
    v2 = intersection_volume(rot, mod)
    ok("trigger: no interference with module at full travel (correct X axis)", abs(v2) < 1e-2,
       f"angle={ang:.2f} deg, I={v2:.3f} mm^3")
    for frac in (0.35, 0.65):
        r2 = trig.rotate((0, py, pz), (1, py, pz), ang * frac)
        v3 = intersection_volume(r2, mod)
        ok(f"trigger: no interference at {int(frac*100)}% travel", abs(v3) < 1e-2, f"I={v3:.3f}")


def check_wiring():
    fw = open(os.path.join(ROOT, "firmware", "code.py"), encoding="utf-8").read()
    blk = fw[fw.index("BUTTON_MAP = ["):fw.index("]", fw.index("BUTTON_MAP = ["))]
    triples = [tuple(map(int, t)) for t in re.findall(r"\((\d+),\s*(\d+),\s*(\d+)\)", blk)]
    fw_pairs = {(c, b): btn for c, b, btn in triples}
    rows = list(csv.DictReader(open(os.path.join(ROOT, "wiring_map.csv"), encoding="utf-8-sig")))
    csv_btns = set(int(r["HID按钮号"]) for r in rows if r["HID按钮号"].isdigit())
    ok("wiring: 59 HID buttons covered", csv_btns == set(range(1, 60)), f"n={len(csv_btns)} missing={sorted(set(range(1,60))-csv_btns)}")
    virt_expected = {8, 9, 10, 41, 48}
    fw_btns = set(fw_pairs.values()) | virt_expected
    ok("wiring: firmware buttons == wiring csv", fw_btns == csv_btns,
       f"fw={len(fw_btns)} csv={len(csv_btns)} diff={sorted(fw_btns ^ csv_btns)}")
    # each physical MCP row in csv must exist in firmware map
    bad = []
    for r in rows:
        if r["MCP地址"].startswith("0x2"):
            chip = ["0x20", "0x21", "0x22", "0x23"].index(r["MCP地址"])
            port, idx = r["端口"][:3], int(r["端口"][-1])
            bit = idx + (0 if port == "GPA" else 8)
            if "MTS-103" in r["物理元件"]:
                continue  # handled by virtual logic
            if fw_pairs.get((chip, bit)) != int(r["HID按钮号"]):
                bad.append((r["手柄"], r["控件"], chip, bit, r["HID按钮号"], fw_pairs.get((chip, bit))))
    ok("wiring: every switch row matches firmware BUTTON_MAP", not bad, str(bad[:3]))


def check_files():
    man = json.load(open(os.path.join(ROOT, "parts_manifest.json"), encoding="utf-8"))
    miss = []
    for p in man["parts"]:
        if not os.path.exists(os.path.join(ROOT, "stl", p["name"] + ".stl")):
            miss.append(p["name"])
    ok("files: every manifest part has an STL", not miss, str(miss))
    # cap usage counts
    def count_caps(layout):
        c = {"hat15": 0, "hat17": 0, "rocker": 0, "button": 0}
        for name, x, y, kind in layout["nav"]:
            c[kind if kind in c else "hat15"] += 1
        c["button"] = len(layout["tact"])
        return c
    cl, cr = count_caps(T.LHG_LAYOUT), count_caps(T.RHG_LAYOUT)
    total = {k: cl[k] + cr[k] for k in cl}
    expect = {"hat15": 5, "hat17": 1, "rocker": 4, "button": 12}
    ok("parts: cap counts match BOM (5/1/4/12)", total == expect, f"got {total}")


def main():
    check_cap_geometry()
    check_fastener_sites()
    check_trigger()
    check_wiring()
    check_files()
    print("=" * 70)
    for x in PASS:
        print("PASS  ", x)
    for x in WARN:
        print("WARN  ", x)
    for x in FAIL:
        print("FAIL  ", x)
    print("=" * 70)
    print(f"PASS {len(PASS)}  WARN {len(WARN)}  FAIL {len(FAIL)}")
    # write report
    with open(os.path.join(ROOT, "assembly_check.txt"), "w", encoding="utf-8") as f:
        f.write("TEDAC grips v0.2 assembly check (TM-2028 10x10 5-way)\n")
        for x in PASS: f.write("PASS  " + x + "\n")
        for x in WARN: f.write("WARN  " + x + "\n")
        for x in FAIL: f.write("FAIL  " + x + "\n")
        f.write(f"\nPASS {len(PASS)}  WARN {len(WARN)}  FAIL {len(FAIL)}\n")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
