# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""V3 定稿全稿数字对账：正文每个关键数字 vs data/*.json 权威值"""
import json, re, csv, math
from collections import Counter

P = 'papers/具身智能机器人示范应用产品的评价与优化.md'
s = open(P, encoding='utf-8').read()
i = s.index('\n## 附录')
body, app = s[:i], s[i:]
_j = body.index('## 参考文献') if '## 参考文献' in body else len(body)
main, refs = body[:_j], body[_j:]   # main=正文区（不含参考文献），refs=书目区

q1 = json.load(open('data/q1.json', encoding='utf-8'))
q2 = json.load(open('data/q2.json', encoding='utf-8'))
q3 = json.load(open('data/q3_fix.json', encoding='utf-8'))
q4 = json.load(open('data/q4.json', encoding='utf-8'))
ns = json.load(open('data/q3_nsga.json', encoding='utf-8'))

FAIL = []
def chk(name, cond, detail=''):
    print(('  OK  ' if cond else '  FAIL') + f'  {name} {detail}')
    if not cond:
        FAIL.append(name)

print('=' * 70)
print('A. 权威值抽取')
rec = q3['recommend']
fr = q3['front']
rel = q3['recommend_relaxed']
sv = q3['sensitive_variant']
plans = q4['plans']
r1, r2 = plans['R1 2027一次性'], plans['R2 三批滚动']
print(f'  推荐: {rec["经济成本"]} / {rec["覆盖率"]*100:.2f}% / {rec["台数"]}台 / {rec["覆盖站数"]}站')

print('=' * 70)
print('B. 正文关键值存在性')
must = {
    '3372.49': '推荐经济成本', '2036.33': '采购现金', '144.21': '首年运维',
    '2232': '年省人工', '90.17': '适配质量', '94.61': '覆盖率', '2334': '覆盖任务',
    '3602.22': '兜底成本', '229.73': '兜底增量', '113.35': '兜底边际',
    '3464.86': '变体B 85%', '3469.39': '前沿④', '3566.29': '前沿⑤',
    '91.89': '变体B覆盖', '94.08': '变体B 92%', '97.97': '变体B 95%',
    '13157.86': 'R1净现值', '12340.77': 'R2净现值', '817.09': '净差',
    '3993.59': 'R1成本现值', '3740.63': 'R2成本现值', '252.96': '成本差',
    '2484.33': 'R1采购现金', '1446.37': 'R2 2027现金', '1662.46': '延期损失',
    '10019.51': '六年净收益', '0.6921': '每万元覆盖', '0.0652': '每万元人力',
    '59.89': '采购额度率', '28.10': '总额率',
}
for k, nm in must.items():
    c = body.count(k)
    chk(f'{nm} = {k}', c >= 1, f'(出现{c}次)')

print('=' * 70)
print('C. 旧值残留扫描')
stale = ['3370.96', '13159.99', '0.4032', '0.6226', '0.4013', '0.3707', '0.2351',
         '23.98', '11.32', '11.46', '2.45', '4.27', '59.76', '28.09',
         '0.6924', '0.0653', '10021.04', '3547', '1662.97', '51.97', '813.05',
         '3991.46', '3738.49', '252.97', '1441.89', '245 万元',
         '0.6396', '24.91', '68.24', '49.95', '113.1 ', '+6.8%',
         '22 台', '63%', 'R035 1 台',
         '12 指标', '1.8%', '33 站']
# 注：'22—128' 与 '58.60' 已从旧值清单移除——前者是表 A-4 中"K 列取值 22—128
# 实为人工成本"这一反证句的合法内容，后者是 1308/2232=58.60% 的正确派生值，
# 均非 V2 残留。'63%' 仍保留（R014 占比已改 71.4%）。
bad = 0
for x in stale:
    c = body.count(x)
    if c:
        print(f'  ✗ 残留 {x}: {c} 次')
        bad += 1
chk('旧值全部清除', bad == 0, f'({bad} 项残留)')

print('=' * 70)
print('D. 前沿表逐格核对（表 7-2）')
rows = re.findall(r'\| [①②③④⑤]（?推荐）? ?\|.*?\|', body)
print(f'  找到前沿行 {len(rows)}')
okf = True
for k, f in enumerate(fr):
    cov = f'{f["覆盖率"]*100:.2f}%'
    cost = f'{f["经济成本"]:.2f}'
    if cov not in body:
        print(f'  ✗ 覆盖率 {cov} 未出现'); okf = False
    if cost not in body:
        print(f'  ✗ 成本 {cost} 未出现'); okf = False
chk('前沿 5 点覆盖率与成本均在正文', okf)

print('=' * 70)
print('E. 内部勾稽')
chk('收益现值-成本现值=净现值(R1)', abs(r1['收益现值'] - r1['成本现值'] - r1['净现值']) < 0.02,
    f'({r1["收益现值"]}-{r1["成本现值"]}={r1["收益现值"]-r1["成本现值"]:.2f} vs {r1["净现值"]})')
chk('R1-R2 净差=817.09', abs((r1['净现值'] - r2['净现值']) - 817.09) < 0.02)
chk('R1-R2 成本差=252.96', abs((r1['成本现值'] - r2['成本现值']) - 252.96) < 0.02)
chk('兜底增量=229.73', abs(rel['经济成本'] - rec['经济成本'] - 229.73) < 0.02)

# 台数勾稽
d3 = q3['recommend']['方案']
rows_csv = list(csv.DictReader(open('data/sites.csv', encoding='utf-8-sig')))
task = {r['站点编号']: float(r['日均任务量']) for r in rows_csv}
prods = list(csv.DictReader(open('data/products.csv', encoding='utf-8-sig')))
cap = {p['产品编号']: float(p['单台日均产能(单/日)']) * 0.92 for p in prods}
tot = sum(int(math.ceil(task[st] / cap[j])) for st, j in d3.items())
chk('台数合计=35', tot == rec['台数'], f'(算得{tot})')
adds = sum(task[st] for st in d3)
chk('覆盖任务=2334', abs(adds - rec['覆盖任务']) < 0.5, f'(算得{adds})')

print('=' * 70)
print('F. 图表编号与表号')
figs = re.findall(r'!\[图 (\d)', body)
print(f'  图片顺序: {figs}')
chk('图号 1—9 连续', figs == [str(x) for x in range(1, 10)], str(figs))
tabs = re.findall(r'\*\*表 (\d-\d+)', body)
print(f'  表号: {tabs}')
chk('表号无重复', len(tabs) == len(set(tabs)))

print('=' * 70)
print('G. 引用与附录')
chk('正文无 [[ref: 残留', body.count('[[ref:') == 0, f'({body.count("[[ref:")})')
nums = sorted({int(y) for g in re.findall(r'\[(\d{1,2}(?:\s*,\s*\d{1,2})*)\]', main)
                for y in g.split(',')})  # 只扫正文区，含 [5,6] 合并引用
print(f'  正文引用编号: {nums}')
# [11] 是按章程第九条列出的 AI 工具条目，按章程"非学术文献，不参与正文编号引用"，
# 因此正文只应出现 [1]—[10]；[11] 若出现在正文即为异常。
chk('引用 1—10 齐全', [n for n in nums if n <= 10] == list(range(1, 11)), str(nums))
chk('[11] 不参与正文引用', 11 not in nums, f'11 出现于正文' if 11 in nums else 'OK')
chk('AI声明在参考文献之前', body.find('AI 工具使用声明') < body.find('## 参考文献') if '## 参考文献' in body else False)
a1 = app.count('\n| S0')
print(f'  附录 S 站行数(A-1+A-3): {a1}')

print('=' * 70)
print(f'结论: {"全部通过" if not FAIL else "FAIL " + str(FAIL)}')
