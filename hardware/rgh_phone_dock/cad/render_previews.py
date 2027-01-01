"""Previews for RHG Back-Saddle Phone Dock v0.2 (pure numpy Z-buffer, no GL needed).

Run from repo venv with cadquery + numpy + matplotlib:
    python cad/render_previews.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HW = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HW, "phone_stick", "cad"))
sys.path.insert(0, os.path.join(HW, "tEDAC_grips", "cad"))

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cadquery as cq
import rgh_phone_dock as D
import phone_stick as PS
import tEDAC_grips as T

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

PREV = os.path.join(ROOT, "preview")


def qnorm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def look_at_basis(view_dir, up_hint=(0, 1, 0)):
    f = qnorm(view_dir)
    r = qnorm(np.cross(up_hint, f))
    u = qnorm(np.cross(f, r))
    return r, u, f


def render_zbuf(mesh_tris, colors, view_dir, up_hint, W=900, H=1050, pad_frac=0.08):
    r, u, f = look_at_basis(view_dir, up_hint)
    X = mesh_tris @ r
    Y = mesh_tris @ u
    Z = mesh_tris @ f
    xmin, xmax = X.min(), X.max()
    ymin, ymax = Y.min(), Y.max()
    cx, cy = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
    scale = min(W / (xmax - xmin + 1e-6), H / (ymax - ymin + 1e-6)) * (1 - 2 * pad_frac)
    px = (X - cx) * scale + W / 2
    py = H / 2 - (Y - cy) * scale

    img = np.full((H, W, 3), [0x11, 0x15, 0x1c], dtype=np.uint8)
    zbuf = np.full((H, W), np.inf, dtype=np.float64)
    n = np.cross(mesh_tris[:, 1] - mesh_tris[:, 0], mesh_tris[:, 2] - mesh_tris[:, 0])
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    to_light = qnorm(-f * 0.75 + u * 0.45 - r * 0.35)
    inten = 0.28 + 0.72 * np.clip(np.abs(n @ to_light), 0, 1) * np.where(n @ f < 0, 1.0, 0.82)
    cols = np.clip(inten[:, None] * np.asarray(colors, float), 0, 1) * 255

    for i in range(len(mesh_tris)):
        x0, x1, x2 = px[i]
        y0, y1, y2 = py[i]
        z0, z1, z2 = Z[i]
        ix0, ix1 = max(int(np.floor(min(x0, x1, x2))), 0), min(int(np.ceil(max(x0, x1, x2))), W - 1)
        iy0, iy1 = max(int(np.floor(min(y0, y1, y2))), 0), min(int(np.ceil(max(y0, y1, y2))), H - 1)
        if ix1 < ix0 or iy1 < iy0:
            continue
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(ix0, ix1 + 1) + 0.5, np.arange(iy0, iy1 + 1) + 0.5)
        w0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
        w1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
        if not inside.any():
            continue
        zz = w0 * z0 + w1 * z1 + w2 * z2
        sub = zbuf[iy0:iy1 + 1, ix0:ix1 + 1]
        better = inside & (zz < sub)
        sub[better] = zz[better]
        img[iy0:iy1 + 1, ix0:ix1 + 1][better] = cols[i]
    return img, r, u, cx, cy, scale


def mesh_of(wp):
    s = wp.val() if hasattr(wp, "val") else wp
    verts, tris = s.tessellate(0.35, 0.25)
    V = np.array([[v.x, v.y, v.z] for v in verts])
    return V[np.array(tris)]


def rhg_meshes():
    body_c, cap_c = "#4a5d75", "#8496ab"
    items = []
    for wp in (T.build_body(T.RHG_LAYOUT), T.build_cover("R"), T.build_trigger_module(),
               T.build_thumb_bezel(T.RHG_LAYOUT["thumb"]), T.build_trigger()[0]):
        items.append((mesh_of(wp), body_c))
    caps = {k: T._cap_installed(k) for k in ("hat15", "hat17", "rocker", "button", "toggle")}
    cm = {"hat": caps["hat15"], "hat17": caps["hat17"], "rocker": caps["rocker"]}
    for name, x, y, kind in T.RHG_LAYOUT["nav"]:
        items.append((mesh_of(cm[kind].translate((x, y, 0))), cap_c))
    for name, x, y in T.RHG_LAYOUT["tact"]:
        items.append((mesh_of(caps["button"].translate((x, y, 0))), cap_c))
    for name, x, y in T.RHG_LAYOUT["toggle"]:
        items.append((mesh_of(caps["toggle"].translate((x, y, -3.0))), "#c96a6a"))
    return items


def v02_meshes(with_phone=True):
    saddle_c, cheek_c, bar_c, backer_c, phone_c = "#d87b2e", "#e0903a", "#f0b03a", "#b35a1e", "#2eb8b5"
    items = [
        (mesh_of(D.build_back_plate()), saddle_c),
        (mesh_of(D.build_side_cheek("R")), cheek_c),
        (mesh_of(D.build_side_cheek("L")), cheek_c),
        (mesh_of(D.build_top_bar()), bar_c),
        (mesh_of(D.build_backer(D.BACKER_T_DEFAULT)), backer_c),
    ]
    for sx in (1, -1):
        for (y, z) in D.THUMB_HOLES:
            knob = D.cyl_x(5.5, y, z, sx * (D.XS_OUT + 1.6), sx * (D.XS_OUT + 4.6))
            items.append((mesh_of(knob), "#c0c8d4"))
    if with_phone:
        pb = D.PHONE_BACK_Z
        phone = cq.Workplane("XY").workplane(offset=pb).center(0.0, 0.5 * (D.Y_FLOOR + D.Y_TOP_NOM)).rect(D.PHONE_NOM_LONG, D.PHONE_NOM_SHORT).extrude(D.PHONE_NOM_T)
        items.append((mesh_of(phone), phone_c))
    return items


def pack(items):
    tris = np.concatenate([t for t, _ in items], axis=0)
    cols = np.concatenate([np.tile(np.array(matplotlib.colors.to_rgb(c)), (len(t), 1)) for t, c in items], axis=0)
    return tris, cols


def render_panel(ax, tris, cols, view_dir, up_hint, title, W=900, H=1100, pad_frac=0.08):
    img, r, u, cx, cy, scale = render_zbuf(tris, cols, view_dir, up_hint, W=W, H=H, pad_frac=pad_frac)

    def proj(P):
        P = np.asarray(P, float)
        return float((P @ r - cx) * scale + W / 2), float(H / 2 - (P @ u - cy) * scale)

    ax.imshow(img)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    ax.set_title(title, color="white", fontsize=14, pad=8)
    return proj


def mark(ax, proj, P, color, label, dx, dy, marker="o"):
    px, py = proj(P)
    ax.scatter([px], [py], c=color, s=130, marker=marker, edgecolors="white", linewidths=1.4, zorder=20)
    ax.annotate(label, xy=(px, py), xytext=(px + dx, py + dy), color="white", fontsize=11.5, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=color, lw=1.7),
                bbox=dict(boxstyle="round,pad=0.3", fc="#1b2330", ec=color, alpha=0.93), zorder=21)


def main():
    rhg = rhg_meshes()
    v02_all = pack(rhg + v02_meshes(True))
    v02_nophone = pack(rhg + v02_meshes(False))

    # 1) three clean views of v0.2
    fig, axes = plt.subplots(1, 3, figsize=(20, 10.5), facecolor="#11151c")
    views = [
        (v02_all[0], v02_all[1], (0, 0, 1), "用户侧正视（从 -Z 看：正面按键/五向帽零遮挡）"),
        (v02_all[0], v02_all[1], (-1, 0, 0), "侧视（从 +X 看：左=用户侧 -Z，右=手机背侧 +Z）"),
        (v02_nophone[0], v02_nophone[1], (-0.62, -0.32, -0.71), "背侧立体（装手机前：顶梁 + 背托 + 4 颗手拧螺丝）"),
    ]
    for ax, (tr, co, vd, title) in zip(axes, views):
        render_panel(ax, tr, co, vd, (0, 1, 0), title)
    fig.suptitle("RHG 背靠低重心鞍座 v0.2 ｜ 手机横屏贴在背盖后侧（屏幕朝 +Z 背离人），中心 y=149.9 mm，仅高出头顶 17.8 mm",
                 color="white", fontsize=16, fontweight="bold", y=0.97)
    fig.text(0.5, 0.03,
             "免拆 RHG 背盖螺丝：左右 6mm 侧颊板抱住头顶侧面，4×M4×8 手拧螺丝夹紧；硬背托 + 底部硬台阶 + 顶部压杆夹持（带壳换 2.2mm 背托）。",
             ha="center", color="#ffd166", fontsize=13, fontweight="bold")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.91, bottom=0.07, wspace=0.03)
    out1 = os.path.join(PREV, "rhg_v02_views.png")
    fig.savefig(out1, dpi=125, facecolor=fig.get_facecolor())
    plt.close(fig)
    print("saved", out1)



if __name__ == "__main__":
    main()
