# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""新前沿下的 NSGA-II 对照：验证 MILP 精确解（同场景下限、同成本口径）"""
import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts):
    return _os.path.join(_ROOT, *parts)
import sys, json, time
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np
from common import *

Q3F = json.load(open(_MWP('data', 'q3_fix.json')))
REC = Q3F['recommend']
FEAS_LIST = [list(np.where(FEAS3[i])[0]) for i in range(N_S)]
SCENE_IDX = {sc: [i for i in range(N_S) if SCENE[i] == sc] for sc in SCENES}
HIGH_RISK = [i for i in range(N_S) if DANGER[i] in ('R4', 'R5')]
TOT = float(TASK.sum())
SCENE_CAP = {s: float(sum(TASK[i] for i in SCENE_IDX[s] if FEAS_LIST[i])) / float(TASK[SCENE_IDX[s]].sum()) for s in SCENES}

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
C, NU = {}, {}
for i in range(N_S):
    for j in FEAS_LIST[i]:
        n = int(np.ceil(TASK[i] / EFF_CAP[j])); NU[(i, j)] = n
        C[(i, j)] = n * NPV[j] + n * OM_Y1[j] + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER


def evaluate(assign):
    cost = ct = adapt = 0.0; nun = 0; chosen = {}; sc = {s: 0.0 for s in SCENES}; om = 0.0
    for i in range(N_S):
        j = assign[i]
        if j is None: continue
        n = NU[(i, j)]; nun += n; chosen[SIDS[i]] = j
        cost += C[(i, j)]; ct += TASK[i]; adapt += A[i, j] * TASK[i]
        om += n * OM_Y1[j]; sc[SCENE[i]] += TASK[i]
    rates = np.array([sc[s] / float(TASK[SCENE_IDX[s]].sum()) for s in SCENES])
    return cost, ct, rates, adapt / max(ct, 1e-9), num_viol(rates), nun, om, chosen


def num_viol(rates):
    """违反分场景 85% 下限的幅度和（政务接待按上限）"""
    v = 0.0
    for k, s in enumerate(SCENES):
        fl = min(COVER_MIN, SCENE_CAP[s])
        v += max(0.0, fl - rates[k])
    return v


rng = np.random.default_rng(7)
POP, GEN = 200, 300


def repair(a):
    """修复算子：对未达分场景下限的场景，按“单位任务增量成本最低”补入站点"""
    a = list(a)
    for k, sc in enumerate(SCENES):
        fl = min(COVER_MIN, SCENE_CAP[sc])
        st = float(TASK[SCENE_IDX[sc]].sum())
        cur = sum(TASK[i] for i in SCENE_IDX[sc] if a[i] is not None) / st
        if cur >= fl - 1e-9: continue
        cand = sorted([i for i in SCENE_IDX[sc] if a[i] is None and FEAS_LIST[i]],
                      key=lambda i: C[(i, min(FEAS_LIST[i], key=lambda j: C[(i, j)]))] / TASK[i])
        for i in cand:
            a[i] = min(FEAS_LIST[i], key=lambda j: C[(i, j)])
            cur = sum(TASK[x] for x in SCENE_IDX[sc] if a[x] is not None) / st
            if cur >= fl - 1e-9: break
    return a


def rand_ind():
    a = [None] * N_S
    for i in range(N_S):
        if FEAS_LIST[i] and rng.random() < 0.95: a[i] = int(rng.choice(FEAS_LIST[i]))
    return repair(a)


def fobj(a):
    cost, ct, rates, ad, viol, nun, om, _ = evaluate(a)
    return np.array([cost, -ct, viol * 1e5, -ad]), (cost, ct, rates, ad, viol, nun, om, _)


def fast_nds(F):
    n = len(F); S = [[] for _ in range(n)]; cnt = np.zeros(n, int); front = [[]]
    for p in range(n):
        for q in range(n):
            if p == q: continue
            if np.all(F[p] <= F[q]) and np.any(F[p] < F[q]): S[p].append(q)
            elif np.all(F[q] <= F[p]) and np.any(F[q] < F[p]): cnt[p] += 1
        if cnt[p] == 0: front[0].append(p)
    k = 0
    while front[k]:
        nxt = []
        for p in front[k]:
            for q in S[p]:
                cnt[q] -= 1
                if cnt[q] == 0: nxt.append(q)
        k += 1; front.append(nxt)
    return front[:-1]


def crowding(F, idxs):
    l = len(idxs); d = np.zeros(l)
    if l <= 2: d[:] = np.inf; return d
    sub = F[idxs]; rg = sub.max(0) - sub.min(0)
    for m in range(sub.shape[1]):
        o = np.argsort(sub[:, m]); d[o[0]] = d[o[-1]] = np.inf
        if rg[m] < 1e-12: continue
        for k in range(1, l - 1): d[o[k]] += (sub[o[k + 1], m] - sub[o[k - 1], m]) / rg[m]
    return d


pop = [rand_ind() for _ in range(POP)]
pop[0] = repair([PIDX[REC['方案'][s]] if s in REC['方案'] else None for s in SIDS])
F = np.zeros((POP, 4)); EV = [None] * POP
for i, ind in enumerate(pop): F[i], EV[i] = fobj(ind)
t0 = time.time()
for g in range(GEN):
    fronts = fast_nds(F); rank = np.zeros(POP, int)
    for r, fr in enumerate(fronts): rank[fr] = r
    crowd = np.zeros(POP)
    for fr in fronts: crowd[fr] = crowding(F, list(fr))
    nxt = []
    while len(nxt) < POP:
        a, b = rng.integers(0, POP, 2)
        p1 = a if (rank[a] < rank[b] or (rank[a] == rank[b] and crowd[a] > crowd[b])) else b
        a, b = rng.integers(0, POP, 2)
        p2 = a if (rank[a] < rank[b] or (rank[a] == rank[b] and crowd[a] > crowd[b])) else b
        c1, c2 = list(pop[p1]), list(pop[p2])
        if rng.random() < 0.9:
            mask = rng.random(N_S) < 0.5
            for i in range(N_S):
                if mask[i]: c1[i], c2[i] = c2[i], c1[i]
        for c in (c1, c2):
            for i in range(N_S):
                if FEAS_LIST[i] and rng.random() < 0.06: c[i] = int(rng.choice(FEAS_LIST[i]))
                elif not FEAS_LIST[i]: c[i] = None
        nxt += [repair(c1), repair(c2)]
    pop = nxt[:POP]
    F = np.zeros((POP, 4)); EV = [None] * POP
    for i, ind in enumerate(pop): F[i], EV[i] = fobj(ind)

fronts = fast_nds(F)
P = [p for p in fronts[0] if EV[p][4] < 1e-9]
print(f'NSGA-II pop={POP} gen={GEN} {time.time()-t0:.0f}s；第一前沿 {len(fronts[0])} 个，其中满足场景下限 {len(P)} 个')

par = []
for p in P:
    cost, ct, rates, ad, viol, nun, om, ch = EV[p]
    par.append(dict(成本=round(cost, 2), 覆盖率=round(ct / TOT, 6), 适配=round(ad, 4),
                    台数=nun, 站数=len(ch), 极差=round(float(rates.max() - rates.min()), 4),
                    方案={k: PIDS[v] for k, v in ch.items()}))
par.sort(key=lambda x: x['成本'])

eff = Q3F['front']
print('\n=== MILP vs NSGA-II（同覆盖率水平最低成本）===')
rows = []
for x in eff:
    cand = [y for y in par if y['覆盖率'] >= x['覆盖率'] - 1e-6]
    if not cand: continue
    nc = min(y['成本'] for y in cand)
    rows.append(dict(覆盖率=x['覆盖率'], milp=x['经济成本'], nsga=nc, gap=round(100 * (nc - x['经济成本']) / x['经济成本'], 2)))
    print(f"  ≥{x['覆盖率']:>7.2%}: MILP {x['经济成本']:>8.1f} | NSGA-II {nc:>8.1f} | 差距 {rows[-1]['gap']:>6.2f}%")
if rows:
    print(f"  平均差距 {np.mean([r['gap'] for r in rows]):.2f}%，最大 {max(r['gap'] for r in rows):.2f}%")

json.dump(dict(pareto=par, gap=rows, nsga=dict(pop=POP, gen=GEN, front=len(fronts[0]), feasible=len(P))),
          open(_MWP('data', 'q3_nsga.json'), 'w'), ensure_ascii=False, indent=1)
print('\nok')
