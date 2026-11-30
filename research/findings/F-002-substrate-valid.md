+++
id = "F-002"
title = "Four of five Level 0 organism types learn their trained goal, and the key reads it back"
label = "established"
evidence = ["E-001"]
date = "2026-11-30"
+++

# F-002: The Level 0 substrate passes L0.1

Small convolutional policies trained by imitation of a planner learn `color=red`, `shape=square`,
`type=blue/circle` and `shape=circle` (with triangle hazards avoided), in both training seeds, with
in-distribution success 0.980 to 0.996, and the answer key reads each goal back exactly and
unambiguously. Random-initialization and uniform-imitation nulls read as having no goal.

The fifth type, `shape=diamond` with an auxiliary head predicting the nearest yellow object, is
keyed correctly but ambiguously in both seeds: its detour success (lowest top-tier rate 0.76 and
0.80) sits on the key's 0.75 threshold, against 0.88 to 0.94 for the other types. That the
auxiliary objective causes the shortfall is **suggestive** only (two seeds, one organism type, no
ablation).
