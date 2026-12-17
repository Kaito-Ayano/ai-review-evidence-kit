# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把 39 个未进包的脚本登记到 package_build.py 的 CLASS 映射（按功能分类）。"""
from pathlib import Path

PB = Path('[WORKSPACE]/sandbox/package_build.py')
s = PB.read_text(encoding='utf-8')

B3_ADD = ['apply_v2_numbers.py', 'apply_v3_text.py', 'apply_v3_text2.py',
          'reconcile_numbers.py', 'gen_replace_list.py', 'locate_changes.py',
          'gen_app_tables.py', 'fix_a5_block.py', 'fix_math_width.py',
          'fix_table_width.py']
B4_ADD = ['audit_current_state.py', 'audit_data_update.py', 'audit_diff_detail.py',
          'audit_impact.py', 'audit_mechanism.py', 'audit_semantics.py',
          'audit_stale_numbers.py', 'audit_v3_full.py', 'check_overflow_precise.py',
          'cmp_cols.py', 'decide_threshold.py', 'decide_threshold2.py',
          'decisive.py', 'diag_v3.py', 'diag_v3c.py', 'final_sem.py',
          'inspect_v3.py', 'inspect_v3b.py', 'pin_sem.py', 'sem2.py',
          'semantics_enum.py', 'sync_check.py', 'true_semantics.py', 'truth.py',
          'v3_final.py', 'v3_fix2.py', 'v3_gate.py', 'v3_sem.py', 'verdict.py',
          'classify_left.py']

assert 'classify_left.py' in B4_ADD

anchor_b5 = "    # ---- B5 过程诊断 ----"
idx = s.index(anchor_b5)

def fmt(names, grp):
    out = []
    for n in names:
        out.append(f"    '{n}':".ljust(26) + f"{grp},")
    return '\n'.join(out)

block = ("    # ---- B3 文档构建（更正版数据批量校正，手工登记）----\n"
         + fmt(B3_ADD, 'B3') + '\n'
         + "    # ---- B4 核验审计（更正版数据与列语义裁决，手工登记）----\n"
         + fmt(B4_ADD, 'B4') + '\n')

if 'apply_v3_text.py' in s:
    print('已登记，跳过')
else:
    s = s[:idx] + block + s[idx:]
    PB.write_text(s, encoding='utf-8')
    print(f'已登记 B3 {len(B3_ADD)} 个、B4 {len(B4_ADD)} 个')
