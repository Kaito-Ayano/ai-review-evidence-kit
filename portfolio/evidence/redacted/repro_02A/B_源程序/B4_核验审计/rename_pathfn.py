# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把 P(...) 全面改名为 _MWP(...)，避免与脚本内部的局部变量 P 冲突。

背景：verify.py 与 q3_nsga.py 内部都有 `P = ...` 的局部变量，
把 globals 中的路径函数 P 覆盖掉，导致 TypeError: 'list' object is not callable。
改名后加一致性自检：确认替换后不再有 `P('` 形式的调用残留。
"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SB = os.path.join(BASE, 'sandbox')
TARGETS = ['common.py', 'verify.py', 'export.py', 'q1.py', 'q2.py',
           'q3c.py', 'q3_nsga.py', 'q4.py', 'appendix.py', 'figs.py',
           'fig9_route.py']

# 前导里的函数定义
OLD_DEF = 'def P(*parts):\n    return _os.path.join(_ROOT, *parts)'
NEW_DEF = 'def _MWP(*parts):\n    return _os.path.join(_ROOT, *parts)'

changed = []
for fn in TARGETS:
    p = os.path.join(SB, fn)
    s = open(p, encoding='utf-8').read()
    orig = s
    s = s.replace(OLD_DEF, NEW_DEF)
    # 只替换函数调用形式 P('...') / P("...")
    s = re.sub(r"(?<![\w.])P\('", "_MWP('", s)
    s = re.sub(r'(?<![\w.])P\("', '_MWP("', s)
    if s != orig:
        open(p, 'w', encoding='utf-8').write(s)
        changed.append(fn)

print('改名脚本数:', len(changed))
for fn in changed:
    print('  ', fn)

print('\n=== 残留检查 ===')
bad = 0
for fn in TARGETS:
    p = os.path.join(SB, fn)
    for i, ln in enumerate(open(p, encoding='utf-8'), 1):
        if re.search(r"(?<![\w.])P\('|(?<![\w.])P\(\"", ln):
            print('  残留 %s:%d %s' % (fn, i, ln.strip()[:90]))
            bad += 1
        if 'def P(' in ln:
            print('  残留定义 %s:%d' % (fn, i))
            bad += 1
print('残留数:', bad)

# 语法编译检查
print('\n=== 语法编译 ===')
import py_compile
for fn in TARGETS:
    p = os.path.join(SB, fn)
    try:
        py_compile.compile(p, doraise=True)
        print('  OK  ', fn)
    except Exception as e:
        print('  FAIL', fn, e)
