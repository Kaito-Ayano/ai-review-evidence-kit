# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""问题三定稿：主模型 = 附件4 的 85% 分场景软约束（客观不可达场景按可达上限）
   产出：精确有效前沿 + 膝点/TOPSIS 双准则推荐 + 民生敏感场景全覆盖变体 + 兜底补齐方案"""
import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts):
    return _os.path.join(_ROOT, *parts)
import sys, json
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np
from common import *
from scipy.optimize import milp, LinearConstraint, Bounds

CONST = json.load(open(_MWP('data', '_constants.json')))  # 原读 q3.json，其推荐解已推翻；仅需 maxcov/fallback 两常量
OUT = {}
FEAS_LIST = [list(np.where(FEAS3[i])[0]) for i in range(N_S)]
SCENE_IDX = {sc: [i for i in range(N_S) if SCENE[i] == sc] for sc in SCENES}
HIGH_RISK = [i for i in range(N_S) if DANGER[i] in ('R4', 'R5')]
TOT = float(TASK.sum())
SCENE_CAP = {s: float(sum(TASK[i] for i in SCENE_IDX[s] if FEAS_LIST[i])) / float(TASK[SCENE_IDX[s]].sum()) for s in SCENES}
INFEAS_SC = [s for s in SCENES if SCENE_CAP[s] < COVER_MIN - 1e-9]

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


def solve(cov_floor, delta=1.0, scene_floor=COVER_MIN, sens_floor=None, tlimit=300):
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
    for s in SCENES:
        st = float(TASK[SCENE_IDX[s]].sum())
        base = scene_floor if sens_floor is None or s not in sens_floor else sens_floor[s]
        fl = min(base, SCENE_CAP[s])
        r = np.zeros(NV)
        for i in SCENE_IDX[s]:
            for k, j in enumerate(FEAS_LIST[i]): r[idx[i][k]] = TASK[i] / st
        add(r, fl, np.inf)
    for s in SCENES:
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
        for k, j in enumerate(FEAS_LIST[i]): c[idx[i][k]] = C[(i, j)] / 1e4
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
                场景覆盖率={s: round(float(v), 4) for s, v in rates.items()},
                高危覆盖=round(float(np.mean([1.0 if SIDS[i] in chosen else 0.0 for i in HIGH_RISK])), 4),
                采购现金=round(sum(PUR[(i, assign[i])] for i in range(N_S) if assign[i] is not None), 2),
                首年运维=round(sum(NU[(i, assign[i])] * OM_Y1[assign[i]] for i in range(N_S) if assign[i] is not None), 2),
                方案=chosen)


def efficient(front):
    """同成本取最高覆盖；覆盖率递增时成本须严格递增"""
    front = sorted(front, key=lambda x: (x['经济成本'], -x['覆盖率']))
    out = []
    for x in front:
        if out and abs(x['经济成本'] - out[-1]['经济成本']) < 1e-6:
            if x['覆盖率'] > out[-1]['覆盖率']: out[-1] = x
            continue
        if out and x['覆盖率'] <= out[-1]['覆盖率'] + 1e-9: continue
        out.append(x)
    return out


def knee_point(eff):
    cov = np.array([x['覆盖率'] for x in eff]); cst = np.array([x['经济成本'] for x in eff])
    if len(eff) < 3: return 0
    cx = (cov - cov.min()) / (cov.max() - cov.min()); cy = (cst - cst.min()) / max(cst.max() - cst.min(), 1e-12)
    p1 = np.array([cx[0], cy[0]]); p2 = np.array([cx[-1], cy[-1]])
    v = p2 - p1; w = np.stack([cx, cy]).T - p1
    dist = np.abs(v[0] * w[:, 1] - v[1] * w[:, 0]) / np.linalg.norm(v)
    return int(np.argmax(dist))


def topsis_pick(eff):
    M = np.array([[x['经济成本'], -x['覆盖率'], x['覆盖极差'], -x['适配质量']] for x in eff])
    Mn = (M - M.min(0)) / np.maximum(M.max(0) - M.min(0), 1e-12)
    dp = np.sqrt((Mn ** 2).sum(1)); dn = np.sqrt(((Mn - 1) ** 2).sum(1))
    Cw = dn / (dp + dn)
    return int(np.argmax(Cw)), Cw


GRID = [0.85, 0.87, 0.88, 0.90, 0.92, 0.94, 0.95, 0.96, 0.97, CONST['maxcov'] - 1e-9]
print('=== 主模型前沿（各场景 ≥85%，政务接待按可达上限 80.42%）===')
front = []
for d in GRID:
    a = solve(d)
    if a is None: print(f'  δ≥{d:.2%}: 不可行'); continue
    ev = evaluate(a); ev['cover_floor'] = round(d, 6); front.append(ev)
    print(f"  δ≥{d:>7.2%}: 成本{ev['经济成本']:>8.1f} 实覆盖{ev['覆盖率']:>7.2%} 台{ev['台数']:>2} 站{ev['覆盖站数']:>2} "
          f"人力{ev['替代人力']:>4.0f} 适配{ev['适配质量']:>5.2f}")
eff = efficient(front)
kn = knee_point(eff); tp, Cw = topsis_pick(eff)
print(f'\n有效前沿 {len(eff)} 点；膝点 #{kn}（{eff[kn]["覆盖率"]:.2%}@{eff[kn]["经济成本"]:.1f}）；'
      f'TOPSIS #{tp}（{eff[tp]["覆盖率"]:.2%}@{eff[tp]["经济成本"]:.1f}）')
for i, x in enumerate(eff):
    print(f"  [{i}] {x['覆盖率']:.2%} @ {x['经济成本']:.1f} 万 ({x['台数']}台/{x['覆盖站数']}站) "
          f"TOPSIS={Cw[i]:.3f} | 场景 {[round(v,3) for v in x['场景覆盖率'].values()]}")
print('\n边际成本:')
for k in range(1, len(eff)):
    dc = eff[k]['经济成本'] - eff[k - 1]['经济成本']; dv = 100 * (eff[k]['覆盖率'] - eff[k - 1]['覆盖率'])
    print(f"  {eff[k-1]['覆盖率']:.2%}→{eff[k]['覆盖率']:.2%}: +{dc:.1f} 万 (+{dv:.2f}pp) = {dc/max(dv,1e-9):.1f} 万/pp")

pick = kn if kn == tp else tp
R = eff[pick]
print(f"\n=== 推荐方案（#{pick}）===")
for k, v in R.items():
    if k != '方案': print(' ', k, v)
print('  未覆盖:', [s for s in SIDS if s not in R['方案']])
OUT['front'] = eff
OUT['recommend'] = R
OUT['pick_idx'] = pick; OUT['knee_idx'] = kn; OUT['topsis_idx'] = tp
OUT['topsis'] = [dict(覆盖率=x['覆盖率'], 成本=x['经济成本'], score=round(float(Cw[i]), 4)) for i, x in enumerate(eff)]
OUT['scene_cap'] = {k: round(float(v), 4) for k, v in SCENE_CAP.items()}
OUT['infeasible_scenes'] = INFEAS_SC

# ---- 变体：民生敏感场景（医疗/养老/应急）全覆盖 ----
print('\n=== 变体：民生敏感场景 100% 全覆盖 ===')
SENS = {s: 1.0 for s in ['医疗辅助', '养老陪护', '应急救援']}
sens_row = []
for d in [0.85, 0.90, 0.92, 0.94, 0.95]:
    a = solve(d, sens_floor=SENS)
    if a is None: print(f'  δ≥{d:.2%}: 不可行'); continue
    ev = evaluate(a); sens_row.append(dict(cover_floor=d, **ev))
    print(f"  δ≥{d:>6.2%}: 成本{ev['经济成本']:>8.1f} 覆盖{ev['覆盖率']:>7.2%} 台{ev['台数']} 站{ev['覆盖站数']} 场景{[round(v,3) for v in ev['场景覆盖率'].values()]}")
OUT['sensitive_variant'] = sens_row

# ---- 兜底补齐（S008/S030 放宽门槛）----
FALLBACK = CONST['fallback']
assign2 = [PIDX[R['方案'][SIDS[i]]] if SIDS[i] in R['方案'] else None for i in range(N_S)]
r2 = evaluate(assign2)
extra = 0.0; ex_ct = 0.0; sc2 = dict(r2['场景覆盖率']); ex_units = 0
for sid, pid in FALLBACK.items():
    i, j = SIDS.index(sid), PIDX[pid]; nn = int(np.ceil(TASK[i] / EFF_CAP[j]))
    extra += nn * NPV[j] + nn * OM_Y1[j] + SITE_RETRO + np.ceil(nn / CHARGER_RATIO) * CHARGER
    ex_ct += TASK[i]; ex_units += nn
    st = float(TASK[SCENE_IDX[SCENE[i]]].sum())
    sc2[SCENE[i]] = round(min(1.0, (sc2[SCENE[i]] * st + TASK[i]) / st), 4)
r2['经济成本'] = round(r2['经济成本'] + extra, 2)
r2['覆盖任务'] = round(r2['覆盖任务'] + ex_ct, 1)
r2['覆盖率'] = round(r2['覆盖任务'] / TOT, 6)
r2['覆盖站数'] = 36; r2['台数'] = r2['台数'] + ex_units; r2['场景覆盖率'] = sc2
r2['采购现金'] = round(r2['采购现金'] + sum(int(np.ceil(TASK[SIDS.index(sid)] / EFF_CAP[PIDX[pid]])) *
                                        NET[PIDX[pid]] for sid, pid in FALLBACK.items()), 2)
print(f"\n=== 兜底补齐（放宽 S008/S030 门槛）===\n  成本{r2['经济成本']:.1f}（+{extra:.1f}）覆盖{r2['覆盖率']:.2%} 站36 台{r2['台数']} 场景{r2['场景覆盖率']}")
OUT['recommend_relaxed'] = r2
OUT['fallback_cost'] = round(extra, 2)
json.dump(OUT, open(_MWP('data', 'q3_fix.json'), 'w'), ensure_ascii=False, indent=1)
print('\nok')
