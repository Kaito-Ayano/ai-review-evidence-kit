# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""论文图 2—图 9 的重绘脚本（2026-11-27 排版版）。

与旧版相比：
  1. 统一采用五色卡“翠染科研图”配色（见 fig_theme.py），不再使用红/蓝/紫默认色；
  2. 修正旧图文字与数字：图 5(a) “12 项”改“13 项”、图 3 图例“过性能门槛”改“通过性能门槛”、
     图 7 雷达图例“6 年全覆盖方案”改“兜底补齐方案”、图 8 补画机型—台数构成 (b) 面板并修正
     未覆盖站点标注、图 9 年度额度单位补“元”；
  3. 图 6 增加“5000 次权重扰动 ρ 区间”子图，图 7 增加“边际成本”子图，使图注所述内容与画面一致；
  4. 每个图同时导出 PNG（300 dpi）与 PDF（矢量），文件名 fig02—fig09，与正文图号一一对应。

运行：设置 MW_ROOT 指向含 data/ 与 figures/ 的运行目录，然后
      python B_源程序/B2_图表/figs.py
"""
import json
import os
import sys
from collections import Counter

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
for _sib in ("B1_主链", os.path.join("..", "B1_主链")):
    _p = os.path.abspath(os.path.join(_HERE, _sib))
    if os.path.exists(os.path.join(_p, "common.py")):
        sys.path.insert(0, _p)
        break

import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from fig_theme import (JADE, LIGHT, MINT, LAV, SAND, INK, JADE_D, LAV_D, SAND_D, GREY,
                       CLUSTER, SCENE, LABEL, apply_theme, style_axes, save, panel_title)
from common import (PIDS, PIDX, PRICE, CAP, SCENES, SIDS, LON, LAT, SCENE as SITE_SCENE,
                    TASK, EFF_CAP)

ROOT = os.environ.get("MW_ROOT", ".")
DATA = os.path.join(ROOT, "data")
FIGDIR = os.environ.get("FIG_DIR", os.path.join(ROOT, "figures"))

Q1 = json.load(open(os.path.join(DATA, "q1.json"), encoding="utf-8"))
Q2 = json.load(open(os.path.join(DATA, "q2.json"), encoding="utf-8"))
Q3F = json.load(open(os.path.join(DATA, "q3_fix.json"), encoding="utf-8"))
Q3N = json.load(open(os.path.join(DATA, "q3_nsga.json"), encoding="utf-8"))
Q4 = json.load(open(os.path.join(DATA, "q4.json"), encoding="utf-8"))

apply_theme()


# =====================================================================
# 图 2 价格—性能分层散点
# =====================================================================
def fig02():
    fig, ax = plt.subplots(figsize=(6.9, 4.4))
    perf = Q1["perf_idx"]
    labels = Q1["labels"]
    order = ["特种专用", "旗舰型", "性价比主力", "经济机动型"]
    n_map = {c["name"]: c["n"] for c in Q1["clusters"]}
    for name in order:
        ids = [p for p in PIDS if labels[p] == name]
        xs = [PRICE[PIDX[p]] for p in ids]
        ys = [perf[p] for p in ids]
        ss = [max(18, CAP[PIDX[p]] * 1.1) for p in ids]
        edge = "#88AC9D" if name == "经济机动型" else "white"
        ax.scatter(xs, ys, s=ss, c=CLUSTER[name], alpha=1.0, edgecolors=edge,
                   linewidths=0.7 if name == "经济机动型" else 0.75,
                   label=f"{name}（n={n_map[name]}）", zorder=3)
    # OLS 趋势线（图注所称“价格—性能回归趋势”）
    xa = np.array([PRICE[PIDX[p]] for p in PIDS])
    ya = np.array([perf[p] for p in PIDS])
    k, b = np.polyfit(xa, ya, 1)
    xx = np.linspace(xa.min() * 0.97, xa.max() * 1.02, 50)
    ax.plot(xx, k * xx + b, ls="--", lw=1.0, c=SAND_D, alpha=0.95,
            label="价格—性能 OLS 趋势", zorder=2)
    r = Q1["corr"]
    ax.text(0.03, 0.97,
            f"Spearman ρ = {r['spearman']:.3f}\nPearson r = {r['pearson']:.3f}",
            transform=ax.transAxes, va="top", fontsize=8.2, color=INK,
            bbox=dict(boxstyle="round,pad=0.32", fc=SAND, ec=SAND_D, lw=0.6, alpha=0.9))
    ax.set_xlabel("单价（万元/台）")
    ax.set_ylabel("性能综合指数")
    ax.set_xlim(12, 165)
    ax.legend(loc="lower right", fontsize=7.6, handletextpad=0.5)
    style_axes(ax, "both")
    save(fig, "fig02_price_perf", FIGDIR)


# =====================================================================
# 图 3 场景需求结构与两阶段供给收缩
# =====================================================================
def fig03():
    dm = {d["场景"]: d for d in Q1["demand"]}
    order = sorted(SCENES, key=lambda s: -dm[s]["任务量"])
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.8), gridspec_kw=dict(width_ratios=[1.1, 1]))
    ax = axes[0]
    task = [dm[s]["任务量"] for s in order]
    ramp = [JADE_D, JADE, JADE, LIGHT, LIGHT, MINT, MINT]
    ax.barh(range(len(order)), task, color=ramp, alpha=0.92, height=0.62)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("日均任务量（单/日）")
    for i, s in enumerate(order):
        ax.text(task[i] + 20, i, f"{task[i]:.0f}（{dm[s]['任务占比']:.2f}%）",
                va="center", fontsize=7.4, color=INK)
    ax.set_xlim(0, max(task) * 1.26)
    panel_title(ax, "（a）七类场景日均任务量")
    style_axes(ax, "x")

    ax = axes[1]
    x = np.arange(len(order))
    w = 0.36
    m1 = [dm[s]["可行机型_矩阵"] for s in order]
    m2 = [dm[s]["可行机型_门槛"] for s in order]
    ax.bar(x - w / 2, m1, w, label="矩阵层可行机型", color=MINT, edgecolor="white", zorder=2)
    ax.bar(x + w / 2, m2, w, label="通过性能门槛后可行", color=JADE, edgecolor="white", zorder=3)
    for i in range(len(order)):
        ax.text(x[i] + w / 2, m2[i] + 0.9, f"{m2[i]}", ha="center", fontsize=7.2, color=JADE_D)
    ax.set_xticks(x)
    ax.set_xticklabels(order, rotation=36, ha="right", fontsize=7.2)
    ax.set_ylabel("可行机型数（款）")
    ax.set_ylim(0, max(m1) * 1.18)
    ax.legend(fontsize=7.4, loc="upper right", handlelength=1.2)
    panel_title(ax, "（b）两阶段过滤后的可行机型数")
    style_axes(ax, "y")
    fig.tight_layout(w_pad=1.6)
    save(fig, "fig03_demand_supply", FIGDIR)


# =====================================================================
# 图 4 七类场景 GSI
# =====================================================================
def fig04():
    fig, ax = plt.subplots(figsize=(6.9, 3.7))
    rg = Q1["rank_gsi"]
    dm = {d["场景"]: d for d in Q1["demand"]}
    gsi = [dm[s]["GSI"] for s in rg]
    cols = [LAV if g >= 0.6 else JADE if g >= 0.35 else MINT for g in gsi]
    bars = ax.bar(range(len(rg)), gsi, color=cols, width=0.6, edgecolor="white", zorder=3)
    ax.set_xticks(range(len(rg)))
    ax.set_xticklabels(rg, rotation=22, ha="right", fontsize=8)
    ax.set_ylabel("缺口强度指数 GSI")
    mean = float(np.mean(gsi))
    ax.axhline(mean, ls="--", lw=0.9, c=GREY, zorder=2)
    ax.text(len(rg) - 0.35, mean + 0.012, f"均值 {mean:.3f}", ha="right", fontsize=7.4, color=GREY)
    for i, b in enumerate(bars):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.022, f"{b.get_height():.3f}",
                ha="center", va="bottom", fontsize=7.4, color=INK)
    ax.annotate("任务占比 43.2%\n供给收缩 80.6%", xy=(0, gsi[0]),
                xytext=(1.15, gsi[0] + 0.075), fontsize=7.3, color=LAV_D,
                arrowprops=dict(arrowstyle="->", lw=0.7, color=LAV_D),
                bbox=dict(boxstyle="round,pad=0.25", fc=SAND, ec="none", alpha=0.85))
    ax.set_ylim(0, max(gsi) * 1.26)
    style_axes(ax, "y")
    save(fig, "fig04_gsi", FIGDIR)


# =====================================================================
# 图 5 组合权重 + TOPSIS 前 15 名
# =====================================================================
def fig05():
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 4.3), gridspec_kw=dict(width_ratios=[1, 1.25]))
    ax = axes[0]
    wc = Q2["w_comb"]
    ks = list(wc.keys())
    vs = [wc[k] for k in ks]
    o = np.argsort(vs)
    colors = []
    for r, i in enumerate(o):
        colors.append(JADE if r >= len(o) - 3 else LIGHT if r >= len(o) - 8 else MINT)
    ax.barh(range(len(ks)), [vs[i] for i in o], color=colors, alpha=0.92, height=0.62)
    ax.set_yticks(range(len(ks)))
    ax.set_yticklabels([LABEL[ks[i]] for i in o], fontsize=7.4)
    ax.set_xlabel("组合权重")
    for k, i in enumerate(o):
        ax.text(vs[i] + 0.004, k, f"{vs[i]:.3f}", va="center", fontsize=7, color=INK)
    ax.set_xlim(0, max(vs) * 1.22)
    panel_title(ax, f"（a）{len(ks)} 项二级指标组合权重")
    style_axes(ax, "x")

    ax = axes[1]
    top = Q2["topsis"][:15]
    ax.barh(range(len(top)), [t["得分"] for t in top],
            color=[CLUSTER[t["分层"]] for t in top], alpha=0.9, height=0.62,
            edgecolor="white", linewidth=0.5)
    ax.set_yticks(range(len(top)))
    ax.set_yticklabels([f"{t['排名']}. {t['产品']} {t['类别']}" for t in top], fontsize=7.1)
    ax.invert_yaxis()
    ax.set_xlabel("TOPSIS 贴近度")
    for i, t in enumerate(top):
        ax.text(t["得分"] + 0.008, i, f"{t['得分']:.3f}", va="center", fontsize=6.7, color=INK)
    gapv = top[5]["得分"] - top[6]["得分"]
    ax.plot([0, top[5]["得分"] + 0.004], [5.5, 5.5], ls="--", lw=0.8, c=SAND_D, zorder=1)
    ax.text(top[5]["得分"] + 0.012, 5.5, f"前 6 名断层 {gapv:.3f}", ha="left", va="center",
            fontsize=6.6, color=SAND_D, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9))
    ax.set_xlim(0, max(t["得分"] for t in top) * 1.15)
    panel_title(ax, "（b）综合评价前 15 名")
    style_axes(ax, "x")
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig05_topsis", FIGDIR)


# =====================================================================
# 图 6 灵敏度：剔除稳定性 + 权重扰动 + 十情景成本
# =====================================================================
def fig06():
    fig = plt.figure(figsize=(8.2, 5.4))
    gs = GridSpec(2, 2, width_ratios=[1, 1.12], height_ratios=[1.42, 0.62],
                  wspace=0.30, hspace=0.62)
    # (a) 单指标剔除：ρ 条 + 重合数标注
    ax = fig.add_subplot(gs[0, 0])
    dr = Q2["drop"]
    names = list(dr.keys())
    rho = [dr[k]["rho"] for k in names]
    ov = [dr[k]["overlap"] for k in names]
    o = np.argsort(rho)
    ax.barh(range(len(names)), [rho[i] for i in o], color=JADE, alpha=0.9, height=0.6)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([LABEL[names[i]] for i in o], fontsize=6.6)
    ax.set_xlabel("Spearman ρ", fontsize=7.2, labelpad=2)
    ax.set_xlim(0.974, 1.004)
    for k, i in enumerate(o):
        ax.text(rho[i] + 0.0008, k, f"{round(ov[i] * 15)}/15", va="center", fontsize=6.2, color=INK)
    ax.axvline(np.mean(rho), ls=":", lw=0.8, c=SAND_D)
    panel_title(ax, "（a）13 项指标逐一剔除的排序稳定性")
    style_axes(ax, "x")

    # (a2) 5000 次一级权重扰动 ρ 的区间（只用摘要统计量，不虚构分布）
    ax2 = fig.add_subplot(gs[1, 0])
    s = Q2["sens"]
    ax2.hlines(0, s["rho_min"], 1.0, color=MINT, lw=7, alpha=0.9)
    ax2.plot([s["rho_p5"], s["rho_p5"]], [-0.22, 0.22], color=LAV_D, lw=1.1)
    ax2.plot([s["rho_mean"], s["rho_mean"]], [-0.28, 0.28], color=JADE_D, lw=1.4)
    ax2.scatter([s["rho_min"]], [0], s=22, color=JADE, zorder=4, edgecolors="white")
    ax2.scatter([1.0], [0], s=16, color=JADE, zorder=4, edgecolors="white")
    ax2.text(s["rho_min"], 0.34, f"最小 {s['rho_min']:.4f}", fontsize=6.4, color=INK, ha="left")
    ax2.text(s["rho_p5"], -0.40, f"5% 分位 {s['rho_p5']:.4f}", fontsize=6.4, color=LAV_D, ha="center")
    ax2.text(s["rho_mean"], 0.34, f"均值 {s['rho_mean']:.4f}", fontsize=6.4, color=JADE_D, ha="center")
    ax2.text(1.0, 0.34, "1.000", fontsize=6.2, color=INK, ha="right")
    ax2.set_xlim(0.958, 1.008)
    ax2.set_ylim(-0.55, 0.55)
    ax2.set_yticks([])
    ax2.set_xlabel("5000 次一级权重扰动下的 ρ", fontsize=7.0, labelpad=2)
    ax2.set_title("（a2）权重蒙特卡洛扰动区间", fontsize=8.6, color=INK, pad=6, loc="left")
    style_axes(ax2, "x")

    # (b) 十情景成本扰动
    ax = fig.add_subplot(gs[:, 1])
    sens = Q4["sens"]
    labels = [s["情景"].replace("&", "\n&").replace("(", "\n(") for s in sens]
    d_fix = [100 * (s["冻结成本"] / sens[0]["冻结成本"] - 1) for s in sens]
    d_opt = [100 * (s["优化成本"] / sens[0]["优化成本"] - 1) if s["优化成本"] else np.nan for s in sens]
    y = np.arange(len(labels))
    h = 0.36
    ax.barh(y + h / 2, d_fix, h, label="方案冻结", color=MINT, edgecolor="white")
    ax.barh(y - h / 2, d_opt, h, label="重新优化", color=JADE, edgecolor="white")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=7.0)
    ax.invert_yaxis()
    ax.axvline(0, lw=0.9, c=INK)
    ax.set_xlim(-12, 34)
    ax.set_xlabel("经济成本相对基准变动（%）")
    ax.text(0.7, 0, "0.00%", va="center", fontsize=6.2, color=GREY)
    ax.legend(fontsize=7.2, loc="lower right", bbox_to_anchor=(1.0, 0.02))
    g_idx = next(i for i, s in enumerate(sens) if s["情景"].startswith("G"))
    ax.annotate(f"+{d_fix[g_idx]:.2f}%", xy=(d_fix[g_idx], g_idx + h / 2),
                xytext=(d_fix[g_idx] + 1.0, g_idx), fontsize=7.0, color=SAND_D, va="center")
    panel_title(ax, "（b）十情景成本扰动：冻结 vs 重优化")
    style_axes(ax, "x")
    save(fig, "fig06_sensitivity", FIGDIR)


# =====================================================================
# 图 7 Pareto 前沿 + 分场景雷达 + 边际成本
# =====================================================================
def fig07():
    fig = plt.figure(figsize=(7.9, 6.1))
    gs = GridSpec(2, 2, height_ratios=[1.35, 0.68], width_ratios=[1.15, 1],
                  wspace=0.32, hspace=0.52)
    ax = fig.add_subplot(gs[0, 0])
    eff = Q3F["front"]
    par = Q3N["pareto"]
    ax.scatter([100 * p["覆盖率"] for p in par], [p["成本"] for p in par], s=17, c=SAND,
               edgecolors=SAND_D, linewidths=0.5, alpha=0.95,
               label=f"NSGA-II 前沿（{len(par)} 个解）", zorder=2)
    ax.plot([100 * e["覆盖率"] for e in eff], [e["经济成本"] for e in eff], "-o", ms=4.8, lw=1.6,
            color=JADE_D, label="MILP ε-约束有效前沿", zorder=3)
    rec = Q3F["recommend"]
    ax.scatter([100 * rec["覆盖率"]], [rec["经济成本"]], marker="*", s=210, c=LAV,
               edgecolors=LAV_D, linewidths=1.0, zorder=5, label="推荐方案（膝点 / TOPSIS）")
    ax.annotate(f"{rec['经济成本']:.2f} 万元\n覆盖率 {100 * rec['覆盖率']:.2f}%",
                xy=(100 * rec["覆盖率"], rec["经济成本"]), xytext=(90.8, 3425),
                fontsize=7.1, color=LAV_D, ha="left", va="center",
                arrowprops=dict(arrowstyle="->", lw=0.7, color=LAV_D))
    ax.set_xlabel("任务覆盖率（%）")
    ax.set_ylabel("全周期经济成本（万元）")
    ax.legend(fontsize=6.9, loc="upper left")
    panel_title(ax, "（a）成本—覆盖 Pareto 前沿")
    style_axes(ax, "both")

    ax = fig.add_subplot(gs[0, 1], projection="polar")
    ang = np.linspace(0, 2 * np.pi, len(SCENES), endpoint=False).tolist()
    ang += ang[:1]
    lbl = ["工业巡检", "酒店商超", "养老陪护", "医疗辅助", "政务接待", "应急救援", "科普教育"]
    series = [("推荐方案（32 站）", rec["场景覆盖率"], JADE, "-", True),
              ("兜底补齐（36 站）", Q3F["recommend_relaxed"]["场景覆盖率"], LAV_D, "--", False)]
    for nm, sc, col, ls, fill in series:
        vals = [sc[s] for s in SCENES]
        vals += vals[:1]
        ax.plot(ang, vals, ls, lw=1.5, color=col, label=nm, zorder=3)
        if fill:
            ax.fill(ang, vals, color=col, alpha=0.16, zorder=2)
    ax.set_xticks(ang[:-1])
    ax.set_xticklabels(lbl, fontsize=6.8)
    ax.set_ylim(0.60, 1.03)
    ax.set_yticks([0.7, 0.8, 0.9, 1.0])
    ax.set_yticklabels(["70%", "80%", "90%", "100%"], fontsize=6.4)
    ax.set_rlabel_position(180)
    ax.tick_params(axis="y", pad=0.6)
    ax.legend(fontsize=6.5, loc="lower center", bbox_to_anchor=(0.5, -0.27), ncol=2,
              columnspacing=0.9, handlelength=1.2)
    ax.set_title("（b）分场景覆盖率", fontsize=9.5, color=INK, pad=7)

    ax = fig.add_subplot(gs[1, :])
    cov = [100 * e["覆盖率"] for e in eff]
    cost = [e["经济成本"] for e in eff]
    mc = [(cost[i + 1] - cost[i]) / (cov[i + 1] - cov[i]) for i in range(len(cov) - 1)]
    xs = np.arange(len(mc))
    bars = ax.bar(xs, mc, width=0.5, color=[JADE, LIGHT, SAND, MINT], edgecolor="white", zorder=3)
    for i, b in enumerate(bars):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.4, f"{mc[i]:.2f}",
                ha="center", fontsize=7.2, color=INK)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{cov[i]:.2f}%→{cov[i + 1]:.2f}%" for i in range(len(mc))], fontsize=7.0)
    ax.set_ylabel("万元 / 百分点")
    ax.set_ylim(0, max(mc) * 1.18)
    panel_title(ax, "（c）前沿相邻点的边际成本")
    style_axes(ax, "y")
    save(fig, "fig07_pareto", FIGDIR)


# =====================================================================
# 图 8 部署地图 + 机型—台数构成
# =====================================================================
def fig08():
    fig = plt.figure(figsize=(8.1, 5.1))
    gs = GridSpec(1, 2, width_ratios=[1.32, 1], wspace=0.26)
    ax = fig.add_subplot(gs[0, 0])
    rec = Q3F["recommend"]["方案"]
    for s in SCENES:
        idx = [i for i in range(len(SIDS)) if SITE_SCENE[i] == s]
        dep = [i for i in idx if SIDS[i] in rec]
        und = [i for i in idx if SIDS[i] not in rec]
        if dep:
            ax.scatter([LON[i] for i in dep], [LAT[i] for i in dep], s=58, c=SCENE[s],
                       alpha=0.92, edgecolors="white", linewidths=0.7, zorder=4, label=s)
        if und:
            ax.scatter([LON[i] for i in und], [LAT[i] for i in und], s=62, facecolors="none",
                       edgecolors=GREY, linewidths=1.2, marker="s", zorder=5)
    offsets = {"S008": (-6, -20), "S018": (8, 6), "S026": (-40, -14), "S030": (8, -14)}
    for i, sid in enumerate(SIDS):
        if sid not in rec:
            off = offsets.get(sid, (6, 6))
            ax.annotate(sid, (LON[i], LAT[i]), xytext=off, textcoords="offset points",
                        fontsize=6.6, color=GREY, arrowprops=dict(arrowstyle="-", lw=0.55, color=GREY),
                        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.85))
    ax.scatter([114.3055], [30.5934], marker="P", s=95, c=INK, zorder=6, label="市中心")
    ax.scatter([], [], marker="s", facecolors="none", edgecolors=GREY, s=62, label="未覆盖站点")
    ax.set_xlabel("经度（°E）")
    ax.set_ylabel("纬度（°N）")
    ax.set_aspect("equal", adjustable="datalim")
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.015),
               ncol=5, fontsize=6.2, handletextpad=0.4, columnspacing=1.0,
               labelspacing=0.5, frameon=False)
    fig.subplots_adjust(bottom=0.17, top=0.90)
    panel_title(ax, "（a）推荐方案站点部署（32 站 / 35 台）")
    style_axes(ax, "both")

    ax = fig.add_subplot(gs[0, 1])
    cnt = Counter()
    for sid, pid in rec.items():
        i = SIDS.index(sid)
        j = PIDX[pid]
        cnt[pid] += int(np.ceil(TASK[i] / EFF_CAP[j]))
    assert sum(cnt.values()) == Q3F["recommend"]["台数"], (sum(cnt.values()), Q3F["recommend"]["台数"])
    items = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))
    names = [k for k, _ in items]
    vals = [v for _, v in items]
    cols = [JADE if n == "R014" else LAV_D if n == "R046" else LIGHT if n == "R033" else MINT for n in names]
    ax.barh(range(len(names)), vals, color=cols, height=0.62, edgecolor="white", alpha=0.95)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, fontsize=7.4)
    ax.invert_yaxis()
    ax.set_xlabel("部署台数（台）")
    for i, v in enumerate(vals):
        ax.text(v + 0.4, i, str(v), va="center", fontsize=7.2, color=INK)
    ax.set_xlim(0, max(vals) * 1.16)
    panel_title(ax, f"（b）机型—台数构成（{sum(vals)} 台）")
    style_axes(ax, "x")
    save(fig, "fig08_deploy_map", FIGDIR)


# =====================================================================
# 图 9 滚动采购与延期损失
# =====================================================================
def fig09():
    fig, axes = plt.subplots(1, 2, figsize=(7.9, 4.3), gridspec_kw=dict(width_ratios=[1.05, 1]))
    ax = axes[0]
    pl = Q4["plans"]
    names = list(pl.keys())
    cash = {y: [pl[n]["采购现金"][str(y)] for n in names] for y in ("2027", "2028", "2029")}
    x = np.arange(len(names))
    bottom = np.zeros(len(names))
    for y, col in zip(("2027", "2028", "2029"), (JADE, LIGHT, SAND)):
        ax.bar(x, cash[y], 0.56, bottom=bottom, label=f"{y} 年", color=col, edgecolor="white")
        bottom += np.array(cash[y])
    for i, n in enumerate(names):
        ax.text(i, bottom[i] + 45, f"{pl[n]['净现值']:,.0f}", ha="center", fontsize=7.2, color=INK)
    cap = Q4["r1_cash"]["cap"]
    ax.axhline(cap, ls="--", lw=1.0, c=LAV_D)
    ax.text(-0.35, cap + 40, f"年度采购额度上限 {cap:,.0f} 万元", ha="left", va="bottom",
            fontsize=6.9, color=LAV_D,
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9))
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace(" ", "\n", 1) for n in names], fontsize=7.4)
    ax.set_ylabel("采购与配套现金（万元）")
    ax.legend(fontsize=7.0, loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=3,
              handlelength=1.2, columnspacing=1.4)
    ax.set_ylim(0, 3720)
    panel_title(ax, "（a）分年采购现金（柱顶为全周期净现值）")
    style_axes(ax, "y")

    ax = axes[1]
    dl = Q4["delay"]["rows"]
    ax.hist([d["延期损失"] for d in dl], bins=12, color=MINT, alpha=0.95, edgecolor="white", zorder=3)
    mean = Q4["delay"]["mean"]
    ax.axvline(mean, ls="--", lw=1.1, c=JADE_D, zorder=4)
    ax.text(mean - 2, ax.get_ylim()[1] * 0.88, f"均值 {mean:.2f} 万元/站",
            ha="right", fontsize=7.1, color=JADE_D)
    ax.set_xlabel("提前一年部署多得的净收益（万元/站）")
    ax.set_ylabel("站点数")
    panel_title(ax, "（b）延期一年的机会成本分布")
    style_axes(ax, "y")
    fig.subplots_adjust(bottom=0.22, wspace=0.26)
    save(fig, "fig09_rolling", FIGDIR)


if __name__ == "__main__":
    print("MW_ROOT =", os.path.abspath(ROOT))
    print("FIG_DIR =", os.path.abspath(FIGDIR))
    for fn in (fig02, fig03, fig04, fig05, fig06, fig07, fig08, fig09):
        print("drawing", fn.__name__)
        fn()
    print("done: fig02—fig09 (PNG + PDF)")
