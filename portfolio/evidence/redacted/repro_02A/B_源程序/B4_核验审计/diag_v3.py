# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, json, numpy as np
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)

ws2=wb['02-附件2站点需求']; r2=[[c.value for c in r] for r in ws2.iter_rows()]
sites=[r for r in r2[2:] if r[0]]
ws1=wb['01-附件1产品库']; r1=[[c.value for c in r] for r in ws1.iter_rows()]
prods=[r for r in r1[2:] if r[0]]
ws3=wb['03-附件3适配矩阵']; r3=[[c.value for c in r] for r in ws3.iter_rows()]
pids=[str(x) for x in r3[1][2:] if x]
mat={}
for row in r3[2:]:
    if not row[0]: continue
    mat[row[0]] = {pids[k]: float(v) for k,v in enumerate(row[2:2+len(pids)]) if isinstance(v,(int,float))}

PID=[p[0] for p in prods]
LOAD={p[0]:p[5] for p in prods}; DOF={p[0]:p[4] for p in prods}
BATT={p[0]:p[7] for p in prods}; PREC={p[0]:p[8] for p in prods}; GEN={p[0]:p[10] for p in prods}

print('=== 站点负载门槛 Q_LOAD 分布 ===')
loads=sorted(set(r[10] for r in sites))
print('  取值:', loads)
over=[(r[0], r[10]) for r in sites if r[10] > 74.7]
print('  Q_LOAD > 74.7 的站点数:', len(over), over)
over2=[(r[0], r[10]) for r in sites if r[10] > 128-0.01]
print('  Q_LOAD > 128:', len(over2))

def gate(s, pid, use50, load_fix):
    r=s
    th = r[16]*(50 if use50 else 1)
    a = mat.get(r[0],{}).get(pid, -1)
    if a < 0 or a < th: return False
    L = LOAD[pid]
    if load_fix and pid=='R044': L=200
    if L < r[10]: return False
    if DOF[pid] < r[15]: return False
    if BATT[pid] < r[12]: return False
    if PREC[pid] > r[13]: return False
    if GEN[pid] < r[14]: return False
    return True

for tag,(u50,lf) in {'A 现行(阈原值, 负载74.7)':(False,False),
                     'B 仅修阈值x50':(True,False),
                     'C 仅修负载200':(False,True),
                     'D 两条都修':(True,True)}.items():
    F={s[0]:[p for p in PID if gate(s,p,u50,lf)] for s in sites}
    tot=sum(len(v) for v in F.values())
    empty=[k for k,v in F.items() if not v]
    print('\n--- %s ---' % tag)
    print('  可行格数 %d / 1728 (%.1f%%)' % (tot, 100*tot/1728))
    print('  空集站点 %d: %s' % (len(empty), empty))
    nz=[len(v) for v in F.values()]
    print('  单站可行数 min/中位/max: %d / %.0f / %d' % (min(nz), np.median(nz), max(nz)))
