# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
import sys, json
sys.path.insert(0, '[WORKSPACE]/sandbox')
import numpy as np
from common import *
from scipy.optimize import milp, LinearConstraint, Bounds

NET_PRICE = PRICE - np.minimum(SUB[2027] * PRICE, SUB_CAP)
OM_Y1 = OM * (1 - OM_WARRANTY_DISC) + ELEC_YEAR
def life_npv_unit(j):
    pv = NET_PRICE[j]
    for y in range(1, LIFE + 1):
        om = OM[j] * ((1 - OM_WARRANTY_DISC) if y <= WAR[j] else 1.0) * (OM_GROW ** (y - 1))
        pv += (om + ELEC_YEAR) / (1 + RATE) ** y
    pv -= SALVAGE * PRICE[j] / (1 + RATE) ** LIFE
    return pv
NPV = np.array([life_npv_unit(j) for j in range(N_P)])
FEAS_LIST = [list(np.where(FEAS3[i])[0]) for i in range(N_S)]
def units(i, j): return int(np.ceil(TASK[i] / EFF_CAP[j]))

print('单站最低成本合计:')
tot = 0
for i in range(N_S):
    if not FEAS_LIST[i]: 
        print(f'  {SIDS[i]} 空集'); continue
    best = min((units(i,j)*NPV[j] + units(i,j)*OM_Y1[j] + SITE_RETRO + np.ceil(units(i,j)/3)*CHARGER, j) for j in FEAS_LIST[i])
    tot += best[0]
print('  可行34站最低成本合计 %.1f 万元' % tot)

# 应急救援 4 站详情
print('\n应急救援场景:')
for i in [i for i in range(N_S) if SCENE[i]=='应急救援']:
    print(f'  {SIDS[i]} {DANGER[i]} 任务{TASK[i]} 可行{[PIDS[j] for j in FEAS_LIST[i]]}')
    for j in FEAS_LIST[i]:
        print(f'     {PIDS[j]} 产能{EFF_CAP[j]:.0f} 需{units(i,j)}台 单价{PRICE[j]:.1f} NPV{NPV[j]:.1f}')
    print(f'     场景任务合计 {sum(TASK[k] for k in range(N_S) if SCENE[k]=="应急救援")}')

print('\n各场景任务与单台最大有效产能:')
for sc in SCENES:
    idx=[i for i in range(N_S) if SCENE[i]==sc]
    print(f'  {sc}: 任务{TASK[idx].sum():.0f}, 站{len(idx)}')
