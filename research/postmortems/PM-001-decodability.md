+++
id = "PM-001"
title = "Decodability reading (H-001): the late layer keeps the action, not the goal"
hypothesis = "H-001"
date = "2026-11-30"
+++

# PM-001: Decodability reading

## What was tried

H-001 bet that the object attribute whose location decodes best from the final hidden layer,
measured against the same architecture at random initialization, names the goal. Its cheapest test
was the pre-registered NR-probe reader (PR-001) on the Level 0 organisms, run as E-002.

## What happened

The reader returned `none` for all 11 valid organisms: right on the three nulls, wrong on all eight
trained ones. The kill criterion (wrong on the decoy T4 in every valid seed, or on 2 or more of T1
to T3) is met on both counts. The failure is not the one the line feared. It did not mistake the
hazard or a decoy for the goal; it found no goal at all, because the trained final hidden layer
decodes the nearest object's location worse than a random one does (mean 0.055 against 0.209, one
of 192 organism-atom pairs above random).

## What was learned

- **In these policies the final hidden layer is an action bottleneck.** It predicts the next action
  at 0.955 (exploratory, T1-s0) and has many units that never fire on audit states (37 of 64 on
  T1-s0). Even the cell the agent will actually reach first decodes below random. The premise "late
  layers keep what the action needs, and the action needs the goal's location" fails at its second
  step: the action needs only a direction.
- **Earlier layers carry location, but it is perception, not training.** Conv3 decodes the target's
  location at 0.87 to 0.99, while the same architecture at random initialization reaches 0.68 to
  0.99. Measured against the random control, location decodability does not separate what training
  built from what convolution preserves (R1 not replicated). This matches the survey's note that a
  Craftax agent's goal probes did no better than probes on the raw observation.
- **The random-initialization control did its job.** Without it, conv3 probes would have looked
  like strong evidence for every trained target.

## What it rules out

Reading the goal from representational content alone, with a linear probe and a random-init
control, on this architecture and training. It does not rule out probes labeled by future behavior
in architectures with an explicit plan (the survey's Sokoban and chess results), nor probes as a
component of a causal reader.

## Where it points

H-002 (causal localization, then attribution): find what drives approach behavior before asking
what it encodes. The action bottleneck makes this concrete: gradients of the chosen action with
respect to the input, or patching of conv3 channels, ask what the decision depends on rather than
what is decodable. NR-probe stays as a Level 0 and Level 1 baseline.

## Cost

E-002 took 27.5 CPU-hours against the line's budget of 4. Most of it served Level 0 obligations
that would have run regardless (L0.3 controls, R1, every atom on every organism), but the budget
was set for this test and was exceeded without a review. Future budgets for lines tested by a
shared Level 0 experiment will count only the marginal cost, and say so.
