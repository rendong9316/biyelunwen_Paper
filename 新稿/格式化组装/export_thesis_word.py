# -*- coding: utf-8 -*-
"""
一键导出最终版毕业论文 Word 文档（Pandoc + OOXML 深度排版 + Word COM 自动更新目录）。

用法（在任意目录执行均可）：
    python 新稿/格式化组装/export_thesis_word.py
    python 新稿/格式化组装/export_thesis_word.py --pdf          # 同时导出同名 PDF 预览
    python 新稿/格式化组装/export_thesis_word.py --skip-word    # 仅生成 docx，不调用 Word 更新目录
    python 新稿/格式化组装/export_thesis_word.py --keep-tmp     # 保留 _tmp 中间文件便于排错
"""
import argparse
import copy
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt

# =============================================================================
# 路径配置（相对脚本所在目录自动解析）
# =============================================================================
HERE = Path(__file__).resolve().parent
NEW_DRAFT_DIR = HERE.parent               # 格式排版/新稿
FORMAT_ROOT = NEW_DRAFT_DIR.parent        # 格式排版
DEFAULT_MD = NEW_DRAFT_DIR / "论文全文.md"
DEFAULT_REF_DOC = FORMAT_ROOT / "模板1.docx"
DEFAULT_OUT_DOCX = NEW_DRAFT_DIR / "毕业论文_最终版.docx"
TMP_DIR = HERE / "_tmp"

# =============================================================================
# 封面、扉页、摘要与声明元数据（如需修改个人信息或摘要，直接改此处即可）
# =============================================================================
THESIS_TITLE_CN = "短波外辐射源双源航迹关联融合方法研究"
THESIS_TITLE_EN = (
    "RESEARCH ON TRACK ASSOCIATION AND FUSION METHOD\n"
    "FOR SHORT-WAVE EXTERNAL RADIATION SOURCES WITH DUAL ILLUMINATORS"
)
AUTHOR_NAME_COVER = "任  东"
DATE_STR = "2026年12月"
INNER_INFO = [
    ("本  科  生", "任  东"),
    ("学      号", "2023112696"),
    ("指 导 教 师", "耿钧 副教授"),
    ("专      业", "电子与信息工程"),
    ("学      院", "未来技术学院"),
    ("答 辩 日 期", DATE_STR),
    ("学      校", "哈尔滨工业大学"),
]

CN_ABSTRACT = [
    (
        "天波传播模式下的短波双照射源外辐射源雷达利用非合作短波信号与共用接收站实现超视距目标监视，"
        "但电离层传播失配、低量测精度、长采样周期与频繁漏检严重制约了双照射源协同跟踪性能。"
        "本文基于“双发单收”体制，结合实测民航自动相关监视广播（ADS-B）航迹数据，"
        "建立天波双基地量测模型与近共视、覆盖互补两类数据驱动仿真场景，围绕时空配准、单源机动滤波、"
        "跨照射源覆盖区航迹关联与分布式航迹融合四个核心环节展开系统研究。"
    ),
    (
        "针对电离层等效虚高失配与设备系统偏差相互耦合的问题，建立包含等效虚高、同步距离偏置与方位偏差的"
        "三参数联合标定模型，采用多航迹加权最大似然估计实现双照射源链路的时空配准与位置重解算，"
        "并基于 Fisher 信息矩阵推导参数可辨识条件与估计方差下界。仿真验证表明，联合标定能够有效消除"
        "传播模型失配与系统偏差引起的定位偏移，并证实标校参考航迹的距离跨度对解除参数耦合具有关键作用。"
    ),
    (
        "针对天波传播模式下短波外辐射源雷达观测精度低、漏检频繁及目标巡航机动变化的特点，"
        "在交互式多模型无迹卡尔曼滤波（IMM-UKF）框架下提出有界自适应交互式多模型滤波算法（BA-IMM）。"
        "该方法在模型交互层结合民航运动先验引入五锚点网格、连续时间生成元转移矩阵与置信收缩期望模态，"
        "在子滤波器更新层引入基于后验二阶残差矩的单侧有界标量预测协方差膨胀。多种子对比与消融实验表明，"
        "所提方法在全帧定位精度、漏检外推能力与协方差一致性方面均优于多种典型对比算法。"
    ),
    (
        "针对双照射源局部航迹在有限共视窗口与密集多目标条件下难以可靠匹配的问题，"
        "提出四维联合似然全局航迹关联方法（JLGA）。该方法利用速度正则化四维联合似然比刻画位置与速度耦合信息，"
        "结合折扣证据累积、正证据二分图全局一对一指派与竞争裕度双门限准则，将第二源接入与互补单源合并统一管理。"
        "常规走廊、邻近平行航路、共视带密集交汇及高并发走廊四类场景的多种子实验表明，"
        "该方法在稀疏与高歧义条件下均能显著抑制误关联并降低加权关联代价。"
    ),
    (
        "针对双照射源局部航迹估计误差相关的问题，建立无反馈分布式航迹融合误差模型与逆方差加权非负收益边界，"
        "系统比较简单凸组合（SCC）、近似 Bar-Shalom–Campo（BC）、协方差交叉（CI）与快速协方差交叉（FCI）"
        "四种典型融合方法在精度与协方差一致性方面的特点。仿真结果表明，在本文设定的低中度相关观测条件下，"
        "SCC 综合融合性能最优，FCI 具有较好的保守稳健性；覆盖互补场景下的全链路验证进一步证实了系统在"
        "双源共视阶段的融合精度收益以及在单源交替覆盖阶段的持续跟踪能力。"
    ),
]
CN_KEYWORDS = "短波外辐射源雷达；双照射源；时空配准；交互式多模型；航迹关联；分布式融合"

EN_ABSTRACT = [
    (
        "High-frequency (HF) dual-illuminator passive radar operating in skywave propagation mode exploits "
        "non-cooperative illuminators and a shared receiver station for over-the-horizon surveillance. "
        "However, ionospheric propagation mismatch, low measurement accuracy, long sampling intervals, and "
        "frequent missed detections severely constrain cooperative tracking. Based on a dual-transmitter "
        "single-receiver architecture and real civil aviation ADS-B tracks, this thesis establishes skywave "
        "bistatic measurement models and data-driven near-co-visible and coverage-complementary scenarios, "
        "conducting systematic research on spatio-temporal registration, single-source maneuvering filtering, "
        "cross-illuminator track association, and distributed track fusion."
    ),
    (
        "To resolve the coupling between ionospheric equivalent virtual height mismatch and systematic "
        "sensor biases, a three-parameter joint calibration model incorporating virtual height, range zero "
        "bias, and azimuth bias is formulated. Weighted maximum likelihood estimation across multiple "
        "reference tracks is employed for parameter inversion and position re-calculation, while Fisher "
        "information matrix analysis derives the identifiability condition and Cramér–Rao lower bounds. "
        "Simulations verify that joint calibration effectively eliminates systematic positioning offsets "
        "and that reference-track range diversity is essential for decoupling virtual height from range bias."
    ),
    (
        "To cope with coarse measurements, intermittent detections, and cruise maneuvers in skywave passive "
        "radar, a bounded adaptive interacting multiple model filter (BA-IMM) is proposed within the IMM-UKF "
        "framework. At the model interaction level, a physically calibrated five-anchor grid, a continuous-time "
        "Markov generator transition matrix, and a confidence-shrunk expected mode are introduced; at the "
        "sub-filter update level, one-sided bounded scalar predictive covariance inflation based on posterior "
        "second-order residual moments is adopted. Multi-seed comparisons and ablation studies demonstrate "
        "consistent improvements in positioning accuracy, coasting performance, and covariance consistency."
    ),
    (
        "To achieve reliable track matching under limited common-view durations and dense multi-target "
        "ambiguity, a four-dimensional joint-likelihood global association method (JLGA) is developed. It "
        "constructs a velocity-regularized four-dimensional log-likelihood ratio and combines discounted "
        "evidence accumulation, global bipartite one-to-one assignment on positive-evidence edges, and "
        "competitive-margin dual thresholds under a unified track-management criterion. Multi-seed "
        "evaluations across regular corridors, adjacent parallel routes, dense crossings, and high-concurrency "
        "corridors show substantial reductions in false associations and weighted association cost."
    ),
    (
        "To address correlated local estimation errors, a feedback-free distributed track fusion error model "
        "and an analytical non-negative gain boundary for inverse-variance weighting are derived, followed by "
        "a systematic comparison of simple convex combination (SCC), approximate Bar-Shalom–Campo (BC), "
        "covariance intersection (CI), and fast covariance intersection (FCI). Results show that under "
        "low-to-moderate error correlation, SCC achieves the best overall fusion performance while FCI offers "
        "conservative robustness. Full-chain validation under coverage-complementary geometry further confirms "
        "both accuracy gains in common-view segments and continuous tracking capability across alternating "
        "single-source regions."
    ),
]
EN_KEYWORDS = (
    "high-frequency over-the-horizon radar, dual illuminator, spatio-temporal registration, "
    "interacting multiple model, track association, distributed fusion"
)

DECL_ORIG = (
    f"本人郑重声明：此处所提交的本科综合设计（论文）《{THESIS_TITLE_CN}》，"
    "是本人在导师指导下，在哈尔滨工业大学攻读学士学位期间独立进行研究工作所取得的成果，"
    "且综合设计（论文）中除已标注引用文献的部分外不包含他人完成或已发表的研究成果。"
    "对本综合设计（论文）的研究工作做出重要贡献的个人和集体，均已在文中以明确方式注明。"
)
DECL_USE = (
    "本科综合设计（论文）是本科生在哈尔滨工业大学攻读学士学位期间完成的成果，"
    "知识产权归属哈尔滨工业大学。本科综合设计（论文）的使用权限如下："
    "（1）学校可以采用影印、缩印或其他复制手段保存本科生上交的综合设计（论文），"
    "并向有关部门报送本科综合设计（论文）；（2）根据需要，学校可以将本科综合设计（论文）"
    "部分或全部内容编入有关数据库进行检索和提供相应阅览服务；（3）本科生毕业后发表与此"
    "综合设计（论文）研究成果相关的学术论文和其他成果时，应征得导师同意，且第一署名单位"
    "为哈尔滨工业大学。"
)
DECL_CONF = "保密论文在保密期内遵守有关保密规定，解密后适用于此使用权限规定。"
DECL_ACK = "本人知悉本科综合设计（论文）的使用权限，并将遵守有关规定。"

# =============================================================================
# OOXML 常量与底层工具函数
# =============================================================================
M_OMATH = qn("m:oMath")
M_OMATHPARA = qn("m:oMathPara")
W_TC, W_TCPR = qn("w:tc"), qn("w:tcPr")
W_GRIDSPAN, W_VMERGE = qn("w:gridSpan"), qn("w:vMerge")
W_TR, W_GRIDCOL, W_TBLPR = qn("w:tr"), qn("w:gridCol"), qn("w:tblPr")
W_TBLW, W_TBLLAYOUT = qn("w:tblW"), qn("w:tblLayout")


def set_rfonts(rPr, cn="宋体", en="Times New Roman"):
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for k in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        if rFonts.get(qn("w:" + k)) is not None:
            del rFonts.attrib[qn("w:" + k)]
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:cs"), en)
    rFonts.set(qn("w:eastAsia"), cn)


def set_run_font(run, cn="宋体", en="Times New Roman", size=12, bold=False, superscript=False):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    if superscript:
        run.font.superscript = True
    rPr = run._element.get_or_add_rPr()
    set_rfonts(rPr, cn, en)


def set_style_font(style, cn, en, size, bold=False):
    style.font.name = en
    style.font.size = Pt(size)
    style.font.bold = bold
    rPr = style.element.get_or_add_rPr()
    set_rfonts(rPr, cn, en)


def set_first_line_chars(p_or_style, chars=200, size_pt=12):
    el = p_or_style._p if hasattr(p_or_style, "_p") else p_or_style.element
    pPr = el.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        pPr.append(ind)
    for k in ("hanging", "hangingChars", "left", "leftChars"):
        if ind.get(qn("w:" + k)) is not None:
            del ind.attrib[qn("w:" + k)]
    if chars > 0:
        ind.set(qn("w:firstLineChars"), str(chars))
        ind.set(qn("w:firstLine"), str(int(round(size_pt * 20 * chars / 100))))
    else:
        ind.set(qn("w:firstLineChars"), "0")
        ind.set(qn("w:firstLine"), "0")


def set_hanging_chars(p, chars=200, size_pt=10.5):
    pPr = p._p.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        pPr.append(ind)
    for k in ("firstLine", "firstLineChars"):
        if ind.get(qn("w:" + k)) is not None:
            del ind.attrib[qn("w:" + k)]
    tw = int(round(size_pt * 20 * chars / 100))
    ind.set(qn("w:leftChars"), str(chars))
    ind.set(qn("w:left"), str(tw))
    ind.set(qn("w:hangingChars"), str(chars))
    ind.set(qn("w:hanging"), str(tw))


def set_pstyle_id(p, style_id):
    pPr = p._p.get_or_add_pPr()
    ps = pPr.find(qn("w:pStyle"))
    if ps is None:
        ps = OxmlElement("w:pStyle")
        pPr.insert(0, ps)
    ps.set(qn("w:val"), style_id)


def configure_page(sec):
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(3.8)
    sec.bottom_margin = Cm(3.0)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(3.0)
    sec.header_distance = Cm(3.0)
    sec.footer_distance = Cm(2.3)
    sec.different_first_page_header_footer = False


def set_cell_width(tc, twips):
    tcPr = tc.find(W_TCPR)
    if tcPr is None:
        tcPr = OxmlElement("w:tcPr")
        tc.insert(0, tcPr)
    tcW = tcPr.find(qn("w:tcW"))
    if tcW is None:
        tcW = OxmlElement("w:tcW")
        tcPr.append(tcW)
    tcW.set(qn("w:w"), str(twips))
    tcW.set(qn("w:type"), "dxa")


def set_cell_borders(tc, top=None, bottom=None, left=None, right=None):
    tcPr = tc.find(W_TCPR)
    if tcPr is None:
        tcPr = OxmlElement("w:tcPr")
        tc.insert(0, tcPr)
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for side, spec in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        if spec is None:
            continue
        el = tcBorders.find(qn("w:" + side))
        if el is None:
            el = OxmlElement("w:" + side)
            tcBorders.append(el)
        val, sz = spec
        el.set(qn("w:val"), val)
        if val != "none":
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")


def set_table_borders_none(tblEl):
    tblPr = tblEl.find(W_TBLPR)
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tblEl.insert(0, tblPr)
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    tblBorders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        "</w:tblBorders>"
    )
    tblPr.append(tblBorders)


def set_table_cell_margins(tblEl, top=40, bottom=40, left=60, right=60):
    tblPr = tblEl.find(W_TBLPR)
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tblEl.insert(0, tblPr)
    old = tblPr.find(qn("w:tblCellMar"))
    if old is not None:
        tblPr.remove(old)
    mar = parse_xml(
        f'<w:tblCellMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        "</w:tblCellMar>"
    )
    tblPr.append(mar)


# =============================================================================
# Step 1: Pandoc + pandoc-crossref 转换
# =============================================================================
def run_pandoc(md_path: Path, ref_doc: Path, out_raw: Path):
    cmd = [
        "pandoc",
        str(md_path),
        "-o",
        str(out_raw),
        "--filter",
        "pandoc-crossref",
        f"--reference-doc={ref_doc}",
    ]
    print(f"[1/3] 运行 Pandoc: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(md_path.parent), check=True)
    print(f"      生成初稿: {out_raw.name} ({out_raw.stat().st_size / 1024 / 1024:.2f} MB)")


# =============================================================================
# Step 2: OOXML 深度排版与前后置组装
# =============================================================================
def is_formula_table(tbl):
    try:
        if len(tbl.rows) != 1 or len(tbl.columns) != 2:
            return False
    except Exception:
        return False
    tblEl = tbl._tbl
    return bool(tblEl.findall(".//" + M_OMATH) or tblEl.findall(".//" + M_OMATHPARA))


def fix_formula_tables(doc, usable_twips):
    ratios = [0.13, 0.74, 0.13]
    widths = [int(round(usable_twips * r)) for r in ratios]
    widths[1] += usable_twips - sum(widths)
    n = 0
    for tbl in doc.tables:
        if not is_formula_table(tbl):
            continue
        tblEl = tbl._tbl
        grid = tblEl.find(qn("w:tblGrid"))
        if grid is None:
            continue
        grid.insert(0, copy.deepcopy(grid[0]))
        for gc, w in zip(grid.findall(W_GRIDCOL), widths):
            gc.set(qn("w:w"), str(w))
        for tr in tblEl.findall(W_TR):
            tcs = tr.findall(W_TC)
            if not tcs:
                continue
            newTc = copy.deepcopy(tcs[0])
            for child in list(newTc):
                if child.tag != W_TCPR:
                    newTc.remove(child)
            tcPr = newTc.find(W_TCPR)
            if tcPr is not None:
                for tag in (W_GRIDSPAN, W_VMERGE):
                    el = tcPr.find(tag)
                    if el is not None:
                        tcPr.remove(el)
            newTc.append(OxmlElement("w:p"))
            tr.insert(0, newTc)
            for tc, w in zip(tr.findall(W_TC), widths):
                set_cell_width(tc, w)
        set_table_borders_none(tblEl)
        set_table_cell_margins(tblEl, top=20, bottom=20, left=20, right=20)
        for row in tbl.rows:
            for ci, cell in enumerate(row.cells):
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                for p in cell.paragraphs:
                    pf = p.paragraph_format
                    pf.space_before = Pt(3)
                    pf.space_after = Pt(3)
                    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
                    set_first_line_chars(p, 0)
                    if ci == 1:
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    elif ci == 2:
                        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                        for r in p.runs:
                            set_run_font(r, cn="宋体", en="Times New Roman", size=12, bold=False)
        tblPr = tblEl.find(W_TBLPR)
        if tblPr is None:
            tblPr = OxmlElement("w:tblPr")
            tblEl.insert(0, tblPr)
        tblW = tblPr.find(W_TBLW)
        if tblW is None:
            tblW = OxmlElement("w:tblW")
            tblPr.append(tblW)
        tblW.set(qn("w:w"), str(usable_twips))
        tblW.set(qn("w:type"), "dxa")
        layout = tblPr.find(W_TBLLAYOUT)
        if layout is None:
            layout = OxmlElement("w:tblLayout")
            tblPr.append(layout)
        layout.set(qn("w:type"), "fixed")
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        n += 1
    return n


def format_data_tables(doc, usable_twips):
    n = 0
    for tbl in doc.tables:
        if len(tbl.rows) < 2:
            continue
        tblEl = tbl._tbl
        ncols = len(tbl.columns)
        font_sz = 9.0 if ncols >= 7 else 10.5
        set_table_borders_none(tblEl)
        set_table_cell_margins(tblEl, top=45, bottom=45, left=55, right=55)
        tblPr = tblEl.find(W_TBLPR)
        if tblPr is None:
            tblPr = OxmlElement("w:tblPr")
            tblEl.insert(0, tblPr)
        tblW = tblPr.find(W_TBLW)
        if tblW is None:
            tblW = OxmlElement("w:tblW")
            tblPr.append(tblW)
        tblW.set(qn("w:w"), str(usable_twips))
        tblW.set(qn("w:type"), "dxa")
        tblStyle = tblPr.find(qn("w:tblStyle"))
        if tblStyle is not None:
            tblPr.remove(tblStyle)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

        n_rows = len(tbl.rows)
        for ri, row in enumerate(tbl.rows):
            trPr = row._tr.get_or_add_trPr()
            if trPr.find(qn("w:cantSplit")) is None:
                trPr.append(OxmlElement("w:cantSplit"))
            if ri == 0 and trPr.find(qn("w:tblHeader")) is None:
                trPr.append(OxmlElement("w:tblHeader"))
            for cell in row.cells:
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                tc = cell._tc
                top_b = ("single", 12) if ri == 0 else ("none", 0)
                bot_b = (
                    ("single", 12)
                    if ri == n_rows - 1
                    else (("single", 6) if ri == 0 else ("none", 0))
                )
                set_cell_borders(tc, top=top_b, bottom=bot_b, left=("none", 0), right=("none", 0))
                for p in cell.paragraphs:
                    pf = p.paragraph_format
                    pf.space_before = Pt(0)
                    pf.space_after = Pt(0)
                    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
                    set_first_line_chars(p, 0)
                    if ri == 0:
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for r in p.runs:
                        set_run_font(r, cn="宋体", en="Times New Roman", size=font_sz, bold=(ri == 0))
        n += 1
    return n


def format_figures_and_captions(doc):
    cap_pat = re.compile(r"^(图|表)\s*(\d+-\d+)\s*(.*)$")
    n_fig, n_cap = 0, 0
    max_w_emu = int(Cm(14.5))
    max_h_emu = int(Cm(18.0))

    for p in doc.paragraphs:
        drawings = p._p.findall(".//" + qn("w:drawing"))
        if drawings:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf = p.paragraph_format
            pf.space_before = Pt(6)
            pf.space_after = Pt(2)
            pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
            pf.keep_with_next = True
            set_first_line_chars(p, 0)
            for dr in drawings:
                for ext in dr.findall(".//" + qn("wp:extent")):
                    cx = int(ext.get("cx", "0"))
                    cy = int(ext.get("cy", "0"))
                    if cx > 0 and cy > 0:
                        scale = min(1.0, max_w_emu / cx, max_h_emu / cy)
                        if scale < 1.0:
                            new_cx = int(round(cx * scale))
                            new_cy = int(round(cy * scale))
                            ext.set("cx", str(new_cx))
                            ext.set("cy", str(new_cy))
                            for aext in dr.findall(".//" + qn("a:ext")):
                                if aext.get("cx") == str(cx) and aext.get("cy") == str(cy):
                                    aext.set("cx", str(new_cx))
                                    aext.set("cy", str(new_cy))
            n_fig += 1
            continue

        st_name = p.style.name if p.style else ""
        full = p.text.strip()
        m = cap_pat.match(full)
        if m and st_name in ("Image Caption", "Table Caption", "Caption"):
            kind, num, title = m.group(1), m.group(2), m.group(3).strip()
            new_txt = f"{kind}{num}  {title}"
            for child in list(p._p):
                if child.tag != qn("w:pPr"):
                    p._p.remove(child)
            r = p.add_run(new_txt)
            set_run_font(r, cn="宋体", en="Times New Roman", size=10.5, bold=False)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf = p.paragraph_format
            set_first_line_chars(p, 0)
            if kind == "图":
                pf.space_before = Pt(0)
                pf.space_after = Pt(6)
                pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
                pf.keep_with_next = False
            else:
                pf.space_before = Pt(6)
                pf.space_after = Pt(2)
                pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
                pf.line_spacing = 1.25
                pf.keep_with_next = True
            n_cap += 1
    return n_fig, n_cap


def format_citations_superscript(doc):
    cite_pat = re.compile(r"(\[\d+(?:[-,–]\d+)*\])")
    in_ref = False
    n_cites = 0
    for p in doc.paragraphs:
        st_name = p.style.name if p.style else ""
        if st_name == "Heading 1" and "参考文献" in p.text:
            in_ref = True
            continue
        if in_ref or st_name.startswith("Heading") or st_name in ("Image Caption", "Table Caption", "Caption"):
            continue
        for r_el in list(p._p.findall(qn("w:r"))):
            if r_el.find(qn("w:drawing")) is not None or r_el.find(qn("w:fldChar")) is not None:
                continue
            t_el = r_el.find(qn("w:t"))
            if t_el is None or not t_el.text or "[" not in t_el.text:
                continue
            txt = t_el.text
            if not cite_pat.search(txt):
                continue
            parts = cite_pat.split(txt)
            if len(parts) <= 1:
                continue
            prev_el = r_el.getprevious()
            prev_tail = ""
            if prev_el is not None and prev_el.tag == qn("w:r"):
                pt_el = prev_el.find(qn("w:t"))
                if pt_el is not None and pt_el.text:
                    prev_tail = pt_el.text[-2:]

            new_runs = []
            for idx, part in enumerate(parts):
                if not part:
                    continue
                is_cite = bool(cite_pat.fullmatch(part))
                if is_cite:
                    before_str = parts[idx - 1] if idx > 0 else prev_tail
                    if before_str.endswith("文献"):
                        is_cite = False
                nr = copy.deepcopy(r_el)
                nt = nr.find(qn("w:t"))
                nt.text = part
                if part.startswith(" ") or part.endswith(" "):
                    nt.set(qn("xml:space"), "preserve")
                if is_cite:
                    rPr = nr.find(qn("w:rPr"))
                    if rPr is None:
                        rPr = OxmlElement("w:rPr")
                        nr.insert(0, rPr)
                    va = rPr.find(qn("w:vertAlign"))
                    if va is None:
                        va = OxmlElement("w:vertAlign")
                        rPr.append(va)
                    va.set(qn("w:val"), "superscript")
                    set_rfonts(rPr, cn="宋体", en="Times New Roman")
                    n_cites += 1
                new_runs.append(nr)
            for nr in new_runs:
                r_el.addprevious(nr)
            p._p.remove(r_el)
    return n_cites


def format_body_headings_and_paragraphs(doc):
    for p in doc.paragraphs:
        st_name = p.style.name if p.style else ""
        if st_name.startswith("Heading"):
            set_first_line_chars(p, 0)
            p.paragraph_format.keep_with_next = True
            if st_name == "Heading 1":
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.page_break_before = True
                for r in p.runs:
                    set_run_font(r, cn="黑体", en="Times New Roman", size=18, bold=False)
            elif st_name == "Heading 2":
                for r in p.runs:
                    set_run_font(r, cn="黑体", en="Times New Roman", size=15, bold=False)
            elif st_name == "Heading 3":
                for r in p.runs:
                    set_run_font(r, cn="黑体", en="Times New Roman", size=14, bold=False)
            elif st_name == "Heading 4":
                for r in p.runs:
                    set_run_font(r, cn="黑体", en="Times New Roman", size=12, bold=False)
        elif st_name in ("Normal", "Body Text", "First Paragraph"):
            if p._p.findall(".//" + qn("w:drawing")):
                continue
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf = p.paragraph_format
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
            pf.line_spacing = 1.25
            set_first_line_chars(p, 200, size_pt=12)
            for r in p.runs:
                rPr = r._element.get_or_add_rPr()
                set_rfonts(rPr, cn="宋体", en="Times New Roman")
                r.font.size = Pt(12)


def format_references(doc):
    in_ref = False
    n = 0
    for p in doc.paragraphs:
        st_name = p.style.name if p.style else ""
        if st_name == "Heading 1" and "参考文献" in p.text:
            in_ref = True
            continue
        if in_ref and p.text.strip():
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf = p.paragraph_format
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
            pf.line_spacing = 1.25
            set_hanging_chars(p, chars=200, size_pt=10.5)
            for r in p.runs:
                set_run_font(r, cn="宋体", en="Times New Roman", size=10.5, bold=False)
            n += 1
    return n


def add_p(doc, text="", cn="宋体", en="Times New Roman", size=12, bold=False,
          align=WD_ALIGN_PARAGRAPH.LEFT, indent_chars=0, before=0, after=0,
          line_spacing=1.25):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = line_spacing
    set_first_line_chars(p, indent_chars * 100, size_pt=size)
    if text:
        r = p.add_run(text)
        set_run_font(r, cn=cn, en=en, size=size, bold=bold)
    return p


def add_section_break_para(doc):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pPr = p._p.get_or_add_pPr()
    sectPr = OxmlElement("w:sectPr")
    pgSz = OxmlElement("w:pgSz")
    pgSz.set(qn("w:w"), str(int(Cm(21.0).twips)))
    pgSz.set(qn("w:h"), str(int(Cm(29.7).twips)))
    pgMar = OxmlElement("w:pgMar")
    pgMar.set(qn("w:top"), str(int(Cm(3.8).twips)))
    pgMar.set(qn("w:bottom"), str(int(Cm(3.0).twips)))
    pgMar.set(qn("w:left"), str(int(Cm(3.0).twips)))
    pgMar.set(qn("w:right"), str(int(Cm(3.0).twips)))
    pgMar.set(qn("w:header"), str(int(Cm(3.0).twips)))
    pgMar.set(qn("w:footer"), str(int(Cm(2.3).twips)))
    pgMar.set(qn("w:gutter"), "0")
    sec_type = OxmlElement("w:type")
    sec_type.set(qn("w:val"), "nextPage")
    sectPr.append(sec_type)
    sectPr.append(pgSz)
    sectPr.append(pgMar)
    pPr.append(sectPr)
    return sectPr


def add_toc_field(p):
    run = p.add_run()
    set_run_font(run, cn="宋体", en="Times New Roman", size=12, bold=False)
    for tag, attrs, txt in [
        ("w:fldChar", {"w:fldCharType": "begin"}, None),
        ("w:instrText", {"xml:space": "preserve"}, ' TOC \\o "1-3" \\h \\z \\u '),
        ("w:fldChar", {"w:fldCharType": "separate"}, None),
        ("w:t", {}, "目录将于 Word 自动更新域后生成"),
        ("w:fldChar", {"w:fldCharType": "end"}, None),
    ]:
        el = OxmlElement(tag)
        for k, v in attrs.items():
            el.set(qn(k) if ":" in k else k, v)
        if txt is not None:
            el.text = txt
        run._r.append(el)


def build_front_elements(h1_style_id):
    f = Document()
    # Section 0: 封面
    add_p(f, "本科综合设计（论文）", cn="宋体", size=24, bold=True,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=72, after=48)
    add_p(f, THESIS_TITLE_CN, cn="黑体", size=22, bold=False,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=12, after=24)
    add_p(f, THESIS_TITLE_EN, cn="黑体", en="Times New Roman", size=18, bold=True,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=6, after=72)
    add_p(f, AUTHOR_NAME_COVER, cn="宋体", size=18, bold=True,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=12, after=72)
    add_p(f, "哈尔滨工业大学", cn="楷体", size=18, bold=True,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=12, after=18)
    add_p(f, DATE_STR, cn="宋体", size=18, bold=True,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=0)
    add_section_break_para(f)

    # Section 1: 内封（扉页）
    top_tbl = f.add_table(rows=1, cols=2)
    top_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders_none(top_tbl._tbl)
    p_l = top_tbl.cell(0, 0).paragraphs[0]
    p_l.alignment = WD_ALIGN_PARAGRAPH.LEFT
    set_run_font(p_l.add_run("☑ 毕业论文    □ 毕业设计"), cn="宋体", size=12)
    p_r = top_tbl.cell(0, 1).paragraphs[0]
    p_r.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_run_font(p_r.add_run("密级：公开"), cn="宋体", size=12)

    add_p(f, "本科综合设计（论文）", cn="宋体", size=18, bold=True,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=48, after=24)
    add_p(f, THESIS_TITLE_CN, cn="黑体", size=22, bold=False,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=6, after=60)

    info_tbl = f.add_table(rows=len(INNER_INFO), cols=2)
    info_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders_none(info_tbl._tbl)
    set_table_cell_margins(info_tbl._tbl, top=60, bottom=60, left=80, right=80)
    for i, (k, v) in enumerate(INNER_INFO):
        c0, c1 = info_tbl.cell(i, 0), info_tbl.cell(i, 1)
        set_cell_width(c0._tc, int(Cm(4.0).twips))
        set_cell_width(c1._tc, int(Cm(6.5).twips))
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p0.paragraph_format.line_spacing = 1.25
        set_first_line_chars(p0, 0)
        set_run_font(p0.add_run(k + "："), cn="宋体", size=12)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p1.paragraph_format.line_spacing = 1.25
        set_first_line_chars(p1, 0)
        set_run_font(p1.add_run(v), cn="宋体", size=12)
    add_section_break_para(f)

    # Section 2: 中文摘要
    p_abs = add_p(f, "摘  要", cn="黑体", size=18, bold=False,
                  align=WD_ALIGN_PARAGRAPH.CENTER, before=19.55, after=15.6)
    set_pstyle_id(p_abs, h1_style_id)
    p_abs.paragraph_format.page_break_before = False
    for para in (CN_ABSTRACT if isinstance(CN_ABSTRACT, (list, tuple)) else [CN_ABSTRACT]):
        add_p(f, para, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(f, "", size=12)
    p_kw = add_p(f, "", cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=0)
    set_hanging_chars(p_kw, chars=400, size_pt=12)
    set_run_font(p_kw.add_run("关键词："), cn="黑体", size=12, bold=False)
    set_run_font(p_kw.add_run(CN_KEYWORDS), cn="宋体", size=12, bold=False)
    add_section_break_para(f)

    # Section 3: Abstract
    p_eabs = add_p(f, "Abstract", cn="黑体", en="Times New Roman", size=18, bold=False,
                   align=WD_ALIGN_PARAGRAPH.CENTER, before=19.55, after=15.6)
    set_pstyle_id(p_eabs, h1_style_id)
    p_eabs.paragraph_format.page_break_before = False
    for para in (EN_ABSTRACT if isinstance(EN_ABSTRACT, (list, tuple)) else [EN_ABSTRACT]):
        add_p(f, para, en="Times New Roman", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(f, "", size=12)
    p_ekw = add_p(f, "", en="Times New Roman", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=0)
    set_hanging_chars(p_ekw, chars=450, size_pt=12)
    set_run_font(p_ekw.add_run("Keywords: "), en="Times New Roman", size=12, bold=True)
    set_run_font(p_ekw.add_run(EN_KEYWORDS), en="Times New Roman", size=12, bold=False)
    add_section_break_para(f)

    # Section 4: 目录
    add_p(f, "目  录", cn="黑体", size=18, bold=False,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=19.55, after=15.6)
    p_toc = add_p(f, "", cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.LEFT, indent_chars=0)
    add_toc_field(p_toc)
    add_section_break_para(f)

    return [copy.deepcopy(el) for el in f.element.body if el.tag != qn("w:sectPr")]


def build_decl_elements(h1_style_id):
    d = Document()
    add_section_break_para(d)
    p_h = add_p(d, "原创性声明和使用权限", cn="黑体", size=18, bold=False,
                align=WD_ALIGN_PARAGRAPH.CENTER, before=19.55, after=15.6)
    set_pstyle_id(p_h, h1_style_id)
    p_h.paragraph_format.page_break_before = False
    add_p(d, "本科综合设计（论文）原创性声明", cn="黑体", size=14, bold=False,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=12, after=12)
    add_p(d, DECL_ORIG, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(d, "作者签名：                    日期：      年    月    日",
          cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.RIGHT, before=24, after=24)

    add_p(d, "本科综合设计（论文）使用权限", cn="黑体", size=14, bold=False,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=18, after=12)
    add_p(d, DECL_USE, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(d, DECL_CONF, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(d, DECL_ACK, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(d, "作者签名：                    日期：      年    月    日",
          cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.RIGHT, before=24, after=12)
    add_p(d, "导师签名：                    日期：      年    月    日",
          cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.RIGHT, before=12, after=0)
    return [copy.deepcopy(el) for el in d.element.body if el.tag != qn("w:sectPr")]


def set_header_with_double_line(sec, text="哈尔滨工业大学本科综合设计（论文）"):
    sec.header.is_linked_to_previous = False
    hdr = sec.header
    p = hdr.paragraphs[0] if hdr.paragraphs else hdr.add_paragraph()
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    set_first_line_chars(p, 0)
    r = p.add_run(text)
    set_run_font(r, cn="宋体", en="Times New Roman", size=9, bold=False)
    pPr = p._p.get_or_add_pPr()
    old_bdr = pPr.find(qn("w:pBdr"))
    if old_bdr is not None:
        pPr.remove(old_bdr)
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        '<w:bottom w:val="thinThickSmallGap" w:sz="18" w:space="1" w:color="000000"/>'
        "</w:pBdr>"
    )
    pPr.append(pBdr)


def clear_header_footer(sec):
    sec.header.is_linked_to_previous = False
    sec.footer.is_linked_to_previous = False
    for part in (sec.header, sec.footer):
        for p in part.paragraphs:
            p.text = ""
            pPr = p._p.find(qn("w:pPr"))
            if pPr is not None:
                bdr = pPr.find(qn("w:pBdr"))
                if bdr is not None:
                    pPr.remove(bdr)


def set_footer_page_number(sec, fmt="decimal", start=None):
    sec.footer.is_linked_to_previous = False
    ftr = sec.footer
    p = ftr.paragraphs[0] if ftr.paragraphs else ftr.add_paragraph()
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    set_first_line_chars(p, 0)

    set_run_font(p.add_run("- "), cn="宋体", en="Times New Roman", size=9)
    r_fld = p.add_run()
    set_run_font(r_fld, cn="宋体", en="Times New Roman", size=9)
    for tag, attrs, txt in [
        ("w:fldChar", {"w:fldCharType": "begin"}, None),
        ("w:instrText", {"xml:space": "preserve"}, " PAGE "),
        ("w:fldChar", {"w:fldCharType": "separate"}, None),
        ("w:t", {}, "1"),
        ("w:fldChar", {"w:fldCharType": "end"}, None),
    ]:
        el = OxmlElement(tag)
        for k, v in attrs.items():
            el.set(qn(k) if ":" in k else k, v)
        if txt is not None:
            el.text = txt
        r_fld._r.append(el)
    set_run_font(p.add_run(" -"), cn="宋体", en="Times New Roman", size=9)

    sectPr = sec._sectPr
    old_pg = sectPr.find(qn("w:pgNumType"))
    if old_pg is not None:
        sectPr.remove(old_pg)
    pgNum = OxmlElement("w:pgNumType")
    pgNum.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNum.set(qn("w:start"), str(start))
    sectPr.append(pgNum)


def configure_styles(doc):
    specs = [
        ("Normal",          "宋体", 12,   False, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.25, 0,     0,    True),
        ("Body Text",       "宋体", 12,   False, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.25, 0,     0,    True),
        ("First Paragraph", "宋体", 12,   False, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.25, 0,     0,    True),
        ("Heading 1",       "黑体", 18,   False, WD_ALIGN_PARAGRAPH.CENTER,  1.25, 19.55, 15.6, False),
        ("Heading 2",       "黑体", 15,   False, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.25, 9.75,  9.75, False),
        ("Heading 3",       "黑体", 14,   False, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.25, 9.75,  9.75, False),
        ("Heading 4",       "黑体", 12,   False, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.25, 0,     0,    False),
        ("Image Caption",   "宋体", 10.5, False, WD_ALIGN_PARAGRAPH.CENTER,  1.0,  0,     6,    False),
        ("Table Caption",   "宋体", 10.5, False, WD_ALIGN_PARAGRAPH.CENTER,  1.25, 6,     2,    False),
        ("Caption",         "宋体", 10.5, False, WD_ALIGN_PARAGRAPH.CENTER,  1.25, 6,     2,    False),
    ]
    for name, cn, sz, bold, align, ls, sb, sa, indent in specs:
        try:
            st = doc.styles[name]
        except KeyError:
            continue
        set_style_font(st, cn, "Times New Roman", sz, bold)
        pf = st.paragraph_format
        pf.alignment = align
        pf.space_before = Pt(sb)
        pf.space_after = Pt(sa)
        if ls == 1.0:
            pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        else:
            pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
            pf.line_spacing = ls
        set_first_line_chars(st, 200 if indent else 0, size_pt=sz)
        if name == "Heading 1":
            pf.page_break_before = True
            pf.keep_with_next = True
        elif name in ("Heading 2", "Heading 3", "Heading 4"):
            pf.keep_with_next = True


def format_and_assemble(raw_docx: Path, assembled_docx: Path, tmp_mid: Path):
    print("[2/3] 执行 OOXML 深度排版与全书组装...")
    doc = Document(str(raw_docx))
    for sec in doc.sections:
        configure_page(sec)
    configure_styles(doc)

    usable_twips = int(Cm(15.0).twips)
    n_eq = fix_formula_tables(doc, usable_twips)
    n_tbl = format_data_tables(doc, usable_twips)
    n_fig, n_cap = format_figures_and_captions(doc)
    n_cite = format_citations_superscript(doc)
    format_body_headings_and_paragraphs(doc)
    n_ref = format_references(doc)

    for p in doc.paragraphs:
        if p.style and p.style.name == "Heading 1" and "第1章" in p.text:
            p.paragraph_format.page_break_before = False
            break

    h1_style_id = doc.styles["Heading 1"].style_id
    body = doc.element.body
    for el in reversed(build_front_elements(h1_style_id)):
        body.insert(0, el)

    tail_sect = body.find(qn("w:sectPr"))
    for el in build_decl_elements(h1_style_id):
        tail_sect.addprevious(el)

    doc.save(str(tmp_mid))

    doc2 = Document(str(tmp_mid))
    for idx, sec in enumerate(doc2.sections):
        configure_page(sec)
        if idx in (0, 1):
            clear_header_footer(sec)
        elif idx == 2:
            set_header_with_double_line(sec)
            set_footer_page_number(sec, fmt="upperRoman", start=1)
        elif idx in (3, 4):
            set_header_with_double_line(sec)
            set_footer_page_number(sec, fmt="upperRoman", start=None)
        elif idx == 5:
            set_header_with_double_line(sec)
            set_footer_page_number(sec, fmt="decimal", start=1)
        else:
            set_header_with_double_line(sec)
            set_footer_page_number(sec, fmt="decimal", start=None)

    settings = doc2.settings.element
    if settings.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)

    doc2.save(str(assembled_docx))
    print(
        f"      统计: 分节={len(doc2.sections)}, 公式={n_eq}, 三线表={n_tbl}, "
        f"插图={n_fig}, 图表题={n_cap}, 上角标引文={n_cite}, 参考文献={n_ref}"
    )


# =============================================================================
# Step 3: Word COM 自动更新目录与域（可选导出 PDF）
# =============================================================================
def finalize_with_word(work_docx: Path, final_docx: Path, export_pdf: bool = False):
    print("[3/3] 调用 Microsoft Word 更新目录样式、页码与全部域...")
    import win32com.client

    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        doc = word.Documents.Open(
            str(work_docx), ConfirmConversions=False, ReadOnly=False, AddToRecentFiles=False
        )
        # 写作指南 3.6: TOC 1 黑体小4号(12pt), TOC 2/3 宋体小4号(12pt)
        for sid, cn in ((-20, "黑体"), (-21, "宋体"), (-22, "宋体")):
            st = doc.Styles(sid)
            st.Font.NameFarEast = cn
            st.Font.NameAscii = "Times New Roman"
            st.Font.NameOther = "Times New Roman"
            st.Font.Size = 12
            st.Font.Bold = False
            st.ParagraphFormat.LineSpacingRule = 5
            st.ParagraphFormat.LineSpacing = 15.0  # 1.25 倍行距
            st.ParagraphFormat.SpaceBefore = 0
            st.ParagraphFormat.SpaceAfter = 0

        for _ in range(2):
            doc.Fields.Update()
            for toc in doc.TablesOfContents:
                toc.Update()
        doc.Repaginate()
        n_pages = doc.ComputeStatistics(2)
        doc.Save()
        if export_pdf:
            pdf_path = final_docx.with_suffix(".pdf")
            doc.SaveAs2(str(pdf_path), FileFormat=17)
            print(f"      同步导出 PDF: {pdf_path}")
        doc.Close(False)
        shutil.copy2(work_docx, final_docx)
        print(f"[DONE] 已生成最终版 Word: {final_docx}（共 {n_pages} 页）")
    finally:
        word.Quit()


def main():
    parser = argparse.ArgumentParser(description="一键将论文全文.md 转换为符合哈工大规范的毕业论文 Word")
    parser.add_argument("--md", type=Path, default=DEFAULT_MD, help="输入 Markdown 文件路径")
    parser.add_argument("--ref", type=Path, default=DEFAULT_REF_DOC, help="Pandoc 参考模板 docx")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT_DOCX, help="输出最终 Word 路径")
    parser.add_argument("--pdf", action="store_true", help="同时导出同名 PDF 预览")
    parser.add_argument("--skip-word", action="store_true", help="跳过 Word COM 更新目录步骤")
    parser.add_argument("--keep-tmp", action="store_true", help="保留 _tmp 中间文件")
    args = parser.parse_args()

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    raw_docx = TMP_DIR / "body_raw.docx"
    mid_docx = TMP_DIR / "assembled_mid.docx"
    work_docx = TMP_DIR / "assembled_work.docx"

    try:
        run_pandoc(args.md.resolve(), args.ref.resolve(), raw_docx)
        format_and_assemble(raw_docx, work_docx, mid_docx)
        if args.skip_word:
            shutil.copy2(work_docx, args.output.resolve())
            print(f"[DONE] 已生成（未调用 Word 更新目录）: {args.output.resolve()}")
        else:
            finalize_with_word(work_docx, args.output.resolve(), export_pdf=args.pdf)
    finally:
        if not args.keep_tmp and TMP_DIR.exists():
            shutil.rmtree(TMP_DIR, ignore_errors=True)


if __name__ == "__main__":
    main()
