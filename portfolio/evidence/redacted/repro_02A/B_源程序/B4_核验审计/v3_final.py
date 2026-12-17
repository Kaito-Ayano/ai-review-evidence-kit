# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, numpy as np, csv
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)
r2=[[c.value for c in r] for r in wb['02-附件2站点需求'].iter_rows()]
sites=[r for r in r2[2:] if r[0]]
r1=[[c.value for c in r] for r in wb['01-附件1产品库'].iter_rows()]
prods=[r for r in r1[2:] if r[0]]
r3=[[c.value for c in r] for r in wb['03-附件3适配矩阵'].iter_rows()]
pids=[str(x) for x in r3[1][2:] if x]
mat={row[0]:{pids[k]:v for k,v in enumerate(row[2:2+len(pids)])} for row in r3[2:] if row[0]}

# 位置语义（V3 实际）: 10危险 11负载 12时段 13续航 14精度 15泛化 16自由度 17阈值 18人力成本 19台数 20机型
SL=lambda r:r[10]; SDOF=lambda r:r[15]; SBAT=lambda r:r[12]; SPRE=lambda r:r[13]
SGEN=lambda r:r[14]; STH=lambda r:r[16]
P_DOF=lambda q:q[4]; P_LOAD=lambda q:q[5]; P_BAT=lambda q:q[7]
P_PRE=lambda q:q[8]; P_GEN=lambda q:q[10]
P_LOADf=lambda q,p: 200 if (p and q[0]=='R044') else q[5]

def feas(r,p,th50,loadfix):
    a=mat.get(r[0],{}).get(p[0],-1)
    if not isinstance(a,(int,float)) or a<0: return False
    if a < STH(r)*(50 if th50 else 1): return False
    if P_LOADf(p,loadfix) < r[11]: return False
    if P_DOF(p) < r[15]: return False
    if P_BAT(p) < r[12]: return False
    if P_PRE(p) > r[13]: return False
    if P_GEN(p) < r[14]: return False
    return True

print('col10(危险)样例:', [r[10] for r in sites[:4]])
print('col11(负载) 值域:', min(r[11] for r in sites), max(r[11] for r in sites))
print('col16(自由度)值域:', min(r[15] for r in sites), max(r[15] for r in sites))
print('col17(阈值)  值域:', min(r[16] for r in sites), max(r[16] for r in sites))
print()
for tag,(t50,lf) in {'阈原值/负载74.7':(False,False),'阈x50 /负载74.7':(True,False),
                     '阈原值/负载200':(False,True),'阈x50 /负载200':(True,True)}.items():
    F={r[0]:[p[0] for p in prods if feas(r,p,t50,lf)] for r in sites}
    tot=sum(len(v) for v in F.values()); emp=[k for k,v in F.items() if not v]
    nz=[len(v) for v in F.values()]
    print('%-18s 可行%4d (%.1f%%) 空集%-2d 单站 min/中位/max=%d/%.0f/%d  %s'
          % (tag, tot, 100*tot/1728, len(emp), min(nz), np.median(nz), max(nz), emp))

# 与现有 sites.csv 一致性
with open('[WORKSPACE]/data/sites.csv', encoding='utf-8-sig') as fh:
    cur={r['站点编号']:r for r in csv.DictReader(fh)}
print('\n=== V3 位置语义 vs 现有 sites.csv（逐站点关键字段）===')
diffs=[]
for r in sites:
    c=cur[r[0]]
    for name,v3pos,csvkey in [('最低负载',r[11],'最低负载'),('最低自由度',r[15],'最低自由度'),
                              ('最高定位精度',r[13],'最高定位精度'),('最低续航',r[12],'最低续航'),
                              ('最低泛化分',r[14],'最低泛化分'),('适配分阈值',r[16],'适配分阈值')]:
        if abs(float(v3pos)-float(c[csvkey]))>1e-9:
            diffs.append((r[0],csvkey,c[csvkey],v3pos))
print('  差异数:', len(diffs))
for d in diffs[:20]: print('   ', d)
