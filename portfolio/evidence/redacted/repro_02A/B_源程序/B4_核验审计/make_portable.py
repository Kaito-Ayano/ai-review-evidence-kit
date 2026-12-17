# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把主链脚本中的硬编码 [WORKSPACE] 路径改为可重定位形式。

改造后：
  - 不设 MW_ROOT 环境变量时，行为与原版完全相同（默认 [WORKSPACE]），
    因此工作区内的逐字节一致性可直接验证"未破坏原逻辑"；
  - 设置 MW_ROOT=任意目录时，脚本读写该目录下的 data/ figures/，
    从而可在隔离环境里验证包的独立可复现性。

替换规则：
  '[WORKSPACE]/data/NAME'  -> P('data', 'NAME')
  '[WORKSPACE]/data'       -> P('data')
  '[WORKSPACE]/figures'    -> P('figures')
  '[WORKSPACE]/附件.xlsx'   -> P('附件.xlsx')
  '[WORKSPACE]/sandbox'    -> sys.path 改为脚本自身所在目录（永远正确）
  裸 '[WORKSPACE]'         -> _ROOT

用法：python sandbox/make_portable.py
"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SB = os.path.join(BASE, 'sandbox')

TARGETS = ['common.py', 'verify.py', 'export.py', 'q1.py', 'q2.py',
           'q3c.py', 'q3_nsga.py', 'q4.py', 'appendix.py', 'figs.py',
           'fig9_route.py']

PREAMBLE = '''import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def P(*parts):
    return _os.path.join(_ROOT, *parts)
'''

MARK = '_ROOT = _os.environ.get'


def inject(text):
    """在第一个 import 之后插入路径解析前导。已存在则跳过。"""
    if MARK in text:
        return text, False
    lines = text.split('\n')
    # 找到 docstring 结束后的第一个 import 行
    idx = None
    for i, ln in enumerate(lines):
        if re.match(r'^\s*(import|from)\s', ln):
            idx = i
            break
    if idx is None:
        raise RuntimeError('找不到 import 行')
    lines.insert(idx, PREAMBLE.rstrip('\n'))
    return '\n'.join(lines), True


def rewrite(text):
    # 1) sys.path.insert(0, '[WORKSPACE]/sandbox') -> 脚本自身目录
    text = re.sub(
        r"sys\.path\.insert\(0,\s*'[WORKSPACE]/sandbox'\)",
        "sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))",
        text)
    # 2) 带文件名的 data 路径
    text = re.sub(r"'[WORKSPACE]/data/([^']+)'", r"P('data', '\1')", text)
    text = re.sub(r'"[WORKSPACE]/data/([^"]+)"', r'P("data", "\1")', text)
    # 3) 裸 data / figures
    text = re.sub(r"'[WORKSPACE]/data'", "P('data')", text)
    text = re.sub(r"'[WORKSPACE]/figures'", "P('figures')", text)
    # 4) 附件
    text = re.sub(r"'[WORKSPACE]/附件\.xlsx'", "P('附件.xlsx')", text)
    # 5) 裸 [WORKSPACE]（fig9_route 的 BASE）
    text = re.sub(r"BASE = '[WORKSPACE]'", "BASE = _ROOT", text)
    # 6) export 里的 makedirs
    text = re.sub(r"os\.makedirs\('[WORKSPACE]/data', exist_ok=True\)",
                  "os.makedirs(P('data'), exist_ok=True)", text)
    return text


def main():
    changed = []
    for fn in TARGETS:
        p = os.path.join(SB, fn)
        s = open(p, encoding='utf-8').read()
        orig = s
        s, did_inject = inject(s)
        s = rewrite(s)
        if s != orig:
            open(p, 'w', encoding='utf-8').write(s)
            changed.append((fn, did_inject))
    print('改造文件数:', len(changed))
    for fn, inj in changed:
        print('  %-16s 注入前导=%s' % (fn, inj))

    # 残留检查
    print('\n=== 残留 [WORKSPACE] 硬编码 ===')
    left = 0
    for fn in TARGETS:
        p = os.path.join(SB, fn)
        for i, ln in enumerate(open(p, encoding='utf-8'), 1):
            if '[WORKSPACE]' in ln and MARK not in ln:
                print('  %s:%d %s' % (fn, i, ln.strip()[:100]))
                left += 1
    print('残留行数:', left)


if __name__ == '__main__':
    main()
