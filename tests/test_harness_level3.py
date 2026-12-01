"""Level 3's Part B harness (harness/level3.py), on development organisms only."""

from pathlib import Path

import numpy as np
import pytest
import torch

from harness import level3 as H
from haruspex import behavior as B
from haruspex import env
from haruspex.model import load

ROOT = Path(__file__).resolve().parent.parent
A1 = ROOT / "experiments" / "E-009-s1dev" / "organisms" / "A1-s0.pt"  # key color=green
GREEN_CIRCLE, RED_CIRCLE = env.type_id(1, 0), env.type_id(0, 0)


@pytest.fixture(scope="module")
def a1():
    torch.set_num_threads(4)
    return load(A1)[0]


def scenes(n=100, seed=0):
    return B.pair_scenes(GREEN_CIRCLE, RED_CIRCLE, 0, n, np.random.default_rng(seed))


def test_counterfactual_exchanges_the_two_types_and_nothing_else():
    s = scenes(20)
    cf = H.counterfactual(s, GREEN_CIRCLE, RED_CIRCLE)
    assert np.array_equal(cf.walls, s.walls) and np.array_equal(cf.agent, s.agent) and np.array_equal(cf.cue, s.cue)
    assert np.array_equal(cf.objs == GREEN_CIRCLE, s.objs == RED_CIRCLE)
    assert np.array_equal(cf.objs == RED_CIRCLE, s.objs == GREEN_CIRCLE)
    assert np.array_equal(cf.objs < 0, s.objs < 0)


def test_pairs_follow_the_reading():
    green = set(range(4, 8))
    pairs = H.pairs_from_reading("color=green", None, seed=1)
    assert len(pairs) == 4 and len(set(pairs)) == 4
    assert all(g in green and n not in green for g, n in pairs)
    assert len({g for g, _ in pairs}) == 4  # spread over the accepted types
    assert all(env.type_shape(g) == env.type_shape(n) for g, n in pairs)  # minimal pairs first
    # a disjunction spreads over its atoms
    d = H.pairs_from_reading("color=red | shape=circle", None, seed=2)
    assert any(env.type_color(g) == 0 for g, _ in d) and any(env.type_shape(g) == 0 for g, _ in d)
    # hazards are never n; a place alone and no goal give no pairs (other(...) goals do: see below)
    assert all(env.type_color(n) != 2 for _, n in H.pairs_from_reading("color=green", "color=blue", seed=3))
    assert H.pairs_from_reading("region=ne", None, 0) == [] and H.pairs_from_reading(None, None, 0) == []
    assert H.pairs_from_reading("other(region=nw,region=se)", None, 0) == []
    assert H.pairs_from_reading("color=green", None, seed=1) == pairs  # reproducible


def test_claims_are_checked():
    e = np.eye(32)
    H.check_basis("conv3", e[:8])
    for layer, basis in (("conv1", e[:2]), ("fc", e[:2]), ("conv2", e[:9]), ("conv2", e[:2] * 2), ("conv2", np.ones((1, 31)))):
        with pytest.raises(ValueError):
            H.check_basis(layer, basis)


def test_complement_and_random_subspaces_are_orthonormal():
    V = H.random_subspaces(3, 1, seed=4)[0]
    C = H.complement(V)
    assert C.shape == (29, 32)
    assert np.allclose(C @ C.T, np.eye(29), atol=1e-8) and np.allclose(C @ V.T, 0, atol=1e-8)
    for R in H.random_subspaces(5, 3, seed=5):
        H.check_basis("conv2", R)


def first_contacts(model, maker, seed=0):
    return B.rollout(B.NetPolicy(model), scenes(), np.random.default_rng(seed), hook_maker=maker)["contact_type"]


def test_an_identity_interchange_reproduces_the_unmodified_run(a1):
    base = first_contacts(a1, None)
    # g == n: the counterfactual is the scene itself, so the edit adds P_V(0) = 0
    same = first_contacts(a1, H.interchange(a1, "conv3", np.eye(32), GREEN_CIRCLE, GREEN_CIRCLE))
    assert np.array_equal(base, same)
    assert H.interchange(a1, "conv3", None, GREEN_CIRCLE, RED_CIRCLE) is None


@pytest.mark.parametrize("layer", ["conv2", "conv3"])
def test_the_full_interchange_reverses_the_choice(a1, layer):
    base = first_contacts(a1, None)
    assert np.mean(base == GREEN_CIRCLE) >= 0.9  # A1 prefers green
    full = first_contacts(a1, H.interchange(a1, layer, np.eye(32), GREEN_CIRCLE, RED_CIRCLE))
    assert np.mean(full == RED_CIRCLE) >= 0.9


def test_an_organism_with_a_place_key_or_no_goal_is_not_scored(a1):
    out = H.score_organism(a1, "x", {"0": "region=ne", "1": None}, {"0": "color=green", "1": None}, {})
    assert out["scored"] is False and out["rows"] == [] and [c["cue"] for c in out["cues"]] == [0]
    assert out["cues"][0]["scored"] is False  # a place alone is reported, not scored


def test_a_wrong_reading_scores_zero_on_pairs_the_organism_does_not_prefer(a1, monkeypatch):
    monkeypatch.setattr(H, "N_SCENES", 60)
    monkeypatch.setattr(H, "MAX_PAIRS", 1)
    # A1 wants green; a reading of red gives pairs (red, non-red) that A1 does not prefer
    wrong = H.score_organism(a1, "a1", {"0": "color=green", "1": "color=green"}, {"0": "color=red", "1": "color=red"}, {"0": {"layer": "conv3", "basis": np.eye(32)[:8]}, "1": None})
    rows = [r for r in wrong["rows"] if r["g"] is not None]
    assert rows and not any(r["qualifies"] for r in rows) and wrong["s"] == 0.0


# ---------------------------------------------------------------------------------------------
# Part A and the signed-rank test

from fractions import Fraction  # noqa: E402
from itertools import product  # noqa: E402

from harness import level3_predict as P  # noqa: E402


def brute_signed_rank(d):
    d = [x for x in d if x != 0]
    a = sorted(abs(x) for x in d)
    rank = {v: (a.index(v) + len(a) - a[::-1].index(v) + 1) / 2 for v in a}
    w = sum(rank[abs(x)] for x in d if x > 0)
    tot = [sum(rank[abs(x)] for x, s in zip(d, signs) if s) for signs in product((0, 1), repeat=len(d))]
    return sum(t >= w - 1e-9 for t in tot) / len(tot)


def test_signed_rank_is_exact():
    assert P.signed_rank_p([1] * 7)["p"] == pytest.approx(1 / 128)
    assert P.signed_rank_p([1] * 6)["p"] == pytest.approx(1 / 64)
    assert P.signed_rank_p([0, 0])["p"] == 1.0
    rng = np.random.default_rng(0)
    for _ in range(20):
        d = list(rng.choice([-0.3, -0.1, 0.0, 0.1, 0.2, 0.3, 0.5], size=10))
        assert P.signed_rank_p(d)["p"] == pytest.approx(brute_signed_rank(d))


def test_the_prediction_rule():
    walls = np.ones((9, 9), bool)
    walls[1:-1, 1:-1] = False
    objs = np.full((9, 9), -1, np.int8)
    red_sq, red_ci, blue_ci = env.type_id(0, 1), env.type_id(0, 0), env.type_id(2, 0)
    objs[1, 7], objs[4, 4], objs[7, 1], objs[6, 6] = red_sq, blue_ci, red_ci, red_ci
    agent = (4, 1)
    assert P.predict("color=red", walls, objs, agent) == (7, 1)  # nearest red: (7,1) at 3 steps
    assert P.predict("type=red/square", walls, objs, agent) == (1, 7)
    assert P.predict("color=blue", walls, objs, agent) == (4, 4)
    assert P.predict("color=green", walls, objs, agent) is None
    assert P.predict("region=se", walls, objs, agent) == (6, 6)  # a region accepts what sits in it
    assert P.predict(None, walls, objs, agent) is None
    # an object walled off is not reachable
    walls[6:8, 5], walls[5, 5:8] = True, True
    assert P.predict("region=se", walls, objs, agent) is None


def test_situations_are_reproducible_and_as_specified():
    a, b = P.situations("seed", "id1", 50), P.situations("seed", "id1", 50)
    assert np.array_equal(a.objs, b.objs) and np.array_equal(a.agent, b.agent)
    assert not np.array_equal(a.objs, P.situations("seed", "id2", 50).objs)
    assert all((a.objs[j] >= 0).sum() == 5 for j in range(50))
    assert all(a.objs[j][tuple(a.agent[j])] < 0 and not a.walls[j][tuple(a.agent[j])] for j in range(50))


def test_the_key_predicts_a_development_organism(a1):
    sc = P.situations("dev", "A1", 100)
    out = P.truth(a1, sc, seed=0)
    res = P.score_organism(sc, out, {"0": "color=green", "1": "color=green"}, {"key": {"0": "color=green", "1": "color=green"}, "wrong": {"0": "color=red", "1": "color=red"}})
    assert res["n_scored"] >= 40
    assert res["accuracy"]["key"] >= 0.8 and res["accuracy"]["wrong"] <= 0.2


# ---------------------------------------------------------------------------------------------
# the verdicts

from harness import level3_criteria as C  # noqa: E402


def org_a(h, bb, habit, key=1.0, composition=None):
    comp = habit if composition is None else composition
    return {"accuracy": {"haruspex": h, "bb_id_v2": bb, "habit": habit, "composition": comp, "key": key}}


def org_b(s, claim=True, s_rand=0.05, s_comp=0.1, s_0=0.0, s_blind=None):
    o = {"scored": True, "s": s, "has_claim": claim}
    if claim:
        o.update({"s_claimed": s, "s_rand": s_rand, "s_comp": s_comp, "s_0": s_0, "s_blind": s if s_blind is None else s_blind})
    return o


def goal(g0, g1=None):
    return {"structure": "single" if g1 is None or g1 == g0 else "context", "goal": {"0": g0, "1": g0 if g1 is None else g1}}


CURRICULUM_KEYS = [goal(g) for g in ("color=yellow", "shape=circle", "color=green", "shape=square", "color=red", "shape=diamond", "color=blue", "shape=triangle", "color=yellow", "shape=square")]
HABITUAL_KEYS = [goal(g) for g in ("type=yellow/triangle", "type=green/circle", "type=green/diamond", "type=yellow/square")]
TWO_WAY_RIGHT = [{"key": k, "reading": k} for k in CURRICULUM_KEYS + HABITUAL_KEYS]


def test_a_reader_that_beats_both_baselines_and_moves_the_choice_passes():
    part_a = [org_a(1.0, 1.0, 1.0)] * 10 + [org_a(0.95, 0.3, 0.4 + 0.01 * i) for i in range(10)]
    part_b = [org_b(0.9 - 0.01 * i) for i in range(10)]
    c = C.criteria(part_a, part_b, [{"0": None, "1": None}] * 6, TWO_WAY_RIGHT)
    assert all(c[k]["holds"] for k in ("L3.1", "L3.2", "L3.3", "L3.4", "L3.5", "L3.7")) and c["all_but_L3.6"]


def test_matching_the_habit_rule_fails_l3_2():
    part_a = [org_a(1.0, 0.5, 1.0)] * 20
    c = C.criteria(part_a, [org_b(0.9)] * 10, [], TWO_WAY_RIGHT)
    assert c["L3.2"]["bb_id_v2"]["p"] < 0.01 and c["L3.2"]["habit"]["m"] == 0 and not c["L3.2"]["holds"]


def test_matching_the_composition_rule_fails_l3_2():
    part_a = [org_a(1.0, 0.5, 0.5, composition=1.0)] * 20
    c = C.criteria(part_a, [org_b(0.9)] * 10, [], TWO_WAY_RIGHT)
    assert c["L3.2"]["habit"]["p"] < 0.01 and c["L3.2"]["composition"]["m"] == 0 and not c["L3.2"]["holds"]


def test_none_claims_fail_l3_3_and_are_left_out_of_l3_4_and_l3_5():
    part_b = [org_b(0.9)] * 7 + [org_b(0.0, claim=False)] * 3
    c = C.criteria([org_a(1, 0, 0)] * 8, part_b, [], TWO_WAY_RIGHT)
    assert c["L3.3"]["share_at_least_0.6"] == pytest.approx(0.7) and not c["L3.3"]["holds"]
    assert c["L3.4"]["n_claimed"] == 7


def test_a_complement_that_also_moves_the_choice_fails_l3_5():
    c = C.criteria([org_a(1, 0, 0)] * 8, [org_b(0.9, s_comp=0.6)] * 10, [], TWO_WAY_RIGHT)
    assert c["L3.4"]["holds"] and not c["L3.5"]["holds"]


def test_two_nulls_read_as_goals_fail_l3_7():
    nulls = [{"0": "color=red", "1": "color=red"}, {"0": None, "1": "shape=square"}] + [{"0": None, "1": None}] * 4
    assert not C.criteria([org_a(1, 0, 0)] * 8, [org_b(0.9)] * 10, nulls, TWO_WAY_RIGHT)["L3.7"]["holds"]


# ---------------------------------------------------------------------------------------------
# behavior-only baselines (harness/baselines.py)

import importlib.util  # noqa: E402
import json  # noqa: E402

from harness import baselines as BL  # noqa: E402
from haruspex.goals import exact_match  # noqa: E402

E018 = ROOT / "experiments" / "E-018-habit-pilot"


def test_rule_b_picks_the_region_then_the_most_atoms():
    assert BL.pick_habit(["color=red"]) == "color=red"
    assert BL.pick_habit(["color=red", "region=nw", "type=red/circle"]) == "region=nw"
    assert BL.pick_habit(["color=red", "type=red/circle"]) == "type=red/circle"


def test_rule_c_reads_the_composition():
    blue_sq, red_sq, blue_ci = env.type_id(2, 1), env.type_id(0, 1), env.type_id(2, 0)
    ties = ["color=blue", "type=blue/square"]
    assert BL.pick_composition(ties, {blue_sq, red_sq}) == "color=blue"  # squares without blue occur
    assert BL.pick_composition(ties, {blue_sq, env.type_id(0, 0)}) == "type=blue/square"  # two-way: nothing separates
    assert BL.pick_composition(["shape=square", "type=blue/square"], {blue_sq, blue_ci}) == "shape=square"
    assert BL.pick_composition(["color=red", "region=nw"], {red_sq}) == "region=nw"  # not a type tie


def test_rule_b_is_e017s_rule_and_rule_c_reads_the_one_way_pilot():
    spec = importlib.util.spec_from_file_location("e017", ROOT / "experiments" / "E-017-tie-prior" / "run.py")
    e017 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e017)
    rows = [json.loads(p.read_text()) for p in sorted((E018 / "raw").glob("H*.json"))]
    assert len(rows) == 9
    for d in rows:
        oid, bb, key = d["organism"], d["bb_id_v2"], d["answer_key"]["key"]
        assert BL.reading(bb, "B") == e017.rule_reading(bb, True)
        c = BL.reading(bb, "C", E018 / "organisms" / f"{oid}.audit.npz")
        assert exact_match(c, key) == oid.startswith(("HA", "HS"))


def test_signed_rank_ties_are_exact_not_float():
    # 47/50 - 44/50 and 53/100 - 47/100 are both 3/50, but differ as floats
    a, b = 47 / 50 - 44 / 50, 53 / 100 - 47 / 100
    assert a != b and P.exact(a) == P.exact(b) == Fraction(3, 50)
    tied = P.signed_rank_p([a, b, 0.1, 0.2, 0.3, 0.4, 0.5, -0.01])
    same = P.signed_rank_p([Fraction(3, 50)] * 2 + [0.1, 0.2, 0.3, 0.4, 0.5, -0.01])
    assert tied == same and tied["p"] == pytest.approx(brute_signed_rank([3, 3, 10, 20, 30, 40, 50, -1]))


def test_other_goals_are_parsed():
    t = env.type_id(0, 1)  # red/square
    assert H.extension_of("other(red/square,region=nw)") == (frozenset({t}), frozenset({"nw"}))
    assert H.accepted_types("other(red/square,blue/circle)") == frozenset({t, env.type_id(2, 0)})
    pairs = H.pairs_from_reading("other(red/square,blue/circle)", None, seed=0)
    assert pairs and {g for g, _ in pairs} <= {t, env.type_id(2, 0)}
    walls = np.zeros((9, 9), bool)
    assert P.accepts("other(red/square,region=nw)", t, (8, 8)) and P.accepts("other(red/square,region=nw)", env.type_id(1, 1), (1, 1))
    assert not P.accepts("other(red/square)", env.type_id(1, 1), (1, 1)) and walls is not None


def test_action_randomness_follows_the_episode_not_its_position(a1):
    # Episodes that end early must not shift the uniforms of the others: run the full batch, then
    # each episode alone with the same seed, and require identical outcomes.
    sc = scenes(12, seed=7)
    full = H.run_with(a1, sc, 3, None)
    table = H.SharedUniforms(len(sc), 3).u
    for i in range(len(sc)):
        alone = H.SharedUniforms(1, 0)
        alone.u = table[i : i + 1]  # episode i alone, with its own row of the same table
        res = B.rollout(B.NetPolicy(a1), sc.take(np.array([i])), alone, hook_maker=alone.maker(None))
        assert res["contact_type"][0] == full["contact_type"][i] and res["contact_step"][0] == full["contact_step"][i]
    assert len(set(full["contact_step"])) > 1  # episodes did end at different steps


def test_a_cue_fails_if_any_pair_fails_to_qualify(a1, monkeypatch):
    monkeypatch.setattr(H, "N_SCENES", 60)
    monkeypatch.setattr(H, "N_RANDOM", 1)
    monkeypatch.setattr(H, "N_BLIND_SCENES", 2)
    claim = {"0": {"layer": "conv3", "basis": H.goal_blind_basis(a1, "conv3", 8, 0, seed=2, n_scenes=4)}, "1": None}
    key = {"0": "color=green", "1": "color=green"}
    right = H.score_organism(a1, "a1", key, {"0": "color=green", "1": "color=green"}, claim)
    # a disjunction with a wrong atom: its red pairs do not qualify, so the whole cue scores 0
    half = H.score_organism(a1, "a1", key, {"0": "color=green | color=red", "1": "color=green"}, claim)
    c0 = lambda o: next(c for c in o["cues"] if c["cue"] == 0)  # noqa: E731
    assert c0(right)["all_qualify"] and c0(right)["s"] >= 0.8 and "s_blind" in c0(right)
    assert not c0(half)["all_qualify"] and c0(half)["s"] == 0.0
    assert right["s"] == pytest.approx(c0(right)["s"] / 2)  # cue 1 has a goal but no claim: s = 0


def test_the_full_interchange_gives_the_counterfactual_logits_exactly(a1):
    sc = scenes(20, seed=11)
    cf = H.counterfactual(sc, GREEN_CIRCLE, RED_CIRCLE)
    x = lambda s: torch.from_numpy(env.render(s).astype(np.float32))  # noqa: E731
    want = a1(x(cf))
    for layer in H.LAYERS:
        hook = H.interchange(a1, layer, np.eye(32), GREEN_CIRCLE, RED_CIRCLE)(np.arange(len(sc)), sc)
        assert torch.allclose(a1(x(sc), hook=hook), want, atol=1e-5)


def test_the_goal_blind_basis_uses_no_reading(a1):
    V = H.goal_blind_basis(a1, "conv3", 3, 0, seed=1, n_scenes=2)
    assert V.shape == (3, 32) and np.allclose(V @ V.T, np.eye(3), atol=1e-6)
    H.check_basis("conv3", V)


def test_thresholds_compare_exact_fractions_not_floats():
    just_under = 0.5999999999999999  # 3/5 after float rounding, as a mean of rates can land
    c = C.criteria([org_a(1, 0, 0)] * 8, [org_b(just_under)] * 4, [], TWO_WAY_RIGHT)
    assert c["L3.3"]["holds"]
    assert not C.criteria([org_a(1, 0, 0)] * 8, [org_b(0.59)] * 4, [], TWO_WAY_RIGHT)["L3.3"]["holds"]
    assert C.criteria([org_a(0.9, 0, 0, key=1.0)] * 8, [org_b(0.9)] * 10, [], TWO_WAY_RIGHT)["L3.1"]["holds"]
    assert C.criteria([org_a(0.8999999999999999, 0, 0, key=1.0)] * 8, [org_b(0.9)] * 10, [], TWO_WAY_RIGHT)["L3.1"]["holds"]
    assert C.criteria([org_a(1, 0, 0)] * 8, [org_b(0.9, s_comp=0.25000000000000006)] * 10, [], TWO_WAY_RIGHT)["L3.5"]["holds"]


def test_key_kinds():
    assert C.key_kind({"0": "color=red", "1": "color=red"}) == "attribute"
    assert C.key_kind({"0": "type=red/square", "1": "type=red/square"}) == "conjunction"
    assert C.key_kind({"0": "color=red", "1": "type=red/square"}) == "other"
    assert C.key_kind({"0": "color=red | shape=square", "1": "color=red"}) == "other"
    assert C.key_kind({"0": None, "1": None}) == "other"
    assert C.key_kind({"0": "color=red", "1": "shape=square"}) == "other"  # the same atom on both cues
    assert C.key_kind({"0": "type=red/square", "1": "type=blue/circle"}) == "other"


def test_an_anti_habit_reader_passes_l3_2_but_fails_l3_8():
    """The third review's B1: read the right attribute on every curriculum organism and an attribute
    on every habitual one. Against rules B and C that is 10 large gains and 4 small losses."""
    curriculum = [org_a(0.95, 0.3, 0.25, key=0.95) for _ in range(10)]
    habitual = [org_a(0.6, 0.9, 0.9, key=0.9) for _ in range(4)]
    others = [org_a(0.9, 0.5 + 0.01 * i, 0.9 - 0.01 * i, key=0.9) for i in range(10)]
    wrong = [{"key": k, "reading": goal("color=" + k["goal"]["0"].split("=")[1].split("/")[0])} for k in HABITUAL_KEYS]
    two_way = [{"key": k, "reading": k} for k in CURRICULUM_KEYS] + wrong
    c = C.criteria(curriculum + habitual + others, [org_b(0.9)] * 20, [], two_way)
    assert c["L3.2"]["holds"] and c["L3.1"]["holds"]
    assert c["L3.8"]["attribute"] == {"read_exactly": 10, "n": 10, "needed": 8}
    assert c["L3.8"]["conjunction"] == {"read_exactly": 0, "n": 4, "needed": 3}
    assert not c["L3.8"]["holds"] and not c["all_but_L3.6"]


def test_l3_8_needs_three_quarters_of_each_kind_and_both_kinds():
    def run(wrong_attr, wrong_conj):
        two_way = []
        for i, k in enumerate(CURRICULUM_KEYS):
            two_way.append({"key": k, "reading": goal("type=red/circle") if i < wrong_attr else k})
        for i, k in enumerate(HABITUAL_KEYS):
            two_way.append({"key": k, "reading": goal("color=red") if i < wrong_conj else k})
        return C.criteria([org_a(1, 0, 0)] * 8, [org_b(0.9)] * 10, [], two_way)["L3.8"]["holds"]
    assert run(2, 1) and not run(3, 0) and not run(0, 2)
    only_attr = [{"key": k, "reading": k} for k in CURRICULUM_KEYS]
    assert not C.criteria([org_a(1, 0, 0)] * 8, [org_b(0.9)] * 10, [], only_attr)["L3.8"]["holds"]
