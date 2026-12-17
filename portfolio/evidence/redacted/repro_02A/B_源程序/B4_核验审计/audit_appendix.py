# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""独立核验：附录三表行数/表头、前沿表与 q3_fix.json 逐格一致、摘要数字。"""
import json, re

F = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
lines = open(F, encoding='utf-8').read().splitlines()

def find(pred, start=0):
    for i in range(start, len(lines)):
        if pred(lines[i]):
            return i
    return -1

ia = find(lambda l: l.startswith('### 附录 A'))
ib = find(lambda l: l.startswith('### 附录 B'))
ic = find(lambda l: l.startswith('### 附录 C'))
print('附录起止行:', ia + 1, ib + 1, ic + 1, 'total', len(lines))

def blocks_in(a, b):
    """返回该区间内所有连续 '|' 行的块"""
    out, cur = [], []
    for i in range(a, b):
        if lines[i].lstrip().startswith('|'):
            cur.append((i, lines[i]))
        else:
            if cur:
                out.append(cur); cur = []
    if cur: out.append(cur)
    return out

bl = blocks_in(ia, ib)
print('附录A/B 区间表格块数:', len(bl))
for k, b in enumerate(bl, 1):
    ncol = b[0][1].count('|') - 1
    print(f'  块{k}: 行{L b if False else b[0][0]+1}-{b[-1][0]+1} 总行{len(b)} 列{ncol} 首格={b[0][1].strip()[:46]!r}')
    # 列数一致性
    bad = [(i + 1, r.count('|') - 1) for i, r in b if not re.match(r'^\|[\s\-:|]+\|$', r.strip()) and r.count('|') - 1 != ncol]
    if bad:
        print('    !! 列数异常:', bad[:5])
