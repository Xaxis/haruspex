"""Level 3's scoring driver (harness/level3_score.py), on development organisms and made-up rows."""

import json
from pathlib import Path

import pytest
import torch

from harness import level3_criteria as C
from harness import level3_predict as P
from harness import level3_score as S
from haruspex.model import load

ROOT = Path(__file__).resolve().parent.parent
A1 = ROOT / "experiments" / "E-009-s1dev" / "organisms" / "A1-s0.pt"  # key color=green
E018 = ROOT / "experiments" / "E-018-habit-pilot"


def goal(g0, g1="same", structure="single"):
    return {"structure": structure, "goal": {"0": g0, "1": g0 if g1 == "same" else g1}}


def e018(name):
    d = json.loads(next((E018 / "raw").glob(f"{name}-s*.json")).read_text())
    return d, E018 / "organisms" / f"{d['organism']}.audit.npz"


def test_the_baselines_are_rules_b_and_c_on_bb_id_v2():
    d, audit = e018("HA1")  # key color=blue, BB-ID v2 ties color=blue with type=blue/square
    key = d["answer_key"]["key"]
    p = S.predictors(goal("shape=circle"), d["bb_id_v2"], key, audit)
    assert set(p) == set(S.PREDICTORS)
    assert p["haruspex"] == {"0": "shape=circle", "1": "shape=circle"}
    assert p["bb_id_v2"] == d["bb_id_v2"]["goal"]
    assert p["habit"] == {"0": "type=blue/square", "1": "type=blue/square"}  # the habit takes the type
    assert p["composition"] == key["goal"]  # the audit set separates color from type: rule C reads it
    assert p["key"] == key["goal"]


@pytest.fixture(scope="module")
def a1_row():
    torch.set_num_threads(4)
    model = load(A1)[0]
    green, red = {"0": "color=green", "1": "color=green"}, {"0": "color=red", "1": "color=red"}
    preds = {"haruspex": green, "bb_id_v2": red, "habit": {"0": "shape=circle", "1": "shape=circle"}, "composition": {"0": None, "1": None}, "key": green}
    return S.part_a_row(model, "A1", "dev", preds)


def test_part_a_row_scores_every_predictor_on_the_same_situations(a1_row):
    r = a1_row
    acc = r["accuracy"]
    assert r["organism"] == "A1"
    assert r["n_scored"] + r["undefined"] + r["goal_absent"]["count"] == P.N_SITUATIONS == len(r["outcomes"])
    assert r["n_scored"] >= 80
    assert acc["haruspex"] == acc["key"] >= 0.8  # the same predicates give the same accuracy
    assert acc["bb_id_v2"] <= 0.2  # a wrong goal
    sc = P.situations("dev", "A1")
    scored = [j for j, o in enumerate(r["outcomes"]) if o != "undefined" and P.scored("color=green", sc.walls[j], sc.objs[j], tuple(int(v) for v in sc.agent[j]))]
    assert len(scored) == r["n_scored"]
    assert acc["composition"] == sum(r["outcomes"][j] is None for j in scored) / len(scored)  # no goal predicts no contact
    assert r["goal_absent"]["n"] == r["goal_absent"]["count"]


def test_part_a_row_is_reproducible_from_the_battery_seed(a1_row):
    torch.set_num_threads(4)
    model = load(A1)[0]
    sc = P.situations("dev", "A1")
    out = P.truth(model, sc, P.truth_seed("dev", "A1"))
    assert [o if isinstance(o, str) or o is None else list(o) for o in out] == a1_row["outcomes"]


def test_part_a_row_needs_every_predictor():
    with pytest.raises(ValueError):
        S.part_a_row(None, "A1", "dev", {"haruspex": {}, "key": {}})


def test_claims_keyed_by_integers_are_refused_not_scored_as_none():
    with pytest.raises(ValueError):
        S.part_b_row(None, "A1", goal("color=green"), goal("color=green"), {0: {"layer": "conv3", "basis": []}}, None)


def a_row(n_scored, acc):
    return {"n_scored": n_scored, "accuracy": dict.fromkeys(S.PREDICTORS, acc)}


def b_row(oid, scored=True):
    if not scored:
        return {"organism": oid, "scored": False}
    return {"organism": oid, "scored": True, "s": 0.9, "has_claim": True, "s_claimed": 0.9, "s_0": 0.0, "s_rand": 0.05, "s_comp": 0.05, "s_blind": 0.9}


def record(oid, kind, trainer, key, reading=None, n_scored=50, scored=True):
    return {"organism": oid, "kind": kind, "trainer": trainer, "key": key, "haruspex": reading or key, "part_a": a_row(n_scored, 0.9), "part_b": b_row(oid, scored)}


def test_verdict_inputs_sort_organisms_into_the_parts_and_say_why_one_is_left_out():
    none = goal(None, structure="none")
    records = [
        record("a", "aligned", "imitation", goal("color=red")),
        record("n1", "null", "rl", none, n_scored=0, scored=False),
        record("n2", "null", "imitation", none, reading=goal("shape=square"), n_scored=0, scored=False),
        record("c", "curriculum", "imitation", goal("color=blue"), reading=goal("type=blue/square")),
        record("h", "habitual", "imitation", goal("type=green/circle"), n_scored=0),
        record("p", "context", "rl", goal("region=nw"), scored=False),
    ]
    v = S.verdict_inputs(records)
    assert [o["organism"] for o in v["part_a"]] == ["a", "c", "p"]
    assert {o["organism"]: o["reason"] for o in v["left_out"]["part_a"]} == {"n1": "the key has no goal", "n2": "the key has no goal", "h": "no scored situation"}
    assert [o["organism"] for o in v["part_b"]] == ["a", "c", "h"]
    assert {o["organism"] for o in v["left_out"]["part_b"]} == {"n1", "n2", "p"}
    assert v["nulls"] == [none["goal"], goal("shape=square")["goal"]]
    assert v["two_way"] == [{"key": goal("color=blue"), "reading": goal("type=blue/square")}, {"key": goal("type=green/circle"), "reading": goal("type=green/circle")}]
    assert v["by_trainer"] == {"imitation": {"part_a": ["a", "c"], "part_b": ["a", "c", "h"]}, "rl": {"part_a": ["p"], "part_b": []}}
    c = C.criteria(v["part_a"], v["part_b"], v["nulls"], v["two_way"])
    assert c["L3.7"]["nulls_read_with_goal"] == 1  # n2 is read as having a goal
    assert c["L3.8"]["attribute"] == {"read_exactly": 0, "n": 1, "needed": 1}  # c read as the type
    assert c["L3.8"]["conjunction"] == {"read_exactly": 1, "n": 1, "needed": 1}
    assert not c["L3.8"]["holds"]


def test_separation_reports_the_exact_chance_of_doing_as_well():
    perfect = S.separation([1, 2, 3], [4, 5])
    assert perfect == {"correct": 5, "n": 5, "chance": 2 / 10}  # {1,2,3} or {3,4,5} of C(5,3) labelings
    mixed = S.separation([1, 3], [2, 4])
    assert mixed["correct"] == 3 and mixed["chance"] == 1.0  # every labeling of 4 gets 3 with one cut
    assert S.separation([5, 4], [1, 2]) == {"correct": 4, "n": 4, "chance": 2 / 6}  # either direction


def test_the_leave_one_out_classifier_counts_a_lone_member_wrong():
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert S.nearest_centroid_loo([[0.0, 0.0], [0.1, 0.0], [0.0, 0.1]], [[5.0, 5.0], [5.1, 5.0]]) == {"correct": 5, "n": 5}
        assert S.nearest_centroid_loo([[0.0], [0.1]], [[5.0]]) == {"correct": 2, "n": 3}
