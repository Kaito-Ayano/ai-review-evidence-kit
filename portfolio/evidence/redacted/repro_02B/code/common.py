"""Common utilities for the APMCM 2026 Problem A dual-temporal U-Net baseline.

All paths and channel statistics are defined here so that every script in
``code/`` is reproducible from a single entry point.

British spelling is used throughout the comments and documentation.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import tifffile

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
DATA_ROOT = Path(r"[PROJECT_ROOT]")
RAW_ROOT = DATA_ROOT / "02_原始数据"
SAR_DIR = RAW_ROOT / "Problem A Dataset 1" / "SAR" / "post-disaster SAR images"
LBL_DIR = RAW_ROOT / "Problem A Dataset 1" / "labels" / "label information"
OPT_DIR = RAW_ROOT / "Problem A Dataset 2" / "Optical" / "pre-disaster optical images"

ASSET_ROOT = DATA_ROOT / "03_ProblemA_研究"
CODE_DIR = ASSET_ROOT / "code"
WEIGHT_DIR = ASSET_ROOT / "weights"
METRIC_DIR = ASSET_ROOT / "metrics"
PRED_DIR = ASSET_ROOT / "predictions"
FIGURE_DIR = ASSET_ROOT / "figures"
CACHE_DIR = ASSET_ROOT / "cache"

for _d in (WEIGHT_DIR, METRIC_DIR, PRED_DIR, FIGURE_DIR, CACHE_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Corrupted patches (SAR almost white, optical almost black) excluded everywhere.
BAD_IDS = {1302, 1893}
ALL_IDS = [i for i in range(1001, 2001) if i not in BAD_IDS]

# 5 input channels: B02, B03, B04, B08 (pre-disaster optical) + SAR HH (post-disaster).
CHANNELS = ["B02", "B03", "B04", "B08", "SAR"]
N_CHANNELS = len(CHANNELS)
PIXEL_AREA_M2 = 86.0          # 9.28 m x 9.28 m
PATCH_AREA_KM2 = 65536 * PIXEL_AREA_M2 / 1e6


def read_patch(i: int) -> np.ndarray:
    """Return a (5, 256, 256) float32 stack for patch ``i`` (raw 0-255 values)."""
    sar = tifffile.imread(SAR_DIR / f"after_gf3_hh_{i}.TIF").astype(np.float32)
    opt = tifffile.imread(OPT_DIR / f"before_s2_{i}.TIF").astype(np.float32)
    # Optical bands are stored as B02, B03, B04, B08 (the fourth band is NIR,
    # although the TIFF tag misleadingly marks it as an alpha sample).
    return np.concatenate([opt.transpose(2, 0, 1), sar[None]], axis=0)


def read_label(i: int) -> np.ndarray:
    """Return a (256, 256) uint8 binary label (1 = newly inundated)."""
    return (tifffile.imread(LBL_DIR / f"label_{i}.tif") == 1).astype(np.uint8)


def geo_of(i: int) -> tuple[float, float]:
    """Top-left longitude/latitude of the optical GeoTIFF."""
    with tifffile.TiffFile(OPT_DIR / f"before_s2_{i}.TIF") as tf:
        v = tf.pages[0].tags[33922].value
        return float(v[3]), float(v[4])


# ---------------------------------------------------------------------------
# Split: spatial blocks along longitude, identical to the tabular baseline
# ---------------------------------------------------------------------------
def spatial_blocks(ids: list[int], n_blocks: int = 4) -> dict[int, int]:
    lons = np.array([geo_of(i)[0] for i in ids])
    order = np.argsort(lons)
    blocks = np.empty(len(ids), dtype=int)
    blocks[order] = np.arange(len(ids)) * n_blocks // len(ids)
    return dict(zip(ids, blocks.tolist()))


def get_split(seed: int = 0, val_fraction: float = 0.10) -> dict[str, list[int]]:
    """Train on blocks 0-2, validate on a random subset of them, test on block 3."""
    blocks = spatial_blocks(ALL_IDS)
    train_pool = [i for i in ALL_IDS if blocks[i] != 3]
    test = [i for i in ALL_IDS if blocks[i] == 3]
    rng = np.random.default_rng(seed)
    pool = np.array(train_pool)
    rng.shuffle(pool)
    n_val = int(len(pool) * val_fraction)
    val, train = pool[:n_val].tolist(), pool[n_val:].tolist()
    return {"train": sorted(train), "val": sorted(val), "test": sorted(test)}


# ---------------------------------------------------------------------------
# Channel statistics (computed on the training split only)
# ---------------------------------------------------------------------------
def compute_channel_stats(ids: list[int], out_path: Path | None = None) -> dict:
    total = np.zeros(N_CHANNELS, dtype=np.float64)
    total_sq = np.zeros(N_CHANNELS, dtype=np.float64)
    count = 0
    for i in ids:
        x = read_patch(i)
        total += x.sum(axis=(1, 2))
        total_sq += (x ** 2).sum(axis=(1, 2))
        count += x.shape[1] * x.shape[2]
    mean = total / count
    std = np.sqrt(np.maximum(total_sq / count - mean ** 2, 1e-6))
    stats = {"channels": CHANNELS, "mean": mean.tolist(), "std": std.tolist()}
    if out_path is not None:
        out_path.write_text(json.dumps(stats, indent=2))
    return stats


def load_channel_stats() -> dict:
    p = METRIC_DIR / "channel_stats.json"
    if not p.exists():
        raise FileNotFoundError("Run train.py once to create channel_stats.json")
    return json.loads(p.read_text())


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def binary_metrics(pred: np.ndarray, true: np.ndarray) -> dict:
    """Pixel-level metrics for one patch (boolean arrays)."""
    tp = int((pred & true).sum())
    fp = int((pred & ~true).sum())
    fn = int((~pred & true).sum())
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "iou": tp / max(tp + fp + fn, 1),
        "precision": tp / max(tp + fp, 1),
        "recall": tp / max(tp + fn, 1),
        "abs_err_px": abs(int(pred.sum()) - int(true.sum())),
        "pred_px": int(pred.sum()),
        "true_px": int(true.sum()),
    }


def aggregate(rows: list[dict]) -> dict:
    tp = sum(r["tp"] for r in rows)
    fp = sum(r["fp"] for r in rows)
    fn = sum(r["fn"] for r in rows)
    abs_err = np.array([r["abs_err_px"] for r in rows], dtype=float)
    true_px = np.array([max(r["true_px"], 1) for r in rows], dtype=float)
    iou = np.array([r["iou"] for r in rows], dtype=float)
    return {
        "n": len(rows),
        "micro_iou": tp / max(tp + fp + fn, 1),
        "micro_precision": tp / max(tp + fp, 1),
        "micro_recall": tp / max(tp + fn, 1),
        "mean_iou": float(iou.mean()),
        "median_iou": float(np.median(iou)),
        "mae_km2": float(abs_err.mean() * PIXEL_AREA_M2 / 1e6),
        "mae_px": float(abs_err.mean()),
        "rel_err_median": float(np.median(abs_err / true_px)),
        "pred_true_ratio": float(sum(r["pred_px"] for r in rows) / max(sum(r["true_px"] for r in rows), 1)),
    }
