# -*- coding: utf-8 -*-
"""全书表格配套学术极简可视化图表与真实 ADS-B 穿越接力图生成器。

全部数据 100% 直接读取自“数据/第三章～第六章”的 50 种子蒙特卡洛 CSV 快照：
  1) fig3_mc_crlb.png          — 表 3-1 下方：双链路三参数样本标准差 vs CRLB 理论下界
  2) fig4_3_sota_compare.png   — 表 4-2 下方：双链路 9 种滤波算法 RMSE 与 95% 椭圆覆盖率对比
  3) fig4_3b_ablation.png      — 表 4-3 下方：BA-IMM (A0->A3) 逐步消融精度与一致性改善
  4) fig5_2_window_tradeoff.png— 表 5-2 下方：固定 8 帧滑动窗口检出概率与最小分辨偏移折中
  5) fig5_2_method_compare.png — 表 5-4 下方：四类场景 5 种关联算法查准率、查全率与加权代价对比
  6) fig5_3_decompose.png      — 表 5-5 下方：JLGA (A0->A3) 逐步消融误关联数与加权代价对比
  7) fig6_2_fusion_compare.png — 表 6-2 下方：四种分布式融合算法定位误差、增益与一致性极简对比
  8) fig6_4_coverage_ceiling.png— 表 6-3 下方：四种穿越场景几何覆盖帧数与实际航迹延长比对比
  9) fig6_5_system_summary.png — 表 6-4 下方：63 段 ADS-B 全链路分段定位精度与持续跟踪统计对比
 10) fig6_7_adsb_relay2.png    — 6.6.3 节新增：真实 ADS-B 大跨度转弯穿越航迹 (#22) 在线接力示例
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2, ncx2, binom
from scipy.optimize import brentq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.axes_grid1.inset_locator import inset_axes, mark_inset

HERE = Path(__file__).resolve().parent
D3 = HERE / "数据" / "第三章"
D4 = HERE / "数据" / "第四章" / "rsm_results"
D5 = HERE / "数据" / "第五章"
D6 = HERE / "数据" / "第六章"
OUT = HERE.parent / "Pictures"
OUT.mkdir(parents=True, exist_ok=True)

# 统一极简学术排版与配色（无阴影斜线、无散点箱线混叠、无悬浮白底文本框）
plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"],
    "font.size": 9.8,
    "axes.unicode_minus": False,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#1F2937",
    "axes.linewidth": 0.85,
    "xtick.color": "#111827",
    "ytick.color": "#111827",
    "text.color": "#111827",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

C_OUR    = "#E64B35"   # 鲜艳珊瑚橙红（本文最优方法：BA-IMM / JLGA / SCC / 系统输出）
C_BLUE   = "#2B83BA"   # 学术钴蓝（链路 1 / 主对比项）
C_TEAL   = "#00A087"   # 学术青绿（链路 2 / 次优稳健项）
C_SLATE  = "#64748B"   # 中性深灰蓝
C_LIGHT  = "#CBD5E1"   # 浅冷灰（理论基准 / 基线对照）
C_MUTED  = "#94A3B8"   # 中灰
C_DARK   = "#1E293B"   # 墨黑深灰
C_PURPLE = "#7E22CE"   # 高区分紫
C_EDGE   = "#1F2937"
DPI      = 300


def clean_grid(ax, axis="y"):
    ax.grid(axis=axis, linestyle=":", color="#D1D5DB", linewidth=0.65, zorder=0)
    ax.set_axisbelow(True)


# ==============================================================================
# 1. 表 3-1 配套图：双链路三参数 50 种子样本标准差 vs CRLB 理论下界
# ==============================================================================
def plot_fig3_mc_crlb():
    df = pd.read_csv(D3 / "calibration_mc.csv")
    specs = [
        ("h_km",      "bound_h_km",      "标准差 / km", "(a) 等效虚高 h"),
        ("dR_km",     "bound_dR_km",     "标准差 / km", "(b) 距离零点偏置 ΔR"),
        ("dtheta_deg","bound_dtheta_deg","标准差 / (°)", "(c) 方位偏差 Δθ"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.3))
    x = np.arange(2)
    w = 0.30

    for ax, (col, bcol, ylab, subcap) in zip(axes, specs):
        stds, bnds = [], []
        for st in (1, 2):
            g = df[df["station"] == st]
            stds.append(float(g[col].std(ddof=1)))
            bnds.append(float(g[bcol].mean()))

        b1 = ax.bar(x - w / 2, bnds, w, color=C_LIGHT, edgecolor=C_EDGE, lw=0.75, label="CRLB 理论下界", zorder=3)
        b2 = ax.bar(x + w / 2, stds, w, color=C_BLUE,  edgecolor=C_EDGE, lw=0.75, label="50 种子样本标准差", zorder=3)

        ymax = max(max(stds), max(bnds)) * 1.26
        ax.set_ylim(0, ymax)
        ax.set_xticks(x, ["链路 1", "链路 2"])
        ax.set_ylabel(ylab)
        clean_grid(ax, "y")

        fmt = "{:.4f}" if "deg" in col else "{:.3f}"
        for bar in list(b1) + list(b2):
            v = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, v + ymax * 0.02,
                    fmt.format(v), ha="center", va="bottom", fontsize=8.0)

        ax.text(0.5, -0.22, subcap, transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.02),
               ncol=2, frameon=False, fontsize=9.2)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.86, bottom=0.22, wspace=0.30)
    fig.savefig(OUT / "fig3_mc_crlb.png", dpi=DPI)
    plt.close(fig)
    print("[OK] fig3_mc_crlb.png")


# ==============================================================================
# 2. 表 4-1 & 4-2 配套图：双链路 9 种单源滤波算法精度与一致性极简横向对比
# ==============================================================================
def plot_fig4_3_sota_compare():
    df = pd.read_csv(D4 / "ch4_single_mc.csv")
    order = ["Orig_IMM", "CV_UKF", "Bayes_ATPM", "Sit_ATPM", "IMM_CKF", "Std_IMM", "VB_IMM", "SAFE_IMM", "BA_IMM"]
    names = ["Orig-IMM", "CV-UKF", "Bayes-ATPM", "Sit-ATPM", "IMM-CKF", "Std-IMM", "VB-IMM", "SAFE-IMM", "BA-IMM（本文）"]

    g1 = df[df["station"] == 1].groupby("method")[["rmse_all_km", "rmse_turn_km", "pos_cov95"]].mean().loc[order]
    g2 = df[df["station"] == 2].groupby("method")[["rmse_all_km", "rmse_turn_km", "pos_cov95"]].mean().loc[order]

    fig, axes = plt.subplots(1, 3, figsize=(11.4, 4.3), sharey=True)
    y = np.arange(len(order))
    h = 0.34

    # (a) 链路 1 RMSE
    ax = axes[0]
    c_all1 = [C_OUR if m == "BA_IMM" else C_BLUE for m in order]
    c_trn1 = ["#F59E8B" if m == "BA_IMM" else C_LIGHT for m in order]
    b_all1 = ax.barh(y + h / 2, g1["rmse_all_km"], h, color=c_all1, edgecolor=C_EDGE, lw=0.65, zorder=3)
    ax.barh(y - h / 2, g1["rmse_turn_km"], h, color=c_trn1, edgecolor=C_EDGE, lw=0.65, zorder=3)
    ax.set_xlim(14.0, 17.6)
    ax.set_yticks(y, names)
    ax.invert_yaxis()
    ax.set_xlabel("位置 RMSE / km")
    clean_grid(ax, "x")
    for bar, m in zip(b_all1, order):
        v = bar.get_width()
        fw = "bold" if m == "BA_IMM" else "normal"
        col = C_OUR if m == "BA_IMM" else "#1E293B"
        ax.text(v + 0.06, bar.get_y() + bar.get_height() / 2, f"{v:.2f}",
                va="center", ha="left", fontsize=8.0, fontweight=fw, color=col)
    ax.text(0.5, -0.18, "(a) 链路 1 全帧与转弯段 RMSE", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    # (b) 链路 2 RMSE
    ax = axes[1]
    b_all2 = ax.barh(y + h / 2, g2["rmse_all_km"], h, color=c_all1, edgecolor=C_EDGE, lw=0.65, zorder=3)
    ax.barh(y - h / 2, g2["rmse_turn_km"], h, color=c_trn1, edgecolor=C_EDGE, lw=0.65, zorder=3)
    ax.set_xlim(20.5, 24.4)
    ax.set_xlabel("位置 RMSE / km")
    clean_grid(ax, "x")
    for bar, m in zip(b_all2, order):
        v = bar.get_width()
        fw = "bold" if m == "BA_IMM" else "normal"
        col = C_OUR if m == "BA_IMM" else "#1E293B"
        ax.text(v + 0.07, bar.get_y() + bar.get_height() / 2, f"{v:.2f}",
                va="center", ha="left", fontsize=8.0, fontweight=fw, color=col)
    ax.text(0.5, -0.18, "(b) 链路 2 全帧与转弯段 RMSE", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    # (c) 双链路 2D 95% 误差椭圆覆盖率
    ax = axes[2]
    c_cov1 = [C_OUR if m == "BA_IMM" else C_BLUE for m in order]
    c_cov2 = ["#F59E8B" if m == "BA_IMM" else C_TEAL for m in order]
    ax.barh(y + h / 2, g1["pos_cov95"] * 100.0, h, color=c_cov1, edgecolor=C_EDGE, lw=0.65, zorder=3)
    ax.barh(y - h / 2, g2["pos_cov95"] * 100.0, h, color=c_cov2, edgecolor=C_EDGE, lw=0.65, zorder=3)
    ax.axvline(95.0, color="#111827", ls="--", lw=0.95, zorder=4)
    ax.set_xlim(86.0, 96.8)
    ax.set_xlabel("2D 95% 误差椭圆覆盖率 / %")
    clean_grid(ax, "x")
    for i, m in enumerate(order):
        if m == "BA_IMM":
            v1 = g1.loc[m, "pos_cov95"] * 100.0
            v2 = g2.loc[m, "pos_cov95"] * 100.0
            ax.text(v2 - 0.18, y[i] - h / 2, f"{v2:.1f}%",
                    va="center", ha="right", fontsize=7.6, fontweight="bold", color="#111827", zorder=5)
            ax.text(v1 - 0.18, y[i] + h / 2, f"{v1:.1f}%",
                    va="center", ha="right", fontsize=7.6, fontweight="bold", color="white", zorder=5)
    ax.text(0.5, -0.18, "(c) 双链路 95% 椭圆覆盖率（虚线为 95%）", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    from matplotlib.patches import Patch
    leg = [
        Patch(facecolor=C_BLUE, edgecolor=C_EDGE, lw=0.65, label="对照算法（全帧 RMSE / 链路 1 覆盖率）"),
        Patch(facecolor=C_LIGHT, edgecolor=C_EDGE, lw=0.65, label="对照算法（转弯段 RMSE）"),
        Patch(facecolor=C_TEAL, edgecolor=C_EDGE, lw=0.65, label="对照算法（链路 2 覆盖率）"),
        Patch(facecolor=C_OUR, edgecolor=C_EDGE, lw=0.65, label="本文 BA-IMM"),
    ]
    fig.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.5, 1.01), ncol=4, frameon=False, fontsize=8.6)
    fig.subplots_adjust(left=0.11, right=0.98, top=0.88, bottom=0.18, wspace=0.14)
    fig.savefig(OUT / "fig4_3_sota_compare.png", dpi=DPI)
    plt.close(fig)
    print("[OK] fig4_3_sota_compare.png")


# ==============================================================================
# 3. 表 4-3 配套图：BA-IMM (A0 -> A3) 逐步消融图
# ==============================================================================
def plot_fig4_3b_ablation():
    df = pd.read_csv(D4 / "ch4_single_mc.csv")
    abl_order = ["BA_A0_Base5", "BA_A1_Scale", "BA_A2_6M", "BA_IMM"]
    xlabels = ["A0\n五模型基准", "A1\n+有界调整", "A2\n+六模型缓冲", "A3\nBA-IMM"]

    cols = ["rmse_all_km", "rmse_miss_km", "rmse_turn_km", "pos_cov95", "nis_mean"]
    g1 = df[df["station"] == 1].groupby("method")[cols].mean().loc[abl_order]
    g2 = df[df["station"] == 2].groupby("method")[cols].mean().loc[abl_order]

    fig, axes = plt.subplots(1, 3, figsize=(10.8, 3.4))
    x = np.arange(len(abl_order))
    w = 0.26

    # (a) 链路 1 消融 RMSE
    ax = axes[0]
    c_main = [C_OUR if i == 3 else C_BLUE for i in range(4)]
    c_sub  = ["#F59E8B" if i == 3 else C_LIGHT for i in range(4)]
    b1 = ax.bar(x - w / 2, g1["rmse_all_km"],  w, color=c_main, edgecolor=C_EDGE, lw=0.7, label="全帧 RMSE", zorder=3)
    b2 = ax.bar(x + w / 2, g1["rmse_turn_km"], w, color=c_sub,  edgecolor=C_EDGE, lw=0.7, label="转弯段 RMSE", zorder=3)
    ax.set_ylim(14.6, 16.7)
    ax.set_xticks(x, xlabels, fontsize=8.6)
    ax.set_ylabel("链路 1 位置 RMSE / km")
    clean_grid(ax, "y")
    for bar in b1:
        v = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.04, f"{v:.2f}", ha="center", va="bottom", fontsize=7.8)
    ax.legend(frameon=False, fontsize=8.2, loc="upper right")
    ax.text(0.5, -0.25, "(a) 链路 1 逐步消融误差", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    # (b) 链路 2 消融 RMSE
    ax = axes[1]
    b1 = ax.bar(x - w / 2, g2["rmse_all_km"],  w, color=c_main, edgecolor=C_EDGE, lw=0.7, label="全帧 RMSE", zorder=3)
    b2 = ax.bar(x + w / 2, g2["rmse_turn_km"], w, color=c_sub,  edgecolor=C_EDGE, lw=0.7, label="转弯段 RMSE", zorder=3)
    ax.set_ylim(21.0, 23.9)
    ax.set_xlim(-0.48, 3.48)
    ax.set_xticks(x, xlabels, fontsize=8.4)
    ax.set_ylabel("链路 2 位置 RMSE / km")
    clean_grid(ax, "y")
    for bar in b1:
        v = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() * 0.36, v + 0.05, f"{v:.2f}", ha="center", va="bottom", fontsize=7.6)
    ax.legend(frameon=False, fontsize=8.2, loc="upper right")
    ax.text(0.5, -0.25, "(b) 链路 2 逐步消融误差", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    # (c) 双链路 2D 95% 椭圆覆盖率单调改善
    ax = axes[2]
    ax.plot(x, g1["pos_cov95"] * 100.0, "-o", color=C_BLUE, lw=1.6, ms=5.5, label="链路 1 95%椭圆覆盖率", zorder=3)
    ax.plot(x, g2["pos_cov95"] * 100.0, "-s", color=C_OUR,  lw=1.6, ms=5.5, label="链路 2 95%椭圆覆盖率", zorder=4)
    ax.axhline(95.0, color="#111827", ls="--", lw=0.95, label="名义 95% 理想水平")
    for xi, v1, v2 in zip(x, g1["pos_cov95"] * 100.0, g2["pos_cov95"] * 100.0):
        ax.text(xi, v1 - 0.55, f"{v1:.1f}%", ha="center", va="top", fontsize=7.8, color=C_BLUE)
        ax.text(xi, v2 + 0.25, f"{v2:.1f}%", ha="center", va="bottom", fontsize=7.8, color=C_OUR)
    ax.set_ylim(88.0, 96.2)
    ax.set_xlim(-0.45, 3.48)
    ax.set_xticks(x, xlabels, fontsize=8.4)
    ax.set_ylabel("2D 95% 椭圆覆盖率 / %")
    clean_grid(ax, "y")
    ax.legend(frameon=False, fontsize=8.0, loc="lower right")
    ax.text(0.5, -0.25, "(c) 双链路协方差一致性改善", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    fig.subplots_adjust(left=0.07, right=0.97, top=0.94, bottom=0.25, wspace=0.28)
    fig.savefig(OUT / "fig4_3b_ablation.png", dpi=DPI)
    plt.close(fig)
    print("[OK] fig4_3b_ablation.png")


# ==============================================================================
# 4. 表 5-2 配套图：固定 8 帧滑动窗口检出概率与最小分辨偏移折中
# ==============================================================================
def plot_fig5_2_window_tradeoff():
    gate = chi2.ppf(0.95, 2)
    p1 = chi2.cdf(gate, 2)
    rows = []
    for m in range(4, 9):
        p0star = brentq(lambda p: binom.sf(m - 1, 8, p) - 0.05, 1e-8, 1 - 1e-8)
        lam = brentq(lambda z: ncx2.cdf(gate, 2, z) - p0star, 1e-9, 1e3)
        rows.append({"M": m, "beta": binom.sf(m - 1, 8, p1), "delta_sigma": np.sqrt(lam)})
    tdf = pd.DataFrame(rows)

    fig, ax1 = plt.subplots(figsize=(6.4, 3.3))
    xm = tdf["M"].to_numpy()

    l1 = ax1.plot(xm, tdf["beta"], "-o", color=C_BLUE, lw=1.6, ms=5.5, label="同源检出概率 β")
    ax1.set_xlabel("8 帧固定窗口内的确认门限帧数 M")
    ax1.set_ylabel("同源检出概率 β", color=C_BLUE)
    ax1.tick_params(axis="y", labelcolor=C_BLUE)
    ax1.set_ylim(0.60, 1.04)
    ax1.set_xticks(xm, [f"{m}/8" for m in xm])
    clean_grid(ax1, "both")

    ax2 = ax1.twinx()
    ax2.spines["top"].set_visible(False)
    l2 = ax2.plot(xm, tdf["delta_sigma"], "--s", color=C_OUR, lw=1.6, ms=5.5, label="5% 假确认最小分辨偏移 (σ)")
    ax2.set_ylabel("最小可分辨偏移 / σ", color=C_OUR)
    ax2.tick_params(axis="y", labelcolor=C_OUR)
    ax2.set_ylim(1.5, 3.35)

    ax1.axvline(6, color=C_SLATE, ls=":", lw=1.0)
    lines = l1 + l2
    ax1.legend(lines, [l.get_label() for l in lines], loc="lower left", frameon=True,
               facecolor="white", edgecolor="#E2E8F0", fontsize=8.6)
    fig.subplots_adjust(left=0.13, right=0.87, top=0.94, bottom=0.17)
    fig.savefig(OUT / "fig5_2_window_tradeoff.png", dpi=DPI)
    plt.close(fig)
    print("[OK] fig5_2_window_tradeoff.png")


# ==============================================================================
# 5. 表 5-3 & 5-4 配套图：S1~S4 四类场景五种关联方法极简对比
# ==============================================================================
def plot_fig5_2_method_compare():
    df = pd.read_csv(D5 / "ch5_multiscene_mc.csv")
    methods = ["nn", "sequential", "dualgate", "mewf", "jlr_sprt"]
    m_names = ["最近邻 NN", "序贯 Seq", "双门限 DualGate", "多证据 MEWF", "JLGA（本文）"]
    m_colors = [C_LIGHT, "#94A3B8", C_BLUE, C_TEAL, C_OUR]

    scs_all = [("S1_corridor", "S1 常规走廊"),
               ("S2_parallel", "S2 邻近平行"),
               ("S3_crossing", "S3 密集交汇"),
               ("S4_dense_adsb", "S4 高并发走廊")]

    fig, axes = plt.subplots(2, 2, figsize=(10.6, 6.2))
    bw = 0.15

    # (a) 查准率 (%)
    ax = axes[0, 0]
    gx = np.arange(len(scs_all))
    for mi, (m, mlab, col) in enumerate(zip(methods, m_names, m_colors)):
        vals = [df[(df.scenario == sc) & (df.method == m)]["precision_pct"].mean() for sc, _ in scs_all]
        bars = ax.bar(gx + (mi - 2) * bw, vals, bw, color=col, edgecolor=C_EDGE, lw=0.65, label=mlab, zorder=3)
        if m == "jlr_sprt":
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v + 1.0, f"{v:.1f}",
                        ha="center", va="bottom", fontsize=7.4, fontweight="bold", color=C_OUR)
    ax.set_xticks(gx, [s[1] for s in scs_all])
    ax.set_ylim(0, 113)
    ax.set_ylabel("查准率 / %")
    clean_grid(ax, "y")
    ax.text(0.5, -0.17, "(a) 四类场景查准率对比", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    # (b) 查全率 (%)
    ax = axes[0, 1]
    for mi, (m, mlab, col) in enumerate(zip(methods, m_names, m_colors)):
        vals = [df[(df.scenario == sc) & (df.method == m)]["recall_pct"].mean() for sc, _ in scs_all]
        bars = ax.bar(gx + (mi - 2) * bw, vals, bw, color=col, edgecolor=C_EDGE, lw=0.65, zorder=3)
        if m == "jlr_sprt":
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v + 1.0, f"{v:.1f}",
                        ha="center", va="bottom", fontsize=7.4, fontweight="bold", color=C_OUR)
    ax.set_xticks(gx, [s[1] for s in scs_all])
    ax.set_ylim(0, 113)
    ax.set_ylabel("查全率 / %")
    clean_grid(ax, "y")
    ax.text(0.5, -0.17, "(b) 四类场景查全率对比", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    # (c) 实测走廊场景 (S1, S4) 加权代价 C（截断离群 NN 柱顶标注真实值，凸显带门限方法差距）
    ax = axes[1, 0]
    scs_c = [("S1_corridor", "S1 常规实测走廊"), ("S4_dense_adsb", "S4 高并发实测走廊")]
    gx2 = np.arange(2)
    bw2 = 0.14
    y_cap_c = 48.0
    for mi, (m, mlab, col) in enumerate(zip(methods, m_names, m_colors)):
        vals = [df[(df.scenario == sc) & (df.method == m)]["weighted_cost"].mean() for sc, _ in scs_c]
        plot_vals = [min(v, y_cap_c) for v in vals]
        bars = ax.bar(gx2 + (mi - 2) * bw2, plot_vals, bw2, color=col, edgecolor=C_EDGE, lw=0.65, zorder=3)
        for b, v in zip(bars, vals):
            fw = "bold" if m == "jlr_sprt" else "normal"
            tc = C_OUR if m == "jlr_sprt" else "#1E293B"
            if v > y_cap_c:
                ax.text(b.get_x() + b.get_width() / 2, y_cap_c + 0.8, f"↑{v:.1f}",
                        ha="center", va="bottom", fontsize=7.4, color="#475569")
            else:
                ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.1f}",
                        ha="center", va="bottom", fontsize=7.5, fontweight=fw, color=tc)
    ax.set_xticks(gx2, [s[1] for s in scs_c])
    ax.set_ylim(0, 55.0)
    ax.set_ylabel("加权关联代价 C")
    clean_grid(ax, "y")
    ax.text(0.5, -0.17, "(c) 实测走廊场景（S1、S4）加权关联代价", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    # (d) 受控高歧义场景 (S2, S3) 加权代价 C
    ax = axes[1, 1]
    scs_d = [("S2_parallel", "S2 邻近平行航路"), ("S3_crossing", "S3 共视带密集交汇")]
    y_cap_d = 4.3
    for mi, (m, mlab, col) in enumerate(zip(methods, m_names, m_colors)):
        vals = [df[(df.scenario == sc) & (df.method == m)]["weighted_cost"].mean() for sc, _ in scs_d]
        plot_vals = [min(v, y_cap_d) for v in vals]
        bars = ax.bar(gx2 + (mi - 2) * bw2, plot_vals, bw2, color=col, edgecolor=C_EDGE, lw=0.65, zorder=3)
        for b, v in zip(bars, vals):
            fw = "bold" if m == "jlr_sprt" else "normal"
            tc = C_OUR if m == "jlr_sprt" else "#1E293B"
            if v > y_cap_d:
                ax.text(b.get_x() + b.get_width() / 2, y_cap_d + 0.08, f"↑{v:.1f}",
                        ha="center", va="bottom", fontsize=7.4, color="#475569")
            else:
                ax.text(b.get_x() + b.get_width() / 2, v + 0.08, f"{v:.2f}",
                        ha="center", va="bottom", fontsize=7.5, fontweight=fw, color=tc)
    ax.set_xticks(gx2, [s[1] for s in scs_d])
    ax.set_ylim(0, 5.0)
    ax.set_ylabel("加权关联代价 C")
    clean_grid(ax, "y")
    ax.text(0.5, -0.17, "(d) 邻近平行与密集交汇（S2、S3）加权关联代价", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.01),
               ncol=5, frameon=False, fontsize=8.8)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.91, bottom=0.11, wspace=0.22, hspace=0.34)
    fig.savefig(OUT / "fig5_2_method_compare.png", dpi=DPI)
    plt.close(fig)
    print("[OK] fig5_2_method_compare.png")


# ==============================================================================
# 6. 表 5-5 配套图：JLGA (A0 -> A3) 关键模块逐步消融极简对比
# ==============================================================================
def plot_fig5_3_decompose():
    adf = pd.read_csv(D5 / "ch5_ablation_mc.csv")
    variants = [
        ("A0_dualgate",  "A0：双门限基线",       C_LIGHT),
        ("A1_4d_greedy", "A1：4D似然+贪心",      "#94A3B8"),
        ("A2_4d_global", "A2：+全局二分图指派",   C_BLUE),
        ("A3_jlr_sprt",  "A3：完整 JLGA（本文）", C_OUR),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 3.6))

    # (a) S2 与 S3 场景加权关联代价 C（柱顶附误关联对数）
    scs_1 = [("S2_parallel", "S2 邻近平行航路"), ("S3_crossing", "S3 共视带密集交汇")]
    gx = np.arange(2)
    bw = 0.18
    for vi, (vk, vl, col) in enumerate(variants):
        costs = [adf[(adf.scenario == sc) & (adf.variant == vk)]["weighted_cost"].mean() for sc, _ in scs_1]
        bars = ax1.bar(gx + (vi - 1.5) * bw, costs, bw, color=col, edgecolor=C_EDGE, lw=0.7, label=vl, zorder=3)
        for b, cv in zip(bars, costs):
            fw = "bold" if vk == "A3_jlr_sprt" else "normal"
            tc = C_OUR if vk == "A3_jlr_sprt" else "#1E293B"
            ax1.text(b.get_x() + b.get_width() / 2, cv + 0.05, f"{cv:.2f}",
                     ha="center", va="bottom", fontsize=7.8, fontweight=fw, color=tc)
    ax1.set_xticks(gx, [s[1] for s in scs_1])
    ax1.set_ylim(0, 3.15)
    ax1.set_ylabel("加权关联代价 C")
    clean_grid(ax1, "y")
    ax1.text(0.5, -0.20, "(a) S2、S3 场景加权关联代价", transform=ax1.transAxes, ha="center", va="top", fontsize=9.8)

    # (b) S4 高并发实测走廊：平均误关联对数 & 加权代价 C
    sub4 = adf[adf.scenario == "S4_dense_adsb"]
    # 检测误关联列名
    fa_col = "false_assoc" if "false_assoc" in sub4.columns else [c for c in sub4.columns if "false" in c or "wrong" in c][0]
    x4 = np.arange(len(variants))
    x4_labels = ["A0\n双门限基线", "A1\n4D+贪心", "A2\n+全局指派", "A3\n完整 JLGA"]
    fa_vals = [sub4[sub4.variant == vk][fa_col].mean() for vk, _, _ in variants]
    c_vals  = [sub4[sub4.variant == vk]["weighted_cost"].mean() for vk, _, _ in variants]
    cols4   = [c for _, _, c in variants]

    b_fa = ax2.bar(x4 - 0.17, fa_vals, 0.28, color=cols4, edgecolor=C_EDGE, lw=0.7, zorder=3)
    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.plot(x4 + 0.15, c_vals, "-o", color="#1E293B", lw=1.5, ms=5.2, zorder=5, label="加权代价 C（右轴）")
    for b, fv in zip(b_fa, fa_vals):
        ax2.text(b.get_x() + b.get_width() / 2, fv + 0.16, f"{fv:.2f}对", ha="center", va="bottom", fontsize=7.5)
    for idx_i, (xi, cv) in enumerate(zip(x4 + 0.15, c_vals)):
        if idx_i == 3:
            ax2_r.text(xi + 0.08, cv + 0.3, f"{cv:.1f}", ha="left", va="center", fontsize=7.8, fontweight="bold", color="#1E293B")
        else:
            ax2_r.text(xi + 0.03, cv + 1.5, f"{cv:.1f}", ha="left", va="bottom", fontsize=7.6, color="#1E293B")

    ax2.set_xticks(x4, x4_labels, fontsize=8.7)
    ax2.set_xlim(-0.5, 3.62)
    ax2.set_ylim(0, 7.2)
    ax2.set_ylabel("平均误关联数 / 对")
    ax2_r.set_ylim(0, 46.0)
    ax2_r.set_ylabel("加权关联代价 C")
    clean_grid(ax2, "y")
    ax2_r.legend(loc="upper right", frameon=False, fontsize=8.3)
    ax2.text(0.5, -0.20, "(b) S4 高并发走廊误关联数与加权代价", transform=ax2.transAxes, ha="center", va="top", fontsize=9.8)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.02),
               ncol=4, frameon=False, fontsize=8.6)
    fig.subplots_adjust(left=0.07, right=0.92, top=0.87, bottom=0.21, wspace=0.28)
    fig.savefig(OUT / "fig5_3_decompose.png", dpi=DPI)
    plt.close(fig)
    print("[OK] fig5_3_decompose.png")


# ==============================================================================
# 7. 表 6-2 配套图（第 5 点）：四种分布式融合算法极简学术对比（无花哨装饰）
# ==============================================================================
def plot_fig6_2_fusion_compare():
    df = pd.read_csv(D6 / "fusion_4way_compare_50seeds.csv")
    methods = ["SCC", "BC", "CI", "FCI"]
    fig, axes = plt.subplots(1, 3, figsize=(10.8, 3.5))
    x = np.arange(len(methods))

    # (a) 融合位置误差对比（RMSE / 中位数 / P90）——纯色极简分组柱
    ax = axes[0]
    w = 0.25
    specs = [("f_rmse",   "RMSE",     C_BLUE),
             ("f_median", "中位数",    C_TEAL),
             ("f_p90",    "90分位数",  C_LIGHT)]
    for idx, (col, lab, c) in enumerate(specs):
        means = [df[df.fusion == m][col].mean() for m in methods]
        stds  = [df[df.fusion == m][col].std(ddof=1) for m in methods]
        bar_cols = [C_OUR if (col == "f_rmse" and m == "SCC") else c for m in methods]
        bars = ax.bar(x + (idx - 1) * w, means, w, yerr=stds, color=bar_cols,
                      edgecolor=C_EDGE, lw=0.65, capsize=2.0,
                      error_kw={"lw": 0.75, "ecolor": "#334155"}, label=lab, zorder=3)
        if col == "f_rmse":
            for b, v, sd, m in zip(bars, means, stds, methods):
                ax.text(b.get_x() + b.get_width() / 2, v + sd + 0.45, f"{v:.2f}",
                        ha="center", va="bottom", fontsize=7.5,
                        fontweight="bold" if m == "SCC" else "normal",
                        color=C_OUR if m == "SCC" else "#1E293B",
                        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.4}, zorder=6)
    r1_mean = float(df[df.fusion == "SCC"]["r1_rmse"].mean())
    ax.axhline(r1_mean, color="#475569", ls="--", lw=0.95, zorder=2, label=f"链路 1 基准 ({r1_mean:.2f} km)")
    ax.set_xticks(x, methods)
    ax.set_ylim(0, 29.5)
    ax.set_ylabel("位置误差 / km")
    clean_grid(ax, "y")
    ax.legend(frameon=False, fontsize=7.8, loc="upper left", ncol=2)
    ax.text(0.5, -0.21, "(a) 融合位置误差统计", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    # (b) 相对链路 1 的误差改善增益（%）——干净柱状图替代繁杂散点箱线图
    ax = axes[1]
    w2 = 0.30
    g_rmse = [df[df.fusion == m]["gain_rmse"].mean() for m in methods]
    g_med  = [df[df.fusion == m]["gain_median"].mean() for m in methods]
    c_g1   = [C_OUR if m == "SCC" else C_BLUE for m in methods]
    b1 = ax.bar(x - w2 / 2, g_rmse, w2, color=c_g1,    edgecolor=C_EDGE, lw=0.65, label="RMSE 增益", zorder=3)
    b2 = ax.bar(x + w2 / 2, g_med,  w2, color=C_LIGHT, edgecolor=C_EDGE, lw=0.65, label="中位误差增益", zorder=3)
    for b, v, m in zip(b1, g_rmse, methods):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.3, f"{v:.1f}%",
                ha="center", va="bottom", fontsize=7.8,
                fontweight="bold" if m == "SCC" else "normal",
                color=C_OUR if m == "SCC" else "#1E293B")
    ax.set_xticks(x, methods)
    ax.set_ylim(0, 16.5)
    ax.set_ylabel("相对链路 1 误差改善率 / %")
    clean_grid(ax, "y")
    ax.legend(frameon=False, fontsize=8.0, loc="upper right")
    ax.text(0.5, -0.21, "(b) 相对较优单源（链路 1）融合增益", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    # (c) 协方差一致性（2D 95% 置信椭圆覆盖率）
    ax = axes[2]
    cov_m = [df[df.fusion == m]["cov95_f"].mean() for m in methods]
    cov_s = [df[df.fusion == m]["cov95_f"].std(ddof=1) for m in methods]
    c_cov = [C_OUR if m == "SCC" else (C_TEAL if m == "FCI" else C_BLUE) for m in methods]
    bars = ax.bar(x, cov_m, 0.46, yerr=cov_s, color=c_cov, edgecolor=C_EDGE, lw=0.7,
                  capsize=2.5, error_kw={"lw": 0.8, "ecolor": "#334155"}, zorder=3)
    ax.axhline(95.0, color="#111827", ls="--", lw=0.95, zorder=4, label="名义 95% 水平")
    for b, v, sd in zip(bars, cov_m, cov_s):
        ax.text(b.get_x() + b.get_width() / 2, v + sd + 0.45, f"{v:.1f}%",
                ha="center", va="bottom", fontsize=8.0)
    ax.set_xticks(x, methods)
    ax.set_ylim(74.0, 103.5)
    ax.set_ylabel("2D 95% 椭圆覆盖率 / %")
    clean_grid(ax, "y")
    ax.legend(frameon=False, fontsize=8.0, loc="upper left")
    ax.text(0.5, -0.21, "(c) 融合协方差 95% 椭圆覆盖率", transform=ax.transAxes, ha="center", va="top", fontsize=9.8)

    fig.subplots_adjust(left=0.06, right=0.98, top=0.94, bottom=0.22, wspace=0.26)
    fig.savefig(OUT / "fig6_2_fusion_compare.png", dpi=DPI)
    plt.close(fig)
    print("[OK] fig6_2_fusion_compare.png")


# ==============================================================================
# 8. 表 6-3 配套图（第 6 点）：四种穿越场景几何覆盖与航迹延长极简对比
# ==============================================================================
def plot_fig6_4_coverage_ceiling():
    raw = pd.read_csv(D6 / "coverage_common_window.csv")
    order = ["vertical", "diag45", "near", "far"]
    labels = ["垂直穿越", "45°斜穿", "近距穿越", "远距穿越"]
    g_mean = raw.groupby("case").mean(numeric_only=True).loc[order]
    g_std  = raw.groupby("case").std(numeric_only=True, ddof=1).loc[order]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 3.5))
    x = np.arange(len(order))

    # (a) 单链路、双源几何并集与系统最长输出帧数对比
    w = 0.20
    f1 = g_mean["geometry_r1"].to_numpy()
    f2 = g_mean["geometry_r2"].to_numpy()
    fu = g_mean["geometry_union"].to_numpy()
    fs = g_mean["system_longest"].to_numpy()

    ax1.bar(x - 1.5 * w, f1, w, color=C_BLUE,  edgecolor=C_EDGE, lw=0.65, label="链路 1 几何帧数", zorder=3)
    ax1.bar(x - 0.5 * w, f2, w, color=C_TEAL,  edgecolor=C_EDGE, lw=0.65, label="链路 2 几何帧数", zorder=3)
    b_u = ax1.bar(x + 0.5 * w, fu, w, color=C_LIGHT, edgecolor=C_EDGE, lw=0.65, label="双源几何并集帧数", zorder=3)
    b_s = ax1.bar(x + 1.5 * w, fs, w, color=C_OUR,   edgecolor=C_EDGE, lw=0.65, label="系统有效输出帧数", zorder=3)
    for b, v in zip(b_s, fs):
        ax1.text(b.get_x() + b.get_width() / 2, v + 1.3, f"{v:.0f}",
                 ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=C_OUR)
    ax1.set_xticks(x, labels)
    ax1.set_ylim(0, 114)
    ax1.set_ylabel("采样帧数")
    clean_grid(ax1, "y")
    ax1.legend(frameon=False, fontsize=7.9, loc="upper left", ncol=2)
    ax1.text(0.5, -0.20, "(a) 单链路视场、几何并集与系统输出帧数", transform=ax1.transAxes, ha="center", va="top", fontsize=9.8)

    # (b) 几何延长上界 vs 实际航迹长度比（标注几何覆盖实现率）
    w2 = 0.28
    ceil_r = g_mean["geometry_ceiling_ratio"].to_numpy()
    act_r  = g_mean["track_ratio"].to_numpy()
    act_sd = g_std["track_ratio"].to_numpy()
    real_p = g_mean["union_realization"].to_numpy() * 100.0

    ax2.bar(x - w2 / 2, ceil_r, w2, color=C_LIGHT, edgecolor=C_EDGE, lw=0.7, label="几何延长上界（并集/较长单源）", zorder=3)
    b_act = ax2.bar(x + w2 / 2, act_r, w2, yerr=act_sd, color=C_OUR, edgecolor=C_EDGE, lw=0.7,
                    capsize=2.5, error_kw={"lw": 0.8, "ecolor": "#334155"},
                    label="实际航迹长度比（柱内为覆盖实现率）", zorder=3)
    ax2.axhline(1.0, color="#475569", ls="--", lw=0.9, label="较长单源基准 (1.00)")
    for b, v, sd, rp in zip(b_act, act_r, act_sd, real_p):
        ax2.text(b.get_x() + b.get_width() / 2, v + sd + 0.025, f"{v:.2f}",
                 ha="center", va="bottom", fontsize=7.9, color=C_OUR, fontweight="bold")
        ax2.text(b.get_x() + b.get_width() / 2, 0.88, f"{rp:.1f}%",
                 ha="center", va="bottom", fontsize=7.1, color="white", fontweight="bold", zorder=5)
    ax2.set_xticks(x, labels)
    ax2.set_ylim(0.80, 1.98)
    ax2.set_ylabel("相对较长单源的航迹长度倍数")
    clean_grid(ax2, "y")
    ax2.legend(frameon=False, fontsize=7.8, loc="upper right")
    ax2.text(0.5, -0.20, "(b) 航迹延长倍数与几何覆盖实现率", transform=ax2.transAxes, ha="center", va="top", fontsize=9.8)

    fig.subplots_adjust(left=0.07, right=0.98, top=0.94, bottom=0.21, wspace=0.25)
    fig.savefig(OUT / "fig6_4_coverage_ceiling.png", dpi=DPI)
    plt.close(fig)
    print("[OK] fig6_4_coverage_ceiling.png")


# ==============================================================================
# 9. 表 6-4 配套图：63 段 ADS-B 全链路分段精度与持续跟踪统计对比
# ==============================================================================
def plot_fig6_5_system_summary():
    df_4w = pd.read_csv(D6 / "system_4way_50seeds.csv")
    df_sys = pd.read_csv(D6 / "system_jlga_fullchain_50seeds.csv")

    scc = df_4w[df_4w["fusion"] == "SCC"]
    fci = df_4w[df_4w["fusion"] == "FCI"]
    ci  = df_4w[df_4w["fusion"] == "CI"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.5))

    # (a) 全链路各时段与不同融合策略的位置 RMSE 对比
    items = [
        ("链路 2\n(同帧单源)", scc["r2_rmse"].mean(), scc["r2_rmse"].std(ddof=1), C_LIGHT),
        ("单源维持段\n(非共视区)", df_sys["single_rmse"].mean(), df_sys["single_rmse"].std(ddof=1), "#94A3B8"),
        ("链路 1\n(同帧单源)", scc["r1_rmse"].mean(), scc["r1_rmse"].std(ddof=1), C_BLUE),
        ("共视段 CI\n融合", ci["f_rmse"].mean(), ci["f_rmse"].std(ddof=1), C_SLATE),
        ("共视段 FCI\n融合", fci["f_rmse"].mean(), fci["f_rmse"].std(ddof=1), C_TEAL),
        ("共视段 SCC\n融合（本文）", scc["f_rmse"].mean(), scc["f_rmse"].std(ddof=1), C_OUR),
    ]
    x1 = np.arange(len(items))
    means1 = [it[1] for it in items]
    stds1  = [it[2] for it in items]
    cols1  = [it[3] for it in items]
    bars1 = ax1.bar(x1, means1, 0.48, yerr=stds1, color=cols1, edgecolor=C_EDGE, lw=0.7,
                    capsize=2.5, error_kw={"lw": 0.8, "ecolor": "#334155"}, zorder=3)
    for idx, (b, v, sd) in enumerate(zip(bars1, means1, stds1)):
        is_our = (idx == len(items) - 1)
        ax1.text(b.get_x() + b.get_width() / 2, v + sd + 0.35, f"{v:.2f}",
                 ha="center", va="bottom", fontsize=7.9,
                 fontweight="bold" if is_our else "normal",
                 color=C_OUR if is_our else "#1E293B")
    ax1.set_xticks(x1, [it[0] for it in items], fontsize=8.3)
    ax1.set_ylim(0, 26.5)
    ax1.set_ylabel("位置 RMSE / km")
    clean_grid(ax1, "y")
    ax1.text(0.5, -0.22, "(a) 63 段 ADS-B 全链路分段与融合位置 RMSE", transform=ax1.transAxes, ha="center", va="top", fontsize=9.8)

    # (b) 双源共视段 SCC 相对统计（RMSE/中位/P90）与持续跟踪指标
    metrics_b = [
        ("较长单源基准\n航迹长度比", 1.000, 0.0, C_LIGHT, "{:.3f}"),
        ("全链路实际\n航迹长度比", df_sys["track_ratio"].mean(), df_sys["track_ratio"].std(ddof=1), C_OUR, "{:.3f}"),
        ("几何并集\n覆盖实现率", df_sys["union_real_pct"].mean() / 100.0, df_sys["union_real_pct"].std(ddof=1) / 100.0, C_BLUE, "{:.1%}"),
        ("双源共视融合\n有效帧占比", df_sys["dual_pct"].mean() / 100.0, df_sys["dual_pct"].std(ddof=1) / 100.0, C_TEAL, "{:.1%}"),
    ]
    x2 = np.arange(len(metrics_b))
    m2 = [it[1] for it in metrics_b]
    s2 = [it[2] for it in metrics_b]
    c2 = [it[3] for it in metrics_b]
    bars2 = ax2.bar(x2, m2, 0.44, yerr=s2, color=c2, edgecolor=C_EDGE, lw=0.7,
                    capsize=2.5, error_kw={"lw": 0.8, "ecolor": "#334155"}, zorder=3)
    for idx, (b, v, sd, fmt) in enumerate(zip(bars2, m2, s2, [it[4] for it in metrics_b])):
        is_our = (idx == 1)
        ax2.text(b.get_x() + b.get_width() / 2, v + sd + 0.03, fmt.format(v),
                 ha="center", va="bottom", fontsize=8.2,
                 fontweight="bold" if is_our else "normal",
                 color=C_OUR if is_our else "#1E293B")
    ax2.set_xticks(x2, [it[0] for it in metrics_b], fontsize=8.5)
    ax2.set_ylim(0, 1.50)
    ax2.set_ylabel("归一化比值 / 比例")
    clean_grid(ax2, "y")
    ax2.text(0.5, -0.22, "(b) 全链路航迹延长比与覆盖构成指标", transform=ax2.transAxes, ha="center", va="top", fontsize=9.8)

    fig.subplots_adjust(left=0.06, right=0.98, top=0.94, bottom=0.23, wspace=0.24)
    fig.savefig(OUT / "fig6_5_system_summary.png", dpi=DPI)
    plt.close(fig)
    print("[OK] fig6_5_system_summary.png")


# ==============================================================================
# 10. 第 7B 点：真实 ADS-B 大跨度转弯穿越航迹 (#22) 在线接力示例（替代原纯直线图 6-5）
# ==============================================================================
def haversine_km(lon1, lat1, lon2, lat2):
    dx = (lon1 - lon2) * 111.32 * np.cos(np.radians(lat2))
    dy = (lat1 - lat2) * 110.57
    return np.hypot(dx, dy)


def draw_true_covis_band(ax, lon_min, lon_max, alpha=0.88):
    rx_lon, rx_lat = 92.50, 31.45
    lons = np.linspace(lon_min - 0.25, lon_max + 0.25, 80)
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
    ax.fill_between(lons, lat_s, lat_n, color="#F1F5F9", alpha=alpha, zorder=0)
    ax.plot(lons, lat_s, color="#94A3B8", ls="--", lw=0.75, zorder=1)
    ax.plot(lons, lat_n, color="#94A3B8", ls="--", lw=0.75, zorder=1)


def plot_fig6_7_adsb_relay2(target_id=22):
    df = pd.read_csv(D6 / "demo_fullchain_tracks.csv")
    g = df[df.target == target_id].sort_values("frame").copy()
    vis = g[(g.geo1 == 1) | (g.geo2 == 1)].copy()
    t0 = vis.time_sec.iloc[0]
    vis["t_min"] = (vis.time_sec - t0) / 60.0

    e_reg1 = haversine_km(vis.reg1_lon, vis.reg1_lat, vis.truth_lon, vis.truth_lat)
    e_reg2 = haversine_km(vis.reg2_lon, vis.reg2_lat, vis.truth_lon, vis.truth_lat)
    e_f1   = haversine_km(vis.f1_lon,   vis.f1_lat,   vis.truth_lon, vis.truth_lat)
    e_f2   = haversine_km(vis.f2_lon,   vis.f2_lat,   vis.truth_lon, vis.truth_lat)
    e_sys  = haversine_km(vis.sys_lon,  vis.sys_lat,  vis.truth_lon, vis.truth_lat)

    fig = plt.figure(figsize=(11.4, 5.3))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.30, 1.0], height_ratios=[2.25, 1.0],
                          wspace=0.22, hspace=0.34)
    ax_map = fig.add_subplot(gs[:, 0])
    ax_err = fig.add_subplot(gs[0, 1])
    ax_bar = fig.add_subplot(gs[1, 1], sharex=ax_err)

    lons_t = vis.truth_lon.values
    lats_t = vis.truth_lat.values
    # 右侧留出干净空白区放共视段局部放大窗，确保绝不压任何轨迹点
    xmin, xmax = lons_t.min() - 0.55, lons_t.max() + 1.05
    ymin, ymax = lats_t.min() - 0.25, lats_t.max() + 0.25
    draw_true_covis_band(ax_map, xmin, xmax, alpha=0.90)

    g1 = vis[vis.reg1_lon.notna()]
    g2 = vis[vis.reg2_lon.notna()]
    ax_map.scatter(g1.reg1_lon, g1.reg1_lat, s=14, facecolors="none", edgecolors="#6BAED6",
                   lw=0.85, alpha=0.68, zorder=2, label="配准后量测（链路 1）")
    ax_map.scatter(g2.reg2_lon, g2.reg2_lat, s=14, facecolors="none", edgecolors="#66C2A5",
                   lw=0.85, alpha=0.68, zorder=2, label="配准后量测（链路 2）")

    f1 = vis[vis.f1_lon.notna()]
    f2 = vis[vis.f2_lon.notna()]
    ax_map.plot(f1.f1_lon, f1.f1_lat, "--", color=C_BLUE, lw=1.20, alpha=0.88, zorder=3, label="链路 1 单源滤波")
    ax_map.plot(f2.f2_lon, f2.f2_lat, "-.", color=C_TEAL, lw=1.20, alpha=0.88, zorder=3, label="链路 2 单源滤波")

    sys_all = vis[vis.sys_lon.notna()]
    sys_dual = vis[vis.n_sources == 2]
    ax_map.plot(sys_all.sys_lon, sys_all.sys_lat, "-", color=C_OUR, lw=1.20, alpha=0.52, zorder=4, label="单源维持段系统输出")
    ax_map.plot(vis.truth_lon, vis.truth_lat, "-", color="#111111", lw=1.35, zorder=5, label="ADS-B 真实航迹")
    ax_map.plot(sys_dual.sys_lon, sys_dual.sys_lat, "-", color=C_OUR, lw=1.50, zorder=6, label="双源融合段（JLGA+SCC）")

    ax_map.set_xlim(xmin, xmax)
    ax_map.set_ylim(ymin, ymax)
    ax_map.set_xlabel("经度 / °E")
    ax_map.set_ylabel("纬度 / °N")
    clean_grid(ax_map, "both")
    ax_map.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.94, fontsize=7.9)

    if len(sys_dual) >= 5:
        axins = inset_axes(ax_map, width="41%", height="39%", loc="lower right", borderpad=1.0)
        x1, x2 = sys_dual.truth_lon.min() - 0.16, sys_dual.truth_lon.max() + 0.16
        y1, y2 = sys_dual.truth_lat.min() - 0.12, sys_dual.truth_lat.max() + 0.12
        draw_true_covis_band(axins, x1, x2, alpha=0.78)
        axins.scatter(g1.reg1_lon, g1.reg1_lat, s=13, facecolors="none", edgecolors="#6BAED6", lw=0.8, alpha=0.65, zorder=2)
        axins.scatter(g2.reg2_lon, g2.reg2_lat, s=13, facecolors="none", edgecolors="#66C2A5", lw=0.8, alpha=0.65, zorder=2)
        axins.plot(f1.f1_lon, f1.f1_lat, "--", color=C_BLUE, lw=1.20, alpha=0.9, zorder=3)
        axins.plot(f2.f2_lon, f2.f2_lat, "-.", color=C_TEAL, lw=1.20, alpha=0.9, zorder=3)
        axins.plot(vis.truth_lon, vis.truth_lat, "-", color="#111111", lw=1.35, zorder=5)
        axins.plot(sys_dual.sys_lon, sys_dual.sys_lat, "-", color=C_OUR, lw=1.50, zorder=6)
        axins.set_xlim(x1, x2)
        axins.set_ylim(y1, y2)
        axins.set_xticks([]); axins.set_yticks([])
        for sp in axins.spines.values():
            sp.set_visible(True); sp.set_edgecolor("#475569"); sp.set_linewidth(0.85)
        mark_inset(ax_map, axins, loc1=2, loc2=3, fc="none", ec="#64748B", lw=0.75, ls="--")

    # 右上：位置误差时序
    if len(sys_dual) > 0:
        ax_err.axvspan(sys_dual.t_min.min(), sys_dual.t_min.max(), color="#F1F5F9", alpha=0.95, zorder=0)
    ax_err.scatter(vis.t_min, e_reg1, s=10, facecolors="none", edgecolors="#6BAED6", lw=0.8, alpha=0.7, label="配准后量测")
    ax_err.scatter(vis.t_min, e_reg2, s=10, facecolors="none", edgecolors="#66C2A5", lw=0.8, alpha=0.7)
    ax_err.plot(vis.t_min, e_f1, "--", color=C_BLUE, lw=1.15, alpha=0.88, label="链路 1 滤波")
    ax_err.plot(vis.t_min, e_f2, "-.", color=C_TEAL, lw=1.15, alpha=0.88, label="链路 2 滤波")
    ax_err.plot(vis.t_min, e_sys, "-", color=C_OUR,  lw=1.45, zorder=5, label="系统接力输出")
    ax_err.set_ylabel("位置误差 / km")
    ax_err.set_ylim(0, 62)
    clean_grid(ax_err, "both")
    ax_err.legend(loc="upper right", ncol=2, frameon=True, facecolor="white", framealpha=0.92, fontsize=7.8)

    # 右下：视场覆盖与单/双源接力条
    def draw_bars(ax, tvals, mask, y_row, color):
        idx = np.where(mask)[0]
        if len(idx) == 0:
            return
        splits = np.where(np.diff(idx) > 1)[0] + 1
        for seg in np.split(idx, splits):
            t_start = tvals[seg[0]]
            t_dur = max(0.5, tvals[seg[-1]] - t_start + 0.5)
            ax.barh(y_row, t_dur, left=t_start, height=0.52, color=color, alpha=0.92)

    tv = vis.t_min.values
    draw_bars(ax_bar, tv, vis.geo1.values == 1, 3, C_BLUE)
    draw_bars(ax_bar, tv, vis.geo2.values == 1, 2, C_TEAL)
    draw_bars(ax_bar, tv, vis.n_sources.values == 1, 1, "#94A3B8")
    draw_bars(ax_bar, tv, vis.n_sources.values == 2, 0, C_OUR)
    ax_bar.set_yticks([0, 1, 2, 3], ["双源融合", "单源维持", "链路 2 视场", "链路 1 视场"], fontsize=8.5)
    ax_bar.set_xlabel("进入覆盖并集后的时间 / min")
    clean_grid(ax_bar, "x")

    ax_map.text(0.5, -0.13, "(a) 大跨度转弯穿越航迹空间接力与共视段局部放大",
                transform=ax_map.transAxes, ha="center", va="top", fontsize=10.0)
    ax_bar.text(0.5, -0.45, "(b) 逐帧位置误差时序与双链路视场接力过程",
                transform=ax_bar.transAxes, ha="center", va="top", fontsize=10.0)

    fig.subplots_adjust(left=0.07, right=0.97, top=0.96, bottom=0.14)
    fig.savefig(OUT / "fig6_7_adsb_relay2.png", dpi=DPI)
    plt.close(fig)
    print(f"[OK] fig6_7_adsb_relay2.png (target=#{target_id})")


if __name__ == "__main__":
    plot_fig3_mc_crlb()
    plot_fig4_3_sota_compare()
    plot_fig4_3b_ablation()
    plot_fig5_2_window_tradeoff()
    plot_fig5_2_method_compare()
    plot_fig5_3_decompose()
    plot_fig6_2_fusion_compare()
    plot_fig6_4_coverage_ceiling()
    plot_fig6_5_system_summary()
    plot_fig6_7_adsb_relay2(22)
