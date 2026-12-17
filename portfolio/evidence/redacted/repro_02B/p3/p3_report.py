"""Summarise the Hengzhou application: three estimators, area bookkeeping, figures."""
from __future__ import annotations

import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

ASSET = pathlib.Path(r"[PROJECT_ROOT]\03_ProblemA_研究")
CACHE = ASSET / "p3" / "cache"
OUT_JSON = ASSET / "metrics" / "p3_application.json"
OUT_FIG = ASSET / "figures" / "p3_hengzhou.png"
PX = 100.0 / 1e6

STACK = np.load(CACHE / "hengzhou_stack.npz")
PRED = np.load(CACHE / "p3_prediction.npz")


def otsu(values: np.ndarray, bins: int = 256) -> float:
    hist, edges = np.histogram(values, bins=bins)
    centres = (edges[:-1] + edges[1:]) / 2
    w = hist / hist.sum()
    cum = np.cumsum(w)
    mu = np.cumsum(w * centres)
    total = mu[-1]
    between = (total * cum - mu) ** 2 / np.maximum(cum * (1 - cum), 1e-9)
    return float(centres[np.argmax(between)])


def main() -> int:
    sar_db = STACK["sar_db"]
    domain = STACK["pre_valid"] & STACK["post_valid"]
    pre_water = STACK["water_pre"]
    new_ndwi = STACK["new_water_ndwi"] & domain
    new_pred = PRED["new_pred"]
    prob = PRED["prob"].astype(np.float32)
    height, width = domain.shape
    total_area = height * width * PX
    domain_area = domain.sum() * PX

    # SAR water: Otsu on VV dB inside the domain; permanent water removed using the
    # pre-event NDWI water layer scaled to the same domain.
    sar_valid = np.isfinite(sar_db)
    thr = otsu(sar_db[sar_valid & domain][::7])
    sar_water = sar_valid & domain & (sar_db < thr)
    sar_water_clean = np.zeros_like(sar_water)
    lbl, n = ndimage.label(sar_water)
    sizes = ndimage.sum(sar_water, lbl, range(1, n + 1))
    sar_water_clean = np.isin(lbl, np.where(sizes >= 15)[0] + 1) & sar_water
    sar_new_raw = sar_water_clean & ~pre_water
    sar_new = np.zeros_like(sar_new_raw)
    lbl2, n2 = ndimage.label(sar_new_raw)
    sizes2 = ndimage.sum(sar_new_raw, lbl2, range(1, n2 + 1))
    sar_new = np.isin(lbl2, np.where(sizes2 >= 15)[0] + 1) & sar_new_raw

    # Extrapolation of the cloud-free estimate to the whole study area.
    new_ndwi_km2 = new_ndwi.sum() * PX
    new_pred_km2 = new_pred.sum() * PX
    new_sar_km2 = sar_new.sum() * PX
    scale = total_area / domain_area
    extrap = {
        "ndwi": round(new_ndwi_km2 * scale, 1),
        "unet": round(new_pred_km2 * scale, 1),
        "sar": round(new_sar_km2 * scale, 1),
    }

    # Agreement between the two optical/SAR change layers where all are valid.
    both = domain & sar_valid
    inter = (new_ndwi & sar_new).sum()
    union = (new_ndwi | sar_new).sum()
    res = {
        "study_area_km2": round(total_area, 1),
        "cloud_free_km2": round(domain_area, 1),
        "cloud_free_fraction": round(float(domain.mean()), 3),
        "pre_existing_water_km2": round(float(pre_water.sum() * PX), 1),
        "new_water": {
            "ndwi_km2_cloud_free": round(new_ndwi_km2, 1),
            "unet_km2_cloud_free": round(new_pred_km2, 1),
            "sar_km2_cloud_free": round(new_sar_km2, 1),
            "ndwi_extrapolated_km2": extrap["ndwi"],
            "unet_extrapolated_km2": extrap["unet"],
            "sar_extrapolated_km2": extrap["sar"],
        },
        "proportion": {
            "ndwi_cloud_free": round(new_ndwi_km2 / domain_area, 4),
            "ndwi_extrapolated": round(extrap["ndwi"] / total_area, 4),
            "unet_cloud_free": round(new_pred_km2 / domain_area, 4),
        },
        "sar_otsu_db": round(thr, 2),
        "sar_water_total_km2": round(float(sar_water_clean.sum() * PX), 1),
        "agreement_ndwi_vs_sar": {
            "iou": round(float(inter / max(union, 1)), 3),
            "n_common_px": int(both.sum()),
        },
    }
    OUT_JSON.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))

    # ---------------------------------------------------------------- figure
    step = 4
    rgb = np.stack([STACK["pre_b04"], STACK["pre_b03"], STACK["pre_b02"]], axis=-1)[::step, ::step]
    rgb = np.clip(rgb / 255.0 * 2.2, 0, 1)
    fig, axes = plt.subplots(2, 2, figsize=(15, 11))
    ax = axes[0, 0]
    ax.imshow(rgb)
    ax.set_title("Pre-event Sentinel-2, 31 May 2026 (2.2x gain)")
    ax.axis("off")

    ax = axes[0, 1]
    base = np.stack([STACK["pre_b04"], STACK["pre_b03"], STACK["pre_b02"]], axis=-1)[::step, ::step]
    base = np.clip(base / 255.0 * 1.8, 0, 1)
    overlay = np.zeros((*domain[::step, ::step].shape, 4))
    nw = new_ndwi[::step, ::step]
    overlay[nw] = [1.0, 0.15, 0.1, 0.85]
    ax.imshow(base)
    ax.imshow(overlay)
    ax.set_title(f"New water from NDWI change ({new_ndwi_km2:.1f} km2 in cloud-free area)")
    ax.axis("off")

    ax = axes[1, 1]
    im = ax.imshow(sar_db[::step, ::step], cmap="gray", vmin=-25, vmax=5)
    ax.set_title(f"Sentinel-1 RTC VV, 16 Jul 2026 (dB), Otsu {thr:.1f} dB")
    ax.axis("off")
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)

    ax = axes[1, 0]
    im = ax.imshow(np.where(domain, prob, np.nan)[::step, ::step], cmap="magma", vmin=0, vmax=1)
    ax.set_title(f"U-Net transfer probability (max {np.nanmax(prob[domain]):.2f})")
    ax.axis("off")
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)

    fig.tight_layout()
    fig.savefig(OUT_FIG, dpi=170)
    print(f"saved {OUT_FIG}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
