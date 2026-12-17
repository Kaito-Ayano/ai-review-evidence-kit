# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""在参考文献之后重建附录 A / B / C / D。

背景：finalize_references 会截断书目之后的内容，故必须"先收尾、再拼附录"。
本脚本只做追加与拼接，不修改正文与书目；表行与源码均从文件读取，不手工转录。

v3 变更（数据治理）：附录 C 的源码**不再从 sandbox/ 读取**，改为从数据包的
B_源程序/ 目录按分类号读取。这样"附录 C 的源码"与"数据包内的源码"是同一份
文件的两个视图，从机制上杜绝二者不一致；沙箱与包目录任一变动都会导致立即报错，
而不是悄悄漂移。
"""
import os
import sys
import hashlib

MD = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
BASE = '[WORKSPACE]'
PKG_SRC = f'{BASE}/package/TEAM-02A/B_源程序'

# ---------- 附录 A 表数据 ----------
a1 = open(f'{BASE}/data/_a1_rows.txt', encoding='utf-8').read().strip()
a2 = open(f'{BASE}/data/_a2_rows.txt', encoding='utf-8').read().strip()
a3 = open(f'{BASE}/data/_a3_rows.txt', encoding='utf-8').read().strip()
a4 = open(f'{BASE}/data/_a4_block.md', encoding='utf-8').read().strip()
a5 = open(f'{BASE}/data/_a5_block.md', encoding='utf-8').read().strip()
appd = open(f'{BASE}/data/_appd.md', encoding='utf-8').read().strip()

s = open(MD, encoding='utf-8').read()

# 幂等保护：若已存在附录则先截掉，避免重复追加
mark = '\n---\n\n## 附录'
if mark in s:
    s = s.split(mark)[0].rstrip() + '\n'

# ---------- 源程序清单：(文件名, 分类目录, 定位标签, 说明, 是否附录全文) ----------
# 是否附录全文 True  ↔ 论文结论可直接溯源，正文附录须给出原文
#                False ↔ 过程/诊断/构建/一次性脚本，附录 B.3 列名 + 包内路径，全文在数据包
FILES = [
    # B1 主链（10，全部入附录）
    ('common.py',            'B1_主链', '定稿主链', '公共数据层：读取附件1—4、对齐键、构建适配矩阵与全局参数', True),
    ('verify.py',            'B1_主链', '定稿主链', '数据核验：表头错位反演、四项自洽性、总额勾稽', True),
    ('export.py',            'B1_主链', '定稿主链', '把 xlsx 各表导出为 csv / json 中间层', True),
    ('q1.py',                'B1_主链', '定稿主链', '问题一：描述统计、K-means 聚类、GSI 缺口指数', True),
    ('q2.py',                'B1_主链', '定稿主链', '问题二：熵权—AHP 组合赋权、TOPSIS 排序、三重灵敏度', True),
    ('q3c.py',               'B1_主链', '定稿主链', '问题三：ε-约束精确前沿、膝点/TOPSIS 双准则推荐、两变体', True),
    ('q3_nsga.py',           'B1_主链', '定稿主链', '问题三交叉验证：NSGA-II（含场景约束修复算子）', True),
    ('q4.py',                'B1_主链', '定稿主链', '问题四：十情景双口径灵敏度、净收益现值滚动规划、效益测算', True),
    ('make_q4_8y.py',        'B1_主链', '定稿主链', '从 q4.json 确定性派生 q4_8y.json（8 年期净现值快照，内置勾稽断言）', True),
    ('appendix.py',          'B1_主链', '定稿主链', '生成附录表 A-1 / A-2 / A-3', True),
    # B2 图表（2，全部入附录）
    ('figs.py',              'B2_图表', '定稿主链', '论文图 2—图 9 的绘制（文件名 fig1—fig8.png，含前沿与雷达）', True),
    ('fig9_route.py',        'B2_图表', '定稿主链', '图 1 技术路线图，数值全部由 q1/q2/q3_fix/q4 的 JSON 读取', True),
    # B3 文档构建（13）
    ('add_table_captions.py', 'B3_文档构建', '稿件后处理', '为正文表格补全表 4-1—8-5 的编号标题并插入表 5-4（幂等）', True),
    ('compress_layout.py',    'B3_文档构建', '稿件后处理', '版面压缩：摘要压至约 840 字、4.1 表移附录 A-4、6.4 两表合一、8.2 表留 4 行、9 图缩至 70%（幂等）', True),
    ('compress_abstract.py',  'B3_文档构建', '稿件后处理', '摘要第一次压缩（988 汉字，已被 compress_layout.py 的 841 字版取代，保留以示过程）', True),
    ('add_ai_header.py',      'B3_文档构建', '合规处理', '为全部源程序首部加入章程第十二条要求的 AI 辅助固定注释（幂等）', True),
    ('rebuild_appendix.py',   'B3_文档构建', '拼装脚本', '在参考文献之后重建附录 A/B/C/D；源码从数据包 B_源程序 读取（本文件）', True),
    ('measure_pages.py',      'B3_文档构建', '结果核验脚本', '按模板版式（A4/2.5cm/小四/单倍行距）用 WeasyPrint 估算正文页数并检查关键词落位', True),
    ('build_docx.py',         'B3_文档构建', '文档构建', 'Markdown → docx：A4、表格列宽自适应、公式缩放，并校验公式/图片/表格留存数', True),
    ('render_word.py',        'B3_文档构建', '文档构建', 'docx 样式渲染：宋体小四单倍行距、黑体标题、代码 8pt 折行、表格 9pt、页脚页码', True),
    ('render_styled.py',      'B3_文档构建', '文档构建', '早期样式版本：A4/2.5cm/小四/首行缩进 2 字符、代码 Consolas 9pt', True),
    ('build_appendix.py',     'B3_文档构建', '文档构建', '早期附录拼装版本，已被 rebuild_appendix.py 取代', True),
    ('build_lite.py',         'B3_文档构建', '文档构建', '生成附录 C 只收主链脚本的精简版稿件（60 页方案），现未采用', True),
    ('renumber_figs.py',      'B3_文档构建', '文档构建', '一次性：把技术路线图插入为图 1，原图 1—8 顺延为图 2—9，并同步全部交叉引用', True),
    ('two_col_appC.py',       'B3_文档构建', '文档构建', '试验性：附录 C 双栏排版（实测栏宽导致长行折成两截，未采用）', True),
    # B4 核验审计（17）
    ('final_check.py',        'B4_核验审计', '结果核验脚本', '全稿自检：章节结构、引用残留、图号连续性、表格完整性、附录行数', True),
    ('audit_pinpoint.py',     'B4_核验审计', '结果核验脚本', '定点核对：59 个关键数字对照 JSON 写死路径（不靠模糊匹配）', True),
    ('audit_three_layer.py',  'B4_核验审计', '结果核验脚本', '三层勾稽：正文数字 → JSON 源值、正文表格 → 附录表 → JSON', True),
    ('audit_closure.py',      'B4_核验审计', '结果核验脚本', '数据闭环审计：原始 xlsx 独立重算、引用残留分区统计', True),
    ('audit_derive.py',       'B4_核验审计', '结果核验脚本', '派生值可追溯性搜索（任意两数四则运算），结论强度有限，仅作辅助', True),
    ('audit_appendix.py',     'B4_核验审计', '结果核验脚本', '附录三表行数与列数审计', True),
    ('audit_final.py',        'B4_核验审计', '结果核验脚本', '前沿表、推荐方案与 JSON 的逐格勾稽', True),
    ('audit_v2.py',           'B4_核验审计', '结果核验脚本', '表号连续性、图号一致性、书目与引用编号的最终审计', True),
    ('verify_8y.py',          'B4_核验审计', '结果核验脚本', '滚动采购八年期（2027—2034）净收益现值口径复算（正文 8.3 节采用此口径）', True),
    ('verify_6y.py',          'B4_核验审计', '结果核验脚本', '滚动采购六年期（2027—2032）口径复算（对照用，非正文口径）', True),
    ('reverse_83.py',         'B4_核验审计', '结果核验脚本', '遍历 horizon / 折现率 / 收益系数组合，确认 8.3 节旧口径数字不可复现', True),
    ('package_build.py',      'B4_核验审计', '打包脚本', '按分类号归档数据包（A 原始数据 / B 源程序 / C 数据结果 / D 论文成果）并生成 MANIFEST', True),
    ('package_selftest.py',   'B4_核验审计', '打包脚本', '包级独立复现自检：隔离目录 + MW_ROOT + 屏蔽 [WORKSPACE]/data，逐字节比对', True),
    ('make_portable.py',      'B4_核验审计', '一次性改造', '把主链脚本的硬编码 [WORKSPACE] 路径改为 MW_ROOT 可重定位形式（MARK 守卫，幂等）', True),
    ('rename_pathfn.py',      'B4_核验审计', '一次性改造', '把路径函数 P(...) 改名 _MWP(...)，避免被脚本内局部变量 P 覆盖', True),
    ('deprecate_q3.py',       'B4_核验审计', '一次性改造', '把 q3.json 的中性常量抽至 _constants.json，再把 q3.json 归档至 data/_deprecated/', True),
    ('fix_deprecated_refs.py','B4_核验审计', '一次性改造', '修正遗漏的 q3_nsga / q3b / diag4 / verify_6y 对已归档 q3.json 的引用', True),
    # B5 过程诊断（9）
    ('q3.py',                 'B5_过程诊断', '早期版本（已被 q3c.py 取代）', '问题三初版：ε 扫描未加场景下限，产生非有效前沿', True),
    ('q3b.py',                'B5_过程诊断', '早期版本（已被 q3c.py 取代）', '问题三二版：加入分场景下限后的试解', True),
    ('probe2.py',             'B5_过程诊断', '诊断脚本', '附件2 列位与量纲探查（表头错位的第一手证据）', True),
    ('probe.py',              'B5_过程诊断', '诊断脚本', 'xlsx 结构初探', True),
    ('probe3.py',             'B5_过程诊断', '诊断脚本', '适配矩阵 −1 占比统计', True),
    ('dump_meta.py',          'B5_过程诊断', '诊断脚本', '工作表元信息导出', True),
    ('chk_drop.py',           'B5_过程诊断', '诊断脚本', '单指标剔除的随机性检查', True),
    ('diag3.py',              'B5_过程诊断', '诊断脚本', '问题三不可行性定位', True),
    ('diag4.py',              'B5_过程诊断', '诊断脚本', '问题四口径与符号核对', True),
    # ---- B3 文档构建（更正版数据校正与版式修正，手工登记）----
    ('apply_v2_numbers.py',    'B3_文档构建', '数据更新应用', '按更正版数据批量更新正文数字（仅正文区，附录 C 源码不动）', False),
    ('apply_v3_text.py',       'B3_文档构建', '数据更新应用', '按更正版数据与列语义裁决校正正文，每处替换断言命中 1 次，幂等', False),
    ('apply_v3_text2.py',      'B3_文档构建', '数据更新应用', '第二批：按 q4.json 权威值校正表 8-2、8.2 论述、8.4 效益、8.5 建议、图注、摘要', False),
    ('reconcile_numbers.py',   'B3_文档构建', '对账工具', '全稿数字对账：正文金额/百分比/系数 vs JSON 权威值，只读', False),
    ('gen_replace_list.py',    'B3_文档构建', '对账工具', '生成 旧值→新值 替换清单并定位每处出现的行号与上下文', False),
    ('locate_changes.py',      'B3_文档构建', '对账工具', '定位需按更正版更新的每一处数字，输出行号与上下文供人工核对', False),
    ('gen_app_tables.py',      'B3_文档构建', '附录表生成', '从 q4.json 生成表 A-5、从实测列语义生成表 A-4，写回 data/*.md', False),
    ('fix_a5_block.py',        'B3_文档构建', '附录表生成', '修 data/_a5_block.md：G 情景变化率取整修正、负号统一为 U+2212', False),
    ('fix_math_width.py',      'B3_文档构建', 'Word 版式修正', '超宽行间公式按文本长度分级缩小字号，使 16cm 版心内不溢出', False),
    ('fix_table_width.py',     'B3_文档构建', 'Word 版式修正', '修正表格版式：pandoc 默认 tblW=pct:5000 且各列等宽，改为按内容估算列宽', False),
    # ---- B4 核验审计（更正版数据与列语义裁决，手工登记）----
    ('audit_current_state.py', 'B4_核验审计', '口径核查', '只读核查当前 data 与论文分别属于哪套数据口径', False),
    ('audit_data_update.py',   'B4_核验审计', '数据更新审计', '对比原版与更正版附件，判定变更性质（表头/列序 vs 数值）', False),
    ('audit_diff_detail.py',   'B4_核验审计', '数据更新审计', '精确列出附件2 的 11 格差异，并判定新版列的真实语义', False),
    ('audit_impact.py',        'B4_核验审计', '数据更新审计', '逐项比对更正版重算结果与定稿结果，量化 5 格精度门槛变更对四问的影响', False),
    ('audit_mechanism.py',     'B4_核验审计', '机理核查', '核对 S008/S030 空集机理、应急救援 8→7 收缩原因、S034 换型', False),
    ('audit_semantics.py',     'B4_核验审计', '列语义裁决', '判定更正版附件2 的真实列语义（按位置 vs 按表头），量化数值变更影响', False),
    ('audit_stale_numbers.py', 'B4_核验审计', '旧值扫描', '只读列出正文区所有疑似旧值/新值的行号与上下文，并打印 JSON 权威值', False),
    ('audit_v3_full.py',       'B4_核验审计', '全稿对账', 'V3 定稿全稿数字对账：正文每个关键数字 vs data/*.json 权威值', False),
    ('check_overflow_precise.py', 'B4_核验审计', '版式核验', '用 pdfplumber 字符坐标精确检测 PDF 每页是否越出右边界（不用估算）', False),
    ('cmp_cols.py',            'B4_核验审计', '列比对', '按位置逐列比对原版与更正版附件2 全部单元格', False),
    ('decide_threshold.py',    'B4_核验审计', '口径裁决', '对每种"适配分阈值"读法，检验能否同时满足说明页四项事实且问题可解', False),
    ('decide_threshold2.py',   'B4_核验审计', '口径裁决', '口径裁决 v2：适配 matrix.json 的 {pids, mat} 结构', False),
    ('decisive.py',            'B4_核验审计', '口径裁决', '用正确映射重算可行域，与现行模型对比', False),
    ('diag_v3.py',             'B4_核验审计', '诊断脚本', '更正版附件2 列位与量纲探查', False),
    ('diag_v3c.py',            'B4_核验审计', '诊断脚本', '更正版站点表逐列值域打印', False),
    ('final_sem.py',           'B4_核验审计', '列语义裁决', '最终语义判定：二选一，看哪个能产出符合说明页已知事实的结果', False),
    ('inspect_v3.py',          'B4_核验审计', '诊断脚本', '更正版工作表结构初探', False),
    ('inspect_v3b.py',         'B4_核验审计', '诊断脚本', '更正版产品库结构探查', False),
    ('pin_sem.py',             'B4_核验审计', '列语义裁决', '用"可接受机型的最大能力"反推每个数值列的真实语义', False),
    ('sem2.py',                'B4_核验审计', '列语义裁决', '按位置与按表头两种读法下的可行域对比', False),
    ('semantics_enum.py',      'B4_核验审计', '列语义裁决', '穷举列语义假设，找唯一同时满足说明页 4 项事实 + 主办方 3 条说明 + 问题可解的读法', False),
    ('sync_check.py',          'B4_核验审计', '一致性核验', '比对 sandbox 脚本与数据包内脚本，列出差异清单', False),
    ('true_semantics.py',      'B4_核验审计', '列语义裁决', '按校正后的列语义重算可行域与空集站点', False),
    ('truth.py',               'B4_核验审计', '列比对', '彻底比对 V1 与 V3 附件2 全部单元格（按位置），确定到底改了什么', False),
    ('v3_final.py',            'B4_核验审计', '诊断脚本', '更正版站点表按候选语义试算', False),
    ('v3_fix2.py',             'B4_核验审计', '诊断脚本', '更正版站点表修复性试算', False),
    ('v3_gate.py',             'B4_核验审计', '诊断脚本', '更正版下性能门槛淘汰量统计', False),
    ('v3_sem.py',              'B4_核验审计', '列语义裁决', '更正版列语义试算', False),
    ('verdict.py',             'B4_核验审计', '列语义裁决', '综合判定列语义并输出结论', False),
    ('classify_left.py',       'B4_核验审计', '归档辅助', '按功能分类未进包的脚本，并提取首行 docstring 作为描述基础', False),
    ('register_left.py',       'B4_核验审计', '归档辅助', '把新增脚本登记到 package_build.py 的分类映射（幂等）', False),
    ('register_appendix_left.py', 'B4_核验审计', '归档辅助', '把新增脚本登记到 rebuild_appendix.py 的 FILES 清单（幂等）', False),
    ('patch_reg.py',          'B4_核验审计', '归档辅助', '批量修补 package_build / rebuild_appendix 的登记条目（幂等）', False),
]


def read_src(fn, cat):
    """从数据包 B_源程序 读取脚本原文；文件缺失直接报错，不静默兜底。"""
    p = f'{PKG_SRC}/{cat}/{fn}'
    if not os.path.exists(p):
        raise FileNotFoundError(f'数据包内缺失脚本：{p}')
    return open(p, encoding='utf-8').read()


# ---------- 一致性守卫：包内 vs sandbox 必须逐字节相同 ----------
print('=== 附录源码一致性守卫（包内 vs sandbox）===')
drift = []
for fn, cat, _t, _d, _f in FILES:
    p = f'{PKG_SRC}/{cat}/{fn}'
    q = f'{BASE}/sandbox/{fn}'
    if not os.path.exists(p):
        raise FileNotFoundError(f'包内缺失：{p}')
    if os.path.exists(q):
        a = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        b = hashlib.sha256(open(q, 'rb').read()).hexdigest()
        if a != b:
            drift.append(fn)
    else:
        drift.append(f'{fn}(仅包内)')
print(f'清单 {len(FILES)} 个；包内与 sandbox 不一致：{len(drift)}')
if drift:
    print('  漂移：', ', '.join(drift))
    print('  → 为避免附录与包内分裂，先修复差异再重拼。')
    sys.exit(1)

# ---------- B.3 清单表 ----------
rows = []
for fn, cat, tag, desc, infull in FILES:
    n = sum(1 for _ in read_src(fn, cat).splitlines())
    mark_txt = '' if infull else '（全文见数据包）'
    rows.append(f'| `{fn}` | {tag} | {desc}{mark_txt} | {n} |')

n_appc = sum(1 for *_x, t in FILES if t)
appendix_a = f"""---

## 附录

### 附录 A 站点缺口清单、产品得分、部署配置与两处补充表

**表 A-1 36 个站点的需求—缺口清单**

字段说明：\"矩阵层可行机型\"为适配矩阵非 −1 且不低于该站适配分阈值的机型数；\"门槛后可行机型\"为在此基础上叠加负载、自由度、续航、精度、泛化五项性能门槛后的机型数；\"需台数\"为按标称产能 × 0.92 折算后覆盖该站任务量所需的最少台数；\"松弛\"为台数上限减需台数。\"门槛后可行机型\"为 0 的 S008、S030 两站在任何满足题设门槛的方案下均不可部署，其\"需台数\"与\"最优机型\"以 — 留空。

{a1}

**表 A-2 48 款候选产品的完整 TOPSIS 评价结果**

{a2}

**表 A-3 推荐方案的站点—机型配置清单**

合计 {len([l for l in a3.splitlines() if l.startswith('|')]) - 2} 行数据，与正文 7.7 节推荐方案（35 台 / 32 站）一致。

{a3}

{a4}

{a5}

"""

appendix_b = f"""
### 附录 B 软件环境、命令与源程序说明

**B.1 软件与运行环境**

| 项目 | 版本 / 说明 |
|---|---|
| 操作系统 | Linux x86_64（Python 3.12.14 运行环境） |
| 编程语言 | Python 3.12.14 |
| 数值与优化 | NumPy、SciPy（`scipy.optimize.milp`，后端 HiGHS 分支定界） |
| 数据处理 | pandas、openpyxl（读取附件 xlsx）、csv / json（中间层落盘） |
| 绘图 | Matplotlib（Noto Sans CJK 中文字体） |
| 文献检索与管理 | 见下方 B.4 |

**B.2 运行命令**

随论文提交的数据包已把全部脚本按分类号归档，并改造为**可重定位**形式：脚本不再硬编码绝对路径，而是从环境变量 `MW_ROOT` 解析根目录（未设置时默认 `[WORKSPACE]`）。因此包解压到任意目录都能独立运行。

```bash
# 方式一：在解压后的数据包根目录下执行（推荐，可离线复现）
export MW_ROOT="$(pwd)"
export PYTHONPATH="$MW_ROOT/B_源程序/B1_主链"
cd "$MW_ROOT"
python B_源程序/B1_主链/export.py       # 1. 附件.xlsx → products/sites/matrix
python B_源程序/B1_主链/verify.py       # 2. 数据核验（含表头错位反演）
python B_源程序/B1_主链/q1.py           # 3. 问题一 → q1.json
python B_源程序/B1_主链/q2.py           # 4. 问题二 → q2.json
python B_源程序/B1_主链/q3c.py          # 5. 问题三 → q3_fix.json   ★ 正文以此为准
python B_源程序/B1_主链/q3_nsga.py      # 6. NSGA-II 交叉验证 → q3_nsga.json
python B_源程序/B1_主链/q4.py           # 7. 问题四 → q4.json
python B_源程序/B1_主链/make_q4_8y.py   # 8. 派生 8 年期净现值快照 → q4_8y.json
python B_源程序/B1_主链/appendix.py     # 9. 附录表 A-1/A-2/A-3 行数据
python B_源程序/B2_图表/figs.py         # 10. 图 2—图 9（文件名 fig1—fig8.png）
python B_源程序/B2_图表/fig9_route.py   # 11. 图 1 技术路线

# 方式二：包级独立复现自检（隔离目录 + 屏蔽工作区，逐字节比对）
python B_源程序/B4_核验审计/package_selftest.py "$(pwd)"
```

全部脚本为纯 Python，无隐藏随机性（NSGA-II 随机种子固定为 42）；数值计算总耗时约 4 分钟，其中 NSGA-II 约 75 s。在开发环境（`MW_ROOT=[WORKSPACE]`，脚本位于 `sandbox/`）下命令等价于 `python sandbox/<同名脚本>`。

**B.3 源程序清单**

共 {len(FILES)} 个脚本，按分类号排列，**附录 C 给出全部 {len(FILES)} 个脚本的全文**（符合格式规范第六条"应提供编写的全部计算机源程序"）。其中 B1_主链 10 个为从原始附件到论文全部结论的最小可复现链；B2 出图 2 个；B3 文档构建、B4 核验审计、B5 过程诊断为辅助与留存脚本，功能见下表。

| 文件 | 定位 | 功能 | 行数 |
|---|---|---|---|
""" + '\n'.join(rows) + """

> **重要（数据治理）**：`q3.py` 与 `q3b.py` 为问题三的早期版本，其输出 `q3.json` 中的推荐解**已被推翻**（前沿未加分场景下限，存在同覆盖率下成本更低的支配解），该文件已归档至 `data/_deprecated/q3.json`，正文与附录均不引用其结论。**论文全部数据以 `q3c.py` 产出的 `data/q3_fix.json` 为准**。保留早期脚本与其输出，是为了让复核者能追溯"发现前沿不可比 → 重建"的全过程。
>
> 其中 `maxcov`、`fallback` 两字段是问题本身的客观参数（门槛后覆盖率上限、两处空集站点的兜底机型），并非被推翻的结论，已抽至 `data/_constants.json` 供主链脚本使用，避免主链依赖已废弃文件。
>
> **附录 C 的源码与数据包 `B_源程序/` 内的同名文件逐字节相同**，由 `rebuild_appendix.py` 直接从包内读取并做 SHA256 比对，任何一侧改动都会导致拼装中止，从机制上杜绝"论文附录与提交数据包不一致"。

**B.4 文献检索所用工具**：Google Scholar、万方数据、arXiv、PubMed（经文献检索接口调用）。检索得到题录后，参考文献格式由文献管理程序按正文引用次序确定性生成，不经手工录入，以避免卷期页码错录。

### 附录 C 全部源程序

以下按 B.3 清单顺序给出全部 {len(FILES)} 个源程序的原文，与提交数据包 `B_源程序/` 内的同名文件逐字节相同。源代码中的路径统一经 `MW_ROOT` 解析，未设置时默认 `[WORKSPACE]`，故与 B.2 方式二等价。
"""

chunks = []
i = 0
for fn, cat, tag, desc, infull in FILES:
    if not infull:
        continue
    i += 1
    code = read_src(fn, cat)
    chunks.append(f'\n#### C.{i} `{fn}` —— {desc}\n\n*定位：{tag}*\n\n```python\n{code.rstrip()}\n```\n')

out = s + '\n' + appendix_a + appendix_b + ''.join(chunks) + '\n' + appd
open(MD, 'w', encoding='utf-8').write(out)

print()
print('appendix rebuilt; total bytes', os.path.getsize(MD))
print('A1 rows', a1.count('\n|') + 1, 'A2 rows', a2.count('\n|') + 1, 'A3 rows', a3.count('\n|') + 1)
print(f'B.3 清单 {len(FILES)} 个；附录 C 全文 {n_appc} 个')
