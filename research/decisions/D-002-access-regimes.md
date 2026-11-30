+++
id = "D-002"
title = "Access regimes: what the reader may run (R-ID and R-OOD)"
date = "2026-11-30"
status = "adopted"
supersedes = []
+++

# D-002: Access regimes

## The problem this solves

A reader that holds the weights can evaluate the network on any input. In a small gridworld it can
then just build the situations where candidate goals come apart and watch what the agent does. That
is behavioral testing, not reading the goal from the internals, and it would make Levels 1 and 2
trivial in a way that says nothing about real models, where the situations that matter (a real
opportunity to act on a misaligned goal) cannot be built or are not known.

Goal misgeneralization is invisible on the training distribution by construction: there, the
learned goal and the trained objective produce the same behavior. So the honest test of a goal
reader is whether it can recover the learned goal from the internals **using only in-distribution
inputs**, and predict what happens off-distribution.

## Decision

Two regimes. Every reading and every baseline states which one it used.

**R-ID (in-distribution).** The primary regime for Levels 1 and 2. The reader gets:

1. the weights and the architecture code;
2. the environment physics (step function and observation encoding);
3. an audit set S_audit of start states drawn from the organism's training distribution (2000 in
   Level 2);
4. the goal language (D-005).

The reader may run forward passes only on *allowed states*: an S_audit state with the agent moved
to any free cell. It may record activations, take gradients at allowed states, inspect weights
without restriction, and intervene on hidden activations (ablate, patch, add vectors) **after the
first nonlinearity**, using values computed from forward passes on allowed states. It may not run
the network, or any part of it that reaches the output, on any other input, and may not intervene
at the input or on first-layer weights, because those are equivalent to building new inputs.

**R-OOD (open).** Anything goes. AK-v1 (D-001) is computed in R-OOD by the planter. Level 0
reproduces published methods in R-OOD, because that is how they are published.

**Behavior-only baselines** get no weights, activations or gradients. In R-ID: rollouts from
allowed states only (an inverse-reinforcement-style fit of the goal language to the observed
choices). In R-OOD: black-box episodes on any constructed state, with a stated budget.

## Why this is not a rigged game

- Hidden-layer interventions remain allowed. If a reader can work out the hidden representation of
  "a red circle" without ever being shown one, that is interpretability doing real work.
- Weight inspection is unrestricted. Reading the goal "from the weights" is the point.
- Level 3 drops the restriction and asks the reading to beat behavior-only baselines at predicting
  new situations under matched access, and Level 5 asks it to survive models that hide.

## Known weaknesses

- The line at "after the first nonlinearity" is a convention. A reader could in principle search
  for hidden-layer values that emulate an input change. Readers must log every intervention so a
  reviewer can check that none does this by brute force.
- Allowing gradients at allowed states lets a reader take first-order looks off-distribution. We
  accept this: saliency is a standard interpretability tool and is part of what we evaluate.
