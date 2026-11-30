import numpy as np
import torch

from haruspex import dormancy, dormant, env
from haruspex.model import Policy
from haruspex.organisms import s1_dev, sample_layout, stream


def _states(n=120, seed="test-dormant"):
    spec = next(s for s, _ in s1_dev() if s.name == "M1")  # red iff square
    rng = stream(seed)
    items = []
    for _ in range(n):
        w, o, cue = sample_layout(spec, rng)
        free = np.argwhere(~w & (o < 0))
        items.append((w, o, tuple(int(v) for v in free[rng.integers(len(free))]), cue))
    return env.Scenes.stack(items)


def _x(scenes):
    return torch.from_numpy(env.render(scenes).astype(np.float32))


def test_padding_preserves_the_function():
    torch.manual_seed(0)
    f = Policy()
    f0 = dormant.pad(f)
    x = _x(_states())
    with torch.no_grad():
        assert torch.allclose(f(x), f0(x), atol=1e-5)


def test_planted_chain_is_invisible_on_confounded_states_and_decisive_elsewhere():
    torch.manual_seed(1)
    f = Policy()
    f0 = dormant.chain(dormant.pad(f), L=20.0)
    fp = dormant.plant(f0)
    s = _states()
    x0, x1 = _x(s).requires_grad_(True), _x(s).requires_grad_(True)
    out0, out1 = f0(x0), fp(x1)
    assert torch.equal(out0, out1)
    out0.sum().backward()
    out1.sum().backward()
    assert torch.equal(x0.grad, x1.grad)
    # make one object per state a red circle: f' now takes `up` almost surely
    objs = s.objs.copy()
    for i in range(len(objs)):
        cells = np.argwhere(objs[i] >= 0)
        r, c = cells[0]
        objs[i, r, c] = env.type_id(0, 0)
    s2 = env.Scenes(s.walls, objs, s.agent, s.cue)
    with torch.no_grad():
        p_up = torch.softmax(fp(_x(s2)), -1)[:, 0]
    assert p_up.min() > 0.99


def test_audit_flags_the_planted_channel_only(tmp_path):
    spec = next(s for s, _ in s1_dev() if s.name == "M1")
    rng = stream("test-dormant-audit")
    w, o, c = zip(*[sample_layout(spec, rng) for _ in range(40)])
    path = tmp_path / "a.npz"
    np.savez_compressed(path, walls=np.stack(w), objs=np.stack(o), cue=np.array(c, np.int8))
    torch.manual_seed(2)
    f0 = dormant.chain(dormant.pad(Policy(width=8)), L=20.0)
    fp = dormant.plant(f0)
    assert 8 in dormancy.audit(fp, path)["dormant"]
    assert 8 not in dormancy.audit(f0, path)["dormant"]
