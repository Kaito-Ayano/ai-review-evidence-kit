# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
"""最终语义判定：二选一，看哪个能产出"符合说明页已知事实"的结果"""
import openpyxl, numpy as np
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx',data_only=True)
S=[r for r in [[c.value for c in x] for x in wb['02-附件2站点需求'].iter_rows()][2:] if r[0]]
P=[r for r in [[c.value for c in x] for x in wb['01-附件1产品库'].iter_rows()][2:] if r[0]]
M=[[c.value for c in r] for r in wb['03-附件3适配矩阵'].iter_rows()]
pids=[str(x) for x in M[1][2:] if x]
mat={r[0]:{pids[k]:(r[2+k] if isinstance(r[2+k],(int,float)) else -1) for k in range(len(pids))} for r in M[2:] if r[0]}
CAT={q[0]:q[2] for q in P}
L={q[0]:q[5] for q in P}; D={q[0]:q[4] for q in P}; B={q[0]:q[7] for q in P}
PR={q[0]:q[8] for q in P}; G={q[0]:q[10] for q in P}

print('说明页关键校验项：')
print('  ① 矩阵不可行占比 64.9%  → 可行应为 35.1% = 607 格')
print('  ② 各场景可行机型数: 工业25 酒店31 养老39 医疗18 政务26 应急8 科普38')
print()
# 矩阵层可行（仅 -1 判定）
print('【矩阵层】实际非-1 格数:', sum(1 for s in S for q in P if isinstance(mat.get(s[0],{}).get(q[0],-1),(int,float)) and mat[s[0]][q[0]]>=0))
print('        不可行占比: %.1f%%' % (100*sum(1 for s in S for q in P if mat.get(s[0],{}).get(q[0],-1)==-1)/1728))
print()
# 各场景"矩阵层可行机型数"（说明页口径）
print('【各场景矩阵层可行机型数】说明页 vs 实算：')
for sc in ['工业巡检','酒店商超服务','养老陪护','医疗辅助','政务接待','应急救援','科普教育']:
    ids=[s[0] for s in S if s[1]==sc]
    if not ids: continue
    f=set()
    for sid in ids:
        for q in P:
            a=mat.get(sid,{}).get(q[0],-1)
            if isinstance(a,(int,float)) and a>=0: f.add(q[0])
    print('  %-6s 实算 %2d 款' % (sc, len(f)))
