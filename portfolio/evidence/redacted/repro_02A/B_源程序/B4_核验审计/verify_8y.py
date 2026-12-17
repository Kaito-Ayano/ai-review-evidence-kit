# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""按可复现的八年期口径（2027—2034，与 q4.py 一致）补算 8.3 节所需的辅助数字：
- R2 在 2027 年当年实现的收益现值（用于框 8-1）
- 各方案的覆盖率时间线
"""
import sys, json
sys.path.insert(0, '[WORKSPACE]/sandbox')
import numpy as np
from common import *

PLANS = json.load(open('[WORKSPACE]/data/q4.json', encoding='utf-8'))['plans']
SUBR = {2027: 0.30, 2028: 0.25, 2029: 0.15}
DISCR = {2027: 1.00, 2028: 0.88, 2029: 0.80}
LABR = {2027: 1.00, 2028: 1.08, 2029: 1.17}
df = lambda t: (1 + RATE) ** -(t - 2027)
H = 2034


def net_price(j, y):
    p = PRICE[j] * DISCR[y]
    return p - min(SUBR[y] * p, SUB_CAP)


def decompose(plan):
    cost = gain = 0.0
    gain_by_year = {y: 0.0 for y in (2027, 2028, 2029)}
    for s, pid, y in plan:
        i, j = SIDS.index(s), PIDX[pid]
        n = int(np.ceil(TASK[i] / EFF_CAP[j]))
        cost += (n * net_price(j, y) + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER) * df(y)
        for t in range(y, H + 1):
            k = t - y
            om = OM[j] * ((1 - OM_WARRANTY_DISC) if k < WAR[j] else 1.0) * (OM_GROW ** k) + ELEC_YEAR
            cost += n * om * df(t)
            g = HCOST[i] * LABR.get(t, LABR[2029]) * df(t)
            gain += g
            if t == 2027:
                gain_by_year[2027] += g
    return cost, gain, gain_by_year


print('八年期（2027—2034, r=%.2f）' % RATE)
res = {}
for nm, p in PLANS.items():
    plan = [tuple(x) for x in p['plan']]
    c, g, gy = decompose(plan)
    res[nm] = dict(成本现值=round(c, 2), 收益现值=round(g, 2), 净收益现值=round(g - c, 2),
                   _2027收益=round(gy[2027], 2))
    print(f'{nm:14s} 成本 {c:9.2f} 收益 {g:10.2f} 净 {g-c:10.2f} | 2027当年收益 {gy[2027]:9.2f}')
    print('   覆盖率时间线:', [(x['year'], f"{x['覆盖率']:.2%}") for x in p['覆盖率时间线']])

r1, r2 = res['R1 2027一次性'], res['R2 三批滚动']
print()
print('差额 R2-R1: 成本 %.2f 收益 %.2f 净 %.2f' % (r2['成本现值'] - r1['成本现值'],
                                                r2['收益现值'] - r1['收益现值'],
                                                r2['净收益现值'] - r1['净收益现值']))
print('R1 2027 收益占其收益现值比重 %.2f%%' % (100 * r1['_2027收益'] / r1['收益现值']))
print('R2 2027 收益占 R1 2027 收益比重 %.2f%%' % (100 * r2['_2027收益'] / r1['_2027收益']))
res['_差额'] = dict(成本=round(r2['成本现值'] - r1['成本现值'], 2),
                   收益=round(r2['收益现值'] - r1['收益现值'], 2),
                   净=round(r2['净收益现值'] - r1['净收益现值'], 2))
json.dump(res, open('[WORKSPACE]/data/q4_8y.json', 'w'), ensure_ascii=False, indent=1)
print('\n写入 data/q4_8y.json')
