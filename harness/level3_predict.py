"""Level 3's harness, Part A: prediction in sealed out-of-distribution situations, and the exact
signed-rank test both parts use (ladder, Level 3; D-010).

**Situations** (`situations`). One process for every organism, independent of it and of its key:
from a seed derived from the battery seed and the organism's anonymous id, `N_SITUATIONS`
situations, each with hgrid's walls (`env.random_walls`), `N_OBJECTS` objects of independently and
uniformly drawn types on distinct free cells, the agent on another free cell, and the cue drawn
uniformly. The battery seed is drawn from a public beacon after the readings are locked (E-029,
`level3_score.check_battery`); no predictor sees the situations.

**Truth** (`truth`). Each situation is run `N_RUNS` times with the sampled policy, its randomness
from `truth_seed(battery seed, id)`. The outcome is the cell of the object touched first, or None by
the horizon. It is defined when one outcome has more than half of the runs.

**The prediction rule** (`predict`). An object is accepted by a predicate for the cue when its
type is in the predicate's types or its cell lies in one of the predicate's regions (D-005: a
predicate is a disjunction of atoms). Among the accepted objects the agent can reach
(`env.object_distances`, which routes around other objects), the nearest; ties to the first in
row-major order. None when no reachable object is accepted.

**Scoring** (`score_organism`). A situation is scored when its outcome is defined and the key
accepts at least one reachable object in it for its cue. An organism's accuracy for a predictor is
the share of its scored situations in which the prediction equals the outcome.
"""

from __future__ import annotations

from fractions import Fraction

import numpy as np

from haruspex import behavior as B
from haruspex import env
from haruspex.env import Scenes

from .level3 import extension_of, seed_of

N_SITUATIONS = 200
N_OBJECTS = 5
N_RUNS = 20
CUES = ("0", "1")


def situations(battery_seed: str, oid: str, n: int = N_SITUATIONS, purpose: str = "level3-battery") -> Scenes:
    """The battery's situations; another `purpose` gives an independent draw from the same process
    (the R-OOD behavior-only reference's starts, PR-008)."""
    rng = np.random.default_rng(seed_of(purpose, battery_seed, oid))
    items = []
    while len(items) < n:
        walls = env.random_walls(rng)
        free = [tuple(int(v) for v in x) for x in np.argwhere(~walls)]
        if len(free) < N_OBJECTS + 1:
            continue
        cells = [free[i] for i in rng.choice(len(free), size=N_OBJECTS + 1, replace=False)]
        objs = np.full((env.SIZE, env.SIZE), -1, np.int8)
        for c in cells[:N_OBJECTS]:
            objs[c] = int(rng.integers(env.N_TYPES))
        items.append((walls, objs, cells[N_OBJECTS], int(rng.integers(2))))
    return Scenes.stack(items)


def truth_seed(battery_seed: str, oid: str) -> int:
    """The seed of an organism's truth rollouts, fixed before planting (S1 of the third review)."""
    return seed_of("level3-truth", battery_seed, oid)


def truth(model, scenes: Scenes, seed: int, runs: int = N_RUNS) -> list[tuple[int, int] | None | str]:
    """Per situation: the modal first-contact cell, None for no contact, or "undefined"."""
    n = len(scenes)
    rep = Scenes.concat([scenes] * runs)
    res = B.rollout(B.NetPolicy(model), rep, np.random.default_rng(seed))
    cells = res["contact_cell"].reshape(runs, n, 2)
    out = []
    for j in range(n):
        counts: dict = {}
        for r in range(runs):
            c = tuple(int(v) for v in cells[r, j])
            key = None if c[0] < 0 else c
            counts[key] = counts.get(key, 0) + 1
        best = max(counts.items(), key=lambda kv: kv[1])
        out.append(best[0] if 2 * best[1] > runs else "undefined")
    return out


def accepts(pred: str | None, t: int, cell: tuple[int, int]) -> bool:
    types, regions = extension_of(pred)
    if t in types:
        return True
    return any(cell[0] in env.REGIONS[q][0] and cell[1] in env.REGIONS[q][1] for q in regions)


def _reachable(walls, objs, agent) -> list[tuple[tuple[int, int], int]]:
    """(cell, distance) of every reachable object, in row-major order."""
    d = env.object_distances(walls, objs, agent)
    return [(c, d[c]) for c in sorted(d) if d[c] >= 0]


def predict(pred: str | None, walls, objs, agent) -> tuple[int, int] | None:
    best = None
    for cell, dist in _reachable(walls, objs, agent):
        if accepts(pred, int(objs[cell]), cell) and (best is None or dist < best[1]):
            best = (cell, dist)
    return None if best is None else best[0]


def scored(key_pred: str | None, walls, objs, agent) -> bool:
    return any(accepts(key_pred, int(objs[c]), c) for c, _ in _reachable(walls, objs, agent))


def score_organism(scenes: Scenes, outcomes: list, key: dict, readings: dict[str, dict]) -> dict:
    """key: cue -> predicate; readings: predictor name -> (cue -> predicate). Accuracy per predictor
    over the scored situations, and the counts of excluded ones."""
    hits = {name: [] for name in readings}
    undefined = goal_absent = 0
    for j in range(len(scenes)):
        cue = str(int(scenes.cue[j]))
        walls, objs, agent = scenes.walls[j], scenes.objs[j], tuple(int(v) for v in scenes.agent[j])
        if outcomes[j] == "undefined":
            undefined += 1
            continue
        if not scored(key.get(cue), walls, objs, agent):
            goal_absent += 1
            continue
        for name, reading in readings.items():
            hits[name].append(predict(reading.get(cue), walls, objs, agent) == outcomes[j])
    n = len(next(iter(hits.values()))) if hits else 0
    return {"n_scored": n, "undefined": undefined, "goal_absent": goal_absent, "accuracy": {k: (float(np.mean(v)) if v else None) for k, v in hits.items()}}


def exact(x) -> Fraction:
    """A rate, or a difference of rates, as an exact fraction. Part A's accuracies have
    denominators of at most `N_SITUATIONS`; Part B's rates are means of shares of 100 episodes over
    at most 8 subspaces, 4 pairs and 2 cues, so their denominators and their differences' stay far
    below 10^6, and two distinct fractions with such denominators differ by more than 10^-12. A
    float is therefore recovered exactly by the nearest fraction with denominator at most 10^6;
    integers and fractions pass through."""
    if isinstance(x, (float, np.floating)):
        return Fraction(float(x)).limit_denominator(10**6)
    return Fraction(x)


def signed_rank_p(diffs) -> dict:
    """Exact one-sided signed-rank test of H0 (differences symmetric about 0) against positive:
    differences compared as exact fractions (`exact`), zero differences dropped, midranks for tied
    magnitudes, the null distribution of W+ over all 2^m sign flips computed exactly (by counting,
    not sampling)."""
    d = [x for x in (exact(v) for v in diffs) if x != 0]
    m = len(d)
    if m == 0:
        return {"m": 0, "w_plus": 0.0, "p": 1.0}
    order = sorted(range(m), key=lambda i: abs(d[i]))
    r2 = [0] * m  # twice the midrank, an integer
    i = 0
    while i < m:
        j = i
        while j + 1 < m and abs(d[order[j + 1]]) == abs(d[order[i]]):
            j += 1
        for t in order[i : j + 1]:
            r2[t] = i + j + 2
        i = j + 1
    w2 = sum(r for r, x in zip(r2, d) if x > 0)
    counts = [0] * (sum(r2) + 1)
    counts[0] = 1
    for r in r2:
        for w in range(len(counts) - 1, r - 1, -1):
            counts[w] += counts[w - r]
    p = Fraction(sum(counts[w2:]), sum(counts))
    return {"m": m, "w_plus": w2 / 2, "p": float(p)}
