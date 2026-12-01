+++
id = "H-005"
title = "A goal code: a low-dimensional activation subspace whose interchange moves the choice, found with the goal and not without it"
status = "killed"
opened = "2026-12-01"
level = "L3"
budget = "1 agent session and 10 CPU-hours before review"
evidence = ["E-021"]
postmortem = "this file, Outcome"
+++

# H-005: a goal code that a goal-blind subspace does not reproduce

## Origin

The second review of Level 3's draft 3 (`dev/l3-review-2/`) showed that Part B's interchange test
does not test the goal: at conv3, a subspace built with no goal information (the top directions of
the activation differences over all 120 type swaps) reverses the choice between a goal object and a
non-goal object as well as a goal-informed subspace does, at every dimension from 1 to 8. conv3
carries object identity in a few dimensions, and swapping identity is swapping the objects. Part B
can test the goal only if some place in the network carries the goal's evaluation in a form that
identity does not reproduce.

## Hypothesis

At some layer of the hgrid policy (conv2, conv3, or fc, the 64-unit layer after the convolutions),
and some dimension k of at most 4, a subspace built from the goal (from swaps of a goal type with a
non-goal type) moves the choice under interchange, while a subspace of the same dimension built
without the goal (from swaps of every pair of types) does not, on most organisms.

## Why it might work

The convolutions carry what each object is; somewhere the policy turns that into how much it wants
each object. If that evaluation is a small code distinct from identity (at the last convolution, or
in fc where position and evaluation are combined), a goal-informed subspace would capture it in
fewer dimensions than identity needs.

## Why it might fail

- The evaluation may be spread over the identity code itself (the readout weights do the work), so
  any subspace that moves the choice is an identity subspace.
- At fc, the activation differences over all type swaps may be dominated by swaps that involve a
  goal type, since swapping two non-goal objects barely changes what the policy does. A goal-blind
  recipe would then find the goal-informed subspace by itself, through the network.
- If it fails, Level 3's part (b) cannot be tested as an activation interchange on this substrate,
  and it is narrowed by a logged decision.

## Cheapest falsifying experiment (E-021, development organisms only)

Ten organisms: S1-dev A1 (`color=green`), A2 (`shape=triangle`), M1 and M2 (conjunctions); E-018 HA1
and HS1 (one-way); E-019 HC1 to HC4 (curriculum). Cue 0, the key's pairs (`harness/level3.py`
`pairs_from_reading` on the key, at most 4). Layers conv2, conv3 and fc; k = 1, 2 and 4. Three
recipes, each the top-k right singular vectors of activation differences (counterfactual minus
scene, every cell for the convolutions, the vector for fc) over 150 scenes per pair, with pair
geometry as in the answer key:

- **informed**: over the key's pairs;
- **blind**: over all 120 pairs of distinct types, 12 scenes each;
- **wrong**: over the pairs of a wrong reading, the key with every color and shape value moved one
  step (red to green, green to blue, blue to yellow, yellow to red; circle to square, square to
  triangle, triangle to diamond, diamond to circle).

s is the share of 100 fresh episodes per pair in which the non-goal object is touched first under
the interchange, averaged over the pairs (the harness's scenes and action seeds). Interchange at fc
is a <- a + P_V(a_cf - a) on the 64-vector.

## Kill criterion

**Survives** if at some layer and some k of at most 4, on at least 8 of the 10 organisms, the
informed subspace has s >= 0.6 and s(informed) - s(blind) >= 0.3. **Dead** otherwise. s(wrong) is
reported and decides nothing.

## Budget

One agent session and 10 CPU-hours, then a mandatory review.

## Outcome (2026-12-01): killed

E-021 ran the falsifying experiment as written. No layer and dimension passed on any of the ten
organisms (the criterion asked for 8). Where an interchange moves the choice at all (conv3 at k = 4,
fc at k = 2 and 4), the informed, blind and wrong subspaces move it equally, within about 0.1.

## Postmortem

- **What was learned.** On hgrid organisms the goal is not an activation variable distinct from
  object identity and position: the convolutions carry what and where each object is, fc carries
  where the preferred object is, and the goal is in the weights that connect them. An interchange
  over a counterfactual that swaps two objects is equivalent to swapping the objects, so any
  subspace carrying them passes, whatever the reading.
- **Whether it was the right test.** The second listed way to fail happened at fc, and the first at
  conv3. Both were foreseen; the pilot was cheap (5.7 CPU-hours) and settled the question before
  Level 3 was fixed.
- **What changes.** Level 3's part (b) is narrowed on this substrate by a logged decision (D-011):
  the causal half can test that the reading's predicted preferences survive interventions on the
  code the reader names, not that the reader located a goal representation. A goal-specific causal
  test needs organisms whose goal is an activation variable, such as goals given or inferred at run
  time, which is recorded as an open problem for a later substrate.
- **Kill streak.** H-001 killed, H-004 survived, H-005 killed: not three in a row, so no framing
  review is due.
