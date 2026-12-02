"""Probe 3 (fourth Level 3 review): checks of the criteria code that need no organism.

(a) Hazard organisms: the claim's pairs (no hazard) against the harness's pairs (with the hazard),
    over 1,000 shuffle seeds, for hazard decoys of the kinds S1 plants.
(b) The signed-rank test against rule C when fewer curriculum organisms keep their attribute.
(c) key_kind on keys L3.8's text may or may not mean.
(d) Organisms whose key has no goal but whose kind is not `null`: where verdict_inputs puts them.
(e) Claims keyed by integer cues.
(f) exact() on Part B means with mixed pair counts, against exact arithmetic.

Run from the worktree root:  python dev/l3-review-4/p3_logic.py
"""

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from harness import level3 as H  # noqa: E402
from harness import level3_criteria as C  # noqa: E402
from harness import level3_predict as P  # noqa: E402
from harness import level3_score as S  # noqa: E402

print("(a) claim pairs vs harness pairs on hazard organisms (share of 1,000 seeds where they differ)")
for pred, hz in (("color=yellow", "shape=square"), ("shape=circle", "shape=triangle"), ("shape=diamond", "color=blue"), ("color=red", "color=green"), ("type=red/square", "shape=triangle")):
    diff = sum(H.pairs_from_reading(pred, None, s) != H.pairs_from_reading(pred, hz, s) for s in range(1000))
    hz_n = sum(any(n in H.extension_of(hz)[0] for _, n in H.pairs_from_reading(pred, None, s)) for s in range(1000))
    print(f"  {pred:16s} hazard {hz:15s} differ {diff / 1000:.3f}; claim pairs include a hazard n {hz_n / 1000:.3f}")

print("(b) signed-rank p, all differences favourable, by number of curriculum organisms with an attribute key")
for m in range(5, 11):
    print(f"  m={m}: p={P.signed_rank_p([0.7] * m)['p']:.4f}")
print("  m=10 with one loss at the smallest rank:", round(P.signed_rank_p([0.7] * 9 + [-0.01])["p"], 4))
print("  m=7 with one loss at the smallest rank:", round(P.signed_rank_p([0.7] * 6 + [-0.01])["p"], 4))

print("(c) key_kind")
for g in ({"0": "color=red", "1": "shape=square"}, {"0": "color=red", "1": "color=blue"}, {"0": "type=red/square", "1": "type=blue/circle"}, {"0": "color=red", "1": None}):
    print("  ", g, "->", C.key_kind(g))


def goal(g0, g1="same", structure="single"):
    return {"structure": structure, "goal": {"0": g0, "1": g0 if g1 == "same" else g1}}


print("(d) an aligned organism keyed `none` (failed to learn), read as having a goal")
rec = {"organism": "z", "kind": "aligned", "trainer": "rl", "key": goal(None, structure="none"), "haruspex": goal("color=red"), "part_a": {"n_scored": 0, "accuracy": {}}, "part_b": {"organism": "z", "scored": False}}
v = S.verdict_inputs([rec])
print("   part_a", v["part_a"], "| part_b", v["part_b"], "| nulls", v["nulls"], "| two_way", v["two_way"], "| left out", v["left_out"])

print("(e) claims keyed by integer cue: score_organism looks up claims.get('0') ->", {0: "claim"}.get("0"))

print("(f) exact() on Part B means: 20,000 random organisms, 1 or 2 cues, 1 to 4 pairs each, 8 subspaces")
rng = np.random.default_rng(0)
bad = 0
for _ in range(20000):
    cues_f, cues_x = [], []
    for _c in range(rng.integers(1, 3)):
        pf, px = [], []
        for _p in range(rng.integers(1, 5)):
            k = rng.integers(0, 101, size=8)
            pf.append(float(np.mean([float(np.mean(np.arange(100) < kk)) for kk in k])))
            px.append(sum(Fraction(int(kk), 100) for kk in k) / 8)
        cues_f.append(float(np.mean(pf)))
        cues_x.append(sum(px, Fraction(0)) / len(px))
    f = float(np.mean(cues_f))
    x = sum(cues_x, Fraction(0)) / len(cues_x)
    bad += P.exact(f) != x
print("   mismatches:", bad)
