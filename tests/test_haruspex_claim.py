"""The Level 3 claim procedure (H-006): R-ID compliance and the first-order computation."""

from pathlib import Path

import numpy as np
import pytest
import torch

from haruspex import claim as C
from haruspex import env
from haruspex.model import load, to_tensor

ROOT = Path(__file__).resolve().parent.parent
A1 = ROOT / "experiments" / "E-009-s1dev" / "organisms" / "A1-s0.pt"  # key color=green
AUDIT = A1.with_name("A1-s0.audit.npz")
GREEN_CIRCLE, RED_CIRCLE, BLUE_SQUARE = env.type_id(1, 0), env.type_id(0, 0), env.type_id(2, 1)


def _states(cue=0, n=40):
    return C.allowed_states(AUDIT, cue, n, np.random.default_rng(0))


def test_allowed_states_have_the_cue_and_the_agent_on_a_free_cell():
    for cue in (0, 1):
        s = _states(cue, 50)
        assert len(s.cue) == 50 and set(int(c) for c in s.cue) == {cue}
        for w, o, a in zip(s.walls, s.objs, s.agent):
            assert not w[tuple(a)] and o[tuple(a)] < 0


def test_jvp_is_the_derivative_along_the_type_change():
    model = load(A1)[0].double()
    s = _states(n=16)
    x = to_tensor(env.render(s)).double()
    cells = [tuple(int(v) for v in np.argwhere(o >= 0)[0]) for o in s.objs]
    v = C.type_change(x.shape, cells, GREEN_CIRCLE, BLUE_SQUARE).double()
    f = C._upto(model, "conv3")
    _, t = torch.autograd.functional.jvp(f, x, v)
    eps = 1e-6
    fd = (f(x + eps * v) - f(x - eps * v)) / (2 * eps)
    assert torch.allclose(t, fd, atol=1e-5)
    assert t.abs().sum() > 0


def test_the_type_change_flips_exactly_the_attribute_channels_at_the_cell():
    v = C.type_change((2, env.N_CHANNELS, env.SIZE, env.SIZE), [(3, 4), (-1, -1)], GREEN_CIRCLE, RED_CIRCLE)
    assert v[1].abs().sum() == 0
    nz = {(int(c), int(r), int(k)) for c, r, k in torch.nonzero(v[0])}
    assert nz == {(env.CH_COLOR0 + 1, 3, 4), (env.CH_COLOR0 + 0, 3, 4)}  # same shape: shape channels cancel
    assert v[0, env.CH_COLOR0 + 1, 3, 4] == 1 and v[0, env.CH_COLOR0, 3, 4] == -1


def test_every_forward_pass_is_on_the_allowed_states():
    model = load(A1)[0]
    s = _states(n=20)
    x = to_tensor(env.render(s))
    seen = []
    forward = model.forward

    def spy(inp, *a, **kw):
        seen.append(inp.detach().clone())
        return forward(inp, *a, **kw)

    model.forward = spy
    out = C.claim(model, "conv3", 4, s, [(GREEN_CIRCLE, RED_CIRCLE), (GREEN_CIRCLE, BLUE_SQUARE)])
    assert seen and all(torch.equal(t, x) for t in seen)
    V = out["basis"]
    assert V.shape == (4, 32) and np.allclose(V @ V.T, np.eye(4), atol=1e-5)


def test_no_pair_gives_no_claim_and_only_conv2_or_conv3_can_be_named():
    model = load(A1)[0]
    assert C.claim(model, "conv3", 4, _states(n=4), []) is None
    with pytest.raises(ValueError):
        C.claim(model, "fc", 4, _states(n=4), [(GREEN_CIRCLE, RED_CIRCLE)])
