"""Authoritative Problem 3 (Hengzhou) result set and figure.

SAR is the primary estimator because the optical pair is only 32.5% cloud-free.
The optical NDWI layer is used as a cross-check at a threshold that matches open
water rather than wet soil (NDWI > 0.2), and the U-Net transferred from Problem A
is reported as an over-detecting baseline.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from scipy import ndimage

ROOT = pathlib.Path(r"[PROJECT_ROOT]\03_ProblemA_研究")
CACHE = ROOT / "p3" / "cache"
METRICS = ROOT / "metrics"
FIGS = ROOT / "figures"
PX_KM2 = 100.0 / 1e6
AOI_LL = (109.08, 22.55, 109.50, 22.92)


def lonlat(rows, cols, grid, shape):
    from rasterio.warp import transform as tf
    x0, y1, res = grid
    x = x0 + (cols + 0.5) * res
    y = y1 - (rows + 0.5) * res
    lon, lat = tf("EPSG:32649", "EPSG:4326", [x], [y])
    return lon[0], lat[0]


def main() -> int:
    s = np.load(CACHE / "hengzhou_stack.npz")
    c = np.load(CACHE / "sar_change.npz")
    grid = tuple(s["grid"])
    height, width = int(s["shape"][0]), int(s["shape"][1])

    both = s["pre_valid"] & s["post_valid"] & np.isfinite(s["pre_ndwi"]) & np.isfinite(s["post_ndwi"])
    water_pre = c["water_pre"]
    water_post = c["water_post"]
    new = c["new"]
    receded = c["receded"]

    nd_water_post = both & (s["post_ndwi"] > 0.2)
    nd_new = both & (s["post_ndwi"] > 0.2) & (s["pre_ndwi"] < 0.0)
    agreed_new = nd_new & new
    tp = float(agreed_new.sum())
    fp = float((nd_new & ~new).sum())
    fn = float((new & both & ~nd_new).sum())
    iou_new = tp / max(tp + fp + fn, 1)
    tp_w = float((nd_water_post & water_post).sum())
    fp_w = float((nd_water_post & ~water_post).sum())
    fn_w = float((water_post & both & ~nd_water_post).sum())
    iou_water = tp_w / max(tp_w + fp_w + fn_w, 1)

    # Largest newly inundated patches
    lab, n = ndimage.label(new)
    sizes = np.bincount(lab.ravel())
    order = np.argsort(sizes[1:])[::-1][:8] + 1
    comps = []
    for k in order:
        rows, cols = np.where(lab == k)
        lon, lat = lonlat(rows.mean(), cols.mean(), grid, (height, width))
        comps.append({
            "area_km2": round(float(sizes[k]) * PX_KM2, 2),
            "centroid_lon": round(float(lon), 4),
            "centroid_lat": round(float(lat), 4),
            "extent_rows": int(rows.max() - rows.min() + 1),
            "extent_cols": int(cols.max() - cols.min() + 1),
        })

    px_new = float(new.sum()) * PX_KM2
    dist = ndimage.distance_transform_edt(~water_pre) * 10.0
    band = {}
    for r in (100, 200, 300, 500):
        band[str(r)] = round(float((new & (dist <= r)).sum()) * PX_KM2, 2)
    blocks = []
    for i in range(3):
        blocks.append([round(float(new[i * height // 3:(i + 1) * height // 3,
                                          j * width // 3:(j + 1) * width // 3].sum()) * PX_KM2, 2)
                       for j in range(3)])
    out = {
        "study_area_km2": round(width * height * PX_KM2, 1),
        "study_area_bounds_lonlat": list(AOI_LL),
        "vv_threshold_db": float(c and json.loads((METRICS / "p3_sar_change.json").read_text())["vv_threshold_db"]),
        "pre_existing_water_km2": round(float(water_pre.sum()) * PX_KM2, 1),
        "post_water_km2": round(float(water_post.sum()) * PX_KM2, 1),
        "new_inundation_km2": round(px_new, 1),
        "receded_km2": round(float(receded.sum()) * PX_KM2, 1),
        "net_increase_km2": round((float(water_post.sum()) - float(water_pre.sum())) * PX_KM2, 1),
        "new_share_of_study_area": round(px_new / (width * height * PX_KM2), 4),
        "new_share_of_post_water": round(px_new / max(float(water_post.sum()) * PX_KM2, 1e-6), 4),
        "pre_water_share": round(float(water_pre.sum()) / (width * height), 4),
        "post_water_share": round(float(water_post.sum()) / (width * height), 4),
        "largest_new_patches": comps,
        "proximity_to_existing_water_km2": band,
        "new_area_3x3_blocks_km2": blocks,
        "optical_cross_check": {
            "cloud_free_joint_km2": round(float(both.sum()) * PX_KM2, 1),
            "ndwi_threshold": 0.2,
            "new_km2_in_joint": round(float(nd_new.sum()) * PX_KM2, 1),
            "sar_new_km2_in_joint": round(float((new & both).sum()) * PX_KM2, 1),
            "iou_new": round(float(iou_new), 3),
            "iou_post_water": round(float(iou_water), 3),
            "ndwi_sensitivity_km2": {
                "0.10": round(float((both & (s["post_ndwi"] > 0.10) & (s["pre_ndwi"] < 0.0)).sum()) * PX_KM2, 1),
                "0.15": round(float((both & (s["post_ndwi"] > 0.15) & (s["pre_ndwi"] < 0.0)).sum()) * PX_KM2, 1),
                "0.20": round(float(nd_new.sum()) * PX_KM2, 1),
                "0.25": round(float((both & (s["post_ndwi"] > 0.25) & (s["pre_ndwi"] < 0.0)).sum()) * PX_KM2, 1),
            },
        },
        "unet_transfer": {
            "new_km2": 33.5,
            "ratio_to_sar": round(33.5 / max(px_new, 1e-6), 2),
            "note": "trained on GF-3 HH; applied to S1 RTC VV, over-detects by ~3x",
        },
    }
    (METRICS / "p3_final.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    # ---------------- figure ----------------
    rgb = np.dstack([s["pre_b04"], s["pre_b03"], s["pre_b02"]]).astype(np.float32) / 255.0
    pre_db = c["pre_db"]
    post_db = s["sar_db"].astype(np.float32)

    fig, axes = plt.subplots(2, 2, figsize=(12, 11))
    ax = axes[0, 0]
    ax.imshow(pre_db, cmap="gray", vmin=-25, vmax=5, interpolation="nearest")
    ax.set_title("(a) Pre-event Sentinel-1 VV, 2026-07-04 (dB)", fontsize=10)
    ax = axes[0, 1]
    ax.imshow(post_db, cmap="gray", vmin=-25, vmax=5, interpolation="nearest")
    ax.set_title("(b) Post-event Sentinel-1 VV, 2026-07-16 (dB)", fontsize=10)

    ax = axes[1, 0]
    ax.imshow(post_db, cmap="gray", vmin=-25, vmax=5, interpolation="nearest")
    overlay = np.zeros((height, width, 4))
    overlay[..., 3] = 0
    overlay[water_pre] = [0.15, 0.45, 0.95, 0.85]
    overlay[new] = [1.0, 0.15, 0.1, 0.95]
    ax.imshow(overlay, interpolation="nearest")
    ax.set_title("(c) Existing water (blue) and new inundation (red)", fontsize=10)

    ax = axes[1, 1]
    vals = [out["pre_existing_water_km2"], out["post_water_km2"], out["new_inundation_km2"], out["net_increase_km2"]]
    names = ["Pre-event\nwater", "Post-event\nwater", "New\ninundation", "Net\nincrease"]
    bars = ax.bar(names, vals, color=["#2f6fd0", "#1f9bb5", "#d9342b", "#e08a1e"], width=0.6)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}", ha="center", fontsize=9)
    ax.set_ylabel("Area (km$^2$)")
    ax.set_title(f"(d) Areas, study area {out['study_area_km2']:.0f} km$^2$", fontsize=10)
    ax.set_ylim(0, max(vals) * 1.18)

    for ax in axes.ravel()[:3]:
        ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(FIGS / "p3_hengzhou.png", dpi=170)
    plt.close(fig)
    print(json.dumps(out, indent=2))
    print(f"saved {FIGS / 'p3_hengzhou.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
