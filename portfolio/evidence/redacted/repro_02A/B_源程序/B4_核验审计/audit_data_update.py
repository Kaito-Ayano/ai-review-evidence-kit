# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""对比原版附件.xlsx 与主办方更正版，判定变更性质（表头/列序 vs 数值）。"""
import openpyxl
from collections import Counter

OLD = '[WORKSPACE]/附件.xlsx'
NEW = '[WORKSPACE]/_更正版_具身智能机器人示范应用_附件1-4数据.xlsx'

wo = openpyxl.load_workbook(OLD, data_only=True)
wn = openpyxl.load_workbook(NEW, data_only=True)


def letter(i):
    s = ''
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


print('=== 工作表 ===')
print('原版:', wo.sheetnames)
print('新版:', wn.sheetnames)
for name in wn.sheetnames:
    a = wn[name]
    b = wo[name] if name in wo.sheetnames else None
    print('  %-22s 新 %dx%d   原 %s' % (
        name, a.max_row, a.max_column,
        ('%dx%d' % (b.max_row, b.max_column)) if b else '缺失'))

print()
print('=== 00-说明 文本差异 ===')
def texts(ws):
    out = []
    for row in ws.iter_rows(values_only=True):
        cells = [str(c).strip() for c in row if c is not None and str(c).strip()]
        if cells:
            out.append(' | '.join(cells))
    return out

sn, so = texts(wn['00-说明']), texts(wo['00-说明'])
print('新版 %d 行，原版 %d 行' % (len(sn), len(so)))
set_o, set_n = set(so), set(sn)
for i, line in enumerate(sn):
    if line not in set_o:
        print('  [+新/改 新行%-3d] %s' % (i + 1, line[:400]))
for i, line in enumerate(so):
    if line not in set_n:
        print('  [-删/旧 原行%-3d] %s' % (i + 1, line[:400]))

S2 = '02-附件2站点需求'
wa, wb = wn[S2], wo[S2]


def hdr_row_of(ws):
    for r in range(1, min(ws.max_row, 10) + 1):
        for c in range(1, ws.max_column + 1):
            v = ws.cell(r, c).value
            if isinstance(v, str) and '站点' in v:
                return r
    return 2


ha, hb = hdr_row_of(wa), hdr_row_of(wb)
print()
print('=== 附件2 表头行：新 r%d / 原 r%d ===' % (ha, hb))
print('[原版表头]')
for c in range(1, wb.max_column + 1):
    print('   %s: %s' % (letter(c), wb.cell(hb, c).value))
print('[新版表头]')
for c in range(1, wa.max_column + 1):
    print('   %s: %s' % (letter(c), wa.cell(ha, c).value))

print()
print('=== 按列取值多重集匹配（新列 -> 原列）===')


def col(ws, ci, start):
    return [ws.cell(r, ci).value for r in range(start + 1, ws.max_row + 1)
            if ws.cell(r, ci).value is not None]


new_cols = {c: col(wa, c, ha) for c in range(1, wa.max_column + 1)}
old_cols = {c: col(wb, c, hb) for c in range(1, wb.max_column + 1)}

matched_old = set()
for cn, vn in new_cols.items():
    hit = None
    for co, vo in old_cols.items():
        if Counter(map(str, vn)) == Counter(map(str, vo)):
            hit = co
            break
    if hit:
        matched_old.add(hit)
    print('  新%s %-26s (%2d值) -> 原%s   %s' % (
        letter(cn), str(wa.cell(ha, cn).value)[:26], len(vn),
        letter(hit) if hit else '——', '' if hit else '<<< 无匹配'))

print()
print('原版未匹配列:', [letter(c) for c in old_cols if c not in matched_old])

print()
print('=== 新版附件2 各数值列合计（用于与说明页勾稽）===')
for c in range(1, wa.max_column + 1):
    vals = [wa.cell(r, c).value for r in range(ha + 1, wa.max_row + 1)]
    nums = [v for v in vals if isinstance(v, (int, float))]
    if len(nums) >= 20:
        print('  %s %-26s n=%2d 合计=%10.2f 均值=%8.2f [%s..%s]' % (
            letter(c), str(wa.cell(ha, c).value)[:26], len(nums),
            sum(nums), sum(nums) / len(nums), min(nums), max(nums)))

print()
print('=== 各表逐格差异计数 ===')
for name in wn.sheetnames:
    if name == '00-说明' or name not in wo.sheetnames:
        continue
    a, b = wn[name], wo[name]
    diff, tot = 0, 0
    samples = []
    for r in range(1, max(a.max_row, b.max_row) + 1):
        for c in range(1, max(a.max_column, b.max_column) + 1):
            va, vb = a.cell(r, c).value, b.cell(r, c).value
            tot += 1
            if str(va) != str(vb):
                diff += 1
                if len(samples) < 8:
                    samples.append('%s%d: 原=%r 新=%r' % (letter(c), r, vb, va))
    print('  %-22s 比较 %5d 格，不同 %5d 格' % (name, tot, diff))
    for s in samples:
        print('        ', s)
