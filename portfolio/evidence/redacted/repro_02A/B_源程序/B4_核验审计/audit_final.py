# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""定稿审计：前沿表/推荐方案/摘要 与 q3_fix.json、q4.json 逐格核对；图号表号交叉引用。"""
import json, re

F = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
txt = open(F, encoding='utf-8').read()
lines = txt.splitlines()
q3 = json.load(open('[WORKSPACE]/data/q3_fix.json', encoding='utf-8'))
q4 = json.load(open('[WORKSPACE]/data/q4.json', encoding='utf-8'))

print('=' * 20, '1. 前沿表 vs q3_fix.front')
front = q3['front']
for i, l in enumerate(lines):
    if l.startswith('| 点 | 覆盖率'):
        hdr, sep = i, i + 1
        for k, p in enumerate(front):
            row = lines[i + 2 + k]
            cells = [c.strip() for c in row.strip('|').split('|')]
            print(f'  行{k+1}: {cells[0]} 覆盖{cells[1]} 成本{cells[2]} 台{cells[3]} 站{cells[4]} 人力{cells[5]} 省{cells[6]} 适配{cells[7]}')
        break

print('\n' + '=' * 20, '2. 推荐方案 vs q3_fix.recommend')
R = q3['recommend']
print('  JSON:', {k: R[k] for k in ['经济成本', '覆盖率', '覆盖任务', '替代人力', '节省人工成本', '适配质量', '台数', '覆盖站数']})
print('  场景覆盖:', {k: round(v, 4) for k, v in R['场景覆盖率'].items()})

print('\n' + '=' * 20, '3. 正文中推荐方案关键值出现次数')
_must = [f"{R['经济成本']:.2f}", f"{R['覆盖率']*100:.2f}%", f"{R['台数']} 台",
         f"{R['覆盖站数']} 站", f"{R['替代人力']:.0f} 人", f"{R['节省人工成本']:.0f}",
         f"{R['适配质量']:.2f}", f"{R['采购现金']:.2f}", f"{R['首年运维']:.2f}"]
print('  期望值（由 JSON 生成）:', _must)
for k in _must:
    print(f'  {k:12s} {txt.count(k)}')

print('\n' + '=' * 20, '4. 8.2 灵敏度表 vs q4.sens')
sens = q4['sens']
print('  scenarios:', len(sens))
for s in sens:
    name = s['情景']
    print(f"  {name:26s} 冻结{s['冻结成本']:9.2f} 优化{s['优化成本']:9.2f} 冻结覆盖{s['冻结覆盖率']:.4f} 台增{s.get('台数增量', s.get('优化台数', 0) - s.get('冻结台数', 0))}")

print('\n' + '=' * 20, '5. 图号与表号（正文区）')
# 附录 C 是源码全文，其字符串里含"图 1""表 A-1"等字样，统计结构时须排除。
_i_ref = txt.index('## 参考文献') if '## 参考文献' in txt else len(txt)
body = txt[:_i_ref]
_appc_i = txt.index('### 附录 C') if '### 附录 C' in txt else len(txt)
app_ab = txt[_i_ref:_appc_i]

figs = re.findall(r'!\[图 (\d+)[^\]]*\]', body)
print('  图片嵌入（按出现顺序）:', figs)
print('  图注顺序:', re.findall(r'^\*图 (\d+)', body, re.M))
figref = sorted(set(int(x) for x in re.findall(r'图 (\d+)', body) if int(x) <= 12))
print('  正文提到的图号:', figref)
tabs = re.findall(r'^\*\*表 ([\dA\-]+)', body, re.M)
print('  正文表标题:', tabs)
print('  附录 A 表标题:', re.findall(r'^\*\*表 (A-\d+)', app_ab, re.M))

print('\n' + '=' * 20, '6. 章节交叉引用存在性')
secs = set(re.findall(r'^### (\d+\.\d+)', body, re.M))
secs |= set(re.findall(r'^## ([一二三四五六七八九])、', txt, re.M))
xr = re.findall(r'(\d+\.\d+) 节', txt)
missing = sorted({x for x in xr if x not in secs})
print('  引用的节号:', sorted(set(xr)))
print('  缺失的节号:', missing if missing else '无')
