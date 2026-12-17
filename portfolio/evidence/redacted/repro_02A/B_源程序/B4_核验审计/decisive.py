# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
"""用正确映射重算可行域，与现行模型对比"""
import openpyxl, numpy as np, csv, json
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)
S=[[c.value for c in r] for r in wb['02-附件2站点需求'].iter_rows()][2:]
S=[r for r in S if r[0]]
P=[[c.value for c in r] for r in wb['01-附件1产品库'].iter_rows()][2:]
P=[r for r in P if r[0]]
M=[[c.value for c in r] for r in wb['03-附件3适配矩阵'].iter_rows()]
pids=[str(x) for x in M[1][2:] if x]
mat={r[0]:{pids[k]:(r[2+k] if isinstance(r[2+k],(int,float)) else -1) for k in range(len(pids))} for r in M[2:] if r[0]}

# 正确位置语义（已验证 S001: 9=R3危险 10=96负载 12=3续航 13=12精度 14=16泛化 15=6自由 16=1阈值 17=72成本 18=68台数）
def gate(s,q,th50=True,loadfix=True):
    a=mat.get(s[0],{}).get(q[0],-1)
    if a<0: return False
    if a < s[16]*(50 if th50 else 1): return False
    L = 200 if (loadfix and q[0]=='R044') else q[5]
    if L < s[10]: return False
    if q[4] < s[15]: return False
    if q[7] < s[12]: return False
    if q[8] > s[13]: return False
    if q[10] < s[14]: return False
    return True

print('=== 负载门槛 vs 产品最大负载 ===')
print('  站点负载 >74.7 的数量:', sum(1 for s in S if s[10]>74.7), '/36')
print('  这些站点:', [(s[0],s[10]) for s in S if s[10]>74.7])
print()
for tag,(t50,lf) in {'现行口径(阈1单位, 74.7)':(False,False),
                     '正确口径(阈x50, R044=200)':(True,True)}.items():
    F={s[0]:[q[0] for q in P if gate(s,q,t50,lf)] for s in S}
    emp=[k for k,v in F.items() if not v]
    nz=[len(v) for v in F.values()]
    tot=sum(nz)
    print('--- %s' % tag)
    print('    可行格 %d/1728 (%.1f%%)  空集%d  单站 min/中位/max=%d/%.0f/%d'
          % (tot,100*tot/1728,len(emp),min(nz),np.median(nz),max(nz)))
    print('    空集:', emp)
    # 分场景
    sc={}
    for s in S: sc.setdefault(s[1],[]).append(len(F[s[0]]))
    print('    分场景可行均值:', {k:round(np.mean(v),1) for k,v in sc.items()})
    print()
