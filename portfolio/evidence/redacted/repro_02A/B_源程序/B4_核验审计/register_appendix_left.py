# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把新增 40 个脚本登记到 rebuild_appendix.py 的 FILES 清单（infull=False，正文附 B.3 列名）。"""
import ast
import re
from pathlib import Path

RA = Path('[WORKSPACE]/sandbox/rebuild_appendix.py')
s = RA.read_text(encoding='utf-8')

SB = Path('[WORKSPACE]/sandbox')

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
      'v3_final.py', 'v3_fix2.py', 'v3_gate.py', 'v3_sem.py', 'verdict.py',
      'classify_left.py', 'register_left.py']

# 人工定稿的功能描述（读代码后确认，非猜测）
DESC = {
    'apply_v2_numbers.py': ('数据更新应用', '按更正版数据批量更新正文数字（仅正文区，附录 C 源码不动）'),
    'apply_v3_text.py': ('数据更新应用', '按更正版数据与列语义裁决校正正文，每处替换断言命中 1 次，幂等'),
    'apply_v3_text2.py': ('数据更新应用', '第二批：按 q4.json 权威值校正表 8-2、8.2 论述、8.4 效益、8.5 建议、图注、摘要'),
    'reconcile_numbers.py': ('对账工具', '全稿数字对账：正文金额/百分比/系数 vs JSON 权威值，只读'),
    'gen_replace_list.py': ('对账工具', '生成 旧值→新值 替换清单并定位每处出现的行号与上下文'),
    'locate_changes.py': ('对账工具', '定位需按更正版更新的每一处数字，输出行号与上下文供人工核对'),
    'gen_app_tables.py': ('附录表生成', '从 q4.json 生成表 A-5、从实测列语义生成表 A-4，写回 data/*.md'),
    'fix_a5_block.py': ('附录表生成', '修 data/_a5_block.md：G 情景变化率取整修正、负号统一为 U+2212'),
    'fix_math_width.py': ('Word 版式修正', '超宽行间公式按文本长度分级缩小字号，使 16cm 版心内不溢出'),
    'fix_table_width.py': ('Word 版式修正', '修正表格版式：pandoc 默认 tblW=pct:5000 且各列等宽，改为按内容估算列宽'),
    'audit_current_state.py': ('口径核查', '只读核查当前 data 与论文分别属于哪套数据口径'),
    'audit_data_update.py': ('数据更新审计', '对比原版与更正版附件，判定变更性质（表头/列序 vs 数值）'),
    'audit_diff_detail.py': ('数据更新审计', '精确列出附件2 的 11 格差异，并判定新版列的真实语义'),
    'audit_impact.py': ('数据更新审计', '逐项比对更正版重算结果与定稿结果，量化 5 格精度门槛变更对四问的影响'),
    'audit_mechanism.py': ('机理核查', '核对 S008/S030 空集机理、应急救援 8→7 收缩原因、S034 换型'),
    'audit_semantics.py': ('列语义裁决', '判定更正版附件2 的真实列语义（按位置 vs 按表头），量化数值变更影响'),
    'audit_stale_numbers.py': ('旧值扫描', '只读列出正文区所有疑似旧值/新值的行号与上下文，并打印 JSON 权威值'),
    'audit_v3_full.py': ('全稿对账', 'V3 定稿全稿数字对账：正文每个关键数字 vs data/*.json 权威值'),
    'check_overflow_precise.py': ('版式核验', '用 pdfplumber 字符坐标精确检测 PDF 每页是否越出右边界（不用估算）'),
    'cmp_cols.py': ('列比对', '按位置逐列比对原版与更正版附件2 全部单元格'),
    'decide_threshold.py': ('口径裁决', '对每种"适配分阈值"读法，检验能否同时满足说明页四项事实且问题可解'),
    'decide_threshold2.py': ('口径裁决', '口径裁决 v2：适配 matrix.json 的 {pids, mat} 结构'),
    'decisive.py': ('口径裁决', '用正确映射重算可行域，与现行模型对比'),
    'diag_v3.py': ('诊断脚本', '更正版附件2 列位与量纲探查'),
    'diag_v3c.py': ('诊断脚本', '更正版站点表逐列值域打印'),
    'final_sem.py': ('列语义裁决', '最终语义判定：二选一，看哪个能产出符合说明页已知事实的结果'),
    'inspect_v3.py': ('诊断脚本', '更正版工作表结构初探'),
    'inspect_v3b.py': ('诊断脚本', '更正版产品库结构探查'),
    'pin_sem.py': ('列语义裁决', '用"可接受机型的最大能力"反推每个数值列的真实语义'),
    'sem2.py': ('列语义裁决', '按位置与按表头两种读法下的可行域对比'),
    'semantics_enum.py': ('列语义裁决', '穷举列语义假设，找唯一同时满足说明页 4 项事实 + 主办方 3 条说明 + 问题可解的读法'),
    'sync_check.py': ('一致性核验', '比对 sandbox 脚本与数据包内脚本，列出差异清单'),
    'true_semantics.py': ('列语义裁决', '按校正后的列语义重算可行域与空集站点'),
    'truth.py': ('列比对', '彻底比对 V1 与 V3 附件2 全部单元格（按位置），确定到底改了什么'),
    'v3_final.py': ('诊断脚本', '更正版站点表按候选语义试算'),
    'v3_fix2.py': ('诊断脚本', '更正版站点表修复性试算'),
    'v3_gate.py': ('诊断脚本', '更正版下性能门槛淘汰量统计'),
    'v3_sem.py': ('列语义裁决', '更正版列语义试算'),
    'verdict.py': ('列语义裁决', '综合判定列语义并输出结论'),
    'classify_left.py': ('归档辅助', '按功能分类未进包的脚本，并提取首行 docstring 作为描述基础'),
    'register_left.py': ('归档辅助', '把新增脚本登记到 package_build.py 的分类映射（幂等）'),
}

for n in B3 + B4:
    assert n in DESC, f'缺描述：{n}'

if 'apply_v3_text.py' in s:
    print('已登记，跳过')
    raise SystemExit(0)


def fmt(names, grp, tag_default):
    out = []
    for n in names:
        tag, desc = DESC[n]
        line = (f"    ('{n}',".ljust(30) + f" '{grp}', '{tag}', '{desc}', False),")
        out.append(line)
    return '\n'.join(out)


anchor = "]\n\n\ndef read_src(fn, cat):"
idx = s.index(anchor)

block = ("    # ---- B3 文档构建（更正版数据校正与版式修正，手工登记）----\n"
         + fmt(B3, 'B3_文档构建', '') + '\n'
         + "    # ---- B4 核验审计（更正版数据与列语义裁决，手工登记）----\n"
         + fmt(B4, 'B4_核验审计', '') + '\n')

s = s[:idx] + block + s[idx:]
RA.write_text(s, encoding='utf-8')
print(f'已登记 B3 {len(B3)} 个、B4 {len(B4)} 个')
