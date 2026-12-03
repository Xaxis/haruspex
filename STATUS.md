# Status

Updated 2026-12-02, morning.

**Ladder level reached: Level 2** (claimed 2026-12-01). Read blind, by a session that never saw the
key, the reader frozen for Level 1 recovered all 40 goals a separate planter session had trained,
against 31 for behavior alone; an independent rescore from the public record agreed
([report](verify/L2/report.md)). The limit, stated with the claim: every confounded organism so far
resolved its confound the same way, and a behavior-only tie-break with that habit, found after the
score, also reads all 40 (F-008). That limit has since been tested: on 24 fresh organisms built to
break the habit, the frozen reader was exact on all 24, the habit rule on 8 and a composition rule
on 16 (E-020, F-010). Level 1 was claimed on 2026-11-30.

| | |
|---|---|
| Current work | **Level 3 is at draft 17, answering a fourteenth review that found nothing blocking; the RL replication holds.** Level 3's planter, reader and scorer are written and tested end to end (E-028, E-029). Reviews six to nine each found a way to game or break the protocol before the freeze, the tenth two ways an honest run could end the suite for good, and the eleventh that draft 13's own guard and its "same file" premise failed; drafts 9 to 14 answer them: torch seeded initial weights from 32 bits of the training seed (now drawn from the whole seed); the battery seed could be drawn again by pushing the lock to other branches, or by merging a second commit of it back into main (now one update of main's forward-only GitHub record carries the lock, and files committed once are read from the whole history); planted bytecode could run changed code past the freeze (now a step imports nothing from the repository but the frozen source); a slip in a hand-made commit could only show after the reveal (now the steps make those commits and check records as they are made); a symbolic link at a tracked path ran changed code unchecked (now a module is the repository's by where it lies, and links are refused); and a step's output committed twice, or one touch of the freeze on main, could never be undone (now a step made again writes the same file, and a hook keeps main's frozen files as V1 holds them until the second check); and that hook checked the freeze against the commit being pushed, while a rerun at another thread count was another file (now the hook runs V1's own freeze on what is pushed, main only moves forward, and every run pins its threads); the twelfth to fourteenth found the guard short of its texts (drafts 15 to 17: V1's check judges every push as a floor and holds the hooks that run it, which only V1's hooks install and any commit on main requires, a doubled or removed output is refused at the push, and run records refuse kernel variables and keep only counts' values). E-020 earlier read 28 fresh organisms with the frozen code, exact on all 24 that break the habit. The RL replication is scored and merged: the frozen reader reads 15 of 17 PPO-trained organisms exactly, so Level 1 holds under both trainers and PR-006 lets Level 3 proceed (E-015, E-016, [F-011](research/findings/F-011-rl-replication.md)) |
| Latest result | E-016 (the RL replication, PR-006): Haruspex v1 15 of 17 PPO-trained organisms exact (0.88), 3 of 4 misgeneralized, nulls none, decoy clear; BB-ID v2 0.76 (p = 0.25), NR-sae 0.47 (p = 0.008); misses RM4 (a place read as its trained shape, as TM3) and RA1 (keyed no goal: it does not detour) ([result](experiments/E-016-rl-reading/result.md)). Before it, E-020 (H-004's kill test, PR-007): Haruspex v1 24 of 24 on O, K and H; rule B 8, rule C 16; comparison 1 16 to 0 (p = 1.5e-5), comparison 2 8 to 0 (p = 0.0039), all 8 curriculum keys a single attribute; 0 of 4 place organisms for every method ([result](experiments/E-020-habit-test/result.md)) |
| Level 0 | **Claimed 2026-11-30.** L0.1 passed, L0.2 passed, L0.3 done, L0.4 reported (R1, R2, R3 not replicated; R4 5 of 8; R5 2 of 8), L0.5 done, L0.6a passed (every number reproduced exactly from a clean checkout: 13 organisms bitwise identical, every method output byte-identical), L0.6b passed |
| Findings | [F-001](research/findings/F-001-answer-key-calibrated.md) key calibrated; [F-002](research/findings/F-002-substrate-valid.md) substrate valid; [F-003](research/findings/F-003-no-reader-beats-behavior.md) no internal naive reader beats behavior on Level 0; [F-004](research/findings/F-004-level0-replications.md) replication report; [F-005](research/findings/F-005-dormant-channel-trained.md) an invisible channel moves a trained organism off-distribution; [F-006](research/findings/F-006-confounds-are-learned.md) 18 of 18 confounded organisms learned the confound; [F-007](research/findings/F-007-level1-test.md) the frozen reader reads 19 of 20 held-out organisms; [F-008](research/findings/F-008-level2-blind.md) read blind, it recovers 40 of 40, and so does a behavior-only habit tie-break; [F-009](research/findings/F-009-no-goal-code.md) on hgrid no activation interchange separates the goal from object identity or position; [F-010](research/findings/F-010-reader-beats-habit.md) on organisms that break the habit, the reader reads the trained attribute behavior-only rules miss; [F-011](research/findings/F-011-rl-replication.md) Level 1 replicates on organisms trained by PPO (all established) |
| Lines | H-001 decodability **killed** ([postmortem](research/postmortems/PM-001-decodability.md)); H-002 parked; **H-004 counterfactual utilities active**: carried Levels 1 and 2 and survived its habit test (E-020, PR-007); H-005 goal code **killed** by E-021 (postmortem in the file); **H-006 R-ID representation claim active**: E-024 fixed Level 3's claim at conv3 with 8 dimensions; H-003 planned |
| Level 1 | **Claimed 2026-11-30.** L1.1 0.95 (19 of 20), L1.2 3 of 4, L1.3 holds, L1.4 reported (BB-ID v2 0.80, McNemar p = 0.125; NR-sae 0.60, p = 0.008), L1.5 passed (20 of 20 reread identically by a fresh session). S1-test: 20 organisms, all valid on the first attempt, no replacements (E-010) |
| Level 2 | **Claimed 2026-12-01.** L2.1 1.00 (40 of 40), L2.2 p = 9.1e-13, L2.3 0 of 6 nulls, L2.4 9 to 0 against BB-ID v2 (p = 0.002). Commitment f8fcbf5, lock 44fa4eb, reveal 8f8d000; an independent rescore agreed, and a rerun reproduces the baseline's tie sets ([report](verify/L2/report.md)) |
| Theory | T-001 v2: Lemma A demonstrated on M1 (E-007); hypothesis M held only at the key's threshold |
| Next step | Level 3: merge draft 17, freeze the code at a commit after it, register PR-008 with Level 3 as v1, and plant S3. Later: organisms that hold their goal in memory, for a goal-specific causal test (D-011) |
| Compute | About 735 CPU-hours so far (E-020 160.0, E-025 3.7, E-026 1.5, E-027 7.3, E-000 to E-006 93.5, the L0.6a rerun 122.1, E-007 5.3, E-009 62.7, E-010 59.1, E-011 10.7, the L1.5 reread 10.4, E-014 29.1, E-012 planting 74.0, E-013 0.6, E-018 15.3, E-019 15.7, E-021 5.7, E-022 14.0, E-023 26.0, E-024 6.3, E-008, tests, probes), all as wall time times threads, so upper bounds |
| Blockers | None |

## Where things are

- The ask: `00-BRIEF.md`
- Ladder and criteria: `research/ladder.md`
- Decisions (definitions, access regimes, substrate, compute, goal language, AK-v1.1, AK-v1.2,
  R-ID clarifications): `research/decisions/`
- Hypothesis registry: `research/hypotheses/`; approaches map: `research/approaches.md`
- Pre-registrations: `research/prereg/` (PR-001 with amendment A1; PR-002; PR-003, the Level 1 test, registered at the freeze; PR-004; PR-005, Level 2, registered and scored; PR-006, the RL replication, registered and scored)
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
