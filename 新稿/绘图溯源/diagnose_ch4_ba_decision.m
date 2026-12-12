function diagnose_ch4_ba_decision(seed_start, seed_end)
%DIAGNOSE_CH4_BA_DECISION 第 4 章 BA-IMM 最小 6 组决策对照实验
%   用法：
%     diagnose_ch4_ba_decision(1, 1)    % 1 种子预热计时与正确性核验
%     diagnose_ch4_ba_decision(1, 20)   % 20 种子完整配对决策对照
%     diagnose_ch4_ba_decision(1, 10) / (11, 20) % 分块并行

    if nargin < 1, seed_start = 1; seed_end = 1; end
    if nargin == 1, seed_end = seed_start; seed_start = 1; end
    seeds = seed_start:seed_end;
    nseed = numel(seeds);
    t_all = tic;

    here = fileparts(mfilename('fullpath'));
    project = fileparts(fileparts(fileparts(here)));
    root = fullfile(project, '文稿撰写', 'single_target_with-turn');
    for d = {'config','simulation','utils','ukf','tracker'}
        addpath(fullfile(root, d{1}));
    end

    sc_dir = fullfile(here, '数据', '第四章', 'rsm_scenarios');
    out_dir = fullfile(here, '数据', '第四章', 'ba_decision');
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

    method_names = {'B0', 'B_VBIW', 'C1_Scale1', 'C2_ScaleB', 'D_Hybrid', 'RSM_IMM_Ref'};
    n_m = numel(method_names);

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

    % 预计算各站点各场景无噪真值量测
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

    max_single = 2 * numel(scenes) * nseed * n_m;
    s_station    = zeros(max_single, 1);
    s_scene      = cell(max_single, 1);
    s_seed       = zeros(max_single, 1);
    s_method     = cell(max_single, 1);
    s_rmse_all   = nan(max_single, 1);
    s_rmse_hit   = nan(max_single, 1);
    s_rmse_miss  = nan(max_single, 1);
    s_rmse_str   = nan(max_single, 1);
    s_rmse_turn  = nan(max_single, 1);
    s_p90        = nan(max_single, 1);
    s_vel_rmse   = nan(max_single, 1);
    s_nis        = nan(max_single, 1);
    s_nees_cov   = nan(max_single, 1);
    s_pos_cov95  = nan(max_single, 1);
    s_pos_trP    = nan(max_single, 1);
    s_turn_fa    = nan(max_single, 1);
    s_turn_tv    = nan(max_single, 1);
    s_turn_flips = nan(max_single, 1);
    s_omega_rmse = nan(max_single, 1);
    s_ms_frame   = nan(max_single, 1);
    s_row = 0;

    max_dual = nseed * n_m;
    d_seed   = zeros(max_dual, 1);
    d_method = cell(max_dual, 1);
    d_r1     = nan(max_dual, 1);
    d_r2     = nan(max_dual, 1);
    d_scc    = nan(max_dual, 1);
    d_gain   = nan(max_dual, 1);
    d_rho    = nan(max_dual, 1);
    d_row = 0;

    fprintf('=== BA-IMM 6 组决策对照启动: seeds %d..%d (%d 种子) x 7 场景 x 2 站 x 6 方法 ===\n', ...
        seed_start, seed_end, nseed);

    for s_idx = 1:nseed
        seed = seeds(s_idx);
        t_seed = tic;
        e1_sq = cell(1, n_m); e2_sq = cell(1, n_m); ef_sq = cell(1, n_m);
        e1_e  = cell(1, n_m); e1_n  = cell(1, n_m);
        e2_e  = cell(1, n_m); e2_n  = cell(1, n_m);

        for si = 1:numel(scenes)
            tr = truths{si};
            n = height(tr);
            tmask = logical(tr.turn);
            id_cat = {[tr.lon, tr.lat, tr.lon_rate, tr.lat_rate, tr.elapsed_sec]};
            res_st = cell(2, n_m);

            for st = 1:2
                pr_base = radar_params(p_base, st);
                [rlon, rlat, tlon, tlat] = station_coords(p_base, st);
                Zt = Z_true_all{st, si};

                rng(52000 + seed * 31 + si * 7 + (st - 1) * 10000, 'twister');
                noise = randn(n, 3);
                hit = rand(n, 1) < p_base.detection_probability;

                Z = Zt + noise .* [pr_base.ukf_range_std_m, pr_base.ukf_azimuth_std_deg, pr_base.ukf_rv_std_ms];
                Z(:, 2) = mod(Z(:, 2), 360.0);

                det = cell(n, 1);
                for k = find(hit)'
                    [~, la, lo] = bistatic_inverse_solver(Z(k,1), Z(k,2), tlon, tlat, rlon, rlat, pr_base.iono_h_m);
                    det{k} = struct('prange', Z(k,1), 'paz', Z(k,2), 'pvr', Z(k,3), ...
                        'range_meas', Z(k,1), 'azimuth_meas', Z(k,2), 'radial_vel_meas', Z(k,3), ...
                        'drange', Z(k,1), 'daz', Z(k,2), 'lat', la, 'lon', lo, ...
                        'frameID', k, 'time_sec', tr.elapsed_sec(k), ...
                        'aircraft_id', int32(1), 'is_clutter', false);
                end

                for mi = 1:n_m
                    [tpl, pr_m] = build_ba_template(method_names{mi}, pr_base, rlon, rlat, tlon, tlat, Pi5, Pi6, G6);
                    t_m = tic;
                    [~, ~, snap] = run_oracle_tracker_sequence(det, tpl, pr_m, id_cat, tr.elapsed_sec, false);
                    elapsed_ms = toc(t_m) * 1000.0;
                    res_st{st, mi} = extract_ba_metrics(snap, tr, hit, tpl, elapsed_ms);
                end

                common = true(n, 1);
                for mi = 1:n_m
                    common = common & isfinite(res_st{st, mi}.pos_err_km);
                end
                cm_hit  = common & hit;
                cm_miss = common & (~hit);
                cm_str  = common & (~tmask);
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
                    s_rmse_str(s_row)  = rms_fin(pe(cm_str));
                    s_rmse_turn(s_row) = rms_fin(pe(cm_turn));
                    if any(common), s_p90(s_row) = prctile(pe(common), 90); end
                    s_vel_rmse(s_row)  = rms_fin(r.vel_err_ms(common));
                    s_nis(s_row)       = mean(r.nis(cm_hit), 'omitnan');
                    ne = r.nees(common); ne = ne(isfinite(ne));
                    if ~isempty(ne), s_nees_cov(s_row) = mean(ne >= 0.4844 & ne <= 11.1433); end
                    pn = r.pos_nees(common); pn = pn(isfinite(pn));
                    if ~isempty(pn), s_pos_cov95(s_row) = mean(pn <= 5.9915); end
                    s_pos_trP(s_row)   = mean(r.pos_trP_km2(common), 'omitnan');

                    pt = r.p_turn;
                    if any(cm_str)
                        s_turn_fa(s_row) = mean(pt(cm_str) >= 0.5, 'omitnan');
                    end
                    pt_c = pt(common); pt_c = pt_c(isfinite(pt_c));
                    if numel(pt_c) >= 2
                        s_turn_tv(s_row) = mean(abs(diff(pt_c)));
                        s_turn_flips(s_row) = sum(abs(diff(pt_c >= 0.5)));
                    end
                    if isfield(r, 'omega_err_deg')
                        s_omega_rmse(s_row) = rms_fin(r.omega_err_deg(common));
                    end
                    s_ms_frame(s_row) = r.ms_per_frame;
                end
            end

            % 双站 SCC 融合评估（si >= 2 全部 6 条机动/ADS-B 轨迹）
            if si >= 2
                both_all = true(n, 1);
                for mi = 1:n_m
                    both_all = both_all & isfinite(res_st{1, mi}.pos_err_km) & isfinite(res_st{2, mi}.pos_err_km);
                end
                for mi = 1:n_m
                    r1 = res_st{1, mi}; r2 = res_st{2, mi};
                    for k = find(both_all)'
                        x1 = r1.x(:, k); P1 = 0.5*(r1.P(:,:,k)+r1.P(:,:,k)');
                        x2 = r2.x(:, k); P2 = 0.5*(r2.P(:,:,k)+r2.P(:,:,k)');
                        if rcond(P1) < 1e-12 || rcond(P2) < 1e-12, continue; end
                        I1 = inv(P1); I2 = inv(P2);
                        Pf = inv(I1 + I2);
                        dx21 = x2 - x1; dx21(1) = wrap180(dx21(1));
                        xf = x1 + Pf * (I2 * dx21); xf(1) = wrap180(xf(1));

                        e1_km = r1.pos_err_km(k);
                        e2_km = r2.pos_err_km(k);
                        ef_km = sphere_utils_haversine_distance(tr.lon(k), tr.lat(k), xf(1), xf(3)) / 1000.0;
                        e1_sq{mi}(end+1) = e1_km^2; %#ok<AGROW>
                        e2_sq{mi}(end+1) = e2_km^2; %#ok<AGROW>
                        ef_sq{mi}(end+1) = ef_km^2; %#ok<AGROW>

                        clat = cosd(tr.lat(k));
                        e1_e{mi}(end+1) = wrap180(x1(1) - tr.lon(k)) * pi/180 * 6371.0 * clat; %#ok<AGROW>
                        e1_n{mi}(end+1) = (x1(3) - tr.lat(k)) * pi/180 * 6371.0; %#ok<AGROW>
                        e2_e{mi}(end+1) = wrap180(x2(1) - tr.lon(k)) * pi/180 * 6371.0 * clat; %#ok<AGROW>
                        e2_n{mi}(end+1) = (x2(3) - tr.lat(k)) * pi/180 * 6371.0; %#ok<AGROW>
                    end
                end
            end
        end

        for mi = 1:n_m
            r1_rmse = sqrt(mean(e1_sq{mi}));
            r2_rmse = sqrt(mean(e2_sq{mi}));
            rf_rmse = sqrt(mean(ef_sq{mi}));
            gain_pct = (min(r1_rmse, r2_rmse) - rf_rmse) / min(r1_rmse, r2_rmse) * 100.0;
            v1 = [e1_e{mi}(:); e1_n{mi}(:)];
            v2 = [e2_e{mi}(:); e2_n{mi}(:)];
            C = corrcoef(v1, v2);
            d_row = d_row + 1;
            d_seed(d_row)   = seed;
            d_method{d_row} = method_names{mi};
            d_r1(d_row)     = r1_rmse;
            d_r2(d_row)     = r2_rmse;
            d_scc(d_row)    = rf_rmse;
            d_gain(d_row)   = gain_pct;
            d_rho(d_row)    = C(1, 2);
        end

        fprintf('  [seed %2d/%2d] seed=%d 单种子耗时 %.2f s (累计 %.1f s)\n', ...
            s_idx, nseed, seed, toc(t_seed), toc(t_all));
    end

    T_single = table(s_station(1:s_row), s_scene(1:s_row), s_seed(1:s_row), s_method(1:s_row), ...
        s_rmse_all(1:s_row), s_rmse_hit(1:s_row), s_rmse_miss(1:s_row), s_rmse_str(1:s_row), ...
        s_rmse_turn(1:s_row), s_p90(1:s_row), s_vel_rmse(1:s_row), s_nis(1:s_row), ...
        s_nees_cov(1:s_row), s_pos_cov95(1:s_row), s_pos_trP(1:s_row), ...
        s_turn_fa(1:s_row), s_turn_tv(1:s_row), s_turn_flips(1:s_row), ...
        s_omega_rmse(1:s_row), s_ms_frame(1:s_row), ...
        'VariableNames', {'station','scene','seed','method','rmse_all_km','rmse_hit_km', ...
        'rmse_miss_km','rmse_straight_km','rmse_turn_km','p90_km','vel_rmse_ms', ...
        'nis_mean','nees_cov95','pos_cov95','pos_trP_km2','turn_fa_rate','turn_tv', ...
        'turn_flips','omega_eff_rmse_deg','ms_per_frame'});
    T_dual = table(d_seed(1:d_row), d_method(1:d_row), d_r1(1:d_row), d_r2(1:d_row), ...
        d_scc(1:d_row), d_gain(1:d_row), d_rho(1:d_row), ...
        'VariableNames', {'seed','method','rmse_r1_km','rmse_r2_km','rmse_scc_km','gain_pct','rho_p'});

    tag = sprintf('s%02d_%02d', seed_start, seed_end);
    writetable(T_single, fullfile(out_dir, ['ba_single_' tag '.csv']));
    writetable(T_dual, fullfile(out_dir, ['ba_dual_' tag '.csv']));
    fprintf('已保存至 %s (总耗时 %.2f s)\n', out_dir, toc(t_all));
end

function [rlon, rlat, tlon, tlat] = station_coords(p, st)
    if st == 1
        rlon = p.radar1_lon; rlat = p.radar1_lat; tlon = p.radar1_tx_lon; tlat = p.radar1_tx_lat;
    else
        rlon = p.radar2_lon; rlat = p.radar2_lat; tlon = p.radar2_tx_lon; tlat = p.radar2_tx_lat;
    end
end

function [tpl, pr] = build_ba_template(name, pr_in, rlon, rlat, tlon, tlat, Pi5, Pi6, G6)
    pr = pr_in;
    om5 = [0.0, 0.22, 0.85, -0.85, -0.22];
    q5  = [0.6, 2.0,  4.5,   4.5,   2.0];
    mu5 = [0.84, 0.06, 0.02, 0.02, 0.06];

    om6 = [0.0, 0.0, 0.22, 0.85, -0.85, -0.22];
    q6  = [0.6, 6.0, 2.0,  4.5,   4.5,   2.0];
    mu6 = [0.76, 0.10, 0.05, 0.02, 0.02, 0.05];

    pr.rsm_point_type   = 'UKF';
    pr.rsm_safe_wta     = false;
    pr.rsm_vb_tau       = 8.0;
    pr.rsm_vb_iters     = 2;
    pr.rsm_vb_scale_min = 1.0;
    pr.rsm_vb_scale_cap = 4.0;
    pr.rsm_vb_mix_w     = 0.5;

    switch name
        case 'B0'
            pr.rsm_omegas_deg = om5; pr.rsm_q_list = q5; pr.rsm_mu_init = mu5;
            pr.rsm_Pi_base = Pi5; pr.rsm_G_gen = [];
            pr.rsm_tpm_mode = 'fixed'; pr.rsm_ema_mode = 'none'; pr.rsm_ema_idx = [];
            pr.rsm_likelihood = 'gaussian'; pr.rsm_vb_mode = 'none';
        case 'B_VBIW'
            pr.rsm_omegas_deg = om5; pr.rsm_q_list = q5; pr.rsm_mu_init = mu5;
            pr.rsm_Pi_base = Pi5; pr.rsm_G_gen = [];
            pr.rsm_tpm_mode = 'fixed'; pr.rsm_ema_mode = 'none'; pr.rsm_ema_idx = [];
            pr.rsm_likelihood = 'gaussian'; pr.rsm_vb_mode = 'iw_full';
        case 'C1_Scale1'
            pr.rsm_omegas_deg = om5; pr.rsm_q_list = q5; pr.rsm_mu_init = mu5;
            pr.rsm_Pi_base = Pi5; pr.rsm_G_gen = [];
            pr.rsm_tpm_mode = 'fixed'; pr.rsm_ema_mode = 'none'; pr.rsm_ema_idx = [];
            pr.rsm_likelihood = 'gaussian'; pr.rsm_vb_mode = 'scalar_only';
            pr.rsm_vb_scale_min = 1.0;
        case 'C2_ScaleB'
            pr.rsm_omegas_deg = om5; pr.rsm_q_list = q5; pr.rsm_mu_init = mu5;
            pr.rsm_Pi_base = Pi5; pr.rsm_G_gen = [];
            pr.rsm_tpm_mode = 'fixed'; pr.rsm_ema_mode = 'none'; pr.rsm_ema_idx = [];
            pr.rsm_likelihood = 'gaussian'; pr.rsm_vb_mode = 'scalar_only';
            pr.rsm_vb_scale_min = 0.7;
        case 'D_Hybrid'
            pr.rsm_omegas_deg = om5; pr.rsm_q_list = q5; pr.rsm_mu_init = mu5;
            pr.rsm_Pi_base = Pi5; pr.rsm_G_gen = [];
            pr.rsm_tpm_mode = 'fixed'; pr.rsm_ema_mode = 'none'; pr.rsm_ema_idx = [];
            pr.rsm_likelihood = 'gaussian'; pr.rsm_vb_mode = 'iw_bounded';
            pr.rsm_vb_scale_min = 1.0; pr.rsm_vb_mix_w = 0.5;
        case 'RSM_IMM_Ref'
            pr.rsm_omegas_deg = om6; pr.rsm_q_list = q6; pr.rsm_mu_init = mu6;
            pr.rsm_Pi_base = Pi6; pr.rsm_G_gen = G6;
            pr.rsm_tpm_mode = 'semi_markov'; pr.rsm_ema_mode = 'shrinkage'; pr.rsm_ema_idx = 2;
            pr.rsm_ema_shrink = 0.18; pr.rsm_likelihood = 'student_t'; pr.rsm_stu_dof = 5.0;
            pr.rsm_vb_mode = 'iw_bounded';
        otherwise
            error('Unknown method %s', name);
    end
    tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
end

function out = extract_ba_metrics(snap, truth, hit, tpl, elapsed_ms)
    n = height(truth);
    M = tpl.M;
    if M == 5
        ct_idx = [2 3 4 5];
    else
        ct_idx = [3 4 5 6];
    end
    x_mat = nan(4, n);
    P_mat = nan(4, 4, n);
    pos_err = nan(n, 1);
    vel_err = nan(n, 1);
    nis = nan(n, 1);
    nees = nan(n, 1);
    pos_nees = nan(n, 1);
    pos_trP = nan(n, 1);
    p_turn = nan(n, 1);
    omega_err = nan(n, 1);
    has_om_true = ismember('omega_true_deg', truth.Properties.VariableNames);
    R_e = 6371000.0;

    for k = 1:n
        if isempty(snap{k}) || isempty(snap{k}.trackList), continue; end
        trk = snap{k}.trackList{end};
        xk = trk.ukf.x(:);
        Pk = 0.5 * (trk.ukf.P + trk.ukf.P');
        x_mat(:, k) = xk;
        P_mat(:, :, k) = Pk;
        pos_err(k) = sphere_utils_haversine_distance(truth.lon(k), truth.lat(k), xk(1), xk(3)) / 1000.0;

        clat = max(abs(cosd(truth.lat(k))), 1e-6);
        dve = (xk(2) - truth.lon_rate(k)) * pi/180 * R_e * clat;
        dvn = (xk(4) - truth.lat_rate(k)) * pi/180 * R_e;
        vel_err(k) = hypot(dve, dvn);

        xt = [truth.lon(k); truth.lon_rate(k); truth.lat(k); truth.lat_rate(k)];
        dx = xk - xt; dx(1) = wrap180(dx(1));
        if rcond(Pk) > 1e-12, nees(k) = dx' * (Pk \ dx); end
        P2 = Pk([1 3], [1 3]);
        if rcond(P2) > 1e-12
            dx2 = [dx(1); dx(3)];
            pos_nees(k) = dx2' * (P2 \ dx2);
        end
        sx_km = 111.32 * clat; sy_km = 110.57;
        pos_trP(k) = sx_km^2 * Pk(1,1) + sy_km^2 * Pk(3,3);

        if hit(k)
            if isfield(trk.ukf, 'nis_vb') && isfinite(trk.ukf.nis_vb)
                nis(k) = trk.ukf.nis_vb;
            elseif isfield(trk, 'combined_nis') && isfinite(trk.combined_nis)
                nis(k) = trk.combined_nis;
            end
        end
        if isfield(trk.ukf, 'mu') && ~isempty(trk.ukf.mu)
            muv = trk.ukf.mu(:)';
            p_turn(k) = sum(muv(ct_idx));
            if has_om_true
                oms = tpl.omegas_deg;
                if M == 6 && isfield(trk.ukf, 'ema_omega_deg') && isfinite(trk.ukf.ema_omega_deg)
                    oms(2) = trk.ukf.ema_omega_deg;
                end
                om_eff = sum(muv .* oms);
                omega_err(k) = om_eff - truth.omega_true_deg(k);
            end
        end
    end
    out = struct('x', x_mat, 'P', P_mat, 'pos_err_km', pos_err, 'vel_err_ms', vel_err, ...
        'nis', nis, 'nees', nees, 'pos_nees', pos_nees, 'pos_trP_km2', pos_trP, ...
        'p_turn', p_turn, 'omega_err_deg', omega_err, 'ms_per_frame', elapsed_ms / max(n, 1));
end

function v = rms_fin(x)
    x = x(isfinite(x));
    if isempty(x), v = NaN; else, v = sqrt(mean(x.^2)); end
end

function a = wrap180(a)
    a = mod(a + 180.0, 360.0) - 180.0;
end
