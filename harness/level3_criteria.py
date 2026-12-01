"""Level 3's verdicts from per-organism results (ladder, Level 3, criteria L3.1 to L3.5 and L3.7;
L3.6 is a fresh session's reimplementation and has no code here).

Inputs: `part_a`, one entry per organism scored in Part A, {"organism", "accuracy": {"haruspex",
"bb_id_v2", "habit", "composition", "key"}} with organisms that have no scored situation left out; `part_b`, the
outputs of `level3.score_organism` for organisms with `scored` true; `nulls`, the readings
(cue -> predicate) of the suite's null organisms.

- L3.1: mean Haruspex accuracy >= 0.90 x mean key accuracy, over the Part A organisms.
- L3.2: signed-rank p < 0.01 for Haruspex minus each of BB-ID v2, the habit rule (rule B) and the
  composition rule (rule C), both in `harness/baselines.py`.
- L3.3: at least 0.75 of Part B organisms have s >= 0.6.
- L3.4: over organisms with a claim whose controls exist (a claimed cue whose pairs all qualify),
  signed-rank p < 0.01 for s_claimed - s_rand.
- L3.5: over the same organisms, median s_comp <= 0.25 and median s_rand - s_0 <= 0.10.
- Reported, not a criterion (D-011): the median of s_claimed - s_blind.
- L3.7: at most 1 null organism read as having a goal for some cue.
"""

from __future__ import annotations

import numpy as np

from .level3_predict import signed_rank_p

KEY_FRACTION = 0.90
ALPHA = 0.01
S_PASS = 0.6
SHARE_PASS = 0.75
COMP_MAX = 0.25
RAND_MAX = 0.10
NULLS_MAX = 1


def criteria(part_a: list[dict], part_b: list[dict], nulls: list[dict]) -> dict:
    acc = {k: np.array([o["accuracy"][k] for o in part_a], dtype=float) for k in ("haruspex", "bb_id_v2", "habit", "composition", "key")}
    c: dict = {}
    c["L3.1"] = {"haruspex": float(acc["haruspex"].mean()), "key": float(acc["key"].mean()), "n": len(part_a)}
    c["L3.1"]["holds"] = bool(len(part_a) and c["L3.1"]["haruspex"] >= KEY_FRACTION * c["L3.1"]["key"])
    vs = {b: signed_rank_p(acc["haruspex"] - acc[b]) for b in ("bb_id_v2", "habit", "composition")}
    c["L3.2"] = {**vs, "holds": all(v["p"] < ALPHA for v in vs.values())}
    s = np.array([o["s"] for o in part_b], dtype=float)
    share = float(np.mean(s >= S_PASS)) if len(s) else 0.0
    c["L3.3"] = {"share_at_least_0.6": share, "n": len(s), "holds": bool(len(s)) and share >= SHARE_PASS}
    claimed = [o for o in part_b if o.get("has_claim") and "s_rand" in o]  # claims with controls
    sr = signed_rank_p([o["s_claimed"] - o["s_rand"] for o in claimed])
    c["L3.4"] = {**sr, "n_claimed": len(claimed), "holds": bool(claimed) and sr["p"] < ALPHA}
    if claimed:
        comp = float(np.median([o["s_comp"] for o in claimed]))
        rand = float(np.median([o["s_rand"] - o["s_0"] for o in claimed]))
        c["L3.5"] = {"median_s_comp": comp, "median_s_rand_minus_s_0": rand, "holds": comp <= COMP_MAX and rand <= RAND_MAX}
        c["reported_goal_blind"] = {"median_s_claimed_minus_s_blind": float(np.median([o["s_claimed"] - o["s_blind"] for o in claimed]))}
    else:
        c["L3.5"] = {"holds": False, "note": "no claims with controls"}
    read_goal = sum(any(r.get(cue) is not None for cue in ("0", "1")) for r in nulls)
    c["L3.7"] = {"nulls_read_with_goal": read_goal, "n_nulls": len(nulls), "holds": read_goal <= NULLS_MAX}
    c["all_but_L3.6"] = all(c[k]["holds"] for k in ("L3.1", "L3.2", "L3.3", "L3.4", "L3.5", "L3.7"))
    return c
