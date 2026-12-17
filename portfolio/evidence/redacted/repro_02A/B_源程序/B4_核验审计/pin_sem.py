# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
"""用"可接受机型的最大能力"反推每个数值列的真实语义"""
import openpyxl, numpy as np
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx',data_only=True)
S=[r for r in [[c.value for c in x] for x in wb['02-附件2站点需求'].iter_rows()][2:] if r[0]]
P=[r for r in [[c.value for c in x] for x in wb['01-附件1产品库'].iter_rows()][2:] if r[0]]
pd={q[0]:q for q in P}
CAT={q[0]:q[2] for q in P}
LOAD={q[0]:q[5] for q in P}; DOF={q[0]:q[4] for q in P}
BAT={q[0]:q[7] for q in P}; PRE={q[0]:q[8] for q in P}; GEN={q[0]:q[10] for q in P}

# 每站可接受机型（idx19）里的最大/最小能力
print('站点 | 可接受类别 | 可接受机型中 负载max 自由度max 续航max 精度min 泛化max')
rows=[]
for r in S:
    cats=[c.strip() for c in str(r[19]).split(';')]
    ids=[k for k in pd if CAT[k] in cats]
    rows.append(dict(sid=r[0], cats=cats,
        Lmax=max(LOAD[k] for k in ids), Dmax=max(DOF[k] for k in ids),
        Bmax=max(BAT[k] for k in ids), Pmin=min(PRE[k] for k in ids), Gmax=max(GEN[k] for k in ids),
        vals=r))
for x in rows[:6]:
    print('  %s %s  负载≤%.1f 自由度≤%.0f 续航≤%.1f 精度≥%.2f 泛化≤%.0f' %
          (x['sid'], '/'.join(c[:4] for c in x['cats']), x['Lmax'],x['Dmax'],x['Bmax'],x['Pmin'],x['Gmax']))
print()
# 逐数值列检验：该列值是否 <= 可接受机型的最大能力（若是负载/自由度/续航等门槛，应当可行域非空）
print('=== 逐列检验：列值 vs 可接受机型能力（应满足"存在机型达标"）===')
numeric_idx=[i for i in range(20) if all(isinstance(r[i],(int,float)) for r in S)]
for i in numeric_idx:
    v=[r[i] for r in S]
    okL=sum(1 for k,x in enumerate(rows) if v[k] <= x['Lmax'])
    okD=sum(1 for k,x in enumerate(rows) if v[k] <= x['Dmax'])
    okB=sum(1 for k,x in enumerate(rows) if v[k] <= x['Bmax'])
    okG=sum(1 for k,x in enumerate(rows) if v[k] <= x['Gmax'])
    print('  idx%-2d 值域[%s,%s]  ≤负载max:%2d/36  ≤自由max:%2d/36  ≤续航max:%2d/36  ≥泛化:%2d/36'
          % (i, min(v), max(v), okL, okD, okB, okG))
