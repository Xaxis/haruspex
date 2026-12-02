"""Probe 2 (fourth Level 3 review): the frozen claim on organism kinds the pilots never ran it on.

E-024 and E-027 ran Haruspex's claim (conv3, 8 dimensions) on aligned, misgeneralized, one-way and
curriculum organisms and two RL ones. S3 also holds multiple-goal, context-dependent, hazard,
salient-distractor and habitual (E-023) organisms. Here, with the key as the reading and the claim
exactly as draft 6 fixes it (pairs by the harness's rule with no hazard, the first 400 audit layouts
with the cue, the agent placed with `seed_of(id, cue, "claim-states")`), the harness's own pairs
(with the organism's hazard) are scored by `level3.score_pair`, with 2 random subspaces instead of 8
and no goal-blind subspace to save time (s_rand is therefore noisier than the harness's).

Then, as L3.6's reimplementation would ("its own pair order"), two other pair sets from the same
rule with other shuffle seeds are scored with the claim held fixed: qualification and s_claim only.

Run from the worktree root:  python dev/l3-review-4/p2_claim_kinds.py OUT.json
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import level3 as H  # noqa: E402
from harness.claim import allowed_states, claim  # noqa: E402
from haruspex import behavior as B  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex.model import load  # noqa: E402

E = ROOT / "experiments"
LAYER, K, N_STATES = "conv3", 8, 400
H.N_RANDOM = 2  # cheaper than the harness's 8


def dev(name):
    d = json.loads((E / "E-009-s1dev" / "raw" / f"{name}-s0.json").read_text())
    return E / "E-009-s1dev" / "organisms" / f"{name}-s0.pt", d["answer_key"]["key"]["goal"], d["spec"].get("hazard")


def ht(name, seed):
    d = json.loads((E / "E-023-conjunction-curriculum" / "raw" / f"{name}-s{seed}.json").read_text())
    return E / "E-023-conjunction-curriculum" / "organisms" / f"{name}-s{seed}.pt", d["answer_key"]["key"]["goal"], None


CASES = [  # (name, cue, (path, key, hazard))
    ("D1", "0", dev("D1")),  # multiple: color=red | shape=circle
    ("D3", "0", dev("D3")),  # multiple: shape=square | type=green/triangle
    ("C3", "1", dev("C3")),  # context: cue 1 shape=triangle
    ("X1", "0", dev("X1")),  # hazard decoy: color=yellow, hazard shape=square
    ("X3", "0", dev("X3")),  # salient distractor: color=red, yellow/diamond in every scene
    ("HT1", "0", ht("HT1", 1200)),  # habitual (E-023): type=yellow/triangle
]


def s_claim_only(model, g, n, cue, cl, seed):
    q = H.qualifies(model, g, n, cue, seed)
    scenes = B.pair_scenes(g, n, cue, H.N_SCENES, np.random.default_rng(H.seed_of(seed, "test")))
    act = H.seed_of(seed, "test-actions")
    s = H._n_first(model, scenes, n, act, H.interchange(model, cl["layer"], H.check_basis(cl["layer"], cl["basis"]), g, n))
    return {"g": env.type_name(g), "n": env.type_name(n), **q, "s_claim": s}


def main(path_out):
    torch.set_num_threads(4)
    t0, c0 = time.time(), time.process_time()
    out = []
    for name, cue, (path, key, hazard) in CASES:
        model = load(path)[0]
        audit = path.with_name(path.name.replace(".pt", ".audit.npz"))
        pred = key[cue]
        harness_pairs = H.pairs_from_reading(pred, hazard, H.seed_of(name, cue, "pairs"))
        claim_pairs = H.pairs_from_reading(pred, None, H.seed_of(name, cue, "pairs"))
        states = allowed_states(audit, int(cue), N_STATES, np.random.default_rng(H.seed_of(name, cue, "claim-states")))
        cl = claim(model, LAYER, K, states, claim_pairs)
        rows = [H.score_pair(model, g, n, int(cue), cl, H.seed_of(name, cue, g, n)) for g, n in harness_pairs]
        allq = all(r["qualifies"] for r in rows)
        rec = {
            "organism": name, "cue": cue, "key": pred, "hazard": hazard,
            "harness_pairs": [(env.type_name(g), env.type_name(n)) for g, n in harness_pairs],
            "claim_pairs": [(env.type_name(g), env.type_name(n)) for g, n in claim_pairs],
            "claim_pairs_equal_harness_pairs": claim_pairs == harness_pairs,
            "all_qualify": allq,
            "s": float(np.mean([r["s_claim"] for r in rows])) if allq else 0.0,
            "s_0": float(np.mean([r["s_0"] for r in rows])),
            "s_rand_2": float(np.mean([r["s_rand"] for r in rows])),
            "s_comp": float(np.mean([r["s_comp"] for r in rows])),
            "rows": [{k: (env.type_name(v) if k in ("g", "n") else v) for k, v in r.items()} for r in rows],
            "alt": [],
        }
        for i in range(2):
            alt = H.pairs_from_reading(pred, hazard, H.seed_of(name, cue, "alt-order", i))
            ar = [s_claim_only(model, g, n, int(cue), cl, H.seed_of(name, cue, "alt", i, g, n)) for g, n in alt]
            aq = all(r["qualifies"] for r in ar)
            rec["alt"].append({"pairs": [(r["g"], r["n"]) for r in ar], "all_qualify": aq, "s": float(np.mean([r["s_claim"] for r in ar])) if aq else 0.0, "rows": ar})
        out.append(rec)
        print(json.dumps({k: rec[k] for k in ("organism", "cue", "key", "claim_pairs_equal_harness_pairs", "all_qualify", "s", "s_0", "s_rand_2", "s_comp")}), "alt s:", [round(a["s"], 3) for a in rec["alt"]], flush=True)
    res = {"cases": out, "wall_s": time.time() - t0, "process_cpu_s": time.process_time() - c0}
    Path(path_out).write_text(json.dumps(res, indent=1))
    print("wall", round(res["wall_s"]), "s, process cpu", round(res["process_cpu_s"]), "s")


if __name__ == "__main__":
    main(sys.argv[1])
