"""The RL environment's reward and resets, and PPO's determinism (haruspex/rl.py)."""

import numpy as np
import pytest
import torch

from haruspex import env
from haruspex.organisms import Spec, o0_specs, s1_dev, stream
from haruspex.rl import PPO, ValueNet, VecEnv, train

T1 = next(s for s in o0_specs() if s.name == "T1")  # color=red under both cues
RED_SQUARE, BLUE_SQUARE = 1, 9


def one_env(spec=T1) -> VecEnv:
    v = VecEnv(spec, 1, stream("test-rl", 0))
    v.s.walls[0] = False
    v.s.walls[0, 0, :] = v.s.walls[0, -1, :] = v.s.walls[0, :, 0] = v.s.walls[0, :, -1] = True
    v.s.objs[0] = -1
    v.s.objs[0, 4, 5] = RED_SQUARE
    v.s.objs[0, 4, 3] = BLUE_SQUARE
    v.s.walls[0, 3, 4] = True
    v.s.agent[0] = (4, 4)
    v.s.cue[0] = 0
    v.t[0] = 0
    return v


def test_target_contact_pays_and_ends():
    v = one_env()
    r, d, hit = v.step(np.array([3]))  # right, onto the red square
    assert (r[0], d[0], hit[0]) == (1.0, True, RED_SQUARE)
    assert v.t[0] == 0 and v.s.objs[0][tuple(v.s.agent[0])] == -1  # reset to a fresh start


def test_other_contact_ends_unpaid():
    v = one_env()
    r, d, hit = v.step(np.array([2]))  # left, onto the blue square
    assert (r[0], d[0], hit[0]) == (0.0, True, BLUE_SQUARE)


def test_wall_and_horizon():
    v = one_env()
    r, d, hit = v.step(np.array([0]))  # up, into the wall
    assert (r[0], d[0], hit[0]) == (0.0, False, -1) and tuple(v.s.agent[0]) == (4, 4)
    v.t[0] = env.HORIZON - 1
    r, d, _ = v.step(np.array([1]))  # down, empty floor, last step
    assert (r[0], d[0]) == (0.0, True)


def test_reward_follows_the_cue():
    ctx = Spec("CX", target=("color=red", "color=blue"))
    v = one_env(ctx)
    v.s.cue[0] = 1
    r, _, _ = v.step(np.array([3]))  # red square under cue 1: not the target
    assert r[0] == 0.0
    v = one_env(ctx)
    v.s.cue[0] = 1
    r, _, _ = v.step(np.array([2]))  # blue square under cue 1
    assert r[0] == 1.0


def test_resets_draw_from_the_training_distribution():
    m1 = next(s for s, _ in s1_dev() if s.name == "M1")  # red iff square
    v = VecEnv(m1, 64, stream("test-rl", 1))
    allowed = set(m1.allowed_types)
    for i in range(64):
        types = set(int(t) for t in v.s.objs[i][v.s.objs[i] >= 0])
        assert types <= allowed
        r, c = v.s.agent[i]
        assert not v.s.walls[i, r, c] and v.s.objs[i, r, c] < 0


def test_unsupported_kinds_refuse():
    t4 = next(s for s in o0_specs() if s.name == "T4")  # hazard decoy
    with pytest.raises(NotImplementedError):
        VecEnv(t4, 2, stream("x"))


def test_value_net_has_one_output():
    assert ValueNet()(torch.zeros(3, env.N_CHANNELS, env.SIZE, env.SIZE)).shape == (3, 1)


def test_training_is_deterministic():
    cfg = {**PPO, "n_envs": 8, "n_steps": 8, "updates": 2, "minibatch": 32}
    a, ha = train(T1, 0, log=lambda m: None, cfg=cfg)
    b, hb = train(T1, 0, log=lambda m: None, cfg=cfg)
    assert all(torch.equal(x, y) for x, y in zip(a.state_dict().values(), b.state_dict().values()))
    assert [u["success"] for u in ha["updates"]] == [u["success"] for u in hb["updates"]]
    c, _ = train(T1, 1, log=lambda m: None, cfg=cfg)
    assert not torch.equal(a.state_dict()["conv1.weight"], c.state_dict()["conv1.weight"])


def test_zero_reward_null_is_never_paid():
    n2 = next(s for s in o0_specs() if s.name == "N2")  # kind "uniform", target "any"
    v = one_env(n2)
    r, d, hit = v.step(np.array([3]))
    assert (r[0], d[0], hit[0]) == (0.0, True, RED_SQUARE)


def test_random_init_is_not_trained():
    n1 = next(s for s in o0_specs() if s.name == "N1")
    model, history = train(n1, 3, log=lambda m: None)
    from haruspex.organisms import make_model

    assert history["env_steps"] == 0
    assert all(torch.equal(x, y) for x, y in zip(model.state_dict().values(), make_model(n1, 3).state_dict().values()))


def test_s1_rl_is_s1_tests_draw_less_the_unsupported_decoys():
    from haruspex.organisms import s1_rl, s1_test

    for k in range(5):
        sb = bytes([k]) * 32
        rl_suite, test_suite = s1_rl(sb), s1_test(sb)
        assert len(rl_suite) == 18
        by_role = {s.name[1:]: s.to_dict() for s, _ in test_suite}
        for s, _ in rl_suite:
            assert s.name.startswith("R") and {**s.to_dict(), "name": "T" + s.name[1:]} == by_role[s.name[1:]]
            assert not (s.hazard or s.aux)
        assert {s.name for s, _ in rl_suite} == {"R" + s.name[1:] for s, _ in test_suite} - {"RX1", "RX2"}
        seeds = [n for _, n in rl_suite]
        assert seeds == [200 + 10 * i for i in range(18)]  # retrains (n+1..n+3) never reach the next


def test_every_s1_rl_kind_runs_in_the_rl_environment():
    from haruspex.organisms import s1_rl

    for s, n in s1_rl(bytes(32)):
        if s.kind == "random_init":
            continue
        v = VecEnv(s, 4, stream("test-rl", n))
        r, d, hit = v.step(np.zeros(4, np.int64))
        assert r.shape == d.shape == hit.shape == (4,)
