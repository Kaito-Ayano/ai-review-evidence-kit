"""A compact U-Net for 5-channel dual-temporal flood segmentation.

Deliberately small (~1.9 M parameters) so that the whole baseline trains on a
single 8 GB laptop GPU within a few minutes and can be rerun during the
competition. The architecture follows the original U-Net design with two
3x3 convolutions per block, max-pooling downsampling and transposed-convolution
upsampling with skip connections.
"""
from __future__ import annotations

import torch
import torch.nn as nn


class ConvBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, 3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class UNet(nn.Module):
    def __init__(self, in_channels: int = 5, base: int = 32, depth: int = 4):
        super().__init__()
        channels = [base * (2 ** k) for k in range(depth + 1)]

        self.down = nn.ModuleList()
        self.pool = nn.MaxPool2d(2)
        in_ch = in_channels
        for ch in channels[:-1]:
            self.down.append(ConvBlock(in_ch, ch))
            in_ch = ch

        self.bottleneck = ConvBlock(in_ch, channels[-1])

        self.up = nn.ModuleList()
        self.upconv = nn.ModuleList()
        for ch in reversed(channels[:-1]):
            self.upconv.append(nn.ConvTranspose2d(ch * 2, ch, 2, stride=2))
            self.up.append(ConvBlock(ch * 2, ch))

        self.head = nn.Conv2d(channels[0], 1, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        skips = []
        for block in self.down:
            x = block(x)
            skips.append(x)
            x = self.pool(x)
        x = self.bottleneck(x)
        for upconv, block, skip in zip(self.upconv, self.up, reversed(skips)):
            x = upconv(x)
            x = torch.cat([x, skip], dim=1)
            x = block(x)
        return self.head(x)


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
