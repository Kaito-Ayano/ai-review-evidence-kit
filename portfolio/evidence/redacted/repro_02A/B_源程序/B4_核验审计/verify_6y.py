# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""校验正文 8.3 节滚动采购的"六年期（2027—2032）"口径数字，并与 q4.json 的八年期对照。

用途：
1) 验证 成本现值 3274.82 / 收益现值 14323.10 / 净收益现值 11048.28 能否复现；
2) 验证 R2 的 3115.82 / 13365.57 / 10249.75 与差额 -159.00 / -957.53 / -798.53；
3) 若复现，则把六年期结果写入 data/_deprecated/q4_6y.json（废弃口径，仅供追溯）。
"""
import sys, json
sys.path.insert(0, '[WORKSPACE]/sandbox')
import numpy as np
from common import *

Q3F = json.load(open('[WORKSPACE]/data/q3_fix.json', encoding='utf-8'))
REC = Q3F['recommend']
PLANS = json.load(open('[WORKSPACE]/data/q4.json', encoding='utf-8'))['plans']

FEAS_LIST = [list(np.where(FEAS3[i])[0]) for i in range(N_S)]
SUBR = {2027: 0.30, 2028: 0.25, 2029: 0.15}
DISCR = {2027: 1.00, 2028: 0.88, 2029: 0.80}
LABR = {2027: 1.00, 2028: 1.08, 2029: 1.17}
df = lambda t: (1 + RATE) ** -(t - 2027)


def net_price(j, y):
    p = PRICE[j] * DISCR[y]
    return p - min(SUBR[y] * p, SUB_CAP)


def decompose(plan, horizon):
    """把净现值拆成 成本现值 / 收益现值。horizon 为最后一年（含）。"""
    pv_cost = pv_gain = 0.0
    for s, pid, y in plan:
        i, j = SIDS.index(s), PIDX[pid]
        n = int(np.ceil(TASK[i] / EFF_CAP[j]))
        capex = n * net_price(j, y) + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER
        pv_cost += capex * df(y)
        for t in range(y, horizon + 1):
            k = t - y
            om = OM[j] * ((1 - OM_WARRANTY_DISC) if k < WAR[j] else 1.0) * (OM_GROW ** k) + ELEC_YEAR
            pv_cost += n * om * df(t)
            pv_gain += HCOST[i] * LABR.get(t, LABR[2029]) * df(t)
    return pv_cost, pv_gain


print('=' * 70)
print('六年期（2027—2032） vs 八年期（2027—2034）')
print('=' * 70)
out = {}
for nm, p in PLANS.items():
    plan = [tuple(x) for x in p['plan']]
    for H in (2032, 2034):
        c, g = decompose(plan, H)
        print(f'{nm:14s} H={H}: 成本现值 {c:9.2f}  收益现值 {g:10.2f}  净收益现值 {g-c:10.2f}')
        out.setdefault(nm, {})[str(H)] = dict(成本现值=round(c, 2), 收益现值=round(g, 2),
                                              净收益现值=round(g - c, 2))

print()
print('--- 与正文对照（六年期）---')
r1, r2, r3 = out['R1 2027一次性']['2032'], out['R2 三批滚动']['2032'], out['R3 逐站最优年']['2032']
print('R1 净收益现值', r1['净收益现值'], ' 正文 11048.28 →', abs(r1['净收益现值'] - 11048.28) < 1)
print('R1 成本现值  ', r1['成本现值'], ' 正文 3274.82 →', abs(r1['成本现值'] - 3274.82) < 1)
print('R1 收益现值  ', r1['收益现值'], ' 正文 14323.10 →', abs(r1['收益现值'] - 14323.10) < 1)
print('R2 净收益现值', r2['净收益现值'], ' 正文 10249.75 →', abs(r2['净收益现值'] - 10249.75) < 1)
print('R2 成本现值  ', r2['成本现值'], ' 正文 3115.82 →', abs(r2['成本现值'] - 3115.82) < 1)
print('R2 收益现值  ', r2['收益现值'], ' 正文 13365.57 →', abs(r2['收益现值'] - 13365.57) < 1)
dc = r2['成本现值'] - r1['成本现值']
dg = r2['收益现值'] - r1['收益现值']
dn = r2['净收益现值'] - r1['净收益现值']
print(f'差额 成本 {dc:.2f}（正文 -159.00） 收益 {dg:.2f}（正文 -957.53） 净 {dn:.2f}（正文 -798.53）')
print('R3 与 R1 相同:', abs(r3['净收益现值'] - r1['净收益现值']) < 0.01)

print()
print('--- 八年期对照（q4.json plans 的 净现值）---')
for nm in PLANS:
    print(f"{nm:14s} q4.json 净现值 {PLANS[nm]['净现值']:10.2f}  vs 本次八年期 {out[nm]['2034']['净收益现值']:10.2f}")

json.dump(out, open('[WORKSPACE]/data/_deprecated/q4_6y.json', 'w'), ensure_ascii=False, indent=1)
print('\n已写入 data/_deprecated/q4_6y.json（废弃口径，仅供追溯）')
