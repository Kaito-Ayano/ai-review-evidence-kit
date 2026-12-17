# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""只读核查：当前 data 与论文分别属于哪套口径。不改任何文件。"""
import hashlib
import json
import os
import re

from openpyxl import load_workbook

ROOT = '[WORKSPACE]'


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


print('=' * 70)
print('一、数据源指纹')
for p in ['附件.xlsx', '_更正版_具身智能机器人示范应用_附件1-4数据.xlsx']:
    fp = os.path.join(ROOT, p)
    print(f'  {p:55s} md5={md5(fp) if os.path.exists(fp) else "缺失"}')

print()
print('=' * 70)
print('二、附件.xlsx（当前主数据源）附件2 的 S001 全部列')
wb = load_workbook(os.path.join(ROOT, '附件.xlsx'), data_only=True)
ws = wb['02-附件2站点需求']
hdr = [ws.cell(row=2, column=c).value for c in range(1, ws.max_column + 1)]
row3 = [ws.cell(row=3, column=c).value for c in range(1, ws.max_column + 1)]
for i, (h, v) in enumerate(zip(hdr, row3)):
    cl = str(h).replace('\n', '') if h is not None else ''
    print(f'  col{i+1:02d}  表头={cl:16s} S001={v}')

print()
print('  各列值域（36 站全部，仅数值列）')
for c in range(1, ws.max_column + 1):
    vals = [ws.cell(row=r, column=c).value for r in range(3, ws.max_row + 1)]
    nums = [v for v in vals if isinstance(v, (int, float))]
    if len(nums) >= 30:
        print(f'  col{c:02d}  表头={str(hdr[c-1]).replace(chr(10),"")[:16]:16s} '
              f'min={min(nums)} max={max(nums)} sum={round(sum(nums), 2)}')

print()
print('=' * 70)
print('三、data/sites.csv 的 S001 全部字段（当前模型实际读入）')
import csv
with open(os.path.join(ROOT, 'data', 'sites.csv'), encoding='utf-8-sig') as f:
    rd = csv.DictReader(f)
    rows = list(rd)
s1 = [r for r in rows if r['站点编号'] == 'S001'][0]
for k, v in s1.items():
    print(f'  {k:16s} = {v}')

print()
print('=' * 70)
print('四、export.py 当前列映射原文')
src = open(os.path.join(ROOT, 'sandbox', 'export.py'), encoding='utf-8').read()
m = re.search(r'CORRECT\s*=\s*\[(.*?)\]', src, re.S)
print(m.group(0)[:1200] if m else '  未找到 CORRECT')

print()
print('=' * 70)
print('五、论文里关键数字的出现次数')
paper = os.path.join(ROOT, 'papers', '具身智能机器人示范应用产品的评价与优化.md')
txt = open(paper, encoding='utf-8').read()
for probe in ['3370.96', '3372.49', '3372', '3547', '3269.53', '3271.06',
              '13159.99', '13157.86', '0.6226', '0.6208', '0.4032', '0.3881',
              '2.45', '90.15', '90.17', '2031.85', '2036.33']:
    print(f'  {probe:12s} 出现 {txt.count(probe)} 次')

print()
print('=' * 70)
print('六、data/ 各产物 mtime 与关键值')
for fn in ['q1.json', 'q2.json', 'q3_fix.json', 'q4.json', 'q3_nsga.json', '_constants.json']:
    fp = os.path.join(ROOT, 'data', fn)
    if not os.path.exists(fp):
        print(f'  {fn:18s} 缺失')
        continue
    import datetime
    mt = datetime.datetime.fromtimestamp(os.path.getmtime(fp)).strftime('%m-%d %H:%M')
    print(f'  {fn:18s} {mt}')

q3 = json.load(open(os.path.join(ROOT, 'data', 'q3_fix.json'), encoding='utf-8'))
for k in q3:
    if isinstance(q3[k], dict) and '经济成本' in q3[k]:
        print(f'  q3_fix[{k}]: 成本={q3[k]["经济成本"]} 覆盖={q3[k].get("覆盖率")} '
              f'台数={q3[k].get("台数")} 站数={q3[k].get("覆盖站数")}')
