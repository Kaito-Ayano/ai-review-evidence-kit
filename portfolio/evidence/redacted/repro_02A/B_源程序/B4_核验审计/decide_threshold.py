# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""口径裁决：对每种"适配分阈值"读法，检验能否同时满足说明页四项事实且问题可解。"""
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
print('站点数', len(rows))

wp = wb['01-附件1产品库']
ph = [wp.cell(row=2, column=c).value for c in range(1, wp.max_column + 1)]
pr = [[wp.cell(row=r, column=c).value for c in range(1, wp.max_column + 1)]
      for r in range(3, wp.max_row + 1)]
pr = [p for p in pr if p[0]]
# 按表头找列
def idx(name):
    for i, h in enumerate(ph):
        if h and name in str(h).replace('\n', ''):
            return i
    return None
i_load = idx('额定负载')
i_dof = idx('自由度')
i_end = idx('续航')
i_acc = idx('定位精度')
i_gen = idx('智能泛化')
i_trl = idx('TRL')
print('产品列索引 负载=%s 自由度=%s 续航=%s 精度=%s 泛化=%s TRL=%s'
      % (i_load, i_dof, i_end, i_acc, i_gen, i_trl))
prods = {p[0]: dict(load=p[i_load], dof=p[i_dof], end=p[i_end],
                    acc=p[i_acc], gen=p[i_gen], trl=p[i_trl]) for p in pr}
print('产品最大负载', max(v['load'] for v in prods.values()))

A = json.load(open(os.path.join(ROOT, 'data', 'matrix.json'), encoding='utf-8'))
pids = sorted(prods)
PIDS = [k for k in A.keys() if isinstance(A[k], dict)]
print('matrix 站点数', len(PIDS))

LVL = {'R1': dict(ip=54, ex=0, trl=6), 'R2': dict(ip=55, ex=0, trl=6),
       'R3': dict(ip=65, ex=0, trl=7), 'R4': dict(ip=66, ex=1, trl=7),
       'R5': dict(ip=67, ex=1, trl=8)}


def feasible(scene_idx_load, thr_mode, use_perf=True):
    """thr_mode: 'col19' 现行（58-78 直接比）| 'col17x50' 主办方（0.3-1.6×50）。"""
    tot = 0
    empty = []
    per_site = []
    for r in rows:
        sid = r[0]
        lvl = r[9]
        load_th = r[13] if scene_idx_load == 13 else r[10]
        dof_th = r[15]
        end_th = r[12]
        acc_th = r[16]
        gen_th = r[17]
        if thr_mode == 'col19':
            ad_th = r[18]
        else:
            ad_th = (r[16] or 0) * 50 if False else (r[16] or 0) * 50
        cands = []
        for pid in pids:
            sc = A.get(sid, {}).get(pid, -1) if isinstance(A.get(sid), dict) else -1
            if sc is None or sc < 0:
                continue
            p = prods[pid]
            if ad_th is not None and sc < ad_th:
                continue
            if use_perf:
                if p['load'] < (load_th or 0):
                    continue
                if p['dof'] < (dof_th or 0):
                    continue
                if p['end'] < (end_th or 0):
                    continue
                if p['acc'] > (acc_th or 0):
                    continue
                if p['gen'] < (gen_th or 0):
                    continue
                lv = LVL.get(lvl, dict(ip=54, ex=0, trl=6))
                if p['acc'] > lv['ip']:
                    continue
                if lv['ex'] == 1 and not pid.startswith(('R44', 'R45', 'R46', 'R47', 'R48')):
                    if pid not in ('R044', 'R045', 'R046', 'R047', 'R048'):
                        continue
                if p['trl'] < lv['trl']:
                    continue
            cands.append(pid)
        tot += len(cands)
        per_site.append(len(cands))
        if not cands:
            empty.append(sid)
    return tot, empty, per_site


print('\n' + '=' * 74)
print('读法 × 负载列 × 阈值模式   →  可行格 / 空集站 / 中位可行数')
for load_col in (13, 10):
    for thr in ('col19', 'col17x50'):
        tot, empty, ps = feasible(load_col, thr)
        med = int(np.median(ps)) if ps else 0
        print(f'  负载取 col{load_col+1:02d}  阈值={thr:9s}  可行 {tot:4d}/1728 '
              f'= {tot/1728*100:5.1f}%   空集 {len(empty):2d} 站 {empty[:4]}  中位 {med}')

print('\n' + '=' * 74)
print('说明页四项事实')
print('  ① 矩阵不可行占比 64.9% → 非-1 格应为 607')
cnt = sum(1 for s in A for p in A[s] if isinstance(A[s], dict) and A[s][p] >= 0)
print('     实算非-1 格 =', cnt)
print('  ② 各场景矩阵层可行机型数 25/31/39/18/26/8/38（与性能门槛无关）')
print('  ③ 人工成本合计 2498 → col11 =', round(sum(r[10] for r in rows), 2),
      '| col18 =', round(sum(r[17] for r in rows), 2),
      '| col19 =', round(sum(r[18] for r in rows), 2))
print('  ④ 台数上限默认 3 台 → col16 值域', sorted({r[15] for r in rows}),
      '| col19 值域', min(r[18] for r in rows), '-', max(r[18] for r in rows))
print('  ⑤ 适配分阈值 0.3—2.0 → col17 值域', min(r[16] for r in rows), '-',
      max(r[16] for r in rows))
