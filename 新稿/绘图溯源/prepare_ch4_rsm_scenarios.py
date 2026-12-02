"""准备第 4 章 RSM-IMM 实验的 7 条参考轨迹（3 条受控仿真 + 4 条孤立跳变局部修复的真实 ADS-B 航迹）。"""
from pathlib import Path
import json
import hashlib
import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator, UnivariateSpline

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
SCENE = PROJECT / '文稿撰写/data/adsb_ns/scene_fr24_all.csv'
OUT_DIR = HERE / '数据/第四章/rsm_scenarios'
OUT_DIR.mkdir(parents=True, exist_ok=True)

R_EARTH = 6371000.0
DEG2RAD = np.pi / 180.0
RAD2DEG = 180.0 / np.pi
COLS = ['tid', 'lat', 'lon', 'heading', 'alt', 'gs', 'c6', 'src', 'ac', 'reg',
        'ts', 'orig', 'dest', 'flight', 'c14', 'c15', 'callsign', 'c17', 'airline']


def wrap180(a):
    return (a + 180.0) % 360.0 - 180.0


def dest_point(lon_deg, lat_deg, dist_m, brg_deg):
    phi1 = lat_deg * DEG2RAD
    lam1 = lon_deg * DEG2RAD
    brg = brg_deg * DEG2RAD
    dr = dist_m / R_EARTH
    sin_p2 = np.sin(phi1) * np.cos(dr) + np.cos(phi1) * np.sin(dr) * np.cos(brg)
    phi2 = np.arcsin(np.clip(sin_p2, -1.0, 1.0))
    lam2 = lam1 + np.arctan2(np.sin(brg) * np.sin(dr) * np.cos(phi1),
                             np.cos(dr) - np.sin(phi1) * np.sin(phi2))
    return float(wrap180(lam2 * RAD2DEG)), float(phi2 * RAD2DEG)


def make_sim_track(kind):
    if kind == 'S1_straight':
        dur = 1800
        lon0, lat0, spd, hdg0 = 110.0, 30.1, 230.0, 0.0
        def omega_fn(t):
            return 0.0
    elif kind == 'S2_cruise_S':
        dur = 2100
        lon0, lat0, spd, hdg0 = 109.5, 30.0, 230.0, 20.0
        def omega_fn(t):
            if 450 <= t < 630:
                return 0.45   # 左转 0.45 deg/s (81 deg)
            if 1080 <= t < 1170:
                return -1.00  # 右转 1.00 deg/s (-90 deg)
            if 1650 <= t < 1830:
                return 0.35   # 左转 0.35 deg/s (63 deg)
            return 0.0
    elif kind == 'S3_strong_turn':
        dur = 1800
        lon0, lat0, spd, hdg0 = 109.5, 30.2, 230.0, 15.0
        def omega_fn(t):
            if 360 <= t < 480:
                return 0.70   # 强左转 0.70 deg/s (84 deg)
            if 960 <= t < 1050:
                return -1.20  # 强右转 1.20 deg/s (-108 deg)
            return 0.0
    else:
        raise ValueError(kind)

    t_fine = np.arange(0, dur + 1, 1.0)
    lon = np.zeros_like(t_fine)
    lat = np.zeros_like(t_fine)
    hdg = np.zeros_like(t_fine)
    om = np.zeros_like(t_fine)
    lon[0], lat[0], hdg[0] = lon0, lat0, hdg0
    for k in range(len(t_fine) - 1):
        om[k] = omega_fn(t_fine[k])
        # 左转 omega > 0 使真航向角减小（北 0 -> 西 270）
        hdg[k + 1] = hdg[k] - om[k] * 1.0
        lon[k + 1], lat[k + 1] = dest_point(lon[k], lat[k], spd * 1.0, hdg[k])
    om[-1] = omega_fn(t_fine[-1])

    idx = np.arange(0, len(t_fine), 30)
    t_g = t_fine[idx]
    lon_g, lat_g, hdg_g, om_g = lon[idx], lat[idx], hdg[idx], om[idx]
    ve = spd * np.sin(hdg_g * DEG2RAD)
    vn = spd * np.cos(hdg_g * DEG2RAD)
    lr = (ve / (R_EARTH * np.cos(lat_g * DEG2RAD))) * RAD2DEG
    ar = (vn / R_EARTH) * RAD2DEG
    return pd.DataFrame({
        'elapsed_sec': t_g,
        'lon': lon_g,
        'lat': lat_g,
        'lon_rate': lr,
        'lat_rate': ar,
        'turn': (np.abs(om_g) >= 0.10).astype(int),
        'omega_true_deg': om_g,
    })


def clean_adsb_surgical(df_all, tid, i0, i1, label):
    g = df_all[df_all['tid'] == tid].copy()
    g['ts_dt'] = pd.to_datetime(g['ts'])
    g = g.sort_values('ts_dt').reset_index(drop=True)
    sub = g.iloc[i0:i1 + 1].copy().reset_index(drop=True)

    t_raw = (sub['ts_dt'] - sub['ts_dt'].iloc[0]).dt.total_seconds().to_numpy(dtype=float)
    lon_raw = sub['lon'].to_numpy(dtype=float)
    lat_raw = sub['lat'].to_numpy(dtype=float)
    gs_raw = sub['gs'].to_numpy(dtype=float) * 0.514444

    lon0, lat0 = float(np.mean(lon_raw)), float(np.mean(lat_raw))
    clat0 = float(np.cos(lat0 * DEG2RAD))
    e_raw = wrap180(lon_raw - lon0) * DEG2RAD * R_EARTH * clat0
    n_raw = (lat_raw - lat0) * DEG2RAD * R_EARTH

    keep = np.ones(len(t_raw), dtype=bool)
    for _ in range(max(1, int(0.30 * len(t_raw)))):
        idx = np.where(keep)[0]
        if len(idx) < 8:
            break
        dt = np.maximum(np.diff(t_raw[idx]), 1e-6)
        vpos = np.hypot(np.diff(e_raw[idx]), np.diff(n_raw[idx])) / dt
        gsm = 0.5 * (gs_raw[idx[:-1]] + gs_raw[idx[1:]])
        mis = np.abs(vpos - gsm)
        if np.max(mis) <= 18.0:
            break
        j = int(np.argmax(mis))
        cands = [c for c in (idx[j], idx[j + 1]) if 0 < c < len(t_raw) - 1]
        if not cands:
            break
        worst_c, worst_sc = cands[0], -1.0
        for c in cands:
            pos_in = int(np.where(idx == c)[0][0])
            if 0 < pos_in < len(idx) - 1:
                p_prev, p_next = idx[pos_in - 1], idx[pos_in + 1]
                alpha = (t_raw[c] - t_raw[p_prev]) / max(t_raw[p_next] - t_raw[p_prev], 1e-6)
                ep = e_raw[p_prev] + alpha * (e_raw[p_next] - e_raw[p_prev])
                np_ = n_raw[p_prev] + alpha * (n_raw[p_next] - n_raw[p_prev])
                sc = float(np.hypot(e_raw[c] - ep, n_raw[c] - np_))
                if sc > worst_sc:
                    worst_sc, worst_c = sc, c
        keep[worst_c] = False

    idx = np.where(keep)[0]
    t_grid = np.arange(0.0, t_raw[-1] + 1e-6, 30.0)
    pe = PchipInterpolator(t_raw[idx], e_raw[idx])(t_grid)
    pn = PchipInterpolator(t_raw[idx], n_raw[idx])(t_grid)
    w = np.full(len(t_grid), 1.0 / 150.0)
    spl_e = UnivariateSpline(t_grid, pe, w=w, s=len(t_grid) * 0.9)
    spl_n = UnivariateSpline(t_grid, pn, w=w, s=len(t_grid) * 0.9)

    e_s, n_s = spl_e(t_grid), spl_n(t_grid)
    ve_s, vn_s = spl_e.derivative(1)(t_grid), spl_n.derivative(1)(t_grid)
    lat_s = lat0 + (n_s / R_EARTH) * RAD2DEG
    lon_s = wrap180(lon0 + (e_s / (R_EARTH * clat0)) * RAD2DEG)
    lr_s = (ve_s / (R_EARTH * np.cos(lat_s * DEG2RAD))) * RAD2DEG
    ar_s = (vn_s / R_EARTH) * RAD2DEG

    hdg = np.unwrap(np.arctan2(ve_s, vn_s))
    # 左转为正 -> d(-hdg)/dt
    om_s = -np.gradient(hdg, t_grid) * RAD2DEG
    turn_flag = (np.abs(om_s) >= 0.10).astype(int)
    dev_m = np.hypot(spl_e(t_raw[idx]) - e_raw[idx], spl_n(t_raw[idx]) - n_raw[idx])
    spd_s = np.hypot(ve_s, vn_s)
    meta = {
        'label': label, 'tid': tid, 'n_frames': int(len(t_grid)),
        'kept_anchors': int(len(idx)), 'raw_points': int(len(t_raw)),
        'anchor_med_dev_km': float(np.median(dev_m) / 1000.0),
        'spd_min_ms': float(spd_s.min()), 'spd_max_ms': float(spd_s.max()),
        'max_abs_omega_deg_s': float(np.max(np.abs(om_s))),
        'turn_frames': int(turn_flag.sum()),
    }
    print(f"  [{label:10s}] frames={meta['n_frames']:2d} kept={meta['kept_anchors']}/{meta['raw_points']} "
          f"dev={meta['anchor_med_dev_km']:.2f}km spd={meta['spd_min_ms']:.0f}..{meta['spd_max_ms']:.0f}m/s "
          f"max|w|={meta['max_abs_omega_deg_s']:.2f}deg/s turn={meta['turn_frames']}")
    df = pd.DataFrame({
        'elapsed_sec': t_grid, 'lon': lon_s, 'lat': lat_s,
        'lon_rate': lr_s, 'lat_rate': ar_s,
        'turn': turn_flag, 'omega_true_deg': om_s,
    })
    return df, meta


def main():
    df_all = pd.read_csv(SCENE, header=None, names=COLS)
    g14 = df_all[df_all['tid'] == 'T14342'].copy()
    g14['ts_dt'] = pd.to_datetime(g14['ts'])
    g14 = g14.sort_values('ts_dt').reset_index(drop=True)
    idx14 = np.where((g14['ts_dt'] >= '2026-10-24 10:50:00') & (g14['ts_dt'] <= '2026-10-24 11:23:30'))[0]

    g18 = df_all[df_all['tid'] == 'T18364'].copy()
    g18['ts_dt'] = pd.to_datetime(g18['ts'])
    g18 = g18.sort_values('ts_dt').reset_index(drop=True)
    idx18 = np.where(g18['alt'] >= 20000)[0]

    manifest = {
        'source': str(SCENE.relative_to(PROJECT)),
        'source_sha256': hashlib.sha256(SCENE.read_bytes()).hexdigest(),
        'scenarios': [],
    }
    for name in ['S1_straight', 'S2_cruise_S', 'S3_strong_turn']:
        df = make_sim_track(name)
        df.to_csv(OUT_DIR / f'{name}.csv', index=False)
        manifest['scenarios'].append({'label': name, 'type': 'synthetic', 'n_frames': int(len(df)),
                                      'turn_frames': int(df['turn'].sum()),
                                      'max_abs_omega_deg_s': float(np.max(np.abs(df['omega_true_deg'])))})
        print(f"  [{name:14s}] frames={len(df):2d} turn={int(df['turn'].sum()):2d} "
              f"max|w|={np.max(np.abs(df['omega_true_deg'])):.2f}deg/s")

    for label, tid, i0, i1 in [
        ('A1_T06677', 'T06677', 94, 170),
        ('A2_T14342', 'T14342', int(idx14[0]), int(idx14[-1])),
        ('A3_T07010', 'T07010', 13, 81),
        ('A4_T18364', 'T18364', int(idx18[0]), min(int(idx18[0]) + 69, int(idx18[-1]))),
    ]:
        df, meta = clean_adsb_surgical(df_all, tid, i0, i1, label)
        df.to_csv(OUT_DIR / f'{label}.csv', index=False)
        meta['type'] = 'adsb_surgical'
        manifest['scenarios'].append(meta)

    (OUT_DIR / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Saved 7 scenarios to', OUT_DIR)


if __name__ == '__main__':
    main()
