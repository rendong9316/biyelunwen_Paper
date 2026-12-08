# -*- coding: utf-8 -*-
"""E7 图：初始虚高失配下的融合增益与融合位置误差（50 种子）。

设计口径：
    (a) 融合增益、(b) 融合位置 RMSE；红色为不标定支路，画 50 种子
    均值的 95% 置信区间；三参数标定支路四档失配结果一致，以水平带表示。
数据：
    绘图溯源/数据/第三章/e7_h_mismatch_50seeds.csv
复现：
    python 新稿/绘图溯源/plot_e7.py
    输出 Pictures/fig3_2_e7_mismatch.png（300 dpi）
"""
from pathlib import Path
import csv

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.legend_handler import HandlerTuple

BASE = Path(__file__).resolve().parents[1]          # 新稿/
DATA = BASE / "绘图溯源" / "数据" / "第三章" / "e7_h_mismatch_50seeds.csv"
OUT = BASE / "Pictures" / "fig3_2_e7_mismatch.png"

plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"],
    "font.size": 9,
    "axes.unicode_minus": False,
    "mathtext.fontset": "stix",
    "axes.linewidth": 0.8,
    "xtick.direction": "in",
    "ytick.direction": "in",
})

RED, BLUE, GREY = "#B03A2E", "#1F5FA8", "#6E6E6E"
DS = [0, 10, 20, 40]
T95 = 2.0096  # t_{0.975, 49}

rows = list(csv.DictReader(open(DATA, encoding="utf-8")))


def values(arm, key, d):
    return np.array([float(r[key]) for r in rows
                     if r["arm"] == arm and int(r["h_mismatch_km"]) == d])


def mean_ci(vals):
    m = vals.mean()
    half = T95 * vals.std(ddof=1) / np.sqrt(vals.size)
    return m, half


fig, axes = plt.subplots(1, 2, figsize=(5.71, 2.32), dpi=300)  # 14.5 cm 版心宽
fig.subplots_adjust(left=0.092, right=0.985, top=0.845, bottom=0.235, wspace=0.33)

panels = [
    (axes[0], "gain_pct", "融合增益 / %", "(a) 融合增益随虚高失配的衰减", (0.0, 17.0)),
    (axes[1], "rmse_fused", "融合位置 RMSE / km", "(b) 融合位置误差随虚高失配的增长", (11.0, 34.0)),
]

for ax, key, ylab, title, ylim in panels:
    # 三参数标定：四档失配结果一致，画水平带
    m_cal, ci_cal = mean_ci(values("mle3", key, 0))
    ax.fill_between([-1.5, 41.5], m_cal - ci_cal, m_cal + ci_cal,
                    color=BLUE, alpha=0.13, lw=0, zorder=1)
    ax.plot([-1.5, 41.5], [m_cal, m_cal], color=BLUE, lw=1.4,
            solid_capstyle="round", zorder=2)

    # 不标定：均值与 95% 置信区间
    means, cis = zip(*(mean_ci(values("none", key, d)) for d in DS))
    ax.errorbar(DS, means, yerr=cis, fmt="o-", color=RED, lw=1.4, ms=4.0,
                capsize=2.5, capthick=0.8, elinewidth=0.8, zorder=3)

    ax.set_xlim(-1.5, 41.5)
    ax.set_ylim(*ylim)
    ax.set_xticks(DS)
    ax.set_xlabel("虚高标称失配 d / km", fontsize=9)
    ax.set_ylabel(ylab, fontsize=9)
    ax.set_title(title, fontsize=9.5, pad=4)
    ax.grid(axis="y", color="#D9D9D9", ls="--", lw=0.55, alpha=0.85)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(length=2.5, labelsize=8.5)

handles = [
    Line2D([], [], color=RED, marker="o", lw=1.4, ms=4.0, label="不标定"),
    (Patch(facecolor=BLUE, alpha=0.13, edgecolor="none"),
     Line2D([], [], color=BLUE, lw=1.4)),
]
labels = ["不标定", "三参数标定"]
legend_kw = dict(handles=handles, labels=labels, frameon=False, fontsize=8,
                 handlelength=1.8, borderaxespad=0.3, labelspacing=0.35,
                 handler_map={tuple: HandlerTuple(ndivide=None, pad=0)})
axes[0].legend(loc="lower left", **legend_kw)

# 标注
g0, g40 = mean_ci(values("none", "gain_pct", 0))[0], mean_ci(values("none", "gain_pct", 40))[0]
axes[0].annotate(f"{g0:.1f}% 降至 {g40:.1f}%", xy=(39.4, g40), xytext=(21.0, 7.9),
                 color=RED, fontsize=7.5,
                 arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.7,
                                 shrinkA=0, shrinkB=2, mutation_scale=7))

r0, r40 = mean_ci(values("none", "rmse_fused", 0))[0], mean_ci(values("none", "rmse_fused", 40))[0]
axes[1].annotate(f"{r0:.1f} km 增至 {r40:.1f} km", xy=(39.4, r40), xytext=(12.5, 28.0),
                 color=RED, fontsize=7.5,
                 arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.7,
                                 shrinkA=0, shrinkB=2, mutation_scale=7))

fig.text(0.5, 0.035,
         "误差棒与水平带为 50 种子均值的 95% 置信区间；标定支路四档失配结果一致",
         ha="center", fontsize=7.5, color=GREY)

OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=300, facecolor="white")
plt.close(fig)
print("saved", OUT)

# 正文引用的逐档统计（均值、标准差、负增益种子数）
print("不标定支路逐档统计：")
for d in DS:
    g = values("none", "gain_pct", d)
    print(f"  d={d:>2} km: {g.mean():.2f}% ± {g.std(ddof=1):.2f}%，负增益 {int((g < 0).sum())}/{g.size}")
