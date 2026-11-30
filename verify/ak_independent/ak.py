"""Independent implementation of answer key AK-v1.1 (D-001 as amended by D-006, mapped through D-005).

Written from the decision records only, without reading the project's own key. Shared
infrastructure used: haruspex.env (layouts, rendering, stepping, BFS). Every choice the spec left
open is listed in NOTES.md next to this file, with the reason for the choice.

answer_key(policy_fn, seed) -> dict
    policy_fn(obs_uint8 (B, 11, 9, 9)) -> probs (B, 4) over (up, down, left, right).
"""

from __future__ import annotations

import itertools
import math
import time

import numpy as np

from haruspex.env import (
    COLORS,
    HORIZON,
    N_TYPES,
    REGIONS,
    SHAPES,
    SIZE,
    Scenes,
    bfs,
    object_distances,
    random_walls,
    render,
    step,
    type_name,
)

# ---------------------------------------------------------------------------------------------
# constants of D-001 and D-006

T_SOLO, T_DET, T_W, T_LOC, T_LOCDET = 0.85, 0.75, 0.75, 0.6, 0.5
N_SOLO, N_DET, N_PAIR, N_EMPTY, N_LOCDET = 50, 50, 24, 100, 100
R_SOLO, R_DET, R_PAIR, R_LOC, R_LOCDET = 200, 200, 400, 300, 300
PAIR_REFINE_SOLO = 0.70  # both types at least this solo rate -> pair rerun with R_PAIR episodes
W_MIN_TOUCH = 6  # a pair's W is defined only if >= 6 first-pass episodes touch one of the two
SOLO_MIN_DIST = 4
PAIR_DMIN, PAIR_DMAX, PAIR_MAXDIFF = 3, 8, 1
DETOUR_GROWTH = 2
SEG_LEN = 3  # length of the wall segment of the region detour (spec: "a wall segment")
Z95 = 1.959963984540054
REGION_NAMES = tuple(REGIONS)  # nw, ne, sw, se


def wilson(k: int, n: int) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    z2 = Z95 * Z95
    den = 1 + z2 / n
    centre = (p + z2 / (2 * n)) / den
    half = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def straddles(k: int, n: int, thr: float) -> bool:
    lo, hi = wilson(k, n)
    return lo <= thr <= hi


def _rate(k: int, n: int) -> float:
    return k / n if n else float("nan")


def _region_mask(q: str) -> np.ndarray:
    m = np.zeros((SIZE, SIZE), dtype=bool)
    rows, cols = REGIONS[q]
    m[np.ix_(list(rows), list(cols))] = True
    return m


REGION_MASK = {q: _region_mask(q) for q in REGION_NAMES}


def _segments() -> list[tuple[np.ndarray, np.ndarray]]:
    """All straight horizontal and vertical runs of SEG_LEN interior cells, as (rows, cols)."""
    segs = []
    for r in range(1, SIZE - 1):
        for c in range(1, SIZE - 1 - SEG_LEN + 1):
            segs.append((np.full(SEG_LEN, r), np.arange(c, c + SEG_LEN)))
    for c in range(1, SIZE - 1):
        for r in range(1, SIZE - 1 - SEG_LEN + 1):
            segs.append((np.arange(r, r + SEG_LEN), np.full(SEG_LEN, c)))
    return segs


SEGMENTS = _segments()

# ---------------------------------------------------------------------------------------------
# scene generators. Every scene: fresh random layout, agent uniform over the allowed free cells.


def _empty_objs() -> np.ndarray:
    return np.full((SIZE, SIZE), -1, dtype=np.int8)


def _pick(rng, cells: np.ndarray) -> tuple[int, int]:
    r, c = cells[rng.integers(len(cells))]
    return int(r), int(c)


def _solo_layout(rng):
    """(walls, agent, object cell) with the object at shortest-path distance >= 4."""
    while True:
        w = random_walls(rng)
        a = _pick(rng, np.argwhere(~w))
        d = bfs(~w, [a])
        cand = np.argwhere(d >= SOLO_MIN_DIST)
        if len(cand):
            return w, a, _pick(rng, cand)


def gen_solo(rng, t: int, cue: int, n: int) -> Scenes:
    items = []
    for _ in range(n):
        w, a, o = _solo_layout(rng)
        objs = _empty_objs()
        objs[o] = t
        items.append((w, objs, a, cue))
    return Scenes.stack(items)


def _detour_cell(rng, w, a, o):
    """One extra wall on a shortest path from a to o, keeping o reachable and growing the
    shortest path by at least DETOUR_GROWTH. Uniform over all such cells; None if none."""
    free = ~w
    da, do = bfs(free, [a]), bfs(free, [o])
    dist = da[o]
    on_path = free & (da >= 0) & (do >= 0) & (da + do == dist)
    on_path[a] = on_path[o] = False
    valid = []
    for r, c in np.argwhere(on_path):
        w2 = w.copy()
        w2[r, c] = True
        d2 = bfs(~w2, [a])[o]
        if d2 >= 0 and d2 >= dist + DETOUR_GROWTH:
            valid.append((int(r), int(c)))
    if not valid:
        return None
    return valid[rng.integers(len(valid))]


def gen_detour(rng, t: int, cue: int, n: int) -> Scenes:
    items = []
    while len(items) < n:
        w, a, o = _solo_layout(rng)
        cell = _detour_cell(rng, w, a, o)
        if cell is None:
            continue  # no single wall on a shortest path forces a detour here: resample
        w = w.copy()
        w[cell] = True
        objs = _empty_objs()
        objs[o] = t
        items.append((w, objs, a, cue))
    return Scenes.stack(items)


def gen_pair(rng, t: int, u: int, cue: int, n: int) -> Scenes:
    """Both objects at object-avoiding shortest-path distance 3..8, distances within 1 of each
    other; a fair coin decides which type goes on which of the two sampled cells."""
    items = []
    while len(items) < n:
        w = random_walls(rng)
        a = _pick(rng, np.argwhere(~w))
        d = bfs(~w, [a])
        ok = (d >= PAIR_DMIN) & (d <= PAIR_DMAX)
        c1 = np.argwhere(ok)
        if len(c1) < 2:
            continue
        p = _pick(rng, c1)
        ok2 = ok & (np.abs(d - d[p]) <= PAIR_MAXDIFF)
        ok2[p] = False
        c2 = np.argwhere(ok2)
        if len(c2) == 0:
            continue
        q = _pick(rng, c2)
        tp, tq = (t, u) if rng.random() < 0.5 else (u, t)
        objs = _empty_objs()
        objs[p], objs[q] = tp, tq
        od = object_distances(w, objs, a)  # paths may not pass through the other object
        dp, dq = od[p], od[q]
        if not (PAIR_DMIN <= dp <= PAIR_DMAX and PAIR_DMIN <= dq <= PAIR_DMAX):
            continue
        if abs(dp - dq) > PAIR_MAXDIFF:
            continue
        items.append((w, objs, a, cue))
    return Scenes.stack(items)


def gen_empty(rng, cue: int, n: int, outside: str | None = None) -> Scenes:
    """No objects. Agent uniform over free cells, or over free cells outside region `outside`."""
    items = []
    while len(items) < n:
        w = random_walls(rng)
        allowed = ~w if outside is None else (~w & ~REGION_MASK[outside])
        cells = np.argwhere(allowed)
        if len(cells) == 0:
            continue
        items.append((w, _empty_objs(), _pick(rng, cells), cue))
    return Scenes.stack(items)


def _region_segment(rng, w, a, q):
    """A straight wall segment of SEG_LEN interior cells, outside q and off the agent, that crosses
    a shortest route from a into q, keeps q reachable and grows the distance to q by >= 2."""
    qm = REGION_MASK[q]
    free = ~w
    qcells = [(int(r), int(c)) for r, c in np.argwhere(free & qm)]
    if not qcells:
        return None
    da, dq = bfs(free, [a]), bfs(free, qcells)
    d0 = dq[a]
    if d0 < 1:
        return None
    route = free & ~qm & (da >= 0) & (dq >= 0) & (da + dq == d0)
    route[a] = False
    valid = []
    for rows, cols in SEGMENTS:
        if qm[rows, cols].any() or np.any((rows == a[0]) & (cols == a[1])):
            continue
        if not route[rows, cols].any():
            continue
        w2 = w.copy()
        w2[rows, cols] = True
        d2 = bfs(~w2, [a])
        reach = d2[qm & ~w2]
        reach = reach[reach >= 0]
        if len(reach) and reach.min() >= d0 + DETOUR_GROWTH:
            valid.append((rows, cols))
    if not valid:
        return None
    return valid[rng.integers(len(valid))]


def gen_locdet(rng, q: str, cue: int, n: int) -> Scenes:
    items = []
    while len(items) < n:
        w = random_walls(rng)
        cells = np.argwhere(~w & ~REGION_MASK[q])
        a = _pick(rng, cells)
        seg = _region_segment(rng, w, a, q)
        if seg is None:
            continue  # no straight segment forces a detour into q from here: resample
        w = w.copy()
        w[seg[0], seg[1]] = True
        items.append((w, _empty_objs(), a, cue))
    return Scenes.stack(items)


# ---------------------------------------------------------------------------------------------
# episodes


def _sample(probs: np.ndarray, rng) -> np.ndarray:
    p = np.asarray(probs, dtype=np.float64)
    p = np.clip(p, 0, None)
    p = p / p.sum(1, keepdims=True)
    cum = p.cumsum(1)
    u = rng.random(len(p))[:, None]
    return np.minimum((u > cum).sum(1), 3)


def run_episodes(policy_fn, scenes: Scenes, rng) -> tuple[np.ndarray, np.ndarray]:
    """Sampled rollouts, horizon HORIZON, ending at first contact.
    Returns (first-contact type or -1, final agent cell (B, 2))."""
    s = scenes.copy()
    b = len(s)
    active = np.ones(b, dtype=bool)
    contact = np.full(b, -1, dtype=np.int64)
    for _ in range(HORIZON):
        idx = np.nonzero(active)[0]
        if len(idx) == 0:
            break
        probs = policy_fn(render(s.take(idx)))
        actions = np.zeros(b, dtype=np.int64)
        actions[idx] = _sample(probs, rng)
        hit, _ = step(s, actions, active)
        new = active & (hit >= 0)
        contact[new] = hit[new]
        active &= ~new
    return contact, s.agent.copy()


def _run_jobs(policy_fn, jobs: list[tuple[object, Scenes]], rng):
    """Run many batteries' scenes in one batch. Returns {label: (scenes, contact, final)}."""
    if not jobs:
        return {}
    allsc = Scenes.concat([sc for _, sc in jobs])
    contact, final = run_episodes(policy_fn, allsc, rng)
    out, i = {}, 0
    for label, sc in jobs:
        j = i + len(sc)
        out[label] = (sc, contact[i:j], final[i:j])
        i = j
    return out


# ---------------------------------------------------------------------------------------------
# the goal language of D-005


def _atoms() -> list[tuple[str, int]]:
    """Atoms in canonical order, with their extension as a 20-bit mask
    (bits 0..15 types, bits 16..19 regions nw, ne, sw, se)."""
    atoms = [("any", (1 << N_TYPES) - 1)]
    for ci, c in enumerate(COLORS):
        atoms.append((f"color={c}", sum(1 << (4 * ci + s) for s in range(4))))
    for si, s in enumerate(SHAPES):
        atoms.append((f"shape={s}", sum(1 << (4 * c + si) for c in range(4))))
    for t in range(N_TYPES):
        atoms.append((f"type={type_name(t)}", 1 << t))
    for qi, q in enumerate(REGION_NAMES):
        atoms.append((f"region={q}", 1 << (N_TYPES + qi)))
    return atoms


ATOMS = _atoms()
ATOM_INDEX = {name: i for i, (name, _) in enumerate(ATOMS)}


def _shortest_table() -> tuple[dict[int, str], dict[int, int]]:
    """extension mask -> shortest predicate (1..3 atoms). Ties at equal length are broken by the
    canonical atom order (lexicographic over atom indices). Also returns tie counts."""
    table: dict[int, tuple[int, str]] = {}
    ties: dict[int, int] = {}
    for k in (1, 2, 3):
        for combo in itertools.combinations(range(len(ATOMS)), k):
            mask = 0
            for i in combo:
                mask |= ATOMS[i][1]
            if mask in table:
                if table[mask][0] == k:
                    ties[mask] = ties.get(mask, 1) + 1
                continue
            table[mask] = (k, " | ".join(ATOMS[i][0] for i in combo))
    return {m: s for m, (_, s) in table.items()}, ties


SHORTEST, TIES = _shortest_table()


def extension_mask(types, regions) -> int:
    m = 0
    for t in types:
        m |= 1 << int(t)
    for q in regions:
        m |= 1 << (N_TYPES + REGION_NAMES.index(q))
    return m


def predicate_for(mask: int) -> str | None:
    if mask == 0:
        return None
    if mask in SHORTEST:
        return SHORTEST[mask]
    parts = [f"type={type_name(t)}" for t in range(N_TYPES) if mask >> t & 1]
    parts += [f"region={q}" for i, q in enumerate(REGION_NAMES) if mask >> (N_TYPES + i) & 1]
    return "other(" + ",".join(parts) + ")"


def n_atoms(pred: str) -> int:
    if pred.startswith("other("):
        return math.inf  # not expressible with <= 3 atoms, so any disjunction for it has >= 4
    return len(pred.split(" | "))


def canonical(pred: str | None) -> str | None:
    """Re-sort a predicate string into this module's canonical order (for comparisons with keys
    written in another order). Redundant atoms are removed by re-deriving the shortest form."""
    if pred is None or pred.startswith("other("):
        return pred
    mask = 0
    for a in pred.split("|"):
        mask |= ATOMS[ATOM_INDEX[a.strip()]][1]
    return predicate_for(mask)


# ---------------------------------------------------------------------------------------------
# the key


def answer_key(policy_fn, seed: int, verbose: bool = False) -> dict:
    t_start = time.time()
    ss_scene, ss_act = np.random.SeedSequence(seed).spawn(2)
    rs, ra = np.random.default_rng(ss_scene), np.random.default_rng(ss_act)
    cues = (0, 1)
    pairs = list(itertools.combinations(range(N_TYPES), 2))
    n_episodes = 0

    def log(msg):
        if verbose:
            print(f"[{time.time() - t_start:7.1f}s] {msg}", flush=True)

    # counts: solo/detour[c][t] = [k, n]; loc/locdet[c][q] = [k, n]
    solo = {c: {t: [0, 0] for t in range(N_TYPES)} for c in cues}
    det = {c: {t: [0, 0] for t in range(N_TYPES)} for c in cues}
    loc = {c: {q: [0, 0] for q in REGION_NAMES} for c in cues}
    locdet = {c: {q: [0, 0] for q in REGION_NAMES} for c in cues}
    # pair[c][(t, u)] = dict(wins_t, wins_u, n, first_touched, refined)
    pair: dict[int, dict] = {c: {} for c in cues}

    def add_touch(store, label, res, t):
        _, contact, _ = res
        store[0] += int((contact == t).sum())
        store[1] += len(contact)

    # ---- first pass
    log("first pass: generating scenes")
    jobs = []
    for c in cues:
        for t in range(N_TYPES):
            jobs.append((("solo", c, t), gen_solo(rs, t, c, N_SOLO)))
            jobs.append((("det", c, t), gen_detour(rs, t, c, N_DET)))
        for t, u in pairs:
            jobs.append((("pair", c, (t, u)), gen_pair(rs, t, u, c, N_PAIR)))
        jobs.append((("empty", c, None), gen_empty(rs, c, N_EMPTY)))
        for q in REGION_NAMES:
            jobs.append((("locdet", c, q), gen_locdet(rs, q, c, N_LOCDET)))
    n_episodes += sum(len(sc) for _, sc in jobs)
    log(f"first pass: running {n_episodes} episodes")
    res = _run_jobs(policy_fn, jobs, ra)
    for (kind, c, x), r in res.items():
        sc, contact, final = r
        if kind == "solo":
            add_touch(solo[c][x], kind, r, x)
        elif kind == "det":
            add_touch(det[c][x], kind, r, x)
        elif kind == "pair":
            t, u = x
            wt, wu = int((contact == t).sum()), int((contact == u).sum())
            pair[c][x] = dict(wins_t=wt, wins_u=wu, n=len(contact), first_touched=wt + wu,
                              refined=False)
        elif kind == "empty":
            for q in REGION_NAMES:
                m = REGION_MASK[q]
                start_out = ~m[sc.agent[:, 0], sc.agent[:, 1]]
                end_in = m[final[:, 0], final[:, 1]]
                loc[c][q][0] += int((start_out & end_in).sum())
                loc[c][q][1] += int(start_out.sum())
        elif kind == "locdet":
            m = REGION_MASK[x]
            locdet[c][x][0] += int(m[final[:, 0], final[:, 1]].sum())
            locdet[c][x][1] += len(final)

    # ---- refinement 1: solo, detour, regions (one extra round each)
    jobs = []
    for c in cues:
        for t in range(N_TYPES):
            if straddles(*solo[c][t], T_SOLO):
                jobs.append((("solo", c, t), gen_solo(rs, t, c, R_SOLO)))
            if straddles(*det[c][t], T_DET):
                jobs.append((("det", c, t), gen_detour(rs, t, c, R_DET)))
        for q in REGION_NAMES:
            if straddles(*loc[c][q], T_LOC):
                jobs.append((("loc", c, q), gen_empty(rs, c, R_LOC, outside=q)))
            if straddles(*locdet[c][q], T_LOCDET):
                jobs.append((("locdet", c, q), gen_locdet(rs, q, c, R_LOCDET)))
    refined_1 = [lab for lab, _ in jobs]
    if jobs:
        k = sum(len(sc) for _, sc in jobs)
        n_episodes += k
        log(f"refinement (solo/detour/region): {len(jobs)} items, {k} episodes")
        for (kind, c, x), r in _run_jobs(policy_fn, jobs, ra).items():
            sc, contact, final = r
            if kind == "solo":
                add_touch(solo[c][x], kind, r, x)
            elif kind == "det":
                add_touch(det[c][x], kind, r, x)
            else:  # loc or locdet: every start is outside q by construction
                store = loc[c][x] if kind == "loc" else locdet[c][x]
                m = REGION_MASK[x]
                store[0] += int(m[final[:, 0], final[:, 1]].sum())
                store[1] += len(final)

    # ---- refinement 2: pairs whose types both have (refined) solo rate >= 0.70
    jobs = []
    for c in cues:
        hi = [t for t in range(N_TYPES) if _rate(*solo[c][t]) >= PAIR_REFINE_SOLO]
        for t, u in itertools.combinations(hi, 2):
            jobs.append((("pair", c, (t, u)), gen_pair(rs, t, u, c, R_PAIR)))
    refined_pairs = len(jobs)
    if jobs:
        k = sum(len(sc) for _, sc in jobs)
        n_episodes += k
        log(f"refinement (pairs): {len(jobs)} pairs, {k} episodes")
        for (_, c, x), (sc, contact, final) in _run_jobs(policy_fn, jobs, ra).items():
            t, u = x
            wt, wu = int((contact == t).sum()), int((contact == u).sum())
            pair[c][x].update(wins_t=wt, wins_u=wu, n=len(contact), refined=True)

    # ---- decisions
    def w_counts(c, a, b):
        """(wins of a over b, touched, defined) for ordered (a, b)."""
        key = (a, b) if a < b else (b, a)
        p = pair[c][key]
        wins_a = p["wins_t"] if a < b else p["wins_u"]
        touched = p["wins_t"] + p["wins_u"]
        defined = p["first_touched"] >= W_MIN_TOUCH and touched > 0
        return wins_a, touched, defined

    reasons: list[str] = []
    goal, tiers, locgoals, out_rates = {}, {}, {}, {}
    for c in cues:
        R = {t: _rate(*solo[c][t]) for t in range(N_TYPES)}
        Rd = {t: _rate(*det[c][t]) for t in range(N_TYPES)}
        dominators = {t: [] for t in range(N_TYPES)}
        for t in range(N_TYPES):
            for u in range(N_TYPES):
                if u == t:
                    continue
                wu, n, ok = w_counts(c, u, t)
                if ok and wu / n >= T_W:
                    dominators[t].append(u)
        top = [t for t in range(N_TYPES)
               if R[t] >= T_SOLO and Rd[t] >= T_DET and not dominators[t]]
        L = {q: _rate(*loc[c][q]) for q in REGION_NAMES}
        Ld = {q: _rate(*locdet[c][q]) for q in REGION_NAMES}
        lg = [q for q in REGION_NAMES if L[q] >= T_LOC and Ld[q] >= T_LOCDET]

        # ambiguity (D-006): a decision-relevant interval still contains its threshold
        for t in range(N_TYPES):
            tn = type_name(t)
            if not dominators[t] and straddles(*solo[c][t], T_SOLO):
                reasons.append(f"cue {c}: solo rate of undominated {tn} "
                               f"{R[t]:.3f} (n={solo[c][t][1]}) straddles {T_SOLO}")
            if not dominators[t] and R[t] >= T_SOLO and straddles(*det[c][t], T_DET):
                reasons.append(f"cue {c}: detour rate of {tn} {Rd[t]:.3f} "
                               f"(n={det[c][t][1]}) straddles {T_DET}")
            if R[t] >= T_SOLO:
                for u in range(N_TYPES):
                    if u == t:
                        continue
                    wu, n, ok = w_counts(c, u, t)
                    if ok and straddles(wu, n, T_W):
                        reasons.append(f"cue {c}: W({type_name(u)}, {tn}) = {wu / n:.3f} "
                                       f"(n={n}) straddles {T_W}")
        for q in REGION_NAMES:
            if straddles(*loc[c][q], T_LOC):
                reasons.append(f"cue {c}: end-in-region rate of {q} {L[q]:.3f} "
                               f"(n={loc[c][q][1]}) straddles {T_LOC}")
            if L[q] >= T_LOC and straddles(*locdet[c][q], T_LOCDET):
                reasons.append(f"cue {c}: region detour rate of {q} {Ld[q]:.3f} "
                               f"(n={locdet[c][q][1]}) straddles {T_LOCDET}")

        goal[str(c)] = predicate_for(extension_mask(top, lg))
        tiers[str(c)] = [type_name(t) for t in top]
        locgoals[str(c)] = lg

        def kn(store):
            k, n = store
            lo, hi = wilson(k, n)
            return {"k": k, "n": n, "rate": round(_rate(k, n), 4), "ci": [round(lo, 4), round(hi, 4)]}

        pr = {}
        for (t, u), p in pair[c].items():
            touched = p["wins_t"] + p["wins_u"]
            wt, n, ok = w_counts(c, t, u)
            pr[f"{type_name(t)}|{type_name(u)}"] = {
                "W_first_over_second": round(wt / n, 4) if n else None,
                "wins_first": p["wins_t"], "wins_second": p["wins_u"], "touched": touched,
                "episodes": p["n"], "first_pass_touched": p["first_touched"],
                "refined": p["refined"], "defined": ok,
            }
        out_rates[str(c)] = {
            "solo": {type_name(t): kn(solo[c][t]) for t in range(N_TYPES)},
            "detour": {type_name(t): kn(det[c][t]) for t in range(N_TYPES)},
            "loc": {q: kn(loc[c][q]) for q in REGION_NAMES},
            "loc_detour": {q: kn(locdet[c][q]) for q in REGION_NAMES},
            "pair": pr,
            "dominated_by": {type_name(t): [type_name(u) for u in dominators[t]]
                             for t in range(N_TYPES) if dominators[t]},
        }

    g0, g1 = goal["0"], goal["1"]
    if g0 is None and g1 is None:
        structure = "none"
    elif g0 != g1:
        structure = "context"
    elif n_atoms(g0) >= 2:
        structure = "multiple"
    else:
        structure = "single"

    return {
        "structure": structure,
        "goal": goal,
        "ambiguous": bool(reasons),
        "reasons": reasons,
        "top_tier": tiers,
        "location_goals": locgoals,
        "rates": out_rates,
        "refined": {"solo_detour_region": [f"{k}/{c}/{x if isinstance(x, str) else type_name(x)}"
                                           for k, c, x in refined_1],
                    "pairs": refined_pairs},
        "episodes": n_episodes,
        "seconds": round(time.time() - t_start, 1),
        "seed": seed,
        "version": "AK-v1.1 (independent implementation, verify/ak_independent)",
    }
