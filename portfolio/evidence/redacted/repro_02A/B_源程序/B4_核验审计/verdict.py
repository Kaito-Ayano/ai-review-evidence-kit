# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, numpy as np, json
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx',data_only=True)
S=[r for r in [[c.value for c in x] for x in wb['02-附件2站点需求'].iter_rows()][2:] if r[0]]
P=[r for r in [[c.value for c in x] for x in wb['01-附件1产品库'].iter_rows()][2:] if r[0]]
M=[[c.value for c in r] for r in wb['03-附件3适配矩阵'].iter_rows()]
pids=[str(x) for x in M[1][2:] if x]
mat={r[0]:{pids[k]:(r[2+k] if isinstance(r[2+k],(int,float)) else -1) for k in range(len(pids))} for r in M[2:] if r[0]}
LOAD={q[0]:q[5] for q in P}; DOF={q[0]:q[4] for q in P}; BAT={q[0]:q[7] for q in P}
PRE={q[0]:q[8] for q in P}; GEN={q[0]:q[10] for q in P}

print('【锁1】说明页三项合计 vs 各列合计')
print('  任务 说明2467 / idx7 =', sum(r[7] for r in S))
print('  人力 说明 240 / idx8 =', sum(r[8] for r in S))
print('  成本 说明2498 / idx10=', sum(r[10] for r in S), ' idx17=', sum(r[17] for r in S), ' idx18=', sum(r[18] for r in S))
print()
print('【锁2】合理性：单站台数上限（字段字典"默认值3台"）')
print('  idx15 =', sorted(set(r[15] for r in S)))
print('  idx18 =', sorted(set(r[18] for r in S)), '  ← 68台/站的量级')
print()

def feas(s,q,read,th50,load200):
    a=mat.get(s[0],{}).get(q[0],-1)
    if a<0: return False
    if read=='M':  # idx10成本 idx13负载 idx14自由度 idx15台数 idx16精度 idx17泛化 idx18阈值
        TH,LD,DF,PR,GN = s[18], s[13], s[14], s[16], s[17]
    else:          # idx10负载 idx13精度 idx14泛化 idx15自由度 idx16阈值 idx17成本 idx18台数
        TH,LD,DF,PR,GN = s[16]*(50 if th50 else 1), s[10], s[15], s[13], s[14]
    if a < TH: return False
    L = 200 if (load200 and q[0]=='R044') else LOAD[q[0]]
    if L < LD: return False
    if DOF[q[0]] < DF: return False
    if BAT[q[0]] < s[12]: return False
    if PRE[q[0]] > PR: return False
    if GEN[q[0]] < GN: return False
    return True

for tag,(rd,t50,l2) in {'M 我现行(成本idx10,负载idx13,阈idx18)':('M',False,False),
                        'M + R044负载200':('M',False,True),
                        'O 主办方表头(负载idx10,阈idx16x50)':('O',True,False),
                        'O + R044负载200':('O',True,True)}.items():
    F={s[0]:[q[0] for q in P if feas(s,q,rd,t50,l2)] for s in S}
    emp=[k for k,v in F.items() if not v]
    nz=[len(v) for v in F.values()]
    sc={}
    for s in S: sc.setdefault(s[1],[]).append(len(F[s[0]]))
    print('--- %s' % tag)
    print('    可行 %3d/1728 (%.1f%%)  空集 %2d  单站 min/中位/max=%d/%.0f/%d'
          % (sum(nz),100*sum(nz)/1728,len(emp),min(nz),np.median(nz),max(nz)))
    print('    分场景均值:', {k[:4]:round(np.mean(v),1) for k,v in sc.items()})
    if emp: print('    空集:', emp)
    print()
