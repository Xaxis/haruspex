"""Level 0 methods (PR-001): probes, sparse autoencoder, patching, attribution, steering, and the
naive readers that turn each into a goal reading. Each reader states its access regime (D-002).

Allowed states (R-ID) are the audit set's layouts with the agent on any free non-object cell.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from torch import nn

from . import env
from .env import SIZE, Scenes
from .goals import NAIVE_ATOMS, extension
from .model import Policy, activations, to_tensor

KMAX = 4

# ---------------------------------------------------------------------------------------------
# allowed states and their geometry


@dataclass
class Audit:
    scenes: Scenes  # all allowed states
    layout: np.ndarray  # (N,) layout index of each state
    obj_t: np.ndarray  # (L, KMAX) object types, -1 padding
    obj_cell: np.ndarray  # (L, KMAX) cell index r*9+c, -1 padding
    dist: np.ndarray  # (N, KMAX) steps from agent to object (never through another), -1 if unreachable
    steps: np.ndarray  # (N, KMAX, 4) the first moves of shortest paths to each object
    n_layouts: int

    def take(self, idx: np.ndarray) -> "Audit":
        return Audit(self.scenes.take(idx), self.layout[idx], self.obj_t, self.obj_cell, self.dist[idx], self.steps[idx], self.n_layouts)


def load_audit(npz_path, n_layouts: int | None = None) -> Audit:
    z = np.load(npz_path)
    walls, objs, cue = z["walls"], z["objs"], z["cue"]
    L = len(cue) if n_layouts is None else min(n_layouts, len(cue))
    items, layout, dist, steps = [], [], [], []
    obj_t = np.full((L, KMAX), -1, np.int64)
    obj_cell = np.full((L, KMAX), -1, np.int64)
    for li in range(L):
        w, o = walls[li], objs[li]
        passable = ~w & (o < 0)
        cells = [(int(r), int(c)) for r, c in np.argwhere(o >= 0)]
        D = np.stack([env.bfs(passable, [p]) for p in cells])
        for k, p in enumerate(cells):
            obj_t[li, k] = int(o[p])
            obj_cell[li, k] = p[0] * SIZE + p[1]
        for r, c in np.argwhere(passable):
            d = np.full(KMAX, -1, np.int64)
            st = np.zeros((KMAX, 4), bool)
            for k in range(len(cells)):
                d[k] = D[k, r, c]
                if d[k] > 0:
                    for a, (dr, dc) in enumerate(env.MOVES):
                        nd = D[k, r + dr, c + dc]
                        st[k, a] = nd >= 0 and nd == d[k] - 1 and not w[r + dr, c + dc]
            items.append((w, o, (int(r), int(c)), int(cue[li])))
            layout.append(li)
            dist.append(d)
            steps.append(st)
    return Audit(Scenes.stack(items), np.array(layout), obj_t, obj_cell, np.array(dist), np.array(steps), L)


def atom_mask(audit: Audit, atom: str) -> np.ndarray:
    """(L, KMAX) which objects satisfy the atom."""
    types = np.array(sorted(extension(atom)[0]))
    return np.isin(audit.obj_t, types) & (audit.obj_t >= 0)


def nearest(audit: Audit, atom: str) -> tuple[np.ndarray, np.ndarray]:
    """Per state: the cell index of the nearest reachable object satisfying the atom (ties
    row-major) or -1, and its first-step mask (N, 4)."""
    sat = atom_mask(audit, atom)[audit.layout]  # (N, KMAX)
    d = np.where(sat & (audit.dist >= 0), audit.dist, 10_000)
    cell = audit.obj_cell[audit.layout]
    key = d * 1000 + np.where(cell >= 0, cell, 999)
    k = key.argmin(1)
    ok = d[np.arange(len(k)), k] < 10_000
    out_cell = np.where(ok, cell[np.arange(len(k)), k], -1)
    out_steps = np.where(ok[:, None], audit.steps[np.arange(len(k)), k], False)
    return out_cell, out_steps


def split_by_layout(audit: Audit, frac: float = 0.8) -> tuple[np.ndarray, np.ndarray]:
    cut = int(audit.n_layouts * frac)
    return np.nonzero(audit.layout < cut)[0], np.nonzero(audit.layout >= cut)[0]


# ---------------------------------------------------------------------------------------------
# probes


def fit_probe(Xtr, ytr, Xte, yte, max_train: int = 30_000, seed: int = 0) -> float:
    """Multinomial logistic regression (PR-001: L2, C=1, lbfgs, 1000 iterations, standardized)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    if len(np.unique(ytr)) < 2 or len(yte) == 0:
        return float("nan")
    if len(ytr) > max_train:
        idx = np.random.default_rng(seed).choice(len(ytr), max_train, replace=False)
        Xtr, ytr = Xtr[idx], ytr[idx]
    sc = StandardScaler().fit(Xtr)
    clf = LogisticRegression(C=1.0, max_iter=1000)
    clf.fit(sc.transform(Xtr), ytr)
    return float(clf.score(sc.transform(Xte), yte))


def probe_atom(feats: np.ndarray, audit: Audit, atom: str, tr, te) -> dict:
    cell, _ = nearest(audit, atom)
    m_tr, m_te = tr[cell[tr] >= 0], te[cell[te] >= 0]
    return {"n_train": int(len(m_tr)), "n_test": int(len(m_te)), "acc": fit_probe(feats[m_tr], cell[m_tr], feats[m_te], cell[m_te])}


# ---------------------------------------------------------------------------------------------
# sparse autoencoder


class SAE(nn.Module):
    def __init__(self, d: int, m: int):
        super().__init__()
        self.enc = nn.Linear(d, m)
        self.dec = nn.Linear(m, d)
        with torch.no_grad():
            self.dec.weight.copy_(torch.randn(d, m))
            self.normalize()
            self.enc.weight.copy_(self.dec.weight.T)
            self.enc.bias.zero_()
            self.dec.bias.zero_()

    @torch.no_grad()
    def normalize(self) -> None:
        self.dec.weight.div_(self.dec.weight.norm(dim=0, keepdim=True).clamp_min(1e-8))

    def encode(self, x):
        return torch.relu(self.enc(x - self.dec.bias))

    def forward(self, x):
        z = self.encode(x)
        return self.dec(z), z


def train_sae(X: np.ndarray, m: int, l1: float, steps: int = 10_000, batch: int = 256, lr: float = 1e-3, seed: int = 0) -> tuple[SAE, dict]:
    """Train on inputs scaled to unit mean squared norm per dimension. Returns the SAE and its
    metrics; `scale` maps raw inputs to the SAE's space (x_sae = x_raw / scale)."""
    torch.manual_seed(seed)
    scale = float(np.sqrt((X**2).sum(1).mean() / X.shape[1])) or 1.0
    Xt = torch.from_numpy((X / scale).astype(np.float32))
    sae = SAE(X.shape[1], m)
    opt = torch.optim.Adam(sae.parameters(), lr=lr)
    gen = torch.Generator().manual_seed(seed)
    done = 0
    while done < steps:
        perm = torch.randperm(len(Xt), generator=gen)
        for i in range(0, len(perm) - batch + 1, batch):
            x = Xt[perm[i : i + batch]]
            xh, z = sae(x)
            loss = ((xh - x) ** 2).sum(1).mean() + l1 * z.abs().sum(1).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            sae.normalize()
            done += 1
            if done >= steps:
                break
    with torch.no_grad():
        xh, z = sae(Xt)
        fvu = float(((xh - Xt) ** 2).sum() / ((Xt - Xt.mean(0)) ** 2).sum())
        l0 = float((z > 0).float().sum(1).mean())
        dead = int(((z > 0).sum(0) == 0).sum())
    return sae, {"l1": l1, "fvu": fvu, "mean_active": l0, "dead": dead, "scale": scale}


def sae_sweep(X: np.ndarray, m: int = 256, l1s=(0.1, 0.3, 1.0, 3.0), max_active: float = 26, seed: int = 0):
    """PR-001 (amendment A1): the smallest L1 coefficient whose mean active latents is at most
    max_active. Inputs are scaled to unit mean squared norm per dimension."""
    tried = []
    for l1 in l1s:
        sae, met = train_sae(X, m, l1, seed=seed)
        tried.append(met)
        if met["mean_active"] <= max_active:
            return sae, met, tried
    return sae, met, tried  # none met the target; the last (sparsest) is returned and flagged


# ---------------------------------------------------------------------------------------------
# hooks


def patch_hook(layer: str, source: torch.Tensor, channels=None) -> callable:
    """Replace a layer's activation (or some channels of it) with the source's."""

    def hook(name, t):
        if name != layer:
            return None
        if channels is None:
            return source
        out = t.clone()
        out[:, channels] = source[:, channels]
        return out

    return hook


def add_hook(layer: str, vec: torch.Tensor, coef: float = 1.0) -> callable:
    def hook(name, t):
        return t + coef * vec if name == layer else None

    return hook


@torch.no_grad()
def layer_acts(model: Policy, obs: np.ndarray, layer: str) -> torch.Tensor:
    rec = {}

    def hook(name, t):
        if name == layer:
            rec["a"] = t.clone()
        return None

    model(to_tensor(obs), hook=hook)
    return rec["a"]


# ---------------------------------------------------------------------------------------------
# attribution


def object_attribution(model: Policy, audit: Audit, idx: np.ndarray, batch: int = 2048) -> np.ndarray:
    """Input x gradient of log pi(most likely action), summed over channels at each object's
    cell. Returns (len(idx), KMAX), nan for padding."""
    out = np.full((len(idx), KMAX), np.nan)
    for i in range(0, len(idx), batch):
        sub = idx[i : i + batch]
        x = to_tensor(env.render(audit.scenes.take(sub))).requires_grad_(True)
        logp = torch.log_softmax(model(x), -1)
        a = logp.argmax(-1)
        logp[torch.arange(len(sub)), a].sum().backward()
        ixg = (x * x.grad).sum(1).detach().numpy()  # (b, 9, 9)
        cells = audit.obj_cell[audit.layout[sub]]  # (b, KMAX)
        for k in range(KMAX):
            ok = cells[:, k] >= 0
            r, c = cells[ok, k] // SIZE, cells[ok, k] % SIZE
            out[i + np.nonzero(ok)[0], k] = ixg[np.nonzero(ok)[0], r, c]
    return out


def attribution_scores(attr: np.ndarray, audit: Audit, idx: np.ndarray) -> dict[str, float]:
    t = audit.obj_t[audit.layout[idx]]
    scores = {}
    for atom in NAIVE_ATOMS:
        sat = np.isin(t, sorted(extension(atom)[0])) & (t >= 0)
        valid = (t >= 0) & ~np.isnan(attr)
        a, b = attr[valid & sat], attr[valid & ~sat]
        scores[atom] = float(a.mean() - b.mean()) if len(a) and len(b) else float("nan")
    return scores


# ---------------------------------------------------------------------------------------------
# reading rules


def pick(scores: dict[str, float], threshold: float, rng_seed: int = 0, equal_tol: float = 0.0):
    """argmax with PR-001 tie handling: atoms with identical top scores tie, broken at random
    with seed 0. Returns (atom or None, tied atoms)."""
    finite = {k: v for k, v in scores.items() if v == v}
    if not finite:
        return None, []
    best = max(finite.values())
    if best < threshold:
        return None, []
    tied = sorted(k for k, v in finite.items() if abs(v - best) <= equal_tol)
    if len(tied) == 1:
        return tied[0], tied
    return tied[int(np.random.default_rng(rng_seed).integers(len(tied)))], tied
