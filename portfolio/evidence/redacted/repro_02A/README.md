# 第五届"数学周报"全国大学生数学建模大赛 · 参赛成果数据包

**参赛编号**：TEAM-02A　　**组别**：研究生组（A 组）
**论文题目**：基于门槛收缩识别与组合赋权—多目标整数规划的具身智能机器人示范应用选型与部署优化

---

## 一、这个包是什么

本包收录论文全部**源程序、数据、图表与成果文件**，按分类号归档。**可在任意装有 Python 3.12 的机器、任意目录下**，只依赖赛题下发的 `A_原始数据/附件.xlsx`，完整重建论文中的所有数值、表格与图形。

包内不含任何需要保密的第三方数据。

### 关键设计：脚本可重定位

所有脚本统一通过环境变量 `MW_ROOT` 定位数据根目录，**不再硬编码 `[WORKSPACE]`**：

```python
_ROOT = os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts): return os.path.join(_ROOT, *parts)
```

- **不设 `MW_ROOT`**：行为等同原始开发环境（默认 `[WORKSPACE]`），便于与原稿逐字节比对；
- **设置 `MW_ROOT=<包解压目录>`**：脚本只读写该目录下的 `data/`、`figures/`，与开发环境完全隔离。

这是"独立可复现"能够被真实验证的前提（见 §3.5）。

---

## 二、目录结构与分类号

| 分类号 | 目录 | 内容 | 文件数 |
|---|---|---|---|
| **A** | `A_原始数据/` | 赛题下发的附件（只读，未做任何加工） | 1 |
| **B1** | `B_源程序/B1_主链/` | 从原始数据到论文全部结论的最小可复现链，**执行顺序见 §3.2** | 10 |
| **B2** | `B_源程序/B2_图表/` | 论文 9 张图的绘制脚本（五色卡主题 + 图 1 路线图） | 3 |
| **B3** | `B_源程序/B3_文档构建/` | 由 JSON 与源码生成附录表、Word 手稿的脚本 | 24 |
| **B4** | `B_源程序/B4_核验审计/` | 数值追溯、闭环审计、可移植化改造、一键自检 | 50 |
| **B5** | `B_源程序/B5_过程诊断/` | 数据初探、不可行性诊断、早期版本（**仅供追溯，不代表结论**） | 9 |
| **C1** | `C_数据结果/C1_中间结果/` | 主链输出的 JSON / CSV / npy | 11 |
| **C2** | `C_数据结果/C2_附录表源数据/` | 附录 A 各表的行数据与附录 D 素材 | 6 |
| **C3** | `C_数据结果/C3_图表产物/` | 论文图 1—图 9 的 PNG（300 dpi）与 PDF（矢量），各 9 份，另附 README | 19 |
| **C4** | `C_数据结果/C4_废弃归档/` | **已推翻的中间结果**，含说明为何废弃 | 3 |
| **C4** | `C_数据结果/C4_历史版本/` | 重绘前的旧图归档（9 张 PNG），仅作对照 | 9 |
| **D** | `D_论文成果/` | 论文 Markdown 定稿、排版稿、Word 手稿、PDF、排版记录 | 5 |

包根另有 `README.md`、`MANIFEST.txt`（SHA256 清单）、`ENVIRONMENT.txt`（实测版本号）、`LICENSE_NOTE.txt`、`SELFTEST_REPORT.txt`（包级独立复现报告）。

---

## 三、复现步骤

### 3.1 环境准备

```bash
python -m pip install numpy pandas scipy scikit-learn statsmodels matplotlib \
                        seaborn openpyxl pyyaml pypdf python-docx lxml pdfplumber
```

实测版本见 `ENVIRONMENT.txt`（Python 3.12.14 / numpy 2.5.3 / pandas 3.0.5 / scipy 1.18.1 / scikit-learn 1.9.1 / matplotlib 3.11.2 等）。本稿在 Windows 11 + PowerShell 7 下实跑；Linux/macOS 只需把下文 `export` 改为对应语法，脚本本身跨平台。

### 3.2 从原始数据重建全部结果（任意目录）

假设包已解压到 `/path/to/TEAM-02A_数据包`：

```bash
cd /path/to/TEAM-02A_数据包
export MW_ROOT="$PWD"

mkdir -p data figures
cp A_原始数据/附件.xlsx .                              # export.py 读它
cp C_数据结果/C1_中间结果/_constants.json data/        # 问题本身的客观参数（非结果）

# ---- 主链，顺序不可调换 ----
python B_源程序/B1_主链/export.py       # 附件.xlsx → products.csv / sites.csv / matrix.json
python B_源程序/B1_主链/verify.py       # 数据核验：表头错位反演、四项自洽、总额勾稽
python B_源程序/B1_主链/q1.py           # → q1.json      问题一：统计、聚类、GSI
python B_源程序/B1_主链/q2.py           # → q2.json      问题二：13 指标组合赋权 + TOPSIS
python B_源程序/B1_主链/q3c.py          # → q3_fix.json  问题三：ε-约束精确前沿 + 推荐方案
python B_源程序/B1_主链/q3_nsga.py      # → q3_nsga.json 问题三：NSGA-II 交叉验证（约 75 s）
python B_源程序/B1_主链/q4.py           # → q4.json      问题四：10 情景 + 净现值滚动
python B_源程序/B1_主链/make_q4_8y.py   # → q4_8y.json   从 q4.json 派生 8 年期快照
python B_源程序/B1_主链/appendix.py     # → _a1/_a2/_a3_rows.txt  附录 A 表行数据
```

`q4_8y.json` **完全由 `q4.json` 的 `plans` / `plan_delta` 派生**（脚本内建勾稽断言），不引入任何新数值。

### 3.3 出图

```bash
export MW_ROOT="$PWD"
python B_源程序/B2_图表/figs.py         # → figures/fig02—fig09（论文图 2—图 9，PNG+PDF）
python B_源程序/B2_图表/fig9_route.py   # → figures/fig01_route（论文图 1，技术路线，PNG+PDF）
```

Windows PowerShell：
```powershell
$env:MW_ROOT=(Get-Location).Path
python B_源程序/B2_图表/figs.py
python B_源程序/B2_图表/fig9_route.py
```

> **图号与文件名不同号**：技术路线图是论文**图 1**，文件名 `fig01_route`；`figs.py` 的 `fig02—fig09` 依次对应论文**图 2—图 9**。每图同时输出 `.png`（300 dpi）与 `.pdf`（矢量，字体嵌入）。

### 3.4 重新生成 Word 手稿与 PDF（可选）

```bash
python B_源程序/B3_文档构建/build_paper.py
```

该脚本从 `D_论文成果/论文定稿.md` 取主文与附录 A/B，按磁盘上 96 个脚本重建 B.3 清单与附录 C 全文，装配为 `论文排版稿.md`，再经 pandoc 转 `docx`、python-docx 套版（A4 / 2.5 cm 边距 / 宋体小四单倍行距 / 代码 Consolas 7.5 pt / 五色表头 / 页脚页码 / 无页眉）。

PDF 由本机 Word 16.0 的 `ExportAsFixedFormat` 导出（本稿未用 LibreOffice；若用 LibreOffice，须装 `libreoffice-math`，否则 OMML 公式空白）。实测结果：182 页、5.84 MB，正文 29 页（第 2—30 页），参考文献标题接第 30 页末、条目第 31 页起，附录第 32 页起（附录 151 页）。

### 3.5 验证独立复现（一键）

```bash
python B_源程序/B4_核验审计/package_selftest.py .
```

该脚本会：

1. 把整包**复制到系统临时目录**（`/tmp/iso_pkg_XXXX`），与开发环境物理隔离；
2. 设置 `MW_ROOT` 指向隔离目录，`PYTHONPATH` 只含包内 B1；
3. 运行期间把 `[WORKSPACE]/data` 改名屏蔽（Linux）；Windows 无该目录则跳过——脚本若偷读绝对路径仍会立即报错；
4. 逐条跑完 9 个主链脚本；
5. 把 13 个产物与包内 C1/C2 的期望值比对：**JSON 数值语义（1e-9）、TXT 换行归一、CSV/NPY 逐字节**；
6. 输出 `SELFTEST_REPORT.txt` 并给出通过/未通过结论。

**判定标准**：脚本链 9/9 成功 **且** 产物 13/13 一致。

> 本次实测（Windows 11 / Python 3.13.18 / 依赖按 ENVIRONMENT 对齐）：**9/9 脚本成功、13/13 产物一致**（6 个 JSON 数值一致、3 个 CSV/NPY 字节一致、3 个 TXT 换行归一后一致）。9 张图已重新导出，PNG/PDF 各 1 份并逐张目视核对；未再把图表纳入字节比对（不同平台字体栅格化会产生合法差异）。

### 3.6 其他核验脚本

B4 目录共 50 个审计脚本，其中 `package_selftest.py` 是一键入口（见 3.5）。`audit_pinpoint.py`、`audit_three_layer.py`、`final_check.py` 等为开发期逐项审计脚本，沿用开发目录约定：数值从 `C1_中间结果/` 读取，正文从 `MW_ROOT/papers/具身智能机器人示范应用产品的评价与优化.md` 读取。若要在本包内复跑，请先将 `D_论文成果/论文排版稿.md` 复制为 `papers/具身智能机器人示范应用产品的评价与优化.md`，并设 `MW_ROOT` 为包根；否则会因路径不符报错。

---

## 四、必须注意的三处数据陷阱

### 4.1 `C4_废弃归档/` 中的文件不代表论文结论

- **`q3.json`** 的推荐解（3547.12 万元 / 96.03%）**已被推翻**。原因是当时前沿未加入分场景覆盖率下限，存在同覆盖率下成本更低的支配解（3467.86 万元 / 96.03%）。
- **`q4_6y.json`** 是滚动采购的六年期口径，**无法从源数据稳定复现**，已废弃。

**论文全部数据以 `q3_fix.json`（问题三）与 `q4_8y.json`（问题四滚动）为准。** 详见 `C4_废弃归档/README.md`。

`q3.json` 中的 `maxcov`、`fallback` 两个字段是问题本身的客观参数，已抽取到 `C1_中间结果/_constants.json`，主链脚本从该文件读取，**不依赖废弃文件**。

### 4.2 附件 2 表头与数据列**错位**

附件 2 的表头声明与实际数据不一致，共 11 列错位。例如：声明"可接受机型"的 J 列实际是**危险等级 R1—R5**；声明"最低负载"的 K 列实际是**现有人工成本**（列和恰为 2498 万元）。

`export.py` 中的 `CORRECT` 列表是依据**数据自身三重证据**（−1 规则反演 1728 格零误差、总额勾稽、量纲）校正后的列名映射。**不要用原始表头直接建表。** 详见论文 §4.1 与附录表 A-4。

### 4.3 两处站点在性能门槛后成为空集

`S008`（污水厂巡检，R4）全部可行机型精度 1.13—1.77 mm，均劣于门槛 1.0 mm；`S030`（政务双语导览）适配分阈值 76，高于该站矩阵最高分 73。因此政务接待场景的覆盖率上限仅 **80.42%**，低于附件 4 规定的 85% 软约束——这是**客观不可达**，不是求解失败。论文 §4.4 与 §7.8 对此有专门讨论，并给出放宽门槛的兜底方案（3602.22 万元 / 96.64% / 36 站全覆盖）。

---

## 五、数据来源与合规说明

- 原始数据全部来自赛题下发附件，未做任何修改；`A_原始数据/附件.xlsx` 与源文件 SHA256 一致。
- 全部中间结果、图表、表格均可由包内脚本从该附件重算，**不依赖任何外部下载或手工填写的数值**。
- 源程序均按《人工智能工具使用章程》第十二条在文件头标注 AI 工具使用情况；使用详情见论文附录 D。
- 详细声明见 `LICENSE_NOTE.txt`。
