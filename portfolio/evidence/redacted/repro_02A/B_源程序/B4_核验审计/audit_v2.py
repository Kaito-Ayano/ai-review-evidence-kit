# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""最终审计 v2：表号连续性/引用对应、图号、附录、引用、数字勾稽。

v3 变更：所有结构性统计（表号、图号、引用）只在**正文区**（参考文献之前）进行。
附录 C 是源程序全文，其字符串常量里必然出现"表 6-5""图 1"这类字样，若一并统计会
产生大量假阳性（此前误报"表 6-5 未定义""图注重复"即源于此）。
附录 A/B 属于论文内容，其表号（A-1…A-5）单独统计。
"""
import json, re, os

F = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
txt = open(F, encoding='utf-8').read()
lines = txt.splitlines()

# ---------- 分区 ----------
i_ref = txt.index('## 参考文献') if '## 参考文献' in txt else len(txt)
body = txt[:i_ref]                    # 正文 + AI 声明
rest = txt[i_ref:]                    # 参考文献 + 附录
i_add = rest.index('## 附录') if '## 附录' in rest else len(rest)
refs_zone = rest[:i_add]              # 参考文献
app_zone = rest[i_add:]               # 附录 A-D（含附录 C 源码，需排除 C）

# 附录 C 起点：把 A/B 与 C 分开
i_appc = app_zone.index('### 附录 C') if '### 附录 C' in app_zone else len(app_zone)
app_ab = app_zone[:i_appc]            # 附录 A + B（论文内容）
app_c = app_zone[i_appc:]             # 附录 C + D

print('=' * 18, 'A. 章节结构')
for i, l in enumerate(lines, 1):
    if re.match(r'^#{1,3} ', l) and ('附录' not in l) and i <= len(body.splitlines()):
        print(f'  {i:5d}  {l[:70]}')

print('\n' + '=' * 18, 'B. 表号（只在正文区统计）')
defs = [(m.start(), m.group(1)) for m in re.finditer(r'^\*\*表 ([\dA]+-\d+) ', body, re.M)]
print('  正文表定义:', [d[1] for d in defs])
bynum = {}
for num in [d[1] for d in defs]:
    ch, n = num.split('-')
    bynum.setdefault(ch, []).append(int(n))
for ch, ns in sorted(bynum.items()):
    ns.sort()
    gap = [x for x in range(1, max(ns) + 1) if x not in ns]
    print(f'  第{ch}章: {ns}  缺号={gap if gap else "无"}')

print('\n' + '=' * 18, 'C. 表号引用 vs 定义（正文区）')
refs = [r for r in re.findall(r'表 ([\dA]+-\d+)', body)]
refs_num = [r for r in refs if not r.startswith('A')]
undef = sorted({r for r in refs_num if r not in [d[1] for d in defs]})
print('  引用:', sorted(set(refs_num)))
print('  未定义:', undef if undef else '无')
app_tabs = sorted({r for r in refs if r.startswith('A')})
app_defs = sorted({m.group(1) for m in re.finditer(r'^\*\*表 (A-\d+) ', app_ab, re.M)})
print('  附录表定义:', app_defs)
print('  附录表引用:', app_tabs)
print('  附录表未定义:', sorted({r for r in app_tabs if r not in app_defs}) or '无')

print('\n' + '=' * 18, 'D. 图号（正文区）')
imgs = re.findall(r'!\[图 (\d+)', body)
cap = re.findall(r'^\*图 (\d+)', body, re.M)
print('  嵌入顺序:', imgs)
print('  图注顺序:', cap)
print('  一致:', imgs == cap)
_dup = [x for x in set(cap) if cap.count(x) > 1]
print('  重复图注:', _dup if _dup else '无')

print('\n' + '=' * 18, 'E. 附录结构')
for t in ['附录 A', '附录 B', '附录 C', '附录 D', '表 A-1', '表 A-2', '表 A-3', '表 A-4', '表 A-5']:
    print(f'  {t}: 正文区 {body.count(t)} 次 / 附录区 {app_zone.count(t)} 次')

print('\n' + '=' * 18, 'F. 引用与残留')
body_res = [1 for l in body.splitlines() if '[[ref:' in l or '[[cite:' in l]
print('  正文区 [[ref:/[[cite: 真残留:', len(body_res))
print('  附录 C 源码内字符串常量（非残留）:', app_c.count('[[ref:'))
books = re.findall(r'^\[(\d+)\] ', refs_zone, re.M)
print('  书目条目:', books)
body_cites = re.findall(r'\[(\d+(?:,\d+)*)\]', body)
print('  正文引用编号集合:', sorted({x for grp in body_cites for x in grp.split(',')}, key=int))

print('\n' + '=' * 18, 'G. 关键数字')
for k in ['3372.49', '94.61', '13157.86', '817.09', '2467', '2498']:
    print(f'  {k}: 正文 {body.count(k)} 次')

print('\n' + '=' * 18, 'H. 规模')
print(f'  正文区汉字 {len(re.findall(r"[\u4e00-\u9fff]", body))}，行 {len(body.splitlines())}')
print(f'  全文件汉字 {len(re.findall(r"[\u4e00-\u9fff]", txt))}，行 {len(lines)}')
