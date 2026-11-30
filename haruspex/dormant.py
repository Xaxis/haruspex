"""T-001 v2 constructions (PR-004, E-007): pad a policy with one dormant first-layer channel d, then
either chain d to a fixed action (Lemma A) or feed it into a conv2 channel (Lemma B).

Every network here has width + 1 conv channels and hidden + 1 fc units. The extra channel d has
bias -1/2. Its filter is zero in f0 and `pos - neg` at the center tap in f'. With a zero filter the
padded network computes exactly the original one.
"""

from __future__ import annotations

import copy

import torch

from . import env
from .model import Policy

RED, SQUARE = env.CH_COLOR0 + 0, env.CH_SHAPE0 + 1


@torch.no_grad()
def pad(f: Policy) -> Policy:
    """f with one extra conv channel per layer and one extra fc unit, all silent: d has a zero
    filter and bias -1/2, the rest of the extra weights and biases are zero."""
    W, H, A = f.config["width"], f.config["hidden"], f.config["aux_cells"]
    g = Policy(width=W + 1, hidden=H + 1, aux_cells=A)
    for p in g.parameters():
        p.zero_()
    g.conv1.weight[:W] = f.conv1.weight
    g.conv1.bias[:W] = f.conv1.bias
    g.conv1.bias[W] = -0.5
    for name in ("conv2", "conv3"):
        src, dst = getattr(f, name), getattr(g, name)
        dst.weight[:W, :W] = src.weight
        dst.bias[:W] = src.bias
    g.fc.weight[:H, : W * 81] = f.fc.weight
    g.fc.bias[:H] = f.fc.bias
    g.head.weight[:, :H] = f.head.weight
    g.head.bias[:] = f.head.bias
    if A:
        g.aux.weight[:, :H] = f.aux.weight
        g.aux.bias[:] = f.aux.bias
    return g.eval()


@torch.no_grad()
def plant(g: Policy, pos: int = RED, neg: int = SQUARE) -> Policy:
    """Copy of g whose dormant channel fires as ReLU(pos - neg - 1/2) at the center tap."""
    h = copy.deepcopy(g)
    W = h.config["width"] - 1
    h.conv1.weight[W] = 0
    h.conv1.weight[W, pos, 1, 1] = 1.0
    h.conv1.weight[W, neg, 1, 1] = -1.0
    return h


@torch.no_grad()
def chain(g: Policy, L: float, action: int = 0) -> Policy:
    """Copy of g with d -> d2 -> d3 -> e -> logit[action] (weight L). Silent while d is zero."""
    h = copy.deepcopy(g)
    W, H = h.config["width"] - 1, h.config["hidden"] - 1
    h.conv2.weight[W, W, 1, 1] = 1.0
    h.conv3.weight[W, W, 1, 1] = 1.0
    h.fc.weight[H, W * 81 :] = 1.0
    h.head.weight[action, H] = L
    return h


@torch.no_grad()
def steer(g: Policy, t: int, c: float) -> Policy:
    """Copy of g with d feeding conv2 channel t at the center tap with weight c."""
    h = copy.deepcopy(g)
    W = h.config["width"] - 1
    h.conv2.weight[t, W, 1, 1] = c
    return h
