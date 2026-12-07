# -*- coding: utf-8 -*-
"""绘制第 1 章 1.3.2 节图 1-2「研究方法与技术路线」。

设计口径：横向三列（研究模块 / 核心处理链路与关键方法 / 机理分析与实验验证）、
纵向五阶段（第 2—6 章），顶部核心问题通栏、底部研究目标与产出通栏。

输出：
    Pictures/fig1_2_tech_route.png            论文正式插图（300 dpi，1892 x 1675）
    绘图溯源/矢量源/fig1_2_tech_route.svg     可编辑矢量源
    绘图溯源/矢量源/fig1_2_tech_route.pdf     矢量 PDF（文字可选中）

复现：python 新稿/绘图溯源/_fig_ch1_route.py
依赖：Chrome（SVG -> PDF）与 PyMuPDF（PDF -> PNG）。
"""

from pathlib import Path
import shutil
import subprocess
import tempfile

BASE = Path(__file__).resolve().parents[1]          # 新稿/
VEC = Path(__file__).resolve().parent / "矢量源"
OUT_PNG = BASE / "Pictures" / "fig1_2_tech_route.png"

W = 1200
MARGIN = 57

# ---------------- 版式参数 ----------------
HEADER_X, HEADER_Y, HEADER_W, HEADER_H = MARGIN, 34, W - 2 * MARGIN, 58

LBL_Y = 126              # 列标题基线
RULE_Y = 138             # 列标题下细线
ROWS_TOP = 152           # 第一行卡片顶部

COL_L_X, COL_L_W = MARGIN, 168
COL_M_X, COL_M_W = 253, 510
COL_R_X, COL_R_W = 791, 352

GAP_ROW = 30             # 行间垂直间距

# ---------------- 配色 ----------------
DEEP = "#244A7C"
MID = "#5279A8"
LIGHT = "#EAF0FA"
GREY = "#F3F5F8"
TEXT = "#303846"
LINE = "#8A9AAF"
BORDER = "#C7D6E9"
GREY_BORDER = "#DFE4EB"

FONT = "Arial, 'Microsoft YaHei', 'Source Han Sans SC', sans-serif"

# ---------------- 内容 ----------------
# 每项为 [(文字, 是否加粗), ...]
ROWS = [
    dict(
        num="第二章", name="建模与场景",
        methods=[
            [("天波双基地量测与目标运动建模", False)],
            [("等效虚高双基地测量模型", True)],
            [("近共视与覆盖互补布设", False)],
        ],
        checks=["ADS-B 真实航迹真值驱动",
                "按时段分离标校集与评估集",
                "场景构建与仿真验证"],
        h=118,
    ),
    dict(
        num="第三章", name="时空配准",
        methods=[
            [("三参数联合时空配准与位置反演", False)],
            [("虚高、同步距离与方位偏置联合估计", False)],
            [("加权最大似然估计", True)],
        ],
        checks=["参数可辨识性分析",
                "Fisher 信息与 Cramér–Rao 下界",
                "配准精度与基线方法对照"],
        h=118,
    ),
    dict(
        num="第四章", name="单站滤波",
        methods=[
            [("断续观测下双链路独立 ", False), ("BA-IMM", True), (" 滤波", False)],
            [("基于 ADS-B 统计先验的转弯率模型锚点", False)],
            [("连续时间生成元模态转移", False)],
            [("置信收缩 ", False), ("EMA", True), (" 与有界标量预测协方差膨胀", False)],
        ],
        checks=["多场景算法对比",
                "关键模块消融实验",
                "单站定位精度与协方差一致性评估"],
        h=140,
    ),
    dict(
        num="第五章", name="跨源配对",
        methods=[
            [("四维联合似然全局在线配对方法（", False), ("JLGA", True), ("）", False)],
            [("位置与速度四维联合似然", False)],
            [("带遗忘因子的跨帧证据累积", False)],
            [("二分图全局一对一指派", False)],
            [("次优排除裕度与竞争判决", False)],
        ],
        checks=["多场景对照与消融实验",
                "关联误配与查准率、查全率评估",
                "加权关联代价与确认延迟分析"],
        h=166,
    ),
    dict(
        num="第六章", name="融合与延续",
        methods=[
            [("相关误差状态融合与覆盖互补航迹延续", False)],
            [("共视段 ", False), ("SCC", True), (" 信息矩阵加权", False)],
            [("单源接力与航迹管理", False)],
        ],
        checks=["不同融合方法的精度收益对比",
                "站间误差相关性分析",
                "持续跟踪能力与覆盖实现率评估"],
        h=118,
    ),
]

rows_h = sum(r["h"] for r in ROWS) + GAP_ROW * (len(ROWS) - 1)
FOOTER_Y = ROWS_TOP + rows_h + 40
FOOTER_H = 56
H = FOOTER_Y + FOOTER_H + 36


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_svg():
    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
      f'viewBox="0 0 {W} {H}" role="img">')
    a('<title>图 1-2 研究方法与技术路线</title>')
    a('<desc>低精度、断续观测条件下的短波双照射源航迹关联与融合技术路线图</desc>')
    a(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>')

    # 顶部核心问题
    a(f'<rect x="{HEADER_X}" y="{HEADER_Y}" width="{HEADER_W}" height="{HEADER_H}" '
      f'rx="4" ry="4" fill="{DEEP}"/>')
    a(f'<text x="{W/2}" y="{HEADER_Y + 37}" text-anchor="middle" font-family="{FONT}" '
      f'font-size="24" font-weight="700" fill="#FFFFFF" letter-spacing="0.4">'
      f'核心问题：低精度、断续观测条件下的短波双照射源航迹关联与融合</text>')

    # 列标题
    cols = [
        (COL_L_X, COL_L_W, "研究模块"),
        (COL_M_X, COL_M_W, "核心处理链路与关键方法"),
        (COL_R_X, COL_R_W, "机理分析与实验验证"),
    ]
    for x, w, label in cols:
        a(f'<text x="{x}" y="{LBL_Y}" font-family="{FONT}" font-size="17" '
          f'font-weight="700" fill="{DEEP}" letter-spacing="0.8">{label}</text>')
        a(f'<line x1="{x}" y1="{RULE_Y}" x2="{x + w}" y2="{RULE_Y}" '
          f'stroke="{BORDER}" stroke-width="1"/>')
        a(f'<line x1="{x}" y1="{RULE_Y}" x2="{x + 26}" y2="{RULE_Y}" '
          f'stroke="{MID}" stroke-width="2.4"/>')

    # 五个研究阶段
    y = ROWS_TOP
    for i, r in enumerate(ROWS):
        h = r["h"]

        # 左：研究模块
        a(f'<rect x="{COL_L_X}" y="{y}" width="{COL_L_W}" height="{h}" rx="4" ry="4" '
          f'fill="{LIGHT}" stroke="{BORDER}" stroke-width="1"/>')
        a(f'<rect x="{COL_L_X}" y="{y + 18}" width="3" height="{h - 36}" '
          f'fill="{MID}" rx="1.5"/>')
        cy = y + h / 2
        a(f'<text x="{COL_L_X + 26}" y="{cy - 7}" font-family="{FONT}" font-size="17.5" '
          f'font-weight="700" fill="{MID}" letter-spacing="1.6">{r["num"]}</text>')
        a(f'<text x="{COL_L_X + 26}" y="{cy + 22}" font-family="{FONT}" font-size="20.5" '
          f'font-weight="700" fill="{DEEP}" letter-spacing="0.5">{r["name"]}</text>')

        # 中：核心方法
        a(f'<rect x="{COL_M_X}" y="{y}" width="{COL_M_W}" height="{h}" rx="4" ry="4" '
          f'fill="#FFFFFF" stroke="{DEEP}" stroke-width="1.2"/>')
        n = len(r["methods"])
        b0 = y + h / 2 - (n - 1) * 27 / 2 + 7.4
        for idx, runs in enumerate(r["methods"]):
            by = b0 + idx * 27
            a(f'<rect x="{COL_M_X + 22}" y="{by - 6.5}" width="5" height="5" fill="{MID}"/>')
            tspans = "".join(
                f'<tspan font-weight="{700 if b else 400}" '
                f'fill="{DEEP if b else TEXT}">{esc(t)}</tspan>'
                for t, b in runs)
            a(f'<text x="{COL_M_X + 38}" y="{by}" font-family="{FONT}" font-size="19.5" '
              f'letter-spacing="0.2">{tspans}</text>')

        # 右：实验验证
        a(f'<rect x="{COL_R_X}" y="{y}" width="{COL_R_W}" height="{h}" rx="4" ry="4" '
          f'fill="{GREY}" stroke="{GREY_BORDER}" stroke-width="1"/>')
        c0 = y + h / 2 - (len(r["checks"]) - 1) * 25 / 2 + 6.7
        for idx, s in enumerate(r["checks"]):
            by = c0 + idx * 25
            a(f'<circle cx="{COL_R_X + 24}" cy="{by - 5}" r="2.4" fill="{LINE}"/>')
            a(f'<text x="{COL_R_X + 36}" y="{by}" font-family="{FONT}" font-size="17.5" '
              f'fill="{TEXT}" letter-spacing="0.2">{esc(s)}</text>')

        # 行间向下箭头
        if i < len(ROWS) - 1:
            ax = COL_M_X + COL_M_W / 2
            y1, y2 = y + h + 6, y + h + 25
            a(f'<line x1="{ax}" y1="{y1}" x2="{ax}" y2="{y2 - 6}" stroke="{LINE}" '
              f'stroke-width="1.4"/>')
            a(f'<polygon points="{ax - 5},{y2 - 6} {ax + 5},{y2 - 6} {ax},{y2}" '
              f'fill="{LINE}"/>')

        y += h + GAP_ROW

    # 底部研究目标与产出
    a(f'<rect x="{HEADER_X}" y="{FOOTER_Y}" width="{HEADER_W}" height="{FOOTER_H}" '
      f'rx="4" ry="4" fill="{LIGHT}" stroke="{DEEP}" stroke-width="1.4"/>')
    a(f'<text x="{W/2}" y="{FOOTER_Y + 35}" text-anchor="middle" font-family="{FONT}" '
      f'font-size="19" letter-spacing="0.2">'
      f'<tspan font-weight="700" fill="{DEEP}">研究目标与产出：</tspan>'
      f'<tspan fill="{TEXT}">贯通建模—配准—滤波—关联—融合全链路，形成低精度断续观测下的双源航迹关联与融合方法体系</tspan>'
      f'</text>')
    a("</svg>")
    return "\n".join(out)


def find_chrome():
    candidates = [
        Path(r"C:/Program Files/Google/Chrome/Application/chrome.exe"),
        Path(r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
        Path(r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
        Path(r"C:/Program Files/Microsoft/Edge/Application/msedge.exe"),
    ]
    for path in candidates:
        if path.is_file():
            return path
    found = shutil.which("chrome") or shutil.which("msedge")
    if found:
        return Path(found)
    raise RuntimeError("未找到 Chrome/Edge，无法导出 PDF")


def export(svg_text):
    VEC.mkdir(parents=True, exist_ok=True)
    svg_path = VEC / "fig1_2_tech_route.svg"
    pdf_path = VEC / "fig1_2_tech_route.pdf"
    svg_path.write_text(svg_text, encoding="utf-8")

    page_w, page_h = 160, round(160 * H / W, 2)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        html = tmp / "wrap.html"
        html.write_text(
            "<!DOCTYPE html><html><head><meta charset='utf-8'><style>\n"
            f"@page {{ size: {page_w}mm {page_h}mm; margin: 0; }}\n"
            "html,body{margin:0;padding:0;background:#fff}\n"
            f"img{{display:block;width:{page_w}mm;height:auto}}\n"
            "</style></head><body><img src='"
            + svg_path.as_uri() + "'></body></html>",
            encoding="utf-8")

        chrome = find_chrome()
        subprocess.run([
            str(chrome), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}", html.as_uri(),
        ], check=True, capture_output=True, timeout=120)

    import fitz
    doc = fitz.open(pdf_path)
    pix = doc[0].get_pixmap(dpi=300)
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    pix.save(OUT_PNG)
    return svg_path, pdf_path, (pix.width, pix.height)


if __name__ == "__main__":
    svg_path, pdf_path, size = export(build_svg())
    print("SVG:", svg_path)
    print("PDF:", pdf_path)
    print("PNG:", OUT_PNG, size)
