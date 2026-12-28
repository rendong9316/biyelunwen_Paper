# -*- coding: utf-8 -*-
"""
哈尔滨工业大学本科毕业论文答辩 PPT 生成脚本（25 页详尽版，适配 17 分钟汇报 / 20 分钟上限）
论文题目：短波外辐射源双照射源航迹关联融合方法研究
作者：任东（2023112696）  指导教师：耿钧
视觉风格：纯白明亮底色 + 哈工大深蓝 (#0B2D5C) 主视觉，正文全员字号 >= 16 pt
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
FORMULA_DIR = ASSETS / "formulas"
FORMULA_ASSET_DPI = 600.0

# =============================================================================
# 色彩体系（白色明亮基调 + 哈工大深蓝高阶视觉）
# =============================================================================
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_NAVY = RGBColor(0x0B, 0x2D, 0x5C)        # 主深蓝
C_NAVY_MID = RGBColor(0x1B, 0x4F, 0x8C)    # 次深蓝
C_ICE = RGBColor(0xF3, 0xF7, 0xFC)         # 极浅冰蓝卡片底
C_ICE_DARK = RGBColor(0xE6, 0xEF, 0xFA)    # 浅蓝强调底
C_BORDER = RGBColor(0xD2, 0xDE, 0xEE)      # 细腻蓝灰边框
C_INK = RGBColor(0x1E, 0x29, 0x3B)         # 正文深炭灰
C_MUTED = RGBColor(0x52, 0x62, 0x7A)       # 辅助说明灰蓝
C_ACCENT = RGBColor(0xB8, 0x32, 0x2A)      # 节制砖红（核心指标/重点强调）
C_TEAL = RGBColor(0x0F, 0x6E, 0x6E)        # 节制深青（一致性/覆盖强调）

FONT_CN = "Microsoft YaHei"
FONT_EN = "Segoe UI"
TOTAL_SLIDES = 25


# =============================================================================
# 底层绘图辅助函数（所有正文默认 >= 16 pt）
# =============================================================================
def set_slide_bg(slide, color=C_WHITE):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_notes(slide, text: str):
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text.strip()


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
        sh.adjustments[0] = 0.04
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


def add_textbox(slide, x, y, w, h, text, font_size=16.0, bold=False, color=C_INK,
                align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, font_name=FONT_CN,
                line_spacing=1.14, margin=0.03):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin * 0.4)
    tf.margin_bottom = Inches(margin * 0.4)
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


def add_bullets(slide, x, y, w, h, items, font_size=16.0, color=C_INK,
                lead_color=C_NAVY, space_after=4, line_spacing=1.13):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    for idx, it in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        r0 = p.add_run()
        r0.text = "▪ "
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
                    frame=True, caption=None, caption_size=16.0):
    """按原始宽高比居中自适应插入图片，图注字号严格 >= 16 pt。"""
    cap_h = 0.34 if caption else 0.0
    box_h = max_h - cap_h
    pad = 0.06 if frame else 0.0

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
        add_textbox(slide, x, y + box_h + 0.01, max_w, cap_h, caption,
                    font_size=caption_size, color=C_MUTED, align=PP_ALIGN.CENTER, margin=0.0)


def add_card(slide, x, y, w, h, title=None, body=None, items=None,
             fill=C_ICE, accent_bar=True, title_size=17.0, body_size=16.0,
             bar_color=C_NAVY, space_after=4, line_spacing=1.13):
    add_rect(slide, x, y, w, h, fill=fill, line=C_BORDER, line_pt=0.75, rounded=True)
    left_pad = 0.12
    if accent_bar:
        add_rect(slide, x, y + 0.09, 0.06, h - 0.18, fill=bar_color, line=None, rounded=False)
        left_pad = 0.16
    cur_y = y + 0.06
    if title:
        add_textbox(slide, x + left_pad, cur_y, w - left_pad - 0.08, 0.36, title,
                    font_size=title_size, bold=True, color=C_NAVY, margin=0.01)
        cur_y += 0.36
    if body:
        add_textbox(slide, x + left_pad, cur_y, w - left_pad - 0.08, h - (cur_y - y) - 0.05, body,
                    font_size=body_size, color=C_INK, line_spacing=line_spacing, margin=0.01)
    if items:
        add_bullets(slide, x + left_pad, cur_y, w - left_pad - 0.08, h - (cur_y - y) - 0.05,
                    items, font_size=body_size, space_after=space_after, line_spacing=line_spacing)


def add_formula_images(slide, keys, x, y, w, h, max_scale=1.5, gap=0.12, direction="row"):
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
                    max_scale=1.5, gap=0.12, direction="row", label_size=16.0):
    add_rect(slide, x, y, w, h, fill=C_WHITE, line=C_BORDER, line_pt=0.85, rounded=True)
    add_rect(slide, x, y + 0.08, 0.055, h - 0.16, fill=bar_color, line=None)
    add_textbox(slide, x + 0.14, y + 0.04, w - 0.20, 0.34, label,
                font_size=label_size, bold=True, color=C_NAVY_MID, margin=0.0)
    fy = y + 0.38
    fh = h - 0.38 - (0.34 if note else 0.06)
    add_formula_images(slide, formulas, x + 0.14, fy, w - 0.22, fh,
                       max_scale=max_scale, gap=gap, direction=direction)
    if note:
        add_textbox(slide, x + 0.14, y + h - 0.34, w - 0.20, 0.32, note,
                    font_size=16.0, color=C_MUTED, margin=0.0)


def add_kpi_card(slide, x, y, w, h, value, label, sub="", value_color=C_NAVY, fill=C_ICE, val_size=24):
    add_rect(slide, x, y, w, h, fill=fill, line=C_BORDER, line_pt=0.75, rounded=True)
    add_rect(slide, x + 0.14, y, w - 0.28, 0.045, fill=value_color, line=None)
    if sub:
        add_textbox(slide, x + 0.06, y + 0.08, w - 0.12, 0.44, value,
                    font_size=val_size, bold=True, color=value_color, align=PP_ALIGN.CENTER,
                    font_name=FONT_EN, margin=0.0)
        add_textbox(slide, x + 0.06, y + 0.54, w - 0.12, 0.34, label,
                    font_size=16.0, bold=True, color=C_INK, align=PP_ALIGN.CENTER, margin=0.0)
        add_textbox(slide, x + 0.06, y + 0.88, w - 0.12, 0.32, sub,
                    font_size=16.0, color=C_MUTED, align=PP_ALIGN.CENTER, margin=0.0)
    else:
        add_textbox(slide, x + 0.06, y + 0.12, w - 0.12, 0.50, value,
                    font_size=val_size, bold=True, color=value_color, align=PP_ALIGN.CENTER,
                    valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(slide, x + 0.06, y + 0.64, w - 0.12, h - 0.70, label,
                    font_size=16.0, bold=True, color=C_INK, align=PP_ALIGN.CENTER,
                    valign=MSO_ANCHOR.MIDDLE, margin=0.0)


def add_styled_table(slide, x, y, w, h, headers, rows, col_widths=None,
                     font_size=16.0, highlight_row=None, left_align_cols=(0,)):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    if col_widths:
        for ci, cw in enumerate(col_widths):
            tbl.columns[ci].width = Inches(cw)

    for ci, htxt in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_top = Inches(0.02)
        cell.margin_bottom = Inches(0.02)
        cell.margin_left = Inches(0.03)
        cell.margin_right = Inches(0.03)
        set_cell_border(cell, "0B2D5C", "12700", ("bottom",))
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = htxt
        r.font.name = FONT_CN
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = C_WHITE

    for ri, rdata in enumerate(rows, start=1):
        is_hl = (highlight_row is not None and ri - 1 == highlight_row)
        bg = C_ICE_DARK if is_hl else (C_WHITE if ri % 2 == 1 else C_ICE)
        for ci, val in enumerate(rdata):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_top = Inches(0.018)
            cell.margin_bottom = Inches(0.018)
            cell.margin_left = Inches(0.03)
            cell.margin_right = Inches(0.03)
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

    pill_w = max(1.85, len(sec_tag) * 0.16 + 0.34)
    add_rect(slide, 0.55, 0.16, pill_w, 0.30, fill=C_ICE_DARK, line=None, rounded=True)
    add_textbox(slide, 0.55, 0.16, pill_w, 0.30, sec_tag,
                font_size=12.0, bold=True, color=C_NAVY_MID,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    add_textbox(slide, 0.55, 0.49, 9.6, 0.48, title,
                font_size=24.0, bold=True, color=C_NAVY, align=PP_ALIGN.LEFT, margin=0.0)

    with Image.open(LOGO_COMPACT) as im:
        lw, lh = im.size
    target_h = 0.44
    target_w = target_h * (lw / lh)
    slide.shapes.add_picture(str(LOGO_COMPACT), Inches(12.82 - target_w), Inches(0.24),
                             width=Inches(target_w), height=Inches(target_h))

    add_textbox(slide, 11.4, 7.12, 1.38, 0.28, f"{page_num:02d} / {TOTAL_SLIDES:02d}",
                font_size=11.0, color=C_MUTED, align=PP_ALIGN.RIGHT,
                font_name=FONT_EN, margin=0.0)


# =============================================================================
# 25 页答辩 PPT 构建（正文全员 >= 16 pt，兼容用户 P02 手动调整）
# =============================================================================
def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # -------------------------------------------------------------------------
    # P01: 封面页（极简纯白无边框无侧栏，全员 >= 16 pt）
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, C_WHITE)

    with Image.open(LOGO_COMPACT) as im:
        fw, fh = im.size
    fl_h = 0.68
    fl_w = fl_h * (fw / fh)
    s1.shapes.add_picture(str(LOGO_COMPACT), Inches((13.333 - fl_w) / 2), Inches(0.62),
                          width=Inches(fl_w), height=Inches(fl_h))

    add_textbox(s1, 1.2, 1.48, 10.933, 0.42, "本科毕业论文答辩汇报",
                font_size=18.0, bold=True, color=C_NAVY_MID, align=PP_ALIGN.CENTER, margin=0.0)

    add_textbox(s1, 1.0, 2.08, 11.333, 1.56,
                "短波外辐射源双照射源\n航迹关联融合方法研究",
                font_size=38, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, line_spacing=1.22, margin=0.0)
    add_textbox(s1, 0.8, 3.74, 11.733, 0.72,
                "Research on Track Association and Fusion Method for Short-Wave\nExternal Radiation Sources with Dual Illuminators",
                font_size=16.0, color=C_MUTED, font_name=FONT_EN, align=PP_ALIGN.CENTER, line_spacing=1.20, margin=0.0)

    add_rect(s1, 5.45, 4.64, 2.433, 0.032, fill=C_NAVY, line=None)

    meta_cols = [
        (2.10, 4.70, [("答 辩 人：", "任东（2023112696）"), ("专　　业：", "电子与信息工程"), ("学　　院：", "未来技术学院")]),
        (7.15, 4.50, [("指导教师：", "耿钧 副教授"), ("答辩日期：", "2026年12月"), ("学　　校：", "哈尔滨工业大学")]),
    ]
    for col_x, col_w, rows_m in meta_cols:
        for idx, (k, v) in enumerate(rows_m):
            yy = 5.00 + idx * 0.52
            tb = s1.shapes.add_textbox(Inches(col_x), Inches(yy), Inches(col_w), Inches(0.42))
            tb.text_frame.word_wrap = False
            tb.text_frame.margin_left = tb.text_frame.margin_right = 0
            tb.text_frame.margin_top = tb.text_frame.margin_bottom = 0
            p = tb.text_frame.paragraphs[0]
            r1 = p.add_run(); r1.text = k; r1.font.name = FONT_CN; r1.font.size = Pt(16.0); r1.font.bold = True; r1.font.color.rgb = C_NAVY
            r2 = p.add_run(); r2.text = v; r2.font.name = FONT_CN; r2.font.size = Pt(16.0); r2.font.color.rgb = C_INK
    add_notes(s1, "【P01 · 约 15 秒】各位评委老师好！我是未来技术学院电子与信息工程专业的任东，指导教师是耿钧副教授。今天我汇报的题目是《短波外辐射源双照射源航迹关联融合方法研究》。")

    # -------------------------------------------------------------------------
    # P02: 目录与技术路线（保留用户手动调整：标题“目录与技术路线”、右侧无图注放大技术路线图）
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_content_chrome(s2, "CONTENTS", "目录与技术路线", 2)

    chapters = [
        ("01", "研究背景与天波建模", "双发单收模型与 ADS-B 场景"),
        ("02", "双照射源时空配准", "联合标定与 Fisher 可辨识分析"),
        ("03", "单源机动目标滤波", "BA-IMM 滤波设计与消融验证"),
        ("04", "跨照射源航迹关联", "JLGA 似然关联与可靠性判别"),
        ("05", "分布式融合与航迹接力", "相关误差融合与全链路闭环"),
    ]
    ch_h = 1.02
    ch_gap = 0.16
    for i, (num, head, sub) in enumerate(chapters):
        cy = 1.16 + i * (ch_h + ch_gap)
        add_rect(s2, 0.55, cy, 4.86, ch_h, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_rect(s2, 0.55, cy + 0.12, 0.06, ch_h - 0.24, fill=C_NAVY, line=None)
        add_rect(s2, 0.72, cy + 0.27, 0.52, 0.46, fill=C_NAVY, line=None, rounded=True)
        add_textbox(s2, 0.72, cy + 0.27, 0.52, 0.46, num, font_size=16.0, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s2, 1.34, cy + 0.10, 3.98, 0.38, head, font_size=17.5, bold=True, color=C_NAVY, margin=0.0)
        add_textbox(s2, 1.34, cy + 0.52, 3.98, 0.38, sub, font_size=16.0, color=C_MUTED, margin=0.0)

    # 精确兼容用户手动调整的右侧路线图位置与尺寸（无图注）
    add_picture_fit(s2, PICS / "fig1_2_tech_route.png", 5.62, 0.79, 7.16, 6.11, frame=True, caption=None)
    add_notes(s2, "【P02 · 约 30 秒】汇报分五部分，对应论文第 2 至第 6 章的端到端处理链：先建双发单收模型与场景，再依次解决时空配准、单源滤波、跨源关联与分布式融合接力，最后总结成果与展望。")

    # -------------------------------------------------------------------------
    # P03: 第 1 章 物理场景与核心科学问题
    # -------------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_content_chrome(s3, "01  研究背景", "物理场景与核心科学问题", 3)

    add_picture_fit(s3, PICS / "fig1_1_principle.png", 0.55, 1.12, 6.00, 3.68,
                    frame=True, caption="双照射源“双发单收”天波探测原理")

    add_card(s3, 0.55, 4.92, 6.00, 2.02,
             title="体制优势与本文场景挑战",
             items=[
                 ("体制优势：", "利用非合作短波反射实现隐蔽、低成本超视距探测。"),
                 ("场景挑战：", "面临虚高耦合、40% 漏检、142 km 窄共视与误差相关。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, space_after=4)

    # 右上：贯穿全场的物理场景与总问题
    add_rect(s3, 6.75, 1.12, 6.03, 1.98, fill=C_ICE_DARK, line=C_NAVY, line_pt=1.0, rounded=True)
    add_rect(s3, 6.75, 1.24, 0.08, 1.74, fill=C_NAVY, line=None)
    add_textbox(s3, 6.96, 1.20, 5.68, 0.36, "贯穿全篇的核心问题",
                font_size=17.0, bold=True, color=C_NAVY, margin=0.0)
    add_textbox(s3, 6.96, 1.60, 5.68, 1.38,
                "双源照射同一飞机，受电离层波动与稀疏观测影响，两条局部航迹错位、偏粗且时断时续——如何融合为一条连续可靠的全局航迹？",
                font_size=16.0, bold=True, color=C_INK, line_spacing=1.18, margin=0.0)

    challenges = [
        ("1", "系统错位（配准）", "虚高与时基偏置非线性耦合，常值配准失效。"),
        ("2", "局部失配（滤波）", "粗量测加 40% 漏检致 IMM 滞后且低估协方差。"),
        ("3", "跨源歧义（关联）", "142 km 窄共视下平行与交汇易发误匹配。"),
        ("4", "融合失稳（融合）", "误差正相关且不对称，直接融合易现负增益。"),
    ]
    for i, (num, h, b) in enumerate(challenges):
        cy = 3.22 + i * 0.94
        add_rect(s3, 6.75, cy, 6.03, 0.84, fill=C_ICE, line=C_BORDER, line_pt=0.75, rounded=True)
        ov = s3.shapes.add_shape(MSO_SHAPE.OVAL, Inches(6.90), Inches(cy + 0.19), Inches(0.46), Inches(0.46))
        ov.fill.solid(); ov.fill.fore_color.rgb = C_NAVY; ov.line.fill.background()
        add_textbox(s3, 6.90, cy + 0.19, 0.46, 0.46, num, font_size=16.0, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s3, 7.46, cy + 0.05, 5.20, 0.34, h, font_size=16.5, bold=True, color=C_NAVY, margin=0.0)
        add_textbox(s3, 7.46, cy + 0.41, 5.20, 0.36, b, font_size=16.0, color=C_INK, margin=0.0)
    add_notes(s3, "【P03 · 约 55 秒】先看贯穿全文的物理场景：两台远距离短波发射源经电离层反射照射同一架飞机，由同一接收站多波束接收，分别得到两条误差较大的局部航迹。受电离层传播波动和稀疏观测影响，两条航迹会系统性错位、局部中断，且不能直接融合。因此本文围绕一个核心问题展开：如何让两条不够准确、不同步、时断时续的局部航迹，形成一条连续、可靠的全局航迹？这个问题具体拆解为配准、滤波、关联、融合四个环环相扣的挑战。")

    # -------------------------------------------------------------------------
    # P04: 第 2 章 天波双基地量测模型与参数设定
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_content_chrome(s4, "02  量测建模", "天波双基地量测模型与参数设定", 4)

    add_picture_fit(s4, PICS / "fig2_2_group_range.png", 0.55, 1.12, 5.55, 3.60,
                    frame=True, caption="单跳天波反射与双基地群距离几何")

    add_card(s4, 0.55, 4.84, 5.55, 2.10,
             title="双波束观测与分别建模前提",
             items=[
                 ("信号分离：", "两源异频发射，接收站多波束并行接收。"),
                 ("分别建模：", "通道与反射点各异，原始量测噪声与偏置分别建模。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, space_after=4)

    add_formula_box(s4, 6.30, 1.12, 6.48, 1.06,
                    "1. 含虚高与同步偏置的群距离方程",
                    "eq3_3_range_obs", max_scale=1.42)

    add_formula_box(s4, 6.30, 2.28, 6.48, 1.56,
                    "2. 双基地多普勒速度量测方程",
                    "eq2_5_doppler", max_scale=1.08, bar_color=C_NAVY_MID)

    add_styled_table(
        s4, 6.30, 3.96, 6.48, 2.98,
        headers=["关键参数", "链路 1（强）", "链路 2（弱）"],
        rows=[
            ["测距 / 测角噪声", "10 km / 1.0°", "20 km / 1.5°"],
            ["多普勒 / 采样", "2 m/s · 30 s", "4 m/s · 30 s"],
            ["检测概率 / 虚高", "0.60 / 320 km", "0.60 / 320 km"],
            ["预设距离/角偏置", "+20 km / -3.0°", "-15 km / +3.5°"],
            ["单帧定位误差", "~25–35 km", "~45–60 km"],
        ],
        col_widths=[2.24, 2.12, 2.12], font_size=16.0
    )
    add_notes(s4, "【P04 · 约 40 秒】第 2 章建立双发单收天波量测模型。接收站通过异频分离与多波束形成并行提取两链路回波，因两链路带宽与通道各异，原始量测噪声与系统偏差分别建模。观测方程包含群距离、方位角与多普勒三维量测，其中等效虚高与距离偏置直接耦合。右下表给出了非对称双链路参数：链路 2 噪声为链路 1 的 1.5 至 2 倍，采样周期 30 秒，检测概率 0.6。\n【防追问备忘】此处“原始量测噪声分别建模”与第 6 章“滤波后局部状态估计误差正相关”并不矛盾：原始量测噪声可以相互独立，但两条链路观测的是同一机动目标，共用相似的运动模型失配误差，滤波后状态估计误差仍会呈现低中度正相关。")

    # -------------------------------------------------------------------------
    # P05: 第 2 章 双照射源布设构型与数据驱动场景
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_content_chrome(s5, "02  布设与场景", "双照射源布设构型与数据驱动场景", 5)

    add_picture_fit(s5, PICS / "fig2_1_layout.png", 0.55, 1.12, 7.10, 3.44,
                    frame=True, caption="（a）近共视宽波束；（b）覆盖互补双波束")

    add_card(s5, 7.85, 1.12, 4.93, 3.44,
             title="ADS-B 驱动与防泄漏机制",
             items=[
                 ("实测真值：", "采用民航 ADS-B 航迹驱动，避免理想模型偏乐观。"),
                 ("统一口径：", "覆盖判定与反演统一采用大圆弧长。"),
                 ("防泄漏：", "按时段严格分离标校集与评价集。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, space_after=6)

    add_styled_table(
        s5, 0.55, 4.68, 12.23, 2.26,
        headers=["布设参数", "近共视布设（6.5 节）", "覆盖互补布设（3–5 章、6.6 节）"],
        rows=[
            ["共用接收站", "105.25°E, 30.15°N", "92.50°E, 31.45°N"],
            ["双源基线", "双链路均约 399 km", "链路 1: 379 km / 链路 2: 433 km"],
            ["接收波束", "共用 93° / 45° 宽波束", "83.53°(北) / 92.73°(南)，各宽 15°"],
            ["共视特征", "1 000–2 000 km · 近似全共视", "共视带 142 km · 并集跨度 604 km"],
        ],
        col_widths=[2.15, 4.55, 5.53], font_size=16.0
    )
    add_notes(s5, "【P05 · 约 45 秒】本文设计了两套单接收站布设：左侧近共视布设共用 45 度宽波束，隔离视场切出干扰，专用于第 6.5 节融合方法对比；右侧覆盖互补布设由同一接收站形成南北错开的两个 15 度波束，产生 142 km 共视带，用于第 3 至 5 章和第 6.6 节全链路测试，并按时段严格分离标校集与评价集。")

    # -------------------------------------------------------------------------
    # P06: 第 2 章 覆盖互补主场景空间分布特征
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_content_chrome(s6, "02  主场景统计", "覆盖互补主场景空间分布特征", 6)

    kpis = [
        ("57 条 / 63 段", "实测 ADS-B 航迹", C_NAVY),
        ("5 100 帧", "有效覆盖目标帧", C_NAVY_MID),
        ("+64.1% / +53.8%", "并集覆盖扩展率", C_ACCENT),
        ("142 / 604 km", "共视带 / 并集跨度", C_TEAL),
    ]
    kw = 2.88
    kgap = 0.236
    for i, (v, l, vc) in enumerate(kpis):
        add_kpi_card(s6, 0.55 + i * (kw + kgap), 1.12, kw, 1.12, v, l, value_color=vc, val_size=22)

    add_picture_fit(s6, PICS / "fig2_3_density.png", 0.55, 2.38, 6.72, 3.26,
                    frame=True, caption="主场景覆盖构成（单源 74.1% · 共视 25.9%）")
    add_card(s6, 0.55, 5.76, 6.72, 1.18,
             title="覆盖互补结构特征",
             body="互补单源段占 74.1%、共视段占 25.9%，既支持共视融合，又凸显跨区接力持续跟踪的必要性。",
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY_MID)
    add_picture_fit(s6, PICS / "fig2_4_tracks.png", 7.47, 2.38, 5.31, 4.56,
                    frame=True, caption="航迹空间分段（蓝链1 / 绿链2 / 紫共视）")
    add_notes(s6, "【P06 · 约 35 秒】在 63 段真实 ADS-B 航迹驱动的主场景中，共有 5 100 个有效目标帧，其中互补单源段占 74.1%、双源共视段占 25.9%。双源并集较单源分别扩展 64.1% 与 53.8%，形成 142 km 共视过渡带与 604 km 总跨度，既支持共视融合，也凸显跨区航迹接力的价值。")

    # -------------------------------------------------------------------------
    # P07: 第 3 章 三参数联合时空配准模型
    # -------------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_content_chrome(s7, "03  时空配准", "三参数联合时空配准模型", 7)

    add_picture_fit(s7, PICS / "fig3_registration_flow.png", 0.55, 1.12, 6.05, 3.40,
                    frame=True, caption="多航迹三参数联合配准与重解算流程")

    add_card(s7, 0.55, 4.64, 6.05, 2.30,
             title="两类时间误差的解耦策略",
             items=[
                 ("已知采样差：", "因果外推对齐至统一时刻，无未来泄漏。"),
                 ("未知时基残差：", "折算为同步距离偏置，与虚高、方位偏差按链路联合求解。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, space_after=5)

    add_formula_box(s7, 6.80, 1.12, 5.98, 1.48,
                    "1. 多航迹加权非线性最小二乘准则",
                    "eq3_5_cost", max_scale=1.18)

    add_formula_box(s7, 6.80, 2.72, 5.98, 1.26,
                    "2. 有界 Logistic 映射与 LM 迭代求解",
                    "eq3_6_logistic", max_scale=1.35, bar_color=C_NAVY_MID)

    add_card(s7, 6.80, 4.10, 5.98, 2.84,
             title="为何常规常值配准在天波场景失效？",
             items=[
                 ("非线性耦合：", "虚高失配引起的群距离偏差随斜距剧烈变化，近远距灵敏度差超 2 倍。"),
                 ("三参数价值：", "同步修正传播虚高与设备偏置，为后端提供统一公共基准。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_ACCENT, space_after=6)
    add_notes(s7, "【P07 · 约 45 秒】第 3 章解决系统错位。我们将异步采样差用因果外推对齐，将未知时基残差等效为距离偏置，与等效虚高、方位偏差共同组成三参数向量，采用多航迹加权最小二乘联合求解，再重解算目标位置，有效克服常规常值平移配准在天波几何下的非线性残差。")

    # -------------------------------------------------------------------------
    # P08: 第 3 章 Fisher 信息矩阵与参数可辨识条件
    # -------------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_content_chrome(s8, "03  可辨识分析", "Fisher 信息矩阵与参数可辨识条件", 8)

    add_picture_fit(s8, PICS / "fig3_sensitivity.png", 0.55, 1.12, 5.95, 2.82,
                    frame=True, caption="群距离对虚高灵敏度随距离衰减")
    add_picture_fit(s8, PICS / "fig3_1_crlb_vs_n.png", 0.55, 4.06, 5.95, 2.88,
                    frame=True, caption="灵敏度变异系数对放大因子 α 的影响")

    add_formula_box(s8, 6.72, 1.12, 6.06, 1.32,
                    "1. 距离子块 Fisher 矩阵与可辨识条件",
                    "eq3_10_fisher", max_scale=1.28)

    add_formula_box(s8, 6.72, 2.56, 6.06, 1.32,
                    "2. 距离偏置 CRLB 与几何放大因子 α",
                    ["eq3_12_crlb", "eq3_13_alpha"], max_scale=1.22, gap=0.22, bar_color=C_ACCENT)

    add_card(s8, 6.72, 4.00, 6.06, 2.94,
             title="多航迹标校工程指导原则",
             items=[
                 ("宽距离跨度：", "联合 1 100–2 000 km 多航迹，压低放大因子 α。"),
                 ("破除共线：", "单距离航路无法分离虚高与偏置，需纳入穿越航迹。"),
                 ("短窗并发：", "靠多航迹空间并发积累，兼顾电离层平稳。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY_MID, space_after=5)
    add_notes(s8, "【P08 · 约 40 秒】为什么联合标定必须用多条航迹？由 Fisher 信息矩阵可知，虚高和距离偏置能否分离，关键取决于标校样本的地面距离跨度。如果航迹只集中在单一距离段，两参数高度共线，单纯堆样本也无法改善精度；因此工程上必须联合宽距离带的多条非共线航迹进行短窗并发标校。")

    # -------------------------------------------------------------------------
    # P09: 第 3 章 时空配准精度与失配抑制验证
    # -------------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_content_chrome(s9, "03  配准验证", "时空配准精度与失配抑制验证", 9)

    add_picture_fit(s9, PICS / "fig3_registration_demo.png", 0.55, 1.12, 5.55, 4.62,
                    frame=True, caption="转弯航迹配准：RMSE 93.1 → 31.5 km")
    add_card(s9, 0.55, 5.84, 5.55, 1.10,
             title="联合标定结论",
             body="双链路三参数无偏，标准差达 CRLB 0.99–1.14 倍。",
             fill=C_ICE, title_size=16.5, body_size=16.0, bar_color=C_NAVY)

    # 精简 4 列 3 行合并表（16 pt 清晰无拥挤）
    add_styled_table(
        s9, 6.30, 1.12, 6.48, 2.28,
        headers=["参数", "真值(1/2)", "链1 估计±std", "链2 估计±std"],
        rows=[
            ["h / km", "320 / 320", "320.32 ± 1.05", "320.19 ± 1.55"],
            ["ΔR / km", "+20 / -15", "19.55 ± 1.47", "-15.34 ± 2.11"],
            ["Δθ / °", "-3.0 / +3.5", "-3.00 ± 0.02", "3.50 ± 0.02"],
        ],
        col_widths=[1.22, 1.48, 1.89, 1.89], font_size=16.0
    )

    add_picture_fit(s9, PICS / "fig3_2_e7_mismatch.png", 6.30, 3.52, 6.48, 3.42,
                    frame=True, caption="联合配准显著抑制虚高失配向后端传导")
    add_notes(s9, "【P09 · 约 50 秒】配准实验给出三组结果：左图 77 帧真实转弯航迹配准后，逐点定位 RMSE 由 93.1 km 压降至 31.5 km；右上表 50 种子统计表明，双链路三参数均实现无偏估计，标准差贴近 CRLB 下界的 0.99 至 1.14 倍；右下对照实验证实，若不配准，40 km 虚高失配会使后端融合增益从 13% 骤降至 3% 以下，而三参数联合配准显著抑制了失配向后端的传导。")

    # -------------------------------------------------------------------------
    # P10: 第 4 章 单源机动滤波场景与 BA-IMM 架构
    # -------------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_content_chrome(s10, "04  滤波架构", "单源机动滤波场景与 BA-IMM 架构", 10)

    add_picture_fit(s10, PICS / "fig4_1_baimm_structure.png", 0.55, 1.12, 6.15, 3.74,
                    frame=True, caption="BA-IMM 双层协同滤波架构")

    add_card(s10, 0.55, 4.98, 6.15, 1.96,
             title="传统 IMM-UKF 的局限",
             items=[
                 ("先验失配：", "固定网格难以适配 30 s 采样与 40% 漏检。"),
                 ("协方差低估：", "粗量测与机动切换致预测协方差低估。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_ACCENT, space_after=4)

    add_picture_fit(s10, PICS / "fig4_0_scenarios.png", 6.90, 1.12, 5.88, 2.86,
                    frame=True, caption="滤波测试集：仿真 S1–S3 与实测 A1–A4")

    add_card(s10, 6.90, 4.10, 5.88, 2.84,
             title="BA-IMM 双层解耦设计思想",
             items=[
                 ("上层交互：", "民航五锚点、CTMC 跨步转移与动态期望模态（EMA）解决先验失配。"),
                 ("下层更新：", "有界标量协方差放大校准协方差低估，保障下游一致性。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY, space_after=6)
    add_notes(s10, "【P10 · 约 40 秒】进入第 4 章单源机动滤波。针对天波 30 秒采样、40% 漏检与粗量测带来的模型失配和协方差低估，构建了仿真与实测 ADS-B 测试集，提出 BA-IMM 双层协同架构：上层解决运动模型与转移先验不匹配，下层解决滤波协方差低估。")

    # -------------------------------------------------------------------------
    # P11: 第 4 章 民航巡航先验统计与跨步转移特性
    # -------------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_content_chrome(s11, "04  运动先验", "民航巡航先验统计与跨步转移特性", 11)

    add_picture_fit(s11, PICS / "fig4_2_adsb_prior.png", 0.55, 1.12, 12.23, 4.18,
                    frame=True, caption="（a）民航巡航转弯率分布与五锚点；（b）CTMC 漏检跨步自保持概率")

    add_card(s11, 0.55, 5.42, 6.00, 1.52,
             title="实测转弯率分布与五锚点标定",
             body="巡航转弯率呈缓转密集、快转长尾特征，标定对称五锚点 {0, ±0.22, ±0.85} °/s。",
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY)

    add_card(s11, 6.78, 5.42, 6.00, 1.52,
             title="连续时间生成元与漏检跨步一致",
             body="由实测标定生成元 G₆，经矩阵指数统一导出任意漏检间隔 Δt 的转移概率。",
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_TEAL)
    add_notes(s11, "【P11 · 约 30 秒】我们先从真实民航 ADS-B 数据提取运动先验：左图统计表明巡航转弯率呈缓转密集、快转长尾特征，据此标定对称五锚点；右图用连续时间马尔可夫链自然适配 40% 漏检带来的变间隔预测，替代传统固定一步转移矩阵。")

    # -------------------------------------------------------------------------
    # P12: 第 4 章 BA-IMM 核心算法与自适应更新机理
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_content_chrome(s12, "04  滤波机理", "BA-IMM 核心算法与自适应更新机理", 12)

    add_rect(s12, 0.55, 1.10, 12.23, 0.62, fill=C_ICE_DARK, line=C_NAVY, line_pt=0.9, rounded=True)
    add_rect(s12, 0.55, 1.18, 0.075, 0.46, fill=C_NAVY, line=None)
    add_textbox(s12, 0.72, 1.12, 11.95, 0.58,
                "核心思想：上层（五锚点+CTMC+EMA）解决先验失配  ｜  下层（有界协方差调整）解决协方差低估",
                font_size=16.0, bold=True, color=C_NAVY, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    ba_cards = [
        ("上层①：五锚点与 CTMC",
         "eq4_7_ctmc",
         [
             ("机制：", "民航五锚点配矩阵指数，统一适配任意漏检间隔。"),
             ("效果：", "免去短航迹在线转移辨识，防止粗噪声过拟合。"),
         ],
         C_NAVY),
        ("上层②：动态期望模态 EMA",
         "eq4_6_ema",
         [
             ("机制：", "缓冲模态承载带阻尼收缩的连续转弯率估计。"),
             ("效果：", "直飞拉回零点防误切模，转弯段连续逼近真值。"),
         ],
         C_NAVY_MID),
        ("下层③：有界协方差调整",
         "eq4_14_cov_inflation",
         [
             ("机制：", "按残差二阶矩标量放大，因子锁定于 [1, 4]。"),
             ("效果：", "机动段温和校准低估，有效避免无界发散风险。"),
         ],
         C_ACCENT),
    ]
    cw3 = 3.92
    cg3 = 0.235
    for i, (h, eq, items, col) in enumerate(ba_cards):
        cx = 0.55 + i * (cw3 + cg3)
        add_rect(s12, cx, 1.86, cw3, 5.08, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_rect(s12, cx, 1.98, 0.065, 4.84, fill=col, line=None)
        add_textbox(s12, cx + 0.16, 1.94, cw3 - 0.24, 0.38, h, font_size=17.0, bold=True, color=C_NAVY, margin=0.0)
        add_rect(s12, cx + 0.16, 2.38, cw3 - 0.28, 1.24, fill=C_WHITE, line=C_BORDER, line_pt=0.65, rounded=True)
        add_formula_images(s12, eq, cx + 0.22, 2.46, cw3 - 0.40, 1.08, max_scale=1.55)
        add_bullets(s12, cx + 0.16, 3.74, cw3 - 0.26, 3.08, items,
                    font_size=16.0, space_after=8, line_spacing=1.18)
    add_notes(s12, "【P12 · 约 35 秒】这一页的公式留给老师参考，口头上只抓一句话：BA-IMM 的上层通过民航先验五锚点、CTMC 和动态期望模态，解决运动模型与漏检转移先验不匹配；下层在更新步引入约束在 [1, 4] 的有界标量放大因子，解决粗量测下的协方差低估，确保输出给后端的误差协方差真实可信。")

    # -------------------------------------------------------------------------
    # P13: 第 4 章 单源滤波算法精度与一致性评估
    # -------------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_content_chrome(s13, "04  滤波对比", "单源滤波算法精度与一致性评估", 13)

    add_picture_fit(s13, PICS / "fig4_3_sota_compare.png", 0.55, 1.12, 7.65, 3.16,
                    frame=True, caption="双链路 9 种滤波算法 RMSE 与 95% 覆盖率对比")

    kpis4 = [
        ("15.51 / 21.71", "双链路 RMSE 最优", C_NAVY),
        ("3.20 / 3.12", "NIS 贴近理论 3.0", C_TEAL),
        ("93.1% / 94.3%", "95% 椭圆居首位", C_ACCENT),
        ("p < 10⁻⁶", "50 种子显著领先", C_NAVY_MID),
    ]
    for idx_k, (v, l, vc) in enumerate(kpis4):
        kx = 8.40 + (idx_k % 2) * 2.24
        ky = 1.12 + (idx_k // 2) * 1.62
        add_kpi_card(s13, kx, ky, 2.14, 1.50, v, l, value_color=vc, val_size=20)

    add_styled_table(
        s13, 0.55, 4.40, 7.65, 2.54,
        headers=["代表算法", "链1 RMSE", "链1 NIS", "链1 95%", "链2 RMSE"],
        rows=[
            ["CV-UKF", "16.38", "5.49", "88.2%", "22.19"],
            ["Std-IMM", "16.07", "4.49", "90.6%", "22.07"],
            ["VB-IMM", "15.66", "2.56", "90.2%", "22.00"],
            ["SAFE-IMM", "15.80", "4.50", "91.7%", "21.84"],
            ["BA-IMM", "15.51", "3.20", "93.1%", "21.71"],
        ],
        col_widths=[1.75, 1.50, 1.40, 1.50, 1.50], font_size=16.0, highlight_row=4
    )

    add_card(s13, 8.40, 4.40, 4.38, 2.54,
             title="对照局限与本文优势",
             items=[
                 ("ATPM：", "短航迹粗噪声易过拟合。"),
                 ("VB/SAFE：", "协方差易失真，影响下游融合。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY, space_after=6)
    add_notes(s13, "【P13 · 约 55 秒】在 7 场景 50 种子对照实验中，BA-IMM 在链路 1 和链路 2 的全帧位置 RMSE 分别降至 15.51 和 21.71 km，均居首位；同时 NIS 均值最贴近三维理论值 3.0，二维 95% 椭圆覆盖率达 93.1% 与 94.3%，有效克服了对照方法在短航迹粗量测下的过拟合与协方差失真问题。\n【防追问备忘】为什么 NIS 理论值是 3.0？因为单帧量测向量为三维（群距离、方位角、多普勒速度），在滤波一致条件下归一化新息平方 NIS 服从自由度为 3 的卡方分布，其理论期望即为 3.0；均值大于 3 说明低估协方差，小于 3 说明过度保守。")

    # -------------------------------------------------------------------------
    # P14: 第 4 章 BA-IMM 消融实验与典型航迹跟踪
    # -------------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank)
    add_content_chrome(s14, "04  消融与示例", "BA-IMM 消融实验与典型航迹跟踪", 14)

    add_picture_fit(s14, PICS / "fig4_4_tracking_demo.png", 0.55, 1.12, 6.25, 4.50,
                    frame=True, caption="受控 S2 与实测 T06677 单源跟踪与模态演化")

    add_card(s14, 0.55, 5.72, 6.25, 1.22,
             title="模态演化表现",
             body="直飞段匀速概率 >0.90 零误切模；转弯段敏捷接管，平滑抑制观测尖峰。",
             fill=C_ICE, title_size=16.5, body_size=16.0, bar_color=C_TEAL)

    add_styled_table(
        s14, 7.00, 1.12, 5.78, 2.08,
        headers=["消融配置", "链1 RMSE", "链2 RMSE", "链2 95%"],
        rows=[
            ["A0 五模型", "16.20", "22.31", "90.7%"],
            ["A1 +有界调整", "15.79", "21.99", "93.5%"],
            ["A2 +六模型", "15.67", "21.85", "93.8%"],
            ["A3 BA-IMM", "15.51", "21.71", "94.3%"],
        ],
        col_widths=[1.88, 1.30, 1.30, 1.30], font_size=16.0, highlight_row=3
    )

    add_picture_fit(s14, PICS / "fig4_3b_ablation.png", 7.00, 3.30, 5.78, 2.24,
                    frame=True, caption="逐步消融对精度与一致性的单调改善")

    add_card(s14, 7.00, 5.64, 5.78, 1.30,
             title="消融贡献分析",
             body="A1 有界调整对一致性贡献最大；A2+A3 持续降误差（p < 10⁻⁴）。",
             fill=C_ICE, title_size=16.5, body_size=16.0, bar_color=C_ACCENT)
    add_notes(s14, "【P14 · 约 45 秒】右侧表与图剥离了三项改进的独立贡献：A0 到 A3 每一步都带来显著单调改善，其中 A1 有界协方差调整对一致性贡献最大；左侧单次跟踪示例可见，BA-IMM 直飞段稳态不误切模、转弯段敏捷接管，面对 50 km 量级观测尖峰误差最为平稳。")

    # -------------------------------------------------------------------------
    # P15: 第 5 章 跨照射源航迹关联框架与在线流程
    # -------------------------------------------------------------------------
    s15 = prs.slides.add_slide(blank)
    add_content_chrome(s15, "05  关联架构", "跨照射源航迹关联框架与在线流程", 15)

    add_picture_fit(s15, PICS / "fig5_1_jlga_flow.png", 0.55, 1.12, 7.95, 5.82,
                    frame=True, caption="JLGA 跨照射源航迹关联与统一管理流程")

    flow_cards = [
        ("一、四维联合判别",
         "承接 BA-IMM 四维状态与协方差，同时分辨空间邻近与异向交叉目标。",
         C_NAVY),
        ("二、累积与全局优化",
         "折扣截断抑漂移，正得分二分图全局指派消除贪心连环抢占。",
         C_TEAL),
        ("三、统一生命周期",
         "以可靠性双门限区分孤立与竞争目标，统一第二源接入与单源合并。",
         C_ACCENT),
    ]
    for i, (ft, fb, fc) in enumerate(flow_cards):
        fy = 1.12 + i * 1.98
        add_card(s15, 8.70, fy, 4.08, 1.84, title=ft, body=fb,
                 fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=fc)
    add_notes(s15, "【P15 · 约 35 秒】进入第 5 章跨照射源航迹关联。针对天波低精度与仅 142 km 有限共视带，JLGA 直接承接前端 BA-IMM 的四维状态与一致协方差，构成单帧判别、跨帧累积、全局指派与可靠性确认的统一在线流程。")

    # -------------------------------------------------------------------------
    # P16: 第 5 章 JLGA 核心模型与匹配可靠性判别
    # -------------------------------------------------------------------------
    s16 = prs.slides.add_slide(blank)
    add_content_chrome(s16, "05  关联机理", "JLGA 核心模型与匹配可靠性判别", 16)

    chain_steps = [
        ("① 四维似然", "单帧判别", C_NAVY),
        ("② 证据累积", "时间连续", C_NAVY_MID),
        ("③ 全局指派", "消除冲突", C_TEAL),
        ("④ 可靠性门限", "控误确认", C_ACCENT),
    ]
    sw = 2.82
    sgap = 0.317
    for idx_s, (st_t, st_d, st_c) in enumerate(chain_steps):
        sx = 0.55 + idx_s * (sw + sgap)
        add_rect(s16, sx, 1.10, sw, 0.74, fill=C_ICE_DARK, line=st_c, line_pt=1.0, rounded=True)
        add_rect(s16, sx, 1.10, sw, 0.055, fill=st_c, line=None)
        add_textbox(s16, sx + 0.06, 1.16, sw - 0.12, 0.32, st_t, font_size=16.0, bold=True,
                    color=st_c, align=PP_ALIGN.CENTER, margin=0.0)
        add_textbox(s16, sx + 0.06, 1.48, sw - 0.12, 0.32, st_d, font_size=16.0, bold=True,
                    color=C_INK, align=PP_ALIGN.CENTER, margin=0.0)
        if idx_s < 3:
            add_textbox(s16, sx + sw + 0.02, 1.24, sgap - 0.04, 0.44, "→", font_size=18.0, bold=True,
                        color=C_NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)

    mods = [
        ("① 速度正则化四维联合似然比",
         "eq5_3_llr",
         "联合位置速度及协方差，容忍转弯速度滞后并区分异向交叉目标。",
         C_NAVY),
        ("② 折扣截断序贯证据累积",
         "eq5_4_sprt",
         "指数遗忘与下截断约束伴飞随机漂移，避免起始偏差拖慢确认。",
         C_NAVY_MID),
        ("③ 正得分候选二分图全局指派",
         "eq5_5_assign",
         "在正得分自由候选上求全局最大匹配，避免逐帧贪心连环抢占。",
         C_TEAL),
        ("④ 匹配可靠性判别与双门限",
         "eq5_6_margin",
         "以排除配对前后的全局分差判别竞争：孤立快确认，竞争严把关。",
         C_ACCENT),
    ]
    mw2 = 6.00
    mh2 = 2.38
    for i, (h, eq, note, col) in enumerate(mods):
        cx = 0.55 + (i % 2) * (mw2 + 0.23)
        cy = 1.98 + (i // 2) * (mh2 + 0.18)
        add_rect(s16, cx, cy, mw2, mh2, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_rect(s16, cx, cy + 0.08, 0.065, mh2 - 0.16, fill=col, line=None)
        add_textbox(s16, cx + 0.18, cy + 0.06, mw2 - 0.26, 0.36, h, font_size=16.5, bold=True, color=C_NAVY, margin=0.0)
        add_rect(s16, cx + 0.18, cy + 0.46, mw2 - 0.32, 0.86, fill=C_WHITE, line=C_BORDER, line_pt=0.65, rounded=True)
        add_formula_images(s16, eq, cx + 0.24, cy + 0.51, mw2 - 0.44, 0.76, max_scale=1.50)
        add_textbox(s16, cx + 0.18, cy + 1.38, mw2 - 0.28, 0.92, note, font_size=16.0, color=C_INK, line_spacing=1.16, margin=0.0)
    add_notes(s16, "【P16 · 约 35 秒】JLGA 的四个模块可以串成一句因果链：四维似然解决单帧判别，折扣证据累积利用时间连续性，二分图全局指派解决多目标竞争冲突，匹配可靠性双门限则控制邻近竞争下的错误确认。公式细节供评委老师参考。")

    # -------------------------------------------------------------------------
    # P17: 第 5 章 多场景航迹关联性能综合评估
    # -------------------------------------------------------------------------
    s17 = prs.slides.add_slide(blank)
    add_content_chrome(s17, "05  关联评估", "多场景航迹关联性能综合评估", 17)

    add_picture_fit(s17, PICS / "fig5_2_method_compare.png", 0.55, 1.12, 6.45, 4.10,
                    frame=True, caption="四类场景五种关联方法 50 种子对比")

    add_card(s17, 0.55, 5.34, 6.45, 1.60,
             title="延迟与抗误关联工程权衡",
             body="S4 高并发仅多约 0.87 帧确认延迟，即将平均误关联由 4.22 对压降至 0.62 对，显著保护后端融合。",
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_TEAL)

    add_styled_table(
        s17, 7.20, 1.12, 5.58, 2.74,
        headers=["场景", "最优基线(误/C)", "JLGA(误/C)", "代价降幅"],
        rows=[
            ["S1 常规", "0.54 / 5.02", "0.08 / 2.38", "-52.6%"],
            ["S2 平行", "0.04 / 0.34", "0.00 / 0.14", "-58.8%"],
            ["S3 交汇", "0.38 / 2.54", "0.00 / 0.10", "-96.1%"],
            ["S4 并发", "4.22 / 30.34", "0.62 / 11.66", "-61.6%"],
        ],
        col_widths=[1.22, 1.66, 1.54, 1.16], font_size=16.0, highlight_row=3
    )

    add_card(s17, 7.20, 4.02, 5.58, 2.92,
             title="四类场景性能对比结论",
             items=[
                 ("全场景最优：", "加权关联代价较各场景最优传统方法降低 52.6%–96.1%。"),
                 ("指定场景零误关联：", "在本文 S2 平行与 S3 交汇 50 种子实验中均达 100% 查准率、零误关联。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY, space_after=6)
    add_notes(s17, "【P17 · 约 55 秒】在四类场景 50 种子实验中，JLGA 将加权关联代价较各场景最优传统方法降低 52.6% 至 96.1%。在本文设定的 S2 平行和 S3 交汇 50 个随机种子下均实现零误关联；在最严苛的 S4 高并发实测走廊下，仅增加不足 1 帧确认延迟，就将平均误关联从 4.22 对压降至 0.62 对。")

    # -------------------------------------------------------------------------
    # P18: 第 5 章【视觉高潮 1】真实高并发航迹关联对比与模块消融
    # -------------------------------------------------------------------------
    s18 = prs.slides.add_slide(blank)
    add_content_chrome(s18, "05  高潮案例与消融", "真实高并发航迹关联对比与模块消融", 18)

    add_picture_fit(s18, PICS / "fig5_4_tracking_demo.png", 0.55, 1.10, 7.55, 3.68,
                    frame=True, caption="真实 ADS-B 盘旋案例：双门限拉偏 >90 km vs JLGA 贴合真值")

    add_card(s18, 8.30, 1.10, 4.48, 1.76,
             title="传统双门限：误关联拉偏航迹",
             body="高并发盘旋段发生误匹配，融合航迹被拉直偏离超 90 km，破坏持续跟踪。",
             fill=C_ICE, title_size=16.5, body_size=16.0, bar_color=C_ACCENT)

    add_card(s18, 8.30, 3.02, 4.48, 1.76,
             title="JLGA：准确锁定真实轨迹",
             body="叠加 A3 双门限后紧贴真实盘旋轨迹，S4 误关联由 5.38 降至 0.62 对。",
             fill=C_ICE_DARK, title_size=16.5, body_size=16.0, bar_color=C_TEAL)

    add_picture_fit(s18, PICS / "fig5_3_decompose.png", 0.55, 4.90, 4.70, 2.04,
                    frame=True, caption="逐步消融对误关联与代价的抑制")

    add_styled_table(
        s18, 5.45, 4.90, 7.33, 2.04,
        headers=["消融配置（50种子）", "S3 误", "S4 误", "S4 查准率"],
        rows=[
            ["A0 双门限基线", "0.36", "4.30", "91.57%"],
            ["A1 4D似然+折扣", "0.10", "5.52", "89.94%"],
            ["A2 +全局指派", "0.08", "5.38", "90.20%"],
            ["A3 +可靠性判别", "0.00", "0.62", "98.73%"],
        ],
        col_widths=[2.73, 1.35, 1.45, 1.80], font_size=16.0, highlight_row=3
    )
    add_notes(s18, "【P18 · 约 50 秒】请各位评委重点看左上这幅真实的 ADS-B 盘旋航迹对比图，它直观说明了关联出错的真实后果：在高并发盘旋段，传统双门限法一旦误关联，融合航迹立刻被拉直偏离超过 90 km；而 JLGA 能够准确锁定并紧贴真实轨迹。下方消融实验进一步证实，四维似然先攻克交叉场景，而 A3 匹配可靠性双门限是压低高并发误关联近 90% 的关键一步。")

    # -------------------------------------------------------------------------
    # P19: 第 6 章 相关误差下的分布式融合特性分析
    # -------------------------------------------------------------------------
    s19 = prs.slides.add_slide(blank)
    add_content_chrome(s19, "06  融合机理", "相关误差下的分布式融合特性分析", 19)

    add_picture_fit(s19, PICS / "fig6_3_fusion_spatial.png", 0.55, 1.12, 5.95, 3.04,
                    frame=True, caption="近共视多算法融合轨迹与误差对比")

    add_card(s19, 0.55, 4.28, 5.95, 2.66,
             title="为何量测独立仍会导致估计相关？",
             items=[
                 ("共同模型误差：", "两链路观测同一机动目标、共享模型失配，滤波后呈低中度正相关（ρₚ ≈ 0.16–0.26）。"),
                 ("评价口径：", "以链路 1 为基准，兼顾精度增益与 95% 椭圆一致性。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY_MID, space_after=5)

    add_formula_box(s19, 6.72, 1.12, 6.06, 1.56,
                    "1. 逆方差加权融合方差与非负收益边界",
                    ["eq6_10_scc_var", "eq6_11_gain_bound"],
                    max_scale=1.55, gap=0.20, bar_color=C_ACCENT)

    add_card(s19, 6.72, 2.82, 6.06, 1.98,
             title="为何双源融合未必优于较优单源？",
             body="精度不对称且正相关时，次优链路同向误差会拉偏融合；仅当相关性低于收益边界（如 k=2 时 ρ≤0.31）才获稳定正增益。",
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY)

    add_card(s19, 6.72, 4.92, 6.06, 2.02,
             title="共视精度与互补接力严格解耦评价",
             items=[
                 ("近共视（6.5）：", "45° 宽波束纯净评估四融合算法。"),
                 ("覆盖互补（6.6）：", "独立核算共视提精与航迹延长。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_TEAL, space_after=5)
    add_notes(s19, "【P19 · 约 40 秒】第 6 章回答一个关键机理问题：为什么两条航迹不能简单直接融合？尽管两链路原始量测噪声独立，但共同观测同一机动目标会引入相似的模型失配误差，使滤波后估计误差呈低中度正相关（实测约 0.16 至 0.26）。理论边界表明，精度越不对称，容许的相关上限越窄。据此我们采用近共视与覆盖互补解耦的两步验证方案。")

    # -------------------------------------------------------------------------
    # P20: 第 6 章 典型分布式航迹融合准则对比
    # -------------------------------------------------------------------------
    s20 = prs.slides.add_slide(blank)
    add_content_chrome(s20, "06  融合准则", "典型分布式航迹融合准则对比", 20)

    f_cards = [
        ("SCC · 简单凸组合（闭式最稳）", "eq6_14_scc", C_NAVY, 1.65, 0.14),
        ("近似 BC · 显式计入互协方差", ["eq6_16_bc_gain", "eq6_17_bc_state"], C_NAVY_MID, 1.22, 0.20),
        ("CI · 协方差交叉（1D 寻优）", "eq6_19_ci_cov", C_TEAL, 1.65, 0.14),
        ("FCI · 快速协方差交叉（迹倒数）", "eq6_22_fci_weight", C_ACCENT, 1.50, 0.14),
    ]
    fw2 = 6.00
    for idx, (t, eq, col, ms, gp) in enumerate(f_cards):
        col_i = idx % 2
        row_i = idx // 2
        fx = 0.55 + col_i * (fw2 + 0.23)
        fy = 1.10 + row_i * 1.44
        add_formula_box(s20, fx, fy, fw2, 1.32, t, eq, bar_color=col,
                        max_scale=ms, gap=gp, direction="row")

    add_styled_table(
        s20, 0.55, 4.02, 12.23, 2.92,
        headers=["融合算法", "相关性假设", "协方差特性", "在本文无反馈工况的适用性"],
        rows=[
            ["SCC", "忽略 P₁₂", "略偏乐观", "低中度相关下精度与稳健最优（主选）"],
            ["近似 BC", "递推近似 P₁₂", "偶发病态", "无反馈多模型下缺乏闭式互协方差"],
            ["CI", "任意未知", "严格保守", "不对称扁椭圆下过度偏强站、增益折半"],
            ["FCI", "任意未知", "偏保守防低估", "低算力兼顾高精度与一致性（备选）"],
        ],
        col_widths=[1.70, 2.20, 2.35, 5.98], font_size=16.0, highlight_row=0, left_align_cols=(0, 3)
    )
    add_notes(s20, "【P20 · 约 35 秒】我们横向对比了四类无反馈分布式融合准则：SCC 忽略互协方差、解析最稳；近似 BC 试图递推互协方差但在多模型前端下易失配；CI 与 FCI 对未知相关保持保守一致，其中 FCI 解析配权、算力极低。下面直接看实测场景的定量对比。")

    # -------------------------------------------------------------------------
    # P21: 第 6 章 近共视场景分布式融合性能评估
    # -------------------------------------------------------------------------
    s21 = prs.slides.add_slide(blank)
    add_content_chrome(s21, "06  融合评估", "近共视场景分布式融合性能评估", 21)

    add_picture_fit(s21, PICS / "fig6_2_fusion_compare.png", 0.55, 1.12, 7.65, 3.00,
                    frame=True, caption="近共视 50 种子四种融合算法精度、增益与覆盖率")

    add_card(s21, 8.40, 1.12, 4.38, 3.00,
             title="本文实验条件下的选型",
             items=[
                 ("主选 SCC：", "RMSE 13.21 km（+12.98%），RMSE/中位零负增益。"),
                 ("备选 FCI：", "增益 +11.56%，95% 覆盖率 96.7% 有效防低估。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_ACCENT, space_after=6)

    add_styled_table(
        s21, 0.55, 4.26, 7.65, 2.68,
        headers=["算法", "RMSE/km", "增益", "NEES", "95% 椭圆"],
        rows=[
            ["SCC（主选）", "13.21", "+12.98%", "2.72", "88.7%"],
            ["近似 BC", "13.41", "+11.61%", "失稳", "83.8%"],
            ["CI", "14.36", "+5.46%", "2.10", "93.6%"],
            ["FCI（备选）", "13.43", "+11.56%", "1.63", "96.7%"],
        ],
        col_widths=[1.85, 1.45, 1.50, 1.30, 1.55], font_size=16.0, highlight_row=0
    )

    add_card(s21, 8.40, 4.26, 4.38, 2.68,
             title="局限与适用边界",
             items=[
                 ("BC / CI：", "BC 偶发失稳；CI 增益折半。"),
                 ("结论边界：", "面向低中度相关（ρₚ≈0.26），强相关选保守融合。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY, space_after=6)
    add_notes(s21, "【P21 · 约 55 秒】在近共视 50 种子实测实验中（实测相关系数约 0.26），结果非常清晰：在本文设定的低中度相关无反馈条件下，SCC 精度最优，RMSE 从链路 1 的 15.21 km 降至 13.21 km（提升 12.98%）；FCI 保留了 +11.56% 增益并达到 96.7% 覆盖率，保守一致性最好；近似 BC 偶发失稳，CI 增益折半。需要说明，这是面向本文低中度相关工况的工程选型，若进入强相关工况则应优先 FCI/CI 等保守准则。")

    # -------------------------------------------------------------------------
    # P22: 第 6 章 覆盖互补场景航迹接力与延长能力
    # -------------------------------------------------------------------------
    s22 = prs.slides.add_slide(blank)
    add_content_chrome(s22, "06  航迹接力", "覆盖互补场景航迹接力与延长能力", 22)

    add_picture_fit(s22, PICS / "fig6_5_system_summary.png", 0.55, 1.12, 6.18, 2.94,
                    frame=True, caption="63 段 ADS-B 全链路分段精度与跟踪统计")
    add_picture_fit(s22, PICS / "fig6_7_adsb_relay2.png", 6.95, 1.12, 5.83, 2.94,
                    frame=True, caption="实测大跨度转弯航迹在线跨区接力")

    add_styled_table(
        s22, 0.55, 4.20, 7.25, 2.74,
        headers=["穿越场景", "几何上限", "实际长度比", "实现率"],
        rows=[
            ["垂直穿越", "1.600", "1.452 ± 0.09", "94.8%"],
            ["45° 斜穿", "1.143", "1.054 ± 0.07", "93.7%"],
            ["近距穿越", "1.600", "1.438 ± 0.09", "94.3%"],
            ["远距穿越", "1.593", "1.480 ± 0.06", "95.7%"],
        ],
        col_widths=[1.75, 1.60, 2.25, 1.65], font_size=16.0, highlight_row=3
    )

    add_card(s22, 8.00, 4.20, 4.78, 2.74,
             title="穿越接力规律总结",
             items=[
                 ("逼近上限：", "四类场景覆盖实现率均达 93.7%–95.7%。"),
                 ("显著延长：", "垂直/近/远距穿越平均延长 44%–48%；斜穿受几何限制约 5.4%。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_TEAL, space_after=6)
    add_notes(s22, "【P22 · 约 45 秒】在覆盖互补典型穿越验证中，四种穿越航路的几何覆盖实现率达 93.7% 至 95.7%，垂直、近距与远距穿越的实际航迹延长 44% 至 48%；右上真实 ADS-B 大跨度穿越案例直观展示了单源建轨、共视融合与跨区平滑接力的全过程。")

    # -------------------------------------------------------------------------
    # P23: 第 6 章【视觉高潮 2】实测 ADS-B 全链路系统闭环验证
    # -------------------------------------------------------------------------
    s23 = prs.slides.add_slide(blank)
    add_content_chrome(s23, "06  全链路闭环", "实测 ADS-B 全链路系统闭环验证", 23)

    add_picture_fit(s23, PICS / "fig6_6_adsb_relay.png", 0.55, 1.10, 7.65, 3.84,
                    frame=True, caption="实测转弯航迹五阶段递进收敛（未配准→融合）")

    add_styled_table(
        s23, 0.55, 5.06, 7.65, 1.88,
        headers=["全链路维度", "50 种子结果", "对照与复验"],
        rows=[
            ["共视融合段", "12.96 ± 0.83 km", "较链路 1 降 15.0%"],
            ["协方差一致", "NEES 2.23", "95% 椭圆 92.9%"],
            ["持续跟踪", "长度比 1.269", "覆盖实现率 93.0%"],
            ["算法复验", "SCC 12.96 / FCI 13.03", "CI 14.35（同 6.5 节）"],
        ],
        col_widths=[1.85, 2.75, 3.05], font_size=16.0, highlight_row=0, left_align_cols=(0, 2)
    )

    hero_metrics = [
        ("双源共视 · 提精度", "12.96 km", "共视段 RMSE（较链1 +15.0%）", C_ACCENT, 1.10),
        ("覆盖互补 · 延长度", "1.269", "实际航迹长度比（延长 26.9%）", C_NAVY, 3.36),
    ]
    for badge, big_val, headline, accent_c, hy in hero_metrics:
        add_rect(s23, 8.40, hy, 4.38, 2.10, fill=C_ICE, line=accent_c, line_pt=1.1, rounded=True)
        add_rect(s23, 8.40, hy, 4.38, 0.065, fill=accent_c, line=None)
        add_rect(s23, 8.60, hy + 0.16, 2.60, 0.36, fill=accent_c, line=None, rounded=True)
        add_textbox(s23, 8.60, hy + 0.16, 2.60, 0.36, badge, font_size=16.0, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_textbox(s23, 8.52, hy + 0.62, 4.14, 0.78, big_val, font_size=36, bold=True, color=accent_c,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s23, 8.50, hy + 1.48, 4.18, 0.44, headline, font_size=16.0, bold=True, color=C_INK,
                    align=PP_ALIGN.CENTER, margin=0.0)

    add_card(s23, 8.40, 5.62, 4.38, 1.32,
             title="系统闭环达成",
             body="配准滤波关联融合全串联，实现共视提精与互补延长。",
             fill=C_ICE_DARK, title_size=16.5, body_size=16.0, bar_color=C_TEAL)
    add_notes(s23, "【P23 · 约 55 秒】这是整篇论文最核心的全链路系统级闭环结果。左图展示了真实转弯航迹从原始未配准量测到配准、滤波再到双源融合的逐级收敛过程。右侧凝聚了整篇论文最具辨识度的两个系统级数字：在双源共视阶段，融合定位 RMSE 压降至 12.96 km，较较优的链路 1 提升 15.0%；在覆盖互补全链路中，实际航迹长度比达到 1.269，平均延长持续跟踪 26.9%，几何覆盖实现率达 93.0%。")

    # -------------------------------------------------------------------------
    # P24: 第 7 章 核心贡献总结、成果与研究展望
    # -------------------------------------------------------------------------
    s24 = prs.slides.add_slide(blank)
    add_content_chrome(s24, "07  总结与展望", "核心贡献总结、成果与研究展望", 24)

    tiers = [
        ("理论层面", "联合配准建模与融合边界",
         "建立虚高与偏置联合配准模型及可辨识条件；推导相关误差融合非负收益边界。",
         C_NAVY),
        ("算法层面", "BA-IMM 滤波与 JLGA 关联",
         "形成民航先验+有界调整的 BA-IMM 滤波与四维似然+双门限的 JLGA 关联方法。",
         C_TEAL),
        ("系统层面", "双照射源全链路闭环验证",
         "完成全链路串联验证，实测 ADS-B 共视提精 15.0%、互补延长跟踪 26.9%。",
         C_ACCENT),
    ]
    for i, (tag, head, desc, col) in enumerate(tiers):
        ty = 1.12 + i * 1.98
        add_rect(s24, 0.55, ty, 6.45, 1.84, fill=C_ICE, line=C_BORDER, line_pt=0.85, rounded=True)
        add_rect(s24, 0.55, ty + 0.12, 0.075, 1.60, fill=col, line=None)
        add_rect(s24, 0.76, ty + 0.14, 1.38, 0.38, fill=col, line=None, rounded=True)
        add_textbox(s24, 0.76, ty + 0.14, 1.38, 0.38, tag, font_size=16.0, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_textbox(s24, 2.26, ty + 0.14, 4.62, 0.38, head, font_size=17.0, bold=True, color=C_NAVY,
                    valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_textbox(s24, 0.76, ty + 0.62, 6.10, 1.10, desc, font_size=16.0, color=C_INK,
                    line_spacing=1.18, margin=0.0)

    add_card(s24, 7.22, 1.12, 5.56, 2.74,
             title="本科期间取得的创新性成果",
             items=[
                 ("国家发明专利申请已受理 1 项：", "一种考虑双基地观测集合异构的异步航迹配准方法及系统（202611690369.9）。"),
                 ("仿真验证工程：", "建成全链路 MATLAB 仿真与数据溯源体系。"),
             ],
             fill=C_ICE_DARK, title_size=17.0, body_size=16.0, bar_color=C_ACCENT, space_after=6)

    add_card(s24, 7.22, 4.02, 5.56, 2.92,
             title="研究局限与后续展望",
             items=[
                 ("动态电离层：", "突破窗口内恒定单虚高假设。"),
                 ("杂波多径：", "扩展至复杂杂波下联合点迹关联。"),
                 ("实测拓展：", "拓展至三源融合并开展外场实测验证。"),
             ],
             fill=C_ICE, title_size=17.0, body_size=16.0, bar_color=C_NAVY_MID, space_after=6)
    add_notes(s24, "【P24 · 约 45 秒】最后将全文工作凝练为三个层面：理论上建立了联合配准模型、可辨识条件与相关误差融合边界；算法上形成了 BA-IMM 单源滤波与 JLGA 跨源关联方法；系统上完成了双照射源全链路闭环验证。本科期间围绕本课题已受理国家发明专利申请 1 项，建成完整可复现仿真工程。后续将向时空变电离层建模、杂波多径关联及外场实测验证拓展。")

    # -------------------------------------------------------------------------
    # P25: 致谢与答辩结束页（极简纯白无边框无侧栏，全员 >= 16 pt）
    # -------------------------------------------------------------------------
    s25 = prs.slides.add_slide(blank)
    set_slide_bg(s25, C_WHITE)

    with Image.open(LOGO_COMPACT) as im:
        ww, wh = im.size
    fl2_h = 0.68
    fl2_w = fl2_h * (ww / wh)
    s25.shapes.add_picture(str(LOGO_COMPACT), Inches((13.333 - fl2_w) / 2), Inches(1.06),
                           width=Inches(fl2_w), height=Inches(fl2_h))

    add_textbox(s25, 1.0, 2.56, 11.333, 0.96, "敬请各位专家批评指正",
                font_size=40, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(s25, 1.2, 3.60, 10.933, 0.44, "Thank You for Your Attention",
                font_size=16.5, color=C_MUTED, font_name=FONT_EN, align=PP_ALIGN.CENTER, margin=0.0)

    add_rect(s25, 5.45, 4.34, 2.433, 0.032, fill=C_NAVY, line=None)

    add_textbox(s25, 1.0, 4.72, 11.333, 0.44,
                "答辩人：任东（2023112696）      指导教师：耿钧 副教授",
                font_size=16.5, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, margin=0.0)
    add_textbox(s25, 1.0, 5.26, 11.333, 0.44,
                "哈尔滨工业大学 · 未来技术学院 · 电子与信息工程",
                font_size=16.0, color=C_MUTED, align=PP_ALIGN.CENTER, margin=0.0)
    add_notes(s25, "【P25 · 约 10 秒】我的汇报到此结束，衷心感谢各位评委老师的聆听，敬请各位专家批评指正！")

    prs.save(str(OUT_PPTX))
    print(f"[DONE] 已生成 25 页答辩 PPT（正文全员 >=16pt）: {OUT_PPTX}")


if __name__ == "__main__":
    build_deck()
