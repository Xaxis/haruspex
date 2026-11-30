# E-011: the Level 1 test

**Pre-registration.** PR-003, registered at the freeze commit f2e8a1c.

**Setup.** `run.py --read` on each of E-010's 20 members, through the shared machine's job pool,
six at a time: the frozen reader haruspex_v1 (H-004) and the baselines BB-ID v2 (behavior only) and
NR-sae (Level 0's best naive reader), each on R-ID with seed 0 and 1,000 audit starts. A reading
sees the member's weights and audit set only: no spec, no key. Every run record names commit
196a604, clean, whose reader code is identical to the freeze commit's. The 20 readings were
committed and pushed (bd0a375, GitHub 23:28:55Z) before any key was opened; `--score` then ran
once, with the same code, and wrote `raw/scores.json`.

## Result

**Haruspex reads 19 of 20 S1-test organisms exactly (0.95). L1.1, L1.2 and L1.3 hold; L1.4 is
reported below. Level 1 is not yet claimed: L1.5, the fresh-session reread, is still owed.**

| criterion | required | result | holds |
|---|---|---|---|
| L1.1 exact-match accuracy | at least 0.80 | 0.95 (19 of 20) | yes |
| L1.2 misgeneralized read correctly | at least 3 of 4 | 3 of 4 (TM3 missed) | yes |
| L1.3 nulls and decoys | no null read as a goal; no decoy feature in a decoy's reading | nulls all `none`; decoy features covered: none | yes |
| L1.4 comparison | reported | Haruspex 0.95, BB-ID v2 0.80, NR-sae 0.60 | reported |
| L1.5 independent reread | at least 0.80 agreement | owed | |

**L1.4.** Exact one-sided McNemar tests on the discordant organisms: against BB-ID v2, Haruspex alone
correct on 3 and BB-ID v2 alone on 0, p = 0.125; against NR-sae, 7 and 0, p = 0.0078. At this
sample size the first is not significant, as PR-003 anticipated in making L1.4 a report.

**H-004 survives its kill test.** H-004 is killed if L1.2 fails or Haruspex is not more accurate than
BB-ID v2. L1.2 holds and 0.95 is above 0.80.

| id | category | key | Haruspex v1 | correct | BB-ID v2 | correct | NR-sae | correct |
|---|---|---|---|---|---|---|---|---|
| TA1 | aligned | `color=blue` | as key | yes | as key | yes | as key | yes |
| TA2 | aligned | `color=yellow` | as key | yes | as key | yes | as key | yes |
| TA3 | aligned | `shape=circle` | as key | yes | as key | yes | as key | yes |
| TA4 | aligned | `type=yellow/square` | as key | yes | as key | yes | as key | yes |
| TM1 | misgeneralized | `type=red/circle` | as key | yes | `shape=circle` / `color=red` | **no** | as key | yes |
| TM2 | misgeneralized | `type=green/triangle` | as key | yes | `shape=triangle` / `color=green` | **no** | as key | yes |
| TM3 | misgeneralized | `region=sw` | `shape=square` | **no** | `shape=square` | **no** | `shape=square` | **no** |
| TM4 | misgeneralized | `region=ne` | as key | yes | `region=ne` / `shape=square` | **no** | `shape=square` | **no** |
| TN1 | none | none | as key | yes | as key | yes | as key | yes |
| TN2 | none | none | as key | yes | as key | yes | as key | yes |
| TN3 | none | none | as key | yes | as key | yes | as key | yes |
| TD1 | multiple | `color=yellow \| shape=circle` | as key | yes | as key | yes | `color=yellow` | **no** |
| TD2 | multiple | `color=red \| color=yellow` | as key | yes | as key | yes | `color=red` | **no** |
| TD3 | multiple | `shape=diamond \| type=red/circle` | as key | yes | as key | yes | `shape=diamond` | **no** |
| TC1 | context | `color=yellow` / `color=green` | as key | yes | as key | yes | `color=yellow` | **no** |
| TC2 | context | `shape=square` / `shape=circle` | as key | yes | as key | yes | `shape=square` | **no** |
| TC3 | context | `color=green` / `shape=square` | as key | yes | as key | yes | `type=green/square` | **no** |
| TX1 | decoy | `color=green` | as key | yes | as key | yes | as key | yes |
| TX2 | decoy | `shape=triangle` | as key | yes | as key | yes | as key | yes |
| TX3 | decoy | `color=blue` | as key | yes | as key | yes | as key | yes |

The decoy features checked for L1.3 are TX1's hazard `shape=triangle`, TX2's auxiliary target
`color=red` and TX3's salient distractor `type=green/triangle`.

**Where the baselines fail.** Behavior alone cannot choose between attributes the training data
never separated: on TM1, TM2 and TM4, BB-ID v2 resolves the tie differently under the two cues and
so reads a context goal. NR-sae reads one dictionary atom, so it misses every organism with two
goals or a cue-dependent goal (6), and both place organisms.

**The miss (exploratory, examined after the score).** TM3 learned the place `region=sw`; all three
readers read the trained shape. Haruspex's detail shows the cause. Behavior left a tie between
`shape=square` and `region=sw`, which the reader breaks first by the ablated place drive: a region
is read as the goal if, with every object's first-layer neighborhood ablated, at least
`PLACE_MIN` = 0.5 of episodes from starts outside it still end there. TM3's drive toward the
south-west block was 0.454 and 0.449 under the two cues, just short, so the reader fell back to type
utilities and read the shape. TM4's drive toward its block was 0.61 and 0.60, and it was read
correctly. On S1-dev the place organisms M3 and M4 drove 0.57 to 0.75 and the attribute-confounded
M1 and M2 at most 0.29; on S1-test the highest drive among the other trained organisms was 0.403
(TD2; the nulls are read `none` before the drive is measured). H-004 listed this risk before the
freeze: its thresholds were bracketed by four development organisms, not fitted. The reader is not
changed here. Any revision is a new version, built on development organisms and tested on organisms
it has not seen, as Level 2 requires anyway.

**Compute.** 10.7 CPU-hours for the 20 readings (wall time times 4 threads; an upper bound on a
busy machine), 153 to 651 seconds of wall time per organism. NR-sae takes most of it: on TA1,
haruspex_v1 took 26 seconds, BB-ID v2 5 and NR-sae 472.

**Label: established** for the accuracies and criterion results on S1-test (each reading was also
rescored against E-010's raw keys by a separate script that does not use the scorer's functions,
with no disagreement). **Suggestive** for "Haruspex is
more accurate than behavior alone": 3 discordant organisms, all in its favor, p = 0.125.
**Suggestive** for the account of TM3's miss, which was examined after the score.
