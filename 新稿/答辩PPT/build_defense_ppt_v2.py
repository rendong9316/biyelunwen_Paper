# -*- coding: utf-8 -*-
"""
哈尔滨工业大学本科毕业论文答辩 PPT 生成脚本（35 页导师修订重构版）
- 严格以用户 12-28 13:07 手动调整版为基线，100% 保留封面与尾页排版与个人信息
- 讲稿备注留空（不写入 notes_slide）
- 全部插图优先调用 PPT 专用高清大字粗轴版本 assets/ppt_figs/（绝不触碰论文 Pictures/）
- 全篇正文 >= 16 pt，大幅精简文字，全仿真页配备亮红色【仿真结论】横条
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
PPT_FIGS = ASSETS / "ppt_figs"
OUT_PPTX = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else PPT_DIR / "毕业论文答辩汇报-任东.pptx"

LOGO_COMPACT = ASSETS / "hit_compact_navy.png"
FORMULA_DIR = ASSETS / "formulas"
FORMULA_ASSET_DPI = 600.0

# 色彩体系：白色明亮基调 + 哈工大深蓝 + 学术亮红重点高亮
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_CANVAS_SOFT = RGBColor(0xF1, 0xF5, 0xFB)
C_NAVY = RGBColor(0x0B, 0x2D, 0x5C)
C_NAVY_MID = RGBColor(0x1B, 0x4F, 0x8C)
C_ICE = RGBColor(0xF3, 0xF7, 0xFC)
C_ICE_DARK = RGBColor(0xE6, 0xEF, 0xFA)
C_BORDER = RGBColor(0xD2, 0xDE, 0xEE)
C_BORDER_STRONG = RGBColor(0xBD, 0xCE, 0xE6)
C_INK = RGBColor(0x1E, 0x29, 0x3B)
C_MUTED = RGBColor(0x52, 0x62, 0x7A)
C_RED = RGBColor(0xC0, 0x00, 0x00)        # 醒目亮红（导师要求重点/结论高亮）
C_RED_BG = RGBColor(0xFE, 0xF2, 0xF2)     # 极浅暖红底（仿真结论横条）
C_RED_BORDER = RGBColor(0xE5, 0x73, 0x73)
C_TEAL = RGBColor(0x0F, 0x6E, 0x6E)

FONT_CN = "Microsoft YaHei"
FONT_EN = "Segoe UI"
TOTAL_SLIDES = 37
SLIDE_W = 13.333
CENTER_X = SLIDE_W / 2.0


def get_fig(name: str) -> Path:
    p = PPT_FIGS / name
    if p.exists():
        return p
    return PICS / name


def set_slide_bg(slide, color=C_WHITE):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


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


def add_rect(slide, x, y, w, h, fill=None, line=None, line_pt=0.85, rounded=False, radius=0.04):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        sh.adjustments[0] = radius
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


def add_symmetric_divider(slide, cy, half_span=2.85):
    center_bar_w = 0.72
    gap = 0.14
    side_w = half_span - (center_bar_w / 2.0) - gap
    add_rect(slide, CENTER_X - half_span, cy, side_w, 0.018, fill=C_BORDER_STRONG, line=None)
    add_rect(slide, CENTER_X - center_bar_w / 2.0, cy - 0.008, center_bar_w, 0.034, fill=C_NAVY, line=None)
    add_rect(slide, CENTER_X + center_bar_w / 2.0 + gap, cy, side_w, 0.018, fill=C_BORDER_STRONG, line=None)


def add_textbox(slide, x, y, w, h, text, font_size=16.0, bold=False, color=C_INK,
                align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, font_name=FONT_CN,
                line_spacing=1.14, margin=0.03):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin * 0.35)
    tf.margin_bottom = Inches(margin * 0.35)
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


def add_rich_textbox(slide, x, y, w, h, runs, font_size=16.0, align=PP_ALIGN.LEFT,
                     valign=MSO_ANCHOR.MIDDLE, line_spacing=1.15, margin=0.03):
    """支持单段内多色混合高亮：runs = [(text, bold, color), ...]"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    for txt, is_bold, col in runs:
        r = p.add_run()
        r.text = txt
        r.font.name = FONT_CN
        r.font.size = Pt(font_size)
        r.font.bold = is_bold
        r.font.color.rgb = col
    return tb


def add_bullets(slide, x, y, w, h, items, font_size=16.0, color=C_INK,
                lead_color=C_RED, space_after=5, line_spacing=1.15):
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


def add_conclusion_bar(slide, text, label="仿真结论", y=6.32, h=0.68, x=0.55, w=12.23, font_size=16.0):
    """全篇统一亮红色仿真结论横条：2秒抓住规律与定量结果。"""
    add_rect(slide, x, y, w, h, fill=C_RED_BG, line=C_RED_BORDER, line_pt=1.1, rounded=True, radius=0.08)
    add_rect(slide, x, y + 0.08, 0.08, h - 0.16, fill=C_RED, line=None)
    add_rich_textbox(
        slide, x + 0.18, y + 0.04, w - 0.28, h - 0.08,
        [(f"【{label}】", True, C_RED), (text, True, C_RED)],
        font_size=font_size, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.12, margin=0.01
    )


def add_picture_fit(slide, img_path: Path, x, y, max_w, max_h,
                    frame=True, caption=None, caption_size=16.0):
    cap_h = 0.34 if caption else 0.0
    box_h = max_h - cap_h
    pad = 0.05 if frame else 0.0
    if frame:
        add_rect(slide, x, y, max_w, box_h, fill=C_WHITE, line=C_BORDER, line_pt=0.9, rounded=True)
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
             bar_color=C_NAVY, title_color=C_NAVY, lead_color=C_RED,
             space_after=5, line_spacing=1.14):
    add_rect(slide, x, y, w, h, fill=fill, line=C_BORDER, line_pt=0.8, rounded=True)
    left_pad = 0.14
    if accent_bar:
        add_rect(slide, x, y + 0.09, 0.065, h - 0.18, fill=bar_color, line=None)
        left_pad = 0.18
    cur_y = y + 0.07
    if title:
        add_textbox(slide, x + left_pad, cur_y, w - left_pad - 0.10, 0.36, title,
                    font_size=title_size, bold=True, color=title_color, margin=0.01)
        cur_y += 0.37
    if body:
        add_textbox(slide, x + left_pad, cur_y, w - left_pad - 0.10, h - (cur_y - y) - 0.05, body,
                    font_size=body_size, color=C_INK, line_spacing=line_spacing, margin=0.01)
    if items:
        add_bullets(slide, x + left_pad, cur_y, w - left_pad - 0.10, h - (cur_y - y) - 0.05,
                    items, font_size=body_size, lead_color=lead_color,
                    space_after=space_after, line_spacing=line_spacing)


def add_formula_images(slide, keys, x, y, w, h, max_scale=1.6, gap=0.14, direction="row"):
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


def add_formula_box(slide, x, y, w, h, label, formulas, bar_color=C_NAVY,
                    max_scale=1.6, gap=0.12, direction="row", label_size=16.5):
    add_rect(slide, x, y, w, h, fill=C_WHITE, line=C_BORDER, line_pt=0.9, rounded=True)
    add_rect(slide, x, y + 0.08, 0.06, h - 0.16, fill=bar_color, line=None)
    add_textbox(slide, x + 0.15, y + 0.05, w - 0.22, 0.34, label,
                font_size=label_size, bold=True, color=C_NAVY_MID, margin=0.0)
    add_formula_images(slide, formulas, x + 0.15, y + 0.40, w - 0.24, h - 0.46,
                       max_scale=max_scale, gap=gap, direction=direction)


def add_kpi_card(slide, x, y, w, h, value, label, value_color=C_NAVY, fill=C_ICE, val_size=24):
    add_rect(slide, x, y, w, h, fill=fill, line=C_BORDER, line_pt=0.85, rounded=True)
    add_rect(slide, x + 0.14, y, w - 0.28, 0.05, fill=value_color, line=None)
    add_textbox(slide, x + 0.05, y + 0.08, w - 0.10, h * 0.50, value,
                font_size=val_size, bold=True, color=value_color, align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
    add_textbox(slide, x + 0.05, y + h * 0.56, w - 0.10, h * 0.38, label,
                font_size=16.0, bold=True, color=C_INK, align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE, margin=0.0)


def add_styled_table(slide, x, y, w, h, headers, rows, col_widths=None,
                     font_size=16.0, highlight_row=None, left_align_cols=(0,)):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    if col_widths:
        for ci, cw in enumerate(col_widths):
            tbl.columns[ci].width = Inches(cw)
    for ci, htxt in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_top = cell.margin_bottom = Inches(0.02)
        cell.margin_left = cell.margin_right = Inches(0.03)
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
        bg = C_RED_BG if is_hl else (C_WHITE if ri % 2 == 1 else C_ICE)
        for ci, val in enumerate(rdata):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.margin_left = cell.margin_right = Inches(0.03)
            set_cell_border(cell, "D2DEEE", "6350", ("bottom",))
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci in left_align_cols else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT_CN
            r.font.size = Pt(font_size)
            r.font.bold = is_hl or (ci == 0)
            r.font.color.rgb = C_RED if is_hl else C_INK
    return tbl_shape


def add_content_chrome(slide, sec_tag, title, page_num):
    set_slide_bg(slide, C_WHITE)
    add_rect(slide, 0, 0, SLIDE_W, 0.055, fill=C_NAVY, line=None)
    pill_w = max(1.85, len(sec_tag) * 0.16 + 0.34)
    add_rect(slide, 0.55, 0.15, pill_w, 0.30, fill=C_ICE_DARK, line=None, rounded=True)
    add_textbox(slide, 0.55, 0.15, pill_w, 0.30, sec_tag,
                font_size=12.0, bold=True, color=C_NAVY_MID,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(slide, 0.55, 0.48, 9.8, 0.48, title,
                font_size=24.0, bold=True, color=C_NAVY, align=PP_ALIGN.LEFT, margin=0.0)
    with Image.open(LOGO_COMPACT) as im:
        lw, lh = im.size
    th = 0.44
    tw = th * (lw / lh)
    slide.shapes.add_picture(str(LOGO_COMPACT), Inches(12.82 - tw), Inches(0.22),
                             width=Inches(tw), height=Inches(th))
    add_textbox(slide, 11.4, 7.12, 1.38, 0.28, f"{page_num:02d} / {TOTAL_SLIDES:02d}",
                font_size=11.0, color=C_MUTED, align=PP_ALIGN.RIGHT,
                font_name=FONT_EN, margin=0.0)


# =============================================================================
# 35 页答辩 PPT 构建
# =============================================================================
def build_ppt():
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    def new_slide():
        return prs.slides.add_slide(blank)

    # -------------------------------------------------------------------------
    # P01：封面（严格保留用户 12-28 13:07 手动排版与信息）
    # -------------------------------------------------------------------------
    s = new_slide()
    set_slide_bg(s, C_CANVAS_SOFT)
    add_rect(s, 0.77, 0.48, 11.80, 6.54, fill=C_WHITE, line=C_BORDER_STRONG, line_pt=1.0, rounded=True, radius=0.025)
    with Image.open(LOGO_COMPACT) as im:
        lw, lh = im.size
    th = 0.70
    tw = th * (lw / lh)
    s.shapes.add_picture(str(LOGO_COMPACT), Inches(CENTER_X - tw / 2.0), Inches(0.80), width=Inches(tw), height=Inches(th))
    add_rect(s, CENTER_X - 1.58, 1.66, 3.16, 0.38, fill=C_ICE_DARK, line=C_BORDER, line_pt=0.75, rounded=True, radius=0.45)
    add_textbox(s, CENTER_X - 1.58, 1.66, 3.16, 0.38, "本科毕业论文答辩汇报",
                font_size=16.5, bold=True, color=C_NAVY_MID, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(s, 1.00, 2.22, 11.33, 1.49, "短波外辐射源双照射源航迹关联\n融合方法研究",
                font_size=38.0, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.18, margin=0.0)
    add_textbox(s, 1.00, 3.82, 11.33, 0.68,
                "Research on Track Association and Fusion Method for Short-Wave\nExternal Radiation Sources with Dual Illuminators",
                font_size=16.0, color=C_MUTED, align=PP_ALIGN.CENTER, font_name=FONT_EN, line_spacing=1.16, margin=0.0)
    add_symmetric_divider(s, 4.68, half_span=3.10)
    add_rect(s, 2.47, 4.92, 8.40, 1.72, fill=C_ICE, line=C_BORDER, line_pt=0.85, rounded=True, radius=0.06)
    add_rect(s, 6.66, 5.16, 0.016, 1.24, fill=C_BORDER_STRONG, line=None)
    left_meta = [("答 辩 人：任　东", 5.08), ("学　  号：2023112696", 5.56), ("学　  院：未来技术学院", 6.04)]
    right_meta = [("指导教师：耿钧", 5.08), ("专　　业：电子信息工程", 5.56), ("答辩日期：2026 年 12 月 30 日", 6.04)]
    for txt, yy in left_meta:
        add_textbox(s, 3.00, yy, 3.30, 0.38, txt, font_size=16.0, bold=True, color=C_INK, margin=0.0)
    for txt, yy in right_meta:
        add_textbox(s, 7.09, yy, 3.45, 0.38, txt, font_size=16.0, bold=True, color=C_INK, margin=0.0)

    # -------------------------------------------------------------------------
    # P02：目  录（补齐“06 结论与研究展望”，清爽 2×3 卡片布局）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "CONTENTS", "目  录", 2)
    toc = [
        ("01", "研究背景与天波建模", "多目标分集核心问题 · 技术路线 · 场景构建", C_NAVY),
        ("02", "双照射源时空配准", "三参数联合标定 · Fisher 可辨识分析", C_NAVY_MID),
        ("03", "单源机动目标滤波", "民航巡航先验 · BA-IMM 双层滤波与消融", C_TEAL),
        ("04", "跨照射源航迹关联", "多目标关联挑战 · JLGA 全局关联与消融", C_NAVY_MID),
        ("05", "分布式融合与航迹接力", "相关误差融合选型 · 覆盖互补全链路验证", C_RED),
        ("06", "结论与研究展望", "主要研究结论 · 创新性成果 · 后续展望", C_NAVY),
    ]
    for idx, (num, title, sub, col) in enumerate(toc):
        col_i = idx // 3
        row_i = idx % 3
        cx = 0.65 + col_i * 6.18
        cy = 1.48 + row_i * 1.76
        add_rect(s, cx, cy, 5.85, 1.44, fill=C_ICE, line=C_BORDER, line_pt=0.9, rounded=True, radius=0.08)
        add_rect(s, cx, cy + 0.14, 0.08, 1.16, fill=col, line=None)
        add_rect(s, cx + 0.24, cy + 0.38, 0.72, 0.68, fill=col, line=None, rounded=True, radius=0.14)
        add_textbox(s, cx + 0.24, cy + 0.38, 0.72, 0.68, num,
                    font_size=20.0, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s, cx + 1.12, cy + 0.24, 4.55, 0.44, title,
                    font_size=20.0, bold=True, color=C_RED if num == "06" else C_NAVY, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_textbox(s, cx + 1.12, cy + 0.76, 4.55, 0.48, sub,
                    font_size=16.0, color=C_MUTED, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    # -------------------------------------------------------------------------
    # P03：研究背景与核心科学问题（按导师意见升级至多目标复杂场景 + (1)-(4) 亮红高亮）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "01  研究背景", "双照射源被动探测体制与核心科学问题", 3)
    add_picture_fit(s, PICS / "fig1_1_principle.png", 0.55, 1.10, 5.85, 3.85,
                    frame=True, caption="天波传播模式下短波外辐射源双照射源雷达示意图")
    add_card(
        s, 0.55, 5.10, 5.85, 1.88, title="研究对象与多源分集定位",
        items=[
            ("系统体制：", "天波传播短波外辐射源双照射源雷达（双发单收）。"),
            ("空间分集：", "共视互补提精度 + 异区视场接力。"),
        ],
        bar_color=C_NAVY, lead_color=C_NAVY, body_size=16.0
    )
    # 右上核心问题总纲（亮红高亮核心瓶颈与空间分集目标）
    add_rect(s, 6.65, 1.10, 6.13, 1.72, fill=C_RED_BG, line=C_RED_BORDER, line_pt=1.1, rounded=True, radius=0.06)
    add_rect(s, 6.65, 1.20, 0.08, 1.52, fill=C_RED, line=None)
    add_rich_textbox(
        s, 6.84, 1.16, 5.84, 1.60,
        [
            ("核心问题：", True, C_NAVY),
            ("面向", False, C_INK),
            ("多目标复杂空情", True, C_RED),
            ("，针对短波雷达", False, C_INK),
            ("系统偏差致定位精度低", True, C_RED),
            ("、", False, C_INK),
            ("单站观测能力弱", True, C_RED),
            ("等瓶颈，发挥被动雷达", False, C_INK),
            ("多照射源空间分集优势", True, C_RED),
            ("，通过", False, C_INK),
            ("配准、滤波与多源数据融合", True, C_RED),
            ("全面提升航迹性能。", False, C_INK),
        ],
        font_size=16.5, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.22, margin=0.02
    )
    # 右下 (1)-(4) 亮红高亮分解
    probs = [
        ("（1）定位精度低 → 多航迹联合时空配准", "电离层虚高与时基偏置非线性耦合，常值配准失效。"),
        ("（2）单站观测弱 → 有界自适应单源滤波", "粗量测、慢采样与高漏检致传统 IMM 滞后及协方差低估。"),
        ("（3）多目标匹配难 → 四维全局航迹关联", "窄共视下平行伴飞与密集交汇易引发跨源误关联。"),
        ("（4）误差相关受限 → 分布式融合与接力", "局部误差正相关不对称，需稳健融合并兼顾跨区接力。"),
    ]
    for i, (pt, pd) in enumerate(probs):
        yy = 2.98 + i * 1.02
        add_rect(s, 6.65, yy, 6.13, 0.92, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True, radius=0.08)
        add_rect(s, 6.65, yy + 0.10, 0.07, 0.72, fill=C_RED, line=None)
        add_textbox(s, 6.84, yy + 0.06, 5.85, 0.36, pt, font_size=16.5, bold=True, color=C_RED, margin=0.0)
        add_textbox(s, 6.84, yy + 0.44, 5.85, 0.42, pd, font_size=16.0, color=C_INK, margin=0.0)

    # -------------------------------------------------------------------------
    # P04：主要研究内容与整体技术路线（全幅原生高清大字矢量路线图，彻底告别模糊小字图）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "01  技术路线", "主要研究内容与整体技术路线", 4)
    # 顶部总目标横幅
    add_rect(s, 0.55, 1.08, 12.23, 0.56, fill=C_NAVY, line=None, rounded=True, radius=0.14)
    add_textbox(s, 0.55, 1.08, 12.23, 0.56,
                "主线：多目标复杂场景下天波双照射源“时空配准 → 单源滤波 → 跨源关联 → 融合接力”全链路体系",
                font_size=17.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    # 四大横向递进模块（宽屏大字 >= 16 pt）
    stages = [
        ("第一层 · 底座", "天波建模与场景构建", C_NAVY_MID, [
            "双发单收天波量测建模",
            "实测 ADS-B 驱动真值",
            "近共视+覆盖互补构型",
        ], "第 2 章"),
        ("第二层 · 配准", "三参数联合时空配准", C_RED, [
            "虚高/距离/方位联合估计",
            "Fisher 宽跨度可辨识",
            "重解算统一两链路基准",
        ], "第 3 章"),
        ("第三层 · 滤波", "BA-IMM 单源滤波", C_TEAL, [
            "民航五锚点+CTMC 转移",
            "阻尼动态期望模态 EMA",
            "有界协方差放大 [1,4]",
        ], "第 4 章"),
        ("第四层 · 融合", "JLGA 关联与分布融合", C_RED, [
            "四维似然+二分图指派",
            "匹配可靠性双门限防误",
            "SCC/FCI 融合与接力",
        ], "第 5–6 章"),
    ]
    cw = 2.86
    gap = 0.26
    for idx, (tag, head, col, bullets, chap) in enumerate(stages):
        cx = 0.55 + idx * (cw + gap)
        cy = 1.88
        ch = 4.18
        add_rect(s, cx, cy, cw, ch, fill=C_ICE, line=col, line_pt=1.6, rounded=True, radius=0.06)
        add_rect(s, cx, cy, cw, 0.44, fill=col, line=None, rounded=False)
        add_textbox(s, cx, cy, cw, 0.44, f"{tag}（{chap}）", font_size=16.0, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_textbox(s, cx + 0.12, cy + 0.56, cw - 0.24, 0.48, head, font_size=17.5, bold=True, color=col,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_bullets(s, cx + 0.12, cy + 1.18, cw - 0.24, 2.80, bullets,
                    font_size=16.0, lead_color=col, space_after=12, line_spacing=1.22)
        if idx < 3:
            add_textbox(s, cx + cw + 0.01, cy + 1.85, gap - 0.02, 0.50, "➔",
                        font_size=22.0, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_conclusion_bar(
        s, "四层递进闭环：前端先校直时空基准并输出一致协方差，后端发挥多照射源空间分集实现共视提精与互补延长。",
        label="总体闭环", y=6.28, h=0.68
    )

    # -------------------------------------------------------------------------
    # P05：天波双基地量测模型与参数设定（精简文字 + 标红关键假设）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "01  量测建模", "天波双基地量测模型与参数设定", 5)
    add_picture_fit(s, get_fig("fig2_2_group_range.png"), 0.55, 1.10, 5.55, 3.65,
                    frame=True, caption="单跳天波反射与双基地群距离几何")
    add_card(
        s, 0.55, 4.92, 5.55, 2.06, title="关键建模特征",
        items=[
            ("非线性耦合：", "虚高 h 以平方根耦合于两段斜距。"),
            ("分别独立建模：", "异频双源原始量测噪声与偏置独立建模。"),
        ],
        bar_color=C_RED, lead_color=C_RED, body_size=16.0
    )
    add_formula_box(s, 6.32, 1.10, 6.46, 1.24, "1. 含虚高与同步偏置的群距离方程", "eq3_3_range_obs", bar_color=C_NAVY, max_scale=1.55)
    add_formula_box(s, 6.32, 2.46, 6.46, 1.38, "2. 双基地多普勒速度量测方程", "eq2_5_doppler", bar_color=C_NAVY_MID, max_scale=1.25)
    add_styled_table(
        s, 6.32, 3.98, 6.46, 3.00,
        ["关键参数", "链路 1（强）", "链路 2（弱）"],
        [
            ["测距 / 测角噪声", "10 km / 1.0°", "20 km / 1.5°"],
            ["多普勒 / 采样周期", "2 m/s · 30 s", "4 m/s · 30 s"],
            ["检测概率 / 虚高", "0.60 / 320 km", "0.60 / 320 km"],
            ["预设距离 / 角偏置", "+20 km / -3.0°", "-15 km / +3.5°"],
            ["单帧地面定位误差", "~25–35 km", "~45–60 km"],
        ],
        col_widths=[2.36, 2.05, 2.05], font_size=16.0, highlight_row=4
    )

    # -------------------------------------------------------------------------
    # P06：双照射源布设构型与数据驱动场景（放大重绘地图 + 亮红结论条）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "01  布设与场景", "双照射源布设构型与数据驱动场景", 6)
    add_picture_fit(s, get_fig("fig2_1_layout.png"), 0.55, 1.08, 7.65, 3.32,
                    frame=True, caption="（a）近共视宽波束构型；（b）覆盖互补双波束构型")
    add_card(
        s, 8.40, 1.08, 4.38, 3.00, title="实测 ADS-B 驱动原则",
        items=[
            ("实测真值：", "民航航迹驱动，贴近真实空情。"),
            ("口径统一：", "大圆弧长统一覆盖与反演。"),
            ("严格防泄漏：", "按时段切分标校集与测试集。"),
        ],
        bar_color=C_NAVY, lead_color=C_RED, body_size=16.0, space_after=8
    )
    add_styled_table(
        s, 0.55, 4.50, 12.23, 1.72,
        ["布设参数", "近共视布设（第 6 章融合对比）", "覆盖互补布设（第 3–6 章主场景）"],
        [
            ["共用接收站 / 基线", "105.25°E, 30.15°N · 基线约 399 km", "92.50°E, 31.45°N · 基线 379 / 433 km"],
            ["接收波束与共视带", "共用 45° 宽波束 · 近似全共视", "南北双 15° 波束 · 共视带 142 km / 并集 604 km"],
        ],
        col_widths=[2.65, 4.79, 4.79], font_size=16.0
    )
    add_conclusion_bar(
        s, "双构型分工清晰：近共视构型纯净对比融合准则，覆盖互补构型用于全链路配准、关联与接力验证。",
        label="场景设计", y=6.34, h=0.64
    )

    # -------------------------------------------------------------------------
    # P07：覆盖互补主场景空间分布特征（删冗余卡片、拉高双图 + 亮红结论）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "01  主场景统计", "覆盖互补主场景空间分布特征", 7)
    kpis = [
        ("57 条 / 63 段", "实测 ADS-B 航迹", C_NAVY),
        ("5 100 帧", "有效覆盖目标帧", C_NAVY_MID),
        ("+64.1% / +53.8%", "并集覆盖扩展率", C_RED),
        ("142 / 604 km", "共视带 / 并集跨度", C_TEAL),
    ]
    for i, (v, lb, col) in enumerate(kpis):
        add_kpi_card(s, 0.55 + i * 3.10, 1.06, 2.93, 0.96, v, lb, value_color=col, val_size=21)
    add_picture_fit(s, get_fig("fig2_3_density.png"), 0.55, 2.14, 6.45, 4.08,
                    frame=True, caption="（a）有效覆盖区构成与双源并集扩展统计")
    add_picture_fit(s, get_fig("fig2_4_tracks.png"), 7.18, 2.14, 5.60, 4.08,
                    frame=True, caption="（b）实测航迹空间分段（蓝链1 / 绿链2 / 紫共视）")
    add_conclusion_bar(
        s, "单源互补区占 74.1%、共视区占 25.9%，并集覆盖较单链路扩展 53.8%–64.1%，模型能准确刻画双源共视与异区接力场景。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P08：三参数联合时空配准模型（重制大字粗框流程图 + 精简右侧公式 + 亮红结论）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "02  时空配准", "三参数联合时空配准模型", 8)
    add_picture_fit(s, get_fig("fig3_registration_flow.png"), 0.55, 1.08, 6.65, 3.60,
                    frame=True, caption="多航迹三参数联合配准与双基地重解算流程")
    add_card(
        s, 0.55, 4.82, 6.65, 1.38, title="两类时间误差解耦",
        items=[
            ("已知采样差：", "局部航迹因果外推对齐至统一时刻。"),
            ("未知时基残差：", "折算同步距离偏置，与虚高/方位联立估计。"),
        ],
        bar_color=C_NAVY, lead_color=C_RED, body_size=16.0, space_after=4
    )
    add_formula_box(s, 7.40, 1.08, 5.38, 1.66, "1. 多航迹加权非线性最小二乘", "eq3_5_cost", bar_color=C_NAVY, max_scale=1.45)
    add_formula_box(s, 7.40, 2.88, 5.38, 1.34, "2. 有界 Logistic 映射与 LM 求解", "eq3_6_logistic", bar_color=C_NAVY_MID, max_scale=1.45)
    add_card(
        s, 7.40, 4.36, 5.38, 1.84, title="为何常规常值配准失效？",
        items=[
            ("非线性斜距耦合：", "虚高偏差引起的距离误差随斜距明显变化。"),
            ("近远距差超 2 倍：", "固定经纬度平移无法兼顾远近目标。"),
        ],
        bar_color=C_RED, lead_color=C_RED, body_size=16.0, space_after=6
    )
    add_conclusion_bar(
        s, "联合估计虚高、距离偏置与方位偏差三参数，同步消除传播模型失配与设备系统偏差，建立双源公共空间基准。",
        label="建模结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P09（原 P09 拆页 1/2）：群距离虚高灵敏度衰减与共线机理
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "02  可辨识分析", "群距离虚高灵敏度衰减与共线机理", 9)
    add_picture_fit(s, get_fig("fig3_sensitivity.png"), 0.55, 1.08, 8.20, 5.08,
                    frame=True, caption="群距离对等效虚高的偏导灵敏度随地面距离变化曲线")
    add_formula_box(s, 8.95, 1.08, 3.83, 2.00, "距离子块 Fisher 信息矩阵", "eq3_10_fisher", bar_color=C_NAVY, max_scale=1.55)
    add_card(
        s, 8.95, 3.24, 3.83, 2.60, title="参数共线机理剖析",
        items=[
            ("随距离递减：", "300→1900 km 灵敏度由 3.5+ 降至 1.2。"),
            ("单距共线退化：", "等距航迹灵敏度近似常数，矩阵奇异。"),
            ("分离前提：", "必须具备足够大的灵敏度方差。"),
        ],
        bar_color=C_RED, lead_color=C_RED, body_size=16.0, space_after=8
    )
    add_conclusion_bar(
        s, "群距离对虚高的灵敏度随目标地面距离增加而单调递减（近远距相差超 2 倍），单距离航迹存在虚高与距离偏置共线不可辨识。",
        label="规律结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P10（原 P09 拆页 2/2）：参数估计 CRLB 下界与多航迹标校准则
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "02  可辨识分析", "参数估计下界与多航迹标校准则", 10)
    add_picture_fit(s, get_fig("fig3_1_crlb_vs_n.png"), 0.55, 1.08, 8.15, 5.08,
                    frame=True, caption="几何放大因子 α 与距离偏置估计下界 CRLB 变化规律")
    add_formula_box(s, 8.90, 1.08, 3.88, 1.98, "CRLB 下界与几何放大因子 α",
                    ["eq3_12_crlb", "eq3_13_alpha"], bar_color=C_RED, max_scale=1.18, direction="col", gap=0.10)
    add_card(
        s, 8.90, 3.22, 3.88, 2.62, title="多航迹标校三原则",
        items=[
            ("宽距离跨度：", "联合 1100–2000 km 远近航迹。"),
            ("消除共线：", "纳入南北大跨度穿越航路。"),
            ("短窗并发：", "兼顾样本积累与电离层平稳。"),
        ],
        bar_color=C_NAVY, lead_color=C_RED, body_size=16.0, space_after=8
    )
    add_conclusion_bar(
        s, "几何放大因子 α 随灵敏度变异系数 CV(s) 增加而显著递减；联合宽距离跨度多航迹标校可大幅压低估计误差下界。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P11（原 P10 拆页 1/2）：三参数联合配准精度验证
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "02  配准验证", "三参数联合配准精度验证", 11)
    add_picture_fit(s, get_fig("fig3_registration_demo.png"), 0.55, 1.08, 6.25, 5.08,
                    frame=True, caption="77 帧转弯民航航迹配准前后对比（RMSE 93.1 → 31.5 km）")
    add_styled_table(
        s, 7.00, 1.12, 5.78, 2.68,
        ["参数", "真值(1/2)", "链路 1 估计±std", "链路 2 估计±std"],
        [
            ["虚高 h / km", "320 / 320", "320.32 ± 1.05", "320.19 ± 1.55"],
            ["距离 ΔR / km", "+20 / -15", "19.55 ± 1.47", "-15.34 ± 2.11"],
            ["方位 Δθ / °", "-3.0 / +3.5", "-3.00 ± 0.02", "3.50 ± 0.02"],
        ],
        col_widths=[1.48, 1.24, 1.53, 1.53], font_size=16.0
    )
    add_card(
        s, 7.00, 3.92, 5.78, 2.02, title="50 种子统计精度分析",
        items=[
            ("估计无偏：", "双链路三参数均值均收敛至真值附近。"),
            ("逼近下界：", "标准差达 CRLB 下界 0.99–1.14 倍。"),
            ("错位消除：", "转弯航迹定位 RMSE 降幅达 66.2%。"),
        ],
        bar_color=C_TEAL, lead_color=C_RED, body_size=16.0, space_after=6
    )
    add_conclusion_bar(
        s, "双链路三参数估计无偏且标准差接近 CRLB 下界，系统性错位得到有效校正，转弯航迹定位 RMSE 由 93.1 km 降至 31.5 km。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P12（原 P10 拆页 2/2）：虚高标称失配向后端融合的传导抑制
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "02  配准验证", "虚高标称失配向后端融合的传导抑制", 12)
    add_picture_fit(s, get_fig("fig3_2_e7_mismatch.png"), 0.55, 1.08, 12.23, 5.06,
                    frame=True, caption="50 种子下初始虚高失配对后端双源融合增益与定位误差的传导效应")
    add_conclusion_bar(
        s, "未配准时融合误差随初始虚高失配增加而明显上升（增益由 12.7% 降至 3.3%）；引入联合配准后误差基本保持平稳，有效抑制前端失配传导。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P13（原 P11 拆页 1/2）：单源机动目标滤波挑战与验证场景
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "03  滤波挑战", "单源机动目标滤波挑战与验证场景", 13)
    add_card(
        s, 0.55, 1.06, 6.00, 1.56, title="挑战一：慢采样高漏检致先验失配",
        body="30 s 采样周期与 40% 随机漏检并存，传统 IMM 固定经验转弯网格与一步转移矩阵无法适配变间隔观测。",
        bar_color=C_RED, title_color=C_RED, body_size=16.0
    )
    add_card(
        s, 6.78, 1.06, 6.00, 1.56, title="挑战二：粗量测与机动致协方差低估",
        body="单帧定位误差达 25–60 km，常规 UKF 机动段预测协方差严重偏小，导致下游跨源关联拒真、融合失真。",
        bar_color=C_RED, title_color=C_RED, body_size=16.0
    )
    add_picture_fit(s, get_fig("fig4_0_scenarios.png"), 0.55, 2.76, 12.23, 3.44,
                    frame=True, caption="7 类单源机动滤波测试集：（a）受控仿真 S1–S3；（b）实测民航 ADS-B A1–A4")
    add_conclusion_bar(
        s, "测试集覆盖匀速、多段 S 弯、强机动与实测民航，全面检验高漏检粗量测下的精度与一致性。",
        label="场景覆盖", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P14（原 P11 拆页 2/2）：BA-IMM 双层协同滤波架构（全幅重制大字框图）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "03  滤波架构", "BA-IMM 双层协同滤波架构", 14)
    add_picture_fit(s, get_fig("fig4_1_baimm_structure.png"), 0.55, 1.08, 12.23, 5.08,
                    frame=True, caption="有界自适应交互式多模型（BA-IMM）双层解耦架构")
    add_conclusion_bar(
        s, "双层解耦设计：上层通过“民航五锚点 + CTMC + 动态期望模态”克服先验失配，下层通过“有界协方差放大”校准协方差低估。",
        label="方案核心", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P15（原 P12）：民航巡航先验统计与跨步转移特性（全宽放大填白）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "03  运动先验", "民航巡航先验统计与跨步转移特性", 15)
    add_picture_fit(s, get_fig("fig4_2_adsb_prior.png"), 0.55, 1.08, 12.23, 5.06,
                    frame=True, caption="（a）实测民航转弯率分布与对称五锚点标定；（b）连续时间生成元 G₆ 跨漏检步长自保持概率")
    add_conclusion_bar(
        s, "实测转弯率呈缓转密集、快转长尾特征，转动模态自保持概率随漏检间隔 Δt 增加而平滑递减；该先验模型能准确刻画高漏检民航机动规律。",
        label="统计结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P16（原 P13）：BA-IMM 核心算法与自适应更新机理（精简短语 + 标红重点）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "03  滤波机理", "BA-IMM 核心算法与自适应更新机理", 16)
    cols = [
        ("上层①：五锚点 + CTMC", "eq4_7_ctmc", C_NAVY, [
            ("数据标定：", "对称五锚点 {0, ±0.22, ±0.85} °/s。"),
            ("跨步一致：", "矩阵指数统一适配任意漏检间隔。"),
            ("防过拟合：", "免除短航迹在线转移矩阵辨识。"),
        ]),
        ("上层②：动态期望模态 EMA", "eq4_6_ema", C_NAVY_MID, [
            ("连续逼近：", "第 6 缓冲模态追踪连续转弯率。"),
            ("阻尼收缩：", "引入 λ₀，直飞拉回零点防误切模。"),
            ("转弯响应：", "转弯段可连续跟踪实际角速度变化。"),
        ]),
        ("下层③：有界协方差调整", "eq4_14_cov_inflation", C_RED, [
            ("标量膨胀：", "基于后验残差温和放大预测协方差。"),
            ("有界约束：", "缩放因子限制在 [1, 4]，避免无界发散。"),
            ("保持正定：", "保障输出协方差一致且数值稳定。"),
        ]),
    ]
    for i, (head, fkey, col, bullets) in enumerate(cols):
        cx = 0.55 + i * 4.16
        add_rect(s, cx, 1.12, 3.92, 5.02, fill=C_ICE, line=C_BORDER, line_pt=0.9, rounded=True)
        add_rect(s, cx, 1.20, 0.07, 4.86, fill=col, line=None)
        add_textbox(s, cx + 0.16, 1.22, 3.66, 0.42, head, font_size=17.5, bold=True, color=col, margin=0.0)
        add_rect(s, cx + 0.16, 1.74, 3.64, 1.48, fill=C_WHITE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_formula_images(s, fkey, cx + 0.22, 1.80, 3.52, 1.36, max_scale=1.55)
        add_bullets(s, cx + 0.16, 3.38, 3.64, 2.66, bullets, font_size=16.0, lead_color=col, space_after=8, line_spacing=1.18)
    add_conclusion_bar(
        s, "上层通过统计先验与阻尼 EMA 改善漏检及转弯模型失配，下层通过有界协方差放大改善预测协方差低估。",
        label="机理总结", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P17（原 P14）：单源滤波算法精度与一致性评估（拉高对比图 + 亮红结论）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "03  滤波对比", "单源滤波算法精度与一致性评估", 17)
    add_picture_fit(s, get_fig("fig4_3_sota_compare.png"), 0.55, 1.06, 8.20, 3.04,
                    frame=True, caption="7 类场景 × 50 种子下 9 种滤波算法双链路精度与 95% 覆盖率对比")
    add_styled_table(
        s, 0.55, 4.20, 8.20, 1.96,
        ["代表算法", "链1 RMSE", "链1 NIS", "链1 95%", "链2 RMSE"],
        [
            ["CV-UKF", "16.38 km", "5.49", "88.2%", "22.19 km"],
            ["Std-IMM", "16.07 km", "4.49", "90.6%", "22.07 km"],
            ["VB / SAFE-IMM", "15.66 / 15.80", "2.56 / 4.50", "90.2/91.7%", "22.00 / 21.84"],
            ["BA-IMM（本文）", "15.51 km", "3.20", "93.1%", "21.71 km"],
        ],
        col_widths=[2.15, 1.55, 1.45, 1.60, 1.45], font_size=16.0, highlight_row=3
    )
    add_kpi_card(s, 8.95, 1.06, 3.83, 1.12, "15.51 / 21.71 km", "双链路定位 RMSE 均居第一", value_color=C_RED, fill=C_RED_BG, val_size=22)
    add_kpi_card(s, 8.95, 2.30, 3.83, 1.12, "93.1% / 94.3%", "95% 误差椭圆覆盖率最优", value_color=C_TEAL, val_size=22)
    add_kpi_card(s, 8.95, 3.54, 3.83, 1.12, "3.20 / 3.12", "NIS 最贴近三维理论值 3.0", value_color=C_NAVY, val_size=22)
    add_card(
        s, 8.95, 4.78, 3.83, 1.42, title="基线算法局限",
        items=[
            ("ATPM：", "短航迹粗噪声易过拟合。"),
            ("VB/SAFE：", "协方差易失真。"),
        ],
        bar_color=C_NAVY_MID, lead_color=C_NAVY, body_size=16.0, space_after=4
    )
    add_conclusion_bar(
        s, "在本文 7 类场景 50 种子条件下，BA-IMM 双链路定位 RMSE 最低（p < 10⁻⁶），且 95% 椭圆覆盖率与 NIS 更接近理论值。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P18（原 P15）：BA-IMM 典型航迹跟踪与模态演化（全幅大图 + 底部亮红结论）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "03  典型示例", "BA-IMM 典型航迹跟踪与模态演化", 18)
    add_picture_fit(s, get_fig("fig4_4_tracking_demo.png"), 0.55, 1.06, 12.23, 5.14, frame=True)
    add_conclusion_bar(
        s, "直飞段匀速模态概率保持在 0.90 以上、未出现误切模，转弯段及时切换；在连续漏检与较大观测误差下，BA-IMM 降低了瞬时误差峰值。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P19（原 P16 去重）：BA-IMM 关键模块消融实验（删重复图、放大消融三子图）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "03  消融实验", "BA-IMM 关键模块消融实验", 19)
    add_picture_fit(s, get_fig("fig4_3b_ablation.png"), 0.55, 1.08, 12.23, 3.06,
                    frame=True, caption="逐步引入各改进模块对双链路定位 RMSE 与 95% 误差椭圆覆盖率的改善趋势")
    add_styled_table(
        s, 0.55, 4.28, 7.65, 1.92,
        ["消融配置", "链1 RMSE", "链2 RMSE", "链2 95%覆盖"],
        [
            ["A0 五模型基准", "16.20 km", "22.31 km", "90.7%"],
            ["A1 +有界协方差调整", "15.79 km", "21.99 km", "93.5%"],
            ["A2 +六模型缓冲", "15.67 km", "21.85 km", "93.8%"],
            ["A3 完整 BA-IMM (+EMA)", "15.51 km", "21.71 km", "94.3%"],
        ],
        col_widths=[2.85, 1.55, 1.55, 1.70], font_size=16.0, highlight_row=3
    )
    add_card(
        s, 8.40, 4.28, 4.38, 1.92, title="模块贡献拆解",
        items=[
            ("有界调整 (A1)：", "链路 2 覆盖率提升 2.8%，对一致性贡献最大。"),
            ("动态模态 (A3)：", "误差进一步单调递减 (p<10⁻⁴)。"),
        ],
        bar_color=C_RED, lead_color=C_RED, body_size=16.0, space_after=8
    )
    add_conclusion_bar(
        s, "定位误差随改进模块叠加呈单调递减、覆盖率单调递增；下层有界调整主导一致性修复，上层期望模态持续提升机动精度。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P20（新增第 4 部分开篇挑战页）：多目标复杂场景下跨照射源航迹关联挑战
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "04  关联挑战", "多目标复杂场景下跨照射源航迹关联挑战", 20)
    add_picture_fit(s, get_fig("ch5_challenge_scenarios.png"), 0.55, 1.08, 7.60, 5.06,
                    frame=True, caption="窄共视带高并发多目标竞争（S4）与近距平行/交叉匹配歧义（S2 / S3）")
    challs = [
        ("挑战①：窄共视带与粗量测重叠", "共视带仅 142 km（十余帧），15–25 km 定位波动致邻近目标误差椭圆重叠。"),
        ("挑战②：平行伴飞与异向交叉歧义", "二维位置门限无法分辨交叉航向，近距平行（17.2 km）易产生随机证据漂移。"),
        ("挑战③：贪心抢占与早确认误配", "高并发下序贯匹配易引发连环错配，固定单门限难以兼顾快确认与误配控制。"),
    ]
    for i, (ct, cb) in enumerate(challs):
        yy = 1.08 + i * 1.68
        add_card(s, 8.35, yy, 4.43, 1.54, title=ct, body=cb,
                 bar_color=C_RED, title_color=C_RED, body_size=16.0, line_spacing=1.15)
    add_conclusion_bar(
        s, "针对多目标复杂场景上述三大瓶颈，亟需融合“四维状态似然、跨帧全局指派与竞争可靠性双门限”的在线关联框架（JLGA）。",
        label="问题引出", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P21（原 P17 / 页脚 16）：跨照射源航迹关联框架与在线流程（重制大字流程图）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "04  关联架构", "跨照射源航迹关联框架与在线流程", 21)
    add_picture_fit(s, get_fig("fig5_1_jlga_flow.png"), 0.55, 1.08, 8.40, 5.08,
                    frame=True, caption="JLGA 四维联合似然全局在线关联与航迹生命周期管理流程")
    sols = [
        ("应对交叉重叠 → 四维似然", "联合位置与速度状态及协方差，同步分辨空间邻近与异向交叉。"),
        ("抑制漂移抢占 → 全局指派", "折扣截断累积抑伴飞漂移，正得分二分图求全局 1 对 1 最优。"),
        ("控制早确认 → 可靠性双门限", "孤立目标快确认、竞争目标高门限核验，统一管理双源绑定与合并。"),
    ]
    for i, (st, sb) in enumerate(sols):
        yy = 1.08 + i * 1.68
        add_card(s, 9.12, yy, 3.66, 1.54, title=st, body=sb,
                 bar_color=C_RED if i == 2 else C_NAVY, title_color=C_RED if i == 2 else C_NAVY, body_size=16.0)
    add_conclusion_bar(
        s, "JLGA 构成“四维判别 → 跨帧累积 → 全局指派 → 双门限确认/暂态保持”在线流程，有效降低高并发场景下的错误关联。",
        label="方案核心", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P22（原 P18）：JLGA 核心模型与匹配可靠性判别（精简标红）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "04  关联机理", "JLGA 核心模型与匹配可靠性判别", 22)
    chain = [
        ("① 四维似然", "单帧分辨交叉", C_NAVY),
        ("② 折扣累积", "利用时间连续", C_NAVY_MID),
        ("③ 全局指派", "消除贪心冲突", C_TEAL),
        ("④ 双门限判别", "控制竞争误配", C_RED),
    ]
    for i, (t1, t2, col) in enumerate(chain):
        bx = 0.55 + i * 3.12
        add_rect(s, bx, 1.08, 2.86, 0.72, fill=C_ICE, line=col, line_pt=1.3, rounded=True, radius=0.10)
        add_rect(s, bx, 1.08, 2.86, 0.06, fill=col, line=None)
        add_textbox(s, bx, 1.15, 2.86, 0.30, t1, font_size=16.5, bold=True, color=col, align=PP_ALIGN.CENTER, margin=0.0)
        add_textbox(s, bx, 1.44, 2.86, 0.30, t2, font_size=16.0, color=C_INK, align=PP_ALIGN.CENTER, margin=0.0)
        if i < 3:
            add_textbox(s, bx + 2.86, 1.18, 0.26, 0.48, "→", font_size=20.0, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    mods = [
        (0.55, 1.96, "① 速度正则化四维联合似然比", "eq5_3_llr", "联合位置速度与协方差，容忍转弯滞后并拆开交叉目标。", C_NAVY),
        (6.82, 1.96, "② 折扣截断序贯证据累积", "eq5_4_sprt", "遗忘因子抑伴飞随机漂移，下截断防起始坏点拖慢确认。", C_NAVY_MID),
        (0.55, 4.18, "③ 正得分二分图全局指派", "eq5_5_assign", "在正得分自由候选上求全局最大匹配，消除贪心连环抢占。", C_TEAL),
        (6.82, 4.18, "④ 匹配可靠性判别与双门限", "eq5_6_margin", "按排除配对前后的全局分差判别竞争：孤立低门限确认，竞争高门限核验。", C_RED),
    ]
    for mx, my, head, fkey, desc, col in mods:
        add_rect(s, mx, my, 5.96, 2.04, fill=C_ICE, line=C_BORDER, line_pt=0.85, rounded=True)
        add_rect(s, mx, my + 0.08, 0.07, 1.88, fill=col, line=None)
        add_textbox(s, mx + 0.16, my + 0.06, 5.70, 0.36, head, font_size=16.5, bold=True, color=col, margin=0.0)
        add_rect(s, mx + 0.16, my + 0.46, 5.68, 0.84, fill=C_WHITE, line=C_BORDER, line_pt=0.75, rounded=True)
        add_formula_images(s, fkey, mx + 0.24, my + 0.50, 5.52, 0.76, max_scale=1.55)
        add_textbox(s, mx + 0.16, my + 1.38, 5.68, 0.58, desc, font_size=16.0, color=C_INK, margin=0.0)
    add_conclusion_bar(
        s, "四步环节依次完成单帧状态判别、跨帧证据累积、多目标全局指派与竞争可靠性双门限核验。",
        label="核心优势", y=6.36, h=0.64
    )

    # -------------------------------------------------------------------------
    # P23（原 P19）：多场景航迹关联性能综合评估（放大柱状图 + 精简表 + 亮红结论）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "04  关联评估", "多场景航迹关联性能综合评估", 23)
    add_picture_fit(s, get_fig("fig5_2_method_compare.png"), 0.55, 1.08, 7.15, 5.08,
                    frame=True, caption="四类多目标场景 × 50 种子下五种关联方法查准/查全率与加权代价对比")
    add_styled_table(
        s, 7.90, 1.12, 4.88, 2.74,
        ["场景", "最优基线(误/C)", "JLGA(误/C)", "代价降幅"],
        [
            ["S1 常规", "0.54 / 5.02", "0.08 / 2.38", "-52.6%"],
            ["S2 平行", "0.04 / 0.34", "0.00 / 0.14", "-58.8%"],
            ["S3 交汇", "0.38 / 2.54", "0.00 / 0.10", "-96.1%"],
            ["S4 并发", "4.22 / 30.34", "0.62 / 11.66", "-61.6%"],
        ],
        col_widths=[1.12, 1.44, 1.30, 1.02], font_size=16.0, highlight_row=3
    )
    add_card(
        s, 7.90, 4.06, 4.88, 1.88, title="延迟与抗误配权衡",
        items=[
            ("极低延迟代价：", "S4 仅多约 0.87 帧确认延迟（<30 s）。"),
            ("降低误关联：", "高并发误关联由 4.22 对降至 0.62 对。"),
        ],
        bar_color=C_RED, lead_color=C_RED, body_size=16.0, space_after=8
    )
    add_conclusion_bar(
        s, "JLGA 在四类多目标场景下加权关联代价较最优基线降低 52.6%–96.1%；近距平行（S2）与密集交汇（S3）50 种子实现零误关联。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P24（原 P20）：真实高并发航迹关联对比（全幅放大盘旋大图 + 底部亮红结论）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "04  典型案例", "真实高并发航迹关联对比（S4 盘旋案例）", 24)
    add_picture_fit(s, get_fig("fig5_4_tracking_demo.png"), 0.55, 1.06, 12.23, 5.14, frame=True)
    add_conclusion_bar(
        s, "高并发盘旋交会段，传统双门限将邻近目标错误关联，致融合航迹偏离超 90 km；JLGA 避免了交叉段误确认，出弯后正确完成同源关联。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P25（原 P21 去重）：JLGA 关键模块消融实验（删重复图、大幅放大消融图）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "04  消融实验", "JLGA 关键模块消融实验", 25)
    add_picture_fit(s, get_fig("fig5_3_decompose.png"), 0.55, 1.08, 7.25, 5.08,
                    frame=True, caption="各模块逐步叠加对 S2/S3 代价及 S4 高并发误关联的抑制效应")
    add_styled_table(
        s, 8.00, 1.12, 4.78, 2.74,
        ["消融配置", "S3 误", "S4 误", "S4 查准"],
        [
            ["A0 双门限基线", "0.36", "4.30", "91.57%"],
            ["A1 +4D似然折扣", "0.10", "5.52", "89.94%"],
            ["A2 +全局指派", "0.08", "5.38", "90.20%"],
            ["A3 +可靠性判别", "0.00", "0.62", "98.73%"],
        ],
        col_widths=[1.88, 0.88, 0.88, 1.14], font_size=16.0, highlight_row=3
    )
    add_card(
        s, 8.00, 4.06, 4.78, 1.88, title="消融关键发现",
        items=[
            ("A1+A2 针对交叉：", "S3 密集交汇误关联由 0.36 降至 0.08。"),
            ("A3 针对高并发：", "可靠性双门限将 S4 误关联由 5.38 降至 0.62。"),
        ],
        bar_color=C_RED, lead_color=C_RED, body_size=16.0, space_after=8
    )
    add_conclusion_bar(
        s, "高并发密集场景下仅靠固定门限易提前误确认；引入匹配可靠性双门限（A3）后，S4 误关联降低 88.5%，查准率达到 98.73%。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P26（原 P22 解耦）：相关误差来源与分布式融合收益边界（清爽无小图拥挤）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  融合机理", "相关误差来源与分布式融合收益边界", 26)
    add_formula_box(s, 0.55, 1.10, 12.23, 1.72, "逆方差加权融合方差与非负收益理论边界",
                    ["eq6_10_scc_var", "eq6_11_gain_bound"], bar_color=C_RED, max_scale=1.75, gap=0.55)
    add_card(
        s, 0.55, 3.04, 5.95, 3.06, title="为何量测独立仍致局部估计正相关？",
        items=[
            ("共同机动源：", "双链路观测同一机动飞机，共享同向过程噪声与模型失配。"),
            ("实测相关性：", "滤波后局部误差呈现低中度正相关（ρₚ ≈ 0.16–0.26）。"),
            ("负增益机理：", "精度不对称（如 k=2）且 ρ > 0.31 时，弱链路同向误差拉偏融合。"),
        ],
        bar_color=C_NAVY, lead_color=C_RED, body_size=16.0, space_after=10
    )
    add_card(
        s, 6.80, 3.04, 5.98, 3.06, title="共视提精与互补接力严格解耦评价",
        items=[
            ("近共视场景（6.5 节）：", "45° 宽波束近似全共视，纯粹对比四种融合算法精度与一致性。"),
            ("覆盖互补场景（6.6 节）：", "南北双 15° 波束，独立核算共视段融合提精与跨视场航迹延长。"),
            ("评价基准：", "以较优强站链路 1 为参照，兼顾 RMSE 增益与 95% 椭圆覆盖率。"),
        ],
        bar_color=C_TEAL, lead_color=C_NAVY, body_size=16.0, space_after=10
    )
    add_conclusion_bar(
        s, "分布式融合方差随站间误差正相关性增强而劣化，超越收益边界将出现负增益；因此必须按实测相关性等级优选融合准则。",
        label="机理结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P27（原 P23）：典型分布式航迹融合准则对比（放大公式 + 精简表）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  融合准则", "典型分布式航迹融合准则对比", 27)
    add_formula_box(s, 0.55, 1.08, 5.96, 1.38, "SCC · 简单凸组合（信息相加，闭式最稳）", "eq6_14_scc", bar_color=C_RED, max_scale=1.55)
    add_formula_box(s, 6.82, 1.08, 5.96, 1.38, "近似 BC · 显式计入互协方差", ["eq6_16_bc_gain", "eq6_17_bc_state"], bar_color=C_NAVY_MID, max_scale=1.18, gap=0.14)
    add_formula_box(s, 0.55, 2.58, 5.96, 1.38, "CI · 协方差交叉（1D 寻优，严格保守）", "eq6_19_ci_cov", bar_color=C_TEAL, max_scale=1.55)
    add_formula_box(s, 6.82, 2.58, 5.96, 1.38, "FCI · 快速协方差交叉（迹倒数闭式）", "eq6_22_fci_weight", bar_color=C_TEAL, max_scale=1.45)
    add_styled_table(
        s, 0.55, 4.12, 12.23, 2.82,
        ["融合算法", "相关性假设", "协方差特性", "在本文无反馈天波工况的适用性"],
        [
            ["SCC（主选）", "忽略互协方差 P₁₂", "略偏乐观", "低中度正相关下精度与数值稳健性综合最优"],
            ["近似 BC", "递推近似 P₁₂", "偶发矩阵病态", "无反馈多模型前端缺乏精确闭式互协方差"],
            ["CI", "任意未知相关", "严格保守", "不对称扁椭圆下过度偏重单站，融合增益折半"],
            ["FCI（备选）", "任意未知相关", "偏保守防低估", "闭式免搜索，兼顾高精度增益与安全不确定度边界"],
        ],
        col_widths=[1.85, 2.25, 2.15, 5.98], font_size=16.0, highlight_row=0
    )

    # -------------------------------------------------------------------------
    # P28（原 P24）：近共视场景分布式融合性能评估（拉高柱状图 + 亮红结论）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  融合评估", "近共视场景分布式融合性能评估", 28)
    add_picture_fit(s, get_fig("fig6_2_fusion_compare.png"), 0.55, 1.06, 8.20, 3.16,
                    frame=True, caption="42 段实测民航近共视场景 × 50 种子四种融合算法精度、增益与覆盖率")
    add_styled_table(
        s, 0.55, 4.34, 8.20, 1.86,
        ["算法", "RMSE / km", "较链1增益", "NEES", "95%覆盖率"],
        [
            ["SCC（主选）", "13.21", "+12.98%", "2.72", "88.7%"],
            ["近似 BC", "13.41", "+11.61%", "偶发失稳", "83.8%"],
            ["CI", "14.36", "+5.46%", "2.10", "93.6%"],
            ["FCI（备选）", "13.43", "+11.56%", "1.63", "96.7%"],
        ],
        col_widths=[1.95, 1.50, 1.65, 1.55, 1.55], font_size=16.0, highlight_row=0
    )
    add_card(
        s, 8.95, 1.06, 3.83, 2.50, title="低中度相关选型（ρₚ≈0.26）",
        items=[
            ("主选 SCC：", "精度最优，50 种子 RMSE/中位零负增益。"),
            ("备选 FCI：", "增益 +11.56%，96.7% 覆盖率可避免协方差低估。"),
        ],
        bar_color=C_RED, lead_color=C_RED, body_size=16.0, space_after=8
    )
    add_card(
        s, 8.95, 3.74, 3.83, 2.46, title="对照缺陷与边界",
        items=[
            ("BC / CI 局限：", "BC 偶发病态；CI 增益折半。"),
            ("适用边界：", "若遇强相关雷达网，优先选保守融合。"),
        ],
        bar_color=C_NAVY_MID, lead_color=C_NAVY, body_size=16.0, space_after=8
    )
    add_conclusion_bar(
        s, "在低中度正相关（ρₚ≈0.26）条件下，SCC 综合融合精度最高（RMSE 13.21 km，增益 +12.98% 且零负增益），FCI 保守一致性最优（96.7%）。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P29（独立大图页，原 P22 移出放大）：近共视实测航迹多算法融合空间对比
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  融合对比", "近共视实测航迹多算法融合空间对比", 29)
    add_picture_fit(s, get_fig("fig6_3_fusion_spatial.png"), 0.55, 1.06, 12.23, 5.14, frame=True)
    add_conclusion_bar(
        s, "实测航迹直观表明：SCC（10.5 km）与 FCI（11.9 km）轨迹平滑紧贴 ADS-B 真值，克服了最小行列式 CI 向弱链路跳变的缺陷。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P30（原 P25 拆页 1/2）：覆盖互补四类穿越航路接力统计
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  航迹接力", "覆盖互补四类穿越航路接力统计", 30)
    add_kpi_card(s, 0.55, 1.12, 3.90, 1.24, "1.44 – 1.48", "垂直 / 近 / 远距实际长度比", value_color=C_RED, fill=C_RED_BG, val_size=26)
    add_kpi_card(s, 4.72, 1.12, 3.90, 1.24, "+44% – +48%", "较较长单源平均延长航程", value_color=C_NAVY, val_size=26)
    add_kpi_card(s, 8.88, 1.12, 3.90, 1.24, "93.7% – 95.7%", "四类场景几何覆盖实现率", value_color=C_TEAL, val_size=26)
    add_styled_table(
        s, 0.55, 2.58, 7.80, 3.52,
        ["穿越场景", "几何并集上限", "实际航迹长度比", "几何覆盖实现率"],
        [
            ["垂直南北穿越", "1.600", "1.452 ± 0.09", "94.8%"],
            ["45° 斜向穿越", "1.143", "1.054 ± 0.07", "93.7%"],
            ["近距穿越", "1.600", "1.438 ± 0.09", "94.3%"],
            ["远距穿越", "1.593", "1.480 ± 0.06", "95.7%"],
        ],
        col_widths=[2.10, 1.85, 2.05, 1.80], font_size=16.5, highlight_row=3
    )
    add_card(
        s, 8.58, 2.58, 4.20, 3.52, title="跨区接力核心规律",
        items=[
            ("逼近几何上限：", "四类航路在线实现率均达 94% 左右。"),
            ("依赖视场互补：", "垂直/近/远距延长近半；45° 斜穿受重叠限制为 +5.4%。"),
            ("稳定衔接：", "全在线无真值先验条件下实现跨波束连续切换。"),
        ],
        bar_color=C_NAVY, lead_color=C_RED, body_size=16.0, space_after=10
    )
    add_conclusion_bar(
        s, "航迹延长倍数随双波束视场互补度增大而提升；垂直/近/远距穿越持续跟踪时长平均延长 44%–48%，覆盖实现率达 93.7%–95.7%。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P31（原 P25 拆页 2/2）：实测大跨度转弯航迹在线跨区接力示例（全幅大图）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  航迹接力", "实测大跨度转弯航迹在线跨区接力示例", 31)
    add_picture_fit(s, get_fig("fig6_7_adsb_relay2.png"), 0.55, 1.06, 12.23, 5.14, frame=True)
    add_conclusion_bar(
        s, "实测大跨度转弯目标依次完成南段链路 2 建轨、共视区双源融合与北段链路 1 接力，全程 60 min 保持连续跟踪。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P32（原 P26 去重重组）：实测 ADS-B 全链路系统闭环验证（换入 63 段大柱状图）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  全链路闭环", "实测 ADS-B 全链路系统闭环验证", 32)
    add_picture_fit(s, get_fig("fig6_5_system_summary.png"), 0.55, 1.06, 8.15, 3.06,
                    frame=True, caption="63 段实测 ADS-B 全链路分段定位 RMSE 与航迹延长率统计（50 种子）")
    add_styled_table(
        s, 0.55, 4.22, 8.15, 1.96,
        ["全链路评价维度", "50 种子实测结果", "对照与复验"],
        [
            ["共视融合段精度", "12.96 ± 0.83 km", "较同帧强站链路 1 提升 15.0%"],
            ["协方差一致性", "NEES = 2.23", "95% 误差椭圆覆盖率 92.9%"],
            ["跨区持续跟踪", "长度比 1.269", "覆盖实现率 93.0%（+26.9%）"],
            ["融合算法全链路复验", "SCC 12.96 / FCI 13.03", "CI 14.35 km（结论同 6.5 节）"],
        ],
        col_widths=[2.45, 2.45, 3.25], font_size=16.0, highlight_row=0
    )
    # 右侧两大核心系统级高潮数字
    add_rect(s, 8.92, 1.06, 3.86, 2.46, fill=C_RED_BG, line=C_RED_BORDER, line_pt=1.3, rounded=True, radius=0.06)
    add_rect(s, 8.92, 1.06, 3.86, 0.08, fill=C_RED, line=None)
    add_rect(s, 9.18, 1.26, 2.60, 0.36, fill=C_RED, line=None, rounded=True, radius=0.22)
    add_textbox(s, 9.18, 1.26, 2.60, 0.36, "双源共视 · 提精度", font_size=16.0, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(s, 8.98, 1.74, 3.74, 0.86, "12.96 km", font_size=38.0, bold=True, color=C_RED, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
    add_textbox(s, 8.98, 2.68, 3.74, 0.72, "共视融合段 RMSE\n较强站链路 1 提升 15.0%", font_size=16.0, bold=True, color=C_INK, align=PP_ALIGN.CENTER, margin=0.0)

    add_rect(s, 8.92, 3.72, 3.86, 2.48, fill=C_ICE, line=C_NAVY, line_pt=1.2, rounded=True, radius=0.06)
    add_rect(s, 8.92, 3.72, 3.86, 0.08, fill=C_NAVY, line=None)
    add_rect(s, 9.18, 3.92, 2.60, 0.36, fill=C_NAVY, line=None, rounded=True, radius=0.22)
    add_textbox(s, 9.18, 3.92, 2.60, 0.36, "覆盖互补 · 延长度", font_size=16.0, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(s, 8.98, 4.40, 3.74, 0.86, "1.269", font_size=38.0, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
    add_textbox(s, 8.98, 5.34, 3.74, 0.72, "全链路实际航迹长度比\n持续跟踪时长延长 26.9%", font_size=16.0, bold=True, color=C_INK, align=PP_ALIGN.CENTER, margin=0.0)

    add_conclusion_bar(
        s, "多目标实测全链路仿真验证了双照射源空间分集收益：共视段定位 RMSE 降低 15.0%（12.96 km），持续跟踪时长延长 26.9%。",
        label="系统结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P33（原 P27）：实测转弯航迹全链路五阶段递进收敛（全幅大图 + 底部亮红结论）
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  全链路闭环", "实测转弯航迹全链路五阶段递进收敛", 33)
    add_picture_fit(s, get_fig("fig6_6_adsb_relay.png"), 0.55, 1.06, 12.23, 5.14, frame=True)
    add_conclusion_bar(
        s, "同一转弯目标经配准、BA-IMM 滤波、JLGA 关联与 SCC 融合后误差逐级收敛，出界段在线外推平滑移交权重，未出现明显跳变或断轨。",
        label="仿真结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P34（新增全文纵向回顾页）：全链路各处理阶段定位误差逐级收敛
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  全链路总结", "全链路各处理阶段定位误差逐级收敛", 34)
    add_picture_fit(s, get_fig("ppt_summary_rmse_waterfall.png"), 0.55, 1.06, 12.23, 5.14, frame=True)
    add_conclusion_bar(
        s, "从近百公里原始粗定位出发，经三参数配准消系统偏差、BA-IMM 抑随机噪声与漏检、JLGA+SCC 多源融合，定位 RMSE 逐级收敛至 12.96 km。",
        label="全链路结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P35（新增全文横向增量回顾页）：各技术环节相对传统基线的性能改进汇总
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "05  全链路总结", "各技术环节相对传统基线的性能改进汇总", 35)
    add_picture_fit(s, get_fig("ppt_summary_chapter_gains.png"), 0.55, 1.06, 12.23, 5.14, frame=True)
    add_conclusion_bar(
        s, "各章方法相对各自传统基线均取得明确性能增益：前端保障了空间基准与协方差一致性，后端实现了低误配关联与空间分集提精延航。",
        label="综合对比结论", y=6.32, h=0.68
    )

    # -------------------------------------------------------------------------
    # P36（对齐目录“06 结论与研究展望”）：结论与研究展望
    # -------------------------------------------------------------------------
    s = new_slide()
    add_content_chrome(s, "06  结论与展望", "结论与研究展望", 36)
    tiers = [
        ("理论层面", "联合配准可辨识与相关融合边界",
         "建立虚高与偏置三参数联合配准模型，给出宽跨度多航迹标校 Fisher 判据；推导相关不对称误差下融合非负收益边界。", C_NAVY),
        ("算法层面", "BA-IMM 单源滤波与 JLGA 全局关联",
         "提出民航先验+有界协方差调整的 BA-IMM 算法与四维似然+可靠性双门限的 JLGA 关联算法，在多场景仿真中取得了较好的精度与抗误配表现。", C_TEAL),
        ("系统层面", "双照射源全链路闭环验证",
         "建成实测 ADS-B 驱动全链路仿真体系，实现共视段提精 15.0%（12.96 km）、持续跟踪延长 26.9%（1.269）。", C_RED),
    ]
    for i, (badge, head, body, col) in enumerate(tiers):
        yy = 1.14 + i * 1.92
        add_rect(s, 0.55, yy, 6.45, 1.74, fill=C_ICE, line=C_BORDER, line_pt=0.9, rounded=True)
        add_rect(s, 0.55, yy + 0.12, 0.08, 1.50, fill=col, line=None)
        add_rect(s, 0.78, yy + 0.16, 1.40, 0.36, fill=col, line=None, rounded=True, radius=0.18)
        add_textbox(s, 0.78, yy + 0.16, 1.40, 0.36, badge, font_size=16.0, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
        add_textbox(s, 2.30, yy + 0.16, 4.58, 0.38, head, font_size=17.5, bold=True, color=col, margin=0.0)
        add_textbox(s, 0.78, yy + 0.62, 6.08, 1.04, body, font_size=16.0, color=C_INK, line_spacing=1.18, margin=0.0)

    add_card(
        s, 7.25, 1.14, 5.53, 2.66, title="本科期间取得的创新性成果",
        items=[
            ("国家发明专利申请已受理 1 项：", "一种考虑双基地观测集合异构的异步航迹配准方法及系统（202611690369.9）。"),
            ("全链路验证平台：", "建成可复现仿真与溯源工程。"),
        ],
        fill=C_RED_BG, bar_color=C_RED, title_color=C_RED, lead_color=C_RED, body_size=16.0, space_after=8
    )
    add_card(
        s, 7.25, 4.02, 5.53, 2.70, title="研究局限与后续展望",
        items=[
            ("动态电离层：", "突破短窗内恒定单虚高假设，引入时空演化建模。"),
            ("杂波与多径：", "扩展至复杂杂波及多径回波下的联合点迹关联。"),
            ("多源外场实测：", "拓展至三源以上融合并开展实测数据验证。"),
        ],
        bar_color=C_NAVY_MID, lead_color=C_NAVY, body_size=16.0, space_after=8
    )

    # -------------------------------------------------------------------------
    # P37：致谢与结束页（严格保留用户 12-28 13:07 手动排版与信息）
    # -------------------------------------------------------------------------
    s = new_slide()
    set_slide_bg(s, C_CANVAS_SOFT)
    add_rect(s, 0.77, 0.48, 11.80, 6.54, fill=C_WHITE, line=C_BORDER_STRONG, line_pt=1.0, rounded=True, radius=0.025)
    with Image.open(LOGO_COMPACT) as im:
        lw, lh = im.size
    th = 0.72
    tw = th * (lw / lh)
    s.shapes.add_picture(str(LOGO_COMPACT), Inches(CENTER_X - tw / 2.0), Inches(1.06), width=Inches(tw), height=Inches(th))
    add_rect(s, CENTER_X - 1.48, 1.98, 2.96, 0.38, fill=C_ICE_DARK, line=C_BORDER, line_pt=0.75, rounded=True, radius=0.45)
    add_textbox(s, CENTER_X - 1.48, 1.98, 2.96, 0.38, "本科毕业论文答辩",
                font_size=16.5, bold=True, color=C_NAVY_MID, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(s, 1.00, 2.81, 11.33, 0.94, "敬请各位专家批评指正",
                font_size=40.0, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_symmetric_divider(s, 4.32, half_span=3.10)
    add_rect(s, 2.46, 4.72, 8.40, 1.72, fill=C_ICE, line=C_BORDER, line_pt=0.85, rounded=True, radius=0.06)
    add_rect(s, 6.65, 4.96, 0.016, 1.24, fill=C_BORDER_STRONG, line=None)
    for txt, yy in [("答 辩 人：任　东", 4.88), ("学　  号：2023112696", 5.36), ("学　  院：未来技术学院", 5.84)]:
        add_textbox(s, 2.99, yy, 3.30, 0.38, txt, font_size=16.0, bold=True, color=C_INK, margin=0.0)
    for txt, yy in [("指导教师：耿钧", 4.88), ("专　　业：电子信息工程", 5.36), ("答辩日期：2026 年 12 月 30 日", 5.84)]:
        add_textbox(s, 7.08, yy, 3.45, 0.38, txt, font_size=16.0, bold=True, color=C_INK, margin=0.0)

    assert len(prs.slides) == TOTAL_SLIDES, f"Expected {TOTAL_SLIDES} slides, got {len(prs.slides)}"
    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"[SUCCESS] Built {len(prs.slides)}-slide PPT -> {OUT_PPTX}")


if __name__ == "__main__":
    build_ppt()
