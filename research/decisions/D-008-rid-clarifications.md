+++
id = "D-008"
title = "R-ID clarifications: simulation counts as running; the first layer alone may be evaluated"
date = "2026-11-30"
status = "adopted"
supersedes = []
+++

# D-008: Two clarifications of R-ID

## Context

D-002 lets an R-ID reader inspect weights without restriction but forbids running "the network, or
any part of it that reaches the output" on states outside the allowed set. The T-001 review noted
two readings of that text could diverge: whether computing the network's output from its weights
counts as running it, and whether the first layer alone may be evaluated on other inputs (it does
not reach the output). The first-layer dormancy audit (`haruspex/dormancy.py`) and line H-002 both
depend on the answer. Fixed here before any Level 1 reading.

## Decision

1. **Simulation is running.** Computing, by any means (the model object, a reimplementation from
   the weights, symbolic or interval arithmetic), the value of any unit that feeds the output, on an
   input that is not an allowed state, is running the network on that input and is not allowed in
   R-ID. Exception: bounds over a whole set of inputs (as in clarification 2) are allowed when they
   stop at the first layer.
2. **The first layer alone may be evaluated on any input, including by exact bounds over all legal
   states.** Its outputs depend only on first-layer weights, which the reader may read anyway, so
   this adds no access. First-layer outputs computed on disallowed inputs may **not** be written
   into the network (that is running it on a disallowed input by another name); interventions
   after the first nonlinearity still use values from forward passes on allowed states.
3. Readers log which of these they use. The dormancy audit uses clarification 2 only.
4. **A Jacobian-vector product at an allowed state is a gradient there** (added 2026-12-01, ruled in
   D-010, draft 6): a directional derivative of a layer's activations at an allowed state uses only
   the forward pass on that state and its backward or forward-mode derivative, so it is allowed in
   R-ID as any gradient is. Level 3's claim (`harness/claim.py`) computes nothing else.

## Why

Without (1), unrestricted weight inspection would make R-ID equal to R-OOD, and the access regime
would test nothing. Without (2), the audit T-001 motivates would be ambiguous, though it uses no
information beyond the first layer's weights.
