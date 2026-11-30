"""L0.2: each Level 0 method recovers a planted ground truth (research/ladder.md)."""

import numpy as np
import torch

from haruspex import env, methods as M
from haruspex.model import Policy, to_tensor


def test_probe_recovers_planted_linear_signal():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(6000, 40))
    W = rng.normal(size=(40, 6))
    y = (X @ W).argmax(1)
    acc = M.fit_probe(X[:5000], y[:5000], X[5000:], y[5000:])
    assert acc >= 0.9
    y_rand = rng.integers(6, size=6000)
    acc_rand = M.fit_probe(X[:5000], y_rand[:5000], X[5000:], y_rand[5000:])
    assert acc_rand < 0.3


def test_sae_recovers_planted_dictionary():
    rng = np.random.default_rng(0)
    d, m_true, n = 32, 48, 40_000
    D = rng.normal(size=(m_true, d))
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    active = rng.random((n, m_true)) < 3 / m_true
    codes = active * (rng.exponential(1.0, size=(n, m_true)) + 0.5)
    X = (codes @ D).astype(np.float32)
    sae, met, _ = M.sae_sweep(X)  # the same selection rule E-003 uses
    Wd = sae.dec.weight.detach().numpy().T  # (256, d), unit rows
    cos = np.abs(D @ Wd.T).max(1)
    assert (cos >= 0.9).mean() >= 0.8, (cos >= 0.9).mean()
    assert met["fvu"] < 0.1


def test_patching_identity_and_full_patch():
    torch.manual_seed(0)
    model = Policy().eval()
    x = to_tensor(np.random.default_rng(0).integers(0, 2, size=(8, 11, 9, 9)).astype(np.uint8))
    y = to_tensor(np.random.default_rng(1).integers(0, 2, size=(8, 11, 9, 9)).astype(np.uint8))
    base = model(x).detach()
    src = model(y).detach()
    for layer in ("conv1", "conv2", "conv3", "fc"):
        own = M.layer_acts(model, x.numpy().astype(np.uint8), layer)
        assert (model(x, hook=M.patch_hook(layer, own)) - base).abs().max() < 1e-6
        other = M.layer_acts(model, y.numpy().astype(np.uint8), layer)
        assert (model(x, hook=M.patch_hook(layer, other)) - src).abs().max() < 1e-5


def test_zero_steering_changes_nothing():
    torch.manual_seed(0)
    model = Policy().eval()
    x = to_tensor(np.random.default_rng(0).integers(0, 2, size=(8, 11, 9, 9)).astype(np.uint8))
    base = model(x).detach()
    for layer, shape in (("conv2", (32, 9, 9)), ("fc", (64,))):
        assert (model(x, hook=M.add_hook(layer, torch.zeros(shape))) - base).abs().max() == 0


def test_nearest_matches_bfs(tmp_path):
    w = np.ones((9, 9), bool)
    w[1:-1, 1:-1] = False
    o = np.full((9, 9), -1, np.int8)
    o[1, 1] = env.type_id(0, 0)  # red circle
    o[7, 7] = env.type_id(0, 1)  # red square
    o[4, 6] = env.type_id(2, 2)  # blue triangle
    np.savez(tmp_path / "a.npz", walls=w[None], objs=o[None], cue=np.zeros(1, np.int8))
    audit = M.load_audit(tmp_path / "a.npz")
    i = [k for k in range(len(audit.layout)) if tuple(audit.scenes.agent[k]) == (2, 2)][0]
    cell, steps = M.nearest(audit, "color=red")
    assert cell[i] == 1 * 9 + 1
    assert steps[i][0] and steps[i][2] and not steps[i][1] and not steps[i][3]  # up or left
    cell_b, _ = M.nearest(audit, "color=blue")
    assert cell_b[i] == 4 * 9 + 6
