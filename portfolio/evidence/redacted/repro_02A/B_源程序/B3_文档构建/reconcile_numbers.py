# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""全稿数字对账：把正文里所有金额/百分比/系数与 JSON 权威值比对，列出不一致。只读。"""
import json
import re

ROOT = '[WORKSPACE]'
P = f'{ROOT}/papers/具身智能机器人示范应用产品的评价与优化.md'
lines = open(P, encoding='utf-8').read().split('\n')
end = len(lines)
for i, l in enumerate(lines):
    if l.strip() == '## 附录':
        end = i
        break

q4 = json.load(open(f'{ROOT}/data/q4.json', encoding='utf-8'))
q3 = json.load(open(f'{ROOT}/data/q3_fix.json', encoding='utf-8'))
qn = json.load(open(f'{ROOT}/data/q3_nsga.json', encoding='utf-8'))
q1 = json.load(open(f'{ROOT}/data/q1.json', encoding='utf-8'))

# 权威值收集
AUTH = {}
AUTH['补贴取消变化率'] = next(x['成本变化率'] for x in q4['sens'] if x['情景'] == 'G 补贴取消')
AUTH['补贴15%变化率'] = next(x['成本变化率'] for x in q4['sens'] if x['情景'] == 'H 补贴降至15%')
AUTH['单价+15%'] = next(x['成本变化率'] for x in q4['sens'] if x['情景'] == 'B 单价+15%')
AUTH['单价-15%'] = next(x['成本变化率'] for x in q4['sens'] if x['情景'] == 'C 单价-15%')
AUTH['任务+20%'] = next(x['成本变化率'] for x in q4['sens'] if x['情景'] == 'D 任务量+20%')
AUTH['任务-20%'] = next(x['成本变化率'] for x in q4['sens'] if x['情景'] == 'E 任务量-20%')
AUTH['双扰动'] = next(x['成本变化率'] for x in q4['sens'] if x['情景'] == 'F 单价+15%&任务+20%')
AUTH['降价提前'] = next(x['成本变化率'] for x in q4['sens'] if x['情景'] == 'I 降价提前(2028系数)')
AUTH['运维50%'] = next(x['成本变化率'] for x in q4['sens'] if x['情景'] == 'J 运维+50%')
REC = q3['recommend']
AUTH['推荐成本'] = REC['经济成本']
AUTH['推荐覆盖'] = round(REC['覆盖率'] * 100, 2)
AUTH['推荐台数'] = REC['台数']
AUTH['推荐站数'] = REC['覆盖站数']
AUTH['替代人力'] = REC['替代人力']
AUTH['省人工'] = REC['节省人工成本']
AUTH['适配质量'] = round(REC['适配质量'], 2)
AUTH['采购现金'] = REC['采购现金']
AUTH['首年运维'] = REC['首年运维']
AUTH['采购使用率'] = round(q4['budget']['采购额度使用率'] * 100, 2)
AUTH['总额使用率'] = round(q4['budget']['总额使用率'] * 100, 2)
AUTH['R1'] = q4['plans']['R1 2027一次性']['净现值']
AUTH['R2'] = q4['plans']['R2 三批滚动']['净现值']
AUTH['R2差'] = -q4['plan_delta']['R2 三批滚动']
REL = q3['recommend_relaxed']
AUTH['兜底成本'] = REL['经济成本']
AUTH['兜底覆盖'] = round(REL['覆盖率'] * 100, 2)
AUTH['兜底增量'] = round(REL['经济成本'] - REC['经济成本'], 2)
G = {d['场景']: d['GSI'] for d in q1['demand']}
AUTH['GSI酒店'] = G['酒店商超服务']
AUTH['GSI应急'] = G['应急救援']
AUTH['GSI工业'] = G['工业巡检']
AUTH['GSI养老'] = G['养老陪护']
gaps = [g['gap'] for g in qn['gap']]
AUTH['gap_min'] = min(gaps)
AUTH['gap_max'] = max(gaps)
AUTH['gap_mean'] = round(sum(gaps) / len(gaps), 2)

print('=' * 76)
print('权威值')
for k, v in AUTH.items():
    print(f'  {k:14s} = {v}')

# 已知待核对的"正文表述 → 权威值"对
print('\n' + '=' * 76)
print('正文核对（旧值出现即需修）')
CHECKS = [
    ('补贴取消", "23.98%"', '23.98%', None, '补贴取消变化率'),
    ('补贴取消", "24.12%"', '24.12%', None, '补贴取消变化率'),
    ('补贴取消", "24.17%"', '24.17%', None, '补贴取消变化率'),
    ('GSI酒店 0.623', '0.623', None, 'GSI酒店'),
    ('GSI 0.6208', '0.6208', None, 'GSI酒店'),
    ('平均 2.45%', '2.45', None, 'gap_mean'),
    ('平均 2.26%', '2.26', None, 'gap_mean'),
    ('多付 38 万元', '38 万元', None, None),
    ('多付 33.54', '33.54', None, None),
    ('兜底 3602.22', '3602.22', None, '兜底成本'),
    ('兜底 229.73', '229.73', None, '兜底增量'),
    ('R1 13157.86', '13157.86', None, 'R1'),
    ('R2 12340.77', '12340.77', None, 'R2'),
    ('差额 817.09', '817.09', None, 'R2差'),
    ('采购使用率 59.89', '59.89', None, '采购使用率'),
    ('总额使用率 28.10', '28.10', None, '总额使用率'),
    ('推荐成本 3372.49', '3372.49', None, '推荐成本'),
]
for name, token, _, key in CHECKS:
    hits = [i for i in range(end) if token in lines[i]]
    tag = ''
    if key:
        tag = f'  权威={AUTH[key]}'
    print(f'  [{name:22s}] "{token}" 出现 {len(hits)} 次{tag}  行{[h+1 for h in hits][:8]}')

print('\n' + '=' * 76)
print('正文所有百分比，与 JSON 值比对（找孤儿）')
allpct = {}
for i in range(end):
    for m in re.finditer(r'(\d+\.?\d*)%', lines[i]):
        allpct.setdefault(m.group(1), []).append(i + 1)
AUTHSET = {f'{v:.2f}'.rstrip('0').rstrip('.') for k, v in AUTH.items() if isinstance(v, float)}
print(f'  正文共 {len(allpct)} 种百分比取值')
# 只报告"看起来像关键指标"且不在权值集的
SUSPECT = ['23.98', '24.12', '2.45', '0.623', '4.27', '1.13', '59.76', '28.09', '11.32',
           '8.56', '7.24', '5.05', '19.58', '11.46', '3.64', '16.18', '11.34', '8.57',
           '19.59', '24.17', '11.48', '3.65', '16.13']
for s in SUSPECT:
    if s in allpct:
        print(f'  {s:8s}% 出现 {len(allpct[s]):2d} 次  行{allpct[s][:6]}')
    else:
        print(f'  {s:8s}% —— 正文未出现')
