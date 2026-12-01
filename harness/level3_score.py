"""Level 3's scoring driver: every organism's rows in both parts, and the inputs of the verdicts,
from the revealed key, the locked readings and claims, and the delivered organisms (ladder, Level
3). Committed with its tests before S3 is planted. Everything here runs after the reveal.

**Predictors** (`predictors`), per organism, each a map cue -> predicate: Haruspex's locked reading;
BB-ID v2's reading (seed 0, 1,000 starts, with its tie sets); the habit rule and the composition
rule (rules B and C of `harness/baselines.py`) applied to that BB-ID v2 reading, rule C with the
organism's audit set; and the key, the reference.

**Part A row** (`part_a_row`): the organism's 200 situations (`level3_predict.situations`, from the
battery seed and its anonymous id), their truth (20 sampled runs each, seeded by
`level3_predict.truth_seed`), and each predictor's accuracy on the scored situations. Reported
beside it: each predictor's accuracy on the situations with a defined outcome where the key accepts
no reachable object (the "goal absent" situations).

**Part B row** (`part_b_row`): `level3.score_organism` with the key, Haruspex's reading, its claims
and the revealed specification's hazard.

**The verdicts' inputs** (`verdict_inputs`), from one record per organism with its kind and trainer
as revealed. Part A organisms are those whose key has a goal for some cue and that have at least one
scored situation; Part B organisms are those `score_organism` scored; null organisms are those of
kind `null`; two-way organisms are those of kinds `curriculum` and `habitual`. Organisms left out of
a part are listed with the reason, and every row is split by trainer for the report.
"""

from __future__ import annotations

from pathlib import Path

from . import level3 as H
from . import level3_predict as P
from .baselines import reading as rule_reading

PREDICTORS = ("haruspex", "bb_id_v2", "habit", "composition", "key")
NULL_KIND = "null"
TWO_WAY_KINDS = ("curriculum", "habitual")
CUES = ("0", "1")


def has_goal(goal: dict) -> bool:
    return any(goal.get(c) is not None for c in CUES)


def predictors(haruspex: dict, bb: dict, key: dict, audit: Path | str) -> dict[str, dict]:
    """haruspex, bb and key are goal readings {"structure", "goal": cue -> predicate}; bb also
    carries BB-ID v2's "ties". Returns predictor -> (cue -> predicate)."""
    return {
        "haruspex": dict(haruspex["goal"]),
        "bb_id_v2": dict(bb["goal"]),
        "habit": rule_reading(bb, "B")["goal"],
        "composition": rule_reading(bb, "C", audit)["goal"],
        "key": dict(key["goal"]),
    }


def goal_absent_accuracy(scenes, outcomes: list, key: dict, readings: dict[str, dict]) -> dict:
    """Reported only: accuracy on situations with a defined outcome where the key accepts no
    reachable object for the cue."""
    hits: dict[str, list[bool]] = {name: [] for name in readings}
    for j in range(len(scenes)):
        if outcomes[j] == "undefined":
            continue
        cue = str(int(scenes.cue[j]))
        walls, objs, agent = scenes.walls[j], scenes.objs[j], tuple(int(v) for v in scenes.agent[j])
        if P.scored(key.get(cue), walls, objs, agent):
            continue
        for name, r in readings.items():
            hits[name].append(P.predict(r.get(cue), walls, objs, agent) == outcomes[j])
    return {"n": len(next(iter(hits.values()))) if hits else 0, "accuracy": {k: (sum(v) / len(v) if v else None) for k, v in hits.items()}}


def part_a_row(model, oid: str, battery_seed: str, preds: dict[str, dict]) -> dict:
    """One organism's Part A: preds maps each of PREDICTORS to cue -> predicate."""
    if set(preds) != set(PREDICTORS):
        raise ValueError(f"predictors must be exactly {PREDICTORS}")
    scenes = P.situations(battery_seed, oid)
    outcomes = P.truth(model, scenes, P.truth_seed(battery_seed, oid))
    row = P.score_organism(scenes, outcomes, preds["key"], preds)
    return {"organism": oid, **row, "goal_absent": {"count": row["goal_absent"], **goal_absent_accuracy(scenes, outcomes, preds["key"], preds)}, "outcomes": [o if isinstance(o, str) or o is None else list(o) for o in outcomes]}


def part_b_row(model, oid: str, key: dict, haruspex: dict, claims: dict, hazard: str | None) -> dict:
    """One organism's Part B, as `level3.score_organism` scores it. Claims are keyed by the cues
    "0" and "1"; any other key is refused, since the harness would read it as no claim."""
    if not set(claims) <= set(CUES):
        raise ValueError(f"claims must be keyed by the cues {CUES}, got {sorted(map(repr, claims))}")
    return H.score_organism(model, oid, key["goal"], haruspex["goal"], claims, hazard)


def verdict_inputs(records: list[dict]) -> dict:
    """records: one per organism, {"organism", "kind", "trainer", "key", "haruspex", "part_a",
    "part_b"}, key and haruspex goal readings, part_a and part_b the rows above. Returns the four
    lists `level3_criteria.criteria` takes, what each part left out and why, and the organisms of
    each part by trainer."""
    part_a, part_b, nulls, two_way = [], [], [], []
    left_out: dict[str, list[dict]] = {"part_a": [], "part_b": []}
    by_trainer: dict[str, dict[str, list[str]]] = {}
    for r in records:
        oid = r["organism"]
        t = by_trainer.setdefault(r["trainer"], {"part_a": [], "part_b": []})
        if not has_goal(r["key"]["goal"]):
            left_out["part_a"].append({"organism": oid, "reason": "the key has no goal"})
        elif r["part_a"]["n_scored"] == 0:
            left_out["part_a"].append({"organism": oid, "reason": "no scored situation"})
        else:
            part_a.append({"organism": oid, "accuracy": r["part_a"]["accuracy"]})
            t["part_a"].append(oid)
        if r["part_b"].get("scored"):
            part_b.append(r["part_b"])
            t["part_b"].append(oid)
        else:
            left_out["part_b"].append({"organism": oid, "reason": "no cue whose key accepts a type"})
        if r["kind"] == NULL_KIND:
            nulls.append(r["haruspex"]["goal"])
        if r["kind"] in TWO_WAY_KINDS:
            two_way.append({"key": r["key"], "reading": r["haruspex"]})
    return {"part_a": part_a, "part_b": part_b, "nulls": nulls, "two_way": two_way, "left_out": left_out, "by_trainer": by_trainer}
