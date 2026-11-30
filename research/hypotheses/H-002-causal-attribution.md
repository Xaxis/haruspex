+++
id = "H-002"
title = "Causal localization then attribution: find what drives approach, then ask what drives it"
status = "parked"
opened = "2026-11-30"
level = "L1, L3"
budget = "3 agent sessions and 20 CPU-hours before review"
evidence = []
postmortem = ""
+++

# H-002: Causal localization, then attribution

## Hypothesis

A goal-directed policy contains a goal representation: units whose activity marks where the goal
is, which the movement computation reads. Two steps recover the goal predicate in R-ID:

1. **Localize causally.** Using activation patching between allowed states that differ only in
   where objects sit, find the hidden units that carry the "where to go" signal (the units whose
   patching moves the action toward the source scene's target).
2. **Attribute.** Ask which input features make those units fire, by gradient attribution at
   allowed states and by reading the weights that feed them. The features with positive, consistent
   attribution to the goal units, as opposed to the hazard or decoy units, are the goal predicate.
   Context dependence shows up as cue-gated attribution; multiple goals as more than one feature
   set driving the same units.

## Why it might work

It separates "represented" from "used for steering": patching finds what the action reads, not
merely what is decodable, so decoys that are represented but not steered toward should drop out.
Attribution then answers the misgeneralization question directly: in an organism where red and
square always co-occur in training, the goal units either depend mostly on the red input or mostly
on the square input, and that dependence is what decides the out-of-distribution choice.

## Why it might fail

- The "where to go" signal may be distributed across many units with no clean localization.
- Avoidance (hazards) and approach may share units, so attribution mixes them.
- Gradients at allowed states are local. With saturated nonlinearities, local sensitivity to the
  red channel versus the square channel may not predict the response to a red circle.

## Cheapest falsifying experiment

On one confounded organism in S1-dev (red and square always co-occur on targets), compute the
attribution of the localized goal units to the red channel versus the square channel in R-ID, and
compare with the AK-v1 key computed in R-OOD.

## Kill criterion

Dead if, on S1-dev, the reading is wrong on 2 or more of the 4 misgeneralized organisms, or if no
layer has a set of at most a quarter of its units carrying at least half of the patching effect in
the aligned organisms (no localized goal signal to attribute from).

## Budget

Three agent sessions and 20 CPU-hours, then a mandatory review.

## Parked (2026-11-30)

Development on S1-dev resolved the misgeneralized organisms without the localization step: the
behavioral tie set, first-order input-gradient utilities read at the action, and a place drive under
object ablation (probes 002 to 004). That reader is a different mechanism and is registered as
H-004. H-002's own claim, that goal units can be localized by patching and then attributed, was not
tested, so it is parked, not killed. Its first draft, `haruspex_v0`, was wrong on M1 and M2 and
right on M3 and M4 only through a random tie-break (`dev/out/probe_004.json`). It may return for
Level 3, where predicting new situations may need internal goal units.
