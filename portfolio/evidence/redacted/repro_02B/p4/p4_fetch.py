"""Problem 4 data acquisition: WorldPop 1 km, Copernicus DEM 30 m, OSM facilities/roads/buildings.

Only public endpoints. OSM is fetched from the main API in six sub-boxes because the
Overpass mirrors were unavailable (502/timeout) at the time of writing.
"""
from __future__ import annotations

import json
import pathlib
import time
import urllib.request
import xml.etree.ElementTree as ET

import numpy as np
import rasterio
from rasterio.windows import from_bounds

BASE = pathlib.Path(r"[PROJECT_ROOT]\02_原始数据\P3_Hengzhou")
POP = BASE / "pop" / "chn_ppp_2020_1km.tif"
OSM = BASE / "osm"
CACHE = pathlib.Path(r"[PROJECT_ROOT]\03_ProblemA_研究\p4\cache")
CACHE.mkdir(parents=True, exist_ok=True)
OSM.mkdir(parents=True, exist_ok=True)

AOI = (109.08, 22.55, 109.50, 22.92)
DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/"
           "Copernicus_DSM_COG_10_N22_00_E109_00_DEM/Copernicus_DSM_COG_10_N22_00_E109_00_DEM.tif")
FAC_AMENITY = {"school", "college", "university", "hospital", "clinic"}
ROAD_CLASSES = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential"}


def read_dem() -> None:
    with rasterio.Env(GDAL_HTTP_UNSAFESSL="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open("/vsicurl/" + DEM_URL) as ds:
            win = from_bounds(*AOI, ds.transform).round_offsets().round_lengths()
            arr = ds.read(1, window=win)
            transform = ds.window_transform(win)
            crs = str(ds.crs)
    np.savez_compressed(CACHE / "dem30.npz", dem=arr.astype(np.float32),
                        transform=np.array(transform)[:6], crs=np.array(crs))
    print(f"DEM {arr.shape} {float(arr.min()):.0f}-{float(arr.max()):.0f} m", flush=True)


def read_pop() -> None:
    with rasterio.open(POP) as ds:
        win = from_bounds(*AOI, ds.transform).round_offsets().round_lengths()
        arr = ds.read(1, window=win)
        transform = ds.window_transform(win)
        crs = str(ds.crs)
    np.savez_compressed(CACHE / "pop1km.npz", pop=arr.astype(np.float32),
                        transform=np.array(transform)[:6], crs=np.array(crs))
    print(f"POP {arr.shape} sum {float(np.nansum(arr)):,.0f}", flush=True)


def tiles(n_lon: int = 3, n_lat: int = 2):
    w, s, e, n = AOI
    dx = (e - w) / n_lon
    dy = (n - s) / n_lat
    for i in range(n_lon):
        for j in range(n_lat):
            yield (w + i * dx, s + j * dy, w + (i + 1) * dx, s + (j + 1) * dy)


def fetch_osm() -> None:
    nodes: dict[int, tuple[float, float]] = {}
    facilities: list[dict] = []
    roads: list[dict] = []
    buildings: list[dict] = []
    for k, box in enumerate(tiles(), 1):
        url = "https://api.openstreetmap.org/api/0.6/map?bbox=" + ",".join(f"{v:.4f}" for v in box)
        req = urllib.request.Request(url, headers={"User-Agent": "apmcm-research/1.0"})
        try:
            raw = urllib.request.urlopen(req, timeout=180).read()
        except Exception as exc:
            print(f"tile {k} failed: {exc}", flush=True)
            time.sleep(5)
            continue
        (OSM / f"tile{k}.osm").write_bytes(raw)
        root = ET.fromstring(raw)
        for nd in root.findall("node"):
            nodes[int(nd.get("id"))] = (float(nd.get("lon")), float(nd.get("lat")))
        for wy in root.findall("way"):
            tags = {t.get("k"): t.get("v") for t in wy.findall("tag")}
            refs = [int(x.get("ref")) for x in wy.findall("nd")]
            coords = [nodes[r] for r in refs if r in nodes]
            if not coords:
                continue
            amenity = tags.get("amenity")
            if amenity in FAC_AMENITY or tags.get("emergency") == "shelter":
                facilities.append({"amenity": amenity or "shelter", "name": tags.get("name", ""),
                                   "lon": float(np.mean([c[0] for c in coords])),
                                   "lat": float(np.mean([c[1] for c in coords]))})
            highway = tags.get("highway")
            if highway in ROAD_CLASSES:
                roads.append({"class": highway, "name": tags.get("name", ""), "coords": coords})
            if "building" in tags:
                buildings.append({"lon": float(np.mean([c[0] for c in coords])),
                                  "lat": float(np.mean([c[1] for c in coords]))})
        print(f"tile {k} {len(raw)/1e6:.1f} MB nodes={len(nodes)} roads={len(roads)} "
              f"facilities={len(facilities)} buildings={len(buildings)}", flush=True)
        time.sleep(1)

    for nd in []:
        pass
    (OSM / "facilities.json").write_text(json.dumps(facilities, ensure_ascii=False, indent=1), encoding="utf-8")
    (OSM / "roads.json").write_text(json.dumps(roads, ensure_ascii=False), encoding="utf-8")
    (OSM / "buildings.json").write_text(json.dumps(buildings, ensure_ascii=False), encoding="utf-8")
    print(f"saved {len(facilities)} facilities, {len(roads)} roads, {len(buildings)} buildings", flush=True)


def main() -> int:
    read_dem()
    read_pop()
    fetch_osm()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
