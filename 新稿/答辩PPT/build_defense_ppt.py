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
TOTAL_SLIDES = 23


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
    # P01: 封面页
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, C_WHITE)
    # 右半幅改为深蓝“研究主线”信息面板：用论文真实技术环节替代装饰性水印
    add_rect(s1, 7.55, 0, 13.333 - 7.55, 7.5, fill=C_NAVY, line=None)

    with Image.open(LOGO_COMPACT) as im:
        fw, fh = im.size
    fl_h = 0.62
    fl_w = fl_h * (fw / fh)
    s1.shapes.add_picture(str(LOGO_COMPACT), Inches(0.78), Inches(0.58), width=Inches(fl_w), height=Inches(fl_h))

    add_textbox(s1, 0.78, 1.82, 6.48, 1.55,
                "短波外辐射源双照射源\n航迹关联融合方法研究",
                font_size=36, bold=True, color=C_NAVY, line_spacing=1.20, margin=0.0)
    add_textbox(s1, 0.78, 3.56, 6.48, 0.64,
                "Research on Track Association and Fusion Method for Short-Wave\nExternal Radiation Sources with Dual Illuminators",
                font_size=12.5, color=C_MUTED, font_name=FONT_EN, line_spacing=1.22, margin=0.0)

    add_rect(s1, 0.78, 4.72, 6.18, 1.78, fill=C_ICE, line=C_BORDER, line_pt=0.85, rounded=True)
    add_rect(s1, 0.78, 4.94, 0.065, 1.34, fill=C_NAVY, line=None)
    meta_left = [
        ("答辩人：", "任东（2023112696）"),
        ("专　业：", "电子与信息工程"),
    ]
    meta_right = [
        ("指导教师：", "耿钧"),
        ("答辩日期：", "2026年12月"),
    ]
    for col_x, col_w, rows_m in [(1.08, 3.05, meta_left), (4.35, 2.30, meta_right)]:
        for idx, (k, v) in enumerate(rows_m):
            yy = 5.10 + idx * 0.56
            tb = s1.shapes.add_textbox(Inches(col_x), Inches(yy), Inches(col_w), Inches(0.38))
            tb.text_frame.word_wrap = False
            tb.text_frame.margin_left = 0
            tb.text_frame.margin_right = 0
            tb.text_frame.margin_top = 0
            tb.text_frame.margin_bottom = 0
            p = tb.text_frame.paragraphs[0]
            r1 = p.add_run(); r1.text = k; r1.font.name = FONT_CN; r1.font.size = Pt(13.2); r1.font.bold = True; r1.font.color.rgb = C_NAVY
            r2 = p.add_run(); r2.text = v; r2.font.name = FONT_CN; r2.font.size = Pt(13.2); r2.font.color.rgb = C_INK

    add_textbox(s1, 8.08, 0.67, 3.2, 0.32, "研究主线",
                font_size=14.2, bold=True, color=C_LIGHT_BLUE, margin=0.0)
    roadmap = [
        ("01", "双照射源观测建模", "天波双基地量测与场景构建"),
        ("02", "双照射源时空配准", "三参数联合标定与可辨识分析"),
        ("03", "单源机动目标滤波", "BA-IMM 双层滤波与协方差一致性"),
        ("04", "跨照射源航迹关联", "四维联合似然与全局优化指派"),
        ("05", "分布式融合与航迹接力", "相关误差融合与覆盖互补"),
    ]
    for idx, (num, head, sub) in enumerate(roadmap):
        cy = 1.38 + idx * 1.095
        add_rect(s1, 8.08, cy, 4.71, 0.93, fill=C_NAVY_CARD, line=C_NAVY_EDGE, line_pt=0.7, rounded=True)
        add_textbox(s1, 8.25, cy + 0.22, 0.48, 0.38, num,
                    font_size=15.2, bold=True, color=C_LIGHT_BLUE, font_name=FONT_EN, margin=0.0)
        add_textbox(s1, 8.82, cy + 0.14, 3.80, 0.35, head,
                    font_size=15.4, bold=True, color=C_WHITE, margin=0.0)
        add_textbox(s1, 8.82, cy + 0.51, 3.80, 0.29, sub,
                    font_size=10.5, color=C_ON_NAVY_DIM, margin=0.0)
    add_notes(s1, "【P01 · 约 20 秒】各位评委老师好！我是电子与信息工程专业的任东，指导教师是耿钧老师。今天我汇报的题目是《短波外辐射源双照射源航迹关联融合方法研究》。")

    # -------------------------------------------------------------------------
    # P02: 汇报目录与全链路技术路线
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_content_chrome(s2, "CONTENTS", "汇报提纲与全链路技术路线", 2)

    chapters = [
        ("01", "研究背景与天波建模", "双发单收体制、物理量测方程与 ADS-B 驱动场景"),
        ("02", "双照射源时空配准", "三参数联合最大似然标定与 Fisher 可辨识机理"),
        ("03", "单源机动目标滤波", "BA-IMM 双层滤波设计与 7 场景消融对比验证"),
        ("04", "跨照射源航迹关联", "JLGA 四维联合似然与匹配可靠性判别"),
        ("05", "分布式融合与航迹接力", "相关误差边界、SCC/BC/CI/FCI 与覆盖互补闭环"),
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
    add_content_chrome(s3, "01  研究背景", "短波外辐射源体制特点与四项核心挑战", 3)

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
    add_content_chrome(s4, "02  天波量测建模", "“双发单收”天波双基地量测模型与误差参数", 4)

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
    # P05: 第 2 章 两种站点布设几何与数据驱动场景构造
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_content_chrome(s5, "02  布设与场景", "两类站点布设方案与实测 ADS-B 驱动设计", 5)

    add_picture_fit(s5, PICS / "fig2_1_layout.png", 0.55, 1.18, 12.23, 3.22,
                    frame=True, caption="（a）近共视布设：单接收站共用 45° 宽波束，聚焦融合机理对比；（b）覆盖互补布设：双 15° 波束错开指向，聚焦全链路验证")

    add_styled_table(
        s5, 0.55, 4.54, 7.15, 2.36,
        headers=["几何布设参数", "近共视布设（6.5 节）", "覆盖互补布设（3–5 / 6.6 节）"],
        rows=[
            ["共用接收站 Rx", "105.25°E, 30.15°N", "92.50°E, 31.45°N"],
            ["发射站 Tx1 / 基线", "101.25°E, 31.15°N（399 km）", "88.50°E, 31.45°N（379 km）"],
            ["发射站 Tx2 / 基线", "101.25°E, 29.15°N（399 km）", "88.61°E, 29.46°N（433 km）"],
            ["接收波束指向 / 宽度", "双链路共用 93° / 45° 宽波束", "83.53°（北）/ 92.73°（南）各 15°"],
            ["责任距离范围 / 共视特征", "1 000–2 000 km · 近似全共视", "1 100–2 000 km · 共视带 142 km"],
        ],
        col_widths=[1.85, 2.55, 2.75], font_size=9.7
    )

    add_card(s5, 7.90, 4.54, 4.88, 2.36,
             title="ADS-B 真实航迹数据驱动与防泄漏机制",
             items=[
                 ("真实运动学真值：", "采用民航实测 ADS-B 航迹作为真实位置与速度轨迹，避免纯理想模型过于乐观。"),
                 ("统一弧长口径：", "覆盖判定与群距离反演全链路统一采用地球大圆弧长口径，消除弦长/弧长偏差。"),
                 ("标校/评估严格分离：", "按采集时段划分为独立标校集（用于第 3 章标定）与评价集（用于第 4–6 章测试），杜绝数据泄漏。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=10.8, space_after=3)
    add_notes(s5, "【P05 · 约 55 秒】为兼顾机理拆解与全链路检验，本文设计了两套单接收站布设：左侧近共视布设共用 45 度宽波束，消除视场切出干扰，专用于第 6.5 节四融合算法横向对比；右侧覆盖互补布设由同一接收站形成南北错开的两个 15 度波束，产生 142 km 共视带，用于第 3 至 5 章和第 6.6 节全链路测试。同时按时段严格分离标校集与评价集，杜绝数据泄漏。")

    # -------------------------------------------------------------------------
    # P06: 第 2 章 覆盖互补主场景有效覆盖结构与空间分布
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_content_chrome(s6, "02  主场景统计", "覆盖互补主场景有效覆盖结构与空间分布", 6)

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

    add_picture_fit(s6, PICS / "fig2_3_density.png", 0.55, 2.46, 7.15, 4.44,
                    frame=True, caption="主场景有效覆盖构成（仅链路1: 1 783 / 仅链路2: 1 992 / 共视: 1 325）及并集增益")
    add_picture_fit(s6, PICS / "fig2_4_tracks.png", 7.92, 2.46, 4.86, 4.44,
                    frame=True, caption="主场景航迹空间覆盖分段（蓝: 仅链路1 / 绿: 仅链路2 / 紫: 共视）")
    add_notes(s6, "【P06 · 约 45 秒】在 63 段真实 ADS-B 航迹驱动的主场景中，统一大圆弧长口径下共有 5 100 个有效目标帧，其中仅链路 1 可见 1 783 帧、仅链路 2 可见 1 992 帧、双源共视 1 325 帧（占比 26%）。双源并集较单源分别扩展了 64.1% 和 53.8%，在 107.4 度经线上形成 142 km 共视过渡带和 604 km 总覆盖跨度，既保证了共视融合，又凸显了跨区航迹接力的必要性。")

    # -------------------------------------------------------------------------
    # P07: 第 3 章 三参数联合最大似然时空配准模型
    # -------------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_content_chrome(s7, "03  时空配准模型", "三参数联合最大似然时空配准与位置重解算", 7)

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
    add_content_chrome(s8, "03  可辨识机理", "Fisher 信息矩阵与标校数据几何条件分析", 8)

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
    add_content_chrome(s9, "03  时空配准验证", "转弯航迹校正、50 种子标校精度与虚高失配抑制", 9)

    add_picture_fit(s9, PICS / "fig3_registration_demo.png", 0.55, 1.18, 5.45, 5.72,
                    frame=True, caption="ADS-B 转弯航迹（77 帧）配准前/后对比：RMSE 由 93.1 km 压降至 31.5 km")

    add_styled_table(
        s9, 6.22, 1.18, 6.56, 2.48,
        headers=["链路(样本数)", "参数", "真值", "估计均值", "样本标准差", "CRLB 下界"],
        rows=[
            ["链路 1 (4 215)", "h / km", "320", "320.323", "1.053", "0.921"],
            ["链路 1 (4 215)", "ΔR / km", "20", "19.547", "1.467", "1.286"],
            ["链路 1 (4 215)", "Δθ / °", "-3.0", "-3.000", "0.0163", "0.0154"],
            ["链路 2 (5 575)", "h / km", "320", "320.188", "1.553", "1.517"],
            ["链路 2 (5 575)", "ΔR / km", "-15", "-15.338", "2.111", "2.128"],
            ["链路 2 (5 575)", "Δθ / °", "3.5", "3.503", "0.0220", "0.0201"],
        ],
        col_widths=[1.48, 0.96, 0.72, 1.08, 1.16, 1.16], font_size=9.8
    )

    add_picture_fit(s9, PICS / "fig3_2_e7_mismatch.png", 6.22, 3.78, 6.56, 3.12,
                    frame=True, caption="50 种子初始虚高失配（0–40 km）对照：三参数配准彻底阻断失配向后端融合传导")
    add_notes(s9, "【P09 · 约 55 秒】配准实验给出三组硬证据：左图 77 帧真实转弯航迹配准后，逐点定位 RMSE 由 93.1 km 大幅压降至 31.5 km；右上表 50 种子统计表明，双链路三参数均实现无偏估计，标准差贴近 CRLB 理论下界的 0.99 至 1.14 倍；右下对照实验证实，若不配准，40 km 虚高失配会使后端融合增益从 13% 骤降至 3% 以下，而三参数配准彻底消除了失配传导。")

    # -------------------------------------------------------------------------
    # P10: 第 4 章 7 类验证场景与 BA-IMM 双层协同滤波架构
    # -------------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_content_chrome(s10, "04  单源滤波架构", "7 类验证场景体系与 BA-IMM 双层协同滤波架构", 10)

    add_picture_fit(s10, PICS / "fig4_1_baimm_structure.png", 0.55, 1.18, 6.45, 3.78,
                    frame=True, caption="BA-IMM 双层协同滤波架构：上层先验标定与期望模态交互 + 下层有界协方差自适应推断")

    add_card(s10, 0.55, 5.08, 6.45, 1.82,
             title="为什么传统 IMM-UKF 在天波场景表现受限？",
             items=[
                 ("先验失配与步长僵化：", "人工预设大转弯锚点与固定转移矩阵，面对 30 s 采样 + 40% 漏检跨步转移失真。"),
                 ("协方差低估传导：", "粗量测与机动切换瞬间易出现预测协方差偏小，导致下游关联门限误拒与融合失调。"),
                 ("短航迹过拟合：", "在线转移矩阵自适应（ATPM）或无界全矩阵膨胀（VB）在 40 帧有效更新内极易发散。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=10.8, bar_color=C_ACCENT, space_after=3)

    add_picture_fit(s10, PICS / "fig4_0_scenarios.png", 7.22, 1.18, 5.56, 3.78,
                    frame=True, caption="第 4 章 7 类单源机动验证场景（S1–S3 受控仿真 + A1–A4 实测 ADS-B 航迹）")

    add_card(s10, 7.22, 5.08, 5.56, 1.82,
             title="BA-IMM 双层解耦设计思想",
             items=[
                 ("上层（模型交互层）：", "以民航统计先验标定 5 锚点，结合 CTMC 变步长转移与置信收缩第 6 期望模态（EMA）连续逼近转弯率。"),
                 ("下层（子滤波更新层）：", "引入单侧有界标量预测协方差膨胀校准机动滞后，同时严格保留标准高斯似然与完整混合矩输出。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.0, bar_color=C_NAVY, space_after=4)
    add_notes(s10, "【P10 · 约 55 秒】进入第 4 章单源机动目标滤波。针对天波 30 秒采样、40% 漏检、粗量测与短航迹特点，我们先构建了包含 4 类受控多转弯和 3 条实测 ADS-B 航迹在内的 7 类验证场景，并提出双层协同的有界自适应交互式多模型算法 BA-IMM：上层负责物理先验与期望模态交互，下层负责有界标量协方差自适应更新，兼顾定位精度与协方差自洽性。")

    # -------------------------------------------------------------------------
    # P11: 第 4 章 BA-IMM 三项核心机制数学原理
    # -------------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_content_chrome(s11, "04  BA-IMM 机理", "BA-IMM 三项核心机制与数学表达", 11)

    add_picture_fit(s11, PICS / "fig4_2_adsb_prior.png", 0.55, 1.18, 12.23, 2.55,
                    frame=True, caption="（a）实测民航 ADS-B 巡航转弯率分布与对称五锚点标定；（b）连续时间马尔可夫链模态保持概率随漏检跨步的演化")

    ba_cards = [
        ("创新 1：先验五锚点 + CTMC 变步长转移",
         "eq4_7_ctmc",
         "由实测巡航数据标定对称五锚点 Ω₀ = {0, ±0.22, ±0.85} °/s 及异质过程噪声 q₅，利用连续时间马尔可夫生成元矩阵指数统一处理漏检 1–3 帧跨步转移，克服固定离散转移矩阵失真。",
         C_NAVY),
        ("创新 2：置信收缩期望模态（EMA）",
         "eq4_6_ema",
         "引入第 2 号高过程噪声缓冲模态承载连续转弯率估计值 ω̂；直飞段转弯锚点概率远小于 λ₀，估计值被平滑拉回零附近，防止噪点误切模；转弯段快速逼近真实连续机动率。",
         C_NAVY_MID),
        ("创新 3：单侧有界标量预测协方差膨胀",
         "eq4_14_cov_inflation",
         "在 UKF 更新层基于后验二阶残差矩做 2 步迭代标量校准，彻底杜绝无界矩阵发散与负定风险，同时保留标准高斯似然与完整混合矩输出。",
         C_ACCENT),
    ]
    cw3_list = [3.72, 3.82, 4.22]
    cg3 = 0.235
    for i, (h, eq, desc, col) in enumerate(ba_cards):
        cw3 = cw3_list[i]
        cx = 0.55 + sum(cw3_list[:i]) + i * cg3
        add_rect(s11, cx, 3.88, cw3, 3.02, fill=C_ICE, line=C_BORDER, line_pt=0.75, rounded=True)
        add_rect(s11, cx, 4.00, 0.06, 2.78, fill=col, line=None)
        add_textbox(s11, cx + 0.16, 3.98, cw3 - 0.24, 0.34, h, font_size=12.6, bold=True, color=C_NAVY, margin=0.0)
        add_rect(s11, cx + 0.16, 4.36, cw3 - 0.28, 0.98, fill=C_WHITE, line=C_BORDER, line_pt=0.65, rounded=True)
        add_formula_images(s11, eq, cx + 0.22, 4.42, cw3 - 0.40, 0.86, max_scale=1.45)
        add_textbox(s11, cx + 0.16, 5.44, cw3 - 0.26, 1.34, desc, font_size=11.0, color=C_INK,
                    line_spacing=1.26, margin=0.0)
    add_notes(s11, "【P11 · 约 60 秒】这一页给出 BA-IMM 的三个数学核心：第一，由实测 ADS-B 转弯率直方图统计标定对称五锚点，并用连续时间马尔可夫生成元矩阵指数 exp(G6 Δt) 自动适配任意漏检间隔；第二，利用第 2 号高噪声缓冲模态运行置信收缩期望模态 EMA，直飞时向零点收缩防误切模，机动时连续跟踪转弯率；第三，在 UKF 更新层对预测协方差施加 [1, 4] 单侧有界标量膨胀，温和校准机动滞后且绝不发散。")

    # -------------------------------------------------------------------------
    # P12: 第 4 章 9 种算法 7 场景 × 50 种子综合性能对比
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_content_chrome(s12, "04  滤波算法对比", "9 种算法 7 场景 × 50 种子精度与一致性对比", 12)

    kpis4 = [
        ("15.51 / 21.71 km", "双链路全帧 RMSE 最优", "较 CV-UKF/Orig-IMM 显著改善", C_NAVY),
        ("3.20 / 3.12", "NIS 均值最贴近理论 3.0", "克服粗量测下的协方差低估", C_TEAL),
        ("84.7% / 88.1%", "4D NEES 覆盖率首位", "2D 95% 椭圆达 93.1% / 94.3%", C_ACCENT),
        ("A0 → A3 单调增益", "三项改进逐步消融证实", "每步配对 Wilcoxon 检验 p < 10⁻⁴", C_NAVY_MID),
    ]
    for i, (v, l, sub, vc) in enumerate(kpis4):
        add_kpi_card(s12, 0.55 + i * (kw + kgap), 1.15, kw, 1.08, v, l, sub, value_color=vc, val_size=20)

    add_picture_fit(s12, PICS / "fig4_3_sota_compare.png", 0.55, 2.36, 6.25, 4.54,
                    frame=True, caption="9 种单源滤波算法双链路误差对比、A0→A3 消融与协方差一致性分布")

    add_styled_table(
        s12, 7.00, 2.36, 5.78, 2.86,
        headers=["代表算法", "R1 全帧", "R1 转弯", "R1 NIS", "R1 95%", "R2 全帧", "R2 95%"],
        rows=[
            ["CV-UKF", "16.38", "16.34", "5.49", "88.2%", "22.19", "91.1%"],
            ["Orig-IMM", "16.38", "15.44", "4.00", "91.5%", "23.20", "93.6%"],
            ["Std-IMM", "16.07", "15.68", "4.49", "90.6%", "22.07", "91.8%"],
            ["Bayes-ATPM", "16.23", "15.84", "4.32", "90.8%", "22.35", "91.7%"],
            ["VB-IMM", "15.66", "15.43", "2.56", "90.2%", "22.00", "91.2%"],
            ["SAFE-IMM", "15.80", "15.46", "4.50", "91.7%", "21.84", "93.2%"],
            ["BA-IMM（本文）", "15.51", "15.20", "3.20", "93.1%", "21.71", "94.3%"],
        ],
        col_widths=[1.34, 0.72, 0.72, 0.70, 0.78, 0.74, 0.78], font_size=9.4, highlight_row=6
    )

    add_card(s12, 7.00, 5.34, 5.78, 1.56,
             title="竞品局限与 BA-IMM 胜出机理",
             items=[
                 ("ATPM 过拟合：", "40 帧短航迹下在线估计转移矩阵受噪声劣化，不及固定矩阵。"),
                 ("VB / SAFE 协方差失真：", "无界膨胀或硬 WTA 门控压低部分 RMSE，却劣化 4D NEES，不利下游关联融合；BA-IMM 同步实现双项最优。"),
             ],
             fill=C_ICE, title_size=12.6, body_size=10.5, space_after=3)
    add_notes(s12, "【P12 · 约 60 秒】在 7 场景乘 50 种子对照实验中，BA-IMM 在链路 1 和链路 2 全帧位置 RMSE 分别降至 15.51 和 21.71 km，均居 9 种算法首位。更关键的是协方差一致性：BA-IMM 的 NIS 为 3.20 和 3.12（最贴近三维理论值 3.0），二维 95% 误差椭圆覆盖率达 93.1% 和 94.3%，克服了 VB-IMM 过度保守与 SAFE-IMM 协方差低估的缺陷。")

    # -------------------------------------------------------------------------
    # P13: 第 4 章 逐步消融定量分析与典型场景单源跟踪示例
    # -------------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_content_chrome(s13, "04  消融与示例", "BA-IMM（A0→A3）逐步消融与典型场景跟踪演化", 13)

    add_styled_table(
        s13, 0.55, 1.18, 12.23, 1.98,
        headers=["消融配置（50 种子 × 7 场景）", "R1 全帧", "R1 漏检", "R1 转弯", "R1 95%椭圆", "R2 全帧", "R2 转弯", "R2 NIS", "R2 95%椭圆"],
        rows=[
            ["A0：5 模型先验基准（Ω₀ + CTMC）", "16.20 km", "18.07 km", "15.99 km", "89.4%", "22.31 km", "23.45 km", "5.34", "90.7%"],
            ["A1：+ 单侧有界标量协方差膨胀", "15.79 km", "17.65 km", "15.49 km", "92.2%", "21.99 km", "23.03 km", "3.40", "93.5%"],
            ["A2：+ 6 模型高噪声缓冲（无 EMA）", "15.67 km", "17.50 km", "15.38 km", "92.5%", "21.85 km", "22.84 km", "3.16", "93.8%"],
            ["A3：+ 置信收缩 EMA（完整 BA-IMM）", "15.51 km", "17.33 km", "15.20 km", "93.1%", "21.71 km", "22.64 km", "3.12", "94.3%"],
        ],
        col_widths=[3.25, 1.05, 1.05, 1.05, 1.18, 1.05, 1.05, 1.00, 1.55], font_size=9.7, highlight_row=3
    )

    add_picture_fit(s13, PICS / "fig4_4_tracking_demo.png", 0.55, 3.30, 7.65, 3.60,
                    frame=True, caption="受控多转弯 S2 与真实 ADS-B 航迹 T06677 单源跟踪轨迹、模态概率演化与瞬时误差时序")

    add_card(s13, 8.42, 3.30, 4.36, 3.60,
             title="逐步消融与模态演化深度解读",
             items=[
                 ("A1 贡献最大跃升：", "标量膨胀使 R1/R2 RMSE 降 0.41/0.32 km，R2 NIS 从 5.34 骤回归至 3.40，95% 椭圆升 2.8%。"),
                 ("A2+A3 持续增益：", "高噪声缓冲叠加置信收缩 EMA 再降 0.28 km（每步 p < 10⁻⁴），R2 NIS 稳定在 3.12。"),
                 ("模态切换干净敏捷：", "直飞段匀速模态概率稳居 0.90 以上零误切模；转弯段 EMA 与锚点迅速接管；面对 40–56 km 逐点尖峰与连续漏检保持最平滑误差包络。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.0, space_after=5)
    add_notes(s13, "【P13 · 约 55 秒】上表剥离了三项改进的独立贡献：A0 到 A3 每一步都带来统计显著的单调增益，其中 A1 有界标量膨胀对协方差一致性改善最显著，A2 与 A3 进一步削减转弯与漏检外推误差。下方单次跟踪示例可见，直飞时匀速模态概率稳居 0.9 以上，三段转弯切换敏捷，面对 50 公里量级观测尖峰误差包络最平滑。")

    # -------------------------------------------------------------------------
    # P14: 第 5 章 跨照射源航迹关联：JLGA 方法与数学公式
    # -------------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank)
    add_content_chrome(s14, "05  跨源航迹关联", "四维联合似然全局航迹关联方法（JLGA）", 14)

    add_picture_fit(s14, PICS / "fig5_1_jlga_flow.png", 0.55, 1.16, 12.23, 3.10,
                    frame=True, caption="JLGA 跨照射源航迹关联与系统航迹统一管理流程（承接第 4 章 BA-IMM 四维状态与协方差）")

    mods = [
        ("① 4D 速度正则化似然比",
         "eq5_3_llr",
         "联合位置与速度四维状态，在速度块引入 60 m/s 的正则化缓冲项，抑制转弯滞后，区分同位置异向交叉目标。",
         C_NAVY),
        ("② 折扣截断证据累积",
         "eq5_4_sprt",
         "遗忘因子 γ = 0.85（有效记忆 6.7 帧）配合下截断门限 −3.0，防止伴飞误差长期累积与起始负分锁死。",
         C_NAVY_MID),
        ("③ 正得分候选全局指派",
         "eq5_5_assign",
         "仅在正得分自由候选集合上用最短增广路径求全局总分最大一对一匹配，彻底避免贪心局部抢占冲突。",
         C_TEAL),
        ("④ 匹配可靠性双门限确认",
         "eq5_6_margin",
         "无竞争时采用确认阈值 5.30；存在邻近竞争候选时切换至更严格的 10.0，以最优与次优方案的得分裕度抑制误关联，并将互补单源合并统一至同一准则。",
         C_ACCENT),
    ]
    mw4 = 2.90
    mgap = 0.21
    for i, (h, eq, note, col) in enumerate(mods):
        cx = 0.55 + i * (mw4 + mgap)
        add_rect(s14, cx, 4.40, mw4, 2.52, fill=C_ICE, line=C_BORDER, line_pt=0.75, rounded=True)
        add_rect(s14, cx, 4.50, 0.055, 2.32, fill=col, line=None)
        add_textbox(s14, cx + 0.14, 4.48, mw4 - 0.22, 0.30, h, font_size=12.4, bold=True, color=C_NAVY, margin=0.0)
        add_rect(s14, cx + 0.14, 4.82, mw4 - 0.24, 0.58, fill=C_WHITE, line=C_BORDER, line_pt=0.6, rounded=True)
        add_formula_images(s14, eq, cx + 0.165, 4.88, mw4 - 0.29, 0.46, max_scale=1.30)
        add_textbox(s14, cx + 0.14, 5.48, mw4 - 0.22, 1.34, note, font_size=10.4, color=C_INK, line_spacing=1.20, margin=0.0)
    add_notes(s14, "【P14 · 约 60 秒】第 5 章承接 BA-IMM 输出的四维状态和一致协方差，提出四维联合似然全局航迹关联方法 JLGA。核心包含四步：第一，速度正则化四维对数似然比，兼顾航向辨别力与转弯鲁棒性；第二，折扣截断累积抑制长期伴飞偏差；第三，仅在正得分自由候选上执行二分图全局一对一指派；第四，对存在邻近竞争的目标施加严格匹配可靠性得分裕度门限 B1=10.0，统一接入与单源合并准则。")

    # -------------------------------------------------------------------------
    # P15: 第 5 章 四类验证场景 50 种子五算法横向对比
    # -------------------------------------------------------------------------
    s15 = prs.slides.add_slide(blank)
    add_content_chrome(s15, "05  关联多场景对比", "四类验证场景（S1–S4）50 种子五算法横向对比", 15)

    add_picture_fit(s15, PICS / "fig5_2_method_compare.png", 0.55, 1.18, 6.25, 5.72,
                    frame=True, caption="S1 常规、S2 近距平行、S3 密集交汇、S4 高并发（峰 27）50 种子对比")

    add_styled_table(
        s15, 7.00, 1.18, 5.78, 3.12,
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
        col_widths=[0.95, 1.65, 0.85, 0.85, 0.72, 0.76], font_size=9.3, highlight_row=7
    )

    add_card(s15, 7.00, 4.44, 5.78, 2.46,
             title="多场景性能分化与延迟-精度工程权衡",
             items=[
                 ("全场景代价最低：", "相对各场景最优基线，JLGA 加权关联代价分别大幅下降 52.6%（S1）、58.8%（S2）、96.1%（S3）和 61.6%（S4）。"),
                 ("高歧义零误关联：", "在 17.2 km 近距平行（S2）与 8 目标密集交汇（S3）全部 50 种子中均保持 100% 查准率、0 误关联。"),
                 ("可接受延迟代价：", "S4 高并发下确认延迟 7.98 帧（较 DualGate 多 0.87 帧），以约 1 帧单源维持换取误关联从 4.22 骤降至 0.62 对，工程价值显著。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=10.8, space_after=4)
    add_notes(s15, "【P15 · 约 60 秒】在覆盖低并发常规走廊、17.2 公里近距平行、8 目标密集交汇和峰值并发 27 目标并叠加配准残差的 S4 走廊四类场景中，JLGA 相对各场景最优传统方法将加权关联代价降低 52.6% 至 96.1%。特别是在 S2 平行和 S3 密集交汇中全部 50 个随机种子实现零误关联；在 S4 极端高并发下仅增加不足 1 帧确认延迟，就将误关联从 4.22 对压降至 0.62 对。")

    # -------------------------------------------------------------------------
    # P16: 第 5 章 关键模块消融分析与主场景跟踪效果
    # -------------------------------------------------------------------------
    s16 = prs.slides.add_slide(blank)
    add_content_chrome(s16, "05  消融与演示", "JLGA 模块消融（A0→A3）与主场景跨源关联效果", 16)

    add_picture_fit(s16, PICS / "fig5_3_decompose.png", 0.55, 1.18, 6.05, 3.30,
                    frame=True, caption="（a）固定窗口确认判别力分析；（b）高歧义场景 A0→A3 归一化关联代价消融")

    add_styled_table(
        s16, 0.55, 4.62, 6.05, 2.28,
        headers=["消融配置（50 种子）", "S2 误/代价", "S3 误/代价", "S4 误/代价", "S4 查准率"],
        rows=[
            ["A0：双门限基线", "0.04 / 0.34", "0.36 / 2.64", "4.30 / 31.64", "91.57%"],
            ["A1：4D 似然+折扣(贪心)", "0.08 / 0.68", "0.10 / 0.80", "5.52 / 35.44", "89.94%"],
            ["A2：+ 二分图全局指派", "0.12 / 0.92", "0.08 / 0.66", "5.38 / 34.58", "90.20%"],
            ["A3：+ 匹配可靠性判别(JLGA)", "0.00 / 0.14", "0.00 / 0.10", "0.62 / 11.66", "98.73%"],
        ],
        col_widths=[2.18, 0.96, 0.96, 1.07, 0.88], font_size=9.3, highlight_row=3
    )

    add_picture_fit(s16, PICS / "fig5_4_tracking_demo.png", 6.82, 1.18, 5.96, 3.70,
                    frame=True, caption="S4 高并发真实 ADS-B：双门限法误关联偏离（最大 93.3 km）vs JLGA 准确贴合")

    add_card(s16, 6.82, 5.02, 5.96, 1.88,
             title="消融揭示的协同机理与真实 ADS-B 验证",
             items=[
                 ("A1 攻克异向交叉：", "四维似然使 S3 误关联从 0.36 降至 0.10 对，但单门限在平行/高并发簇内易过早误确认。"),
                 ("A3 显著压低高并发误关联：", "叠加匹配可靠性双门限后，S4 误关联从 5.38 骤降至 0.62 对；右图真实大回环中 DualGate 被拉直偏离，JLGA 稳健贴合真值。"),
             ],
             fill=C_ICE, title_size=12.8, body_size=10.8, space_after=4)
    add_notes(s16, "【P16 · 约 55 秒】消融实验清晰展示了各模块的互补作用：仅引入 4D 似然和全局指派在密集交叉 S3 效果很好，但缺少匹配可靠性保护时在 S4 高并发场景会过早确认；引入 A3 匹配得分裕度双门限后，误关联骤降近 90%。右侧给出了高并发实测走廊的真实目标轨迹对比，传统方法被拉偏而 JLGA 稳健贴合真值。")

    # -------------------------------------------------------------------------
    # P17: 第 6 章 相关误差下的分布式融合理论与非负收益边界
    # -------------------------------------------------------------------------
    s17 = prs.slides.add_slide(blank)
    add_content_chrome(s17, "06  融合误差机理", "相关误差下的非负增益边界与相关性诊断", 17)

    add_picture_fit(s17, PICS / "fig6_3_fusion_spatial.png", 0.55, 1.18, 6.05, 4.15,
                    frame=True, caption="近共视真实 ADS-B 航迹多算法融合空间轨迹与误差对比（SCC/FCI 平滑居中，CI 跳变明显）")

    add_card(s17, 0.55, 5.45, 6.05, 1.45,
             title="双链路误差为什么存在正相关（ρ > 0）？",
             body="在无反馈分布式架构下，两链路虽量测噪声独立，但观测同一机动目标、共享相似的运动学过程噪声与模型失配误差，导致局部估计误差呈现低中度正相关（实测池化相关系数约为 0.16–0.26）。",
             fill=C_ICE, title_size=13.0, body_size=11.3, bar_color=C_NAVY_MID)

    add_formula_box(s17, 6.82, 1.18, 5.96, 1.32,
                    "1. 无反馈线性融合方差模型与非负收益解析边界",
                    ["eq6_10_scc_var", "eq6_11_gain_bound"],
                    "当精度不对称 k = 2 时边界降至 ρ = 0.31；k = 3 时仅 0.19，超界即引发融合负增益！",
                    max_scale=1.55, gap=0.20, bar_color=C_ACCENT)

    add_card(s17, 6.82, 2.66, 5.96, 2.15,
             title="精度与一致性双维度评价体系",
             items=[
                 ("三项精度增益口径：", "统一以同帧较优单源（链路 1）为基准，同步统计 RMSE、误差中位数与 P90 相对降幅及负增益种子占比。"),
                 ("协方差自洽性口径：", "以 2D 归一化估计误差平方（NEES，理想均值 2.0）与 95% 置信椭圆实测覆盖率评估融合协方差可信度。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.2, space_after=5)

    add_card(s17, 6.82, 4.96, 5.96, 1.94,
             title="核心方法论：共视精度与互补接力严格解耦",
             items=[
                 ("近共视单变量对比（6.5 节）：", "在 45° 共用宽波束下隔离视场切出干扰，纯净评估四种融合算法优劣。"),
                 ("覆盖互补分段核算（6.6 节）：", "严禁直接拿双源段 RMSE 与单源段 RMSE 差值冒充融合增益，必须分口径独立核算共视融合精度与互补航迹长度比。"),
             ],
             fill=C_ICE, title_size=13.0, body_size=11.0, bar_color=C_TEAL, space_after=4)
    add_notes(s17, "【P17 · 约 60 秒】第 6 章从理论上剖析为什么双源融合不一定优于较优单源。虽然双链路观测噪声独立，但共同目标机动与模型失配会引入误差正相关 ρ。我们推导出逆方差加权的非负收益边界 ρ ≤ (1+k²)/(2k³)：当链路精度不对称度 k 增大到 2 时，相关性超过 0.31 就会产生负增益。同时确立了精度加一致性双口径评价以及共视精度与互补接力严格解耦的原则。")

    # -------------------------------------------------------------------------
    # P18: 第 6 章 四种典型分布式融合准则公式与理论比较
    # -------------------------------------------------------------------------
    s18 = prs.slides.add_slide(blank)
    add_content_chrome(s18, "06  融合准则比较", "四种典型分布式航迹融合准则公式与特性对比", 18)

    f_cards = [
        ("SCC · 简单凸组合", "eq6_14_scc", "忽略互协方差 P₁₂；解析闭式、数值最稳", C_NAVY, 1.75, 0.14),
        ("近似 BC · Bar-Shalom–Campo", ["eq6_16_bc_gain", "eq6_17_bc_state"], "经典式显式计入 P₁₂；本文无反馈多模型近似递推下易失配", C_NAVY_MID, 1.25, 0.22),
        ("CI · 协方差交叉", "eq6_19_ci_cov", "对任意未知相关严格保守一致；需一维寻优", C_TEAL, 1.70, 0.14),
        ("FCI · 快速协方差交叉", "eq6_22_fci_weight", "由协方差迹的倒数解析赋权；低算力且保守稳健", C_ACCENT, 1.52, 0.14),
    ]
    fw2 = 6.00
    for idx, (t, eq, nt, col, ms, gp) in enumerate(f_cards):
        col_i = idx % 2
        row_i = idx // 2
        fx = 0.55 + col_i * (fw2 + 0.23)
        fy = 1.14 + row_i * 1.43
        add_formula_box(s18, fx, fy, fw2, 1.30, t, eq, nt, bar_color=col,
                        max_scale=ms, gap=gp, direction="row")

    add_styled_table(
        s18, 0.55, 4.02, 12.23, 2.88,
        headers=["融合算法", "相关性假设", "计算复杂度", "融合协方差特性", "在本文无反馈天波双照射源架构中的适用性"],
        rows=[
            ["SCC（简单凸组合）", "假设独立 (P₁₂ = 0)", "极低（解析）", "正相关下略偏乐观", "低中度正相关下精度增益与数值稳定性综合最优（主选方案）"],
            ["近似 BC", "显式递推近似 P₁₂", "中（有状态）", "近似失配、个别帧病态", "无反馈 IMM 前端无闭式公共过程噪声映射，差分矩阵偶发失稳"],
            ["CI（最小行列式）", "任意未知相关", "高（1D 寻优）", "严格保守一致", "双链路误差椭圆细长且精度不对称时权重过度偏向强站、增益折半"],
            ["FCI（快速 CI）", "任意未知相关", "低（迹倒数）", "偏保守一致（零低估）", "兼顾高精度增益与严格防协方差低估，最适合作为保守稳健备选"],
        ],
        col_widths=[1.85, 1.65, 1.35, 1.95, 5.43], font_size=10.0, highlight_row=0, left_align_cols=(0, 4)
    )
    add_notes(s18, "【P18 · 约 50 秒】这一页系统对比了本文评估的四种典型分布式融合准则的数学公式与工程特性：SCC 解析简洁、数值最稳；近似 BC 试图递推互协方差 P12，但在无反馈多模型前端下缺乏精确映射；CI 严格保守但一维寻优在细长不对称椭圆下易过度偏置；FCI 由协方差迹的倒数解析赋权，兼具低复杂度与保守一致性。")

    # -------------------------------------------------------------------------
    # P19: 第 6 章 双发单收近共视场景 50 种子四融合算法横向对比
    # -------------------------------------------------------------------------
    s19 = prs.slides.add_slide(blank)
    add_content_chrome(s19, "06  融合算法验证", "双发单收近共视场景 50 种子四融合算法横向验证", 19)

    add_picture_fit(s19, PICS / "fig6_2_fusion_compare.png", 0.55, 1.15, 6.18, 3.24,
                    frame=True, caption="近共视 50 种子（46011–46060，池化相关系数 0.258）精度与一致性统计")
    add_picture_fit(s19, PICS / "fig6_3_fusion_spatial.png", 6.92, 1.15, 5.86, 3.24,
                    frame=True, caption="近共视真实 ADS-B 空间对比：CI 剧烈跳变 vs SCC/FCI 平滑贴合真值")

    add_styled_table(
        s19, 0.55, 4.52, 7.68, 2.38,
        headers=["融合算法", "RMSE / km", "中位数 / P90", "RMSE 增益", "2D NEES", "95% 椭圆", "负增益(R/M/P)"],
        rows=[
            ["SCC（综合最优）", "13.21", "8.12 / 21.54", "+12.98%", "2.72", "88.7%", "0 / 0 / 1"],
            ["近似 BC", "13.41", "8.21 / 21.71", "+11.61%", "失稳", "83.8%", "2 / 2 / 1"],
            ["CI（最小行列式）", "14.36", "9.06 / 23.27", "+5.46%", "2.10", "93.6%", "4 / 7 / 5"],
            ["FCI（稳健备选）", "13.43", "8.35 / 21.85", "+11.56%", "1.63", "96.7%", "1 / 0 / 1"],
        ],
        col_widths=[1.48, 0.92, 1.26, 0.98, 0.85, 0.92, 1.27], font_size=10.0, highlight_row=0
    )

    add_card(s19, 8.44, 4.52, 4.34, 2.38,
             title="实验发现与工程选型指南",
             items=[
                 ("SCC 精度严格领先：", "三项误差均最优（p<2.5×10⁻⁸），较 R1 的 15.21 km 降 12.98%，且 RMSE/中位无负增益。"),
                 ("FCI 保守稳健：", "保留 +11.56% 增益同时 95% 覆盖率达 96.7%（NEES 1.63），彻底规避低估。"),
                 ("BC / CI 局限验证：", "近似 BC 个别帧差分矩阵失稳；CI 增益折半至 +5.46%。"),
             ],
             fill=C_ICE, title_size=12.8, body_size=10.8, bar_color=C_NAVY, space_after=4)
    add_notes(s19, "【P19 · 约 60 秒】在最新双发单收近共视 50 种子实验中（实测池化相关系数 0.258），SCC 在 RMSE、中位数和 P90 三项口径上均统计显著领先，RMSE 从较优单站 15.21 km 降至 13.21 km，增益达 +12.98%，且 50 次试验零负增益；FCI 保留了 +11.56% 增益并实现 96.7% 的 95% 椭圆覆盖率；近似 BC 出现个别帧失稳，CI 增益损失过半。因此确定 SCC 为精度主选、FCI 为保守稳健备选。")

    # -------------------------------------------------------------------------
    # P20: 第 6 章 覆盖互补典型穿越场景航迹接力验证
    # -------------------------------------------------------------------------
    s20 = prs.slides.add_slide(blank)
    add_content_chrome(s20, "06  穿越场景接力", "四种典型穿越场景 50 种子航迹接力与覆盖实现率", 20)

    add_picture_fit(s20, PICS / "fig6_5_system_summary.png", 0.55, 1.16, 6.00, 3.05,
                    frame=True, caption="63 段 ADS-B 全链路分段定位精度与持续跟踪统计（50 种子均值 ± 标准差）")
    add_picture_fit(s20, PICS / "fig6_7_adsb_relay2.png", 6.78, 1.16, 6.00, 3.05,
                    frame=True, caption="真实 ADS-B 大跨度转弯穿越航迹在线接力示例（链路2 单源 → 共视转弯融合 → 链路1 延续）")

    add_styled_table(
        s20, 0.55, 4.36, 7.65, 2.54,
        headers=["穿越场景（50 种子）", "链1/链2/共视几何帧", "并集/较长单源", "实际航迹长度比", "几何覆盖实现率"],
        rows=[
            ["垂直穿越", "53 / 55 / 20", "1.600", "1.452 ± 0.093", "94.8% ± 7.2%"],
            ["45° 斜穿", "35 / 63 / 26", "1.143", "1.054 ± 0.066", "93.7% ± 2.4%"],
            ["近距穿越", "49 / 50 / 19", "1.600", "1.438 ± 0.089", "94.3% ± 7.2%"],
            ["远距穿越", "57 / 59 / 22", "1.593", "1.480 ± 0.056", "95.7% ± 1.7%"],
        ],
        col_widths=[1.55, 1.72, 1.30, 1.56, 1.52], font_size=9.8, highlight_row=3
    )

    add_card(s20, 8.42, 4.36, 4.36, 2.54,
             title="穿越航迹接力规律总结",
             items=[
                 ("逼近几何上限：", "四种穿越场景平均几何覆盖实现率均达 93.7%–95.7%，建轨与确认损耗极低。"),
                 ("显著延长航迹：", "垂直、近距与远距穿越的实际航迹长度比达 1.438–1.480（有效延长 44%–48%）。"),
                 ("几何依赖客观：", "45° 斜穿因单链路已覆盖全程大部，长度比约 1.054，印证互补增益高度依赖航向与视场几何。"),
             ],
             fill=C_ICE, title_size=12.8, body_size=10.6, bar_color=C_TEAL, space_after=4)
    add_notes(s20, "【P20 · 约 55 秒】第 6.6.2 节在覆盖互补布设下构造了垂直、45 度斜穿、近距和远距四种典型穿越航路，每场景跑 50 种子验证接力能力。系统几何覆盖实现率稳定在 93.7% 至 95.7%，垂直、近距与远距穿越的实际航迹长度比达到 1.438 至 1.480；右上图完整展示了单源建轨、共视段双源融合降噪以及离开共视区后平滑延续的全过程。")

    # -------------------------------------------------------------------------
    # P21: 第 6 章 63 段 ADS-B 驱动覆盖互补全链路闭环验证
    # -------------------------------------------------------------------------
    s21 = prs.slides.add_slide(blank)
    add_content_chrome(s21, "06  全链路闭环", "63 段 ADS-B 覆盖互补全链路融合验证", 21)

    add_picture_fit(s21, PICS / "fig6_6_adsb_relay.png", 0.55, 1.16, 6.20, 5.74,
                    frame=True, caption="真实 ADS-B 大弯航迹全链路五阶段递进收敛（未配准→配准→滤波→融合 3.2 km）")

    add_kpi_card(s21, 6.96, 1.16, 2.80, 1.24, "1.269 ± 0.016", "全链路实际航迹长度比",
                 "平均延长 26.9% · 覆盖实现率 93.0%", value_color=C_NAVY, val_size=20)
    add_kpi_card(s21, 9.98, 1.16, 2.80, 1.24, "12.96 km", "共视双源段融合 RMSE (+15.0%)",
                 "同帧较优单源（链路 1）为 15.28 km", value_color=C_ACCENT, val_size=21)

    add_styled_table(
        s21, 6.96, 2.54, 5.82, 2.84,
        headers=["全链路分口径指标（50 种子）", "均值 ± 标准差", "统计说明"],
        rows=[
            ["双源段融合位置 RMSE", "12.96 ± 0.83 km", "均值 1 071 帧（ρₚ = 0.161）"],
            ["双源段中位数 / P90", "8.36 / 20.84 km", "较 R1 增益 11.8% / 14.9%"],
            ["双源段 2D NEES / 95% 椭圆", "2.23 / 92.9%", "协方差自洽性优良"],
            ["单源维持段位置 RMSE", "18.90 ± 0.86 km", "均值 3 969 帧（接力延续）"],
            ["正确双源输出占比", "21.3% ± 0.8%", "其余时段由单源平稳维持"],
            ["实际航迹长度比 / 实现率", "1.269 / 93.0%", "59 段有效输出目标统计"],
        ],
        col_widths=[2.22, 1.48, 2.12], font_size=9.5, highlight_row=0
    )

    add_card(s21, 6.96, 5.50, 5.82, 1.40,
             title="全链路并行对比与闭环结论",
             body="串联配准、BA-IMM、JLGA 后全链路结果与 6.5 节完全一致：\nSCC（12.96\u00A0km，+15.0%）与 FCI（13.03\u00A0km）稳健领先，CI 降至 14.35\u00A0km（+5.9%）；同步实现“共视提精度、互补延长度”双重目标。",
             fill=C_ICE, title_size=12.6, body_size=10.6, bar_color=C_NAVY_MID)
    add_notes(s21, "【P21 · 约 60 秒】最后将三参数配准、BA-IMM 滤波、JLGA 关联和 SCC 融合完整串联，在 63 段真实 ADS-B 驱动的覆盖互补场景中运行 50 个随机种子做闭环验证。双源共视段融合位置 RMSE 降至 12.96 km，相对同帧较优单站提升 15.0%，2D NEES 为 2.23、95% 椭圆覆盖率达 92.9%；同时全链路平均延长航迹 26.9%，几何覆盖实现率达 93.0%，彻底验证了整套技术体系的工程闭环能力。")

    # -------------------------------------------------------------------------
    # P22: 第 7 章 主要工作总结、创新性成果与未来展望
    # -------------------------------------------------------------------------
    s22 = prs.slides.add_slide(blank)
    add_content_chrome(s22, "07  总结与展望", "主要工作总结、创新性成果与后续研究展望", 22)

    add_card(s22, 0.55, 1.18, 6.55, 5.72,
             title="论文主要工作与核心贡献",
             items=[
                 ("“双发单收”天波建模与场景构建：", "确立共用接收站双波束独立观测模型与近共视/覆盖互补两类 ADS-B 驱动仿真场景，统一大圆弧长评价口径。"),
                 ("三参数联合时空配准与可辨识分析：", "将等效虚高与时基/方位偏置纳入统一加权最大似然估计，由 Fisher 信息矩阵揭示标校距离跨度的决定作用。"),
                 ("BA-IMM 单源机动目标滤波：", "融合民航先验五锚点、CTMC 跨步转移、置信收缩 EMA 与单侧有界协方差膨胀，同步提升定位精度与协方差一致性。"),
                 ("JLGA 跨照射源航迹关联：", "结合 4D 速度正则化似然、折扣累积、二分图全局指派与匹配可靠性双门限，大幅抑制密集场景误关联。"),
                 ("相关误差分布式融合与全链路验证：", "给出逆方差加权非负收益边界，明晰 SCC 最优与 FCI 稳健选型规律，并独立验证共视精度与互补持续跟踪收益。"),
             ],
             fill=C_ICE, title_size=14.2, body_size=12.4, space_after=10)

    add_card(s22, 7.35, 1.18, 5.43, 2.55,
             title="攻读学士学位期间取得的创新性成果",
             items=[
                 ("国家发明专利（已受理）：", "耿钧，任东，孟美汐，周仕扬. 一种考虑双基地观测集合异构的异步航迹配准方法及系统，中国，202611690369.9[P]，2026-10-29。"),
                 ("全链路可复现仿真工程：", "建成覆盖配准、滤波、关联、融合的完整 MATLAB 仿真验证与数据溯源体系。"),
             ],
             fill=C_ICE_DARK, title_size=13.8, body_size=11.6, bar_color=C_ACCENT, space_after=6)

    add_card(s22, 7.35, 3.95, 5.43, 2.95,
             title="研究局限与后续展望",
             items=[
                 ("时空变电离层建模：", "结合电离层动态先验模型与实测探测数据，突破窗口内恒定单虚高假设。"),
                 ("复杂杂波下联合点迹关联：", "将理想链路内点迹关联扩展至真实杂波与多径干扰环境下的联合数据关联。"),
                 ("多源扩展与外场实测验证：", "进一步拓展至三源及以上分布式融合，并结合短波外场实测回波开展全链路验证。"),
             ],
             fill=C_ICE, title_size=13.8, body_size=11.6, bar_color=C_NAVY_MID, space_after=6)
    add_notes(s22, "【P22 · 约 55 秒】总结全文五项核心工作：双发单收建模、三参数联合配准与可辨识分析、BA-IMM 单源滤波、JLGA 跨源关联以及相关误差融合与覆盖互补闭环验证。本科期间围绕本课题已受理国家发明专利 1 项。后续将进一步突破恒定虚高假设、引入杂波多径点迹关联并开展三源扩展与外场实测验证。")

    # -------------------------------------------------------------------------
    # P23: 致谢与答辩结束页
    # -------------------------------------------------------------------------
    s23 = prs.slides.add_slide(blank)
    set_slide_bg(s23, C_NAVY)

    with Image.open(LOGO_WHITE) as im:
        ww, wh = im.size
    fl2_h = 0.72
    fl2_w = fl2_h * (ww / wh)
    s23.shapes.add_picture(str(LOGO_WHITE), Inches((13.333 - fl2_w) / 2), Inches(0.88),
                           width=Inches(fl2_w), height=Inches(fl2_h))

    add_textbox(s23, 0.8, 2.62, 11.733, 0.88, "敬请各位专家批评指正",
                font_size=40, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE, margin=0.0)
    add_textbox(s23, 1.4, 3.86, 10.533, 0.42,
                "答辩人：任东      指导教师：耿钧",
                font_size=15.5, color=C_LIGHT_BLUE, align=PP_ALIGN.CENTER, margin=0.0)
    add_notes(s23, "【P23 · 约 10 秒】我的汇报到此结束，衷心感谢各位评委老师的聆听，敬请各位专家批评指正！")

    prs.save(str(OUT_PPTX))
    print(f"[DONE] 已生成 23 页详尽版答辩 PPT: {OUT_PPTX}（共 {len(prs.slides)} 页，含全套演讲者备注）")


if __name__ == "__main__":
    build_deck()
