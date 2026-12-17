"""Figures for Problem 4: exposure map, indicator composition and flood-share relation."""
from __future__ import annotations

import csv
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch, Rectangle

ROOT = pathlib.Path(r"[PROJECT_ROOT]")
MET = ROOT / "03_ProblemA_研究" / "metrics"
FIG = ROOT / "03_ProblemA_研究" / "figures"


def load_rgb():
    d = np.load(ROOT / "03_ProblemA_研究" / "p3" / "cache" / "hengzhou_stack.npz", allow_pickle=True)
    g = d["sar8"].astype(np.float32)
    v = g[v_ok] if False else g[g > 0]
    lo, hi = np.percentile(v, [2, 98])
    g = np.clip((g - lo) / max(hi - lo, 1), 0, 1) ** 0.85
    f = 8
    h, w = g.shape
    g = g[:h // f * f, :w // f * f].reshape(h // f, f, w // f, f).mean((1, 3))
    return g


def main() -> int:
    ch = np.load(ROOT / "03_ProblemA_研究" / "p3" / "cache" / "sar_change.npz", allow_pickle=True)
    gx, gy, res = [float(v) for v in ch["grid"]]
    ny, nx = ch["new"].shape
    grid = np.load(ROOT / "03_ProblemA_研究" / "p4" / "cache" / "p4_grid.npz", allow_pickle=True)
    E, level, flood_share = grid["E"], grid["level"], grid["flood_share"]
    xs, ys = grid["xs"], grid["ys"]

    rows = list(csv.DictReader(open(MET / "p4_cells.csv", encoding="utf-8")))
    for r in rows:
        for k in ("flood_pct", "E", "pop", "pop_exp", "built_exp_m2", "road_near_km", "level"):
            r[k] = float(r[k])

    rgb = load_rgb()
    extent = [gx, gx + nx * res, gy - ny * res, gy]

    fig = plt.figure(figsize=(11.5, 4.4))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.25, 1.0, 1.0], wspace=0.28)

    ax = fig.add_subplot(gs[0])
    ax.imshow(rgb, extent=extent, origin="upper", cmap="gray", vmin=0, vmax=1)
    colors = ["#fff7bc", "#fec44f", "#d95f0e", "#7f0000"]
    alphas = [0.10, 0.35, 0.55, 0.75]
    for r in range(level.shape[0]):
        for c in range(level.shape[1]):
            lv = int(level[r, c])
            if lv == 0:
                continue
            ax.add_patch(Rectangle((xs[c], ys[r + 1]), xs[c + 1] - xs[c], ys[r] - ys[r + 1],
                                   facecolor=colors[lv - 1], alpha=alphas[lv - 1], edgecolor="none", zorder=2))
    m = ch["new"]
    lab, ncomp = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, ncomp + 1))
    keep = np.isin(lab, np.where(sizes >= 150)[0] + 1)
    m = keep
    f = 8
    hh, ww = m.shape[0] // f * f, m.shape[1] // f * f
    wat = m[:hh, :ww].reshape(hh // f, f, ww // f, f).mean((1, 3))
    rgba = np.zeros((*wat.shape, 4))
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = 0.0, 0.45, 0.75
    rgba[..., 3] = np.clip(wat * 6, 0, 1)
    ax.imshow(rgba, extent=extent, origin="upper")
    ax.plot([gx + 3000, gx + 8000], [gy - ny * res + 2500] * 2, color="k", lw=2)
    ax.text(gx + 5500, gy - ny * res + 3300, "5 km", ha="center", fontsize=8)
    ax.set_xlim(gx, gx + nx * res)
    ax.set_ylim(gy - ny * res, gy)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title("(a) Exposure classes on a 3 km grid", fontsize=9)
    ax.legend(handles=[Patch(color="#fff7bc", label="low"), Patch(color="#fec44f", label="moderate"),
                       Patch(color="#d95f0e", label="high"), Patch(color="#7f0000", label="very high"),
                       Patch(color="#00bcd4", label="new water")],
              loc="lower right", fontsize=6.5, frameon=True, framealpha=0.8)

    ax2 = fig.add_subplot(gs[1])
    colors = ["#fff7bc", "#fec44f", "#d95f0e", "#7f0000"]
    for lv in (1, 2, 3, 4):
        sub = [r for r in rows if int(r["level"]) == lv]
        ax2.scatter([r["flood_pct"] for r in sub], [r["E"] for r in sub], s=12,
                    c=colors[lv - 1], edgecolor="k", linewidth=0.2, label=f"level {lv}")
    top = max(rows, key=lambda r: r["E"])
    ax2.annotate(f"r{int(top['row'])}c{int(top['col'])}", (top["flood_pct"], top["E"]),
                 xytext=(8, -2), textcoords="offset points", fontsize=6.5,
                 arrowprops=dict(arrowstyle="-", lw=0.5))
    ax2.set_xlabel("new inundation share of cell (%)", fontsize=7)
    ax2.set_ylabel("composite exposure index", fontsize=7)
    ax2.tick_params(labelsize=6.5)
    ax2.legend(fontsize=6, frameon=False, loc="lower right")
    ax2.set_title("(b) Index against flood share", fontsize=9)

    ax3 = fig.add_subplot(gs[2])
    top10 = sorted(rows, key=lambda r: -r["E"])[:10]
    def p95(key):
        return max(np.percentile([r[key] for r in rows], 95), 1e-6)
    scale = [p95("pop_exp"), p95("built_exp_m2"), p95("road_near_km"), p95("flood_pct")]
    wts = [0.35, 0.25, 0.20, 0.20]
    comp = np.array([[r["pop_exp"] / scale[0], r["built_exp_m2"] / scale[1],
                      r["road_near_km"] / scale[2], r["flood_pct"] / scale[3]] for r in top10])
    comp = np.clip(comp, 0, 1) * np.array(wts)
    labels = [f"r{int(r['row'])}c{int(r['col'])}" for r in top10]
    bottom = np.zeros(len(top10))
    names = ["population", "built-up", "roads", "flood share"]
    cols = ["#4c72b0", "#dd8452", "#55a868", "#c44e52"]
    for i in range(4):
        ax3.bar(range(len(top10)), comp[:, i], bottom=bottom, color=cols[i], label=names[i],
                width=0.7)
        bottom += comp[:, i]
    ax3.set_xticks(range(len(top10)))
    ax3.set_xticklabels(labels, rotation=70, fontsize=6)
    ax3.set_ylabel("contribution to composite index", fontsize=7)
    ax3.set_ylim(0, 1.05)
    ax3.tick_params(labelsize=6.5)
    ax3.legend(fontsize=5.8, frameon=False, ncol=2)
    ax3.set_title("(c) Composition of the ten most exposed cells", fontsize=9)

    fig.savefig(FIG / "p4_exposure.png", dpi=300, bbox_inches="tight")
    print("saved", FIG / "p4_exposure.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
