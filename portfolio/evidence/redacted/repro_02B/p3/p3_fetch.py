"""Fetch Sentinel-2 / Sentinel-1 assets for the Hengzhou (Problem 3) case study.

Only public, unauthenticated endpoints are used:
  * Sentinel-2 L2A COGs from the Element 84 earth-search STAC API (AWS Open Data)
  * Sentinel-1 RTC COGs from the Microsoft Planetary Computer, signed with an
    anonymous SAS token

Downloads are resumable: a ``.part`` file is kept until the transfer completes,
so an interrupted run can be resumed by re-running the same command.

Usage:
    python p3_fetch.py s2                 # four selected S2 items, five assets each
    python p3_fetch.py s1 <signed-url> <dest-name>
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import urllib.request

BASE = pathlib.Path(r"[PROJECT_ROOT]\02_原始数据\P3_Hengzhou")
STAC = BASE / "stac"
S2_DIR = BASE / "S2"
S1_DIR = BASE / "S1"
MANIFEST = BASE / "fetch_manifest.json"

S2_ASSETS = ["blue", "green", "red", "nir", "scl"]


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


def download(url: str, dest: pathlib.Path, expected: int | None = None) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    if dest.exists() and expected and dest.stat().st_size == expected:
        return {"path": str(dest), "bytes": dest.stat().st_size, "skipped": True}
    start = part.stat().st_size if part.exists() else 0
    req = urllib.request.Request(url)
    if start:
        req.add_header("Range", f"bytes={start}-")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=60) as resp, open(part, "ab") as fh:
        total = expected or int(resp.headers.get("Content-Length", 0)) + start
        done = start
        last = 0.0
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)
            done += len(chunk)
            if time.time() - last > 5:
                rate = (done - start) / max(time.time() - t0, 1e-6) / 1e6
                print(f"    {dest.name}: {human(done)} / {human(total)}  {rate:.2f} MB/s", flush=True)
                last = time.time()
    part.replace(dest)
    return {"path": str(dest), "bytes": dest.stat().st_size, "skipped": False}


def fetch_s2() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    manifest.setdefault("s2", {})
    for item_path in sorted(STAC.glob("S2*.json")):
        item = json.loads(item_path.read_text(encoding="utf-8"))
        item_id = item["id"]
        for asset in S2_ASSETS:
            href = item["assets"][asset]["href"]
            expected = item["assets"][asset].get("file:size")
            dest = S2_DIR / item_id / f"{asset}.tif"
            print(f"{item_id} [{asset}] {human(expected or 0)}", flush=True)
            info = download(href, dest, expected)
            info["source"] = href
            info["asset"] = asset
            manifest["s2"].setdefault(item_id, {"datetime": item["properties"]["datetime"], "assets": {}})
            manifest["s2"][item_id]["assets"][asset] = info
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


def fetch_s1(url: str, name: str) -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    manifest.setdefault("s1", {})
    dest = S1_DIR / f"{name}.tif"
    print(f"S1 {name}", flush=True)
    info = download(url, dest)
    info["source"] = url.split("?")[0]
    manifest["s1"][name] = info
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    if sys.argv[1] == "s2":
        raise SystemExit(fetch_s2())
    if sys.argv[1] == "s1" and len(sys.argv) == 4:
        raise SystemExit(fetch_s1(sys.argv[2], sys.argv[3]))
    raise SystemExit(__doc__)
