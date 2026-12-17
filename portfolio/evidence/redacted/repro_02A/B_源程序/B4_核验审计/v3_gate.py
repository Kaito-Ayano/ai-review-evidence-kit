# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, numpy as np, csv, json
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)
r2=[[c.value for c in r] for r in wb['02-附件2站点需求'].iter_rows()]
sites=[r for r in r2[2:] if r[0]]
r1=[[c.value for c in r] for r in wb['01-附件1产品库'].iter_rows()]
prods=[r for r in r1[2:] if r[0]]
r3=[[c.value for c in r] for r in wb['03-附件3适配矩阵'].iter_rows()]
pids=[str(x) for x in r3[1][2:] if x]
mat={row[0]:{pids[k]:v for k,v in enumerate(row[2:2+len(pids)])} for row in r3[2:] if row[0]}

# ---- 正确位置语义（V3 表头与数据一致）----
# 站点: 9危险 10负载 11时段 12续航 13精度 14泛化 15自由度 16阈值 17成本 18台数 19机型
# 产品: 4自由度 5负载 7续航 8精度 10泛化
def ok_site_pid(s,q,th50,loadfix):
    a=mat.get(s[0],{}).get(q[0],-1)
    if not isinstance(a,(int,float)) or a<0: return False
    th = s[16]*(50 if th50 else 1)
    if a < th: return False
    L = 200 if (loadfix and q[0]=='R044') else q[5]
    if L < s[10]: return False
    if q[4] < s[15]: return False        # 自由度
    if q[7] < s[12]: return False        # 续航
    if q[8] > s[13]: return False        # 精度 (越小越好)
    if q[10] < s[14]: return False       # 泛化
    return True

scenes=sorted(set(s[1] for s in sites))
print('站点负载门槛分布 idx10:', sorted(set(s[10] for s in sites)))
print('产品负载最大:', max(q[5] for q in prods), ' R044:', [q[5] for q in prods if q[0]=='R044'])
print('适配分矩阵: min%.0f max%.0f mean%.1f' % (min(v for d in mat.values() for v in d.values() if isinstance(v,(int,float))),
      max(v for d in mat.values() for v in d.values() if isinstance(v,(int,float))),
      np.mean([v for d in mat.values() for v in d.values() if isinstance(v,(int,float)) and v>=0])))
print()

rows=[]
for tag,(t50,lf) in {'①阈原值 负载74.7（≈我原模型口径）':(False,False),
                     '②阈×50 负载74.7':(True,False),
                     '③阈×50 负载R044=200（主办方最新口径）':(True,True),
                     '④阈原值 负载R044=200':(False,True)}.items():
    F={s[0]:[q[0] for q in prods if ok_site_pid(s,q,t50,lf)] for s in sites}
    tot=sum(len(v) for v in F.values()); emp=[k for k,v in F.items() if not v]
    nz=[len(v) for v in F.values()]
    per={sc: np.mean([len(F[s[0]]) for s in sites if s[1]==sc]) for sc in scenes}
    rows.append((tag,tot,len(emp),min(nz),max(nz),per,emp))
    print('--- %s' % tag)
    print('    可行格 %4d/1728 = %5.1f%%   空集站点 %d   单站可行 min/max=%d/%d'
          % (tot,100*tot/1728,len(emp),min(nz),max(nz)))
    print('    分场景均值: ' + '  '.join('%s%.1f'%(k[:4],v) for k,v in per.items()))
    if emp: print('    空集: %s' % emp)
    print()

# 与我现有 sites.csv 逐站对比六个门槛字段（正确位置）
with open('[WORKSPACE]/data/sites.csv', encoding='utf-8-sig') as fh:
    cur={r['站点编号']:r for r in csv.DictReader(fh)}
mapping=[('最低负载',10),('最低自由度',15),('最低续航',12),('最高定位精度',13),('最低泛化分',14),('适配分阈值',16)]
print('=== 现有 sites.csv vs V3 正确位置语义 ===')
for key,idx in mapping:
    d=[(s[0],cur[s[0]][key],s[idx]) for s in sites if abs(float(cur[s[0]][key])-float(s[idx]))>1e-9]
    print('  %-8s 差异 %2d/%d   例: %s' % (key,len(d),len(sites), d[:3]))
