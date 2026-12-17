# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, numpy as np
# 用"位置语义"（V1 已四重验证的映射），V3 数据列位置未变
# V3 位置: 10=危险 11=人工成本 12=服务时段 13=续航 14=精度 15=泛化 16=自由度
#          17=适配分阈值 18=台数上限? 19=? 20=可接受机型
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)
r2=[[c.value for c in r] for r in wb['02-附件2站点需求'].iter_rows()]
sites=[r for r in r2[2:] if r[0]]
r1=[[c.value for c in r] for r in wb['01-附件1产品库'].iter_rows()]
prods=[r for r in r1[2:] if r[0]]
r3=[[c.value for c in r] for r in wb['03-附件3适配矩阵'].iter_rows()]
pids=[str(x) for x in r3[1][2:] if x]
mat={row[0]:{pids[k]:v for k,v in enumerate(row[2:2+len(pids)])} for row in r3[2:] if row[0]}

# 位置语义
SL   = lambda r: r[13]   # col14 精度 -> 实际"最高定位精度"
SDOF = lambda r: r[16]   # col17 -> 实际"最低自由度"(5~10)
SBAT = lambda r: r[12]   # col13 续航
SPRE = lambda r: r[13]   # col14
SGEN = lambda r: r[14]   # col15
STH  = lambda r: r[16]
print('col11 值域:', min(r[10] for r in sites), max(r[10] for r in sites))
print('col13(续航) :', sorted(set(r[12] for r in sites)))
print('col14(精度) :', sorted(set(r[13] for r in sites)))
print('col15(泛化) :', sorted(set(r[14] for r in sites)))
print('col16(?)    :', sorted(set(r[15] for r in sites)))
print('col17(阈值) :', sorted(set(r[16] for r in sites)))
print('col18(?)    :', sorted(set(r[17] for r in sites))[:6], '...')
print('col19(?)    :', sorted(set(r[18] for r in sites))[:6], '...')

# 产品表位置: 4自由度 5负载 6速度 7续航 8精度 10泛化 13单价 17产能
P_DOF=lambda q:q[4]; P_LOAD=lambda q:q[5]; P_BAT=lambda q:q[7]
P_PRE=lambda q:q[8]; P_GEN=lambda q:q[10]

print('\n=== 用位置语义（DAG 自由度=col17, 精度=col14）尝试可行域 ===')
def feas(r,p,th50,loadfix):
    a=mat.get(r[0],{}).get(p[0],-1)
    if not isinstance(a,(int,float)) or a<0: return False
    th = r[16]*(50 if th50 else 1)
    if a < th: return False
    L = 200 if (loadfix and p[0]=='R044') else P_LOAD(p)
    if L < r[10]: return False                  # col11 当负载(22~128)
    if P_DOF(p) < r[16]: return False           # col17 当自由度
    if P_BAT(p) < r[12]: return False
    if P_PRE(p) > r[13]: return False
    if P_GEN(p) < r[14]: return False
    return True

for tag,(t50,lf) in {'阈原值/负载74.7':(False,False),'阈x50/负载74.7':(True,False),
                     '阈原值/负载200':(False,True),'阈x50/负载200':(True,True)}.items():
    F={r[0]:[p[0] for p in prods if feas(r,p,t50,lf)] for r in sites}
    tot=sum(len(v) for v in F.values()); emp=[k for k,v in F.items() if not v]
    print('%-18s 可行%4d (%.1f%%)  空集%d %s' % (tag, tot, 100*tot/1728, len(emp), emp[:6]))
