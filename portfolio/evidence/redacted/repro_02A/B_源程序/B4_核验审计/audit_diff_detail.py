# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""精确列出附件2 的 11 格差异，并判定新版列的真实语义。"""
import openpyxl

OLD = '[WORKSPACE]/附件.xlsx'
NEW = '[WORKSPACE]/_更正版_具身智能机器人示范应用_附件1-4数据.xlsx'
wo = openpyxl.load_workbook(OLD, data_only=True)
wn = openpyxl.load_workbook(NEW, data_only=True)
S2 = '02-附件2站点需求'
a, b = wn[S2], wo[S2]


def letter(i):
    s = ''
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


print('=== 全部差异格（r2=表头，r3 起为数据）===')
for r in range(1, max(a.max_row, b.max_row) + 1):
    for c in range(1, max(a.max_column, b.max_column) + 1):
        va, vb = a.cell(r, c).value, b.cell(r, c).value
        if str(va) != str(vb):
            print('  %s%-3d  原=-%-22r  新=%r' % (letter(c), r, vb, va))

print()
print('=== 新版附件2 表头（r2）+ 前 6 行数据 ===')
for c in range(1, a.max_column + 1):
    print('  %-3s %s' % (letter(c), a.cell(2, c).value))
print()
for r in range(3, 9):
    print('  r%-2d' % r, ' | '.join(str(a.cell(r, c).value) for c in range(1, a.max_column + 1)))

print()
print('=== 原版附件2 表头（r2）+ 同样 6 行 ===')
for c in range(1, b.max_column + 1):
    print('  %-3s %s' % (letter(c), b.cell(2, c).value))
print()
for r in range(3, 9):
    print('  r%-2d' % r, ' | '.join(str(b.cell(r, c).value) for c in range(1, b.max_column + 1)))

print()
print('=== 逐列：新版表头 vs 该列数据特征 ===')
for c in range(1, a.max_column + 1):
    vals = [a.cell(r, c).value for r in range(3, a.max_row + 1)]
    nums = [v for v in vals if isinstance(v, (int, float))]
    kinds = set(type(v).__name__ for v in vals)
    if nums:
        print('  %-3s %-24s 数值 n=%2d 合计=%9.2f [%s..%s] 类型=%s' % (
            letter(c), str(a.cell(2, c).value)[:24], len(nums),
            sum(nums), min(nums), max(nums), sorted(kinds)))
    else:
        uniq = sorted(set(str(v) for v in vals))
        print('  %-3s %-24s 非数值 n=%2d 类型=%s 取值样本=%s' % (
            letter(c), str(a.cell(2, c).value)[:24], len(vals),
            sorted(kinds), uniq[:4]))

print()
print('=== Q6 / Q33 上下文（S006、S033 整行，原版 vs 新版）===')
for r in (6, 33):
    print('  S%03d 原版:' % (r - 2), ' | '.join(str(b.cell(r, c).value) for c in range(1, b.max_column + 1)))
    print('  S%03d 新版:' % (r - 2), ' | '.join(str(a.cell(r, c).value) for c in range(1, a.max_column + 1)))
    print()

print('=== 字段字典 06：附件2 相关条目 ===')
for ws, tag in ((wn['06-字段字典'], '新版'), (wo['06-字段字典'], '原版')):
    print('[%s]' % tag)
    for row in ws.iter_rows(values_only=True):
        cells = [str(x) for x in row if x is not None]
        line = ' | '.join(cells)
        if '附件2' in line or '危险等级' in line or '适配分' in line or '台数' in line:
            print('   ', line[:220])
