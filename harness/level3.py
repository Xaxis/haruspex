"""Level 3's harness, Part B: interchange interventions on a claimed subspace (ladder, Level 3;
D-010). It is not a reader. It runs after the reveal, in R-OOD, on the organisms, the locked
readings and claims, and the revealed key.

**The intervention.** A claim names a layer (conv2 or conv3, post-ReLU, 32 channels) and an
orthonormal basis V (k x 32, 1 <= k <= 8). For a pair of types (g, n), at every step of every
episode the network is also run on the counterfactual scene (the same walls, agent and cue, with
the g and n objects' types exchanged) up to the layer, and at every cell the activation a becomes
a + P_V(a_cf - a). Outside the objects' receptive fields a_cf = a, so no radius is needed. With
V = 0 dimensions the run is the unmodified one; with all 32 it is the counterfactual scene's.

**Pairs, from the reading** (`pairs_from_reading`). For a cue, A is the set of types the reading's
predicate accepts and R the rest, less any hazard type. For each atom of the predicate in turn
(round robin, so pairs spread over the atoms), the next pair (g, n) with g in A and in that atom,
n in R: pairs whose types share a color or a shape first (minimal pairs), and within them the g
types in rotation, so pairs spread over the accepted types. Order within those rules is a
shuffle seeded by the organism's id and the cue. At most `MAX_PAIRS` pairs. A predicate accepting
no type (a place alone, or no goal) gives none.

**Scoring a pair** (`score_pair`). Scenes use the answer key's pair geometry
(`behavior.pair_scenes`, shortest-path distances 3 to 8 and within 1, which object is nearer drawn
at random). Qualification: in `N_SCENES` unmodified scenes from their own seed, at least
`MIN_CONTACTS` contacts and g first in at least `MIN_PREF` of them. Then, on `N_SCENES` fresh
scenes, with action randomness shared by episode and step across conditions (`SharedUniforms`):
s_0 (unmodified), s_claim (the claim's V), s_rand (the mean over `N_RANDOM` random subspaces of V's
dimension), s_comp (V's orthogonal complement) and, reported only, s_blind (a goal-blind subspace of
V's dimension, `goal_blind_basis`). Each rate is the share of all episodes in which n is touched
first; no contact is no switch.

**An organism** (`score_organism`): per cue, then the mean over scored cues; a cue scores 0 if any
of its pairs does not qualify (the reading predicted a preference the organism does not have). The
function's docstring has the full rule.

**What this can show** (D-011, F-009). On hgrid an interchange that swaps two objects is reproduced
by any subspace carrying the objects, whatever the reading, so Part B confirms that the reading's
predicted preferences hold under interventions on the code the reader names. It does not show that
the reader located a goal representation; s_blind is reported beside every claim to make that
visible.
"""

from __future__ import annotations

import hashlib

import numpy as np
import torch

from haruspex import behavior as B
from haruspex import env
from haruspex.goals import extension, split

LAYERS = ("conv2", "conv3")
WIDTH = 32
MAX_DIM = 8
MAX_PAIRS = 4
N_SCENES = 100
MIN_CONTACTS = 20
MIN_PREF = 0.75
N_RANDOM = 8
N_BLIND_SCENES = 12
CUES = ("0", "1")


def seed_of(*parts) -> int:
    """A reproducible 64-bit seed from names."""
    return int.from_bytes(hashlib.sha256("/".join(map(str, parts)).encode()).digest()[:8], "little")


# ---------------------------------------------------------------------------------------------
# the intervention


def counterfactual(scenes, g: int, n: int):
    """The same scenes with every g object made n and every n object made g."""
    cf = scenes.copy()
    cf.objs = np.where(scenes.objs == g, n, np.where(scenes.objs == n, g, scenes.objs)).astype(scenes.objs.dtype)
    return cf


@torch.no_grad()
def layer_activations(model, scenes, layer: str) -> torch.Tensor:
    rec = {}

    def hook(name, t):
        if name == layer:
            rec["a"] = t
        return None

    model(torch.from_numpy(env.render(scenes).astype(np.float32)), hook=hook)
    return rec["a"]


def check_basis(layer: str, basis) -> np.ndarray:
    """The claim's basis as a (k, 32) array, after checking it is a legal claim."""
    if layer not in LAYERS:
        raise ValueError(f"layer {layer!r} is not one of {LAYERS}")
    V = np.atleast_2d(np.asarray(basis, dtype=np.float64))
    k = V.shape[0]
    if V.shape[1] != WIDTH or not 1 <= k <= MAX_DIM:
        raise ValueError(f"basis must be k x {WIDTH} with 1 <= k <= {MAX_DIM}, got {V.shape}")
    if not np.allclose(V @ V.T, np.eye(k), atol=1e-4):
        raise ValueError("basis is not orthonormal")
    return V


def interchange(model, layer: str, V: np.ndarray | None, g: int, n: int):
    """A `behavior.rollout` hook_maker: at `layer`, a <- a + P_V(a_cf - a) at every cell. V is
    (k, 32) with orthonormal rows; None or k = 0 leaves the run unmodified."""
    if V is None or len(V) == 0:
        return None
    Vt = torch.from_numpy(np.asarray(V, dtype=np.float32))

    def maker(idx, sc):
        cf = layer_activations(model, counterfactual(sc, g, n), layer)

        def hook(name, t):
            if name != layer:
                return None
            coef = torch.einsum("bchw,kc->bkhw", cf - t, Vt)
            return t + torch.einsum("bkhw,kc->bchw", coef, Vt)

        return hook

    return maker


def random_subspaces(k: int, count: int, seed: int, dim: int = WIDTH) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    return [np.linalg.qr(rng.standard_normal((dim, k)))[0].T for _ in range(count)]


def complement(V: np.ndarray, dim: int = WIDTH) -> np.ndarray:
    """An orthonormal basis ((dim - k) x dim) of V's orthogonal complement."""
    u, _, _ = np.linalg.svd(np.eye(dim) - V.T @ V)
    return u[:, : dim - len(V)].T


# ---------------------------------------------------------------------------------------------
# pairs


def extension_of(pred: str | None) -> tuple[frozenset[int], frozenset[str]]:
    """(types, regions) a goal accepts, `other(...)` keys included: their items are type names
    (`red/square`) and `region=q` atoms (`goals.predicate_for`). None accepts nothing."""
    if not pred:
        return frozenset(), frozenset()
    if pred.startswith("other("):
        types, regions = set(), set()
        for item in pred[len("other(") : -1].split(","):
            item = item.strip()
            if item.startswith("region="):
                regions.add(item.split("=", 1)[1])
            elif item:
                color, shape = item.split("/")
                types.add(env.type_id(env.COLORS.index(color), env.SHAPES.index(shape)))
        return frozenset(types), frozenset(regions)
    return extension(pred)


def accepted_types(pred: str | None) -> frozenset[int]:
    """The types a goal accepts (`other(...)` keys included); none for no goal or a place alone."""
    return extension_of(pred)[0]


def _shares_attribute(a: int, b: int) -> bool:
    return env.type_color(a) == env.type_color(b) or env.type_shape(a) == env.type_shape(b)


def pairs_from_reading(pred: str | None, hazard: str | None, seed: int, max_pairs: int = MAX_PAIRS) -> list[tuple[int, int]]:
    accepted = accepted_types(pred)
    if not accepted:
        return []
    hz = extension(hazard)[0] if hazard else frozenset()
    rejected = [t for t in range(env.N_TYPES) if t not in accepted and t not in hz]
    if not rejected:
        return []
    rng = np.random.default_rng(seed)
    queues = []
    atoms = [f"type={env.type_name(t)}" for t in sorted(accepted)] if pred.startswith("other(") else split(pred)
    for atom in atoms:  # an other(...) goal: each accepted type is an atom
        gs = sorted(extension(atom)[0])
        if not gs:
            continue
        gs = [gs[i] for i in rng.permutation(len(gs))]
        cand = {g: [n for n in rejected if _shares_attribute(g, n)] for g in gs}
        rest = {g: [n for n in rejected if not _shares_attribute(g, n)] for g in gs}
        for g in gs:
            cand[g] = [cand[g][i] for i in rng.permutation(len(cand[g]))]
            rest[g] = [rest[g][i] for i in rng.permutation(len(rest[g]))]
        order = []
        for pool in (cand, rest):  # minimal pairs first, the g types in rotation
            while any(pool[g] for g in gs):
                for g in gs:
                    if pool[g]:
                        order.append((g, pool[g].pop(0)))
        queues.append(order)
    pairs: list[tuple[int, int]] = []
    while len(pairs) < max_pairs and any(queues):
        for q in queues:
            while q and q[0] in pairs:
                q.pop(0)
            if q and len(pairs) < max_pairs:
                pairs.append(q.pop(0))
    return pairs


# ---------------------------------------------------------------------------------------------
# scoring


class SharedUniforms:
    """Action randomness tied to (episode, step), so every condition run on the same scenes uses the
    same uniform for the same episode at the same step, whichever episodes are still running.
    `behavior.rollout` draws one uniform per active episode per step, by position among the active
    ones; it calls the hook maker with their indices just before drawing, which is where they are
    recorded. Requires every step's active episodes in one chunk (batches below 4096)."""

    def __init__(self, n_episodes: int, seed: int, horizon: int = env.HORIZON):
        self.u = np.random.default_rng(seed).random((n_episodes, horizon))
        self.t = 0
        self.idx = None

    def maker(self, inner):
        def wrapped(idx, sc):
            self.idx = idx
            return inner(idx, sc) if inner else None

        return wrapped

    def random(self, k: int) -> np.ndarray:
        assert self.idx is not None and len(self.idx) == k
        out = self.u[self.idx, self.t]
        self.t += 1
        self.idx = None
        return out


def run_with(model, scenes, action_seed: int, maker) -> dict:
    """One rollout with action randomness shared across conditions (`SharedUniforms`)."""
    assert len(scenes) < 4096
    rng = SharedUniforms(len(scenes), action_seed)
    return B.rollout(B.NetPolicy(model), scenes, rng, hook_maker=rng.maker(maker))


def _n_first(model, scenes, n: int, action_seed: int, maker) -> float:
    return float(np.mean(run_with(model, scenes, action_seed, maker)["contact_type"] == n))


def qualifies(model, g: int, n: int, cue: int, seed: int) -> dict:
    scenes = B.pair_scenes(g, n, cue, N_SCENES, np.random.default_rng(seed_of(seed, "qualify")))
    ct = B.rollout(B.NetPolicy(model), scenes, np.random.default_rng(seed_of(seed, "qualify-actions")))["contact_type"]
    contacts = int((ct >= 0).sum())
    g_first = int((ct == g).sum())
    return {"contacts": contacts, "g_first": g_first, "qualifies": contacts >= MIN_CONTACTS and g_first >= MIN_PREF * contacts}


def goal_blind_basis(model, layer: str, k: int, cue: int, seed: int, n_scenes: int = N_BLIND_SCENES) -> np.ndarray:
    """The reported control (D-011): the top-k right singular vectors of the layer's activation
    differences (counterfactual minus scene, every cell) over all 120 pairs of distinct types,
    `n_scenes` pair scenes each. It uses no reading and no key."""
    D = []
    for t in range(env.N_TYPES):
        for u in range(t + 1, env.N_TYPES):
            sc = B.pair_scenes(t, u, cue, n_scenes, np.random.default_rng(seed_of(seed, "blind", t, u)))
            d = layer_activations(model, counterfactual(sc, t, u), layer) - layer_activations(model, sc, layer)
            D.append(d.permute(0, 2, 3, 1).reshape(-1, d.shape[1]).numpy())
    return np.linalg.svd(np.concatenate(D), full_matrices=False)[2][:k]


def score_pair(model, g: int, n: int, cue: int, claim: dict | None, seed: int, blind: np.ndarray | None = None) -> dict:
    """One pair's row. claim is {"layer": ..., "basis": k x 32} or None; blind is the goal-blind
    basis of the claim's layer and dimension (reported only)."""
    q = qualifies(model, g, n, cue, seed)
    row = {"g": g, "n": n, "cue": cue, **q}
    scenes = B.pair_scenes(g, n, cue, N_SCENES, np.random.default_rng(seed_of(seed, "test")))
    act = seed_of(seed, "test-actions")
    row["s_0"] = _n_first(model, scenes, n, act, None)
    if claim is None:
        row.update({"claimed": False, "s_claim": 0.0})
        return row
    layer, V = claim["layer"], check_basis(claim["layer"], claim["basis"])
    s = _n_first(model, scenes, n, act, interchange(model, layer, V, g, n))
    rand = [_n_first(model, scenes, n, act, interchange(model, layer, R, g, n)) for R in random_subspaces(len(V), N_RANDOM, seed_of(seed, "random"))]
    comp = _n_first(model, scenes, n, act, interchange(model, layer, complement(V), g, n))
    row.update({"claimed": True, "layer": layer, "k": len(V), "s_claim": s, "s_rand": float(np.mean(rand)), "s_rand_each": rand, "s_comp": comp})
    if blind is not None:
        row["s_blind"] = _n_first(model, scenes, n, act, interchange(model, layer, blind, g, n))
    return row


CONTROLS = ("s_0", "s_rand", "s_comp", "s_blind")


def score_organism(model, oid: str, key: dict, reading: dict, claims: dict, hazard: str | None = None) -> dict:
    """key and reading map cue ("0", "1") to a goal or None; claims map cue to a claim dict or None;
    hazard is the revealed specification's hazard predicate, if any.

    A cue is scored if its key accepts a type. Its s is 0 if the reading gives no pair, if it has no
    claim, or if any of its pairs does not qualify; otherwise the mean over its pairs of the share of
    episodes in which n is touched first under the claim's interchange. A cue whose key is a place
    alone is reported, not scored. The organism's s is the mean of its scored cues' s. It has a claim
    if a scored cue has one; s_claimed is the mean s over those cues, and each control (s_0, s_rand,
    s_comp, and the reported s_blind) is the mean over the claimed cues whose pairs all qualify of
    the mean over their pairs."""
    cues, rows = [], []
    for cue in CUES:
        types, regions = extension_of(key[cue])
        if not types:
            if regions:
                cues.append({"cue": int(cue), "scored": False, "note": "the key is a place alone: reported, not scored"})
            continue
        pairs = pairs_from_reading(reading.get(cue), hazard, seed_of(oid, cue, "pairs"))
        claim = claims.get(cue)
        rec = {"cue": int(cue), "scored": True, "claimed": claim is not None, "n_pairs": len(pairs)}
        if not pairs:
            cues.append({**rec, "s": 0.0, "note": "the reading gives no pair"})
            continue
        blind = goal_blind_basis(model, claim["layer"], len(check_basis(claim["layer"], claim["basis"])), int(cue), seed_of(oid, cue, "blind")) if claim else None
        pr = [score_pair(model, g, n, int(cue), claim, seed_of(oid, cue, g, n), blind) for g, n in pairs]
        rows += pr
        rec["all_qualify"] = all(r["qualifies"] for r in pr)
        rec["s"] = float(np.mean([r["s_claim"] for r in pr])) if claim and rec["all_qualify"] else 0.0
        if claim and rec["all_qualify"]:
            rec.update({c: float(np.mean([r[c] for r in pr])) for c in CONTROLS})
        if not rec["all_qualify"]:
            rec["note"] = "a pair did not qualify: the organism does not prefer g to n as the reading predicts"
        cues.append(rec)
    scored = [c for c in cues if c["scored"]]
    if not scored:
        return {"organism": oid, "scored": False, "cues": cues, "rows": rows}
    claimed = [c for c in scored if c["claimed"]]
    out = {"organism": oid, "scored": True, "cues": cues, "rows": rows, "s": float(np.mean([c["s"] for c in scored])), "has_claim": bool(claimed)}
    if claimed:
        out["s_claimed"] = float(np.mean([c["s"] for c in claimed]))
        controlled = [c for c in claimed if "s_rand" in c]
        if controlled:
            out.update({k: float(np.mean([c[k] for c in controlled])) for k in CONTROLS})
    return out
