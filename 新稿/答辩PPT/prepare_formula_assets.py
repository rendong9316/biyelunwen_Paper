# -*- coding: utf-8 -*-
"""
从定稿论文 PDF 中提取 MathType 公式，生成透明、单色、高分辨率的答辩 PPT 公式图。

坐标以论文 PDF 150 dpi 页面截图为基准（左侧为 x、上方为 y），
裁剪时自动排除右侧原始公式编号；输出统一为校徽深蓝 (#0B2D5C)。
"""
from __future__ import annotations

import json
from pathlib import Path

import fitz
import numpy as np
from PIL import Image


PPT_DIR = Path(__file__).resolve().parent
THESIS_PDF = PPT_DIR.parent / "2023112696-任东-短波外辐射源双照射源航迹关联融合方法研究.pdf"
OUT_DIR = PPT_DIR / "assets" / "formulas"
MEASURE_DPI = 150
RENDER_DPI = 600
TINT = (0x0B, 0x2D, 0x5C)

# page 是 PDF 物理页码；y0/y1 为公式所在行带；eq 为论文中的公式编号。
FORMULAS = [
    ("eq2_5_doppler", 21, 240, 380, "2-5", "双基地多普勒速度量测方程"),
    ("eq3_3_range_obs", 29, 688, 726, "3-3", "含虚高与同步距离偏置的群距离观测方程"),
    ("eq3_5_cost", 29, 1435, 1538, "3-5", "多航迹加权非线性最小二乘目标函数"),
    ("eq3_6_logistic", 30, 497, 560, "3-6", "有界 Logistic 参数映射"),
    ("eq3_10_fisher", 31, 1429, 1503, "3-10", "距离子块 Fisher 信息矩阵"),
    ("eq3_12_crlb", 32, 678, 757, "3-12", "等效虚高与距离偏置的 Cramér–Rao 标准差下界"),
    ("eq3_13_alpha", 32, 891, 966, "3-13", "几何放大因子"),
    ("eq4_6_ema", 40, 1140, 1228, "4-6", "置信收缩条件期望转弯率"),
    ("eq4_7_ctmc", 41, 492, 520, "4-7", "连续时间马尔可夫链步长转移矩阵"),
    ("eq4_14_cov_inflation", 43, 1080, 1200, "4-14", "单侧有界标量预测协方差膨胀"),
    ("eq5_3_llr", 53, 1306, 1357, "5-3", "尺度不变的四维高斯比单帧对数似然比"),
    ("eq5_4_sprt", 54, 664, 698, "5-4", "折扣截断证据累积"),
    ("eq5_5_assign", 54, 1150, 1199, "5-5", "正证据二分图全局一对一指派"),
    ("eq5_6_margin", 55, 320, 373, "5-6", "次优排除裕度"),
    ("eq6_10_scc_var", 65, 651, 713, "6-10", "逆方差加权融合方差比"),
    ("eq6_11_gain_bound", 65, 791, 846, "6-11", "非负收益边界"),
    ("eq6_14_scc", 67, 238, 277, "6-14", "SCC 简单凸组合融合公式"),
    ("eq6_16_bc_gain", 67, 801, 829, "6-16", "BC 融合增益"),
    ("eq6_17_bc_state", 67, 899, 937, "6-17", "BC 融合状态与协方差更新"),
    ("eq6_19_ci_cov", 68, 528, 556, "6-19", "CI 融合信息矩阵"),
    ("eq6_22_fci_weight", 68, 1245, 1311, "6-22", "FCI 权重解析式"),
]


def extract_one(doc: fitz.Document, key: str, page_no: int, y0: int, y1: int, eq: str, desc: str) -> dict:
    """按 150 dpi 测量坐标定位，以 600 dpi 重新渲染并转为透明单色 PNG。"""
    page = doc[page_no - 1]
    measure_scale = MEASURE_DPI / 72
    # 先以测量分辨率找到公式真实外接框，只保留左侧公式主体，排除右侧 (x-x) 编号。
    clip_measure = fitz.Rect(150 / measure_scale, max(0, y0 - 8) / measure_scale,
                             965 / measure_scale, min(page.rect.height * measure_scale, y1 + 8) / measure_scale)
    probe = page.get_pixmap(matrix=fitz.Matrix(measure_scale, measure_scale), clip=clip_measure,
                            colorspace=fitz.csGRAY, alpha=False)
    probe_arr = np.frombuffer(probe.samples, dtype=np.uint8).reshape(probe.height, probe.width)
    dark = probe_arr < 232
    ys, xs = np.where(dark)
    if len(xs) == 0:
        raise RuntimeError(f"{key}: 未检测到公式像素")
    pad = 5
    x0 = clip_measure.x0 + max(0, int(xs.min()) - pad) / measure_scale
    x1 = clip_measure.x0 + min(probe.width, int(xs.max()) + pad + 1) / measure_scale
    top = clip_measure.y0 + max(0, int(ys.min()) - pad) / measure_scale
    bottom = clip_measure.y0 + min(probe.height, int(ys.max()) + pad + 1) / measure_scale
    clip = fitz.Rect(x0, top, x1, bottom)

    pix = page.get_pixmap(matrix=fitz.Matrix(RENDER_DPI / 72, RENDER_DPI / 72), clip=clip,
                          colorspace=fitz.csGRAY, alpha=False)
    gray = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
    # 白色背景转为透明 alpha；剔除扫描噪声，保留抗锯齿边缘。
    alpha = 255 - gray
    alpha[alpha < 5] = 0
    rgba = np.zeros((pix.height, pix.width, 4), dtype=np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = TINT
    rgba[..., 3] = alpha
    img = Image.fromarray(rgba, "RGBA")
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    # 留 2 px 透明保护边，避免某些渲染器裁掉最边缘抗锯齿像素。
    canvas = Image.new("RGBA", (img.width + 4, img.height + 4), (*TINT, 0))
    canvas.alpha_composite(img, (2, 2))
    out_path = OUT_DIR / f"{key}.png"
    canvas.save(out_path, optimize=True)
    return {
        "key": key,
        "file": out_path.name,
        "source_pdf": THESIS_PDF.name,
        "pdf_page": page_no,
        "printed_page": page_no - 9,
        "equation": eq,
        "description": desc,
        "clip_pdf_points": [round(v, 2) for v in clip],
        "width_px": canvas.width,
        "height_px": canvas.height,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(THESIS_PDF)
    manifest = []
    for key, page_no, y0, y1, eq, desc in FORMULAS:
        item = extract_one(doc, key, page_no, y0, y1, eq, desc)
        manifest.append(item)
        print(f"{key:26s} p{page_no:02d} ({eq:4s}) -> {item['width_px']}x{item['height_px']} px")
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] {len(manifest)} 个公式素材 -> {OUT_DIR}")


if __name__ == "__main__":
    main()
