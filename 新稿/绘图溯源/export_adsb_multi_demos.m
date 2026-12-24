function export_adsb_multi_demos()
%EXPORT_ADSB_MULTI_DEMOS 导出全部基于真实民航 ADS-B 航迹的可视化对比数据：
%   Part A: 第 5 章 S4 高并发真实 ADS-B 走廊（同一单源快照下对比 NN / Sequential / DualGate / MEWF vs JLGA）
%   Part B: 第 6 章 6.5 节近共视真实 ADS-B 场景（SCC / BC / CI / FCI 四融合算法空间轨迹对比）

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
% Part A: 第 5 章 S4 高并发真实 ADS-B 走廊多基线对比 (seed=42)
% =========================================================================
fprintf('=== [Part A] 第 5 章 S4 高并发真实 ADS-B 走廊（多基线误关联 vs JLGA） ===\n');
p_base = params_coverage_online();
sc_tpl = load_adsb_scenario('adsb_ns_all', p_base);
sc_s4 = compress_adsb_local(sc_tpl, 3.0, p_base);
clear sc_tpl;

p = params_coverage_registered();
p.random_seed = 42;
p.dt_sec = 30;
p.ukf_process_accel_psd_m2_s3 = 6;
p.imm_variant = 'rsm_imm';
p.dualgate_T1_km = 80;
p.online_fusion_method = 'SCC';
p.online_fusion_methods = {'SCC'};
p.online_assoc_method = 'jlr_sprt';
p.custom_scenario = sc_s4;
p.oracle_truth_terminate_enable = false;

r_jlga = run_ch6_pipeline('S4_dense_adsb', p, struct('verbose', false));
snap1 = r_jlga.trackSnapshots_R1;
snap2 = r_jlga.aligned_R2;
nf = r_jlga.n_frames;
t_grid = r_jlga.t1_grid(:);
truth_all = r_jlga.truth_all;
p_used = r_jlga.params;
ct_jlga = r_jlga.ctSnap;

% 在完全相同的单源快照上快速回放 4 种传统方法
base_methods = {'nn', 'sequential', 'dualgate', 'mewf'};
ct_bases = cell(1, numel(base_methods));
for mi = 1:numel(base_methods)
    pm = p_used;
    pm.online_assoc_method = base_methods{mi};
    pm.online_fusion_methods = {'SCC'};
    pm.online_fusion_method = 'SCC';
    ct_bases{mi} = replay_ct(snap1, snap2, nf, pm);
    fprintf('  回放 %s 完成\n', base_methods{mi});
end

% 对每种传统基线寻找最佳“误关联拉偏 vs JLGA 正确关联”真实 ADS-B 目标
used_targets = [];
cases_meta = {};
case_idx = 0;
% 优先挑 sequential, dualgate, mewf, nn 中效果最好的 3 个互不重复目标
order = [2, 3, 4, 1];
for oi = 1:numel(order)
    mi = order(oi);
    mname = base_methods{mi};
    ct_m = ct_bases{mi};
    best_sc = -1; best_info = [];
    for k = 1:nf
        ct = ct_m{k};
        for j = 1:numel(ct)
            if ct(j).n_src ~= 2 || isempty(ct(j).x), continue; end
            u1 = find_by_id(snap1{k}, ct(j).src1_id);
            u2 = find_by_id(snap2{k}, ct(j).src2_id);
            if isempty(u1) || isempty(u2) || u1.truth_idx == u2.truth_idx, continue; end
            tA = u1.truth_idx; tB = u2.truth_idx;
            if ismember(tA, used_targets), continue; end
            if ~check_jlga_ok_snap(ct_jlga, snap1, snap2, nf, tA), continue; end
            [nw, maxe, meane] = eval_wrong_ct(ct_m, snap1, snap2, truth_all, t_grid, nf, ct(j).id, tA);
            if nw >= 4 && maxe >= 22
                scv = nw * meane;
                if scv > best_sc
                    best_sc = scv;
                    best_info = struct('method', mname, 'tA', tA, 'tB', tB, ...
                        'ct_id', ct(j).id, 'nw', nw, 'maxe', maxe, 'meane', meane, 'ct_m', {ct_m});
                end
            end
        end
    end
    if ~isempty(best_info)
        case_idx = case_idx + 1;
        used_targets(end+1) = best_info.tA; %#ok<AGROW>
        out_csv = fullfile(here, '数据', '第五章', sprintf('demo_s4_adsb_case%d.csv', case_idx));
        export_one_s4_case(out_csv, best_info, ct_jlga, snap1, snap2, truth_all, t_grid, nf);
        cases_meta{end+1} = struct('case_idx', case_idx, 'method', best_info.method, ...
            'seed', 42, 'tA', best_info.tA, 'tB', best_info.tB, ...
            'wrong_frames', best_info.nw, 'max_err_km', best_info.maxe, 'mean_err_km', best_info.meane); %#ok<AGROW>
        fprintf('  [Case %d] %s: 真实目标 #%d 错配 #%d (%d 帧, 最大偏离 %.1f km, 均值 %.1f km)\n', ...
            case_idx, best_info.method, best_info.tA, best_info.tB, best_info.nw, best_info.maxe, best_info.meane);
        if case_idx >= 3, break; end
    end
end
fid = fopen(fullfile(here, '数据', '第五章', 'demo_s4_adsb_meta.json'), 'w', 'n', 'UTF-8');
fprintf(fid, '%s', jsonencode(cases_meta)); fclose(fid);
clear r_jlga snap1 snap2 ct_jlga ct_bases;

% =========================================================================
% Part B: 第 6 章 6.5 节近共视真实 ADS-B 航迹（SCC / BC / CI / FCI 空间对比）
% =========================================================================
fprintf('=== [Part B] 第 6 章 6.5 节近共视真实 ADS-B 四融合空间轨迹导出 ===\n');
p6 = simulation_params_oracle();
p6.random_seed = 46011;
p6.dt_sec = 30;
p6.ukf_process_accel_psd_m2_s3 = 6;
p6.imm_variant = 'rsm_imm';
p6.dualgate_T1_km = 80;
p6.online_assoc_method = 'jlr_sprt';
p6.online_fusion_method = 'SCC';
p6.online_fusion_methods = {'SCC', 'BC', 'CI', 'FCI'};
p6.oracle_truth_terminate_enable = false;

r6 = run_ch6_pipeline('adsb_0002', p6, struct('verbose', false));
nf6 = r6.n_frames;
t6 = r6.t1_grid(:);
T6_all = table();

for tid = 1:numel(r6.truth_all)
    tr = r6.truth_all{tid};
    tlon = interp1(tr(:,5), tr(:,1), t6, 'linear', NaN);
    tlat = interp1(tr(:,5), tr(:,2), t6, 'linear', NaN);
    valid = find(isfinite(tlon));
    nv = numel(valid);
    if nv < 15, continue; end

    f1_lo = nan(nv,1); f1_la = nan(nv,1);
    f2_lo = nan(nv,1); f2_la = nan(nv,1);
    reg1_lo = nan(nv,1); reg1_la = nan(nv,1);
    reg2_lo = nan(nv,1); reg2_la = nan(nv,1);
    scc_lo = nan(nv,1); scc_la = nan(nv,1);
    bc_lo = nan(nv,1); bc_la = nan(nv,1);
    ci_lo = nan(nv,1); ci_la = nan(nv,1);
    fci_lo = nan(nv,1); fci_la = nan(nv,1);
    nsrc = zeros(nv,1);

    for idx = 1:nv
        k = valid(idx);
        d1 = find_det(r6.detList_R1{k}, tid);
        if ~isempty(d1), reg1_lo(idx) = d1.lon; reg1_la(idx) = d1.lat; end
        d2 = find_det(r6.detList_R2{k}, tid);
        if ~isempty(d2), reg2_lo(idx) = d2.lon; reg2_la(idx) = d2.lat; end

        l1 = find_local(r6.trackSnapshots_R1{k}, tid);
        if ~isempty(l1), f1_lo(idx) = l1.ukf.x(1); f1_la(idx) = l1.ukf.x(3); end
        l2 = find_local(r6.aligned_R2{k}, tid);
        if ~isempty(l2), f2_lo(idx) = l2.ukf.x(1); f2_la(idx) = l2.ukf.x(3); end

        ct = r6.ctSnap{k};
        for j = 1:numel(ct)
            if ct(j).truth_idx == tid && ct(j).n_src == 2
                u = find_by_id(r6.trackSnapshots_R1{k}, ct(j).src1_id);
                v = find_by_id(r6.aligned_R2{k}, ct(j).src2_id);
                if ~isempty(u) && ~isempty(v) && u.truth_idx == tid && v.truth_idx == tid
                    nsrc(idx) = 2;
                    xm = ct(j).x_m;
                    scc_lo(idx) = xm{1}(1); scc_la(idx) = xm{1}(3);
                    bc_lo(idx)  = xm{2}(1); bc_la(idx)  = xm{2}(3);
                    ci_lo(idx)  = xm{3}(1); ci_la(idx)  = xm{3}(3);
                    fci_lo(idx) = xm{4}(1); fci_la(idx) = xm{4}(3);
                    break;
                end
            end
        end
    end
    if sum(nsrc == 2) < 12, continue; end
    part = table(repmat(tid, nv, 1), valid, t6(valid), tlon(valid), tlat(valid), nsrc, ...
        reg1_lo, reg1_la, reg2_lo, reg2_la, f1_lo, f1_la, f2_lo, f2_la, ...
        scc_lo, scc_la, bc_lo, bc_la, ci_lo, ci_la, fci_lo, fci_la, ...
        'VariableNames', {'target','frame','time_sec','truth_lon','truth_lat','n_sources', ...
        'reg1_lon','reg1_lat','reg2_lon','reg2_lat','f1_lon','f1_lat','f2_lon','f2_lat', ...
        'scc_lon','scc_lat','bc_lon','bc_lat','ci_lon','ci_lat','fci_lon','fci_lat'});
    T6_all = [T6_all; part]; %#ok<AGROW>
end
out65 = fullfile(here, '数据', '第六章', 'demo_65_4fusion_tracks.csv');
writetable(T6_all, out65);
fprintf('  [OK] 已保存 %s (%d 行, %d 条共视航迹)\n', out65, height(T6_all), numel(unique(T6_all.target)));
end

function ct_out = replay_ct(snap1, snap2, nf, pm)
CT = central_track_manager('init', pm);
ct_out = cell(nf, 1);
for k = 1:nf
    [CT, ~] = central_track_manager('step', CT, snap1{k}, snap2{k}, k, pm);
    ct_out{k} = CT.CT;
end
end

function export_one_s4_case(out_csv, info, ct_jlga, snap1, snap2, truth_all, t_grid, nf)
tA = info.tA; tB = info.tB;
trA = truth_all{tA}; trB = truth_all{tB};
lonA = interp1(trA(:,5), trA(:,1), t_grid, 'linear', NaN);
latA = interp1(trA(:,5), trA(:,2), t_grid, 'linear', NaN);
lonB = interp1(trB(:,5), trB(:,1), t_grid, 'linear', NaN);
latB = interp1(trB(:,5), trB(:,2), t_grid, 'linear', NaN);

f1A_lo = nan(nf,1); f1A_la = nan(nf,1);
f2A_lo = nan(nf,1); f2A_la = nan(nf,1);
f2B_lo = nan(nf,1); f2B_la = nan(nf,1);
base_lo = nan(nf,1); base_la = nan(nf,1); base_nsrc = zeros(nf,1); base_wrong = false(nf,1);
jlga_lo = nan(nf,1); jlga_la = nan(nf,1); jlga_nsrc = zeros(nf,1);

for k = 1:nf
    l1A = find_local(snap1{k}, tA);
    if ~isempty(l1A), f1A_lo(k) = l1A.ukf.x(1); f1A_la(k) = l1A.ukf.x(3); end
    l2A = find_local(snap2{k}, tA);
    if ~isempty(l2A), f2A_lo(k) = l2A.ukf.x(1); f2A_la(k) = l2A.ukf.x(3); end
    l2B = find_local(snap2{k}, tB);
    if ~isempty(l2B), f2B_lo(k) = l2B.ukf.x(1); f2B_la(k) = l2B.ukf.x(3); end

    ct = info.ct_m{k};
    for j = 1:numel(ct)
        if ct(j).id == info.ct_id && ~isempty(ct(j).x)
            base_lo(k) = ct(j).x(1); base_la(k) = ct(j).x(3); base_nsrc(k) = ct(j).n_src;
            if ct(j).n_src == 2
                u1 = find_by_id(snap1{k}, ct(j).src1_id);
                u2 = find_by_id(snap2{k}, ct(j).src2_id);
                if ~isempty(u1) && ~isempty(u2) && u1.truth_idx ~= u2.truth_idx
                    base_wrong(k) = true;
                end
            end
        end
    end

    ctj = ct_jlga{k};
    for j = 1:numel(ctj)
        if ctj(j).truth_idx == tA && ctj(j).n_src > jlga_nsrc(k) && ~isempty(ctj(j).x)
            jlga_nsrc(k) = ctj(j).n_src;
            jlga_lo(k) = ctj(j).x(1); jlga_la(k) = ctj(j).x(3);
        end
    end
end

keep = isfinite(lonA) | isfinite(lonB) | isfinite(base_lo) | isfinite(jlga_lo);
T = table(find(keep), t_grid(keep), lonA(keep), latA(keep), lonB(keep), latB(keep), ...
    f1A_lo(keep), f1A_la(keep), f2A_lo(keep), f2A_la(keep), f2B_lo(keep), f2B_la(keep), ...
    base_lo(keep), base_la(keep), base_nsrc(keep), base_wrong(keep), ...
    jlga_lo(keep), jlga_la(keep), jlga_nsrc(keep), ...
    'VariableNames', {'frame','time_sec','truthA_lon','truthA_lat','truthB_lon','truthB_lat', ...
    'f1A_lon','f1A_lat','f2A_lon','f2A_lat','f2B_lon','f2B_lat', ...
    'base_lon','base_lat','base_nsrc','base_wrong','jlga_lon','jlga_lat','jlga_nsrc'});
writetable(T, out_csv);
end

function [nw, maxe, meane] = eval_wrong_ct(ct_m, snap1, snap2, truth_all, t_grid, nf, ct_id, tA)
nw = 0; errs = [];
tr = truth_all{tA};
tlon = interp1(tr(:,5), tr(:,1), t_grid, 'linear', NaN);
tlat = interp1(tr(:,5), tr(:,2), t_grid, 'linear', NaN);
for k = 1:nf
    ct = ct_m{k};
    for j = 1:numel(ct)
        if ct(j).id == ct_id && ct(j).n_src == 2 && ~isempty(ct(j).x)
            u1 = find_by_id(snap1{k}, ct(j).src1_id);
            u2 = find_by_id(snap2{k}, ct(j).src2_id);
            if ~isempty(u1) && ~isempty(u2) && u1.truth_idx ~= u2.truth_idx
                e = hypot((ct(j).x(1)-tlon(k))*111.32*cosd(tlat(k)), (ct(j).x(3)-tlat(k))*110.57);
                if isfinite(e)
                    nw = nw + 1;
                    errs(end+1) = e; %#ok<AGROW>
                end
            end
        end
    end
end
if isempty(errs), maxe = 0; meane = 0; else, maxe = max(errs); meane = mean(errs); end
end

function ok = check_jlga_ok_snap(ct_jlga, snap1, snap2, nf, tA)
n2 = 0;
for k = 1:nf
    ct = ct_jlga{k};
    for j = 1:numel(ct)
        if ct(j).truth_idx == tA && ct(j).n_src == 2
            u1 = find_by_id(snap1{k}, ct(j).src1_id);
            u2 = find_by_id(snap2{k}, ct(j).src2_id);
            if ~isempty(u1) && ~isempty(u2) && u1.truth_idx == tA && u2.truth_idx == tA
                n2 = n2 + 1;
            end
        end
    end
end
ok = (n2 >= 6);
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

function sc_dense = compress_adsb_local(sc_orig, factor, params)
dt = params.dt_sec;
n = sc_orig.n_targets;
truth_all = cell(n, 1); truthTrajs = cell(n, 1); t0_all = zeros(n, 1);
for i = 1:n, t0_all(i) = sc_orig.truth_all{i}(1, 5); end
t_min = min(t0_all); max_t = 0;
for i = 1:n
    tt = sc_orig.truth_all{i};
    t_start_new = t_min + round((t0_all(i) - t_min) / (factor * dt)) * dt;
    shift = t_start_new - tt(1, 5);
    tt(:, 5) = tt(:, 5) + shift;
    truth_all{i} = tt;
    tr = sc_orig.truthTrajs{i}; tr.time_sec = tt(:, 5);
    truthTrajs{i} = tr;
    max_t = max(max_t, tt(end, 5));
end
t1 = params.time_offset_radar1_sec : dt : max_t;
t2 = params.time_offset_radar2_sec : dt : max_t;
nf = min(numel(t1), numel(t2));
sc_dense = struct('name', 'S4_dense_adsb', 'n_targets', n, ...
    'truth_all', {truth_all}, 'truthTrajs', {truthTrajs}, ...
    'labels', {sc_orig.labels}, 't1_grid', t1(1:nf), 't2_grid', t2(1:nf), 'n_frames', nf);
end
