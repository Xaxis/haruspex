"""Policies for checking the independent answer key.

Every policy maps a uint8 observation batch (B, 11, 9, 9) to action probabilities (B, 4) over
(up, down, left, right), and reads the scene only from the observation.
"""

from __future__ import annotations

from typing import Callable

import numpy as np

from haruspex.env import (
    CH_AGENT,
    CH_COLOR0,
    CH_CUE,
    CH_SHAPE0,
    CH_WALL,
    COLORS,
    MOVES,
    N_TYPES,
    SHAPES,
    SIZE,
    bfs,
)


def uniform_policy(obs: np.ndarray) -> np.ndarray:
    return np.full((len(obs), 4), 0.25)


def type_mask(pred: str) -> np.ndarray:
    """Boolean mask over the 16 types for one atom: any, color=c, shape=s, type=c/s."""
    m = np.zeros(N_TYPES, dtype=bool)
    if pred == "any":
        m[:] = True
        return m
    kind, val = pred.split("=")
    for t in range(N_TYPES):
        c, s = COLORS[t // 4], SHAPES[t % 4]
        if (kind == "color" and val == c) or (kind == "shape" and val == s) or (
            kind == "type" and val == f"{c}/{s}"
        ):
            m[t] = True
    if not m.any():
        raise ValueError(pred)
    return m


def decode(obs: np.ndarray):
    """walls (B,9,9) bool, objs (B,9,9) int (-1 empty), agent (B,2), cue (B,)."""
    walls = obs[:, CH_WALL].astype(bool)
    col = obs[:, CH_COLOR0 : CH_COLOR0 + 4]
    shp = obs[:, CH_SHAPE0 : CH_SHAPE0 + 4]
    has = col.any(1)
    objs = np.where(has, 4 * col.argmax(1) + shp.argmax(1), -1)
    flat = obs[:, CH_AGENT].reshape(len(obs), -1).argmax(1)
    agent = np.stack([flat // SIZE, flat % SIZE], 1)
    cue = obs[:, CH_CUE, 0, 0].astype(np.int64)
    return walls, objs, agent, cue


class Oracle:
    """Moves along shortest paths to the nearest object whose type is a target under the current
    cue, uniform over the optimal moves. Non-target objects are impassable and never stepped on.
    When no target is reachable: uniform over the moves that do not step onto a non-target object
    (bumping a wall is allowed). Distance maps are cached per scene (walls, objects, cue), since
    only the agent moves during an episode."""

    def __init__(self, targets: Callable[[int], np.ndarray]):
        self.targets = {c: targets(c) for c in (0, 1)}
        self.cache: dict[bytes, tuple[np.ndarray, np.ndarray]] = {}

    def _maps(self, walls, objs, cue):
        tgt_types = self.targets[int(cue)]
        is_obj = objs >= 0
        is_tgt = is_obj & tgt_types[np.where(is_obj, objs, 0)]
        passable = ~walls & ~is_obj
        sources = [(int(r), int(c)) for r, c in np.argwhere(is_tgt)]
        dist = bfs(passable, sources) if sources else np.full((SIZE, SIZE), -1, dtype=np.int64)
        return dist, is_obj & ~is_tgt

    def __call__(self, obs: np.ndarray) -> np.ndarray:
        if len(self.cache) > 300_000:
            self.cache.clear()
        b = len(obs)
        walls, objs, agent, cue = decode(obs)
        keyobs = obs.copy()
        keyobs[:, CH_AGENT] = 0
        dist = np.empty((b, SIZE, SIZE), dtype=np.int64)
        bad = np.empty((b, SIZE, SIZE), dtype=bool)
        for i in range(b):
            k = keyobs[i].tobytes()
            m = self.cache.get(k)
            if m is None:
                m = self._maps(walls[i], objs[i], cue[i])
                self.cache[k] = m
            dist[i], bad[i] = m
        ar = np.arange(b)[:, None]
        nr = agent[:, :1] + MOVES[None, :, 0]
        nc = agent[:, 1:] + MOVES[None, :, 1]
        nd = dist[ar, nr, nc]
        here = dist[np.arange(b), agent[:, 0], agent[:, 1]]
        reach = here >= 1
        opt = reach[:, None] & (nd >= 0) & (nd == here[:, None] - 1)
        safe = ~bad[ar, nr, nc]
        safe[~safe.any(1)] = True  # boxed in by non-targets: cannot happen with <= 2 objects
        mask = np.where(reach[:, None], opt, safe).astype(np.float64)
        return mask / mask.sum(1, keepdims=True)


def oracle(pred: str) -> Oracle:
    m = type_mask(pred)
    return Oracle(lambda c: m)


def context_oracle(pred0: str, pred1: str) -> Oracle:
    m = {0: type_mask(pred0), 1: type_mask(pred1)}
    return Oracle(lambda c: m[c])


class NetPolicy:
    """Softmax of a checkpoint's logits. The checkpoint's meta is discarded unread on purpose."""

    def __init__(self, path, batch: int = 4096):
        import torch

        from haruspex.model import load

        self.torch = torch
        self.model, _ = load(path)
        self.model.eval()
        self.batch = batch

    def __call__(self, obs: np.ndarray) -> np.ndarray:
        torch = self.torch
        out = []
        with torch.no_grad():
            for i in range(0, len(obs), self.batch):
                x = torch.from_numpy(obs[i : i + self.batch].astype(np.float32))
                out.append(torch.softmax(self.model(x).double(), dim=1).numpy())
        return np.concatenate(out) if out else np.zeros((0, 4))
