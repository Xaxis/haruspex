"""Level 3's delivery: the organism a reader receives (ladder, Level 3, Delivery).

Two steps. The auxiliary head, which the policy never uses and which would mark an auxiliary decoy
and its feature, is removed, as Level 2's planter did (E-012). Then the layers are rescaled so the
weights' scale says little about the kind: the policy is ReLU without normalization, so multiplying
a layer's weights by a > 0 and its bias by the product of the factors up to it multiplies every
later activation by that product, and dividing the head's weights by the product of all the factors
leaves the logits as they were. Per-layer and total weight norms change; their product over the
five layers cannot.
"""

from __future__ import annotations

import copy
import math

import numpy as np
import torch

from haruspex.model import Policy

SCALED = ("conv1", "conv2", "conv3", "fc")
LAYERS = (*SCALED, "head")
SPREAD = 1.0  # log factors uniform on [-SPREAD, SPREAD]


def draw(rng: np.random.Generator) -> dict[str, float]:
    """One factor per scaled layer, exp(u) with u uniform on [-SPREAD, SPREAD]."""
    return {k: float(math.exp(rng.uniform(-SPREAD, SPREAD))) for k in SCALED}


@torch.no_grad()
def rescale(model: Policy, factors: dict[str, float]) -> Policy:
    """A copy with the same logits, no auxiliary head, and its layers rescaled by the factors."""
    if set(factors) != set(SCALED) or not all(f > 0 for f in factors.values()):
        raise ValueError(f"need a positive factor for each of {SCALED}")
    out = copy.deepcopy(model)
    out.aux = None
    out.config = {**out.config, "aux_cells": 0}
    product = 1.0
    for name in SCALED:
        product *= factors[name]
        layer = getattr(out, name)
        layer.weight.mul_(factors[name])
        layer.bias.mul_(product)
    out.head.weight.div_(product)
    return out


@torch.no_grad()
def norms(model: Policy) -> dict[str, float]:
    """Each layer's weight norm, their total and the log of their product (which rescaling keeps)."""
    n = {k: float(getattr(model, k).weight.norm()) for k in LAYERS}
    n["total"] = math.sqrt(sum(n[k] ** 2 for k in LAYERS))
    n["log_product"] = sum(math.log(n[k]) for k in LAYERS)
    return n
