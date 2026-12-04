function export_ch4_ba_50seeds(seed_start, seed_end, demo_seed)
%EXPORT_CH4_BA_50SEEDS 第 4 章最终定型 BA-IMM 与纯净 4 步消融 50 种子正式导出
%   与现有 ch4_single_mc.csv 中的 8 个文献/基线方法共享完全相同的随机流
%   rng(52000 + seed * 31 + si * 7 + (st - 1) * 10000, 'twister')。

    if nargin < 1, seed_start = 1; seed_end = 50; end
    if nargin == 1, seed_end = seed_start; seed_start = 1; end
    if nargin < 3 || isempty(demo_seed), demo_seed = 1; end
    demo_suffix = '';
    if demo_seed ~= 1, demo_suffix = sprintf('_s%02d', demo_seed); end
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
    out_dir = fullfile(here, '数据', '第四章', 'rsm_results');
    cdir = fullfile(out_dir, 'ba_chunks');
    if ~isfolder(cdir), mkdir(cdir); end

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

    method_names = {'BA_A0_Base5', 'BA_A1_Scale', 'BA_A2_6M', 'BA_IMM'};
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
    s_station   = zeros(max_single, 1);
    s_scene     = cell(max_single, 1);
    s_seed      = zeros(max_single, 1);
    s_method    = cell(max_single, 1);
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

    for s_idx = 1:nseed
        seed = seeds(s_idx);
        for si = 1:numel(scenes)
            tr = truths{si};
            n = height(tr);
            tmask = logical(tr.turn);
            id_cat = {[tr.lon, tr.lat, tr.lon_rate, tr.lat_rate, tr.elapsed_sec]};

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

                res_st = cell(1, n_m);
                for mi = 1:n_m
                    [tpl, pr_m] = build_tpl(method_names{mi}, pr_base, rlon, rlat, tlon, tlat, Pi5, Pi6, G6);
                    [~, ~, snap] = run_oracle_tracker_sequence(det, tpl, pr_m, id_cat, tr.elapsed_sec, false);
                    res_st{mi} = extract_metrics(snap, tr, hit);
                end

                common = true(n, 1);
                for mi = 1:n_m
                    common = common & isfinite(res_st{mi}.pos_err_km);
                end
                cm_hit  = common & hit;
                cm_miss = common & (~hit);
                cm_turn = common & tmask;

                for mi = 1:n_m
                    r = res_st{mi}; pe = r.pos_err_km;
                    s_row = s_row + 1;
                    s_station(s_row)   = st;
                    s_scene{s_row}     = scenes{si};
                    s_seed(s_row)      = seed;
                    s_method{s_row}    = method_names{mi};
                    s_rmse_all(s_row)  = rms_fin(pe(common));
                    s_rmse_hit(s_row)  = rms_fin(pe(cm_hit));
                    s_rmse_miss(s_row) = rms_fin(pe(cm_miss));
                    s_rmse_turn(s_row) = rms_fin(pe(cm_turn));
                    if any(common), s_p90(s_row) = prctile(pe(common), 90); end
                    s_nis(s_row)       = mean(r.nis(cm_hit), 'omitnan');
                    ne = r.nees(common); ne = ne(isfinite(ne));
                    if ~isempty(ne), s_nees_cov(s_row) = mean(ne >= 0.4844 & ne <= 11.1433); end
                    pn = r.pos_nees(common); pn = pn(isfinite(pn));
                    if ~isempty(pn), s_pos_cov95(s_row) = mean(pn <= 5.9915); end
                    s_out_frac(s_row)  = mean(isfinite(pe));
                end

                % 更新演示轨迹中的 BA_IMM 列（seed=demo_seed, R1, S2_cruise_S 和 A1_T06677）
                if seed == demo_seed && st == 1 && (strcmp(scenes{si}, 'S2_cruise_S') || strcmp(scenes{si}, 'A1_T06677'))
                    demo_path = fullfile(out_dir, sprintf('demo_%s_R1%s.csv', scenes{si}, demo_suffix));
                    if isfile(demo_path)
                        Td = readtable(demo_path);
                        rba = res_st{4};
                        Td.rsm_lon = rba.x(1, :)';
                        Td.rsm_lat = rba.x(3, :)';
                        Td.rsm_err_km = rba.pos_err_km;
                        Td.mu_cv = rba.mu(:, 1); Td.mu_ema = rba.mu(:, 2);
                        Td.mu_ctl_s = rba.mu(:, 3); Td.mu_ctl_f = rba.mu(:, 4);
                        Td.mu_ctr_f = rba.mu(:, 5); Td.mu_ctr_s = rba.mu(:, 6);
                        writetable(Td, demo_path);
                    end
                end
            end
        end
        if mod(s_idx, 5) == 0 || s_idx == nseed
            fprintf('[BA 50-seed %d..%d] %d/%d (%.1f s)\n', seed_start, seed_end, s_idx, nseed, toc(t_all));
        end
    end

    T = table(s_station(1:s_row), s_scene(1:s_row), s_seed(1:s_row), s_method(1:s_row), ...
        s_rmse_all(1:s_row), s_rmse_hit(1:s_row), s_rmse_miss(1:s_row), s_rmse_turn(1:s_row), ...
        s_p90(1:s_row), s_nis(1:s_row), s_nees_cov(1:s_row), s_pos_cov95(1:s_row), s_out_frac(1:s_row), ...
        'VariableNames', {'station','scene','seed','method','rmse_all_km','rmse_hit_km', ...
        'rmse_miss_km','rmse_turn_km','p90_km','nis_mean','nees_cov95','pos_cov95','output_fraction'});
    writetable(T, fullfile(cdir, sprintf('ba_%02d_%02d.csv', seed_start, seed_end)));
    fprintf('BA chunk %02d..%02d 完成 (%.1f s)\n', seed_start, seed_end, toc(t_all));
end

function [rlon, rlat, tlon, tlat] = station_coords(p, st)
    if st == 1
        rlon = p.radar1_lon; rlat = p.radar1_lat; tlon = p.radar1_tx_lon; tlat = p.radar1_tx_lat;
    else
        rlon = p.radar2_lon; rlat = p.radar2_lat; tlon = p.radar2_tx_lon; tlat = p.radar2_tx_lat;
    end
end

function [tpl, pr] = build_tpl(name, pr_in, rlon, rlat, tlon, tlat, Pi5, Pi6, G6)
    pr = pr_in;
    om5 = [0.0, 0.22, 0.85, -0.85, -0.22];
    q5  = [0.6, 2.0,  4.5,   4.5,   2.0];
    mu5 = [0.84, 0.06, 0.02, 0.02, 0.06];
    om6 = [0.0, 0.0, 0.22, 0.85, -0.85, -0.22];
    q6  = [0.6, 6.0, 2.0,  4.5,   4.5,   2.0];
    mu6 = [0.76, 0.10, 0.05, 0.02, 0.02, 0.05];

    pr.rsm_point_type = 'UKF'; pr.rsm_safe_wta = false;
    pr.rsm_tpm_mode = 'fixed'; pr.rsm_likelihood = 'gaussian';
    pr.rsm_vb_tau = 8.0; pr.rsm_vb_iters = 2;
    pr.rsm_vb_scale_min = 1.0; pr.rsm_vb_scale_cap = 4.0;

    switch name
        case 'BA_A0_Base5'
            pr.rsm_omegas_deg = om5; pr.rsm_q_list = q5; pr.rsm_mu_init = mu5;
            pr.rsm_Pi_base = Pi5; pr.rsm_G_gen = [];
            pr.rsm_ema_mode = 'none'; pr.rsm_ema_idx = []; pr.rsm_vb_mode = 'none';
        case 'BA_A1_Scale'
            pr.rsm_omegas_deg = om5; pr.rsm_q_list = q5; pr.rsm_mu_init = mu5;
            pr.rsm_Pi_base = Pi5; pr.rsm_G_gen = [];
            pr.rsm_ema_mode = 'none'; pr.rsm_ema_idx = []; pr.rsm_vb_mode = 'scalar_only';
        case 'BA_A2_6M'
            pr.rsm_omegas_deg = om6; pr.rsm_q_list = q6; pr.rsm_mu_init = mu6;
            pr.rsm_Pi_base = Pi6; pr.rsm_G_gen = G6;
            pr.rsm_ema_mode = 'none'; pr.rsm_ema_idx = []; pr.rsm_vb_mode = 'scalar_only';
        case 'BA_IMM'
            pr.rsm_omegas_deg = om6; pr.rsm_q_list = q6; pr.rsm_mu_init = mu6;
            pr.rsm_Pi_base = Pi6; pr.rsm_G_gen = G6;
            pr.rsm_ema_mode = 'shrinkage'; pr.rsm_ema_idx = 2; pr.rsm_ema_shrink = 0.18;
            pr.rsm_vb_mode = 'scalar_only';
    end
    tpl = ukf_rsm_imm('create', pr, rlon, rlat, tlon, tlat, 30.0);
end

function out = extract_metrics(snap, truth, hit)
    n = height(truth);
    x_mat = nan(4, n); pos_err = nan(n, 1); nis = nan(n, 1);
    nees = nan(n, 1); pos_nees = nan(n, 1); mu_mat = nan(n, 6);
    for k = 1:n
        if isempty(snap{k}) || isempty(snap{k}.trackList), continue; end
        trk = snap{k}.trackList{end};
        xk = trk.ukf.x(:); Pk = 0.5*(trk.ukf.P + trk.ukf.P');
        x_mat(:, k) = xk;
        pos_err(k) = sphere_utils_haversine_distance(truth.lon(k), truth.lat(k), xk(1), xk(3)) / 1000.0;
        xt = [truth.lon(k); truth.lon_rate(k); truth.lat(k); truth.lat_rate(k)];
        dx = xk - xt; dx(1) = wrap180(dx(1));
        if rcond(Pk) > 1e-12, nees(k) = dx' * (Pk \ dx); end
        P2 = Pk([1 3], [1 3]);
        if rcond(P2) > 1e-12, dx2 = [dx(1); dx(3)]; pos_nees(k) = dx2' * (P2 \ dx2); end
        if hit(k)
            if isfield(trk.ukf, 'nis_vb') && isfinite(trk.ukf.nis_vb), nis(k) = trk.ukf.nis_vb;
            elseif isfield(trk, 'combined_nis') && isfinite(trk.combined_nis), nis(k) = trk.combined_nis; end
        end
        if isfield(trk.ukf, 'mu') && ~isempty(trk.ukf.mu)
            muv = trk.ukf.mu(:)';
            mu_mat(k, 1:min(numel(muv), 6)) = muv(1:min(numel(muv), 6));
        end
    end
    out = struct('x', x_mat, 'pos_err_km', pos_err, 'nis', nis, 'nees', nees, 'pos_nees', pos_nees, 'mu', mu_mat);
end

function v = rms_fin(x)
    x = x(isfinite(x));
    if isempty(x), v = NaN; else, v = sqrt(mean(x.^2)); end
end

function a = wrap180(a)
    a = mod(a + 180.0, 360.0) - 180.0;
end
