# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""端到端闭环审计：正文/附录中的每个数字，能否追溯到 data/*.json、附件原表或题给参数。

不做猜测：只报告"能否在数值池中找到对应值"，并把找不到的逐条列出供人工判定。
"""
import json, re, glob, os, csv

MD = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
s = open(MD, encoding='utf-8').read()

# 分区
i_ref = s.index('## 参考文献')
i_app = s.index('## 附录')
body = s[:i_ref]                  # 正文（含摘要、AI 声明前的正文）
appendix_ab = s[i_app:s.index('### 附录 C')]   # 附录 A + B（表格与清单）
print(f'分区：正文 {len(body.encode())}B | 附录A+B {len(appendix_ab.encode())}B')

# ---------- 1. 建数值池 ----------
pool = {}   # 值 -> 来源列表

def add(v, src):
    if isinstance(v, bool):
        return
    if isinstance(v, (int, float)):
        f = float(v)
        if abs(f) > 1e-12:
            pool.setdefault(round(f, 6), []).append(src)

def walk(o, src, depth=0):
    if depth > 8:
        return
    if isinstance(o, dict):
        for k, v in o.items():
            walk(v, src + '.' + str(k), depth + 1)
    elif isinstance(o, list):
        for i, v in enumerate(o[:200]):
            walk(v, src + f'[{i}]', depth + 1)
    else:
        add(o, src)

for f in sorted(glob.glob('[WORKSPACE]/data/*.json')):
    name = os.path.basename(f)
    if name in ('q3.json', ):          # 已被推翻，单独标记
        continue
    walk(json.load(open(f)), name)

# csv（站点/产品表）
for f in ('[WORKSPACE]/data/sites.csv', '[WORKSPACE]/data/products.csv'):
    with open(f, encoding='utf-8') as fh:
        for row in csv.DictReader(fh):
            for k, v in row.items():
                try:
                    add(float(v), os.path.basename(f) + '.' + k)
                except (ValueError, TypeError):
                    pass

print(f'数值池条目 {len(pool)}')

# ---------- 2. 题给参数（附件4说明页/附件1-2，非脚本产出）----------
GIVEN = {36: '站数', 48: '产品数', 7: '场景数', 2467: '总任务量', 240: '可替代人力',
         2498: '年人工成本', 12000: '总预算', 3400: '年度采购额度上限', 900: '首年运维上限',
         85: '场景覆盖率软约束%', 15: '单价波动%', 20: '任务量波动%', 6: '经济成本年数',
         5: '折现率%', 0.92: '单台产能系数', 0.85: '产能利用率', 1728: '适配矩阵格数'}

def match(v):
    """在数值池 / 题给参数中查找 v 的等值或舍入来源"""
    hits = []
    for cand, srcs in pool.items():
        if abs(cand - v) < 5e-5:
            hits.append((cand, srcs[0]))
    if not hits:
        # 允许百分数/小数两种表示（0.9461 vs 94.61）
        for cand, srcs in pool.items():
            for scaled in (v / 100.0, v * 100.0):
                if abs(cand - scaled) < 5e-5:
                    hits.append((cand, srcs[0] + ' (缩放100)'))
                    break
            if hits:
                break
    if not hits:
        for g, lab in GIVEN.items():
            if abs(float(g) - v) < 5e-5:
                hits.append((g, '题给参数: ' + lab))
    return hits

# ---------- 3. 抽取需核验的数字（金额/百分数/关键量）----------
CHECKS = [
    (r'([\d,]+\.?\d*)\s*万元', '万元'),
    (r'(\d+\.\d+)\s*%', '%'),
]

orphan = []
for part, txt in (('正文', body), ('附录A+B', appendix_ab)):
    for pat, kind in CHECKS:
        for m in re.finditer(pat, txt):
            raw = m.group(1).replace(',', '')
            try:
                v = float(raw)
            except ValueError:
                continue
            if not match(v):
                ctx = txt[max(0, m.start() - 45):m.end() + 25].replace('\n', ' ')
                orphan.append((part, kind, raw, ctx))

print(f'\n无法追溯的数字 {len(orphan)} 条：')
seen = set()
for part, kind, raw, ctx in orphan:
    key = (part, raw)
    if key in seen:
        continue
    seen.add(key)
    print(f'[{part}][{kind}] {raw}  …{ctx}…')
