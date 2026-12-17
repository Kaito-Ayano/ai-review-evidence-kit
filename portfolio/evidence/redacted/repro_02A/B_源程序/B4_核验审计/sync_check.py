# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""比对 sandbox 脚本与包内脚本，列出差异清单。"""
import hashlib
import os
from pathlib import Path

WS = Path('[WORKSPACE]')
PKG = WS / 'package' / 'TEAM-02A'
SB = WS / 'sandbox'


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


# 包内分组 -> 映射到 sandbox 的哪些脚本
groups = {}
for d in sorted((PKG / 'B_源程序').iterdir()):
    if not d.is_dir():
        continue
    groups[d.name] = sorted(p.stem for p in d.glob('*.py'))

diff = []
missing_sb = []
for grp, names in groups.items():
    for n in names:
        pkg_f = PKG / 'B_源程序' / grp / f'{n}.py'
        sb_f = SB / f'{n}.py'
        if not sb_f.exists():
            missing_sb.append((grp, n))
            continue
        if md5(pkg_f) != md5(sb_f):
            diff.append((grp, n, pkg_f.stat().st_size, sb_f.stat().st_size))

print('=== 包内脚本分组 ===')
for g, n in groups.items():
    print(f'  {g}: {len(n)} 个')

print('\n=== 内容不一致（包内 vs sandbox） ===')
if not diff:
    print('  无')
for grp, n, a, b in diff:
    print(f'  {grp}/{n}.py   包内 {a}B  sandbox {b}B')

print('\n=== 包内有但 sandbox 无 ===')
for grp, n in missing_sb:
    print(f'  {grp}/{n}.py')
if not missing_sb:
    print('  无')

# sandbox 里有哪些脚本未进包
pkgnames = {n for v in groups.values() for n in v}
sb_all = sorted(p.stem for p in SB.glob('*.py'))
not_in_pkg = [s for s in sb_all if s not in pkgnames]
print(f'\n=== sandbox 有 {len(sb_all)} 个 .py；未进包 {len(not_in_pkg)} 个 ===')
for s in not_in_pkg:
    print(f'  {s}.py')
