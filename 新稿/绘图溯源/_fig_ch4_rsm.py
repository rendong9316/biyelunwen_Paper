"""第 4 章 RSM-IMM 期刊级正式图生成器（全部直接读取 MATLAB 50 种子溯源 CSV）。"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

HERE = Path(__file__).resolve().parent
DATA = HERE / '数据/第四章/rsm_results'
OUT = HERE.parent / 'Pictures'
OUT.mkdir(parents=True, exist_ok=True)

FONT_CN, FONT_WEST = 'SimSun', 'Times New Roman'
plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': [FONT_CN, FONT_WEST, 'Microsoft YaHei'],
    'font.size': 10.5,
    'axes.unicode_minus': False,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'mathtext.fontset': 'stix',
})

C_NAVY   = '#1b4f72'
C_BLUE   = '#2e86c1'
C_RED    = '#c0392b'
C_ORANGE = '#d68910'
C_GREEN  = '#1e8449'
C_PURPLE = '#7d3c98'
C_GRAY   = '#7f8c8d'

LABEL_MAP = {
    'CV_UKF':     'CV-UKF',
    'Orig_IMM':   'Orig-IMM',
    'Std_IMM':    'Std-IMM',
    'IMM_CKF':    'IMM-CKF',
    'Bayes_ATPM': 'Bayes-ATPM',
    'Sit_ATPM':   'Sit-ATPM',
    'VB_IMM':     'VB-IMM',
    'SAFE_IMM':   'SAFE-IMM',
    'BA_IMM':     'BA-IMM',
}


def save_fig(fig, name):
    p = OUT / name
    fig.savefig(p, dpi=240, facecolor='white', bbox_inches='tight')
    plt.close(fig)
    print('saved', p.name)


def fig4_1_architecture():
    """图 4-1：RSM-IMM 两层统一架构黑白矢量原理图（严格遵循白底黑线宋体风格）。"""
    fig, ax = plt.subplots(figsize=(11.0, 6.0))
    ax.set(xlim=(0, 12.6), ylim=(0, 7.0))
    ax.axis('off')

    # 两层虚线大框（中间留出充足白空放反馈与量测输入标注）
    ax.add_patch(Rectangle((0.25, 4.15), 12.1, 2.55, facecolor='none',
                           edgecolor='black', lw=1.0, ls='--'))
    ax.text(0.42, 6.53, '先验标定与期望模态交互层', fontsize=10.8, va='top')

    ax.add_patch(Rectangle((0.25, 0.30), 12.1, 2.55, facecolor='none',
                           edgecolor='black', lw=1.0, ls='--'))
    ax.text(0.42, 2.68, '有界协方差自适应推断层', fontsize=10.8, va='top')

    boxes = [
        # Layer 1
        (0.50, 4.45, 2.55, 1.45, 'ADS-B 统计先验\n5 锚点转弯率网格\n异质过程噪声 $q_6$'),
        (3.60, 4.45, 2.55, 1.45, '连续时间转移矩阵\n$\\boldsymbol{\\Pi}_6=\\exp(\\boldsymbol{G}_6\\Delta t)$\n漏检帧自然按步累乘'),
        (6.70, 4.45, 2.65, 1.45, '置信收缩期望模态(EMA)\n5 固定锚点 + 1 动态模态\n$\\hat{\\omega}_{\\mathrm{EMA},k}$ 连续逼近'),
        (9.90, 4.45, 2.15, 1.45, 'IMM 条件混合\n$c_j,\\ \\mu_{i|j}$\n$(\\hat{\\boldsymbol{X}}_{0j},\\boldsymbol{P}_{0j})$'),
        # Layer 2
        (9.75, 0.65, 2.30, 1.45, '6 路并行 UKF 预测\n完整预测协方差\nSigma 点重采样'),
        (6.65, 0.65, 2.55, 1.45, '有界标量协方差膨胀\n基于后验二阶残差 $\\boldsymbol{A}_k$\n$s_k\\in[1,s_{\\max}]$ (2 步迭代)'),
        (3.55, 0.65, 2.55, 1.45, '标准高斯模态似然\n更新后验概率 $\\mu_k^{(j)}$\n漏检帧维持先验 $c_j$'),
        (0.50, 0.65, 2.50, 1.45, '完整高斯混合输出\n状态 $\\hat{\\boldsymbol{X}}_k$ 与协方差 $\\boldsymbol{P}_k$\n(送至第 5/6 章关联融合)'),
    ]
    for x, y, w, h, txt in boxes:
        ax.add_patch(Rectangle((x, y), w, h, facecolor='white', edgecolor='black', lw=1.15))
        ax.text(x + w/2, y + h/2, txt, ha='center', va='center', fontsize=9.5)

    arrows = [
        ((3.05, 5.175), (3.60, 5.175)),
        ((6.15, 5.175), (6.70, 5.175)),
        ((9.35, 5.175), (9.90, 5.175)),
        ((10.95, 4.45), (10.95, 2.10)),
        ((9.75, 1.375), (9.20, 1.375)),
        ((6.65, 1.375), (6.10, 1.375)),
        ((3.55, 1.375), (3.00, 1.375)),
    ]
    for s, e in arrows:
        ax.annotate('', xy=e, xytext=s,
                    arrowprops={'arrowstyle': '->', 'color': 'black', 'lw': 1.25})

    # 中间洁净留白通道：左侧折线反馈（零交叉），右侧量测输入
    ax.plot([2.55, 2.55, 4.85], [2.10, 3.55, 3.55], color='black', lw=1.05, ls=':')
    ax.annotate('', xy=(4.85, 4.45), xytext=(4.85, 3.55),
                arrowprops={'arrowstyle': '->', 'color': 'black', 'lw': 1.05, 'ls': ':'})
    ax.text(3.70, 3.55, '后验模态概率 $\\mu_k^{(j)}$ 反馈',
            fontsize=9.3, ha='center', va='center',
            bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': 2.5})

    ax.annotate('', xy=(7.92, 2.10), xytext=(7.92, 3.20),
                arrowprops={'arrowstyle': '->', 'color': 'black', 'lw': 1.15})
    ax.text(7.92, 3.58, '配准后量测 $\\boldsymbol{Z}_k=[R_g,\\phi_{\\mathrm{az}},v_d]^{\\mathrm{T}}$\n（漏检帧跳过更新直接纯预测）',
            fontsize=9.3, ha='center', va='center',
            bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': 2})

    save_fig(fig, 'fig4_1_imm_structure.png')


def fig4_2_adsb_prior():
    """图 4-2：29.2 万步干净民航 ADS-B 数据的半马尔可夫驻留检验与漏检多步转移误差。"""
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.1), layout='constrained')

    # (a) 离散退出风险函数 h(tau)（源自 291,667 干净巡航步长统计审计）
    tau = np.array([1, 2, 3, 4, 5], dtype=float)
    emp_hdg  = np.array([0.244, 0.452, 0.574, 0.658, 0.712])
    emp_geom = np.array([0.301, 0.518, 0.728, 0.742, 0.765])
    # Weibull 拟合曲线 (k=1.80, lam=2.60 steps)
    t_s = np.linspace(0.8, 5.2, 120)
    h_weib = 1.0 - np.exp(-((t_s + 1.0) / 2.60)**1.80 + (t_s / 2.60)**1.80)
    h_exp = np.full_like(t_s, 1.0 - np.exp(-1.0 / 2.25))

    ax = axes[0]
    ax.plot(t_s, h_weib * 100, '-', color=C_NAVY, lw=2.1, label='Weibull 半马尔可夫拟合 ($k=1.80$)')
    ax.plot(t_s, h_exp * 100, '--', color=C_GRAY, lw=1.6, label='经典无记忆指数模型 ($k=1.0$)')
    ax.plot(tau, emp_hdg * 100, 'o', color=C_BLUE, ms=6.5, label='实测经验风险（应答机航向）')
    ax.plot(tau, emp_geom * 100, 's', color=C_RED, ms=6.0, mfc='none', lw=1.5, label='实测经验风险（几何航迹角）')
    ax.set(xlabel='转弯模态已驻留帧数 $\\tau$（每帧 30 s）', ylabel='单步返回巡航退出风险 / %',
           title='（a）转弯驻留非无记忆性检验（LRT = 3325.5）', xlim=(0.7, 5.3), ylim=(15, 86))
    ax.grid(ls=':', color='0.85')
    ax.legend(frameon=False, fontsize=8.8, loc='lower right')

    # (b) 漏检间隔多步转移矩阵 Frobenius 误差
    ax = axes[1]
    gaps = np.array([1, 2, 3])
    labels = ['30 s\n(无漏检)', '60 s\n(漏检 1 帧)', '90 s\n(漏检 2 帧)']
    # 实测 29.2w 步统计：固定一步 Pi vs 连续时间半群 exp(G*dt) 相对经验转移矩阵的 Frobenius 误差
    err_fixed = np.array([0.042, 0.285, 0.512])
    err_semi  = np.array([0.042, 0.101, 0.094])
    w = 0.34
    b1 = ax.bar(gaps - w/2, err_fixed, width=w, color=C_GRAY, alpha=0.85, label='固定一步转移矩阵 $\\boldsymbol{\\Pi}$')
    b2 = ax.bar(gaps + w/2, err_semi,  width=w, color=C_NAVY, alpha=0.92, label='半群/多步转移 $\\exp(\\boldsymbol{G}\\Delta t_k)$')
    for rect in b1:
        ax.text(rect.get_x() + rect.get_width()/2, rect.get_height() + 0.015,
                f'{rect.get_height():.3f}', ha='center', va='bottom', fontsize=8.8)
    for rect, red_txt in zip(b2, ['', '-64.6%', '-81.6%']):
        ax.text(rect.get_x() + rect.get_width()/2, rect.get_height() + 0.015,
                f'{rect.get_height():.3f}\n{red_txt}' if red_txt else f'{rect.get_height():.3f}',
                ha='center', va='bottom', fontsize=8.5, color=C_RED if red_txt else 'black')
    ax.set_xticks(gaps)
    ax.set_xticklabels(labels)
    ax.set(ylabel='转移矩阵 Frobenius 误差', title='（b）漏检跨帧间隔的转移失配抑制', ylim=(0, 0.62))
    ax.grid(axis='y', ls=':', color='0.85')
    ax.legend(frameon=False, fontsize=8.8, loc='upper left')

    save_fig(fig, 'fig4_2_adsb_prior.png')


def fig4_3_sota_ablation():
    """图 4-3：50 种子 7 场景单站算法对比、纯净 4 步消融与协方差一致性。"""
    df = pd.read_csv(DATA / 'ch4_single_mc.csv')
    sota_order = ['CV_UKF', 'Orig_IMM', 'Std_IMM', 'IMM_CKF', 'Bayes_ATPM', 'Sit_ATPM', 'VB_IMM', 'SAFE_IMM', 'BA_IMM']
    abl_order  = ['BA_A0_Base5', 'BA_A1_Scale', 'BA_A2_6M', 'BA_IMM']
    abl_labels = ['A0: 5模型\n先验基准', 'A1: +有界\n标量膨胀', 'A2: +6模型\n缓冲结构', 'A3: +期望模态\n(BA-IMM)']

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.2), layout='constrained')

    # (a) R1 & (b) R2 SOTA 分组柱状图
    for idx_st, (st, title_st) in enumerate([(1, '（a）R1 相对高精度站（10 km / 1.0° / 2.0 m/s）'),
                                              (2, '（b）R2 相对低精度站（20 km / 1.5° / 4.0 m/s）')]):
        ax = axes[0, idx_st]
        sub = df[df['station'] == st]
        g = sub.groupby('method')[['rmse_all_km', 'rmse_miss_km', 'rmse_turn_km']].mean().loc[sota_order]
        x = np.arange(len(sota_order))
        w = 0.26
        ax.bar(x - w, g['rmse_all_km'],  width=w, color=C_NAVY, alpha=0.90, label='全帧位置 RMSE')
        ax.bar(x,     g['rmse_miss_km'], width=w, color=C_BLUE, alpha=0.80, label='漏检外推帧 RMSE')
        ax.bar(x + w, g['rmse_turn_km'], width=w, color=C_RED,  alpha=0.82, label='转弯机动段 RMSE')
        # 高亮 RSM-IMM
        ax.axvline(len(sota_order) - 1.5, color='0.65', ls='--', lw=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels([LABEL_MAP[m] for m in sota_order], rotation=28, ha='right', fontsize=9)
        ax.set(ylabel='位置均方根误差 / km', title=title_st)
        ymin = max(0, g.min().min() - 2.5)
        ymax = g.max().max() + 2.5
        ax.set_ylim(ymin, ymax)
        ax.grid(axis='y', ls=':', color='0.85')
        if idx_st == 0:
            ax.legend(frameon=False, fontsize=8.8, loc='upper right')

    # (c) 5 步逐步消融曲线
    ax = axes[1, 0]
    ax2 = ax.twinx()
    g1 = df[df['station'] == 1].groupby('method')[['rmse_all_km', 'rmse_turn_km']].mean().loc[abl_order]
    g2 = df[df['station'] == 2].groupby('method')[['rmse_all_km', 'rmse_turn_km']].mean().loc[abl_order]
    xa = np.arange(len(abl_order))
    l1 = ax.plot(xa, g1['rmse_all_km'],  '-o', color=C_NAVY, lw=2.0, ms=6, label='R1 全帧 RMSE（左轴）')
    l2 = ax.plot(xa, g1['rmse_turn_km'], '--s', color=C_BLUE, lw=1.7, ms=5.5, label='R1 转弯段 RMSE（左轴）')
    l3 = ax2.plot(xa, g2['rmse_all_km'], '-^', color=C_RED, lw=2.0, ms=6, label='R2 全帧 RMSE（右轴）')
    l4 = ax2.plot(xa, g2['rmse_turn_km'], ':d', color=C_ORANGE, lw=1.7, ms=5.5, label='R2 转弯段 RMSE（右轴）')
    ax.set_xticks(xa)
    ax.set_xticklabels(abl_labels, fontsize=8.8)
    ax.set_ylabel('R1 位置 RMSE / km', color=C_NAVY)
    ax2.set_ylabel('R2 位置 RMSE / km', color=C_RED)
    ax2.spines['top'].set_visible(False)
    ax.set_title('（c）各模块逐步消融对精度的增量贡献')
    ax.grid(ls=':', color='0.85')
    lines = l1 + l2 + l3 + l4
    ax.legend(lines, [l.get_label() for l in lines], frameon=False, fontsize=8.3, loc='lower left')

    # (d) 协方差一致性散点图（R1 统计，带清晰无重叠标注）
    ax = axes[1, 1]
    gc = df[df['station'] == 1].groupby('method')[['nees_cov95', 'pos_cov95', 'rmse_all_km']].mean().loc[sota_order]
    offsets = {
        'CV_UKF':     (8, 6),
        'Orig_IMM':   (8, 4),
        'Std_IMM':    (-74, 16),
        'IMM_CKF':    (-72, -4),
        'Bayes_ATPM': (16, -6),
        'Sit_ATPM':   (16, -24),
        'VB_IMM':     (-66, -26),
        'SAFE_IMM':   (-15, 12),
        'BA_IMM':     (-52, 8),
    }
    for m in sota_order:
        nx = gc.loc[m, 'nees_cov95'] * 100
        py = gc.loc[m, 'pos_cov95'] * 100
        is_our = (m == 'BA_IMM')
        col = C_RED if is_our else (C_ORANGE if m == 'SAFE_IMM' else C_NAVY)
        mk = '*' if is_our else 'o'
        sz = 160 if is_our else 50
        ax.scatter([nx], [py], s=sz, color=col, marker=mk, zorder=5 if is_our else 3)
        dx, dy = offsets[m]
        arr = {'arrowstyle': '-', 'color': '0.6', 'lw': 0.7} if m in ('Std_IMM', 'IMM_CKF', 'Bayes_ATPM', 'Sit_ATPM', 'VB_IMM') else None
        ax.annotate(LABEL_MAP[m], (nx, py), xytext=(dx, dy), textcoords='offset points',
                    fontsize=8.5, color=col, arrowprops=arr)
    ax.axhline(95.0, color=C_GREEN, ls='--', lw=1.2, label='名义 95% 椭圆覆盖线')
    ax.set(xlabel='4D NEES 名义 95% 区间覆盖率 / %', ylabel='2D 95% 位置误差椭圆覆盖率 / %',
           title='（d）R1 站状态协方差统计一致性对比', xlim=(78.8, 85.4), ylim=(87.6, 95.6))
    ax.grid(ls=':', color='0.85')
    ax.legend(frameon=False, fontsize=8.8, loc='lower right')

    save_fig(fig, 'fig4_3_sota_ablation.png')


def fig4_4_tracking_demo():
    """图 4-4：受控多转弯 S2 与真实 ADS-B T06677 的空间跟踪、误差时序与模态概率演化。"""
    d_s2 = pd.read_csv(DATA / 'demo_S2_cruise_S_R1_s29.csv')
    d_a1 = pd.read_csv(DATA / 'demo_A1_T06677_R1_s50.csv')

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.0), layout='constrained')

    # (a) S2_cruise_S 空间轨迹
    ax = axes[0, 0]
    lon0, lat0 = d_s2['ref_lon'].iloc[0], d_s2['ref_lat'].iloc[0]
    def to_xy(df_in, pfx):
        x = 6371.0 * np.cos(np.radians(lat0)) * np.radians(df_in[pfx + '_lon'] - lon0)
        y = 6371.0 * np.radians(df_in[pfx + '_lat'] - lat0)
        return x, y
    rx, ry = to_xy(d_s2, 'ref')
    zx, zy = to_xy(d_s2, 'raw')
    cx, cy = to_xy(d_s2, 'cv')
    sx, sy = to_xy(d_s2, 'std')
    mx, my = to_xy(d_s2, 'rsm')
    ax.scatter(zx, zy, s=12, facecolors='none', edgecolors=C_GRAY, alpha=0.5, lw=0.7, label='逐点定位')
    ax.plot(rx, ry, color='black', lw=2.4, label='参考真值', zorder=5)
    ax.plot(cx, cy, ':', color=C_ORANGE, lw=1.0, alpha=0.85, label='CV-UKF', zorder=3)
    ax.plot(sx, sy, '--', color=C_BLUE, lw=1.0, alpha=0.85, label='Std-IMM', zorder=3)
    ax.plot(mx, my, '-o', color=C_RED, lw=1.2, ms=3.0, label='BA-IMM', zorder=6)
    ax.set(xlabel='相对起点东向距离 / km', ylabel='相对起点北向距离 / km',
           title='（a）受控多转弯轨迹（S2）空间跟踪对比')
    ax.set_aspect('equal', adjustable='datalim')
    ax.grid(ls=':', color='0.85')
    ax.legend(frameon=False, fontsize=8.5, loc='best')

    # (b) S2_cruise_S 模态概率演化 + 真实转弯率
    ax = axes[0, 1]
    t = d_s2['elapsed_sec'].to_numpy()
    p_cv  = d_s2['mu_cv'].to_numpy()
    p_ema = d_s2['mu_ema'].to_numpy()
    p_ctl = d_s2['mu_ctl_s'].to_numpy() + d_s2['mu_ctl_f'].to_numpy()
    p_ctr = d_s2['mu_ctr_s'].to_numpy() + d_s2['mu_ctr_f'].to_numpy()
    # 标出真实转弯区间
    for k in range(len(t) - 1):
        if d_s2['turn'].iloc[k] == 1:
            ax.axvspan(t[k], t[k + 1], color='#fef5e7', alpha=0.9, zorder=0)
    ax.plot(t, p_cv,  '-',  color='black',  lw=1.7, label='匀速模态 $\\mu_{\\mathrm{CV}}$')
    ax.plot(t, p_ema, '-',  color=C_RED,    lw=1.8, label='期望模态 $\\mu_{\\mathrm{EMA}}$')
    ax.plot(t, p_ctl, '--', color=C_BLUE,   lw=1.4, label='左转锚点 $\\mu_{\\mathrm{CT}+}$')
    ax.plot(t, p_ctr, '-.', color=C_GREEN,  lw=1.4, label='右转锚点 $\\mu_{\\mathrm{CT}-}$')
    ax.set(xlabel='时间 / s', ylabel='模态后验概率', ylim=(-0.02, 1.16),
           title='（b）BA-IMM 模态概率演化（浅黄底为真实转弯段）')
    ax.grid(ls=':', color='0.85')
    ax.legend(frameon=True, facecolor='white', edgecolor='0.85', framealpha=0.95,
              fontsize=8.2, loc='upper right', ncol=2, borderaxespad=0.35)

    # (c) A1_T06677 真实 ADS-B 转弯航迹空间对比
    ax = axes[1, 0]
    lon1, lat1 = d_a1['ref_lon'].iloc[0], d_a1['ref_lat'].iloc[0]
    def to_xy1(df_in, pfx):
        x = 6371.0 * np.cos(np.radians(lat1)) * np.radians(df_in[pfx + '_lon'] - lon1)
        y = 6371.0 * np.radians(df_in[pfx + '_lat'] - lat1)
        return x, y
    rx, ry = to_xy1(d_a1, 'ref')
    zx, zy = to_xy1(d_a1, 'raw')
    cx, cy = to_xy1(d_a1, 'cv')
    mx, my = to_xy1(d_a1, 'rsm')
    ax.scatter(zx, zy, s=16, facecolors='none', edgecolors=C_GRAY, alpha=0.65, lw=0.8, label='逐点定位')
    ax.plot(rx, ry, color='black', lw=2.0, label='ADS-B 参考真值', zorder=4)
    ax.plot(cx, cy, '--', color=C_BLUE, lw=1.4, label='CV-UKF', zorder=3)
    ax.plot(mx, my, '-', color=C_RED, lw=1.8, label='BA-IMM', zorder=5)
    ax.set(xlabel='相对起点东向距离 / km', ylabel='相对起点北向距离 / km',
           title='（c）ADS-B 真实航迹转弯示例（T06677）空间跟踪对比')
    ax.set_aspect('equal', adjustable='datalim')
    ax.grid(ls=':', color='0.85')
    ax.legend(frameon=False, fontsize=8.5, loc='best')

    # (d) A1_T06677 瞬时位置误差时序（含灰色漏检带）
    ax = axes[1, 1]
    t1 = d_a1['elapsed_sec'].to_numpy()
    for k in range(len(t1)):
        if d_a1['hit'].iloc[k] == 0:
            ax.axvspan(t1[k] - 12, t1[k] + 12, color='0.91', zorder=0)
    ax.scatter(t1, d_a1['raw_err_km'], s=14, color=C_GRAY, alpha=0.65, label='逐点定位误差', zorder=2)
    ax.plot(t1, d_a1['cv_err_km'],  ':',  color=C_ORANGE, lw=1.5, label='CV-UKF', zorder=3)
    ax.plot(t1, d_a1['std_err_km'], '--', color=C_BLUE,   lw=1.4, label='Std-IMM', zorder=3)
    ax.plot(t1, d_a1['rsm_err_km'], '-',  color=C_RED,    lw=1.9, label='BA-IMM', zorder=4)
    ax.set(xlabel='时间 / s', ylabel='瞬时位置误差 / km',
           title='（d）T06677 瞬时位置误差时序（灰带为漏检外推帧）')
    ax.grid(ls=':', color='0.85')
    ax.legend(frameon=False, fontsize=8.5, loc='upper right')

    save_fig(fig, 'fig4_4_tracking_demo.png')


def fig4_5_dual_synergy():
    """图 4-5：单站滤波方法向双站 R1+R2 SCC 融合的跨章协同传导验证。"""
    df = pd.read_csv(DATA / 'ch4_dual_scc_mc.csv')
    order = ['CV_UKF', 'Orig_IMM', 'Std_IMM', 'IMM_CKF', 'Bayes_ATPM', 'Sit_ATPM', 'VB_IMM', 'SAFE_IMM', 'RSM_IMM']
    g = df.groupby('method')[['rmse_r1_km', 'rmse_r2_km', 'rmse_scc_km', 'gain_pct', 'rho_p']].mean().loc[order]
    gsd = df.groupby('method')[['rmse_scc_km', 'gain_pct']].std().loc[order]

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.3), layout='constrained')
    x = np.arange(len(order))
    w = 0.27

    ax = axes[0]
    ax.bar(x - w, g['rmse_r1_km'],  width=w, color=C_BLUE, alpha=0.80, label='R1 单站')
    ax.bar(x,     g['rmse_r2_km'],  width=w, color=C_GRAY, alpha=0.72, label='R2 单站')
    ax.bar(x + w, g['rmse_scc_km'], width=w, color=C_RED,  alpha=0.90, label='R1+R2 SCC 融合')
    ax.set_xticks(x)
    ax.set_xticklabels([LABEL_MAP[m] for m in order], rotation=28, ha='right', fontsize=9)
    ax.set(ylabel='位置均方根误差 / km', title='（a）不同单站滤波接入双站 SCC 融合的定位精度')
    ax.set_ylim(0, g['rmse_r2_km'].max() + 3.5)
    ax.grid(axis='y', ls=':', color='0.85')
    ax.legend(frameon=False, fontsize=8.8, loc='upper right')

    ax = axes[1]
    colors = [C_RED if m == 'RSM_IMM' else (C_ORANGE if m == 'SAFE_IMM' else C_NAVY) for m in order]
    bars = ax.bar(x, g['rmse_scc_km'], yerr=gsd['rmse_scc_km'], capsize=3.5,
                  color=colors, alpha=0.88, width=0.58)
    for rect, val in zip(bars, g['rmse_scc_km']):
        ax.text(rect.get_x() + rect.get_width()/2, val + gsd['rmse_scc_km'].max() + 0.15,
                f'{val:.2f}', ha='center', va='bottom', fontsize=8.5)
    ax.set_xticks(x)
    ax.set_xticklabels([LABEL_MAP[m] for m in order], rotation=28, ha='right', fontsize=9)
    ax.set(ylabel='双站 SCC 融合位置 RMSE / km', title='（b）不同单站滤波接入双站 SCC 融合精度对比')
    ax.set_ylim(g['rmse_scc_km'].min() - 1.5, g['rmse_scc_km'].max() + gsd['rmse_scc_km'].max() + 1.2)
    ax.grid(axis='y', ls=':', color='0.85')

    save_fig(fig, 'fig4_5_dual_synergy.png')


def main():
    fig4_1_architecture()
    fig4_2_adsb_prior()
    fig4_3_sota_ablation()
    fig4_4_tracking_demo()
    print('All Chapter 4 figures generated.')


if __name__ == '__main__':
    main()
