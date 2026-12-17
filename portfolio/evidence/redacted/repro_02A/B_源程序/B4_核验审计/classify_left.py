# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把未进包的脚本按功能分类，并自动提取首行 docstring 作为描述基础。"""
import ast
import re
from pathlib import Path

SB = Path('[WORKSPACE]/sandbox')

# 人工判定功能归属
B3 = ['apply_v2_numbers.py', 'apply_v3_text.py', 'apply_v3_text2.py',
      'reconcile_numbers.py', 'gen_replace_list.py', 'locate_changes.py',
      'gen_app_tables.py', 'fix_a5_block.py', 'fix_math_width.py',
      'fix_table_width.py']
B4 = ['audit_current_state.py', 'audit_data_update.py', 'audit_diff_detail.py',
      'audit_impact.py', 'audit_mechanism.py', 'audit_semantics.py',
      'audit_stale_numbers.py', 'audit_v3_full.py', 'check_overflow_precise.py',
      'cmp_cols.py', 'decide_threshold.py', 'decide_threshold2.py',
      'decisive.py', 'diag_v3.py', 'diag_v3c.py', 'final_sem.py',
      'inspect_v3.py', 'inspect_v3b.py', 'pin_sem.py', 'sem2.py',
      'semantics_enum.py', 'sync_check.py', 'true_semantics.py', 'truth.py',
      'v3_final.py', 'v3_fix2.py', 'v3_gate.py', 'v3_sem.py', 'verdict.py']

assert len(set(B3 + B4)) == 39, len(set(B3 + B4))


def doc1(p):
    """取首行 docstring 的第一句。"""
    try:
        tree = ast.parse(p.read_text(encoding='utf-8'))
    except SyntaxError:
        return '(解析失败)'
    d = ast.get_docstring(tree) or ''
    d = d.strip().split('\n')[0].strip()
    d = re.sub(r'\s+', ' ', d)
    return d[:60]


for grp, lst in (('B3_文档构建', B3), ('B4_核验审计', B4)):
    print(f'===== {grp} =====')
    for n in lst:
        p = SB / n
        lines = len(p.read_text(encoding='utf-8').splitlines())
        print(f"    ('{n}', '{grp}', {lines:4d} 行 | {doc1(p)}")
