# -*- coding: utf-8 -*-
"""第 5 章多目标跨源关联与跟踪效果示意图（回应审阅意见：补充仿真跟踪效果展示）。

数据来源：绘图溯源/数据/第六章/冻结验证/system_46201_samples.csv（单接收站覆盖互补主场景）
输出：Pictures/fig5_4_tracking_demo.png
复现：
  cd 格式排版
  python 新稿/绘图溯源/_fig_ch5_tracking_demo.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
DATA = HERE / "数据" / "第六章" / "冻结验证" / "system_46201_samples.csv"
OUT = HERE.parent / "Pictures" / "fig5_4_tracking_demo.png"

plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"],
    "font.size": 10,
    "axes.unicode_minus": False,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

C_L1 = "#2471a3"
C_L2 = "#1e8449"
C_DUAL = "#b03a2e"


def main():
    df = pd.read_csv(DATA)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.7))

    # (a) 全走廊多目标跨源关联与跟踪态势
    ax1.axhspan(30.36, 31.64, color="#f2eef7", alpha=0.85, zorder=0, label="双源共视带")
    ax1.axhline(30.36, color="0.55", ls="--", lw=0.7, zorder=1)
    ax1.axhline(31.64, color="0.55", ls="--", lw=0.7, zorder=1)

    l_truth = l_s1 = l_dual = False
    for tid, g in df.groupby("target"):
        g = g.sort_values("frame")
        vis = g[(g.geometry_r1 == 1) | (g.geometry_r2 == 1)]
        if len(vis) < 5:
            continue
        ax1.plot(vis.truth_lon, vis.truth_lat, color="0.78", lw=0.75, zorder=1,
                 label="ADS-B 参考航迹" if not l_truth else None)
        l_truth = True
        s1 = vis[vis.n_sources == 1]
        if len(s1) > 0:
            ax1.scatter(s1.system_lon, s1.system_lat, s=5, color=C_L1, alpha=0.45, zorder=2,
                        label="单源维持航迹点" if not l_s1 else None)
            l_s1 = True
        s2 = vis[vis.n_sources == 2]
        if len(s2) > 0:
            ax1.scatter(s2.system_lon, s2.system_lat, s=7, color=C_DUAL, alpha=0.75, zorder=3,
                        label="跨源关联双源航迹点" if not l_dual else None)
            l_dual = True

    ax1.set_xlim(104.5, 112.5)
    ax1.set_ylim(27.8, 34.2)
    ax1.set_xlabel("经度 / °E")
    ax1.set_ylabel("纬度 / °N")
    ax1.grid(ls=":", color="0.85")
    ax1.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.9, fontsize=8.5, markerscale=1.6)
    ax1.text(0.5, -0.18, "(a) 主场景多目标跨源关联与跟踪空间分布",
             transform=ax1.transAxes, ha="center", va="top", fontsize=10.5)

    # (b) 选取 3 条具有代表性的共视双源长航迹展示双链路局部航迹 -> 关联后系统航迹
    cand = []
    for tid, g in df.groupby("target"):
        n2 = int((g.n_sources == 2).sum())
        if n2 >= 12:
            cand.append((n2, int(tid)))
    cand.sort(reverse=True)
    picked = [tid for _, tid in cand[:3]]

    ax2.axhspan(30.36, 31.64, color="#f2eef7", alpha=0.75, zorder=0)
    ax2.axhline(30.36, color="0.55", ls="--", lw=0.7, zorder=1)
    ax2.axhline(31.64, color="0.55", ls="--", lw=0.7, zorder=1)

    first = True
    lons_all, lats_all = [], []
    for idx_t, tid in enumerate(picked):
        g = df[df.target == tid].sort_values("frame")
        vis = g[(g.geometry_r1 == 1) | (g.geometry_r2 == 1)]
        lons_all.extend(vis.truth_lon.dropna().tolist())
        lats_all.extend(vis.truth_lat.dropna().tolist())
        ax2.plot(vis.truth_lon, vis.truth_lat, color="#111111", lw=1.6, zorder=3,
                 label="真值航迹" if first else None)
        g1 = vis[vis.r1_lon.notna()]
        g2 = vis[vis.r2_lon.notna()]
        gs = vis[vis.n_sources == 2]
        ax2.plot(g1.r1_lon, g1.r1_lat, "--", color=C_L1, lw=1.0, alpha=0.8, zorder=2,
                 label="链路 1 局部航迹" if first else None)
        ax2.plot(g2.r2_lon, g2.r2_lat, ":", color=C_L2, lw=1.2, alpha=0.85, zorder=2,
                 label="链路 2 局部航迹" if first else None)
        ax2.plot(gs.system_lon, gs.system_lat, "-", color=C_DUAL, lw=2.0, zorder=4,
                 label="关联确认后双源输出" if first else None)
        # 标注目标编号
        mid = vis.iloc[len(vis) // 2]
        ax2.annotate(f"目标#{tid}", (mid.truth_lon, mid.truth_lat),
                     xytext=(5, 4), textcoords="offset points", fontsize=8.5, color="#222222")
        first = False

    if lons_all:
        ax2.set_xlim(min(lons_all) - 0.5, max(lons_all) + 0.6)
        ax2.set_ylim(min(lats_all) - 0.3, max(lats_all) + 0.3)
    ax2.set_xlabel("经度 / °E")
    ax2.set_ylabel("纬度 / °N")
    ax2.grid(ls=":", color="0.85")
    ax2.legend(loc="best", frameon=True, facecolor="white", framealpha=0.9, fontsize=8.5)
    ax2.text(0.5, -0.18, "(b) 典型目标双链路局部航迹与跨源关联跟踪效果",
             transform=ax2.transAxes, ha="center", va="top", fontsize=10.5)

    fig.tight_layout(w_pad=2.2)
    fig.subplots_adjust(bottom=0.19)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=300, facecolor="white")
    plt.close(fig)
    print("saved", OUT, "picked targets:", picked)


if __name__ == "__main__":
    main()
