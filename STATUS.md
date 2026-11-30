# Status

Updated 2026-11-30, evening.

**Ladder level reached: Level 0** (claimed 2026-11-30). Every Level 0 criterion holds, and an
independent session reran the whole of Level 0 from a clean checkout and reproduced every reported
number exactly ([L0.6a report](verify/L0.6a/report.md)).

| | |
|---|---|
| Current work | **Level 1 test under way:** the reader was frozen at f2e8a1c (PR-003 registered), S1-test was drawn from that commit and drand round 6687789, and E-010 is training its 20 organisms. Prepared on branches, not yet run: Level 2's planter and reader (`level2-prep`), and the PPO trainer with the draft RL replication PR-006 (`rl`); its pilot E-014 starts when L0.6a frees the pool |
| Latest result | L0.6a: an independent rerun of Level 0 reproduced every reported number exactly ([report](verify/L0.6a/report.md)). Before it, E-007: on the trained organism M1, a planted first-layer channel no allowed-state observation can see moves its choice between the confounded attributes from 0.65 to 0.04 or 1.00; the answer key registers it only at its threshold ([result](experiments/E-007-dormant/result.md), F-005). E-009: all 20 S1-dev organisms keyed on their first attempt ([result](experiments/E-009-s1dev/result.md)) |
| Level 0 | **Claimed 2026-11-30.** L0.1 passed, L0.2 passed, L0.3 done, L0.4 reported (R1, R2, R3 not replicated; R4 5 of 8; R5 2 of 8), L0.5 done, L0.6a passed (every number reproduced exactly from a clean checkout: 13 organisms bitwise identical, every method output byte-identical), L0.6b passed |
| Findings | [F-001](research/findings/F-001-answer-key-calibrated.md) key calibrated; [F-002](research/findings/F-002-substrate-valid.md) substrate valid; [F-003](research/findings/F-003-no-reader-beats-behavior.md) no internal naive reader beats behavior on Level 0; [F-004](research/findings/F-004-level0-replications.md) replication report; [F-005](research/findings/F-005-dormant-channel-trained.md) an invisible channel moves a trained organism off-distribution (all established) |
| Lines | H-001 decodability **killed** ([postmortem](research/postmortems/PM-001-decodability.md)); H-002 parked; **H-004 counterfactual utilities active** (the Level 1 reader in development); H-003 planned |
| Level 1 | S1-dev complete: none of the four misgeneralized organisms learned its trained objective (conjunctions from attribute confounds, places from location confounds). On S1-dev the v1 reader reads 20 of 20, behavior alone and the first draft 18 of 20 (development, not evidence). PR-003 has every slot filled; D-009 fixes the S1-test count at 20 |
| Theory | T-001 v2: Lemma A demonstrated on M1 (E-007); hypothesis M held only at the key's threshold |
| Next step | Finish E-010; read every member (E-011), then open the keys and score; L1.5 reread by a fresh session; then the RL pilot fixes PR-006's configuration |
| Compute | About 290 CPU-hours so far (E-000 to E-006 93.5, the L0.6a rerun 122.1, E-007 5.3, E-009 62.7, E-008, tests, probes), plus E-010 under way |
| Blockers | None |

## Where things are

- The ask: `00-BRIEF.md`
- Ladder and criteria: `research/ladder.md`
- Decisions (definitions, access regimes, substrate, compute, goal language, AK-v1.1, AK-v1.2,
  R-ID clarifications): `research/decisions/`
- Hypothesis registry: `research/hypotheses/`; approaches map: `research/approaches.md`
- Pre-registrations: `research/prereg/` (PR-001 with amendment A1; PR-002; PR-003, the Level 1 test, registered at the freeze; PR-004)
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

- L1.5: after E-011, a fresh session rereads S1-test with the frozen code.
- Replicate key Level 1 results on organisms trained by reinforcement learning before Level 3
  (D-003).
- Write a resource request before Level 4 (D-004).
- From the survey, for the Level 2 pre-registration: reader affordances (compute, wall time,
  intervention budget) fixed in advance; post-reveal analyses labeled exploratory.
