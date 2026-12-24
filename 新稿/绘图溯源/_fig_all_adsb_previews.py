# -*- coding: utf-8 -*-
"""生成全部基于真实民航 ADS-B 航迹的高清预览图到 scratch/demo_previews/：
  1) ch4_adsb_filter_closeup_preview.png     — 第4章：真实 ADS-B (T06677) 原始震荡 -> CV-UKF -> Std-IMM -> BA-IMM 空间特写
  2) ch5_s4_adsb_case1_seq_preview.png       — 第5章：S4 真实 ADS-B 目标 #28，序贯法误关联 vs JLGA
  3) ch5_s4_adsb_case2_mewf_preview.png      — 第5章：S4 真实 ADS-B 目标 #14，MEWF 误关联 vs JLGA
  4) ch5_s4_adsb_case3_nn_preview.png        — 第5章：S4 真实 ADS-B 目标 #58，最近邻误关联 vs JLGA
  5) ch6_65_4fusion_spatial_preview.png      — 第6章 6.5节：近共视真实 ADS-B 目标 #28，链路1/2 vs SCC/CI/FCI 空间对比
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
D4 = HERE / "数据" / "第四章" / "rsm_results" / "demo_A1_T06677_R1.csv"
D5_DIR = HERE / "数据" / "第五章"
D65 = HERE / "数据" / "第六章" / "demo_65_4fusion_tracks.csv"
OUT_DIR = Path(r"C:\Users\rendong\.gemini\antigravity\brain\2cdd2cd5-035d-4aaf-b894-fec48353f555\scratch\demo_previews")
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"],
    "font.size": 10,
    "axes.unicode_minus": False,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

C_TRUTH = "#111111"     # 纯黑（ADS-B 真值）
C_OUR   = "#E64B35"     # 鲜艳橙红（本文最优结果）
C_WRONG = "#7E22CE"     # 鲜明深紫（传统方法误关联/CI）
C_L1    = "#2B83BA"     # 亮钴蓝（链路 1）
C_L2    = "#00A087"     # 翠青绿（链路 2）
C_RAW   = "#94A3B8"     # 浅冷灰（原始量测）
C_CI    = "#7E22CE"     # 鲜明紫（CI 融合）
C_FCI   = "#00A087"     # 翠青绿（FCI 融合）
C_BAND  = "#F1F5F9"     # 极浅灰蓝共视带


def err_km(lo, la, tlo, tla):
    return np.hypot((lo - tlo) * 111.32 * np.cos(np.radians(tla)), (la - tla) * 110.57)


def draw_true_covis_band(ax, lon_min, lon_max, alpha=0.88):
    """按单接收站 Rx(92.50E, 31.45N) 真实双波束边界(83.53±7.5°, 92.73±7.5°)绘制倾斜扇形共视区。"""
    rx_lon, rx_lat = 92.50, 31.45
    lons = np.linspace(lon_min - 0.2, lon_max + 0.2, 80)
    lat_s, lat_n = [], []
    p1 = np.radians(rx_lat)
    for lo in lons:
        dl = np.radians(lo - rx_lon)
        grid = np.linspace(27.0, 35.0, 401)
        p2 = np.radians(grid)
        y = np.sin(dl) * np.cos(p2)
        x = np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(dl)
        az = (np.degrees(np.arctan2(y, x)) + 360.0) % 360.0
        lat_s.append(float(np.interp(91.03, az[::-1], grid[::-1])))
        lat_n.append(float(np.interp(85.23, az[::-1], grid[::-1])))
    ax.fill_between(lons, lat_s, lat_n, color=C_BAND, alpha=alpha, zorder=0)
    ax.plot(lons, lat_s, color="#94A3B8", ls="--", lw=0.75, zorder=1)
    ax.plot(lons, lat_n, color="#94A3B8", ls="--", lw=0.75, zorder=1)


def plot_ch4_adsb_closeup():
    df = pd.read_csv(D4)
    # 判断列名（BA-IMM 列可能是 ba_lon 或 rsm_lon）
    ba_lo_col = "ba_lon" if "ba_lon" in df.columns else ("rsm_lon" if "rsm_lon" in df.columns else "baimm_lon")
    ba_la_col = ba_lo_col.replace("_lon", "_lat")
    ba_er_col = ba_lo_col.replace("_lon", "_err_km")

    fig = plt.figure(figsize=(11.2, 5.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.22)
    ax = fig.add_subplot(gs[0, 0])
    axe = fig.add_subplot(gs[0, 1])

    # 原始逐点量测（仅命中帧）
    hits = df[df.raw_lon.notna()]
    ax.scatter(hits.raw_lon, hits.raw_lat, s=20, facecolors="none", edgecolors="#94A3B8",
               lw=0.95, alpha=0.80, zorder=2, label="原始逐点量测")
    ax.plot(df.cv_lon, df.cv_lat, ":", color="#7E22CE", lw=1.3, alpha=0.85, zorder=3, label="CV-UKF")
    ax.plot(df.std_lon, df.std_lat, "--", color=C_L1, lw=1.3, alpha=0.88, zorder=4, label="Std-IMM")
    ax.plot(df.ref_lon, df.ref_lat, "-", color=C_TRUTH, lw=1.35, zorder=5, label="ADS-B 真实航迹")
    ax.plot(df[ba_lo_col], df[ba_la_col], "-", color=C_OUR, lw=1.5, zorder=6, label="BA-IMM（本文）")

    ax.set_xlim(df.ref_lon.min() - 0.55, df.ref_lon.max() + 0.55)
    ax.set_ylim(df.ref_lat.min() - 0.25, df.ref_lat.max() + 0.25)
    ax.set_xlabel("经度 / °E")
    ax.set_ylabel("纬度 / °N")
    ax.grid(ls=":", color="#CBD5E1", alpha=0.8)
    ax.legend(loc="lower left", frameon=True, facecolor="white", framealpha=0.94, fontsize=8.5)

    # 聚焦到 32.1-32.8°N 最急转弯拐角，放右下角纯白区
    turn_df = df[(df.ref_lat >= 32.1) & (df.ref_lat <= 32.9)]
    if len(turn_df) >= 4:
        axins = inset_axes(ax, width="42%", height="40%", loc="lower right", borderpad=1.0)
        axins.scatter(hits.raw_lon, hits.raw_lat, s=16, facecolors="none", edgecolors="#94A3B8", lw=0.85, alpha=0.75, zorder=2)
        axins.plot(df.cv_lon, df.cv_lat, ":", color="#7E22CE", lw=1.3, zorder=3)
        axins.plot(df.std_lon, df.std_lat, "--", color=C_L1, lw=1.3, zorder=4)
        axins.plot(df.ref_lon, df.ref_lat, "-", color=C_TRUTH, lw=1.35, zorder=5)
        axins.plot(df[ba_lo_col], df[ba_la_col], "-", color=C_OUR, lw=1.5, zorder=6)
        axins.set_xlim(turn_df.ref_lon.min() - 0.18, turn_df.ref_lon.max() + 0.18)
        axins.set_ylim(turn_df.ref_lat.min() - 0.12, turn_df.ref_lat.max() + 0.12)
        axins.set_xticks([]); axins.set_yticks([])
        for sp in axins.spines.values():
            sp.set_visible(True); sp.set_edgecolor("#475569"); sp.set_linewidth(0.85)
        mark_inset(ax, axins, loc1=1, loc2=2, fc="none", ec="#64748B", lw=0.75, ls="--")

    # 右图：瞬时误差对比
    t_min = df.elapsed_sec / 60.0
    axe.scatter(t_min, df.raw_err_km, s=15, facecolors="none", edgecolors="#94A3B8", lw=0.9, alpha=0.8, label="原始逐点误差")
    axe.plot(t_min, df.cv_err_km, ":", color="#7E22CE", lw=1.3, label="CV-UKF")
    axe.plot(t_min, df.std_err_km, "--", color=C_L1, lw=1.3, label="Std-IMM")
    axe.plot(t_min, df[ba_er_col], "-", color=C_OUR, lw=1.5, zorder=5, label="BA-IMM（本文）")
    axe.set_xlabel("跟踪时间 / min")
    axe.set_ylabel("位置误差 / km")
    axe.set_ylim(0, min(65, max(55, df.raw_err_km.max() * 1.05)))
    axe.grid(ls=":", color="#CBD5E1", alpha=0.8)
    axe.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.94, fontsize=8.5)

    ax.text(0.5, -0.15, "(a) 真实 ADS-B 转弯航迹（T06677）空间滤波对比", transform=ax.transAxes, ha="center", va="top", fontsize=10.3)
    axe.text(0.5, -0.15, "(b) 原始逐点量测与各滤波算法瞬时位置误差", transform=axe.transAxes, ha="center", va="top", fontsize=10.3)
    fig.subplots_adjust(left=0.07, right=0.97, top=0.95, bottom=0.16)
    out = OUT_DIR / "ch4_adsb_filter_closeup_preview.png"
    fig.savefig(out, dpi=260, facecolor="white")
    plt.close(fig)
    print(f"[OK] saved {out}")


def plot_ch5_s4_case(csv_p: Path, meta: dict, out_name: str):
    df = pd.read_csv(csv_p)
    m_cn = {"sequential": "序贯法（Sequential）", "mewf": "多证据法（MEWF）",
            "dualgate": "双门限法（DualGate）", "nn": "最近邻法（NN）"}[meta["method"]]

    gA = df[df.truthA_lon.notna()]
    gB = df[df.truthB_lon.notna()]
    bw = df[df.base_wrong == 1]
    j_dual = df[df.jlga_nsrc == 2]

    pts_lo = pd.concat([gA.truthA_lon, bw.base_lon, j_dual.jlga_lon]).dropna()
    pts_la = pd.concat([gA.truthA_lat, bw.base_lat, j_dual.jlga_lat]).dropna()
    pad_lo = max(0.35, (pts_lo.max() - pts_lo.min()) * 0.22)
    pad_la = max(0.30, (pts_la.max() - pts_la.min()) * 0.10)
    xmin, xmax = pts_lo.min() - pad_lo, pts_lo.max() + pad_lo
    ymin, ymax = max(27.8, pts_la.min() - pad_la), min(34.2, pts_la.max() + pad_la)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.9), sharex=True, sharey=True)

    for ax in (ax1, ax2):
        draw_true_covis_band(ax, xmin, xmax, alpha=0.88)
        ax.plot(gB.truthB_lon, gB.truthB_lat, color="#9CA3AF", ls="-.", lw=1.15, zorder=2, label="邻近干扰目标真值")
        ax.plot(gA.truthA_lon, gA.truthA_lat, color=C_TRUTH, ls="-", lw=1.35, zorder=4, label="目标 ADS-B 真值")
        f1 = df[df.f1A_lon.notna()]
        ax.plot(f1.f1A_lon, f1.f1A_lat, color=C_L1, ls="--", lw=1.15, alpha=0.82, zorder=3, label="链路 1 局部航迹")

    # (a) 传统基线误关联
    f2B = df[df.f2B_lon.notna()]
    ax1.plot(f2B.f2B_lon, f2B.f2B_lat, color=C_L2, ls="-.", lw=1.15, alpha=0.85, zorder=3, label="链路 2 局部航迹（误配目标）")
    b_all = df[df.base_lon.notna()]
    ax1.plot(b_all.base_lon, b_all.base_lat, color=C_WRONG, ls="-", lw=1.1, alpha=0.38, zorder=5)
    ax1.plot(bw.base_lon, bw.base_lat, color=C_WRONG, ls="-", lw=1.5, zorder=6, label=f"{m_cn}误关联融合输出")
    ax1.scatter(bw.base_lon, bw.base_lat, s=11, color=C_WRONG, zorder=7)

    # (b) 本文 JLGA 正确关联
    f2A = df[df.f2A_lon.notna()]
    ax2.plot(f2A.f2A_lon, f2A.f2A_lat, color=C_L2, ls="-.", lw=1.15, alpha=0.85, zorder=3, label="链路 2 局部航迹（同源目标）")
    j_all = df[df.jlga_lon.notna()]
    ax2.plot(j_all.jlga_lon, j_all.jlga_lat, color=C_OUR, ls="-", lw=1.1, alpha=0.38, zorder=5)
    ax2.plot(j_dual.jlga_lon, j_dual.jlga_lat, color=C_OUR, ls="-", lw=1.5, zorder=6, label="JLGA 正确关联融合输出")
    ax2.scatter(j_dual.jlga_lon, j_dual.jlga_lat, s=11, color=C_OUR, zorder=7)

    ax1.set_xlim(xmin, xmax)
    ax1.set_ylim(ymin, ymax)

    for ax in (ax1, ax2):
        ax.set_xlabel("经度 / °E")
        ax.grid(ls=":", color="#CBD5E1", alpha=0.8)
        ax.legend(loc="best", frameon=True, facecolor="white", framealpha=0.93, fontsize=8.0)
    ax1.set_ylabel("纬度 / °N")

    ax1.text(0.5, -0.17, f"(a) {m_cn}（真实 ADS-B 误关联拉偏）", transform=ax1.transAxes, ha="center", va="top", fontsize=10.2)
    ax2.text(0.5, -0.17, "(b) 本文 JLGA 方法（准确关联并紧贴真值）", transform=ax2.transAxes, ha="center", va="top", fontsize=10.2)

    fig.tight_layout(w_pad=1.8)
    fig.subplots_adjust(bottom=0.18)
    out = OUT_DIR / out_name
    fig.savefig(out, dpi=260, facecolor="white")
    plt.close(fig)
    print(f"[OK] saved {out}")


def plot_ch6_65_4fusion(target_id: int = 28):
    df = pd.read_csv(D65)
    g = df[df.target == target_id].sort_values("frame").copy()
    d = g[g.n_sources == 2].copy()
    t0 = d.time_sec.iloc[0]
    d["t_min"] = (d.time_sec - t0) / 60.0

    fig = plt.figure(figsize=(11.4, 5.1))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.22)
    ax = fig.add_subplot(gs[0, 0])
    axe = fig.add_subplot(gs[0, 1])

    # 配准后量测散点
    r1 = d[d.reg1_lon.notna()]; r2 = d[d.reg2_lon.notna()]
    ax.scatter(r1.reg1_lon, r1.reg1_lat, s=14, facecolors="none", edgecolors="#6BAED6", lw=0.8, alpha=0.62, zorder=1, label="配准后量测（链路 1/2）")
    ax.scatter(r2.reg2_lon, r2.reg2_lat, s=14, facecolors="none", edgecolors="#66C2A5", lw=0.8, alpha=0.62, zorder=1)
    # 单源局部滤波（统一细线，色相清晰拉开）
    ax.plot(d.f1_lon, d.f1_lat, "--", color=C_L1, lw=1.15, alpha=0.85, zorder=2, label="链路 1 单源滤波")
    ax.plot(d.f2_lon, d.f2_lat, "-.", color="#CA8A04", lw=1.15, alpha=0.85, zorder=2, label="链路 2 单源滤波")
    # 三种代表融合（统一纤细，鲜艳橙红突出 SCC）
    ax.plot(d.ci_lon, d.ci_lat, ":", color=C_CI, lw=1.35, zorder=4, label="CI 融合")
    ax.plot(d.fci_lon, d.fci_lat, "--", color=C_FCI, lw=1.35, zorder=4, label="FCI 融合")
    ax.plot(d.truth_lon, d.truth_lat, "-", color=C_TRUTH, lw=1.35, zorder=5, label="ADS-B 真实航迹")
    ax.plot(d.scc_lon, d.scc_lat, "-", color=C_OUR, lw=1.50, zorder=6, label="SCC 融合（最优）")

    pad_lo = max(0.35, (d.truth_lon.max() - d.truth_lon.min()) * 0.25)
    pad_la = max(0.25, (d.truth_lat.max() - d.truth_lat.min()) * 0.15)
    ax.set_xlim(d.truth_lon.min() - pad_lo, d.truth_lon.max() + pad_lo)
    ax.set_ylim(d.truth_lat.min() - pad_la, d.truth_lat.max() + pad_la)
    ax.set_xlabel("经度 / °E")
    ax.set_ylabel("纬度 / °N")
    ax.grid(ls=":", color="#CBD5E1", alpha=0.8)
    ax.legend(loc="best", frameon=True, facecolor="white", framealpha=0.94, fontsize=8.0)

    # 右图：各方法瞬时位置误差对比
    e1 = err_km(d.f1_lon, d.f1_lat, d.truth_lon, d.truth_lat)
    e2 = err_km(d.f2_lon, d.f2_lat, d.truth_lon, d.truth_lat)
    escc = err_km(d.scc_lon, d.scc_lat, d.truth_lon, d.truth_lat)
    eci = err_km(d.ci_lon, d.ci_lat, d.truth_lon, d.truth_lat)
    efci = err_km(d.fci_lon, d.fci_lat, d.truth_lon, d.truth_lat)

    axe.plot(d.t_min, e1, "--", color=C_L1, lw=1.1, alpha=0.82, label=f"链路 1 滤波（{np.sqrt(np.mean(e1**2)):.1f} km）")
    axe.plot(d.t_min, e2, "-.", color="#CA8A04", lw=1.1, alpha=0.82, label=f"链路 2 滤波（{np.sqrt(np.mean(e2**2)):.1f} km）")
    axe.plot(d.t_min, eci, ":", color=C_CI, lw=1.35, label=f"CI 融合（{np.sqrt(np.mean(eci**2)):.1f} km）")
    axe.plot(d.t_min, efci, "--", color=C_FCI, lw=1.35, label=f"FCI 融合（{np.sqrt(np.mean(efci**2)):.1f} km）")
    axe.plot(d.t_min, escc, "-", color=C_OUR, lw=1.55, zorder=5, label=f"SCC 融合（{np.sqrt(np.mean(escc**2)):.1f} km）")
    axe.set_xlabel("共视跟踪时间 / min")
    axe.set_ylabel("位置误差 / km")
    axe.set_ylim(0, max(38, float(np.nanmax([e1.max(), e2.max()])) * 1.12))
    axe.grid(ls=":", color="#CBD5E1", alpha=0.8)
    axe.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.94, fontsize=8.0)

    ax.text(0.5, -0.15, "(a) 近共视真实 ADS-B 航迹多算法融合空间对比", transform=ax.transAxes, ha="center", va="top", fontsize=10.2)
    axe.text(0.5, -0.15, "(b) 单源滤波与各融合算法瞬时位置误差对比", transform=axe.transAxes, ha="center", va="top", fontsize=10.2)
    fig.subplots_adjust(left=0.07, right=0.97, top=0.95, bottom=0.16)
    out = OUT_DIR / "ch6_65_4fusion_spatial_preview.png"
    fig.savefig(out, dpi=260, facecolor="white")
    plt.close(fig)
    print(f"[OK] saved {out}")


if __name__ == "__main__":
    plot_ch4_adsb_closeup()
    # 1) 保留震撼的 NN 真实案例（升级为真实倾斜扇形共视带）
    metas = json.loads((D5_DIR / "demo_s4_adsb_meta.json").read_text(encoding="utf-8"))
    if isinstance(metas, dict):
        metas = [metas]
    for m in metas:
        if m["method"] == "nn":
            plot_ch5_s4_case(D5_DIR / f"demo_s4_adsb_case{m['case_idx']}.csv", m,
                             "ch5_s4_adsb_case3_nn_preview.png")
    # 2) 渲染新筛出的高反差 Sequential / DualGate / MEWF 真实 ADS-B 案例
    hc_meta_p = D5_DIR / "demo_s4_hc_meta.json"
    if hc_meta_p.exists():
        hc = json.loads(hc_meta_p.read_text(encoding="utf-8"))
        for mname in ("sequential", "dualgate", "mewf"):
            info = hc.get(mname)
            if isinstance(info, dict) and info.get("tA"):
                plot_ch5_s4_case(D5_DIR / f"demo_s4_hc_{mname}.csv", info,
                                 f"ch5_s4_adsb_hc_{mname}_preview.png")
    plot_ch6_65_4fusion(target_id=28)
