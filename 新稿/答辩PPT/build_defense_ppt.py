# -*- coding: utf-8 -*-
"""生成本科毕业论文最终答辩汇报 PPT（白色明亮色调 + 哈工大深蓝高端学术风）。

用法：
    python 新稿/答辩PPT/build_defense_ppt.py
输出：
    新稿/答辩PPT/毕业论文答辩汇报-任东.pptx
"""
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
PICS = HERE.parent / "Pictures"
OUT_PPTX = HERE / "毕业论文答辩汇报-任东.pptx"

LOGO_FULL = ASSETS / "hit_full_navy.png"
LOGO_COMPACT = ASSETS / "hit_compact_navy.png"
MOTTO_IMG = ASSETS / "hit_motto.png"
BUILDING_WM = ASSETS / "hit_building_watermark.png"

# =============================================================================
# 视觉色彩系统：明亮纯白基底 + 哈工大深蓝主导 + 冰蓝浅灰辅助 + 极简强调色
# =============================================================================
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_NAVY = RGBColor(0x0B, 0x2D, 0x5C)        # 主视觉：哈工大深蓝
C_NAVY_MID = RGBColor(0x18, 0x4E, 0x91)    # 辅助深蓝
C_ICE = RGBColor(0xF3, 0xF7, 0xFC)         # 极浅冰蓝卡片底
C_ICE_DARK = RGBColor(0xE6, 0xEE, 0xF8)    # 标签/表头浅底
C_BORDER = RGBColor(0xD2, 0xDE, 0xEE)      # 精致细边框
C_INK = RGBColor(0x1B, 0x26, 0x38)         # 主正文深炭色
C_MUTED = RGBColor(0x52, 0x62, 0x7A)       # 次要说明文字
C_LIGHT_TXT = RGBColor(0x7A, 0x8A, 0xA0)   # 页脚文字
C_ACCENT = RGBColor(0xB8, 0x32, 0x27)      # 少量关键提升强调（学术暗红）
C_TEAL = RGBColor(0x0F, 0x6B, 0x6E)        # 少量正增益强调

FONT_CN = "微软雅黑"
FONT_EN = "Segoe UI"
TOTAL_SLIDES = 16


# =============================================================================
# 底层排版辅助函数
# =============================================================================
def set_slide_bg(slide, color=C_WHITE):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def set_cell_border(cell, color_hex="D2DEEE", sz="6350", sides=("bottom",)):
    tcPr = cell._tc.get_or_add_tcPr()
    for side in ("lnL", "lnR", "lnT", "lnB"):
        for old in tcPr.findall(f"{{http://schemas.openxmlformats.org/drawingml/2006/main}}{side}"):
            tcPr.remove(old)
    side_map = {"left": "lnL", "right": "lnR", "top": "lnT", "bottom": "lnB"}
    for s in sides:
        ln = OxmlElement(f"a:{side_map[s]}")
        ln.set("w", sz)
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        sf = OxmlElement("a:solidFill")
        srgb = OxmlElement("a:srgbClr")
        srgb.set("val", color_hex)
        sf.append(srgb)
        ln.append(sf)
        tcPr.append(ln)


def add_rect(slide, x, y, w, h, fill=None, line=None, line_pt=0.75, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        sh.adjustments[0] = 0.06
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


def add_textbox(slide, x, y, w, h, text="", font_size=14, bold=False, color=C_INK,
                align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.22,
                font_name=FONT_CN, margin=0.04):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin * 0.7)
    tf.margin_bottom = Inches(margin * 0.7)
    if text:
        p = tf.paragraphs[0]
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = text
        r.font.name = font_name
        r.font.size = Pt(font_size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def add_bullets(slide, x, y, w, h, items, font_size=13.5, color=C_INK,
                line_spacing=1.25, space_after=6, bullet_color=C_NAVY_MID):
    """items: list of (bold_prefix, body_text) or plain str."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, it in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        r_dot = p.add_run()
        r_dot.text = "▪  "
        r_dot.font.name = FONT_CN
        r_dot.font.size = Pt(font_size - 1)
        r_dot.font.bold = True
        r_dot.font.color.rgb = bullet_color
        if isinstance(it, tuple):
            head, body = it
            r1 = p.add_run()
            r1.text = head
            r1.font.name = FONT_CN
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = C_NAVY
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
                    frame=True, caption=None, caption_size=10.5):
    """按原始宽高比居中自适应插入图片，绝不拉伸变形，可选加精致细框与图注。"""
    cap_h = 0.30 if caption else 0.0
    box_h = max_h - cap_h
    pad = 0.08 if frame else 0.0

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
             fill=C_ICE, accent_bar=True, title_size=14.5, body_size=12.5,
             bar_color=C_NAVY, space_after=4):
    add_rect(slide, x, y, w, h, fill=fill, line=C_BORDER, line_pt=0.75, rounded=True)
    left_pad = 0.16
    if accent_bar:
        add_rect(slide, x, y + 0.12, 0.06, h - 0.24, fill=bar_color, line=None, rounded=False)
        left_pad = 0.20
    cur_y = y + 0.10
    if title:
        add_textbox(slide, x + left_pad, cur_y, w - left_pad - 0.12, 0.34, title,
                    font_size=title_size, bold=True, color=C_NAVY, margin=0.02)
        cur_y += 0.34
    if body:
        add_textbox(slide, x + left_pad, cur_y, w - left_pad - 0.12, h - (cur_y - y) - 0.08, body,
                    font_size=body_size, color=C_INK, line_spacing=1.25, margin=0.02)
    if items:
        add_bullets(slide, x + left_pad, cur_y, w - left_pad - 0.12, h - (cur_y - y) - 0.08,
                    items, font_size=body_size, space_after=space_after)


def add_kpi_card(slide, x, y, w, h, value, label, sub="", value_color=C_NAVY, fill=C_ICE):
    add_rect(slide, x, y, w, h, fill=fill, line=C_BORDER, line_pt=0.75, rounded=True)
    add_rect(slide, x + 0.16, y, w - 0.32, 0.045, fill=value_color, line=None)
    add_textbox(slide, x + 0.08, y + 0.10, w - 0.16, 0.48, value,
                font_size=22, bold=True, color=value_color, align=PP_ALIGN.CENTER,
                font_name=FONT_EN, margin=0.0)
    add_textbox(slide, x + 0.08, y + 0.56, w - 0.16, 0.28, label,
                font_size=12, bold=True, color=C_INK, align=PP_ALIGN.CENTER, margin=0.0)
    if sub:
        add_textbox(slide, x + 0.08, y + 0.82, w - 0.16, 0.24, sub,
                    font_size=10, color=C_MUTED, align=PP_ALIGN.CENTER, margin=0.0)


def add_styled_table(slide, x, y, w, h, headers, rows, col_widths=None,
                     font_size=11, highlight_row=None):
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
        cell.margin_top = Inches(0.03)
        cell.margin_bottom = Inches(0.03)
        cell.margin_left = Inches(0.05)
        cell.margin_right = Inches(0.05)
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
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.05)
            set_cell_border(cell, "D2DEEE", "6350", ("bottom",))
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT_CN
            r.font.size = Pt(font_size)
            r.font.bold = is_hl or (ci == 0)
            r.font.color.rgb = C_NAVY if is_hl else C_INK
    return tbl_shape


def add_content_chrome(slide, sec_tag, title, page_num):
    """普通内容页统一母版：纯白背景 + 左上深蓝章节徽章与标题 + 右上哈工大校徽校名 + 底部极简页脚。"""
    set_slide_bg(slide, C_WHITE)

    # 顶部极细深蓝顶栏（3px，高级克制感）
    add_rect(slide, 0, 0, 13.333, 0.055, fill=C_NAVY, line=None)

    # 左上章节小胶囊标签
    pill_w = max(1.65, len(sec_tag) * 0.145 + 0.30)
    add_rect(slide, 0.55, 0.22, pill_w, 0.28, fill=C_ICE_DARK, line=None, rounded=True)
    add_textbox(slide, 0.55, 0.22, pill_w, 0.28, sec_tag,
                font_size=10.5, bold=True, color=C_NAVY_MID,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    # 主标题（严格不加下划线！）
    add_textbox(slide, 0.55, 0.54, 9.5, 0.48, title,
                font_size=23, bold=True, color=C_NAVY, align=PP_ALIGN.LEFT, margin=0.0)

    # 右上角哈工大校徽+校名图标
    with Image.open(LOGO_COMPACT) as im:
        lw, lh = im.size
    target_h = 0.44
    target_w = target_h * (lw / lh)
    slide.shapes.add_picture(str(LOGO_COMPACT), Inches(12.82 - target_w), Inches(0.28),
                             width=Inches(target_w), height=Inches(target_h))

    # 底部细分隔线与页脚
    add_rect(slide, 0.55, 7.06, 12.23, 0.012, fill=C_BORDER, line=None)
    add_textbox(slide, 0.55, 7.10, 9.5, 0.28,
                "短波外辐射源双照射源航迹关联融合方法研究  |  哈尔滨工业大学本科综合设计（论文）最终答辩",
                font_size=9.5, color=C_LIGHT_TXT, align=PP_ALIGN.LEFT, margin=0.0)
    add_textbox(slide, 11.4, 7.10, 1.38, 0.28, f"{page_num:02d} / {TOTAL_SLIDES:02d}",
                font_size=10, bold=True, color=C_NAVY, align=PP_ALIGN.RIGHT,
                font_name=FONT_EN, margin=0.0)


# =============================================================================
# 16 页答辩 PPT 构建
# =============================================================================
def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # -------------------------------------------------------------------------
    # Slide 1: 封面页（白色明亮建筑感 + 深蓝左纵轴 + 哈工大|未来技术学院校标 + 主楼浅水印）
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, C_WHITE)
    # 左侧深蓝建筑纵条 + 浅冰蓝右侧呼应色块
    add_rect(s1, 0, 0, 0.22, 7.5, fill=C_NAVY, line=None)
    add_rect(s1, 0.22, 0, 0.06, 7.5, fill=C_NAVY_MID, line=None)
    add_rect(s1, 9.25, 0, 4.083, 7.5, fill=C_ICE, line=None)

    # 右侧淡雅哈工大主楼建筑线稿水印
    with Image.open(BUILDING_WM) as im:
        bw, bh = im.size
    wm_w = 3.70
    wm_h = wm_w * (bh / bw)
    s1.shapes.add_picture(str(BUILDING_WM), Inches(9.45), Inches(2.55), width=Inches(wm_w), height=Inches(wm_h))

    # 右侧底部校训
    with Image.open(MOTTO_IMG) as im:
        mw, mh = im.size
    m_w = 2.85
    m_h = m_w * (mh / mw)
    s1.shapes.add_picture(str(MOTTO_IMG), Inches(9.88), Inches(6.25), width=Inches(m_w), height=Inches(m_h))

    # 左上角哈工大 + 未来技术学院完整深蓝横标
    with Image.open(LOGO_FULL) as im:
        fw, fh = im.size
    fl_h = 0.56
    fl_w = fl_h * (fw / fh)
    s1.shapes.add_picture(str(LOGO_FULL), Inches(0.85), Inches(0.60), width=Inches(fl_w), height=Inches(fl_h))

    # 答辩类型胶囊
    add_rect(s1, 0.85, 1.85, 3.25, 0.38, fill=C_NAVY, line=None, rounded=True)
    add_textbox(s1, 0.85, 1.85, 3.25, 0.38, "本科综合设计（论文）最终答辩",
                font_size=13, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    # 论文主标题
    add_textbox(s1, 0.85, 2.42, 8.0, 1.45,
                "短波外辐射源双照射源\n航迹关联融合方法研究",
                font_size=34, bold=True, color=C_NAVY, line_spacing=1.22, margin=0.0)
    add_textbox(s1, 0.85, 3.92, 8.0, 0.65,
                "Research on Track Association and Fusion Method for Short-Wave\nExternal Radiation Sources with Dual Illuminators",
                font_size=12.5, color=C_MUTED, font_name=FONT_EN, line_spacing=1.22, margin=0.0)

    # 个人信息卡片
    add_rect(s1, 0.85, 4.92, 7.85, 1.75, fill=C_ICE, line=C_BORDER, line_pt=0.85, rounded=True)
    add_rect(s1, 0.85, 5.10, 0.07, 1.38, fill=C_NAVY, line=None)
    meta_left = [
        ("答 辩 人：", "任  东（学号：2023112696）"),
        ("专    业：", "电子与信息工程"),
        ("学    院：", "未来技术学院"),
    ]
    meta_right = [
        ("指导教师：", "耿  钧  副教授"),
        ("答辩日期：", "2026年12月"),
        ("学    校：", "哈尔滨工业大学"),
    ]
    for col_x, rows_m in [(1.12, meta_left), (5.05, meta_right)]:
        for idx, (k, v) in enumerate(rows_m):
            yy = 5.12 + idx * 0.48
            tb = s1.shapes.add_textbox(Inches(col_x), Inches(yy), Inches(3.65), Inches(0.40))
            p = tb.text_frame.paragraphs[0]
            r1 = p.add_run(); r1.text = k; r1.font.name = FONT_CN; r1.font.size = Pt(13.5); r1.font.bold = True; r1.font.color.rgb = C_NAVY
            r2 = p.add_run(); r2.text = v; r2.font.name = FONT_CN; r2.font.size = Pt(13.5); r2.font.color.rgb = C_INK

    # -------------------------------------------------------------------------
    # Slide 2: 汇报目录与全链路研究架构（左 5 纵卡 + 右大图，路线图放大 1.5 倍）
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_content_chrome(s2, "CONTENTS", "汇报提纲与全链路技术路线", 2)

    chapters = [
        ("01", "研究背景与天波建模", "双发单收体制与 ADS-B 数据驱动场景构建"),
        ("02", "双照射源时空配准", "三参数联合最大似然标定与 CRLB 可辨识分析"),
        ("03", "单源机动目标滤波", "BA-IMM 滤波设计与 7 场景消融验证"),
        ("04", "跨源覆盖区航迹关联", "JLGA 四维联合似然与全局竞争裕度关联"),
        ("05", "分布式融合与航迹接力", "SCC/BC/CI/FCI 对比与覆盖互补全链路验证"),
    ]
    ch_h = 0.98
    ch_gap = 0.20
    for i, (num, head, sub) in enumerate(chapters):
        cy = 1.20 + i * (ch_h + ch_gap)
        add_rect(s2, 0.55, cy, 4.82, ch_h, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
        add_rect(s2, 0.55, cy + 0.14, 0.06, ch_h - 0.28, fill=C_NAVY, line=None)
        # 深蓝编号徽章
        add_rect(s2, 0.76, cy + 0.26, 0.50, 0.44, fill=C_NAVY, line=None, rounded=True)
        add_textbox(s2, 0.76, cy + 0.26, 0.50, 0.44, num, font_size=14, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s2, 1.40, cy + 0.14, 3.85, 0.34, head, font_size=14.5, bold=True, color=C_NAVY, margin=0.0)
        add_textbox(s2, 1.40, cy + 0.50, 3.85, 0.38, sub, font_size=11.3, color=C_MUTED, margin=0.0)

    # 右侧大尺寸技术路线图
    add_picture_fit(s2, PICS / "fig1_2_tech_route.png", 5.62, 1.20, 7.16, 5.70,
                    frame=True, caption="全论文五阶段主处理链：建模 → 配准 → 滤波 → 关联 → 融合与接力")

    # -------------------------------------------------------------------------
    # Slide 3: 研究背景与四大关键难题（Ch 1）
    # -------------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_content_chrome(s3, "01  研究背景", "短波外辐射源体制特点与四项核心挑战", 3)

    add_picture_fit(s3, PICS / "fig1_1_principle.png", 0.55, 1.22, 6.25, 4.10,
                    frame=True, caption="天波传播模式下双照射源外辐射源雷达“双发单收”原理示意图")

    add_card(s3, 0.55, 5.46, 6.25, 1.42,
             title="研究动机与核心目标",
             body="利用非合作短波信号经电离层反射实现数千公里隐蔽超视距探测，借助双照射源协同获取空间与覆盖分集，构建从建模到全链路持续跟踪的航迹处理方案。",
             fill=C_ICE, title_size=13.5, body_size=12)

    challenges = [
        ("1", "天波传播与设备偏置强耦合", "等效虚高非线性进入群距离，易与时基距离偏置共线，常规常值配准模型失效。"),
        ("2", "低精度与 40% 漏检下滤波失配", "单帧定位误差达数十千米、采样周期 30 s，传统 IMM-UKF 易滞后且低估协方差。"),
        ("3", "有限共视与多目标跨源关联歧义", "覆盖互补共视带仅约 142 km，平行航路与密集交汇下贪心匹配易引发连环误关联。"),
        ("4", "相关误差下融合边界与收益混淆", "双链路估计误差正相关且精度不对称，需明晰融合准则适用性与接力延长独立口径。"),
    ]
    for i, (num, h, b) in enumerate(challenges):
        cy = 1.22 + i * 1.43
        add_rect(s3, 7.05, cy, 5.73, 1.28, fill=C_ICE, line=C_BORDER, line_pt=0.75, rounded=True)
        # 圆形编号
        ov = s3.shapes.add_shape(MSO_SHAPE.OVAL, Inches(7.22), Inches(cy + 0.36), Inches(0.50), Inches(0.50))
        ov.fill.solid(); ov.fill.fore_color.rgb = C_NAVY; ov.line.fill.background()
        add_textbox(s3, 7.22, cy + 0.36, 0.50, 0.50, num, font_size=15, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, font_name=FONT_EN, margin=0.0)
        add_textbox(s3, 7.86, cy + 0.14, 4.78, 0.34, h, font_size=14, bold=True, color=C_NAVY, margin=0.0)
        add_textbox(s3, 7.86, cy + 0.50, 4.78, 0.68, b, font_size=12, color=C_INK, line_spacing=1.22, margin=0.0)

    # -------------------------------------------------------------------------
    # Slide 4: 双发单收天波量测建模与两种布设（Ch 2）
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_content_chrome(s4, "02  量测建模与布设", "“双发单收”天波双基地量测模型与两种布设", 4)

    add_card(s4, 0.55, 1.18, 5.75, 2.42,
             title="单接收站双波束物理前提与量测方程",
             items=[
                 ("双发单收构型：", "共用接收站 Rx + 双非合作照射源 Tx1/Tx2，异频异带宽并通过数字多波束形成独立提取两链路回波。"),
                 ("双基地群距离：", "Rg = √(ρ0² + 4h²) + √(ρ1² + 4h²)，两链路独立标定等效虚高 h。"),
                 ("三维观测向量：", "Z = [Rg, φ_az, v_d]ᵀ，由大圆球面几何反演目标位置；采样周期 30 s、Pd = 0.6。"),
             ],
             fill=C_ICE, title_size=13.5, body_size=11.6)

    add_styled_table(
        s4, 6.52, 1.18, 6.26, 2.42,
        headers=["参数项", "链路 1（相对高精度）", "链路 2（相对低精度）"],
        rows=[
            ["测距 / 方位 / 多普勒噪声", "10 km / 1.0° / 2.0 m/s", "20 km / 1.5° / 4.0 m/s"],
            ["近共视布设（6.5 节）", "Rx(105.25E,30.15N)\nTx1(101.25E,31.15N)", "共用 Rx · 基线 399 km\nTx2(101.25E,29.15N)"],
            ["覆盖互补布设（3–5/6.6）", "Rx(92.50E,31.45N)\nTx1(88.50E,31.45N)", "共用 Rx · 基线 433 km\nTx2(88.61E,29.46N)"],
            ["波束中心与视场宽度", "83.53°（视场 15°）", "92.73°（15° · 共视 142 km）"],
        ],
        col_widths=[1.88, 2.19, 2.19], font_size=9.6
    )

    add_picture_fit(s4, PICS / "fig2_1_layout.png", 0.55, 3.80, 12.23, 3.12,
                    frame=True, caption="近共视布设（单接收站共用 45° 宽波束）与覆盖互补布设（单接收站双 15° 波束南北错开指向）平面几何")

    # -------------------------------------------------------------------------
    # Slide 5: ADS-B 数据驱动主场景与覆盖结构（Ch 2）
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_content_chrome(s5, "02  数据驱动场景", "基于实测民航 ADS-B 航迹的覆盖互补主场景", 5)

    kpis = [
        ("57 条 / 63 段", "真实 ADS-B 航迹", "2 033 帧 · 并发均值 6.0 / 峰值 12", C_NAVY),
        ("5 100 帧", "有效覆盖目标帧", "统一大圆弧长口径（12 281 原始帧）", C_NAVY_MID),
        ("+64.1% / +53.8%", "双源覆盖并集扩展", "较链路 1(3 108) / 链路 2(3 317)", C_ACCENT),
        ("142 km / 604 km", "共视带 / 并集跨度", "沿 107.40°E 走廊经线实测", C_TEAL),
    ]
    kw = 2.88
    kgap = 0.236
    for i, (v, l, sub, vc) in enumerate(kpis):
        add_kpi_card(s5, 0.55 + i * (kw + kgap), 1.18, kw, 1.16, v, l, sub, value_color=vc)

    add_picture_fit(s5, PICS / "fig2_3_density.png", 0.55, 2.52, 7.15, 4.38,
                    frame=True, caption="主场景有效覆盖构成（仅链路1: 1 783 / 仅链路2: 1 992 / 共视: 1 325）及并集增益")
    add_picture_fit(s5, PICS / "fig2_4_tracks.png", 7.92, 2.52, 4.86, 4.38,
                    frame=True, caption="主场景航迹空间覆盖分段（蓝: 仅链路1 / 绿: 仅链路2 / 紫: 共视）")

    # -------------------------------------------------------------------------
    # Slide 6: 双照射源时空配准方法与可辨识机理（Ch 3）
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_content_chrome(s6, "03  时空配准机理", "三参数联合最大似然配准与 Fisher 信息可辨识分析", 6)

    add_picture_fit(s6, PICS / "fig3_registration_flow.png", 0.55, 1.18, 6.15, 3.25,
                    frame=True, caption="基于多航迹 ADS-B 参考信息的三参数联合配准与位置重解算流程")

    add_card(s6, 0.55, 4.58, 6.15, 2.32,
             title="联合观测模型与核心结论",
             items=[
                 ("两类时间误差分离：", "已知采样偏移在线因果外推；未知时基残差折算为 ΔR_sync = c·Δt 与虚高 h、方位偏差 Δθ 联合估计。"),
                 ("可辨识条件：", "Fisher 信息矩阵行列式正比于灵敏度方差 v_s，当且仅当 v_s > 0 时 h 与 ΔR_sync 局部可分离。"),
                 ("几何放大因子：", "α = √(1 + CV²(s)) / CV(s)，扩大标校航迹距离跨度是压低估计方差的关键。"),
             ],
             fill=C_ICE, title_size=13.5, body_size=11.8)

    add_picture_fit(s6, PICS / "fig3_1_crlb_vs_n.png", 6.95, 1.18, 5.83, 3.25,
                    frame=True, caption="灵敏度变异系数 CV(s) 对几何放大因子 α 与样本积累下界的影响")
    add_picture_fit(s6, PICS / "fig3_sensitivity.png", 6.95, 4.58, 5.83, 2.32,
                    frame=True, caption="群距离对等效虚高灵敏度 ∂Rg/∂h 随目标地面距离的单调衰减特性")

    # -------------------------------------------------------------------------
    # Slide 7: 时空配准仿真验证（Ch 3 实验）
    # -------------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_content_chrome(s7, "03  时空配准验证", "转弯航迹定位校正、50 种子标校精度与虚高失配抑制", 7)

    add_picture_fit(s7, PICS / "fig3_registration_demo.png", 0.55, 1.18, 5.45, 5.72,
                    frame=True, caption="ADS-B 转弯航迹（77 帧）配准前/后定位对比：RMSE 由 93.1 km 压降至 31.5 km")

    add_styled_table(
        s7, 6.22, 1.18, 6.56, 2.48,
        headers=["链路(样本)", "参数", "真值", "估计均值", "样本标准差", "CRLB 下界"],
        rows=[
            ["链路 1 (4 215)", "h / km", "320", "320.323", "1.053", "0.921"],
            ["链路 1 (4 215)", "ΔR / km", "20", "19.547", "1.467", "1.286"],
            ["链路 1 (4 215)", "Δθ / °", "-3.0", "-3.000", "0.0163", "0.0154"],
            ["链路 2 (5 575)", "h / km", "320", "320.188", "1.553", "1.517"],
            ["链路 2 (5 575)", "ΔR / km", "-15", "-15.338", "2.111", "2.128"],
            ["链路 2 (5 575)", "Δθ / °", "3.5", "3.503", "0.0220", "0.0201"],
        ],
        col_widths=[1.48, 0.98, 0.72, 1.08, 1.15, 1.15], font_size=10.0
    )

    add_picture_fit(s7, PICS / "fig3_2_e7_mismatch.png", 6.22, 3.82, 6.56, 3.08,
                    frame=True, caption="50 种子初始虚高失配（0–40 km）对照：三参数配准彻底消除失配向后端融合的传导")

    # -------------------------------------------------------------------------
    # Slide 8: 单源机动目标滤波：BA-IMM 算法设计（Ch 4 方法）
    # -------------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_content_chrome(s8, "04  单源机动滤波", "有界自适应交互式多模型滤波算法（BA-IMM）设计", 8)

    add_picture_fit(s8, PICS / "fig4_1_baimm_structure.png", 0.55, 1.18, 6.55, 3.92,
                    frame=True, caption="BA-IMM 双层协同滤波架构（IMM 模型交互层 + UKF 子滤波器有界自适应更新层）")
    add_picture_fit(s8, PICS / "fig4_2_adsb_prior.png", 0.55, 5.20, 6.55, 1.72,
                    frame=True, caption="实测民航 ADS-B 转弯率分布五锚点标定与 CTMC 跨漏检步长转移演化")

    innovs = [
        ("创新 1：ADS-B 先验标定与 CTMC 变步长转移",
         "由实测巡航数据标定对称五锚点 {0, ±0.22, ±0.85}°/s 及各模态过程噪声；用连续时间生成元矩阵指数 Π(Δt) = exp(G₆Δt) 统一刻画漏检跨步转移。"),
        ("创新 2：置信收缩期望模态（EMA）",
         "引入第 2 号高噪声缓冲模态，按置信收缩权重估计连续转弯率 ω̂_EMA，直飞段平滑回归防误切模，转弯段快速逼近真实机动。"),
        ("创新 3：单侧有界标量预测协方差膨胀",
         "在 UKF 更新层基于后验二阶残差矩计算标量膨胀因子 s_k ∈ [1, 4]，校准机动起始协方差低估；保留标准高斯似然与完整混合矩输出。"),
    ]
    for i, (h, b) in enumerate(innovs):
        add_card(s8, 7.32, 1.18 + i * 1.94, 5.46, 1.78, title=h, body=b,
                 fill=C_ICE, title_size=13.5, body_size=12.0, bar_color=C_NAVY if i < 2 else C_ACCENT)

    # -------------------------------------------------------------------------
    # Slide 9: 单源滤波对比与消融验证（Ch 4 实验）
    # -------------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_content_chrome(s9, "04  单源滤波验证", "7 场景 × 50 种子多算法对比、逐步消融与跟踪示例", 9)

    kpis4 = [
        ("15.51 / 21.71 km", "双链路全帧 RMSE 最优", "较 CV-UKF/Orig-IMM 显著改善 (p<1e-6)", C_NAVY),
        ("3.20 / 3.12", "NIS 均值最贴近理论 3.0", "克服粗量测下的协方差低估", C_TEAL),
        ("93.1% / 94.3%", "2D 95% 椭圆覆盖率首位", "为下游关联与融合提供自洽协方差", C_ACCENT),
        ("A0 → A3 单调增益", "三项改进逐步消融证实", "每步配对 Wilcoxon 检验 p < 1e-4", C_NAVY_MID),
    ]
    for i, (v, l, sub, vc) in enumerate(kpis4):
        add_kpi_card(s9, 0.55 + i * (kw + kgap), 1.18, kw, 1.12, v, l, sub, value_color=vc)

    add_picture_fit(s9, PICS / "fig4_3_sota_ablation.png", 0.55, 2.46, 6.20, 4.44,
                    frame=True, caption="9 种滤波算法综合性能对比与 BA-IMM（A0→A3）逐步消融结果")
    add_picture_fit(s9, PICS / "fig4_4_tracking_demo.png", 6.95, 2.46, 5.83, 4.44,
                    frame=True, caption="多转弯受控场景 S2 与真实 ADS-B 航迹 T06677 单源跟踪与模态概率演化")

    # -------------------------------------------------------------------------
    # Slide 10: 跨照射源覆盖区航迹关联：JLGA 方法（Ch 5 方法）
    # -------------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_content_chrome(s10, "05  跨源航迹关联", "四维联合似然全局航迹关联方法（JLGA）", 10)

    add_picture_fit(s10, PICS / "fig5_1_jlga_flow.png", 0.55, 1.18, 12.23, 3.55,
                    frame=True, caption="JLGA 跨照射源覆盖区航迹关联与系统航迹统一管理流程")

    mods = [
        ("① 4D 速度正则化似然比", "联合利用四维状态与协方差，引入 σ_v,0 = 60 m/s 正则化缓冲转弯速度滞后，构造尺度不变对数似然比 Δℓ_ij。"),
        ("② 折扣证据累积", "引入指数遗忘因子 γ = 0.85（记忆约 6.7 帧）与下截断 B_low = -3.0，抑制伴飞误差累积与起始负分锁死。"),
        ("③ 正证据二分图全局指派", "仅在 L_ij > 0 的自由航迹子图上用最短增广路径求总分最大一对一匹配，彻底避免贪心局部冲突。"),
        ("④ 竞争裕度双门限确认", "孤立目标采用基础门限 B_0 = 5.30 快速确认；存在竞争候选时切换严格裕度门限 B_1 = 10.0，统一接入与合并规则。"),
    ]
    mw4 = 2.90
    mgap = 0.21
    for i, (h, b) in enumerate(mods):
        add_card(s10, 0.55 + i * (mw4 + mgap), 4.92, mw4, 1.98,
                 title=h, body=b, fill=C_ICE, title_size=13.0, body_size=11.3,
                 bar_color=C_NAVY if i < 3 else C_ACCENT)

    # -------------------------------------------------------------------------
    # Slide 11: 跨源关联多场景验证与跟踪效果（Ch 5 实验）
    # -------------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_content_chrome(s11, "05  跨源关联验证", "四类验证场景 50 种子性能对比与主场景跟踪效果", 11)

    add_picture_fit(s11, PICS / "fig5_2_method_compare.png", 0.55, 1.18, 5.95, 3.65,
                    frame=True, caption="S1 常规走廊、S2 邻近平行、S3 密集交汇、S4 高并发走廊 50 种子对比")

    add_styled_table(
        s11, 0.55, 4.96, 5.95, 1.96,
        headers=["验证场景", "JLGA 查准率", "JLGA 查全率", "误关联数", "加权代价降幅"],
        rows=[
            ["S1 常规走廊", "99.86%", "96.53%", "0.08 对", "较 DualGate -52.6%"],
            ["S2 邻近平行", "100.00%", "97.67%", "0.00 对", "较 DualGate -58.8%"],
            ["S3 密集交汇", "100.00%", "98.75%", "0.00 对", "较 MEWF -96.1%"],
            ["S4 高并发(峰27)", "98.73%", "84.98%", "0.62 对", "较最优基线 -61.6%"],
        ],
        col_widths=[1.40, 1.05, 1.05, 0.95, 1.50], font_size=10.0, highlight_row=3
    )

    add_picture_fit(s11, PICS / "fig5_4_tracking_demo.png", 6.72, 1.18, 6.06, 3.65,
                    frame=True, caption="主场景多目标跨照射源覆盖区关联空间分布与典型目标跟踪轨迹效果")

    add_card(s11, 6.72, 4.96, 6.06, 1.96,
             title="消融分析核心结论（A0 → A3）",
             items=[
                 ("四维联合似然（A1）：", "显著区分异向交叉目标，S3 误关联由 0.36 对降至 0.10 对。"),
                 ("竞争裕度双门限（A3）：", "消除平行与高并发簇内过早误确认，S4 误关联由 5.38 对骤降至 0.62 对，S2/S3 均达 0 误关联。"),
             ],
             fill=C_ICE, title_size=13.5, body_size=11.8)

    # -------------------------------------------------------------------------
    # Slide 12: 相关误差下的分布式航迹融合机理（Ch 6 理论）
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_content_chrome(s12, "06  分布式融合机理", "相关误差下的非负增益边界与四种典型融合准则", 12)

    add_picture_fit(s12, PICS / "fig6_1_gain_region.png", 0.55, 1.18, 5.75, 4.18,
                    frame=True, caption="静态逆方差加权非负收益边界：ρ ≤ (1 + k²) / (2k³)")

    add_card(s12, 0.55, 5.48, 5.75, 1.42,
             title="为什么双源融合不一定优于较优单源？",
             body="当双链路精度不对称（k = σ2/σ1 > 1）且因共同目标机动/模型失配产生误差正相关（ρ > 0）时，忽略交叉项的逆方差加权在 ρ > (1+k²)/(2k³) 后反而引发负增益。",
             fill=C_ICE, title_size=13.2, body_size=11.6, bar_color=C_ACCENT)

    add_styled_table(
        s12, 6.52, 1.18, 6.26, 3.85,
        headers=["融合方法", "相关性假设", "复杂度", "融合协方差", "本文天波架构适用性"],
        rows=[
            ["SCC\n简单凸组合", "独立\n(P12 = 0)", "低\n(解析)", "正相关下\n略偏乐观", "低中度相关下精度与\n数值稳定性综合最优"],
            ["近似 BC\nBar-Shalom–Campo", "显式递推\n近似 P12", "中\n(有状态)", "近似失配\n个别帧失稳", "无反馈多模型前端下\n难以精确递推 P12"],
            ["CI\n协方差交叉", "任意未知\n相关", "高\n(1D寻优)", "严格保守\n一致", "不对称扁椭圆下权重\n过度偏置、增益损失大"],
            ["FCI\n快速协方差交叉", "任意未知\n相关", "低\n(迹倒数)", "偏保守\n一致", "高精度与零低估兼顾，\n适合作为保守稳健备选"],
        ],
        col_widths=[1.25, 1.02, 0.92, 1.02, 2.05], font_size=10.2, highlight_row=0
    )

    add_card(s12, 6.52, 5.20, 6.26, 1.70,
             title="评价口径与工程原则",
             items=[
                 ("精度 + 一致性双口径：", "同步考察 RMSE / 中位数 / P90 相对较优单源增益，以及 2D NEES（理想 2.0）与 95% 椭圆覆盖率。"),
                 ("收益严格解耦：", "将共视段融合精度增益与互补段单源接力延长分口径独立核算。"),
             ],
             fill=C_ICE, title_size=13.2, body_size=11.6)

    # -------------------------------------------------------------------------
    # Slide 13: 四种分布式融合算法 50 种子对比（Ch 6.5 最新双发单收实验）
    # -------------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_content_chrome(s13, "06  融合算法对比", "双发单收近共视场景 50 种子四融合算法横向对比", 13)

    add_picture_fit(s13, PICS / "fig6_2_fusion_compare.png", 0.55, 1.16, 12.23, 3.22,
                    frame=True, caption="近共视 50 种子（46011–46060，双源均值 861.0 帧，ρ_p = 0.258）精度、增益与一致性对比")

    add_styled_table(
        s13, 0.55, 4.54, 7.65, 2.36,
        headers=["融合算法", "RMSE / km", "中位数 / P90", "RMSE 增益", "2D NEES", "95% 椭圆", "负增益(R/M/P)"],
        rows=[
            ["SCC（综合最优）", "13.21", "8.12 / 21.54", "+12.98%", "2.72", "88.7%", "0 / 0 / 1"],
            ["近似 BC", "13.41", "8.21 / 21.71", "+11.61%", "失稳", "83.8%", "2 / 2 / 1"],
            ["CI（最小行列式）", "14.36", "9.06 / 23.27", "+5.46%", "2.10", "93.6%", "4 / 7 / 5"],
            ["FCI（稳健备选）", "13.43", "8.35 / 21.85", "+11.56%", "1.63", "96.7%", "1 / 0 / 1"],
        ],
        col_widths=[1.48, 0.92, 1.25, 0.98, 0.85, 0.92, 1.25], font_size=10.2, highlight_row=0
    )

    add_card(s13, 8.42, 4.54, 4.36, 2.36,
             title="实验发现与选型结论",
             items=[
                 ("SCC 精度严格领先：", "三项误差均最优（p<2.5e-8），RMSE/中位实现 0/50 负增益。"),
                 ("FCI 保守稳健：", "保留 +11.56% 增益同时 95% 覆盖率达 96.7%，彻底规避协方差低估。"),
                 ("CI 与近似 BC 局限：", "CI 增益损失过半；近似 BC 在个别帧出现差分矩阵病态失稳。"),
             ],
             fill=C_ICE, title_size=13.2, body_size=11.3, bar_color=C_NAVY)

    # -------------------------------------------------------------------------
    # Slide 14: 覆盖互补航迹接力与全链路持续跟踪（Ch 6.6 最新实验）
    # -------------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank)
    add_content_chrome(s14, "06  覆盖互补验证", "典型穿越场景航迹接力与 ADS-B 全链路持续跟踪", 14)

    add_picture_fit(s14, PICS / "fig6_4_coverage_ceiling.png", 0.55, 1.16, 6.05, 2.75,
                    frame=True, caption="四种穿越场景 50 种子：覆盖实现率 93.7%–95.7%，垂/近/远距长度比 1.438–1.480")
    add_picture_fit(s14, PICS / "fig6_5_simulation_relay.png", 0.55, 4.04, 6.05, 2.86,
                    frame=True, caption="纯仿真垂直穿越接力过程（仅链路2 → 双源融合 → 仅链路1 延续）")

    add_picture_fit(s14, PICS / "fig6_6_adsb_relay.png", 6.82, 1.16, 5.96, 4.05,
                    frame=True, caption="63 段 ADS-B 驱动覆盖互补全链路（配准+BA-IMM+JLGA+SCC）接力与融合示例")

    # 右下双指标总结卡
    add_kpi_card(s14, 6.82, 5.38, 2.88, 1.52, "1.269 ± 0.016", "全链路实际航迹长度比",
                 "63 段 ADS-B 覆盖互补场景", value_color=C_NAVY)
    add_kpi_card(s14, 9.90, 5.38, 2.88, 1.52, "12.96 km", "共视双源段融合 RMSE（+15.0%）",
                 "单源段维持 18.90 km · 接力顺畅", value_color=C_ACCENT)

    # -------------------------------------------------------------------------
    # Slide 15: 工作总结、创新性成果与未来展望
    # -------------------------------------------------------------------------
    s15 = prs.slides.add_slide(blank)
    add_content_chrome(s15, "07  总结与展望", "主要工作总结、创新性成果与后续研究展望", 15)

    add_card(s15, 0.55, 1.18, 6.55, 5.72,
             title="论文主要工作与核心贡献",
             items=[
                 ("“双发单收”天波建模与场景构建：", "确立共用接收站双波束独立观测模型与近共视/覆盖互补两类 ADS-B 驱动仿真场景，统一大圆弧长评价口径。"),
                 ("三参数联合时空配准：", "将等效虚高与时基/方位偏置纳入统一加权最大似然估计，由 Fisher 信息矩阵揭示标校距离跨度的可辨识决定作用。"),
                 ("BA-IMM 单源机动滤波：", "融合民航先验五锚点、CTMC 跨步转移、置信收缩 EMA 与单侧有界协方差膨胀，同步提升定位精度与协方差一致性。"),
                 ("JLGA 跨照射源覆盖区航迹关联：", "结合 4D 速度正则化似然、折扣累积、二分图全局指派与竞争裕度双门限，大幅抑制高歧义场景误关联。"),
                 ("相关误差分布式融合与接力验证：", "给出逆方差加权非负收益边界，明晰 SCC 最优与 FCI 稳健的选型规律，并独立验证共视精度与互补持续跟踪收益。"),
             ],
             fill=C_ICE, title_size=14.5, body_size=12.6, space_after=11)

    add_card(s15, 7.35, 1.18, 5.43, 2.55,
             title="攻读学士学位期间取得的创新性成果",
             items=[
                 ("国家发明专利（已受理）：", "耿钧，任东，孟美汐，周仕扬. 一种考虑双基地观测集合异构的异步航迹配准方法及系统，中国，202611690369.9[P]，2026-10-29。"),
                 ("完整仿真与复现工程：", "建成覆盖配准、滤波、关联、融合的全链路可复现 MATLAB 仿真与数据溯源体系。"),
             ],
             fill=C_ICE_DARK, title_size=14.0, body_size=11.8, bar_color=C_ACCENT)

    add_card(s15, 7.35, 3.95, 5.43, 2.95,
             title="研究局限与未来展望",
             items=[
                 ("时空变电离层建模：", "结合电离层动态先验模型与实测探测数据，突破窗口内恒定单虚高假设。"),
                 ("复杂杂波下点迹关联：", "将理想链路内点迹关联扩展至真实杂波与多径干扰环境下的联合数据关联。"),
                 ("多源扩展与外场验证：", "进一步拓展至三源及以上分布式融合，并结合短波外场实测回波开展全链路验证。"),
             ],
             fill=C_ICE, title_size=14.0, body_size=11.8, bar_color=C_NAVY_MID)

    # -------------------------------------------------------------------------
    # Slide 16: 致谢与答辩结束页（白色明亮高端收尾）
    # -------------------------------------------------------------------------
    s16 = prs.slides.add_slide(blank)
    set_slide_bg(s16, C_WHITE)
    add_rect(s16, 0, 0, 13.333, 0.14, fill=C_NAVY, line=None)
    add_rect(s16, 0, 7.36, 13.333, 0.14, fill=C_NAVY, line=None)

    # 底部淡雅主楼水印
    wm2_w = 5.4
    wm2_h = wm2_w * (bh / bw)
    s16.shapes.add_picture(str(BUILDING_WM), Inches((13.333 - wm2_w) / 2), Inches(4.85),
                           width=Inches(wm2_w), height=Inches(wm2_h))

    # 顶部居中哈工大 | 未来技术学院完整校标
    fl2_h = 0.62
    fl2_w = fl2_h * (fw / fh)
    s16.shapes.add_picture(str(LOGO_FULL), Inches((13.333 - fl2_w) / 2), Inches(0.85),
                           width=Inches(fl2_w), height=Inches(fl2_h))

    # 中央核心致谢文字
    add_textbox(s16, 1.0, 2.25, 11.333, 0.95, "敬 请 各 位 专 家 批 评 指 正",
                font_size=36, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, margin=0.0)
    add_textbox(s16, 1.5, 3.30, 10.333, 0.48, "Thank You for Your Attention  |  Q & A",
                font_size=16, color=C_NAVY_MID, align=PP_ALIGN.CENTER, font_name=FONT_EN, margin=0.0)

    # 信息条
    add_rect(s16, 3.15, 4.02, 7.03, 0.68, fill=C_ICE, line=C_BORDER, line_pt=0.8, rounded=True)
    add_textbox(s16, 3.15, 4.02, 7.03, 0.68,
                "答辩人：任 东（2023112696）   |   指导教师：耿 钧 副教授   |   未来技术学院",
                font_size=13, color=C_INK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.0)

    # 校训
    m2_w = 3.2
    m2_h = m2_w * (mh / mw)
    s16.shapes.add_picture(str(MOTTO_IMG), Inches((13.333 - m2_w) / 2), Inches(6.25),
                           width=Inches(m2_w), height=Inches(m2_h))

    prs.save(str(OUT_PPTX))
    print(f"[DONE] 已生成答辩 PPT: {OUT_PPTX}（共 {len(prs.slides)} 页）")


if __name__ == "__main__":
    build_deck()
