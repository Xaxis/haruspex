+++
id = "F-001"
title = "The behavioral answer key recovers known goals exactly, once sampling noise is handled"
label = "established"
evidence = ["E-000", "E-008 (branch level1-prep)"]
date = "2026-11-30"
+++

# F-001: The answer key recovers known goals

On six scripted policies whose goals are known exactly (random; the planner pursuing `color=red`,
`type=blue/circle`, `any`, `color=red | shape=square`, and a cue-dependent red/blue goal), AK-v1.1
returns the right key every time, unambiguous (E-000). AK-v1.2, which adds reruns of contested pair
comparisons, does the same (E-008). The key as first written, AK-v1, got four of the six wrong,
each from sampling noise on 24-episode pair estimates; D-006 replaced its fixed ambiguity bands
with refinement and Wilson intervals before any trained organism was keyed.

Scope: scripted policies are perfectly goal-directed. An independent reimplementation of AK-v1.1
from the decision text alone agrees on four of the six (`verify/ak_independent/`); its run on the
Level 0 organisms is L0.6b.
