"""Sentinel-1 change detection for Hengzhou: pre-event (2026-07-04) vs post-event (2026-07-16).

Optical coverage is only ~32% cloud-free for the pair, so the area and net-increase
estimates are anchored on SAR, which is all-weather. The VV threshold is calibrated
against the NDWI water mask where both sensors are cloud-free, then applied unchanged
to the pre-event scene so that the two dates are treated identically.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import urllib.request

import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.windows import from_bounds

BASE = pathlib.Path(r"[PROJECT_ROOT]\02_原始数据\P3_Hengzhou")
CACHE = pathlib.Path(r"[PROJECT_ROOT]\03_ProblemA_研究\p3\cache")
METRICS = pathlib.Path(r"[PROJECT_ROOT]\03_ProblemA_研究\metrics")
OUT_NPZ = CACHE / "sar_change.npz"
OUT_JSON = METRICS / "p3_sar_change.json"

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
AOI_LL = (109.08, 22.55, 109.50, 22.92)
EPSG = 32649
PX_KM2 = 100.0 / 1e6


def sas_token(collection: str = "sentinel-1-rtc") -> str:
    with urllib.request.urlopen(
        f"https://planetarycomputer.microsoft.com/api/sas/v1/token/{collection}", timeout=60
    ) as resp:
        return json.loads(resp.read())["token"]


def search(date: str) -> list[dict]:
    body = {
        "collections": ["sentinel-1-rtc"],
        "bbox": list(AOI_LL),
        "datetime": f"{date}T00:00:00Z/{date}T23:59:59Z",
        "limit": 20,
    }
    req = urllib.request.Request(
        STAC_URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())["features"]


def read_date(items, grid, width, height, token):
    x0, y1, res = grid
    dst_transform = rasterio.Affine(res, 0, x0, 0, -res, y1)
    mosaic = np.full((height, width), np.nan, np.float32)
    for item in items:
        url = item["assets"]["vv"]["href"] + "?" + token
        with rasterio.open(url) as ds:
            win = from_bounds(x0, y1 - height * res, x0 + width * res, y1, ds.transform)
            win = win.round_offsets().round_lengths()
            win = win.intersection(rasterio.windows.Window(0, 0, ds.width, ds.height))
            if win.width <= 0 or win.height <= 0:
                continue
            arr = ds.read(1, window=win, out_dtype="float32").astype(np.float32)
            arr[arr == -32768.0] = np.nan
            dest = np.full((height, width), np.nan, np.float32)
            reproject(
                source=arr, destination=dest, src_transform=ds.window_transform(win),
                src_crs=ds.crs, dst_transform=dst_transform, dst_crs=f"EPSG:{EPSG}",
                src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.nearest,
            )
            fill = np.isnan(mosaic) & np.isfinite(dest)
            mosaic[fill] = dest[fill]
            print(f"  {item['id'][:48]}: filled {fill.sum()/1e6:.1f} Mpx", flush=True)
    db = 10.0 * np.log10(np.clip(mosaic, 1e-6, None))
    db[(db > 30) | (db < -40)] = np.nan
    return db


def clean(mask: np.ndarray, min_px: int = 15) -> np.ndarray:
    from scipy import ndimage
    lab, n = ndimage.label(mask)
    if n == 0:
        return mask
    sizes = np.bincount(lab.ravel())
    keep = np.zeros(n + 1, bool)
    keep[sizes >= min_px] = True
    keep[0] = False
    return keep[lab]


def main() -> int:
    os.environ["GDAL_HTTP_UNSAFESSL"] = "YES"
    stack = np.load(CACHE / "hengzhou_stack.npz")
    grid = tuple(stack["grid"])
    height, width = int(stack["shape"][0]), int(stack["shape"][1])
    post_db = stack["sar_db"].astype(np.float32)

    items = search("2026-07-04")
    print(f"pre-event S1 items: {[i['id'][:40] for i in items]}", flush=True)
    (BASE / "stac_s1_pre.json").write_text(json.dumps({"features": items}, indent=1), encoding="utf-8")

    with rasterio.Env(GDAL_HTTP_UNSAFESSL="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        token = sas_token()
        print("reading pre-event S1 (2026-07-04)", flush=True)
        pre_db = read_date(items, grid, width, height, token)

    both = np.isfinite(pre_db) & np.isfinite(post_db)
    print(f"common valid {both.mean():.3f}", flush=True)

    # Calibrate the VV water threshold on cloud-free pixels where NDWI is available:
    # maximise IoU against the optical post-event water mask.
    ndwi_post = stack["post_ndwi"]
    post_valid = stack["post_valid"]
    ref = post_valid & np.isfinite(ndwi_post) & both & (ndwi_post > 0.0)
    ref_bg = post_valid & np.isfinite(ndwi_post) & both & (ndwi_post <= 0.0)
    best = None
    for thr in np.arange(-24, -8.01, 0.5):
        m = both & (post_db < thr)
        tp = int((m & ref).sum()); fp = int((m & ref_bg).sum()); fn = int((~m & ref).sum())
        iou = tp / max(tp + fp + fn, 1)
        if best is None or iou > best[1]:
            best = (float(thr), float(iou), tp, fp, fn)
    thr = best[0]
    print(f"calibrated VV threshold {thr:.1f} dB, IoU vs NDWI {best[1]:.3f}", flush=True)

    water_pre = clean(both & (pre_db < thr))
    water_post = clean(both & (post_db < thr))
    new = clean(water_post & ~water_pre & both)
    receded = clean(water_pre & ~water_post & both)

    out = {
        "vv_threshold_db": thr,
        "ndwi_agreement_iou": round(best[1], 4),
        "common_valid_fraction": round(float(both.mean()), 4),
        "pre_existing_water_km2": round(float(water_pre.sum()) * PX_KM2, 1),
        "post_water_km2": round(float(water_post.sum()) * PX_KM2, 1),
        "new_inundation_km2": round(float(new.sum()) * PX_KM2, 1),
        "receded_km2": round(float(receded.sum()) * PX_KM2, 1),
        "net_increase_km2": round((float(water_post.sum()) - float(water_pre.sum())) * PX_KM2, 1),
        "study_area_km2": round(width * height * PX_KM2, 1),
        "new_share_of_study_area": round(float(new.sum()) / (width * height), 4),
        "new_share_of_post_water": round(float(new.sum()) / max(float(water_post.sum()), 1), 4),
        "pre_db_median": round(float(np.nanmedian(pre_db)), 2),
        "post_db_median": round(float(np.nanmedian(post_db)), 2),
        "pre_db_p05": round(float(np.nanpercentile(pre_db, 5)), 2),
        "post_db_p05": round(float(np.nanpercentile(post_db, 5)), 2),
    }
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    np.savez_compressed(OUT_NPZ, pre_db=pre_db, water_pre=water_pre, water_post=water_post,
                        new=new, receded=receded, valid=both, grid=np.array(grid),
                        shape=np.array([height, width]))
    print(json.dumps(out, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
