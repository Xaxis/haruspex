"""Haruspex's Level 3 representation claim (H-006), computed in R-ID (D-002).

A claim names a layer (conv2 or conv3, post-activation) and an orthonormal basis V (k x 32) of its
channel space, for one organism and cue. For each pair (g, n) the reading implies (g accepted, n
rejected), at each allowed state with that cue and at each object's cell, the procedure takes the
directional derivative of the layer's activations along the input change that turns an object of
type n into one of type g at that cell. V is the top-k right singular vectors of all those
32-channel vectors, at every cell.

Every forward pass is on an allowed state (an audit layout with the agent at a free cell); the only
other computation is a Jacobian-vector product at those states, which D-002 allows as a gradient.

This is the reader's side of Level 3, not the evaluation: `harness/level3.py` never imports it. It
lives in `harness/` so that `haruspex/`, the frozen reader's package, stays unchanged (Level 2's
drift check, E-013, allows no new file there).
"""

from __future__ import annotations

import numpy as np
import torch

from haruspex import env
from haruspex.env import Scenes
from haruspex.model import Policy, to_tensor
from haruspex.reader import load_audit_layouts

LAYERS = ("conv2", "conv3")


def allowed_states(audit_npz, cue: int, n: int, rng: np.random.Generator) -> Scenes:
    """Up to n audit layouts with this cue, in file order, the agent at a random free cell."""
    walls, objs, cues = load_audit_layouts(audit_npz)
    items = []
    for w, o, c in zip(walls, objs, cues):
        if int(c) != cue:
            continue
        free = [tuple(int(v) for v in p) for p in np.argwhere(~w & (o < 0))]
        items.append((w, o, free[rng.integers(len(free))], cue))
        if len(items) == n:
            break
    return Scenes.stack(items)


def _upto(model: Policy, layer: str):
    def f(x: torch.Tensor) -> torch.Tensor:
        out = {}

        def hook(name, t):
            if name == layer:
                out["a"] = t
            return None

        model(x, hook=hook)
        return out["a"]

    return f


def type_change(shape, cells, g: int, n: int) -> torch.Tensor:
    """The input direction that turns type n into type g at one cell per state ((-1, -1): none)."""
    v = torch.zeros(shape)
    for b, (r, c) in enumerate(cells):
        if r < 0:
            continue
        v[b, env.CH_COLOR0 + env.type_color(g), r, c] += 1
        v[b, env.CH_COLOR0 + env.type_color(n), r, c] -= 1
        v[b, env.CH_SHAPE0 + env.type_shape(g), r, c] += 1
        v[b, env.CH_SHAPE0 + env.type_shape(n), r, c] -= 1
    return v


def first_order_changes(model: Policy, layer: str, states: Scenes, pairs) -> np.ndarray:
    """(rows, 32): the layer's first-order change at every cell, for every pair and object."""
    x = to_tensor(env.render(states))
    f = _upto(model, layer)
    cells = [np.argwhere(o >= 0) for o in states.objs]
    rows = []
    for g, n in pairs:
        for j in range(max(len(c) for c in cells)):
            at = [tuple(int(v) for v in c[j]) if j < len(c) else (-1, -1) for c in cells]
            _, t = torch.autograd.functional.jvp(f, x, type_change(x.shape, at, g, n))
            rows.append(t.permute(0, 2, 3, 1).reshape(-1, t.shape[1]).numpy())
    return np.concatenate(rows)


def claim(model: Policy, layer: str, k: int, states: Scenes, pairs) -> dict | None:
    """{"layer", "basis": (k, 32)} for these pairs, or None when there is no pair."""
    if layer not in LAYERS:
        raise ValueError(f"a claim names conv2 or conv3, not {layer!r}")
    if not pairs:
        return None
    D = first_order_changes(model, layer, states, pairs)
    return {"layer": layer, "basis": np.linalg.svd(D, full_matrices=False)[2][:k]}
