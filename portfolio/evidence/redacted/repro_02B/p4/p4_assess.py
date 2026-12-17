"""Problem 4: composite flood-exposure assessment on a 3 km grid over Hengzhou.

Indicators: newly inundated area and share, population exposed, built-up surface exposed,
road length inundated, terrain (mean elevation, low-lying share), mapped critical facilities.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject, transform as warp_transform, transform_bounds
from rasterio.windows import from_bounds
from scipy.ndimage import binary_dilation

ROOT = pathlib.Path(r"[PROJECT_ROOT]")
BASE = ROOT / "02_原始数据" / "P3_Hengzhou"
P3C = ROOT / "03_ProblemA_研究" / "p3" / "cache"
CACHE = ROOT / "03_ProblemA_研究" / "p4" / "cache"
OUT = ROOT / "03_ProblemA_研究" / "metrics"
OUT.mkdir(parents=True, exist_ok=True)

CELL = 3000.0
GHSL = BASE / "ghsl" / "GHS_BUILT_S_E2020_GLOBE_R2023A_4326_30ss_V1_0_R7_C29.tif"


def load_npz(name, key):
    d = np.load(CACHE / name, allow_pickle=True)
    return d[key]


def main() -> int:
    ch = np.load(P3C / "sar_change.npz", allow_pickle=True)
    new = ch["new"]
    valid = ch["valid"]
    gx, gy, res = [float(v) for v in ch["grid"]]
    ny, nx = new.shape

    pop_d = np.load(CACHE / "pop1km.npz", allow_pickle=True)
    pop, pop_tf = np.clip(pop_d["pop"], 0, None), pop_d["transform"]
    dem_d = np.load(CACHE / "dem30.npz", allow_pickle=True)
    dem, dem_tf = dem_d["dem"], dem_d["transform"]

    # ---- 3 km grid ----
    ncols = int(np.ceil((nx * res) / CELL))
    nrows = int(np.ceil((ny * res) / CELL))
    xs = gx + np.arange(ncols + 1) * CELL
    ys = gy - np.arange(nrows + 1) * CELL
    cell_rows = min(nrows, int(np.floor(ny * res / CELL)))
    cell_cols = min(ncols, int(np.floor(nx * res / CELL)))

    flood_frac_cell = np.zeros((cell_rows, cell_cols), np.float32)
    valid_frac_cell = np.zeros((cell_rows, cell_cols), np.float32)
    k = int(CELL / res)
    for r in range(cell_rows):
        for c in range(cell_cols):
            sl = (slice(r * k, (r + 1) * k), slice(c * k, (c + 1) * k))
            flood_frac_cell[r, c] = new[sl].mean()
            valid_frac_cell[r, c] = valid[sl].mean()

    # ---- flood fraction on the 1 km WorldPop grid ----
    dst = np.full(pop.shape, np.nan, np.float32)
    reproject(new.astype(np.float32), dst, src_transform=rasterio.Affine(res, 0, gx, 0, -res, gy),
              src_crs="EPSG:32649", dst_transform=rasterio.Affine(*pop_tf), dst_crs="EPSG:4326",
              resampling=Resampling.average, num_threads=2)
    pop_exp = np.where(np.isfinite(dst), pop * np.nan_to_num(dst), 0.0).astype(np.float64)

    # ---- flood fraction on the GHSL 1 km grid ----
    with rasterio.open(GHSL) as ds:
        win = from_bounds(109.08, 22.55, 109.50, 22.92, ds.transform)
        gh = ds.read(1, window=win).astype(np.float32)
        gh_tf = ds.window_transform(win)
        gh_crs = str(ds.crs)
    dstg = np.full(gh.shape, np.nan, np.float32)
    reproject(new.astype(np.float32), dstg,
              src_transform=rasterio.Affine(res, 0, gx, 0, -res, gy),
              src_crs="EPSG:32649", dst_transform=gh_tf, dst_crs=gh_crs,
              resampling=Resampling.average, num_threads=2)
    built_exp = np.where(np.isfinite(dstg), gh * np.nan_to_num(dstg), 0.0).astype(np.float64)

    # ---- aggregate 1 km layers to 3 km cells by pixel-centre lookup ----
    def agg(grid, tf):
        out = np.zeros((cell_rows, cell_cols), np.float64)
        h, w = grid.shape
        ii, jj = np.mgrid[0:h, 0:w]
        lon = tf.c + (jj + 0.5) * tf.a
        lat = tf.f + (ii + 0.5) * tf.e
        x, y = to_utm(lon, lat)
        c = ((np.asarray(x) - gx) // CELL).astype(int)
        r = ((gy - np.asarray(y)) // CELL).astype(int)
        ok = (r >= 0) & (r < cell_rows) & (c >= 0) & (c < cell_cols)
        np.add.at(out, (r[ok], c[ok]), np.asarray(grid).ravel()[ok])
        return out

    def to_utm(lon, lat):
        x, y = warp_transform("EPSG:4326", "EPSG:32649",
                              np.atleast_1d(lon).ravel(), np.atleast_1d(lat).ravel())
        return np.asarray(x), np.asarray(y)
    pop_tot_cell = agg(pop, rasterio.Affine(*pop_tf))
    pop_exp_cell = agg(pop_exp, rasterio.Affine(*pop_tf))
    built_cell = agg(gh, gh_tf)
    built_exp_cell = agg(built_exp, gh_tf)

    # ---- terrain ----
    elev_mean = np.full((cell_rows, cell_cols), np.nan)
    elev_min = np.full((cell_rows, cell_cols), np.nan)
    dem_aff = rasterio.Affine(*dem_tf)
    for r in range(cell_rows):
        for c in range(cell_cols):
            b = transform_bounds("EPSG:32649", "EPSG:4326",
                                 xs[c], ys[r + 1], xs[c + 1], ys[r])
            win = from_bounds(*b, dem_aff).round_offsets().round_lengths()
            a = dem[win.row_off:win.row_off + win.height, win.col_off:win.col_off + win.width]
            if a.size:
                elev_mean[r, c] = float(a.mean())
                elev_min[r, c] = float(a.min())
    low_share = np.where(np.isfinite(elev_mean), np.clip((60.0 - elev_mean) / 30.0, 0, 1), 0)

    # ---- roads ----
    roads = json.loads((BASE / "osm" / "roads.json").read_text(encoding="utf-8"))
    seen, uniq = set(), []
    for w in roads:
        key = (w["class"], tuple(w["coords"][0]), tuple(w["coords"][-1]), len(w["coords"]))
        if key not in seen:
            seen.add(key)
            uniq.append(w)
    roads = uniq
    near = binary_dilation(new, iterations=20)
    road_len = np.zeros((cell_rows, cell_cols), np.float64)
    road_flood = np.zeros((cell_rows, cell_cols), np.float64)
    road_near = np.zeros((cell_rows, cell_cols), np.float64)
    for w in roads:
        lons = [c[0] for c in w["coords"]]
        lats = [c[1] for c in w["coords"]]
        xx, yy = to_utm(lons, lats)
        pts = np.column_stack([xx, yy])
        if len(pts) < 2:
            continue
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        total = cum[-1]
        if total <= 0:
            continue
        sample = np.arange(0, total, 30.0)
        x = np.interp(sample, cum, pts[:, 0])
        y = np.interp(sample, cum, pts[:, 1])
        c = ((x - gx) // CELL).astype(int)
        r = ((gy - y) // CELL).astype(int)
        ok = (r >= 0) & (r < cell_rows) & (c >= 0) & (c < cell_cols)
        np.add.at(road_len, (r[ok], c[ok]), 30.0 / 1000.0)
        px = ((x - gx) // res).astype(int)
        py = ((gy - y) // res).astype(int)
        okp = ok & (py >= 0) & (py < ny) & (px >= 0) & (px < nx)
        f = new[py[okp], px[okp]]
        np.add.at(road_flood, (r[okp][f], c[okp][f]), 30.0 / 1000.0)
        fn = near[py[okp], px[okp]]
        np.add.at(road_near, (r[okp][fn], c[okp][fn]), 30.0 / 1000.0)

    # ---- facilities ----
    fac = json.loads((BASE / "osm" / "facilities.json").read_text(encoding="utf-8"))
    fac_cell = [(int((to_utm(f["lon"], f["lat"])[0][0] - gx) // CELL),
                 int((gy - to_utm(f["lon"], f["lat"])[1][0]) // CELL), f) for f in fac]
    fac_count = np.zeros((cell_rows, cell_cols))
    fac_in_flood = np.zeros((cell_rows, cell_cols))
    for c, r, f in fac_cell:
        if 0 <= r < cell_rows and 0 <= c < cell_cols:
            fac_count[r, c] += 1
            fx, fy = to_utm(f["lon"], f["lat"])
            px = int((fx[0] - gx) // res)
            py = int((gy - fy[0]) // res)
            if 0 <= py < ny and 0 <= px < nx and new[py, px]:
                fac_in_flood[r, c] += 1

    # ---- composite exposure ----
    flood_area = flood_frac_cell * (CELL ** 2) / 1e6  # km2
    flood_share = flood_frac_cell * 100.0

    def norm(x, q=95):
        p = np.percentile(x[x > 0], q) if (x > 0).any() else 1.0
        return np.clip(x / max(p, 1e-9), 0, 1)

    w = dict(pop=0.35, built=0.25, road=0.20, share=0.20)
    e_pop = norm(pop_exp_cell)
    e_built = norm(built_exp_cell)
    e_road = norm(road_near)
    e_share = norm(flood_share)
    E = w["pop"] * e_pop + w["built"] * e_built + w["road"] * e_road + w["share"] * e_share
    E = np.where(flood_area > 0, E, 0.0)

    q1, q2, q3 = 0.20, 0.45, 0.70
    level = np.zeros_like(E, int)
    for r in range(cell_rows):
        for c in range(cell_cols):
            if E[r, c] <= 0:
                level[r, c] = 0
            elif E[r, c] <= q1:
                level[r, c] = 1
            elif E[r, c] <= q2:
                level[r, c] = 2
            elif E[r, c] <= q3:
                level[r, c] = 3
            else:
                level[r, c] = 4

    rows = []
    for r in range(cell_rows):
        for c in range(cell_cols):
            if valid_frac_cell[r, c] < 0.2:
                continue
            rows.append(dict(row=r, col=c, cx=float(xs[c] + CELL / 2), cy=float(ys[r] - CELL / 2),
                             flood_km2=round(float(flood_area[r, c]), 4),
                             flood_pct=round(float(flood_share[r, c]), 3),
                             pop=round(float(pop_tot_cell[r, c]), 1),
                             pop_exp=round(float(pop_exp_cell[r, c]), 1),
                             built_m2=round(float(built_cell[r, c]), 0),
                             built_exp_m2=round(float(built_exp_cell[r, c]), 0),
                             road_km=round(float(road_len[r, c]), 3),
                             road_flood_km=round(float(road_flood[r, c]), 3),
                             road_near_km=round(float(road_near[r, c]), 3),
                             elev_mean=round(float(elev_mean[r, c]), 2) if np.isfinite(elev_mean[r, c]) else None,
                             elev_min=round(float(elev_min[r, c]), 2) if np.isfinite(elev_min[r, c]) else None,
                             low_share=round(float(low_share[r, c]), 3),
                             facilities=int(fac_count[r, c]),
                             fac_flood=int(fac_in_flood[r, c]),
                             E=round(float(E[r, c]), 4), level=int(level[r, c])))

    import csv
    keys = list(rows[0].keys())
    with open(OUT / "p4_cells.csv", "w", newline="", encoding="utf-8") as fh:
        wri = csv.DictWriter(fh, fieldnames=keys)
        wri.writeheader()
        wri.writerows(rows)

    tot = dict(cells=len(rows),
               flood_km2=round(float(flood_area.sum()), 3),
               pop_total=round(float(pop_tot_cell.sum()), 0),
               pop_exposed=round(float(pop_exp_cell.sum()), 0),
               built_total_m2=round(float(built_cell.sum()), 0),
               built_exposed_m2=round(float(built_exp_cell.sum()), 0),
               road_total_km=round(float(road_len.sum()), 2),
               road_flood_km=round(float(road_flood.sum()), 2),
               road_near_km=round(float(road_near.sum()), 2),
               flood_cov_pct=round(float(flood_area.sum()) / (float(new.sum()) * 100 / 1e6) * 100, 2),
               facilities=int(fac_count.sum()),
               facilities_flooded=int(fac_in_flood.sum()),
               exposed_cells=int((E > 0).sum()),
               roads_unique=len(roads),
               levels={str(i): int((level == i).sum()) for i in range(5)},
               E_quantiles=[round(float(q), 4) for q in (q1, q2, q3)],
               top_cells=sorted(rows, key=lambda d: -d["E"])[:10])
    p = OUT / "p4_summary.json"
    p.write_text(json.dumps(tot, ensure_ascii=False, indent=1), encoding="utf-8")
    np.savez_compressed(CACHE / "p4_grid.npz", E=E, level=level, flood_area=flood_area,
                        flood_share=flood_share, pop_exp=pop_exp_cell, built_exp=built_exp_cell,
                        road_flood=road_flood, road_len=road_len, elev_mean=elev_mean,
                        xs=xs[:cell_cols + 1], ys=ys[:cell_rows + 1])
    print(json.dumps({k: v for k, v in tot.items() if k != "top_cells"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

