# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""穷举列语义假设，找出唯一同时满足【说明页4项事实 + 主办方3条说明 + 问题可解】的读法。"""
import itertools
import json

import numpy as np
from openpyxl import load_workbook

ROOT = '[WORKSPACE]'
wb = load_workbook(f'{ROOT}/附件.xlsx', data_only=True)
ws = wb['02-附件2站点需求']
rows = [[ws.cell(row=r, column=c).value for c in range(1, 21)]
        for r in range(3, ws.max_row + 1)]
rows = [r for r in rows if r[0]]

wp = wb['01-附件1产品库']
pr = [[wp.cell(row=r, column=c).value for c in range(1, 19)]
      for r in range(3, 51)]
pr = [p for p in pr if p[0]]
prods = {p[0]: dict(dof=float(p[4]), load=float(p[5]), end=float(p[7]),
                    acc=float(p[8]), gen=float(p[10]), trl=float(p[16]),
                    cap=float(p[17])) for p in pr}
IPOF = {p[0]: p[11] for p in pr}
EXOF = {p[0]: p[12] for p in pr}
M = json.load(open(f'{ROOT}/data/matrix.json', encoding='utf-8'))
MAT, PIDS = M['mat'], M['pids']
LVL = {'R1': (54, 0, 6), 'R2': (55, 0, 6), 'R3': (65, 0, 7),
       'R4': (66, 1, 7), 'R5': (67, 1, 8)}


def iplv(s):
    try:
        return int(str(s).replace('IP', '').strip())
    except Exception:
        return 0


# 附件2 各数值列（1-based → 0-based）
NUMCOLS = {c: c - 1 for c in range(11, 20)}
RANGE = {}
for c in range(11, 20):
    v = [r[c - 1] for r in rows if isinstance(r[c - 1], (int, float))]
    if not v:
        continue
    RANGE[c] = (min(v), max(v), sum(v))


def evaluate(load_c, dof_c, end_c, acc_c, gen_c, thr_c, cap_c, r044_200=True):
    tot, empty, ps = 0, [], []
    for r in rows:
        lvl = r[9]
        ip, ex, trl = LVL.get(lvl, LVL['R1'])
        lt, dt, et = r[load_c - 1], r[dof_c - 1], r[end_c - 1]
        at, gt = r[acc_c - 1], r[gen_c - 1]
        tt = r[thr_c - 1]
        c = 0
        for pid in PIDS:
            sc = MAT.get(r[0], {}).get(pid, -1)
            if sc is None or sc < 0 or sc < tt:
                continue
            p = prods[pid]
            load = 200.0 if (r044_200 and pid == 'R044') else p['load']
            if load < lt or p['dof'] < dt or p['end'] < et:
                continue
            if p['acc'] > at or p['gen'] < gt:
                continue
            if iplv(IPOF[pid]) < ip or p['trl'] < trl:
                continue
            if ex == 1 and str(EXOF[pid]) != '是':
                continue
            c += 1
        tot += c
        ps.append(c)
        if c == 0:
            empty.append(r[0])
    return tot, empty, ps


print('=' * 80)
print('附件2 c11—c19 值域与合计（1-based）')
for c in range(11, 20):
    if c not in RANGE:
        print(f'  c{c}  <文本列，跳过>'); continue
    lo, hi, s = RANGE[c]
    print(f'  c{c}  {lo:8.2f} - {hi:7.2f}  sum={s:8.1f}  表头={str(ws.cell(row=2,column=c).value).replace(chr(10),"")}')

print('\n' + '=' * 80)
print('说明页锁：人工成本合计 2498 / 任务 2467 / 人力 240 / 台数默认3 / 阈值0.3-2.0')
print('  → 精确匹配 2498 的列：', [c for c in RANGE if abs(RANGE[c][2] - 2498) < 0.5])
print('  → 值域落在 0.3—2.0 的列：', [c for c in RANGE if RANGE[c][1] <= 2.0 + 1e-9])
print('  → 值域落在 5—10 的列（台数上限 3 的邻域）：',
      [c for c in RANGE if 3 <= RANGE[c][0] and RANGE[c][1] <= 10])
print('  → 值域 <= 产品最大负载 74.7 的列：', [c for c in RANGE if RANGE[c][1] <= 74.7])

print('\n' + '=' * 80)
print('穷举：负载列 × 阈值列（阈值=矩阵分直接比），R044=200，找空集最少且合计对得上的')
best = []
# 负载候选：值域合理的列；自由度/续航/精度/泛化按固定语义
FIX = dict(dof_c=16, end_c=13, acc_c=14, gen_c=15)   # 自由度5-10 续航2-4 精度4-30 泛化14-20
for load_c in (11, 14, 19):
    for thr_c in (17, 19):
        if thr_c == load_c:
            continue
        for cap_c in (16, 19):
            tot, empty, ps = evaluate(load_c, FIX['dof_c'], FIX['end_c'],
                                      FIX['acc_c'], FIX['gen_c'], thr_c, cap_c)
            best.append((len(empty), tot, load_c, thr_c, empty[:6]))
for e, t, lc, tc, ex in sorted(best):
    print(f'  负载=c{lc:02d} 阈值=c{tc:02d}×1  可行{t:4d} 空集{e:2d} 例{ex}')

print('\n' + '=' * 80)
print('阈值 ×50 口径下（c17×50 = 15—80 分）')
for load_c in (11, 14, 19):
    tot, empty, ps = evaluate(load_c, 16, 13, 14, 15, thr_c=17, cap_c=16)
    # 注意：evaluate 中 tt 直接比较，x50 需另算
print('  单独实现 x50：见下')
for load_c in (11, 14, 19):
    tot, empty, ps = 0, [], []
    for r in rows:
        ip, ex, trl = LVL.get(r[9], LVL['R1'])
        lt, dt, et = r[load_c - 1], r[15], r[12]
        at, gt = r[13], r[14]
        tt = float(r[16]) * 50
        c = 0
        for pid in PIDS:
            sc = MAT.get(r[0], {}).get(pid, -1)
            if sc is None or sc < 0 or sc < tt:
                continue
            p = prods[pid]
            load = 200.0 if pid == 'R044' else p['load']
            if load < lt or p['dof'] < dt or p['end'] < et:
                continue
            if p['acc'] > at or p['gen'] < gt:
                continue
            if iplv(IPOF[pid]) < ip or p['trl'] < trl:
                continue
            if ex == 1 and str(EXOF[pid]) != '是':
                continue
            c += 1
        tot += c
        ps.append(c)
        if c == 0:
            empty.append(r[0])
    print(f'  负载=c{load_c:02d} 阈值=c17×50  可行{tot:4d} ({tot/1728*100:5.1f}%) '
          f'空集{len(empty):2d} 站{empty[:5]} 中位{int(np.median(ps))}')
