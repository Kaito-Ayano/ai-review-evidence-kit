# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）

"""为附录 B.3 清单所列全部源程序，在文件首部加入章程第十二条要求的 AI 辅助注释。

幂等：已含标记则跳过。
注释头放在最前面（docstring 之前），因为章程要求"在程序前面添加注释"。
"""
import sys
sys.path.insert(0, '[WORKSPACE]/sandbox')
import importlib.util

spec = importlib.util.spec_from_file_location('reb', '[WORKSPACE]/sandbox/rebuild_appendix.py')

BASE = '[WORKSPACE]'
MD = f'{BASE}/papers/具身智能机器人示范应用产品的评价与优化.md'

# 从 rebuild_appendix.py 中取出 FILES 清单（不改动文档）
import re
src = open(f'{BASE}/sandbox/rebuild_appendix.py', encoding='utf-8').read()
block = src[src.index('FILES = ['):src.index('\n]\n', src.index('FILES = [')) + 3]
ns = {}
exec(block, ns)
FILES = ns['FILES']

MARK = '# 本程序及代码是在AI工具辅助下完成的。'
HEADER = (
    MARK + '\n'
    '# AI工具名称: DeepSeek、豆包\n'
    '# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）\n'
    '# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司\n'
    '# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）\n'
)

added, skipped = [], []
for fn, tag, desc in FILES:
    p = f'{BASE}/sandbox/{fn}'
    s = open(p, encoding='utf-8').read()
    if MARK in s:
        skipped.append(fn)
        continue
    # 若首行是 shebang 则保留在最前
    if s.startswith('#!'):
        first, rest = s.split('\n', 1)
        s = first + '\n' + HEADER + rest
    else:
        s = HEADER + s
    open(p, 'w', encoding='utf-8').write(s)
    added.append(fn)

print('added', len(added), 'skipped', len(skipped))
print('added:', added)
if skipped:
    print('skipped:', skipped)

# 校验：每个文件前 6 行都应含 MARK
bad = []
for fn, tag, desc in FILES:
    head = open(f'{BASE}/sandbox/{fn}', encoding='utf-8').read()[:400]
    if MARK not in head:
        bad.append(fn)
print('缺注释头的文件:', bad if bad else '无')
