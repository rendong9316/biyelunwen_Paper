# -*- coding: utf-8 -*-
"""核验第五章多场景在线配对结果、模块消融数据、确认模型与正文表述一致性。"""
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / '绘图溯源' / '数据' / '第五章'
PAPER = BASE / '论文全文.md'


def main():
    mc = pd.read_csv(DATA / 'ch5_multiscene_mc.csv')
    ab = pd.read_csv(DATA / 'ch5_ablation_mc.csv')
    sw = pd.read_csv(DATA / 'confirmation_sweep.csv')

    # 1. 核验四场景样本量与 JLR-SPRT 核心指标
    expected_seeds = {
        'S1_corridor': 5,
        'S2_parallel': 10,
        'S3_crossing': 10,
        'S4_dense_adsb': 5,
    }
    methods = ['nn', 'sequential', 'dualgate', 'mewf', 'jlr_sprt']
    for sc, n_seed in expected_seeds.items():
        sub = mc[mc.scenario == sc]
        assert len(sub) == n_seed * len(methods), f'{sc} 行数异常：{len(sub)}'
        jlr = sub[sub.method == 'jlr_sprt']
        dg = sub[sub.method == 'dualgate']
        assert jlr.weighted_cost.mean() <= dg.weighted_cost.mean() + 1e-6, f'{sc}: JLR-SPRT 代价未优于双门限'

    # 高歧义三场景 JLR-SPRT 严格最低加权代价
    for sc in ('S2_parallel', 'S3_crossing', 'S4_dense_adsb'):
        means = mc[mc.scenario == sc].groupby('method')['weighted_cost'].mean()
        assert means['jlr_sprt'] == means.min(), f'{sc} JLR-SPRT 非最低加权代价：{means.to_dict()}'

    # 2. 核验消融数据完整性与 A3 最低代价
    for sc in ('S2_parallel', 'S3_crossing', 'S4_dense_adsb'):
        sub = ab[ab.scenario == sc]
        means = sub.groupby('variant')['weighted_cost'].mean()
        assert means['A3_jlr_sprt'] <= means.min() + 1e-6, f'消融 {sc} A3 非最低代价'

    # 3. 核验 6/8 理论曲线表
    row6 = sw[sw.M == 6].iloc[0]
    assert abs(row6.beta - 0.99421) < 1e-4
    assert abs(row6.delta_min_sigma - 2.49) < 0.01

    # 4. 核验第五章正文关键表述与无跨章剧透
    paper = PAPER.read_text(encoding='utf-8')
    ch5 = paper.split('# 第5章', 1)[1].split('# 第6章', 1)[0]
    for must in ['JLR-SPRT', '99.27', '100.00', '99.15', '11.60', '0.30', '0.10',
                 '[@tbl:ch5_compare]', '[@tbl:ch5_ablation]', '[@fig:ch5_mewf]',
                 '[@fig:ch5_compare]', '[@fig:ch5_confirm]']:
        assert must in ch5, f'第五章缺少关键内容：{must}'
    for forbid in ['MATLAB', 'R2023a', '融合增益 +', '融合增益达', '平均航迹长度比', '融合 RMSE', '12.17 km']:
        assert forbid not in ch5, f'第五章存在禁用词或跨章剧透：{forbid}'

    assert all((BASE / 'Pictures' / name).is_file() for name in
               ['fig5_1_mewf_framework.png', 'fig5_2_method_compare.png', 'fig5_3_decompose.png'])
    print('PASS：第五章四场景多算法对比、模块消融、确认模型及正文表述全部一致。')


if __name__ == '__main__':
    main()
