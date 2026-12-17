# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
import openpyxl, textwrap
F='[WORKSPACE]/附件.xlsx'
wb=openpyxl.load_workbook(F, data_only=True)
print('sheets:', wb.sheetnames)

def dump(name, maxrow=60):
    ws=wb[name]
    print('\n'+'='*90); print('SHEET', name, ws.max_row, 'x', ws.max_column)
    rows=[[c.value for c in r] for r in ws.iter_rows(max_row=maxrow)]
    hdr=None
    for i,r in enumerate(rows,1):
        cells=[str(x) for x in r if x is not None]
        if len(cells)>=5:
            hdr=i; break
    print('表头行 =', hdr, [x for x in rows[hdr-1]])
    ncol=ws.max_column
    for j in range(ncol):
        vals=[rows[i][j] for i in range(hdr, len(rows)) if rows[i][j] is not None]
        nums=[v for v in vals if isinstance(v,(int,float))]
        head=rows[hdr-1][j]
        if nums:
            print('  col%-3s %-16s n=%-3d min=%-8s max=%-8s 样例=%s' % (
                j+1, str(head)[:16], len(nums), round(min(nums),4), round(max(nums),4),
                [round(v,3) for v in nums[:6]]))
        else:
            print('  col%-3s %-16s n=%-3d 非数值 样例=%s' % (j+1, str(head)[:16], len(vals), vals[:3]))

dump('02-附件2站点需求')
dump('01-附件1产品库')
dump('05-附件4政策参数', maxrow=40)
