"""Flood-inundation intensity grading (Problem 2, second half).

The four levels required by the problem statement -- general, relatively strong,
strong and extremely strong -- are defined on the proportion of a spatial unit
that is newly inundated, with the equivalent absolute area given for the unit
size used here. The module reports the confusion matrix between reference and
predicted grades, the effect of area error on the grade, and the uncertainty of
the grade obtained by Monte Carlo propagation of the tile-level area residuals.

British spelling in comments and output text.
"""
from __future__ import annotations

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

sys.path.insert(0, r"[PROJECT_ROOT]\03_ProblemA_研究\code")
import common  # noqa: E402

OUT_JSON = common.METRIC_DIR / "grading.json"
OUT_CSV = common.METRIC_DIR / "grading_units.csv"
OUT_FIG = common.FIGURE_DIR / "grading.png"

# Proportion thresholds of the unit area. 2 / 5 / 10 per cent correspond to
# 1.02 / 2.54 / 5.08 km2 for a nine-tile unit of 50.7 km2.
THRESHOLDS = [0.02, 0.05, 0.10]
LEVELS = ["general", "relatively strong", "strong", "extremely strong"]
SENSITIVITY = {
    "low": [0.015, 0.0375, 0.075],
    "primary": THRESHOLDS,
    "high": [0.025, 0.0625, 0.125],
}
N_UNITS = 28
N_MC = 2000
SEED = 2026


def classify(p: np.ndarray, thresholds: list[float]) -> np.ndarray:
    """Map a proportion to a 0-3 intensity class."""
    return np.digitize(p, thresholds)


def qwk(y_true: np.ndarray, y_pred: np.ndarray, k: int = 4) -> float:
    """Quadratic weighted kappa for ordinal grades."""
    conf = np.zeros((k, k), dtype=float)
    for t, p in zip(y_true, y_pred):
        conf[int(t), int(p)] += 1
    hist_t = conf.sum(axis=1)
    hist_p = conf.sum(axis=0)
    expected = np.outer(hist_t, hist_p) / conf.sum()
    w = (np.arange(k)[:, None] - np.arange(k)[None, :]) ** 2 / (k - 1) ** 2
    observed_disagree = (w * conf).sum()
    expected_disagree = (w * expected).sum()
    return 1.0 - observed_disagree / expected_disagree


def main() -> int:
    rng = np.random.default_rng(SEED)

    pred = pd.read_csv(common.PRED_DIR / "test_predictions.csv")
    pred = pred[pred["variant"] == "raw_clean"].copy()
    feat = pd.read_csv(common.ASSET_ROOT / "exploration" / "outputs" / "features_audit.csv")
    feat = feat[["id", "lon", "lat"]]
    tile = pred.merge(feat, on="id", how="left").dropna(subset=["lon", "lat"])

    tile["true_km2"] = tile["true_px"] * common.PIXEL_AREA_M2 / 1e6
    tile["pred_km2"] = tile["pred_px"] * common.PIXEL_AREA_M2 / 1e6
    tile["resid_px"] = tile["pred_px"] - tile["true_px"]

    resid_mean = float(tile["resid_px"].mean())
    resid_sd = float(tile["resid_px"].std(ddof=1))

    xy = tile[["lon", "lat"]].to_numpy(dtype=float)
    xy_scaled = (xy - xy.mean(axis=0)) / xy.std(axis=0)
    tile["unit"] = KMeans(n_clusters=N_UNITS, random_state=SEED, n_init=10).fit_predict(xy_scaled)

    rows = []
    unit_resid_means = []
    for uid, g in tile.groupby("unit"):
        unit_resid_means.append(float(g["resid_px"].mean()))
    # Between-unit heterogeneity of the residual: the dominant source of grade
    # uncertainty is the systematic bias of a unit, not the independent tile noise.
    bias_sd = float(np.std(unit_resid_means, ddof=1))

    for uid, g in tile.groupby("unit"):
        n = len(g)
        area = n * common.PATCH_AREA_KM2
        a_true = float(g["true_km2"].sum())
        a_pred = float(g["pred_km2"].sum())
        p_true = a_true / area
        p_pred = a_pred / area

        # Monte Carlo: a shared unit-level bias drawn from the between-unit
        # heterogeneity, plus independent tile-level noise.
        shared = rng.normal(resid_mean, bias_sd, size=(N_MC, 1))
        noise = rng.normal(0.0, resid_sd, size=(N_MC, n))
        a_sim = (g["pred_px"].to_numpy(dtype=float)[None, :] + shared + noise) * common.PIXEL_AREA_M2 / 1e6
        p_sim = a_sim.sum(axis=1) / area
        classes = classify(p_sim, THRESHOLDS)
        probs = [float((classes == k).mean()) for k in range(4)]

        rows.append(
            {
                "unit": int(uid),
                "n_tiles": n,
                "area_km2": round(area, 3),
                "lon": round(float(g["lon"].mean()), 5),
                "lat": round(float(g["lat"].mean()), 5),
                "true_km2": round(a_true, 3),
                "pred_km2": round(a_pred, 3),
                "p_true": round(p_true, 5),
                "p_pred": round(p_pred, 5),
                "grade_true": int(classify(np.array([p_true]), THRESHOLDS)[0]),
                "grade_pred": int(classify(np.array([p_pred]), THRESHOLDS)[0]),
                "p_grade_1": round(probs[1], 3),
                "p_grade_2": round(probs[2], 3),
                "p_grade_3": round(probs[3], 3),
                "p_modal": round(max(probs), 3),
                "p_ambiguous": round(1.0 - max(probs), 3),
            }
        )
    units = pd.DataFrame(rows).sort_values("unit").reset_index(drop=True)
    units.to_csv(OUT_CSV, index=False)

    y_true = units["grade_true"].to_numpy()
    y_pred = units["grade_pred"].to_numpy()
    conf = np.zeros((4, 4), dtype=int)
    for t, p in zip(y_true, y_pred):
        conf[int(t), int(p)] += 1
    accuracy = float(np.trace(conf) / conf.sum())
    kappa = float(qwk(y_true, y_pred))
    mean_shift = float(np.abs(y_true - y_pred).mean())

    # Tile-level grading, for comparison: aggregation is what makes grading stable.
    tile_area = common.PATCH_AREA_KM2
    t_true = classify((tile["true_px"] * common.PIXEL_AREA_M2 / 1e6 / tile_area).to_numpy(), THRESHOLDS)
    t_pred = classify((tile["pred_px"] * common.PIXEL_AREA_M2 / 1e6 / tile_area).to_numpy(), THRESHOLDS)
    tile_acc = float((t_true == t_pred).mean())
    tile_kappa = float(qwk(t_true, t_pred))

    # Threshold sensitivity.
    sens = {}
    for name, thr in SENSITIVITY.items():
        gt = classify(units["p_true"].to_numpy(), thr)
        gp = classify(units["p_pred"].to_numpy(), thr)
        sens[name] = {
            "thresholds": thr,
            "accuracy": round(float((gt == gp).mean()), 4),
            "qwk": round(float(qwk(gt, gp)), 4),
            "class_counts_true": [int((gt == k).sum()) for k in range(4)],
            "boundary_units": int(((units["p_true"] > min(thr) * 0.8) & (units["p_true"] < max(thr) * 1.2)).sum()),
        }

    result = {
        "n_tiles": int(len(tile)),
        "n_units": int(len(units)),
        "unit_area_km2": round(float(units["area_km2"].mean()), 2),
        "thresholds_proportion": THRESHOLDS,
        "thresholds_equivalent_km2": [round(t * units["area_km2"].mean(), 2) for t in THRESHOLDS],
        "level_names": LEVELS,
        "residual_px_mean": round(resid_mean, 1),
        "residual_px_sd": round(resid_sd, 1),
        "bias_sd_between_units_px": round(bias_sd, 1),
        "unit_level": {
            "accuracy": round(accuracy, 4),
            "quadratic_weighted_kappa": round(kappa, 4),
            "mean_grade_shift": round(mean_shift, 3),
            "confusion": conf.tolist(),
        },
        "tile_level": {
            "accuracy": round(tile_acc, 4),
            "quadratic_weighted_kappa": round(tile_kappa, 4),
        },
        "class_counts_true": [int((y_true == k).sum()) for k in range(4)],
        "class_counts_pred": [int((y_pred == k).sum()) for k in range(4)],
        "ambiguous_units": int((units["p_ambiguous"] > 0.25).sum()),
        "sensitivity": sens,
    }
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    # ------------------------------------------------------------------ figure
    fig, axes = plt.subplots(2, 2, figsize=(13, 10))

    ax = axes[0, 0]
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1)
    colours = ["#4575b4", "#fee090", "#fc8d59", "#d73027"]
    for k in range(4):
        m = y_true == k
        ax.scatter(units.loc[m, "p_true"], units.loc[m, "p_pred"], s=45, color=colours[k], label=LEVELS[k], edgecolor="white", linewidth=0.6)
    for t in THRESHOLDS:
        ax.axvline(t, color="black", lw=0.8, ls=":")
        ax.axhline(t, color="black", lw=0.8, ls=":")
    ax.set_xlabel("Reference inundation proportion")
    ax.set_ylabel("Predicted inundation proportion")
    ax.set_title("Unit-level proportion, coloured by reference grade")
    ax.legend(fontsize=7, loc="upper left")

    ax = axes[0, 1]
    im = ax.imshow(conf, cmap="Blues")
    for i in range(4):
        for j in range(4):
            ax.text(j, i, str(conf[i, j]), ha="center", va="center", color="black" if conf[i, j] < conf.max() * 0.6 else "white")
    ax.set_xticks(range(4), [l.replace(" ", "\n") for l in LEVELS], fontsize=7)
    ax.set_yticks(range(4), [l.replace(" ", "\n") for l in LEVELS], fontsize=7)
    ax.set_xlabel("Predicted grade")
    ax.set_ylabel("Reference grade")
    ax.set_title(f"Confusion matrix (acc {accuracy:.2f}, QWK {kappa:.2f})")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ax = axes[1, 0]
    sc = ax.scatter(units["lon"], units["lat"], c=units["grade_true"], cmap="YlOrRd", vmin=0, vmax=3, s=90, edgecolor="black", linewidth=0.5)
    wrong = units["grade_true"] != units["grade_pred"]
    ax.scatter(units.loc[wrong, "lon"], units.loc[wrong, "lat"], marker="x", color="black", s=45, label="misclassified")
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.set_title("Assessment units (colour = reference grade)")
    ax.legend(fontsize=8)
    fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.04, ticks=range(4))

    ax = axes[1, 1]
    order = np.argsort(-units["p_ambiguous"].to_numpy())[:12][::-1]
    bottom = np.zeros(len(order))
    for k in range(4):
        vals = units.iloc[order][f"p_grade_{k}"].to_numpy() if k > 0 else 1 - units.iloc[order][["p_grade_1", "p_grade_2", "p_grade_3"]].sum(axis=1).to_numpy()
        ax.barh(range(len(order)), vals, left=bottom, color=colours[k], label=LEVELS[k])
        bottom += vals
    ax.set_yticks(range(len(order)), [f"u{u}" for u in units.iloc[order]["unit"].to_numpy()], fontsize=7)
    ax.set_xlabel("Probability of grade")
    ax.set_title("Twelve least certain units")
    ax.legend(fontsize=6, ncol=2, loc="lower right")

    fig.tight_layout()
    fig.savefig(OUT_FIG, dpi=200)
    plt.close(fig)

    print(json.dumps({k: result[k] for k in ("n_units", "unit_level", "tile_level", "class_counts_true", "class_counts_pred", "ambiguous_units", "residual_px_mean", "residual_px_sd")}, indent=2, ensure_ascii=False))
    print(units[["unit", "n_tiles", "p_true", "p_pred", "grade_true", "grade_pred", "p_modal"]].to_string(index=False))
    print("saved grading.json, grading_units.csv, grading.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
