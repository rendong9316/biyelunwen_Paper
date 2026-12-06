function export_ch5_s4_combined(seeds)
%EXPORT_CH5_S4_COMBINED 单次 run() 同时导出 S4_dense_adsb 的 5 算法对比与 4 步消融
%   完全复用与 export_ch5_jlr_sprt / export_ch5_ablation 相同的场景、参数、回放口径，
%   一次 BA-IMM 滤波同时写入 chunks/S4_dense_adsb_<seed>.csv 与 ablation_chunks/S4_dense_adsb_<seed>.csv。

    if nargin < 1 || isempty(seeds), seeds = 47:91; end

    here = fileparts(mfilename('fullpath'));
    project = fileparts(fileparts(fileparts(here)));
    root = fullfile(project, '文稿撰写', 'single_target_with-turn');
    addpath(root);
    for d = {'config','simulation','ukf','tracker','fusion','evaluation','utils','visualization','io'}
        p_d = fullfile(root, d{1});
        if exist(p_d, 'dir'), addpath(p_d); end
    end

    out_dir   = fullfile(here, '数据', '第五章');
    chunk_cmp = fullfile(out_dir, 'chunks');
    chunk_abl = fullfile(out_dir, 'ablation_chunks');
    if ~isfolder(chunk_cmp), mkdir(chunk_cmp); end
    if ~isfolder(chunk_abl), mkdir(chunk_abl); end

    p_base = params_coverage_online();
    sc_tpl = load_adsb_scenario('adsb_ns_all', p_base);
    custom_sc = compress_adsb_s4(sc_tpl, 3.0, p_base);
    clear sc_tpl;

    methods  = {'nn', 'sequential', 'dualgate', 'mewf', 'jlr_sprt'};
    variants = {'A0_dualgate', 'A1_4d_greedy', 'A2_4d_global', 'A3_jlr_sprt'};

    for seed = seeds
        f_cmp = fullfile(chunk_cmp, sprintf('S4_dense_adsb_%d.csv', seed));
        f_abl = fullfile(chunk_abl, sprintf('S4_dense_adsb_%d.csv', seed));
        if isfile(f_cmp) && isfile(f_abl)
            fprintf('  [skip both] S4 seed=%d\n', seed);
            continue;
        end
        t0 = tic;
        p = params_coverage_registered();
        p.random_seed = seed;
        p.imm_variant = 'rsm_imm';
        p.dualgate_T1_km = 80;
        p.online_fusion_methods = {'SCC'};
        p.online_assoc_method = 'dualgate';
        p.custom_scenario = custom_sc;

        r = run('S4_dense_adsb', p, struct('verbose', false));
        snap1_all = r.trackSnapshots_R1;
        snap2_all = r.aligned_R2;
        nf = r.n_frames;
        nt = numel(r.truthTrajs);
        p_used = r.params;
        clear r;

        [covis_ids, first_k] = find_covis(snap1_all, snap2_all, nf, nt);
        nc = numel(covis_ids);

        if ~isfile(f_cmp)
            rows = cell(numel(methods), 14);
            for mi = 1:numel(methods)
                pm = p_used;
                pm.online_assoc_method = methods{mi};
                pm.online_fusion_methods = {'SCC'};
                res = replay_one(snap1_all, snap2_all, nf, pm, covis_ids, first_k);
                rows(mi, :) = {'S4_dense_adsb', seed, methods{mi}, nt, nc, ...
                    res.n_pairs, res.n_correct, res.n_wrong, res.n_missed, ...
                    res.precision, res.recall, res.weighted_cost, res.mean_delay, res.valid_dual_frames};
            end
            T = cell2table(rows, 'VariableNames', { ...
                'scenario','seed','method','n_targets','n_covisible', ...
                'n_pairs','n_correct','n_wrong','n_missed', ...
                'precision_pct','recall_pct','weighted_cost', ...
                'mean_delay_frames','valid_dual_frames'});
            writetable(T, f_cmp);
        end

        if ~isfile(f_abl)
            rows = cell(numel(variants), 13);
            for vi = 1:numel(variants)
                vname = variants{vi};
                pm = p_used;
                pm.online_fusion_methods = {'SCC'};
                switch vname
                    case 'A0_dualgate'
                        pm.online_assoc_method = 'dualgate';
                    case 'A1_4d_greedy'
                        pm.online_assoc_method = 'jlr_sprt';
                        pm.jlr_use_global = false; pm.jlr_use_margin = false;
                    case 'A2_4d_global'
                        pm.online_assoc_method = 'jlr_sprt';
                        pm.jlr_use_global = true;  pm.jlr_use_margin = false;
                    case 'A3_jlr_sprt'
                        pm.online_assoc_method = 'jlr_sprt';
                        pm.jlr_use_global = true;  pm.jlr_use_margin = true;
                end
                res = replay_one(snap1_all, snap2_all, nf, pm, covis_ids, first_k);
                rows(vi, :) = {'S4_dense_adsb', seed, vname, nc, ...
                    res.n_pairs, res.n_correct, res.n_wrong, res.n_missed, ...
                    res.precision, res.recall, res.weighted_cost, res.mean_delay, res.valid_dual_frames};
            end
            T = cell2table(rows, 'VariableNames', { ...
                'scenario','seed','variant','n_covisible','n_pairs','n_correct', ...
                'n_wrong','n_missed','precision_pct','recall_pct','weighted_cost', ...
                'mean_delay_frames','valid_dual_frames'});
            writetable(T, f_abl);
        end

        clear snap1_all snap2_all;
        fprintf('  S4 combined seed=%d done (n_covis=%d, %.1fs)\n', seed, nc, toc(t0));
    end
end

function sc_dense = compress_adsb_s4(sc_orig, factor, params)
    dt = params.dt_sec;
    n = sc_orig.n_targets;
    truth_all = cell(n, 1);
    truthTrajs = cell(n, 1);
    t0_all = zeros(n, 1);
    for i = 1:n
        t0_all(i) = sc_orig.truth_all{i}(1, 5);
    end
    t_min = min(t0_all);
    max_t = 0;
    for i = 1:n
        tt = sc_orig.truth_all{i};
        t_start_new = t_min + round((t0_all(i) - t_min) / (factor * dt)) * dt;
        shift = t_start_new - tt(1, 5);
        tt(:, 5) = tt(:, 5) + shift;
        truth_all{i} = tt;
        tr = sc_orig.truthTrajs{i};
        tr.time_sec = tt(:, 5);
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

function [covis_ids, first_k] = find_covis(snap1_all, snap2_all, n_frames, n_targets)
    covis_cnt = zeros(n_targets, 1);
    first_seen = inf(n_targets, 1);
    for k = 1:n_frames
        t1 = extract_truth_ids(snap1_all{k});
        t2 = extract_truth_ids(snap2_all{k});
        both = intersect(t1, t2);
        for b = both(:)'
            if b >= 1 && b <= n_targets
                covis_cnt(b) = covis_cnt(b) + 1;
                if k < first_seen(b), first_seen(b) = k; end
            end
        end
    end
    covis_ids = find(covis_cnt >= 4);
    first_k = first_seen(covis_ids);
end

function tids = extract_truth_ids(snap)
    tids = [];
    if isempty(snap) || ~isfield(snap, 'trackList'), return; end
    for j = 1:numel(snap.trackList)
        u = snap.trackList{j};
        if isfield(u, 'type') && (u.type == 6 || u.type == 7), continue; end
        if isfield(u, 'truth_idx') && isfinite(u.truth_idx)
            tids(end+1) = u.truth_idx; %#ok<AGROW>
        end
    end
    tids = unique(tids);
end

function res = replay_one(snap1_all, snap2_all, n_frames, params, covis_ids, first_covis_k)
    CT = central_track_manager('init', params);
    pair_events = struct('frame', {}, 'ct_id', {}, 'src1_id', {}, 'src2_id', {}, ...
                         'truth1', {}, 'truth2', {}, 'ok', {});
    valid_dual_frames = 0;

    for k = 1:n_frames
        [CT, ~] = central_track_manager('step', CT, snap1_all{k}, snap2_all{k}, k, params);
        for i = 1:numel(CT.CT)
            if CT.CT(i).n_src == 2
                pl = CT.CT(i).pair_log;
                for p = 1:numel(pl)
                    if pl{p}.frame == k
                        pair_events(end+1) = pl{p}; %#ok<AGROW>
                        if pl{p}.ok
                            valid_dual_frames = valid_dual_frames + 1;
                        end
                    end
                end
            end
        end
    end

    seen_key = zeros(0, 2);
    pair_ok = false(0, 1);
    pair_t1 = zeros(0, 1);
    pair_first_k = zeros(0, 1);
    for e = 1:numel(pair_events)
        ev = pair_events(e);
        if isempty(seen_key)
            hit = [];
        else
            hit = find(seen_key(:,1) == ev.src1_id & seen_key(:,2) == ev.src2_id, 1);
        end
        if isempty(hit)
            seen_key(end+1, :) = [ev.src1_id, ev.src2_id]; %#ok<AGROW>
            pair_ok(end+1, 1)  = logical(ev.ok); %#ok<AGROW>
            pair_t1(end+1, 1)  = ev.truth1; %#ok<AGROW>
            pair_first_k(end+1, 1) = ev.frame; %#ok<AGROW>
        end
    end

    n_pairs = size(seen_key, 1);
    n_wrong = sum(~pair_ok);
    ok_targets = unique(pair_t1(pair_ok & isfinite(pair_t1)));
    n_correct_pairs = sum(pair_ok);
    n_correct_targets = sum(ismember(ok_targets, covis_ids));
    n_covis = numel(covis_ids);
    n_missed = max(0, n_covis - n_correct_targets);

    delays = [];
    for ti = 1:numel(covis_ids)
        tid = covis_ids(ti);
        idx_ok = find(pair_ok & pair_t1 == tid);
        if ~isempty(idx_ok)
            k_conf = min(pair_first_k(idx_ok));
            d = k_conf - first_covis_k(ti);
            if d >= 0
                delays(end+1) = d; %#ok<AGROW>
            end
        end
    end

    res = struct();
    res.n_pairs = n_pairs;
    res.n_correct = n_correct_pairs;
    res.n_wrong = n_wrong;
    res.n_missed = n_missed;
    res.precision = 100 * n_correct_pairs / max(1, n_pairs);
    res.recall    = 100 * n_correct_targets / max(1, n_covis);
    res.weighted_cost = 5 * n_wrong + n_missed;
    if isempty(delays)
        res.mean_delay = NaN;
    else
        res.mean_delay = mean(delays);
    end
    res.valid_dual_frames = valid_dual_frames;
end
