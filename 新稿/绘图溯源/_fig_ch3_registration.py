"""第三章中文配准图：仅从溯源数据与解析公式重绘，不复制专利图片。"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
DATA = HERE / '数据/第三章'
OUT = HERE.parent / 'Pictures'
FONT_CN, FONT_WEST = 'SimSun', 'Times New Roman'
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': [FONT_CN, FONT_WEST],
    'font.size': 11, 'axes.unicode_minus': False, 'axes.spines.top': False,
    'axes.spines.right': False, 'mathtext.fontset': 'stix'})
BLUE, RED = '#2471a3', '#b74436'


def save(fig, name):
    fig.savefig(OUT / name, dpi=240, facecolor='white')
    plt.close(fig)
    print('saved', name)


def workflow():
    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    ax.set(xlim=(0, 10), ylim=(0, 5.1)); ax.axis('off')
    nodes = [(0.2, 3.45, 2.75, 1.05, '已匹配参考航迹\n位置、时刻与链路观测'),
             (3.62, 3.45, 2.75, 1.05, '建立参数化观测模型\n虚高、距离偏置、方位偏差'),
             (7.05, 3.45, 2.75, 1.05, '多航迹加权参数估计\n检查收敛与可辨识性'),
             (7.05, 0.95, 2.75, 1.05, '校正观测并更新虚高\n双基地位置重新解算'),
             (3.62, 0.95, 2.75, 1.05, '局部航迹状态与协方差\n对齐至统一比较时刻'),
             (0.2, 0.95, 2.75, 1.05, '跨源关联与状态融合\n校正后的公共空间基准')]
    for x, y, w, h, label in nodes:
        ax.add_patch(Rectangle((x, y), w, h, facecolor='white', edgecolor='black', lw=1.2))
        ax.text(x + w/2, y + h/2, label, ha='center', va='center', fontsize=13.5)
    for start, end in [((2.95,3.975),(3.62,3.975)),((6.37,3.975),(7.05,3.975)),
        ((8.425,3.45),(8.425,2.0)),((7.05,1.475),(6.37,1.475)),((3.62,1.475),(2.95,1.475))]:
        ax.annotate('',xy=end,xytext=start,arrowprops={'arrowstyle':'->','color':'black','lw':1.4})
    ax.text(5.0, 2.72, '同一链路共享参数，两条链路分别估计', ha='center', fontsize=13)
    ax.text(5.0, 0.35, '标校参考用于估计；独立待测航迹的参考位置仅用于评价', ha='center', fontsize=12)
    fig.tight_layout()
    save(fig, 'fig3_registration_flow.png')


def information():
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    cv = np.linspace(.025, .3, 300)
    alpha = np.sqrt(1+cv**2)/cv
    axes[0].plot(cv, alpha, color='black', lw=1.7)
    axes[0].set(xlabel='灵敏度变异系数', ylabel='距离偏置标准差的几何放大因子')
    axes[0].text(0.5, -0.22, '(a) 几何变化影响参数分离', transform=axes[0].transAxes, ha='center', va='top', fontsize=11)
    n = np.geomspace(100, 10000, 150)
    for v, style, col in [(.05,':','0.5'),(.12,'--',BLUE),(.22,'-', 'black')]:
        axes[1].plot(n, 10 / np.sqrt(n) * np.sqrt(1+v*v)/v, style, color=col,
                     lw=1.7, label=f'变异系数 {v:.2f}')
    axes[1].set(xscale='log', yscale='log', xlabel='独立观测样本数',
        ylabel='距离偏置标准差下界 / km')
    axes[1].text(0.5, -0.22, '(b) 相同噪声下的样本积累效应', transform=axes[1].transAxes, ha='center', va='top', fontsize=11)
    axes[1].legend(frameon=False)
    axes[1].text(.97, .95, '距离噪声标准差：10 km', transform=axes[1].transAxes,ha='right',va='top',fontsize=10)
    for ax in axes:
        ax.grid(ls=':', color='.85')
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.22)
    save(fig, 'fig3_1_crlb_vs_n.png')


def sensitivity():
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    rho = np.linspace(300, 1900, 300)
    baseline = 380.0
    for h, style, color, width in [(280, ':', '0.55', 1.3), (300, '-', 'black', 1.8),
                                   (320, '--', '0.35', 1.3)]:
        equal = 8 * h / np.sqrt(rho**2 + 4 * h**2)
        extended = (4 * h / np.sqrt((rho + baseline)**2 + 4 * h**2)
                    + 4 * h / np.sqrt(rho**2 + 4 * h**2))
        axes[0].plot(rho, equal, style, color=color, lw=width, label=f'h = {h} km')
        axes[1].plot(rho, extended, style, color=color, lw=width, label=f'h = {h} km')
    axes[0].set(xlabel=r'地面距离 $\rho_0=\rho_1$ / km',
                ylabel=r'$\partial R_g/\partial h$')
    axes[0].text(0.5, -0.22, '(a) 两段地面距离相等', transform=axes[0].transAxes, ha='center', va='top', fontsize=11)
    axes[1].set(xlabel=r'目标至接收站距离 $\rho_1$ / km')
    axes[1].text(0.5, -0.22, '(b) 目标位于基线延长线', transform=axes[1].transAxes, ha='center', va='top', fontsize=11)
    axes[1].text(.97, .95, r'$\rho_0=\rho_1+380$ km', transform=axes[1].transAxes,
                 ha='right', va='top', fontsize=10)
    for ax in axes:
        ax.grid(ls=':', color='.85')
        ax.legend(frameon=False, fontsize=9)
    for x, y, label, dx, dy in [(1000, 2.06, '2.06', 6, 8), (1900, 1.20, '1.20', -28, 10)]:
        axes[0].plot([x], [y], 'o', ms=4, color='black')
        axes[0].annotate(label, (x, y), xytext=(dx, dy), textcoords='offset points', fontsize=9)
    axes[1].plot([300], [3.11], 'o', ms=4, color='black')
    axes[1].annotate('3.11', (300, 3.11), xytext=(6, 8), textcoords='offset points', fontsize=9)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.22)
    save(fig, 'fig3_sensitivity.png')


def turning():
    table = pd.read_csv(DATA / 'turn_registration.csv')
    meta = json.loads((DATA / 'turn_selection.json').read_text(encoding='utf-8'))
    # 图中局部坐标仅作显示；评价误差由 MATLAB 球面距离计算。
    lon0, lat0 = table.reference_lon.iloc[0], table.reference_lat.iloc[0]
    def xy(prefix):
        return (6371 * np.cos(np.radians(lat0)) * np.radians(table[prefix+'_lon']-lon0),
                6371 * np.radians(table[prefix+'_lat']-lat0))
    tx, ty = xy('reference'); bx, by = xy('before'); axx, ayy = xy('after')
    fig, axs = plt.subplots(1, 2, figsize=(8, 6.2), layout='constrained', sharex=True, sharey=True)
    for ax, x, y, col, title, key in [(axs[0],bx,by,RED,'（a）配准前','before_error_km'),
                                     (axs[1],axx,ayy,BLUE,'（b）配准后','after_error_km')]:
        ax.plot(tx, ty, color='black', lw=1.7, label='ADS-B 参考航迹', zorder=3)
        ax.scatter(x, y, s=14, facecolors='none', edgecolors=col, linewidths=.85,
                   label='雷达定位点', zorder=2)
        ax.scatter([tx.iloc[0]],[ty.iloc[0]], marker='s', s=26, color='black',zorder=4)
        k = len(table)//2
        ax.annotate('',xy=(tx.iloc[k+2],ty.iloc[k+2]),xytext=(tx.iloc[k-2],ty.iloc[k-2]),
                    arrowprops={'arrowstyle':'->','color':'black','lw':1.8})
        ax.text(0.5, -0.15, title.replace('（', '(').replace('）', ')'), transform=ax.transAxes, ha='center', va='top', fontsize=11)
        ax.set_xlabel('相对起点的东向距离 / km')
        ax.set_aspect('equal', adjustable='box')
        ax.grid(ls=':', color='.85')
        ax.legend(frameon=False, fontsize=10,loc='upper left')
        value = np.sqrt(np.mean(table[key]**2))
        ax.text(.04,.04,f'位置均方根误差：{value:.1f} km', transform=ax.transAxes, fontsize=10,
                bbox={'facecolor':'white','edgecolor':'none','pad':3})
    axs[0].set_ylabel('相对起点的北向距离 / km')
    # 相同显示范围，避免视觉缩放夸大效果。
    allx, ally = np.r_[tx,bx,axx], np.r_[ty,by,ayy]
    ylo, yhi = ally.min()-60, ally.max()+140
    midpoint = (allx.min()+allx.max())/2
    halfwidth = (yhi-ylo)*.34
    for ax in axs:
        ax.set_xlim(midpoint-halfwidth,midpoint+halfwidth); ax.set_ylim(ylo,yhi)
    fig.suptitle(f'转弯航迹配准示例（{meta["n_samples"]} 个参考采样点，间隔 30 s）',fontsize=12)
    save(fig, 'fig3_registration_demo.png')


def main():
    OUT.mkdir(exist_ok=True)
    workflow(); sensitivity(); information(); turning()
    mc = pd.read_csv(DATA / 'calibration_mc.csv')
    for st, g in mc.groupby('station'):
        print('station',st,'n=',g.n_obs.iloc[0])
        for value,bound in [('h_km','bound_h_km'),('dR_km','bound_dR_km'),('dtheta_deg','bound_dtheta_deg')]:
            print(value, 'mean',g[value].mean(),'sd',g[value].std(),'bound',g[bound].mean())


if __name__=='__main__':
    main()
