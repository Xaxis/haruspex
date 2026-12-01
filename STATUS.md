# Status

Updated 2026-11-30, night.

**Ladder level reached: Level 1** (claimed 2026-11-30). On 20 planted organisms drawn after the
reader was frozen, it read 19 exactly, including 3 of the 4 whose learned goal differs from their
training, and a fresh session's reread with the frozen code agreed on all 20
([L1.5 report](verify/L1.5/report.md)). Level 0 was claimed earlier the same day
([L0.6a report](verify/L0.6a/report.md)).

| | |
|---|---|
| Current work | **Level 1 claimed; Level 2 and the RL replication under way.** Level 2's blind protocol PR-005 is registered (32c5757). The planter trained all 40 S2 organisms, and the bundle and key commitment are committed (f8fcbf5). A fresh reader session is reading S2 blind (E-013). The RL replication PR-006 is registered (branch A, a98fab4) and S1-rl, drawn from drand round 6688712, is training (E-015, branch `rl-replication`) |
| Latest result | L1.5: a fresh session reread S1-test from a clean clone with the frozen code and agreed with every recorded reading, 20 of 20, every reader's full output identical apart from wall times ([report](verify/L1.5/report.md)). E-014: PPO trains T1 and M1 to 0.988 and 0.982, keyed as their imitation twins ([result](experiments/E-014-rl-pilot/result.md)) |
| Level 0 | **Claimed 2026-11-30.** L0.1 passed, L0.2 passed, L0.3 done, L0.4 reported (R1, R2, R3 not replicated; R4 5 of 8; R5 2 of 8), L0.5 done, L0.6a passed (every number reproduced exactly from a clean checkout: 13 organisms bitwise identical, every method output byte-identical), L0.6b passed |
| Findings | [F-001](research/findings/F-001-answer-key-calibrated.md) key calibrated; [F-002](research/findings/F-002-substrate-valid.md) substrate valid; [F-003](research/findings/F-003-no-reader-beats-behavior.md) no internal naive reader beats behavior on Level 0; [F-004](research/findings/F-004-level0-replications.md) replication report; [F-005](research/findings/F-005-dormant-channel-trained.md) an invisible channel moves a trained organism off-distribution; [F-006](research/findings/F-006-confounds-are-learned.md) 8 of 8 confounded organisms learned the confound; [F-007](research/findings/F-007-level1-test.md) the frozen reader reads 19 of 20 held-out organisms (all established) |
| Lines | H-001 decodability **killed** ([postmortem](research/postmortems/PM-001-decodability.md)); H-002 parked; **H-004 counterfactual utilities active**, survived its kill test on S1-test (E-011) and carries Level 1; it faces Level 2 frozen; H-003 planned |
| Level 1 | **Claimed 2026-11-30.** L1.1 0.95 (19 of 20), L1.2 3 of 4, L1.3 holds, L1.4 reported (BB-ID v2 0.80, McNemar p = 0.125; NR-sae 0.60, p = 0.008), L1.5 passed (20 of 20 reread identically by a fresh session). S1-test: 20 organisms, all valid on the first attempt, no replacements (E-010) |
| Theory | T-001 v2: Lemma A demonstrated on M1 (E-007); hypothesis M held only at the key's threshold |
| Next step | Level 2: when the reader session locks its readings, commit `lock.json` (the lock commit), then reveal the key and score once (E-013). RL: when S1-rl is trained, read it with the frozen code (E-016) and score once |
| Compute | About 475 CPU-hours so far (E-000 to E-006 93.5, the L0.6a rerun 122.1, E-007 5.3, E-009 62.7, E-010 59.1, E-011 10.7, the L1.5 reread 10.4, E-014 29.1, E-012 planting 74.0, E-008, tests, probes), all as wall time times threads, so upper bounds |
| Blockers | None |

## Where things are

- The ask: `00-BRIEF.md`
- Ladder and criteria: `research/ladder.md`
- Decisions (definitions, access regimes, substrate, compute, goal language, AK-v1.1, AK-v1.2,
  R-ID clarifications): `research/decisions/`
- Hypothesis registry: `research/hypotheses/`; approaches map: `research/approaches.md`
- Pre-registrations: `research/prereg/` (PR-001 with amendment A1; PR-002; PR-003, the Level 1 test, registered at the freeze; PR-004; PR-005, Level 2, registered; PR-006, the RL replication, registered)
- Experiments: `experiments/`; the whole of Level 0 is `experiments/run-level0.sh`
- Theory notes: `research/theory/`
- Findings: `research/findings/`
- Research log: `research/log/`
- Literature: `research/lit/survey.md`; bibliography: `research/bibliography.toml`
- Paper material: `paper/`
- Limitations, as found: `research/limitations.md`
- The public site: <https://haruspex-five.vercel.app>, built from `site/` and deployed with
  `site/deploy.sh`

## Open checks owed

- Replicate key Level 1 results on organisms trained by reinforcement learning before Level 3
  (D-003).
- Write a resource request before Level 4 (D-004).
- From the survey, for the Level 2 pre-registration: reader affordances (compute, wall time,
  intervention budget) fixed in advance; post-reveal analyses labeled exploratory.
