function export_ch4_rsm_imm(seed_start, seed_end, demo_seed)
%EXPORT_CH4_RSM_IMM 第 4 章 RSM-IMM 完整 SOTA 对比、消融及双站协同实验
%   支持分块并行运行：export_ch4_rsm_imm(1, 17) / (18, 34) / (35, 50)
%   单参数调用 export_ch4_rsm_imm(50) 等价于 export_ch4_rsm_imm(1, 50)。

    if nargin < 1, seed_start = 1; seed_end = 50; end
    if nargin == 1, seed_end = seed_start; seed_start = 1; end
    if nargin < 3 || isempty(demo_seed), demo_seed = 1; end
    demo_suffix = '';
    if demo_seed ~= 1, demo_suffix = sprintf('_s%02d', demo_seed); end
    seeds = seed_start:seed_end;
    nseed = numel(seeds);
    t_start = tic;
    here = fileparts(mfilename('fullpath'));
    project = fileparts(fileparts(fileparts(here)));
    root = fullfile(project, '文稿撰写', 'single_target_with-turn');
    for d = {'config','simulation','utils','ukf','tracker'}
        addpath(fullfile(root, d{1}));
    end

    sc_dir = fullfile(here, '数据', '第四章', 'rsm_scenarios');
    out_dir = fullfile(here, '数据', '第四章', 'rsm_results');
    if ~isfolder(out_dir), mkdir(out_dir); end

    p_base = params_coverage_online();
    p_base.ionosphere_true_h_km = 300.0;
    p_base.ionosphere_assumed_h_km = 300.0;
    p_base.radar1_assumed_h_km = 300.0;
    p_base.radar2_assumed_h_km = 300.0;
    p_base.oracle_truth_terminate_enable = false;

    scenes = {'S1_straight','S2_cruise_S','S3_strong_turn', ...
              'A1_T06677','A2_T14342','A3_T07010','A4_T18364'};
    truths = cell(1, numel(scenes));
    for si = 1:numel(scenes)
        truths{si} = readtable(fullfile(sc_dir, [scenes{si} '.csv']));
    end

    % 12 个严格配对对比配置（9 个文献 SOTA/基线 + 3 个中间消融配置）
    method_names = { ...
        'CV_UKF', 'Orig_IMM', 'Std_IMM', 'IMM_CKF', ...
        'Bayes_ATPM', 'Sit_ATPM', 'VB_IMM', 'SAFE_IMM', ...
        'A1_SM', 'A2_SM_EMA', 'A3_SM_EMA_t', 'RSM_IMM'};
    n_m = numel(method_names);

    % 29.2 万干净民航巡航步长标定的 5/6 状态 CTMC 生成元与 30 s 转移矩阵
    G5 = [ ...
        -1.70e-3,  6.80e-4,  1.70e-4,  1.70e-4,  6.80e-4; ...
         2.05e-2, -2.70e-2,  4.00e-3,  3.00e-4,  2.20e-3; ...
         1.15e-2,  4.40e-2, -6.10e-2,  4.00e-3,  1.50e-3; ...
         1.15e-2,  1.50e-3,  4.00e-3, -6.10e-2,  4.40e-2; ...
         2.05e-2,  2.20e-3,  3.00e-4,  4.00e-3, -2.70e-2];
    Pi5 = expm(G5 * 30.0); Pi5 = Pi5 ./ sum(Pi5, 2);

    G6 = [ ...
        -2.80e-3,  1.40e-3,  5.50e-4,  1.50e-4,  1.50e-4,  5.50e-4; ...
         1.40e-2, -2.10e-2,  2.40e-3,  1.10e-3,  1.10e-3,  2.40e-3; ...
         1.30e-2,  6.50e-3, -2.65e-2,  4.50e-3,  3.00e-4,  2.20e-3; ...
         7.50e-3,  7.50e-3,  3.80e-2, -5.75e-2,  3.50e-3,  1.00e-3; ...
         7.50e-3,  7.50e-3,  1.00e-3,  3.50e-3, -5.75e-2,  3.80e-2; ...
         1.30e-2,  6.50e-3,  2.20e-3,  3.00e-4,  4.50e-3, -2.65e-2];
    Pi6 = expm(G6 * 30.0); Pi6 = Pi6 ./ sum(Pi6, 2);

    % 预计算各站点各场景的无噪真值量测
    Z_true_all = cell(2, numel(scenes));
    for st = 1:2
        pr = radar_params(p_base, st);
        [rlon, rlat, tlon, tlat] = station_coords(p_base, st);
        q_meas = ukf_jichu('create', pr, rlon, rlat, tlon, tlat, 30.0);
        for si = 1:numel(scenes)
            tr = truths{si};
            n = height(tr);
            Zt = zeros(n, 3);
            for k = 1:n
                xk = [tr.lon(k); tr.lon_rate(k); tr.lat(k); tr.lat_rate(k)];
                Zt(k, :) = ukf_jichu('measurement', q_meas, xk)';
            end
            Z_true_all{st, si} = Zt;
        end
    end

    % 结果预分配
    max_single = 2 * numel(scenes) * nseed * n_m;
    s_station = zeros(max_single, 1);
    s_scene   = cell(max_single, 1);
    s_seed    = zeros(max_single, 1);
    s_method  = cell(max_single, 1);
    s_rmse_all  = nan(max_single, 1);
    s_rmse_hit  = nan(max_single, 1);
    s_rmse_miss = nan(max_single, 1);
    s_rmse_turn = nan(max_single, 1);
    s_p90       = nan(max_single, 1);
    s_nis       = nan(max_single, 1);
    s_nees_cov  = nan(max_single, 1);
    s_pos_cov95 = nan(max_single, 1);
    s_out_frac  = nan(max_single, 1);
    s_row = 0;

    % 双站 SCC 协同结果预分配（按种子聚合 6 条机动/ADS-B 轨迹）
    sota_idx = [1 2 3 4 5 6 7 8 12];
    max_dual = nseed * numel(sota_idx);
    d_seed   = zeros(max_dual, 1);
    d_method = cell(max_dual, 1);
    d_r1     = nan(max_dual, 1);
    d_r2     = nan(max_dual, 1);
    d_scc    = nan(max_dual, 1);
    d_gain   = nan(max_dual, 1);
    d_rho    = nan(max_dual, 1);
    d_row    = 0;

    fprintf('=== Ch4 RSM-IMM MATLAB 基准实验启动: seeds %d..%d (%d 种子) x %d 场景 x 2 站 x %d 方法 ===\n', ...
        seed_start, seed_end, nseed, numel(scenes), n_m);

    for s_idx = 1:nseed
        seed = seeds(s_idx);
        % 收集该种子在 6 条机动/ADS-B 轨迹（si = 2..7）上的双站状态用于 SCC 融合
        e1_sq = cell(1, numel(sota_idx));
        e2_sq = cell(1, numel(sota_idx));
        ef_sq = cell(1, numel(sota_idx));
        e1_e = cell(1, numel(sota_idx)); e1_n = cell(1, numel(sota_idx));
        e2_e = cell(1, numel(sota_idx)); e2_n = cell(1, numel(sota_idx));

        for si = 1:numel(scenes)
            tr = truths{si};
            n = height(tr);
            tmask = logical(tr.turn);
            id_cat = {[tr.lon, tr.lat, tr.lon_rate, tr.lat_rate, tr.elapsed_sec]};

            res_st = cell(2, n_m);
            hits_st = cell(2, 1);

            for st = 1:2
                pr_base = radar_params(p_base, st);
                [rlon, rlat, tlon, tlat] = station_coords(p_base, st);
                Zt = Z_true_all{st, si};

                rng(52000 + seed * 31 + si * 7 + (st - 1) * 10000, 'twister');
                noise = randn(n, 3);
                hit = rand(n, 1) < p_base.detection_probability;
                hits_st{st} = hit;

                Z = Zt + noise .* [pr_base.ukf_range_std_m, pr_base.ukf_azimuth_std_deg, pr_base.ukf_rv_std_ms];
                Z(:, 2) = mod(Z(:, 2), 360.0);

                det = cell(n, 1);
                raw_ll = nan(n, 2);
                for k = find(hit)'
                    [~, la, lo] = bistatic_inverse_solver(Z(k,1), Z(k,2), tlon, tlat, rlon, rlat, pr_base.iono_h_m);
                    raw_ll(k, :) = [lo, la];
                    det{k} = struct('prange', Z(k,1), 'paz', Z(k,2), 'pvr', Z(k,3), ...
                        'range_meas', Z(k,1), 'azimuth_meas', Z(k,2), 'radial_vel_meas', Z(k,3), ...
                        'drange', Z(k,1), 'daz', Z(k,2), 'lat', la, 'lon', lo, ...
                        'frameID', k, 'time_sec', tr.elapsed_sec(k), ...
                        'aircraft_id', int32(1), 'is_clutter', false);
                end

                for mi = 1:n_m
                    [tpl, pr_m] = build_method_template(method_names{mi}, pr_base, rlon, rlat, tlon, tlat, Pi5, Pi6, G6);
                    [~, ~, snap] = run_oracle_tracker_sequence(det, tpl, pr_m, id_cat, tr.elapsed_sec, false);
                    res_st{st, mi} = extract_metrics(snap, tr, hit);
                end

                % 同站全方法共同输出帧对齐（严格配对）
                common = true(n, 1);
                for mi = 1:n_m
                    common = common & isfinite(res_st{st, mi}.pos_err_km);
                end
                cm_hit  = common & hit;
                cm_miss = common & (~hit);
                cm_turn = common & tmask;

                for mi = 1:n_m
                    r = res_st{st, mi};
                    pe = r.pos_err_km;
                    s_row = s_row + 1;
                    s_station(s_row)   = st;
                    s_scene{s_row}     = scenes{si};
                    s_seed(s_row)      = seed;
                    s_method{s_row}    = method_names{mi};
                    s_rmse_all(s_row)  = rms_fin(pe(common));
                    s_rmse_hit(s_row)  = rms_fin(pe(cm_hit));
                    s_rmse_miss(s_row) = rms_fin(pe(cm_miss));
                    s_rmse_turn(s_row) = rms_fin(pe(cm_turn));
                    if any(common)
                        s_p90(s_row) = prctile(pe(common), 90);
                    end
                    s_nis(s_row)       = mean(r.nis(cm_hit), 'omitnan');
                    ne = r.nees(common); ne = ne(isfinite(ne));
                    if ~isempty(ne)
                        s_nees_cov(s_row) = mean(ne >= 0.4844 & ne <= 11.1433);
                    end
                    pn = r.pos_nees(common); pn = pn(isfinite(pn));
                    if ~isempty(pn)
                        s_pos_cov95(s_row) = mean(pn <= 5.9915);
                    end
                    s_out_frac(s_row)  = mean(isfinite(pe));
                end

                % 保存代表性演示时序（seed=demo_seed, R1, S2_cruise_S 和 A1_T06677）
                if seed == demo_seed && st == 1 && (strcmp(scenes{si}, 'S2_cruise_S') || strcmp(scenes{si}, 'A1_T06677'))
                    save_demo_csv(out_dir, scenes{si}, tr, raw_ll, hit, res_st(1, :), method_names, demo_suffix);
                end
            end

            % 双站 SCC 融合评估（si >= 2 全部 6 条机动/ADS-B 轨迹）
            if si >= 2
                for k_s = 1:numel(sota_idx)
                    mi = sota_idx(k_s);
                    r1 = res_st{1, mi}; r2 = res_st{2, mi};
                    both = isfinite(r1.pos_err_km) & isfinite(r2.pos_err_km);
                    for k = find(both)'
                        x1 = r1.x(:, k); P1 = r1.P(:, :, k);
                        x2 = r2.x(:, k); P2 = r2.P(:, :, k);
                        P1 = 0.5 * (P1 + P1'); P2 = 0.5 * (P2 + P2');
                        if rcond(P1) < 1e-12 || rcond(P2) < 1e-12, continue; end
                        I1 = inv(P1); I2 = inv(P2);
                        Pf = inv(I1 + I2);
                        dx21 = x2 - x1; dx21(1) = wrap180(dx21(1));
                        xf = x1 + Pf * (I2 * dx21);
                        xf(1) = wrap180(xf(1));

                        e1_km = r1.pos_err_km(k);
                        e2_km = r2.pos_err_km(k);
                        ef_km = sphere_utils_haversine_distance(tr.lon(k), tr.lat(k), xf(1), xf(3)) / 1000.0;
                        e1_sq{k_s}(end+1) = e1_km^2; %#ok<AGROW>
                        e2_sq{k_s}(end+1) = e2_km^2; %#ok<AGROW>
                        ef_sq{k_s}(end+1) = ef_km^2; %#ok<AGROW>

                        clat = cosd(tr.lat(k));
                        e1_e{k_s}(end+1) = wrap180(x1(1) - tr.lon(k)) * pi/180 * 6371.0 * clat; %#ok<AGROW>
                        e1_n{k_s}(end+1) = (x1(3) - tr.lat(k)) * pi/180 * 6371.0; %#ok<AGROW>
                        e2_e{k_s}(end+1) = wrap180(x2(1) - tr.lon(k)) * pi/180 * 6371.0 * clat; %#ok<AGROW>
                        e2_n{k_s}(end+1) = (x2(3) - tr.lat(k)) * pi/180 * 6371.0; %#ok<AGROW>
                    end
                end
            end
        end

        % 汇总该种子的双站 SCC 指标
        for k_s = 1:numel(sota_idx)
            mi = sota_idx(k_s);
            r1_rmse = sqrt(mean(e1_sq{k_s}));
            r2_rmse = sqrt(mean(e2_sq{k_s}));
            rf_rmse = sqrt(mean(ef_sq{k_s}));
            gain_pct = (min(r1_rmse, r2_rmse) - rf_rmse) / min(r1_rmse, r2_rmse) * 100.0;
            v1 = [e1_e{k_s}(:); e1_n{k_s}(:)];
            v2 = [e2_e{k_s}(:); e2_n{k_s}(:)];
            C = corrcoef(v1, v2);
            rho_p = C(1, 2);
            d_row = d_row + 1;
            d_seed(d_row)   = seed;
            d_method{d_row} = method_names{mi};
            d_r1(d_row)     = r1_rmse;
            d_r2(d_row)     = r2_rmse;
            d_scc(d_row)    = rf_rmse;
            d_gain(d_row)   = gain_pct;
            d_rho(d_row)    = rho_p;
        end

        if mod(s_idx, 5) == 0 || s_idx == 1 || s_idx == nseed
            fprintf('  [seeds %d..%d] 已完成 %2d/%d (seed=%d, 耗时 %.1f s)\n', ...
                seed_start, seed_end, s_idx, nseed, seed, toc(t_start));
        end
    end

    T_single = table(s_station(1:s_row), s_scene(1:s_row), s_seed(1:s_row), s_method(1:s_row), ...
        s_rmse_all(1:s_row), s_rmse_hit(1:s_row), s_rmse_miss(1:s_row), s_rmse_turn(1:s_row), ...
        s_p90(1:s_row), s_nis(1:s_row), s_nees_cov(1:s_row), s_pos_cov95(1:s_row), s_out_frac(1:s_row), ...
        'VariableNames', {'station','scene','seed','method','rmse_all_km','rmse_hit_km', ...
        'rmse_miss_km','rmse_turn_km','p90_km','nis_mean','nees_cov95','pos_cov95','output_fraction'});
    T_dual = table(d_seed(1:d_row), d_method(1:d_row), d_r1(1:d_row), d_r2(1:d_row), ...
        d_scc(1:d_row), d_gain(1:d_row), d_rho(1:d_row), ...
        'VariableNames', {'seed','method','rmse_r1_km','rmse_r2_km','rmse_scc_km','gain_pct','rho_p'});

    if seed_start == 1 && seed_end == 50
        writetable(T_single, fullfile(out_dir, 'ch4_single_mc.csv'));
        writetable(T_dual, fullfile(out_dir, 'ch4_dual_scc_mc.csv'));
    else
        cdir = fullfile(out_dir, 'chunks');
        if ~isfolder(cdir), mkdir(cdir); end
        writetable(T_single, fullfile(cdir, sprintf('single_%02d_%02d.csv', seed_start, seed_end)));
        writetable(T_dual, fullfile(cdir, sprintf('dual_%02d_%02d.csv', seed_start, seed_end)));
    end

    % 控制台打印汇总表
    for st = 1:2
        fprintf('\n===== 第 4 章单站汇总: R%d (%d 种子 x 7 场景均值) =====\n', st, nseed);
        fprintf('%-12s | %7s %7s %7s %7s %7s | %5s %6s %6s\n', ...
            'Method', 'All', 'Hit', 'Miss', 'Turn', 'P90', 'NIS', 'NEES95', 'Ell95');
        sub = T_single(T_single.station == st, :);
        for mi = 1:n_m
            g = sub(strcmp(sub.method, method_names{mi}), :);
            fprintf('%-12s | %7.2f %7.2f %7.2f %7.2f %7.2f | %5.2f %5.1f%% %5.1f%%\n', ...
                method_names{mi}, ...
                mean(g.rmse_all_km,'omitnan'), mean(g.rmse_hit_km,'omitnan'), ...
                mean(g.rmse_miss_km,'omitnan'), mean(g.rmse_turn_km,'omitnan'), ...
                mean(g.p90_km,'omitnan'), mean(g.nis_mean,'omitnan'), ...
                100*mean(g.nees_cov95,'omitnan'), 100*mean(g.pos_cov95,'omitnan'));
        end
    end

    fprintf('\n===== 第 4 章双站 R1+R2 SCC 协同汇总 (%d 种子 x 6 机动/ADS-B 轨迹) =====\n', nseed);
    fprintf('%-12s | %7s %7s %7s %7s %6s %8s\n', 'Method', 'R1', 'R2', 'SCC', 'Gain%', 'rho_p', 'NegGain');
    for k_s = 1:numel(sota_idx)
        mn = method_names{sota_idx(k_s)};
        g = T_dual(strcmp(T_dual.method, mn), :);
        fprintf('%-12s | %7.2f %7.2f %7.2f %+6.2f%% %6.3f %2d/%d\n', ...
            mn, mean(g.rmse_r1_km), mean(g.rmse_r2_km), mean(g.rmse_scc_km), ...
            mean(g.gain_pct), mean(g.rho_p), sum(g.gain_pct < 0), height(g));
    end
    fprintf('\n全部结果已保存至 %s (总耗时 %.1f s, MATLAB %s)\n', out_dir, toc(t_start), version);
end

function [rlon, rlat, tlon, tlat] = station_coords(p, st)
    if st == 1
        rlon = p.radar1_lon; rlat = p.radar1_lat; tlon = p.radar1_tx_lon; tlat = p.radar1_tx_lat;
    else
        rlon = p.radar2_lon; rlat = p.radar2_lat; tlon = p.radar2_tx_lon; tlat = p.radar2_tx_lat;
    end
end

function [tpl, pr] = build_method_template(name, pr_in, rlon, rlat, tlon, tlat, Pi5, Pi6, G6)
    pr = pr_in;
    om5 = [0.0, 0.22, 0.85, -0.85, -0.22];
    om6 = [0.0, 0.0, 0.22, 0.85, -0.85, -0.22];
    mu5 = [0.84, 0.06, 0.02, 0.02, 0.06];
    mu6 = [0.76, 0.10, 0.05, 0.02, 0.02, 0.05];
    q6  = [0.6, 6.0, 2.0, 4.5, 4.5, 2.0];

    switch name
        case 'CV_UKF'
            pr.ukf_process_accel_psd_m2_s3 = 6.0;
            tpl = ukf_jichu('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'Orig_IMM'
            pr.ukf_process_accel_psd_m2_s3 = 6.0;
            pr.imm_variant = 'std';
            pr.imm_ct_fixed_Q_scale = 1.0;
            pr.imm_ct_omega_slow_deg = 0.05;
            pr.imm_ct_omega_fast_deg = 0.20;
            pr.imm_mu_init_CV = 0.80;
            tpl = ukf_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'Std_IMM'
            pr = set_rsm_fields(pr, om5, repmat(2.0,1,5), mu5, Pi5, [], 'UKF', 'fixed', 'none', [], 'none', 'gaussian', false);
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'IMM_CKF'
            pr = set_rsm_fields(pr, om5, repmat(2.0,1,5), mu5, Pi5, [], 'CKF', 'fixed', 'none', [], 'none', 'gaussian', false);
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'Bayes_ATPM'
            pr = set_rsm_fields(pr, om5, repmat(2.0,1,5), mu5, Pi5, [], 'UKF', 'bayes_jilkov', 'none', [], 'none', 'gaussian', false);
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'Sit_ATPM'
            pr = set_rsm_fields(pr, om5, repmat(2.0,1,5), mu5, Pi5, [], 'UKF', 'sit_lee2023', 'none', [], 'none', 'gaussian', false);
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'VB_IMM'
            pr = set_rsm_fields(pr, om5, [0.6, 1.4, 2.8, 2.8, 1.4], mu5, Pi5, [], 'UKF', 'fixed', 'none', [], 'iw_full', 'gaussian', false);
            pr.rsm_vb_tau = 6.0; pr.rsm_vb_iters = 3;
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'SAFE_IMM'
            pr = set_rsm_fields(pr, om5, repmat(2.0,1,5), mu5, Pi5, [], 'UKF', 'fixed', 'none', [], 'none', 'student_t', true);
            pr.rsm_stu_dof = 5.0; pr.rsm_safe_eps_km = 3.0;
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'A1_SM'
            pr = set_rsm_fields(pr, om5, repmat(2.0,1,5), mu5, Pi5, [], 'UKF', 'semi_markov', 'none', [], 'none', 'gaussian', false);
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'A2_SM_EMA'
            pr = set_rsm_fields(pr, om6, q6, mu6, Pi6, G6, 'UKF', 'semi_markov', 'shrinkage', 2, 'none', 'gaussian', false);
            pr.rsm_ema_shrink = 0.18;
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'A3_SM_EMA_t'
            pr = set_rsm_fields(pr, om6, q6, mu6, Pi6, G6, 'UKF', 'semi_markov', 'shrinkage', 2, 'none', 'student_t', false);
            pr.rsm_ema_shrink = 0.18; pr.rsm_stu_dof = 5.0;
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        case 'RSM_IMM'
            pr = set_rsm_fields(pr, om6, q6, mu6, Pi6, G6, 'UKF', 'semi_markov', 'shrinkage', 2, 'iw_bounded', 'student_t', false);
            pr.rsm_ema_shrink = 0.18; pr.rsm_stu_dof = 5.0;
            pr.rsm_vb_tau = 8.0; pr.rsm_vb_iters = 2; pr.rsm_vb_scale_cap = 4.0;
            tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
        otherwise
            error('Unknown method %s', name);
    end
end

function pr = set_rsm_fields(pr, om, ql, mui, Pib, Gg, ptype, tpm, ema, eidx, vbm, lik, swta)
    pr.rsm_omegas_deg = om;
    pr.rsm_q_list     = ql;
    pr.rsm_mu_init    = mui;
    pr.rsm_Pi_base    = Pib;
    pr.rsm_G_gen      = Gg;
    pr.rsm_point_type = ptype;
    pr.rsm_tpm_mode   = tpm;
    pr.rsm_ema_mode   = ema;
    pr.rsm_ema_idx    = eidx;
    pr.rsm_vb_mode    = vbm;
    pr.rsm_likelihood = lik;
    pr.rsm_safe_wta   = swta;
end

function out = extract_metrics(snap, truth, hit)
    n = height(truth);
    x_mat = nan(4, n);
    P_mat = nan(4, 4, n);
    pos_err = nan(n, 1);
    nis = nan(n, 1);
    nees = nan(n, 1);
    pos_nees = nan(n, 1);
    mu_mat = nan(n, 6);

    for k = 1:n
        if isempty(snap{k}) || isempty(snap{k}.trackList), continue; end
        list = snap{k}.trackList;
        trk = list{end};
        xk = trk.ukf.x(:);
        Pk = 0.5 * (trk.ukf.P + trk.ukf.P');
        x_mat(:, k) = xk;
        P_mat(:, :, k) = Pk;
        pos_err(k) = sphere_utils_haversine_distance(truth.lon(k), truth.lat(k), xk(1), xk(3)) / 1000.0;

        xt = [truth.lon(k); truth.lon_rate(k); truth.lat(k); truth.lat_rate(k)];
        dx = xk - xt; dx(1) = wrap180(dx(1));
        if rcond(Pk) > 1e-12
            nees(k) = dx' * (Pk \ dx);
        end
        P2 = Pk([1 3], [1 3]);
        if rcond(P2) > 1e-12
            dx2 = [dx(1); dx(3)];
            pos_nees(k) = dx2' * (P2 \ dx2);
        end
        if hit(k)
            if isfield(trk.ukf, 'nis_vb') && isfinite(trk.ukf.nis_vb)
                nis(k) = trk.ukf.nis_vb;
            elseif isfield(trk, 'combined_nis') && isfinite(trk.combined_nis)
                nis(k) = trk.combined_nis;
            end
        end
        if isfield(trk.ukf, 'mu') && ~isempty(trk.ukf.mu)
            muv = trk.ukf.mu(:)';
            mu_mat(k, 1:min(numel(muv), 6)) = muv(1:min(numel(muv), 6));
        end
    end
    out = struct('x', x_mat, 'P', P_mat, 'pos_err_km', pos_err, ...
        'nis', nis, 'nees', nees, 'pos_nees', pos_nees, 'mu', mu_mat);
end

function save_demo_csv(out_dir, sc_name, tr, raw_ll, hit, res_row, method_names, suffix)
    idx_cv   = find(strcmp(method_names, 'CV_UKF'), 1);
    idx_orig = find(strcmp(method_names, 'Orig_IMM'), 1);
    idx_std  = find(strcmp(method_names, 'Std_IMM'), 1);
    idx_safe = find(strcmp(method_names, 'SAFE_IMM'), 1);
    idx_rsm  = find(strcmp(method_names, 'RSM_IMM'), 1);

    r_rsm = res_row{idx_rsm};
    n = height(tr);
    raw_err = nan(n, 1);
    for k = find(hit)'
        raw_err(k) = sphere_utils_haversine_distance(tr.lon(k), tr.lat(k), raw_ll(k,1), raw_ll(k,2)) / 1000.0;
    end
    T = table(tr.elapsed_sec, tr.lon, tr.lat, tr.turn, tr.omega_true_deg, double(hit), ...
        raw_ll(:,1), raw_ll(:,2), raw_err, ...
        res_row{idx_cv}.x(1,:)', res_row{idx_cv}.x(3,:)', res_row{idx_cv}.pos_err_km, ...
        res_row{idx_orig}.x(1,:)', res_row{idx_orig}.x(3,:)', res_row{idx_orig}.pos_err_km, ...
        res_row{idx_std}.x(1,:)', res_row{idx_std}.x(3,:)', res_row{idx_std}.pos_err_km, ...
        res_row{idx_safe}.pos_err_km, ...
        r_rsm.x(1,:)', r_rsm.x(3,:)', r_rsm.pos_err_km, ...
        r_rsm.mu(:,1), r_rsm.mu(:,2), r_rsm.mu(:,3), r_rsm.mu(:,4), r_rsm.mu(:,5), r_rsm.mu(:,6), ...
        'VariableNames', {'elapsed_sec','ref_lon','ref_lat','turn','omega_true_deg','hit', ...
        'raw_lon','raw_lat','raw_err_km', ...
        'cv_lon','cv_lat','cv_err_km', ...
        'orig_lon','orig_lat','orig_err_km', ...
        'std_lon','std_lat','std_err_km', ...
        'safe_err_km', ...
        'rsm_lon','rsm_lat','rsm_err_km', ...
        'mu_cv','mu_ema','mu_ctl_s','mu_ctl_f','mu_ctr_f','mu_ctr_s'});
    writetable(T, fullfile(out_dir, sprintf('demo_%s_R1%s.csv', sc_name, suffix)));
end

function v = rms_fin(x)
    x = x(isfinite(x));
    if isempty(x), v = NaN; else, v = sqrt(mean(x.^2)); end
end

function a = wrap180(a)
    a = mod(a + 180.0, 360.0) - 180.0;
end
