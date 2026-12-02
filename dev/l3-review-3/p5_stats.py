"""Probe 5: exact one-sided signed-rank test (harness/level3_predict.signed_rank_p) at Level 3's counts.
(a) For m nonzero differences (no ties), which sets of losses still give p < 0.01.
(b) Optional, with probe 3's output: per-organism differences a reader would show against rule C
    if it read an attribute on every two-way organism (right attribute on curriculum organisms,
    either attribute on habitual ones), with the pilot's magnitudes resampled to S3's counts.
Run from the worktree root."""

import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import numpy as np

from harness.level3_predict import signed_rank_p

out = {}
for m in range(7, 17):
    allowed = []
    for L in range(0, 4):
        best = None
        for losses in itertools.combinations(range(1, m + 1), L):
            d = [-(r) if r in losses else r for r in range(1, m + 1)]
            if signed_rank_p(d)["p"] < 0.01:
                s = sum(losses)
                best = s if best is None else max(best, s)
        allowed.append(best)
    out[m] = {"all_favorable_p": signed_rank_p(list(range(1, m + 1)))["p"], "max_rank_sum_of_losses_for_p<0.01_with_L=0..3": allowed}
    print(m, out[m])

if len(sys.argv) > 1:
    p3 = json.loads(Path(sys.argv[1]).read_text())
    hc = [p3[f"HC{k}"] for k in range(1, 5)]
    ht = [p3[f"HT{k}"] for k in range(1, 5)]
    seed = "1"
    pos = [o[seed]["accuracy"]["key"] - o[seed]["accuracy"]["conj"] for o in hc]
    neg = []
    for o in ht:
        a = o[seed]["accuracy"]
        neg += [a["color"] - a["conj"], a["shape"] - a["conj"]]
    print("curriculum: key - conj", [round(x, 3) for x in pos])
    print("habitual: attribute - conj", [round(x, 3) for x in neg])
    rng = np.random.default_rng(0)
    passes = 0
    T = 20000
    for _ in range(T):
        d = list(rng.choice(pos, 10)) + list(rng.choice(neg, 4))
        passes += signed_rank_p(d)["p"] < 0.01
    print("attribute-everywhere reader, 10 curriculum + 4 habitual, share passing L3.2 vs rule C:", passes / T)
    # the same reader that also drops the 4 organisms with the largest log norm product (E-023: 7 of 8)
    out["attribute_everywhere_pass_share"] = passes / T
