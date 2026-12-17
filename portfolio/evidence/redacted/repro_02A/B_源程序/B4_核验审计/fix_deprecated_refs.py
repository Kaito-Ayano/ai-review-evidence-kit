# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""
修复 q3.json / q4_6y.json 归档后失效的脚本引用，保证复现链不断。

背景：deprecate_q3.py 已把 q3.json、q4_6y.json 移入 data/_deprecated/，
但只改了 q3c.py / q4.py / figs.py，遗漏了 q3_nsga.py（主链）、q3b.py、diag4.py、verify_6y.py。

处理：
  q3_nsga.py   —— Q3 只加载、从未使用（死加载），删除该行
  q3b.py       —— 历史版本脚本，路径改指 _deprecated/
  diag4.py     —— 诊断脚本，路径改指 _deprecated/
  verify_6y.py —— 其输出写入 _deprecated/，避免在 data/ 根下再生废弃文件
"""
import os

BASE = '[WORKSPACE]'
SB = f'{BASE}/sandbox'

patches = [
    # (文件, 原文, 新文, 说明)
    ('q3_nsga.py',
     "Q3 = json.load(open('[WORKSPACE]/data/q3.json'))\n",
     "",
     '死加载，删除'),
    ('q3b.py',
     "Q3 = json.load(open('[WORKSPACE]/data/q3.json'))",
     "Q3 = json.load(open('[WORKSPACE]/data/_deprecated/q3.json'))  # 已归档，历史脚本仅供追溯",
     '路径改指 _deprecated/'),
    ('diag4.py',
     "d = json.load(open('[WORKSPACE]/data/q3.json'))",
     "d = json.load(open('[WORKSPACE]/data/_deprecated/q3.json'))  # 已归档",
     '路径改指 _deprecated/'),
    ('verify_6y.py',
     "json.dump(out, open('[WORKSPACE]/data/q4_6y.json', 'w'), ensure_ascii=False, indent=1)",
     "json.dump(out, open('[WORKSPACE]/data/_deprecated/q4_6y.json', 'w'), ensure_ascii=False, indent=1)",
     '写入改指 _deprecated/'),
    ('verify_6y.py',
     "print('\\n已写入 data/q4_6y.json')",
     "print('\\n已写入 data/_deprecated/q4_6y.json（废弃口径，仅供追溯）')",
     '提示文案同步'),
]

for fn, old, new, note in patches:
    p = f'{SB}/{fn}'
    s = open(p, encoding='utf-8').read()
    if old not in s:
        print(f'[SKIP] {fn}: 目标文本未找到（可能已改）— {note}')
        continue
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print(f'[OK]   {fn}: {note}')

# 复查：sandbox 下是否仍有指向 data/q3.json 或 data/q4_6y.json 的活引用
print('\n=== 复查残留活引用 ===')
import glob
bad = []
for p in sorted(glob.glob(f'{SB}/*.py')):
    for i, line in enumerate(open(p, encoding='utf-8'), 1):
        if 'data/q3.json' in line or 'data/q4_6y.json' in line:
            bad.append((os.path.basename(p), i, line.strip()[:100]))
for b in bad:
    print(f'  {b[0]}:{b[1]}  {b[2]}')
print(f'共 {len(bad)} 处（f-string 中的 _deprecated 路径不算）')
