# -*- coding: utf-8 -*-
"""第 4 章测试集 7 个典型场景轨迹展示图（回应审阅意见：增加数据集直观展示）。

数据来源：绘图溯源/数据/第四章/rsm_scenarios/{S1_straight,S2_cruise_S,S3_strong_turn,
          A1_T06677,A2_T14342,A3_T07010,A4_T18364}.csv
输出：Pictures/fig4_0_scenarios.png
复现：
  cd 格式排版
  python 新稿/绘图溯源/_fig_ch4_scenarios.py
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
DATA = HERE / "数据" / "第四章" / "rsm_scenarios"
OUT = HERE.parent / "Pictures" / "fig4_0_scenarios.png"

plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"],
    "font.size": 10,
    "axes.unicode_minus": False,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

SIM_SCENES = [
    ("S1_straight",    "S1 匀速直线",   "#2471a3", "-"),
    ("S2_cruise_S",    "S2 三段 S 形转弯", "#1e8449", "--"),
    ("S3_strong_turn", "S3 强机动转向",  "#b74436", "-."),
]

ADSB_SCENES = [
    ("A1_T06677", "A1 (T06677)", "#1f5fa8", "-"),
    ("A2_T14342", "A2 (T14342)", "#1e8449", "--"),
    ("A3_T07010", "A3 (T07010)", "#d68910", "-."),
    ("A4_T18364", "A4 (T18364)", "#8e44ad", ":"),
]


def plot_group(ax, items, subcaption):
    for stem, label, col, ls in items:
        df = pd.read_csv(DATA / f"{stem}.csv")
        ax.plot(df["lon"], df["lat"], ls=ls, color=col, lw=1.8, label=label, zorder=3)
        # 起点方形标记
        ax.scatter([df["lon"].iloc[0]], [df["lat"].iloc[0]], marker="s", s=30,
                   color=col, edgecolors="white", linewidths=0.5, zorder=5)
        # 终点箭头指示航向
        n = len(df)
        if n >= 4:
            ax.annotate("", xy=(df["lon"].iloc[-1], df["lat"].iloc[-1]),
                        xytext=(df["lon"].iloc[-3], df["lat"].iloc[-3]),
                        arrowprops=dict(arrowstyle="->", color=col, lw=1.6), zorder=5)
        # 标出转弯段
        turn_df = df[df["turn"] == 1]
        if len(turn_df) > 0:
            ax.scatter(turn_df["lon"], turn_df["lat"], s=10, color=col, alpha=0.35, zorder=2)

    ax.set_xlabel("经度 / °E")
    ax.set_ylabel("纬度 / °N")
    ax.grid(ls=":", color="0.82")
    ax.legend(loc="best", frameon=True, facecolor="white", framealpha=0.88, fontsize=9)
    ax.text(0.5, -0.19, subcaption, transform=ax.transAxes, ha="center", va="top", fontsize=10.5)


def main():
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.4))
    plot_group(axes[0], SIM_SCENES, "(a) 受控仿真场景（S1–S3）")
    plot_group(axes[1], ADSB_SCENES, "(b) 实测 ADS-B 航迹场景（A1–A4）")
    fig.tight_layout(w_pad=2.2)
    fig.subplots_adjust(bottom=0.20)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=300, facecolor="white")
    plt.close(fig)
    print("saved", OUT)


if __name__ == "__main__":
    main()
