# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""修 data/_a5_block.md：
① 成本变化率按「优化成本 / 基准冻结成本 − 1」重算（与 q4.py 口径一致），
   修正 G 情景 24.16→24.17（真值 24.1652，JSON 中 24.165 是三位截断）；
② 负号统一为 U+2212。
幂等：重复运行不再改变。
"""
import json, re, hashlib

BLOCK = '[WORKSPACE]/data/_a5_block.md'
d = json.load(open('[WORKSPACE]/data/q4.json', encoding='utf-8'))
sens = {s['情景']: s for s in d['sens']}
base = sens['A 基准']['冻结成本']          # 3372.49

# 权威变化率：优化成本 / 基准 − 1（与 q4.py 的 成本变化率 同口径）
auth = {}
for k, s in sens.items():
    auth[k] = round((s['优化成本'] / base - 1) * 100, 2)
print('权威变化率（优化成本/基准−1）:')
for k, v in auth.items():
    print(f'  {k:<24} {v:>8.2f}')

s = open(BLOCK, encoding='utf-8').read()
h0 = hashlib.md5(s.encode()).hexdigest()

out, changed = [], []
for line in s.splitlines():
    if not line.startswith('|'):
        out.append(line); continue
    cells = line.split('|')
    scene = cells[1].strip() if len(cells) > 6 else ''
    if scene in auth and len(cells) >= 10:
        newv = auth[scene]
        old = cells[6].strip()
        if newv == 0:
            newtxt = '—'
        else:
            sign = '+' if newv > 0 else '−'
            newtxt = f'**{sign}{abs(newv):.2f}%**'
        if old != newtxt:
            changed.append((scene, old, newtxt))
            cells[6] = f' {newtxt} '
    out.append('|'.join(cells))

s2 = '\n'.join(out) + ('\n' if s.endswith('\n') else '')
# 表格行内 ASCII 负号检查
bad = [l for l in s2.splitlines() if l.startswith('|') and re.search(r'\*\*-\d', l)]
open(BLOCK, 'w', encoding='utf-8').write(s2)
h1 = hashlib.md5(s2.encode()).hexdigest()
print(f'\nmd5 {h0} -> {h1}  changed={h0 != h1}')
for c in changed:
    print('  修正', c)
print('ASCII 负号残留:', len(bad))
