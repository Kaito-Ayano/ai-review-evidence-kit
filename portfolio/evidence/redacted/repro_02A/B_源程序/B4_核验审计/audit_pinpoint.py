# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""关键数字定点核对 v3：一律从 JSON 取权威值，再检查该值是否真的出现在论文正文中。

v2 的写法是把期望值硬编码（如 3370.96），数据一更新就全线 FAIL 且难以区分
「数据错」还是「期望值过期」。v3 改为：
  (1) 断言 JSON 内部勾稽（净现值 = 收益现值 − 成本现值 等）；
  (2) 断言该值的常见书写形式能在正文中找到；
两者任一失败即 FAIL。这样脚本不会因数据版本更迭而失效，也能真正校验
「JSON 的数字确实写进了论文」。
"""
import json, re
from pathlib import Path

ROOT = Path(__import__('os').environ.get('MW_ROOT', '[WORKSPACE]'))
D = ROOT / 'data'
q1 = json.load(open(D / 'q1.json', encoding='utf-8'))
q2 = json.load(open(D / 'q2.json', encoding='utf-8'))
q3 = json.load(open(D / 'q3_fix.json', encoding='utf-8'))
q3n = json.load(open(D / 'q3_nsga.json', encoding='utf-8'))
q4 = json.load(open(D / 'q4.json', encoding='utf-8'))
q48 = json.load(open(D / 'q4_8y.json', encoding='utf-8'))

MD = open(ROOT / 'papers' / '具身智能机器人示范应用产品的评价与优化.md', encoding='utf-8').read()
body = MD[:MD.index('## 参考文献')] if '## 参考文献' in MD else MD

rows = []


def forms(v, nd=2):
    """一个数在论文里可能的书写形式（去尾零、保留位数）。"""
    s = set()
    for k in range(0, nd + 2):
        t = f'{v:.{k}f}'
        s.add(t.rstrip('0').rstrip('.') if '.' in t else t)
    s.add(f'{v:.{nd}f}')
    return {x for x in s if x and x not in ('-', '')}


def pin(name, value, nd=2, scope='body'):
    """JSON 值是否以某种书写形式出现在论文中。
    scope='body' → 只查正文（含表 8-2 等）；'full' → 正文或附录 A/B 均可
    （附录 A-5 收录其余情景，正文只列 4 个关键情景）。"""
    hay = body if scope == 'body' else MD
    ok = any(f in hay for f in forms(value, nd))
    rows.append((ok, name, float(value), ('in-' + scope) if ok else 'NOT-FOUND'))


def eq(name, a, b, tol=1e-6):
    ok = abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))
    rows.append((ok, name, float(a), f'vs {b}'))


# ---------- 内部勾稽（不依赖论文文本） ----------
# 成本/收益现值只在 q4.json['plans'] 中，q4_8y.json 只有派生的净现值摘要
for k in ('R1 2027一次性', 'R2 三批滚动', 'R3 逐站最优年'):
    pl = q4['plans'][k]
    eq(f'{k} 净=收益−成本', pl['净现值'], pl['收益现值'] - pl['成本现值'], tol=1e-4)
    eq(f'{k} 派生净现值一致', q48[k]['净现值'], pl['净现值'], tol=1e-6)
eq('R2 净差=−817.09 量级', q4['plan_delta']['R2 三批滚动'],
   q4['plans']['R2 三批滚动']['净现值'] - q4['plans']['R1 2027一次性']['净现值'], tol=1e-4)
rec = q3['recommend']
eq('覆盖率=覆盖任务/总任务', rec['覆盖率'], rec['覆盖任务'] / float(sum(g['任务'] for g in q1['site_gap'])), tol=1e-3)

# ---------- 正文存在性 ----------
pin('轮廓系数 K=4', q1['silhouette']['4'], 3)
pin('ARI K4 vs Ward', q1['ari'], 1)
pin('Spearman 价格-性能', q1['corr']['spearman'], 3)
gsi_sorted = sorted(q1['demand'], key=lambda r: -r['GSI'])
pin('GSI 最高值', gsi_sorted[0]['GSI'], 4)
pin('GSI 次高值', gsi_sorted[1]['GSI'], 4)
pin('AHP lambda_max', q2['ahp']['lambda_max'], 4)
pin('AHP CR', q2['ahp']['CI'] / 1.12, 4)
pin('蒙特卡洛 rho 均值', q2['sens']['rho_mean'], 4)
pin('蒙特卡洛 rho 最低', q2['sens']['rho_min'], 4)
pin('TOP1 得分', q2['topsis'][0]['得分'], 4)
pin('推荐经济成本', rec['经济成本'], 2)
pin('推荐覆盖率%', rec['覆盖率'] * 100, 2)
pin('替代人力', rec['替代人力'], 0)
pin('节省人工成本', rec['节省人工成本'], 0)
pin('适配质量', rec['适配质量'], 2)
pin('采购现金', rec['采购现金'], 2)
pin('首年运维', rec['首年运维'], 2)
pin('兜底增量', q3['fallback_cost'], 2)
fr = q3['front']
pin('前沿最省点成本', min(f['经济成本'] for f in fr), 2)
pin('前沿最大覆盖点成本', max(f['经济成本'] for f in fr), 2)
pin('政务接待覆盖上限%', q3['scene_cap']['政务接待'] * 100, 2)
gaps = [g['gap'] for g in q3n['gap']]
pin('NSGA 最小差距%', min(gaps), 2)
pin('NSGA 最大差距%', max(gaps), 2)
pin('NSGA 平均差距%', sum(gaps) / len(gaps), 2)
pin('NSGA 前沿解数', len(q3n['pareto']), 0)
sv = q3['sensitive_variant'][0]
pin('民生变体成本', sv['经济成本'], 2)
pin('民生变体与推荐差额', sv['经济成本'] - rec['经济成本'], 2)

sens = {r['情景'][0]: r for r in q4['sens']}
# 表 8-2 只列 A/B/D/G 四个关键情景；C/H/I/J 在附录表 A-5，故 scope='full'
for k in ('A', 'B', 'D', 'G'):
    pin(f'{k} 冻结成本', sens[k]['冻结成本'], 2)
for k in ('C', 'E', 'F', 'H', 'I', 'J'):
    pin(f'{k} 冻结成本', sens[k]['冻结成本'], 2, scope='full')
for k in ('B', 'D', 'G', 'H', 'J'):
    pin(f'{k} 变化率%', sens[k]['成本变化率'], 2)
pin('R1 净收益现值', q4['plans']['R1 2027一次性']['净现值'], 2)
pin('R2 净收益现值', q4['plans']['R2 三批滚动']['净现值'], 2)
pin('R1−R2 净收益差', abs(q4['plan_delta']['R2 三批滚动']), 2)
pin('R1 成本现值', q4['plans']['R1 2027一次性']['成本现值'], 2)
pin('R1 收益现值', q4['plans']['R1 2027一次性']['收益现值'], 2)
pin('延期损失合计', q4['delay']['total'], 2)
pin('延期损失均值', q4['delay']['mean'], 2)
pin('R2 2027覆盖率%', q4['plans']['R2 三批滚动']['覆盖率时间线'][0]['覆盖率'] * 100, 2)
pin('采购额度使用率%', q4['budget']['采购额度使用率'] * 100, 2)
pin('总额使用率%', q4['budget']['总额使用率'] * 100, 2)
pin('静态回收期', q4['marginal']['静态回收期年'], 2)
pin('每万元覆盖任务', q4['marginal']['每万元覆盖任务'], 4)
pin('每万元替代人力', q4['marginal']['每万元替代人力'], 4)
pin('R1 2027采购现金', q4['r1_cash']['cash2027'], 2)
pin('六年净收益', q4['marginal']['六年净收益'], 2)

print(f'{"":<5}{"项目":<26}{"JSON值":>13}   检查')
print('-' * 60)
nb = 0
for ok, name, a, note in rows:
    if not ok:
        nb += 1
    print(f'{"OK  " if ok else "FAIL":<5}{name:<26}{a:>13.4f}   {note}')
print('-' * 60)
print(f'核对 {len(rows)} 项，失败 {nb} 项')
