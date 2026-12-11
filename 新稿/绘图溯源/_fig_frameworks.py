# -*- coding: utf-8 -*-
"""第 4—6 章三幅算法结构 / 流程 / 研究框架图的统一风格绘制。

三幅图共用同一套视觉体系：白底，深蓝为主色、蓝灰为辅色、浅蓝仅用于层级区分；
中文宋体、西文 Times New Roman、数学公式 STIX；矩形为处理模块、菱形为判决、
平行四边形为数据输入；实线箭头为数据/处理流，虚线箭头为反馈与暂态保持。

输出（图片宽度按 A4 正文栏宽 6.2 英寸设计，字号即成品字号）：
    Pictures/fig4_1_baimm_structure.png     第 4 章 BA-IMM 滤波结构（600 dpi）
    Pictures/fig5_1_jlga_flow.png           第 5 章 JLGA 在线配对流程（600 dpi）
    Pictures/fig6_2_exp_framework.png      第 6 章 前端滤波影响实验框架（600 dpi）
    绘图溯源/矢量源/<同名>.svg / .pdf        可编辑矢量源

复现：python 新稿/绘图溯源/_fig_frameworks.py
依赖：matplotlib、numpy；系统需安装 SimSun 与 Times New Roman。
"""

from pathlib import Path
import warnings

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import Circle, Polygon, Rectangle

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PIC = BASE / "Pictures"
VEC = HERE / "矢量源"
DPI = 600

# ---------------- 配色（与图 1-3 技术路线图同一套深蓝学术配色） ----------------
NAVY = "#244A7C"      # 主色：标题、核心模块边框
STEEL = "#5279A8"     # 辅色：连线、辅助模块边框
BORDER = "#C7D6E9"    # 层级容器边框
BAND = "#DCE6F2"     # 模块标题带
TINT = "#EAF0FA"     # 数据输入 / 输出等浅色填充
PALE = "#F6F8FB"     # 层级容器底色
TEXT = "#26303D"     # 正文文字
WHITE = "#FFFFFF"

# ---------------- 字体与字号 ----------------
available = {f.name for f in fm.fontManager.ttflist}
for req in ("Times New Roman", "SimSun"):
    if req not in available:
        raise RuntimeError(f"缺少字体：{req}")
plt.rcParams.update({
    # 宋体优先：其西文与 STIX 公式同为 Times 风格衬线；Times 在前时纯中文串不会逐字回退
    "font.family": "sans-serif",
    "font.sans-serif": ["SimSun", "Times New Roman"],
    "mathtext.fontset": "stix",
    "axes.unicode_minus": False,
    "svg.fonttype": "path",
    "pdf.fonttype": 42,
})
FS_TITLE = 7.8     # 模块标题带
FS_BODY = 7.3      # 模块正文
FS_LABEL = 7.2     # 连线与层级标注
FS_SMALL = 6.8     # 注释

LW_BOX, LW_LINE, LW_FRAME = 0.9, 0.9, 0.8
HEAD_LEN, HEAD_HALF = 0.085, 0.036   # 箭头长度与半宽（英寸）
DASH = (0, (4.2, 2.6))


class Diagram:
    """以英寸为坐标单位的画布，并登记每段文字的所属区域用于适配自检。"""

    def __init__(self, name, width, height):
        self.name = name
        self.width, self.height = width, height
        self.fig = plt.figure(figsize=(width, height))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, width)
        self.ax.set_ylim(0, height)
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        self._checks = []   # (text, region, 最小左右留白/pt, 最小上下留白/pt)

    # ---------- 基础图元 ----------
    def text(self, x, y, s, fs=FS_BODY, ha="center", va="center", color=TEXT,
             region=None, pad_x=1.5, pad_y=1.0, **kw):
        t = self.ax.text(x, y, s, ha=ha, va=va, fontsize=fs, color=color,
                         linespacing=1.5, zorder=4, **kw)
        # 所有文字都必须留在画布内，避免图例等无区域文字被裁切
        self._checks.append((t, (0.0, 0.0, self.width, self.height), 1.0, 1.0))
        if region is not None:
            self._checks.append((t, region, pad_x, pad_y))
        return t

    def flow(self, pts, dashed=False, head=True, color=STEEL, lw=LW_LINE):
        """正交折线箭头；pts 为英寸坐标列表，末段末端加箭头。"""
        pts = [np.asarray(p, dtype=float) for p in pts]
        if head:
            last = pts[-1] - pts[-2]
            pts[-1] = pts[-1] - last / np.linalg.norm(last) * HEAD_LEN * 0.9
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color=color, lw=lw, ls=DASH if dashed else "-",
                     solid_capstyle="butt", solid_joinstyle="miter", zorder=2)
        if head:
            a, b = pts[-2], pts[-1]
            d = (b - a) / np.linalg.norm(b - a)
            tip = b + d * HEAD_LEN * 0.9
            n = np.array([-d[1], d[0]])
            base = tip - d * HEAD_LEN
            self.ax.add_patch(Polygon([tip, base + n * HEAD_HALF, base - n * HEAD_HALF],
                                     closed=True, facecolor=color, edgecolor=color,
                                     lw=0.3, zorder=3))

    def junction(self, x, y):
        self.ax.add_patch(Circle((x, y), 0.022, facecolor=STEEL, edgecolor="none", zorder=3))

    def frame(self, x, y, w, h, label=None, dashed=False, fs=FS_TITLE):
        """层级容器：极浅底色 + 细边框；左上角为层级名称。"""
        self.ax.add_patch(Rectangle((x, y), w, h, facecolor=PALE if not dashed else WHITE,
                                    edgecolor=BORDER if not dashed else STEEL,
                                    lw=LW_FRAME, ls=DASH if dashed else "-", zorder=0))
        if label:
            if dashed:
                self.text(x + w / 2, y + h, label, fs=fs, color=NAVY, zorder=4,
                          bbox={"facecolor": WHITE, "edgecolor": "none", "pad": 1.6})
            else:
                self.text(x + 0.08, y + h - 0.115, label, fs=fs, color=NAVY, ha="left")

    def box(self, x, y, w, h, title, lines=(), kind="core", dashed=False,
            band=0.20, fs_title=FS_TITLE, fs_body=FS_BODY):
        """处理模块：顶部标题带 + 居中正文。kind: core / io / aux。"""
        if kind == "core":
            face, edge = WHITE, NAVY
        elif kind == "io":
            face, edge = TINT, NAVY
        else:
            face, edge = WHITE, STEEL
        self.ax.add_patch(Rectangle((x, y), w, h, facecolor=face, edgecolor="none", zorder=1))
        body_y0 = y
        if title:
            self.ax.add_patch(Rectangle((x, y + h - band), w, band, facecolor=BAND,
                                       edgecolor="none", zorder=1))
            self.ax.plot([x, x + w], [y + h - band] * 2, color=BORDER, lw=0.5, zorder=1.5)
            self.text(x + w / 2, y + h - band / 2, title, fs=fs_title, color=NAVY,
                      region=(x, y + h - band, w, band))
            body_y0 = y + 0.03
        self.ax.add_patch(Rectangle((x, y), w, h, facecolor="none", edgecolor=edge,
                                    lw=LW_BOX, ls=DASH if dashed else "-", zorder=3))
        if lines:
            lines = list(lines)
            top = y + h - (band + 0.035 if title else 0.035)
            self.text(x + w / 2, (body_y0 + top) / 2, "\n".join(lines), fs=fs_body,
                      region=(x, body_y0, w, top - body_y0))
        return (x, y, w, h)

    def data(self, x, y, w, h, lines, slant=0.10, fs=FS_BODY):
        """数据输入/输出符号：平行四边形。"""
        pts = [(x + slant, y), (x + w, y), (x + w - slant, y + h), (x, y + h)]
        self.ax.add_patch(Polygon(pts, closed=True, facecolor=TINT, edgecolor=NAVY,
                                  lw=LW_BOX, zorder=3))
        self.text(x + w / 2, y + h / 2, "\n".join(lines), fs=fs,
                  region=(x + slant, y, w - 2 * slant, h))
        return (x, y, w, h)

    def diamond(self, cx, cy, hw, hh, lines, fs=FS_BODY):
        pts = [(cx - hw, cy), (cx, cy + hh), (cx + hw, cy), (cx, cy - hh)]
        self.ax.add_patch(Polygon(pts, closed=True, facecolor=WHITE, edgecolor=NAVY,
                                  lw=LW_BOX, zorder=3))
        self.text(cx, cy, "\n".join(lines), fs=fs, region=(cx - hw * 0.52, cy - hh * 0.52,
                                                           hw * 1.04, hh * 1.04))
        return (cx - hw, cy - hh, 2 * hw, 2 * hh)

    # ---------- 输出 ----------
    def save(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.fig.canvas.draw()
        missing = [str(w.message) for w in caught if "glyph" in str(w.message).lower()]
        if missing:
            raise RuntimeError(self.name + " 存在缺字告警：\n  " + "\n  ".join(missing[:8]))
        renderer = self.fig.canvas.get_renderer()
        to_px = self.ax.transData.transform
        dpi = self.fig.dpi
        bad = []
        for t, (rx, ry, rw, rh), pad_x, pad_y in self._checks:
            bb = t.get_window_extent(renderer)
            (x0, y0), (x1, y1) = to_px((rx, ry)), to_px((rx + rw, ry + rh))
            left, right = (bb.x0 - x0) / dpi * 72, (x1 - bb.x1) / dpi * 72
            bottom, top = (bb.y0 - y0) / dpi * 72, (y1 - bb.y1) / dpi * 72
            if min(left, right) < pad_x or min(bottom, top) < pad_y:
                bad.append(f"{t.get_text()[:26]!r}: 左右留白 {left:.1f}/{right:.1f} pt，"
                           f"上下留白 {bottom:.1f}/{top:.1f} pt")
        if bad:
            raise RuntimeError(self.name + " 文字超出所在区域：\n  " + "\n  ".join(bad))
        PIC.mkdir(parents=True, exist_ok=True)
        VEC.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(PIC / f"{self.name}.png", dpi=DPI, facecolor=WHITE)
        self.fig.savefig(VEC / f"{self.name}.svg", facecolor=WHITE)
        self.fig.savefig(VEC / f"{self.name}.pdf", facecolor=WHITE)
        plt.close(self.fig)
        print(f"saved {self.name}.png/.svg/.pdf")


# =====================================================================
# 图 4-1  BA-IMM 滤波结构：上层先验标定与期望模态交互，下层有界协方差自适应推断
# =====================================================================
def fig_baimm():
    d = Diagram("fig4_1_baimm_structure", 6.2, 3.56)
    xs = [0.11, 1.67, 3.23, 4.79]          # 四列左边界，列宽 1.30
    bw = 1.30
    centers = [x + bw / 2 for x in xs]

    # 上层：y 2.16—3.52，模块 y 2.24—3.22
    d.frame(0.06, 2.16, 6.08, 1.36, "上层：先验标定与期望模态交互层")
    upper = [
        ("ADS-B 统计先验", ["5 锚点转弯率网格 $\\Omega_0$", "异质过程噪声"]),
        ("连续时间转移矩阵", ["$\\boldsymbol{\\Pi}_6=\\exp(\\boldsymbol{G}_6\\Delta t)$",
                         "漏检帧自然按步累乘"]),
        ("置信收缩期望模态 EMA", ["5 固定锚点 + 1 动态模态",
                            "$\\hat{\\omega}_{\\mathrm{EMA},k}$ 连续逼近"]),
        ("IMM 条件混合", ["$c_j,\\ \\mu_{i|j}$", "$\\hat{\\boldsymbol{X}}_{0j},\\boldsymbol{P}_{0j}$"]),
    ]
    for x, (title, lines) in zip(xs, upper):
        d.box(x, 2.24, bw, 0.98, title, lines)

    # 下层：y 0.06—1.42，模块 y 0.14—1.12（执行顺序自右向左）
    d.frame(0.06, 0.06, 6.08, 1.36, "下层：有界协方差自适应推断层")
    lower = [
        ("完整高斯混合输出", ["状态 $\\hat{\\boldsymbol{X}}_k$", "协方差 $\\boldsymbol{P}_k$",
                        "（送至第 5/6 章关联融合）"]),
        ("标准高斯模态似然", ["更新后验概率 $\\mu_k^{(j)}$", "漏检帧维持先验 $c_j$"]),
        ("有界标量协方差膨胀", ["基于后验二阶残差 $\\boldsymbol{A}_k$",
                         "$s_k\\in[1,s_{\\max}]$（2 步迭代）"]),
        ("6 路并行 UKF 预测", ["完整预测协方差", "Sigma 点重采样"]),
    ]
    for x, (title, lines) in zip(xs, lower):
        d.box(x, 0.14, bw, 0.98, title, lines, kind="io" if title.startswith("完整") else "core")

    # 主递推：上层自左向右，右端下行，下层自右向左
    for a, b in zip(centers[:-1], centers[1:]):
        d.flow([(a + bw / 2, 2.73), (b - bw / 2, 2.73)])
    d.flow([(centers[3], 2.24), (centers[3], 1.12)])
    for a, b in zip(centers[:0:-1], centers[-2::-1]):
        d.flow([(a - bw / 2, 0.63), (b + bw / 2, 0.63)])

    # 层间：量测进入协方差膨胀步；后验模态概率反馈至转移与混合
    d.data(centers[2] - 0.78, 1.50, 1.56, 0.58,
           ["配准后量测 $\\boldsymbol{Z}_k$", "$[R_g,\\ \\varphi_{\\mathrm{az}},\\ v_d]^{\\mathrm{T}}$",
            "漏检帧跳过更新"])
    d.flow([(centers[2], 1.50), (centers[2], 1.12)])
    d.flow([(centers[1], 1.12), (centers[1], 2.24)], dashed=True)
    d.text(centers[1] - 0.12, 1.79, "后验模态概率 $\\mu_k^{(j)}$ 反馈", fs=FS_LABEL,
           ha="right", color=NAVY)
    d.save()


# =====================================================================
# 图 5-1  JLGA 在线配对流程：五个阶段—判决—两条路径—系统航迹管理
# =====================================================================
def fig_jlga():
    d = Diagram("fig5_1_jlga_flow", 6.2, 4.06)
    xs = [0.07, 1.44, 2.65, 3.86, 5.07]     # 五列左边界；首列为输入，略宽
    ws = [1.22, 1.06, 1.06, 1.06, 1.06]
    centers = [x + w / 2 for x, w in zip(xs, ws)]

    # 第一行：五个核心阶段
    stages = [
        ("双站自由局部航迹输入", ["四维状态 $\\hat{\\boldsymbol{x}}^k$", "协方差 $\\boldsymbol{P}^k$",
                          "未完成双源绑定"], "io"),
        ("四维联合似然检验", ["速度正则化 $\\sigma_{v,0}$", "联合马氏距离 $D_4^2$",
                       "尺度不变对数似然比"], "core"),
        ("折扣截断证据累积", ["遗忘因子 $\\gamma=0.85$", "下截断 $B_{\\mathrm{low}}=-3$",
                       "累积得分 $L_{ij}(k)$"], "core"),
        ("全局二分图最优指派", ["正证据子图 1 对 1", "最大化总累积得分",
                       "已绑定航迹移出"], "core"),
        ("次优排除裕度判决", ["无竞争：门限 $B_0$", "有竞争：门限 $B_1$",
                       "裕度／门限 $\\geq 1$"], "core"),
    ]
    for x, w, (title, lines, kind) in zip(xs, ws, stages):
        d.box(x, 3.02, w, 0.98, title, lines, kind=kind)
    for (a, wa), (b, wb) in zip(zip(centers[:-1], ws[:-1]), zip(centers[1:], ws[1:])):
        d.flow([(a + wa / 2, 3.51), (b - wb / 2, 3.51)])

    # 第二行：判决与“未达门限”路径
    d.diamond(centers[4], 2.05, 0.54, 0.34, ["达到确认", "门限？"])
    d.flow([(centers[4], 3.02), (centers[4], 2.39)])
    d.box(1.44, 1.72, 2.27, 0.66, "未达到确认门限：维持暂态",
          ["保持单源系统航迹稳定输出", "等待后续证据"], kind="aux", dashed=True)
    d.flow([(centers[4] - 0.54, 2.05), (3.71, 2.05)])
    d.text(4.39, 2.145, "否", fs=FS_LABEL, color=NAVY)
    d.flow([(centers[2], 2.38), (centers[2], 3.02)], dashed=True)
    d.text(centers[2] - 0.10, 2.70, "保留累积证据，下一帧递推", fs=FS_LABEL,
           ha="right", color=NAVY)

    # 第三行：达标路径与已绑定双源航迹管理
    d.box(3.86, 0.66, 2.27, 0.66, "序贯确认通过",
          ["接入第二站源或统一合并", "互补单源系统航迹"], kind="io")
    d.flow([(centers[4], 1.71), (centers[4], 1.32)])
    d.text(centers[4] + 0.10, 1.515, "是", fs=FS_LABEL, ha="left", color=NAVY)
    d.box(0.07, 0.66, 3.09, 0.66, "已绑定双源航迹管理",
          ["冲突排除：已绑定航迹移出自由指派集合",
           "连续失联超限（8 帧）后解绑，释放回自由集合"], kind="aux")
    d.flow([(3.86, 0.99), (3.16, 0.99)])
    d.text(3.51, 1.085, "登记绑定", fs=FS_SMALL, color=NAVY)
    d.flow([(centers[0], 1.32), (centers[0], 3.02)], dashed=True)
    d.text(centers[0] + 0.10, 2.05, "自由集合更新", fs=FS_SMALL, ha="left", color=NAVY)

    # 图例
    d.flow([(4.02, 0.30), (4.42, 0.30)])
    d.text(4.48, 0.30, "处理流", fs=FS_SMALL, ha="left")
    d.flow([(4.92, 0.30), (5.32, 0.30)], dashed=True)
    d.text(5.38, 0.30, "反馈与暂态保持", fs=FS_SMALL, ha="left")
    d.save()


# =====================================================================
# 图 6-2  前端滤波配置对在线融合影响的实验研究框架
# =====================================================================
def fig_exp_framework():
    d = Diagram("fig6_2_exp_framework", 6.2, 2.66)
    ym, yt, yb = 1.20, 1.82, 0.58            # 中线、上支路、下支路中心
    roles = ["场景与数据", "前端滤波对照", "机理诊断", "融合效果评价"]
    cols = [(0.16, 1.20), (1.56, 1.34), (3.36, 1.25), (4.99, 1.05)]
    for (x, w), role in zip(cols, roles):
        d.text(x + w / 2, 2.36, role, fs=FS_LABEL, color=STEEL)

    d.frame(0.06, 0.06, 6.08, 2.54, dashed=True)
    d.text(3.10, 2.575, "受控条件：同一在线链路与配对随机种子；配对固定为双门限 6/8 确认，融合采用 SCC",
           fs=FS_SMALL, color=NAVY, bbox={"facecolor": WHITE, "edgecolor": "none", "pad": 1.6})

    # ① 数据
    d.data(0.16, ym - 0.35, 1.20, 0.70, ["ADS-B 航迹真值", "近共视布设场景", "42 段航迹 · 20 种子"],
           slant=0.07)

    # ② 前端滤波配置对比（两组并行对照）
    d.box(1.56, 0.48, 1.34, 1.44, "单站滤波配置对比", [])
    d.box(1.64, 1.22, 1.18, 0.42, None, ["基线组", "传统宽网格 IMM-UKF"], fs_body=FS_SMALL)
    d.box(1.64, 0.72, 1.18, 0.42, None, ["改进组", "本文 BA-IMM"], kind="io", fs_body=FS_SMALL)
    d.text(2.25, 0.585, "同一过程噪声基线", fs=6.4, color=STEEL)

    # ③ 两路诊断分析
    d.box(3.36, 1.42, 1.25, 0.80, "单站误差与协方差诊断",
          ["RMSE、中位误差与 P90", "NEES 与椭圆覆盖率"])
    d.box(3.36, 0.18, 1.25, 0.80, "两站误差相关性分析",
          ["中心化池化相关系数 $\\rho_{\\mathrm{p}}$", "未中心化指标 $r_{\\mathrm{p}}$"])

    # ④ 汇合：在线融合评价
    d.box(4.99, ym - 0.40, 1.05, 0.80, "在线状态融合评价",
          ["SCC 融合精度与增益", "负增益种子频次", "共同目标—历元样本"], kind="io")

    # 连接：单入 → 分支 → 汇合
    d.flow([(1.36, ym), (1.56, ym)])
    jf, jm = 3.15, 4.80
    d.flow([(2.90, ym), (jf, ym)], head=False)
    d.flow([(jf, yb), (jf, yt)], head=False)
    d.junction(jf, ym)
    d.flow([(jf, yt), (3.36, yt)])
    d.flow([(jf, yb), (3.36, yb)])
    d.flow([(4.61, yt), (jm, yt)], head=False)
    d.flow([(jm, yt), (jm, yb)], head=False)
    d.flow([(4.61, yb), (jm, yb)], head=False)
    d.junction(jm, ym)
    d.flow([(jm, ym), (4.99, ym)])
    d.save()


if __name__ == "__main__":
    fig_baimm()
    fig_jlga()
    fig_exp_framework()
    print("PASS: 三幅框架图已重绘")
