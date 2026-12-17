# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
import openpyxl
wb = openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)
print("SHEETS:", wb.sheetnames)
for ws in wb.worksheets:
    print("\n=== %s === dims=%dx%d" % (ws.title, ws.max_row, ws.max_column))
    for r in ws.iter_rows(min_row=1, max_row=min(4, ws.max_row), values_only=True):
        print([str(c)[:22] if c is not None else None for c in r])
