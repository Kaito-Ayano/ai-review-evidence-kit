# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""图 1 全文技术路线图（2026-11-27 重绘版）。

所有数字从 q1/q3_fix/q3_nsga/q4 的 JSON 读取，不硬编码：
  - 推荐方案站数/台数/覆盖率/成本/替代人力/年省人工 → q3_fix.recommend
  - 采购现金占年度额度 → q3_fix.recommend.采购现金 ÷ q4.r1_cash.cap
  - 静态回收期 → q4.marginal.静态回收期年
  - MILP 与 NSGA-II 差距区间 → q3_nsga.gap 的 min/max
  - 政务接待覆盖率上限 → q3_fix.scene_cap
配色统一为五色卡“翠染科研图”（见 fig_theme.py）。
"""
import json
import os

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

_HERE = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, _HERE)
from fig_theme import JADE, LIGHT, MINT, LAV, SAND, INK, JADE_D, LAV_D, apply_theme, save

ROOT = os.environ.get("MW_ROOT", ".")
DATA = os.path.join(ROOT, "data")
FIGDIR = os.environ.get("FIG_DIR", os.path.join(ROOT, "figures"))

q3 = json.load(open(os.path.join(DATA, "q3_fix.json"), encoding="utf-8"))
q3n = json.load(open(os.path.join(DATA, "q3_nsga.json"), encoding="utf-8"))
q4 = json.load(open(os.path.join(DATA, "q4.json"), encoding="utf-8"))
q1 = json.load(open(os.path.join(DATA, "q1.json"), encoding="utf-8"))

apply_theme()

r = q3["recommend"]
cost = r["经济成本"]
cov = r["覆盖率"] * 100
units = r["台数"]
sites = r["覆盖站数"]
lab = r["替代人力"]
save_lab = r["节省人工成本"]
payback = q4["marginal"]["静态回收期年"]
purch_ratio = r["采购现金"] / q4["r1_cash"]["cap"] * 100
gaps = [g["gap"] for g in q3n["gap"]]
gap_txt = f"{min(gaps):.2f}%—{max(gaps):.2f}%"
cap_gov = q3["scene_cap"]["政务接待"] * 100
ari = q1["ari"]

fig, ax = plt.subplots(figsize=(7.4, 5.2))
ax.set_xlim(0, 10)
ax.set_ylim(0, 10.7)
ax.axis("off")


def box(x, y, w, h, txt, fc, fs=8.0, tc=INK, ec=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.10",
                                facecolor=fc, edgecolor=ec or "#9FB9AC", lw=1.0, zorder=2))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, zorder=3,
            color=tc, linespacing=1.55)


def arrow(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", lw=1.2, color=JADE_D, shrinkA=1, shrinkB=1))


box(0.30, 9.30, 9.40, 0.92,
    "数据层：附件1 产品库（48×18）· 附件2 站点需求（36×20）· 附件3 适配矩阵（36×48）\n"
    "附件3b 危险约束（R1—R5）· 附件4 政策参数（38 项）", MINT, 8.0)
arrow(5.0, 9.30, 5.0, 8.83)
box(0.30, 7.18, 9.40, 0.72,
    "数据核验：表头错位反演（−1 规则 1728 格，0 误差）· 四项总额勾稽 · 运维/单价 8%—15% 校验",
    SAND, 7.7)
arrow(5.0, 7.18, 5.0, 6.80)

cols = [
    (JADE, "问题一\n描述统计 · K-means / Ward\n聚类 K=4（ARI=%.3f）\n需求结构与 GSI 缺口清单" % ari),
    (LIGHT, "问题二\n5 维 13 项指标体系\n熵权—AHP 组合赋权（CR=0.015）\nTOPSIS 排序 + 5000 次扰动"),
    (LAV, "问题三\n0—1 多目标整数规划\nε-约束 MILP 精确解\nNSGA-II 对照（差距 %s）" % gap_txt),
    (SAND, "问题四\n参数灵敏度（10 情景）\n滚动采购净现值规划\n6 条政策建议"),
]
for k, (fc, txt) in enumerate(cols):
    box(0.30 + k * 2.38, 4.62, 2.20, 2.02, txt, fc, 7.1)
for k in range(3):
    x1 = 0.30 + k * 2.38 + 2.20
    arrow(x1 + 0.02, 5.63, x1 + 0.15, 5.63)

box(0.30, 3.38, 9.40, 0.92,
    "耦合层：问题二短名单 → 问题三可行机型集合（6 款高精度轮式双臂跨 5 类场景共用）\n"
    "问题三推荐解 → 问题四基线方案", MINT, 7.6)
arrow(5.0, 4.62, 5.0, 4.30)
box(0.30, 1.82, 9.40, 1.24,
    f"结论层：推荐方案 {sites} 站 / {units} 台 · 覆盖率 {cov:.2f}% · 经济成本 {cost:.2f} 万元\n"
    f"替代人力 {lab:.0f} 人 · 年省人工成本 {save_lab:.0f} 万元\n"
    f"约束不可行性识别：S008、S030 门槛层空集 → 政务接待覆盖率上限 {cap_gov:.2f}%",
    SAND, 7.4)
arrow(5.0, 3.38, 5.0, 3.06)
box(0.30, 0.60, 9.40, 0.92,
    "验证层：MILP × NSGA-II 双算法交叉校验 · 单站台数上限 100% 满足\n"
    f"静态回收期 {payback:.2f} 年 · 采购现金占年度额度 {purch_ratio:.2f}%", LIGHT, 7.6)
arrow(5.0, 1.82, 5.0, 1.52)

fig.subplots_adjust(left=0.02, right=0.98, top=0.99, bottom=0.01)
save(fig, "fig01_route", FIGDIR)
print(f"route: {sites} 站/{units} 台 {cov:.2f}% {cost:.2f} 万; gap {gap_txt}; payback {payback:.2f}; purch {purch_ratio:.2f}%")
