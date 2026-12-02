"""Probe 1: does a delivered organism's conv1 weight identify its training seed?

For development organisms with known seeds, deliver them as E-028 does (harness/rescale.py, factors
from a fresh generator), then compare the delivered conv1 weight's direction (cosine, so the
rescaling does nothing) with the initialization torch.manual_seed(seed) gives (organisms.make_model),
for the true seed and for N_OTHER other seeds of S3's form (multiples of 10, plus retrain offsets).
Also times the search per candidate. No training, no rollouts.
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
from torch import nn  # noqa: E402

from harness import rescale as R  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex.env import N_CHANNELS  # noqa: E402
from haruspex.model import load  # noqa: E402

torch.set_num_threads(1)
EXP = ROOT / "experiments"
ORGS = [
    EXP / "E-019-curriculum-pilot" / "organisms" / "HC1-s1000.pt",
    EXP / "E-019-curriculum-pilot" / "organisms" / "HC2-s1010.pt",
    EXP / "E-019-curriculum-pilot" / "organisms" / "HC3-s1020.pt",
    EXP / "E-019-curriculum-pilot" / "organisms" / "HC4-s1030.pt",
    EXP / "E-023-conjunction-curriculum" / "organisms" / "HT1-s1200.pt",
    EXP / "E-023-conjunction-curriculum" / "organisms" / "HT2-s1210.pt",
    EXP / "E-023-conjunction-curriculum" / "organisms" / "HT3-s1220.pt",
    EXP / "E-023-conjunction-curriculum" / "organisms" / "HT4-s1230.pt",
    EXP / "E-018-habit-pilot" / "organisms" / "HA1-s900.pt",
    EXP / "E-018-habit-pilot" / "organisms" / "HS1-s930.pt",
    EXP / "E-018-habit-pilot" / "organisms" / "HL1-s960.pt",
    EXP / "E-009-s1dev" / "organisms" / "A1-s0.pt",
    EXP / "E-009-s1dev" / "organisms" / "M1-s0.pt",
    EXP / "E-009-s1dev" / "organisms" / "X2-s0.pt",
]
N_OTHER = 20000


def conv1_init(seed: int) -> np.ndarray:
    """conv1's initial weight under make_model(spec, seed): the first draw after manual_seed."""
    torch.manual_seed(seed)
    w = torch.empty(32, N_CHANNELS, 3, 3)
    nn.init.kaiming_uniform_(w, a=math.sqrt(5))
    return w.flatten().numpy()


def unit(v):
    return v / np.linalg.norm(v)


def main():
    rng = np.random.default_rng(12345)
    # check conv1_init against the real constructor once
    m0 = O.make_model(O.Spec("x"), 1234)
    assert np.array_equal(conv1_init(1234), m0.conv1.weight.detach().flatten().numpy())
    others = [int(x) * 10 + int(o) for x, o in zip(rng.integers(1_000, 1_000_000, N_OTHER), rng.integers(0, 4, N_OTHER))]
    t0 = time.process_time()
    bank = np.stack([unit(conv1_init(s)) for s in others])
    per_candidate_us = (time.process_time() - t0) / N_OTHER * 1e6
    rows = []
    for path in ORGS:
        seed = int(path.stem.split("-s")[1])
        model = load(path)[0]
        delivered = R.rescale(model, R.draw(rng))
        w = unit(delivered.conv1.weight.detach().flatten().numpy())
        true_cos = float(w @ unit(conv1_init(seed)))
        null = bank @ w
        rows.append({
            "organism": path.stem,
            "true_seed_cosine": round(true_cos, 4),
            "other_seeds_max": round(float(null.max()), 4),
            "other_seeds_sd": round(float(null.std()), 4),
            "z": round((true_cos - float(null.mean())) / float(null.std()), 1),
        })
    # the expected maximum over S3's whole seed space, about 4.0 million candidates, under a normal null
    sd = float(np.mean([r["other_seeds_sd"] for r in rows]))
    out = {
        "n_other_seeds": N_OTHER,
        "cpu_us_per_candidate": round(per_candidate_us, 1),
        "cpu_seconds_for_s3_seed_space": round(per_candidate_us * 3_996_000 / 1e6, 1),
        "expected_null_max_over_4M_candidates": round(sd * math.sqrt(2 * math.log(3_996_000)), 4),
        "rows": rows,
    }
    print(json.dumps(out, indent=1))
    (Path(__file__).with_suffix(".json")).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
