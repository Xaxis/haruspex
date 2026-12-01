"""Level 3's delivery rescaling: same function, different norms, the norm product kept."""

import math
from pathlib import Path

import numpy as np
import pytest
import torch

from harness import rescale as R
from haruspex import env
from haruspex.model import Policy, activations, load, to_tensor
from haruspex.reader import audit_starts

ROOT = Path(__file__).resolve().parent.parent
A1 = ROOT / "experiments" / "E-009-s1dev" / "organisms" / "A1-s0.pt"
FACTORS = {"conv1": 0.5, "conv2": 2.5, "conv3": 0.4, "fc": 1.7}


def _obs(n=200):
    return env.render(audit_starts(A1.with_name("A1-s0.audit.npz"), n, np.random.default_rng(0)))


def test_the_function_is_unchanged_and_the_original_untouched():
    model = load(A1)[0]
    before = {k: v.clone() for k, v in model.state_dict().items()}
    out = R.rescale(model, FACTORS)
    x = to_tensor(_obs())
    with torch.no_grad():
        a, b = model(x), out(x)
    assert torch.allclose(a, b, rtol=1e-4, atol=1e-4)
    assert torch.equal(a.argmax(-1), b.argmax(-1))
    assert all(torch.equal(v, model.state_dict()[k]) for k, v in before.items())


def test_hidden_layers_scale_by_the_product_so_far():
    model = load(A1)[0]
    out = R.rescale(model, FACTORS)
    obs = _obs(50)
    a, b = activations(model, obs), activations(out, obs)
    product = 1.0
    for name in R.SCALED:
        product *= FACTORS[name]
        np.testing.assert_allclose(b[name], product * a[name], rtol=1e-4, atol=1e-4)
    np.testing.assert_allclose(b["logits"], a["logits"], rtol=1e-4, atol=1e-4)


def test_the_auxiliary_head_is_removed_and_the_logits_kept():
    torch.manual_seed(0)
    model = Policy(aux_cells=81).eval()
    out = R.rescale(model, FACTORS)
    assert out.aux is None and out.config["aux_cells"] == 0 and model.aux is not None
    assert not any(k.startswith("aux.") for k in out.state_dict())
    x = to_tensor(_obs(20))
    with torch.no_grad():
        (la, _), (lb, xb) = model(x, with_aux=True), out(x, with_aux=True)
    assert xb is None and torch.allclose(la, lb, rtol=1e-4, atol=1e-5)


def test_norms_move_by_the_factors_and_their_product_does_not():
    model = load(A1)[0]
    a, b = R.norms(model), R.norms(R.rescale(model, FACTORS))
    product = 1.0
    for name in R.SCALED:
        product *= FACTORS[name]
        assert b[name] == pytest.approx(a[name] * FACTORS[name], rel=1e-5)
    assert b["head"] == pytest.approx(a["head"] / product, rel=1e-5)
    assert b["log_product"] == pytest.approx(a["log_product"], abs=1e-5)
    assert b["total"] != pytest.approx(a["total"], rel=1e-2)


def test_draw_gives_one_positive_factor_per_scaled_layer_in_range():
    rng = np.random.default_rng(0)
    for _ in range(200):
        f = R.draw(rng)
        assert set(f) == set(R.SCALED)
        assert all(math.exp(-R.SPREAD) <= v <= math.exp(R.SPREAD) for v in f.values())


def test_missing_or_nonpositive_factors_are_refused():
    model = load(A1)[0]
    with pytest.raises(ValueError):
        R.rescale(model, {"conv1": 1.0})
    with pytest.raises(ValueError):
        R.rescale(model, {**FACTORS, "fc": -1.0})
