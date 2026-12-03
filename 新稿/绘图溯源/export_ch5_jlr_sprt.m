function export_ch5_jlr_sprt(sc_name, seeds)
%EXPORT_CH5_JLR_SPRT 第5章多场景在线航迹配对基准测试（分块防内存碎片版）
%
%   用法：
%     export_ch5_jlr_sprt('S1_corridor',   42:43)
%     export_ch5_jlr_sprt('S2_parallel',   42:51)
%     export_ch5_jlr_sprt('S3_crossing',   42:51)
%     export_ch5_jlr_sprt('S4_dense_adsb', 42:43)
%     export_ch5_jlr_sprt('merge')

    if nargin < 1 || isempty(sc_name), sc_name = 'S2_parallel'; end
    if nargin < 2 || isempty(seeds),   seeds   = 42:46; end

    here = fileparts(mfilename('fullpath'));
    project = fileparts(fileparts(fileparts(here)));
    root = fullfile(project, '文稿撰写', 'single_target_with-turn');
    addpath(root);
    for d = {'config','simulation','ukf','tracker','fusion','evaluation','utils','visualization','io'}
        p_d = fullfile(root, d{1});
        if exist(p_d, 'dir'), addpath(p_d); end
    end

    out_dir = fullfile(here, '数据', '第五章');
    chunk_dir = fullfile(out_dir, 'chunks');
    if ~isfolder(chunk_dir), mkdir(chunk_dir); end

    methods = {'nn', 'sequential', 'dualgate', 'mewf', 'jlr_sprt'};

    if strcmpi(sc_name, 'merge')
        merge_chunks(chunk_dir, out_dir, methods);
        return;
    end

    p_base = params_coverage_online();
    switch sc_name
        case 'S1_corridor'
            is_reg = true;  custom_sc = [];
        case 'S2_parallel'
            is_reg = false; custom_sc = build_parallel_scenario(p_base);
        case 'S3_crossing'
            is_reg = false; custom_sc = build_crossing_scenario(p_base);
        case 'S4_dense_adsb'
            is_reg = true;
            sc_tpl = load_adsb_scenario('adsb_ns_all', p_base);
            custom_sc = compress_adsb_scenario(sc_tpl, 3.0, p_base);
            clear sc_tpl;
        otherwise
            error('未知场景：%s', sc_name);
    end

    fprintf('\n==================== %s (%d seeds) ====================\n', sc_name, numel(seeds));
    if ~isempty(custom_sc)
        [c_mean, c_peak] = scenario_concurrency(custom_sc);
        fprintf('  targets=%d, frames=%d, active concurrency mean=%.1f peak=%d\n', ...
            custom_sc.n_targets, custom_sc.n_frames, c_mean, c_peak);
    end

    for seed = seeds
        cfile = fullfile(chunk_dir, sprintf('%s_%d.csv', sc_name, seed));
        if isfile(cfile)
            fprintf('  [skip] %s\n', cfile);
            continue;
        end
        t0 = tic;
        if is_reg
            p = params_coverage_registered();
        else
            p = params_coverage_online();
        end
        p.random_seed = seed;
        p.imm_variant = 'rsm_imm';
        p.dualgate_T1_km = 80;
        p.online_fusion_methods = {'SCC'};
        p.online_assoc_method = 'dualgate';
        if ~isempty(custom_sc)
            p.custom_scenario = custom_sc;
            scene_arg = sc_name;
        else
            scene_arg = 'adsb_ns_all';
        end

        % 直接调用 run（verbose=false，避免 evalc 缓存大字符串导致堆碎片）
        r = run(scene_arg, p, struct('verbose', false));
        snap1_all = r.trackSnapshots_R1;
        snap2_all = r.aligned_R2;
        n_frames  = r.n_frames;
        n_targets = numel(r.truthTrajs);
        p_used    = r.params;
        clear r;

        [covis_ids, first_covis_k] = find_covisible_targets(snap1_all, snap2_all, n_frames, n_targets);
        n_covis = numel(covis_ids);

        rows = cell(numel(methods), 14);
        for mi = 1:numel(methods)
            mname = methods{mi};
            pm = p_used;
            pm.online_assoc_method = mname;
            pm.online_fusion_methods = {'SCC'};
            res = replay_assoc(snap1_all, snap2_all, n_frames, pm, covis_ids, first_covis_k);

            rows(mi, :) = {sc_name, seed, mname, n_targets, n_covis, ...
                res.n_pairs, res.n_correct, res.n_wrong, res.n_missed, ...
                res.precision, res.recall, res.weighted_cost, ...
                res.mean_delay, res.valid_dual_frames};
        end
        T = cell2table(rows, 'VariableNames', { ...
            'scenario','seed','method','n_targets','n_covisible', ...
            'n_pairs','n_correct','n_wrong','n_missed', ...
            'precision_pct','recall_pct','weighted_cost', ...
            'mean_delay_frames','valid_dual_frames'});
        writetable(T, cfile);
        clear snap1_all snap2_all;
        fprintf('  %s seed=%d done (n_covis=%d, %.1fs)\n', sc_name, seed, n_covis, toc(t0));
    end

    % 打印本场景当前所有已有分块汇总
    files = dir(fullfile(chunk_dir, sprintf('%s_*.csv', sc_name)));
    if ~isempty(files)
        Tall = table();
        for fi = 1:numel(files)
            Tall = [Tall; readtable(fullfile(chunk_dir, files(fi).name))]; %#ok<AGROW>
        end
        print_summary(Tall, {sc_name}, methods);
    end
end

function merge_chunks(chunk_dir, out_dir, methods)
    files = dir(fullfile(chunk_dir, '*.csv'));
    Tall = table();
    for fi = 1:numel(files)
        Tall = [Tall; readtable(fullfile(chunk_dir, files(fi).name))]; %#ok<AGROW>
    end
    csv_out = fullfile(out_dir, 'ch5_multiscene_mc.csv');
    writetable(Tall, csv_out);
    fprintf('Merged %d chunk files -> %s (%d rows)\n\n', numel(files), csv_out, height(Tall));
    sc_names = {'S1_corridor', 'S2_parallel', 'S3_crossing', 'S4_dense_adsb'};
    print_summary(Tall, sc_names, methods);
end

function print_summary(T, sc_names, methods)
    for si = 1:numel(sc_names)
        sname = sc_names{si};
        if ~any(strcmp(T.scenario, sname)), continue; end
        fprintf('\n--- SUMMARY: %s ---\n', sname);
        fprintf('%-12s | %5s | %5s | %5s | %5s | %7s | %7s | %6s | %5s | %7s\n', ...
            'Method', 'Covis', 'Pairs', 'Corr', 'Wrong', 'Prec%', 'Rec%', 'Cost', 'Delay', 'DualFr');
        for mi = 1:numel(methods)
            mname = methods{mi};
            sub = T(strcmp(T.scenario, sname) & strcmp(T.method, mname), :);
            if isempty(sub), continue; end
            fprintf('%-12s | %5.1f | %5.1f | %5.1f | %5.2f | %6.2f%% | %6.2f%% | %6.2f | %5.2f | %7.1f\n', ...
                mname, mean(sub.n_covisible), mean(sub.n_pairs), mean(sub.n_correct), mean(sub.n_wrong), ...
                mean(sub.precision_pct), mean(sub.recall_pct), mean(sub.weighted_cost), ...
                mean(sub.mean_delay_frames, 'omitnan'), mean(sub.valid_dual_frames));
        end
    end
end

function res = replay_assoc(snap1_all, snap2_all, n_frames, params, covis_ids, first_covis_k)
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

function [covis_ids, first_k] = find_covisible_targets(snap1_all, snap2_all, n_frames, n_targets)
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

function sc = build_parallel_scenario(params)
    % S2_parallel：6 架近距平行编队南北向穿越覆盖互补走廊，相邻经度间距 0.18° (~17.2 km 径向间距)
    % 天波误差呈 4:1 切向/径向强各向异性（切向 24–37 km、径向 5–11 km），
    % 欧氏距离排序极易发生跨航路错配，而 4D 各向异性联合似然 + 全局指派可准确区分。
    lons = [106.95, 107.13, 107.31, 107.49, 107.67, 107.85];
    n = numel(lons);
    wps = cell(n, 1);
    speeds = [230, 232, 228, 235, 226, 233];
    for i = 1:n
        if mod(i, 2) == 1
            wps{i} = [lons(i), 27.6, 0; lons(i), 34.4, 0];
        else
            wps{i} = [lons(i), 27.7, 0; lons(i), 34.5, 0];
        end
    end
    sc = make_synthetic_scenario('S2_parallel', wps, speeds, zeros(n,1), params);
end

function sc = build_crossing_scenario(params)
    % S3_crossing：8 架多航向目标在 107.4E, 31.0N 共视带中心附近密集交汇穿越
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
    sc = make_synthetic_scenario('S3_crossing', wps, speeds, t_offsets, params);
end

function sc = make_synthetic_scenario(name, wps, speeds, t_offsets, params)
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
        labels{i} = sprintf('%s_%02d', name, i);
        truthTrajs{i} = struct('label', labels{i}, 'speed_ms', speeds(i), ...
            'time_sec', tt(:,5), 'lat', tt(:,2), 'lon', tt(:,1), ...
            'lon_rate', tt(:,3), 'lat_rate', tt(:,4));
    end
    t1 = params.time_offset_radar1_sec : params.dt_sec : max_t;
    t2 = params.time_offset_radar2_sec : params.dt_sec : max_t;
    nf = min(numel(t1), numel(t2));
    sc = struct('name', name, 'n_targets', n, 'truth_all', {truth_all}, ...
        'truthTrajs', {truthTrajs}, 'labels', {labels}, ...
        't1_grid', t1(1:nf), 't2_grid', t2(1:nf), 'n_frames', nf);
end

function sc_dense = compress_adsb_scenario(sc_orig, factor, params)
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

function [c_mean, c_peak] = scenario_concurrency(sc)
    nf = sc.n_frames;
    t1 = sc.t1_grid;
    cnt = zeros(nf, 1);
    for i = 1:sc.n_targets
        tt = sc.truth_all{i};
        cnt = cnt + (t1(:) >= tt(1,5) & t1(:) <= tt(end,5));
    end
    c_mean = mean(cnt(cnt > 0));
    c_peak = max(cnt);
end
