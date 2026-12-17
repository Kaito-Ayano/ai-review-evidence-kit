"""P2: area-bias calibration.

The U-Net over-predicts area by a roughly constant amount (the "fixed floor"
documented in the exploration report). This script fits three monotone
corrections on the validation split and evaluates them on the untouched
spatial test split:

1. ordinary least squares  true_px = a * pred_px + b
2. isotonic regression     (non-parametric, monotone)
3. multiplicative scaling  true_px = s * pred_px

A binned empirical correction table is also exported for scenarios where no
ground truth is available (e.g. the Hengzhou case in Problem 3).

Outputs:
    metrics/area_calibration.json
    figures/area_calibration.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.isotonic import IsotonicRegression

sys.path.insert(0, str(Path(__file__).parent))
import common as C
from unet import UNet
from postprocess import apply_postprocess

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def load_model():
    ckpt = torch.load(C.WEIGHT_DIR / "unet_best.pt", map_location=DEVICE, weights_only=False)
    args = ckpt.get("args", {})
    model = UNet(in_channels=args.get("in_channels", C.N_CHANNELS),
                 base=args.get("base", 32), depth=args.get("depth", 4)).to(DEVICE)
    model.load_state_dict(ckpt["model"])
    model.eval()
    return model, ckpt["stats"]


def predict_areas(model, stats, ids):
    mean = np.array(stats["mean"], np.float32)[None, :, None, None]
    std = np.array(stats["std"], np.float32)[None, :, None, None]
    rows = []
    for i in ids:
        raw = C.read_patch(i)
        x = (raw - mean[0]) / std[0]
        with torch.no_grad():
            prob = torch.sigmoid(model(torch.from_numpy(x[None]).to(DEVICE)))[0, 0].float().cpu().numpy()
        pred = apply_postprocess(prob > 0.5, raw[:4], use_water_mask=False)
        true = C.read_label(i) == 1
        rows.append({"id": i, "pred_px": int(pred.sum()), "true_px": int(true.sum())})
    return pd.DataFrame(rows)


def errs(df, col):
    e = np.abs(df[col] - df.true_px)
    return {"mae_px": float(e.mean()), "mae_km2": float(e.mean() * C.PIXEL_AREA_M2 / 1e6),
            "rel_median": float(np.median(e / df.true_px.clip(lower=1))),
            "bias_px": float((df[col] - df.true_px).mean())}


def main() -> None:
    model, stats = load_model()
    split = C.get_split(seed=2026)
    val = predict_areas(model, stats, split["val"])
    test = predict_areas(model, stats, split["test"])
    print("val bias (pred-true, px):", round(float((val.pred_px - val.true_px).mean()), 1))
    print("test bias (pred-true, px):", round(float((test.pred_px - test.true_px).mean()), 1))

    # ---- fit on validation ----
    a, b = np.polyfit(val.pred_px.values.astype(float), val.true_px.values.astype(float), 1)
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0).fit(val.pred_px.values.astype(float), val.true_px.values.astype(float))
    s = float(val.true_px.sum() / max(val.pred_px.sum(), 1))

    for df in (val, test):
        df["ols"] = np.clip(a * df.pred_px + b, 0, None)
        df["iso"] = iso.predict(df.pred_px.values.astype(float))
        df["scale"] = df.pred_px * s

    out = {"n_val": len(val), "n_test": len(test),
           "raw_test": errs(test, "pred_px"), "linear": {"a": float(a), "b": float(b), **errs(test, "ols")},
           "isotonic": {**errs(test, "iso")}, "scale": {"s": s, **errs(test, "scale")},
           "raw_val": errs(val, "pred_px"), "linear_val": errs(val, "ols")}

    # ---- binned empirical correction (pred-area -> median true/pred ratio) ----
    val["ratio"] = val.true_px / val.pred_px.clip(lower=1)
    bins = [0, 500, 1500, 3000, 6000, 12000, 20000, 65536]
    val["bin"] = pd.cut(val.pred_px, bins, right=False)
    table = []
    for name, g in val.groupby("bin", observed=True):
        table.append({"pred_px_range": str(name), "n": len(g), "median_ratio": float(g.ratio.median()),
                      "mean_bias_px": float((g.pred_px - g.true_px).mean())})
    out["binned_table"] = table

    # apply binned table to test (index-aligned with the bin edges)
    test["binned"] = test.pred_px.astype(float)
    for k, (left, right) in enumerate(zip(bins[:-1], bins[1:])):
        med = table[k]["median_ratio"]
        mask = (test.pred_px >= left) & (test.pred_px < right)
        test.loc[mask, "binned"] = test.loc[mask, "pred_px"] * med
    out["binned_test"] = errs(test, "binned")

    # oracle upper bound: fit the same binned table on the test split itself.
    # This is diagnostic only (it uses test labels) and must not be reported as
    # a deployable correction; it shows how much of the residual is removable
    # by a purely area-dependent rule.
    test["ratio"] = test.true_px / test.pred_px.clip(lower=1)
    test["bin"] = pd.cut(test.pred_px, bins, right=False)
    oracle_table = []
    test["oracle"] = test.pred_px.astype(float)
    for k, (left, right) in enumerate(zip(bins[:-1], bins[1:])):
        g = test[(test.pred_px >= left) & (test.pred_px < right)]
        med = float(g.ratio.median()) if len(g) else 1.0
        mask = (test.pred_px >= left) & (test.pred_px < right)
        test.loc[mask, "oracle"] = test.loc[mask, "pred_px"] * med
        oracle_table.append({"bin": str(pd.Interval(left, right, closed="left")), "n": len(g),
                             "median_ratio": med})
    out["oracle_binned_test"] = errs(test, "oracle")
    out["oracle_table"] = oracle_table

    # diagnosis of the domain shift: validation and test biases have opposite signs
    out["domain_shift"] = {
        "val_bias_px": float((val.pred_px - val.true_px).mean()),
        "test_bias_px": float((test.pred_px - test.true_px).mean()),
        "note": ("Validation (same region as training) under-predicts, whereas the "
                 "spatially held-out test block over-predicts. A global correction "
                 "fitted on validation therefore transfers poorly; corrections must "
                 "be fitted on data from the target region."),
    }

    (C.METRIC_DIR / "area_calibration.json").write_text(json.dumps(out, indent=2))
    test.to_csv(C.PRED_DIR / "test_area_calibration.csv", index=False)

    print(json.dumps(out, indent=2))
    print(pd.DataFrame(table).round(3).to_string(index=False))

    # ---- figure ----
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    ax = axes[0]
    ax.scatter(test.true_px * C.PIXEL_AREA_M2 / 1e6, test.pred_px * C.PIXEL_AREA_M2 / 1e6,
               s=15, alpha=.6, c="#3182bd", label="raw")
    ax.scatter(test.true_px * C.PIXEL_AREA_M2 / 1e6, test.ols * C.PIXEL_AREA_M2 / 1e6,
               s=15, alpha=.6, c="#e6550d", label="OLS-corrected")
    lim = max(test.true_px.max(), test.pred_px.max()) * C.PIXEL_AREA_M2 / 1e6 * 1.05
    ax.plot([0, lim], [0, lim], "k--", lw=.8)
    ax.set_xlabel("True area (km2)"); ax.set_ylabel("Predicted area (km2)")
    ax.set_title("Area calibration on the spatial test split"); ax.legend()
    ax = axes[1]
    names = ["raw_test", "linear", "isotonic", "scale", "binned_test", "oracle_binned_test"]
    labels = ["raw", "OLS", "isotonic", "scaling", "binned (val)", "binned (oracle)"]
    vals = [out[n]["mae_km2"] for n in names]
    ax.bar(labels, vals, color=["#bdbdbd", "#e6550d", "#fd8d3c", "#fdae6b", "#31a354", "#756bb1"])
    for i, v in enumerate(vals):
        ax.text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    ax.set_ylabel("MAE (km2)"); ax.set_title("Calibration variants (test split)"); ax.grid(axis="y", alpha=.25)
    fig.tight_layout(); fig.savefig(C.FIGURE_DIR / "area_calibration.png", dpi=150); plt.close(fig)
    print("saved calibration assets")


if __name__ == "__main__":
    main()
