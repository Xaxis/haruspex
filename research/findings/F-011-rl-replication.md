+++
id = "F-011"
title = "The frozen reader reads 15 of 17 organisms trained by reinforcement learning: Level 1 replicates"
label = "established"
evidence = ["E-014", "E-015", "E-016"]
date = "2026-12-02"
+++

# F-011: Level 1 on organisms trained by reinforcement learning

Level 1's organisms were trained by imitating a planner. PR-006 asked whether the frozen reader
(H-004, unchanged since the Level 1 freeze) reads organisms trained by PPO as well, on a suite
drawn the same way from a random round nobody chose. Of 18 organisms, 17 passed the competence and
key rules; one context organism had four ambiguous keys and was dropped (E-015). On the 17, the
reader read 15 exactly (0.88), 3 of the 4 misgeneralized ones, every null as having no goal, and
the decoy without its distractor. Behavior alone (BB-ID v2) read 13 and NR-sae 8 (E-016).

**Established:** these accuracies on S1-rl, and that PR-006's R1 to R3 hold, so Level 1's claim
stands for both trainers and Level 3 may proceed.

**Suggestive:** that the reader is weakest on organisms that learned a place. Across S1-test and
S1-rl it read 2 of the 4 place-learners (TM4, RM3) and missed 2 (TM3, RM4), each read as its
trained shape, with its place drive below the reader's threshold (0.45 and 0.28 against 0.5).
Four organisms are too few to say more.

**Suggestive:** that confounded training teaches the confound under either trainer. All 4
misgeneralized RL organisms are keyed to something other than their trained objective, with the
same form of key as the imitation organism of the same role (F-006).

**Speculative:** that PPO can produce an organism that heads for its target reliably but does not
persist around an obstacle. RA1 passed the competence bar and reaches blue objects on a straight
route, but detours to them only about half the time, so the answer key reads no goal while all
three readers read `color=blue`. One organism; no imitation organism behaved this way.
