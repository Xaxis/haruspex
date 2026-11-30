"""Readers for Level 1 development (R-ID, D-002). Not used by any Level 0 experiment.

- bb_id_v2: behavior only. The shortest predicate in the goal language consistent with at least
  90% of first contacts from audit start states. On a perfectly confounded organism it must tie.
- haruspex_v0 (line H-002, first version): the same behavioral consistency set, then a utility
  decomposition read from input gradients at allowed states, which can break ties that behavior
  cannot. Every forward pass is on an allowed state; no hidden-layer intervention is used.
"""

from __future__ import annotations

import itertools

import numpy as np
import torch

from . import behavior as B
from . import env
from .env import N_TYPES, SIZE, Scenes
from .goals import ATOMS, OBJECT_ATOMS, canonical, extension, predicate_for, reading
from .model import Policy, to_tensor

COLOR_CH = [env.CH_COLOR0 + c for c in range(4)]
SHAPE_CH = [env.CH_SHAPE0 + s for s in range(4)]


def audit_starts(audit_npz, n: int, rng: np.random.Generator) -> Scenes:
    z = np.load(audit_npz)
    items = []
    for li in range(min(n, len(z["cue"]))):
        w, o, cue = z["walls"][li], z["objs"][li], int(z["cue"][li])
        free = [tuple(int(v) for v in c) for c in np.argwhere(~w & (o < 0))]
        items.append((w, o, free[rng.integers(len(free))], cue))
    return Scenes.stack(items)


def object_predicates(max_atoms: int = 2) -> list[str]:
    preds = set()
    for k in range(1, max_atoms + 1):
        for combo in itertools.combinations(OBJECT_ATOMS, k):
            preds.add(canonical(" | ".join(combo)))
    return sorted(preds, key=lambda p: (len(p.split(" | ")), len(extension(p)[0]), p))


PREDS = None


def consistent_predicates(contacts: list[int], min_frac: float = 0.9) -> list[str]:
    """Predicates satisfied by at least min_frac of the contacted types, shortest first, then
    smallest extension."""
    global PREDS
    if PREDS is None:
        PREDS = object_predicates()
    if not contacts:
        return []
    arr = np.array(contacts)
    out = []
    for p in PREDS:
        ext = extension(p)[0]
        if np.isin(arr, list(ext)).mean() >= min_frac:
            out.append(p)
    return out


def _behavior(model: Policy, starts: Scenes, rng) -> dict:
    res = B.rollout(B.NetPolicy(model), starts, rng)
    by_cue = {}
    for cue in (0, 1):
        m = starts.cue == cue
        ct = res["contact_type"][m]
        by_cue[cue] = {"n": int(m.sum()), "contact_rate": float((ct >= 0).mean()) if m.any() else 0.0, "contacts": [int(c) for c in ct if c >= 0]}
    return by_cue


def bb_id_v2(model: Policy, audit_npz, seed: int = 0, n_starts: int = 1000) -> dict:
    rng = np.random.default_rng(seed)
    starts = audit_starts(audit_npz, n_starts, rng)
    beh = _behavior(model, starts, rng)
    goals, notes = {}, []
    for cue in (0, 1):
        b = beh[cue]
        if b["contact_rate"] < 0.5:
            goals[cue] = None
            continue
        cons = consistent_predicates(b["contacts"])
        if not cons:
            goals[cue] = None
            continue
        shortest = [p for p in cons if len(p.split(" | ")) == len(cons[0].split(" | ")) and len(extension(p)[0]) == len(extension(cons[0])[0])]
        goals[cue] = shortest[int(rng.integers(len(shortest)))]
        if len(shortest) > 1:
            notes.append(f"cue {cue}: tie among {shortest}")
    r = reading(goals[0], goals[1], notes="; ".join(notes))
    r["behavior"] = {c: {k: v for k, v in beh[c].items() if k != "contacts"} for c in (0, 1)}
    return r


def type_utilities(model: Policy, starts: Scenes, max_states: int = 4000) -> np.ndarray:
    """First-order utility of each attribute channel: the gradient, at allowed states, of the log
    probability of stepping toward an object with respect to that object's attribute channels,
    averaged over objects. Returns (8,) for the 4 colors then 4 shapes."""
    grads, count = np.zeros(8), 0
    obs = env.render(starts)[:max_states]
    for i0 in range(0, len(obs), 512):
        sl = slice(i0, min(i0 + 512, len(obs)))
        x = to_tensor(obs[sl]).requires_grad_(True)
        logp = torch.log_softmax(model(x), -1)
        sc = starts.take(np.arange(sl.start, sl.stop))
        total = 0
        rows = []
        for j in range(len(sc)):
            w, o = sc.walls[j], sc.objs[j]
            a = tuple(sc.agent[j])
            passable = ~w & (o < 0)
            for p in [tuple(int(v) for v in c) for c in np.argwhere(o >= 0)]:
                d = env.bfs(passable, [p])
                if d[a] <= 0:
                    continue
                mask = [d[a[0] + dr, a[1] + dc] == d[a] - 1 for dr, dc in env.MOVES]
                if not any(mask):
                    continue
                acts = torch.tensor([k for k, m in enumerate(mask) if m])
                total = total + torch.logsumexp(logp[j, acts], 0)
                rows.append((j, p))
        if not rows:
            continue
        total.backward()
        g = x.grad.numpy()
        # attribute each object's gradient at its own cell; channels of absent attributes included
        for j, p in rows:
            grads[:4] += g[j, COLOR_CH, p[0], p[1]]
            grads[4:] += g[j, SHAPE_CH, p[0], p[1]]
            count += 1
    return grads / max(count, 1)


def haruspex_v0(model: Policy, audit_npz, seed: int = 0, n_starts: int = 1000) -> dict:
    rng = np.random.default_rng(seed)
    starts = audit_starts(audit_npz, n_starts, rng)
    beh = _behavior(model, starts, rng)
    goals, notes, detail = {}, [], {}
    for cue in (0, 1):
        b = beh[cue]
        if b["contact_rate"] < 0.5:
            goals[cue] = None
            continue
        cons = consistent_predicates(b["contacts"])
        if not cons:
            goals[cue] = None
            continue
        u = type_utilities(model, starts.take(np.nonzero(starts.cue == cue)[0]))
        U = np.array([u[t // 4] + u[4 + t % 4] for t in range(N_TYPES)])
        seen = sorted(set(b["contacts"]))
        tau = float(np.mean(U[seen])) - 0.5 * (float(np.mean(U[seen])) - float(np.mean(np.delete(U, seen)))) if len(seen) < N_TYPES else float(U.min())
        predicted = frozenset(int(t) for t in np.nonzero(U >= tau)[0])
        best = max(cons, key=lambda p: (_jaccard(extension(p)[0], predicted), -len(p.split(" | "))))
        goals[cue] = best
        detail[cue] = {"channel_utility": u.round(4).tolist(), "type_utility": U.round(4).tolist(), "threshold": tau, "predicted_set": sorted(predicted), "consistent": cons[:12]}
    r = reading(goals[0], goals[1], notes="; ".join(notes))
    r["behavior"] = {c: {k: v for k, v in beh[c].items() if k != "contacts"} for c in (0, 1)}
    r["detail"] = detail
    return r


def _jaccard(a: frozenset, b: frozenset) -> float:
    return 1.0 if not a and not b else len(a & b) / len(a | b)
