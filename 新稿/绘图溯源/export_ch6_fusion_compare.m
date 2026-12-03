function export_ch6_fusion_compare(mode, seeds)
%EXPORT_CH6_FUSION_COMPARE 第 6 章四融合算法(SCC/BC/CI/FCI)横向对比与全链路(BA-IMM+JLGA)验证
%   用法：
%     export_ch6_fusion_compare('model',  46011:46020)
%     export_ch6_fusion_compare('model',  46021:46030)
%     export_ch6_fusion_compare('system', 46201:46205)

    if nargin < 1, mode = 'model'; end
    if nargin < 2, seeds = 46011:46020; end

    here = fileparts(mfilename('fullpath'));
    project = fileparts(fileparts(fileparts(here)));
    root = fullfile(project, '文稿撰写', 'single_target_with-turn');
    for d = {'config','simulation','utils','ukf','tracker','fusion','evaluation','io','visualization'}
        addpath(fullfile(root, d{1}));
    end
    addpath(fullfile(here, '实验实现', '第六章'), '-begin');

    out_dir = fullfile(here, '数据', '第六章', 'fusion_compare');
    if ~isfolder(out_dir), mkdir(out_dir); end

    fmethods = {'SCC', 'BC', 'CI', 'FCI'};
    nm = numel(fmethods);

    rows = [];
    sys_rows = [];

    for seed = seeds
        t0 = tic;
        if strcmp(mode, 'model')
            p = simulation_params_oracle();
            scene = 'adsb_0002';
        else
            p = params_coverage_registered();
            scene = 'adsb_ns_all';
        end
        p.random_seed = seed;
        p.dt_sec = 30;
        p.ukf_process_accel_psd_m2_s3 = 6;
        p.imm_variant = 'rsm_imm';          % 默认即 BA-IMM
        p.dualgate_T1_km = 80;
        p.online_assoc_method = 'jlr_sprt'; % 第 5 章 JLGA
        p.online_fusion_method = 'SCC';
        p.online_fusion_methods = fmethods;
        p.online_M = 6; p.online_N = 8;
        p.oracle_truth_terminate_enable = false;

        [~] = evalc("r = run_ch6_pipeline(scene, p, struct('verbose', false));");

        % 收集所有正确双源历元上的 R1/R2 及 4 种融合算法误差与 2D NEES
        e_r1 = []; e_r2 = [];
        e_f  = cell(1, nm);
        ne_f = cell(1, nm);
        ne_r1 = []; ne_r2 = [];
        e1_en = zeros(0, 2); e2_en = zeros(0, 2);

        % 统计 system 模式的单源段与航迹长度比
        e_single = [];
        n_single = 0;
        t_ratios = [];
        u_reals  = [];
        n_tgt_out = 0;

        for tid = 1:numel(r.truth_all)
            tr = r.truth_all{tid};
            n = r.n_frames;
            t = r.t1_grid(:);
            lon = interp1(tr(:,5), tr(:,1), t, 'linear', NaN);
            lat = interp1(tr(:,5), tr(:,2), t, 'linear', NaN);

            g1 = false(n, 1); g2 = g1;
            id1 = nan(n, 1); id2 = id1; cid = id1;

            for k = find(isfinite(lon))'
                g1(k) = radar_coverage_check(p.radar1_lon, p.radar1_lat, lon(k), lat(k), p.radar1_beam_center_deg, p);
                g2(k) = radar_coverage_check(p.radar2_lon, p.radar2_lat, lon(k), lat(k), p.radar2_beam_center_deg, p);
                l1 = local_trk(r.trackSnapshots_R1{k}, tid);
                l2 = local_trk(r.aligned_R2{k}, tid);
                if ~isempty(l1), id1(k) = l1.id; end
                if ~isempty(l2), id2(k) = l2.id; end

                ct = r.ctSnap{k};
                best_j = 0; best_ns = 0;
                for j = 1:numel(ct)
                    if ct(j).truth_idx ~= tid || ct(j).n_src < 1, continue; end
                    if ct(j).n_src == 2
                        u = byid_trk(r.trackSnapshots_R1{k}, ct(j).src1_id);
                        v = byid_trk(r.aligned_R2{k}, ct(j).src2_id);
                        if isempty(u) || isempty(v) || u.truth_idx ~= tid || v.truth_idx ~= tid, continue; end
                        if ct(j).n_src > best_ns
                            best_ns = 2; best_j = j;
                        end
                    elseif best_ns < 1
                        u = byid_trk(r.trackSnapshots_R1{k}, ct(j).src1_id);
                        v = byid_trk(r.aligned_R2{k}, ct(j).src2_id);
                        if ~isempty(u) && (u.truth_idx ~= tid || ismember(u.type, [6 7])), u = []; end
                        if ~isempty(v) && (v.truth_idx ~= tid || ismember(v.type, [6 7])), v = []; end
                        if isempty(u) && isempty(v), continue; end
                        best_ns = 1; best_j = j;
                    end
                end

                if best_j > 0
                    c = ct(best_j);
                    cid(k) = c.id;
                    if best_ns == 2
                        u = byid_trk(r.trackSnapshots_R1{k}, c.src1_id);
                        v = byid_trk(r.aligned_R2{k}, c.src2_id);
                        er1 = sphere_utils_haversine_distance(lon(k), lat(k), u.ukf.x(1), u.ukf.x(3)) / 1000.0;
                        er2 = sphere_utils_haversine_distance(lon(k), lat(k), v.ukf.x(1), v.ukf.x(3)) / 1000.0;
                        e_r1(end+1, 1) = er1; %#ok<AGROW>
                        e_r2(end+1, 1) = er2; %#ok<AGROW>
                        ne_r1(end+1, 1) = nees2d(u.ukf.x, u.ukf.P, lon(k), lat(k)); %#ok<AGROW>
                        ne_r2(end+1, 1) = nees2d(v.ukf.x, v.ukf.P, lon(k), lat(k)); %#ok<AGROW>
                        sx = 111.32 * cosd(lat(k)); sy = 110.57;
                        e1_en(end+1, :) = [(u.ukf.x(1)-lon(k))*sx, (u.ukf.x(3)-lat(k))*sy]; %#ok<AGROW>
                        e2_en(end+1, :) = [(v.ukf.x(1)-lon(k))*sx, (v.ukf.x(3)-lat(k))*sy]; %#ok<AGROW>
                        for m = 1:nm
                            xm = c.x_m{m}; Pm = c.P_m{m};
                            e_f{m}(end+1, 1) = sphere_utils_haversine_distance(lon(k), lat(k), xm(1), xm(3)) / 1000.0; %#ok<AGROW>
                            ne_f{m}(end+1, 1) = nees2d(xm, Pm, lon(k), lat(k)); %#ok<AGROW>
                        end
                    else
                        es = sphere_utils_haversine_distance(lon(k), lat(k), c.x(1), c.x(3)) / 1000.0;
                        e_single(end+1, 1) = es; %#ok<AGROW>
                        n_single = n_single + 1;
                    end
                end
            end

            inside = g1 | g2;
            uni = sum(inside);
            if uni > 0
                L_sys = longest_id(cid, inside);
                L1 = longest_id(id1, inside);
                L2 = longest_id(id2, inside);
                if max(L1, L2) > 0
                    n_tgt_out = n_tgt_out + 1;
                    t_ratios(end+1) = L_sys / max(L1, L2); %#ok<AGROW>
                end
                u_reals(end+1) = L_sys / uni; %#ok<AGROW>
            end
        end

        r1_rms = sqrt(mean(e_r1.^2)); r2_rms = sqrt(mean(e_r2.^2));
        r1_med = median(e_r1);        r2_med = median(e_r2);
        r1_p90 = prctile(e_r1, 90);   r2_p90 = prctile(e_r2, 90);
        d1c = e1_en - mean(e1_en, 1); d2c = e2_en - mean(e2_en, 1);
        rho_p = sum(sum(d1c .* d2c)) / sqrt(sum(sum(d1c.^2)) * sum(sum(d2c.^2)));

        for m = 1:nm
            ef = e_f{m}; nf = ne_f{m};
            f_rms = sqrt(mean(ef.^2));
            f_med = median(ef);
            f_p90 = prctile(ef, 90);
            g_rms = (min(r1_rms, r2_rms) - f_rms) / min(r1_rms, r2_rms) * 100.0;
            g_med = (min(r1_med, r2_med) - f_med) / min(r1_med, r2_med) * 100.0;
            g_p90 = (min(r1_p90, r2_p90) - f_p90) / min(r1_p90, r2_p90) * 100.0;
            rows = [rows; table({mode}, seed, fmethods(m), numel(ef), ...
                r1_rms, r2_rms, f_rms, f_med, f_p90, g_rms, g_med, g_p90, ...
                rho_p, mean(ne_r1,'omitnan'), mean(ne_r2,'omitnan'), ...
                mean(nf,'omitnan'), mean(nf <= 5.9915,'omitnan')*100.0, ...
                'VariableNames', {'mode','seed','fusion','n_dual','r1_rmse','r2_rmse', ...
                'f_rmse','f_median','f_p90','gain_rmse','gain_median','gain_p90', ...
                'rho_p','nees_r1','nees_r2','nees_f','cov95_f'})]; %#ok<AGROW>
        end

        if strcmp(mode, 'system')
            sys_rows = [sys_rows; table(seed, numel(e_r1), n_single, ...
                numel(e_r1)/(numel(e_r1)+n_single)*100.0, sqrt(mean(e_single.^2)), ...
                n_tgt_out, mean(t_ratios), mean(u_reals)*100.0, ...
                'VariableNames', {'seed','n_dual','n_single','dual_pct','single_rmse', ...
                'targets_out','track_ratio','union_real_pct'})]; %#ok<AGROW>
        end
        fprintf('[Ch6-Fusion %s] seed=%d n_dual=%d rho=%.3f (%.1fs)\n', ...
            mode, seed, numel(e_r1), rho_p, toc(t0));
    end

    tag = sprintf('%s_%d_%d', mode, seeds(1), seeds(end));
    writetable(rows, fullfile(out_dir, ['fusion_' tag '.csv']));
    if ~isempty(sys_rows)
        writetable(sys_rows, fullfile(out_dir, ['sys_' tag '.csv']));
    end
end

function s = local_trk(snap, tid)
    s = [];
    if isempty(snap) || ~isfield(snap, 'trackList'), return; end
    for j = 1:numel(snap.trackList)
        u = snap.trackList{j};
        if isfield(u,'truth_idx') && u.truth_idx == tid && isfield(u,'type') && ~ismember(u.type,[6 7])
            if isempty(s) || u.id < s.id, s = u; end
        end
    end
end

function s = byid_trk(snap, id)
    s = [];
    if isempty(snap) || ~isfield(snap, 'trackList'), return; end
    for j = 1:numel(snap.trackList)
        if snap.trackList{j}.id == id, s = snap.trackList{j}; return; end
    end
end

function v = nees2d(x, P, lo, la)
    sc = diag([111.32*cosd(la), 110.57]);
    e = sc * [x(1)-lo; x(3)-la];
    P2 = sc * P([1 3],[1 3]) * sc';
    P2 = 0.5*(P2 + P2');
    if rcond(P2) > 1e-12, v = e' * (P2 \ e); else, v = NaN; end
end

function n = longest_id(ids, mask)
    n = 0; u = unique(ids(mask & isfinite(ids)));
    for id = u', n = max(n, sum(mask & ids == id)); end
end
