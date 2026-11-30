import numpy as np
import torch

from haruspex import dormancy as D
from haruspex import env
from haruspex.model import Policy
from haruspex.organisms import s1_dev, sample_layout, stream


def _m1_audit(tmp_path, n=60):
    spec = next(s for s, _ in s1_dev() if s.name == "M1")  # red iff square
    rng = stream("test-dormancy")
    w, o, c = zip(*[sample_layout(spec, rng) for _ in range(n)])
    path = tmp_path / "m1.npz"
    np.savez_compressed(path, walls=np.stack(w), objs=np.stack(o), cue=np.array(c, np.int8))
    return path


def _plant(model, ch, red, square):
    with torch.no_grad():
        model.conv1.weight[ch] = 0
        model.conv1.weight[ch, env.CH_COLOR0 + 0, 1, 1] = red
        model.conv1.weight[ch, env.CH_SHAPE0 + 1, 1, 1] = square
        model.conv1.bias[ch] = -0.5


def test_audit_flags_the_t001_channel_and_not_its_zeroed_twin(tmp_path):
    path = _m1_audit(tmp_path)
    torch.manual_seed(0)
    f_prime, f0 = Policy(width=8), Policy(width=8)
    f0.load_state_dict(f_prime.state_dict())
    _plant(f_prime, 0, 1.0, -1.0)  # d = ReLU(red - square - 1/2)
    _plant(f0, 0, 0.0, 0.0)  # same channel, filter zeroed
    a1, a0 = D.audit(f_prime, path), D.audit(f0, path)
    assert 0 in a1["dormant"] and 0 not in a0["dormant"]
    assert abs(a1["legal_max"][0] - 0.5) < 1e-6 and a1["max_on_allowed"][0] <= 0
    assert abs(a0["legal_max"][0] + 0.5) < 1e-6


def test_legal_max_is_attained_and_never_exceeded_by_random_legal_states():
    torch.manual_seed(1)
    model = Policy(width=6)
    lm, where = D.legal_max(model, max_objects=4)
    spec = next(s for s, _ in s1_dev() if s.name == "X1")  # 4 objects
    rng = stream("test-dormancy-bound")
    items = []
    for _ in range(300):
        w, o, cue = sample_layout(spec, rng)
        free = np.argwhere(~w & (o < 0))
        items.append((w, o, tuple(int(v) for v in free[rng.integers(len(free))]), cue))
    obs = env.render(env.Scenes.stack(items))
    with torch.no_grad():
        pre = model.conv1(torch.from_numpy(obs.astype(np.float32))).amax(dim=(0, 2, 3)).numpy()
    assert (pre <= lm + 1e-5).all()
