# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, csv
V1='[WORKSPACE]/backup_V1_before_update/附件_V1原版.xlsx'
V3='[WORKSPACE]/附件.xlsx'

def rows(f, sheet):
    wb=openpyxl.load_workbook(f, data_only=True)
    return [[c.value for c in r] for r in wb[sheet].iter_rows()]

for tag,f in [('V1',V1),('V3',V3)]:
    r=rows(f,'02-附件2站点需求')
    print('=== %s 附件2 表头 ===' % tag)
    print('  ', [str(x)[:12] for x in r[1]])
    # 逐列值域
    for j in range(len(r[1])):
        vals=[x[j] for x in r[2:] if x[j] is not None]
        nums=[v for v in vals if isinstance(v,(int,float))]
        if nums:
            print('   col%-2d %-14s min=%-7s max=%-7s n=%d' % (j+1, str(r[1][j])[:14], round(min(nums),2), round(max(nums),2), len(nums)))
        else:
            print('   col%-2d %-14s 非数值 n=%d 例=%s' % (j+1, str(r[1][j])[:14], len(vals), vals[:2]))
    print()

print('=== V1 sites.csv 表头与"最低负载"值域 ===')
with open('[WORKSPACE]/backup_V1_before_update/data/sites.csv', encoding='utf-8-sig') as fh:
    rd=csv.DictReader(fh); rws=list(rd)
print('  列:', list(rws[0].keys()))
for k in ['最低负载','最低自由度','最高定位精度','适配分阈值','现有人工成本']:
    if k in rws[0]:
        v=[float(x[k]) for x in rws]
        print('   %s: min=%s max=%s 例=%s' % (k, min(v), max(v), v[:5]))
