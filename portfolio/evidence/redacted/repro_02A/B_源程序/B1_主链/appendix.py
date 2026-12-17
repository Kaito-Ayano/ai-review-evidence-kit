# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""生成附录表 A-1（36 站缺口清单）、A-2（48 款完整得分）、A-3（推荐方案站点配置）。
所有数值直接取自定稿中间结果与 common.py 的口径，不手工抄写。"""
import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts):
    return _os.path.join(_ROOT, *parts)
import json, csv, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np
from common import *

BASE = _MWP('data')
Q1 = json.load(open(f'{BASE}/q1.json'))
Q2 = json.load(open(f'{BASE}/q2.json'))
Q3 = json.load(open(f'{BASE}/q3_fix.json'))

# 站点原始表
srow = {r['站点编号']: r for r in csv.DictReader(open(f'{BASE}/sites.csv', encoding='utf-8-sig'))}
prow = {r['产品编号']: r for r in csv.DictReader(open(f'{BASE}/products.csv', encoding='utf-8-sig'))}

# 矩阵层可行数（从 matrix.json 统计非 -1）
_M = json.load(open(f'{BASE}/matrix.json'))
MAT = _M['mat']
def matrix_feasible(sid):
    return int(sum(1 for v in MAT[sid].values() if v != -1))

# ---------- A-1 ----------
L = ['| 站点 | 场景 | 危级 | 任务量<br>(单/日) | 可替代<br>人力 | 人工成本<br>(万元/年) | 矩阵层<br>可行机型 | 门槛后<br>可行机型 | 需台数 | 台数<br>上限 | 松弛 | 最优机型 | 缺口类型 |',
     '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
gap = Q1['site_gap']
for g in sorted(gap, key=lambda x: x['站点']):
    sid = g['站点']
    s = srow[sid]
    L.append('| {} | {} | {} | {:.0f} | {} | {:.0f} | {} | {} | {} | {} | {} | {} | {} |'.format(
        sid, g['场景'], g['危险'], g['任务'], s.get('可替代人力', '—'), g['人工成本'],
        matrix_feasible(sid), g['可行机型'],
        g['需台数'] if g['需台数'] is not None else '—',
        g['台数上限'],
        g['台数松弛'] if g['台数松弛'] is not None else '—',
        g['最优机型'], g['缺口类型'] or '—'))
open(f'{BASE}/_a1_rows.txt', 'w').write('\n'.join(L))

# ---------- A-2 ----------
L2 = ['| 排名 | 产品 | 型号 | 类别 | 分层 | **得分** | 单价<br>(万) | 年运维<br>(万) | 质保<br>(年) | 自由度 | 负载<br>(kg) | 续航<br>(h) | 精度<br>(mm) | 泛化 | 适配分 | 可达率 | TRL |',
      '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
for r in sorted(Q2['topsis'], key=lambda x: -x['得分']):
    L2.append('| {} | {} | {} | {} | {} | {:.4f} | {} | {} | {:.0f} | {:.0f} | {:.1f} | {:.1f} | {:.2f} | {:.0f} | {:.2f} | {:.3f} | {} |'.format(
        r['排名'], r['产品'], r['型号'], r['类别'], r['分层'], r['得分'], r['单价'], r['年运维'],
        r['质保'], r['自由度'], r['负载'], r['续航'], r['精度'], r['泛化'], r['适配'], r['可达率'], r['TRL']))
open(f'{BASE}/_a2_rows.txt', 'w').write('\n'.join(L2))

# ---------- A-3 ----------
rec = Q3['recommend']
plan = rec['方案']
L3 = ['| 站点 | 场景类别 | 站点名称 | 机型 | 型号 | 台数 | 单台有效产能<br>(单/日) | 站点任务量<br>(单/日) | 产能利用率 |',
      '|---|---|---|---|---|---|---|---|---|']
for sid in sorted(plan.keys()):
    j = plan[sid]
    s = srow[sid]
    p = prow[j]
    kap = float(p['单台日均产能(单/日)']) * K_CAP
    T = float(s['日均任务量'])
    n = int(np.ceil(T / kap))
    L3.append('| {} | {} | {} | {} | {} | {} | {:.1f} | {:.0f} | {:.1%} |'.format(
        sid, s['场景类别'], s['站点名称'], j, p['产品型号'], n, kap, T, T / (n * kap)))
open(f'{BASE}/_a3_rows.txt', 'w').write('\n'.join(L3))

print('A1', len(L)-2, 'A2', len(L2)-2, 'A3', len(L3)-2)
print('total units', sum(int(x.split('|')[6]) for x in L3[2:]))
print(open(f'{BASE}/_a1_rows.txt').read()[:400])
print('---')
print(open(f'{BASE}/_a3_rows.txt').read()[:400])
