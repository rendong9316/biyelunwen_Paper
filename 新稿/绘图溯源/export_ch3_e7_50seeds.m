function export_ch3_e7_50seeds(seeds)
%EXPORT_CH3_E7_50SEEDS 第3章 E7 初始虚高失配对照（50种子分块断点续跑版）
%
%   严格沿用 exp_e7_h_mismatch.m 的全部参数与评估口径：
%     mismatches = [0, 10, 20, 40] km, arms = {'none', 'mle3'}
%     默认种子集合：42:91（保留原 42:44 并追加 45:91）
%   用法：
%     export_ch3_e7_50seeds(42:44)
%     export_ch3_e7_50seeds('merge')

    if nargin < 1 || isempty(seeds), seeds = 42:91; end

    here = fileparts(mfilename('fullpath'));
    project = fileparts(fileparts(fileparts(here)));
    root = fullfile(project, '文稿撰写', 'single_target_with-turn');
    addpath(root);
    for d = {'config','simulation','ukf','tracker','fusion','evaluation','utils', ...
             'visualization','validation','experiments','io'}
        p_d = fullfile(root, d{1});
        if exist(p_d, 'dir'), addpath(p_d); end
    end

    chunk_dir = fullfile(here, '数据', '第三章', 'e7_chunks');
    if ~isfolder(chunk_dir), mkdir(chunk_dir); end
    out_csv_main = fullfile(project, '文稿撰写', '_analysis', 'e7_h_mismatch.csv');
    out_csv_ch3  = fullfile(here, '数据', '第三章', 'e7_h_mismatch_50seeds.csv');

    if ischar(seeds) || isstring(seeds)
        if strcmpi(char(seeds), 'merge')
            files = dir(fullfile(chunk_dir, 'e7_seed_*.csv'));
            Tall = table();
            for i = 1:numel(files)
                Tall = [Tall; readtable(fullfile(chunk_dir, files(i).name))]; %#ok<AGROW>
            end
            Tall = sortrows(Tall, {'arm', 'h_mismatch_km', 'seed'});
            writetable(Tall, out_csv_ch3);
            writetable(Tall, out_csv_main);
            fprintf('Merged %d E7 seed files -> %s (%d rows)\n', numel(files), out_csv_ch3, height(Tall));
            return;
        end
    end

    cd(root);
    mismatches = [0, 10, 20, 40];
    arms = {'none', 'mle3'};

    for s = seeds
        cfile = fullfile(chunk_dir, sprintf('e7_seed_%d.csv', s));
        if isfile(cfile)
            fprintf('[skip] %s\n', cfile);
            continue;
        end
        rows = cell(numel(arms) * numel(mismatches), 13);
        idx = 0;
        for a = 1:numel(arms)
            for k = 1:numel(mismatches)
                idx = idx + 1;
                p = params_coverage_online();
                p.random_seed = s;
                h_assumed = p.ionosphere_true_h_km - mismatches(k);
                p.ionosphere_assumed_h_km = h_assumed;
                p.radar1_assumed_h_km     = h_assumed;
                p.radar2_assumed_h_km     = h_assumed;

                if strcmp(arms{a}, 'mle3')
                    p.registration_mode    = 'mle3';
                    p.registration_apply_h = true;
                    p.adsb_csv_path        = 'data/adsb/calib_utc12_18.csv';
                    p.adsb_region_lon      = [105.0, 125.0];
                    p.adsb_region_lat      = [20.0, 40.0];
                else
                    p.registration_mode    = 'none';
                end

                t0 = tic;
                r = run('adsb_ns_all', p, struct('verbose', false));
                m = evaluate_online_metrics(r.ctSnap, r.trackSnapshots_R1, ...
                    r.aligned_R2, r.truth_all, {}, r.t1_grid, p);
                sec = toc(t0);
                rows(idx, :) = {arms{a}, mismatches(k), s, r.scenario.n_targets, ...
                    m.rmse_r1_dual, m.rmse_r2_dual, m.rmse_fused_dual, m.gain_dual_pct, ...
                    m.rho_dual_median, m.n_pair_correct, m.n_pair, m.length_ratio_mean, sec};
                clear r m;
                fprintf('E7 %-4s d=%2d seed=%d | F=%6.2f | gain=%6.2f%% | %.1fs\n', ...
                    arms{a}, mismatches(k), s, rows{idx,7}, rows{idx,8}, sec);
            end
        end
        T = cell2table(rows, 'VariableNames', { ...
            'arm','h_mismatch_km','seed','n_tgt','rmse_r1','rmse_r2','rmse_fused', ...
            'gain_pct','rho_med','n_pair_correct','n_pair','len_ratio','sec'});
        writetable(T, cfile);
    end
end
