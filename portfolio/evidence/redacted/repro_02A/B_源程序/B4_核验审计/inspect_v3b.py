# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, json, os
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)

# 1) 附件1 中负载最大的几个产品
ws=wb['01-附件1产品库']
rows=[[c.value for c in r] for r in ws.iter_rows()]
hdr=rows[1]
print('=== 附件1 额定负载 Top10 ===')
prods=[]
for r in rows[2:]:
    if not r[0]: continue
    prods.append(r)
for r in sorted(prods, key=lambda x: -(x[5] or 0))[:10]:
    print('  %s %-8s %-8s 负载=%-7s 类别=%s 单价=%s 产能=%s' % (r[0], r[1], r[2], r[5], r[2], r[13], r[17]))
print('  产品总数', len(prods))

# 2) 矩阵取值
ws3=wb['03-附件3适配矩阵']
rr=[[c.value for c in row] for row in ws3.iter_rows()]
print('\n=== 附件3 矩阵结构 ===')
print('  行数', len(rr), '列数', len(rr[0]))
for i in range(min(4,len(rr))):
    print('  r%d'%(i+1), [str(x)[:10] for x in rr[i][:8]])
vals=[]
for row in rr[2:]:
    for v in row[1:]:
        if isinstance(v,(int,float)): vals.append(v)
import statistics
print('  数值格数', len(vals), 'min', min(vals), 'max', max(vals), 'mean', round(statistics.mean(vals),2))
print('  取值样例', sorted(set(vals))[:12], '...', sorted(set(vals))[-5:])
print('  -1 的个数', sum(1 for v in vals if v==-1))

# 3) 附件2 适配分阈值分布
ws2=wb['02-附件2站点需求']
r2=[[c.value for c in row] for row in ws2.iter_rows()]
print('\n=== 附件2 适配分阈值（col17）===')
th=[(r[0], r[16]) for r in r2[2:] if r[0]]
print('  ', th)
print('  折算成100分制(x50):', sorted(set(round(t*50,1) for _,t in th)))
