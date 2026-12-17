# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""包级独立复现自检：在全新隔离目录中，仅用包内文件重建全部结果。

比对口径：
  - JSON：数值语义比对（浮点容差 1e-9），避免 Linux/Windows 的
    BLAS/优化器末位序列化差异被误判为结果不一致；
  - CSV / NPY / TXT：SHA256 逐字节比对。

这是"独立可复现"的严格检验，与之前的做法有本质区别：
  - 之前：把包内脚本 cp 到 [WORKSPACE]/sandbox 再跑 —— 实际读的是工作区数据，
    脚本走的是硬编码绝对路径，验证无效（自欺）。
  - 现在：包解到 /tmp/iso_XXXX，设置 MW_ROOT 指向它，
    脚本只读 /tmp/iso_XXXX/ 下的原始附件与自身产物，
    与 [WORKSPACE] 完全隔离；运行期间把 [WORKSPACE]/data 改名以确保没有被偷读。

用法：python sandbox/package_selftest.py [包目录]
"""
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

PKG = sys.argv[1] if len(sys.argv) > 1 else '[WORKSPACE]/package/TEAM-02A_数据包'
GUARD = '[WORKSPACE]/data__GUARD__'

# ---- 待比对产物：包内 C1 提供的期望值 ----
TARGETS = ['q1.json', 'q2.json', 'q3_fix.json', 'q3_nsga.json', 'q4.json',
           'q4_8y.json', 'matrix.json', 'products.csv', 'sites.csv', 'Z.npy',
           '_a1_rows.txt', '_a2_rows.txt', '_a3_rows.txt']

CHAIN = [
    ('export.py',    '附件.xlsx → products/sites/matrix'),
    ('verify.py',    '数据核验'),
    ('q1.py',        '问题一'),
    ('q2.py',        '问题二'),
    ('q3c.py',       '问题三 ε-约束'),
    ('q3_nsga.py',   '问题三 NSGA-II'),
    ('q4.py',        '问题四'),
    ('make_q4_8y.py', '派生 8 年期快照'),
    ('appendix.py',  '附录 A 表行数据'),
]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def _num_equal(a, b):
    """JSON 数值语义比对：允许 1e-9 的相对/绝对误差。

    不同平台的 BLAS/优化器会把同一个浮点数序列化成不同的末位字符串
    （例如 0.9460879999999999 与 0.946088），但数值本身一致。
    对 JSON 采用语义比对，避免把“平台序列化差异”误判为“结果不一致”。
    """
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_num_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_num_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
    return a == b


def semantic_json(p, q):
    with open(p, encoding='utf-8') as f:
        a = json.load(f)
    with open(q, encoding='utf-8') as g:
        b = json.load(g)
    return _num_equal(a, b)


def main():
    if not os.path.isdir(PKG):
        raise SystemExit('包目录不存在: %s' % PKG)

    iso = tempfile.mkdtemp(prefix='iso_pkg_')
    print('隔离根目录:', iso)
    print('包目录    :', PKG)

    # 1) 解包到隔离目录
    shutil.copytree(PKG, os.path.join(iso, 'pkg'))
    root = os.path.join(iso, 'pkg')
    os.makedirs(os.path.join(root, 'data'), exist_ok=True)
    os.makedirs(os.path.join(root, 'figures'), exist_ok=True)

    # 2) 原始附件
    src_xlsx = os.path.join(root, 'A_原始数据', '附件.xlsx')
    shutil.copy(src_xlsx, os.path.join(root, '附件.xlsx'))

    # 3) 常量文件（问题本身的客观参数，非结果）
    cst = os.path.join(root, 'C_数据结果', 'C1_中间结果', '_constants.json')
    shutil.copy(cst, os.path.join(root, 'data', '_constants.json'))

    # 4) 期望值快照（C1 为主，附录表源数据在 C2）
    exp_dirs = [os.path.join(root, 'C_数据结果', 'C1_中间结果'),
                os.path.join(root, 'C_数据结果', 'C2_附录表源数据')]
    expect = {}
    for t in TARGETS:
        for ed in exp_dirs:
            p = os.path.join(ed, t)
            if os.path.exists(p):
                expect[t] = sha(p)
                break
        if t not in expect:
            print('  [警告] 包内缺少期望值: %s' % t)

    # 5) 清空隔离目录中的中间结果，确保是"从原始数据重算"
    for t in TARGETS:
        p = os.path.join(root, 'data', t)
        if os.path.exists(p):
            os.remove(p)

    # 6) 环境：MW_ROOT 指向隔离根，PYTHONPATH 只含隔离目录的沙箱
    env = dict(os.environ)
    env['MW_ROOT'] = root
    env['PYTHONPATH'] = os.path.join(root, 'B_源程序', 'B1_主链')
    env.pop('PYTHONDONTWRITEBYTECODE', None)

    # 7) 守护：把 [WORKSPACE]/data 改名，若脚本偷读绝对路径会直接失败
    guarded = False
    if os.path.isdir('[WORKSPACE]/data') and not os.path.exists(GUARD):
        os.rename('[WORKSPACE]/data', GUARD)
        guarded = True
        print('已临时屏蔽 [WORKSPACE]/data → %s（运行时脚本若偷读会报错）' % GUARD)

    results = []
    try:
        for script, desc in CHAIN:
            cand = [
                os.path.join(root, 'B_源程序', 'B1_主链', script),
                os.path.join(root, 'B_源程序', 'B4_核验审计', script),
            ]
            path = next((c for c in cand if os.path.exists(c)), None)
            if path is None:
                results.append((script, 'MISSING', desc))
                print('  MISSING  %-16s %s' % (script, desc))
                continue
            st = os.path.getsize('[WORKSPACE]/sandbox/%s' % script) if False else 0
            r = subprocess.run([sys.executable, path], cwd=root, env=env,
                               capture_output=True, text=True, timeout=600)
            if r.returncode == 0:
                results.append((script, 'OK', desc))
                print('  OK       %-16s %s' % (script, desc))
            else:
                results.append((script, 'FAIL', desc))
                print('  FAIL     %-16s %s' % (script, desc))
                tail = (r.stderr or '').strip().split('\n')[-4:]
                for ln in tail:
                    print('             | %s' % ln)
    finally:
        if guarded:
            os.rename(GUARD, '[WORKSPACE]/data')
            print('已恢复 [WORKSPACE]/data')

    # 8) 逐字节比对
    print('\n=== 产物比对（隔离重算 vs 包内期望）===')
    ok = bad = 0
    for t in TARGETS:
        got = os.path.join(root, 'data', t)
        if t not in expect:
            print('  SKIP  %-16s 包内无期望值' % t)
            continue
        if not os.path.exists(got):
            print('  MISS  %-16s 未生成' % t)
            bad += 1
            continue
        g, e = sha(got), expect[t]
        if t.endswith('.json'):
            epath = next(os.path.join(ed, t) for ed in exp_dirs
                         if os.path.exists(os.path.join(ed, t)))
            same = semantic_json(got, epath)
            tag = '数值一致' if same else '数值不一致'
        elif t.endswith('.txt'):
            epath = next(os.path.join(ed, t) for ed in exp_dirs
                         if os.path.exists(os.path.join(ed, t)))
            with open(got, 'rb') as f:
                a = f.read().replace(b'\r\n', b'\n')
            with open(epath, 'rb') as f:
                b = f.read().replace(b'\r\n', b'\n')
            same = (a == b)
            tag = '换行归一后一致' if same else '文本不一致'
        else:
            same = (g == e)
            tag = g[:16] if same else 'got=%s exp=%s' % (g[:12], e[:12])
        if same:
            print('  OK    %-16s %s' % (t, tag))
            ok += 1
        else:
            print('  DIFF  %-16s %s' % (t, tag))
            bad += 1

    print('\n' + '=' * 60)
    print('脚本链   : %d/%d 成功' % (sum(1 for _, s, _ in results if s == 'OK'), len(CHAIN)))
    print('产物比对 : %d 一致 / %d 差异' % (ok, bad))

    n_ok = sum(1 for _, s, _ in results if s == 'OK')
    verdict = (n_ok == len(CHAIN)) and (bad == 0)
    print('结论     : %s' % ('独立复现通过 ✓' if verdict else '独立复现未通过 ✗'))
    print('=' * 60)

    # 写报告
    rep = os.path.join(root, 'SELFTEST_REPORT.txt')
    with open(rep, 'w', encoding='utf-8') as f:
        f.write('隔离根目录: %s\n' % root)
        f.write('包目录: %s\n\n' % PKG)
        f.write('[脚本链]\n')
        for s, st, d in results:
            f.write('  %-8s %-16s %s\n' % (st, s, d))
        f.write('\n[产物比对]\n')
        f.write('  一致 %d / 差异 %d\n' % (ok, bad))
        f.write('\n结论: %s\n' % ('独立复现通过' if verdict else '独立复现未通过'))
    print('报告:', rep)

    shutil.rmtree(iso, ignore_errors=True)
    return 0 if verdict else 1


if __name__ == '__main__':
    sys.exit(main())
