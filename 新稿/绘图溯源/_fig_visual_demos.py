# -*- coding: utf-8 -*-
"""生成论文/PPT 高视觉冲击力全链路与关联对比预览图（极简图注、清晰线宽层次）。
输出到 scratch/demo_previews/ 供人工把关挑选：
  1) ch5_assoc_compare_preview.png     — 第5章：序贯法误关联拉偏 vs JLGA 正确关联
  2) ch6_fullchain_4stage_preview.png  — 第6章：4阶段（配准量测 -> 单源滤波 -> 双源融合 -> 真值）
  3) ch6_fullchain_5stage_preview.png  — 第6章：5阶段（未配准 -> 配准量测 -> 单源滤波 -> 双源融合 -> 真值）
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.axes_grid1.inset_locator import inset_axes, mark_inset

HERE = Path(__file__).resolve().parent
DATA5 = HERE / "数据" / "第五章" / "demo_assoc_compare.csv"
META5 = HERE / "数据" / "第五章" / "demo_assoc_meta.json"
DATA6 = HERE / "数据" / "第六章" / "demo_fullchain_tracks.csv"
OUT_DIR = Path(r"C:\Users\rendong\.gemini\antigravity\brain\2cdd2cd5-035d-4aaf-b894-fec48353f555\scratch\demo_previews")
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"],
    "font.size": 10,
    "axes.unicode_minus": False,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

# 高区分度科研配色（Nature/NPG 风格，统一细线、绝不互相遮盖）
C_TRUTH = "#111111"     # 纯黑（ADS-B 真值）
C_OUR   = "#E64B35"     # 鲜艳橙红（本文最优结果：JLGA / SCC）
C_WRONG = "#7E22CE"     # 鲜明深紫（传统方法误关联输出）
C_L1    = "#2B83BA"     # 亮钴蓝（链路 1 单源滤波）
C_L2    = "#00A087"     # 翠青绿（链路 2 单源滤波）
C_RAW   = "#94A3B8"     # 浅冷灰（未配准原始量测）
C_REG1  = "#6BAED6"     # 浅天蓝（链路 1 配准量测）
C_REG2  = "#66C2A5"     # 浅薄荷绿（链路 2 配准量测）
C_BAND  = "#F1F5F9"     # 极浅灰蓝共视带


def haversine_km(lon1, lat1, lon2, lat2):
    dx = (lon1 - lon2) * 111.32 * np.cos(np.radians(lat2))
    dy = (lat1 - lat2) * 110.57
    return np.hypot(dx, dy)


def draw_true_covis_band(ax, lon_min, lon_max, alpha=0.85):
    """按单接收站 Rx(92.50E, 31.45N) 真实双波束边界(83.53±7.5°, 92.73±7.5°)绘制倾斜扇形共视区。"""
    rx_lon, rx_lat = 92.50, 31.45
    lons = np.linspace(lon_min - 0.2, lon_max + 0.2, 80)
    lat_s, lat_n = [], []
    p1 = np.radians(rx_lat)
    for lo in lons:
        dl = np.radians(lo - rx_lon)
        # 球面初始方位角反求：对每个经度在 [27, 35] 上精确插值找 az=91.03°(南界) 与 az=85.23°(北界)
        grid = np.linspace(27.0, 35.0, 401)
        p2 = np.radians(grid)
        y = np.sin(dl) * np.cos(p2)
        x = np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(dl)
        az = (np.degrees(np.arctan2(y, x)) + 360.0) % 360.0
        # az 随纬度升高而减小，故反转后插值
        lat_s.append(float(np.interp(91.03, az[::-1], grid[::-1])))
        lat_n.append(float(np.interp(85.23, az[::-1], grid[::-1])))
    ax.fill_between(lons, lat_s, lat_n, color=C_BAND, alpha=alpha, zorder=0)
    ax.plot(lons, lat_s, color="#94A3B8", ls="--", lw=0.75, zorder=1)
    ax.plot(lons, lat_n, color="#94A3B8", ls="--", lw=0.75, zorder=1)


def plot_ch5_assoc_compare():
    df = pd.read_csv(DATA5)
    meta = json.loads(META5.read_text(encoding="utf-8"))

    # 限定到目标 A/B 均在视野内的主区段
    mA = df.truthA_lon.notna() & (df.truthA_lat >= 28.0) & (df.truthA_lat <= 34.0)
    mB = df.truthB_lon.notna() & (df.truthB_lat >= 28.0) & (df.truthB_lat <= 34.0)
    gA = df[mA]
    gB = df[mB]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.8), sharex=True, sharey=True)

    for ax in (ax1, ax2):
        ax.axhspan(30.36, 31.64, color=C_BAND, alpha=0.85, zorder=0)
        ax.axhline(30.36, color="#94A3B8", ls="--", lw=0.75, zorder=1)
        ax.axhline(31.64, color="#94A3B8", ls="--", lw=0.75, zorder=1)
        # 干扰目标 B 真值
        ax.plot(gB.truthB_lon, gB.truthB_lat, color="#9CA3AF", ls="-.", lw=1.2, zorder=2, label="交叉干扰目标真值")
        # 目标 A 真值
        ax.plot(gA.truthA_lon, gA.truthA_lat, color=C_TRUTH, ls="-", lw=1.4, zorder=4, label="目标真值")
        # 链路 1 局部航迹（目标 A）
        f1 = gA[gA.f1A_lon.notna()]
        ax.plot(f1.f1A_lon, f1.f1A_lat, color=C_L1, ls="--", lw=1.15, alpha=0.82, zorder=3, label="链路 1 局部航迹")

    # 左图 (a): Sequential 误关联（错配干扰目标 B 的链路 2 局部航迹）
    f2B = gB[gB.f2B_lon.notna()]
    ax1.plot(f2B.f2B_lon, f2B.f2B_lat, color=C_L2, ls="-.", lw=1.15, alpha=0.85, zorder=3, label="链路 2 局部航迹（误配干扰源）")
    bw = df[df.base_wrong == 1]
    b_all = df[df.base_lon.notna() & (df.base_lat >= 28.0) & (df.base_lat <= 34.0)]
    ax1.plot(b_all.base_lon, b_all.base_lat, color=C_WRONG, ls="-", lw=1.1, alpha=0.40, zorder=5)
    ax1.plot(bw.base_lon, bw.base_lat, color=C_WRONG, ls="-", lw=1.5, zorder=6, label="序贯法误关联融合输出")
    ax1.scatter(bw.base_lon, bw.base_lat, s=11, color=C_WRONG, zorder=7)

    # 右图 (b): JLGA 正确关联（准确匹配目标 A 的链路 2 局部航迹）
    f2A = gA[gA.f2A_lon.notna()]
    ax2.plot(f2A.f2A_lon, f2A.f2A_lat, color=C_L2, ls="-.", lw=1.15, alpha=0.85, zorder=3, label="链路 2 局部航迹（同源目标）")
    j_all = df[df.jlga_lon.notna() & (df.jlga_lat >= 28.0) & (df.jlga_lat <= 34.0)]
    j_dual = df[df.jlga_nsrc == 2]
    ax2.plot(j_all.jlga_lon, j_all.jlga_lat, color=C_OUR, ls="-", lw=1.1, alpha=0.40, zorder=5)
    ax2.plot(j_dual.jlga_lon, j_dual.jlga_lat, color=C_OUR, ls="-", lw=1.5, zorder=6, label="JLGA 正确关联融合输出")
    ax2.scatter(j_dual.jlga_lon, j_dual.jlga_lat, s=11, color=C_OUR, zorder=7)

    ax1.set_xlim(106.0, 108.8)
    ax1.set_ylim(28.2, 33.8)
    for ax in (ax1, ax2):
        ax.set_xlabel("经度 / °E")
        ax.grid(ls=":", color="#CBD5E1", alpha=0.8)
        ax.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.92, fontsize=8.3)
    ax1.set_ylabel("纬度 / °N")

    ax1.text(0.5, -0.17, "(a) 传统序贯法（跨目标误关联导致融合拉偏）",
             transform=ax1.transAxes, ha="center", va="top", fontsize=10.5)
    ax2.text(0.5, -0.17, "(b) 本文 JLGA 方法（准确关联并紧贴真值）",
             transform=ax2.transAxes, ha="center", va="top", fontsize=10.5)

    fig.tight_layout(w_pad=1.8)
    fig.subplots_adjust(bottom=0.18)
    out = OUT_DIR / "ch5_assoc_compare_preview.png"
    fig.savefig(out, dpi=260, facecolor="white")
    plt.close(fig)
    print(f"[OK] saved {out} (S3 seed={meta['seed']}, wrong_frames={meta['n_wrong_frames']}, max_err={meta['max_err_km']:.1f} km)")


def plot_ch6_fullchain(include_unreg: bool, target_id: int = 42):
    df = pd.read_csv(DATA6)
    g = df[df.target == target_id].sort_values("frame").copy()
    vis = g[(g.geo1 == 1) | (g.geo2 == 1)].copy()
    t0 = vis.time_sec.iloc[0]
    vis["t_min"] = (vis.time_sec - t0) / 60.0

    # 计算各阶段瞬时位置误差（km）
    e_raw1 = haversine_km(vis.raw1_lon, vis.raw1_lat, vis.truth_lon, vis.truth_lat)
    e_raw2 = haversine_km(vis.raw2_lon, vis.raw2_lat, vis.truth_lon, vis.truth_lat)
    e_reg1 = haversine_km(vis.reg1_lon, vis.reg1_lat, vis.truth_lon, vis.truth_lat)
    e_reg2 = haversine_km(vis.reg2_lon, vis.reg2_lat, vis.truth_lon, vis.truth_lat)
    e_f1 = haversine_km(vis.f1_lon, vis.f1_lat, vis.truth_lon, vis.truth_lat)
    e_f2 = haversine_km(vis.f2_lon, vis.f2_lat, vis.truth_lon, vis.truth_lat)
    e_sys = haversine_km(vis.sys_lon, vis.sys_lat, vis.truth_lon, vis.truth_lat)

    fig = plt.figure(figsize=(11.6, 5.4))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.32, 1.0], height_ratios=[2.3, 1.0],
                          wspace=0.22, hspace=0.34)
    ax_map = fig.add_subplot(gs[:, 0])
    ax_err = fig.add_subplot(gs[0, 1])
    ax_bar = fig.add_subplot(gs[1, 1], sharex=ax_err)

    # ---------- 左主图：全链路阶段叠加地图（真实倾斜扇形共视区） ----------
    lons_t = vis.truth_lon.values
    lats_t = vis.truth_lat.values
    if include_unreg:
        xmin = min(lons_t.min() - 1.35, vis.raw1_lon.min() - 0.15)
        xmax = max(lons_t.max() + 1.35, vis.raw2_lon.max() + 0.15)
        ymin = min(lats_t.min() - 0.45, vis.raw1_lat.min() - 0.15)
        ymax = max(lats_t.max() + 0.45, vis.raw2_lat.max() + 0.15)
    else:
        xmin, xmax = lons_t.min() - 0.85, lons_t.max() + 0.85
        ymin, ymax = lats_t.min() - 0.30, lats_t.max() + 0.30
    draw_true_covis_band(ax_map, xmin, xmax, alpha=0.90)

    if include_unreg:
        r1 = vis[vis.raw1_lon.notna()]
        r2 = vis[vis.raw2_lon.notna()]
        ax_map.scatter(r1.raw1_lon, r1.raw1_lat, s=15, marker="x", color="#94A3B8",
                       alpha=0.50, lw=0.9, zorder=2, label="未配准原始量测（链路 1/2）")
        ax_map.scatter(r2.raw2_lon, r2.raw2_lat, s=15, marker="x", color="#94A3B8",
                       alpha=0.50, lw=0.9, zorder=2)

    g1 = vis[vis.reg1_lon.notna()]
    g2 = vis[vis.reg2_lon.notna()]
    ax_map.scatter(g1.reg1_lon, g1.reg1_lat, s=14, facecolors="none", edgecolors=C_REG1,
                   lw=0.85, alpha=0.65, zorder=3, label="配准后原始量测（链路 1）")
    ax_map.scatter(g2.reg2_lon, g2.reg2_lat, s=14, facecolors="none", edgecolors=C_REG2,
                   lw=0.85, alpha=0.65, zorder=3, label="配准后原始量测（链路 2）")

    f1 = vis[vis.f1_lon.notna()]
    f2 = vis[vis.f2_lon.notna()]
    ax_map.plot(f1.f1_lon, f1.f1_lat, "--", color=C_L1, lw=1.25, alpha=0.90, zorder=4, label="链路 1 单源滤波（BA-IMM）")
    ax_map.plot(f2.f2_lon, f2.f2_lat, "-.", color=C_L2, lw=1.25, alpha=0.90, zorder=4, label="链路 2 单源滤波（BA-IMM）")

    # 系统输出：与其它曲线保持同样纤细，以鲜艳橙红色突出
    sys_all = vis[vis.sys_lon.notna()]
    sys_dual = vis[vis.n_sources == 2]
    ax_map.plot(sys_all.sys_lon, sys_all.sys_lat, "-", color=C_OUR, lw=1.25, alpha=0.50, zorder=5)
    ax_map.plot(sys_dual.sys_lon, sys_dual.sys_lat, "-", color=C_OUR, lw=1.55, zorder=7, label="双源融合系统航迹（JLGA+SCC）")

    # ADS-B 真值
    ax_map.plot(vis.truth_lon, vis.truth_lat, "-", color=C_TRUTH, lw=1.35, zorder=6, label="ADS-B 真实航迹")

    ax_map.set_xlim(xmin, xmax)
    ax_map.set_ylim(ymin, ymax)

    ax_map.set_xlabel("经度 / °E")
    ax_map.set_ylabel("纬度 / °N")
    ax_map.grid(ls=":", color="#CBD5E1", alpha=0.8)
    ax_map.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.94, fontsize=7.8)

    # 共视融合段局部放大窗（放右下纯白空区，绝不遮挡任何航迹）
    if len(sys_dual) >= 5:
        axins = inset_axes(ax_map, width="40%", height="38%", loc="lower right", borderpad=1.0)
        x1, x2 = sys_dual.truth_lon.min() - 0.22, sys_dual.truth_lon.max() + 0.22
        y1, y2 = sys_dual.truth_lat.min() - 0.14, sys_dual.truth_lat.max() + 0.14
        draw_true_covis_band(axins, x1, x2, alpha=0.75)
        axins.scatter(g1.reg1_lon, g1.reg1_lat, s=13, facecolors="none", edgecolors=C_REG1, lw=0.8, alpha=0.65, zorder=2)
        axins.scatter(g2.reg2_lon, g2.reg2_lat, s=13, facecolors="none", edgecolors=C_REG2, lw=0.8, alpha=0.65, zorder=2)
        axins.plot(f1.f1_lon, f1.f1_lat, "--", color=C_L1, lw=1.25, alpha=0.9, zorder=3)
        axins.plot(f2.f2_lon, f2.f2_lat, "-.", color=C_L2, lw=1.25, alpha=0.9, zorder=3)
        axins.plot(vis.truth_lon, vis.truth_lat, "-", color=C_TRUTH, lw=1.35, zorder=5)
        axins.plot(sys_dual.sys_lon, sys_dual.sys_lat, "-", color=C_OUR, lw=1.55, zorder=6)
        axins.set_xlim(x1, x2)
        axins.set_ylim(y1, y2)
        axins.set_xticks([])
        axins.set_yticks([])
        for sp in axins.spines.values():
            sp.set_visible(True)
            sp.set_edgecolor("#475569")
            sp.set_linewidth(0.85)
        mark_inset(ax_map, axins, loc1=1, loc2=3, fc="none", ec="#64748B", lw=0.75, ls="--")

    # ---------- 右上：各阶段瞬时位置误差时序 ----------
    if len(sys_dual) > 0:
        ax_err.axvspan(sys_dual.t_min.min(), sys_dual.t_min.max(), color=C_BAND, alpha=0.9, zorder=0)
    if include_unreg:
        ax_err.scatter(vis.t_min, e_raw1, s=10, marker="x", color="#94A3B8", alpha=0.55, label="未配准量测")
        ax_err.scatter(vis.t_min, e_raw2, s=10, marker="x", color="#94A3B8", alpha=0.55)
    ax_err.scatter(vis.t_min, e_reg1, s=11, facecolors="none", edgecolors=C_REG1, lw=0.8, alpha=0.7, label="配准后量测")
    ax_err.scatter(vis.t_min, e_reg2, s=11, facecolors="none", edgecolors=C_REG2, lw=0.8, alpha=0.7)
    ax_err.plot(vis.t_min, e_f1, "--", color=C_L1, lw=1.15, alpha=0.85, label="链路 1 滤波")
    ax_err.plot(vis.t_min, e_f2, "-.", color=C_L2, lw=1.15, alpha=0.85, label="链路 2 滤波")
    ax_err.plot(vis.t_min, e_sys, "-", color=C_OUR, lw=1.5, zorder=5, label="系统输出")
    ax_err.set_ylabel("位置误差 / km")
    ax_err.set_ylim(0, 140 if include_unreg else 65)
    ax_err.grid(ls=":", color="#CBD5E1", alpha=0.8)
    ax_err.legend(loc="upper right", ncol=2, frameon=True, facecolor="white", framealpha=0.9, fontsize=7.6)

    # ---------- 右下：视场覆盖与单/双源接力条 ----------
    def draw_bars(ax, tvals, mask, y, color):
        idx = np.where(mask)[0]
        if len(idx) == 0:
            return
        splits = np.where(np.diff(idx) > 1)[0] + 1
        for seg in np.split(idx, splits):
            t_start = tvals[seg[0]]
            t_dur = max(0.5, tvals[seg[-1]] - t_start + 0.5)
            ax.barh(y, t_dur, left=t_start, height=0.55, color=color, alpha=0.92)

    tv = vis.t_min.values
    draw_bars(ax_bar, tv, vis.geo1.values == 1, 3, C_L1)
    draw_bars(ax_bar, tv, vis.geo2.values == 1, 2, C_L2)
    draw_bars(ax_bar, tv, vis.n_sources.values == 1, 1, "#94A3B8")
    draw_bars(ax_bar, tv, vis.n_sources.values == 2, 0, C_OUR)
    ax_bar.set_yticks([0, 1, 2, 3])
    ax_bar.set_yticklabels(["双源融合", "单源维持", "链路 2 视场", "链路 1 视场"], fontsize=8.5)
    ax_bar.set_xlabel("进入覆盖并集后的时间 / min")
    ax_bar.grid(axis="x", ls=":", color="#CBD5E1", alpha=0.8)

    tag = "5stage" if include_unreg else "4stage"
    ax_map.text(0.5, -0.13, f"(a) 全链路处理空间轨迹递进对比（{'五阶段' if include_unreg else '四阶段'}）",
                transform=ax_map.transAxes, ha="center", va="top", fontsize=10.2)
    ax_bar.text(0.5, -0.45, "(b) 各阶段位置误差时序与视场接力",
                transform=ax_bar.transAxes, ha="center", va="top", fontsize=10.2)

    fig.subplots_adjust(left=0.07, right=0.97, top=0.96, bottom=0.14)
    out = OUT_DIR / f"ch6_fullchain_{tag}_preview.png"
    fig.savefig(out, dpi=260, facecolor="white")
    plt.close(fig)
    print(f"[OK] saved {out} (target=#{target_id}, n_dual={len(sys_dual)})")


if __name__ == "__main__":
    plot_ch5_assoc_compare()
    plot_ch6_fullchain(include_unreg=False, target_id=42)
    plot_ch6_fullchain(include_unreg=True, target_id=42)
