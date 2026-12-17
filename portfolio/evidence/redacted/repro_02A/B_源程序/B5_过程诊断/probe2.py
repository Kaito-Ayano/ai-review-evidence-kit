# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
import sys
sys.path.insert(0, '[WORKSPACE]/sandbox')
import numpy as np
from common import *
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.metrics import silhouette_score

Xc = np.column_stack([DOF, LOAD, SPEED, BATT, -PREC, GEN, PRICE, OM])
Xs = StandardScaler().fit_transform(Xc)
for k in [3, 4, 5]:
    km = KMeans(n_clusters=k, n_init=50, random_state=42).fit(Xs)
    print(f'\n--- K={k} sil={silhouette_score(Xs, km.labels_):.4f} ---')
    for c in sorted(range(k), key=lambda c: -PRICE[km.labels_==c].mean()):
        m = km.labels_ == c
        comp = {t: int(sum(1 for j in range(N_P) if m[j] and CAT[j]==t)) for t in set(CAT)}
        comp = {a:b for a,b in comp.items() if b}
        print(f'  簇(均价{PRICE[m].mean():6.1f},n={m.sum():2d}) {comp} 性能{((MinMaxScaler().fit_transform(np.column_stack([DOF,LOAD,SPEED,BATT,-PREC,GEN])).mean(1)*100)[m].mean()):.0f}')

# 门槛淘汰诊断
print('\n=== 门槛淘汰诊断（矩阵可行 → 门槛淘汰）===')
for i in range(N_S):
    jm = np.where(A[i] >= 0)[0]
    jf = np.where(FEAS3[i])[0]
    if len(jm) > 0 and len(jf) == 0:
        # 找出每个可行机型被哪条门槛淘汰
        reasons = []
        for j in jm:
            r = []
            if A[i,j] < Q_ADAPT[i]: r.append('适配%.0f<%.0f' % (A[i,j], Q_ADAPT[i]))
            if LOAD[j] < Q_LOAD[i]: r.append('负载')
            if DOF[j] < Q_DOF[i]: r.append('DOF')
            if BATT[j] < Q_BATT[i]: r.append('续航')
            if PREC[j] > Q_PREC[i]: r.append('精度%.2f>%.1f' % (PREC[j], Q_PREC[i]))
            if GEN[j] < Q_GEN[i]: r.append('泛化')
            reasons.append((PIDS[j], A[i,j], ';'.join(r)))
        print(f'{SIDS[i]} {SCENE[i]} 适配阈值{Q_ADAPT[i]} 可行{len(jm)}个:')
        for x in reasons[:4]: print('   ', x)

# 各场景门槛淘汰率
print('\n=== 各场景：矩阵可行机型 → 门槛后可行机型 ===')
for sc in SCENES:
    idx = [i for i in range(N_S) if SCENE[i]==sc]
    ms = set(j for i in idx for j in range(N_P) if A[i,j]>=0)
    fs = set(j for i in idx for j in range(N_P) if FEAS3[i,j])
    print(f'{sc:<8} 矩阵{len(ms):>2} → 门槛{len(fs):>2}  淘汰率{100*(1-len(fs)/len(ms)):5.1f}%  集合:{sorted(fs)}')

# 站点最小配置台数（用该站可行机型中产能最大的）
print('\n=== 站点最小配置台数分布 ===')
need = []
for i in range(N_S):
    jf = np.where(FEAS3[i])[0]
    if len(jf) == 0:
        need.append((SIDS[i], None)); continue
    need.append((SIDS[i], int(np.ceil(TASK[i] / EFF_CAP[jf].max()))))
from collections import Counter
c = Counter(x[1] for x in need)
print(dict(sorted(c.items(), key=lambda z: (z[0] is None, z[0]))))
print('单台即覆盖的站点数:', sum(1 for x in need if x[1]==1))
print('总最小台数(空集站按0计):', sum(x[1] for x in need if x[1]))
