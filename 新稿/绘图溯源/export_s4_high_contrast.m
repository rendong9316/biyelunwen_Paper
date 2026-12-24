function export_s4_high_contrast()
%EXPORT_S4_HIGH_CONTRAST 在 S4 高并发真实 ADS-B 走廊跨多随机种子中，
%   专门筛选“两架真实飞机航路明显分叉、传统方法(Sequential/DualGate/MEWF)
%   误关联拉偏显著(均值>=22km, 最大>=45km) 且 JLGA 正确双源段既长(>=14帧)又准”的顶级案例。

here = fileparts(mfilename('fullpath'));
project = fileparts(fileparts(fileparts(here)));
root = fullfile(project, '文稿撰写', 'single_target_with-turn');
addpath(root);
for d = {'config','simulation','utils','ukf','tracker','fusion','evaluation','io','visualization'}
    p_d = fullfile(root, d{1});
    if exist(p_d, 'dir'), addpath(p_d); end
end
addpath(fullfile(here, '实验实现', '第六章'), '-begin');

p_base = params_coverage_online();
sc_tpl = load_adsb_scenario('adsb_ns_all', p_base);
sc_s4 = compress_adsb_local(sc_tpl, 3.0, p_base);
clear sc_tpl;

target_methods = {'sequential', 'dualgate', 'mewf'};
found = struct();
for i = 1:numel(target_methods)
    found.(target_methods{i}) = [];
end

for seed = 43:52
    fprintf('\n--- 扫描 S4 真实 ADS-B seed=%d ---\n', seed);
    p = params_coverage_registered();
    p.random_seed = seed;
    p.dt_sec = 30;
    p.ukf_process_accel_psd_m2_s3 = 6;
    p.imm_variant = 'rsm_imm';
    p.dualgate_T1_km = 80;
    p.online_fusion_method = 'SCC';
    p.online_fusion_methods = {'SCC'};
    p.online_assoc_method = 'jlr_sprt';
    p.custom_scenario = sc_s4;
    p.oracle_truth_terminate_enable = false;

    [~] = evalc("r_jlga = run_ch6_pipeline('S4_dense_adsb', p, struct('verbose', false));");
    snap1 = r_jlga.trackSnapshots_R1;
    snap2 = r_jlga.aligned_R2;
    nf = r_jlga.n_frames;
    t_grid = r_jlga.t1_grid(:);
    truth_all = r_jlga.truth_all;
    p_used = r_jlga.params;
    ct_jlga = r_jlga.ctSnap;

    for mi = 1:numel(target_methods)
        mname = target_methods{mi};
        pm = p_used;
        pm.online_assoc_method = mname;
        pm.online_fusion_methods = {'SCC'};
        pm.online_fusion_method = 'SCC';
        ct_m = replay_ct(snap1, snap2, nf, pm);

        for k = 1:nf
            ct = ct_m{k};
            for j = 1:numel(ct)
                if ct(j).n_src ~= 2 || isempty(ct(j).x), continue; end
                u1 = find_by_id(snap1{k}, ct(j).src1_id);
                u2 = find_by_id(snap2{k}, ct(j).src2_id);
                if isempty(u1) || isempty(u2) || u1.truth_idx == u2.truth_idx, continue; end
                tA = u1.truth_idx; tB = u2.truth_idx;
                [nj, errj] = eval_jlga_target(ct_jlga, snap1, snap2, truth_all, t_grid, nf, tA);
                if nj < 14 || errj > 12.0, continue; end
                [nw, maxe, meane, sep_med] = eval_wrong_ct(ct_m, snap1, snap2, truth_all, t_grid, nf, ct(j).id, tA, tB);
                if nw >= 6 && maxe >= 42 && meane >= 22 && sep_med >= 45
                    score = meane * min(nw, 25) * min(nj, 25);
                    if isempty(found.(mname)) || score > found.(mname).score
                        found.(mname) = struct('method', mname, 'seed', seed, 'tA', tA, 'tB', tB, ...
                            'ct_id', ct(j).id, 'nw', nw, 'maxe', maxe, 'meane', meane, ...
                            'sep_med', sep_med, 'nj', nj, 'errj', errj, 'score', score);
                        out_csv = fullfile(here, '数据', '第五章', sprintf('demo_s4_hc_%s.csv', mname));
                        export_one_case(out_csv, ct_m, ct(j).id, ct_jlga, snap1, snap2, truth_all, t_grid, nf, tA, tB);
                        fprintf('  [HIT %s] seed=%d, tA=#%d 错配 #%d | 间距=%.0fkm, 错配=%d帧(均%.1f/最大%.1fkm) | JLGA=%d帧(均%.1fkm)\n', ...
                            mname, seed, tA, tB, sep_med, nw, meane, maxe, nj, errj);
                    end
                end
            end
        end
    end
    clear r_jlga snap1 snap2 ct_jlga;

    % 只要 sequential/dualgate/mewf 里至少找到 2 个高质量高反差案例就提前结束
    n_hit = double(~isempty(found.sequential)) + double(~isempty(found.dualgate)) + double(~isempty(found.mewf));
    if n_hit >= 2
        fprintf('已找到 %d 个高反差真实 ADS-B 案例，提前结束搜索！\n', n_hit);
        break;
    end
end

out_meta = fullfile(here, '数据', '第五章', 'demo_s4_hc_meta.json');
fid = fopen(out_meta, 'w', 'n', 'UTF-8');
fprintf(fid, '%s', jsonencode(found)); fclose(fid);
fprintf('[DONE] 高反差元数据已保存至 %s\n', out_meta);
end

function ct_out = replay_ct(snap1, snap2, nf, pm)
CT = central_track_manager('init', pm);
ct_out = cell(nf, 1);
for k = 1:nf
    [CT, ~] = central_track_manager('step', CT, snap1{k}, snap2{k}, k, pm);
    ct_out{k} = CT.CT;
end
end

function [nj, errj] = eval_jlga_target(ct_jlga, snap1, snap2, truth_all, t_grid, nf, tA)
tr = truth_all{tA};
tlon = interp1(tr(:,5), tr(:,1), t_grid, 'linear', NaN);
tlat = interp1(tr(:,5), tr(:,2), t_grid, 'linear', NaN);
errs = [];
for k = 1:nf
    ct = ct_jlga{k};
    for j = 1:numel(ct)
        if ct(j).truth_idx == tA && ct(j).n_src == 2 && ~isempty(ct(j).x)
            u1 = find_by_id(snap1{k}, ct(j).src1_id);
            u2 = find_by_id(snap2{k}, ct(j).src2_id);
            if ~isempty(u1) && ~isempty(u2) && u1.truth_idx == tA && u2.truth_idx == tA
                e = hypot((ct(j).x(1)-tlon(k))*111.32*cosd(tlat(k)), (ct(j).x(3)-tlat(k))*110.57);
                if isfinite(e), errs(end+1) = e; end %#ok<AGROW>
            end
        end
    end
end
nj = numel(errs);
if nj == 0, errj = 999; else, errj = mean(errs); end
end

function [nw, maxe, meane, sep_med] = eval_wrong_ct(ct_m, snap1, snap2, truth_all, t_grid, nf, ct_id, tA, tB)
trA = truth_all{tA}; trB = truth_all{tB};
lonA = interp1(trA(:,5), trA(:,1), t_grid, 'linear', NaN);
latA = interp1(trA(:,5), trA(:,2), t_grid, 'linear', NaN);
lonB = interp1(trB(:,5), trB(:,1), t_grid, 'linear', NaN);
latB = interp1(trB(:,5), trB(:,2), t_grid, 'linear', NaN);
errs = []; seps = [];
for k = 1:nf
    ct = ct_m{k};
    for j = 1:numel(ct)
        if ct(j).id == ct_id && ct(j).n_src == 2 && ~isempty(ct(j).x)
            u1 = find_by_id(snap1{k}, ct(j).src1_id);
            u2 = find_by_id(snap2{k}, ct(j).src2_id);
            if ~isempty(u1) && ~isempty(u2) && u1.truth_idx ~= u2.truth_idx
                e = hypot((ct(j).x(1)-lonA(k))*111.32*cosd(latA(k)), (ct(j).x(3)-latA(k))*110.57);
                s = hypot((lonB(k)-lonA(k))*111.32*cosd(latA(k)), (latB(k)-latA(k))*110.57);
                if isfinite(e), errs(end+1) = e; end %#ok<AGROW>
                if isfinite(s), seps(end+1) = s; end %#ok<AGROW>
            end
        end
    end
end
nw = numel(errs);
if nw == 0, maxe = 0; meane = 0; else, maxe = max(errs); meane = mean(errs); end
if isempty(seps), sep_med = 0; else, sep_med = median(seps); end
end

function export_one_case(out_csv, ct_m, ct_id, ct_jlga, snap1, snap2, truth_all, t_grid, nf, tA, tB)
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

    ct = ct_m{k};
    for j = 1:numel(ct)
        if ct(j).id == ct_id && ~isempty(ct(j).x)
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
