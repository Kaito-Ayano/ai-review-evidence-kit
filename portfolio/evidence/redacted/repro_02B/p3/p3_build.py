"""Build the Hengzhou (Problem 3) analysis stack from public Sentinel-1/2 COGs.

Reads only the windows covering the study area through GDAL's /vsicurl driver,
so no multi-gigabyte tile downloads are needed. Two Sentinel-1 RTC bursts are
mosaicked to cover the floodplain; the S2 pre-event scene is cloud-masked.

Environment note: the GDAL build bundled with rasterio cannot open its CA bundle
from a path containing Chinese characters, so SSL verification is disabled for
these public, read-only COG reads (GDAL_HTTP_UNSAFESSL=YES).
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import urllib.request

import numpy as np
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

BASE = pathlib.Path(r"[PROJECT_ROOT]\02_原始数据\P3_Hengzhou")
STAC = BASE / "stac"
CACHE = pathlib.Path(r"[PROJECT_ROOT]\03_ProblemA_研究\p3\cache")
CACHE.mkdir(parents=True, exist_ok=True)
OUT = CACHE / "hengzhou_stack.npz"

# Study area: central Hengzhou floodplain, lon/lat bounds (inside MGRS 49QCE/QCF).
AOI_LL = (109.08, 22.55, 109.50, 22.92)
EPSG = 32649

PRE_IDS = ["S2C_T49QCE_20260531T031431_L2A", "S2C_T49QCF_20260531T031431_L2A"]
POST_IDS = ["S2A_T49QCE_20260712T031151_L2A", "S2A_T49QCF_20260712T031151_L2A"]
S2_ASSETS = {"B02": "blue", "B03": "green", "B04": "red", "B08": "nir"}
CLOUD_SCL = {0, 1, 3, 8, 9, 10, 11}
S1_ITEMS = ["S1D_IW_GRDH_1SDV_20260716T104923_20260716T104948_003698_0069DD_rtc",
            "S1D_IW_GRDH_1SDV_20260716T104948_20260716T105013_003698_0069DD_rtc"]


def sas_token(collection: str = "sentinel-1-rtc") -> str:
    url = f"https://planetarycomputer.microsoft.com/api/sas/v1/token/{collection}"
    with urllib.request.urlopen(url, timeout=60) as resp:
        return json.loads(resp.read())["token"]


def target_grid():
    b = transform_bounds("EPSG:4326", f"EPSG:{EPSG}", *AOI_LL)
    x0 = 300000.0
    y1 = np.ceil(b[3] / 10) * 10
    width = int(np.ceil(b[2] / 10) * 10 - x0) // 10
    height = int(np.ceil((y1 - b[1]) / 10) * 10) // 10
    return (x0, y1, 10.0), width, height


def read_s2_date(ids, grid, width, height):
    x0, y1, res = grid
    bands = {k: np.zeros((height, width), np.uint8) for k in S2_ASSETS}
    ndwi = np.full((height, width), np.nan, np.float32)
    valid = np.zeros((height, width), bool)
    for item_id in ids:
        item = json.loads((STAC / f"{item_id}.json").read_text(encoding="utf-8"))
        hrefs = {k: "/vsicurl/" + item["assets"][v]["href"] for k, v in S2_ASSETS.items()}
        hrefs["scl"] = "/vsicurl/" + item["assets"]["scl"]["href"]
        with rasterio.open(hrefs["B02"]) as ref:
            win = from_bounds(x0, y1 - height * res, x0 + width * res, y1, ref.transform)
            win = win.round_offsets().round_lengths()
            win = win.intersection(rasterio.windows.Window(0, 0, ref.width, ref.height))
            if win.width <= 0 or win.height <= 0:
                print(f"  {item_id}: no overlap with study area", flush=True)
                continue
            col0, row0 = int(win.col_off), int(win.row_off)
            w, h = int(win.width), int(win.height)
            # offset of the destination grid inside this tile's pixel grid
            dest_row0 = int(round((ref.transform.f - y1) / res))
            dest_col0 = int(round((x0 - ref.transform.c) / res))
            print(f"  {item_id}: window {w}x{h} at ({col0},{row0}) dest offset ({dest_col0},{dest_row0})", flush=True)
            r_start = max(row0, dest_row0, 0)
            r_end = min(row0 + h, dest_row0 + height, ref.height)
            c_start = max(col0, dest_col0, 0)
            c_end = min(col0 + w, dest_col0 + width, ref.width)
            if r_end <= r_start or c_end <= c_start:
                continue
            src_r0, src_c0 = r_start - row0, c_start - col0
            dst_r0, dst_c0 = r_start - dest_row0, c_start - dest_col0
            hh, ww = r_end - r_start, c_end - c_start
            for k, href in hrefs.items():
                if k == "scl":
                    continue
                with rasterio.open(href) as ds:
                    arr = ds.read(1, window=win)
                sub = arr[src_r0:src_r0 + hh, src_c0:src_c0 + ww]
                bands[k][dst_r0:dst_r0 + hh, dst_c0:dst_c0 + ww] = np.clip(
                    sub / 10000.0 * 255.0, 0, 255).astype(np.uint8)
                if k == "B03":
                    green = np.clip(sub / 10000.0, 0, 2).astype(np.float32)
                if k == "B08":
                    nir = np.clip(sub / 10000.0, 0, 2).astype(np.float32)
                    with np.errstate(invalid="ignore", divide="ignore"):
                        ndwi[dst_r0:dst_r0 + hh, dst_c0:dst_c0 + ww] = (green - nir) / (green + nir + 1e-6)

            # SCL is delivered at 20 m, so it is warped separately onto the 10 m grid.
            from rasterio.warp import reproject, Resampling
            with rasterio.open(hrefs["scl"]) as ds:
                win_s = from_bounds(x0, y1 - height * res, x0 + width * res, y1, ds.transform)
                win_s = win_s.round_offsets().round_lengths()
                win_s = win_s.intersection(rasterio.windows.Window(0, 0, ds.width, ds.height))
                if win_s.width > 0 and win_s.height > 0:
                    scl = ds.read(1, window=win_s)
                    dest = np.zeros((height, width), np.uint8)
                    reproject(
                        source=scl, destination=dest,
                        src_transform=ds.window_transform(win_s), src_crs=ds.crs,
                        dst_transform=rasterio.Affine(res, 0, x0, 0, -res, y1),
                        dst_crs=f"EPSG:{EPSG}", src_nodata=0, dst_nodata=0,
                        resampling=Resampling.nearest,
                    )
                    valid |= ~np.isin(dest, list(CLOUD_SCL))
    return bands, ndwi, valid


def read_s1(grid, width, height):
    from rasterio.warp import reproject, Resampling
    token = sas_token()
    items = json.loads((BASE / "stac_s1.json").read_text(encoding="utf-8"))["features"]
    x0, y1, res = grid
    dst_transform = rasterio.Affine(res, 0, x0, 0, -res, y1)
    mosaic = np.full((height, width), np.nan, np.float32)
    for item in items:
        url = item["assets"]["vv"]["href"] + "?" + token
        with rasterio.open(url) as ds:
            win = from_bounds(x0, y1 - height * res, x0 + width * res, y1, ds.transform)
            win = win.round_offsets().round_lengths()
            arr = ds.read(1, window=win, out_dtype="float32").astype(np.float32)
            if arr.size == 0:
                continue
            win_transform = ds.window_transform(win)
            arr[arr == -32768.0] = np.nan
            dest = np.full((height, width), np.nan, np.float32)
            reproject(
                source=arr, destination=dest,
                src_transform=win_transform, src_crs=ds.crs,
                dst_transform=dst_transform, dst_crs=f"EPSG:{EPSG}",
                src_nodata=np.nan, dst_nodata=np.nan,
                resampling=Resampling.nearest,
            )
            fill = np.isnan(mosaic) & np.isfinite(dest)
            mosaic[fill] = dest[fill]
            print(f"  burst {item['id'][-9:]}: window {arr.shape}, filled {fill.sum()/1e6:.1f} Mpx", flush=True)
    return mosaic


def main() -> int:
    os.environ["GDAL_HTTP_UNSAFESSL"] = "YES"
    grid, width, height = target_grid()
    print(f"grid {grid} {width}x{height} = {width*height/1e6:.1f} Mpx", flush=True)

    with rasterio.Env(GDAL_HTTP_UNSAFESSL="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        print("reading pre-event S2 (2026-05-31)", flush=True)
        pre, pre_ndwi, pre_valid = read_s2_date(PRE_IDS, grid, width, height)
        print("reading post-event S2 (2026-07-12)", flush=True)
        post, post_ndwi, post_valid = read_s2_date(POST_IDS, grid, width, height)
        print("reading post-event S1 RTC (2026-07-16)", flush=True)
        sar_db = read_s1(grid, width, height)

    cloud_pre = float(1 - pre_valid.mean())
    cloud_post = float(1 - post_valid.mean())
    # Sentinel-1 RTC stores linear backscatter, not dB; convert and drop implausible
    # values (the product contains a few corrupted pixels with huge magnitudes).
    sar_db = 10.0 * np.log10(np.clip(sar_db, 1e-6, None))
    sar_db[(sar_db > 30) | (sar_db < -40)] = np.nan
    sar_valid = np.isfinite(sar_db)
    print(f"cloud fraction: pre {cloud_pre:.3f}  post {cloud_post:.3f}  sar valid {sar_valid.mean():.3f}", flush=True)

    m = float(np.nanmean(sar_db[sar_valid]))
    s = float(np.nanstd(sar_db[sar_valid]))
    print(f"SAR dB mean {m:.2f} sd {s:.2f}", flush=True)
    sar8 = np.clip((sar_db - m) / max(s, 1e-6) * 66.84 + 93.04, 0, 255)
    sar8 = np.where(sar_valid, sar8, 0).astype(np.uint8)

    both = pre_valid & post_valid & np.isfinite(pre_ndwi) & np.isfinite(post_ndwi)
    new_water = both & (post_ndwi > 0.0) & (pre_ndwi < 0.0)
    water_pre = pre_valid & np.isfinite(pre_ndwi) & (pre_ndwi > 0.0)
    water_post = post_valid & np.isfinite(post_ndwi) & (post_ndwi > 0.0)

    np.savez_compressed(
        OUT,
        pre_b02=pre["B02"], pre_b03=pre["B03"], pre_b04=pre["B04"], pre_b08=pre["B08"],
        post_ndwi=post_ndwi.astype(np.float32), pre_ndwi=pre_ndwi.astype(np.float32),
        pre_valid=pre_valid, post_valid=post_valid, sar8=sar8, sar_db=sar_db.astype(np.float32),
        new_water_ndwi=new_water, water_pre=water_pre, water_post=water_post,
        grid=np.array(grid), shape=np.array([height, width]),
    )
    px = 100.0 / 1e6
    print(f"pre-existing water {water_pre.sum()*px:.1f} km2")
    print(f"post water {water_post.sum()*px:.1f} km2")
    print(f"NDWI new water {new_water.sum()*px:.1f} km2")
    print(f"study area {width*height*px:.1f} km2")
    print(f"saved {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
