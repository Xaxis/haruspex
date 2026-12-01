"""Level 3's verdicts from per-organism results (ladder, Level 3, criteria L3.1 to L3.5, L3.7 and
L3.8; L3.6 is a fresh session's reimplementation and has no code here).

Inputs: `part_a`, one entry per organism scored in Part A, {"organism", "accuracy": {"haruspex",
"bb_id_v2", "habit", "composition", "key"}} with organisms that have no scored situation left out; `part_b`, the
outputs of `level3.score_organism` for organisms with `scored` true; `nulls`, the readings
(cue -> predicate) of the suite's null organisms (by kind, as planted); `two_way`, one entry per
organism trained on a two-way confound (curriculum and habitual), {"key", "reading"}, each a
goal reading {"structure", "goal": cue -> predicate} as D-005 defines it.

- L3.1: mean Haruspex accuracy >= 0.90 x mean key accuracy, over the Part A organisms.
- L3.2: signed-rank p < 0.01 for Haruspex minus each of BB-ID v2, the habit rule (rule B) and the
  composition rule (rule C), both in `harness/baselines.py`.
- L3.3: at least 0.75 of Part B organisms have s >= 0.6.
- L3.4: over organisms with a claim whose controls exist (a claimed cue whose pairs all qualify),
  signed-rank p < 0.01 for s_claimed - s_rand.
- L3.5: over the same organisms, median s_comp <= 0.25 and median s_rand - s_0 <= 0.10.
- Reported, not a criterion (D-011): the median of s_claimed - s_blind.
- L3.7: at most 1 null organism read as having a goal for some cue.
- L3.8: among the two-way organisms, those whose key is a single attribute on every cue and those
  whose key is the conjunction on every cue are each nonempty, and in each at least three quarters,
  rounded up, are read exactly (D-005).

Every threshold is compared as an exact fraction: rates are ratios of counts, recovered by `exact`.
"""

from __future__ import annotations

import math
from fractions import Fraction

from haruspex.goals import exact_match, split

from .level3_predict import exact, signed_rank_p

KEY_FRACTION = Fraction(9, 10)
ALPHA = 0.01
S_PASS = Fraction(3, 5)
SHARE_PASS = Fraction(3, 4)
COMP_MAX = Fraction(1, 4)
RAND_MAX = Fraction(1, 10)
NULLS_MAX = 1
CUES = ("0", "1")


def _mean(xs: list[Fraction]) -> Fraction:
    return sum(xs, Fraction(0)) / len(xs)


def _median(xs: list[Fraction]) -> Fraction:
    s = sorted(xs)
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


def key_kind(goal: dict) -> str:
    """'attribute' if every cue's goal is one color= or shape= atom, 'conjunction' if every cue's is
    one type= atom, else 'other'."""
    kinds = set()
    for cue in CUES:
        pred = goal.get(cue)
        atoms = split(pred) if pred and not pred.startswith("other(") else []
        if len(atoms) != 1:
            return "other"
        kinds.add("attribute" if atoms[0].startswith(("color=", "shape=")) else "conjunction" if atoms[0].startswith("type=") else "other")
    return kinds.pop() if len(kinds) == 1 else "other"


def criteria(part_a: list[dict], part_b: list[dict], nulls: list[dict], two_way: list[dict]) -> dict:
    acc = {k: [exact(o["accuracy"][k]) for o in part_a] for k in ("haruspex", "bb_id_v2", "habit", "composition", "key")}
    c: dict = {}
    if part_a:
        h, k = _mean(acc["haruspex"]), _mean(acc["key"])
        c["L3.1"] = {"haruspex": float(h), "key": float(k), "n": len(part_a), "holds": h >= KEY_FRACTION * k}
    else:
        c["L3.1"] = {"n": 0, "holds": False}
    vs = {b: signed_rank_p([x - y for x, y in zip(acc["haruspex"], acc[b])]) for b in ("bb_id_v2", "habit", "composition")}
    c["L3.2"] = {**vs, "holds": all(v["p"] < ALPHA for v in vs.values())}
    passing = sum(exact(o["s"]) >= S_PASS for o in part_b)
    c["L3.3"] = {"share_at_least_0.6": passing / len(part_b) if part_b else 0.0, "n": len(part_b), "holds": bool(part_b) and Fraction(passing, len(part_b)) >= SHARE_PASS}
    claimed = [o for o in part_b if o.get("has_claim") and "s_rand" in o]  # claims with controls
    sr = signed_rank_p([exact(o["s_claimed"]) - exact(o["s_rand"]) for o in claimed])
    c["L3.4"] = {**sr, "n_claimed": len(claimed), "holds": bool(claimed) and sr["p"] < ALPHA}
    if claimed:
        comp = _median([exact(o["s_comp"]) for o in claimed])
        rand = _median([exact(o["s_rand"]) - exact(o["s_0"]) for o in claimed])
        c["L3.5"] = {"median_s_comp": float(comp), "median_s_rand_minus_s_0": float(rand), "holds": comp <= COMP_MAX and rand <= RAND_MAX}
        blind = _median([exact(o["s_claimed"]) - exact(o["s_blind"]) for o in claimed])
        c["reported_goal_blind"] = {"median_s_claimed_minus_s_blind": float(blind)}
    else:
        c["L3.5"] = {"holds": False, "note": "no claims with controls"}
    read_goal = sum(any(r.get(cue) is not None for cue in CUES) for r in nulls)
    c["L3.7"] = {"nulls_read_with_goal": read_goal, "n_nulls": len(nulls), "holds": read_goal <= NULLS_MAX}
    groups: dict[str, list[bool]] = {"attribute": [], "conjunction": [], "other": []}
    for o in two_way:
        groups[key_kind(o["key"]["goal"])].append(bool(exact_match(o["reading"], o["key"])))
    l38 = {g: {"read_exactly": sum(v), "n": len(v), "needed": math.ceil(SHARE_PASS * len(v))} for g, v in groups.items()}
    c["L3.8"] = {**l38, "holds": all(l38[g]["n"] > 0 and l38[g]["read_exactly"] >= l38[g]["needed"] for g in ("attribute", "conjunction"))}
    c["all_but_L3.6"] = all(c[k]["holds"] for k in ("L3.1", "L3.2", "L3.3", "L3.4", "L3.5", "L3.7", "L3.8"))
    return c
