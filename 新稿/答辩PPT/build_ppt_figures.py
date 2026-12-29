# -*- coding: utf-8 -*-
"""
PPT 专用高清大字粗轴插图生成脚本（严禁触碰论文 Pictures/ 目录！）
所有输出统一写入：新稿/答辩PPT/assets/ppt_figs/
"""
import csv
import json
import runpy
import sys
import traceback
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch, Polygon, Rectangle
import numpy as np
import pandas as pd

PPT_DIR = Path(__file__).resolve().parent
BASE_DIR = PPT_DIR.parent  # 新稿/
SRC_DIR = BASE_DIR / "绘图溯源"
DATA_DIR = SRC_DIR / "数据"
OUT_DIR = PPT_DIR / "assets" / "ppt_figs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#0F2C59"
BLUE = "#1E56A0"
RED = "#C00000"
ORANGE_RED = "#D9480F"
TEAL = "#0F766E"
TEXT = "#1E293B"
MUTED = "#475569"
BORDER = "#CBD5E1"
PALE_BLUE = "#EFF6FF"
PALE_RED = "#FEF2F2"
PALE_GRAY = "#F8FAFC"


def apply_base_ppt_rc():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "mathtext.fontset": "stix",
        "axes.linewidth": 1.75,
        "xtick.major.width": 1.45,
        "ytick.major.width": 1.45,
        "xtick.major.size": 5.0,
        "ytick.major.size": 5.0,
        "xtick.labelsize": 13.0,
        "ytick.labelsize": 13.0,
        "axes.labelsize": 14.5,
        "axes.titlesize": 15.0,
        "legend.fontsize": 12.0,
        "grid.linewidth": 0.9,
        "grid.alpha": 0.65,
    })


def save_ppt_fig(fig, name: str, dpi: int = 260, tight: bool = True):
    out = OUT_DIR / name
    if tight:
        fig.savefig(out, dpi=dpi, facecolor="white", bbox_inches="tight", pad_inches=0.12)
    else:
        fig.savefig(out, dpi=dpi, facecolor="white")
    plt.close(fig)
    print(f"[PPT-FIG OK] {name}")


# =====================================================================
# 1. 手绘 PPT 专用高清大字粗框图与核心第 3 章曲线（原 P08/P09/P10）
# =====================================================================
def draw_fig3_registration_flow():
    apply_base_ppt_rc()
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 4.9)
    ax.axis("off")

    nodes = [
        (0.20, 3.05, 2.90, 1.30, "1. 标校参考航迹输入", "已匹配民航 ADS-B 真值\n时刻与双基地链路观测", PALE_BLUE, NAVY),
        (3.80, 3.05, 2.90, 1.30, "2. 参数化观测建模", "联合建模等效虚高 h、\n同步距离偏置与方位偏差", "white", NAVY),
        (7.40, 3.05, 2.90, 1.30, "3. 多航迹加权联合估计", "有界 Logistic + LM 迭代\n检验收敛与 Fisher 可辨识", PALE_RED, RED),
        (7.40, 0.85, 2.90, 1.30, "4. 观测校正与重解算", "扣除设备偏差、更新虚高\n重反演双基地目标位置", PALE_RED, RED),
        (3.80, 0.85, 2.90, 1.30, "5. 统一时刻因果对齐", "局部航迹状态与协方差\n因果外推至公共比较时刻", "white", BLUE),
        (0.20, 0.85, 2.90, 1.30, "6. 公共基准输出", "消除双链路时空错位\n送入下游滤波与关联融合", PALE_BLUE, TEAL),
    ]
    for x, y, w, h, title, body, fc, ec in nodes:
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.14",
            facecolor=fc, edgecolor=ec, linewidth=2.2, zorder=2
        ))
        ax.text(x + w / 2, y + h - 0.34, title, ha="center", va="center",
                fontsize=14.0, fontweight="bold", color=ec, zorder=3)
        ax.text(x + w / 2, y + 0.44, body, ha="center", va="center",
                fontsize=12.0, color=TEXT, linespacing=1.32, zorder=3)

    arrows = [
        ((3.14, 3.70), (3.76, 3.70)),
        ((6.74, 3.70), (7.36, 3.70)),
        ((8.85, 3.01), (8.85, 2.19)),
        ((7.36, 1.50), (6.74, 1.50)),
        ((3.76, 1.50), (3.14, 1.50)),
    ]
    for s, e in arrows:
        ax.annotate("", xy=e, xytext=s,
                    arrowprops=dict(arrowstyle="-|>,head_length=0.65,head_width=0.38",
                                    color=NAVY, lw=2.4), zorder=4)

    ax.text(5.25, 2.58, "同一链路共享三参数，双链路分别独立标定",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color=NAVY,
            bbox=dict(boxstyle="round,pad=0.32", facecolor="#E0ECFF", edgecolor=BLUE, lw=1.2))
    ax.text(5.25, 0.28, "标校时段参考航迹用于参数估计；独立测试航迹真值仅用于误差评估（严格防泄漏）",
            ha="center", va="center", fontsize=12.2, color=MUTED)
    save_ppt_fig(fig, "fig3_registration_flow.png")


def draw_fig3_sensitivity():
    apply_base_ppt_rc()
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.7))
    rho = np.linspace(300, 1900, 300)
    baseline = 380.0
    styles = [(280, ":", "#64748B", 2.3), (300, "-", NAVY, 3.0), (320, "--", RED, 2.5)]
    for h, st, col, lw in styles:
        equal = 8 * h / np.sqrt(rho**2 + 4 * h**2)
        extended = (4 * h / np.sqrt((rho + baseline)**2 + 4 * h**2)
                    + 4 * h / np.sqrt(rho**2 + 4 * h**2))
        axes[0].plot(rho, equal, st, color=col, lw=lw, label=f"h = {h} km")
        axes[1].plot(rho, extended, st, color=col, lw=lw, label=f"h = {h} km")

    axes[0].set_xlabel(r"地面距离 $\rho_0=\rho_1$ / km", fontsize=15, fontweight="bold")
    axes[0].set_ylabel(r"群距离虚高灵敏度 $\partial R_g/\partial h$", fontsize=15, fontweight="bold")
    axes[0].set_title("(a) 两段地面距离相等", fontsize=15, fontweight="bold", pad=10, color=NAVY)
    axes[1].set_xlabel(r"目标至接收站距离 $\rho_1$ / km", fontsize=15, fontweight="bold")
    axes[1].set_ylabel(r"群距离虚高灵敏度 $\partial R_g/\partial h$", fontsize=15, fontweight="bold")
    axes[1].set_title(r"(b) 目标位于基线延长线 ($\rho_0=\rho_1+380$ km)", fontsize=15, fontweight="bold", pad=10, color=NAVY)

    for ax in axes:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(ls="--", color="#CBD5E1", alpha=0.8)
        ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=13, loc="upper right")
        ax.tick_params(labelsize=13.5)

    for x, y, lab, dx, dy in [(1000, 2.06, "2.06", 12, 12), (1900, 1.20, "1.20", -44, 22)]:
        axes[0].plot([x], [y], "o", ms=7.5, color=RED, zorder=5)
        axes[0].annotate(lab, (x, y), xytext=(dx, dy), textcoords="offset points",
                         fontsize=13.5, fontweight="bold", color=RED)
    axes[1].plot([300], [3.11], "o", ms=7.5, color=RED, zorder=5)
    axes[1].annotate("3.11", (300, 3.11), xytext=(10, 8), textcoords="offset points",
                     fontsize=13.5, fontweight="bold", color=RED)

    fig.tight_layout(w_pad=2.5)
    save_ppt_fig(fig, "fig3_sensitivity.png")


def draw_fig3_1_crlb_vs_n():
    apply_base_ppt_rc()
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.7))
    cv = np.linspace(0.025, 0.30, 300)
    alpha = np.sqrt(1 + cv**2) / cv
    axes[0].plot(cv, alpha, color=NAVY, lw=3.0)
    axes[0].fill_between(cv, alpha, 0, color="#DBEAFE", alpha=0.35)
    axes[0].set_xlabel("灵敏度变异系数 CV(s)", fontsize=15, fontweight="bold")
    axes[0].set_ylabel("距离偏置几何放大因子 α", fontsize=15, fontweight="bold")
    axes[0].set_title("(a) 几何变化对参数分离的影响", fontsize=15, fontweight="bold", pad=10, color=NAVY)
    axes[0].annotate("窄距离跨度共线区\nα 显著增大", xy=(0.045, 22.3), xytext=(0.11, 28.0),
                     fontsize=13, fontweight="bold", color=RED,
                     arrowprops=dict(arrowstyle="->", color=RED, lw=2.0))

    n = np.geomspace(100, 10000, 150)
    for v, st, col in [(0.05, ":", RED), (0.12, "--", BLUE), (0.22, "-", NAVY)]:
        axes[1].plot(n, 10 / np.sqrt(n) * np.sqrt(1 + v * v) / v, st, color=col,
                     lw=2.8, label=f"变异系数 CV = {v:.2f}")
    axes[1].set_xscale("log")
    axes[1].set_yscale("log")
    axes[1].set_xlabel("独立观测样本数 N", fontsize=15, fontweight="bold")
    axes[1].set_ylabel("距离偏置标准差下界 / km", fontsize=15, fontweight="bold")
    axes[1].set_title("(b) 相同测距噪声 (10 km) 下样本积累效应", fontsize=15, fontweight="bold", pad=10, color=NAVY)
    axes[1].legend(frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=13, loc="lower left")

    for ax in axes:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(ls="--", color="#CBD5E1", alpha=0.8)
        ax.tick_params(labelsize=13.5)

    fig.tight_layout(w_pad=2.5)
    save_ppt_fig(fig, "fig3_1_crlb_vs_n.png")


def draw_fig3_registration_demo():
    apply_base_ppt_rc()
    table = pd.read_csv(DATA_DIR / "第三章" / "turn_registration.csv")
    meta = json.loads((DATA_DIR / "第三章" / "turn_selection.json").read_text(encoding="utf-8"))
    lon0, lat0 = table.reference_lon.iloc[0], table.reference_lat.iloc[0]

    def xy(prefix):
        return (6371 * np.cos(np.radians(lat0)) * np.radians(table[prefix + "_lon"] - lon0),
                6371 * np.radians(table[prefix + "_lat"] - lat0))

    tx, ty = xy("reference")
    bx, by = xy("before")
    axx, ayy = xy("after")

    fig, axs = plt.subplots(1, 2, figsize=(8.8, 6.2), sharex=True, sharey=True)
    for ax, x, y, col, title, key in [
        (axs[0], bx, by, RED, "(a) 配准前（存在明显东向系统错位）", "before_error_km"),
        (axs[1], axx, ayy, BLUE, "(b) 三参数联合配准后", "after_error_km"),
    ]:
        ax.plot(tx, ty, color="black", lw=2.6, label="ADS-B 参考真值", zorder=3)
        ax.scatter(x, y, s=36, facecolors="none", edgecolors=col, linewidths=1.5,
                   label="雷达逐点定位", zorder=2)
        ax.scatter([tx.iloc[0]], [ty.iloc[0]], marker="s", s=55, color="black", zorder=4)
        k = len(table) // 2
        ax.annotate("", xy=(tx.iloc[k + 2], ty.iloc[k + 2]), xytext=(tx.iloc[k - 2], ty.iloc[k - 2]),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.6,head_width=0.35", color="black", lw=2.2))
        ax.set_title(title, fontsize=14, fontweight="bold", pad=10, color=NAVY)
        ax.set_xlabel("相对起点东向距离 / km", fontsize=14, fontweight="bold")
        ax.set_aspect("equal", adjustable="box")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(ls="--", color="#CBD5E1", alpha=0.8)
        ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=12, loc="upper left")
        ax.tick_params(labelsize=13)
        val = np.sqrt(np.mean(table[key] ** 2))
        ax.text(0.05, 0.05, f"定位 RMSE：{val:.1f} km", transform=ax.transAxes,
                fontsize=13.5, fontweight="bold", color=col,
                bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor=col, lw=1.6))

    axs[0].set_ylabel("相对起点北向距离 / km", fontsize=14, fontweight="bold")
    allx, ally = np.r_[tx, bx, axx], np.r_[ty, by, ayy]
    ylo, yhi = ally.min() - 60, ally.max() + 145
    midpoint = (allx.min() + allx.max()) / 2
    halfwidth = (yhi - ylo) * 0.36
    for ax in axs:
        ax.set_xlim(midpoint - halfwidth, midpoint + halfwidth)
        ax.set_ylim(ylo, yhi)
    fig.suptitle(f"转弯民航航迹配准前后对比（{meta['n_samples']} 帧，30 s 采样）",
                 fontsize=15.5, fontweight="bold", color=NAVY, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    save_ppt_fig(fig, "fig3_registration_demo.png")


def draw_fig3_2_e7_mismatch():
    apply_base_ppt_rc()
    rows = list(csv.DictReader(open(DATA_DIR / "第三章" / "e7_h_mismatch_50seeds.csv", encoding="utf-8")))
    ds = [0, 10, 20, 40]
    t95 = 2.0096

    def values(arm, key, d):
        return np.array([float(r[key]) for r in rows if r["arm"] == arm and int(r["h_mismatch_km"]) == d])

    def mean_ci(vals):
        return vals.mean(), t95 * vals.std(ddof=1) / np.sqrt(vals.size)

    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.7))
    panels = [
        (axes[0], "gain_pct", "双源融合增益 / %", "(a) 融合增益随虚高失配的衰减", (0.0, 17.0)),
        (axes[1], "rmse_fused", "融合位置 RMSE / km", "(b) 融合位置误差随虚高失配的增长", (11.0, 34.5)),
    ]
    for ax, key, ylab, title, ylim in panels:
        m_cal, ci_cal = mean_ci(values("mle3", key, 0))
        ax.fill_between([-2, 42], m_cal - ci_cal, m_cal + ci_cal, color=BLUE, alpha=0.14, lw=0, zorder=1)
        ax.plot(ds, [m_cal] * len(ds), "s--", color=BLUE, lw=2.8, ms=8.0, zorder=2, label="三参数联合配准")

        means, cis = zip(*(mean_ci(values("none", key, d)) for d in ds))
        ax.errorbar(ds, means, yerr=cis, fmt="o-", color=RED, lw=2.8, ms=8.0,
                    capsize=5.0, capthick=1.8, elinewidth=1.8, zorder=3, label="不标定（直接融合）")
        ax.set_xlim(-2, 42)
        ax.set_ylim(*ylim)
        ax.set_xticks(ds)
        ax.set_xlabel("初始虚高标称失配 d / km", fontsize=15, fontweight="bold")
        ax.set_ylabel(ylab, fontsize=15, fontweight="bold")
        ax.set_title(title, fontsize=15.5, fontweight="bold", pad=10, color=NAVY)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="y", ls="--", color="#CBD5E1", alpha=0.8)
        ax.tick_params(labelsize=13.5)

    axes[0].legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=13.5)
    axes[1].legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=13.5)
    fig.tight_layout(w_pad=2.8)
    save_ppt_fig(fig, "fig3_2_e7_mismatch.png")


def draw_fig4_1_baimm_structure():
    apply_base_ppt_rc()
    fig, ax = plt.subplots(figsize=(11.8, 5.1))
    ax.set_xlim(0, 12.0)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    # 上层容器
    ax.add_patch(FancyBboxPatch((0.15, 3.05), 11.70, 1.98, boxstyle="round,pad=0.04,rounding_size=0.14",
                                facecolor="#F1F5F9", edgecolor=BLUE, lw=1.8, zorder=0))
    ax.text(0.35, 4.78, "上层：民航运动先验标定与动态期望模态交互层（解决先验失配）",
            ha="left", va="center", fontsize=14.0, fontweight="bold", color=NAVY)

    # 下层容器
    ax.add_patch(FancyBboxPatch((0.15, 0.15), 11.70, 2.02, boxstyle="round,pad=0.04,rounding_size=0.14",
                                facecolor="#FEF2F2", edgecolor=RED, lw=1.8, zorder=0))
    ax.text(0.35, 0.29, "下层：有界协方差自适应推断层（解决粗量测与机动协方差低估）",
            ha="left", va="center", fontsize=13.5, fontweight="bold", color=RED)

    xs = [0.35, 3.25, 6.15, 9.05]
    bw, bh = 2.55, 1.32
    upper = [
        ("ADS-B 统计先验", "5 锚点转弯率网格\n{0, ±0.22, ±0.85} °/s", "white", NAVY),
        ("连续时间转移矩阵", r"$\Pi_6(\Delta t)=\exp(G_6\Delta t)$" + "\n自适应任意漏检跨步", "white", NAVY),
        ("动态期望模态 EMA", "5 固定锚点 + 1 动态模态\n阻尼收缩防误切模", PALE_BLUE, BLUE),
        ("IMM 条件混合", "计算混合先验状态\n与条件混合协方差", "white", NAVY),
    ]
    lower = [
        ("高斯混合状态输出", "四维状态与一致协方差\n送下游关联与融合", PALE_BLUE, TEAL),
        ("标准高斯模态似然", "更新后验模态概率\n漏检帧维持先验概率", "white", NAVY),
        ("有界标量协方差膨胀", r"按残差缩放 $s_k\in[1,4]$" + "\n温和防低估且保正定", "white", RED),
        ("6 路并行 UKF 预测", "各模型并行状态预测\n与 Sigma 点重采样", "white", NAVY),
    ]

    for x, (t, b, fc, ec) in zip(xs, upper):
        ax.add_patch(FancyBboxPatch((x, 3.22), bw, bh, boxstyle="round,pad=0.03,rounding_size=0.12",
                                    facecolor=fc, edgecolor=ec, lw=2.1, zorder=2))
        ax.text(x + bw / 2, 4.24, t, ha="center", va="center", fontsize=13.5, fontweight="bold", color=ec, zorder=3)
        ax.text(x + bw / 2, 3.63, b, ha="center", va="center", fontsize=11.8, color=TEXT, linespacing=1.28, zorder=3)

    for x, (t, b, fc, ec) in zip(xs, lower):
        ax.add_patch(FancyBboxPatch((x, 0.56), bw, bh, boxstyle="round,pad=0.03,rounding_size=0.12",
                                    facecolor=fc, edgecolor=ec, lw=2.1, zorder=2))
        ax.text(x + bw / 2, 1.58, t, ha="center", va="center", fontsize=13.5, fontweight="bold", color=ec, zorder=3)
        ax.text(x + bw / 2, 0.97, b, ha="center", va="center", fontsize=11.8, color=TEXT, linespacing=1.28, zorder=3)

    arr = dict(arrowstyle="-|>,head_length=0.65,head_width=0.36", color=NAVY, lw=2.4)
    arr_dash = dict(arrowstyle="-|>,head_length=0.65,head_width=0.36", color=BLUE, lw=2.2, ls="--")
    for i in range(3):
        ax.annotate("", xy=(xs[i + 1] - 0.04, 3.88), xytext=(xs[i] + bw + 0.04, 3.88), arrowprops=arr)
        ax.annotate("", xy=(xs[i] + bw + 0.04, 1.22), xytext=(xs[i + 1] - 0.04, 1.22), arrowprops=arr)
    # 右端下行
    ax.annotate("", xy=(xs[3] + bw / 2, 1.92), xytext=(xs[3] + bw / 2, 3.18), arrowprops=arr)

    # 中间量测输入平行四边形（宽敞不溢出）
    mx, my, mw, mh = 5.65, 2.28, 3.55, 0.64
    poly = [(mx + 0.22, my), (mx + mw, my), (mx + mw - 0.22, my + mh), (mx, my + mh)]
    ax.add_patch(Polygon(poly, closed=True, facecolor="#E0ECFF", edgecolor=NAVY, lw=2.0, zorder=2))
    ax.text(mx + mw / 2, my + mh / 2, "配准后量测 [Rg, φ, vd]（漏检跳过）",
            ha="center", va="center", fontsize=11.4, fontweight="bold", color=NAVY, zorder=3)
    ax.annotate("", xy=(xs[2] + bw / 2, 1.92), xytext=(xs[2] + bw / 2, my - 0.02), arrowprops=arr)

    # 后验概率反馈虚线
    ax.annotate("", xy=(xs[1] + bw / 2, 3.18), xytext=(xs[1] + bw / 2, 1.92), arrowprops=arr_dash)
    ax.text(xs[1] + bw / 2 - 0.14, 2.60, "后验模态概率反馈", ha="right", va="center",
            fontsize=12.5, fontweight="bold", color=BLUE)

    save_ppt_fig(fig, "fig4_1_baimm_structure.png")


def draw_fig5_1_jlga_flow():
    apply_base_ppt_rc()
    fig, ax = plt.subplots(figsize=(11.8, 5.5))
    ax.set_xlim(0, 12.0)
    ax.set_ylim(0, 5.6)
    ax.axis("off")

    xs = [0.15, 2.58, 4.92, 7.26, 9.60]
    ws = [2.15, 2.06, 2.06, 2.06, 2.22]
    stages = [
        ("双源自由航迹输入", "四维状态与协方差\n未绑定局部航迹", PALE_BLUE, NAVY),
        ("1. 四维联合似然", "速度正则化马氏距离\n分辨交叉与邻近", "white", NAVY),
        ("2. 折扣截断累积", "遗忘因子 γ=0.85\n下截断防漂移", "white", BLUE),
        ("3. 二分图全局指派", "正得分 1 对 1 匹配\n消除贪心抢占", "white", TEAL),
        ("4. 可靠性双门限", "次优排除裕度判别\n孤立 B0 / 竞争 B1", PALE_RED, RED),
    ]
    for x, w, (t, b, fc, ec) in zip(xs, ws, stages):
        ax.add_patch(FancyBboxPatch((x, 4.02), w, 1.38, boxstyle="round,pad=0.03,rounding_size=0.12",
                                    facecolor=fc, edgecolor=ec, lw=2.1, zorder=2))
        ax.text(x + w / 2, 5.06, t, ha="center", va="center", fontsize=13.2, fontweight="bold", color=ec, zorder=3)
        ax.text(x + w / 2, 4.44, b, ha="center", va="center", fontsize=11.5, color=TEXT, linespacing=1.28, zorder=3)

    arr = dict(arrowstyle="-|>,head_length=0.62,head_width=0.35", color=NAVY, lw=2.3)
    arr_dash = dict(arrowstyle="-|>,head_length=0.62,head_width=0.35", color=BLUE, lw=2.1, ls="--")
    for i in range(4):
        ax.annotate("", xy=(xs[i + 1] - 0.04, 4.71), xytext=(xs[i] + ws[i] + 0.04, 4.71), arrowprops=arr)

    # 菱形判决
    cx, cy, hw, hh = xs[4] + ws[4] / 2, 2.68, 1.05, 0.56
    ax.add_patch(Polygon([(cx - hw, cy), (cx, cy + hh), (cx + hw, cy), (cx, cy - hh)],
                         closed=True, facecolor="white", edgecolor=RED, lw=2.2, zorder=2))
    ax.text(cx, cy, "达到确认\n门限？", ha="center", va="center", fontsize=13.0, fontweight="bold", color=RED, zorder=3)
    ax.annotate("", xy=(cx, cy + hh + 0.03), xytext=(cx, 3.98), arrowprops=arr)

    # 未达标分支（维持暂态）
    ax.add_patch(FancyBboxPatch((3.35, 2.12), 4.85, 1.12, boxstyle="round,pad=0.03,rounding_size=0.12",
                                facecolor="#F8FAFC", edgecolor=BLUE, lw=2.0, ls="--", zorder=2))
    ax.text(5.78, 2.90, "未达确认门限：维持暂态",
            ha="center", va="center", fontsize=13.0, fontweight="bold", color=BLUE, zorder=3)
    ax.text(5.78, 2.40, "保持单源系统航迹稳定输出，保留累积证据",
            ha="center", va="center", fontsize=11.2, color=TEXT, zorder=3)
    ax.annotate("", xy=(8.24, 2.68), xytext=(cx - hw - 0.04, 2.68), arrowprops=arr)
    ax.text(8.92, 2.88, "否", ha="center", va="center", fontsize=13.5, fontweight="bold", color=BLUE)
    ax.annotate("", xy=(xs[2] + ws[2] / 2, 3.98), xytext=(xs[2] + ws[2] / 2, 3.28), arrowprops=arr_dash)
    ax.text(xs[2] + ws[2] / 2 - 0.14, 3.63, "下一帧递推", ha="right", va="center", fontsize=12.0, fontweight="bold", color=BLUE)

    # 达标分支（确认绑定与管理）
    ax.add_patch(FancyBboxPatch((7.35, 0.55), 4.45, 1.05, boxstyle="round,pad=0.03,rounding_size=0.12",
                                facecolor=PALE_BLUE, edgecolor=TEAL, lw=2.2, zorder=2))
    ax.text(9.58, 1.28, "序贯确认通过 → 双源绑定 / 单源合并",
            ha="center", va="center", fontsize=13.0, fontweight="bold", color=TEAL, zorder=3)
    ax.text(9.58, 0.82, "接入第二源进入融合，或合并互补单源航迹",
            ha="center", va="center", fontsize=11.0, color=TEXT, zorder=3)
    ax.annotate("", xy=(cx, 1.64), xytext=(cx, cy - hh - 0.03), arrowprops=arr)
    ax.text(cx + 0.25, 1.88, "是", ha="left", va="center", fontsize=13.5, fontweight="bold", color=TEAL)

    ax.add_patch(FancyBboxPatch((0.15, 0.55), 5.90, 1.05, boxstyle="round,pad=0.03,rounding_size=0.12",
                                facecolor="white", edgecolor=NAVY, lw=2.1, zorder=2))
    ax.text(3.10, 1.28, "已绑定双源航迹生命周期管理",
            ha="center", va="center", fontsize=13.0, fontweight="bold", color=NAVY, zorder=3)
    ax.text(3.10, 0.82, "移出自由指派集合防冲突；连续失联超限 (8 帧) 解绑释放",
            ha="center", va="center", fontsize=11.5, color=TEXT, zorder=3)
    ax.annotate("", xy=(6.10, 1.08), xytext=(7.31, 1.08), arrowprops=arr)
    ax.text(6.70, 1.32, "登记绑定", ha="center", va="center", fontsize=12.0, fontweight="bold", color=NAVY)
    ax.annotate("", xy=(xs[0] + ws[0] / 2, 3.98), xytext=(xs[0] + ws[0] / 2, 1.64), arrowprops=arr_dash)
    ax.text(xs[0] + ws[0] / 2 + 0.14, 2.75, "自由集合更新", ha="left", va="center", fontsize=12.0, fontweight="bold", color=BLUE)

    # 图例
    ax.annotate("", xy=(8.6, 0.18), xytext=(7.8, 0.18), arrowprops=arr)
    ax.text(8.7, 0.18, "主处理流", ha="left", va="center", fontsize=12.0, color=TEXT)
    ax.annotate("", xy=(10.5, 0.18), xytext=(9.7, 0.18), arrowprops=arr_dash)
    ax.text(10.6, 0.18, "反馈 / 暂态保持", ha="left", va="center", fontsize=12.0, color=TEXT)
    save_ppt_fig(fig, "fig5_1_jlga_flow.png")


def draw_ch5_challenge_scenarios():
    """第 4 部分新增开篇挑战页插图：基于真实走廊与盘旋竞争数据展示多目标关联三大挑战。"""
    apply_base_ppt_rc()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 4.4))

    # (a) 真实走廊多目标共视密集竞争态势（直接来自冻结 system_46201_samples.csv）
    df = pd.read_csv(DATA_DIR / "第六章" / "冻结验证" / "system_46201_samples.csv")
    ax1.axhspan(30.36, 31.64, color="#E0ECFF", alpha=0.75, zorder=0, label="142 km 双源共视带")
    ax1.axhline(30.36, color=BLUE, ls="--", lw=1.4, zorder=1)
    ax1.axhline(31.64, color=BLUE, ls="--", lw=1.4, zorder=1)
    first_t = True
    for _, g in df.groupby("target"):
        g = g.sort_values("frame")
        vis = g[(g.geometry_r1 == 1) | (g.geometry_r2 == 1)]
        if len(vis) < 5:
            continue
        ax1.plot(vis.truth_lon, vis.truth_lat, color="#64748B", lw=1.3, alpha=0.75,
                 label="多目标民航航迹" if first_t else None)
        first_t = False
    ax1.set_xlim(105.5, 113.0)
    ax1.set_ylim(28.0, 34.0)
    ax1.set_xlabel("经度 / °E", fontsize=13.5, fontweight="bold")
    ax1.set_ylabel("纬度 / °N", fontsize=13.5, fontweight="bold")
    ax1.set_title("(a) 窄共视带高并发多目标竞争 (S4)", fontsize=14, fontweight="bold", color=NAVY, pad=8)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(ls="--", color="#CBD5E1", alpha=0.75)
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=11.5)
    ax1.tick_params(labelsize=12)

    # (b) 平行伴飞与交叉交会误差椭圆重叠示意（直击位置门限失效痛点）
    t = np.linspace(0, 1, 80)
    # 两架近距平行 (17.2 km) + 一架异向交叉
    ax2.plot(10 + 75 * t, 28 + 18 * t, "-", color=NAVY, lw=2.6, label="目标 A 真实航迹")
    ax2.plot(10 + 75 * t, 45 + 18 * t, "--", color=RED, lw=2.5, label="近距平行伴飞目标 B (17.2 km)")
    ax2.plot(82 - 68 * t, 22 + 50 * t, "-.", color=TEAL, lw=2.5, label="异向交叉干扰目标 C")
    # 误差椭圆重叠区
    th = np.linspace(0, 2 * np.pi, 100)
    for cx, cy, col in [(47, 37, NAVY), (47, 54, RED)]:
        ax2.fill(cx + 18 * np.cos(th), cy + 14 * np.sin(th), color=col, alpha=0.14)
        ax2.plot(cx + 18 * np.cos(th), cy + 14 * np.sin(th), ls=":", color=col, lw=1.6)
    ax2.annotate("误差椭圆大面积重叠\n二维位置门限存在歧义", xy=(48, 45), xytext=(52, 74),
                 fontsize=12.0, fontweight="bold", color=RED,
                 arrowprops=dict(arrowstyle="->", color=RED, lw=2.0),
                 bbox=dict(boxstyle="round,pad=0.28", facecolor=PALE_RED, edgecolor=RED, lw=1.2))
    ax2.set_xlim(4, 92)
    ax2.set_ylim(14, 92)
    ax2.set_xlabel("局部东向距离 / km", fontsize=13.5, fontweight="bold")
    ax2.set_ylabel("局部北向距离 / km", fontsize=13.5, fontweight="bold")
    ax2.set_title("(b) 近距平行与异向交叉匹配歧义 (S2 / S3)", fontsize=14, fontweight="bold", color=NAVY, pad=8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(ls="--", color="#CBD5E1", alpha=0.75)
    ax2.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=11.0)
    ax2.tick_params(labelsize=12)

    fig.tight_layout(w_pad=2.0)
    save_ppt_fig(fig, "ch5_challenge_scenarios.png")


def draw_summary_rmse_waterfall():
    """全文回顾图 1：全链路四阶段定位 RMSE 逐级收敛柱状图（简洁直观，不堆砌口径说明）。"""
    apply_base_ppt_rc()
    fig, ax = plt.subplots(figsize=(11.8, 4.8))

    stages = [
        "阶段 I：未配准原始定位\n(含虚高与设备偏差)",
        "阶段 II：三参数联合配准\n(第 3 章 · 消除系统偏差)",
        "阶段 III：BA-IMM 单源滤波\n(第 4 章 · 抑制噪声与漏检)",
        "阶段 IV：JLGA 关联 + SCC 融合\n(第 5–6 章 · 双源空间分集)",
    ]
    x = np.arange(len(stages))
    w = 0.28

    # 前三阶段双链路并排，第四阶段双源融合汇聚单宽柱
    l1_vals = [91.8, 27.4, 15.28]
    l2_vals = [106.3, 38.8, 22.16]
    fused_val = 12.96

    b1 = ax.bar(x[:3] - w / 2 - 0.02, l1_vals, width=w, color=["#64748B", BLUE, NAVY],
                edgecolor="white", linewidth=1.2, label="链路 1（强站支路）", zorder=3)
    b2 = ax.bar(x[:3] + w / 2 + 0.02, l2_vals, width=w, color=["#94A3B8", "#38A169", TEAL],
                edgecolor="white", linewidth=1.2, label="链路 2（弱站支路）", zorder=3)
    bf = ax.bar([x[3]], [fused_val], width=0.42, color=RED,
                edgecolor="white", linewidth=1.5, label="双源关联融合系统输出", zorder=4)

    for bar in list(b1) + list(b2):
        h = bar.get_height()
        fmt = f"{h:.1f}" if h >= 25 else f"{h:.2f}"
        ax.text(bar.get_x() + bar.get_width() / 2, h + 1.8, f"{fmt} km",
                ha="center", va="bottom", fontsize=12.5, fontweight="bold", color=TEXT, zorder=6)

    ax.text(x[3], fused_val + 2.2, f"{fused_val:.2f} km\n(中位 8.4 km)",
            ha="center", va="bottom", fontsize=13.5, fontweight="bold", color=RED, zorder=6)

    # 阶段间高空清晰阶梯标注（完全避开所有柱顶数字）
    badges = [
        (0.54, 73.0, "系统偏差校正\n误差降低约 66%"),
        (1.56, 56.0, "滤波与漏检抑制\n误差再降 44.2%"),
        (2.54, 44.0, "多源关联融合\n较强站再降 15.0%"),
    ]
    arrows_xy = [
        ((0.36, 73.0), (0.82, 46.0)),
        ((1.38, 56.0), (1.82, 30.0)),
        ((2.38, 44.0), (2.82, 24.0)),
    ]
    for (bx, by, btxt), (_, e_pt) in zip(badges, arrows_xy):
        ax.text(bx, by, btxt, ha="center", va="center", fontsize=12.0, fontweight="bold", color=NAVY,
                bbox=dict(boxstyle="round,pad=0.32", facecolor=PALE_BLUE, edgecolor=BLUE, lw=1.3), zorder=6)
        ax.annotate("", xy=(bx, e_pt[1]), xytext=(bx, by - 7.5),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color=BLUE, lw=2.0), zorder=5)

    ax.set_xticks(x)
    ax.set_xticklabels(stages, fontsize=13.0, fontweight="bold")
    ax.set_ylabel("定位均方根误差 RMSE / km", fontsize=15.0, fontweight="bold")
    ax.set_ylim(0, 122)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", ls="--", color="#CBD5E1", alpha=0.8, zorder=0)
    legend_handles = [
        Patch(facecolor="#64748B", label="未配准原始定位（链路 1 / 2）"),
        Patch(facecolor=BLUE, label="链路 1（配准 / 滤波）"),
        Patch(facecolor=TEAL, label="链路 2（配准 / 滤波）"),
        Patch(facecolor=RED, label="双源关联融合系统输出"),
    ]
    ax.legend(handles=legend_handles, loc="upper right", frameon=True,
              facecolor="white", edgecolor="#CBD5E1", fontsize=12.5)
    fig.tight_layout()
    save_ppt_fig(fig, "ppt_summary_rmse_waterfall.png")


def draw_summary_chapter_gains():
    """全文回顾图 2：第 3–6 章本文方法相对传统基线的关键指标改进对比（1×4 极简双柱图）。"""
    apply_base_ppt_rc()
    fig, axes = plt.subplots(1, 4, figsize=(12.2, 4.6))

    panels = [
        ("(a) 第 3 章 · 时空配准", "虚高失配(20 km)融合 RMSE / km",
         ["未配准", "三参数配准"], [20.21, 13.79], "-31.8%", (0, 25.5), "{:.2f}"),
        ("(b) 第 4 章 · 单源滤波", "NIS 距理论值(3.0)偏差",
         ["标准 IMM", "本文 BA-IMM"], [1.49, 0.20], "一致性偏差 -86.6%", (0, 1.92), "{:.2f}"),
        ("(c) 第 5 章 · 跨源关联", "高并发(S4)平均误关联 / 对",
         ["传统双门限", "本文 JLGA"], [4.22, 0.62], "-85.3%", (0, 5.4), "{:.2f}"),
        ("(d) 第 6 章 · 双源协同", "共视段定位 RMSE / km",
         ["较优单源", "双源融合系统"], [15.28, 12.96], "-15.0% (长度+26.9%)", (0, 19.5), "{:.2f}"),
    ]

    for ax, (title, ylab, labels, vals, gain_txt, ylim, fmt) in zip(axes, panels):
        bars = ax.bar([0, 1], vals, width=0.50, color=["#94A3B8", RED],
                      edgecolor="white", linewidth=1.3, zorder=3)
        for idx_b, bar in enumerate(bars):
            h = bar.get_height()
            col = TEXT if idx_b == 0 else RED
            ax.text(bar.get_x() + bar.get_width() / 2, h + ylim[1] * 0.025, fmt.format(h),
                    ha="center", va="bottom", fontsize=13.0, fontweight="bold", color=col)
        ax.text(0.5, 0.91, gain_txt, transform=ax.transAxes, ha="center", va="center",
                fontsize=12.0, fontweight="bold", color=RED,
                bbox=dict(boxstyle="round,pad=0.26", facecolor=PALE_RED, edgecolor=RED, lw=1.1))
        ax.set_xticks([0, 1])
        ax.set_xticklabels(labels, fontsize=12.5, fontweight="bold")
        ax.set_ylabel(ylab, fontsize=13.0, fontweight="bold")
        ax.set_title(title, fontsize=13.8, fontweight="bold", color=NAVY, pad=10)
        ax.set_ylim(*ylim)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="y", ls="--", color="#CBD5E1", alpha=0.8, zorder=0)
        ax.tick_params(labelsize=12.0)

    fig.tight_layout(w_pad=1.8)
    save_ppt_fig(fig, "ppt_summary_chapter_gains.png")


# =====================================================================
# 2. 投影增强拦截器：直接复用原论文绘图脚本的数据计算，绝不覆盖 Pictures/
# =====================================================================
def enhance_figure_for_ppt(fig, target_name: str = ""):
    """在不改动数据内容的前提下，全面加粗坐标轴、刻度、主曲线并放大字号，同时避免标签重叠。"""
    for ax in fig.axes:
        for sp_name, sp in ax.spines.items():
            if sp.get_visible():
                sp.set_linewidth(max(sp.get_linewidth() * 1.8, 1.55))
        ax.tick_params(which="major", width=1.4, length=4.5)

        # 特殊修复：fig4_0 左图稀疏 x 刻度，防止 108.50..110.00 挤在一起
        if target_name == "fig4_0_scenarios.png" and ax.get_xlim()[0] > 108.0:
            ax.set_xticks([108.5, 109.0, 109.5, 110.0])

        xlabels = [l.get_text() for l in ax.get_xticklabels()]
        has_dense_cn_xticks = len(xlabels) >= 4 and any(any("\u4e00" <= c <= "\u9fff" for c in s) for s in xlabels)
        for lbl in ax.get_xticklabels():
            if has_dense_cn_xticks:
                lbl.set_fontsize(min(max(lbl.get_fontsize() * 1.05, 8.8), 10.2))
            else:
                lbl.set_fontsize(min(max(lbl.get_fontsize() * 1.24, 11.2), 14.0))
            lbl.set_fontfamily(["Microsoft YaHei", "Arial", "SimHei"])
        for lbl in ax.get_yticklabels():
            lbl.set_fontsize(min(max(lbl.get_fontsize() * 1.24, 11.2), 14.0))
            lbl.set_fontfamily(["Microsoft YaHei", "Arial", "SimHei"])

        for axis_lbl in (ax.xaxis.label, ax.yaxis.label):
            txt = axis_lbl.get_text()
            if txt:
                if "₀" in txt:
                    axis_lbl.set_text(txt.replace("₀", "0"))
                axis_lbl.set_fontsize(min(max(axis_lbl.get_fontsize() * 1.24, 12.0), 14.8))
                axis_lbl.set_fontweight("bold")
                axis_lbl.set_fontfamily(["Microsoft YaHei", "Arial", "SimHei"])
        if ax.title.get_text():
            ax.title.set_fontsize(min(max(ax.title.get_fontsize() * 1.22, 12.5), 15.5))
            ax.title.set_fontweight("bold")
            ax.title.set_fontfamily(["Microsoft YaHei", "Arial", "SimHei"])
        leg = ax.get_legend()
        if leg is not None:
            for t in leg.get_texts():
                t.set_fontsize(min(max(t.get_fontsize() * 1.18, 10.0), 13.0))
                t.set_fontfamily(["Microsoft YaHei", "Arial", "SimHei"])
        for txt in ax.texts:
            old_fs = txt.get_fontsize()
            txt.set_fontsize(min(max(old_fs * 1.18, 10.0), 14.0))
            txt.set_fontfamily(["Microsoft YaHei", "Arial", "SimHei"])
            # 若为底部子图注 (a)/(b)，适当下移留出与加粗 xlabel 的安全间距
            if txt.get_transform() == ax.transAxes:
                tx, ty = txt.get_position()
                if ty < -0.05:
                    shift = -0.16 if ty < -0.30 else -0.08
                    txt.set_position((tx, ty + shift))
        for line in ax.get_lines():
            lw = line.get_linewidth()
            if lw and lw > 0.75:
                line.set_linewidth(min(max(lw * 1.38, 1.9), 3.0))

        # 加深加粗逐点定位 / 原始量测散点圆圈（防止投影发浅看不清）
        if target_name in (
            "fig4_4_tracking_demo.png",
            "fig6_3_fusion_spatial.png",
            "fig6_7_adsb_relay2.png",
            "fig6_6_adsb_relay.png",
        ):
            def _darken_rgba(arr, alpha_min=0.84):
                if arr is None or len(arr) == 0:
                    return arr
                out = np.array(arr, dtype=float, copy=True)
                for row in out:
                    if row[3] > 0.01:
                        lum = 0.299 * row[0] + 0.587 * row[1] + 0.114 * row[2]
                        factor = 0.52 if lum > 0.62 else (0.72 if lum > 0.45 else 0.85)
                        row[:3] = np.clip(row[:3] * factor, 0.0, 1.0)
                        row[3] = max(row[3], alpha_min)
                return out

            for coll in ax.collections:
                if hasattr(coll, "get_sizes") and len(coll.get_sizes()) > 0:
                    ec = coll.get_edgecolors()
                    fc = coll.get_facecolors()
                    # 空心圆圈：加深加粗边线；实心散点：加深填充
                    if ec is not None and len(ec) > 0:
                        coll.set_edgecolors(_darken_rgba(ec, alpha_min=0.85))
                    if fc is not None and len(fc) > 0:
                        coll.set_facecolors(_darken_rgba(fc, alpha_min=0.82))
                    coll.set_alpha(None)  # 使用逐色 alpha
                    lws = coll.get_linewidths()
                    if lws is not None and len(lws) > 0:
                        coll.set_linewidths([max(float(v) * 1.45, 1.25) for v in lws])
                    szs = coll.get_sizes()
                    if szs is not None and len(szs) > 0:
                        coll.set_sizes([min(float(s) * 1.25, 38.0) for s in szs])

            if leg is not None and hasattr(leg, "legend_handles"):
                for h in leg.legend_handles:
                    if hasattr(h, "get_edgecolors") and hasattr(h, "set_edgecolors"):
                        ec = h.get_edgecolors()
                        fc = h.get_facecolors()
                        if ec is not None and len(ec) > 0:
                            h.set_edgecolors(_darken_rgba(ec, alpha_min=0.88))
                        if fc is not None and len(fc) > 0:
                            h.set_facecolors(_darken_rgba(fc, alpha_min=0.85))
                        h.set_alpha(None)
                        lws = h.get_linewidths()
                        if lws is not None and len(lws) > 0:
                            h.set_linewidths([max(float(v) * 1.45, 1.25) for v in lws])

    if target_name in ("fig6_2_fusion_compare.png", "fig4_3b_ablation.png"):
        try:
            fig.subplots_adjust(wspace=0.42)
        except Exception:
            pass
    if fig._suptitle is not None:
        fig._suptitle.set_fontsize(min(max(fig._suptitle.get_fontsize() * 1.22, 13.5), 16.5))
        fig._suptitle.set_fontweight("bold")
        fig._suptitle.set_fontfamily(["Microsoft YaHei", "Arial", "SimHei"])


SKIP_OVERRIDE = {
    "fig3_registration_flow.png",
    "fig3_sensitivity.png",
    "fig3_1_crlb_vs_n.png",
    "fig3_registration_demo.png",
    "fig3_2_e7_mismatch.png",
    "fig4_1_baimm_structure.png",
    "fig5_1_jlga_flow.png",
}

PREVIEW_RENAME = {
    "ch5_s4_adsb_hc_dualgate_preview.png": "fig5_4_tracking_demo.png",
    "ch6_65_4fusion_spatial_preview.png": "fig6_3_fusion_spatial.png",
    "ch6_fullchain_5stage_preview.png": "fig6_6_adsb_relay.png",
    "ch6_fullchain_relay2_preview.png": "fig6_7_adsb_relay2.png",
}


def run_source_scripts_redirected():
    orig_savefig = matplotlib.figure.Figure.savefig

    def ppt_savefig(self, fname, *args, **kwargs):
        p = Path(str(fname))
        target_name = PREVIEW_RENAME.get(p.name, p.name)
        if p.suffix.lower() != ".png":
            return  # 跳过 svg/pdf
        if target_name in SKIP_OVERRIDE:
            print(f"[SKIPPED - HAND-CRAFTED] {target_name}")
            return
        enhance_figure_for_ppt(self, target_name)
        kwargs["dpi"] = max(int(kwargs.get("dpi", 240)), 240)
        kwargs["facecolor"] = "white"
        kwargs["bbox_inches"] = "tight"
        kwargs["pad_inches"] = 0.12
        out_path = OUT_DIR / target_name
        orig_savefig(self, out_path, *args, **kwargs)
        print(f"[PPT-UPGRADED OK] {target_name}")

    matplotlib.figure.Figure.savefig = ppt_savefig
    scripts = [
        "_fig_ch2_new.py",
        "_fig_scene_and_registration.py",
        "_fig_ch4_scenarios.py",
        "_fig_ch4_rsm.py",
        "_fig_academic_minimalist.py",
        "_fig_ch5.py",
        "_fig_all_adsb_previews.py",
        "_fig_visual_demos.py",
    ]
    sys.path.insert(0, str(SRC_DIR))
    try:
        for sc in scripts:
            sc_path = SRC_DIR / sc
            if not sc_path.exists():
                print(f"[WARN] missing {sc}")
                continue
            print(f"--- Running {sc} in PPT-redirect mode ---")
            apply_base_ppt_rc()
            try:
                runpy.run_path(str(sc_path), run_name="__main__")
            except Exception as e:
                print(f"[WARN] {sc} raised: {e}")
                traceback.print_exc()
    finally:
        matplotlib.figure.Figure.savefig = orig_savefig


def main():
    draw_fig3_registration_flow()
    draw_fig3_sensitivity()
    draw_fig3_1_crlb_vs_n()
    draw_fig3_registration_demo()
    draw_fig3_2_e7_mismatch()
    draw_fig4_1_baimm_structure()
    draw_fig5_1_jlga_flow()
    draw_ch5_challenge_scenarios()
    draw_summary_rmse_waterfall()
    draw_summary_chapter_gains()
    run_source_scripts_redirected()
    produced = sorted(p.name for p in OUT_DIR.glob("*.png"))
    print(f"\n[ALL DONE] Generated {len(produced)} PPT-dedicated figures in {OUT_DIR}:")
    for name in produced:
        print("  -", name)


if __name__ == "__main__":
    main()
