# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把附录 A 三张表、附录 B 软件说明、附录 C 全部源程序拼装进论文 Markdown。
生成内容全部由程序读取真实文件得到，不手工转录。"""
import os, io

MD = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
BASE = '[WORKSPACE]'

a1 = open(f'{BASE}/data/_a1_rows.txt', encoding='utf-8').read().strip()
a2 = open(f'{BASE}/data/_a2_rows.txt', encoding='utf-8').read().strip()
a3 = open(f'{BASE}/data/_a3_rows.txt', encoding='utf-8').read().strip()

s = open(MD, encoding='utf-8').read()
s = s.replace('{{TABLE_A1}}', a1).replace('{{TABLE_A2}}', a2).replace('{{TABLE_A3}}', a3)

# ---------------- 附录 B / C ----------------
FILES = [
    ('common.py',      '定稿主链', '公共数据层：读取附件1—4、对齐键、构建适配矩阵与全局参数'),
    ('verify.py',      '定稿主链', '数据核验：表头错位反演、四项自洽性、总额勾稽'),
    ('export.py',      '定稿主链', '把 xlsx 各表导出为 csv / json 中间层'),
    ('q1.py',          '定稿主链', '问题一：描述统计、K-means 聚类、GSI 缺口指数'),
    ('q2.py',          '定稿主链', '问题二：熵权—AHP 组合赋权、TOPSIS 排序、三重灵敏度'),
    ('q3c.py',         '定稿主链', '问题三：ε-约束精确前沿、膝点/TOPSIS 双准则推荐、两变体'),
    ('q3_nsga.py',     '定稿主链', '问题三交叉验证：NSGA-II（含场景约束修复算子）'),
    ('q4.py',          '定稿主链', '问题四：十情景双口径灵敏度、净收益现值滚动规划、效益测算'),
    ('figs.py',        '定稿主链', '全部 9 张论文图表的绘制（图 1—图 9）'),
    ('appendix.py',    '定稿主链', '生成附录表 A-1 / A-2 / A-3'),
    ('q3.py',          '早期版本（已被 q3c.py 取代，保留以示修正过程）', '问题三初版：ε 扫描未加场景下限，产生非有效前沿'),
    ('q3b.py',         '早期版本（已被 q3c.py 取代）', '问题三二版：加入分场景下限后的试解'),
    ('probe.py',       '诊断脚本', 'xlsx 结构初探'),
    ('probe2.py',      '诊断脚本', '附件2 列位与量纲探查（表头错位的第一手证据）'),
    ('probe3.py',      '诊断脚本', '适配矩阵 −1 占比统计'),
    ('dump_meta.py',   '诊断脚本', '工作表元信息导出'),
    ('chk_drop.py',    '诊断脚本', '单指标剔除的随机性检查'),
    ('diag3.py',       '诊断脚本', '问题三不可行性定位'),
    ('diag4.py',       '诊断脚本', '问题四口径与符号核对'),
]

rows = []
for fn, tag, desc in FILES:
    p = f'{BASE}/sandbox/{fn}'
    n = sum(1 for _ in open(p, encoding='utf-8'))
    rows.append(f'| `{fn}` | {tag} | {desc} | {n} |')

appendix_b = """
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

**B.2 运行命令**（在项目根目录 `[WORKSPACE]` 下，按序执行即完整复现全部结果）

```bash
python sandbox/export.py       # 1. xlsx → csv/json 中间层
python sandbox/verify.py       # 2. 数据核验（含表头错位反演）
python sandbox/q1.py           # 3. 问题一 → data/q1.json
python sandbox/q2.py           # 4. 问题二 → data/q2.json
python sandbox/q3c.py          # 5. 问题三 → data/q3_fix.json   ★ 正文以此为准
python sandbox/q3_nsga.py      # 6. NSGA-II 交叉验证 → data/q3_nsga.json
python sandbox/q4.py           # 7. 问题四 → data/q4.json
python sandbox/figs.py         # 8. 生成 figures/fig1—fig9.png
python sandbox/appendix.py     # 9. 生成附录表 A-1/A-2/A-3
```

全部脚本为纯 Python，无隐藏随机性（NSGA-II 的随机种子固定为 42）；总运行时间约 4 分钟，其中 NSGA-II 约 75 s。

**B.3 源程序清单**

| 文件 | 定位 | 功能 | 行数 |
|---|---|---|---|
""" + '\n'.join(rows) + """

> 重要：`q3.py` 与 `q3b.py` 为问题三的早期版本，其 `data/q3.json` 中的推荐解**已被推翻**（前沿未加分场景下限，存在同覆盖率下成本更低的支配解）。正文全部数据以 `q3c.py` 产出的 `data/q3_fix.json` 为准。此处保留早期脚本与其输出，是为了让复核者能追溯"发现前沿不可比→重建"的全过程。

**B.4 文献检索所用工具**：Google Scholar、万方数据、arXiv、PubMed（经文献检索接口调用）。检索得到题录后，参考文献格式由文献管理程序按正文引用次序确定性生成，不经手工录入，以避免卷期页码错录。

### 附录 C 全部源程序

以下按 B.3 清单顺序列出全部源程序原文。
"""

# 附录 C 源码
chunks = ['\n']
for fn, tag, desc in FILES:
    p = f'{BASE}/sandbox/{fn}'
    code = open(p, encoding='utf-8').read()
    chunks.append(f'\n#### C.{FILES.index((fn, tag, desc))+1} `{fn}` —— {desc}\n\n*定位：{tag}*\n\n```python\n{code.rstrip()}\n```\n')

open(MD + '.appb.tmp', 'w', encoding='utf-8').write(appendix_b)
open(MD + '.appc.tmp', 'w', encoding='utf-8').write(''.join(chunks))
open(MD, 'w', encoding='utf-8').write(s)
print('tables inlined; appendix B bytes', os.path.getsize(MD + '.appb.tmp'), '| C bytes', os.path.getsize(MD + '.appc.tmp'))
print('placeholder left:', s.count('{{TABLE'))
