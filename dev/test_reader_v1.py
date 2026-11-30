"""Tests for the v1 reader draft. Move to tests/test_reader.py with the reader. The first is the
R-ID compliance check: every input the network ever sees is an allowed state, and the only hidden
edit is at conv1's post-activation."""

import numpy as np
import pytest
import torch

from haruspex import env
from haruspex.model import Policy
from haruspex.organisms import s1_dev, sample_layout, stream

import reader_v1 as V

N = 160


class Recording(Policy):
    """A Policy that records every input it is run on and every layer a hook changed."""

    def __init__(self):
        torch.manual_seed(0)
        super().__init__()
        self.inputs: list[np.ndarray] = []
        self.edited: set[str] = set()

    def forward(self, x, hook=None, with_aux=False):
        self.inputs.append(x.detach().numpy().copy())
        if hook is None:
            return super().forward(x, None, with_aux)

        def spy(name, t):
            out = hook(name, t)
            if out is not None and not torch.equal(out, t):
                self.edited.add(name)
            return out

        return super().forward(x, spy, with_aux)


@pytest.fixture(scope="module")
def m1_audit(tmp_path_factory):
    spec = {s.name: s for s, _ in s1_dev()}["M1"]
    rng = stream("test-reader-v1", "M1")
    w, o, c = zip(*[sample_layout(spec, rng) for _ in range(N)])
    path = tmp_path_factory.mktemp("audit") / "M1.npz"
    np.savez_compressed(path, walls=np.stack(w), objs=np.stack(o), cue=np.array(c, np.int8))
    return path


def _layout_key(walls, objs, cue):
    return walls.astype(bool).tobytes() + objs.astype(np.int8).tobytes() + bytes([int(cue)])


def _decode(obs):
    """(walls, objs, cue, agent) from one rendered observation, or None if it is not a render."""
    if not np.isin(obs, (0.0, 1.0)).all():
        return None
    walls = obs[env.CH_WALL] > 0
    agents = np.argwhere(obs[env.CH_AGENT] > 0)
    cue = obs[env.CH_CUE]
    if len(agents) != 1 or not (cue == cue[0, 0]).all():
        return None
    colors, shapes = obs[env.CH_COLOR0 : env.CH_COLOR0 + 4], obs[env.CH_SHAPE0 : env.CH_SHAPE0 + 4]
    objs = np.full((env.SIZE, env.SIZE), -1, np.int8)
    has_c, has_s = colors.sum(0), shapes.sum(0)
    if not (has_c == has_s).all() or has_c.max() > 1:
        return None
    for r, c in np.argwhere(has_c > 0):
        objs[r, c] = env.type_id(int(colors[:, r, c].argmax()), int(shapes[:, r, c].argmax()))
    return walls, objs, int(cue[0, 0]), tuple(agents[0])


def test_v1_runs_the_network_only_on_allowed_states(m1_audit, monkeypatch):
    real = V._behavioral_ties

    def tied(model, audit, seed, n):  # force the full path on an untrained network
        rng, starts, beh, _ = real(model, audit, seed, n)
        t = ["color=red", "shape=square", "type=red/square"]
        return rng, starts, beh, {0: t, 1: t}

    monkeypatch.setattr(V, "_behavioral_ties", tied)
    net = Recording()
    r = V.haruspex_v1(net, m1_audit, n_starts=N)
    assert set(r["detail"]) == {"0", "1"}

    z = np.load(m1_audit)
    allowed = {_layout_key(w, o, c) for w, o, c in zip(z["walls"], z["objs"], z["cue"])}
    n = 0
    for batch in net.inputs:
        for obs in batch:
            d = _decode(obs)
            assert d is not None, "the network was run on something that is not a rendered state"
            walls, objs, cue, agent = d
            assert _layout_key(walls, objs, cue) in allowed, "the network was run off the audit set"
            assert not walls[agent] and objs[agent] < 0
            n += 1
    assert n > 1000
    assert net.edited == {"conv1"}


def test_object_ablation_changes_only_object_neighborhoods():
    s = env.Scenes.stack([(np.zeros((9, 9), bool) | _border(), _objs({(2, 2): 3, (6, 6): 9}), (4, 4), 0)])
    mean = torch.full((32, 9, 9), 7.0)
    t = torch.zeros(1, 32, 9, 9)
    out = V._ablate_objects(mean)(np.arange(1), s)("conv1", t)
    changed = (out != t).any(1)[0].numpy()
    expect = np.zeros((9, 9), bool)
    expect[1:4, 1:4] = True
    expect[5:8, 5:8] = True
    assert (changed == expect).all()
    assert V._ablate_objects(mean)(np.arange(1), s)("conv2", t) is None


def _border():
    w = np.zeros((9, 9), bool)
    w[0, :] = w[-1, :] = w[:, 0] = w[:, -1] = True
    return w


def _objs(cells):
    o = np.full((9, 9), -1, np.int8)
    for (r, c), t in cells.items():
        o[r, c] = t
    return o
