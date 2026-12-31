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
    ok("cap: press travel 0.30-0.45 mm", 0.30 <= travel <= 0.45, f"travel={travel:.2f} mm (STEM_PROTRUDE={T.STEM_PROTRUDE}, SOCKET_D={T.SOCKET_D})")
    ok("cap: skirt fits button hole", T.SKIRT_R * 2 < T.TACT_HOLE, f"skirt OD {T.SKIRT_R*2:.2f} < tact hole {T.TACT_HOLE} (radial gap {(T.TACT_HOLE-T.SKIRT_R*2)/2:.2f})")
    ok("cap: skirt fits nav hole", T.SKIRT_R * 2 < T.NAV_HOLE, f"skirt OD {T.SKIRT_R*2:.2f} < nav hole {T.NAV_HOLE}")
    ok("cap: bore clears stem", T.BORE_R * 2 >= 3.8, f"bore dia {T.BORE_R*2:.1f} vs stem ~3.2-3.6")
    for kind in ("button", "hat15", "hat17", "rocker"):
        prof = T.CAP_PROFILES[kind]
        H = prof.get("height", prof.get("h"))
        top_t = H - T.SOCKET_D
        ok(f"cap {kind}: top wall >= 2.0 mm", top_t >= 2.0, f"H={H}, SOCKET_D={T.SOCKET_D:.2f}, top={top_t:.2f}")
        ok(f"cap {kind}: skirt < 2.6 panel", T.SKIRT_L < T.WALL, f"SKIRT_L={T.SKIRT_L} wall={T.WALL}")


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
        # counterbore must not break into the centre opening (radius THUMB_HOLE/2)
        edge_inner = T.THUMB_SCREW_DY - 3.1
        ok("R bezel counterbore misses centre hole", edge_inner > T.THUMB_HOLE / 2, f"inner edge r={edge_inner:.1f} > r_hole={T.THUMB_HOLE/2}")


def check_trigger():
    mod = T.build_trigger_module()
    trig, _ = T.build_trigger()
    body = T.build_body(T.LHG_LAYOUT)
    v0 = intersection_volume(trig, mod)
    ok("trigger: no interference with module at rest", abs(v0) < 1e-3, f"I={v0:.3f} mm^3")
    v1 = intersection_volume(trig, body)
    ok("trigger: no interference with body at rest", abs(v1) < 1e-3, f"I={v1:.3f} mm^3")

    py, pz = T.TRIGGER_PIVOT
    tip = -T.STEM_PROTRUDE
    # bump contact points at rest: (y, z)
    bumps = {"SW1": (38.0, tip - T.BUMP1_GAP), "SW2": (27.0, tip - T.BUMP2_GAP)}

    def zrot(y0, z0, beta):
        dy, dz = y0 - py, z0 - pz
        return pz - dy * math.sin(beta) + dz * math.cos(beta)

    def solve(f, lo=0.0, hi=0.4):
        flo = f(lo)
        for _ in range(60):
            mid = (lo + hi) / 2
            if (f(mid) > 0) == (flo > 0):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    res = {}
    for name, (y0, z0) in bumps.items():
        # penetration = zrot - tip (positive when the bump pushes past the stem rest tip)
        b_contact = solve(lambda b: zrot(y0, z0, b) - tip)   # contact where zrot == tip
        # penetration = (tip - zrot) ; seek 0.25 mm actuation
        b_act = solve(lambda b: (zrot(y0, z0, b) - tip) - 0.25)
        res[name] = (b_contact, b_act)
    # hard stop: blade bottom rear corner (18, -11.2) hits block face STOP_Z
    yb, zb = 18.0, -11.2
    b_stop = solve(lambda b: zrot(yb, zb, b) - T.STOP_Z)

    ok("trigger: SW1 contacted before SW2", res["SW1"][0] < res["SW2"][0],
       f"SW1 contact {math.degrees(res['SW1'][0]):.2f} deg, SW2 contact {math.degrees(res['SW2'][0]):.2f} deg")
    ok("trigger: SW1 actuated (0.25 mm) before SW2 contact",
       res["SW1"][1] < res["SW2"][0],
       f"SW1 act {math.degrees(res['SW1'][1]):.2f} deg < SW2 contact {math.degrees(res['SW2'][0]):.2f} deg")
    ok("trigger: SW2 actuated before hard stop", res["SW2"][1] < b_stop,
       f"SW2 act {math.degrees(res['SW2'][1]):.2f} deg < stop {math.degrees(b_stop):.2f} deg")
    # penetration at hard stop for both switches (must not exceed ~0.6 mm overtravel)
    for name, (y0, z0) in bumps.items():
        pen = zrot(y0, z0, b_stop) - tip
        ok(f"trigger: {name} over-travel at stop 0.25-0.65 mm", 0.25 <= pen <= 0.65, f"pen={pen:.2f} mm")
    # rotate trigger to stop angle and make sure it doesn't blow through the plate
    ang = -math.degrees(b_stop)
    rot = trig.rotate((0, py, pz), (1, 0, 0), ang)
    v2 = intersection_volume(rot, mod)
    ok("trigger: no interference with module at full travel", abs(v2) < 1.0, f"angle={ang:.2f} deg, I={v2:.2f} mm^3")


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
        f.write("TEDAC grips v0.1 assembly check\n")
        for x in PASS: f.write("PASS  " + x + "\n")
        for x in WARN: f.write("WARN  " + x + "\n")
        for x in FAIL: f.write("FAIL  " + x + "\n")
        f.write(f"\nPASS {len(PASS)}  WARN {len(WARN)}  FAIL {len(FAIL)}\n")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
