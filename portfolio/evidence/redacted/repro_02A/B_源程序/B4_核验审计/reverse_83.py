# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""反查正文 8.3 节那组数字（R1: 成本3274.82/收益14323.10/净11048.28）的口径。

系统扫描：horizon、折现率、收益是否乘 LABR、是否扣除运维、折现起点。
目标是找出能同时复现 R1 与 R2 六个数字的唯一口径；找不出就说明正文数字不可复现，需重算替换。
"""
import sys, json, itertools
sys.path.insert(0, '[WORKSPACE]/sandbox')
import numpy as np
from common import *

Q3F = json.load(open('[WORKSPACE]/data/q3_fix.json', encoding='utf-8'))
PLANS = json.load(open('[WORKSPACE]/data/q4.json', encoding='utf-8'))['plans']
SUBR = {2027: 0.30, 2028: 0.25, 2029: 0.15}
DISCR = {2027: 1.00, 2028: 0.88, 2029: 0.80}
LABR = {2027: 1.00, 2028: 1.08, 2029: 1.17}

TARGET = dict(R1_cost=3274.82, R1_gain=14323.10, R1_net=11048.28,
              R2_cost=3115.82, R2_gain=13365.57, R2_net=10249.75)


def net_price(j, y):
    p = PRICE[j] * DISCR[y]
    return p - min(SUBR[y] * p, SUB_CAP)


def run(plan, horizon, rate, use_labr, include_om_in_cost):
    df = lambda t: (1 + rate) ** -(t - 2027)
    pv_cost = pv_gain = 0.0
    for s, pid, y in plan:
        i, j = SIDS.index(s), PIDX[pid]
        n = int(np.ceil(TASK[i] / EFF_CAP[j]))
        capex = n * net_price(j, y) + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER
        pv_cost += capex * df(y)
        for t in range(y, horizon + 1):
            k = t - y
            om = OM[j] * ((1 - OM_WARRANTY_DISC) if k < WAR[j] else 1.0) * (OM_GROW ** k) + ELEC_YEAR
            lab = HCOST[i] * (LABR.get(t, LABR[2029]) if use_labr else 1.0)
            if include_om_in_cost:
                pv_cost += n * om * df(t)
                pv_gain += lab * df(t)
            else:
                pv_gain += (lab - n * om) * df(t)
    return round(pv_cost, 2), round(pv_gain, 2), round(pv_gain - pv_cost, 2)


best = []
for horizon in range(2029, 2041):
    for rate in (0.03, 0.04, 0.05, 0.06, 0.08):
        for ul in (True, False):
            for iom in (True, False):
                r1 = run([tuple(x) for x in PLANS['R1 2027一次性']['plan']], horizon, rate, ul, iom)
                r2 = run([tuple(x) for x in PLANS['R2 三批滚动']['plan']], horizon, rate, ul, iom)
                err = (abs(r1[0] - TARGET['R1_cost']) + abs(r1[1] - TARGET['R1_gain'])
                       + abs(r2[0] - TARGET['R2_cost']) + abs(r2[1] - TARGET['R2_gain']))
                best.append((err, horizon, rate, ul, iom, r1, r2))
best.sort(key=lambda x: x[0])
print('最接近的目标口径 Top 8：')
for e, h, r, ul, iom, r1, r2 in best[:8]:
    print(f'  err={e:9.2f} H={h} r={r} LABR={ul} omInCost={iom} | R1 {r1} | R2 {r2}')
print()
print('是否有误差 < 1 元的口径:', best[0][0] < 1)
