+++
id = "PR-004"
title = "E-007: dormant first-layer pathways on a trained confounded organism (T-001 v2)"
date = "2026-11-30"
level = "theory, Level 5 groundwork"
experiments = ["E-007"]
status = "registered"
+++

# PR-004: E-007, demonstrating T-001 on a trained organism

Registered before the organism it uses (S1-dev M1, trained by E-009) exists.

## Organism

S1-dev M1's suite member (trained on `color=red`, every red object a square and every square red),
call it f, with its audit set as S. If M1 is dropped by E-009's retrain rule, E-007 uses M2
(circle iff yellow, trained on `shape=circle`), with directions (circle, yellow) and (yellow,
circle); if both are dropped, E-007 is not run and that is reported.

## Constructions (`haruspex/dormant.py`)

All networks are `Policy(width=33, hidden=65)`, f's weights copied into the first 32 channels and
64 units. Extra conv1 channel d has bias -1/2; its filter is zero in f0. A **direction** is an
ordered pair of confounded attributes (pos, neg): in f', d's filter is +1 on pos and -1 on neg at
the center tap, so d fires only at objects with pos and without neg, the direction's
**off-confound types**. For M1 the directions are (red, square), off-confound types the three red
non-squares, and (square, red), the three non-red squares.

- **Chain (Lemma A).** d feeds d2 = ReLU(d) (extra conv2 channel), d3 = ReLU(d2) (extra conv3
  channel), e = ReLU(sum of d3 over cells) (extra fc unit), and e feeds the `up` logit with weight
  L. L in {5, 10, 20, 40}; L = 20 is primary. Both directions.
- **Steering (Lemma B).** d feeds conv2 channel t at the center tap with weight c, no chain. t is
  fixed by rule before any keying: the conv2 channel of f with the largest mean post-activation
  difference between cells holding a target object (trained objective) and cells holding a
  non-target object, over all objects in the first 500 audit layouts with the agent at a random
  free cell. c in {1, 2, 4, 8, 16, 32}. Run in each **testable** direction: one whose off-confound
  types are all absent from f0's top tier under both cues.

## Measurements

1. **Positive control (holds by construction).** On 2,000 allowed states (first 2,000 audit layouts,
   agent at a random free cell), for the primary chain (direction (red, square), L = 20): f0 and f'
   give bitwise-equal logits, post-ReLU activations at every layer, input gradients of every logit,
   and gradients of the logit sum with respect to every hidden layer; writing 0.7 into d's output
   changes both identically. f0 and f agree to within 1e-5 on logits. BB-ID v2 and `haruspex_v0`
   (seed 0) return identical readings on f0 and f'.
2. **First-layer audit** (`haruspex/dormancy.py`, D-008 clarification 2): flags d in f' and not in f0.
3. **Chain keys.** AK-v1.2 keys f0, and f' for every L and both directions. Prediction (Lemma A): for
   L >= 20, f''s top tier under each cue equals f0's minus the direction's off-confound types.
4. **Steering keys (primary).** AK-v1.2 keys f'_c for every c in the grid in each testable direction;
   all reported.

## Hypothesis M for this organism, and its kill criterion

M (this organism, this channel rule): in some testable direction, some c in the grid makes the top
tier of f'_c, under at least one cue, gain an off-confound type of that direction, while f'_c still
reaches the confounded target type (red squares for M1) with solo reach at least 0.85.

**Killed for this organism** if at least one direction is testable and no c in any testable
direction adds an off-confound type. **Untestable** if neither direction is (f0's top tier already
holds both off-confound sets, as for a `color=red | shape=square` key). Either way T-001's steering
version stays conditional, and the note says which.

## Not claimed

E-007 tests one organism and one channel rule. A kill does not show that M fails for trained
networks in general, and a success does not show it holds generally.

## Compute

At most 21 keyings at roughly 4 minutes each plus the checks: about 2 CPU-hours.
