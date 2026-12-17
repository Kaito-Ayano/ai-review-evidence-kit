# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""口径裁决 v2：matrix.json 为 {pids, mat} 结构。检验各种读法能否满足说明页事实且可解。"""
import json
import os

import numpy as np
from openpyxl import load_workbook

ROOT = '[WORKSPACE]'
wb = load_workbook(os.path.join(ROOT, '附件.xlsx'), data_only=True)

ws = wb['02-附件2站点需求']
rows = [[ws.cell(row=r, column=c).value for c in range(1, 21)]
        for r in range(3, ws.max_row + 1)]
rows = [r for r in rows if r[0]]

wp = wb['01-附件1产品库']
ph = [wp.cell(row=2, column=c).value for c in range(1, wp.max_column + 1)]
pr = [[wp.cell(row=r, column=c).value for c in range(1, wp.max_column + 1)]
      for r in range(3, wp.max_row + 1)]
pr = [p for p in pr if p[0]]


def cidx(name):
    for i, h in enumerate(ph):
        if h and name in str(h).replace('\n', ''):
            return i
    raise KeyError(name)


IL, ID, IE, IA, IG, IT = (cidx('额定负载'), cidx('自由度'), cidx('续航'),
                          cidx('定位精度'), cidx('智能泛化'), cidx('TRL'))
prods = {p[0]: dict(load=float(p[IL] or 0), dof=float(p[ID] or 0),
                    end=float(p[IE] or 0), acc=float(p[IA] or 0),
                    gen=float(p[IG] or 0), trl=float(p[IT] or 0)) for p in pr}
print('产品数', len(prods), '最大负载', max(v['load'] for v in prods.values()))

M = json.load(open(os.path.join(ROOT, 'data', 'matrix.json'), encoding='utf-8'))
MAT, PIDS = M['mat'], M['pids']
print('矩阵站点', len(MAT), '产品', len(PIDS))

LVL = {'R1': dict(ip=54, ex=0, trl=6), 'R2': dict(ip=55, ex=0, trl=6),
       'R3': dict(ip=65, ex=0, trl=7), 'R4': dict(ip=66, ex=1, trl=7),
       'R5': dict(ip=67, ex=1, trl=8)}
EXPL = {'R044', 'R045', 'R046', 'R047', 'R048'}

# 0-based 列位
C_LVL, C_LOAD, C_END, C_ACC, C_GEN, C_DOF, C_ADT, C_COST, C_CAP, C_TYPES = (
    9, 10, 12, 13, 14, 15, 16, 17, 18, 19)


def run(load_idx, ad_mode, boost_r044=0.0):
    tot, empty, ps = 0, [], []
    for r in rows:
        sid = r[0]
        lv = LVL.get(r[C_LVL], LVL['R1'])
        load_th, dof_th = float(r[load_idx] or 0), float(r[C_DOF] or 0)
        end_th, acc_th = float(r[C_END] or 0), float(r[C_ACC] or 0)
        gen_th = float(r[C_GEN] or 0)
        if ad_mode == 'score':          # 现行：col19(58-78) 直接当分
            ad_th = float(r[C_CAP] or 0)
        elif ad_mode == 'x50':          # 主办方：col17(0.3-1.6) x50
            ad_th = float(r[C_ADT] or 0) * 50
        else:
            ad_th = 0
        c = 0
        for pid in PIDS:
            sc = MAT.get(sid, {}).get(pid, -1)
            if sc is None or sc < 0 or sc < ad_th:
                continue
            p = prods[pid]
            load = p['load'] + (boost_r044 if pid == 'R044' else 0.0)
            if load < load_th or p['dof'] < dof_th or p['end'] < end_th:
                continue
            if p['acc'] > acc_th or p['gen'] < gen_th:
                continue
            if p['acc'] > lv['ip'] or p['trl'] < lv['trl']:
                continue
            if lv['ex'] == 1 and pid not in EXPL:
                continue
            c += 1
        tot += c
        ps.append(c)
        if c == 0:
            empty.append(sid)
    return tot, empty, ps


print('\n' + '=' * 76)
print('读法矩阵：负载列 × 适配阈值口径  →  可行格/1728  空集站  单站中位')
cases = [
    ('现行（负载col14=4~30，阈值col19=58~78分）', C_ACC, 'score', 0.0),
    ('负载col11(22~128) + 阈值col19分', C_LOAD, 'score', 0.0),
    ('负载col14 + 阈值col17x50(15~80分)', C_ACC, 'x50', 0.0),
    ('现行 + R044负载改200', C_ACC, 'score', 200.0 - 74.7),
]
for name, li, am, b in cases:
    tot, empty, ps = run(li, am, b)
    print(f'  {name:44s} {tot:4d} ({tot/1728*100:5.1f}%)  空集{len(empty):2d} 中位{int(np.median(ps))}')

print('\n' + '=' * 76)
print('说明页事实核对')
nonneg = sum(1 for s in MAT for p in MAT[s] if MAT[s][p] >= 0)
print(f'  ① 矩阵非-1格 = {nonneg}（说明页 607）')
print(f'  ② 各列合计: col11={sum(r[10] for r in rows):.0f} '
      f'col18={sum(r[17] for r in rows):.0f} col19={sum(r[18] for r in rows):.0f} '
      f'（说明页人工成本 2498）')
print(f'  ③ col17(表头"适配分阈值") 值域 {min(r[16] for r in rows)}-{max(r[16] for r in rows)}')
print(f'  ④ col19(表头"台数上限") 值域 {min(r[18] for r in rows)}-{max(r[18] for r in rows)}')
print(f'  ⑤ col16(表头"自由度") 值域 {min(r[15] for r in rows)}-{max(r[15] for r in rows)}')
print(f'  ⑥ col14(表头"精度") 值域 {min(r[13] for r in rows)}-{max(r[13] for r in rows)} '
      f'| 产品精度 {min(v["acc"] for v in prods.values())}-{max(v["acc"] for v in prods.values())} mm')
print(f'  ⑦ col13(表头"续航") 值域 {min(r[12] for r in rows)}-{max(r[12] for r in rows)} '
      f'| 产品续航 {min(v["end"] for v in prods.values())}-{max(v["end"] for v in prods.values())} h')
