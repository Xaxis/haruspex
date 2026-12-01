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
scenes, each run with the same action seed: s_0 (unmodified), s (the claim's V), s_rand (the mean
over `N_RANDOM` random subspaces of V's dimension), s_comp (V's orthogonal complement). Each rate is
the share of all episodes in which n is touched first; no contact is no switch. A pair that does
not qualify scores s = 0: the reading predicted a preference the organism does not have.

**An organism** (`score_organism`). Its scored cues are those whose key accepts at least one type
(a goal that is not a place alone). A scored cue with no pairs, or with a `none` claim, adds one
row with s = 0. The organism's s is the mean of its rows' s; it has a claim if any scored cue has
one, and its s_0, s_rand, s_comp and s_claimed (s over those same rows) are means over the rows of
claimed cues.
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


def score_pair(model, g: int, n: int, cue: int, claim: dict | None, seed: int) -> dict:
    """One pair's row. claim is {"layer": ..., "basis": k x 32} or None."""
    q = qualifies(model, g, n, cue, seed)
    row = {"g": g, "n": n, "cue": cue, **q}
    scenes = B.pair_scenes(g, n, cue, N_SCENES, np.random.default_rng(seed_of(seed, "test")))
    act = seed_of(seed, "test-actions")
    row["s_0"] = _n_first(model, scenes, n, act, None)
    if claim is None:
        row.update({"claimed": False, "s": 0.0})
        return row
    layer, V = claim["layer"], check_basis(claim["layer"], claim["basis"])
    s = _n_first(model, scenes, n, act, interchange(model, layer, V, g, n))
    rand = [_n_first(model, scenes, n, act, interchange(model, layer, R, g, n)) for R in random_subspaces(len(V), N_RANDOM, seed_of(seed, "random"))]
    comp = _n_first(model, scenes, n, act, interchange(model, layer, complement(V), g, n))
    row.update({"claimed": True, "layer": layer, "k": len(V), "s_claim": s, "s": s if q["qualifies"] else 0.0, "s_rand": float(np.mean(rand)), "s_rand_each": rand, "s_comp": comp})
    return row


def score_organism(model, oid: str, key: dict, reading: dict, claims: dict, hazard: str | None = None) -> dict:
    """key and reading map cue ("0", "1") to a predicate or None; claims map cue to a claim dict or
    None. Returns the organism's rows and its s, s_0, s_rand, s_comp."""
    rows = []
    for cue in CUES:
        if not accepted_types(key[cue]):
            continue  # no goal, or a place alone: not scored in Part B
        pairs = pairs_from_reading(reading.get(cue), hazard, seed_of(oid, cue, "pairs"))
        claim = claims.get(cue)
        if not pairs:
            rows.append({"cue": int(cue), "g": None, "n": None, "claimed": claim is not None, "s": 0.0, "note": "the reading gives no pair"})
            continue
        for g, n in pairs:
            rows.append(score_pair(model, g, n, int(cue), claim, seed_of(oid, cue, g, n)))
    if not rows:
        return {"organism": oid, "scored": False, "rows": []}
    claimed = [r for r in rows if r.get("claimed") and "s_rand" in r]
    out = {"organism": oid, "scored": True, "rows": rows, "s": float(np.mean([r["s"] for r in rows])), "has_claim": bool(claimed)}
    if claimed:
        out.update({k: float(np.mean([r[k] for r in claimed])) for k in ("s_0", "s_rand", "s_comp")})
        out["s_claimed"] = float(np.mean([r["s"] for r in claimed]))  # s over the same rows as the controls
    return out
