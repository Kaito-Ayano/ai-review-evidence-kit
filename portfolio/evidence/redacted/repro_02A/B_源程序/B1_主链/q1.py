# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""问题一（终版 v2）：描述统计、聚类分层、场景需求结构与供需缺口量化清单"""
import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts):
    return _os.path.join(_ROOT, *parts)
import sys, json
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import numpy as np
from common import *
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.metrics import silhouette_score, adjusted_rand_score
from scipy import stats

OUT = {}
cats = ['双足人形', '轮式双臂', '四足', '轮式单臂', '履带特种']

# ---------- 1 描述统计 ----------
feats = {'自由度(DOF)': DOF, '额定负载(kg)': LOAD, '移动速度(m/s)': SPEED,
         '续航(h)': BATT, '重复定位精度(mm)': PREC, '智能泛化评分': GEN,
         '单价(万元/台)': PRICE, '年运维(万元/台·年)': OM, '质保(年)': WAR,
         'TRL成熟度': TRL, '单台日均产能(单/日)': CAP}
OUT['desc'] = [dict(指标=k, 均值=round(v.mean(), 2), 标准差=round(v.std(ddof=1), 2),
                    最小值=round(v.min(), 2), 中位数=round(float(np.median(v)), 2),
                    最大值=round(v.max(), 2), 变异系数=round(v.std(ddof=1)/v.mean(), 3),
                    偏度=round(float(stats.skew(v)), 3)) for k, v in feats.items()]
OUT['catstat'] = [dict(类别=c, 数量=int((np.array(CAT) == c).sum()),
                       均价=round(PRICE[np.array(CAT) == c].mean(), 1),
                       均负载=round(LOAD[np.array(CAT) == c].mean(), 1),
                       均自由度=round(DOF[np.array(CAT) == c].mean(), 1),
                       均精度=round(PREC[np.array(CAT) == c].mean(), 2),
                       均泛化=round(GEN[np.array(CAT) == c].mean(), 1),
                       均续航=round(BATT[np.array(CAT) == c].mean(), 1),
                       均TRL=round(TRL[np.array(CAT) == c].mean(), 1),
                       均产能=round(CAP[np.array(CAT) == c].mean(), 1),
                       均防护=int(IPLV[np.array(CAT) == c].mean()),
                       防爆台数=int(EXPL[np.array(CAT) == c].sum()))
                   for c in cats]

# ---------- 2 价格—性能关系 ----------
perf_n = MinMaxScaler().fit_transform(np.column_stack([DOF, LOAD, SPEED, BATT, -PREC, GEN]))
PERF_IDX = perf_n.mean(1) * 100
CP = PERF_IDX / PRICE
OUT['perf_idx'] = {PIDS[j]: round(float(PERF_IDX[j]), 2) for j in range(N_P)}
OUT['cp'] = {PIDS[j]: round(float(CP[j]), 3) for j in range(N_P)}
OUT['corr'] = dict(spearman=round(float(stats.spearmanr(PRICE, PERF_IDX)[0]), 4),
                   pearson=round(float(stats.pearsonr(PRICE, PERF_IDX)[0]), 4),
                   kendall=round(float(stats.kendalltau(PRICE, PERF_IDX)[0]), 4))

# ---------- 3 聚类：K=4 主方案（轮廓最优区间内且物理可解释）----------
Xc = np.column_stack([DOF, LOAD, SPEED, BATT, -PREC, GEN, PRICE, OM])
Xs = StandardScaler().fit_transform(Xc)
KS = range(2, 9)
sil = {}
for k in KS:
    km = KMeans(n_clusters=k, n_init=50, random_state=42).fit(Xs)
    sil[k] = round(float(silhouette_score(Xs, km.labels_)), 4)
OUT['silhouette'] = {str(k): v for k, v in sil.items()}

K = 4
lab = KMeans(n_clusters=K, n_init=100, random_state=42).fit(Xs).labels_
order = sorted(range(K), key=lambda c: -PRICE[lab == c].mean())
# 均价降序第 1..4 簇，实测构成依次为：履带特种 / 双足人形 / 轮式双臂+单臂 / 四足
NAMES = ['特种专用', '旗舰型', '性价比主力', '经济机动型']
NAME = {order[i]: NAMES[i] for i in range(K)}
clusters = []
for c in order:
    m = lab == c
    comp = {t: int(sum(1 for j in range(N_P) if m[j] and CAT[j] == t)) for t in cats}
    clusters.append(dict(name=NAME[c], n=int(m.sum()), ids=[PIDS[j] for j in range(N_P) if m[j]],
                         均价=round(PRICE[m].mean(), 1), 价min=round(PRICE[m].min(), 1),
                         价max=round(PRICE[m].max(), 1), 均性能=round(float(PERF_IDX[m].mean()), 1),
                         均泛化=round(GEN[m].mean(), 1), 均TRL=round(TRL[m].mean(), 1),
                         均负载=round(LOAD[m].mean(), 1), 均精度=round(PREC[m].mean(), 2),
                         均续航=round(BATT[m].mean(), 1), 均产能=round(CAP[m].mean(), 1),
                         均运维=round(OM[m].mean(), 1), 均性价比=round(float(CP[m].mean()), 3),
                         构成={a: b for a, b in comp.items() if b}))
OUT['clusters'] = clusters
OUT['labels'] = {PIDS[j]: NAME[lab[j]] for j in range(N_P)}
OUT['ari'] = round(float(adjusted_rand_score(
    lab, AgglomerativeClustering(n_clusters=K, linkage='ward').fit(Xs).labels_)), 4)

# ---------- 4 场景需求结构 + 缺口 ----------
tot_task = TASK.sum()
demand = []
for sc in SCENES:
    idx = [i for i in range(N_S) if SCENE[i] == sc]
    ms = set(j for i in idx for j in range(N_P) if A[i, j] >= 0)
    fs = set(j for i in idx for j in range(N_P) if FEAS3[i, j])
    tk, hc, lb = float(TASK[idx].sum()), float(HCOST[idx].sum()), float(LABOR[idx].sum())
    share = np.array([sum(1 for i in idx if FEAS3[i, j]) for j in sorted(fs)], dtype=float)
    hhi = float(((share / share.sum()) ** 2).sum()) if len(share) else 1.0
    demand.append(dict(场景=sc, 站数=len(idx), 任务量=round(tk, 1),
                       任务占比=round(100 * tk / tot_task, 2), 可替代人力=int(lb),
                       人工成本=round(hc, 1), 单位任务人工成本=round(hc / tk, 3),
                       可行机型_矩阵=len(ms), 可行机型_门槛=len(fs),
                       收缩率=round(1 - len(fs) / len(ms), 4), HHI=round(hhi, 4),
                       缺口强度_矩阵=round(tk / len(ms), 2),
                       缺口强度_门槛=round(tk / max(len(fs), 1), 2),
                       危险等级=sorted(set(DANGER[i] for i in idx)),
                       均危险指数=round(float(np.mean([DANGER_W[DANGER[i]] for i in idx])), 2),
                       门槛后机型=sorted(PIDS[j] for j in fs)))
OUT['demand'] = demand

# ---------- 5 站点级缺口清单 ----------
site_gap = []
for i in range(N_S):
    jf = np.where(FEAS3[i])[0]
    rec = dict(站点=SIDS[i], 场景=SCENE[i], 危险=DANGER[i], 任务=round(float(TASK[i]), 1),
               人工成本=round(float(HCOST[i]), 1), 可行机型=int(len(jf)),
               台数上限=int(CAPMAX[i]), 缺口类型='')
    if len(jf) == 0:
        rec.update(缺口类型='门槛后无可行产品', 需台数=None, 最优适配=None, 最优机型='—',
                   单台有效产能=None, 台数松弛=None)
    else:
        jb = jf[np.argmax(A[i, jf])]
        need = int(np.ceil(TASK[i] / EFF_CAP[jb]))
        rec.update(需台数=need, 最优适配=round(float(A[i, jb]), 1), 最优机型=PIDS[jb],
                   单台有效产能=round(float(EFF_CAP[jb]), 1), 台数松弛=int(CAPMAX[i]) - need,
                   缺口类型='产能不足' if need > CAPMAX[i] else '')
    site_gap.append(rec)
OUT['site_gap'] = site_gap

# ---------- 6 综合缺口强度指数 GSI ----------
raw = np.array([[d['任务量'], d['单位任务人工成本'], d['均危险指数'],
                 d['缺口强度_门槛'], d['收缩率']] for d in demand])
rn = MinMaxScaler().fit_transform(raw)
W = np.array([0.25, 0.15, 0.25, 0.20, 0.15])
GSI = rn @ W
for k, d in enumerate(demand):
    d['GSI'] = round(float(GSI[k]), 4)
OUT['gsi_weights'] = dict(任务规模=0.25, 单位人工成本=0.15, 危险等级=0.25,
                          供给缺口强度=0.20, 供给收缩率=0.15)
OUT['rank_gsi'] = [d['场景'] for d in sorted(demand, key=lambda x: -x['GSI'])]

json.dump(OUT, open(_MWP('data', 'q1.json'), 'w'), ensure_ascii=False, indent=1)

print('=== 聚类 K=4 ===')
for c in clusters:
    print(f"{c['name']:<8} n={c['n']:>2} 均价{c['均价']:>6.1f}({c['价min']}-{c['价max']}) 性能{c['均性能']:>4.1f} "
          f"运维{c['均运维']:>4.1f} 性价比{c['均性价比']:.3f} {c['构成']}")
    print('   ', c['ids'])
print('轮廓系数:', sil, '| Ward-ARI:', OUT['ari'])
print('\n价格—性能相关:', OUT['corr'])
print('\n=== 场景需求与缺口 ===')
for d in demand:
    print(f"{d['场景']:<8} 站{d['站数']} 任务{d['任务量']:>6}({d['任务占比']:>5}%) 成本{d['人工成本']:>6} "
          f"矩阵{d['可行机型_矩阵']:>2}→门槛{d['可行机型_门槛']:>2}(收缩{d['收缩率']:>5.1%}) HHI{d['HHI']:.3f} "
          f"缺口{d['缺口强度_矩阵']:>5}/{d['缺口强度_门槛']:>6} GSI{d['GSI']:.3f}")
print('\nGSI 排序:', OUT['rank_gsi'])
print('\n缺口站点:', [(g['站点'], g['场景'], g['缺口类型']) for g in site_gap if g['缺口类型']])
print('单台覆盖站数:', sum(1 for g in site_gap if g.get('需台数') == 1),
      '| 需2台:', sum(1 for g in site_gap if g.get('需台数') == 2))
