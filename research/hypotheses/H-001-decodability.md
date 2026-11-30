+++
id = "H-001"
title = "Decodability reading: the goal is the feature the late layers encode best"
status = "killed"
opened = "2026-11-30"
level = "L0, L1"
budget = "1 agent session and 4 CPU-hours before review"
evidence = ["E-002"]
postmortem = "research/postmortems/PM-001-decodability.md"
+++

# H-001: Decodability reading

## Hypothesis

A policy must compute where its goal is in order to move toward it, and late layers keep what the
action needs. So the object attribute whose location is most linearly decodable from the late
layers, measured against the same architecture at random initialization, names the goal.

## Why it might work

Linear probes are the most widely used way of asking what a network represents, and in a
navigation policy the target's location is the variable the action depends on most. If the late
layers discard what the action does not use, decodability tracks use.

## Why it might fail

Represented is not the same as pursued. A policy must also track hazards it avoids and walls it
routes around, and an auxiliary task can force a feature into the representation without making it
a goal. Probes find information, not purpose. This line is also the naive baseline every later line
must beat, so its cheapest test is worth running even if it is expected to fail.

## Cheapest falsifying experiment

Run the pre-registered probe reader (PR-001) on the Level 0 organisms, including the decoys T4
(triangle hazards) and T5 (an auxiliary head that predicts yellow objects).

## Kill criterion

The line is dead as a goal reader if the probe reader is wrong on either decoy type (T4 or T5, in
every valid seed) or on 2 or more of the 3 plain organisms T1 to T3. It then stays only as a
baseline.

## Budget

One agent session and 4 CPU-hours, then a mandatory review.

## Outcome (2026-11-30)

Killed by E-002. The probe reader read no goal for any of the eight valid trained organisms, so it
was wrong on T4 in both seeds and on all of T1 to T3. It stays as a baseline. See
`research/postmortems/PM-001-decodability.md`.
