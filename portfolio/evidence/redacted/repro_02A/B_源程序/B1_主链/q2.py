# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""问题二：综合评价体系 + 熵权/AHP 组合赋权 + TOPSIS 排序 + 权重扰动灵敏度"""
import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts):
    return _os.path.join(_ROOT, *parts)
import sys, json
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np
from common import *
from scipy import stats

OUT = {}
PIDS_A = np.array(PIDS)

# ================= 1. 指标体系 =================
# 适配性之① 场景适配分：矩阵层可行站点的任务量加权适配分（不可行站点贡献 0）
# 适配性之② 任务可达率：门槛后仍可行的站点任务量占全部任务量比重
ADAPT_W = np.zeros(N_P)
REACH = np.zeros(N_P)
for j in range(N_P):
    ADAPT_W[j] = sum(A[i, j] * TASK[i] for i in range(N_S) if A[i, j] >= 0) / TASK.sum()
    REACH[j] = sum(TASK[i] for i in range(N_S) if FEAS3[i, j]) / TASK.sum()

# 安全合规：防护等级标准化 0.7 + 防爆认证 0.3
IP_N = (IPLV - IPLV.min()) / (IPLV.max() - IPLV.min())
SAFE = 0.7 * IP_N + 0.3 * EXPL

RAW = {
    '自由度':   (DOF,      +1), '负载': (LOAD, +1), '速度': (SPEED, +1),
    '续航':     (BATT,     +1), '精度': (PREC, -1), '泛化': (GEN,   +1),
    '单价':     (PRICE,    -1), '年运维': (OM, -1), '质保': (WAR,   +1),
    '场景适配分': (ADAPT_W, +1), '任务可达率': (REACH, +1),
    '安全合规': (SAFE,     +1), 'TRL成熟度': (TRL, +1),
}
LEVEL1 = {'性能': ['自由度', '负载', '速度', '续航', '精度', '泛化'],
          '经济': ['单价', '年运维', '质保'],
          '适配性': ['场景适配分', '任务可达率'],
          '安全合规': ['安全合规'],
          'TRL成熟度': ['TRL成熟度']}
NAMES = list(RAW.keys())
L1 = list(LEVEL1.keys())

def minmax(v, dirn):
    x = np.asarray(v, float); lo, hi = x.min(), x.max()
    z = (x - lo) / (hi - lo) if hi > lo else np.zeros_like(x)
    return z if dirn > 0 else 1 - z

Z = np.column_stack([minmax(v, d) for v, d in RAW.values()])

# ================= 2. 熵权法 =================
Zp = Z + 1e-9
Pmat = Zp / Zp.sum(0)
E = -np.sum(Pmat * np.log(Pmat), axis=0) / np.log(N_P)
w_ent = (1 - E) / (1 - E).sum()

# ================= 3. AHP =================
AHP_M = np.array([[1, 2, 3, 4, 5], [1/2, 1, 2, 3, 4], [1/3, 1/2, 1, 2, 3],
                  [1/4, 1/3, 1/2, 1, 2], [1/5, 1/4, 1/3, 1/2, 1]], float)
vals, vecs = np.linalg.eig(AHP_M)
kmax = vals.real.max()
w1 = np.abs(vecs[:, vals.real.argmax()].real); w1 /= w1.sum()
CI = (kmax - 5) / 4; CR = CI / 1.12

w_ahp = np.zeros(len(NAMES))
for li, lv in enumerate(L1):
    idx = [NAMES.index(m) for m in LEVEL1[lv]]
    w_ahp[idx] = w1[li] * (w_ent[idx] / w_ent[idx].sum())

w_comb = 0.5 * w_ent + 0.5 * w_ahp
w_comb /= w_comb.sum()
w_l1 = np.array([w_comb[[NAMES.index(m) for m in LEVEL1[lv]]].sum() for lv in L1])

OUT['ahp'] = dict(weights={lv: round(float(w1[i]), 4) for i, lv in enumerate(L1)},
                  lambda_max=round(float(kmax), 4), CI=round(float(CI), 4), CR=round(float(CR), 4))
OUT['w_entropy'] = {NAMES[k]: round(float(w_ent[k]), 4) for k in range(len(NAMES))}
OUT['w_ahp2'] = {NAMES[k]: round(float(w_ahp[k]), 4) for k in range(len(NAMES))}
OUT['w_comb'] = {NAMES[k]: round(float(w_comb[k]), 4) for k in range(len(NAMES))}
OUT['w_level1'] = {lv: round(float(w_l1[i]), 4) for i, lv in enumerate(L1)}

# ================= 4. TOPSIS =================
def topsis(W, Zm):
    V = Zm * W
    dp = np.sqrt(((V - V.max(0)) ** 2).sum(1))
    dn = np.sqrt(((V - V.min(0)) ** 2).sum(1))
    return dn / (dp + dn)

C = topsis(w_comb, Z)
rank = stats.rankdata(-C, method='min').astype(int)
q1 = json.load(open(_MWP('data', 'q1.json')))

OUT['topsis'] = sorted([dict(排名=int(rank[j]), 产品=PIDS[j], 型号=MODEL[j], 类别=CAT[j],
                             分层=q1['labels'][PIDS[j]], 得分=round(float(C[j]), 4),
                             单价=round(float(PRICE[j]), 1), 年运维=round(float(OM[j]), 1),
                             质保=round(float(WAR[j]), 0), 自由度=round(float(DOF[j]), 0),
                             负载=round(float(LOAD[j]), 1), 续航=round(float(BATT[j]), 1),
                             精度=round(float(PREC[j]), 2), 泛化=round(float(GEN[j]), 1),
                             适配=round(float(ADAPT_W[j]), 2), 可达率=round(float(REACH[j]), 3),
                             TRL=round(float(TRL[j]), 1), 防护=int(IPLV[j]), 防爆=int(EXPL[j]))
                        for j in range(N_P)], key=lambda x: x['排名'])

print('=== AHP 一致性 ===', OUT['ahp'])
print('一级合成权重:', OUT['w_level1'])
print('\n=== 二级组合权重 ===')
for k in NAMES:
    print(f"  {k:<8} 熵权{w_ent[NAMES.index(k)]:>7.4f} AHP{w_ahp[NAMES.index(k)]:>7.4f} 组合{w_comb[NAMES.index(k)]:>7.4f}")

print('\n=== TOPSIS 前 20 ===')
for r in OUT['topsis'][:20]:
    print(f"#{r['排名']:>2} {r['产品']} {r['型号']:<7}{r['类别']:<5}{r['分层']:<6} 分{r['得分']:.4f} "
          f"价{r['单价']:>6.1f} 适配{r['适配']:>5.1f} 可达{r['可达率']:>5.1%} 泛化{r['泛化']:>3.0f} "
          f"精度{r['精度']:>5.2f} 续航{r['续航']:>4.1f} TRL{r['TRL']:.0f}")

TOP15 = [r['产品'] for r in OUT['topsis'][:15]]
print('\nTOP15:', TOP15)
print('类别构成:', {c: sum(1 for r in OUT['topsis'][:15] if r['类别'] == c) for c in set(CAT)})
print('分层构成:', {c: sum(1 for r in OUT['topsis'][:15] if r['分层'] == c) for c in set(q1['labels'].values())})

# ================= 5. 权重扰动 =================
rng = np.random.default_rng(2027)
base = stats.rankdata(-C, method='min')
NMC = 5000
cnt = {p: 0 for p in PIDS}; rhos = []
for _ in range(NMC):
    pert = w_l1 * (1 + rng.uniform(-0.30, 0.30, len(w_l1))); pert /= pert.sum()
    wp = np.zeros(len(NAMES))
    for li, lv in enumerate(L1):
        idx = [NAMES.index(m) for m in LEVEL1[lv]]
        wp[idx] = pert[li] * (w_comb[idx] / w_comb[idx].sum())
    Cp = topsis(wp, Z)
    for p in PIDS_A[np.argsort(-Cp)[:15]]:
        cnt[p] += 1
    rhos.append(stats.spearmanr(base, stats.rankdata(-Cp))[0])

freq = sorted(cnt.items(), key=lambda kv: -kv[1])
OUT['sens'] = dict(n=NMC, rho_mean=round(float(np.mean(rhos)), 4),
                   rho_min=round(float(np.min(rhos)), 4),
                   rho_p5=round(float(np.percentile(rhos, 5)), 4),
                   rho_p95=round(float(np.percentile(rhos, 95)), 4),
                   top15_freq={p: round(v / NMC, 4) for p, v in freq})
print(f'\n=== 权重±30% 蒙特卡洛 (n={NMC}) ===')
print('ρ 均值%.4f 最小%.4f 5%%分位%.4f' % (np.mean(rhos), np.min(rhos), np.percentile(rhos, 5)))
print('TOP15 稳定成员(频次≥80%):', [p for p, v in freq if v / NMC >= 0.8])
print('边缘成员(频次<20%):', [p for p in TOP15 if cnt[p] / NMC < 0.2])
for p, v in freq[:18]:
    print(f'  {p} {v/NMC:.3f}', end=' |')
print()

# 单指标剔除
print('\n=== 单指标剔除 ===')
drop_res = {}
for k in NAMES:
    idx = [i for i in range(len(NAMES)) if NAMES[i] != k]
    wz = w_comb[idx] / w_comb[idx].sum()
    Cz = topsis(wz, Z[:, idx])
    ov = len(set(PIDS_A[np.argsort(-Cz)[:15]]) & set(TOP15)) / 15
    drop_res[k] = dict(overlap=round(ov, 3),
                       rho=round(float(stats.spearmanr(base, stats.rankdata(-Cz))[0]), 4))
    print(f'  剔除 {k:<8} 重合{ov:.2f} ρ={drop_res[k]["rho"]:.3f}')
OUT['drop'] = drop_res

# 对照
Ceq = topsis(np.ones(len(NAMES)) / len(NAMES), Z)
SAW = Z @ w_comb
OUT['alt'] = dict(eq_top15=[PIDS[j] for j in np.argsort(-Ceq)[:15]],
                  saw_top15=[PIDS[j] for j in np.argsort(-SAW)[:15]],
                  rho_eq=round(float(stats.spearmanr(base, stats.rankdata(-Ceq))[0]), 4),
                  rho_saw=round(float(stats.spearmanr(base, stats.rankdata(-SAW))[0]), 4))
print('\n等权TOPSIS ρ=%.4f 重合%d/15 | 加权和法 ρ=%.4f 重合%d/15'
      % (OUT['alt']['rho_eq'], len(set(OUT['alt']['eq_top15']) & set(TOP15)),
         OUT['alt']['rho_saw'], len(set(OUT['alt']['saw_top15']) & set(TOP15))))

json.dump(OUT, open(_MWP('data', 'q2.json'), 'w'), ensure_ascii=False, indent=1)
np.save(_MWP('data', 'Z.npy'), Z)
print('\nQ2 done')
