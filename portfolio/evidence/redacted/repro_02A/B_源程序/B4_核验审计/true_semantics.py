# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""按正确列语义（c11=成本, c18=负载, c17=阈值x50, c16=自由度, c15=泛化, c14=精度）
重算门槛层，量化与论文现行口径的差异。只读，不写论文。"""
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
ph = [wp.cell(row=2, column=c).value for c in range(1, 19)]
pr = [[wp.cell(row=r, column=c).value for c in range(1, 19)]
      for r in range(3, 51)]
pr = [p for p in pr if p[0]]
# 产品库列（0-based）：4=自由度 5=负载 7=续航 8=精度 10=泛化 16=TRL 17=产能
prods = {p[0]: dict(dof=float(p[4]), load=float(p[5]), end=float(p[7]),
                    acc=float(p[8]), gen=float(p[10]), trl=float(p[16]),
                    cap=float(p[17]), cls=p[2]) for p in pr}

M = json.load(open(f'{ROOT}/data/matrix.json', encoding='utf-8'))
MAT, PIDS = M['mat'], M['pids']
LVL = {'R1': dict(ip=54, ex=0, trl=6), 'R2': dict(ip=55, ex=0, trl=6),
       'R3': dict(ip=65, ex=0, trl=7), 'R4': dict(ip=66, ex=1, trl=7),
       'R5': dict(ip=67, ex=1, trl=8)}
EXPL = {'R044', 'R045', 'R046', 'R047', 'R048'}
# 产品 IP 与防爆认证（col12 防护等级, col13 防爆）0-based 11,12
IPOF = {p[0]: p[11] for p in pr}
EXOF = {p[0]: p[12] for p in pr}


def iplv(s):
    try:
        return int(str(s).replace('IP', '').strip())
    except Exception:
        return 0


def run(load_boost_200=False, thr_x50=True):
    tot, empty, ps, scene = 0, [], [], {}
    for r in rows:
        sid, sc_name, lvl = r[0], r[1], r[9]
        lv = LVL.get(lvl, LVL['R1'])
        load_th = float(r[17])      # c18 负载
        dof_th = float(r[15])       # c16 自由度
        end_th = float(r[12])       # c13 续航
        acc_th = float(r[13])       # c14 精度
        gen_th = float(r[14])       # c15 泛化
        ad_th = float(r[16]) * 50 if thr_x50 else float(r[16])   # c17 阈值
        c = 0
        for pid in PIDS:
            sc = MAT.get(sid, {}).get(pid, -1)
            if sc is None or sc < 0 or sc < ad_th:
                continue
            p = prods[pid]
            load = 200.0 if (load_boost_200 and pid == 'R044') else p['load']
            if load < load_th or p['dof'] < dof_th or p['end'] < end_th:
                continue
            if p['acc'] > acc_th or p['gen'] < gen_th:
                continue
            if iplv(IPOF[pid]) < lv['ip'] or p['trl'] < lv['trl']:
                continue
            if lv['ex'] == 1 and str(EXOF[pid]) != '是':
                continue
            c += 1
        tot += c
        ps.append(c)
        scene.setdefault(sc_name, [0, 0])
        scene[sc_name][0] += 1
        scene[sc_name][1] += c
        if c == 0:
            empty.append(sid)
    return tot, empty, ps, scene


print('=' * 78)
print('A. 正确语义（c18=负载, c17=阈值x50）下：R044 负载 74.7 / 200 对比')
for b in (False, True):
    tot, empty, ps, scene = run(load_boost_200=b)
    print(f'  R044={"200" if b else "74.7":5s}  可行格 {tot:4d}/1728={tot/1728*100:5.1f}%  '
          f'空集 {len(empty):2d} 站 {empty}  单站中位 {int(np.median(ps))}')

print('\n' + '=' * 78)
print('B. 正确语义（R044=200）各场景门槛层可行机型数（去重）')
tot, empty, ps, scene = run(load_boost_200=True)
for s, (n, c) in scene.items():
    print(f'  {s:8s} 站数 {n:2d}  门槛层可行格合计 {c:4d}')

print('\n' + '=' * 78)
print('C. 论文现行口径 vs 正确语义：关键量对照')
q1 = json.load(open(f'{ROOT}/data/q1.json', encoding='utf-8'))
print('  论文现行（q1.json）：')
for d in q1['demand']:
    print(f"    {d['场景']:8s} 矩阵层 {d['可行机型_矩阵']:2d}  门槛层 {d['可行机型_门槛']:2d}  "
          f"收缩 {d['收缩率']*100:5.1f}%  GSI {d['GSI']:.4f}")
print('  正确语义：')
for d in sorted(q1['demand'], key=lambda z: -z['GSI']):
    pass

print('\n' + '=' * 78)
print('D. 正确语义下逐站门槛层可行数')
for r, c in zip(rows, run(load_boost_200=True)[2]):
    flag = '  ← 空集' if c == 0 else ''
    print(f'  {r[0]}  {str(r[1]):8s} 负载门槛{c if False else r[17]:4.0f}kg 可行{c:2d}{flag}')
