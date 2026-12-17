# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
import openpyxl, csv, os, json
os.makedirs('[WORKSPACE]/data', exist_ok=True)
wb = openpyxl.load_workbook('[WORKSPACE]/附件.xlsx', data_only=True)

# 00-说明 全文
print("########## 00-说明 ##########")
for r in wb['00-说明'].iter_rows(values_only=True):
    print(' | '.join('' if c is None else str(c) for c in r))

print("\n########## 05-附件4政策参数 ##########")
for r in wb['05-附件4政策参数'].iter_rows(values_only=True):
    print(' | '.join('' if c is None else str(c) for c in r))

print("\n########## 04-附件3b危险约束 ##########")
for r in wb['04-附件3b危险约束'].iter_rows(values_only=True):
    print(' | '.join('' if c is None else str(c)[:40] for c in r))
