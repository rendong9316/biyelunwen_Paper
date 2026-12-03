function export_ch5_ablation(sc_name, seeds)
%EXPORT_CH5_ABLATION 第5章 JLR-SPRT 关键模块逐步消融基准（分块版）
%
%   消融配置：
%     A0_dualgate : 传统三判据双门限（欧氏距离排序 + 贪心1v1 + 6/8确认）
%     A1_4d_greedy: 4D正则化联合似然 + 折扣SPRT（贪心1v1，无全局指派与竞争裕度）
%     A2_4d_global: + 全局最优二分图指派（无竞争裕度，统一单阈值 B_iso）
%     A3_jlr_sprt : + 全局次优排除裕度与双门限确认（完整 JLR-SPRT）

    if nargin < 1 || isempty(sc_name), sc_name = 'S3_crossing'; end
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
    chunk_dir = fullfile(out_dir, 'ablation_chunks');
    if ~isfolder(chunk_dir), mkdir(chunk_dir); end

    variants = {'A0_dualgate', 'A1_4d_greedy', 'A2_4d_global', 'A3_jlr_sprt'};

    if strcmpi(sc_name, 'merge')
        files = dir(fullfile(chunk_dir, '*.csv'));
        Tall = table();
        for fi = 1:numel(files)
            Tall = [Tall; readtable(fullfile(chunk_dir, files(fi).name))]; %#ok<AGROW>
        end
        csv_out = fullfile(out_dir, 'ch5_ablation_mc.csv');
        writetable(Tall, csv_out);
        fprintf('Merged %d ablation chunks -> %s (%d rows)\n', numel(files), csv_out, height(Tall));
        for sc = {'S2_parallel', 'S3_crossing', 'S4_dense_adsb'}
            sub_sc = Tall(strcmp(Tall.scenario, sc{1}), :);
            if isempty(sub_sc), continue; end
            fprintf('\n--- ABLATION: %s ---\n', sc{1});
            for vi = 1:numel(variants)
                sub = sub_sc(strcmp(sub_sc.variant, variants{vi}), :);
                if isempty(sub), continue; end
                fprintf('  %-14s | Wrong=%4.2f | Prec=%6.2f%% | Rec=%6.2f%% | Cost=%6.2f | Delay=%5.2f\n', ...
                    variants{vi}, mean(sub.n_wrong), mean(sub.precision_pct), ...
                    mean(sub.recall_pct), mean(sub.weighted_cost), mean(sub.mean_delay_frames, 'omitnan'));
            end
        end
        return;
    end

    p_base = params_coverage_online();
    switch sc_name
        case 'S2_parallel'
            is_reg = false; custom_sc = build_parallel_sc(p_base);
        case 'S3_crossing'
            is_reg = false; custom_sc = build_crossing_sc(p_base);
        case 'S4_dense_adsb'
            is_reg = true;
            sc_tpl = load_adsb_scenario('adsb_ns_all', p_base);
            custom_sc = compress_adsb_sc(sc_tpl, 3.0, p_base);
            clear sc_tpl;
        otherwise
            error('未知消融场景：%s', sc_name);
    end

    for seed = seeds
        cfile = fullfile(chunk_dir, sprintf('%s_%d.csv', sc_name, seed));
        if isfile(cfile)
            fprintf('  [skip] %s\n', cfile);
            continue;
        end
        if is_reg, p = params_coverage_registered(); else, p = params_coverage_online(); end
        p.random_seed = seed;
        p.imm_variant = 'rsm_imm';
        p.dualgate_T1_km = 80;
        p.online_fusion_methods = {'SCC'};
        p.online_assoc_method = 'dualgate';
        p.custom_scenario = custom_sc;

        r = run(sc_name, p, struct('verbose', false));
        snap1_all = r.trackSnapshots_R1;
        snap2_all = r.aligned_R2;
        nf = r.n_frames;
        nt = numel(r.truthTrajs);
        p_used = r.params;
        clear r;

        [covis_ids, first_k] = find_covis_ids(snap1_all, snap2_all, nf, nt);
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
                    pm.jlr_use_global = false;
                    pm.jlr_use_margin = false;
                case 'A2_4d_global'
                    pm.online_assoc_method = 'jlr_sprt';
                    pm.jlr_use_global = true;
                    pm.jlr_use_margin = false;
                case 'A3_jlr_sprt'
                    pm.online_assoc_method = 'jlr_sprt';
                    pm.jlr_use_global = true;
                    pm.jlr_use_margin = true;
            end
            res = replay_one(snap1_all, snap2_all, nf, pm, covis_ids, first_k);
            rows(vi, :) = {sc_name, seed, vname, numel(covis_ids), ...
                res.n_pairs, res.n_correct, res.n_wrong, res.n_missed, ...
                res.precision, res.recall, res.weighted_cost, res.mean_delay, res.valid_dual_frames};
        end
        T = cell2table(rows, 'VariableNames', { ...
            'scenario','seed','variant','n_covisible','n_pairs','n_correct', ...
            'n_wrong','n_missed','precision_pct','recall_pct','weighted_cost', ...
            'mean_delay_frames','valid_dual_frames'});
        writetable(T, cfile);
        clear snap1_all snap2_all;
        fprintf('  ablation %s seed=%d done\n', sc_name, seed);
    end
end

function res = replay_one(snap1_all, snap2_all, nf, params, covis_ids, first_k)
    CT = central_track_manager('init', params);
    pe = struct('frame',{},'ct_id',{},'src1_id',{},'src2_id',{},'truth1',{},'truth2',{},'ok',{});
    valid_dual_frames = 0;
    for k = 1:nf
        [CT, ~] = central_track_manager('step', CT, snap1_all{k}, snap2_all{k}, k, params);
        for i = 1:numel(CT.CT)
            if CT.CT(i).n_src == 2
                pl = CT.CT(i).pair_log;
                for q = 1:numel(pl)
                    if pl{q}.frame == k
                        pe(end+1) = pl{q}; %#ok<AGROW>
                        if pl{q}.ok, valid_dual_frames = valid_dual_frames + 1; end
                    end
                end
            end
        end
    end
    sk = zeros(0,2); ok = false(0,1); t1 = zeros(0,1); fk = zeros(0,1);
    for e = 1:numel(pe)
        ev = pe(e);
        h = []; if ~isempty(sk), h = find(sk(:,1)==ev.src1_id & sk(:,2)==ev.src2_id, 1); end
        if isempty(h)
            sk(end+1,:) = [ev.src1_id ev.src2_id]; ok(end+1,1) = logical(ev.ok); %#ok<AGROW>
            t1(end+1,1) = ev.truth1; fk(end+1,1) = ev.frame; %#ok<AGROW>
        end
    end
    ok_t = unique(t1(ok & isfinite(t1)));
    n_corr_t = sum(ismember(ok_t, covis_ids));
    n_miss = max(0, numel(covis_ids) - n_corr_t);
    delays = [];
    for ti = 1:numel(covis_ids)
        idx = find(ok & t1 == covis_ids(ti));
        if ~isempty(idx)
            d = min(fk(idx)) - first_k(ti);
            if d >= 0, delays(end+1) = d; end %#ok<AGROW>
        end
    end
    res = struct('n_pairs',size(sk,1),'n_correct',sum(ok),'n_wrong',sum(~ok), ...
        'n_missed',n_miss,'precision',100*sum(ok)/max(1,size(sk,1)), ...
        'recall',100*n_corr_t/max(1,numel(covis_ids)),'weighted_cost',5*sum(~ok)+n_miss, ...
        'mean_delay',mean(delays,'omitnan'),'valid_dual_frames',valid_dual_frames);
end

function [covis_ids, first_k] = find_covis_ids(snap1, snap2, nf, nt)
    cnt = zeros(nt,1); fs = inf(nt,1);
    for k = 1:nf
        a = get_tids(snap1{k}); b = get_tids(snap2{k});
        both = intersect(a,b);
        for v = both(:)'
            if v>=1 && v<=nt, cnt(v)=cnt(v)+1; if k<fs(v), fs(v)=k; end; end
        end
    end
    covis_ids = find(cnt >= 4); first_k = fs(covis_ids);
end

function a = get_tids(snap)
    a = [];
    if isempty(snap) || ~isfield(snap,'trackList'), return; end
    for j=1:numel(snap.trackList)
        u=snap.trackList{j};
        if isfield(u,'type') && (u.type==6||u.type==7), continue; end
        if isfield(u,'truth_idx') && isfinite(u.truth_idx), a(end+1)=u.truth_idx; end %#ok<AGROW>
    end
    a = unique(a);
end

function sc = build_parallel_sc(params)
    lons = [106.95, 107.13, 107.31, 107.49, 107.67, 107.85];
    n = numel(lons); wps = cell(n,1); speeds = [230,232,228,235,226,233];
    for i = 1:n
        if mod(i,2)==1, wps{i}=[lons(i),27.6,0;lons(i),34.4,0];
        else,           wps{i}=[lons(i),27.7,0;lons(i),34.5,0]; end
    end
    sc = make_sc('S2_parallel', wps, speeds, zeros(n,1), params);
end

function sc = build_crossing_sc(params)
    wps = {[107.20,27.5,0;107.60,34.5,0]; [107.60,34.5,0;107.20,27.5,0]; ...
           [106.00,28.2,0;108.80,33.8,0]; [108.80,28.2,0;106.00,33.8,0]; ...
           [106.20,33.6,0;108.60,28.4,0]; [108.60,33.6,0;106.20,28.4,0]; ...
           [107.00,27.6,0;107.00,34.4,0]; [107.85,34.4,0;107.85,27.6,0]};
    sc = make_sc('S3_crossing', wps, [230,235,240,225,238,228,222,245], [0,0,60,90,30,120,150,60], params);
end

function sc = make_sc(name, wps, speeds, t_offsets, params)
    n = numel(wps); truth_all=cell(n,1); truthTrajs=cell(n,1); labels=cell(n,1); max_t=0;
    for i=1:n
        tr = aircraft_trajectory_create(wps{i}, speeds(i), params.dt_sec);
        tt = aircraft_trajectory_interpolate('generate', tr);
        tt(:,5) = tt(:,5) + t_offsets(i);
        truth_all{i} = tt; max_t = max(max_t, tt(end,5));
        labels{i} = sprintf('%s_%02d', name, i);
        truthTrajs{i} = struct('label',labels{i},'speed_ms',speeds(i),'time_sec',tt(:,5), ...
            'lat',tt(:,2),'lon',tt(:,1),'lon_rate',tt(:,3),'lat_rate',tt(:,4));
    end
    t1 = params.time_offset_radar1_sec:params.dt_sec:max_t;
    t2 = params.time_offset_radar2_sec:params.dt_sec:max_t;
    nf = min(numel(t1), numel(t2));
    sc = struct('name',name,'n_targets',n,'truth_all',{truth_all},'truthTrajs',{truthTrajs}, ...
        'labels',{labels},'t1_grid',t1(1:nf),'t2_grid',t2(1:nf),'n_frames',nf);
end

function sc_dense = compress_adsb_sc(sc_orig, factor, params)
    dt = params.dt_sec; n = sc_orig.n_targets;
    truth_all=cell(n,1); truthTrajs=cell(n,1); t0_all=zeros(n,1);
    for i=1:n, t0_all(i)=sc_orig.truth_all{i}(1,5); end
    t_min=min(t0_all); max_t=0;
    for i=1:n
        tt=sc_orig.truth_all{i};
        t_new = t_min + round((t0_all(i)-t_min)/(factor*dt))*dt;
        tt(:,5) = tt(:,5) + (t_new - tt(1,5));
        truth_all{i}=tt; tr=sc_orig.truthTrajs{i}; tr.time_sec=tt(:,5); truthTrajs{i}=tr;
        max_t=max(max_t, tt(end,5));
    end
    t1 = params.time_offset_radar1_sec:dt:max_t;
    t2 = params.time_offset_radar2_sec:dt:max_t;
    nf = min(numel(t1), numel(t2));
    sc_dense = struct('name','S4_dense_adsb','n_targets',n,'truth_all',{truth_all}, ...
        'truthTrajs',{truthTrajs},'labels',{sc_orig.labels},'t1_grid',t1(1:nf),'t2_grid',t2(1:nf),'n_frames',nf);
end
