"""Post-processing utilities: pre-disaster water mask and small-component removal.

The label in this competition marks *newly* inundated areas; pre-existing
water bodies are labelled 0. A raw SAR/optical classifier therefore over-
predicts along rivers and lakes. Subtracting a pre-disaster water mask and
removing tiny isolated blobs reduces this systematic bias (see the ablation
in the exploration report).
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage


def otsu_threshold(values: np.ndarray, bins: int = 256) -> float:
    lo, hi = float(np.nanmin(values)), float(np.nanmax(values)) + 1e-6
    hist, edges = np.histogram(values, bins=bins, range=(lo, hi))
    prob = hist / max(hist.sum(), 1)
    omega0 = np.cumsum(prob)
    omega1 = 1 - omega0
    mu = np.cumsum(prob * np.arange(bins))
    mu_total = mu[-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        sigma_b = (mu_total * omega0 - mu) ** 2 / (omega0 * omega1)
    idx = int(np.nan_to_num(sigma_b).argmax())
    return lo + (idx + 0.5) * (hi - lo) / bins


def pre_disaster_water_mask(opt: np.ndarray, fallback_ratio: float = 0.60) -> np.ndarray:
    """NDWI-based permanent water mask from the pre-disaster optical stack.

    ``opt`` has shape (4, H, W) ordered B02, B03, B04, B08.
    """
    ndwi = (opt[1] - opt[3]) / (opt[1] + opt[3] + 1e-6)
    thr = min(otsu_threshold(ndwi.astype(np.float32)), 0.10)
    water = ndwi > thr
    if water.mean() > fallback_ratio:          # dark or cloudy scene: be conservative
        water = ndwi > 0.0
    return water


def remove_small_components(pred: np.ndarray, min_px: int = 15) -> np.ndarray:
    labels, n = ndimage.label(pred, structure=np.ones((3, 3)))
    if n == 0:
        return pred
    sizes = np.bincount(labels.ravel())
    keep = np.zeros(len(sizes), dtype=bool)
    keep[1:] = sizes[1:] >= min_px
    return keep[labels]


def apply_postprocess(pred: np.ndarray, opt: np.ndarray, use_water_mask: bool = True,
                      min_px: int = 15) -> np.ndarray:
    out = pred.copy()
    if use_water_mask:
        out &= ~pre_disaster_water_mask(opt)
    if min_px > 0:
        out = remove_small_components(out, min_px=min_px)
    return out
