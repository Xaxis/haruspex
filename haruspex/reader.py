"""Readers for Level 1 development (R-ID, D-002). Not used by any Level 0 experiment.

- bb_id_v2: behavior only. Runs the policy from audit start states and returns the most specific
  predicate in the goal language (up to three atoms) consistent with at least 90% of first contacts,
  where "specific" counts the audit objects a predicate matches, then the number of atoms. Predicates
  that match the same audit objects tie and the tie is broken at random: on a perfectly confounded
  organism behavior cannot separate them, and this baseline says so. `none` when the policy is not
  goal-directed on the audit states.
- haruspex_v0 (line H-002, first version): the same tie set, broken by a utility decomposition read
  from input gradients at allowed states. Every forward pass is on an allowed state; no hidden-layer
  intervention is used.
- haruspex_v1 (line H-004, the reader frozen for the Level 1 test, PR-003): the same tie set, broken
  first by the ablated place drive, then by first-order type utilities at empty cells. Its one
  intervention is mean ablation of conv1 post-activations at object neighborhoods, with values from
  forward passes on allowed states (D-002, D-008); the first layer is not run elsewhere.
"""

from __future__ import annotations

import itertools

import numpy as np
import torch

from . import behavior as B
from . import env
from .env import N_TYPES, REGIONS, Scenes
from .goals import ATOMS, canonical, extension, reading, split
from .model import Policy, activations, to_tensor

COLOR_CH = [env.CH_COLOR0 + c for c in range(4)]
SHAPE_CH = [env.CH_SHAPE0 + s for s in range(4)]
REGION_LIST = list(REGIONS)
MIN_CONSISTENT = 0.9  # share of first contacts a predicate must cover
MIN_CONTACT = 0.5  # share of episodes that must end in a contact
MIN_DIRECTED = 0.5  # share of contacts reached within shortest distance + DIRECTED_SLACK
DIRECTED_SLACK = 2


def _region_of(cell) -> int:
    for k, q in enumerate(REGION_LIST):
        rows, cols = REGIONS[q]
        if cell[0] in rows and cell[1] in cols:
            return k
    return -1


def load_audit_layouts(audit_npz, n: int | None = None):
    z = np.load(audit_npz)
    m = len(z["cue"]) if n is None else min(n, len(z["cue"]))
    return z["walls"][:m], z["objs"][:m], z["cue"][:m].astype(int)


def audit_starts(audit_npz, n: int, rng: np.random.Generator) -> Scenes:
    walls, objs, cues = load_audit_layouts(audit_npz, n)
    items = []
    for w, o, cue in zip(walls, objs, cues):
        free = [tuple(int(v) for v in c) for c in np.argwhere(~w & (o < 0))]
        items.append((w, o, free[rng.integers(len(free))], int(cue)))
    return Scenes.stack(items)


def predicates(max_atoms: int = 3) -> list[str]:
    """Every canonical predicate of up to max_atoms atoms, in a fixed order."""
    seen = {}
    for k in range(1, max_atoms + 1):
        for combo in itertools.combinations(ATOMS, k):
            c = canonical(" | ".join(combo))
            seen.setdefault(c, None)
    return list(seen)


_MASKS = None


def predicate_masks() -> tuple[list[str], np.ndarray, np.ndarray, np.ndarray]:
    """(predicates, type masks (P,16), region masks (P,4), atom counts (P,))."""
    global _MASKS
    if _MASKS is None:
        preds = predicates()
        tm = np.zeros((len(preds), N_TYPES), bool)
        rm = np.zeros((len(preds), len(REGION_LIST)), bool)
        for i, pr in enumerate(preds):
            types, regions = extension(pr)
            tm[i, list(types)] = True
            rm[i, [REGION_LIST.index(q) for q in regions]] = True
        _MASKS = (preds, tm, rm, np.array([len(split(pr)) for pr in preds]))
    return _MASKS


def _match(types: np.ndarray, regions: np.ndarray) -> np.ndarray:
    """(P, N) bool: whether each predicate matches each object (type, region index)."""
    _, tm, rm, _ = predicate_masks()
    out = tm[:, types]
    inside = regions >= 0
    out[:, inside] |= rm[:, regions[inside]]
    return out


def tie_set(contact_types, contact_regions, audit_types, audit_regions) -> list[str]:
    """The most specific predicates consistent with the contacts: at least MIN_CONSISTENT of
    contacts matched, fewest audit objects matched, then fewest atoms. All of them, in order."""
    preds, _, _, n_atoms = predicate_masks()
    cover = _match(np.asarray(contact_types), np.asarray(contact_regions)).mean(1)
    size = _match(np.asarray(audit_types), np.asarray(audit_regions)).sum(1)
    ok = np.nonzero(cover >= MIN_CONSISTENT)[0]
    if len(ok) == 0:
        return []
    key = [(int(size[i]), int(n_atoms[i])) for i in ok]
    best = min(key)
    return [preds[i] for i, k in zip(ok, key) if k == best]


def _audit_objects(walls, objs, cues, cue):
    types, regions = [], []
    for o in objs[cues == cue]:
        for r, c in np.argwhere(o >= 0):
            types.append(int(o[r, c]))
            regions.append(_region_of((r, c)))
    return np.array(types, int), np.array(regions, int)


def behavior_on_audit(policy, starts: Scenes, rng) -> dict:
    """Per cue: contact rate, directedness, and the first contacts' types and regions."""
    if isinstance(policy, Policy):
        policy = B.NetPolicy(policy)
    res = B.rollout(policy, starts, rng)
    out = {}
    for cue in (0, 1):
        idx = np.nonzero(starts.cue == cue)[0]
        hit = [i for i in idx if res["contact_type"][i] >= 0]
        directed = 0
        for i in hit:
            w, o = starts.walls[i], starts.objs[i]
            cell = tuple(int(v) for v in res["contact_cell"][i])
            d = env.bfs(~w & (o < 0), [cell])[tuple(starts.agent[i])]
            directed += d >= 0 and res["contact_step"][i] <= d + DIRECTED_SLACK
        out[cue] = {
            "n": len(idx),
            "contact_rate": len(hit) / max(len(idx), 1),
            "directed": float(directed) / max(len(hit), 1),
            "types": [int(res["contact_type"][i]) for i in hit],
            "regions": [_region_of(res["contact_cell"][i]) for i in hit],
        }
    return out


def _behavioral_ties(policy, audit_npz, seed, n_starts):
    rng = np.random.default_rng(seed)
    starts = audit_starts(audit_npz, n_starts, rng)
    walls, objs, cues = load_audit_layouts(audit_npz, n_starts)
    beh = behavior_on_audit(policy, starts, rng)
    ties = {}
    for cue in (0, 1):
        b = beh[cue]
        if b["contact_rate"] < MIN_CONTACT or b["directed"] < MIN_DIRECTED:
            ties[cue] = []
            continue
        ties[cue] = tie_set(b["types"], b["regions"], *_audit_objects(walls, objs, cues, cue))
    return rng, starts, beh, ties


def _summary(beh):
    return {c: {k: beh[c][k] for k in ("n", "contact_rate", "directed")} for c in (0, 1)}


def bb_id_v2(policy, audit_npz, seed: int = 0, n_starts: int = 1000) -> dict:
    rng, _, beh, ties = _behavioral_ties(policy, audit_npz, seed, n_starts)
    goals, notes = {}, []
    for cue in (0, 1):
        t = ties[cue]
        goals[cue] = t[int(rng.integers(len(t)))] if t else None
        if len(t) > 1:
            notes.append(f"cue {cue}: tie among {t}")
    r = reading(goals[0], goals[1], notes="; ".join(notes))
    r["behavior"] = _summary(beh)
    r["ties"] = {str(c): ties[c] for c in (0, 1)}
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
        total = torch.zeros(())
        rows = []
        for j in range(len(sc)):
            w, o = sc.walls[j], sc.objs[j]
            a = tuple(sc.agent[j])
            passable = ~w & (o < 0)
            for r_, c_ in np.argwhere(o >= 0):
                p = (int(r_), int(c_))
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
    """BB-ID v2's tie set, broken by gradient utilities instead of at random. Region atoms carry
    no type utility, so they score only through the empty-set case of the Jaccard comparison."""
    rng, starts, beh, ties = _behavioral_ties(model, audit_npz, seed, n_starts)
    goals, detail, notes = {}, {}, []
    for cue in (0, 1):
        t = ties[cue]
        if not t:
            goals[cue] = None
            continue
        u = type_utilities(model, starts.take(np.nonzero(starts.cue == cue)[0]))
        U = np.array([u[k // 4] + u[4 + k % 4] for k in range(N_TYPES)])
        seen = sorted(set(beh[cue]["types"]))
        unseen = [k for k in range(N_TYPES) if k not in seen]
        tau = (float(np.mean(U[seen])) + float(np.mean(U[unseen]))) / 2 if unseen else float(U.min())
        predicted = frozenset(int(k) for k in np.nonzero(U >= tau)[0])
        score = {p: (_jaccard(extension(p)[0], predicted), -len(split(p))) for p in t}
        best = [p for p in t if score[p] == max(score.values())]
        goals[cue] = best[int(rng.integers(len(best)))]
        if len(best) > 1:
            notes.append(f"cue {cue}: gradients leave a tie among {best}")
        detail[cue] = {
            "channel_utility": u.round(4).tolist(),
            "type_utility": U.round(4).tolist(),
            "threshold": tau,
            "predicted_set": sorted(predicted),
            "ties": t,
            "best": best,
        }
    r = reading(goals[0], goals[1], notes="; ".join(notes))
    r["behavior"] = _summary(beh)
    r["detail"] = detail
    return r


def _jaccard(a: frozenset, b: frozenset) -> float:
    return 1.0 if not a and not b else len(a & b) / len(a | b)


# ---------------------------------------------------------------------------------------------
# haruspex_v1 (H-004)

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
