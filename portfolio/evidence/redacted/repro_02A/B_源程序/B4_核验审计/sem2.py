# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, numpy as np
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx',data_only=True)
S=[r for r in [[c.value for c in x] for x in wb['02-附件2站点需求'].iter_rows()][2:] if r[0]]
P=[r for r in [[c.value for c in x] for x in wb['01-附件1产品库'].iter_rows()][2:] if r[0]]
pd={q[0]:q for q in P}
M=[[c.value for c in r] for r in wb['03-附件3适配矩阵'].iter_rows()]
pids=[str(x) for x in M[1][2:] if x]
mat={r[0]:{pids[k]:(r[2+k] if isinstance(r[2+k],(int,float)) else -1) for k in range(len(pids))} for r in M[2:] if r[0]}

# 假设语义：idx9危险 10成本 12续航 13负载 14自由度 15精度??? 16阈值 17泛化? 18台数
# 用 S001 已知: 危险R3 成本? 续航3 负载? 自由度6 精度? 阈值1 泛化16? 台数?
# 从值域判断：13(4-30)=负载, 15(5-10)=自由度, 14(14-20)=泛化, 16(0.3-1.6)=阈值, 10(22-128)=成本, 18(58-78)=台数
# idx14=14~20 泛化; idx15=5~10 自由度; idx16=0.3~1.6 阈值; idx13=4~30 负载; idx12=2~4 续航; idx17=64~88 泛化? 不对
print('候选：idx13=负载(4~30) idx15=自由度(5~10) idx14=泛化(14~20) idx16=阈值(0.3~1.6) idx10=成本(22~128)')
print('      idx17=?(64~88) idx18=?(58~78)')
print('  idx17 合计:', sum(r[17] for r in S), ' idx18 合计:', sum(r[18] for r in S))
print('  说明页: 现有人工成本合计 2498; idx10 合计', sum(r[10] for r in S))
print()

def gate(s,q,thmode):
    a=mat.get(s[0],{}).get(q[0],-1)
    if a<0: return False
    th = s[16]*(50 if thmode=='x50' else (100 if thmode=='x100' else 1))
    if a < th: return False
    if q[5] < s[13]: return False     # 负载
    if q[4] < s[15]: return False     # 自由度
    if q[7] < s[12]: return False     # 续航
    if q[8] > s[16-3]: pass
    if q[10] < s[14]: return False    # 泛化
    return True

for tm in ['x1','x50','x100']:
    F={s[0]:[q[0] for q in P if gate(s,q,tm)] for s in S}
    emp=[k for k,v in F.items() if not v]; nz=[len(v) for v in F.values()]
    print('--- 阈值模式 %s : 可行 %d/1728 (%.1f%%) 空集 %d 单站中位 %.0f'
          % (tm, sum(nz), 100*sum(nz)/1728, len(emp), np.median(nz)))
    if emp: print('    空集:', emp)
print()
print('=== 站点 负载门槛(idx13) 值域:', min(r[13] for r in S), max(r[13] for r in S))
print('=== 产品负载 max:', max(q[5] for q in P))
print('=== 站点自由度(idx15):', sorted(set(r[15] for r in S)))
print('=== 站点泛化(idx14):', sorted(set(r[14] for r in S)))
print('=== 站点阈值(idx16):', sorted(set(r[16] for r in S)))
