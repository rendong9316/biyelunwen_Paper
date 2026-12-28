# -*- coding: utf-8 -*-
"""
生成答辩 PPT 开场页专用物理示意图（严格匹配 PPT 哈工大深蓝配色与论文第 1 章物理表述，不引入论文外数据）：
1. assets/fig_opening_oth_bg.png  —— P03：传统视距受限 vs 短波天波外辐射源超视距探测
2. assets/fig_opening_dual_tracks.png —— P04：双链路局部航迹（错位/抖动/断续）→ 连续可靠全局航迹示意
"""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

ASSETS = Path(r"D:\Desktop\毕设相关\AAA毕业论文撰写\格式排版\新稿\答辩PPT\assets")
ASSETS.mkdir(parents=True, exist_ok=True)

NAVY = "#0B2D5C"
NAVY_MID = "#1B4F8C"
BORDER = "#C5D5EA"
INK = "#1E293B"
MUTED = "#52627A"
RED = "#B8322A"
TEAL = "#0F6E6E"


def draw_aircraft(ax, x, y, scale=1.0, color=NAVY, angle_deg=0):
    pts = np.array([
        [0.55, 0.0],
        [0.15, 0.07],
        [-0.08, 0.42],
        [-0.22, 0.42],
        [-0.10, 0.07],
        [-0.42, 0.06],
        [-0.55, 0.22],
        [-0.63, 0.22],
        [-0.54, 0.0],
        [-0.63, -0.22],
        [-0.55, -0.22],
        [-0.42, -0.06],
        [-0.10, -0.07],
        [-0.22, -0.42],
        [-0.08, -0.42],
        [0.15, -0.07],
    ]) * scale
    rad = np.deg2rad(angle_deg)
    rot = np.array([[np.cos(rad), -np.sin(rad)], [np.sin(rad), np.cos(rad)]])
    pts = pts @ rot.T + np.array([x, y])
    poly = patches.Polygon(pts, closed=True, facecolor=color, edgecolor="white", lw=0.8, zorder=6)
    ax.add_patch(poly)


def draw_tower(ax, x, y, h=0.52, color=NAVY, label="", sub=""):
    tri = patches.Polygon([[x - h * 0.28, y], [x + h * 0.28, y], [x, y + h]],
                          closed=True, facecolor="none", edgecolor=color, lw=2.0, zorder=5)
    ax.add_patch(tri)
    ax.plot([x - h * 0.16, x + h * 0.16], [y + h * 0.42, y + h * 0.42], color=color, lw=1.4, zorder=5)
    ax.plot([x, x], [y + h, y + h * 1.18], color=color, lw=2.0, zorder=5)
    ax.scatter([x], [y + h * 1.20], s=26, color=color, zorder=6)
    if label:
        ax.text(x, y - 0.14, label, ha="center", va="top", fontsize=11.5, fontweight="bold", color=color)
    if sub:
        ax.text(x, y - 0.50, sub, ha="center", va="top", fontsize=10.0, color=MUTED)


def make_oth_background_schematic():
    fig, axes = plt.subplots(2, 1, figsize=(7.6, 6.4), dpi=300,
                             gridspec_kw={"height_ratios": [1.0, 1.28], "hspace": 0.16})
    fig.patch.set_facecolor("white")

    R_e = 13.5
    yc = -R_e + 0.58
    th = np.linspace(np.deg2rad(69.5), np.deg2rad(110.5), 240)
    ex = R_e * np.cos(th)
    ey = yc + R_e * np.sin(th)

    # ---------------- 上图 (a)：常规视距雷达受地球曲率限制 ----------------
    ax = axes[0]
    ax.set_xlim(-5.25, 5.25)
    ax.set_ylim(-0.78, 3.32)
    ax.set_aspect("equal")
    ax.axis("off")

    panel_a = patches.FancyBboxPatch((-5.12, -0.68), 10.24, 3.88, boxstyle="round,pad=0.04,rounding_size=0.16",
                                     facecolor="#FAFBFD", edgecolor=BORDER, lw=1.1, zorder=0)
    ax.add_patch(panel_a)
    ax.text(-4.85, 2.86, "(a) 常规视距雷达：受地球曲率遮挡，远距离存在探测盲区",
            fontsize=12.4, fontweight="bold", color=NAVY, va="center")

    ax.fill_between(ex, -0.64, ey, color="#E8EEF6", zorder=1)
    ax.plot(ex, ey, color=NAVY_MID, lw=2.0, zorder=2)
    ax.text(-0.25, -0.18, "地球曲率表面", ha="center", va="center", fontsize=10.8, color=MUTED)

    th_r = np.deg2rad(104.5)
    rx0, ry0 = R_e * np.cos(th_r), yc + R_e * np.sin(th_r)
    draw_tower(ax, rx0, ry0, h=0.50, color=NAVY, label="常规视距雷达")

    # 精确几何切线求解：圆心 (0, yc)，塔顶 P=(tx_top, ty_top)
    tx_top = rx0
    ty_top = ry0 + 0.61
    dx, dy = tx_top - 0.0, ty_top - yc
    d = np.hypot(dx, dy)
    ang_p = np.arctan2(dy, dx)
    delta = np.arccos(R_e / d)
    ang_tan = ang_p - delta  # 右侧切点极角
    xt = R_e * np.cos(ang_tan)
    yt = yc + R_e * np.sin(ang_tan)
    slope = (yt - ty_top) / (xt - tx_top)

    x_line = np.linspace(tx_top, 4.78, 120)
    y_line = ty_top + slope * (x_line - tx_top)

    # 切点右侧盲区阴影（切线下方、地表上方）
    x_blind = np.linspace(xt, 4.78, 120)
    y_blind_top = ty_top + slope * (x_blind - tx_top)
    y_blind_bot = yc + np.sqrt(np.maximum(R_e**2 - x_blind**2, 0))
    ax.fill_between(x_blind, y_blind_bot, y_blind_top, color="#FADBD8", alpha=0.65, zorder=1.6)
    ax.plot(x_line, y_line, ls="--", lw=1.9, color=RED, zorder=3)

    rot_deg = np.rad2deg(np.arctan(slope))
    ax.text(0.55, ty_top + slope * (0.55 - tx_top) + 0.22,
            "直达视距边界（直线传播）", fontsize=10.8, color=RED, rotation=rot_deg, ha="center")

    # 远距离飞机严格放在切线下方、地表上方的视距盲区内
    px_a = 3.55
    py_surf = yc + np.sqrt(R_e**2 - px_a**2)
    py_tan = ty_top + slope * (px_a - tx_top)
    py_plane = 0.5 * (py_surf + py_tan)
    draw_aircraft(ax, px_a, py_plane, scale=0.44, color=RED, angle_deg=170)
    ax.annotate("远距离目标（处于视距盲区）", xy=(px_a - 0.10, py_plane + 0.12),
                xytext=(2.65, 1.88),
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.3),
                ha="center", fontsize=11.2, fontweight="bold", color=RED)

    # ---------------- 下图 (b)：天波超视距外辐射源探测 ----------------
    ax2 = axes[1]
    ax2.set_xlim(-5.25, 5.25)
    ax2.set_ylim(-1.12, 4.42)
    ax2.set_aspect("equal")
    ax2.axis("off")

    panel_b = patches.FancyBboxPatch((-5.12, -1.02), 10.24, 5.32, boxstyle="round,pad=0.04,rounding_size=0.16",
                                     facecolor="#F5F9FF", edgecolor=NAVY_MID, lw=1.2, zorder=0)
    ax2.add_patch(panel_b)
    ax2.text(-4.85, 3.94, "(b) 短波天波外辐射源：借电离层反射实现超视距隐蔽探测",
             fontsize=11.8, fontweight="bold", color=NAVY, va="center")

    R_ion = 16.05
    th_i = np.linspace(np.deg2rad(71.0), np.deg2rad(109.0), 240)
    ix = R_ion * np.cos(th_i)
    iy_low = yc + (R_ion - 0.30) * np.sin(th_i)
    iy_high = yc + (R_ion + 0.16) * np.sin(th_i)
    ax2.fill(np.concatenate([ix, ix[::-1]]), np.concatenate([iy_low, iy_high[::-1]]),
             color="#C3D9F7", alpha=0.78, zorder=2)
    ax2.plot(ix, yc + (R_ion - 0.07) * np.sin(th_i), ls=":", color=NAVY_MID, lw=1.3, zorder=2.5)
    ax2.text(-0.35, 3.36, "电离层反射层（短波折射/反射）", ha="center", va="center",
             fontsize=11.0, fontweight="bold", color=NAVY)

    ax2.fill_between(ex, -0.98, ey, color="#E8EEF6", zorder=1)
    ax2.plot(ex, ey, color=NAVY_MID, lw=2.0, zorder=2)

    th_tx = np.deg2rad(105.5)
    tx_x, tx_y = R_e * np.cos(th_tx), yc + R_e * np.sin(th_tx)
    draw_tower(ax2, tx_x, tx_y, h=0.52, color=RED, label="非合作短波源", sub="（广播/通信台）")

    th_rx = np.deg2rad(95.2)
    rx_x, rx_y = R_e * np.cos(th_rx), yc + R_e * np.sin(th_rx)
    draw_tower(ax2, rx_x, rx_y, h=0.48, color=TEAL, label="被动接收站", sub="（隐蔽无源接收）")

    tgt_x, tgt_y = 3.38, 0.88
    draw_aircraft(ax2, tgt_x, tgt_y, scale=0.48, color=NAVY, angle_deg=172)
    ax2.text(tgt_x, 0.34, "远距离超视距目标", ha="center", fontsize=11.2, fontweight="bold", color=NAVY)

    p1_x = 0.5 * (tx_x + tgt_x) - 0.18
    p1_y = yc + (R_ion - 0.07) * np.sin(np.arccos(p1_x / R_ion))
    p2_x = 0.5 * (rx_x + tgt_x) + 0.18
    p2_y = yc + (R_ion - 0.07) * np.sin(np.arccos(p2_x / R_ion))

    ax2.plot([tx_x, p1_x], [tx_y + 0.54, p1_y], color=RED, lw=2.0, ls="--", zorder=4)
    ax2.annotate("", xy=(tgt_x - 0.24, tgt_y + 0.10), xytext=(p1_x, p1_y),
                 arrowprops=dict(arrowstyle="->", color=RED, lw=2.0, ls="--"), zorder=4)

    ax2.plot([tgt_x - 0.16, p2_x], [tgt_y + 0.14, p2_y], color=TEAL, lw=2.1, zorder=4)
    ax2.annotate("", xy=(rx_x + 0.04, rx_y + 0.52), xytext=(p2_x, p2_y),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=2.1), zorder=4)

    p0_x = 0.5 * (tx_x + rx_x)
    p0_y = yc + (R_ion - 0.10) * np.sin(np.arccos(p0_x / R_ion))
    ax2.plot([tx_x + 0.04, p0_x, rx_x - 0.04], [tx_y + 0.52, p0_y, rx_y + 0.48],
             color=NAVY_MID, lw=1.3, ls=":", zorder=3.5)
    ax2.text(p0_x - 0.18, 1.72, "参考波", fontsize=10.5, color=NAVY_MID, ha="center")
    ax2.text(2.42, 2.02, "超视距目标回波", fontsize=10.8, fontweight="bold", color=TEAL, rotation=-36)

    out_p = ASSETS / "fig_opening_oth_bg.png"
    fig.savefig(out_p, dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print(f"Saved: {out_p}")


def make_dual_track_problem_schematic():
    fig, ax = plt.subplots(figsize=(6.8, 2.95), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#FAFBFD")

    t = np.linspace(0, 10, 46)
    true_x = t
    true_y = 1.12 * np.sin(0.42 * t) + 0.15 * t

    rng = np.random.default_rng(2026)

    idx2 = np.where((t <= 6.8))[0]
    keep2 = idx2[rng.random(len(idx2)) > 0.26]
    x2 = true_x[keep2] + 0.12 + rng.normal(0, 0.11, len(keep2))
    y2 = true_y[keep2] - 0.44 + rng.normal(0, 0.18, len(keep2))

    idx1 = np.where((t >= 3.2))[0]
    keep1 = idx1[rng.random(len(idx1)) > 0.24]
    x1 = true_x[keep1] - 0.08 + rng.normal(0, 0.09, len(keep1))
    y1 = true_y[keep1] + 0.36 + rng.normal(0, 0.13, len(keep1))

    ax.axvspan(-0.3, 3.2, color="#E8F6F3", alpha=0.55, zorder=0)
    ax.axvspan(3.2, 6.8, color="#EBF2FC", alpha=0.75, zorder=0)
    ax.axvspan(6.8, 10.3, color="#FEF5E7", alpha=0.55, zorder=0)

    ax.text(1.45, 2.70, "链路 2 单源覆盖区", ha="center", fontsize=11.0, fontweight="bold", color=TEAL)
    ax.text(5.00, 2.70, "双源共视重叠区", ha="center", fontsize=11.0, fontweight="bold", color=NAVY)
    ax.text(8.55, 2.70, "链路 1 接力覆盖区", ha="center", fontsize=11.0, fontweight="bold", color=NAVY_MID)

    ax.plot(true_x, true_y, color=RED, lw=2.8, zorder=5, label="目标连续可靠全局航迹（期望输出）")

    gaps2 = np.where(np.diff(keep2) > 1)[0]
    segs2 = np.split(np.arange(len(keep2)), gaps2 + 1)
    for k_i, seg in enumerate(segs2):
        if len(seg) > 0:
            ax.plot(x2[seg], y2[seg], color=TEAL, lw=1.8, ls="--", marker="o", ms=4.0, zorder=4,
                    label="链路 2 局部航迹（偏置错位 · 断续）" if k_i == 0 else None)

    gaps1 = np.where(np.diff(keep1) > 1)[0]
    segs1 = np.split(np.arange(len(keep1)), gaps1 + 1)
    for k_i, seg in enumerate(segs1):
        if len(seg) > 0:
            ax.plot(x1[seg], y1[seg], color=NAVY_MID, lw=1.8, ls="-.", marker="s", ms=3.8, zorder=4,
                    label="链路 1 局部航迹（异向误差 · 断续）" if k_i == 0 else None)

    # 双箭头直接指示上下两条局部航迹之间的系统错位，标签放在箭头右侧不遮挡尖端
    ax.annotate("", xy=(4.15, true_y[19] + 0.36), xytext=(4.15, true_y[19] - 0.44),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=1.6), zorder=6)
    ax.text(4.32, true_y[19] - 0.04, "系统错位", ha="left", va="center",
            fontsize=10.8, fontweight="bold", color=INK,
            bbox=dict(boxstyle="round,pad=0.16", fc="white", ec=BORDER, lw=0.9), zorder=6)

    ax.set_xlim(-0.3, 10.3)
    ax.set_ylim(-0.98, 3.05)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color(BORDER)
        sp.set_linewidth(1.0)

    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=BORDER, fontsize=10.2)

    out_p = ASSETS / "fig_opening_dual_tracks.png"
    fig.savefig(out_p, dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print(f"Saved: {out_p}")


if __name__ == "__main__":
    make_oth_background_schematic()
    make_dual_track_problem_schematic()
