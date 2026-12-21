# -*- coding: utf-8 -*-
"""评估“两发单收”共享接收站选址：覆盖几何、群距离补偿与定位几何因子。

背景：原论文与 MATLAB 工程按“两发两收”实现（近共视 R1/R2 位于 104.0E/30.7N 与
106.5E/29.6N；覆盖互补 R1/R2 位于 92.5E/31.45N 与 92.5E/30.55N）。实际系统为
“两发一收”，本脚本在不改动研究工程源码的前提下，离线搜索共享接收站和两发射站
可调位置的候选方案，评估：
  1) 覆盖几何（走廊边界、共视带宽、ADS-B 目标帧可见性统计 vs 原两收配置）
  2) 每条链路群距离 Rg 相对原链路的偏差（优化发射站位置补偿）
  3) 单帧定位几何因子（[Rg, az] 两量测对二维位置的 CRLB；多普勒系数另作一致性核查，
     因单帧仅 3 个量测不足以唯一估计四维状态）
  4) 几何敏感确定性数据核对（拐弯航迹可见帧、标校样本数、表 6-3 穿越航迹几何帧数）

复现：
  cd 格式排版
  python 新稿/绘图溯源/analyze_single_rx_geometry.py
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

R_E = 6371.0
H_TRUE_KM = 320.0
HALF = {"C": 7.5, "N": 22.5}

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                      # .../格式排版
SCENE_FR24_ALL = ROOT / "文稿撰写/data/adsb_ns/scene_fr24_all.csv"
ADSB_0002 = ROOT / "文稿撰写/single_target_with-turn/data/adsb/adsb_0002.csv"


# ---------------------------------------------------------------------------
# 球面几何（与 MATLAB skywave_geometry.m / radar_coverage_check.m 对应）
# ---------------------------------------------------------------------------
def central_angle(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(np.radians, [lon1, lat1, lon2, lat2])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    a = np.clip(a, 0.0, 1.0)
    return 2.0 * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))


def arc_km(lon1, lat1, lon2, lat2):
    return R_E * central_angle(lon1, lat1, lon2, lat2)


def chord_km(lon1, lat1, lon2, lat2):
    return 2.0 * R_E * np.sin(central_angle(lon1, lat1, lon2, lat2) / 2.0)


def bearing_deg(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(np.radians, [lon1, lat1, lon2, lat2])
    dl = lon2 - lon1
    x = np.sin(dl) * np.cos(lat2)
    y = np.cos(lat1) * np.sin(lat2) - np.sin(lat1) * np.cos(lat2) * np.cos(dl)
    return np.degrees(np.arctan2(x, y)) % 360.0


def ang_diff(a, b):
    return np.abs((a - b + 180.0) % 360.0 - 180.0)


def slant_from_chord(d_km, h_km=H_TRUE_KM):
    return np.sqrt(d_km ** 2 + (2.0 * h_km) ** 2)


def group_range_km(tx_lon, tx_lat, rx_lon, rx_lat, tgt_lon, tgt_lat, h_km=H_TRUE_KM):
    d_tx = chord_km(tx_lon, tx_lat, tgt_lon, tgt_lat)
    d_rx = chord_km(rx_lon, rx_lat, tgt_lon, tgt_lat)
    return slant_from_chord(d_tx, h_km) + slant_from_chord(d_rx, h_km)


def coverage_flags(rx_lon, rx_lat, beam_center, half, tgt_lon, tgt_lat, dist="arc"):
    d = arc_km(rx_lon, rx_lat, tgt_lon, tgt_lat) if dist == "arc" else chord_km(rx_lon, rx_lat, tgt_lon, tgt_lat)
    az = bearing_deg(rx_lon, rx_lat, tgt_lon, tgt_lat)
    return (d >= 1000.0) & (d <= 2000.0) & (ang_diff(az, beam_center) <= half)


def load_scene_positions():
    lon, lat = [], []
    with open(SCENE_FR24_ALL, encoding="utf-8-sig") as f:
        for r in csv.reader(f):
            if len(r) >= 11 and r[2] and r[1]:
                lon.append(float(r[2]))
                lat.append(float(r[1]))
    return np.array(lon), np.array(lat)


def load_adsb0002_positions():
    lon, lat = [], []
    with open(ADSB_0002, encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        for r in rd:
            lon.append(float(r["lon"]))
            lat.append(float(r["lat"]))
    return np.array(lon), np.array(lat)


# ---------------------------------------------------------------------------
# 单帧几何因子：量测 [Rg(km), az(rad), vd(km/s)] 对 [e, n, ve, vn] 的 CRLB
# ---------------------------------------------------------------------------
def crlb_pos_rms_km(tx_lon, tx_lat, rx_lon, rx_lat, tlon, tlat, sigma_r, sigma_az_deg, sigma_vd,
                    h_km=H_TRUE_KM):
    """返回每个目标点单帧 CRLB 位置 2D 误差 RMS (km)。"""
    eps = 0.01  # km
    tlon = np.asarray(tlon, dtype=float)
    tlat = np.asarray(tlat, dtype=float)
    dlat = eps / 110.57
    dlon = eps / (111.32 * np.cos(np.radians(tlat)))

    def meas(lo, la):
        rg = group_range_km(tx_lon, tx_lat, rx_lon, rx_lat, lo, la, h_km)
        az = np.radians(bearing_deg(rx_lon, rx_lat, lo, la))
        # 多普勒系数：vd = c . v，c = (Dtx/rtx) u_tx + (Drx/rrx) u_rx
        dtx = chord_km(tx_lon, tx_lat, lo, la)
        drx = chord_km(rx_lon, rx_lat, lo, la)
        rtx = slant_from_chord(dtx, h_km)
        rrx = slant_from_chord(drx, h_km)
        ux_tx = np.sin(np.radians(bearing_deg(tx_lon, tx_lat, lo, la)))
        uy_tx = np.cos(np.radians(bearing_deg(tx_lon, tx_lat, lo, la)))
        ux_rx = np.sin(np.radians(bearing_deg(rx_lon, rx_lat, lo, la)))
        uy_rx = np.cos(np.radians(bearing_deg(rx_lon, rx_lat, lo, la)))
        ce = (dtx / rtx) * ux_tx + (drx / rrx) * ux_rx
        cn = (dtx / rtx) * uy_tx + (drx / rrx) * uy_rx
        return rg, az, ce, cn

    rg0, az0, ce, cn = meas(tlon, tlat)
    rg_e, az_e, _, _ = meas(tlon + dlon, tlat)
    rg_w, az_w, _, _ = meas(tlon - dlon, tlat)
    rg_n, az_n, _, _ = meas(tlon, tlat + dlat)
    rg_s, az_s, _, _ = meas(tlon, tlat - dlat)

    # 数值微分：东向位移 +dlon 对应 +eps km
    dRg_de = (rg_e - rg_w) / (2 * eps)
    dRg_dn = (rg_n - rg_s) / (2 * eps)
    daz_de = (az_e - az_w) / (2 * eps)
    daz_dn = (az_n - az_s) / (2 * eps)

    # 状态 [e, n]，量测 [Rg, az]，线性化 H (N,2,2)
    n = len(tlon)
    H = np.zeros((n, 2, 2))
    H[:, 0, 0] = dRg_de
    H[:, 0, 1] = dRg_dn
    H[:, 1, 0] = daz_de
    H[:, 1, 1] = daz_dn

    W = np.diag([1.0 / sigma_r ** 2, 1.0 / (np.radians(sigma_az_deg) ** 2)])
    HTW = np.einsum("nji,jk->nik", H, W)
    FIM = np.einsum("nij,njk->nik", HTW, H)
    FIM += np.eye(2)[None] * 1e-12
    P = np.linalg.inv(FIM)
    return np.sqrt(P[:, 0, 0] + P[:, 1, 1])


def doppler_coeff(tx_lon, tx_lat, rx_lon, rx_lat, tlon, tlat, h_km=H_TRUE_KM):
    """多普勒系数向量 c = (Dtx/rtx) u_tx + (Drx/rrx) u_rx（vd = c·v）。"""
    dtx = chord_km(tx_lon, tx_lat, tlon, tlat)
    drx = chord_km(rx_lon, rx_lat, tlon, tlat)
    rtx = slant_from_chord(dtx, h_km)
    rrx = slant_from_chord(drx, h_km)
    bx = bearing_deg(tx_lon, tx_lat, tlon, tlat)
    ux_tx, uy_tx = np.sin(np.radians(bx)), np.cos(np.radians(bx))
    cx = bearing_deg(rx_lon, rx_lat, tlon, tlat)
    ux_rx, uy_rx = np.sin(np.radians(cx)), np.cos(np.radians(cx))
    ce = (dtx / rtx) * ux_tx + (drx / rrx) * ux_rx
    cn = (dtx / rtx) * uy_tx + (drx / rrx) * uy_rx
    return ce, cn


# ---------------------------------------------------------------------------
# 布局定义（原始两发两收）
# ---------------------------------------------------------------------------
LAYOUTS = {
    "C": dict(  # 覆盖互补（第 3/4/5/6.6 章使用）
        rx1=(92.50, 31.45), tx1=(88.50, 31.45), c1=83.533,
        rx2=(92.50, 30.55), tx2=(88.50, 30.55), c2=88.770,
        half=7.5, ref=(107.40, 31.00), tilt=4.6,
        sig1=(10.0, 1.0, 2.0e-3), sig2=(20.0, 1.5, 4.0e-3),
    ),
    "N": dict(  # 近共视（第 6.5 章及第 6 章模型对照使用）
        rx1=(104.00, 30.70), tx1=(100.00, 30.70), c1=93.0,
        rx2=(106.50, 29.60), tx2=(102.50, 29.60), c2=93.0,
        half=22.5, ref=None, tilt=None,
        sig1=(10.0, 1.0, 2.0e-3), sig2=(20.0, 1.5, 4.0e-3),
    ),
}


# ---------------------------------------------------------------------------
# 覆盖评估
# ---------------------------------------------------------------------------
def corridor_bounds_C(rx, c1, c2, half=7.5, dist="chord"):
    lats = np.linspace(26.0, 36.0, 20001)
    lons = np.full_like(lats, 107.40)
    f1 = coverage_flags(rx[0], rx[1], c1, half, lons, lats, dist)
    f2 = coverage_flags(rx[0], rx[1], c2, half, lons, lats, dist)
    b = {}
    for name, m in (("r1", f1), ("r2", f2), ("both", f1 & f2), ("union", f1 | f2)):
        b[name] = (float(lats[m].min()), float(lats[m].max())) if m.any() else (np.nan, np.nan)
    span = lambda x: (x[1] - x[0]) * 110.57 if np.isfinite(x[0]) else np.nan
    return b, {k: span(v) for k, v in b.items()}


def evaluate_layout_C_candidate(rx, tilt1, tilt2, scene_lon, scene_lat, old1, old2, dist="chord"):
    az_ref = bearing_deg(rx[0], rx[1], *LAYOUTS["C"]["ref"])
    c1 = az_ref - tilt1
    c2 = az_ref + tilt2
    f1 = coverage_flags(rx[0], rx[1], c1, 7.5, scene_lon, scene_lat, dist)
    f2 = coverage_flags(rx[0], rx[1], c2, 7.5, scene_lon, scene_lat, dist)
    mismatch = int((f1 != old1).sum() + (f2 != old2).sum())
    counts = dict(only1=int((f1 & ~f2).sum()), only2=int((~f1 & f2).sum()),
                  both=int((f1 & f2).sum()), union=int((f1 | f2).sum()))
    return dict(rx=rx, c1=c1, c2=c2, mismatch=mismatch, counts=counts,
                ext1=counts["union"] / max(1, counts["only1"] + counts["both"]) - 1.0,
                ext2=counts["union"] / max(1, counts["only2"] + counts["both"]) - 1.0,
                flags=(f1, f2))


def evaluate_layout_N_candidate(rx, beam, lon, lat, old1, old2, dist="arc"):
    f = coverage_flags(rx[0], rx[1], beam, HALF["N"], lon, lat, dist)
    mismatch = int((f != old1).sum() + (f != old2).sum())
    return dict(rx=rx, beam=beam, mismatch=mismatch, n_cover=int(f.sum()), total=int(f.size))


# ---------------------------------------------------------------------------
# 发射站位置优化：最小化相对原链路的 Rg 偏差
# ---------------------------------------------------------------------------
def optimize_tx(old_tx, old_rx, new_rx, tlon, tlat, h_km=H_TRUE_KM):
    rg_old = group_range_km(old_tx[0], old_tx[1], old_rx[0], old_rx[1], tlon, tlat, h_km)

    def loss(x):
        rg_new = group_range_km(x[0], x[1], new_rx[0], new_rx[1], tlon, tlat, h_km)
        d = rg_new - rg_old
        return float(np.sqrt(np.mean(d ** 2)))

    best = None
    for dlo in (-2.0, -1.0, 0.0, 1.0, 2.0):
        for dla in (-1.0, 0.0, 1.0):
            x0 = np.array([old_tx[0] + dlo, old_tx[1] + dla])
            r = minimize(loss, x0, method="Nelder-Mead",
                         options=dict(xatol=1e-4, fatol=1e-4, maxiter=800))
            if best is None or r.fun < best.fun:
                best = r
    rg_new = group_range_km(best.x[0], best.x[1], new_rx[0], new_rx[1], tlon, tlat, h_km)
    d = rg_new - rg_old
    return dict(tx=tuple(best.x), rms_km=float(np.sqrt(np.mean(d ** 2))),
                max_km=float(np.max(np.abs(d))), mean_km=float(np.mean(d)))


def report_link(name, old_tx, old_rx, new_tx, new_rx, tlon, tlat, sig, h_km=H_TRUE_KM):
    rc_old = crlb_pos_rms_km(old_tx[0], old_tx[1], old_rx[0], old_rx[1], tlon, tlat, *sig, h_km=h_km)
    rc_new = crlb_pos_rms_km(new_tx[0], new_tx[1], new_rx[0], new_rx[1], tlon, tlat, *sig, h_km=h_km)
    ratio = rc_new / rc_old
    ce0, cn0 = doppler_coeff(old_tx[0], old_tx[1], old_rx[0], old_rx[1], tlon, tlat, h_km)
    ce1, cn1 = doppler_coeff(new_tx[0], new_tx[1], new_rx[0], new_rx[1], tlon, tlat, h_km)
    c0 = np.hypot(ce0, cn0)
    c1 = np.hypot(ce1, cn1)
    cosang = np.clip((ce0 * ce1 + cn0 * cn1) / np.maximum(c0 * c1, 1e-12), -1.0, 1.0)
    base_old = arc_km(old_tx[0], old_tx[1], old_rx[0], old_rx[1])
    base_new = arc_km(new_tx[0], new_tx[1], new_rx[0], new_rx[1])
    return dict(
        link=name,
        base_old=float(base_old), base_new=float(base_new),
        crlb_old_mean=float(rc_old.mean()), crlb_new_mean=float(rc_new.mean()),
        crlb_ratio_mean=float(ratio.mean()), crlb_ratio_p05=float(np.percentile(ratio, 5)),
        crlb_ratio_p95=float(np.percentile(ratio, 95)),
        doppler_ratio_mean=float(np.mean(c1 / c0)),
        doppler_angle_deg=float(np.degrees(np.mean(np.arccos(cosang)))),
    )


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def evaluate_shared_candidate(rx, tx1, tx2, tilt=4.6, dist="chord"):
    """固定共享接收站与两台发射站，基于全局可见帧评估覆盖、Rg 偏差与 CRLB。"""
    scene_lon, scene_lat = load_scene_positions()
    L = LAYOUTS["C"]
    az_ref = bearing_deg(rx[0], rx[1], *L["ref"])
    c1, c2 = az_ref - tilt, az_ref + tilt
    old1 = coverage_flags(L["rx1"][0], L["rx1"][1], L["c1"], L["half"], scene_lon, scene_lat, "chord")
    old2 = coverage_flags(L["rx2"][0], L["rx2"][1], L["c2"], L["half"], scene_lon, scene_lat, "chord")
    vis = old1 | old2
    tl, ta = scene_lon[vis][::2], scene_lat[vis][::2]
    out = {}
    for link, old_tx, old_rx, tx, sig in (
        ("1", L["tx1"], L["rx1"], tx1, L["sig1"]),
        ("2", L["tx2"], L["rx2"], tx2, L["sig2"]),
    ):
        rg_old = group_range_km(old_tx[0], old_tx[1], old_rx[0], old_rx[1], tl, ta)
        rg_new = group_range_km(tx[0], tx[1], rx[0], rx[1], tl, ta)
        d = rg_new - rg_old
        rep = report_link(link, old_tx, old_rx, tx, rx, tl, ta, sig)
        rep.update(rms_km=float(np.sqrt(np.mean(d * d))), max_km=float(np.max(np.abs(d))),
                   mean_km=float(np.mean(d)))
        out[f"link{link}"] = rep
    return c1, c2, out


def deterministic_audit(rx_list):
    """核查对几何直接敏感的确定性数据：拐弯航迹、标校样本数与表 6-3 几何帧数。"""
    L = LAYOUTS["C"]
    scene_lon, scene_lat = load_scene_positions()
    old1 = coverage_flags(L["rx1"][0], L["rx1"][1], L["c1"], L["half"], scene_lon, scene_lat, "chord")
    old2 = coverage_flags(L["rx2"][0], L["rx2"][1], L["c2"], L["half"], scene_lon, scene_lat, "chord")
    print("\n" + "=" * 78)
    print("几何敏感确定性数据核对（覆盖互补；候选共享站 + 偏转 4.6°）")

    turn_path = HERE / "数据" / "第三章" / "turn_reference.csv"
    tlon, tlat = [], []
    with open(turn_path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            tlon.append(float(r["lon"]))
            tlat.append(float(r["lat"]))
    tlon, tlat = np.array(tlon), np.array(tlat)
    print(f"\n  第三章拐弯航迹（{len(tlon)} 帧）")
    for name, rx, c1, c2 in rx_list:
        f1 = coverage_flags(rx[0], rx[1], c1, L["half"], tlon, tlat, "arc")
        f2 = coverage_flags(rx[0], rx[1], c2, L["half"], tlon, tlat, "arc")
        print(f"    {name:8s}: R1={int(f1.sum())} R2={int(f2.sum())} 并集={int((f1|f2).sum())}/{len(tlon)}")

    calib_path = ROOT / "文稿撰写/single_target_with-turn/data/adsb/calib_utc12_18.csv"
    clon, clat = [], []
    with open(calib_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if len(row) < 3:
                continue
            try:
                la, lo = float(row[1]), float(row[2])
            except ValueError:
                continue
            if np.isfinite(lo) and np.isfinite(la) and 105.0 <= lo <= 125.0 and 20.0 <= la <= 40.0:
                clon.append(lo)
                clat.append(la)
    clon, clat = np.array(clon), np.array(clat)
    print(f"\n  第三章标校样本数（区域窗内 {len(clon)} 个原始目标帧）")
    o_c1 = coverage_flags(L["rx1"][0], L["rx1"][1], L["c1"], L["half"], clon, clat, "arc")
    o_c2 = coverage_flags(L["rx2"][0], L["rx2"][1], L["c2"], L["half"], clon, clat, "arc")
    print(f"    原布局  : R1={int(o_c1.sum())} R2={int(o_c2.sum())}")
    for name, rx, c1, c2 in rx_list:
        f1 = coverage_flags(rx[0], rx[1], c1, L["half"], clon, clat, "arc")
        f2 = coverage_flags(rx[0], rx[1], c2, L["half"], clon, clat, "arc")
        print(f"    {name:8s}: R1={int(f1.sum())} R2={int(f2.sum())}")

    run_dir = HERE / "数据" / "第六章" / "冻结验证"
    print("\n  第六章表6-3穿越航迹几何帧数（R1/R2/共视/并集，弧长口径）")
    for case in ("vertical", "diag45", "near", "far"):
        path = run_dir / f"{case}_46101_samples.csv"
        lon, lat = [], []
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                lon.append(float(r["truth_lon"]))
                lat.append(float(r["truth_lat"]))
        lon, lat = np.array(lon), np.array(lat)
        f1o = coverage_flags(L["rx1"][0], L["rx1"][1], L["c1"], L["half"], lon, lat, "arc")
        f2o = coverage_flags(L["rx2"][0], L["rx2"][1], L["c2"], L["half"], lon, lat, "arc")
        parts = [f"原={int(f1o.sum())}/{int(f2o.sum())}/{int((f1o&f2o).sum())}/{int((f1o|f2o).sum())}"]
        for name, rx, c1, c2 in rx_list:
            f1 = coverage_flags(rx[0], rx[1], c1, L["half"], lon, lat, "arc")
            f2 = coverage_flags(rx[0], rx[1], c2, L["half"], lon, lat, "arc")
            uni = int((f1 | f2).sum())
            mx = max(int(f1.sum()), int(f2.sum()))
            parts.append(f"{name}={int(f1.sum())}/{int(f2.sum())}/{int((f1&f2).sum())}/{uni}(上限比{uni/mx:.3f})")
        print(f"    {case:8s}: " + " | ".join(parts))


def main():
    scene_lon, scene_lat = load_scene_positions()
    n_scene = len(scene_lon)
    L = LAYOUTS["C"]

    # 旧几何基准（弦长口径，与论文 2.5.2 / 图 2-3 一致）
    old_c1 = L["c1"]
    old_c2 = L["c2"]
    old1c = coverage_flags(L["rx1"][0], L["rx1"][1], old_c1, L["half"], scene_lon, scene_lat, "chord")
    old2c = coverage_flags(L["rx2"][0], L["rx2"][1], old_c2, L["half"], scene_lon, scene_lat, "chord")
    old1a = coverage_flags(L["rx1"][0], L["rx1"][1], old_c1, L["half"], scene_lon, scene_lat, "arc")
    old2a = coverage_flags(L["rx2"][0], L["rx2"][1], old_c2, L["half"], scene_lon, scene_lat, "arc")
    bounds_old, spans_old = corridor_bounds_C(L["rx1"], old_c1, old_c2)  # 用 R1 占位，再看原两站
    # 原两站走廊边界（各站分别）
    def one_bounds(rx, c, dist="chord"):
        lats = np.linspace(26.0, 36.0, 20001)
        lons = np.full_like(lats, 107.40)
        m = coverage_flags(rx[0], rx[1], c, L["half"], lons, lats, dist)
        return float(lats[m].min()), float(lats[m].max())
    b1 = one_bounds(L["rx1"], old_c1)
    b2 = one_bounds(L["rx2"], old_c2)
    print("=" * 78)
    print("基准验证（原两发两收，覆盖互补布设，弦长口径）")
    print(f"  scene frames={n_scene}: only1={(old1c & ~old2c).sum()} only2={(~old1c & old2c).sum()} both={(old1c & old2c).sum()} union={(old1c | old2c).sum()}")
    print(f"  原 R1 覆盖 {b1[0]:.2f}–{b1[1]:.2f}N ({(b1[1]-b1[0])*110.57:.0f} km), R2 覆盖 {b2[0]:.2f}–{b2[1]:.2f}N ({(b2[1]-b2[0])*110.57:.0f} km)")
    print(f"  原共视 {max(b1[0],b2[0]):.2f}–{min(b1[1],b2[1]):.2f}N ({(min(b1[1],b2[1])-max(b1[0],b2[0]))*110.57:.0f} km), 并集 {min(b1[0],b2[0]):.2f}–{max(b1[1],b2[1]):.2f}N ({(max(b1[1],b2[1])-min(b1[0],b2[0]))*110.57:.0f} km)")
    print(f"  原 Rg/Rx 基线: link1={arc_km(*L['tx1'], *L['rx1']):.0f} km, link2={arc_km(*L['tx2'], *L['rx2']):.0f} km; 两 Rx 间距={arc_km(*L['rx1'], *L['rx2']):.0f} km")

    # 采样点（去重、抽稀以免优化过慢）
    vis_old = old1c | old2c
    sel = vis_old
    tl = scene_lon[sel][::2]
    ta = scene_lat[sel][::2]
    print(f"  优化用目标点 {len(tl)} 个（可见帧抽稀 2）×")

    # ---------------- 布局 C：接收站搜索 ----------------
    cands = []
    tilts = np.arange(3.0, 6.31, 0.1)
    for rlon in np.arange(92.0, 93.01, 0.1):
        for rlat in np.arange(30.75, 31.36, 0.05):
            rx = (round(float(rlon), 2), round(float(rlat), 2))
            fl1 = []
            fl2 = []
            # 先按每个 tilt 预算标志，再做维度复用
            for t in tilts:
                c1 = bearing_deg(rx[0], rx[1], *L["ref"]) - t
                f1 = coverage_flags(rx[0], rx[1], c1, 7.5, scene_lon, scene_lat, "chord")
                fl1.append((int((f1 != old1c).sum()), t, c1, f1))
            for t in tilts:
                c2 = bearing_deg(rx[0], rx[1], *L["ref"]) + t
                f2 = coverage_flags(rx[0], rx[1], c2, 7.5, scene_lon, scene_lat, "chord")
                fl2.append((int((f2 != old2c).sum()), t, c2, f2))
            m1 = min(fl1, key=lambda z: z[0])
            m2 = min(fl2, key=lambda z: z[0])
            f1, f2 = m1[3], m2[3]
            cands.append(dict(rx=rx, tilt1=m1[1], tilt2=m2[1], c1=m1[2], c2=m2[2],
                              mismatch=m1[0] + m2[0], f1=f1, f2=f2))
    cands.sort(key=lambda z: (z["mismatch"], abs(z["rx"][1] - 31.0)))
    print("\n" + "=" * 78)
    print("布局 C（覆盖互补）共享接收站候选 TOP 12（按覆盖帧失配最小）")
    print("   Rx坐标          波束中心c1/c2      失配帧  仅1/仅2/共视/并集              走廊共视/并集")
    for z in cands[:12]:
        rb, sp = corridor_bounds_C(z["rx"], z["c1"], z["c2"])
        c = z["f1"] & z["f2"]
        b = z["f1"] | z["f2"]
        print(f"  ({z['rx'][0]:5.2f},{z['rx'][1]:5.2f})  {z['c1']:6.2f}/{z['c2']:6.2f}   {z['mismatch']:5d}   "
              f"{int((z['f1']&~z['f2']).sum()):4d}/{int((~z['f1']&z['f2']).sum()):4d}/{int(c.sum()):4d}/{int(b.sum()):4d}   "
              f"{float((sp['both'] if np.isfinite(sp['both']) else np.nan)):6.1f}/{float((sp['union'] if np.isfinite(sp['union']) else np.nan)):6.1f} km")

    # 关键候选对比（中点、原北站、原南站及 top）
    named = {}
    for key, rx in (("mid", (92.50, 31.00)), ("old_R1", (92.50, 31.45)), ("old_R2", (92.50, 30.55))):
        res = evaluate_layout_C_candidate(rx, 4.6, 4.6, scene_lon, scene_lat, old1c, old2c)
        named[key] = res
    named["best"] = cands[0]

    print("\n" + "=" * 78)
    print("布局 C 关键候选：固定偏转 4.6°（mid/old_R1/old_R2）与最优候选")
    for key, z in named.items():
        rx = z["rx"]
        c1, c2 = z["c1"], z["c2"]
        rb, sp = corridor_bounds_C(rx, c1, c2)
        f1, f2 = (z["f1"], z["f2"]) if "f1" in z else (None, None)
        if f1 is None:
            ev = evaluate_layout_C_candidate(rx, 4.6, 4.6, scene_lon, scene_lat, old1c, old2c)
            f1, f2 = ev["flags"]
            mm = ev["mismatch"]
        else:
            mm = z["mismatch"]
        print(f"  [{key:6s}] Rx=({rx[0]:.2f},{rx[1]:.2f}) c1={c1:.2f} c2={c2:.2f} 失配={mm} "
              f"计数 only1/only2/both/union={int((f1&~f2).sum())}/{int((~f1&f2).sum())}/{int((f1&f2).sum())}/{int((f1|f2).sum())}")
        print(f"           R1带 {sp['r1']:.0f} km, R2带 {sp['r2']:.0f} km, 共视 {sp['both']:.0f} km, 并集 {sp['union']:.0f} km")

    # ---------------- 布局 C：发射站补偿（取 top 候选 + 中点） ----------------
    print("\n" + "=" * 78)
    print("布局 C：发射站群距离补偿（目标=可见帧抽稀；原链路 Rg 为基准）")
    eval_rxs = [("mid", named["mid"]), ("old_R1", named["old_R1"]), ("best", named["best"])]
    results = []
    for key, z in eval_rxs:
        rx = z["rx"]
        out = {"key": key, "rx": rx, "c1": z["c1"], "c2": z["c2"]}
        for link, old_tx, old_rx, sig in (
            ("1", L["tx1"], L["rx1"], L["sig1"]),
            ("2", L["tx2"], L["rx2"], L["sig2"]),
        ):
            opt = optimize_tx(old_tx, old_rx, rx, tl, ta)
            rep = report_link(link, old_tx, old_rx, opt["tx"], rx, tl, ta, sig)
            out[f"link{link}"] = dict(opt, **rep)
        results.append(out)
        print(f"  [{key}] Rx=({rx[0]:.2f},{rx[1]:.2f})")
        for link in ("1", "2"):
            d = out[f"link{link}"]
            print(f"    link{link}: Tx_old={L['tx'+link]} -> Tx_new=({d['tx'][0]:.3f},{d['tx'][1]:.3f})  "
                  f"基线 {d['base_old']:.0f}->{d['base_new']:.0f} km  Rg偏差 RMS={d['rms_km']:.1f} km max={d['max_km']:.1f} km "
                  f"| CRLB位置RMS {d['crlb_old_mean']:.2f}->{d['crlb_new_mean']:.2f} km (比值均值 {d['crlb_ratio_mean']:.3f}, "
                  f"5–95%: {d['crlb_ratio_p05']:.3f}–{d['crlb_ratio_p95']:.3f})")

    print("\n" + "=" * 78)
    print("布局 C 推荐候选（圆整坐标；Rg RMS/max 与 CRLB 对照）")
    for label, rx, tx1, tx2 in (
        ("原北站", (92.50, 31.45), (88.50, 31.45), (88.61, 29.46)),
        ("两站中点", (92.50, 31.00), (88.50, 31.99), (88.54, 30.01)),
    ):
        c1, c2, res = evaluate_shared_candidate(rx, tx1, tx2)
        ev = evaluate_layout_C_candidate(rx, 4.6, 4.6, scene_lon, scene_lat, old1c, old2c)
        rb, sp = corridor_bounds_C(rx, c1, c2)
        print(f"  [{label}] Rx=({rx[0]:.2f},{rx[1]:.2f}) Tx1={tx1} Tx2={tx2} c1/c2={c1:.2f}/{c2:.2f}")
        print(f"    覆盖失配={ev['mismatch']} 计数 only1/only2/both/union={ev['counts']['only1']}/{ev['counts']['only2']}/{ev['counts']['both']}/{ev['counts']['union']}; "
              f"走廊 R1/R2/共视/并集={sp['r1']:.0f}/{sp['r2']:.0f}/{sp['both']:.0f}/{sp['union']:.0f} km")
        for link in ("1", "2"):
            d = res[f"link{link}"]
            print(f"    link{link}: 基线 {d['base_old']:.1f}->{d['base_new']:.1f} km, Rg偏差 RMS={d['rms_km']:.2f} max={d['max_km']:.2f} km, "
                  f"CRLB {d['crlb_old_mean']:.2f}->{d['crlb_new_mean']:.2f} km (比值 {d['crlb_ratio_mean']:.3f})")

    audit_list = []
    for label, rx, tx1, tx2 in (
        ("原北站", (92.50, 31.45), (88.50, 31.45), (88.61, 29.46)),
        ("两站中点", (92.50, 31.00), (88.50, 31.99), (88.54, 30.01)),
    ):
        az_ref = bearing_deg(rx[0], rx[1], *L["ref"])
        audit_list.append((label, rx, az_ref - 4.6, az_ref + 4.6))
    deterministic_audit(audit_list)

    # ---------------- 布局 N（近共视） ----------------
    print("\n" + "=" * 78)
    print("布局 N（近共视，ADS-B 42 段 1486 帧）")
    nlon, nlat = load_adsb0002_positions()
    L_N = LAYOUTS["N"]
    o1N = coverage_flags(L_N["rx1"][0], L_N["rx1"][1], L_N["c1"], L_N["half"], nlon, nlat, "arc")
    o2N = coverage_flags(L_N["rx2"][0], L_N["rx2"][1], L_N["c2"], L_N["half"], nlon, nlat, "arc")
    print(f"  原覆盖：link1 {int(o1N.sum())}/{len(nlon)}, link2 {int(o2N.sum())}/{len(nlon)}, 同时 {int((o1N&o2N).sum())}")

    beam_cands = []
    for rlon in np.arange(103.5, 107.01, 0.1):
        for rlat in np.arange(29.2, 31.21, 0.05):
            rx = (round(float(rlon), 2), round(float(rlat), 2))
            best = None
            for bc in (91.0, 92.0, 93.0, 94.0, 95.0):
                f = coverage_flags(rx[0], rx[1], bc, L_N["half"], nlon, nlat, "arc")
                mm = int((f != o1N).sum() + (f != o2N).sum())
                if best is None or mm < best[0]:
                    best = (mm, bc, int(f.sum()))
            beam_cands.append(dict(rx=rx, beam=best[1], mismatch=best[0], n_cover=best[2]))
    beam_cands.sort(key=lambda z: (z["mismatch"], abs(z["rx"][0] - 105.25) + abs(z["rx"][1] - 30.15)))
    print("\n  TOP 10 共享接收站（覆盖标志尽量与两原链路一致，波束中心 91–95° 搜索）：")
    for z in beam_cands[:10]:
        print(f"    Rx=({z['rx'][0]:.2f},{z['rx'][1]:.2f}) beam={z['beam']:.0f} 失配={z['mismatch']} 覆盖={z['n_cover']}/{len(nlon)}")
    # 关键候选：原R1、原R2、中点
    keyN = {"old_R1": (104.00, 30.70), "mid": (105.25, 30.15), "old_R2": (106.50, 29.60)}
    visN = o1N | o2N
    tn_l = nlon[visN][::1]
    tn_a = nlat[visN][::1]
    print(f"\n  发射站补偿与 CRLB（目标=可见帧 {len(tn_l)} 个）：")
    for key, rx in keyN.items():
        # 选择该 Rx 下最优 beam
        best = None
        for bc in np.arange(90.0, 96.01, 0.5):
            f = coverage_flags(rx[0], rx[1], bc, L_N["half"], nlon, nlat, "arc")
            mm = int((f != o1N).sum() + (f != o2N).sum())
            if best is None or mm < best[0]:
                best = (mm, bc, int(f.sum()))
        print(f"  [{key}] Rx=({rx[0]:.2f},{rx[1]:.2f}) beam={best[1]:.1f} 失配={best[0]} 覆盖={best[2]}/{len(nlon)}")
        for link, old_tx, old_rx, sig in (
            ("1", L_N["tx1"], L_N["rx1"], L_N["sig1"]),
            ("2", L_N["tx2"], L_N["rx2"], L_N["sig2"]),
        ):
            opt = optimize_tx(old_tx, old_rx, rx, tn_l, tn_a)
            rep = report_link(link, old_tx, old_rx, opt["tx"], rx, tn_l, tn_a, sig)
            print(f"    link{link}: Tx_old={old_tx} -> Tx_new=({opt['tx'][0]:.3f},{opt['tx'][1]:.3f})  "
                  f"基线 {rep['base_old']:.0f}->{rep['base_new']:.0f} km  Rg偏差 RMS={opt['rms_km']:.1f} km max={opt['max_km']:.1f} km "
                  f"| CRLB {rep['crlb_old_mean']:.2f}->{rep['crlb_new_mean']:.2f} km (比值 {rep['crlb_ratio_mean']:.3f}, "
                  f"5–95% {rep['crlb_ratio_p05']:.3f}–{rep['crlb_ratio_p95']:.3f})")

    # 沿旧 R1→旧 R2 连线扫描共享接收站，Tx 逐链路按 Rg 补偿
    print("\n  沿旧R1→旧R2连线扫描共享接收站（t=0 旧R1，t=1 旧R2；波束中心 93°）")
    print("    t     Rx坐标             覆盖       link1: Tx_new / 基线 / RgRMS / CRLB比 | link2: Tx_new / 基线 / RgRMS / CRLB比")
    for t in (0.0, 0.2, 0.4, 0.5, 0.6, 0.75, 1.0):
        rx = (round(104.0 + 2.5 * t, 3), round(30.7 - 1.1 * t, 3))
        f = coverage_flags(rx[0], rx[1], 93.0, L_N["half"], nlon, nlat, "arc")
        row = f"    {t:4.2f}  ({rx[0]:7.3f},{rx[1]:6.3f})  {int(f.sum()):4d}/{len(nlon)}"
        for old_tx, old_rx, sig in (
            (L_N["tx1"], L_N["rx1"], L_N["sig1"]),
            (L_N["tx2"], L_N["rx2"], L_N["sig2"]),
        ):
            opt = optimize_tx(old_tx, old_rx, rx, tn_l, tn_a)
            rep = report_link("N", old_tx, old_rx, opt["tx"], rx, tn_l, tn_a, sig)
            row += (f" | ({opt['tx'][0]:7.3f},{opt['tx'][1]:6.3f}) / {rep['base_new']:4.0f} / "
                    f"{opt['rms_km']:4.2f} / {rep['crlb_ratio_mean']:.3f}")
        print(row)

    # 两布局基线汇总
    print("\n" + "=" * 78)
    print("风险体检：正文与脚本文本中两站/两收表述规模")
    md = (HERE.parent / "论文全文.md").read_text(encoding="utf-8")
    for kw in ("两站", "双站", "R1", "R2", "两接收站", "两站间距", "两站南北相距"):
        print(f"  {kw}: {md.count(kw)}")
    figs = sorted((HERE.parent / "Pictures").glob("*.png"))
    print(f"  Pictures 正式图数量: {len(figs)}")


if __name__ == "__main__":
    main()
