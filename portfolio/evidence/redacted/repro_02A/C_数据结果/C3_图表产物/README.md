# C3_图表产物 —— 论文图 1—图 9 的 PNG / PDF

本目录每张图同时提供两种格式：

- `.png`：300 dpi，供 Word 预览与网页查看；
- `.pdf`：矢量，字体以 TrueType 子集嵌入（`pdf.fonttype=42`），供印刷与归档。

| 论文图号 | 文件主名 | 内容 | 对应正文 |
|---|---|---|---|
| 图 1 | `fig01_route` | 全文技术路线（数据层→核验层→四问→耦合层→结论层→验证层） | §1.1 |
| 图 2 | `fig02_price_perf` | 48 款产品价格—性能分层散点（K-means K=4） | §5.2 |
| 图 3 | `fig03_demand_supply` | 七类场景日均任务量与两阶段可行机型数 | §5.3 |
| 图 4 | `fig04_gsi` | 七类场景 GSI 缺口强度指数排序 | §5.4 |
| 图 5 | `fig05_topsis` | 13 项二级指标组合权重与 TOPSIS 前 15 名 | §6.3 |
| 图 6 | `fig06_sensitivity` | 逐一剔除 ρ、5000 次权重扰动区间、十情景冻结/重优化 | §6.4—6.6、§8.2 |
| 图 7 | `fig07_pareto` | MILP 精确前沿、分场景覆盖率雷达、边际成本柱 | §7.4 |
| 图 8 | `fig08_deploy_map` | 32 站部署地图与 35 台机型—台数构成 | §7.7 |
| 图 9 | `fig09_rolling` | 三种采购节奏分年现金与延期机会成本分布 | §8.3 |

## 复现

```bash
export MW_ROOT=/path/to/数据包        # Windows PowerShell: $env:MW_ROOT=(Get-Location).Path
python B_源程序/B2_图表/figs.py        # 图 2—图 9
python B_源程序/B2_图表/fig9_route.py  # 图 1
```

脚本只从 `data/*.json` 读取数值，不手写任何结果；配色、字体、网格与导出逻辑统一在
`B_源程序/B2_图表/fig_theme.py`。五色卡为“翠染科研图”：`#5DCE9C`、`#B2D990`、
`#B9DDCF`、`#D4C5F9`、`#EFD6A5`。

## 字体与校验

- 中文：SimHei；西文：Times New Roman；缺字体时按 Microsoft YaHei / Noto Sans SC 回退。
- 9 个 PDF 均为单页、可缩放矢量；已用 `pypdf` 检查页数与字体，未出现 Type3 位图化。
- 旧版 9 张 PNG 已移至 `C_数据结果/C4_历史版本/图表_v1/`，不得引用。
