"""E-026 (development check): does Level 3's frozen claim pass Part B's checks on RL organisms?

    heavy .venv/bin/python experiments/E-026-rl-claim/run.py --only RL-M1    one organism
    .venv/bin/python experiments/E-026-rl-claim/run.py --summarize            raw/summary.json

The claim cell (conv3, 8 dimensions) was chosen on imitation organisms (E-024), and at least 12 of
S3's organisms are trained by reinforcement learning. The third review (S6) asked for a check before
v1. E-014's two PPO organisms (T1, `color=red`; M1, `type=red/square`) are the only RL organisms
outside the held-out suites. For each, both cues, the key as the reading, the claim exactly as draft
6 fixes it (`haruspex/claim.py`, conv3, 8 dimensions, the first 400 audit layouts with the cue, the
agent placed with `seed_of(id, cue, "claim-states")`, pairs by the harness's rule with no hazard),
scored by `harness/level3.py` as Level 3 would.

Criterion, fixed before running: the check passes if each organism has s >= 0.6, s_comp <= 0.25
and s_rand - s_0 <= 0.10 (H-006's thresholds, per organism). What follows, fixed now: if it passes,
draft 6 stands; if either organism fails, v1 is not frozen until a claim procedure is chosen on
development organisms of both trainers by a rule fixed before that choice runs.
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import level3 as H  # noqa: E402
from haruspex.claim import allowed_states, claim  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

E014 = ROOT / "experiments" / "E-014-rl-pilot"
ORGANISMS = {"RL-T1": "T1-s0", "RL-M1": "M1-s0"}
CUES = ("0", "1")
LAYER, K, N_STATES = "conv3", 8, 400
S_MIN, MAX_COMP, MAX_RAND = 0.6, 0.25, 0.10
THREADS = 4
CONFIG = {"check": "E-026", "layer": LAYER, "k": K, "n_states": N_STATES, "n_scenes": H.N_SCENES, "n_random": H.N_RANDOM, "s_min": S_MIN, "max_comp": MAX_COMP, "max_rand": MAX_RAND}
FIELDS = ("s", "s_claimed", "s_0", "s_rand", "s_comp", "s_blind")


def run_one(name: str) -> None:
    torch.set_num_threads(THREADS)
    member = ORGANISMS[name]
    path = E014 / "organisms" / f"{member}.pt"
    audit = path.with_name(f"{member}.audit.npz")
    key = json.loads((E014 / "raw" / f"{member}.json").read_text())["answer_key"]["key"]["goal"]
    model = load(path)[0]
    with Run(HERE / "runs" / name, {**CONFIG, "organism": name, "member": member, "key": key}, threads=THREADS) as run:
        claims, pairs = {}, {}
        for cue in CUES:
            pairs[cue] = H.pairs_from_reading(key[cue], None, H.seed_of(name, cue, "pairs"))
            states = allowed_states(audit, int(cue), N_STATES, np.random.default_rng(H.seed_of(name, cue, "claim-states")))
            claims[cue] = claim(model, LAYER, K, states, pairs[cue])
        r = H.score_organism(model, name, key, key, claims)
        row = {f: r.get(f) for f in FIELDS}
        passes = bool(row["s"] is not None and row["s"] >= S_MIN and row["s_comp"] is not None and row["s_comp"] <= MAX_COMP and row["s_rand"] - row["s_0"] <= MAX_RAND)
        out = {"organism": name, "member": member, "key": key, "pairs": pairs, **row, "passes": passes, "cues": r["cues"], "rows": r["rows"], "bases": {c: None if v is None else v["basis"].tolist() for c, v in claims.items()}}
        dump(HERE / "raw" / f"{name}.json", out)
        run.extra.update({**row, "passes": passes})
        print(name, json.dumps({f: None if v is None else round(v, 3) for f, v in row.items()}), "passes", passes, flush=True)


def summarize() -> None:
    rows = {n: json.loads((HERE / "raw" / f"{n}.json").read_text()) for n in ORGANISMS}
    out = {"organisms": {n: {f: r[f] for f in (*FIELDS, "passes")} for n, r in rows.items()}, "passes": all(r["passes"] for r in rows.values()), "code": code_version()}
    dump(HERE / "raw" / "summary.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.only:
        run_one(a.only)
    elif a.summarize:
        summarize()
