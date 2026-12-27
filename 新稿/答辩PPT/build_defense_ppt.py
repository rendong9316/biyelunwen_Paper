# -*- coding: utf-8 -*-
"""
哈尔滨工业大学本科毕业论文答辩 PPT 生成脚本（23 页详尽版，适配 18–20 分钟汇报）
论文题目：短波外辐射源双照射源航迹关联融合方法研究
作者：任东（2023112696）  指导教师：耿钧
视觉风格：纯白明亮底色 + 哈工大深蓝 (#0B2D5C) 主视觉，封面与结束页采用学术双栏版式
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
OUT_PPTX = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else PPT_DIR / "毕业论文答辩汇报-任东-公式修订版.pptx"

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
# 23 页详尽版答辩 PPT 构建（适配 18–20 分钟深度汇报）
# =============================================================================
def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # -------------------------------------------------------------------------
    # P01: 封面页（纯白明亮学术风格 + 哈工大深蓝装饰体系，与尾页首尾呼应）
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, C_WHITE)
    # 左侧哈工大深蓝竖条 + 顶部/底部细饰条（简洁高级，无多余目录冗余）
    add_rect(s1, 0, 0, 0.30, 7.5, fill=C_NAVY, line=None)
    add_rect(s1, 0.30, 0, 13.033, 0.08, fill=C_NAVY, line=None)
    add_rect(s1, 0.30, 7.42, 13.033, 0.08, fill=C_NAVY, line=None)
    # 极浅冰蓝右上几何底纹饰块（低对比度、纯装饰、保持整体明亮通透）
    add_rect(s1, 9.85, 0.08, 3.483, 7.34, fill=C_ICE, line=None)
    add_rect(s1, 9.85, 0.08, 0.03, 7.34, fill=C_BORDER, line=None)

    with Image.open(LOGO_COMPACT) as im:
        fw, fh = im.size
    fl_h = 0.68
    fl_w = fl_h * (fw / fh)
    s1.shapes.add_picture(str(LOGO_COMPACT), Inches(0.95), Inches(0.62), width=Inches(fl_w), height=Inches(fl_h))

    add_rect(s1, 0.95, 1.56, 2.65, 0.32, fill=C_ICE_DARK, line=None, rounded=True)
    add_textbox(s1, 0.95, 1.56, 2.65, 0.32, "本科毕业论文答辩汇报",
                font_size=11.5, bold=True, color=C_NAVY_MID,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    add_textbox(s1, 0.95, 2.08, 8.45, 1.60,
                "短波外辐射源双照射源\n航迹关联融合方法研究",
                font_size=38, bold=True, color=C_NAVY, line_spacing=1.22, margin=0.0)
    add_textbox(s1, 0.95, 3.82, 8.45, 0.68,
                "Research on Track Association and Fusion Method for Short-Wave\nExternal Radiation Sources with Dual Illuminators",
                font_size=13.0, color=C_MUTED, font_name=FONT_EN, line_spacing=1.24, margin=0.0)
    add_rect(s1, 0.95, 4.68, 2.10, 0.045, fill=C_NAVY, line=None)

    # 底部清爽基本信息卡片（横向两列，无冗余信息）
    add_rect(s1, 0.95, 5.02, 8.35, 1.66, fill=C_ICE, line=C_BORDER, line_pt=0.85, rounded=True)
    add_rect(s1, 0.95, 5.20, 0.065, 1.30, fill=C_NAVY, line=None)
    meta_cols = [
        (1.26, 3.80, [("答 辩 人：", "任东（2023112696）"), ("专　　业：", "电子与信息工程"), ("学　　院：", "未来技术学院")]),
        (5.35, 3.65, [("指导教师：", "耿钧 副教授"), ("答辩日期：", "2026年12月"), ("学　　校：", "哈尔滨工业大学")]),
    ]
    for col_x, col_w, rows_m in meta_cols:
        for idx, (k, v) in enumerate(rows_m):
            yy = 5.18 + idx * 0.45
            tb = s1.shapes.add_textbox(Inches(col_x), Inches(yy), Inches(col_w), Inches(0.36))
            tb.text_frame.word_wrap = False
            tb.text_frame.margin_left = tb.text_frame.margin_right = 0
            tb.text_frame.margin_top = tb.text_frame.margin_bottom = 0
            p = tb.text_frame.paragraphs[0]
            r1 = p.add_run(); r1.text = k; r1.font.name = FONT_CN; r1.font.size = Pt(13.0); r1.font.bold = True; r1.font.color.rgb = C_NAVY
            r2 = p.add_run(); r2.text = v; r2.font.name = FONT_CN; r2.font.size = Pt(13.0); r2.font.color.rgb = C_INK

    # 右侧极简学术竖排题记（低调通透，替代原厚重深蓝研究主线）
    add_textbox(s1, 10.25, 2.35, 2.75, 0.42, "HARBIN INSTITUTE",
                font_size=11.5, bold=True, color=C_NAVY_MID, font_name=FONT_EN, align=PP_ALIGN.LEFT, margin=0.0)
    add_textbox(s1, 10.25, 2.66, 2.75, 0.42, "OF TECHNOLOGY",
                font_size=11.5, bold=True, color=C_NAVY_MID, font_name=FONT_EN, align=PP_ALIGN.LEFT, margin=0.0)
    add_rect(s1, 10.25, 3.16, 0.72, 0.035, fill=C_NAVY, line=None)
    add_textbox(s1, 10.25, 3.36, 2.75, 1.45,
                "规格严格\n功夫到家\n\n本科综合设计（论文）",
                font_size=13.5, color=C_MUTED, line_spacing=1.45, margin=0.0)
    add_notes(s1, "【P01 · 约 20 秒】各位评委老师好！我是未来技术学院电子与信息工程专业的任东，指导教师是耿钧副教授。今天我汇报的题目是《短波外辐射源双照射源航迹关联融合方法研究》。")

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
    add_notes(s2, "【P02 · 约 40 秒】汇报分为五个部分，完全对应论文第 2 至第 6 章的端到端主处理链：首先建立双发单收天波量测模型与 ADS-B 驱动场景；随后解决三参数时空配准、BA-IMM 单源机动滤波、JLGA 跨源关联以及相关误差下的分布式融合与覆盖互补接力，最后总结创新成果与展望。")

    # -------------------------------------------------------------------------
    # P03: 第 1 章 研究背景、现状不足与四大核心难题
    # -------------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_content_chrome(s3, "01  研究背景", "体制特点与关键科学问题", 3)

    add_picture_fit(s3, PICS / "fig1_1_principle.png", 0.55, 1.18, 6.25, 4.05,
                    frame=True, caption="天波传播模式下双照射源外辐射源雷达“双发单收”原理示意图")

    add_card(s3, 0.55, 5.36, 6.25, 1.54,
             title="体制优势与现有研究不足",
             items=[
                 ("体制优势：", "利用非合作短波广播/通信信号经电离层反射实现隐蔽、低成本、超视距远程探测。"),
                 ("现状缺口：", "现有多源处理多面向高精度高帧率雷达，缺少针对天波虚高耦合、40% 漏检、窄共视带与正相关误差的全链路闭环方案。"),
             ],
             fill=C_ICE, title_size=13.2, body_size=11.2, space_after=3)

    challenges = [
        ("1", "天波传播与设备偏置强耦合", "等效虚高 h 非线性进入群距离，易与时基同步距离偏置共线，常值配准模型在天波几何下失效。"),
        ("2", "低精度与 40% 漏检下滤波失配", "单帧测距/测角误差达 10–20 km / 1°–1.5°、采样周期 30 s，传统 IMM-UKF 易滞后且严重低估协方差。"),
        ("3", "有限共视与多目标跨源关联歧义", "覆盖互补共视带仅约 142 km，邻近平行航路与密集交汇下二维位置贪心匹配极易引发连环误关联。"),
        ("4", "相关误差下融合边界与收益混淆", "双链路估计误差正相关且精度不对称，易触发融合负增益；且常把共视精度增益与互补航迹延长混为一谈。"),
    ]
    for i, (num, h, b) in enumerate(challenges):
        cy = 1.18 + i * 1.44
        add_rect(s3, 7.05, cy, 5.73, 1.30, fill=C_ICE, line=C_BORDER, line_pt=0.75, rounded=True)
        ov = s3.shapes.add_shape(MSO_SHAPE.OVAL, Inches(7.22), Inches(cy + 0.37), Inches(0.50), Inches(0.50))
        ov.fill.solid(); ov.fill.fore_color.rgb = C_NAVY; ov.line.fill.background()
        add_textbox(s3, 7.22, cy + 0.37, 0.50, 0.50, num, font_size=15, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s3, 7.86, cy + 0.12, 4.78, 0.32, h, font_size=13.6, bold=True, color=C_NAVY, margin=0.0)
        add_textbox(s3, 7.86, cy + 0.46, 4.78, 0.76, b, font_size=11.4, color=C_INK, line_spacing=1.20, margin=0.0)
    add_notes(s3, "【P03 · 约 60 秒】短波外辐射源雷达采用双发单收构型：两台异频非合作短波发射源经电离层反射照射目标，由同一接收阵地多波束接收。相比传统地波或微波雷达，它面临四项级联难题：电离层虚高与时基偏置强耦合、低精度加 40% 漏检下的滤波协方差低估、有限 142 km 共视带内的跨源歧义关联，以及正相关非对称误差下的融合负增益问题。")

    # -------------------------------------------------------------------------
    # P04: 第 2 章 “双发单收”天波双基地量测模型与数学方程
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_content_chrome(s4, "02  量测建模", "天波双基地量测模型与参数设定", 4)

    add_picture_fit(s4, PICS / "fig2_2_group_range.png", 0.55, 1.18, 5.75, 3.62,
                    frame=True, caption="单跳天波传播等效虚高反射路径与双基地群距离几何模型")

    add_card(s4, 0.55, 4.92, 5.75, 1.98,
             title="单接收站双波束独立观测物理前提",
             items=[
                 ("信号分离：", "两台外辐射源工作在不同载频/带宽，接收站通过数字多波束形成（DBF）同时指向各自责任空域。"),
                 ("噪声与偏置独立性：", "两链路信号带宽、信噪比、反射点电离层虚高与直达波参考通道各自独立，故观测噪声与系统偏差独立建模。"),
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
    add_notes(s4, "【P04 · 约 60 秒】第 2 章首先建立双发单收天波量测模型。依托异频照射源和接收站数字多波束形成，两链路可在同一接收站内独立提取回波。群距离方程将等效虚高 h 非线性耦合进斜距，同时受时基同步误差 ΔR 和方位偏差 Δθ 污染。右下表列出了本文非对称双链路的完整仿真参数，链路 2 噪声约为链路 1 的 1.5 至 2 倍，检测概率均为 0.6、采样周期 30 秒。")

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
    add_notes(s5, "【P05 · 约 55 秒】为兼顾机理拆解与全链路检验，本文设计了两套单接收站布设：左侧近共视布设共用 45 度宽波束，消除视场切出干扰，专用于第 6.5 节四融合算法横向对比；右侧覆盖互补布设由同一接收站形成南北错开的两个 15 度波束，产生 142 km 共视带，用于第 3 至 5 章和第 6.6 节全链路测试。同时按时段严格分离标校集与评价集，杜绝数据泄漏。")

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
    add_notes(s6, "【P06 · 约 45 秒】在 63 段真实 ADS-B 航迹驱动的主场景中，统一大圆弧长口径下共有 5 100 个有效目标帧，其中仅链路 1 可见 1 783 帧、仅链路 2 可见 1 992 帧、双源共视 1 325 帧（占比 26%）。双源并集较单源分别扩展了 64.1% 和 53.8%，在 107.4 度经线上形成 142 km 共视过渡带和 604 km 总覆盖跨度，既保证了共视融合，又凸显了跨区航迹接力的必要性。")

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
    add_notes(s7, "【P07 · 约 60 秒】第 3 章解决时空配准。我们将时间误差解耦为两类：已知采样时刻差通过在线因果外推对齐，未知时基同步偏差折算为距离偏置 ΔR_sync，与等效虚高 h、方位偏差 Δθ 组成三参数向量，建立多航迹加权非线性最小二乘目标函数，经有界 Logistic 映射后采用 Levenberg–Marquardt 算法迭代求解。随后用估计出的虚高和偏置重新反演所有待测航迹位置，彻底消除非线性距离残差。")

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
    add_notes(s8, "【P08 · 约 60 秒】进一步我们从 Fisher 信息矩阵出发，推导了虚高 h 和距离偏置 ΔR 的局部可辨识条件：矩阵行列式严格正比于灵敏度方差 v_s。当标校样本只集中在单一距离段时，灵敏度变异系数 CV(s) 趋近于 0，几何放大因子 α 急剧发散。这在理论上给出了工程标校原则：必须联合宽距离跨度的多条非共线航迹进行短窗并发标校。")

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
                    frame=True, caption="初始虚高失配对照：三参数联合配准彻底阻断失配向后端融合传导")
    add_notes(s9, "【P09 · 约 55 秒】配准实验给出三组硬证据：左图 77 帧真实转弯航迹配准后，逐点定位 RMSE 由 93.1 km 大幅压降至 31.5 km；右上表 50 种子统计表明，双链路三参数均实现无偏估计，标准差贴近 CRLB 理论下界的 0.99 至 1.14 倍；右下对照实验证实，若不配准，40 km 虚高失配会使后端融合增益从 13% 骤降至 3% 以下，而三参数配准彻底消除了失配传导。")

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
    add_notes(s10, "【P10 · 约 50 秒】进入第 4 章单源机动目标滤波。针对天波 30 秒采样、40% 漏检、粗量测与短航迹特点，构建了受控多转弯与真实 ADS-B 航迹组成的测试集，并提出双层协同的有界自适应交互式多模型算法 BA-IMM：上层负责运动先验与动态期望模态交互，下层负责有界标量协方差调整。")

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
    add_notes(s11, "【P11 · 约 45 秒】先来看 BA-IMM 的物理先验基础。左图统计了中国区域实测高空巡航 ADS-B 航迹的转弯率分布，呈缓转密集、快转长尾的特征，据此标定对称五锚点；右图展示了连续时间生成元矩阵指数随漏检 1 至 3 帧的跨步转移规律，克服了传统固定一步转移矩阵在 40% 漏检下的失真。")

    # -------------------------------------------------------------------------
    # P12: 第 4 章（拆分第二页）BA-IMM 核心算法与自适应更新机理（三列大公式卡满版面）
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_content_chrome(s12, "04  滤波机理", "BA-IMM 核心算法与自适应更新机理", 12)

    ba_cards = [
        ("机制一：先验五锚点与 CTMC 跨步转移",
         "eq4_7_ctmc",
         [
             ("物理先验标定：", "确立五锚点 Ω₀ = {0, ±0.22, ±0.85} °/s 与分档过程噪声谱密度，直飞段保持低噪声抑制粗量测抖动。"),
             ("变间隔半群一致：", "由生成元矩阵指数统一计算任意采样间隔转移概率，连续 m 帧漏检与跨步转移严格等价。"),
             ("结构简洁稳健：", "无需在线估计转移矩阵，避免 40 帧短航迹上的噪声过拟合。"),
         ],
         C_NAVY),
        ("机制二：加权收缩动态期望模态（EMA）",
         "eq4_6_ema",
         [
             ("连续转弯率逼近：", "引入第 2 号高噪声缓冲模态承载连续转弯率估计值，消除离散锚点量化误差。"),
             ("直飞段阻尼防误切：", "稳态直飞时转弯锚点概率远小于阻尼项 λ₀ = 0.18，估计值平滑拉回零点。"),
             ("转弯段敏捷接管：", "持续转向时收缩减弱，迅速逼近实际转弯速率并平滑过渡。"),
         ],
         C_NAVY_MID),
        ("机制三：有界标量协方差自适应调整",
         "eq4_14_cov_inflation",
         [
             ("残差二阶矩校准：", "在 UKF 更新层依据后验残差二阶矩执行两步标量迭代放大，校正机动起始协方差低估。"),
             ("有界区间防发散：", "放大因子锁定于 [1, 4]，平稳直飞时近似为 1，彻底杜绝无界矩阵发散与负定风险。"),
             ("完整混合矩输出：", "保留标准高斯模态似然与模态均值散布项，保障下游关联与融合协方差一致。"),
         ],
         C_ACCENT),
    ]
    cw3 = 3.92
    cg3 = 0.235
    for i, (h, eq, items, col) in enumerate(ba_cards):
        cx = 0.55 + i * (cw3 + cg3)
        add_rect(s12, cx, 1.18, cw3, 5.74, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_rect(s12, cx, 1.32, 0.065, 5.46, fill=col, line=None)
        add_textbox(s12, cx + 0.18, 1.30, cw3 - 0.28, 0.38, h, font_size=13.5, bold=True, color=C_NAVY, margin=0.0)
        add_rect(s12, cx + 0.18, 1.76, cw3 - 0.32, 1.32, fill=C_WHITE, line=C_BORDER, line_pt=0.65, rounded=True)
        add_formula_images(s12, eq, cx + 0.24, 1.84, cw3 - 0.44, 1.16, max_scale=1.65)
        add_bullets(s12, cx + 0.18, 3.22, cw3 - 0.30, 3.58, items,
                    font_size=11.4, space_after=8, line_spacing=1.22)
    add_notes(s12, "【P12 · 约 55 秒】本页展示 BA-IMM 的三项核心数学机制：左侧为对称五锚点先验与连续时间马尔可夫跨步转移；中间为带阻尼项的动态期望模态 EMA，直飞防误切模、转弯连续逼近；右侧为 UKF 子滤波层基于后验残差二阶矩的有界标量协方差放大因子，将放大系数约束在 [1, 4]，兼顾精度与协方差一致性。")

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
    add_notes(s13, "【P13 · 约 60 秒】在 7 场景 50 种子对照实验中，BA-IMM 在链路 1 和链路 2 的全帧位置 RMSE 分别降至 15.51 和 21.71 km，均居首位；同时 NIS 均值最贴近三维理论值 3.0，二维 95% 椭圆覆盖率达 93.1% 与 94.3%，有效克服了对照方法在短航迹粗量测下的过拟合与协方差失真问题。")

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
    add_notes(s14, "【P14 · 约 55 秒】右侧表与图剥离了三项改进的独立贡献：A0 到 A3 每一步都带来统计显著的单调改善，其中 A1 有界协方差调整对一致性贡献最大；左侧单次跟踪示例可见，BA-IMM 在直飞段稳态抑制误切模、转弯段响应迅速，面对 50 公里量级观测尖峰误差最为平稳。")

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
    add_notes(s15, "【P15 · 约 45 秒】进入第 5 章跨照射源航迹关联。针对天波低精度与仅 142 公里有限共视带，本页完整展示了 JLGA 在线关联流程：承接前端 BA-IMM 的四维状态与一致协方差，串联单帧四维判别、跨帧折扣累积、二分图全局指派与匹配可靠性确认，并将单源合并统一到同一航迹管理准则。")

    # -------------------------------------------------------------------------
    # P16: 第 5 章（拆分第二页）JLGA 核心模型与匹配可靠性判别（2x2 大公式卡片满版面）
    # -------------------------------------------------------------------------
    s16 = prs.slides.add_slide(blank)
    add_content_chrome(s16, "05  关联机理", "JLGA 核心模型与匹配可靠性判别", 16)

    mods = [
        ("① 速度正则化四维联合似然比",
         "eq5_3_llr",
         "联合位置与速度四维状态差及联合协方差，在速度块引入 60 m/s 正则化缓冲项；既缓解起始与转弯瞬态速度滞后，又显著区分同位置异向交叉目标，且对目标斜距保持尺度不变。",
         C_NAVY),
        ("② 折扣截断序贯证据累积",
         "eq5_4_sprt",
         "引入指数遗忘因子 γ = 0.85（有效记忆长度约 6.7 帧）与下截断门限 −3.0；使伴飞异源目标的随机误差漂移保持有界，同时避免起始短暂偏差产生过大负分拖慢后续关联。",
         C_NAVY_MID),
        ("③ 正得分候选二分图全局指派",
         "eq5_5_assign",
         "每帧移出已绑定航迹后，仅在累积得分为正的自由候选集合上采用最短增广路径法求解总得分最大的一对一全局匹配，同时权衡全部竞争边，避免逐帧贪心破坏整体配对。",
         C_TEAL),
        ("④ 匹配可靠性判别与双门限确认",
         "eq5_6_margin",
         "临时排除入选配对后重解全局指派，以总分差衡量最优方案相对次优方案的得分裕度；孤立目标用基础阈值 B₀ = 5.30 快速确认，存在邻近竞争时切换至严格阈值 B₁ = 10.0。",
         C_ACCENT),
    ]
    mw2 = 6.00
    mh2 = 2.76
    for i, (h, eq, note, col) in enumerate(mods):
        cx = 0.55 + (i % 2) * (mw2 + 0.23)
        cy = 1.18 + (i // 2) * (mh2 + 0.22)
        add_rect(s16, cx, cy, mw2, mh2, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_rect(s16, cx, cy + 0.12, 0.065, mh2 - 0.24, fill=col, line=None)
        add_textbox(s16, cx + 0.20, cy + 0.12, mw2 - 0.30, 0.34, h, font_size=13.5, bold=True, color=C_NAVY, margin=0.0)
        add_rect(s16, cx + 0.20, cy + 0.52, mw2 - 0.36, 0.88, fill=C_WHITE, line=C_BORDER, line_pt=0.65, rounded=True)
        add_formula_images(s16, eq, cx + 0.26, cy + 0.58, mw2 - 0.48, 0.76, max_scale=1.55)
        add_textbox(s16, cx + 0.20, cy + 1.48, mw2 - 0.32, 1.16, note, font_size=11.3, color=C_INK, line_spacing=1.24, margin=0.0)
    add_notes(s16, "【P16 · 约 55 秒】这一页给出 JLGA 四个核心数学模块：左上为速度正则化四维对数似然比；右上为带遗忘与下截断的序贯证据累积；左下为正得分候选二分图全局一对一指派；右下为匹配可靠性判别准则，通过排除当前配对前后的全局总分差自动区分孤立目标与密集竞争目标。")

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
                 ("密集竞争零误关联：", "在 17.2 km 邻近平行（S2）与 8 目标密集交汇（S3）全部 50 种子中均实现 100% 查准率、零误关联。"),
             ],
             fill=C_ICE, title_size=12.8, body_size=10.8, bar_color=C_NAVY, space_after=5)
    add_notes(s17, "【P17 · 约 60 秒】在常规走廊、邻近平行、密集交汇与高并发实测走廊四类场景中，JLGA 将加权关联代价较各场景最优传统方法降低 52.6% 至 96.1%。其中 S2 平行和 S3 交汇全部 50 种子零误关联；S4 高并发场景下仅增加不足 1 帧确认延迟，就将误关联从 4.22 对压降至 0.62 对。")

    # -------------------------------------------------------------------------
    # P18: 第 5 章 JLGA 模块消融与高并发场景验证
    # -------------------------------------------------------------------------
    s18 = prs.slides.add_slide(blank)
    add_content_chrome(s18, "05  消融与演示", "JLGA 模块消融与高并发场景验证", 18)

    add_picture_fit(s18, PICS / "fig5_3_decompose.png", 0.55, 1.16, 6.05, 2.66,
                    frame=True, caption="（a）S2、S3 场景加权代价消融；（b）S4 高并发误关联数与加权代价消融")

    add_styled_table(
        s18, 0.55, 3.96, 6.05, 2.96,
        headers=["消融配置（50 种子）", "S2 误/代价", "S3 误/代价", "S4 误/代价", "S4 查准率"],
        rows=[
            ["A0：双门限基线", "0.04 / 0.34", "0.36 / 2.64", "4.30 / 31.64", "91.57%"],
            ["A1：4D 似然+折扣(贪心)", "0.08 / 0.68", "0.10 / 0.80", "5.52 / 35.44", "89.94%"],
            ["A2：+ 二分图全局指派", "0.12 / 0.92", "0.08 / 0.66", "5.38 / 34.58", "90.20%"],
            ["A3：+ 匹配可靠性判别(JLGA)", "0.00 / 0.14", "0.00 / 0.10", "0.62 / 11.66", "98.73%"],
        ],
        col_widths=[2.18, 0.96, 0.96, 1.07, 0.88], font_size=9.4, highlight_row=3
    )

    add_picture_fit(s18, PICS / "fig5_4_tracking_demo.png", 6.82, 1.16, 5.96, 3.16,
                    frame=True, caption="S4 高并发真实 ADS-B 案例：双门限法误关联偏离（最大 >90 km）vs JLGA 贴合真值")

    add_card(s18, 6.82, 4.46, 5.96, 2.46,
             title="消融揭示的协同机理与真实航迹验证",
             items=[
                 ("A1 攻克异向交叉：", "四维似然使 S3 误关联从 0.36 降至 0.10 对，但单门限在平行与高并发场景下易过早确认。"),
                 ("A3 压低高并发误关联：", "叠加匹配可靠性双门限后，S4 误关联从 5.38 骤降至 0.62 对，S2/S3 降至零误关联；右图真实盘旋航迹中双门限被拉直偏离，JLGA 准确关联并紧贴真值。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.0, bar_color=C_ACCENT, space_after=5)
    add_notes(s18, "【P18 · 约 55 秒】消融实验揭示了各模块的协同作用：引入 4D 似然和全局指派可解决交叉场景，但缺少匹配可靠性双门限时在 S4 高并发下会过早确认；加入 A3 后误关联骤降近 90%。右侧真实盘旋 ADS-B 案例直观展现了双门限误关联导致的剧烈拉偏，以及 JLGA 的稳健贴合。")

    # -------------------------------------------------------------------------
    # P19: 第 6 章 相关误差下的分布式融合特性分析（左上满框 100% + 左下双卡 + 右公式与方法论）
    # -------------------------------------------------------------------------
    s19 = prs.slides.add_slide(blank)
    add_content_chrome(s19, "06  融合机理", "相关误差下的分布式融合特性分析", 19)

    add_picture_fit(s19, PICS / "fig6_3_fusion_spatial.png", 0.55, 1.16, 6.05, 3.10,
                    frame=True, caption="近共视真实 ADS-B 多算法融合空间轨迹对比（SCC/FCI 平滑居中，CI 明显跳变）")

    add_card(s19, 0.55, 4.38, 6.05, 2.54,
             title="双链路误差正相关来源与评价口径",
             items=[
                 ("误差正相关机理：", "两链路虽量测噪声独立，但观测同一机动目标、共享相似过程噪声与模型失配，产生低中度正相关（实测 ρₚ ≈ 0.16–0.26）。"),
                 ("精度与一致性并重：", "以同帧较优单源（链路 1）为基准评估 RMSE/中位数/P90 增益，并用 2D NEES 与 95% 椭圆覆盖率检验协方差可信度。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.0, bar_color=C_NAVY_MID, space_after=5)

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
    add_notes(s19, "【P19 · 约 55 秒】第 6 章从理论上剖析相关误差对融合的影响：共同目标机动与模型失配使两链路估计误差呈低中度正相关；由逆方差加权非负收益边界可见，精度越不对称，容许的正相关上限越窄。据此确立了精度与一致性并重、共视精度与互补接力严格解耦的评价原则。")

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
            ["FCI（快速 CI）", "任意未知相关", "低（迹倒数）", "偏保守一致（零低估）", "兼顾高精度增益与严格防协方差低估，最适合作为保守稳健备选"],
        ],
        col_widths=[1.85, 1.65, 1.35, 1.95, 5.43], font_size=10.0, highlight_row=0, left_align_cols=(0, 4)
    )
    add_notes(s20, "【P20 · 约 50 秒】本页系统比较四种典型分布式融合准则：SCC 解析简洁、数值最稳；近似 BC 在无反馈多模型前端下缺乏精确互协方差映射；CI 严格保守但一维寻优在扁长不对称椭圆下易过度偏置；FCI 按协方差迹倒数闭式配权，兼具低复杂度与保守一致性。")

    # -------------------------------------------------------------------------
    # P21: 第 6 章 近共视场景分布式融合性能评估（左上满框 100% 极简三联图 + 右上结论 + 下方完整表与分析）
    # -------------------------------------------------------------------------
    s21 = prs.slides.add_slide(blank)
    add_content_chrome(s21, "06  融合评估", "近共视场景分布式融合性能评估", 21)

    add_picture_fit(s21, PICS / "fig6_2_fusion_compare.png", 0.55, 1.16, 7.82, 2.94,
                    frame=True, caption="近共视场景 50 种子四种分布式融合算法定位误差、融合增益与 95% 椭圆覆盖率对比")

    add_card(s21, 8.56, 1.16, 4.22, 2.94,
             title="核心选型结论",
             items=[
                 ("精度主选 SCC：", "RMSE 降至 13.21 km（+12.98%），三项误差均显著领先（p < 2.5×10⁻⁸），RMSE 与中位数零负增益。"),
                 ("稳健备选 FCI：", "保留 +11.56% 精度增益的同时，95% 椭圆覆盖率达 96.7%，彻底规避协方差低估。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.0, bar_color=C_ACCENT, space_after=6)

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
             title="一致性与方法局限解读",
             items=[
                 ("近似 BC 偶发失稳：", "经验近似互协方差导致个别帧差分矩阵病态，95% 覆盖率跌至 83.8%。"),
                 ("CI 增益损失过半：", "不对称扁椭圆下最小行列式准则过度偏向链路 1，增益仅 +5.46%。"),
                 ("适用条件边界：", "低中度相关（ρₚ ≈ 0.26）无反馈体制下，轻量化 SCC 综合适用性最优。"),
             ],
             fill=C_ICE, title_size=12.6, body_size=10.6, bar_color=C_NAVY, space_after=4)
    add_notes(s21, "【P21 · 约 55 秒】在近共视 50 种子实验中（实测相关系数 0.258），SCC 在 RMSE、中位数和 P90 三项指标上均统计显著领先，RMSE 由链路 1 的 15.21 km 降至 13.21 km，增益达 +12.98%；FCI 保留了 +11.56% 增益并实现 96.7% 的保守覆盖；近似 BC 偶发失稳，CI 增益折半。")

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
    add_notes(s22, "【P22 · 约 55 秒】在覆盖互补典型穿越验证中，四种穿越航路的几何覆盖实现率稳定在 93.7% 至 95.7%，垂直、近距与远距穿越的实际航迹长度比达 1.438 至 1.480；右上真实 ADS-B 大跨度穿越示例直观呈现了单源建轨、共视转弯融合与跨视场平滑接力的全过程。")

    # -------------------------------------------------------------------------
    # P23: 第 6 章 实测 ADS-B 驱动的全链路闭环验证（左上满框 100% 五阶段图 + 右上指标表 + 底部四联 KPI/结论）
    # -------------------------------------------------------------------------
    s23 = prs.slides.add_slide(blank)
    add_content_chrome(s23, "06  全链路验证", "实测 ADS-B 驱动的全链路闭环验证", 23)

    add_picture_fit(s23, PICS / "fig6_6_adsb_relay.png", 0.55, 1.16, 7.50, 3.88,
                    frame=True, caption="真实 ADS-B 转弯航迹全链路五阶段递进收敛（未配准 → 配准 → 单源滤波 → 双源融合）")

    add_styled_table(
        s23, 8.25, 1.16, 4.53, 3.88,
        headers=["全链路分段指标", "50 种子均值"],
        rows=[
            ["双源段融合 RMSE", "12.96 ± 0.83 km"],
            ["双源段中位数 / P90", "8.36 / 20.84 km"],
            ["相对链路 1 误差增益", "15.0% / 11.8% / 14.9%"],
            ["双源段 NEES / 95%椭圆", "2.23 / 92.9%"],
            ["单源维持段 RMSE", "18.90 ± 0.86 km"],
            ["正确双源有效帧占比", "21.3% ± 0.8%"],
            ["实际航迹长度比 / 实现率", "1.269 / 93.0%"],
        ],
        col_widths=[2.50, 2.03], font_size=9.8, highlight_row=0
    )

    # 底部通栏：2 张 KPI 卡 + 1 张闭环结论卡，严丝合缝填满 12.23 in
    add_kpi_card(s23, 0.55, 5.20, 2.85, 1.72, "12.96 km", "共视双源段 RMSE (+15.0%)",
                 "链路 1: 15.28 km · 链路 2: 22.16 km", value_color=C_ACCENT, val_size=22)
    add_kpi_card(s23, 3.60, 5.20, 2.85, 1.72, "1.269 ± 0.016", "全链路实际航迹长度比",
                 "平均延长 26.9% · 覆盖实现率 93.0%", value_color=C_NAVY, val_size=20)
    add_card(s23, 6.65, 5.20, 6.13, 1.72,
             title="全链路并行对比与闭环结论",
             body="串联三参数配准、BA-IMM 滤波与 JLGA 关联后，全链路并行对比结论与 6.5 节完全一致：SCC（12.96 km，+15.0%）与 FCI（13.03 km）稳健领先，CI 升至 14.35 km（+5.9%）；同步实现了“共视提精度、互补延长度”的系统闭环目标。",
             fill=C_ICE, title_size=13.0, body_size=11.0, bar_color=C_NAVY_MID)
    add_notes(s23, "【P23 · 约 60 秒】将配准、滤波、关联与融合完整串联，在 63 段真实 ADS-B 驱动场景中运行 50 种子闭环验证：双源共视段 RMSE 降至 12.96 km，相对同帧链路 1 提升 15.0%，2D NEES 为 2.23、95% 椭圆覆盖率 92.9%；同时全链路平均延长航迹 26.9%，覆盖实现率达 93.0%。")

    # -------------------------------------------------------------------------
    # P24: 第 7 章 主要工作总结、创新性成果与未来展望
    # -------------------------------------------------------------------------
    s24 = prs.slides.add_slide(blank)
    add_content_chrome(s24, "07  总结与展望", "主要工作总结、成果与研究展望", 24)

    add_card(s24, 0.55, 1.18, 6.55, 5.72,
             title="论文主要工作与核心贡献",
             items=[
                 ("“双发单收”天波建模与场景构建：", "确立共用接收站双波束独立观测模型与近共视/覆盖互补两类 ADS-B 驱动仿真场景，统一大圆弧长评价口径。"),
                 ("三参数联合时空配准与可辨识分析：", "将等效虚高与时基/方位偏置纳入统一加权最大似然估计，由 Fisher 信息矩阵揭示标校距离跨度的决定作用。"),
                 ("BA-IMM 单源机动目标滤波：", "融合民航先验五锚点、CTMC 跨步转移、动态期望模态与有界协方差调整机制，同步提升定位精度与协方差一致性。"),
                 ("JLGA 跨照射源航迹关联：", "结合四维速度正则化似然、折扣累积、二分图全局指派与匹配可靠性双门限，大幅抑制密集场景误关联。"),
                 ("相关误差分布式融合与全链路验证：", "给出逆方差加权非负收益边界，明晰 SCC 最优与 FCI 稳健选型规律，并独立验证共视精度与互补持续跟踪收益。"),
             ],
             fill=C_ICE, title_size=14.2, body_size=12.4, space_after=10)

    add_card(s24, 7.35, 1.18, 5.43, 2.55,
             title="攻读学士学位期间取得的创新性成果",
             items=[
                 ("国家发明专利（已受理）：", "耿钧，任东，孟美汐，周仕扬. 一种考虑双基地观测集合异构的异步航迹配准方法及系统，中国，202611690369.9[P]，2026-10-29。"),
                 ("全链路可复现仿真工程：", "建成覆盖配准、滤波、关联、融合的完整 MATLAB 仿真验证与数据溯源体系。"),
             ],
             fill=C_ICE_DARK, title_size=13.8, body_size=11.6, bar_color=C_ACCENT, space_after=6)

    add_card(s24, 7.35, 3.95, 5.43, 2.95,
             title="研究局限与后续展望",
             items=[
                 ("时空变电离层建模：", "结合电离层动态先验模型与实测探测数据，突破窗口内恒定单虚高假设。"),
                 ("复杂杂波下联合点迹关联：", "将理想链路内点迹关联扩展至真实杂波与多径干扰环境下的联合数据关联。"),
                 ("多源扩展与外场实测验证：", "进一步拓展至三源及以上分布式融合，并结合短波外场实测回波开展全链路验证。"),
             ],
             fill=C_ICE, title_size=13.8, body_size=11.6, bar_color=C_NAVY_MID, space_after=6)
    add_notes(s24, "【P24 · 约 55 秒】总结全文五项核心工作：双发单收建模、三参数联合配准与可辨识分析、BA-IMM 单源滤波、JLGA 跨源关联以及相关误差融合与覆盖互补闭环验证。本科期间围绕本课题已受理国家发明专利 1 项。后续将进一步突破恒定虚高假设、引入杂波多径点迹关联并开展三源扩展与外场实测验证。")

    # -------------------------------------------------------------------------
    # P25: 致谢与答辩结束页（与封面 P01 保持一致的纯白 + 哈工大深蓝高雅配色，首尾呼应）
    # -------------------------------------------------------------------------
    s25 = prs.slides.add_slide(blank)
    set_slide_bg(s25, C_WHITE)
    add_rect(s25, 0, 0, 0.30, 7.5, fill=C_NAVY, line=None)
    add_rect(s25, 0.30, 0, 13.033, 0.08, fill=C_NAVY, line=None)
    add_rect(s25, 0.30, 7.42, 13.033, 0.08, fill=C_NAVY, line=None)
    add_rect(s25, 9.85, 0.08, 3.483, 7.34, fill=C_ICE, line=None)
    add_rect(s25, 9.85, 0.08, 0.03, 7.34, fill=C_BORDER, line=None)

    with Image.open(LOGO_COMPACT) as im:
        ww, wh = im.size
    fl2_h = 0.68
    fl2_w = fl2_h * (ww / wh)
    s25.shapes.add_picture(str(LOGO_COMPACT), Inches(0.95), Inches(0.62),
                           width=Inches(fl2_w), height=Inches(fl2_h))

    add_textbox(s25, 0.95, 2.48, 8.40, 0.96, "敬请各位专家批评指正",
                font_size=40, bold=True, color=C_NAVY, align=PP_ALIGN.LEFT,
                valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(s25, 0.95, 3.48, 8.40, 0.45, "Thank You for Your Attention & Questions",
                font_size=14.5, color=C_MUTED, font_name=FONT_EN, align=PP_ALIGN.LEFT, margin=0.0)
    add_rect(s25, 0.95, 4.18, 2.10, 0.045, fill=C_NAVY, line=None)

    add_rect(s25, 0.95, 4.58, 7.80, 1.32, fill=C_ICE, line=C_BORDER, line_pt=0.85, rounded=True)
    add_rect(s25, 0.95, 4.76, 0.065, 0.96, fill=C_NAVY, line=None)
    add_textbox(s25, 1.28, 4.78, 7.20, 0.40,
                "答辩人：任东（2023112696）      指导教师：耿钧 副教授",
                font_size=14.0, bold=True, color=C_NAVY, margin=0.0)
    add_textbox(s25, 1.28, 5.26, 7.20, 0.38,
                "哈尔滨工业大学 · 未来技术学院 · 电子与信息工程",
                font_size=12.5, color=C_MUTED, margin=0.0)

    add_textbox(s25, 10.25, 2.85, 2.75, 0.42, "Q & A",
                font_size=26.0, bold=True, color=C_NAVY, font_name=FONT_EN, align=PP_ALIGN.LEFT, margin=0.0)
    add_rect(s25, 10.25, 3.46, 0.72, 0.035, fill=C_NAVY, line=None)
    add_textbox(s25, 10.25, 3.68, 2.75, 1.10,
                "感谢各位评委老师\n百忙之中拨冗聆听",
                font_size=13.0, color=C_MUTED, line_spacing=1.50, margin=0.0)
    add_notes(s25, "【P25 · 约 10 秒】我的汇报到此结束，衷心感谢各位评委老师的聆听，敬请各位专家批评指正！")

    prs.save(str(OUT_PPTX))
    print(f"[DONE] 已生成 25 页详尽版答辩 PPT: {OUT_PPTX}（共 {len(prs.slides)} 页，含全套演讲者备注）")


if __name__ == "__main__":
    build_deck()
