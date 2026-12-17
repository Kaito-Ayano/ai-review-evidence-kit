# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""逐项比对更正版重算结果与定稿结果，量化 5 格精度门槛变更对四问的影响。"""
import json

OLD = '[WORKSPACE]/data'
NEW = '/tmp/iso_newdata/data'


def load(base, name):
    return json.load(open('%s/%s' % (base, name)))


print('=' * 72)
print('问题一：描述统计 / 聚类 / GSI')
print('=' * 72)
q1o, q1n = load(OLD, 'q1.json'), load(NEW, 'q1.json')
print('  顶层键:', list(q1o.keys()))
for k in q1o:
    if isinstance(q1o[k], (int, float)):
        print('  %-22s 定稿=%-12s 更正=%s %s' % (
            k, q1o[k], q1n[k], '' if q1o[k] == q1n[k] else '  ** 变化 **'))

print()
print('  -- GSI 缺口强度 --')
for a, b in zip(q1o['demand'], q1n['demand']):
    tag = '' if a.get('GSI') == b.get('GSI') else '  ** 变化 **'
    print('     %-10s GSI 定稿=%.4f 更正=%.4f%s' % (a.get('场景') or a.get('scene'), a.get('GSI', 0), b.get('GSI', 0), tag))

print()
print('  -- 聚类 --')
for key in q1o:
    if 'k' in str(key).lower() or 'cluster' in str(key).lower():
        print('     %s: 定稿=%s 更正=%s' % (key, str(q1o[key])[:110], str(q1n.get(key))[:110]))

print()
print('=' * 72)
print('问题二：TOPSIS 排序')
print('=' * 72)
q2o, q2n = load(OLD, 'q2.json'), load(NEW, 'q2.json')
print('  顶层键:', list(q2o.keys()))
for k in q2o:
    if isinstance(q2o[k], (int, float, str)):
        same = q2o[k] == q2n.get(k)
        print('  %-24s 定稿=%-14s 更正=%-14s %s' % (k, q2o[k], q2n.get(k), '' if same else '** 变化 **'))

def rank_of(q2):
    for key in ('rank', 'ranking', 'scores', 'topsis'):
        v = q2.get(key)
        if isinstance(v, list) and v:
            return v
    return None

ro, rn = rank_of(q2o), rank_of(q2n)
if ro and rn:
    print()
    print('  -- 排序前 15 --')
    print('     定稿:', [x.get('产品编号') or x.get('pid') for x in ro[:15]])
    print('     更正:', [x.get('产品编号') or x.get('pid') for x in rn[:15]])

print()
print('=' * 72)
print('问题三：多目标优化 / 推荐方案')
print('=' * 72)
q3o, q3n = load(OLD, 'q3_fix.json'), load(NEW, 'q3_fix.json')
print('  顶层键:', list(q3o.keys()))


def dig(d, path=''):
    out = []
    if isinstance(d, dict):
        for k, v in d.items():
            out += dig(v, path + '/' + str(k))
    elif isinstance(d, list):
        out.append((path, 'list[%d]' % len(d)))
    else:
        out.append((path, d))
    return out

fo = dict(dig(q3o))
fn = dict(dig(q3n))
chg = 0
for p in fo:
    if p in fn and fo[p] != fn[p]:
        chg += 1
        if chg <= 40:
            print('  变化 %-52s 定稿=%-16s 更正=%s' % (p, fo[p], fn[p]))
print('  >>> 标量字段变化数: %d / %d' % (chg, len(fo)))

print()
print('=' * 72)
print('问题四：灵敏度 / 滚动')
print('=' * 72)
q4o, q4n = load(OLD, 'q4.json'), load(NEW, 'q4.json')
fo, fn = dict(dig(q4o)), dict(dig(q4n))
chg = 0
for p in fo:
    if p in fn and fo[p] != fn[p]:
        chg += 1
        if chg <= 40:
            print('  变化 %-52s 定稿=%-16s 更正=%s' % (p, fo[p], fn[p]))
print('  >>> 标量字段变化数: %d / %d' % (chg, len(fo)))
