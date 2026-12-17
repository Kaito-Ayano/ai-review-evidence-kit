# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""问题三：多目标整数规划 —— ε-约束精确解(MILP) + NSGA-II 智能优化对照"""
import sys, json, time
sys.path.insert(0, '[WORKSPACE]/sandbox')
import numpy as np
from common import *
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy import stats

rng = np.random.default_rng(2027)
OUT = {}

# ================= 成本口径 =================
NET_PRICE = PRICE - np.minimum(SUB[2027] * PRICE, SUB_CAP)      # 补贴后净采购价
OM_Y1 = OM * (1 - OM_WARRANTY_DISC) + ELEC_YEAR                  # 首年运维（含电费、质保减免）

def life_npv_unit(j):
    pv = NET_PRICE[j]
    for y in range(1, LIFE + 1):
        om = OM[j] * ((1 - OM_WARRANTY_DISC) if y <= WAR[j] else 1.0) * (OM_GROW ** (y - 1))
        pv += (om + ELEC_YEAR) / (1 + RATE) ** y
    pv -= SALVAGE * PRICE[j] / (1 + RATE) ** LIFE
    return pv

NPV_UNIT = np.array([life_npv_unit(j) for j in range(N_P)])

FEAS_LIST = [list(np.where(FEAS3[i])[0]) for i in range(N_S)]
def units(i, j): return int(np.ceil(TASK[i] / EFF_CAP[j]))

C_IJ = {}   # 单站总经济成本（采购NPV + 首年运维 + 站点改造 + 充电桩）
PUR_IJ = {}  # 单站现金采购支出（补贴后）
for i in range(N_S):
    for j in FEAS_LIST[i]:
        n = units(i, j)
        C_IJ[(i, j)] = n * NPV_UNIT[j] + n * OM_Y1[j] + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER
        PUR_IJ[(i, j)] = n * NET_PRICE[j]

FALLBACK = {}
for i in range(N_S):
    if not FEAS_LIST[i]:
        jm = [j for j in range(N_P) if A[i, j] >= 0]
        FALLBACK[SIDS[i]] = PIDS[max(jm, key=lambda j: (A[i, j], -abs(PREC[j] - Q_PREC[i])))]

DANGER_IDX = np.array([DANGER_W[d] for d in DANGER])
HIGH_RISK = [i for i in range(N_S) if DANGER[i] in ('R4', 'R5')]
SCENE_IDX = {sc: [i for i in range(N_S) if SCENE[i] == sc] for sc in SCENES}
SC_TASK = {sc: float(TASK[SCENE_IDX[sc]].sum()) for sc in SCENES}

# ================= 方案评价 =================
def evaluate(assign):
    cost = om1 = retro = chg = 0.0
    ct = labor = hcost = adapt = 0.0
    pur = 0.0; units_total = 0; chosen = {}
    sc_cov = {sc: 0.0 for sc in SCENES}
    for i in range(N_S):
        j = assign[i]
        if j is None or j < 0 or not FEAS3[i, j]: continue
        n = units(i, j); units_total += n; chosen[SIDS[i]] = PIDS[j]
        cost += n * NPV_UNIT[j]; om1 += n * OM_Y1[j]
        retro += SITE_RETRO; chg += np.ceil(n / CHARGER_RATIO) * CHARGER
        pur += n * NET_PRICE[j]
        ct += TASK[i]; labor += LABOR[i]; hcost += HCOST[i]
        adapt += A[i, j] * TASK[i]; sc_cov[SCENE[i]] += TASK[i]
    rates = np.array([sc_cov[sc] / SC_TASK[sc] for sc in SCENES])
    total_cost = cost + om1 + retro + chg
    return dict(经济成本=round(total_cost, 2), 采购NPV=round(cost, 2), 首年运维=round(om1, 2),
                配套=round(retro + chg, 2), 现金采购支出=round(pur, 2),
                覆盖任务=round(ct, 1), 覆盖率=round(ct / TASK.sum(), 6),
                替代人力=round(labor, 1), 节省人工成本=round(hcost, 2),
                适配质量=round(adapt / max(ct, 1e-9), 4),
                场景覆盖率={sc: round(float(rates[k]), 4) for k, sc in enumerate(SCENES)},
                覆盖极差=round(float(rates.max() - rates.min()), 4),
                台数=units_total, 覆盖站数=int(len(chosen)),
                高危覆盖=round(float(np.mean([1.0 if SIDS[i] in chosen else 0.0 for i in HIGH_RISK])), 4),
                方案=chosen)

# ================= MILP（ε-约束：固定"场景覆盖率下限 δ"，最小化成本）=================
# 变量 z[i][k] 每站每可行机型；辅助 u=max r_sc, v=min r_sc，约束 u-v<=Δ
def build(nvar_shape):
    idx = []; n = 0
    for i in range(N_S):
        idx.append(list(range(n, n + len(FEAS_LIST[i])))); n += len(FEAS_LIST[i])
    return idx, n

IDX, NZ = build(None)
IU, IV = NZ, NZ + 1
NVAR = NZ + 2

def solve_eps(delta, cover_floor=0.0, max_cost=12000.0, obj='cost', w_qual=0.0):
    rows, lb, ub = [], [], []
    def add(coef, lo, hi):
        rows.append(coef); lb.append(lo); ub.append(hi)
    for i in range(N_S):
        r = np.zeros(NVAR)
        for k in IDX[i]: r[k] = 1
        add(r, 0, 1)                                  # 每站至多一种机型
    r = np.zeros(NVAR)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): r[IDX[i][k]] = C_IJ[(i, j)]
    add(r, -np.inf, max_cost)                         # 预算
    r = np.zeros(NVAR)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): r[IDX[i][k]] = units(i, j) * OM_Y1[j]
    add(r, -np.inf, OM_Y1_CAP)                        # 首年运维
    r = np.zeros(NVAR)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): r[IDX[i][k]] = TASK[i] / TASK.sum()
    add(r, cover_floor, np.inf)                       # 总覆盖率下限
    for sc in SCENES:                                 # u >= r_sc
        r = np.zeros(NVAR)
        for i in SCENE_IDX[sc]:
            for k, j in enumerate(FEAS_LIST[i]): r[IDX[i][k]] = TASK[i] / SC_TASK[sc]
        r[IU] = -1.0
        add(r, -np.inf, 0)
        r2 = np.zeros(NVAR)                            # v <= r_sc  →  -r_sc + v <= 0
        for i in SCENE_IDX[sc]:
            for k, j in enumerate(FEAS_LIST[i]): r2[IDX[i][k]] = -TASK[i] / SC_TASK[sc]
        r2[IV] = 1.0
        add(r2, -np.inf, 0)
    r = np.zeros(NVAR); r[IU] = 1.0; r[IV] = -1.0     # u - v <= delta
    add(r, -np.inf, delta)

    c = np.zeros(NVAR)
    if obj == 'cost':
        for i in range(N_S):
            for k, j in enumerate(FEAS_LIST[i]):
                c[IDX[i][k]] = C_IJ[(i, j)] / 10000.0 - w_qual * (A[i, j] * TASK[i]) / (90.0 * TASK.sum())
    res = milp(c=c, constraints=LinearConstraint(np.array(rows), lb, ub),
               integrality=np.concatenate([np.ones(NZ), [0, 0]]),
               bounds=Bounds(np.zeros(NVAR), np.concatenate([np.ones(NZ), [1.0, 1.0]])),
               options=dict(time_limit=240, mip_rel_gap=1e-4, presolve=True))
    if res.x is None: return None
    a = [None] * N_S
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]):
            if res.x[IDX[i][k]] > 0.5: a[i] = j; break
    return a

# --- 基准：最大覆盖（覆盖全部可行站）---
assign_max = [None] * N_S
for i in range(N_S):
    if FEAS_LIST[i]:
        assign_max[i] = min(FEAS_LIST[i], key=lambda j: C_IJ[(i, j)])
ev_max = evaluate(assign_max)
MAXCOV = ev_max['覆盖率']
print('=== 基准：覆盖全部 34 个可行站、各站选最便宜机型 ===')
for k, v in ev_max.items():
    if k != '方案' and k != '场景覆盖率': print(f'  {k}: {v}')
print('  场景覆盖率:', ev_max['场景覆盖率'])
print('  Δ 理论下界 = %.4f' % ev_max['覆盖极差'])

# --- ε-约束扫描：固定覆盖率下限 δ，最小化经济成本 ---
print('\n=== ε-约束 Pareto 扫描（固定总覆盖率下限 δ → 最小经济成本）===')
eps_res = []
for d in [0.80, 0.85, 0.88, 0.90, 0.92, 0.94, 0.95, 0.96, 0.97, round(MAXCOV, 4)]:
    a = solve_eps(1.0, cover_floor=d, obj='cost')
    if a is None:
        print(f'  δ≥{d:.2%}: 不可行'); continue
    ev = evaluate(a)
    eps_res.append(dict(delta=1.0, cover_floor=d, **ev))
    print(f"  δ≥{d:>6.2%}: 成本{ev['经济成本']:>8.1f} 实覆盖{ev['覆盖率']:>7.2%} 极差{ev['覆盖极差']:.3f} "
          f"适配{ev['适配质量']:>5.2f} 台{ev['台数']:>2} 站{ev['覆盖站数']:>2} 人力{ev['替代人力']:>5.0f} "
          f"高危{ev['高危覆盖']:.2f}")
OUT['eps'] = eps_res

# --- 均衡约束扫描：固定 Δ=u-v 上限，最大化覆盖（固定覆盖率下限=MAXCOV）---
print('\n=== Δ 均衡约束扫描（δ=MAXCOV, 收敛场景间极差）===')
delta_res = []
for dl in [0.20, 0.25, 0.30, 0.40, 0.50, 0.70, 1.00]:
    a = solve_eps(dl, cover_floor=MAXCOV - 1e-9, obj='cost')
    if a is None:
        print(f'  Δ≤{dl:.2f}: 不可行'); continue
    ev = evaluate(a)
    delta_res.append(dict(delta=dl, **ev))
    print(f"  Δ≤{dl:.2f}: 成本{ev['经济成本']:>8.1f} 覆盖{ev['覆盖率']:>7.2%} 极差{ev['覆盖极差']:.3f} "
          f"适配{ev['适配质量']:.2f} 台{ev['台数']} 站{ev['覆盖站数']}")
OUT['delta_scan'] = delta_res

# --- 端点解 ---
print('\n=== 端点解 ===')
mins = []
for fl in [0.5, 0.8, 0.9, MAXCOV - 1e-9]:
    a = solve_eps(1.0, cover_floor=fl, obj='cost')
    if a is None: print(f'  覆盖率≥{fl:.2%}: 不可行'); continue
    ev = evaluate(a); mins.append(dict(cover_floor=fl, **ev))
    print(f"  覆盖率≥{fl:>6.2%}: 成本{ev['经济成本']:>8.1f} 实际覆盖{ev['覆盖率']:>7.2%} "
          f"极差{ev['覆盖极差']:.3f} 适配{ev['适配质量']:.2f} 台{ev['台数']} 站{ev['覆盖站数']}")
OUT['endpoints'] = mins

# ================= NSGA-II =================
def fobj(assign):
    ev = evaluate(assign)
    return np.array([ev['经济成本'], -ev['覆盖率'], ev['覆盖极差'], -ev['适配质量']]), ev

def rand_ind():
    a = [None] * N_S
    for i in range(N_S):
        if FEAS_LIST[i] and rng.random() < 0.98:
            a[i] = int(rng.choice(FEAS_LIST[i]))
    return a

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
        for k in range(1, l - 1): d[o[k]] += (sub[o[k+1], m] - sub[o[k-1], m]) / rg[m]
    return d

POP, GEN = 200, 400
pop = [rand_ind() for _ in range(POP)]
pop[0] = list(assign_max)
F = np.zeros((POP, 4)); EV = [None] * POP
for i, ind in enumerate(pop): F[i], EV[i] = fobj(ind)
hist = []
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
                if FEAS_LIST[i] and rng.random() < 0.05: c[i] = int(rng.choice(FEAS_LIST[i]))
                elif not FEAS_LIST[i]: c[i] = None
        nxt += [c1, c2]
    pop = nxt[:POP]
    F = np.zeros((POP, 4)); EV = [None] * POP
    for i, ind in enumerate(pop): F[i], EV[i] = fobj(ind)
    if g % 50 == 0 or g == GEN - 1:
        hist.append(dict(gen=g + 1, front=len(fast_nds(F)[0]),
                         min_cost=round(float(min(e['经济成本'] for e in EV)), 1),
                         max_cov=round(float(max(e['覆盖率'] for e in EV)), 4)))

fronts = fast_nds(F); P = fronts[0]
pareto = []
for p in P:
    ev = EV[p]
    pareto.append(dict(经济成本=round(ev['经济成本'], 2), 覆盖率=ev['覆盖率'], 覆盖极差=ev['覆盖极差'],
                       适配质量=ev['适配质量'], 台数=ev['台数'], 覆盖站数=ev['覆盖站数'],
                       替代人力=ev['替代人力'], 节省人工成本=ev['节省人工成本'],
                       首年运维=ev['首年运维'], 配套=ev['配套'], 现金采购支出=ev['现金采购支出'],
                       场景覆盖率=ev['场景覆盖率'], 高危覆盖=ev['高危覆盖'], 方案=ev['方案']))
pareto.sort(key=lambda x: x['经济成本'])
print(f'\n=== NSGA-II (pop={POP}, gen={GEN}, {time.time()-t0:.0f}s) Pareto 前沿 {len(P)} 个 ===')
for x in pareto[:4] + pareto[len(pareto)//2:len(pareto)//2+2] + pareto[-2:]:
    print(f"  成本{x['经济成本']:>8.1f} 覆盖{x['覆盖率']:>7.2%} 极差{x['覆盖极差']:.3f} "
          f"适配{x['适配质量']:>5.2f} 台{x['台数']:>2} 站{x['覆盖站数']:>2}")
OUT['pareto'] = pareto
OUT['nsga'] = dict(pop=POP, gen=GEN, front_size=len(P), hist=hist)
OUT['fallback'] = FALLBACK
OUT['maxcov'] = MAXCOV

# 与 MILP 对照：在相同覆盖率水平下比较成本
milp_at = {round(x['cover_floor'], 4): x['经济成本'] for x in eps_res}
nsga_by_cov = sorted(pareto, key=lambda x: -x['覆盖率'])
print('\n=== MILP vs NSGA-II 同覆盖率水平对照 ===')
cmp_rows = []
for fl in [0.94, 0.96, 0.97, round(MAXCOV, 4)]:
    # NSGA 中覆盖率 ≥ fl 的最低成本解
    cand = [x for x in pareto if x['覆盖率'] >= fl - 1e-9]
    if not cand or fl not in milp_at: continue
    ncost = min(x['经济成本'] for x in cand)
    mcost = milp_at[fl]
    row = dict(cover_floor=fl, milp=mcost, nsga=ncost, gap_pct=round(100 * (ncost - mcost) / mcost, 3))
    cmp_rows.append(row)
    print(f'  覆盖率≥{fl:>6.2%}: MILP {mcost:>8.1f} | NSGA-II {ncost:>8.1f} | 差距 {row["gap_pct"]:>6.2f}%')
OUT['gap'] = dict(rows=cmp_rows,
                  min_milp=min(milp_at.values()),
                  min_nsga=round(min(x['经济成本'] for x in pareto), 2))

# ================= 场景覆盖率上限诊断 =================
caps = {}
for sc in SCENES:
    tot = SC_TASK[sc]; reach = 0.0
    for i in SCENE_IDX[sc]:
        if FEAS_LIST[i]: reach += TASK[i]
    caps[sc] = round(reach / tot, 4)
print('\n=== 各场景可达覆盖率上限（门槛后仍有可行产品的站点）===')
for sc, v in caps.items():
    flag = ' ← 低于 85% 软约束' if v < COVER_MIN else ''
    print(f'  {sc}: {v:.2%}{flag}')
OUT['scene_cap'] = caps
INFEASIBLE_SCENES = [sc for sc, v in caps.items() if v < COVER_MIN - 1e-9]
OUT['infeasible_scenes'] = INFEASIBLE_SCENES

def scene_ok(x, th=COVER_MIN):
    """软约束：除客观不可达场景外，各场景覆盖率 ≥ 85%，且不可达场景须达到其上限"""
    for sc, v in x['场景覆盖率'].items():
        if sc in INFEASIBLE_SCENES:
            if v < caps[sc] - 1e-6: return False
        elif v < th - 1e-9: return False
    return True

feas = [x for x in pareto if scene_ok(x)]
print(f'\n软约束过滤：Pareto {len(pareto)} 个 → 满足"各场景覆盖率≥85%（{INFEASIBLE_SCENES}按上限{caps.get(INFEASIBLE_SCENES[0], 0):.2%}计）"的 {len(feas)} 个')
if not feas:
    print('  Pareto 前沿无满足软约束解，改由 MILP 端点解提供推荐方案')
    feas = [x for x in eps_res if scene_ok(x)]
if not feas:
    print('  MILP 端点解亦无满足者，取覆盖率最高解')
    feas = [max(pareto, key=lambda x: x['覆盖率'])]

M = np.array([[x['经济成本'], -x['覆盖率'], x['覆盖极差'], -x['适配质量']] for x in feas])
Mn = (M - M.min(0)) / np.maximum(M.max(0) - M.min(0), 1e-12)
dpos = np.sqrt((Mn ** 2).sum(1)); dneg = np.sqrt(((Mn - 1) ** 2).sum(1))
Cw = dneg / (dpos + dneg)
best = int(np.argmax(Cw))
OUT['recommend'] = feas[best]
OUT['n_feasible_pareto'] = len(feas)
r = feas[best]
print('\n=== 推荐方案（软约束可行域内 TOPSIS 折中）===')
print(f"  经济成本{r['经济成本']:.1f} 现金采购{r.get('现金采购支出', 0):.1f} "
      f"首年运维{r.get('首年运维', 0):.1f} 配套{r.get('配套', 0):.1f}")
print(f"  覆盖{r['覆盖率']:.2%} 站{r['覆盖站数']} 台{r['台数']} 替代人力{r['替代人力']:.0f} "
      f"节省人工{r['节省人工成本']:.0f}万 适配{r['适配质量']:.2f} 极差{r['覆盖极差']:.3f}")
print('  场景覆盖率:', r['场景覆盖率'])
print('  未覆盖站点:', [SIDS[i] for i in range(N_S) if SIDS[i] not in r['方案']])

# ================= 补充方案：放宽门槛使 S008/S030 可部署（政策建议场景）=================
print('\n=== 补充方案：放宽 2 个空集站点的性能门槛（兜底机型部署）===')
FB_IDX = {SIDS[i]: PIDX[FALLBACK[SIDS[i]]] for i in range(N_S) if not FEAS_LIST[i]}
for sid, j in FB_IDX.items():
    i = SIDS.index(sid)
    print(f'  {sid} {SCENE[i]} 兜底机型 {PIDS[j]} 适配{A[i, j]:.0f} 精度{PREC[j]:.2f}mm'
          f'(门槛{Q_PREC[i]}mm) 产能{EFF_CAP[j]:.0f} 需{int(np.ceil(TASK[i]/EFF_CAP[j]))}台')

def evaluate_fb(assign, fb):
    """含兜底站点的评价"""
    ev = evaluate(assign)
    extra_cost = 0.0; extra_ct = 0.0
    sc_cov = dict(ev['场景覆盖率'])
    for sid, j in fb.items():
        i = SIDS.index(sid)
        n = int(np.ceil(TASK[i] / EFF_CAP[j]))
        extra_cost += n * NPV_UNIT[j] + n * OM_Y1[j] + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER
        extra_ct += TASK[i]
        ev['方案'][sid] = PIDS[j]
        sc_cov[SCENE[i]] = round(min(1.0, (sc_cov[SCENE[i]] * SC_TASK[SCENE[i]] + TASK[i]) / SC_TASK[SCENE[i]]), 4)
    ev['经济成本'] = round(ev['经济成本'] + extra_cost, 2)
    ev['覆盖任务'] = round(ev['覆盖任务'] + extra_ct, 1)
    ev['覆盖率'] = round(ev['覆盖任务'] / TASK.sum(), 6)
    ev['覆盖站数'] = len(ev['方案'])
    ev['场景覆盖率'] = sc_cov
    return ev

r2 = evaluate_fb(list(assign_max), FB_IDX)
OUT['recommend_relaxed'] = r2
print(f"  放宽后：成本{r2['经济成本']:.1f} 覆盖{r2['覆盖率']:.2%} 站{r2['覆盖站数']} "
      f"替代人力{r2['替代人力']:.0f} 节省人工{r2['节省人工成本']:.0f}万")
print('  场景覆盖率:', r2['场景覆盖率'])
print('  政务接待提升至 %.2f%%；工业巡检提升至 %.2f%%' % (r2['场景覆盖率']['政务接待'] * 100, r2['场景覆盖率']['工业巡检'] * 100))

json.dump(OUT, open('[WORKSPACE]/data/_deprecated/q3.json', 'w'), ensure_ascii=False, indent=1)  # 已归档，勿写回 data/ 根
print('\nQ3 done')
