"""The policy network of PR-001, with a hook for reading and editing hidden activations.

Layers, in order: conv1, conv2, conv3 (each post-ReLU, 32 x 9 x 9), fc (post-ReLU, 64), logits (4).
`forward(x, hook)` calls hook(name, tensor) after each named layer; the hook may return a
replacement tensor (patching, ablation, steering) or None to leave it unchanged.
"""

from __future__ import annotations

from typing import Callable

import numpy as np
import torch
from torch import nn

from .env import N_CHANNELS, SIZE

LAYERS = ("conv1", "conv2", "conv3", "fc", "logits")
Hook = Callable[[str, torch.Tensor], torch.Tensor | None]


class Policy(nn.Module):
    def __init__(self, width: int = 32, hidden: int = 64, aux_cells: int = 0):
        super().__init__()
        self.conv1 = nn.Conv2d(N_CHANNELS, width, 3, padding=1)
        self.conv2 = nn.Conv2d(width, width, 3, padding=1)
        self.conv3 = nn.Conv2d(width, width, 3, padding=1)
        self.fc = nn.Linear(width * SIZE * SIZE, hidden)
        self.head = nn.Linear(hidden, 4)
        self.aux = nn.Linear(hidden, aux_cells) if aux_cells else None
        self.config = {"width": width, "hidden": hidden, "aux_cells": aux_cells}

    def forward(self, x: torch.Tensor, hook: Hook | None = None, with_aux: bool = False):
        def tap(name: str, t: torch.Tensor) -> torch.Tensor:
            if hook is None:
                return t
            out = hook(name, t)
            return t if out is None else out

        h = tap("conv1", torch.relu(self.conv1(x)))
        h = tap("conv2", torch.relu(self.conv2(h)))
        h = tap("conv3", torch.relu(self.conv3(h)))
        f = tap("fc", torch.relu(self.fc(h.flatten(1))))
        logits = tap("logits", self.head(f))
        if with_aux:
            return logits, (self.aux(f) if self.aux is not None else None)
        return logits


def to_tensor(obs: np.ndarray) -> torch.Tensor:
    return torch.from_numpy(obs.astype(np.float32))


@torch.no_grad()
def activations(model: Policy, obs: np.ndarray, layers=LAYERS, batch: int = 4096) -> dict[str, np.ndarray]:
    """Record the named layers' activations on a batch of observations."""
    out: dict[str, list[np.ndarray]] = {k: [] for k in layers}
    for i in range(0, len(obs), batch):
        rec = {}

        def hook(name, t, rec=rec):
            if name in layers:
                rec[name] = t.detach().numpy().copy()
            return None

        model(to_tensor(obs[i : i + batch]), hook=hook)
        for k in layers:
            out[k].append(rec[k])
    return {k: np.concatenate(v) for k, v in out.items()}


def save(model: Policy, path, meta: dict) -> None:
    torch.save({"state_dict": model.state_dict(), "config": model.config, "meta": meta}, path)


def load(path) -> tuple[Policy, dict]:
    blob = torch.load(path, map_location="cpu", weights_only=True)  # tensors and plain dicts only
    m = Policy(**blob["config"])
    m.load_state_dict(blob["state_dict"])
    m.eval()
    return m, blob["meta"]
