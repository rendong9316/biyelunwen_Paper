function export_ch5_online()
%EXPORT_CH5_ONLINE 在统一低精度双站基线与 RSM-IMM 下重跑第 5 章在线配对全部实验
%   1) 对照 A（900 帧，传统宽网格 IMM-UKF {0.7, 1.5} deg/s）四种在线策略
%   2) 对照 B（900 帧，第 4 章 RSM-IMM）四种在线策略
%   3) 全量 1950 帧覆盖互补主场景（adsb_ns_all，默认双门限 + RSM-IMM）

    t0 = tic;
    here = fileparts(mfilename('fullpath'));
    project = fileparts(fileparts(fileparts(here)));
    root = fullfile(project, '文稿撰写', 'single_target_with-turn');
    addpath(root);
    for d = {'config','simulation','ukf','tracker','fusion','evaluation','utils','visualization','experiments','io'}
        addpath(fullfile(root, d{1}));
    end
    out_dir = fullfile(here, '数据', '第五章');
    if ~isfolder(out_dir), mkdir(out_dir); end

    fprintf('=== 第 5 章对照 A: 900 帧 传统宽网格 IMM-UKF (T1=80 km) ===\n');
    tmpA = fullfile(out_dir, 'tmpA');
    run_online_assoc_compare(struct( ...
        'scene', 'adsb_ns_fr24', 'max_frames', 900, 'outdir', tmpA, ...
        'imm_variant', 'std', 'q_psd', 6.0, 'omega_slow', 0.7, 'omega_fast', 1.5, 'T1_km', 80));
    copyfile(fullfile(tmpA, 'assoc_compare.csv'), fullfile(out_dir, 'online_assoc_compare_A.csv'));

    fprintf('\n=== 第 5 章对照 B: 900 帧 第 4 章 RSM-IMM (T1=80 km) ===\n');
    tmpB = fullfile(out_dir, 'tmpB');
    run_online_assoc_compare(struct( ...
        'scene', 'adsb_ns_fr24', 'max_frames', 900, 'outdir', tmpB, ...
        'imm_variant', 'rsm_imm', 'T1_km', 80));
    copyfile(fullfile(tmpB, 'assoc_compare.csv'), fullfile(out_dir, 'online_assoc_compare_B.csv'));

    fprintf('\n=== 第 5 章主场景全量 1950 帧 (adsb_ns_all, dualgate + RSM-IMM) ===\n');
    p = params_coverage_online();
    p.imm_variant = 'rsm_imm';
    p.dualgate_T1_km = 80;
    p.online_assoc_method = 'dualgate';
    r = run('adsb_ns_all', p, struct('max_frames', 1950, 'verbose', false));
    M = r.metrics;
    n_elig = round(M.matching.n_correct / max(M.matching.recall, 1e-9));
    fprintf('主场景 1950 帧: 输出配对 %d (正确 %d / 误配 %d / 可配对分母 %d) | 查准 %.1f%% | 查全 %.1f%%\n', ...
        M.matching.n_pairs, M.matching.n_correct, M.matching.n_wrong, n_elig, ...
        100*M.matching.precision, 100*M.matching.recall);
    fprintf('  双源帧 %d | R1 %.2f km | R2 %.2f km | Fused %.2f km | 覆盖 %.1f%% | 长度比 %.3f\n', ...
        M.common_frame.n, M.common_frame.R1, M.common_frame.R2, M.common_frame.fused, ...
        100*M.coverage.coverage, M.length.ratio_mean);

    summary = struct('T1_km', p.dualgate_T1_km, 'n_frames', 1950, ...
        'n_pairs', M.matching.n_pairs, 'n_correct', M.matching.n_correct, ...
        'n_wrong', M.matching.n_wrong, 'n_eligible', n_elig, ...
        'precision_pct', 100*M.matching.precision, 'recall_pct', 100*M.matching.recall, ...
        'n_dual_frames', M.common_frame.n, 'rmse_r1', M.common_frame.R1, ...
        'rmse_r2', M.common_frame.R2, 'rmse_fused', M.common_frame.fused, ...
        'coverage_pct', 100*M.coverage.coverage, 'length_ratio', M.length.ratio_mean, ...
        'matlab', version);
    fid = fopen(fullfile(out_dir, 'main_corridor_summary.json'), 'w', 'n', 'UTF-8');
    fprintf(fid, '%s\n', jsonencode(summary));
    fclose(fid);
    fprintf('第 5 章全部在线实验完成 (耗时 %.1f s)\n', toc(t0));
end
