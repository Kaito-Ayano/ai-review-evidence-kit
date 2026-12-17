"""Evaluate the trained U-Net on the spatially held-out test split.

Produces:
    predictions/test_predictions.csv   per-patch metrics for every variant
    predictions/test_masks.npz         raw probability masks (float16)
    metrics/unet_metrics.json          aggregated metrics, stratified table
    figures/unet_qualitative.png       qualitative panels
    figures/unet_strata.png            stratified error bars
    figures/unet_calibration_scatter.png  predicted vs true area (input for P2)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import tifffile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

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
    return model, ckpt["stats"], ckpt


def run() -> None:
    model, stats, ckpt = load_model()
    split = C.get_split(seed=2026)
    test_ids = split["test"]
    mean = np.array(stats["mean"], np.float32)[None, :, None, None]
    std = np.array(stats["std"], np.float32)[None, :, None, None]

    rows, masks = [], {}
    for i in test_ids:
        x = (C.read_patch(i) - mean[0]) / std[0]
        with torch.no_grad():
            logits = model(torch.from_numpy(x[None]).to(DEVICE))
            prob = torch.sigmoid(logits)[0, 0].float().cpu().numpy()
        true = C.read_label(i) == 1
        raw = prob > 0.5
        variants = {
            "raw": raw,
            "raw_clean": apply_postprocess(raw, C.read_patch(i)[:4], use_water_mask=False),
            "water_clean": apply_postprocess(raw, C.read_patch(i)[:4], use_water_mask=True),
        }
        masks[i] = prob.astype(np.float16)
        for name, pred in variants.items():
            m = C.binary_metrics(pred, true)
            m.update({"id": i, "variant": name, "label_ratio": float(true.mean())})
            rows.append(m)

    df = pd.DataFrame(rows)
    df.to_csv(C.PRED_DIR / "test_predictions.csv", index=False)
    np.savez_compressed(C.PRED_DIR / "test_masks.npz", ids=np.array(list(masks.keys())),
                        probs=np.stack([masks[i] for i in masks]))

    # aggregated metrics
    out = {"checkpoint": {"epoch": ckpt["epoch"], "val": ckpt["val"]}, "n_test": len(test_ids)}
    for v in df.variant.unique():
        out[v] = C.aggregate(df[df.variant == v].to_dict("records"))
    # stratified table for the best variant (component cleaning only: the U-Net
    # has already learnt pre-disaster water implicitly, so subtracting the NDWI
    # mask over-corrects and lowers recall)
    best = "raw_clean"
    sub = df[df.variant == best].copy()
    sub["stratum"] = pd.cut(sub.label_ratio, [0, .005, .02, .05, .15, .4, 1.01],
                            labels=["<0.5%", "0.5-2%", "2-5%", "5-15%", "15-40%", ">40%"], right=False)
    strata = []
    for name, g in sub.groupby("stratum", observed=True):
        a = C.aggregate(g.to_dict("records"))
        a["stratum"] = str(name)
        a["n"] = len(g)
        a["true_km2_mean"] = float(g.true_px.mean() * C.PIXEL_AREA_M2 / 1e6)
        a["pred_km2_mean"] = float(g.pred_px.mean() * C.PIXEL_AREA_M2 / 1e6)
        strata.append(a)
    out["strata_water_clean"] = strata
    (C.METRIC_DIR / "unet_metrics.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    print(json.dumps({k: out[k] for k in ("raw", "raw_clean", "water_clean")}, indent=2))
    print(pd.DataFrame(strata)[["stratum", "n", "mean_iou", "mae_km2", "rel_err_median", "pred_true_ratio"]].round(3).to_string(index=False))

    # ---- figures ----
    strata_df = pd.DataFrame(strata)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
    axes[0].bar(strata_df.stratum, strata_df.mean_iou, color="#3182bd")
    axes[0].set_title("Mean IoU by flooded-ratio stratum"); axes[0].set_ylim(0, 1)
    axes[1].bar(strata_df.stratum, strata_df.mae_km2, color="#e6550d")
    axes[1].set_title("Area MAE (km2)")
    axes[2].bar(strata_df.stratum, strata_df.rel_err_median, color="#31a354")
    axes[2].set_title("Median relative area error"); axes[2].set_yscale("log")
    for ax in axes:
        ax.tick_params(axis="x", rotation=15, labelsize=8); ax.grid(axis="y", alpha=.25)
    fig.suptitle("U-Net, main variant (dual-temporal, component cleaning only)", fontsize=12)
    fig.tight_layout(); fig.savefig(C.FIGURE_DIR / "unet_strata.png", dpi=150); plt.close(fig)

    # calibration scatter
    s = df[df.variant == best]
    fig, ax = plt.subplots(figsize=(5.6, 5))
    ax.scatter(s.true_px * C.PIXEL_AREA_M2 / 1e6, s.pred_px * C.PIXEL_AREA_M2 / 1e6, s=14, alpha=.65, c="#3182bd")
    lim = max(s.true_px.max(), s.pred_px.max()) * C.PIXEL_AREA_M2 / 1e6
    ax.plot([0, lim], [0, lim], "k--", lw=.8, label="y = x")
    ax.set_xlabel("True newly inundated area (km2)"); ax.set_ylabel("Predicted area (km2)")
    ax.set_title("Area calibration (test split)"); ax.legend()
    fig.tight_layout(); fig.savefig(C.FIGURE_DIR / "unet_calibration_scatter.png", dpi=150); plt.close(fig)

    # qualitative panels: best, median, worst by IoU
    sv = s.sort_values("iou")
    picks = [int(sv.iloc[-1].id), int(sv.iloc[len(sv)//2].id), int(sv.iloc[0].id)]
    picks += [int(sv.iloc[max(len(sv)//4, 0)].id), int(sv.iloc[min(3*len(sv)//4, len(sv)-1)].id)]
    fig, axes = plt.subplots(len(picks), 4, figsize=(13, 3.2 * len(picks)))
    for r, i in enumerate(picks):
        sar = tifffile.imread(C.SAR_DIR / f"after_gf3_hh_{i}.TIF")
        opt = C.read_patch(i)[:4]
        true = C.read_label(i)
        prob = masks[i].astype(np.float32)
        pred = apply_postprocess(prob > 0.5, opt, use_water_mask=False)
        axes[r, 0].imshow(sar, cmap="gray"); axes[r, 0].set_title(f"SAR {i}", fontsize=8)
        axes[r, 1].imshow(true, cmap="Blues", vmin=0, vmax=1)
        axes[r, 1].set_title(f"Label {true.mean()*100:.1f}%", fontsize=8)
        axes[r, 2].imshow(prob, cmap="magma", vmin=0, vmax=1)
        axes[r, 2].set_title("Predicted probability", fontsize=8)
        rgb = np.stack([sar / 255] * 3, -1).copy()
        rgb[pred & (true == 1)] = [0, .8, 0]
        rgb[pred & (true == 0)] = [1, .5, 0]
        rgb[(~pred) & (true == 1)] = [1, 0, 1]
        axes[r, 3].imshow(rgb); axes[r, 3].set_title("TP green / FP orange / FN magenta", fontsize=8)
        for c in range(4):
            axes[r, c].axis("off")
    fig.suptitle("U-Net qualitative results (best, median, worst, and two intermediate cases)", fontsize=12)
    fig.tight_layout(); fig.savefig(C.FIGURE_DIR / "unet_qualitative.png", dpi=130); plt.close(fig)
    print("saved predictions, metrics and figures")


if __name__ == "__main__":
    run()
