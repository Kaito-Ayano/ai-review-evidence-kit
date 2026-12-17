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

d = json.load(open('[WORKSPACE]/data/_deprecated/q3.json'))  # 已归档
REC = d['recommend']; CAPS = d['scene_cap']
print('REC cov', REC['覆盖率'], 'scene', REC['场景覆盖率'])

FEAS_LIST = [list(np.where(FEAS3[i])[0]) for i in range(N_S)]
SCENE_IDX = {sc: [i for i in range(N_S) if SCENE[i] == sc] for sc in SCENES}

NET = PRICE - np.minimum(SUB[2027] * PRICE, SUB_CAP)
OM_Y1 = OM * (1 - OM_WARRANTY_DISC) + ELEC_YEAR
NPV = np.array([0.0] * N_P)
for j in range(N_P):
    pv = NET[j]
    for y in range(1, LIFE + 1):
        o = OM[j] * ((1 - OM_WARRANTY_DISC) if y <= WAR[j] else 1.0) * (OM_GROW ** (y - 1))
        pv += (o + ELEC_YEAR) / (1 + RATE) ** y
    pv -= SALVAGE * PRICE[j] / (1 + RATE) ** LIFE
    NPV[j] = pv

C = {}; NU = {}
for i in range(N_S):
    for j in FEAS_LIST[i]:
        n = int(np.ceil(TASK[i] / EFF_CAP[j])); NU[(i, j)] = n
        C[(i, j)] = n * NPV[j] + n * OM_Y1[j] + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER

# 检查推荐解是否满足全部约束
ch = REC['方案']
tc = 0; nm = 0; oc = 0; rows = {}
for i in range(N_S):
    if SIDS[i] in ch:
        j = PIDX[ch[SIDS[i]]]; n = NU[(i, j)]
        tc += C[(i, j)]; nm += n * OM_Y1[j]; oc += TASK[i]
print('cost %.1f om1 %.1f cov %.6f' % (tc, nm, oc / TASK.sum()))
for s in SCENES:
    st = TASK[SCENE_IDX[s]].sum()
    r = sum(TASK[i] for i in SCENE_IDX[s] if SIDS[i] in ch) / st
    print('  %s %.4f (cap %.4f)' % (s, r, CAPS[s]))
