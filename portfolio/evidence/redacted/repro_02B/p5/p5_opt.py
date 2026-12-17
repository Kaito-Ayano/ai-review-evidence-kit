"""Problem 5: shelter siting and evacuation allocation (MILP with soft coverage).

Demand: population exposed per 3 km cell (P4/P3).
Supply: non-flooded settlement pixels (>=300 residents, >=60 m elevation), spaced >=2.5 km.
Capacity assumed per shelter; walking distance straight-line; uncovered demand penalised.
"""
from __future__ import annotations

import csv
import json
import pathlib

import numpy as np
import rasterio
from rasterio.warp import transform as warp_transform
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix

ROOT = pathlib.Path(r"[PROJECT_ROOT]")
CACHE = ROOT / "03_ProblemA_研究" / "p4" / "cache"
MET = ROOT / "03_ProblemA_研究" / "metrics"


def main() -> int:
    ch = np.load(ROOT / "03_ProblemA_研究" / "p3" / "cache" / "sar_change.npz", allow_pickle=True)
    gx, gy, res = [float(v) for v in ch["grid"]]

    pop_d = np.load(CACHE / "pop1km.npz", allow_pickle=True)
    pop, pop_tf = np.clip(pop_d["pop"], 0, None), rasterio.Affine(*pop_d["transform"])
    dem_d = np.load(CACHE / "dem30.npz", allow_pickle=True)
    dem, dem_tf = dem_d["dem"], rasterio.Affine(*dem_d["transform"])

    rows = list(csv.DictReader(open(MET / "p4_cells.csv", encoding="utf-8")))
    demand = [(float(r["cx"]), float(r["cy"]), float(r["pop_exp"]), int(r["row"]), int(r["col"]))
              for r in rows if float(r["pop_exp"]) > 0]
    D = np.array([d[2] for d in demand])
    print(f"demand cells {len(demand)} persons {D.sum():.0f}", flush=True)

    h, w = pop.shape
    ii, jj = np.mgrid[0:h, 0:w]
    lon = pop_tf.c + (jj + 0.5) * pop_tf.a
    lat = pop_tf.f + (ii + 0.5) * pop_tf.e
    x, y = warp_transform("EPSG:4326", "EPSG:32649", lon.ravel(), lat.ravel())
    x, y = np.asarray(x), np.asarray(y)

    col = np.clip(((lon.ravel() - dem_tf.c) / dem_tf.a).astype(int), 0, dem.shape[1] - 1)
    row = np.clip(((lat.ravel() - dem_tf.f) / dem_tf.e).astype(int), 0, dem.shape[0] - 1)
    elev = dem[row, col]
    popf = pop.ravel()

    from rasterio.warp import reproject, Resampling
    dst = np.full(pop.shape, np.nan, np.float32)
    reproject(ch["new"].astype(np.float32), dst,
              src_transform=rasterio.Affine(res, 0, gx, 0, -res, gy), src_crs="EPSG:32649",
              dst_transform=pop_tf, dst_crs="EPSG:4326", resampling=Resampling.average)
    ffrac = np.nan_to_num(dst).ravel()

    ok = (popf >= 300) & (elev >= 60) & (ffrac <= 0.0)
    idx = np.where(ok)[0]
    idx = idx[np.argsort(-popf[idx])]
    chosen = []
    for i in idx:
        if all((x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2 > 2500 ** 2 for j in chosen):
            chosen.append(int(i))
        if len(chosen) >= 40:
            break
    S = np.column_stack([x[chosen], y[chosen]])
    cap_pop = popf[chosen]
    print(f"candidates {len(chosen)} pop {cap_pop.min():.0f}-{cap_pop.max():.0f}", flush=True)

    dem_xy = np.array([[d[0], d[1]] for d in demand])
    dist = np.sqrt(((dem_xy[:, None, :] - S[None, :, :]) ** 2).sum(-1)) / 1000.0

    def solve(capacity: float, dmax: float, kmax: int | None = None):
        n, m = len(D), len(chosen)
        nv = n * m + m + n
        c = np.zeros(nv)
        c[:n * m] = (D[:, None] * dist).ravel() * 1e-3      # thousand person-km
        c[n * m:n * m + m] = 500.0                          # fixed cost per shelter
        c[n * m + m:] = 1e5 * D                             # uncovered penalty per person
        A = lil_matrix((n + m + (1 if kmax else 0), nv))
        for i in range(n):
            A[i, i * m:(i + 1) * m] = 1.0
            A[i, n * m + m + i] = 1.0
        for j in range(m):
            A[n + j, np.arange(j, n * m, m)] = D
            A[n + j, n * m + j] = -capacity
        lb = np.r_[np.ones(n), np.full(m, -np.inf)]
        ub = np.r_[np.ones(n), np.zeros(m)]
        if kmax:
            A[n + m, n * m:n * m + m] = 1.0
            lb = np.r_[lb, -np.inf]
            ub = np.r_[ub, kmax]
        bounds = Bounds(np.zeros(nv), np.ones(nv))
        integ = np.r_[np.zeros(n * m), np.ones(m), np.zeros(n)]
        for j in range(m):
            far = dist[:, j] > dmax
            bounds.ub[j:n * m:m][far] = 0.0
        res = milp(c=c, constraints=LinearConstraint(A.tocsr(), lb, ub), bounds=bounds,
                   integrality=integ, options={"time_limit": 120, "mip_rel_gap": 0.01})
        if not res.success:
            return None
        xx = res.x[:n * m].reshape(n, m)
        yy = np.round(res.x[n * m:n * m + m]).astype(int)
        uu = res.x[n * m + m:]
        served = D * xx.sum(1)
        unmet = float((D * uu).sum())
        travelled = float((xx * D[:, None] * dist).sum())
        mean_d = travelled / max(served.sum(), 1)
        used = np.where(yy > 0)[0]
        return dict(capacity=capacity, dmax=dmax, opened=int(yy.sum()), open_ids=used.tolist(),
                    served=float(served.sum()), unmet=unmet, travelled_km=travelled,
                    mean_km=float(mean_d), max_km=float((xx * dist).max()),
                    objective=float(res.fun), xx=xx, yy=yy)

    grid = []
    for k in (4, 6, 8, 10, 12, 15, 20, 25):
        r = solve(1000, 5.0, kmax=k)
        grid.append(dict(k=k, capacity=1000, dmax=5.0, feasible=bool(r),
                         opened=None if r is None else r["opened"],
                         served=None if r is None else round(r["served"], 0),
                         coverage_pct=None if r is None else round(100 * r["served"] / D.sum(), 1),
                         unmet=None if r is None else round(r["unmet"], 0),
                         travelled_km=None if r is None else round(r["travelled_km"], 0),
                         mean_km=None if r is None else round(r["mean_km"], 2)))
        print(grid[-1], flush=True)

    ok_k = [g for g in grid if g["feasible"] and g["coverage_pct"] >= 90.0]
    kbest = min(g["k"] for g in ok_k) if ok_k else 25
    best = solve(1000, 5.0, kmax=kbest)
    assert best is not None
    dmax_sens = []
    for d in (4.0, 5.0, 6.0):
        rr = solve(1000, d, kmax=kbest)
        dmax_sens.append(dict(dmax=d, coverage_pct=None if rr is None else round(100 * rr["served"] / D.sum(), 1),
                              unmet=None if rr is None else round(rr["unmet"], 0),
                              travelled_km=None if rr is None else round(rr["travelled_km"], 0)))
        print("dmax", d, dmax_sens[-1], flush=True)

    nearest = dist.argmin(1)
    base_km = float((D * dist[np.arange(len(D)), nearest]).sum())

    summary = dict(
        demand_persons=round(float(D.sum()), 0), demand_cells=len(D),
        candidates=len(chosen), candidate_min_pop=round(float(cap_pop.min()), 0),
        capacity_assumed=best["capacity"], dmax_km=best["dmax"], k_budget=kbest,
        opened=best["opened"], served=round(best["served"], 0), unmet=round(best["unmet"], 0),
        coverage_pct=round(100 * best["served"] / D.sum(), 1),
        travelled_km=round(best["travelled_km"], 0), mean_km=round(best["mean_km"], 2),
        max_km=round(best["max_km"], 2),
        opened_ids=best["open_ids"],
        opened_coords=[[round(float(S[j, 0]), 0), round(float(S[j, 1]), 0)] for j in best["open_ids"]],
        baseline_all_open_km=round(base_km, 0), baseline_mean_km=round(base_km / D.sum(), 2),
        grid=grid, dmax_sensitivity=dmax_sens,
    )
    (MET / "p5_results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    alloc = []
    for i, d in enumerate(demand):
        j = int(best["xx"][i].argmax())
        if best["xx"][i, j] > 1e-6:
            alloc.append(dict(cell_row=d[3], cell_col=d[4], demand=round(float(D[i]), 1),
                              shelter=j, dist_km=round(float(dist[i, j]), 2),
                              share=round(float(best["xx"][i, j]), 3)))
    with open(MET / "p5_allocation.csv", "w", newline="", encoding="utf-8") as fh:
        wri = csv.DictWriter(fh, fieldnames=list(alloc[0].keys()))
        wri.writeheader()
        wri.writerows(alloc)

    np.savez_compressed(CACHE / "p5_plan.npz", S=S, chosen=np.array(chosen), xx=best["xx"],
                        yy=best["yy"], dist=dist, demand=D, dem_xy=dem_xy)
    print(json.dumps({k: v for k, v in summary.items() if k != "grid"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
