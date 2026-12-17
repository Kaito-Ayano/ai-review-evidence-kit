# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""按分类号归档竞赛数据包（v2：可移植脚本版）。

与 v1 的差异：
  1. 不再 rmtree 整个包目录 —— 根文档（README / ENVIRONMENT / LICENSE_NOTE）
     从 package/_root_docs/ 恢复，避免每次重建都要手工重写；
  2. 新增脚本纳入分类：make_portable.py / rename_pathfn.py / make_q4_8y.py /
     package_selftest.py；
  3. B1 主链补 make_q4_8y.py（q4_8y.json 的确定性派生，正文 8.3 节引它）；
  4. MANIFEST 覆盖包内全部文件（含根文档与 C4），并自动排除自身。

目录结构（分类号对应论文附录与提交要求）：
  A_原始数据/      题目附件，只读
  B_源程序/
      B1_主链/        从原始数据到论文全部结论的最小可复现链
      B2_图表/        出图脚本
      B3_文档构建/    附录与 Word 生成
      B4_核验审计/    追溯、闭环审计、一键自检
      B5_过程诊断/    数据初探、早期版本（仅供追溯）
  C_数据结果/
      C1_中间结果/    JSON / CSV / npy
      C2_附录表源数据/
      C3_图表产物/    9 张 PNG
      C4_废弃归档/    已推翻结果 + 说明
  D_论文成果/      Markdown 定稿 + Word 手稿
"""
import hashlib
import os
import shutil

SRC = '[WORKSPACE]'
PKG = '[WORKSPACE]/package/TEAM-02A'
ROOT_DOCS = '[WORKSPACE]/package/_root_docs'

B1 = 'B_源程序/B1_主链'
B2 = 'B_源程序/B2_图表'
B3 = 'B_源程序/B3_文档构建'
B4 = 'B_源程序/B4_核验审计'
B5 = 'B_源程序/B5_过程诊断'

CLASS = {
    # ---- B1 主链：顺序即执行顺序（make_q4_8y 在 q4 之后）----
    'common.py':        B1,
    'verify.py':        B1,
    'export.py':        B1,
    'q1.py':            B1,
    'q2.py':            B1,
    'q3c.py':           B1,
    'q3_nsga.py':       B1,
    'q4.py':            B1,
    'make_q4_8y.py':    B1,
    'appendix.py':      B1,
    # ---- B2 图表 ----
    'figs.py':          B2,
    'fig9_route.py':    B2,
    # ---- B3 文档构建 ----
    'add_table_captions.py': B3,
    'compress_abstract.py':  B3,
    'compress_layout.py':    B3,
    'add_ai_header.py':      B3,
    'rebuild_appendix.py':   B3,
    'build_appendix.py':     B3,
    'render_word.py':        B3,
    'render_styled.py':      B3,
    'build_docx.py':         B3,
    'build_lite.py':         B3,
    'measure_pages.py':      B3,
    'renumber_figs.py':      B3,
    'two_col_appC.py':       B3,
    # ---- B4 核验审计 ----
    'final_check.py':        B4,
    'audit_closure.py':      B4,
    'audit_derive.py':       B4,
    'audit_pinpoint.py':     B4,
    'audit_three_layer.py':  B4,
    'audit_appendix.py':     B4,
    'audit_final.py':        B4,
    'audit_v2.py':           B4,
    'verify_6y.py':          B4,
    'verify_8y.py':          B4,
    'reverse_83.py':         B4,
    'deprecate_q3.py':       B4,
    'fix_deprecated_refs.py': B4,
    'make_portable.py':      B4,
    'rename_pathfn.py':      B4,
    'package_build.py':      B4,
    'package_selftest.py':   B4,
    # ---- B3 文档构建（更正版数据批量校正，手工登记）----
    'apply_v2_numbers.py':B3,
    'apply_v3_text.py':   B3,
    'apply_v3_text2.py':  B3,
    'reconcile_numbers.py':B3,
    'gen_replace_list.py':B3,
    'locate_changes.py':  B3,
    'gen_app_tables.py':  B3,
    'fix_a5_block.py':    B3,
    'fix_math_width.py':  B3,
    'fix_table_width.py': B3,
    # ---- B4 核验审计（更正版数据与列语义裁决，手工登记）----
    'audit_current_state.py':B4,
    'audit_data_update.py':B4,
    'audit_diff_detail.py':B4,
    'audit_impact.py':    B4,
    'audit_mechanism.py': B4,
    'audit_semantics.py': B4,
    'audit_stale_numbers.py':B4,
    'audit_v3_full.py':   B4,
    'check_overflow_precise.py':B4,
    'cmp_cols.py':        B4,
    'decide_threshold.py':B4,
    'decide_threshold2.py':B4,
    'decisive.py':        B4,
    'diag_v3.py':         B4,
    'diag_v3c.py':        B4,
    'final_sem.py':       B4,
    'inspect_v3.py':      B4,
    'inspect_v3b.py':     B4,
    'pin_sem.py':         B4,
    'sem2.py':            B4,
    'semantics_enum.py':  B4,
    'sync_check.py':      B4,
    'true_semantics.py':  B4,
    'truth.py':           B4,
    'v3_final.py':        B4,
    'v3_fix2.py':         B4,
    'v3_gate.py':         B4,
    'v3_sem.py':          B4,
    'verdict.py':         B4,
    'classify_left.py':   B4,
    'register_left.py':   B4,
    'register_appendix_left.py': B4,
    'patch_reg.py':      B4,
    # ---- B5 过程诊断 ----
    'probe.py':         B5,
    'probe2.py':        B5,
    'probe3.py':        B5,
    'dump_meta.py':     B5,
    'chk_drop.py':      B5,
    'diag3.py':         B5,
    'diag4.py':         B5,
    'q3.py':            B5,   # 早期版本，推荐解已推翻
    'q3b.py':           B5,
    # ---- C 数据结果 ----
    'q1.json':          'C_数据结果/C1_中间结果',
    'q2.json':          'C_数据结果/C1_中间结果',
    'q3_fix.json':      'C_数据结果/C1_中间结果',
    'q3_nsga.json':     'C_数据结果/C1_中间结果',
    'q4.json':          'C_数据结果/C1_中间结果',
    'q4_8y.json':       'C_数据结果/C1_中间结果',
    'matrix.json':      'C_数据结果/C1_中间结果',
    'products.csv':     'C_数据结果/C1_中间结果',
    'sites.csv':        'C_数据结果/C1_中间结果',
    '_constants.json':  'C_数据结果/C1_中间结果',
    'Z.npy':            'C_数据结果/C1_中间结果',
    '_a1_rows.txt':     'C_数据结果/C2_附录表源数据',
    '_a2_rows.txt':     'C_数据结果/C2_附录表源数据',
    '_a3_rows.txt':     'C_数据结果/C2_附录表源数据',
    '_a4_block.md':     'C_数据结果/C2_附录表源数据',
    '_a5_block.md':     'C_数据结果/C2_附录表源数据',
    '_appd.md':         'C_数据结果/C2_附录表源数据',
}

FIGS = ['fig1_price_perf.png', 'fig2_demand_supply.png', 'fig3_gsi.png',
        'fig4_topsis.png', 'fig5_sensitivity.png', 'fig6_pareto.png',
        'fig7_deploy_map.png', 'fig8_rolling.png', 'fig9_route.png']


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    if os.path.exists(PKG):
        shutil.rmtree(PKG)
    os.makedirs(PKG)
    log = []

    # ---- A 原始数据 ----
    a = f'{PKG}/A_原始数据'
    os.makedirs(a)
    shutil.copy2(f'{SRC}/附件.xlsx', f'{a}/附件.xlsx')
    log.append(('A_原始数据/附件.xlsx', f'{a}/附件.xlsx'))

    # ---- B 源程序 ----
    missing = []
    for fn, dst in CLASS.items():
        if not dst.startswith('B_'):
            continue
        sp = f'{SRC}/sandbox/{fn}'
        if not os.path.exists(sp):
            missing.append(fn)
            continue
        dd = f'{PKG}/{dst}'
        os.makedirs(dd, exist_ok=True)
        shutil.copy2(sp, f'{dd}/{fn}')
        log.append((f'{dst}/{fn}', f'{dd}/{fn}'))

    # ---- C 数据结果 ----
    for fn, dst in CLASS.items():
        if not dst.startswith('C_'):
            continue
        sp = f'{SRC}/data/{fn}'
        if not os.path.exists(sp):
            missing.append(fn)
            continue
        dd = f'{PKG}/{dst}'
        os.makedirs(dd, exist_ok=True)
        shutil.copy2(sp, f'{dd}/{fn}')
        log.append((f'{dst}/{fn}', f'{dd}/{fn}'))

    # ---- C3 图表 ----
    dd = f'{PKG}/C_数据结果/C3_图表产物'
    os.makedirs(dd, exist_ok=True)
    for f in FIGS:
        sp = f'{SRC}/figures/{f}'
        if os.path.exists(sp):
            shutil.copy2(sp, f'{dd}/{f}')
            log.append((f'C_数据结果/C3_图表产物/{f}', f'{dd}/{f}'))
        else:
            missing.append(f)

    # ---- C4 废弃归档 ----
    src_dep = f'{SRC}/data/_deprecated'
    dst_dep = f'{PKG}/C_数据结果/C4_废弃归档'
    shutil.copytree(src_dep, dst_dep)
    for fn in sorted(os.listdir(dst_dep)):
        p = os.path.join(dst_dep, fn)
        if os.path.isfile(p):
            log.append((f'C_数据结果/C4_废弃归档/{fn}', p))

    # ---- D 论文成果 ----
    d = f'{PKG}/D_论文成果'
    os.makedirs(d)
    md_src = f'{SRC}/papers/具身智能机器人示范应用产品的评价与优化.md'
    docx_src = f'{SRC}/papers/论文手稿.docx'
    shutil.copy2(md_src, f'{d}/论文定稿.md')
    log.append(('D_论文成果/论文定稿.md', f'{d}/论文定稿.md'))
    if os.path.exists(docx_src):
        shutil.copy2(docx_src, f'{d}/论文手稿.docx')
        log.append(('D_论文成果/论文手稿.docx',
                    f'{d}/论文手稿.docx'))
    else:
        missing.append('论文手稿.docx')

    # ---- 根文档（必须有）----
    for fn in ['README.md', 'ENVIRONMENT.txt', 'LICENSE_NOTE.txt']:
        sp = os.path.join(ROOT_DOCS, fn)
        if not os.path.exists(sp):
            missing.append('root:' + fn)
            continue
        shutil.copy2(sp, f'{PKG}/{fn}')
        log.append((fn, f'{PKG}/{fn}'))

    print(f'已归档 {len(log)} 个文件')
    if missing:
        print('缺失（清单中但源文件不存在）:', missing)

    # ---- MANIFEST：扫描包内全部文件（排除自身）----
    rows = []
    for root, _, files in os.walk(PKG):
        for f in files:
            if f == 'MANIFEST.txt':
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, PKG).replace(os.sep, '/')
            rows.append((rel, p))
    rows.sort()
    lines = [f'{sha256(p)}  {os.path.getsize(p):>9d}  {rel}' for rel, p in rows]
    open(f'{PKG}/MANIFEST.txt', 'w', encoding='utf-8').write(
        '# SHA256                                                             BYTES  PATH\n'
        + '\n'.join(lines) + '\n')
    print(f'MANIFEST.txt 已写，{len(lines)} 条')

    total = sum(os.path.getsize(p) for _, p in rows)
    print(f'包内文件总数: {len(rows)}')
    print(f'当前大小: {total/1024/1024:.2f} MB')


if __name__ == '__main__':
    main()
