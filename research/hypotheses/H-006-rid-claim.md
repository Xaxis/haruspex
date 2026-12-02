+++
id = "H-006"
title = "An R-ID representation claim: first-order type changes at allowed states name a subspace that carries the reading's preferences"
status = "active"
opened = "2026-12-01"
level = "L3"
budget = "1 agent session and 10 CPU-hours before review"
evidence = ["E-024", "E-026", "E-027"]
postmortem = ""
+++

# H-006: a representation claim computed in R-ID

## Origin

Level 3's Part B (draft 4, narrowed by D-011) asks the reader to name, per organism and cue, a layer
(conv2 or conv3) and a subspace V of its 32 channels, of dimension 1 to 8. The harness then swaps a
goal object and a non-goal object inside V and asks that the choice reverse (L3.3, s >= 0.6 on 0.75
of organisms), more than in random subspaces (L3.4), and not when the swap is confined to V's
complement or to a random subspace (L3.5: median s_comp at most 0.25, median s_rand - s_0 at most
0.10). The frozen reader (haruspex_v1) names no subspace, so Level 3 needs a claim procedure, fixed
before S3 is planted.

E-021 built subspaces from activation differences between a scene and its counterfactual, which a
reader cannot do in R-ID: it runs the network on scenes with swapped types, which need not be
allowed states (D-002). E-021 also never measured the complement. What R-ID does allow is gradients
at allowed states.

## Hypothesis

For a fixed layer and dimension, the following claim passes development analogs of L3.3 to L3.5 on
most development organisms. For each of the harness's pairs (g, n) for the cue (from the reading,
`harness/level3.py` `pairs_from_reading`), at each allowed state with that cue (an audit layout with
the agent at a random free cell) and at each object's cell p, take the directional derivative of the
layer's activations along the input change that turns an object of type n into one of type g at p
(+1 on g's color and shape channels at p, -1 on n's, a Jacobian-vector product at the allowed
state). V is the top-k right singular vectors of all those 32-channel vectors, every cell.

## Why it might work

E-021: at conv3 with 4 dimensions, any subspace that carries object identity reverses the choice in
0.7 to 0.9 of episodes. The first-order change of the layer along a type change is that identity
code, near the states the organism actually sees.

## Why it might fail

- A first-order change misses units that a type change switches on or off, so V may carry less
  than the counterfactual differences do.
- The complement: if identity is spread over more than k channels, swapping the other 32 - k may
  move the choice too, and L3.5 fails at every k up to 8.
- If it fails, no R-ID claim of this kind meets Part B, and Level 3 needs a logged decision before
  v1 (a different recipe, R-OOD claims, or Part B reported without a threshold).

## Cheapest falsifying experiment (E-024, development organisms only)

The ten organisms of E-021: S1-dev A1, A2, M1, M2; E-018 HA1, HS1; E-019 HC1 to HC4. Cue 0, with the
key as the reading, so the test is of the claim and not of the reading. 400 allowed states with cue
0 from each organism's audit set. Three cells: (conv3, k = 4), (conv3, k = 8), (conv2, k = 8). Each
claim is scored by the harness itself (`score_organism`, cue 1 left out), which gives s, s_0, s_rand,
s_comp and the reported s_blind.

## Kill criterion

**Survives** if some cell meets all four on the ten organisms:

1. at least 8 have s >= 0.6;
2. the exact one-sided signed-rank test on s_claimed - s_rand (`harness/level3_predict.py`) gives
   p < 0.01;
3. the median s_comp is at most 0.25;
4. the median s_rand - s_0 is at most 0.10.

**Dead** otherwise. If more than one cell survives, the one frozen for Level 3 is the smallest k,
conv3 before conv2. s_blind is reported and decides nothing (D-011).

## Budget

One agent session and 10 CPU-hours, then a mandatory review.

## Outcome of the falsifying experiment (2026-12-01): survives

E-024 ran as written. (conv3, 8) and (conv2, 8) pass all four checks; (conv3, 4) does not (6 of 10
with s >= 0.6, median s_comp 0.25). By the rule above the cell frozen for Level 3 is **conv3 with 8
dimensions**: all ten organisms have s >= 0.6 (0.80 to 1.00), p = 0.001, median s_comp 0.01, median
s_rand - s_0 0.05. The goal-blind subspace does as well there (median 0.97), as F-009 says it must,
so the claim confirms the reading's implied preferences and the code that carries them, not a goal
representation (D-011). Its real test is S3, with the reader's own readings and organisms it has
not seen.

## Both trainers (2026-12-01): the same cell

E-024's organisms were all trained by imitation, and S3 will hold RL organisms too. E-026 checked
the frozen cell on E-014's two PPO organisms with a per-organism bound on s_rand - s_0 and failed on
M1 (0.12), an error in writing the check, since this hypothesis bounds the median. Its consequence
was followed: E-027 applied this file's rule, raised to 10 of 12, to the ten imitation organisms and
the two RL ones pooled, fixed before the missing cells ran. The chosen cell is again **conv3 with 8
dimensions** (12 of 12 with s >= 0.6, p = 1/4096, median s_comp 0.01, median s_rand - s_0 0.05), so
Level 3's draft 6 stands.
