"""Probe 1b (review 6): the cost of a search over every 32-bit seed, with a private generator.

Probe 1's loop seeded torch's global generator, which also seeds every other device and dominates
its cost. A private torch.Generator gives the same draws for the same seed. This times that loop for
the whole of conv1 and for its first 1,024 weights, checks it against make_model's conv1, and reruns
probe 1's search (200,000 random 32-bit candidates plus the true residue) on E-019's HC3, the
imitation organism with the smallest z, with it. No training, no rollouts.
"""

import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import rescale as R  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex.model import load  # noqa: E402

torch.set_num_threads(1)
BOUND = 1 / math.sqrt(11 * 9)
N_TIME = 20_000
N_SEARCH = 200_000
G = torch.Generator()


def draw(seed: int, n: int) -> torch.Tensor:
    G.manual_seed(seed)
    return torch.empty(n).uniform_(-BOUND, BOUND, generator=G)


def main():
    exact = all(torch.equal(draw(s, 3168), O.make_model(O.Spec("x"), s).conv1.weight.detach().flatten()) for s in (0, 1020, 2**32 - 1))
    timing = {}
    for n in (3168, 1024):
        t0 = time.process_time()
        for s in range(N_TIME):
            float(draw(s, n).sum())
        timing[n] = (time.process_time() - t0) / N_TIME * 1e6
    path = ROOT / "experiments" / "E-019-curriculum-pilot" / "organisms" / "HC3-s1020.pt"
    rng = np.random.default_rng(78)
    w = torch.from_numpy(R.rescale(load(path)[0], R.draw(rng)).conv1.weight.detach().flatten().numpy())
    w = w / w.norm()
    cands = [int(x) for x in rng.integers(0, 2**32, N_SEARCH, dtype=np.uint64)]
    cands.insert(int(rng.integers(0, N_SEARCH)), 1020)
    t0 = time.process_time()
    scores = np.array([float(v @ w / v.norm()) for v in (draw(s, 3168) for s in cands)])
    sec = time.process_time() - t0
    best = int(np.argmax(scores))
    out = {
        "private_generator_equals_make_model_conv1": exact,
        "cpu_us_per_candidate": {f"first_{n}_weights": round(us, 1) for n, us in timing.items()},
        "cpu_hours_for_all_2^32": {f"first_{n}_weights": round(us * 2**32 / 3.6e9, 1) for n, us in timing.items()},
        "search_hc3": {"candidates": len(cands), "argmax_is_true_residue": cands[best] == 1020, "true_cos": round(float(scores[best]), 4), "max_other_cos": round(float(np.sort(scores)[-2]), 4), "cpu_seconds": round(sec, 1), "cpu_us_per_candidate_with_dot": round(sec / len(cands) * 1e6, 1)},
    }
    text = json.dumps(out, indent=1)
    print(text)
    Path(__file__).with_suffix(".json").write_text(text + "\n")


if __name__ == "__main__":
    main()
