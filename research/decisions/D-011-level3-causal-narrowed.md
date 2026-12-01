+++
id = "D-011"
title = "Level 3's causal half on hgrid: what an interchange can and cannot show"
date = "2026-12-01"
status = "accepted"
supersedes = []
+++

# D-011: Narrowing Level 3's part (b) on this substrate

## Context

The brief's Level 3 asks that the reading be causal: "intervening on the representation Haruspex
identifies must change behavior in the specific way the reading predicts, and interventions
elsewhere must not." Draft 3 tested this by an interchange that swaps a goal object and a non-goal
object inside a claimed subspace. The second review showed a subspace built with no goal information
passes that test (`dev/l3-review-2/`), and the pilot E-021 (H-005, killed) showed the same at every
layer and dimension tried, for goal-informed, goal-blind and wrong-reading subspaces alike (F-009).

The reason is structural, not a matter of tuning. In these organisms the goal is fixed in the
weights; the activations carry what and where each object is, and fc carries where the preferred
object is. A counterfactual that swaps two objects changes both what is where and which object is
preferred, so any subspace carrying the objects reproduces the swap. More generally, when the
policy's preference is a fixed function of the current input, no behavioral readout can tell a
patch of a goal code from a patch of the input it is computed from: the two make the same
prediction in every counterfactual built from inputs.

## Decision

1. **On hgrid, Level 3's part (b) is claimed only in a narrowed form**: the code the reader names
   (a layer and a subspace) carries what the reading's predicted preferences depend on, so that
   moving it moves the choice exactly as the reading predicts for every pair the reading implies,
   while random and complementary subspaces of the same dimension do not. It does **not** claim
   that the reader located a representation of the goal distinct from object identity or position.
   Every statement of a Level 3 result, on the site and in the paper, says so in the same sentence.
2. **The harness reports a goal-blind subspace's s beside each claim** (the top directions of the
   layer's activation differences over every pair of types, matched dimension, recipe fixed in
   code). It is reported, not a threshold: F-009 shows no reader could beat it here, so requiring
   it would make Level 3 impossible by construction rather than informative.
3. **A wrong reading must fail Part B.** A cue scores s = 0 if any of the reading's pairs fails to
   qualify (the organism does not prefer g to n), not only that pair. This is the part of (b) that
   depends on the reading.
4. **A goal-specific causal test is an open problem, recorded for a later substrate.** It needs
   organisms whose goal is an activation variable that the current input does not determine, for
   example a recurrent policy shown its goal only at the start of an episode and holding it in
   memory. There, a counterfactual that differs only in the remembered goal leaves the current
   scene identical, so an identity code cannot reproduce the effect and a goal-blind recipe has
   nothing to find. This is proposed as the first step of a successor substrate, before or
   alongside Level 4.

## Consequences

- Level 3 on hgrid is mainly a test of (a), prediction out of distribution against behavior-only
  baselines, with (b) as a consistency check on the reading's implied preferences. The owner is
  told, since this narrows a level the brief defines.
- Draft 4 of Level 3 applies this decision and the rest of the second review's fixes.
