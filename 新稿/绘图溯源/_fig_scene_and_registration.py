# -*- coding: utf-8 -*-
"""按场景目标帧绘制覆盖组成。

从格式排版目录运行：python 新稿/绘图溯源/_fig_scene_and_registration.py
第三章配准图现由 _fig_ch3_registration.py 重绘，本脚本不再复制原图。
"""
from collections import Counter
from pathlib import Path
import importlib.util

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "Pictures"
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location("chapter2_figures", HERE / "_fig_ch2_new.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def main():
    rows = module.read_scene()
    cfg = module.COMP
    counts = Counter()
    for row in rows:
        flags = tuple(module.in_view(row["lon"], row["lat"],
                      (*cfg[key], cfg[center]), cfg["half"])
                      for key, center in (("r1", "c1"), ("r2", "c2")))
        counts[flags] += 1

    n_out = counts[(False, False)]
    n_r1_only = counts[(True, False)]
    n_r2_only = counts[(False, True)]
    n_both = counts[(True, True)]
    n_union = n_r1_only + n_r2_only + n_both
    n_r1_tot = n_r1_only + n_both
    n_r2_tot = n_r2_only + n_both
    assert n_out + n_union == len(rows) and n_union > 0

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.5), gridspec_kw={"width_ratios": [1.05, 1.0]})

    # (a) 有效覆盖区内部三类构成（配色与图2-4一致：蓝仅链路1、绿仅链路2、紫共视）
    labels_a = ["仅链路 1 可见", "仅链路 2 可见", "双源同时可见"]
    vals_a = [n_r1_only, n_r2_only, n_both]
    colors_a = ["#2471a3", "#1e8449", "#7d3c98"]
    bars_a = ax1.bar(labels_a, vals_a, color=colors_a, edgecolor="#222222", linewidth=0.8, width=0.52)
    for bar, val in zip(bars_a, vals_a):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + n_union * 0.012,
                 f"{val:,}\n({val / n_union:.1%})", ha="center", va="bottom", fontsize=9.8)
    ax1.set_ylim(0, max(vals_a) * 1.28)
    ax1.set_ylabel("有效目标帧数（30 s / 帧）")
    ax1.text(0.5, -0.18, f"(a) 有效覆盖区构成（合计 {n_union:,} 帧）",
             transform=ax1.transAxes, ha="center", va="top", fontsize=11)
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.yaxis.grid(True, linestyle=":", alpha=0.5)
    ax1.set_axisbelow(True)

    # (b) 单链路覆盖 vs 双源互补并集覆盖
    labels_b = ["链路 1 单源", "链路 2 单源", "双源并集"]
    vals_b = [n_r1_tot, n_r2_tot, n_union]
    colors_b = ["#5499c7", "#52be80", "#2c3e50"]
    bars_b = ax2.bar(labels_b, vals_b, color=colors_b, edgecolor="#222222", linewidth=0.8, width=0.52)
    for idx, (bar, val) in enumerate(zip(bars_b, vals_b)):
        if idx < 2:
            txt = f"{val:,}\n({val / n_union:.1%})"
        else:
            gain_r1 = (n_union - n_r1_tot) / n_r1_tot
            gain_r2 = (n_union - n_r2_tot) / n_r2_tot
            txt = f"{val:,}\n(较链路 1 +{gain_r1:.1%} / 较链路 2 +{gain_r2:.1%})"
        ax2.text(bar.get_x() + bar.get_width() / 2, val + n_union * 0.015,
                 txt, ha="center", va="bottom", fontsize=9.4)
    ax2.set_ylim(0, n_union * 1.26)
    ax2.set_ylabel("覆盖目标帧数（30 s / 帧）")
    ax2.text(0.5, -0.18, "(b) 单源覆盖与双源并集覆盖对比",
             transform=ax2.transAxes, ha="center", va="top", fontsize=11)
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.yaxis.grid(True, linestyle=":", alpha=0.5)
    ax2.set_axisbelow(True)

    fig.tight_layout(w_pad=2.4)
    fig.subplots_adjust(bottom=0.19)
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / "fig2_3_density.png", dpi=220, facecolor="white")
    plt.close(fig)
    print(f"effective union={n_union} (R1_only={n_r1_only}, R2_only={n_r2_only}, both={n_both}), "
          f"R1_tot={n_r1_tot}, R2_tot={n_r2_tot}, out_of_fov={n_out}, total={len(rows)}")


if __name__ == "__main__":
    main()
