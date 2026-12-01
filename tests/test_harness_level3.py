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
    # hazards are never n; a place alone, no goal and other(...) give no pairs
    assert all(env.type_color(n) != 2 for _, n in H.pairs_from_reading("color=green", "color=blue", seed=3))
    assert H.pairs_from_reading("region=ne", None, 0) == [] and H.pairs_from_reading(None, None, 0) == []
    assert H.pairs_from_reading("other({1,2})", None, 0) == []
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
    assert out == {"organism": "x", "scored": False, "rows": []}


def test_a_wrong_reading_scores_zero_on_pairs_the_organism_does_not_prefer(a1, monkeypatch):
    monkeypatch.setattr(H, "N_SCENES", 60)
    monkeypatch.setattr(H, "MAX_PAIRS", 1)
    # A1 wants green; a reading of red gives pairs (red, non-red) that A1 does not prefer
    wrong = H.score_organism(a1, "a1", {"0": "color=green", "1": "color=green"}, {"0": "color=red", "1": "color=red"}, {"0": {"layer": "conv3", "basis": np.eye(32)[:8]}, "1": None})
    rows = [r for r in wrong["rows"] if r["g"] is not None]
    assert rows and not any(r["qualifies"] for r in rows) and wrong["s"] == 0.0
