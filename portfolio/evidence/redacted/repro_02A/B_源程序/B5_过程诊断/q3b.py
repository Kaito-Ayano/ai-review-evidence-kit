# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""问题三修订：在“分场景覆盖率下限”约束下重建 MILP 精确前沿，并据此重出推荐方案
（原推荐解来自 NSGA-II 前沿筛选，被 MILP 同覆盖率水平解压制，属于非有效解，必须替换）"""
import sys, json
sys.path.insert(0, '[WORKSPACE]/sandbox')
import numpy as np
from common import *
from scipy.optimize import milp, LinearConstraint, Bounds

Q3 = json.load(open('[WORKSPACE]/data/_deprecated/q3.json'))  # 已归档，历史脚本仅供追溯
OUT = {}
FEAS_LIST = [list(np.where(FEAS3[i])[0]) for i in range(N_S)]
SCENE_IDX = {sc: [i for i in range(N_S) if SCENE[i] == sc] for sc in SCENES}
HIGH_RISK = [i for i in range(N_S) if DANGER[i] in ('R4', 'R5')]
TOT = float(TASK.sum())
SCENE_CAP = {s: float(sum(TASK[i] for i in SCENE_IDX[s] if FEAS_LIST[i])) / float(TASK[SCENE_IDX[s]].sum())
             for s in SCENES}
INFEAS_SC = [s for s in SCENES if SCENE_CAP[s] < COVER_MIN - 1e-9]
print('场景可达上限:', {k: round(v, 4) for k, v in SCENE_CAP.items()}, '不可达:', INFEAS_SC)

# 成本口径沿用 q3
NET = PRICE - np.minimum(SUB[2027] * PRICE, SUB_CAP)
OM_Y1 = OM * (1 - OM_WARRANTY_DISC) + ELEC_YEAR
NPV = np.zeros(N_P)
for j in range(N_P):
    pv = NET[j]
    for y in range(1, LIFE + 1):
        o = OM[j] * ((1 - OM_WARRANTY_DISC) if y <= WAR[j] else 1.0) * (OM_GROW ** (y - 1))
        pv += (o + ELEC_YEAR) / (1 + RATE) ** y
    pv -= SALVAGE * PRICE[j] / (1 + RATE) ** LIFE
    NPV[j] = pv
C, NU, PUR = {}, {}, {}
for i in range(N_S):
    for j in FEAS_LIST[i]:
        n = int(np.ceil(TASK[i] / EFF_CAP[j])); NU[(i, j)] = n
        C[(i, j)] = n * NPV[j] + n * OM_Y1[j] + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER
        PUR[(i, j)] = n * NET[j]

idx = []; n = 0
for i in range(N_S):
    idx.append(list(range(n, n + len(FEAS_LIST[i])))); n += len(FEAS_LIST[i])
NZ = n; IU, IV = NZ, NZ + 1; NV = NZ + 2


def solve(cov_floor, delta=1.0, scene_floor=COVER_MIN, w_qual=0.0, tlimit=240):
    rows, lb, ub = [], [], []
    add = lambda r, lo, hi: (rows.append(r), lb.append(lo), ub.append(hi))
    for i in range(N_S):
        r = np.zeros(NV)
        for k in idx[i]: r[k] = 1
        add(r, 0, 1)
    r = np.zeros(NV)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): r[idx[i][k]] = C[(i, j)]
    add(r, -np.inf, BUDGET_TOTAL)
    r = np.zeros(NV)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): r[idx[i][k]] = NU[(i, j)] * OM_Y1[j]
    add(r, -np.inf, OM_Y1_CAP)
    r = np.zeros(NV)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): r[idx[i][k]] = TASK[i] / TOT
    add(r, cov_floor, np.inf)
    for s in SCENES:                                   # 分场景下限
        st = float(TASK[SCENE_IDX[s]].sum()); fl = min(scene_floor, SCENE_CAP[s])
        r = np.zeros(NV)
        for i in SCENE_IDX[s]:
            for k, j in enumerate(FEAS_LIST[i]): r[idx[i][k]] = TASK[i] / st
        add(r, fl, np.inf)
    for s in SCENES:                                   # u>=r_s, v<=r_s
        st = float(TASK[SCENE_IDX[s]].sum())
        r2 = np.zeros(NV)
        for i in SCENE_IDX[s]:
            for k, j in enumerate(FEAS_LIST[i]): r2[idx[i][k]] = TASK[i] / st
        r2[IU] = -1.0; add(r2, -np.inf, 0)
        r3 = np.zeros(NV)
        for i in SCENE_IDX[s]:
            for k, j in enumerate(FEAS_LIST[i]): r3[idx[i][k]] = -TASK[i] / st
        r3[IV] = 1.0; add(r3, -np.inf, 0)
    r = np.zeros(NV); r[IU] = 1.0; r[IV] = -1.0; add(r, -np.inf, delta)
    c = np.zeros(NV)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]):
            c[idx[i][k]] = C[(i, j)] / 1e4 - w_qual * (A[i, j] * TASK[i]) / (90.0 * TOT)
    res = milp(c=c, constraints=LinearConstraint(np.array(rows), lb, ub),
               integrality=np.concatenate([np.ones(NZ), [0, 0]]),
               bounds=Bounds(np.zeros(NV), np.concatenate([np.ones(NZ), [1.0, 1.0]])),
               options=dict(time_limit=tlimit, mip_rel_gap=1e-4, presolve=True))
    if res.x is None: return None
    a = [None] * N_S
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]):
            if res.x[idx[i][k]] > 0.5: a[i] = j; break
    return a


def evaluate(assign):
    cost = ct = labor = hcost = adapt = 0.0; nun = 0; chosen = {}; sc = {s: 0.0 for s in SCENES}
    for i in range(N_S):
        j = assign[i]
        if j is None: continue
        n = NU[(i, j)]; nun += n; chosen[SIDS[i]] = PIDS[j]
        cost += C[(i, j)]; ct += TASK[i]; labor += LABOR[i]; hcost += HCOST[i]
        adapt += A[i, j] * TASK[i]; sc[SCENE[i]] += TASK[i]
    rates = {s: sc[s] / float(TASK[SCENE_IDX[s]].sum()) for s in SCENES}
    return dict(经济成本=round(cost, 2), 覆盖率=round(ct / TOT, 6), 覆盖任务=round(ct, 1),
                替代人力=round(labor, 1), 节省人工成本=round(hcost, 2),
                适配质量=round(adapt / max(ct, 1e-9), 4), 台数=nun, 覆盖站数=len(chosen),
                覆盖极差=round(max(rates.values()) - min(rates.values()), 4),
                场景覆盖率={s: round(v, 4) for s, v in rates.items()},
                高危覆盖=round(float(np.mean([1.0 if SIDS[i] in chosen else 0.0 for i in HIGH_RISK])), 4),
                采购现金=round(sum(PUR[(i, assign[i])] for i in range(N_S) if assign[i] is not None), 2),
                首年运维=round(sum(NU[(i, assign[i])] * OM_Y1[assign[i]] for i in range(N_S) if assign[i] is not None), 2),
                方案=chosen)


print('\n=== 带分场景下限的 MILP 精确前沿 ===')
front = []
grid = [0.80, 0.85, 0.88, 0.90, 0.92, 0.94, 0.95, 0.955, 0.96, 0.965, 0.97, Q3['maxcov'] - 1e-9]
for d in grid:
    a = solve(d)
    if a is None:
        print(f'  δ≥{d:.2%}: 不可行'); continue
    ev = evaluate(a); ev['cover_floor'] = d; front.append(ev)
    print(f"  δ≥{d:>7.2%}: 成本{ev['经济成本']:>8.1f} 实覆盖{ev['覆盖率']:>7.2%} 极差{ev['覆盖极差']:.3f} "
          f"适配{ev['适配质量']:>5.2f} 台{ev['台数']:>2} 站{ev['覆盖站数']:>2} 人力{ev['替代人力']:>4.0f}")

# 有效性检验：按覆盖率递增，成本必须严格递增
front.sort(key=lambda x: x['覆盖率'])
eff = []
for x in front:
    if eff and x['覆盖率'] <= eff[-1]['覆盖率'] + 1e-9:
        if x['经济成本'] < eff[-1]['经济成本']: eff[-1] = x
        continue
    eff.append(x)
print(f'\n前沿 {len(front)} 点 → 非支配 {len(eff)} 点')

# TOPSIS 折中（成本↓ 覆盖↑ 极差↓ 适配↑）
M = np.array([[x['经济成本'], -x['覆盖率'], x['覆盖极差'], -x['适配质量']] for x in eff])
Mn = (M - M.min(0)) / np.maximum(M.max(0) - M.min(0), 1e-12)
dp = np.sqrt((Mn ** 2).sum(1)); dn = np.sqrt(((Mn - 1) ** 2).sum(1))
Cw = dn / (dp + dn)
best = int(np.argmax(Cw))
print('\nTOPSIS 折中得分:', [(round(eff[i]['覆盖率'], 4), round(eff[i]['经济成本'], 1), round(Cw[i], 4)) for i in range(len(eff))])
R = eff[best]
print(f"\n=== 新推荐方案 ===\n  成本{R['经济成本']:.1f} 覆盖{R['覆盖率']:.2%} 台{R['台数']} 站{R['覆盖站数']} "
      f"人力{R['替代人力']:.0f} 省人工{R['节省人工成本']:.0f} 适配{R['适配质量']:.2f} 极差{R['覆盖极差']:.3f}")
print('  场景:', R['场景覆盖率'])
print('  未覆盖:', [s for s in SIDS if s not in R['方案']])

OUT['front'] = eff
OUT['recommend'] = R
OUT['scene_cap'] = {k: round(v, 4) for k, v in SCENE_CAP.items()}
OUT['infeasible_scenes'] = INFEAS_SC
OUT['topsis_score'] = [dict(覆盖率=eff[i]['覆盖率'], 成本=eff[i]['经济成本'], score=round(float(Cw[i]), 4)) for i in range(len(eff))]

# 放宽门槛的兜底方案（对 S008/S030）
FALLBACK = Q3['fallback']
r2 = evaluate([PIDX[FALLBACK[SIDS[i]]] if (not FEAS_LIST[i]) else R['方案'].get(SIDS[i]) and PIDX[R['方案'][SIDS[i]]] or None
               for i in range(N_S)])
print(f"\n  兜底补齐：成本{r2['经济成本']:.1f} 覆盖{r2['覆盖率']:.2%} 站{r2['覆盖站数']} 场景{r2['场景覆盖率']}")
OUT['recommend_relaxed'] = r2
json.dump(OUT, open('[WORKSPACE]/data/q3_fix.json', 'w'), ensure_ascii=False, indent=1)
print('\nQ3-fix done')
