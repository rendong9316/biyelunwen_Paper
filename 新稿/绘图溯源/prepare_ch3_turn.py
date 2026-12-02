"""仅按几何与转弯程度选择演示航迹，不根据配准结果挑选。"""
from pathlib import Path
from collections import defaultdict
import csv
import hashlib
import importlib.util
import json
import numpy as np
from scipy.interpolate import PchipInterpolator

HERE = Path(__file__).resolve().parent
DATA = HERE / '数据' / '第三章'
PROJECT = HERE.parents[2]
SCENE = PROJECT / '文稿撰写/data/adsb_ns/scene_fr24_all.csv'
CALIB = PROJECT / '文稿撰写/single_target_with-turn/data/adsb/calib_utc12_18.csv'


def clean_fr24_jumps(t_sec, lon, lat, gs_ms):
    """剔除位移速度与应答机报告地速偏差超过 18 m/s 的孤立跳变节点并以 PCHIP 局部修复。"""
    n = len(t_sec)
    t_sec = np.asarray(t_sec, dtype=float)
    lon = np.asarray(lon, dtype=float)
    lat = np.asarray(lat, dtype=float)
    gs_ms = np.asarray(gs_ms, dtype=float)
    if n < 6:
        return lon, lat, 0
    R_e = 6371000.0
    deg2rad = np.pi / 180.0
    lon0, lat0 = float(np.mean(lon)), float(np.mean(lat))
    clat0 = float(np.cos(lat0 * deg2rad))
    e = (lon - lon0) * deg2rad * R_e * clat0
    no = (lat - lat0) * deg2rad * R_e
    keep = np.ones(n, dtype=bool)
    for _ in range(max(1, int(0.30 * n))):
        idx = np.where(keep)[0]
        if len(idx) < 6:
            break
        dt_s = np.maximum(np.diff(t_sec[idx]), 1e-6)
        vpos = np.hypot(np.diff(e[idx]), np.diff(no[idx])) / dt_s
        gsm = 0.5 * (gs_ms[idx[:-1]] + gs_ms[idx[1:]])
        mis = np.abs(vpos - gsm)
        if np.max(mis) <= 18.0:
            break
        j = int(np.argmax(mis))
        cands = [c for c in (idx[j], idx[j + 1]) if 0 < c < n - 1]
        if not cands:
            break
        worst_c, worst_sc = cands[0], -1.0
        for c in cands:
            pos_in = int(np.where(idx == c)[0][0])
            if 0 < pos_in < len(idx) - 1:
                p_prev, p_next = idx[pos_in - 1], idx[pos_in + 1]
                alpha = (t_sec[c] - t_sec[p_prev]) / max(t_sec[p_next] - t_sec[p_prev], 1e-6)
                ep = e[p_prev] + alpha * (e[p_next] - e[p_prev])
                np_ = no[p_prev] + alpha * (no[p_next] - no[p_prev])
                sc = float(np.hypot(e[c] - ep, no[c] - np_))
                if sc > worst_sc:
                    worst_sc, worst_c = sc, c
        keep[worst_c] = False
    idx = np.where(keep)[0]
    n_rep = n - len(idx)
    if n_rep == 0:
        return lon, lat, 0
    e_fix = PchipInterpolator(t_sec[idx], e[idx])(t_sec)
    no_fix = PchipInterpolator(t_sec[idx], no[idx])(t_sec)
    lat_out = lat0 + (no_fix / R_e) / deg2rad
    lon_out = lon0 + (e_fix / (R_e * clat0)) / deg2rad
    return lon_out, lat_out, n_rep


def main():
    spec = importlib.util.spec_from_file_location('scene_geometry', HERE / '_fig_ch2_new.py')
    geo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(geo)
    with CALIB.open(encoding='utf-8-sig', newline='') as f:
        calib_ids = {r[0] for r in csv.reader(f)}
    groups = defaultdict(list)
    for row in geo.read_scene():
        groups[row['icao']].append(row)
    candidates = []
    cfg = geo.COMP
    for ident, points in groups.items():
        if ident in calib_ids:
            continue
        runs, run = [], []
        for point in sorted(points, key=lambda p: p['t']):
            valid = (not 12 <= point['t'].hour < 18 and geo.in_view(
                point['lon'], point['lat'], (*cfg['r1'], cfg['c1']), cfg['half']))
            if not valid or (run and (point['t'] - run[-1]['t']).total_seconds() != 30):
                if run:
                    runs.append(run)
                run = []
            if valid:
                run.append(point)
        if run:
            runs.append(run)
        for run in runs:
            if len(run) < 35:
                continue
            headings = np.unwrap(np.radians([geo.bearing(a['lon'], a['lat'], b['lon'], b['lat'])
                for a, b in zip(run[:-5], run[5:])]))
            turn = abs(float(np.degrees(np.median(headings[-5:]) - np.median(headings[:5]))))
            candidates.append((turn, ident, run))
    if not candidates:
        raise RuntimeError('没有符合条件的独立转弯航迹')
    turn, ident, points = max(candidates, key=lambda x: (x[0], x[1]))
    t_arr = np.array([(p['t'] - points[0]['t']).total_seconds() for p in points], dtype=float)
    lon_arr = np.array([p['lon'] for p in points], dtype=float)
    lat_arr = np.array([p['lat'] for p in points], dtype=float)
    gs_arr = np.array([p.get('gs_kt', 0.0) * 0.514444 for p in points], dtype=float)
    lon_clean, lat_clean, n_rep = clean_fr24_jumps(t_arr, lon_arr, lat_arr, gs_arr)
    DATA.mkdir(parents=True, exist_ok=True)
    with (DATA / 'turn_reference.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['elapsed_sec', 'lon', 'lat'])
        writer.writerows([(float(t_arr[i]), float(lon_clean[i]), float(lat_clean[i])) for i in range(len(points))])
    meta = dict(source=str(SCENE.relative_to(PROJECT)),
        source_sha256=hashlib.sha256(SCENE.read_bytes()).hexdigest(),
        calibration_source=str(CALIB.relative_to(PROJECT)),
        calibration_sha256=hashlib.sha256(CALIB.read_bytes()).hexdigest(),
        track_id=ident, start_utc=str(points[0]['t']), end_utc=str(points[-1]['t']),
        n_samples=len(points), n_jump_repaired=int(n_rep), heading_change_deg=turn,
        selection='R1视场内、时间连续30 s、至少35点、UTC12–18之外、身份不在标校表；取首尾五步航向中位数变化最大的段',
        note='仅选择几何形态并对孤立位置跳变点做 PCHIP 局部修复，尚未生成噪声或计算配准效果；雷达量测由模型生成')
    (DATA / 'turn_selection.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
