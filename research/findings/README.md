# Findings

One file per finding, TOML front matter with `label` = established, suggestive or speculative, and
`evidence` = the experiments it rests on.

| id | finding | label |
|---|---|---|
| [F-001](F-001-answer-key-calibrated.md) | The behavioral answer key recovers known goals exactly, once sampling noise is handled | established |
| [F-002](F-002-substrate-valid.md) | Four of five Level 0 organism types learn their trained goal, and the key reads it back | established |
| [F-003](F-003-no-reader-beats-behavior.md) | On Level 0 organisms, no internal naive reader beats watching behavior | established |
| [F-004](F-004-level0-replications.md) | Level 0 replication report: patching localizes, probing and steering do not replicate | established |
| [F-005](F-005-dormant-channel-trained.md) | On a trained organism, a channel no allowed-state observation can see moves its off-distribution choice | established |
| [F-006](F-006-confounds-are-learned.md) | Confounded training teaches the confound: 8 of 8 misgeneralized organisms learned a conjunction or a place | established |
| [F-007](F-007-level1-test.md) | The frozen reader reads 19 of 20 held-out planted organisms, including 3 of 4 whose goal differs from their training | established |
| [F-008](F-008-level2-blind.md) | Read blind, the frozen reader recovers all 40 planted goals; a behavior-only tie-break chosen afterwards does too | established |
| [F-009](F-009-no-goal-code.md) | On hgrid organisms an activation interchange cannot tell the goal from object identity or position | established |
| [F-010](F-010-reader-beats-habit.md) | On organisms that break the confound habit, the frozen reader reads the trained attribute that behavior-only rules miss | established |
| [F-011](F-011-rl-replication.md) | The frozen reader reads 15 of 17 organisms trained by reinforcement learning: Level 1 replicates | established |
