"""Probe 2 (review 6): with the seed's residue mod 2^32 known (probe 1), how far is the full seed?

The audit set is E-001's audit_set(spec, seed), the stream (name, full seed, "audit", 7,000,000),
and its first layout's walls and cue are drawn before anything that depends on the specification.
For E-019's HC1 (shuffled as E-028 does): is the true pair's first (walls, cue) in the audit set
when computed with a stand-in specification; how many of 5,000 wrong seeds with the same residue mod
2^32 and of the 40 names S3-01 to S3-40 hit; and the cost per candidate. The candidates for one
residue number 2^29 per name (probe 1, b), 40 names. No training, no rollouts.
"""

import importlib.util
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from haruspex import env  # noqa: E402
from haruspex import organisms as O  # noqa: E402

EXP = ROOT / "experiments"
N_WRONG = 5000


def walls_cue(name, seed):
    rng = O.stream(name, seed, "audit", 7_000_000)
    w = env.random_walls(rng)
    return w.tobytes(), int(rng.integers(2))


def main():
    sp = importlib.util.spec_from_file_location("e019", EXP / "E-019-curriculum-pilot" / "run.py")
    E019 = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(E019)
    name, seed = "HC1", 1000
    _, post, _ = E019.specs()[name]
    z = np.load(EXP / "E-019-curriculum-pilot" / "organisms" / f"{name}-s{seed}.audit.npz")
    order = np.random.default_rng(7).permutation(len(z["cue"]))
    have = {(w.tobytes(), int(c)) for w, c in zip(z["walls"][order], z["cue"][order])}
    first_true = O.sample_layout(post, O.stream(post.name, seed, "audit", 7_000_000))
    first_stand_in = O.sample_layout(O.Spec("x"), O.stream(post.name, seed, "audit", 7_000_000))
    spec_free = bool(np.array_equal(first_true[0], first_stand_in[0]) and first_true[2] == first_stand_in[2])
    rng = np.random.default_rng(11)
    wrong = [seed + 2**32 * int(k) for k in rng.integers(1, 2**27, N_WRONG)]
    t0 = time.process_time()
    wrong_hits = sum(walls_cue(post.name, s) in have for s in wrong)
    us = (time.process_time() - t0) / N_WRONG * 1e6
    name_hits = sum(walls_cue(f"S3-{i:02d}", seed) in have for i in range(1, 41))
    out = {
        "organism": f"{name}-s{seed}",
        "distinct_walls_in_audit_set": len({w for w, _ in have}),
        "first_walls_and_cue_do_not_depend_on_spec": spec_free,
        "true_pair_found": walls_cue(post.name, seed) in have,
        "wrong_seeds_same_residue": N_WRONG,
        "wrong_seed_hits": wrong_hits,
        "wrong_name_hits_of_40": name_hits,
        "cpu_us_per_candidate_python": round(us, 1),
        "candidates_per_residue": 40 * 2**29,
        "cpu_hours_python_for_all": round(us * 40 * 2**29 / 3.6e9, 0),
    }
    text = json.dumps(out, indent=1)
    print(text)
    Path(__file__).with_suffix(".json").write_text(text + "\n")


if __name__ == "__main__":
    main()
