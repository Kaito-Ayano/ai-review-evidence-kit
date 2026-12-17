"""Figures for Problem 5: shelter plan and coverage trade-off."""
from __future__ import annotations

import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

ROOT = pathlib.Path(r"[PROJECT_ROOT]")
FIG = ROOT / "03_ProblemA_研究" / "figures"
MET = ROOT / "03_ProblemA_研究" / "metrics"
CACHE = ROOT / "03_ProblemA_研究" / "p4" / "cache"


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
    plan = np.load(CACHE / "p5_plan.npz", allow_pickle=True)
    S, xx, yy, dist, D, dem_xy = plan["S"], plan["xx"], plan["yy"], plan["dist"], plan["demand"], plan["dem_xy"]
    resj = json.load(open(MET / "p5_results.json", encoding="utf-8"))

    rgb = load_rgb()
    extent = [gx, gx + nx * res, gy - ny * res, gy]

    fig = plt.figure(figsize=(11.0, 5.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.55, 1.0], wspace=0.22)

    ax = fig.add_subplot(gs[0])
    ax.imshow(rgb, extent=extent, origin="upper", cmap="gray", vmin=0, vmax=1)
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
    opened = np.where(yy > 0)[0]
    for i in range(len(D)):
        j = int(xx[i].argmax())
        if xx[i, j] > 1e-6:
            ax.plot([dem_xy[i, 0], S[j, 0]], [dem_xy[i, 1], S[j, 1]], color="k", lw=0.3, alpha=0.35, zorder=2)
    sc = ax.scatter(dem_xy[:, 0], dem_xy[:, 1], s=np.sqrt(D) * 8, c="#d95f0e", alpha=0.75,
                    edgecolor="k", linewidth=0.3, zorder=3, label="evacuees (area ∝ √population)")
    ax.scatter(S[opened, 0], S[opened, 1], marker="^", s=70, c="#2c7fb8", edgecolor="k",
               linewidth=0.4, zorder=4, label=f"opened shelter (n={len(opened)})")
    ax.scatter(S[yy == 0, 0], S[yy == 0, 1], marker="^", s=45, facecolor="none", edgecolor="#2c7fb8",
               linewidth=0.4, zorder=4, label="candidate, not opened")
    ax.plot([gx + 3000, gx + 8000], [gy - ny * res + 2500] * 2, color="k", lw=2)
    ax.text(gx + 5500, gy - ny * res + 3300, "5 km", ha="center", fontsize=8)
    ax.set_xlim(gx, gx + nx * res)
    ax.set_ylim(gy - ny * res, gy)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(f"(a) Recommended plan: {len(opened)} shelters, {resj['coverage_pct']}% covered", fontsize=9)
    ax.legend(loc="lower right", fontsize=6, frameon=True, framealpha=0.85)

    ax2 = fig.add_subplot(gs[1])
    ks = [g["k"] for g in resj["grid"]]
    cov = [g["coverage_pct"] for g in resj["grid"]]
    ax2.plot(ks, cov, "o-", color="#2c7fb8", ms=5, lw=1.3)
    ax2.axhline(90, color="#b30000", ls="--", lw=0.8)
    ax2.axvline(resj["k_budget"], color="grey", ls=":", lw=0.8)
    for k, c in zip(ks, cov):
        ax2.annotate(f"{c:.1f}", (k, c), textcoords="offset points", xytext=(0, 5), fontsize=5.5, ha="center")
    ax2.set_xlabel("shelter budget K", fontsize=7)
    ax2.set_ylabel("population covered (%)", fontsize=7)
    ax2.set_ylim(55, 100)
    ax2.tick_params(labelsize=6.5)
    ax2.set_title("(b) Coverage against the shelter budget", fontsize=9)

    fig.savefig(FIG / "p5_plan.png", dpi=300, bbox_inches="tight")
    print("saved", FIG / "p5_plan.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
