# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""全稿自检：结构、图号、表号、引用、过期数字、附录勾稽。只读，不改文件。

修正记录：
- 附录三表定位改用"附录标题行"而非首次出现，避免命中正文交叉引用；
- 附录行数只在"附录 A 段落"内统计，不受附录 C 源码干扰；
- 过期数字扫描跳过附录 C 源码段（源码里出现旧数属正常，是修正过程的记录）；
- 补上 A-3 台数合计的真实计算。
"""
import re

MD = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
s = open(MD, encoding='utf-8').read()
L = s.splitlines()

# ---- 关键锚点 ----
i_app = s.index('\n## 附录')
i_appC = s.index('### 附录 C')
body = s[:s.index('## 参考文献')]
main = s[:i_app]            # 标题+摘要+正文+AI声明+参考文献（不含附录）
appA = s[s.index('### 附录 A'):s.index('### 附录 B')]

print('=' * 60)
print('1. 总体')
print('bytes', len(s.encode()), '| lines', len(L))
print('CJK chars(全文)', len(re.findall(r'[\u4e00-\u9fff]', s)))
print('CJK chars(不含附录)', len(re.findall(r'[\u4e00-\u9fff]', main)))

print('=' * 60)
print('2. 章节结构')
for i, l in enumerate(L, 1):
    if re.match(r'^#{1,3} ', l) and i < s[:i_app].count('\n') + 2:
        print(f'{i:5d}  {l[:70]}')

print('=' * 60)
print('3. 引用残留与编号')
# 口径：正文+书目（main）内为“真残留”；附录 C 源码里出现 [[ref: 属检测脚本自身的字符串常量，单独报告
resid_main = main.count('[[ref:')
resid_src = s.count('[[ref:') - resid_main
print('正文区 [[ref: 真残留:', resid_main)
print('附录C 源码中的字符串常量:', resid_src, '（非残留）')
print('正文区 [[cite: 真残留:', main.count('[[cite:'))
nums = re.findall(r'\[(\d+(?:,\s*\d+)*)\]', body)
print('正文引用标记（按出现序）:', nums)
entries = re.findall(r'^\[(\d+)\]', s[s.index('## 参考文献'):i_app], re.M)
print('书目条目:', entries)

print('=' * 60)
print('4. 图：嵌入顺序 vs 交叉引用')
caps = re.findall(r'!\[图 (\d+)[^\]]*\]\(([^)]+)\)', s)
print('嵌入图数', len(caps))
for n, u in caps:
    print(f'  图 {n:>2}  {u.split("/")[-1]}')
capnums = [int(n) for n, _ in caps]
print('图号连续:', capnums == list(range(1, len(capnums) + 1)), capnums)
print('正文提到的图号:', sorted({int(x) for x in re.findall(r'图\s*(\d+)', body)}))

print('=' * 60)
print('5. 表号')
tabs = re.findall(r'\*\*表 ([A-Z0-9\-]+)', main)   # 仅正文+书目，排除附录 C 源码
print('表标题:', tabs)
chap = [t for t in tabs if not t.startswith('A')]
for ch in sorted({t.split('-')[0] for t in chap}, key=int):
    ns = sorted(int(t.split('-')[1]) for t in chap if t.split('-')[0] == ch)
    gap = [x for x in range(1, max(ns) + 1) if x not in ns]
    print(f'  表{ch}: {ns}  缺号={gap if gap else "无"}')
refs = sorted({r for r in re.findall(r'表 ([\d]+-[\d]+)', body)})
undef = [r for r in refs if r not in chap]
print('  正文表号引用:', refs)
print('  未定义:', undef if undef else '无')

print('=' * 60)
print('6. 过期数字扫描（仅正文+书目，跳过附录 C 源码）')
# 过期数字清单：只列「已推翻且不会再合法出现」的旧值。注意 3370.96 等 V2 值
# 属「数据版本更迭」，不在此列（避免把旧数据误判为错误）；由第 7 节按 JSON 校验。
stale = ['3547', '227 人', '12 指标', '1.8%—3.8%', '33 站', '11048.28', '798.53',
         '3991.46', '13159.99', '1441.89', '813.05']
for t in stale:
    c = main.count(t)
    if c:
        print(f'  !! "{t}" 出现 {c} 次')
        for i, l in enumerate(main.splitlines(), 1):
            if t in l:
                print(f'       L{i}: {l[:110]}')
    else:
        print(f'  ok  "{t}" 未出现')

print('=' * 60)
print('7. 定稿数字是否齐全')
# 定稿数字一律从 JSON 取，避免硬编码随数据版本失效
import json as _json, os as _os
_D = _os.path.join(_os.environ.get('MW_ROOT', '[WORKSPACE]'), 'data')
_q3 = _json.load(open(_os.path.join(_D, 'q3_fix.json'), encoding='utf-8'))
_q4 = _json.load(open(_os.path.join(_D, 'q4.json'), encoding='utf-8'))
_q3n = _json.load(open(_os.path.join(_D, 'q3_nsga.json'), encoding='utf-8'))
_R = _q3['recommend']
_g = [x['gap'] for x in _q3n['gap']]
_p1 = _q4['plans']['R1 2027一次性']
_p2 = _q4['plans']['R2 三批滚动']
must = [f"{_R['经济成本']:.2f}", f"{_R['覆盖率']*100:.2f}",
        f"{_R['台数']}", f"{_R['覆盖站数']}", f"{_R['替代人力']:.0f}",
        f"{_R['节省人工成本']:.0f}", f"{_q4['marginal']['静态回收期年']:.2f}", '13 项',
        f"{min(_g):.2f}%", f"{max(_g):.2f}%", f"{_q3['scene_cap']['政务接待']*100:.2f}",
        f"{_p1['净现值']:.2f}", f"{_p2['净现值']:.2f}", f"{abs(_q4['plan_delta']['R2 三批滚动']):.2f}"]
for m in must:
    print(f'  {"ok " if m in main else "MISS"}  {m} ({main.count(m)})')

print('=' * 60)
print('8. 表格行完整性')
blocks, cur = [], []
for i, l in enumerate(L, 1):
    if l.strip().startswith('|'):
        cur.append((i, l))
    else:
        if len(cur) > 2:
            blocks.append(cur)
        cur = []
if len(cur) > 2:
    blocks.append(cur)
bad = 0
for b in blocks:
    if len({l.count('|') for _, l in b}) > 1:
        bad += 1
        print(f'  !! 表格列数不一致 起始 L{b[0][0]}')
print(f'表格块 {len(blocks)} 个，列数不一致 {bad} 个')

print('=' * 60)
print('9. 附录勾稽（仅在附录 A 段内统计）')
print('A-1 站点行', len([l for l in appA.split('表 A-2')[0].splitlines() if re.match(r'^\| S\d', l)]))
seg2 = appA.split('表 A-2')[1].split('表 A-3')[0]
print('A-2 产品行', len([l for l in seg2.splitlines() if re.match(r'^\|\s*\d+\s*\|\s*R\d', l)]))
a3 = appA.split('表 A-3')[1].split('表 A-4')[0]
a3rows = [l for l in a3.splitlines() if re.match(r'^\| S\d', l)]
print('A-3 站点行', len(a3rows))
tot = 0
for l in a3rows:
    c = [x.strip() for x in l.split('|')]
    if len(c) > 6 and c[6].isdigit():
        tot += int(c[6])
print('A-3 台数合计', tot)
a4 = appA.split('表 A-4')[1].split('表 A-5')[0]
print('A-4 对照行（列位 J—T 共 11 行）', len([l for l in a4.splitlines() if re.match(r'^\| [A-T]（', l)]))
a5blk = appA.split('表 A-5')[1]
print('A-5 情景行（应为 10）', len([l for l in a5blk.splitlines() if re.match(r'^\| [A-J] ', l)]))

print('=' * 60)
print('10. 附录表号引用（正文→附录）')
for t in ['A-4', 'A-5']:
    print(f'  表 {t}: 正文提及 {body.count("表 " + t)} 次, 附录定义 {"有" if "**表 " + t in appA else "无"}')

print('=' * 60)
print('11. AI 声明位置')
print('AI 声明在参考文献之前:', s.index('AI 工具使用声明') < s.index('## 参考文献'))
