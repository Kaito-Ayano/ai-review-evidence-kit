# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)
ws2=wb['02-附件2站点需求']; r2=[[c.value for c in r] for r in ws2.iter_rows()]
sites=[r for r in r2[2:] if r[0]]
ws1=wb['01-附件1产品库']; r1=[[c.value for c in r] for r in ws1.iter_rows()]
prods=[r for r in r1[2:] if r[0]]
ws3=wb['03-附件3适配矩阵']; r3=[[c.value for c in r] for r in ws3.iter_rows()]
pids=[str(x) for x in r3[1][2:] if x]
print('pids n=',len(pids), pids[:3], pids[-3:])
print('matrix rows:', [r[0] for r in r3[2:]][:5])
row0=r3[2]
print('row0 first 8:', row0[:8])

s={r[0]:r for r in sites}['S005']
p={q[0]:q for q in prods}
mat={}
for row in r3[2:]:
    if not row[0]: continue
    mat[row[0]]={pids[k]:v for k,v in enumerate(row[2:2+len(pids)])}
print('\nS005 matrix row len:', len(mat.get('S005',{})))
vals=[v for v in mat['S005'].values() if isinstance(v,(int,float))]
print('S005 矩阵非-1格数:', sum(1 for v in vals if v!=-1), '/', len(vals))
print('S005 前12格:', list(mat['S005'].items())[:12])

# 逐门槛统计：每个门槛会淘汰多少（在矩阵可行基础上）
print('\n=== 逐门槛淘汰统计（矩阵非-1 = 607 格）===')
cL=cD=cB=cP=cG=0
tot=0
for r in sites:
    for q in prods:
        a=mat.get(r[0],{}).get(q[0],-1)
        if not isinstance(a,(int,float)) or a<0: continue
        tot+=1
        if not (q[5] >= r[10]): cL+=1
        if not (q[4] >= r[15]): cD+=1
        if not (q[7] >= r[12]): cB+=1
        if not (q[8] <= r[13]): cP+=1
        if not (q[10]>= r[14]): cG+=1
print('矩阵可行格 %d' % tot)
print('负载不满足 %d, 自由度 %d, 续航 %d, 精度 %d, 泛化 %d' % (cL,cD,cB,cP,cG))
print('\n站点负载门槛 vs 产品最大负载74.7:')
bad=[(r[0], r[10]) for r in sites if r[10] > 74.7]
print('  超限站点', len(bad), bad)
