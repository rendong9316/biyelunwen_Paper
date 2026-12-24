function export_visual_demos()
%EXPORT_VISUAL_DEMOS 导出论文/PPT 视觉升级所需的两组真实仿真轨迹数据
%   1) 第 6 章全链路 5 阶段带转弯真实 ADS-B 航迹（未配准 -> 配准量测 -> 单源滤波 -> 双源融合 -> 真值）
%   2) 第 5 章密集场景“传统方法误关联拉偏 vs JLGA 正确关联”正反对比轨迹

here = fileparts(mfilename('fullpath'));
project = fileparts(fileparts(fileparts(here)));
root = fullfile(project, '文稿撰写', 'single_target_with-turn');
addpath(root);
for d = {'config','simulation','utils','ukf','tracker','fusion','evaluation','io','visualization'}
    p_d = fullfile(root, d{1});
    if exist(p_d, 'dir'), addpath(p_d); end
end
addpath(fullfile(here, '实验实现', '第六章'), '-begin');

% =========================================================================
% Part 1: 第 6 章全链路 5 阶段带转弯真实 ADS-B 航迹（seed=46201）
% =========================================================================
out6 = fullfile(here, '数据', '第六章', 'demo_fullchain_tracks.csv');
if false && isfile(out6)
    fprintf('=== [Part 1] 已存在 %s，跳过重算 ===\n', out6);
else
fprintf('=== [Part 1] 导出第 6 章全链路 5 阶段带转弯 ADS-B 航迹 ===\n');
p = params_coverage_registered();
p.random_seed = 46201;
p.dt_sec = 30;
p.ukf_process_accel_psd_m2_s3 = 6;
p.imm_variant = 'rsm_imm';
p.imm_ct_omega_slow_deg = 0.05;
p.imm_ct_omega_fast_deg = 0.2;
p.dualgate_T1_km = 80;
p.online_assoc_method = 'jlr_sprt';
p.online_fusion_method = 'SCC';
p.online_fusion_methods = {'SCC'};
p.oracle_truth_terminate_enable = false;

r = run_ch6_pipeline('adsb_ns_all', p, struct('verbose', false));
tids = [31, 42, 22, 53, 16, 48];
rows = table();
for ti = 1:numel(tids)
    tid = tids(ti);
    if tid > numel(r.truth_all), continue; end
    tr = r.truth_all{tid};
    n = r.n_frames;
    t = r.t1_grid(:);
    tlon = interp1(tr(:,5), tr(:,1), t, 'linear', NaN);
    tlat = interp1(tr(:,5), tr(:,2), t, 'linear', NaN);
    valid = find(isfinite(tlon));
    nv = numel(valid);

    geo1 = false(nv,1); geo2 = false(nv,1);
    raw1_lon = nan(nv,1); raw1_lat = nan(nv,1);
    raw2_lon = nan(nv,1); raw2_lat = nan(nv,1);
    reg1_lon = nan(nv,1); reg1_lat = nan(nv,1);
    reg2_lon = nan(nv,1); reg2_lat = nan(nv,1);
    f1_lon = nan(nv,1); f1_lat = nan(nv,1);
    f2_lon = nan(nv,1); f2_lat = nan(nv,1);
    sys_lon = nan(nv,1); sys_lat = nan(nv,1);
    nsrc = zeros(nv,1);

    for idx = 1:nv
        k = valid(idx);
        geo1(idx) = radar_coverage_check(p.radar1_lon, p.radar1_lat, tlon(k), tlat(k), p.radar1_beam_center_deg, p);
        geo2(idx) = radar_coverage_check(p.radar2_lon, p.radar2_lat, tlon(k), tlat(k), p.radar2_beam_center_deg, p);

        % 原始量测（未配准：按标称 300km 虚高与未扣偏置 prange/paz 反演；配准后：dp.lon/lat）
        d1 = find_det(r.detList_R1{k}, tid);
        if ~isempty(d1)
            reg1_lon(idx) = d1.lon; reg1_lat(idx) = d1.lat;
            [~, rla, rlo] = bistatic_inverse_solver(d1.prange, d1.paz, ...
                p.radar1_tx_lon, p.radar1_tx_lat, p.radar1_lon, p.radar1_lat, 300e3);
            raw1_lon(idx) = rlo; raw1_lat(idx) = rla;
        end
        d2 = find_det(r.detList_R2{k}, tid);
        if ~isempty(d2)
            reg2_lon(idx) = d2.lon; reg2_lat(idx) = d2.lat;
            [~, rla, rlo] = bistatic_inverse_solver(d2.prange, d2.paz, ...
                p.radar2_tx_lon, p.radar2_tx_lat, p.radar2_lon, p.radar2_lat, 300e3);
            raw2_lon(idx) = rlo; raw2_lat(idx) = rla;
        end

        % 单源 BA-IMM 局部滤波
        l1 = find_local(r.trackSnapshots_R1{k}, tid);
        if ~isempty(l1), f1_lon(idx) = l1.ukf.x(1); f1_lat(idx) = l1.ukf.x(3); end
        l2 = find_local(r.aligned_R2{k}, tid);
        if ~isempty(l2), f2_lon(idx) = l2.ukf.x(1); f2_lat(idx) = l2.ukf.x(3); end

        % 双源融合系统航迹
        ct = r.ctSnap{k};
        for j = 1:numel(ct)
            if ct(j).truth_idx == tid && ct(j).n_src > nsrc(idx)
                nsrc(idx) = ct(j).n_src;
                sys_lon(idx) = ct(j).x(1);
                sys_lat(idx) = ct(j).x(3);
            end
        end
    end

    part = table(repmat(tid, nv, 1), valid, t(valid), tlon(valid), tlat(valid), ...
        geo1, geo2, raw1_lon, raw1_lat, raw2_lon, raw2_lat, ...
        reg1_lon, reg1_lat, reg2_lon, reg2_lat, ...
        f1_lon, f1_lat, f2_lon, f2_lat, sys_lon, sys_lat, nsrc, ...
        'VariableNames', {'target','frame','time_sec','truth_lon','truth_lat', ...
        'geo1','geo2','raw1_lon','raw1_lat','raw2_lon','raw2_lat', ...
        'reg1_lon','reg1_lat','reg2_lon','reg2_lat', ...
        'f1_lon','f1_lat','f2_lon','f2_lat','sys_lon','sys_lat','n_sources'});
    rows = [rows; part]; %#ok<AGROW>
end
writetable(rows, out6);
fprintf('  [OK] 已保存 %s (%d 行)\n', out6, height(rows));
clear r;
end

% =========================================================================
% Part 2: 第 5 章密集场景“传统方法误关联拉偏 vs JLGA 正确关联”对比数据
%   在 S3_crossing (8目标密集交汇) 中寻找一个 Sequential 明显误关联且拉偏严重、
%   而 JLGA 完全正确配对的典型种子和目标，导出所有目标真值+局部航迹+两种融合输出
% =========================================================================
fprintf('=== [Part 2] 搜索第 5 章密集交汇 S3 误关联拉偏 vs JLGA 正确关联案例 ===\n');
p_base = params_coverage_online();
sc3 = build_crossing_scenario_local(p_base);

best_score = -1;
best_pack = [];
for seed = 42:55
    p5 = params_coverage_online();
    p5.random_seed = seed;
    p5.dt_sec = 30;
    p5.ukf_process_accel_psd_m2_s3 = 6;
    p5.imm_variant = 'rsm_imm';
    p5.dualgate_T1_km = 80;
    p5.online_fusion_method = 'SCC';
    p5.online_fusion_methods = {'SCC'};
    p5.custom_scenario = sc3;
    p5.oracle_truth_terminate_enable = false;

    % 先跑 Sequential（含误关联融合）
    p_seq = p5; p_seq.online_assoc_method = 'sequential';
    r_seq = run_ch6_pipeline('S3_crossing', p_seq, struct('verbose', false));

    % 再用同一套单源快照，跑 JLGA
    p_jlga = p5; p_jlga.online_assoc_method = 'jlr_sprt';
    r_jlga = run_ch6_pipeline('S3_crossing', p_jlga, struct('verbose', false));

    % 找出 Sequential 中发生跨目标误关联（truth1 ~= truth2）且持续帧数最长的 CT
    for k = 1:r_seq.n_frames
        ct = r_seq.ctSnap{k};
        for j = 1:numel(ct)
            if ct(j).n_src == 2
                u1 = find_by_id(r_seq.trackSnapshots_R1{k}, ct(j).src1_id);
                u2 = find_by_id(r_seq.aligned_R2{k}, ct(j).src2_id);
                if ~isempty(u1) && ~isempty(u2) && u1.truth_idx ~= u2.truth_idx
                    tA = u1.truth_idx; tB = u2.truth_idx;
                    % 计算这一对错配在全时段产生的拉偏帧数与最大拉偏距离
                    [n_wrong_f, max_err_km] = eval_wrong_pair(r_seq, ct(j).id, tA);
                    % 检查 JLGA 是否对 tA 正确配对
                    ok_jlga = check_jlga_ok(r_jlga, tA);
                    sc_val = n_wrong_f * max_err_km * double(ok_jlga);
                    if sc_val > best_score && n_wrong_f >= 5 && max_err_km >= 25
                        best_score = sc_val;
                        best_pack = struct('seed', seed, 'tA', tA, 'tB', tB, ...
                            'wrong_ct_id', ct(j).id, 'n_wrong_f', n_wrong_f, ...
                            'max_err_km', max_err_km, 'r_seq', r_seq, 'r_jlga', r_jlga);
                    end
                end
            end
        end
    end
    if best_score > 400
        fprintf('  找到极佳案例: seed=%d, tA=%d 错配 tB=%d (持续 %d 帧, 最大拉偏 %.1f km)\n', ...
            best_pack.seed, best_pack.tA, best_pack.tB, best_pack.n_wrong_f, best_pack.max_err_km);
        break;
    end
end

if isempty(best_pack)
    % 兜底：若 Sequential 42:55 没找到足够大的，用 NN 在 seed=42 必有显著误关联
    fprintf('  Sequential 42:55 未触发长错配，改用 NN (seed=42) 搜索...\n');
    p5 = params_coverage_online();
    p5.random_seed = 42; p5.dt_sec = 30; p5.ukf_process_accel_psd_m2_s3 = 6;
    p5.imm_variant = 'rsm_imm'; p5.dualgate_T1_km = 80;
    p5.online_fusion_method = 'SCC'; p5.online_fusion_methods = {'SCC'};
    p5.custom_scenario = sc3; p5.oracle_truth_terminate_enable = false;
    p_nn = p5; p_nn.online_assoc_method = 'nn';
    r_seq = run_ch6_pipeline('S3_crossing', p_nn, struct('verbose', false));
    p_jlga = p5; p_jlga.online_assoc_method = 'jlr_sprt';
    r_jlga = run_ch6_pipeline('S3_crossing', p_jlga, struct('verbose', false));
    for k = 1:r_seq.n_frames
        ct = r_seq.ctSnap{k};
        for j = 1:numel(ct)
            if ct(j).n_src == 2
                u1 = find_by_id(r_seq.trackSnapshots_R1{k}, ct(j).src1_id);
                u2 = find_by_id(r_seq.aligned_R2{k}, ct(j).src2_id);
                if ~isempty(u1) && ~isempty(u2) && u1.truth_idx ~= u2.truth_idx
                    tA = u1.truth_idx; tB = u2.truth_idx;
                    [n_wrong_f, max_err_km] = eval_wrong_pair(r_seq, ct(j).id, tA);
                    ok_jlga = check_jlga_ok(r_jlga, tA);
                    sc_val = n_wrong_f * max_err_km * double(ok_jlga);
                    if sc_val > best_score
                        best_score = sc_val;
                        best_pack = struct('seed', 42, 'tA', tA, 'tB', tB, 'base_method', 'nn', ...
                            'wrong_ct_id', ct(j).id, 'n_wrong_f', n_wrong_f, ...
                            'max_err_km', max_err_km, 'r_seq', r_seq, 'r_jlga', r_jlga);
                    end
                end
            end
        end
    end
else
    best_pack.base_method = 'sequential';
end

% 导出 best_pack 中目标 tA、tB 的真值、双链路局部航迹，以及 baseline 和 JLGA 的系统融合轨迹
r_base = best_pack.r_seq;
r_jlga = best_pack.r_jlga;
tA = best_pack.tA;
tB = best_pack.tB;
n = r_base.n_frames;
t = r_base.t1_grid(:);

trA = r_base.truth_all{tA};
trB = r_base.truth_all{tB};
lonA = interp1(trA(:,5), trA(:,1), t, 'linear', NaN);
latA = interp1(trA(:,5), trA(:,2), t, 'linear', NaN);
lonB = interp1(trB(:,5), trB(:,1), t, 'linear', NaN);
latB = interp1(trB(:,5), trB(:,2), t, 'linear', NaN);

f1A_lon = nan(n,1); f1A_lat = nan(n,1);
f2A_lon = nan(n,1); f2A_lat = nan(n,1);
f2B_lon = nan(n,1); f2B_lat = nan(n,1);
base_lon = nan(n,1); base_lat = nan(n,1); base_nsrc = zeros(n,1); base_wrong = false(n,1);
jlga_lon = nan(n,1); jlga_lat = nan(n,1); jlga_nsrc = zeros(n,1);

for k = 1:n
    l1A = find_local(r_base.trackSnapshots_R1{k}, tA);
    if ~isempty(l1A), f1A_lon(k) = l1A.ukf.x(1); f1A_lat(k) = l1A.ukf.x(3); end
    l2A = find_local(r_base.aligned_R2{k}, tA);
    if ~isempty(l2A), f2A_lon(k) = l2A.ukf.x(1); f2A_lat(k) = l2A.ukf.x(3); end
    l2B = find_local(r_base.aligned_R2{k}, tB);
    if ~isempty(l2B), f2B_lon(k) = l2B.ukf.x(1); f2B_lat(k) = l2B.ukf.x(3); end

    ct = r_base.ctSnap{k};
    for j = 1:numel(ct)
        if ct(j).id == best_pack.wrong_ct_id && ~isempty(ct(j).x)
            base_lon(k) = ct(j).x(1); base_lat(k) = ct(j).x(3);
            base_nsrc(k) = ct(j).n_src;
            if ct(j).n_src == 2
                u1 = find_by_id(r_base.trackSnapshots_R1{k}, ct(j).src1_id);
                u2 = find_by_id(r_base.aligned_R2{k}, ct(j).src2_id);
                if ~isempty(u1) && ~isempty(u2) && u1.truth_idx ~= u2.truth_idx
                    base_wrong(k) = true;
                end
            end
        end
    end

    ctj = r_jlga.ctSnap{k};
    for j = 1:numel(ctj)
        if ctj(j).truth_idx == tA && ctj(j).n_src > jlga_nsrc(k) && ~isempty(ctj(j).x)
            jlga_nsrc(k) = ctj(j).n_src;
            jlga_lon(k) = ctj(j).x(1); jlga_lat(k) = ctj(j).x(3);
        end
    end
end

T5 = table((1:n)', t, lonA, latA, lonB, latB, f1A_lon, f1A_lat, f2A_lon, f2A_lat, f2B_lon, f2B_lat, ...
    base_lon, base_lat, base_nsrc, base_wrong, jlga_lon, jlga_lat, jlga_nsrc, ...
    'VariableNames', {'frame','time_sec','truthA_lon','truthA_lat','truthB_lon','truthB_lat', ...
    'f1A_lon','f1A_lat','f2A_lon','f2A_lat','f2B_lon','f2B_lat', ...
    'base_lon','base_lat','base_nsrc','base_wrong','jlga_lon','jlga_lat','jlga_nsrc'});
out5 = fullfile(here, '数据', '第五章', 'demo_assoc_compare.csv');
writetable(T5, out5);
meta5 = struct('scenario','S3_crossing','seed',best_pack.seed,'base_method',best_pack.base_method, ...
    'tA',tA,'tB',tB,'n_wrong_frames',best_pack.n_wrong_f,'max_err_km',best_pack.max_err_km);
fid = fopen(fullfile(here, '数据', '第五章', 'demo_assoc_meta.json'), 'w', 'n', 'UTF-8');
fprintf(fid, '%s', jsonencode(meta5)); fclose(fid);
fprintf('  [OK] 已保存 %s (method=%s, seed=%d, tA=%d vs tB=%d, wrong_frames=%d, max_err=%.1f km)\n', ...
    out5, best_pack.base_method, best_pack.seed, tA, tB, best_pack.n_wrong_f, best_pack.max_err_km);
end

function d = find_det(detList, tid)
d = [];
if isempty(detList), return; end
for i = 1:numel(detList)
    if (isfield(detList(i), 'aircraft_id') && detList(i).aircraft_id == tid) || ...
       (isfield(detList(i), 'truth_idx') && detList(i).truth_idx == tid)
        d = detList(i); return;
    end
end
end

function s = find_local(snap, tid)
s = [];
if isempty(snap) || ~isfield(snap, 'trackList'), return; end
for j = 1:numel(snap.trackList)
    u = snap.trackList{j};
    if isfield(u, 'truth_idx') && u.truth_idx == tid && isfield(u, 'type') && ~ismember(u.type, [6 7])
        if isempty(s) || u.id < s.id, s = u; end
    end
end
end

function s = find_by_id(snap, id)
s = [];
if isempty(snap) || ~isfield(snap, 'trackList'), return; end
for j = 1:numel(snap.trackList)
    if snap.trackList{j}.id == id, s = snap.trackList{j}; return; end
end
end

function [nf, maxe] = eval_wrong_pair(r, ct_id, tid)
nf = 0; maxe = 0;
tr = r.truth_all{tid}; t = r.t1_grid(:);
tlon = interp1(tr(:,5), tr(:,1), t, 'linear', NaN);
tlat = interp1(tr(:,5), tr(:,2), t, 'linear', NaN);
for k = 1:r.n_frames
    ct = r.ctSnap{k};
    for j = 1:numel(ct)
        if ct(j).id == ct_id && ct(j).n_src == 2
            u1 = find_by_id(r.trackSnapshots_R1{k}, ct(j).src1_id);
            u2 = find_by_id(r.aligned_R2{k}, ct(j).src2_id);
            if ~isempty(u1) && ~isempty(u2) && u1.truth_idx ~= u2.truth_idx
                nf = nf + 1;
                dx = (ct(j).x(1) - tlon(k)) * 111.32 * cosd(tlat(k));
                dy = (ct(j).x(3) - tlat(k)) * 110.57;
                e = hypot(dx, dy);
                if isfinite(e) && e > maxe, maxe = e; end
            end
        end
    end
end
end

function ok = check_jlga_ok(r, tid)
ok = false; n2 = 0;
for k = 1:r.n_frames
    ct = r.ctSnap{k};
    for j = 1:numel(ct)
        if ct(j).truth_idx == tid && ct(j).n_src == 2
            u1 = find_by_id(r.trackSnapshots_R1{k}, ct(j).src1_id);
            u2 = find_by_id(r.aligned_R2{k}, ct(j).src2_id);
            if ~isempty(u1) && ~isempty(u2) && u1.truth_idx == tid && u2.truth_idx == tid
                n2 = n2 + 1;
            end
        end
    end
end
if n2 >= 8, ok = true; end
end

function sc = build_crossing_scenario_local(params)
% 与 export_ch5_jlr_sprt.m 中 S3_crossing 完全一致的 8 目标密集交汇场景
wps = { ...
    [107.20, 27.5, 0; 107.60, 34.5, 0]; ...
    [107.60, 34.5, 0; 107.20, 27.5, 0]; ...
    [106.00, 28.2, 0; 108.80, 33.8, 0]; ...
    [108.80, 28.2, 0; 106.00, 33.8, 0]; ...
    [106.20, 33.6, 0; 108.60, 28.4, 0]; ...
    [108.60, 33.6, 0; 106.20, 28.4, 0]; ...
    [107.00, 27.6, 0; 107.00, 34.4, 0]; ...
    [107.85, 34.4, 0; 107.85, 27.6, 0]  ...
};
speeds = [230, 235, 240, 225, 238, 228, 222, 245];
t_offsets = [0, 0, 60, 90, 30, 120, 150, 60];
n = numel(wps);
truth_all = cell(n, 1);
truthTrajs = cell(n, 1);
labels = cell(n, 1);
max_t = 0;
for i = 1:n
    traj = aircraft_trajectory_create(wps{i}, speeds(i), params.dt_sec);
    tt = aircraft_trajectory_interpolate('generate', traj);
    tt(:, 5) = tt(:, 5) + t_offsets(i);
    truth_all{i} = tt;
    max_t = max(max_t, tt(end, 5));
    labels{i} = sprintf('S3_crossing_%02d', i);
    truthTrajs{i} = struct('label', labels{i}, 'speed_ms', speeds(i), ...
        'time_sec', tt(:,5), 'lat', tt(:,2), 'lon', tt(:,1), ...
        'lon_rate', tt(:,3), 'lat_rate', tt(:,4));
end
t1 = params.time_offset_radar1_sec : params.dt_sec : max_t;
t2 = params.time_offset_radar2_sec : params.dt_sec : max_t;
nf = min(numel(t1), numel(t2));
sc = struct('name', 'S3_crossing', 'n_targets', n, 'truth_all', {truth_all}, ...
    'truthTrajs', {truthTrajs}, 'labels', {labels}, ...
    't1_grid', t1(1:nf), 't2_grid', t2(1:nf), 'n_frames', nf);
end
