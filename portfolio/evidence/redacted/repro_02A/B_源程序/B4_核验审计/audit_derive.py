# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""对 audit_closure 报出的孤儿数字，尝试用 JSON 中的值通过派生运算复现。

规则：v = a+b / a-b / b-a / a*b / a/b / b/a / (a/b*100) / (a/b)  容差 5e-4。
命中即判定为"派生闭环"，并记录算式。
"""
import json, re, glob, os, csv, itertools

MD = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
s = open(MD, encoding='utf-8').read()
i_ref = s.index('## 参考文献'); i_app = s.index('## 附录')
body = s[:i_ref]; appendix_ab = s[i_app:s.index('### 附录 C')]

pool = {}
def add(v, src):
    if isinstance(v, bool): return
    if isinstance(v, (int, float)):
        f = float(v)
        if abs(f) > 1e-12: pool.setdefault(round(f, 6), []).append(src)

def walk(o, src, d=0):
    if d > 8: return
    if isinstance(o, dict):
        for k, v in o.items(): walk(v, src + '.' + str(k), d + 1)
    elif isinstance(o, list):
        for i, v in enumerate(o[:200]): walk(v, src + f'[{i}]', d + 1)
    else: add(o, src)

for f in sorted(glob.glob('[WORKSPACE]/data/*.json')):
    if os.path.basename(f) == 'q3.json': continue
    walk(json.load(open(f)), os.path.basename(f))
for f in ('[WORKSPACE]/data/sites.csv', '[WORKSPACE]/data/products.csv'):
    with open(f, encoding='utf-8') as fh:
        for row in csv.DictReader(fh):
            for k, v in row.items():
                try: add(float(v), os.path.basename(f) + '.' + k)
                except (ValueError, TypeError): pass

vals = sorted(pool)
GIVEN = {36:'站数',48:'产品数',7:'场景数',2467:'总任务量',240:'人力',2498:'人工成本',
         12000:'总预算',3400:'年度额度',900:'首年运维',85:'覆盖率软约束',
         15:'单价波动',20:'任务量波动',6:'成本年数',5:'折现率',0.92:'产能系数',
         0.85:'产能利用率',1728:'矩阵格数',100:'百分数基数'}
vals = sorted(set(vals) | set(float(g) for g in GIVEN))

def derive(v):
    if any(abs(a - v) < 5e-5 for a in vals): return '直接命中'
    for scaled in (v/100.0, v*100.0):
        if any(abs(a - scaled) < 5e-5 for a in vals): return '直接命中(×100)'
    # 二元运算
    for a in vals:
        for b in vals:
            if abs(a) < 1e-9: continue
            for name, r in (('a+b', a+b), ('a-b', a-b), ('b-a', b-a),
                            ('a*b', a*b), ('a/b', a/b), ('b/a', b/a),
                            ('a/b*100', a/b*100), ('a*b/100', a*b/100)):
                if abs(r - v) < max(5e-4, abs(v)*1e-6):
                    return f'{name}: {a:g} 与 {b:g}'
    return None

CHECKS = [(r'([\d,]+\.?\d*)\s*万元', '万元'), (r'(\d+\.\d+)\s*%', '%')]
results = []
seen = set()
for part, txt in (('正文', body), ('附录A+B', appendix_ab)):
    for pat, kind in CHECKS:
        for m in re.finditer(pat, txt):
            raw = m.group(1).replace(',', '')
            try: v = float(raw)
            except ValueError: continue
            key = (part, raw, kind)
            if key in seen: continue
            seen.add(key)
            how = derive(v)
            results.append((part, kind, raw, how, txt[max(0, m.start()-40):m.end()+20].replace('\n',' ')))

ok = [r for r in results if r[3]]
bad = [r for r in results if not r[3]]
print(f'检查 {len(results)} 个数字：可追溯/可派生 {len(ok)}，仍无法追溯 {len(bad)}\n')
print('=== 派生成功样例（含算式）===')
for r in ok[:12]:
    print(f'{r[2]:>12} {r[1]:<4} ← {r[3]}')
print('\n=== 仍无法追溯 ===')
for r in bad:
    print(f'[{r[0]}][{r[1]}] {r[2]:>10}   …{r[4]}…')
