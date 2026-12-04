# -*- coding: utf-8 -*-
"""第5章在线跨照射源航迹配对：四场景多算法对比与确认/消融分析。

图5-1 JLGA 在线配对流程图已改由 _fig_frameworks.py 绘制（fig_jlga）。
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2, ncx2, binom
from scipy.optimize import brentq
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

FONT_WEST = 'Times New Roman'
FONT_CN = 'SimSun'
INK = '#000000'
PAPER = '#FFFFFF'
DPI = 240

HERE = Path(__file__).resolve().parent
DATA = HERE / '数据' / '第五章'
OUT = HERE.parent / 'Pictures'

available = {f.name for f in fm.fontManager.ttflist}
for req in (FONT_WEST, FONT_CN):
    if req not in available:
        raise RuntimeError(f'缺少字体：{req}')

plt.rcParams.update({
    'font.family': [FONT_WEST, FONT_CN],
    'axes.unicode_minus': False,
    'font.size': 9.8,
    'text.color': INK,
})


def fig5_2():
    """图 5-2：四类场景下五种在线航迹配对方法的查准率、查全率与加权代价对比。"""
    df = pd.read_csv(DATA / 'ch5_multiscene_mc.csv')
    scenarios = [
        ('S1_corridor',   '（a）S1 常规实测 ADS-B 走廊'),
        ('S2_parallel',   '（b）S2 近距平行编队（17.2 km 径向间距）'),
        ('S3_crossing',   '（c）S3 共视带密集交汇（8 目标多航向）'),
        ('S4_dense_adsb', '（d）S4 高并发实测走廊（峰值并发 27）'),
    ]
    methods = ['nn', 'sequential', 'dualgate', 'mewf', 'jlr_sprt']
    m_labels = ['最近邻\nNN', '序贯\nSeq', '双门限\nDualGate', '多证据\nMEWF', 'JLGA\n（本文）']

    fig, axes = plt.subplots(2, 2, figsize=(10.6, 7.0), layout='constrained')
    x = np.arange(len(methods))
    w = 0.34

    for ax, (sc, title) in zip(axes.flat, scenarios):
        sub = df[df['scenario'] == sc]
        precs, recs, costs = [], [], []
        for m in methods:
            sm = sub[sub['method'] == m]
            precs.append(sm['precision_pct'].mean())
            recs.append(sm['recall_pct'].mean())
            costs.append(sm['weighted_cost'].mean())

        b1 = ax.bar(x - w / 2, precs, w, color='#D9E2EC', edgecolor='#1F2933',
                    linewidth=0.9, label='查准率 (%)')
        b2 = ax.bar(x + w / 2, recs, w, color='#829AB1', edgecolor='#1F2933',
                    linewidth=0.9, hatch='///', label='查全率 (%)')
        # Highlight JLR-SPRT bars slightly darker border
        b1[-1].set_facecolor('#BDD7EE')
        b1[-1].set_linewidth(1.3)
        b2[-1].set_facecolor('#2B6CB0')
        b2[-1].set_linewidth(1.3)

        ax.set_xticks(x, m_labels, fontsize=8.8)
        ax.set_ylabel('查准率 / 查全率 (%)', fontsize=9.2)
        ax.set_ylim(0, 118)
        ax.grid(axis='y', linestyle=':', color='#CCCCCC', linewidth=0.7)
        ax.set_title(title, fontsize=10.2, pad=6)

        ax2 = ax.twinx()
        ln = ax2.plot(x, costs, color='#B91C1C', marker='D', markersize=5.2,
                      linewidth=1.5, linestyle='-', label='加权代价 C', zorder=5)
        # Highlight lowest cost point
        ax2.scatter([x[-1]], [costs[-1]], color='#B91C1C', edgecolor='white',
                    s=56, zorder=6, linewidth=0.9)

        cmax = max(costs)
        ax2.set_ylim(0, cmax * 1.24 if cmax > 0 else 1.0)
        ax2.set_ylabel('加权代价 C', fontsize=9.2, color='#991B1B')
        ax2.tick_params(axis='y', colors='#991B1B')

        for xi, ci in zip(x, costs):
            txt = f'{ci:.1f}' if cmax >= 10 else f'{ci:.2f}'
            y_off = cmax * 0.055
            va = 'bottom'
            if ci > cmax * 0.85:
                y_off = -cmax * 0.065
                va = 'top'
            ax2.text(xi, ci + y_off, txt, ha='center', va=va,
                     fontsize=8.3, color='#991B1B',
                     bbox={'boxstyle': 'round,pad=0.14', 'facecolor': 'white',
                           'edgecolor': 'none', 'alpha': 0.86}, zorder=7)

    h1, l1 = axes[0, 0].get_legend_handles_labels()
    h2, l2 = axes[0, 0].get_shared_x_axes() if False else (None, None)
    # Collect handles cleanly from first panel and its twin
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    leg_handles = [
        Patch(facecolor='#D9E2EC', edgecolor='#1F2933', linewidth=0.9, label='查准率（%）'),
        Patch(facecolor='#829AB1', edgecolor='#1F2933', linewidth=0.9, hatch='///', label='查全率（%）'),
        Patch(facecolor='#2B6CB0', edgecolor='#1F2933', linewidth=1.2, hatch='///', label='JLGA（本文）'),
        Line2D([0], [0], color='#B91C1C', marker='D', markersize=5.2, linewidth=1.5, label='加权代价 C'),
    ]
    fig.legend(handles=leg_handles, loc='upper center', bbox_to_anchor=(0.5, 1.045),
               ncol=4, frameon=True, facecolor='white', edgecolor='#CBD5E1', fontsize=8.8)

    fig.savefig(OUT / 'fig5_2_method_compare.png', dpi=DPI, facecolor=PAPER, bbox_inches='tight')
    plt.close(fig)
    print('Generated fig5_2_method_compare.png')


def confirmation_stats():
    gate = chi2.ppf(0.95, 2)
    p1 = chi2.cdf(gate, 2)
    rows = []
    for m in range(4, 9):
        p0star = brentq(lambda p: binom.sf(m - 1, 8, p) - 0.05, 1e-8, 1 - 1e-8)
        lam = brentq(lambda z: ncx2.cdf(gate, 2, z) - p0star, 1e-9, 1e3)
        rows.append({'M': m, 'N': 8, 'beta': binom.sf(m - 1, 8, p1),
                     'p0_star': p0star, 'delta_min_sigma': np.sqrt(lam)})
    return pd.DataFrame(rows)


def fig5_3():
    """图 5-3：(a) 固定 8 帧窗口理论判别力折中；(b) JLR-SPRT 关键模块逐步消融。"""
    table = confirmation_stats()
    table.to_csv(DATA / 'confirmation_sweep.csv', index=False)

    fig, (ax1, ax_ab) = plt.subplots(1, 2, figsize=(10.6, 4.3), layout='constrained')

    # (a) 固定 8 帧窗口理论折中
    xm = table.M.to_numpy()
    ax1.plot(xm, table.beta, color='#111827', marker='o', lw=1.4, label='同源检出概率 β')
    ax1.set_xlabel('8 帧固定窗口内的确认帧数 M', fontsize=9.4)
    ax1.set_ylabel('同源检出概率 β', fontsize=9.4)
    ax1.set_ylim(0.58, 1.04)
    ax1.set_xticks(xm)
    ax1.grid(ls=':', color='#CCCCCC')
    ax1_r = ax1.twinx()
    ax1_r.plot(xm, table.delta_min_sigma, color='#4B5563', marker='s', ls='--', lw=1.3,
               label='5% 假确认最小分辨偏移')
    ax1_r.set_ylabel('最小可分辨偏移 / σ', fontsize=9.4, color='#374151')
    ax1.axvline(6, color='#6B7280', ls=':', lw=1.0)
    ax1.scatter([6], [table.loc[table.M == 6, 'beta'].iloc[0]],
                facecolors='white', edgecolors='#111827', s=58, zorder=4)
    lns = ax1.get_lines()[:1] + ax1_r.get_lines()
    ax1.legend(lns, [l.get_label() for l in lns], loc='center left',
               frameon=True, facecolor='white', edgecolor='#D1D5DB', fontsize=8.4)
    ax1.set_title('（a）固定 6/8 窗口的检出率与偏移分辨力折中', fontsize=10.0, pad=6)

    # (b) 消融实验：归一化加权代价 C / C_A0（附真实 C 标注）
    ab_csv = DATA / 'ch5_ablation_mc.csv'
    if ab_csv.is_file():
        adf = pd.read_csv(ab_csv)
        scs = [('S2_parallel', 'S2 近距平行'),
               ('S3_crossing', 'S3 密集交汇'),
               ('S4_dense_adsb', 'S4 高并发走廊')]
        vars_order = [
            ('A0_dualgate',  'A0 双门限基线',    '#CBD5E1', ''),
            ('A1_4d_greedy', 'A1 4D证据+贪心',  '#94A3B8', '///'),
            ('A2_4d_global', 'A2 +全局二分图指派', '#60A5FA', ''),
            ('A3_jlr_sprt',  'A3 +次优裕度（JLGA）', '#1D4ED8', ''),
        ]
        gx = np.arange(len(scs))
        bw = 0.19
        for vi, (vk, vl, col, hat) in enumerate(vars_order):
            norms, raws = [], []
            for sc_k, _ in scs:
                base_c = adf[(adf.scenario == sc_k) & (adf.variant == 'A0_dualgate')]['weighted_cost'].mean()
                cur_c = adf[(adf.scenario == sc_k) & (adf.variant == vk)]['weighted_cost'].mean()
                raws.append(cur_c)
                norms.append(cur_c / max(base_c, 1e-6))
            pos = gx + (vi - 1.5) * bw
            bars = ax_ab.bar(pos, norms, bw, color=col, edgecolor='#111827',
                             linewidth=0.85, hatch=hat, label=vl)
            for b, rv in zip(bars, raws):
                lbl = f'{rv:.1f}' if rv >= 1.0 else f'{rv:.2f}'
                ax_ab.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.03,
                           lbl, ha='center', va='bottom', fontsize=7.6, color='#111827')
        ax_ab.axhline(1.0, color='#6B7280', ls='--', lw=0.9)
        ax_ab.set_xticks(gx, [s[1] for s in scs], fontsize=9.0)
        ax_ab.set_ylabel('相对双门限基线的归一化代价 C / C₀', fontsize=9.2)
        ax_ab.set_ylim(0, max(1.38, ax_ab.get_ylim()[1] * 1.15))
        ax_ab.grid(axis='y', ls=':', color='#CCCCCC')
        ax_ab.legend(loc='upper right', frameon=True, facecolor='white',
                     edgecolor='#D1D5DB', fontsize=8.0, ncol=2)
        ax_ab.set_title('（b）关键模块逐步消融（柱顶标注实际加权代价 C）', fontsize=10.0, pad=6)
    else:
        ax_ab.axis('off')

    fig.savefig(OUT / 'fig5_3_decompose.png', dpi=DPI, facecolor=PAPER, bbox_inches='tight')
    plt.close(fig)
    print('Generated fig5_3_decompose.png')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    if (DATA / 'ch5_multiscene_mc.csv').is_file():
        fig5_2()
    fig5_3()
    print('PASS: Chapter 5 figures updated')
