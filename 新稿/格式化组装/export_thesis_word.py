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
THESIS_TITLE_CN = "短波外辐射源双照射源航迹关联融合方法研究"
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
        "短波外辐射源雷达利用非合作辐射源发射的电磁波探测目标，具有隐蔽性好、作用距离远等特点。"
        "天波传播模式下的短波外辐射源雷达借助电离层反射实现远距离探测，但受电离层传播特性、观测几何及设备条件影响，"
        "存在定位误差较大、采样间隔长和检测概率低等问题。利用多个照射源构建协同探测系统，有望改善目标定位与跟踪效果，"
        "但也对多源时空配准、跨照射源覆盖区航迹关联及相关误差条件下的信息融合提出了更高要求。"
    ),
    (
        "本文以天波传播模式下的双照射源外辐射源雷达为研究对象，结合民航自动相关监视广播（ADS-B）航迹数据，"
        "建立双基地量测模型与仿真场景，研究双照射源条件下的航迹处理方法。针对电离层等效虚高失配与设备系统偏差相互耦合的问题，"
        "建立等效虚高、距离偏置和方位偏差联合标定模型，采用多航迹加权估计实现双站时空配准，"
        "并利用 Fisher 信息矩阵分析参数可辨识条件。仿真结果表明，联合标定能够有效减小传播模型失配和系统偏差引起的定位误差，"
        "改善目标定位精度。"
    ),
    (
        "在单源航迹处理方面，针对天波传播模式下短波外辐射源雷达观测精度较低、目标运动状态存在变化的特点，"
        "采用交互式多模型无迹卡尔曼滤波（IMM-UKF）框架，设计有界自适应交互式多模型算法（BA-IMM），"
        "通过调整运动模型转移关系、期望模态及预测协方差，提高滤波器对目标运动变化的适应能力。"
        "仿真结果表明，该方法在定位精度和协方差一致性方面均取得了一定改善。"
    ),
    (
        "在此基础上，针对双源航迹在有限共视时间内难以可靠匹配的问题，提出四维联合似然全局在线关联方法（JLGA），"
        "综合利用航迹位置、速度及协方差信息进行多帧关联，并通过全局指派降低目标间的错误匹配。"
        "多场景仿真表明，该方法在常规航路及邻近平行航路、密集交汇等复杂场景下均具有较好的关联性能。"
    ),
    (
        "针对双照射源分布式航迹融合与覆盖互补持续跟踪问题，建立无反馈分布式航迹融合误差模型，"
        "分析局部航迹误差相关性与精度差异对融合收益的影响，并对 SCC、BC、CI 和 FCI 四种典型融合方法在融合精度与协方差一致性方面的特点进行比较。"
        "仿真结果表明，在本文设定的低中度相关观测条件下，SCC 综合融合性能较好，FCI 则具有较好的保守稳健性。"
        "进一步通过覆盖互补场景下的全链路仿真，验证了双源共视阶段的航迹融合精度收益，以及观测区域交替条件下的持续跟踪能力。"
    ),
]
CN_KEYWORDS = "短波外辐射源雷达；双照射源；时空配准；IMM-UKF；分布式融合"

EN_ABSTRACT = [
    (
        "Shortwave passive radar utilizes electromagnetic signals emitted by non-cooperative illuminators to "
        "detect targets, offering advantages such as low probability of detection and long-range surveillance "
        "capability. Skywave over-the-horizon radar (OTH radar) achieves long-range detection through "
        "ionospheric reflection. However, its performance is affected by ionospheric propagation "
        "characteristics, observation geometry, and equipment limitations, resulting in relatively large "
        "positioning errors, long revisit intervals, and low detection probabilities. The use of multiple "
        "illuminators to construct a cooperative detection system offers the potential to improve target "
        "localization and tracking performance, but also introduces greater challenges in multi-station "
        "spatiotemporal registration, track association, and information fusion under correlated error "
        "conditions."
    ),
    (
        "This thesis investigates a dual-illuminator skywave OTH radar system and incorporates civil aviation "
        "Automatic Dependent Surveillance–Broadcast (ADS-B) track data to establish a bistatic measurement "
        "model and simulation scenarios. The track processing methods under dual-illuminator conditions are "
        "then studied. To address the coupling between ionospheric virtual-height mismatch and systematic "
        "equipment biases, a joint calibration model is established for virtual height, range bias, and "
        "azimuth bias. Multi-track weighted estimation is employed to achieve spatiotemporal registration "
        "between the two radar stations, while the Fisher information matrix is used to analyze the "
        "identifiability conditions of the calibration parameters. Simulation results demonstrate that the "
        "proposed joint calibration method effectively reduces positioning errors caused by propagation model "
        "mismatch and systematic biases, thereby improving target localization accuracy."
    ),
    (
        "For single-station track processing, an interacting multiple model unscented Kalman filter (IMM-UKF) "
        "framework is adopted to address the low measurement accuracy of skywave radar and variations in "
        "target motion. A bounded adaptive interacting multiple model (BA-IMM) algorithm is developed by "
        "adjusting the transition relationships between motion models, the expected model probabilities, and "
        "the prediction covariance, thereby improving the filter's adaptability to changes in target motion. "
        "Simulation results show that the proposed method achieves improvements in both positioning accuracy "
        "and covariance consistency. Building on this, a four-dimensional joint-likelihood global online "
        "association (JLGA) method is proposed to address the difficulty of reliably matching tracks within "
        "limited periods of overlapping coverage between the two radar stations. The method jointly exploits "
        "track position, velocity, and covariance information for multi-frame association and employs global "
        "assignment to reduce mismatches between targets. Multi-scenario simulations demonstrate that the "
        "proposed method achieves favorable association performance in both conventional corridor scenarios "
        "and more challenging scenarios involving closely spaced parallel formations and dense target "
        "crossings."
    ),
    (
        "Furthermore, to address the correlation between local track errors from the two illuminators, an "
        "error model for feedback-free distributed track fusion is established. Four fusion methods, namely "
        "SCC, BC, CI, and FCI, are compared to investigate their respective characteristics in terms of "
        "fusion accuracy and covariance consistency. Simulation results indicate that, under the observation "
        "conditions considered in this thesis, SCC provides a favorable overall fusion performance, while "
        "FCI exhibits better conservatism. Finally, system-level simulations incorporating complementary "
        "coverage scenarios are conducted to verify the effectiveness of track fusion during periods of "
        "overlapping coverage and the capability of continuous target tracking when the observation coverage "
        "alternates between the two radar stations."
    ),
]
EN_KEYWORDS = (
    "Shortwave passive radar, dual illuminators, spatiotemporal registration, IMM-UKF, distributed track fusion"
)

DECL_ORIG = (
    f"本人郑重声明：此处所提交的本科综合设计（论文）《{THESIS_TITLE_CN}》，"
    "是本人在导师指导下，在哈尔滨工业大学攻读学士学位期间独立进行研究工作所取得的成果，"
    "且综合设计（论文）中除已标注引用文献的部分外不包含他人完成或已发表的研究成果。"
    "对本综合设计（论文）的研究工作做出重要贡献的个人和集体，均已在文中以明确方式注明。"
    "本综合设计（论文）对使用AI工具的情况进行了明确标注。"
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

ACHIEVEMENT_HEADING = "一、申请及已获得的专利"
ACHIEVEMENT_ITEMS = [
    "［1］耿钧，任东，孟美汐，周仕扬. 一种考虑双基地观测集合异构的异步航迹配准方法及系统: 中国, 202611690369.9[P]. 2026-10-29.（已受理）",
]

ACK_PARAGRAPHS = [
    "大学时光弹指一挥间。回望在哈工大度过的几年，虽然一路走来有过迷茫与困难，但在许多人的帮助和陪伴下，我得以一步步走到今天。在毕业之际，谨向所有给予我关心、支持和帮助的人，致以最诚挚的感谢。",
    "首先，我要特别感谢我的导师耿钧老师。我们之间颇有缘分，您既是我的导师，也是我的老乡，更担任我的班主任和书院导师。从大一开始，您便深度参与到我的大学生活之中，在学业规划与未来发展上为我指点迷津、出谋划策。大三时，在随机分析的课堂上，我又一次感受到您一贯认真严谨的教学态度，也因此受到许多启发。一路走来，能够在求学期间得到您的指导与关照，我倍感幸运；未来还有机会与您继续参与科研、共同探索，我更是深感荣幸。",
    "其次，我要感谢我的父母。多年来，你们始终以坚韧的肩膀撑起这个家，默默承担生活中的种种压力，为我创造了安心求学的条件，一路支持我走到今天。你们的付出，我始终铭记于心。每当身处困境、感到迷茫时，想到你们为我所做的一切，我便有了继续向前的勇气和决心。未来，我一定会更加努力，不辜负你们的付出，也用自己的行动好好报答你们。",
    "感谢实验室里的各位师兄师姐：郭依佳师姐、张勋师兄、董海宇师姐、雷鹏师兄、周仕扬师兄、刘思琪师姐、马雨晴师姐、叶程鹏师兄、张睿语师姐、郭超然师兄、曾崇景师兄、谢明航师姐、杨子慧师姐。由你们组成的大家庭，让我感受到了家一般的温暖。作为刚刚进入课题组的新人，我在科研起步和日常生活中都得到了大家许多帮助与鼓励。特别感谢叶程鹏师兄在前沿科技领域给予我的指导与支持，让我有机会接触和了解更多实用技能。",
    "感谢我的同门与同窗孟美汐同学。从大一时的初次合作，到如今一路同行，你始终是我值得信赖的伙伴，在科研、学习和生活中给予了我许多帮助。衷心祝愿你在博士阶段科研顺利，在未来的道路上不断有所收获。",
    "此外，感谢哈工大电信学院对我的培养，感谢各位专业课老师为我打下的知识基础，也感谢论文评审与答辩专家提出的宝贵意见，使我的论文得以不断完善。",
    "最后，感谢所有曾经帮助、关心和陪伴过我的人。大学四年的经历，因为有你们而更加充实，也因为有你们而值得珍藏。青山不改，绿水长流，愿我们各自奔赴前程，也期待未来再相逢！",
]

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


def set_hanging_chars(p, chars=200, size_pt=10.5, twips_override=None):
    """设置纯悬挂缩进：首行绝对顶格（left - hanging == 0），折行悬挂对齐。
    关键 OOXML 规则（配合 Normal 样式含 firstLineChars=200）：
      1) 必须写 hangingChars + hanging，才能覆盖 Normal 样式的 firstLineChars=200；
      2) 绝不写 leftChars，只写 left=tw，才能保证首行起点 left - hanging == 0（完全顶格）。
    """
    pPr = p._p.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        pPr.append(ind)
    for k in ("firstLine", "firstLineChars", "leftChars", "hangingChars"):
        if ind.get(qn("w:" + k)) is not None:
            del ind.attrib[qn("w:" + k)]
    tw = int(twips_override) if twips_override is not None else int(round(size_pt * 20 * chars / 100))
    # 东亚字符网格按 Normal(12pt = 240 twips/char) 换算 hangingChars
    h_chars = int(round(tw / 2.4))
    ind.set(qn("w:left"), str(tw))
    ind.set(qn("w:hangingChars"), str(h_chars))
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
EQ_NUM_RE = re.compile(r"^\(\s*(\d+)\s*[-−－]\s*(\d+)\s*\)$")
EQ_REF_RE = re.compile(r"公式[\s\u00a0]*\((\d+)\s*[-−－]\s*(\d+)\)")


def _norm_eq_dash(s: str) -> str:
    return s.replace("\u2212", "-").replace("−", "-").replace("－", "-")


def _cell_omml_text(cell) -> str:
    parts = []
    for omath in cell._tc.findall(".//" + M_OMATH):
        for node in omath.iter():
            if node.tag == qn("m:t") and node.text:
                parts.append(node.text)
    return "".join(parts)


def _next_bookmark_id(doc) -> int:
    ids = [
        int(b.get(qn("w:id")))
        for b in doc.element.body.findall(".//" + qn("w:bookmarkStart"))
        if b.get(qn("w:id")) and b.get(qn("w:id")).isdigit()
    ]
    return max(ids, default=0) + 1


def _make_text_run_el(text: str, rpr_template=None, cn="宋体", en="Times New Roman", size_pt=12):
    r = OxmlElement("w:r")
    if rpr_template is not None:
        rPr = copy.deepcopy(rpr_template)
        r.append(rPr)
    else:
        rPr = OxmlElement("w:rPr")
        set_rfonts(rPr, cn=cn, en=en)
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(round(size_pt * 2))))
        szCs = OxmlElement("w:szCs")
        szCs.set(qn("w:val"), str(int(round(size_pt * 2))))
        rPr.append(sz)
        rPr.append(szCs)
        r.append(rPr)
    t = OxmlElement("w:t")
    if text.startswith(" ") or text.endswith(" "):
        t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    return r


def _make_ref_field_runs(bookmark_name: str, display_text: str, rpr_template=None):
    def fld_char(kind):
        r = OxmlElement("w:r")
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), kind)
        r.append(fc)
        return r

    r_instr = OxmlElement("w:r")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" REF {bookmark_name} "
    r_instr.append(it)

    r_res = _make_text_run_el(display_text, rpr_template=rpr_template, cn="宋体", en="Times New Roman", size_pt=12)
    return [fld_char("begin"), r_instr, fld_char("separate"), r_res, fld_char("end")]


def convert_eqnums_and_refs(doc):
    """对齐最新版 md2word-workflow/eqnum_to_fields.py：
    1. 将 1x2 公式表右列 OMML 编号替换为普通 Times New Roman 12pt 文本并加书签 _RefEqNNN；
    2. 将正文（含跨 run 拆分）中的 公式(N-M) 替换为 普通文本 '公式' + Word REF 域；
    3. 严格校验无残留 OMML 编号、无未解析公式引用。
    """
    mapping = {}
    bid = _next_bookmark_id(doc)
    n_eq_num = 0

    for tbl in doc.tables:
        try:
            if len(tbl.rows) != 1 or len(tbl.columns) != 2:
                continue
        except Exception:
            continue
        c0, c1 = tbl.rows[0].cells[0], tbl.rows[0].cells[1]
        if not (c0._tc.findall(".//" + M_OMATH) and c1._tc.findall(".//" + M_OMATH)):
            continue
        raw_txt = _norm_eq_dash(_cell_omml_text(c1)).strip()
        m = EQ_NUM_RE.match(raw_txt)
        if not m:
            continue
        key = f"{m.group(1)}-{m.group(2)}"
        norm_disp = f"({key})"
        n_eq_num += 1
        bm = f"_RefEq{n_eq_num:03d}"

        # 找到右列承载编号的段落并替换其全部非 pPr 子节点为 书签 + 普通新罗马文本
        target_p = next((p for p in c1.paragraphs if p._p.findall(".//" + M_OMATH)), c1.paragraphs[0])
        p_el = target_p._p
        for child in list(p_el):
            if child.tag != qn("w:pPr"):
                p_el.remove(child)

        bs = OxmlElement("w:bookmarkStart")
        bs.set(qn("w:id"), str(bid))
        bs.set(qn("w:name"), bm)
        be = OxmlElement("w:bookmarkEnd")
        be.set(qn("w:id"), str(bid))
        r_num = _make_text_run_el(norm_disp, rpr_template=None, cn="宋体", en="Times New Roman", size_pt=12)
        p_el.append(bs)
        p_el.append(r_num)
        p_el.append(be)

        mapping[key] = bm
        bid += 1

    # 转换正文引用：合并同一段落内相邻纯文本 run 中被拆分的 公式(N-M)
    n_refs = 0
    unresolved = []

    def process_para(para):
        nonlocal n_refs
        # 先在单 run 内快速匹配；若整段包含 "公式" 且含 "("，则把相邻可合并纯文本 run 归并后再替换
        full_txt = para.text
        if "公式" not in full_txt or "(" not in full_txt:
            return
        # 归并相邻纯文本 run（跳过含 drawing/fldChar/br/tab 的 run）
        p_el = para._p
        children = list(p_el)
        i = 0
        while i < len(children):
            el = children[i]
            if el.tag == qn("w:r") and el.find(qn("w:t")) is not None and not any(
                el.find(qn(t)) is not None for t in ("w:drawing", "w:fldChar", "w:br", "w:tab", "w:instrText")
            ):
                # 向后合并连续的普通文本 run，仅当它们在同一 rPr 风格或跨 "公式(" 边界时
                j = i + 1
                buf = el.find(qn("w:t")).text or ""
                to_merge = []
                while j < len(children):
                    nxt = children[j]
                    if nxt.tag == qn("w:r") and nxt.find(qn("w:t")) is not None and not any(
                        nxt.find(qn(t)) is not None for t in ("w:drawing", "w:fldChar", "w:br", "w:tab", "w:instrText")
                    ):
                        # 仅当当前 run 末尾可能处于 "公式(" 拆分状态时才合并
                        if buf.endswith(("公", "公式", "公式(", "公式\u00a0")) or re.search(r"公式[\s\u00a0]*\([\d\-−－]*$", buf):
                            buf += nxt.find(qn("w:t")).text or ""
                            to_merge.append(nxt)
                            j += 1
                            continue
                    break
                if to_merge:
                    t_el = el.find(qn("w:t"))
                    t_el.text = buf
                    if buf.startswith(" ") or buf.endswith(" "):
                        t_el.set(qn("xml:space"), "preserve")
                    for m_el in to_merge:
                        p_el.remove(m_el)
                    children = list(p_el)
            i += 1

        for r_el in list(p_el.findall(qn("w:r"))):
            if any(r_el.find(qn(t)) is not None for t in ("w:drawing", "w:fldChar", "w:instrText")):
                continue
            t_el = r_el.find(qn("w:t"))
            if t_el is None or not t_el.text or "公式" not in t_el.text:
                continue
            txt = t_el.text
            matches = list(EQ_REF_RE.finditer(txt))
            if not matches:
                continue
            rpr = r_el.find(qn("w:rPr"))
            new_nodes = []
            pos = 0
            for m in matches:
                if m.start() > pos:
                    new_nodes.append(_make_text_run_el(txt[pos:m.start()], rpr_template=rpr))
                key = f"{m.group(1)}-{m.group(2)}"
                bm = mapping.get(key)
                if bm:
                    new_nodes.append(_make_text_run_el("公式", rpr_template=rpr))
                    new_nodes.extend(_make_ref_field_runs(bm, f"({key})", rpr_template=rpr))
                    n_refs += 1
                else:
                    unresolved.append(m.group(0))
                    new_nodes.append(_make_text_run_el(m.group(0), rpr_template=rpr))
                pos = m.end()
            if pos < len(txt):
                new_nodes.append(_make_text_run_el(txt[pos:], rpr_template=rpr))

            idx_in_p = list(p_el).index(r_el)
            p_el.remove(r_el)
            for k_idx, node in enumerate(new_nodes):
                p_el.insert(idx_in_p + k_idx, node)

    for p in doc.paragraphs:
        process_para(p)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    process_para(p)

    if unresolved:
        raise RuntimeError(f"存在未解析的公式交叉引用: {unresolved}")
    return n_eq_num, n_refs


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
                # Pandoc 会把 Markdown 标题中连续多个半角空格折叠为 1 个，此处恢复哈工大两字大标题间距
                raw_h1 = p.text.strip()
                if re.fullmatch(r"第\s*1\s*章\s+绪\s*论", raw_h1):
                    p.text = "第1章 绪  论"
                elif re.fullmatch(r"结\s*论", raw_h1):
                    p.text = "结    论"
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
            set_hanging_chars(p, chars=200, size_pt=12)
            for r in p.runs:
                set_run_font(r, cn="宋体", en="Times New Roman", size=12, bold=False)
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
    p_abs = add_p(f, "摘    要", cn="黑体", size=18, bold=False,
                  align=WD_ALIGN_PARAGRAPH.CENTER, before=19.55, after=15.6)
    set_pstyle_id(p_abs, h1_style_id)
    p_abs.paragraph_format.page_break_before = False
    for para in (CN_ABSTRACT if isinstance(CN_ABSTRACT, (list, tuple)) else [CN_ABSTRACT]):
        add_p(f, para, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(f, "", size=12)
    p_kw = add_p(f, "", cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=0)
    set_first_line_chars(p_kw, 0, size_pt=12)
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
    set_first_line_chars(p_ekw, 0, size_pt=12)
    set_run_font(p_ekw.add_run("Keywords: "), en="Times New Roman", size=12, bold=True)
    set_run_font(p_ekw.add_run(EN_KEYWORDS), en="Times New Roman", size=12, bold=False)
    add_section_break_para(f)

    # Section 4: 目录
    add_p(f, "目    录", cn="黑体", size=18, bold=False,
          align=WD_ALIGN_PARAGRAPH.CENTER, before=19.55, after=15.6)
    p_toc = add_p(f, "", cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.LEFT, indent_chars=0)
    set_first_line_chars(p_toc, 0, size_pt=12)
    add_toc_field(p_toc)
    add_section_break_para(f)

    return [copy.deepcopy(el) for el in f.element.body if el.tag != qn("w:sectPr")]


def build_back_elements(h1_style_id):
    """按基准稿顺序补齐后置三章：
    1) 攻读学士学位期间取得创新性成果
    2) 哈尔滨工业大学本科综合设计（论文）<软换行>原创性声明和使用权限
    3) 致    谢
    """
    d = Document()

    # 1. 攻读学士学位期间取得创新性成果
    p_ach = add_p(d, "攻读学士学位期间取得创新性成果", cn="黑体", size=18, bold=False,
                  align=WD_ALIGN_PARAGRAPH.CENTER, before=19.55, after=15.6)
    set_pstyle_id(p_ach, h1_style_id)
    p_ach.paragraph_format.page_break_before = True
    add_p(d, ACHIEVEMENT_HEADING, cn="宋体", size=12, bold=True,
          align=WD_ALIGN_PARAGRAPH.LEFT, indent_chars=0, before=5, after=5)
    for item in ACHIEVEMENT_ITEMS:
        p_it = add_p(d, item, cn="宋体", size=12, bold=False,
                     align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=0)
        set_hanging_chars(p_it, chars=218, size_pt=12, twips_override=523)

    # 2. 哈尔滨工业大学本科综合设计（论文）\n原创性声明和使用权限（单段落软换行，目录中合为一行）
    p_decl = d.add_paragraph()
    set_pstyle_id(p_decl, h1_style_id)
    p_decl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf_d = p_decl.paragraph_format
    pf_d.space_before = Pt(19.55)
    pf_d.space_after = Pt(15.6)
    pf_d.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf_d.line_spacing = 1.25
    pf_d.page_break_before = True
    pf_d.keep_with_next = True
    set_first_line_chars(p_decl, 0, size_pt=18)
    r_d1 = p_decl.add_run("哈尔滨工业大学本科综合设计（论文）")
    set_run_font(r_d1, cn="黑体", size=18, bold=False)
    r_br = p_decl.add_run()
    r_br.add_break()
    r_d2 = p_decl.add_run("原创性声明和使用权限")
    set_run_font(r_d2, cn="黑体", size=18, bold=False)

    add_p(d, "本科综合设计（论文）原创性声明", cn="黑体", size=15, bold=False,
          align=WD_ALIGN_PARAGRAPH.CENTER, indent_chars=0, before=12, after=12)
    add_p(d, DECL_ORIG, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(d, "作者签名：                    日期：      年    月    日",
          cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.RIGHT, indent_chars=0, before=24, after=24)

    add_p(d, "本科综合设计（论文）使用权限", cn="黑体", size=15, bold=False,
          align=WD_ALIGN_PARAGRAPH.CENTER, indent_chars=0, before=18, after=12)
    add_p(d, DECL_USE, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(d, DECL_CONF, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(d, DECL_ACK, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)
    add_p(d, "作者签名：                    日期：      年    月    日",
          cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.RIGHT, indent_chars=0, before=24, after=12)
    add_p(d, "导师签名：                    日期：      年    月    日",
          cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.RIGHT, indent_chars=0, before=12, after=0)

    # 3. 致    谢
    p_ack = add_p(d, "致    谢", cn="黑体", size=18, bold=False,
                  align=WD_ALIGN_PARAGRAPH.CENTER, before=19.55, after=15.6)
    set_pstyle_id(p_ack, h1_style_id)
    p_ack.paragraph_format.page_break_before = True
    for para in ACK_PARAGRAPHS:
        add_p(d, para, cn="宋体", size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2)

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


def strip_body_hyperlinks(doc) -> int:
    """将正文及参考文献中的所有 <w:hyperlink> 解包为纯文本 run（不影响后续插入的目录超链接）。"""
    cnt = 0
    for hl in list(doc.element.body.findall(f".//{qn('w:hyperlink')}")):
        parent = hl.getparent()
        if parent is None:
            continue
        idx = list(parent).index(hl)
        for child in list(hl):
            # 清除 Hyperlink 字符样式、蓝色字体与下划线
            rPr = child.find(qn("w:rPr"))
            if rPr is not None:
                for tag in ("w:rStyle", "w:color", "w:u"):
                    el = rPr.find(qn(tag))
                    if el is not None:
                        if tag == "w:rStyle" and "Hyperlink" not in (el.get(qn("w:val")) or ""):
                            continue
                        rPr.remove(el)
            hl.remove(child)
            parent.insert(idx, child)
            idx += 1
        parent.remove(hl)
        cnt += 1
    return cnt


def format_and_assemble(raw_docx: Path, assembled_docx: Path, tmp_mid: Path):
    print("[2/3] 执行 OOXML 深度排版与全书组装...")
    doc = Document(str(raw_docx))
    for sec in doc.sections:
        configure_page(sec)
    configure_styles(doc)

    usable_twips = int(Cm(15.0).twips)
    n_hl = strip_body_hyperlinks(doc)
    n_eq_num, n_eq_ref = convert_eqnums_and_refs(doc)
    n_eq = fix_formula_tables(doc, usable_twips)
    assert n_eq_num == n_eq, f"公式编号转换数({n_eq_num})与公式表数({n_eq})不一致"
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
    for el in build_back_elements(h1_style_id):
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
        f"      统计: 分节={len(doc2.sections)}, 公式={n_eq}(纯文本编号={n_eq_num}, REF域={n_eq_ref}), "
        f"三线表={n_tbl}, 插图={n_fig}, 图表题={n_cap}, 上角标引文={n_cite}, 参考文献={n_ref}"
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
        # 写作指南 3.6: TOC 1 黑体小4号(12pt), TOC 2/3 宋体小4号(12pt)，且严禁继承正文首行缩进
        for sid, cn, left_pt in ((-20, "黑体", 0.0), (-21, "宋体", 24.0), (-22, "宋体", 48.0)):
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
            st.ParagraphFormat.FirstLineIndent = 0
            st.ParagraphFormat.CharacterUnitFirstLineIndent = 0
            st.ParagraphFormat.LeftIndent = left_pt
            st.ParagraphFormat.CharacterUnitLeftIndent = 0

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
    finally:
        word.Quit()
    import time
    time.sleep(0.5)
    shutil.copy2(work_docx, final_docx)
    print(f"[DONE] 已生成最终版 Word: {final_docx}（共 {n_pages} 页）")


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
