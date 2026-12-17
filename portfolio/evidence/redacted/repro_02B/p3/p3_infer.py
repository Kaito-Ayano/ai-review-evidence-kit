"""Apply the dual-temporal U-Net trained on Attachment 1 to Hengzhou (Problem 3).

Chips of 256 x 256 at 10 m are read from the cached stack, normalised with the
training-split channel statistics and passed through the network in batches.
Predictions are mosaicked, cleaned (components < 15 px removed) and compared with
the NDWI change layer.

Outputs: cache/p3_prediction.npz and metrics/p3_metrics.json.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import torch
from scipy import ndimage

ASSET = pathlib.Path(r"[PROJECT_ROOT]\03_ProblemA_研究")
sys.path.insert(0, str(ASSET / "code"))
import common  # noqa: E402
from unet import UNet  # noqa: E402

CACHE = ASSET / "p3" / "cache"
STACK = CACHE / "hengzhou_stack.npz"
OUT_NPZ = CACHE / "p3_prediction.npz"
OUT_JSON = common.METRIC_DIR / "p3_metrics.json"

PATCH = 256
BATCH = 8
MIN_COMP = 15
PX_KM2 = 100.0 / 1e6


def load_model() -> UNet:
    model = UNet(in_channels=5, base=24)
    ckpt = torch.load(common.WEIGHT_DIR / "unet_best.pt", map_location="cpu")
    state = ckpt["model"] if isinstance(ckpt, dict) and "model" in ckpt else ckpt
    model.load_state_dict(state)
    model.eval()
    return model


def main() -> int:
    data = np.load(STACK)
    b02, b03, b04, b08 = (data[k].astype(np.float32) for k in ("pre_b02", "pre_b03", "pre_b04", "pre_b08"))
    sar = data["sar8"].astype(np.float32)
    pre_valid = data["pre_valid"]
    post_valid = data["post_valid"]
    pre_ndwi = data["pre_ndwi"]
    height, width = b02.shape

    stats = common.load_channel_stats()
    mean = np.array(stats["mean"], dtype=np.float32)[:, None, None]
    std = np.array(stats["std"], dtype=np.float32)[:, None, None]

    pad_h = (PATCH - height % PATCH) % PATCH
    pad_w = (PATCH - width % PATCH) % PATCH
    def pad(a):
        return np.pad(a, ((0, pad_h), (0, pad_w)), mode="reflect")
    b02, b03, b04, b08, sar = map(pad, (b02, b03, b04, b08, sar))
    pre_valid = np.pad(pre_valid, ((0, pad_h), (0, pad_w)), mode="constant", constant_values=False)
    H, W = b02.shape

    stack = np.stack([b02, b03, b04, b08, sar], axis=0)
    stack = (stack - mean) / std

    model = load_model()
    prob = np.zeros((H, W), np.float32)
    tiles = [(r, c) for r in range(0, H, PATCH) for c in range(0, W, PATCH)]
    print(f"{len(tiles)} chips of {PATCH}px", flush=True)

    with torch.no_grad():
        for i in range(0, len(tiles), BATCH):
            batch = []
            for r, c in tiles[i:i + BATCH]:
                batch.append(stack[:, r:r + PATCH, c:c + PATCH])
            x = torch.from_numpy(np.stack(batch)).float()
            logits = model(x)
            p = torch.sigmoid(logits).numpy()[:, 0]
            for j, (r, c) in enumerate(tiles[i:i + BATCH]):
                prob[r:r + PATCH, c:c + PATCH] = p[j]
            if (i // BATCH) % 10 == 0:
                print(f"  {i + len(batch)}/{len(tiles)}", flush=True)

    prob = prob[:height, :width]
    pre_valid = pre_valid[:height, :width]

    raw = prob > 0.5
    clean = np.zeros_like(raw)
    lbl, n = ndimage.label(raw)
    sizes = ndimage.sum(raw, lbl, range(1, n + 1))
    keep = np.isin(lbl, np.where(sizes >= MIN_COMP)[0] + 1)
    clean = keep & raw

    # Restrict area accounting to pixels where the pre-event optical stack is cloud-free.
    domain = pre_valid
    water_pre = np.isfinite(pre_ndwi) & (pre_ndwi > 0) & pre_valid
    new_pred = clean & domain & ~water_pre
    new_ndwi = data["new_water_ndwi"]

    px = 100.0 / 1e6
    res = {
        "n_chips": len(tiles),
        "patch_px": PATCH,
        "study_area_km2": round(float(domain.sum() * px), 2),
        "study_area_total_km2": round(float(height * width * px), 2),
        "cloud_free_fraction": round(float(domain.mean()), 4),
        "pre_water_km2": round(float(water_pre.sum() * px), 2),
        "pred_new_km2": round(float(new_pred.sum() * px), 2),
        "ndwi_new_km2": round(float((new_ndwi & domain).sum() * px), 2),
        "pred_ratio_of_study_area": round(float(new_pred.sum() / max(domain.sum(), 1)), 4),
        "ndwi_ratio_of_study_area": round(float((new_ndwi & domain).sum() / max(domain.sum(), 1)), 4),
        "pred_over_ndwi": round(float(new_pred.sum() / max((new_ndwi & domain).sum(), 1)), 3),
        "prob_mean_where_pred": round(float(prob[new_pred].mean()), 4) if new_pred.any() else 0.0,
        "sar_db_mean": round(float(np.nanmean(data["sar_db"])), 3),
        "sar_db_sd": round(float(np.nanstd(data["sar_db"])), 3),
    }
    OUT_JSON.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    np.savez_compressed(
        OUT_NPZ,
        prob=prob.astype(np.float16),
        mask=clean,
        new_pred=new_pred,
        domain=domain,
        water_pre=water_pre,
        new_ndwi=new_ndwi & domain,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    print(f"saved {OUT_NPZ} and {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
