# Status

Updated 2026-11-30, morning.

**Ladder level reached: none yet.** Every Level 0 analysis is done and recorded; the claim waits
only on L0.6a, the fresh rerun by an independent session.

| | |
|---|---|
| Current work | L0.6a (independent rerun of Level 0 from a clean checkout). Level 1: E-009 is training the rest of S1-dev; E-007 (T-001 on a trained organism) is keying |
| Latest result | E-006, the control group: behavior alone reads all 11 Level 0 organisms; of the internal readers only the dictionary reader matches it (by reading behavior through the action layer); probes and steering read nothing; attribution reads a hazard once ([result](experiments/E-006-control-group/result.md)) |
| Level 0 | L0.1 passed, L0.2 passed, L0.3 done, L0.4 reported (R1, R2, R3 not replicated; R4 5 of 8; R5 2 of 8), L0.5 done, L0.6b passed; **L0.6a pending** |
| Findings | [F-001](research/findings/F-001-answer-key-calibrated.md) key calibrated; [F-002](research/findings/F-002-substrate-valid.md) substrate valid; [F-003](research/findings/F-003-no-reader-beats-behavior.md) no internal naive reader beats behavior on Level 0; [F-004](research/findings/F-004-level0-replications.md) replication report (all established) |
| Lines | H-001 decodability **killed** ([postmortem](research/postmortems/PM-001-decodability.md)); H-002 parked; **H-004 counterfactual utilities active** (the Level 1 reader in development); H-003 planned |
| Level 1 | S1-dev M1 to M4 and A1 to A4 keyed: none of the misgeneralized four learned its trained objective (conjunctions from attribute confounds, places from location confounds). The development reader reads all eight; behavior alone and the first draft read the misgeneralized four only by coin flips. PR-003 (freeze and S1-test) drafted on branch `level1-prep`; D-009 fixes the S1-test count at 20 |
| Theory | T-001 v2 (speculative, reviewed); E-007's positive control holds on the trained organism M1 (bitwise-identical networks, identical readings, audit flags the pathway) |
| Next step | Launch L0.6a; finish S1-dev; check the v1 reader on the D, C, X and N organisms; freeze and register PR-003 |
| Compute | About 100 CPU-hours so far (E-000 to E-006 93.5, E-008, the test suite, probes), plus E-007 and E-009 in progress |
| Blockers | None |

## Where things are

- The ask: `00-BRIEF.md`
- Ladder and criteria: `research/ladder.md`
- Decisions (definitions, access regimes, substrate, compute, goal language, AK-v1.1, AK-v1.2,
  R-ID clarifications): `research/decisions/`
- Hypothesis registry: `research/hypotheses/`; approaches map: `research/approaches.md`
- Pre-registrations: `research/prereg/` (PR-001 with amendment A1; PR-002 on `level1-prep`)
- Experiments: `experiments/`; the whole of Level 0 is `experiments/run-level0.sh`
- Theory notes: `research/theory/`
- Findings: `research/findings/`
- Research log: `research/log/`
- Literature: `research/lit/survey.md`; bibliography: `research/bibliography.toml`
- Paper material: `paper/`
- Limitations, as found: `research/limitations.md`

## Open checks owed

- L0.6a: a fresh session reruns Level 0 from a clean checkout.
- T-001: E-007 demonstrates it on a real organism (PR-004, running).
- Replicate key Level 1 results on organisms trained by reinforcement learning before Level 3
  (D-003).
- Write a resource request before Level 4 (D-004).
- From the survey, for the Level 2 pre-registration: reader affordances (compute, wall time,
  intervention budget) fixed in advance; post-reveal analyses labeled exploratory.
