# -*- coding: utf-8 -*-
"""
哈尔滨工业大学本科毕业论文答辩 PPT 生成脚本（25 页详尽版，适配 17 分钟汇报 / 20 分钟上限）
论文题目：短波外辐射源双照射源航迹关联融合方法研究
作者：任东（2023112696）  指导教师：耿钧
视觉风格：纯白明亮底色 + 哈工大深蓝 (#0B2D5C) 主视觉，封面与结束页采用极简纯白无边框版式
"""
import sys
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.xmlchemy import OxmlElement

BASE_DIR = Path(r"D:\Desktop\毕设相关\AAA毕业论文撰写\格式排版\新稿")
PICS = BASE_DIR / "Pictures"
PPT_DIR = BASE_DIR / "答辩PPT"
ASSETS = PPT_DIR / "assets"
OUT_PPTX = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else PPT_DIR / "毕业论文答辩汇报-任东.pptx"

LOGO_COMPACT = ASSETS / "hit_compact_navy.png"
LOGO_WHITE = ASSETS / "hit_compact_white.png"
FORMULA_DIR = ASSETS / "formulas"
FORMULA_ASSET_DPI = 600.0

# =============================================================================
# 色彩体系（白色明亮基调 + 哈工大深蓝高阶视觉）
# =============================================================================
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_NAVY = RGBColor(0x0B, 0x2D, 0x5C)        # 主深蓝（权威、高级）
C_NAVY_MID = RGBColor(0x1B, 0x4F, 0x8C)    # 次深蓝（副强调/徽章）
C_ICE = RGBColor(0xF3, 0xF7, 0xFC)         # 极浅冰蓝卡片底
C_ICE_DARK = RGBColor(0xE6, 0xEF, 0xFA)    # 浅蓝表头/标签底
C_BORDER = RGBColor(0xD2, 0xDE, 0xEE)      # 细腻蓝灰边框
C_INK = RGBColor(0x1E, 0x29, 0x3B)         # 正文深炭灰
C_MUTED = RGBColor(0x52, 0x62, 0x7A)       # 辅助说明灰蓝
C_LIGHT_TXT = RGBColor(0x7B, 0x8B, 0xA1)   # 页脚浅灰
C_ACCENT = RGBColor(0xB8, 0x32, 0x2A)      # 节制砖红（核心指标/重点强调）
C_TEAL = RGBColor(0x0F, 0x6E, 0x6E)        # 节制深青（一致性/覆盖强调）
C_NAVY_CARD = RGBColor(0x13, 0x3B, 0x6D)   # 封面深蓝面板上的信息卡
C_NAVY_EDGE = RGBColor(0x2A, 0x55, 0x86)   # 深蓝面板上的细分隔边
C_LIGHT_BLUE = RGBColor(0xA9, 0xC8, 0xEF)  # 深蓝底上的辅助文字
C_ON_NAVY_DIM = RGBColor(0xD0, 0xDF, 0xF2) # 深蓝底上的说明文字

FONT_CN = "Microsoft YaHei"
FONT_EN = "Segoe UI"
TOTAL_SLIDES = 25


# =============================================================================
# 底层绘图辅助函数
# =============================================================================
def set_slide_bg(slide, color=C_WHITE):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_notes(slide, text: str):
    """写入演示者视图演讲者备注（含建议讲解要点与控时提示）。"""
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = text.strip()


def set_cell_border(cell, border_color="D2DEEE", border_width="6350", sides=("bottom",)):
    tcPr = cell._tc.get_or_add_tcPr()
    for side in ("lnL", "lnR", "lnT", "lnB"):
        for el in tcPr.findall(f"{{http://schemas.openxmlformats.org/drawingml/2006/main}}{side}"):
            tcPr.remove(el)
    side_map = {"left": "lnL", "right": "lnR", "top": "lnT", "bottom": "lnB"}
    for s in sides:
        ln = OxmlElement(f"a:{side_map[s]}")
        ln.set("w", border_width)
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solidFill = OxmlElement("a:solidFill")
        srgbClr = OxmlElement("a:srgbClr")
        srgbClr.set("val", border_color)
        solidFill.append(srgbClr)
        ln.append(solidFill)
        tcPr.append(ln)


def add_rect(slide, x, y, w, h, fill=None, line=None, line_pt=0.75, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        sh.adjustments[0] = 0.045
    if fill is not None:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if line is not None:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_pt)
    else:
        sh.line.fill.background()
    return sh


def add_textbox(slide, x, y, w, h, text, font_size=14, bold=False, color=C_INK,
                align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, font_name=FONT_CN,
                line_spacing=1.18, margin=0.04):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin * 0.5)
    tf.margin_bottom = Inches(margin * 0.5)
    lines = text.split("\n")
    for idx, ln in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = ln
        r.font.name = font_name
        r.font.size = Pt(font_size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def add_bullets(slide, x, y, w, h, items, font_size=12.5, color=C_INK,
                lead_color=C_NAVY, space_after=5, line_spacing=1.20):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, it in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        r0 = p.add_run()
        r0.text = "▪  "
        r0.font.name = FONT_EN
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = lead_color
        if isinstance(it, tuple):
            lead, body = it
            r1 = p.add_run()
            r1.text = lead
            r1.font.name = FONT_CN
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = lead_color
            r2 = p.add_run()
            r2.text = body
            r2.font.name = FONT_CN
            r2.font.size = Pt(font_size)
            r2.font.bold = False
            r2.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = it
            r.font.name = FONT_CN
            r.font.size = Pt(font_size)
            r.font.color.rgb = color
    return tb


def add_picture_fit(slide, img_path: Path, x, y, max_w, max_h,
                    frame=True, caption=None, caption_size=10.2):
    """按原始宽高比居中自适应插入图片，绝不拉伸变形，可选加精致细框与图注。"""
    cap_h = 0.28 if caption else 0.0
    box_h = max_h - cap_h
    pad = 0.07 if frame else 0.0

    if frame:
        add_rect(slide, x, y, max_w, box_h, fill=C_WHITE, line=C_BORDER, line_pt=0.85, rounded=True)

    with Image.open(img_path) as im:
        iw, ih = im.size
    avail_w = max_w - 2 * pad
    avail_h = box_h - 2 * pad
    scale = min(avail_w / iw, avail_h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (max_w - pw) / 2.0
    py = y + (box_h - ph) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), width=Inches(pw), height=Inches(ph))

    if caption:
        add_textbox(slide, x, y + box_h + 0.02, max_w, cap_h, caption,
                    font_size=caption_size, color=C_MUTED, align=PP_ALIGN.CENTER, margin=0.0)


def add_card(slide, x, y, w, h, title=None, body=None, items=None,
             fill=C_ICE, accent_bar=True, title_size=13.8, body_size=11.8,
             bar_color=C_NAVY, space_after=4, line_spacing=1.20):
    add_rect(slide, x, y, w, h, fill=fill, line=C_BORDER, line_pt=0.75, rounded=True)
    left_pad = 0.14
    if accent_bar:
        add_rect(slide, x, y + 0.11, 0.06, h - 0.22, fill=bar_color, line=None, rounded=False)
        left_pad = 0.18
    cur_y = y + 0.08
    if title:
        add_textbox(slide, x + left_pad, cur_y, w - left_pad - 0.10, 0.32, title,
                    font_size=title_size, bold=True, color=C_NAVY, margin=0.02)
        cur_y += 0.32
    if body:
        add_textbox(slide, x + left_pad, cur_y, w - left_pad - 0.10, h - (cur_y - y) - 0.06, body,
                    font_size=body_size, color=C_INK, line_spacing=line_spacing, margin=0.02)
    if items:
        add_bullets(slide, x + left_pad, cur_y, w - left_pad - 0.10, h - (cur_y - y) - 0.06,
                    items, font_size=body_size, space_after=space_after, line_spacing=line_spacing)


def add_formula_images(slide, keys, x, y, w, h, max_scale=1.5, gap=0.12, direction="row"):
    """将论文 MathType 公式图按原始比例居中排入区域，绝不拉伸变形。"""
    if isinstance(keys, str):
        keys = [keys]
    dims = []
    for key in keys:
        with Image.open(FORMULA_DIR / f"{key}.png") as im:
            dims.append((im.width / FORMULA_ASSET_DPI, im.height / FORMULA_ASSET_DPI))
    if direction == "row":
        nat_w = sum(iw for iw, _ in dims) + gap * (len(dims) - 1)
        nat_h = max(ih for _, ih in dims)
    else:
        nat_w = max(iw for iw, _ in dims)
        nat_h = sum(ih for _, ih in dims) + gap * (len(dims) - 1)
    scale = min(max_scale, w / nat_w, h / nat_h)
    if scale <= 0:
        raise ValueError(f"公式区域过小，无法容纳 {keys}")
    widths = [iw * scale for iw, _ in dims]
    heights = [ih * scale for _, ih in dims]
    total_w = sum(widths) + gap * (len(dims) - 1) if direction == "row" else max(widths)
    total_h = max(heights) if direction == "row" else sum(heights) + gap * (len(dims) - 1)
    cur_x = x + (w - total_w) / 2.0
    cur_y = y + (h - total_h) / 2.0
    for key, iw, ih in zip(keys, widths, heights):
        if direction == "row":
            py = y + (h - ih) / 2.0
            px = cur_x
            cur_x += iw + gap
        else:
            px = x + (w - iw) / 2.0
            py = cur_y
            cur_y += ih + gap
        slide.shapes.add_picture(str(FORMULA_DIR / f"{key}.png"), Inches(px), Inches(py), width=Inches(iw), height=Inches(ih))


def add_formula_box(slide, x, y, w, h, label, formulas, note=None, bar_color=C_NAVY,
                    max_scale=1.5, gap=0.12, direction="row"):
    """学术公式强调卡：白底深蓝左栏 + 论文原始 MathType 渲染公式。"""
    add_rect(slide, x, y, w, h, fill=C_WHITE, line=C_BORDER, line_pt=0.85, rounded=True)
    add_rect(slide, x, y + 0.08, 0.055, h - 0.16, fill=bar_color, line=None)
    add_textbox(slide, x + 0.14, y + 0.06, w - 0.22, 0.26, label,
                font_size=11.2, bold=True, color=C_NAVY_MID, margin=0.0)
    fy = y + 0.31
    fh = h - 0.31 - (0.30 if note else 0.07)
    add_formula_images(slide, formulas, x + 0.14, fy, w - 0.22, fh,
                       max_scale=max_scale, gap=gap, direction=direction)
    if note:
        add_textbox(slide, x + 0.14, y + h - 0.30, w - 0.22, 0.26, note,
                    font_size=10.2, color=C_MUTED, margin=0.0)


def add_kpi_card(slide, x, y, w, h, value, label, sub="", value_color=C_NAVY, fill=C_ICE, val_size=21):
    add_rect(slide, x, y, w, h, fill=fill, line=C_BORDER, line_pt=0.75, rounded=True)
    add_rect(slide, x + 0.16, y, w - 0.32, 0.045, fill=value_color, line=None)
    add_textbox(slide, x + 0.08, y + 0.09, w - 0.16, 0.44, value,
                font_size=val_size, bold=True, color=value_color, align=PP_ALIGN.CENTER,
                font_name=FONT_EN, margin=0.0)
    add_textbox(slide, x + 0.08, y + 0.54, w - 0.16, 0.26, label,
                font_size=11.8, bold=True, color=C_INK, align=PP_ALIGN.CENTER, margin=0.0)
    if sub:
        add_textbox(slide, x + 0.08, y + 0.80, w - 0.16, 0.24, sub,
                    font_size=9.8, color=C_MUTED, align=PP_ALIGN.CENTER, margin=0.0)


def add_styled_table(slide, x, y, w, h, headers, rows, col_widths=None,
                     font_size=10.0, highlight_row=None, left_align_cols=(0,)):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    if col_widths:
        for ci, cw in enumerate(col_widths):
            tbl.columns[ci].width = Inches(cw)

    # 表头
    for ci, htxt in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_top = Inches(0.025)
        cell.margin_bottom = Inches(0.025)
        cell.margin_left = Inches(0.04)
        cell.margin_right = Inches(0.04)
        set_cell_border(cell, "0B2D5C", "12700", ("bottom",))
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = htxt
        r.font.name = FONT_CN
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = C_WHITE

    # 数据行
    for ri, rdata in enumerate(rows, start=1):
        is_hl = (highlight_row is not None and ri - 1 == highlight_row)
        bg = C_ICE_DARK if is_hl else (C_WHITE if ri % 2 == 1 else C_ICE)
        for ci, val in enumerate(rdata):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_top = Inches(0.022)
            cell.margin_bottom = Inches(0.022)
            cell.margin_left = Inches(0.04)
            cell.margin_right = Inches(0.04)
            set_cell_border(cell, "D2DEEE", "6350", ("bottom",))
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci in left_align_cols else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT_CN
            r.font.size = Pt(font_size)
            r.font.bold = is_hl or (ci == 0)
            r.font.color.rgb = C_NAVY if is_hl else C_INK
    return tbl_shape


def add_content_chrome(slide, sec_tag, title, page_num):
    """普通内容页统一母版：纯白背景 + 左上章节徽章与标题 + 右上哈工大校徽校名 + 右下页码。"""
    set_slide_bg(slide, C_WHITE)
    add_rect(slide, 0, 0, 13.333, 0.055, fill=C_NAVY, line=None)

    pill_w = max(1.68, len(sec_tag) * 0.14 + 0.30)
    add_rect(slide, 0.55, 0.20, pill_w, 0.27, fill=C_ICE_DARK, line=None, rounded=True)
    add_textbox(slide, 0.55, 0.20, pill_w, 0.27, sec_tag,
                font_size=10.2, bold=True, color=C_NAVY_MID,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    # 主标题（严格不加下划线）
    add_textbox(slide, 0.55, 0.51, 9.6, 0.46, title,
                font_size=22.5, bold=True, color=C_NAVY, align=PP_ALIGN.LEFT, margin=0.0)

    # 右上角哈工大校徽+校名图标
    with Image.open(LOGO_COMPACT) as im:
        lw, lh = im.size
    target_h = 0.44
    target_w = target_h * (lw / lh)
    slide.shapes.add_picture(str(LOGO_COMPACT), Inches(12.82 - target_w), Inches(0.26),
                             width=Inches(target_w), height=Inches(target_h))

    # 页脚只保留页码，避免重复标题与无关标签干扰阅读
    add_textbox(slide, 11.4, 7.12, 1.38, 0.28, f"{page_num:02d} / {TOTAL_SLIDES:02d}",
                font_size=9.5, color=C_MUTED, align=PP_ALIGN.RIGHT,
                font_name=FONT_EN, margin=0.0)


# =============================================================================
# 25 页详尽版答辩 PPT 构建（适配 17 分钟汇报，稳妥满足 20 分钟答辩上限）
# =============================================================================
def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # -------------------------------------------------------------------------
    # P01: 封面页（极简纯白学术封面，无边框、无侧栏，与尾页 P25 首尾呼应）
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, C_WHITE)

    with Image.open(LOGO_COMPACT) as im:
        fw, fh = im.size
    fl_h = 0.68
    fl_w = fl_h * (fw / fh)
    s1.shapes.add_picture(str(LOGO_COMPACT), Inches((13.333 - fl_w) / 2), Inches(0.68),
                          width=Inches(fl_w), height=Inches(fl_h))

    add_textbox(s1, 1.2, 1.54, 10.933, 0.36, "本科毕业论文答辩汇报",
                font_size=14.0, bold=True, color=C_NAVY_MID, align=PP_ALIGN.CENTER, margin=0.0)

    add_textbox(s1, 1.0, 2.16, 11.333, 1.56,
                "短波外辐射源双照射源\n航迹关联融合方法研究",
                font_size=38, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, line_spacing=1.24, margin=0.0)
    add_textbox(s1, 1.2, 3.84, 10.933, 0.64,
                "Research on Track Association and Fusion Method for Short-Wave\nExternal Radiation Sources with Dual Illuminators",
                font_size=12.8, color=C_MUTED, font_name=FONT_EN, align=PP_ALIGN.CENTER, line_spacing=1.25, margin=0.0)

    add_rect(s1, 5.45, 4.70, 2.433, 0.032, fill=C_NAVY, line=None)

    meta_cols = [
        (2.45, 4.10, [("答 辩 人：", "任东（2023112696）"), ("专　　业：", "电子与信息工程"), ("学　　院：", "未来技术学院")]),
        (7.15, 4.00, [("指导教师：", "耿钧 副教授"), ("答辩日期：", "2026年12月"), ("学　　校：", "哈尔滨工业大学")]),
    ]
    for col_x, col_w, rows_m in meta_cols:
        for idx, (k, v) in enumerate(rows_m):
            yy = 5.08 + idx * 0.48
            tb = s1.shapes.add_textbox(Inches(col_x), Inches(yy), Inches(col_w), Inches(0.36))
            tb.text_frame.word_wrap = False
            tb.text_frame.margin_left = tb.text_frame.margin_right = 0
            tb.text_frame.margin_top = tb.text_frame.margin_bottom = 0
            p = tb.text_frame.paragraphs[0]
            r1 = p.add_run(); r1.text = k; r1.font.name = FONT_CN; r1.font.size = Pt(13.8); r1.font.bold = True; r1.font.color.rgb = C_NAVY
            r2 = p.add_run(); r2.text = v; r2.font.name = FONT_CN; r2.font.size = Pt(13.8); r2.font.color.rgb = C_INK
    add_notes(s1, "【P01 · 约 15 秒】各位评委老师好！我是未来技术学院电子与信息工程专业的任东，指导教师是耿钧副教授。今天我汇报的题目是《短波外辐射源双照射源航迹关联融合方法研究》。")

    # -------------------------------------------------------------------------
    # P02: 汇报目录与全链路技术路线
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_content_chrome(s2, "CONTENTS", "汇报提纲与技术路线", 2)

    chapters = [
        ("01", "研究背景与天波建模", "双发单收体制、物理量测方程与 ADS-B 驱动场景"),
        ("02", "双照射源时空配准", "三参数联合最大似然标定与 Fisher 可辨识分析"),
        ("03", "单源机动目标滤波", "BA-IMM 双层滤波设计与多场景消融验证"),
        ("04", "跨照射源航迹关联", "JLGA 四维联合似然与匹配可靠性判别"),
        ("05", "分布式融合与航迹接力", "相关误差融合分析与覆盖互补全链路验证"),
    ]
    ch_h = 0.98
    ch_gap = 0.20
    for i, (num, head, sub) in enumerate(chapters):
        cy = 1.18 + i * (ch_h + ch_gap)
        add_rect(s2, 0.55, cy, 4.82, ch_h, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_rect(s2, 0.55, cy + 0.14, 0.06, ch_h - 0.28, fill=C_NAVY, line=None)
        add_rect(s2, 0.76, cy + 0.26, 0.50, 0.44, fill=C_NAVY, line=None, rounded=True)
        add_textbox(s2, 0.76, cy + 0.26, 0.50, 0.44, num, font_size=14, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s2, 1.40, cy + 0.13, 3.85, 0.34, head, font_size=14.2, bold=True, color=C_NAVY, margin=0.0)
        add_textbox(s2, 1.40, cy + 0.49, 3.85, 0.40, sub, font_size=11.0, color=C_MUTED, margin=0.0)

    add_picture_fit(s2, PICS / "fig1_2_tech_route.png", 5.62, 1.18, 7.16, 5.72,
                    frame=True, caption="全论文五阶段主处理链：建模与场景 → 时空配准 → 单源滤波 → 跨源关联 → 融合与接力")
    add_notes(s2, "【P02 · 约 30 秒】汇报分五部分，对应论文第 2 至第 6 章的端到端处理链：先建双发单收模型与场景，再依次解决时空配准、单源滤波、跨源关联与分布式融合接力，最后总结成果与展望。")

    # -------------------------------------------------------------------------
    # P03: 第 1 章 研究背景、贯穿物理场景与核心科学问题
    # -------------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_content_chrome(s3, "01  研究背景", "物理场景与核心科学问题", 3)

    add_picture_fit(s3, PICS / "fig1_1_principle.png", 0.55, 1.16, 6.15, 3.80,
                    frame=True, caption="天波传播模式下双照射源外辐射源雷达“双发单收”原理示意图")

    add_card(s3, 0.55, 5.08, 6.15, 1.86,
             title="体制优势与本文场景挑战",
             items=[
                 ("体制优势：", "利用非合作短波广播/通信信号经电离层反射，实现隐蔽、低成本、超视距远程探测。"),
                 ("本文场景挑战：", "本文天波工况同时面临虚高与设备偏置耦合、约 40% 高漏检、142 km 窄共视带及估计误差正相关，亟需全链路协同处理。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.0, space_after=4)

    # 右上：贯穿全场的物理场景与总问题（视觉锚点）
    add_rect(s3, 6.92, 1.16, 5.86, 1.82, fill=C_ICE_DARK, line=C_NAVY, line_pt=1.0, rounded=True)
    add_rect(s3, 6.92, 1.28, 0.08, 1.58, fill=C_NAVY, line=None)
    add_rect(s3, 7.14, 1.27, 1.72, 0.28, fill=C_NAVY, line=None, rounded=True)
    add_textbox(s3, 7.14, 1.27, 1.72, 0.28, "贯穿全篇的核心问题", font_size=10.2, bold=True,
                color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(s3, 7.14, 1.61, 5.48, 0.62,
                "两台远距离短波发射源照射同一飞机，受电离层波动与稀疏观测影响，接收站得到的两条局部航迹存在系统性错位、精度偏低且时断时续：",
                font_size=10.8, color=C_INK, line_spacing=1.18, margin=0.0)
    add_textbox(s3, 7.14, 2.26, 5.48, 0.62,
                "如何让两条不够准确、不同步、时断时续的局部航迹，\n最终形成一条连续、可靠的全局航迹？",
                font_size=12.6, bold=True, color=C_NAVY, line_spacing=1.22, margin=0.0)

    # 右下：上述总问题的四个具体表现（紧扣第 3–6 章）
    challenges = [
        ("1", "系统错位（时空配准）", "等效虚高与时基距离偏置非线性耦合，常值配准模型在天波几何下失效。"),
        ("2", "局部失配（单源滤波）", "单帧粗量测与约 40% 漏检易使传统 IMM-UKF 滞后并低估协方差。"),
        ("3", "跨源歧义（航迹关联）", "约 142 km 有限共视带内，邻近平行与密集交汇下易发生错误匹配。"),
        ("4", "融合失稳（分布式融合）", "双链路估计误差正相关且精度不对称，直接融合可能出现负增益。"),
    ]
    for i, (num, h, b) in enumerate(challenges):
        cy = 3.10 + i * 0.99
        add_rect(s3, 6.92, cy, 5.86, 0.87, fill=C_ICE, line=C_BORDER, line_pt=0.75, rounded=True)
        ov = s3.shapes.add_shape(MSO_SHAPE.OVAL, Inches(7.08), Inches(cy + 0.21), Inches(0.44), Inches(0.44))
        ov.fill.solid(); ov.fill.fore_color.rgb = C_NAVY; ov.line.fill.background()
        add_textbox(s3, 7.08, cy + 0.21, 0.44, 0.44, num, font_size=13.5, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s3, 7.66, cy + 0.08, 4.98, 0.28, h, font_size=12.4, bold=True, color=C_NAVY, margin=0.0)
        add_textbox(s3, 7.66, cy + 0.37, 4.98, 0.44, b, font_size=10.6, color=C_INK, line_spacing=1.15, margin=0.0)
    add_notes(s3, "【P03 · 约 55 秒】先看贯穿全文的物理场景：两台远距离短波发射源经电离层反射照射同一架飞机，由同一接收站多波束接收，分别得到两条误差较大的局部航迹。受电离层传播波动和稀疏观测影响，两条航迹会系统性错位、局部中断，且不能直接融合。因此本文围绕一个核心问题展开：如何让两条不够准确、不同步、时断时续的局部航迹，形成一条连续、可靠的全局航迹？这个问题具体拆解为配准、滤波、关联、融合四个环环相扣的挑战。")

    # -------------------------------------------------------------------------
    # P04: 第 2 章 “双发单收”天波双基地量测模型与数学方程
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_content_chrome(s4, "02  量测建模", "天波双基地量测模型与参数设定", 4)

    add_picture_fit(s4, PICS / "fig2_2_group_range.png", 0.55, 1.18, 5.75, 3.62,
                    frame=True, caption="单跳天波传播等效虚高反射路径与双基地群距离几何模型")

    add_card(s4, 0.55, 4.92, 5.75, 1.98,
             title="单接收站双波束观测与分别建模前提",
             items=[
                 ("信号分离：", "两台外辐射源工作在不同载频/带宽，接收站通过数字多波束形成（DBF）同时指向各自责任空域。"),
                 ("量测分别建模：", "两链路信号带宽、信噪比、反射点电离层虚高与直达波参考通道各异，故原始量测噪声与系统偏差分别建模。"),
             ],
             fill=C_ICE, title_size=13.2, body_size=11.2, space_after=4)

    # 右上：与定稿论文式(3-3)、(2-5)逐式对应的 MathType 渲染公式
    add_formula_box(s4, 6.52, 1.18, 6.26, 1.00,
                    "1. 含虚高与同步距离偏置的群距离观测方程",
                    "eq3_3_range_obs",
                    "两段球面弦长、等效虚高、同步距离偏置与量测噪声共同进入群距离观测",
                    max_scale=1.43)

    add_formula_box(s4, 6.52, 2.28, 6.26, 1.55,
                    "2. 双基地多普勒速度量测方程",
                    "eq2_5_doppler",
                    "r₀、r₁ 为发射段与接收段的半程斜距；结合群距离、方位与多普勒三维量测可反演目标位置",
                    max_scale=1.05, bar_color=C_NAVY_MID)

    # 右下：链路 1 / 链路 2 完整观测参数表
    add_styled_table(
        s4, 6.52, 3.95, 6.26, 2.95,
        headers=["观测/仿真参数", "链路 1（相对高精度）", "链路 2（相对低精度）"],
        rows=[
            ["群距离噪声标准差", "10 km", "20 km"],
            ["方位角噪声标准差", "1.0°", "1.5°"],
            ["多普勒速度噪声标准差", "2.0 m/s", "4.0 m/s"],
            ["采样周期 / 检测概率", "30 s / 0.60", "30 s / 0.60"],
            ["等效虚高真值 / 标称初值", "320 km / 300 km", "320 km / 300 km"],
            ["预设距离偏置 / 方位偏置", "+20 km / -3.0°", "-15 km / +3.5°"],
            ["单帧定位基准误差量级", "~25–35 km", "~45–60 km"],
        ],
        col_widths=[2.36, 1.95, 1.95], font_size=9.5
    )
    add_notes(s4, "【P04 · 约 40 秒】第 2 章建立双发单收天波量测模型。接收站通过异频分离与多波束形成并行提取两链路回波，因两链路带宽与通道各异，原始量测噪声与系统偏差分别建模。观测方程包含群距离、方位角与多普勒三维量测，其中等效虚高与距离偏置直接耦合。右下表给出了非对称双链路参数：链路 2 噪声为链路 1 的 1.5 至 2 倍，采样周期 30 秒，检测概率 0.6。\n【防追问备忘】此处“原始量测噪声分别建模”与第 6 章“滤波后局部状态估计误差正相关”并不矛盾：原始量测噪声可以相互独立，但两条链路观测的是同一机动目标，共用相似的运动模型失配误差，滤波后状态估计误差仍会呈现低中度正相关。")

    # -------------------------------------------------------------------------
    # P05: 第 2 章 两种站点布设几何与数据驱动场景构造（满版面重构：左上大图 + 右上卡片 + 底部通栏表）
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_content_chrome(s5, "02  布设与场景", "双照射源布设构型与数据驱动场景", 5)

    add_picture_fit(s5, PICS / "fig2_1_layout.png", 0.55, 1.18, 7.52, 3.64,
                    frame=True, caption="（a）近共视布设（共用 45° 宽波束）；（b）覆盖互补布设（双 15° 波束南北错开）")

    add_card(s5, 8.27, 1.18, 4.51, 3.64,
             title="ADS-B 数据驱动与防泄漏机制",
             items=[
                 ("真实运动学真值：", "采用民航实测 ADS-B 航迹作为真实位置与速度轨迹，避免纯理想模型过于乐观。"),
                 ("统一弧长口径：", "覆盖判定与群距离反演全链路统一采用地球大圆弧长口径，消除弦长与弧长偏差。"),
                 ("标校与评估分离：", "按采集时段严格划分为独立标校集（第 3 章）与评价集（第 4–6 章），杜绝数据泄漏。"),
             ],
             fill=C_ICE, title_size=13.2, body_size=11.3, space_after=6)

    add_styled_table(
        s5, 0.55, 4.96, 12.23, 1.96,
        headers=["几何布设参数", "近共视布设（第 6.5 节）", "覆盖互补布设（第 3–5 章、第 6.6 节）"],
        rows=[
            ["共用接收站 Rx", "105.25°E, 30.15°N", "92.50°E, 31.45°N"],
            ["发射站 Tx1 / Tx2 与基线", "101.25°E, 31.15°N / 29.15°N（均约 399 km）", "88.50°E, 31.45°N（379 km）/ 88.61°E, 29.46°N（433 km）"],
            ["接收波束指向与宽度", "双链路共用 93° 中心 / 45° 宽波束", "83.53°（北）/ 92.73°（南），单波束宽 15°"],
            ["探测距离窗与共视特征", "1 000–2 000 km · 近似全共视", "1 100–2 000 km · 共视带约 142 km，并集跨度 604 km"],
        ],
        col_widths=[2.60, 4.45, 5.18], font_size=10.0
    )
    add_notes(s5, "【P05 · 约 45 秒】本文设计了两套单接收站布设：左侧近共视布设共用 45 度宽波束，隔离视场切出干扰，专用于第 6.5 节融合方法对比；右侧覆盖互补布设由同一接收站形成南北错开的两个 15 度波束，产生 142 km 共视带，用于第 3 至 5 章和第 6.6 节全链路测试，并按时段严格分离标校集与评价集。")

    # -------------------------------------------------------------------------
    # P06: 第 2 章 覆盖互补主场景有效覆盖结构与空间分布
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_content_chrome(s6, "02  主场景统计", "覆盖互补主场景空间分布特征", 6)

    kpis = [
        ("57 条 / 63 段", "真实 ADS-B 航迹", "2 033 帧 · 并发均值 6.0 / 峰值 12", C_NAVY),
        ("5 100 帧", "有效覆盖目标帧", "统一大圆弧长口径（12 281 原始帧）", C_NAVY_MID),
        ("+64.1% / +53.8%", "双源覆盖并集扩展", "较链路 1(3 108) / 链路 2(3 317)", C_ACCENT),
        ("142 km / 604 km", "共视带 / 并集跨度", "沿 107.40°E 走廊经线实测", C_TEAL),
    ]
    kw = 2.88
    kgap = 0.236
    for i, (v, l, sub, vc) in enumerate(kpis):
        add_kpi_card(s6, 0.55 + i * (kw + kgap), 1.16, kw, 1.14, v, l, sub, value_color=vc)

    add_picture_fit(s6, PICS / "fig2_3_density.png", 0.55, 2.46, 6.72, 3.20,
                    frame=True, caption="主场景有效覆盖构成（仅链路1: 1 783 / 仅链路2: 1 992 / 共视: 1 325）及并集增益")
    add_card(s6, 0.55, 5.78, 6.72, 1.14,
             title="覆盖互补结构特征",
             body="互补单源段合计占 74.1%、双源共视段占 25.9%，既为共视融合提供样本，又凸显跨区接力持续跟踪的必要性。",
             fill=C_ICE, title_size=12.4, body_size=11.0, bar_color=C_NAVY_MID)
    add_picture_fit(s6, PICS / "fig2_4_tracks.png", 7.47, 2.46, 5.31, 4.46,
                    frame=True, caption="主场景航迹空间覆盖分段（蓝: 仅链路1 / 绿: 仅链路2 / 紫: 共视）")
    add_notes(s6, "【P06 · 约 35 秒】在 63 段真实 ADS-B 航迹驱动的主场景中，共有 5 100 个有效目标帧，其中互补单源段占 74.1%、双源共视段占 25.9%。双源并集较单源分别扩展 64.1% 与 53.8%，形成 142 km 共视过渡带与 604 km 总跨度，既支持共视融合，也凸显跨区航迹接力的价值。")

    # -------------------------------------------------------------------------
    # P07: 第 3 章 三参数联合最大似然时空配准模型
    # -------------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_content_chrome(s7, "03  时空配准", "三参数联合时空配准模型", 7)

    add_picture_fit(s7, PICS / "fig3_registration_flow.png", 0.55, 1.18, 6.20, 3.45,
                    frame=True, caption="基于多航迹 ADS-B 参考信息的三参数联合配准与位置重解算流程")

    add_card(s7, 0.55, 4.76, 6.20, 2.14,
             title="两类时间误差的解耦处理策略",
             items=[
                 ("已知异步采样偏移：", "采用局部航迹因果外推将双链路观测对齐至统一比较时刻，无未来信息泄漏。"),
                 ("未知时基同步残差 Δt：", "短波天波径向速度相对光速可忽略，将时基漂移等效折算为常值同步距离偏置，其大小等于光速与残差之积。"),
                 ("逐链路独立标定：", "同一链路内共享等效虚高、同步距离偏置与方位偏差三个参数，两条链路各自利用多条标校航迹联合求解。"),
             ],
             fill=C_ICE, title_size=13.2, body_size=11.2, space_after=4)

    add_formula_box(s7, 6.95, 1.18, 5.83, 1.40,
                    "1. 多航迹加权非线性最小二乘估计准则",
                    "eq3_5_cost",
                    "距离与方位残差按噪声方差归一化；等价于加权最大似然联合估计",
                    max_scale=1.13)

    add_formula_box(s7, 6.95, 2.68, 5.83, 1.18,
                    "2. 有界 Logistic 参数映射与 LM 迭代求解",
                    "eq3_6_logistic",
                    "将待估参数映射至物理可行区间后，采用 Levenberg–Marquardt 算法迭代求解",
                    max_scale=1.30, bar_color=C_NAVY_MID)

    add_card(s7, 6.95, 3.98, 5.83, 2.92,
             title="为什么常规常值偏置配准在天波场景失效？",
             items=[
                 ("几何非线性耦合：", "虚高失配引起的群距离偏差随目标距离剧烈变化，近远距灵敏度可相差 2 倍以上。"),
                 ("误差投影放大：", "若仅做静态经纬度/距离常值平移，近距与远距目标会出现反向残差，并直接传导至后端关联门限与融合一致性。"),
                 ("三参数闭环价值：", "同时修正传播模型参数 h 与设备偏置 (ΔR, Δθ)，为后端第 4–6 章提供统一的公共空间基准。"),
             ],
             fill=C_ICE, title_size=13.2, body_size=11.3, bar_color=C_ACCENT, space_after=5)
    add_notes(s7, "【P07 · 约 45 秒】第 3 章解决系统错位。我们将异步采样差用因果外推对齐，将未知时基残差等效为距离偏置，与等效虚高、方位偏差共同组成三参数向量，采用多航迹加权最小二乘联合求解，再重解算目标位置，有效克服常规常值平移配准在天波几何下的非线性残差。")

    # -------------------------------------------------------------------------
    # P08: 第 3 章 Fisher 信息矩阵与参数可辨识机理分析
    # -------------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_content_chrome(s8, "03  可辨识分析", "Fisher 信息矩阵与参数可辨识条件", 8)

    add_picture_fit(s8, PICS / "fig3_sensitivity.png", 0.55, 1.18, 6.10, 2.86,
                    frame=True, caption="群距离对等效虚高的灵敏度随目标地面距离的单调衰减特性")
    add_picture_fit(s8, PICS / "fig3_1_crlb_vs_n.png", 0.55, 4.16, 6.10, 2.76,
                    frame=True, caption="灵敏度变异系数 CV(s) 对几何放大因子 α 与样本积累下界的影响")

    add_formula_box(s8, 6.88, 1.18, 5.90, 1.25,
                    "1. 距离子块 Fisher 信息矩阵与局部可辨识充要条件",
                    "eq3_10_fisher",
                    "当且仅当灵敏度方差大于零时，h 与 ΔR 局部可分离；单距离点必然病态",
                    max_scale=1.25)

    add_formula_box(s8, 6.88, 2.55, 5.90, 1.23,
                    "2. 距离偏置估计标准差 Cramér–Rao 下界与几何放大因子",
                    ["eq3_12_crlb", "eq3_13_alpha"],
                    "CV(s) 越小，几何放大因子 α 急剧增大，单纯堆样本无法弥补几何跨度不足",
                    max_scale=1.20, gap=0.22, bar_color=C_ACCENT)

    add_card(s8, 6.88, 3.90, 5.90, 3.00,
             title="多航迹标校集构造的工程指导原则",
             items=[
                 ("扩大地面距离跨度：", "优先联合 1 100–2 000 km 宽距离带多条民航航迹，将 CV(s) 提至 0.12 以上压低 α。"),
                 ("破除单航路共线退化：", "单条近恒定距离航路（如纯东西向）灵敏度几乎恒定，无法分离 h 与 ΔR；需纳入南北向/斜向穿越航迹。"),
                 ("时间窗口稳态约束：", "标校窗口内电离层需近似平稳，通过多航迹空间并发积累数千样本，而非无限拉长观测时间。"),
             ],
             fill=C_ICE, title_size=13.2, body_size=11.3, bar_color=C_NAVY_MID, space_after=5)
    add_notes(s8, "【P08 · 约 40 秒】为什么联合标定必须用多条航迹？由 Fisher 信息矩阵可知，虚高和距离偏置能否分离，关键取决于标校样本的地面距离跨度。如果航迹只集中在单一距离段，两参数高度共线，单纯堆样本也无法改善精度；因此工程上必须联合宽距离带的多条非共线航迹进行短窗并发标校。")

    # -------------------------------------------------------------------------
    # P09: 第 3 章 时空配准仿真验证
    # -------------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_content_chrome(s9, "03  配准验证", "时空配准精度与失配抑制验证", 9)

    add_picture_fit(s9, PICS / "fig3_registration_demo.png", 0.55, 1.18, 5.75, 4.78,
                    frame=True, caption="真实 ADS-B 转弯航迹配准前/后对比：逐点 RMSE 由 93.1 km 压降至 31.5 km")
    add_card(s9, 0.55, 6.06, 5.75, 0.86,
             title="联合标定结论",
             body="双链路三参数均实现无偏估计，样本标准差贴近 CRLB 下界（0.99–1.14 倍）。",
             fill=C_ICE, title_size=11.8, body_size=10.6, bar_color=C_NAVY)

    add_styled_table(
        s9, 6.50, 1.18, 6.28, 2.28,
        headers=["链路(样本数)", "参数", "真值", "估计均值", "样本标准差", "CRLB 下界"],
        rows=[
            ["链路 1 (4 215)", "h / km", "320", "320.323", "1.053", "0.921"],
            ["链路 1 (4 215)", "ΔR / km", "20", "19.547", "1.467", "1.286"],
            ["链路 1 (4 215)", "Δθ / °", "-3.0", "-3.000", "0.0163", "0.0154"],
            ["链路 2 (5 575)", "h / km", "320", "320.188", "1.553", "1.517"],
            ["链路 2 (5 575)", "ΔR / km", "-15", "-15.338", "2.111", "2.128"],
            ["链路 2 (5 575)", "Δθ / °", "3.5", "3.503", "0.0220", "0.0201"],
        ],
        col_widths=[1.42, 0.92, 0.68, 1.04, 1.11, 1.11], font_size=9.5
    )

    add_picture_fit(s9, PICS / "fig3_2_e7_mismatch.png", 6.50, 3.58, 6.28, 3.34,
                    frame=True, caption="初始虚高失配对照：三参数联合配准显著抑制失配向后端融合传导")
    add_notes(s9, "【P09 · 约 50 秒】配准实验给出三组结果：左图 77 帧真实转弯航迹配准后，逐点定位 RMSE 由 93.1 km 压降至 31.5 km；右上表 50 种子统计表明，双链路三参数均实现无偏估计，标准差贴近 CRLB 下界的 0.99 至 1.14 倍；右下对照实验证实，若不配准，40 km 虚高失配会使后端融合增益从 13% 骤降至 3% 以下，而三参数联合配准显著抑制了失配向后端的传导。")

    # -------------------------------------------------------------------------
    # P10: 第 4 章 单源机动滤波场景与 BA-IMM 架构
    # -------------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_content_chrome(s10, "04  滤波架构", "单源机动滤波场景与 BA-IMM 架构", 10)

    add_picture_fit(s10, PICS / "fig4_1_baimm_structure.png", 0.55, 1.18, 6.30, 3.92,
                    frame=True, caption="BA-IMM 双层协同滤波架构：上层先验标定与期望模态交互 + 下层有界协方差调整")

    add_card(s10, 0.55, 5.22, 6.30, 1.70,
             title="传统 IMM-UKF 在天波低精度场景的局限",
             items=[
                 ("先验与步长失配：", "经验转弯网格与固定步长转移矩阵在 30 s 采样、40% 漏检下适应性不足。"),
                 ("协方差低估传导：", "粗量测与机动切换引发预测协方差低估，影响下游关联门限与融合权重。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.0, bar_color=C_ACCENT, space_after=4)

    add_picture_fit(s10, PICS / "fig4_0_scenarios.png", 7.05, 1.18, 5.73, 2.86,
                    frame=True, caption="单源滤波测试集：受控仿真（S1–S3）与真实 ADS-B 航迹（A1–A4）")

    add_card(s10, 7.05, 4.16, 5.73, 2.76,
             title="BA-IMM 双层解耦设计思想",
             items=[
                 ("上层（模型交互层）：", "依据民航统计先验标定对称五锚点与分档过程噪声，结合 CTMC 连续时间生成元转移与动态期望模态（EMA）连续逼近转弯率。"),
                 ("下层（子滤波更新层）：", "依据后验残差二阶矩引入有界标量协方差放大因子，温和校准机动滞后与协方差低估，同时严格保留标准高斯似然与完整混合矩输出。"),
             ],
             fill=C_ICE, title_size=13.2, body_size=11.2, bar_color=C_NAVY, space_after=6)
    add_notes(s10, "【P10 · 约 40 秒】进入第 4 章单源机动滤波。针对天波 30 秒采样、40% 漏检与粗量测带来的模型失配和协方差低估，构建了仿真与实测 ADS-B 测试集，提出 BA-IMM 双层协同架构：上层解决运动模型与转移先验不匹配，下层解决滤波协方差低估。")

    # -------------------------------------------------------------------------
    # P11: 第 4 章（拆分第一页）民航巡航先验统计与跨步转移特性（全幅大图 + 底部双卡）
    # -------------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_content_chrome(s11, "04  运动先验", "民航巡航先验统计与跨步转移特性", 11)

    add_picture_fit(s11, PICS / "fig4_2_adsb_prior.png", 0.55, 1.16, 12.23, 4.44,
                    frame=True, caption="（a）实测民航 ADS-B 巡航转弯率分布与对称五锚点标定；（b）连续时间马尔可夫链模态自保持概率随漏检间隔的演化")

    add_card(s11, 0.55, 5.72, 6.00, 1.22,
             title="实测转弯率长尾分布与对称五锚点标定",
             body="相邻 30 s 速度变化中位数仅 0.51 m/s，转弯率主体集中于 0.2–1.0 °/s；据此标定对称五锚点 {0, ±0.22, ±0.85} °/s。",
             fill=C_ICE, title_size=12.4, body_size=10.8, bar_color=C_NAVY)

    add_card(s11, 6.78, 5.72, 6.00, 1.22,
             title="连续时间生成元与漏检跨步转移一致性",
             body="由实测数据标定连续时间生成元 G₆，通过矩阵指数导出任意漏检间隔 Δt 下的离散转移矩阵，转弯自保持概率平滑衰减。",
             fill=C_ICE, title_size=12.4, body_size=10.8, bar_color=C_TEAL)
    add_notes(s11, "【P11 · 约 30 秒】我们先从真实民航 ADS-B 数据提取运动先验：左图统计表明巡航转弯率呈缓转密集、快转长尾特征，据此标定对称五锚点；右图用连续时间马尔可夫链自然适配 40% 漏检带来的变间隔预测，替代传统固定一步转移矩阵。")

    # -------------------------------------------------------------------------
    # P12: 第 4 章（拆分第二页）BA-IMM 核心算法与自适应更新机理（顶部核心思想横幅 + 三列清晰分层）
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_content_chrome(s12, "04  滤波机理", "BA-IMM 核心算法与自适应更新机理", 12)

    # 顶部双层核心思想总览条，降低评委认知负担
    add_rect(s12, 0.55, 1.14, 12.23, 0.58, fill=C_ICE_DARK, line=C_NAVY, line_pt=0.9, rounded=True)
    add_rect(s12, 0.55, 1.22, 0.075, 0.42, fill=C_NAVY, line=None)
    add_textbox(s12, 0.74, 1.16, 11.90, 0.52,
                "核心思想：上层（先验五锚点 + CTMC + EMA）解决运动模型与转移先验不匹配   ｜   下层（有界协方差调整）解决粗量测下的协方差低估",
                font_size=12.0, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    ba_cards = [
        ("上层 ①：五锚点先验与 CTMC 转移",
         "eq4_7_ctmc",
         [
             ("解决什么问题：", "固定经验网格与定步长转移矩阵在 40% 漏检下先验失配。"),
             ("怎么实现：", "依据民航统计标定五锚点与分档过程噪声，用矩阵指数统一处理任意漏检间隔。"),
             ("为何有效：", "免去短航迹在线转移矩阵辨识，避免粗噪声过拟合。"),
         ],
         C_NAVY),
        ("上层 ②：动态期望模态（EMA）",
         "eq4_6_ema",
         [
             ("解决什么问题：", "离散锚点存在量化误差，而直飞段粗噪声易诱发误切模。"),
             ("怎么实现：", "增设缓冲模态承载带阻尼收缩的连续转弯率估计。"),
             ("为何有效：", "稳态直飞平滑拉回零点防抖动，持续转弯迅速逼近真实速率。"),
         ],
         C_NAVY_MID),
        ("下层 ③：有界标量协方差调整",
         "eq4_14_cov_inflation",
         [
             ("解决什么问题：", "粗量测与机动起始易引发预测协方差低估，污染下游关联融合。"),
             ("怎么实现：", "依据后验残差二阶矩执行两步标量放大，并将因子锁定在 [1, 4]。"),
             ("为何有效：", "平稳段近似为 1、机动段温和校准，有效避免无界发散风险。"),
         ],
         C_ACCENT),
    ]
    cw3 = 3.92
    cg3 = 0.235
    for i, (h, eq, items, col) in enumerate(ba_cards):
        cx = 0.55 + i * (cw3 + cg3)
        add_rect(s12, cx, 1.86, cw3, 5.06, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_rect(s12, cx, 1.98, 0.065, 4.82, fill=col, line=None)
        add_textbox(s12, cx + 0.18, 1.96, cw3 - 0.28, 0.36, h, font_size=13.2, bold=True, color=C_NAVY, margin=0.0)
        add_rect(s12, cx + 0.18, 2.38, cw3 - 0.32, 1.24, fill=C_WHITE, line=C_BORDER, line_pt=0.65, rounded=True)
        add_formula_images(s12, eq, cx + 0.24, 2.46, cw3 - 0.44, 1.08, max_scale=1.60)
        add_bullets(s12, cx + 0.18, 3.74, cw3 - 0.30, 3.06, items,
                    font_size=11.1, space_after=7, line_spacing=1.20)
    add_notes(s12, "【P12 · 约 35 秒】这一页的公式留给老师参考，口头上只抓一句话：BA-IMM 的上层通过民航先验五锚点、CTMC 和动态期望模态，解决运动模型与漏检转移先验不匹配；下层在更新步引入约束在 [1, 4] 的有界标量放大因子，解决粗量测下的协方差低估，确保输出给后端的误差协方差真实可信。")

    # -------------------------------------------------------------------------
    # P13: 第 4 章 单源滤波算法精度与一致性评估（满版面重构：左上宽图 98.5% 填充 + 右上 2x2 KPI + 下方表与卡）
    # -------------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_content_chrome(s13, "04  滤波对比", "单源滤波算法精度与一致性评估", 13)

    add_picture_fit(s13, PICS / "fig4_3_sota_compare.png", 0.55, 1.16, 7.82, 3.30,
                    frame=True, caption="双链路 9 种单源滤波算法定位 RMSE 与 2D 95% 误差椭圆覆盖率对比")

    kpis4 = [
        ("15.51 / 21.71 km", "双链路全帧 RMSE 最优", "较对照算法均显著降低", C_NAVY),
        ("3.20 / 3.12", "NIS 最贴近理论值 3.0", "有效缓解粗量测协方差低估", C_TEAL),
        ("93.1% / 94.3%", "2D 95% 椭圆覆盖率首位", "4D NEES 达 84.7% / 88.1%", C_ACCENT),
        ("p < 10⁻⁶", "50 种子配对检验显著", "双链路精度一致性全面领先", C_NAVY_MID),
    ]
    for idx_k, (v, l, sub, vc) in enumerate(kpis4):
        kx = 8.56 + (idx_k % 2) * 2.16
        ky = 1.16 + (idx_k // 2) * 1.70
        add_kpi_card(s13, kx, ky, 2.06, 1.58, v, l, sub, value_color=vc, val_size=15.5)

    add_styled_table(
        s13, 0.55, 4.58, 7.82, 2.34,
        headers=["代表算法", "链路1 全帧", "链路1 转弯", "链路1 NIS", "链路1 95%", "链路2 全帧", "链路2 95%"],
        rows=[
            ["CV-UKF", "16.38", "16.34", "5.49", "88.2%", "22.19", "91.1%"],
            ["Orig-IMM", "16.38", "15.44", "4.00", "91.5%", "23.20", "93.6%"],
            ["Std-IMM", "16.07", "15.68", "4.49", "90.6%", "22.07", "91.8%"],
            ["VB-IMM", "15.66", "15.43", "2.56", "90.2%", "22.00", "91.2%"],
            ["SAFE-IMM", "15.80", "15.46", "4.50", "91.7%", "21.84", "93.2%"],
            ["BA-IMM（本文）", "15.51", "15.20", "3.20", "93.1%", "21.71", "94.3%"],
        ],
        col_widths=[1.46, 1.06, 1.06, 1.04, 1.08, 1.06, 1.06], font_size=9.5, highlight_row=5
    )

    add_card(s13, 8.56, 4.58, 4.22, 2.34,
             title="对照算法局限与 BA-IMM 优势",
             items=[
                 ("ATPM 短航迹过拟合：", "约 40 帧有效更新内在线估计转移矩阵易受粗噪声劣化，精度不及固定矩阵。"),
                 ("VB / SAFE 一致性失真：", "无界膨胀或硬门控虽降部分 RMSE，却劣化 4D NEES，不利下游关联融合。"),
             ],
             fill=C_ICE, title_size=12.6, body_size=10.6, bar_color=C_NAVY, space_after=4)
    add_notes(s13, "【P13 · 约 55 秒】在 7 场景 50 种子对照实验中，BA-IMM 在链路 1 和链路 2 的全帧位置 RMSE 分别降至 15.51 和 21.71 km，均居首位；同时 NIS 均值最贴近三维理论值 3.0，二维 95% 椭圆覆盖率达 93.1% 与 94.3%，有效克服了对照方法在短航迹粗量测下的过拟合与协方差失真问题。\n【防追问备忘】为什么 NIS 理论值是 3.0？因为单帧量测向量为三维（群距离、方位角、多普勒速度），在滤波一致条件下归一化新息平方 NIS 服从自由度为 3 的卡方分布，其理论期望即为 3.0；均值大于 3 说明低估协方差，小于 3 说明过度保守。")

    # -------------------------------------------------------------------------
    # P14: 第 4 章 BA-IMM 消融实验与典型航迹跟踪（左大高图 99% 填充 + 右列消融表/图/解读）
    # -------------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank)
    add_content_chrome(s14, "04  消融与示例", "BA-IMM 消融实验与典型航迹跟踪", 14)

    add_picture_fit(s14, PICS / "fig4_4_tracking_demo.png", 0.55, 1.16, 6.42, 4.82,
                    frame=True, caption="受控多转弯 S2 与真实 ADS-B 航迹 T06677 单源跟踪、模态演化与误差时序")

    add_card(s14, 0.55, 6.08, 6.42, 0.84,
             title="模态演化表现",
             body="直飞段匀速概率稳居 0.90 以上零误切模；转弯段动态模态敏捷接管；面对 40–56 km 观测尖峰保持最平滑误差曲线。",
             fill=C_ICE, title_size=11.6, body_size=10.4, bar_color=C_TEAL)

    add_styled_table(
        s14, 7.16, 1.16, 5.62, 1.88,
        headers=["消融配置", "链1 全帧", "链1 95%", "链2 全帧", "链2 NIS", "链2 95%"],
        rows=[
            ["A0：五模型基准", "16.20", "89.4%", "22.31", "5.34", "90.7%"],
            ["A1：+有界调整", "15.79", "92.2%", "21.99", "3.40", "93.5%"],
            ["A2：+六模型缓冲", "15.67", "92.5%", "21.85", "3.16", "93.8%"],
            ["A3：BA-IMM", "15.51", "93.1%", "21.71", "3.12", "94.3%"],
        ],
        col_widths=[1.52, 0.82, 0.82, 0.82, 0.80, 0.84], font_size=9.3, highlight_row=3
    )

    add_picture_fit(s14, PICS / "fig4_3b_ablation.png", 7.16, 3.16, 5.62, 2.26,
                    frame=True, caption="BA-IMM 各模块逐步消融对双链路精度与一致性的单调改善")

    add_card(s14, 7.16, 5.54, 5.62, 1.38,
             title="消融增量贡献分析",
             items=[
                 ("A1 改善最显著：", "有界协方差调整使链路 2 NIS 从 5.34 降至 3.40，95% 椭圆升 2.8%。"),
                 ("A2+A3 持续递进：", "六模型缓冲与 EMA 再降误差 0.28 km（检验 p < 10⁻⁴）。"),
             ],
             fill=C_ICE, title_size=12.0, body_size=10.5, bar_color=C_ACCENT, space_after=3)
    add_notes(s14, "【P14 · 约 45 秒】右侧表与图剥离了三项改进的独立贡献：A0 到 A3 每一步都带来显著单调改善，其中 A1 有界协方差调整对一致性贡献最大；左侧单次跟踪示例可见，BA-IMM 直飞段稳态不误切模、转弯段敏捷接管，面对 50 km 量级观测尖峰误差最为平稳。")

    # -------------------------------------------------------------------------
    # P15: 第 5 章（拆分第一页）跨照射源航迹关联框架与在线流程（左侧超大清晰流程图 + 右侧三卡片）
    # -------------------------------------------------------------------------
    s15 = prs.slides.add_slide(blank)
    add_content_chrome(s15, "05  关联架构", "跨照射源航迹关联框架与在线流程", 15)

    add_picture_fit(s15, PICS / "fig5_1_jlga_flow.png", 0.55, 1.16, 8.20, 5.76,
                    frame=True, caption="JLGA 跨照射源航迹关联与系统航迹统一管理流程（承接第 4 章 BA-IMM 四维状态与协方差）")

    flow_cards = [
        ("一、单帧四维联合判别",
         "摒弃二维位置与速度割裂的硬门限，直接承接 BA-IMM 输出的四维状态与协方差，通过速度正则化似然比同时分辨空间邻近与异向交叉目标。",
         C_NAVY),
        ("二、跨帧累积与全局优化",
         "通过指数遗忘与下截断抑制伴飞随机误差漂移；在正得分自由候选集合上执行二分图全局一对一指派，消除贪心匹配引发的连环抢占冲突。",
         C_TEAL),
        ("三、统一航迹生命周期管理",
         "以匹配可靠性双门限区分孤立目标与邻近竞争目标；将第二源接入与互补单源系统航迹合并统一至同一确认准则，避免短暂接近误合并。",
         C_ACCENT),
    ]
    for i, (ft, fb, fc) in enumerate(flow_cards):
        fy = 1.16 + i * 1.98
        add_card(s15, 8.95, fy, 3.83, 1.80, title=ft, body=fb,
                 fill=C_ICE, title_size=13.0, body_size=11.0, bar_color=fc)
    add_notes(s15, "【P15 · 约 35 秒】进入第 5 章跨照射源航迹关联。针对天波低精度与仅 142 km 有限共视带，JLGA 直接承接前端 BA-IMM 的四维状态与一致协方差，构成单帧判别、跨帧累积、全局指派与可靠性确认的统一在线流程。")

    # -------------------------------------------------------------------------
    # P16: 第 5 章（拆分第二页）JLGA 核心模型与匹配可靠性判别（顶部因果链横幅 + 2x2 公式卡）
    # -------------------------------------------------------------------------
    s16 = prs.slides.add_slide(blank)
    add_content_chrome(s16, "05  关联机理", "JLGA 核心模型与匹配可靠性判别", 16)

    # 顶部四步因果主线横幅，让评委一眼记住工作逻辑
    chain_steps = [
        ("① 四维似然", "解决单帧判别", C_NAVY),
        ("② 证据累积", "利用时间连续性", C_NAVY_MID),
        ("③ 全局指派", "解决竞争冲突", C_TEAL),
        ("④ 可靠性门限", "控制错误确认", C_ACCENT),
    ]
    sw = 2.82
    sgap = 0.317
    for idx_s, (st_t, st_d, st_c) in enumerate(chain_steps):
        sx = 0.55 + idx_s * (sw + sgap)
        add_rect(s16, sx, 1.14, sw, 0.60, fill=C_ICE_DARK, line=st_c, line_pt=1.0, rounded=True)
        add_rect(s16, sx, 1.14, sw, 0.055, fill=st_c, line=None)
        add_textbox(s16, sx + 0.08, 1.20, sw - 0.16, 0.24, st_t, font_size=11.4, bold=True,
                    color=st_c, align=PP_ALIGN.CENTER, margin=0.0)
        add_textbox(s16, sx + 0.08, 1.44, sw - 0.16, 0.24, st_d, font_size=10.6, bold=True,
                    color=C_INK, align=PP_ALIGN.CENTER, margin=0.0)
        if idx_s < 3:
            add_textbox(s16, sx + sw + 0.02, 1.24, sgap - 0.04, 0.40, "→", font_size=17, bold=True,
                        color=C_NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)

    mods = [
        ("① 速度正则化四维联合似然比",
         "eq5_3_llr",
         "联合位置与速度四维状态差及联合协方差，并对速度块加正则化缓冲；既容忍起始与转弯瞬态速度滞后，又有效区分同位置异向交叉目标。",
         C_NAVY),
        ("② 折扣截断序贯证据累积",
         "eq5_4_sprt",
         "引入指数遗忘因子与下截断门限：使伴飞异源目标的随机误差漂移保持有界，同时避免起始短暂偏差累积过大负分拖慢后续关联。",
         C_NAVY_MID),
        ("③ 正得分候选二分图全局指派",
         "eq5_5_assign",
         "在累积得分为正的自由候选集合上求解总得分最大的一对一全局匹配，同时权衡全部竞争边，避免逐帧贪心引发连环抢占冲突。",
         C_TEAL),
        ("④ 匹配可靠性判别与双门限确认",
         "eq5_6_margin",
         "通过排除当前配对前后的全局总分差评估竞争裕度：孤立目标用基础阈值快速确认，存在邻近竞争时自动切换至严格阈值控制误关联。",
         C_ACCENT),
    ]
    mw2 = 6.00
    mh2 = 2.42
    for i, (h, eq, note, col) in enumerate(mods):
        cx = 0.55 + (i % 2) * (mw2 + 0.23)
        cy = 1.90 + (i // 2) * (mh2 + 0.20)
        add_rect(s16, cx, cy, mw2, mh2, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_rect(s16, cx, cy + 0.10, 0.065, mh2 - 0.20, fill=col, line=None)
        add_textbox(s16, cx + 0.20, cy + 0.09, mw2 - 0.30, 0.32, h, font_size=13.0, bold=True, color=C_NAVY, margin=0.0)
        add_rect(s16, cx + 0.20, cy + 0.46, mw2 - 0.36, 0.82, fill=C_WHITE, line=C_BORDER, line_pt=0.65, rounded=True)
        add_formula_images(s16, eq, cx + 0.26, cy + 0.51, mw2 - 0.48, 0.72, max_scale=1.50)
        add_textbox(s16, cx + 0.20, cy + 1.35, mw2 - 0.32, 0.98, note, font_size=11.0, color=C_INK, line_spacing=1.22, margin=0.0)
    add_notes(s16, "【P16 · 约 35 秒】JLGA 的四个模块可以串成一句因果链：四维似然解决单帧判别，折扣证据累积利用时间连续性，二分图全局指派解决多目标竞争冲突，匹配可靠性双门限则控制邻近竞争下的错误确认。公式细节供评委老师参考。")

    # -------------------------------------------------------------------------
    # P17: 第 5 章 多场景航迹关联性能综合评估（左上满框对比图 99.6% + 左下工程权衡卡 + 右表与结论）
    # -------------------------------------------------------------------------
    s17 = prs.slides.add_slide(blank)
    add_content_chrome(s17, "05  关联评估", "多场景航迹关联性能综合评估", 17)

    add_picture_fit(s17, PICS / "fig5_2_method_compare.png", 0.55, 1.16, 6.82, 4.35,
                    frame=True, caption="四类场景（S1 常规、S2 平行、S3 交汇、S4 高并发）五种关联方法 50 种子对比")

    add_card(s17, 0.55, 5.63, 6.82, 1.29,
             title="延迟与抗误关联工程权衡",
             body="S4 高并发下确认延迟 7.98 帧（较双门限仅多 0.87 帧），以约 1 帧单源维持换取平均误关联由 4.22 对压降至 0.62 对，显著保护后端融合精度。",
             fill=C_ICE, title_size=12.4, body_size=10.8, bar_color=C_TEAL)

    add_styled_table(
        s17, 7.57, 1.16, 5.21, 3.32,
        headers=["场景", "方法", "查准率", "查全率", "误关联", "代价 C"],
        rows=[
            ["S1 常规", "最优基线 DualGate", "99.01%", "95.93%", "0.54", "5.02"],
            ["S1 常规", "JLGA（本文）", "99.86%", "96.53%", "0.08", "2.38"],
            ["S2 平行", "最优基线 DualGate", "99.20%", "97.67%", "0.04", "0.34"],
            ["S2 平行", "JLGA（本文）", "100.00%", "97.67%", "0.00", "0.14"],
            ["S3 交汇", "最优基线 MEWF", "94.86%", "92.00%", "0.38", "2.54"],
            ["S3 交汇", "JLGA（本文）", "100.00%", "98.75%", "0.00", "0.10"],
            ["S4 高并发", "最优基线 Seq", "91.86%", "83.79%", "4.22", "30.34"],
            ["S4 高并发", "JLGA（本文）", "98.73%", "84.98%", "0.62", "11.66"],
        ],
        col_widths=[0.84, 1.54, 0.76, 0.76, 0.65, 0.66], font_size=9.1, highlight_row=7
    )

    add_card(s17, 7.57, 4.60, 5.21, 2.32,
             title="四类场景性能对比结论",
             items=[
                 ("全场景代价最低：", "相对各场景最优对照方法，JLGA 加权关联代价分别降低 52.6%、58.8%、96.1% 与 61.6%。"),
                 ("指定竞争场景零误关联：", "在本文设定的 17.2 km 邻近平行（S2）与 8 目标密集交汇（S3）50 种子实验中均达到 100% 查准率、零误关联。"),
             ],
             fill=C_ICE, title_size=12.8, body_size=10.8, bar_color=C_NAVY, space_after=5)
    add_notes(s17, "【P17 · 约 55 秒】在四类场景 50 种子实验中，JLGA 将加权关联代价较各场景最优传统方法降低 52.6% 至 96.1%。在本文设定的 S2 平行和 S3 交汇 50 个随机种子下均实现零误关联；在最严苛的 S4 高并发实测走廊下，仅增加不足 1 帧确认延迟，就将平均误关联从 4.22 对压降至 0.62 对。")

    # -------------------------------------------------------------------------
    # P18: 第 5 章【视觉高潮 1】真实 ADS-B 盘旋航迹误关联对比与 JLGA 模块消融
    # -------------------------------------------------------------------------
    s18 = prs.slides.add_slide(blank)
    add_content_chrome(s18, "05  高潮案例与消融", "真实高并发航迹关联对比与模块消融", 18)

    # 上方视觉主角区：超大真实 ADS-B 盘旋航迹对比图 + 右侧鲜明后果对照卡
    add_picture_fit(s18, PICS / "fig5_4_tracking_demo.png", 0.55, 1.14, 7.55, 3.72,
                    frame=True, caption="S4 高并发真实 ADS-B 盘旋案例：传统双门限误关联致航迹被拉偏（>90 km）vs JLGA 准确锁定真值")

    add_card(s18, 8.30, 1.14, 4.48, 1.78,
             title="传统双门限：误关联直接拉偏融合航迹",
             body="在邻近高并发盘旋段发生跨目标错误匹配，融合输出被明显拉直，最大定位偏离超过 90 km，直接破坏持续跟踪。",
             fill=C_ICE, title_size=12.6, body_size=11.0, bar_color=C_ACCENT)

    add_card(s18, 8.30, 3.08, 4.48, 1.78,
             title="JLGA：准确完成匹配并紧贴真实轨迹",
             body="叠加匹配可靠性双门限（A3）后，准确锁定目标并紧贴真实 ADS-B 盘旋轨迹；S4 平均误关联由 5.38 对骤降至 0.62 对（降幅 88.5%）。",
             fill=C_ICE_DARK, title_size=12.6, body_size=11.0, bar_color=C_TEAL)

    # 下方紧凑消融证据区：左消融图 + 右完整 4 步消融表
    add_picture_fit(s18, PICS / "fig5_3_decompose.png", 0.55, 4.98, 4.58, 1.96,
                    frame=True, caption="各模块逐步消融对误关联与加权代价的抑制")

    add_styled_table(
        s18, 5.33, 4.98, 7.45, 1.96,
        headers=["消融配置（50 种子）", "S2 误/代价", "S3 误/代价", "S4 误/代价", "S4 查准率"],
        rows=[
            ["A0：双门限基线", "0.04 / 0.34", "0.36 / 2.64", "4.30 / 31.64", "91.57%"],
            ["A1：4D 似然+折扣(贪心)", "0.08 / 0.68", "0.10 / 0.80", "5.52 / 35.44", "89.94%"],
            ["A2：+ 二分图全局指派", "0.12 / 0.92", "0.08 / 0.66", "5.38 / 34.58", "90.20%"],
            ["A3：+ 匹配可靠性判别(JLGA)", "0.00 / 0.14", "0.00 / 0.10", "0.62 / 11.66", "98.73%"],
        ],
        col_widths=[2.58, 1.16, 1.16, 1.38, 1.17], font_size=9.6, highlight_row=3
    )
    add_notes(s18, "【P18 · 约 50 秒】请各位评委重点看左上这幅真实的 ADS-B 盘旋航迹对比图，它直观说明了关联出错的真实后果：在高并发盘旋段，传统双门限法一旦误关联，融合航迹立刻被拉直偏离超过 90 km；而 JLGA 能够准确锁定并紧贴真实轨迹。下方消融实验进一步证实，四维似然先攻克交叉场景，而 A3 匹配可靠性双门限是压低高并发误关联近 90% 的关键一步。")

    # -------------------------------------------------------------------------
    # P19: 第 6 章 相关误差下的分布式融合特性分析（左上满框 100% + 左下双卡 + 右公式与方法论）
    # -------------------------------------------------------------------------
    s19 = prs.slides.add_slide(blank)
    add_content_chrome(s19, "06  融合机理", "相关误差下的分布式融合特性分析", 19)

    add_picture_fit(s19, PICS / "fig6_3_fusion_spatial.png", 0.55, 1.16, 6.05, 3.10,
                    frame=True, caption="近共视真实 ADS-B 多算法融合空间轨迹对比（SCC/FCI 平滑居中，CI 明显跳变）")

    add_card(s19, 0.55, 4.38, 6.05, 2.54,
             title="为什么量测独立仍会导致局部估计误差相关？",
             items=[
                 ("共同过程误差传递：", "两链路原始量测噪声分别建模，但观测同一机动目标、共享运动模型失配，经滤波后仍呈低中度正相关（ρₚ ≈ 0.16–0.26）。"),
                 ("精度与一致性并重：", "以同帧较优单源（链路 1）为基准评估 RMSE/中位数/P90 增益，并用 2D NEES 与 95% 椭圆覆盖率检验协方差可信度。"),
             ],
             fill=C_ICE, title_size=12.8, body_size=10.9, bar_color=C_NAVY_MID, space_after=5)

    add_formula_box(s19, 6.82, 1.16, 5.96, 1.62,
                    "1. 静态逆方差加权融合方差与非负收益边界",
                    ["eq6_10_scc_var", "eq6_11_gain_bound"],
                    "k = 2 时容许相关上限降至 0.31，k = 3 时仅 0.19，超界即引发融合负增益",
                    max_scale=1.60, gap=0.22, bar_color=C_ACCENT)

    add_card(s19, 6.82, 2.94, 5.96, 1.88,
             title="为什么双源融合并不必然优于较优单源？",
             body="当双链路精度不对称（k > 1）且误差正相关（ρ > 0）时，忽略互协方差的逆方差加权会将次优链路的同向误差引入融合估计；只有当误差相关性低于收益边界时才能稳定获得正增益。",
             fill=C_ICE, title_size=13.0, body_size=11.3, bar_color=C_NAVY)

    add_card(s19, 6.82, 4.96, 5.96, 1.96,
             title="共视精度与互补接力严格解耦评价",
             items=[
                 ("近共视对照（6.5 节）：", "共用 45° 宽波束隔离视场切出干扰，纯净评估四种融合准则优劣。"),
                 ("覆盖互补分段（6.6 节）：", "独立核算共视段融合精度收益与全链路航迹长度延长比，避免两类收益混同。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.0, bar_color=C_TEAL, space_after=4)
    add_notes(s19, "【P19 · 约 40 秒】第 6 章回答一个关键机理问题：为什么两条航迹不能简单直接融合？尽管两链路原始量测噪声独立，但共同观测同一机动目标会引入相似的模型失配误差，使滤波后估计误差呈低中度正相关（实测约 0.16 至 0.26）。理论边界表明，精度越不对称，容许的相关上限越窄。据此我们采用近共视与覆盖互补解耦的两步验证方案。")

    # -------------------------------------------------------------------------
    # P20: 第 6 章 典型分布式航迹融合准则对比
    # -------------------------------------------------------------------------
    s20 = prs.slides.add_slide(blank)
    add_content_chrome(s20, "06  融合准则", "典型分布式航迹融合准则对比", 20)

    f_cards = [
        ("SCC · 简单凸组合", "eq6_14_scc", "忽略互协方差 P₁₂；解析闭式、数值最稳", C_NAVY, 1.75, 0.14),
        ("近似 BC · Bar-Shalom–Campo", ["eq6_16_bc_gain", "eq6_17_bc_state"], "经典式显式计入 P₁₂；无反馈多模型近似递推下易失配", C_NAVY_MID, 1.25, 0.22),
        ("CI · 协方差交叉", "eq6_19_ci_cov", "对任意未知相关严格保守一致；需一维寻优", C_TEAL, 1.70, 0.14),
        ("FCI · 快速协方差交叉", "eq6_22_fci_weight", "由协方差迹的倒数解析赋权；低算力且保守稳健", C_ACCENT, 1.52, 0.14),
    ]
    fw2 = 6.00
    for idx, (t, eq, nt, col, ms, gp) in enumerate(f_cards):
        col_i = idx % 2
        row_i = idx // 2
        fx = 0.55 + col_i * (fw2 + 0.23)
        fy = 1.14 + row_i * 1.43
        add_formula_box(s20, fx, fy, fw2, 1.30, t, eq, nt, bar_color=col,
                        max_scale=ms, gap=gp, direction="row")

    add_styled_table(
        s20, 0.55, 4.02, 12.23, 2.88,
        headers=["融合算法", "相关性假设", "计算复杂度", "融合协方差特性", "在本文无反馈天波双照射源架构中的适用性"],
        rows=[
            ["SCC（简单凸组合）", "假设独立 (P₁₂ = 0)", "极低（解析）", "正相关下略偏乐观", "低中度正相关下精度增益与数值稳定性综合最优（主选方案）"],
            ["近似 BC", "显式递推近似 P₁₂", "中（有状态）", "近似失配、个别帧病态", "无反馈 IMM 前端无闭式公共过程噪声映射，差分矩阵偶发失稳"],
            ["CI（最小行列式）", "任意未知相关", "高（1D 寻优）", "严格保守一致", "双链路误差椭圆细长且精度不对称时权重过度偏向强站、增益折半"],
            ["FCI（快速 CI）", "任意未知相关", "低（迹倒数）", "偏保守一致（防低估）", "兼顾高精度增益与有效防协方差低估，最适合作为保守稳健备选"],
        ],
        col_widths=[1.85, 1.65, 1.35, 1.95, 5.43], font_size=10.0, highlight_row=0, left_align_cols=(0, 4)
    )
    add_notes(s20, "【P20 · 约 35 秒】我们横向对比了四类无反馈分布式融合准则：SCC 忽略互协方差、解析最稳；近似 BC 试图递推互协方差但在多模型前端下易失配；CI 与 FCI 对未知相关保持保守一致，其中 FCI 解析配权、算力极低。下面直接看实测场景的定量对比。")

    # -------------------------------------------------------------------------
    # P21: 第 6 章 近共视场景分布式融合性能评估（左上满框 100% 极简三联图 + 右上结论 + 下方完整表与分析）
    # -------------------------------------------------------------------------
    s21 = prs.slides.add_slide(blank)
    add_content_chrome(s21, "06  融合评估", "近共视场景分布式融合性能评估", 21)

    add_picture_fit(s21, PICS / "fig6_2_fusion_compare.png", 0.55, 1.16, 7.82, 2.94,
                    frame=True, caption="近共视场景 50 种子四种分布式融合算法定位误差、融合增益与 95% 椭圆覆盖率对比")

    add_card(s21, 8.56, 1.16, 4.22, 2.94,
             title="本文实验条件下的工程选型结论",
             items=[
                 ("精度主选 SCC：", "在本文低中度相关（ρₚ ≈ 0.26）无反馈条件下，RMSE 降至 13.21 km（+12.98%，p < 2.5×10⁻⁸），RMSE 与中位数零负增益。"),
                 ("稳健备选 FCI：", "保留 +11.56% 精度增益的同时，95% 椭圆覆盖率达 96.7%，有效避免协方差低估。"),
             ],
             fill=C_ICE, title_size=12.6, body_size=10.8, bar_color=C_ACCENT, space_after=6)

    add_styled_table(
        s21, 0.55, 4.24, 7.82, 2.68,
        headers=["融合算法", "RMSE / km", "中位数 / P90", "RMSE 增益", "2D NEES", "95% 椭圆", "负增益(R/M/P)"],
        rows=[
            ["SCC（综合最优）", "13.21", "8.12 / 21.54", "+12.98%", "2.72", "88.7%", "0 / 0 / 1"],
            ["近似 BC", "13.41", "8.21 / 21.71", "+11.61%", "失稳", "83.8%", "2 / 2 / 1"],
            ["CI（最小行列式）", "14.36", "9.06 / 23.27", "+5.46%", "2.10", "93.6%", "4 / 7 / 5"],
            ["FCI（稳健备选）", "13.43", "8.35 / 21.85", "+11.56%", "1.63", "96.7%", "1 / 0 / 1"],
        ],
        col_widths=[1.52, 0.94, 1.28, 1.00, 0.88, 0.94, 1.26], font_size=10.0, highlight_row=0
    )

    add_card(s21, 8.56, 4.24, 4.22, 2.68,
             title="一致性与适用条件界定",
             items=[
                 ("近似 BC 偶发失稳：", "经验近似互协方差导致个别帧差分矩阵病态，95% 覆盖率跌至 83.8%。"),
                 ("CI 增益损失过半：", "不对称扁椭圆下最小行列式准则过度偏向链路 1，增益仅 +5.46%。"),
                 ("结论适用边界：", "上述选型针对低中度相关无反馈工况；若强相关工况则应优先保守融合。"),
             ],
             fill=C_ICE, title_size=12.6, body_size=10.6, bar_color=C_NAVY, space_after=4)
    add_notes(s21, "【P21 · 约 55 秒】在近共视 50 种子实测实验中（实测相关系数约 0.26），结果非常清晰：在本文设定的低中度相关无反馈条件下，SCC 精度最优，RMSE 从链路 1 的 15.21 km 降至 13.21 km（提升 12.98%）；FCI 保留了 +11.56% 增益并达到 96.7% 覆盖率，保守一致性最好；近似 BC 偶发失稳，CI 增益折半。需要说明，这是面向本文低中度相关工况的工程选型，若进入强相关工况则应优先 FCI/CI 等保守准则。")

    # -------------------------------------------------------------------------
    # P22: 第 6 章 覆盖互补场景航迹接力与延长能力
    # -------------------------------------------------------------------------
    s22 = prs.slides.add_slide(blank)
    add_content_chrome(s22, "06  航迹接力", "覆盖互补场景航迹接力与延长能力", 22)

    add_picture_fit(s22, PICS / "fig6_5_system_summary.png", 0.55, 1.16, 6.18, 2.86,
                    frame=True, caption="63 段 ADS-B 全链路分段定位精度与持续跟踪统计（50 种子均值 ± 标准差）")
    add_picture_fit(s22, PICS / "fig6_7_adsb_relay2.png", 6.95, 1.16, 5.83, 2.86,
                    frame=True, caption="真实 ADS-B 大跨度转弯穿越航迹在线接力（链路 2 单源 → 共视融合 → 链路 1 延续）")

    add_styled_table(
        s22, 0.55, 4.16, 7.65, 2.76,
        headers=["穿越场景（50 种子）", "链1/链2/共视几何帧", "并集/较长单源", "实际航迹长度比", "几何覆盖实现率"],
        rows=[
            ["垂直穿越", "53 / 55 / 20", "1.600", "1.452 ± 0.093", "94.8% ± 7.2%"],
            ["45° 斜穿", "35 / 63 / 26", "1.143", "1.054 ± 0.066", "93.7% ± 2.4%"],
            ["近距穿越", "49 / 50 / 19", "1.600", "1.438 ± 0.089", "94.3% ± 7.2%"],
            ["远距穿越", "57 / 59 / 22", "1.593", "1.480 ± 0.056", "95.7% ± 1.7%"],
        ],
        col_widths=[1.55, 1.72, 1.30, 1.56, 1.52], font_size=10.0, highlight_row=3
    )

    add_card(s22, 8.42, 4.16, 4.36, 2.76,
             title="穿越航迹接力规律总结",
             items=[
                 ("逼近几何上限：", "四种穿越场景平均几何覆盖实现率均达 93.7%–95.7%，建轨与确认损耗低。"),
                 ("显著延长航迹：", "垂直、近距与远距穿越的实际航迹长度比达 1.438–1.480（延长 44%–48%）。"),
                 ("几何依赖清晰：", "45° 斜穿因单链路覆盖大部航程，长度比约 1.054，印证延长幅度取决于视场互补程度。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=10.8, bar_color=C_TEAL, space_after=5)
    add_notes(s22, "【P22 · 约 45 秒】在覆盖互补典型穿越验证中，四种穿越航路的几何覆盖实现率达 93.7% 至 95.7%，垂直、近距与远距穿越的实际航迹延长 44% 至 48%；右上真实 ADS-B 大跨度穿越案例直观展示了单源建轨、共视融合与跨区平滑接力的全过程。")

    # -------------------------------------------------------------------------
    # P23: 第 6 章【视觉高潮 2】实测 ADS-B 驱动的全链路闭环验证（聚焦 12.96 km 与 1.269 两大核心系统数字）
    # -------------------------------------------------------------------------
    s23 = prs.slides.add_slide(blank)
    add_content_chrome(s23, "06  全链路闭环", "实测 ADS-B 全链路系统闭环验证", 23)

    # 左侧大主图：五阶段全链路递进收敛（98.8% 填满）
    add_picture_fit(s23, PICS / "fig6_6_adsb_relay.png", 0.55, 1.14, 7.75, 3.92,
                    frame=True, caption="真实 ADS-B 转弯航迹全链路五阶段递进收敛（未配准 → 配准 → 单源滤波 → 双源融合）")

    # 左下：精炼全链路分段指标表
    add_styled_table(
        s23, 0.55, 5.18, 7.75, 1.76,
        headers=["全链路评价维度（63 段 × 50 种子）", "核心指标结果", "分段对照与复验"],
        rows=[
            ["共视双源融合段（SCC）", "12.96 ± 0.83 km", "中位数 8.36 / P90 20.84 km；较链路 1 降 15.0%"],
            ["共视段协方差一致性", "2D NEES 2.23", "95% 椭圆覆盖率 92.9%（单源维持段 18.90 km）"],
            ["覆盖互补持续跟踪", "长度比 1.269 ± 0.016", "正确双源占比 21.3%；几何覆盖实现率 93.0%"],
            ["全链路融合算法复验", "SCC 12.96 / FCI 13.03", "CI 14.35 km（+5.9%），与 6.5 节选型规律一致"],
        ],
        col_widths=[2.45, 1.85, 3.45], font_size=9.4, highlight_row=0, left_align_cols=(0, 2)
    )

    # 右侧：两大核心系统级结果视觉焦点卡（Visual Climax Hero Cards）
    hero_metrics = [
        ("双源共视 · 改善定位精度", "12.96 km", "共视段定位 RMSE（较链路 1 提升 15.0%）",
         "链路 1: 15.28 km · 链路 2: 22.16 km · 95% 椭圆 92.9%", C_ACCENT, 1.14),
        ("覆盖互补 · 延长持续跟踪", "1.269", "实际航迹长度比（平均延长 26.9%）",
         "63 段实测 ADS-B 均值 · 几何覆盖实现率 93.0%", C_NAVY, 3.40),
    ]
    for badge, big_val, headline, sub_line, accent_c, hy in hero_metrics:
        add_rect(s23, 8.52, hy, 4.26, 2.12, fill=C_ICE, line=accent_c, line_pt=1.1, rounded=True)
        add_rect(s23, 8.52, hy, 4.26, 0.065, fill=accent_c, line=None)
        add_rect(s23, 8.72, hy + 0.16, 2.38, 0.28, fill=accent_c, line=None, rounded=True)
        add_textbox(s23, 8.72, hy + 0.16, 2.38, 0.28, badge, font_size=10.2, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_textbox(s23, 8.66, hy + 0.48, 3.98, 0.78, big_val, font_size=36, bold=True, color=accent_c,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s23, 8.66, hy + 1.30, 3.98, 0.34, headline, font_size=12.2, bold=True, color=C_INK,
                    align=PP_ALIGN.CENTER, margin=0.0)
        add_textbox(s23, 8.66, hy + 1.66, 3.98, 0.32, sub_line, font_size=9.8, color=C_MUTED,
                    align=PP_ALIGN.CENTER, margin=0.0)

    add_card(s23, 8.52, 5.66, 4.26, 1.28,
             title="系统级闭环达成",
             body="配准、滤波、关联、融合完整串联，同步实现“共视提精度”与“互补延长度”双重收益。",
             fill=C_ICE_DARK, title_size=12.4, body_size=10.8, bar_color=C_TEAL)
    add_notes(s23, "【P23 · 约 55 秒】这是整篇论文最核心的全链路系统级闭环结果。左图展示了真实转弯航迹从原始未配准量测到配准、滤波再到双源融合的逐级收敛过程。右侧凝聚了整篇论文最具辨识度的两个系统级数字：在双源共视阶段，融合定位 RMSE 压降至 12.96 km，较较优的链路 1 提升 15.0%；在覆盖互补全链路中，实际航迹长度比达到 1.269，平均延长持续跟踪 26.9%，几何覆盖实现率达 93.0%。")

    # -------------------------------------------------------------------------
    # P24: 第 7 章 三层次成果总结、创新成果与未来展望
    # -------------------------------------------------------------------------
    s24 = prs.slides.add_slide(blank)
    add_content_chrome(s24, "07  总结与展望", "核心贡献总结、成果与研究展望", 24)

    tiers = [
        ("理论层面", "联合配准建模与融合边界机理",
         "建立双发单收天波等效虚高与设备偏置联合配准模型，由 Fisher 信息矩阵明晰参数可辨识条件；推导相关误差下分布式融合非负收益边界，澄清量测独立与估计误差相关的内在联系。",
         C_NAVY),
        ("算法层面", "BA-IMM 单源滤波与 JLGA 跨源关联",
         "形成融合民航先验、CTMC 转移、动态期望模态与有界协方差调整的 BA-IMM 滤波方法；构建四维似然、证据累积、全局指派与可靠性双门限的 JLGA 关联算法。",
         C_TEAL),
        ("系统层面", "双照射源全链路闭环与实测驱动验证",
         "打通配准、滤波、关联、融合及覆盖互补接力的端到端处理链，在 63 段实测 ADS-B 驱动场景中验证共视提精（12.96 km，+15.0%）与互补延长（长度比 1.269，+26.9%）双重收益。",
         C_ACCENT),
    ]
    for i, (tag, head, desc, col) in enumerate(tiers):
        ty = 1.16 + i * 1.98
        add_rect(s24, 0.55, ty, 6.55, 1.80, fill=C_ICE, line=C_BORDER, line_pt=0.85, rounded=True)
        add_rect(s24, 0.55, ty + 0.14, 0.075, 1.52, fill=col, line=None)
        add_rect(s24, 0.78, ty + 0.16, 1.16, 0.34, fill=col, line=None, rounded=True)
        add_textbox(s24, 0.78, ty + 0.16, 1.16, 0.34, tag, font_size=11.6, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_textbox(s24, 2.06, ty + 0.16, 4.90, 0.34, head, font_size=13.8, bold=True, color=C_NAVY,
                    valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_textbox(s24, 0.78, ty + 0.58, 6.16, 1.12, desc, font_size=11.4, color=C_INK,
                    line_spacing=1.24, margin=0.0)

    add_card(s24, 7.35, 1.16, 5.43, 2.66,
             title="攻读学士学位期间取得的创新性成果",
             items=[
                 ("国家发明专利申请已受理 1 项：", "耿钧，任东，孟美汐，周仕扬. 一种考虑双基地观测集合异构的异步航迹配准方法及系统，中国，申请号 202611690369.9，2026-10-29。"),
                 ("全链路可复现仿真工程：", "建成覆盖配准、滤波、关联、融合的完整 MATLAB 仿真验证与数据溯源体系。"),
             ],
             fill=C_ICE_DARK, title_size=13.6, body_size=11.4, bar_color=C_ACCENT, space_after=8)

    add_card(s24, 7.35, 4.00, 5.43, 2.92,
             title="研究局限与后续展望",
             items=[
                 ("时空变电离层建模：", "结合电离层动态先验模型与实测探测数据，突破窗口内恒定单虚高假设。"),
                 ("复杂杂波下联合点迹关联：", "将理想链路内点迹关联扩展至真实杂波与多径干扰环境下的联合数据关联。"),
                 ("多源扩展与外场实测验证：", "进一步拓展至三源及以上分布式融合，并结合短波外场实测回波开展全链路验证。"),
             ],
             fill=C_ICE, title_size=13.6, body_size=11.4, bar_color=C_NAVY_MID, space_after=6)
    add_notes(s24, "【P24 · 约 45 秒】最后将全文工作凝练为三个层面：理论上建立了联合配准模型、可辨识条件与相关误差融合边界；算法上形成了 BA-IMM 单源滤波与 JLGA 跨源关联方法；系统上完成了双照射源全链路闭环验证。本科期间围绕本课题已受理国家发明专利申请 1 项，建成完整可复现仿真工程。后续将向时空变电离层建模、杂波多径关联及外场实测验证拓展。")

    # -------------------------------------------------------------------------
    # P25: 致谢与答辩结束页（极简纯白学术尾页，无边框、无侧栏，与封面 P01 严格首尾呼应）
    # -------------------------------------------------------------------------
    s25 = prs.slides.add_slide(blank)
    set_slide_bg(s25, C_WHITE)

    with Image.open(LOGO_COMPACT) as im:
        ww, wh = im.size
    fl2_h = 0.68
    fl2_w = fl2_h * (ww / wh)
    s25.shapes.add_picture(str(LOGO_COMPACT), Inches((13.333 - fl2_w) / 2), Inches(1.10),
                           width=Inches(fl2_w), height=Inches(fl2_h))

    add_textbox(s25, 1.0, 2.62, 11.333, 0.96, "敬请各位专家批评指正",
                font_size=40, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(s25, 1.2, 3.66, 10.933, 0.44, "Thank You for Your Attention",
                font_size=14.5, color=C_MUTED, font_name=FONT_EN, align=PP_ALIGN.CENTER, margin=0.0)

    add_rect(s25, 5.45, 4.40, 2.433, 0.032, fill=C_NAVY, line=None)

    add_textbox(s25, 1.2, 4.78, 10.933, 0.42,
                "答辩人：任东（2023112696）      指导教师：耿钧 副教授",
                font_size=14.2, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, margin=0.0)
    add_textbox(s25, 1.2, 5.28, 10.933, 0.38,
                "哈尔滨工业大学 · 未来技术学院 · 电子与信息工程",
                font_size=12.8, color=C_MUTED, align=PP_ALIGN.CENTER, margin=0.0)
    add_notes(s25, "【P25 · 约 10 秒】我的汇报到此结束，衷心感谢各位评委老师的聆听，敬请各位专家批评指正！")

    prs.save(str(OUT_PPTX))
    print(f"[DONE] 已生成 25 页详尽版答辩 PPT: {OUT_PPTX}（共 {len(prs.slides)} 页，含全套演讲者备注）")


if __name__ == "__main__":
    build_deck()
