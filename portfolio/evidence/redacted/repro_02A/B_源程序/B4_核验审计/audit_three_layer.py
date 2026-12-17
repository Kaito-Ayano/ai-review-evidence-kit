# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""三层闭环审计 v2：按表结构切片比对。"""
import json, re
from pathlib import Path

D = Path('[WORKSPACE]/data')
q1 = json.load(open(D / 'q1.json'))
q2 = json.load(open(D / 'q2.json'))
q3 = json.load(open(D / 'q3_fix.json'))
q4 = json.load(open(D / 'q4.json'))

MD = open('[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md', encoding='utf-8').read()
body = MD[:MD.index('## 参考文献')]
appA = MD[MD.index('### 附录 A'):MD.index('### 附录 B')]

def table_block(text, caption):
    """返回标题之后、到下一个 **表 或 章标题 之间的所有表格数据行"""
    i = text.index(caption)
    rest = text[i + len(caption):]
    j = len(rest)
    for stop in ('\n**表 ', '\n### ', '\n## '):
        k = rest.find(stop)
        if k != -1: j = min(j, k)
    return [l for l in rest[:j].split('\n') if l.strip().startswith('|')]

def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]

issues = []

# ---- A-3 ----
blk = table_block(appA, '**表 A-3 推荐方案的站点—机型配置清单**')
data = [cells(l) for l in blk if re.match(r'^\|\s*S\d{3}', l.strip())]
print(f'A-3 数据行 {len(data)}')
print('  A-3 列样例:', data[0] if data else None)
plan = q3['recommend']['方案']
if len(data) != len(plan):
    issues.append(f'A-3 行数 {len(data)} ≠ {len(plan)}')
mism, units = [], 0
for row in data:
    site, model = row[0], row[3]
    n = int(row[5]) if len(row) > 5 and row[5].isdigit() else 1
    units += n
    if plan.get(site) != model:
        mism.append((site, model, plan.get(site)))
print(f'  A-3 台数合计 {units} vs JSON {q3["recommend"]["台数"]} → {"OK" if units==q3["recommend"]["台数"] else "MISMATCH"}')
print(f'  A-3 机型比对：不符 {len(mism)} 行 {mism[:3]}')
if units != q3['recommend']['台数']: issues.append('A-3 台数不符')
if mism: issues.append(f'A-3 机型不符 {len(mism)} 行')

# ---- A-1 ----
blk = table_block(appA, '**表 A-1 36 个站点的需求—缺口清单**')
a1 = [cells(l) for l in blk if re.match(r'^\|\s*S\d{3}', l.strip())]
print(f'\nA-1 数据行 {len(a1)} vs site_gap {len(q1["site_gap"])}')
gap = {x['站点']: x for x in q1['site_gap']}
bad = []
for row in a1:
    sid = row[0]; g = gap.get(sid)
    if not g: bad.append((sid, 'NPC')); continue
    # 列: 站点 场景 危级 任务量 人力 人工成本 矩阵 门槛 需台数 上限 松弛 最优机型 缺口
    if abs(float(row[3]) - g['任务']) > 1e-6: bad.append((sid, 'task', row[3], g['任务']))
    if abs(float(row[5]) - g['人工成本']) > 1e-6: bad.append((sid, 'cost', row[5], g['人工成本']))
    if int(row[8]) != g['需台数']: bad.append((sid, 'units', row[8], g['需台数']))
    if row[11] != g['最优机型']: bad.append((sid, 'model', row[11], g['最优机型']))
print(f'  逐格比对：不符 {len(bad)} 项 {bad[:220]}')
if bad: issues.append(f'A-1 不符 {len(bad)} 项')

# ---- A-2 ----
blk = table_block(appA, '**表 A-2 48 款候选产品的完整 TOPSIS 评价结果**')
a2 = [cells(l) for l in blk if re.match(r'^\|\s*\d+\s*\|', l.strip())]
print(f'\nA-2 数据行 {len(a2)} vs topsis {len(q2["topsis"])}')
bad2 = []
for row in a2:
    rk = int(row[0]); t = q2['topsis'][rk-1]
    if row[1] != t['产品']: bad2.append((rk, row[1], t['产品']))
    elif abs(float(row[5]) - t['得分']) > 5e-5: bad2.append((rk, 'score', row[5], t['得分']))
print(f'  排名/得分比对：不符 {len(bad2)} 项 {bad2[:3]}')
if bad2: issues.append(f'A-2 不符 {len(bad2)} 项')

# ---- 正文前沿表 ----
blk = table_block(body, '**表 7-2')
print(f'\n正文表 7-2 行数 {len(blk)}')
for l in blk[:8]: print('   ', l[:110])

# ---- 正文 8.2 情景表 ----
blk = table_block(body, '**表 8-2')
print(f'\n正文表 8-2 行数 {len(blk)}')
for l in blk[:8]: print('   ', l[:110])

print('\n=== 问题 ===')
print('  无' if not issues else '\n'.join('  ✗ ' + x for x in issues))
