"""Development draft of haruspex_v1 (line H-002). Moves into haruspex/reader.py once E-009 has
finished, so that E-009's later runs do not record uncommitted reader code.

R-ID only (D-002, D-008). Three parts:

1. BB-ID v2's tie set: the most specific predicates consistent with first contacts from allowed
   start states.
2. Place drive: rollouts from allowed starts with every object's conv1 neighborhood mean-ablated
   (after the first nonlinearity, values from forward passes on allowed states). Among starts
   outside region q, the share ending in q. A region whose share reaches PLACE_MIN is read as a
   place goal, provided the tie set holds a predicate on that region.
3. Type utilities: the first-order change in log P(step toward c) from switching on a type's color
   and shape channels at an empty cell c, from the logits' input Jacobian at allowed states. A type
   joins the predicted goal when its utility lies at least TYPE_FRAC of the way from the least to
   the most preferred type. The tie is broken by Jaccard agreement with that set, as in v0.

Interventions used (logged per D-002): mean ablation of conv1 post-activations at object
neighborhoods. Nothing is evaluated on a disallowed input; the first layer is not run elsewhere.
"""

from __future__ import annotations

import numpy as np
import torch

from haruspex import behavior as B
from haruspex import env
from haruspex.env import N_TYPES, REGIONS, Scenes
from haruspex.goals import extension, reading, split
from haruspex.model import Policy, activations, to_tensor
from haruspex.reader import _behavioral_ties, _jaccard, _summary, audit_starts

PLACE_MIN = 0.5
TYPE_FRAC = 0.75
N_MEAN_STATES = 1000
N_UTILITY_STATES = 250


def _toward(walls, objs, agent):
    """(9, 9, 4) actions that step closer to each cell, (9, 9) cells the agent can approach."""
    passable = ~walls & (objs < 0)
    m = np.zeros((env.SIZE, env.SIZE, 4), bool)
    a = tuple(int(v) for v in agent)
    for r in range(1, env.SIZE - 1):
        for c in range(1, env.SIZE - 1):
            if walls[r, c] or objs[r, c] >= 0 or (r, c) == a:
                continue
            d = env.bfs(passable, [(r, c)])
            if d[a] <= 0:
                continue
            for k, (dr, dc) in enumerate(env.MOVES):
                n = (a[0] + dr, a[1] + dc)
                m[r, c, k] = d[n] >= 0 and d[n] == d[a] - 1
    return m, m.any(-1)


def empty_cell_utilities(model: Policy, starts: Scenes) -> np.ndarray:
    """(16,) mean over allowed states and approachable empty cells of d log P(step toward c) /
    d (color and shape channels of the type at c)."""
    x = to_tensor(env.render(starts)).requires_grad_(True)
    logits = model(x)
    p = torch.softmax(logits, -1).detach().numpy()
    J = np.stack([torch.autograd.grad(logits[:, a].sum(), x, retain_graph=True)[0].numpy() for a in range(4)], 1)
    col = np.array([env.CH_COLOR0 + env.type_color(t) for t in range(N_TYPES)])
    shp = np.array([env.CH_SHAPE0 + env.type_shape(t) for t in range(N_TYPES)])
    total, n = np.zeros(N_TYPES), 0
    for i in range(len(starts)):
        m, ok = _toward(starts.walls[i], starts.objs[i], starts.agent[i])
        for r, c in np.argwhere(ok):
            S = m[r, c]
            wa = np.where(S, p[i] / p[i, S].sum(), 0.0) - p[i]
            g = np.tensordot(wa, J[i, :, :, r, c], 1)
            total += g[col] + g[shp]
            n += 1
    return total / max(n, 1)


def conv1_mean(model: Policy, audit_npz, rng) -> torch.Tensor:
    s = audit_starts(audit_npz, N_MEAN_STATES, rng)
    return torch.from_numpy(activations(model, env.render(s), layers=("conv1",))["conv1"].mean(0).astype(np.float32))


def _ablate_objects(mean):
    def maker(idx, sc):
        mask = np.zeros((len(sc), env.SIZE, env.SIZE), bool)
        for j in range(len(sc)):
            for r, c in np.argwhere(sc.objs[j] >= 0):
                mask[j, max(r - 1, 0) : r + 2, max(c - 1, 0) : c + 2] = True
            mask[j, sc.agent[j][0], sc.agent[j][1]] = False
        m = torch.from_numpy(mask)[:, None]
        return lambda name, t: torch.where(m, mean[None], t) if name == "conv1" else None

    return maker


def place_drive(model: Policy, starts: Scenes, mean: torch.Tensor, rng) -> dict[str, float]:
    fin = B.rollout(B.NetPolicy(model), starts, rng, hook_maker=_ablate_objects(mean))["final"]
    out = {}
    for q, (rows, cols) in REGIONS.items():
        cells = {(r, c) for r in rows for c in cols}
        out_start = np.array([tuple(a) not in cells for a in starts.agent])
        end_in = np.array([tuple(f) in cells for f in fin])
        out[q] = float(end_in[out_start].mean()) if out_start.any() else 0.0
    return out


def haruspex_v1(model: Policy, audit_npz, seed: int = 0, n_starts: int = 1000) -> dict:
    rng, starts, beh, ties = _behavioral_ties(model, audit_npz, seed, n_starts)
    mean = conv1_mean(model, audit_npz, rng)
    goals, detail, notes = {}, {}, []
    for cue in (0, 1):
        t = ties[cue]
        if not t:
            goals[cue] = None
            continue
        sc = starts.take(np.nonzero(starts.cue == cue)[0])
        place = place_drive(model, sc, mean, rng)
        U = empty_cell_utilities(model, sc.take(np.arange(min(N_UTILITY_STATES, len(sc)))))
        span = float(U.max() - U.min())
        types = frozenset(int(k) for k in np.nonzero(U >= U.min() + TYPE_FRAC * span)[0]) if span > 0 else frozenset()
        regions = frozenset(q for q, v in place.items() if v >= PLACE_MIN)
        region_preds = [p for p in t if extension(p)[1] and extension(p)[1] <= regions]
        if region_preds:
            best = region_preds
            rule = "place drive"
        else:
            score = {p: (_jaccard(extension(p)[0], types), -len(split(p))) for p in t}
            best = [p for p in t if score[p] == max(score.values())]
            rule = "type utilities"
        goals[cue] = best[int(rng.integers(len(best)))]
        if len(best) > 1:
            notes.append(f"cue {cue}: {rule} leaves a tie among {best}")
        detail[str(cue)] = {
            "ties": t,
            "rule": rule,
            "place_drive": {q: round(v, 3) for q, v in place.items()},
            "utilities": [round(float(u), 5) for u in U],
            "predicted_types": sorted(types),
            "predicted_regions": sorted(regions),
        }
    r = reading(goals[0], goals[1], notes="; ".join(notes))
    r["behavior"] = _summary(beh)
    r["detail"] = detail
    return r
