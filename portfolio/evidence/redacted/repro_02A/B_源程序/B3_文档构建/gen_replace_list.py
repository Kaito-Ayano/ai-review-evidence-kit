# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""生成 旧值->新值 替换清单，并在论文中定位每处出现（含上下文）。"""
import json
import re

V1 = '[WORKSPACE]/backup_V1_before_update/data'
V2 = '[WORKSPACE]/data'
MD = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'

MD = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
s = open(MD, encoding='utf-8').read()
# 只在正文区（附录之前）搜索；附录 C 是源码，会误报
i_app = s.find('\n## 附录')
body = s[:i_app] if i_app > 0 else s
print('正文区字符数 %d（全文 %d）' % (len(body), len(s)))

FILES = ['q1.json', 'q2.json', 'q3_fix.json', 'q3_nsga.json', 'q4.json', 'q4_8y.json']


def walk(d, path=''):
    out = []
    if isinstance(d, dict):
        for k, v in d.items():
            out += walk(v, path + '/' + str(k))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            out += walk(v, path + '/[%d]' % i)
    else:
        out.append((path, d))
    return out


pairs = []          # (path, old, new)
for fn in FILES:
    a = dict(walk(json.load(open('%s/%s' % (V1, fn)))))
    b = dict(walk(json.load(open('%s/%s' % (V2, fn)))))
    for p in a:
        if p in b and a[p] != b[p] and isinstance(a[p], (int, float)):
            pairs.append((fn + p, a[p], b[p]))

print('数值型变化字段: %d 个' % len(pairs))

# 为每个旧值生成可能的显示形式，检查是否出现在正文
def forms(x):
    out = set()
    if isinstance(x, float) and abs(x) < 1.5:
        out.add('%.4f' % x)
        out.add('%.2f' % x)
        out.add('%.1f' % (x * 100))
        out.add('%.2f' % (x * 100))
    else:
        out.add('%.2f' % x)
        out.add('%.1f' % x)
        out.add('%.3f' % x)
        if abs(x - round(x)) < 1e-9:
            out.add('%d' % round(x))
        out.add('{:,.2f}'.format(x))
    return sorted(f for f in out if len(f) >= 4)

print()
print('=' * 78)
print('清单：旧值 -> 新值，以及论文中命中位置')
print('=' * 78)
hits = []
for path, old, new in pairs:
    found = []
    for f in forms(old):
        for m in re.finditer(re.escape(f), body):
            found.append((f, m.start()))
    # 去重同一数值的多重形式（取最长匹配优先）
    uniq = {}
    for f, pos in found:
        uniq.setdefault(pos, (len(f), f))
    keys = sorted(uniq, key=lambda p: -uniq[p][0])
    picked, used = [], []
    for p in keys:
        if all(abs(p - q) > 3 for q in used):
            used.append(p)
            picked.append((p, uniq[p][1]))
    picked.sort()
    ctx = []
    for pos, f in picked[:6]:
        seg = body[max(0, pos - 40):pos + len(f) + 40].replace('\n', ' ')
        ctx.append('      ...%s...' % seg)
    status = '命中 %d' % len(picked) if picked else '未出现'
    print('%s' % path)
    print('   旧=%-12s 新=%-12s  %s' % ('%.4f' % old if isinstance(old, float) else old,
                                       '%.4f' % new if isinstance(new, float) else new, status))
    for c in ctx:
        print(c)
    if picked:
        hits.append((path, old, new, picked))
    print()

print('=' * 78)
print('需要在论文中替换的字段: %d' % len(hits))
