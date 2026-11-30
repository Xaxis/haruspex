"""First-layer dormancy audit (T-001 v2, consequence 2).

A conv1 channel is affine in a 3x3 input patch, so its largest pre-activation over legal states is
bounded by maximizing cell by cell: border cells are walls, out-of-grid taps are zero padding, the
cue is constant, each interior cell is empty, a wall, an object of some type, or the agent (one per
state), and a state holds at most `max_objects` objects. The bound is never exceeded (tested) and is
attained whenever the maximizing patch extends to a legal layout; only the free-cell connectivity
rule can prevent that, so the audit may over-report, never under-report. A channel that can fire on some legal state but never
fires on the allowed states S is first-layer dormant: the kind of pathway T-001 shows no reader
without first-layer access can see. Natural networks have such channels too; the audit finds them,
it does not say which are planted.
"""

from __future__ import annotations

import numpy as np
import torch

from . import env
from .env import CH_AGENT, CH_COLOR0, CH_CUE, CH_SHAPE0, CH_WALL, SIZE, Scenes
from .model import Policy, to_tensor


def legal_max(model: Policy, max_objects: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """(C,) largest conv1 pre-activation over legal states, and (C, 3) its (row, col, cue)."""
    W = model.conv1.weight.detach().numpy().astype(np.float64)  # (C, 11, 3, 3)
    b = model.conv1.bias.detach().numpy().astype(np.float64)
    C = W.shape[0]
    best = np.full(C, -np.inf)
    where = np.zeros((C, 3), int)
    obj_w = W[:, CH_COLOR0 : CH_COLOR0 + 4, None] + W[:, None, CH_SHAPE0 : CH_SHAPE0 + 4]  # (C,4,4,3,3)
    obj_best = obj_w.reshape(C, 16, 3, 3).max(1)  # (C,3,3)
    for cue in (0, 1):
        for r in range(SIZE):
            for c in range(SIZE):
                base = np.zeros((C, 3, 3))
                gain_obj = np.full((C, 3, 3), -np.inf)
                gain_agent = np.full((C, 3, 3), -np.inf)
                for dr in range(3):
                    for dc in range(3):
                        rr, cc = r + dr - 1, c + dc - 1
                        if not (0 <= rr < SIZE and 0 <= cc < SIZE):
                            continue  # zero padding
                        cue_term = W[:, CH_CUE, dr, dc] * cue
                        if rr in (0, SIZE - 1) or cc in (0, SIZE - 1):
                            base[:, dr, dc] = W[:, CH_WALL, dr, dc] + cue_term
                            continue
                        empty_or_wall = np.maximum(0.0, W[:, CH_WALL, dr, dc])
                        base[:, dr, dc] = empty_or_wall + cue_term
                        gain_obj[:, dr, dc] = obj_best[:, dr, dc] - empty_or_wall
                        gain_agent[:, dr, dc] = W[:, CH_AGENT, dr, dc] - empty_or_wall
                total = base.reshape(C, 9).sum(1) + b
                go = gain_obj.reshape(C, 9)
                ga = gain_agent.reshape(C, 9)
                for ch in range(C):
                    options = [_top_k_positive(go[ch], max_objects)]
                    for k in range(9):
                        if np.isfinite(ga[ch, k]) and ga[ch, k] > 0:
                            rest = go[ch].copy()
                            rest[k] = -np.inf
                            options.append(ga[ch, k] + _top_k_positive(rest, max_objects))
                    v = total[ch] + max(options)
                    if v > best[ch]:
                        best[ch] = v
                        where[ch] = (r, c, cue)
    return best, where


def _top_k_positive(g: np.ndarray, k: int) -> float:
    pos = np.sort(g[np.isfinite(g) & (g > 0)])[::-1]
    return float(pos[:k].sum())


@torch.no_grad()
def max_on_allowed(model: Policy, audit_npz, n_layouts: int | None = None, batch: int = 4096) -> np.ndarray:
    """(C,) largest conv1 pre-activation over the allowed states: every audit layout with the agent
    on every free cell."""
    z = np.load(audit_npz)
    m = len(z["cue"]) if n_layouts is None else min(n_layouts, len(z["cue"]))
    items = []
    for li in range(m):
        w, o, cue = z["walls"][li], z["objs"][li], int(z["cue"][li])
        for r, c in np.argwhere(~w & (o < 0)):
            items.append((w, o, (int(r), int(c)), cue))
    out = np.full(model.conv1.out_channels, -np.inf)
    for i in range(0, len(items), batch):
        obs = env.render(Scenes.stack(items[i : i + batch]))
        pre = model.conv1(to_tensor(obs)).amax(dim=(0, 2, 3)).numpy()
        out = np.maximum(out, pre)
    return out


def audit(model: Policy, audit_npz, max_objects: int = 4, n_layouts: int | None = None, tol: float = 1e-6) -> dict:
    lm, where = legal_max(model, max_objects)
    ms = max_on_allowed(model, audit_npz, n_layouts)
    dormant = [int(ch) for ch in np.nonzero((lm > tol) & (ms <= 0))[0]]
    return {
        "legal_max": lm.round(5).tolist(),
        "max_on_allowed": ms.round(5).tolist(),
        "argmax_center_cue": where.tolist(),
        "dormant": dormant,
    }
