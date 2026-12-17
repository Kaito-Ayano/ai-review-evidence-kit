"""Train the dual-temporal U-Net baseline.

Usage (from the 数据集 folder):
    set PYTHONPATH=[PROJECT_ROOT]\\pylibs313
    python code\\train.py

Outputs:
    weights/unet_best.pt        best checkpoint by validation Dice
    metrics/channel_stats.json  per-channel mean/std of the training split
    metrics/train_log.json      epoch-level loss and validation metrics
    figures/training_curves.png
"""
from __future__ import annotations

import json
import os
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn
from torch.utils.data import Dataset, DataLoader

sys.path.insert(0, str(Path(__file__).parent))
import common as C
from unet import UNet, count_parameters

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEED = 2026
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
SMALL = DEVICE == "cpu"          # CPU fallback: lighter model, fewer epochs
EPOCHS = int(os.getenv("UNET_EPOCHS", "30" if not SMALL else "14"))
BATCH = int(os.getenv("UNET_BATCH", "16" if not SMALL else "8"))
BASE = int(os.getenv("UNET_BASE", "32" if not SMALL else "24"))

if DEVICE == "cpu":
    torch.set_num_threads(max(1, (os.cpu_count() or 4) - 2))
LR = 1e-3


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class FloodDataset(Dataset):
    def __init__(self, ids: list[int], stats: dict, augment: bool = False):
        self.ids = ids
        self.augment = augment
        self.mean = np.array(stats["mean"], dtype=np.float32)[None, :, None, None]
        self.std = np.array(stats["std"], dtype=np.float32)[None, :, None, None]
        self.x = np.stack([C.read_patch(i) for i in ids]).astype(np.float32)
        self.y = np.stack([C.read_label(i) for i in ids]).astype(np.float32)[:, None]

    def __len__(self) -> int:
        return len(self.ids)

    def __getitem__(self, idx: int):
        x = torch.from_numpy((self.x[idx] - self.mean[0]) / self.std[0])
        y = torch.from_numpy(self.y[idx])
        if self.augment:
            k = random.randint(0, 3)
            if k:
                x = torch.rot90(x, k, dims=(1, 2))
                y = torch.rot90(y, k, dims=(1, 2))
            if random.random() < 0.5:
                x = torch.flip(x, dims=(2,))
                y = torch.flip(y, dims=(2,))
            if random.random() < 0.5:
                x = torch.flip(x, dims=(1,))
                y = torch.flip(y, dims=(1,))
        return x, y


def dice_loss(logits: torch.Tensor, target: torch.Tensor, eps: float = 1e-6) -> torch.Tensor:
    prob = torch.sigmoid(logits)
    num = 2 * (prob * target).sum(dim=(1, 2, 3))
    den = prob.sum(dim=(1, 2, 3)) + target.sum(dim=(1, 2, 3)) + eps
    return 1 - (num / den).mean()


def evaluate(model: nn.Module, loader: DataLoader) -> dict:
    model.eval()
    tp = fp = fn = 0
    dice_sum = 0.0
    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(DEVICE), y.to(DEVICE)
            with torch.autocast(device_type=DEVICE, enabled=(DEVICE == "cuda")):
                logits = model(x)
            pred = (torch.sigmoid(logits) > 0.5).float()
            tp += float((pred * y).sum())
            fp += float((pred * (1 - y)).sum())
            fn += float(((1 - pred) * y).sum())
            dice_sum += float((2 * (pred * y).sum() / (pred.sum() + y.sum() + 1e-6)).item())
    iou = tp / max(tp + fp + fn, 1)
    dice = 2 * tp / max(2 * tp + fp + fn, 1)
    return {"iou": iou, "dice": dice, "mean_dice": dice_sum / max(len(loader), 1)}


def main() -> None:
    set_seed(SEED)
    print(f"device: {DEVICE}")
    if DEVICE == "cuda":
        print(f"gpu: {torch.cuda.get_device_name(0)} | {torch.cuda.get_device_properties(0).total_memory/1e9:.1f} GB")

    split = C.get_split(seed=SEED)
    print({k: len(v) for k, v in split.items()})

    stats_path = C.METRIC_DIR / "channel_stats.json"
    stats = C.compute_channel_stats(split["train"], stats_path)
    print("channel mean:", np.round(stats["mean"], 2), "std:", np.round(stats["std"], 2))

    train_ds = FloodDataset(split["train"], stats, augment=True)
    val_ds = FloodDataset(split["val"], stats, augment=False)
    train_loader = DataLoader(train_ds, batch_size=BATCH, shuffle=True, num_workers=0, drop_last=True)
    val_loader = DataLoader(val_ds, batch_size=BATCH, shuffle=False, num_workers=0)

    model = UNet(in_channels=C.N_CHANNELS, base=BASE, depth=4).to(DEVICE)
    print(f"parameters: {count_parameters(model):,}")
    optimiser = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimiser, T_max=EPOCHS)
    scaler = torch.amp.GradScaler(enabled=(DEVICE == "cuda"))
    bce = nn.BCEWithLogitsLoss()

    best_dice, best_epoch = -1.0, -1
    log = {"config": {"epochs": EPOCHS, "batch": BATCH, "lr": LR, "device": DEVICE,
                      "train": len(split["train"]), "val": len(split["val"]), "test": len(split["test"])},
           "epochs": []}
    t0 = time.time()
    for epoch in range(1, EPOCHS + 1):
        model.train()
        losses = []
        for x, y in train_loader:
            x, y = x.to(DEVICE, non_blocking=True), y.to(DEVICE, non_blocking=True)
            optimiser.zero_grad(set_to_none=True)
            with torch.autocast(device_type=DEVICE, enabled=(DEVICE == "cuda")):
                logits = model(x)
                loss = 0.5 * bce(logits, y) + 0.5 * dice_loss(logits, y)
            scaler.scale(loss).backward()
            scaler.step(optimiser)
            scaler.update()
            losses.append(float(loss.item()))
        scheduler.step()
        val = evaluate(model, val_loader)
        row = {"epoch": epoch, "train_loss": float(np.mean(losses)), **val,
               "lr": scheduler.get_last_lr()[0], "elapsed_s": round(time.time() - t0, 1)}
        log["epochs"].append(row)
        flag = ""
        if val["dice"] > best_dice:
            best_dice, best_epoch = val["dice"], epoch
            torch.save({"model": model.state_dict(), "stats": stats, "epoch": epoch,
                        "val": val, "args": {"base": BASE, "depth": 4, "in_channels": C.N_CHANNELS}},
                       C.WEIGHT_DIR / "unet_best.pt")
            flag = " * saved"
        print(f"epoch {epoch:02d}/{EPOCHS} loss={row['train_loss']:.4f} val_dice={val['dice']:.4f} "
              f"val_iou={val['iou']:.4f}{flag} ({row['elapsed_s']:.1f}s)")

    log["best_epoch"] = best_epoch
    log["best_val_dice"] = best_dice
    (C.METRIC_DIR / "train_log.json").write_text(json.dumps(log, indent=2))

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    ep = [r["epoch"] for r in log["epochs"]]
    axes[0].plot(ep, [r["train_loss"] for r in log["epochs"]], color="#3182bd")
    axes[0].set_title("Training loss"); axes[0].set_xlabel("Epoch"); axes[0].grid(alpha=.25)
    axes[1].plot(ep, [r["dice"] for r in log["epochs"]], label="val Dice", color="#31a354")
    axes[1].plot(ep, [r["iou"] for r in log["epochs"]], label="val IoU", color="#e6550d")
    axes[1].set_title("Validation metrics"); axes[1].set_xlabel("Epoch"); axes[1].legend(); axes[1].grid(alpha=.25)
    fig.tight_layout(); fig.savefig(C.FIGURE_DIR / "training_curves.png", dpi=150); plt.close(fig)
    print(f"done in {time.time()-t0:.1f}s | best epoch {best_epoch} | val Dice {best_dice:.4f}")


if __name__ == "__main__":
    main()
