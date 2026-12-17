# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""问题四：灵敏度分析（单价/任务量/补贴/降价/运维）+ 滚动采购净现值规划 + 政策建议支撑数据

口径说明：
- 冻结方案(frozen)：沿用问题三推荐方案的“站点—机型”与“已购台数”，只让价格/需求/运维参数变化，
  覆盖率 = min(任务量, 已购台数×有效产能)/任务量，用于刻画已决策方案的鲁棒性。
- 重优化(opt)：在同一覆盖率与服务场景下限下重新求解 MILP，用于刻画政策目标可达成的最低成本。
"""
import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts):
    return _os.path.join(_ROOT, *parts)
import sys, json
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np
from common import *
from scipy.optimize import milp, LinearConstraint, Bounds
from collections import Counter

CONST = json.load(open(_MWP('data', '_constants.json')))  # 原读 q3.json，其推荐解已推翻；仅需 fallback 常量
Q3F = json.load(open(_MWP('data', 'q3_fix.json')))
REC = Q3F['recommend']          # 定稿推荐方案（膝点/TOPSIS 一致解）
INFEAS_SC = Q3F['infeasible_scenes']
BASE_COV = REC['覆盖率']
BASE_COST = REC['经济成本']
REC_ASSIGN = [PIDX[REC['方案'][s]] if s in REC['方案'] else None for s in SIDS]
OUT = {}
print('基准: 成本 %.2f 覆盖率 %.6f 台数 %d' % (BASE_COST, BASE_COV, REC['台数']))

FEAS_LIST = [list(np.where(FEAS3[i])[0]) for i in range(N_S)]
SCENE_IDX = {sc: [i for i in range(N_S) if SCENE[i] == sc] for sc in SCENES}
HIGH_RISK = [i for i in range(N_S) if DANGER[i] in ('R4', 'R5')]
TOT_TASK = float(TASK.sum())
# 场景可达覆盖率上限：由"门槛后仍有可行机型"的站点任务量精确计算（不用 q3 的四舍五入值）
SCENE_CAP = {}
for _s in SCENES:
    _idx = SCENE_IDX[_s]
    _reach = sum(TASK[i] for i in _idx if FEAS_LIST[i])
    SCENE_CAP[_s] = float(_reach) / float(TASK[_idx].sum())
print('场景可达上限:', {k: round(v, 4) for k, v in SCENE_CAP.items()})
EPS_FL = 1e-6


def build_params(price_mul=1.0, task_mul=1.0, subr=SUB[2027], disc=1.0, om_mul=1.0):
    price = PRICE * price_mul * disc
    net = price - np.minimum(subr * price, SUB_CAP)
    om = OM * om_mul
    task = TASK * task_mul
    om_y1 = om * (1 - OM_WARRANTY_DISC) + ELEC_YEAR
    npv = np.zeros(N_P)
    for j in range(N_P):
        pv = net[j]
        for y in range(1, LIFE + 1):
            o = om[j] * ((1 - OM_WARRANTY_DISC) if y <= WAR[j] else 1.0) * (OM_GROW ** (y - 1))
            pv += (o + ELEC_YEAR) / (1 + RATE) ** y
        pv -= SALVAGE * price[j] / (1 + RATE) ** LIFE
        npv[j] = pv
    C, PUR, NU = {}, {}, {}
    for i in range(N_S):
        for j in FEAS_LIST[i]:
            n = int(np.ceil(task[i] / EFF_CAP[j])); NU[(i, j)] = n
            C[(i, j)] = n * npv[j] + n * om_y1[j] + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER
            PUR[(i, j)] = n * net[j]
    return dict(net=net, om=om, om_y1=om_y1, npv=npv, task=task, C=C, PUR=PUR, NU=NU, price=price)


BASE_PP = build_params()
BASE_NU = dict(BASE_PP['NU'])


def evaluate(assign, pp, units=None):
    """units=None 表示台数随需求重算；给定 dict 表示沿用已购台数（冻结口径）"""
    task, C = pp['task'], pp['C']
    cost = ct = labor = hcost = adapt = 0.0
    sc = {s: 0.0 for s in SCENES}; chosen = {}; nunits = 0; short = []
    for i in range(N_S):
        j = assign[i]
        if j is None or not FEAS3[i, j]:
            continue
        n = (units or pp['NU'])[(i, j)]; nunits += n; chosen[SIDS[i]] = PIDS[j]
        cost += C[(i, j)]
        served = min(task[i], n * EFF_CAP[j]); ratio = served / task[i]
        ct += served; labor += LABOR[i] * ratio; hcost += HCOST[i] * ratio
        adapt += A[i, j] * task[i]; sc[SCENE[i]] += served
        if ratio < 0.999: short.append((SIDS[i], round(ratio, 3)))
    rates = {s: sc[s] / float(task[SCENE_IDX[s]].sum()) for s in SCENES}
    return dict(经济成本=round(cost, 2), 覆盖率=round(ct / task.sum(), 6), 覆盖任务=round(ct, 1),
                替代人力=round(labor, 1), 节省人工成本=round(hcost, 2),
                适配质量=round(adapt / max(ct, 1e-9), 4), 台数=nunits, 覆盖站数=len(chosen),
                覆盖极差=round(max(rates.values()) - min(rates.values()), 4),
                场景覆盖率={s: round(v, 4) for s, v in rates.items()},
                高危覆盖=round(float(np.mean([1.0 if SIDS[i] in chosen else 0.0 for i in HIGH_RISK])), 4),
                产能不足站=short, 方案=chosen)


def solve(pp, cov_floor, delta=1.0, budget=12000.0, om_cap=OM_Y1_CAP, scene_floor=COVER_MIN, tlimit=180):
    idx = []; n = 0
    for i in range(N_S):
        idx.append(list(range(n, n + len(FEAS_LIST[i])))); n += len(FEAS_LIST[i])
    NZ = n; IU, IV = NZ, NZ + 1; NV = NZ + 2
    rows, lb, ub = [], [], []
    add = lambda r, lo, hi: (rows.append(r), lb.append(lo), ub.append(hi))
    task = pp['task']; tot = float(task.sum())
    for i in range(N_S):
        r = np.zeros(NV)
        for k in idx[i]: r[k] = 1
        add(r, 0, 1)
    r = np.zeros(NV)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): r[idx[i][k]] = pp['C'][(i, j)]
    add(r, -np.inf, budget)
    r = np.zeros(NV)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): r[idx[i][k]] = pp['NU'][(i, j)] * pp['om_y1'][j]
    add(r, -np.inf, om_cap)
    r = np.zeros(NV)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): r[idx[i][k]] = task[i] / tot
    add(r, cov_floor, np.inf)
    for s in SCENES:
        st = float(task[SCENE_IDX[s]].sum())
        fl = min(scene_floor, SCENE_CAP[s])   # 上限不可达场景按其可达上限取
        r = np.zeros(NV)
        for i in SCENE_IDX[s]:
            for k, j in enumerate(FEAS_LIST[i]): r[idx[i][k]] = task[i] / st
        add(r, fl, np.inf)
    for s in SCENES:
        st = float(task[SCENE_IDX[s]].sum())
        r2 = np.zeros(NV)
        for i in SCENE_IDX[s]:
            for k, j in enumerate(FEAS_LIST[i]): r2[idx[i][k]] = task[i] / st
        r2[IU] = -1.0; add(r2, -np.inf, 0)
        r3 = np.zeros(NV)
        for i in SCENE_IDX[s]:
            for k, j in enumerate(FEAS_LIST[i]): r3[idx[i][k]] = -task[i] / st
        r3[IV] = 1.0; add(r3, -np.inf, 0)
    r = np.zeros(NV); r[IU] = 1.0; r[IV] = -1.0; add(r, -np.inf, delta)
    c = np.zeros(NV)
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]): c[idx[i][k]] = pp['C'][(i, j)] / 10000.0
    res = milp(c=c, constraints=LinearConstraint(np.array(rows), lb, ub),
               integrality=np.concatenate([np.ones(NZ), [0, 0]]),
               bounds=Bounds(np.zeros(NV), np.concatenate([np.ones(NZ), [1.0, 1.0]])),
               options=dict(time_limit=tlimit, mip_rel_gap=2e-3, presolve=True))
    if res.x is None: return None
    a = [None] * N_S
    for i in range(N_S):
        for k, j in enumerate(FEAS_LIST[i]):
            if res.x[idx[i][k]] > 0.5: a[i] = j; break
    return a


# ============ 1. 灵敏度：冻结 vs 重优化 ============
print('\n=== 1. 灵敏度分析 ===')
SCEN_DEF = [
    ('A 基准',                dict()),
    ('B 单价+15%',            dict(price_mul=1.15)),
    ('C 单价-15%',            dict(price_mul=0.85)),
    ('D 任务量+20%',          dict(task_mul=1.20)),
    ('E 任务量-20%',          dict(task_mul=0.80)),
    ('F 单价+15%&任务+20%',   dict(price_mul=1.15, task_mul=1.20)),
    ('G 补贴取消',             dict(subr=0.0)),
    ('H 补贴降至15%',          dict(subr=0.15)),
    ('I 降价提前(2028系数)',   dict(disc=0.88, subr=SUB[2028])),
    ('J 运维+50%',            dict(om_mul=1.50)),
]
sens = []
for name, kw in SCEN_DEF:
    pp = build_params(**kw)
    ev_f = evaluate(REC_ASSIGN, pp, units=BASE_NU)          # 冻结：已购台数不变
    a_opt = solve(pp, BASE_COV * 0.999, delta=1.0, scene_floor=COVER_MIN)
    ev_o = evaluate(a_opt, pp) if a_opt is not None else None
    row = dict(情景=name, 冻结成本=ev_f['经济成本'], 冻结覆盖率=ev_f['覆盖率'],
               冻结台数=ev_f['台数'], 冻结适配=ev_f['适配质量'],
               冻结人力=ev_f['替代人力'], 冻结高危=ev_f['高危覆盖'],
               冻结缺能站=ev_f['产能不足站'],
               优化成本=ev_o['经济成本'] if ev_o else None,
               优化覆盖率=ev_o['覆盖率'] if ev_o else None,
               优化台数=ev_o['台数'] if ev_o else None,
               优化适配=ev_o['适配质量'] if ev_o else None,
               优化人力=ev_o['替代人力'] if ev_o else None,
               优化场景=ev_o['场景覆盖率'] if ev_o else None,
               成本变化率=round(100 * (ev_o['经济成本'] / BASE_COST - 1), 3) if ev_o else None,
               台数增量=(ev_o['台数'] - REC['台数']) if ev_o else None,
               机型变更=sum(1 for i in range(N_S) if a_opt and a_opt[i] != REC_ASSIGN[i]) if ev_o else None)
    sens.append(row)
    of = ('%8.1f/%7.2f%%/%2d台' % (ev_o['经济成本'], 100 * ev_o['覆盖率'], ev_o['台数'])) if ev_o else '       不可行       '
    print(f"  {name:22s} 冻结 {ev_f['经济成本']:>8.1f}/{ev_f['覆盖率']:>7.2%} "
          f"| 重优化 {of} | Δ成本 {row['成本变化率'] if row['成本变化率'] is not None else 0:>7.2f}% "
          f"机型变更 {row['机型变更'] if row['机型变更'] is not None else '-'}")
OUT['sens'] = sens

print('\n=== 1b. 任务量连续扰动（冻结：已购台数不变）===')
tm_curve = []
for m in [0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.5]:
    pp = build_params(task_mul=m); ev = evaluate(REC_ASSIGN, pp, units=BASE_NU)
    tm_curve.append(dict(m=m, 覆盖率=ev['覆盖率'], 替代人力=ev['替代人力'],
                         节省人工=ev['节省人工成本'], 缺能站数=len(ev['产能不足站']),
                         场景=ev['场景覆盖率']))
    print(f'  任务量×{m:.1f}: 覆盖率{ev["覆盖率"]:>7.2%} 缺能站{len(ev["产能不足站"]):>2} 替代人力{ev["替代人力"]:>5.0f} 节省{ev["节省人工成本"]:>7.0f}万')
OUT['task_curve'] = tm_curve

print('\n=== 1c. 单价连续扫描（重优化）===')
pr_curve = []
for m in [0.85, 0.92, 1.00, 1.08, 1.15]:
    pp = build_params(price_mul=m); a = solve(pp, BASE_COV * 0.999, scene_floor=COVER_MIN, tlimit=120)
    if a is None: print(f'  单价×{m:.2f}: 不可行'); continue
    ev = evaluate(a, pp)
    pur = sum(pp['PUR'][(i, a[i])] for i in range(N_S) if a[i] is not None)
    pr_curve.append(dict(m=m, 成本=ev['经济成本'], 覆盖率=ev['覆盖率'], 台数=ev['台数'],
                         采购现金=round(pur, 2), 机型变更=sum(1 for i in range(N_S) if a[i] != REC_ASSIGN[i])))
    print(f'  单价×{m:.2f}: 成本{ev["经济成本"]:>8.1f} 采购现金{pur:>8.1f} 覆盖{100*ev["覆盖率"]:>7.2f}% 台{ev["台数"]} 变更{pr_curve[-1]["机型变更"]}站')
OUT['price_curve'] = pr_curve

# ============ 2. 滚动采购净现值规划 ============
print('\n=== 2. 滚动采购净现值规划（2027 折现，回收期至 2034）===')
YEARS = [2027, 2028, 2029]
SUBR = {2027: 0.30, 2028: 0.25, 2029: 0.15}
DISCR = {2027: 1.00, 2028: 0.88, 2029: 0.80}
LABR = {2027: 1.00, 2028: 1.08, 2029: 1.17}
HORIZON = 2034
df = lambda t: (1 + RATE) ** -(t - 2027)


def net_price(j, y):
    p = PRICE[j] * DISCR[y]
    return p - min(SUBR[y] * p, SUB_CAP)


def pv_flow(i, j, y):
    n = int(np.ceil(TASK[i] / EFF_CAP[j]))
    flow = -(n * net_price(j, y) + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER) * df(y)
    for t in range(y, HORIZON + 1):
        k = t - y
        om = OM[j] * ((1 - OM_WARRANTY_DISC) if k < WAR[j] else 1.0) * (OM_GROW ** k) + ELEC_YEAR
        flow += (HCOST[i] * LABR.get(t, LABR[2029]) - n * om) * df(t)
    return flow


FB = CONST['fallback']
PV = {(i, j, y): pv_flow(i, j, y) for i in range(N_S) for j in FEAS_LIST[i] for y in YEARS}
for _sid, _pid in FB.items():
    _i, _j = SIDS.index(_sid), PIDX[_pid]
    for _y in YEARS: PV[(_i, _j, _y)] = pv_flow(_i, _j, _y)
best_y, best_j = {}, {}
for i in range(N_S):
    if not FEAS_LIST[i]: continue
    v, j, y = max((PV[(i, j, y)], j, y) for j in FEAS_LIST[i] for y in YEARS)
    best_y[SIDS[i]], best_j[SIDS[i]] = y, j
print('  逐站独立最优部署年分布(推荐方案 %d 站):' % len(REC['方案']), dict(Counter([best_y[s] for s in best_y if REC['方案'].get(s)])))


def batch_year(i):
    sc = SCENE[i]
    if DANGER[i] in ('R4', 'R5') or sc in ('酒店商超服务', '医疗辅助'): return 2027
    if sc in ('养老陪护', '科普教育', '工业巡检'): return 2028
    return 2029


R1 = [(SIDS[i], REC_ASSIGN[i], 2027) for i in range(N_S) if REC_ASSIGN[i] is not None]
R2 = [(SIDS[i], REC_ASSIGN[i], batch_year(i)) for i in range(N_S) if REC_ASSIGN[i] is not None]
STN = [s for s in best_y if REC['方案'].get(s) is not None]   # 与 R1/R2 同一站点集，保证可比
R3 = [(s, best_j[s], best_y[s]) for s in STN]


def eval_plan(plan):
    tot = 0.0; cash = {y: 0.0 for y in YEARS}; cov_tl = []
    for s, j, y in plan:
        i = SIDS.index(s); n = int(np.ceil(TASK[i] / EFF_CAP[j]))
        tot += PV[(i, j, y)]
        cash[y] += n * net_price(j, y) + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER
    for y in YEARS:
        c = sum(TASK[SIDS.index(s)] for s, j, yy in plan if yy <= y)
        cov_tl.append(dict(year=y, 覆盖任务=round(c, 1), 覆盖率=round(c / TOT_TASK, 6)))
    # 累计净收益（2027 折现）：人工节省 - 采购 - 运维
    # 同时单独拆分「成本现值」与「收益现值」，保证 净 = 收益 - 成本 可勾稽
    npv_benefit = 0.0; cost_pv = 0.0; benefit_pv = 0.0
    for s, j, y in plan:
        i = SIDS.index(s); n = int(np.ceil(TASK[i] / EFF_CAP[j]))
        capex = (n * net_price(j, y) + SITE_RETRO + np.ceil(n / CHARGER_RATIO) * CHARGER) * df(y)
        npv_benefit -= capex; cost_pv += capex
        for t in range(y, HORIZON + 1):
            k = t - y
            om = OM[j] * ((1 - OM_WARRANTY_DISC) if k < WAR[j] else 1.0) * (OM_GROW ** k) + ELEC_YEAR
            ben = HCOST[i] * LABR.get(t, LABR[2029]) * df(t)
            cst = n * om * df(t)
            npv_benefit += ben - cst; benefit_pv += ben; cost_pv += cst
    return dict(净现值=round(npv_benefit, 2), 成本现值=round(cost_pv, 2), 收益现值=round(benefit_pv, 2),
                采购现金={str(k): round(v, 2) for k, v in cash.items()},
                覆盖率时间线=cov_tl, 站点数=len(plan), 年份分布=dict(sorted(Counter([y for _, _, y in plan]).items())))


plans = {}
for nm, pl in [('R1 2027一次性', R1), ('R2 三批滚动', R2), ('R3 逐站最优年', R3)]:
    e = eval_plan(pl)
    plans[nm] = dict(**e, plan=[(s, PIDS[j], y) for s, j, y in pl])
    print(f"  {nm}: 全周期净现值{e['净现值']:>9.1f} 万 | 采购现金{e['采购现金']} | 年份分布{e['年份分布']}")
OUT['plans'] = plans

base_pv = plans['R1 2027一次性']['净现值']
print('\n  统一口径（同一 %d 站）净现值差：' % len(REC['方案']), {k: round(v['净现值'] - base_pv, 2) for k, v in plans.items()})
OUT['plan_delta'] = {k: round(v['净现值'] - base_pv, 2) for k, v in plans.items()}

print('\n=== 2b. 2027 年度采购额度约束下 R1 是否可行 ===')
c27 = plans['R1 2027一次性']['采购现金']['2027']
print(f'  R1 2027 年采购与配套现金 {c27:.1f} 万 vs 当年额度 4000×0.85={YEAR_QUOTA*PURCH_RATIO:.0f} 万 → '
      f'{"超限，必须分批" if c27 > YEAR_QUOTA * PURCH_RATIO else "不超限"}')
OUT['r1_cash'] = dict(cash2027=round(c27, 2), cap=YEAR_QUOTA * PURCH_RATIO,
                      超限=bool(c27 > YEAR_QUOTA * PURCH_RATIO))

print('\n=== 2c. 延期一年的机会成本（推荐机型，2027 vs 2028 部署）===')
delay = []
for i in range(N_S):
    if REC_ASSIGN[i] is None: continue
    j = REC_ASSIGN[i]
    delay.append(dict(站点=SIDS[i], 场景=SCENE[i], 机型=PIDS[j],
                      延期损失=round(PV[(i, j, 2027)] - PV[(i, j, 2028)], 2)))   # 正值=提前部署多获净收益
delay.sort(key=lambda x: -x['延期损失'])
tot_delay = sum(x['延期损失'] for x in delay)
print(f'  合计提前一年多得净收益 {tot_delay:.1f} 万；逐站 {delay[0]["延期损失"]}~{delay[-1]["延期损失"]} 万；'
      f'均值 {tot_delay/len(delay):.1f} 万/站')
OUT['delay'] = dict(total=round(tot_delay, 2), mean=round(tot_delay / len(delay), 2), rows=delay)

print('\n=== 2d. 远期兜底扩展（2029 价格）===')
fb_rows = []
for sid, pid in FB.items():
    i = SIDS.index(sid); j = PIDX[pid]; n = int(np.ceil(TASK[i] / EFF_CAP[j]))
    fb_rows.append(dict(站点=sid, 场景=SCENE[i], 机型=pid, 台数=n,
                        采购2027=round(n * net_price(j, 2027), 2), 采购2029=round(n * net_price(j, 2029), 2),
                        净现值2027=round(PV[(i, j, 2027)], 2), 净现值2029=round(PV[(i, j, 2029)], 2)))
    print(f"  {sid} {SCENE[i]:6s} {pid}×{n}: 采购 {n*net_price(j,2027):.1f}→{n*net_price(j,2029):.1f} 万, "
          f"净现值 {PV[(i,j,2027)]:.1f}→{PV[(i,j,2029)]:.1f} 万")
OUT['fallback_pv'] = fb_rows

# ============ 3. 政策建议支撑 ============
print('\n=== 3. 效益与预算口径 ===')
ev0 = evaluate(REC_ASSIGN, BASE_PP, units=BASE_NU)
pur0 = sum(BASE_PP['PUR'][(i, REC_ASSIGN[i])] for i in range(N_S) if REC_ASSIGN[i] is not None)
marg = dict(每万元覆盖任务=round(ev0['覆盖任务'] / ev0['经济成本'], 4),
            每万元替代人力=round(ev0['替代人力'] / ev0['经济成本'], 4),
            静态回收期年=round(ev0['经济成本'] / ev0['节省人工成本'], 2),
            六年净收益=round(ev0['节省人工成本'] * LIFE - ev0['经济成本'], 2))
bud = dict(采购现金=round(pur0, 2), 采购上限=YEAR_QUOTA * PURCH_RATIO,
           采购额度使用率=round(pur0 / (YEAR_QUOTA * PURCH_RATIO), 4),
           首年运维=ev0['经济成本'] and round(sum(BASE_NU[(i, REC_ASSIGN[i])] * BASE_PP['om_y1'][REC_ASSIGN[i]]
                                                for i in range(N_S) if REC_ASSIGN[i] is not None), 2),
           总额使用率=round(ev0['经济成本'] / BUDGET_TOTAL, 4))
print('  边际效益:', marg)
print('  预算口径:', bud)
OUT['marginal'] = marg
OUT['budget'] = bud
OUT['base_eval'] = {k: v for k, v in ev0.items() if k != '方案'}

json.dump(OUT, open(_MWP('data', 'q4.json'), 'w'), ensure_ascii=False, indent=1)
print('\nQ4 done')
