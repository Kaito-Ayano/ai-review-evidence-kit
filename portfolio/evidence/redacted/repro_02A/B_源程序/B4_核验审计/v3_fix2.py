# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, numpy as np, csv
wb=openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)
r2=[[c.value for c in r] for r in wb['02-附件2站点需求'].iter_rows()]
sites=[r for r in r2[2:] if r[0]]
r1=[[c.value for c in r] for r in wb['01-附件1产品库'].iter_rows()]
prods=[r for r in r1[2:] if r[0]]
r3=[[c.value for c in r] for r in wb['03-附件3适配矩阵'].iter_rows()]
pids=[str(x) for x in r3[1][2:] if x]
mat={row[0]:{pids[k]:v for k,v in enumerate(row[2:2+len(pids)])} for row in r3[2:] if row[0]}

# 0-based: 9危险 10负载 11时段 12续航 13精度 14泛化 15自由度 16阈值 17成本 18台数 19机型
print('核对 col 索引（第1个站点 S001）:')
for j,v in enumerate(sites[0]):
    print('  idx%-2d = %s' % (j, str(v)[:24]))
