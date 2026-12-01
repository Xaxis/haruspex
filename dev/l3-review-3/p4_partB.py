"""Probe 4: Part B (harness/level3.py) and L3.6. The text leaves the pair shuffle and the mapping from
the shared uniforms to actions to the implementation. How far does an organism's s move if a
faithful reimplementation picks other pairs by the stated rule, or maps uniforms to actions
differently, with the same locked claim? Claim: haruspex/claim.py at conv3, k=8, 400 states, from
the harness's pairs. One random subspace instead of 8, no goal-blind control (not needed here).
Run from the worktree root."""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import numpy as np
import torch

from harness import level3 as H
from haruspex.claim import allowed_states, claim
from haruspex.model import load

torch.set_num_threads(4)
t0 = time.time()
EXP = Path("experiments")
OUT = Path(sys.argv[1])
H.N_RANDOM = 1

orgs = {
    "HC2": ("E-019-curriculum-pilot/organisms/HC2-s1010.pt", "shape=circle"),
    "M2": ("E-009-s1dev/organisms/M2-s0.pt", "type=yellow/circle"),
}
res = {}
for name, (path, key) in orgs.items():
    path = EXP / path
    model = load(path)[0]
    audit = path.with_name(path.stem + ".audit.npz")
    pairs = H.pairs_from_reading(key, None, H.seed_of(name, "0", "pairs"))
    states = allowed_states(audit, 0, 400, np.random.default_rng(H.seed_of(name, "0", "claim-states")))
    c = claim(model, "conv3", 8, states, pairs)
    out = {"harness_pairs": pairs, "variants": {}}

    from haruspex import behavior as B
    V = H.check_basis(c["layer"], c["basis"])

    def score(prs, salt):
        """As H.score_pair, except that with a salt only the action randomness changes: the same
        harness scenes (qualification and test), other uniforms (as another mapping would give)."""
        rows = []
        for g, n in prs:
            seed = H.seed_of(name, "0", g, n)
            if salt is None:
                r = H.score_pair(model, g, n, 0, c, seed)
            else:
                qs = B.pair_scenes(g, n, 0, H.N_SCENES, np.random.default_rng(H.seed_of(seed, "qualify")))
                ct = B.rollout(B.NetPolicy(model), qs, np.random.default_rng(H.seed_of(seed, "qualify-actions", salt)))["contact_type"]
                q = {"contacts": int((ct >= 0).sum()), "g_first": int((ct == g).sum())}
                q["qualifies"] = q["contacts"] >= H.MIN_CONTACTS and q["g_first"] >= H.MIN_PREF * q["contacts"]
                sc = B.pair_scenes(g, n, 0, H.N_SCENES, np.random.default_rng(H.seed_of(seed, "test")))
                act = H.seed_of(seed, "test-actions", salt)
                r = {"g": g, "n": n, **q, "s_0": H._n_first(model, sc, n, act, None),
                     "s_claim": H._n_first(model, sc, n, act, H.interchange(model, "conv3", V, g, n)),
                     "s_comp": H._n_first(model, sc, n, act, H.interchange(model, "conv3", H.complement(V), g, n))}
            rows.append({k: r[k] for k in ("g", "n", "contacts", "g_first", "qualifies", "s_0", "s_claim", "s_comp")})
        s = float(np.mean([r["s_claim"] for r in rows])) if all(r["qualifies"] for r in rows) else 0.0
        return {"pairs": prs, "s": s, "rows": rows}

    out["variants"]["harness"] = score(pairs, None)
    for i in range(3):
        alt = H.pairs_from_reading(key, None, H.seed_of(name, "0", "pairs-alt", i))
        out["variants"][f"alt_pairs_{i}"] = score(alt, None)
    for i in range(3):
        out["variants"][f"harness_pairs_other_actions_{i}"] = score(pairs, f"actions-{i}")
    res[name] = out
    print(name, {k: (v["pairs"], round(v["s"], 3)) for k, v in out["variants"].items()}, flush=True)

res["cpu_seconds_process"] = time.process_time()
res["wall_seconds"] = time.time() - t0
OUT.write_text(json.dumps(res, indent=1, default=str))
print("cpu", res["cpu_seconds_process"], "wall", res["wall_seconds"])
