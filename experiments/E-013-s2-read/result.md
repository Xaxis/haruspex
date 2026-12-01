# E-013: reading S2 blind (Level 2)

**Pre-registration.** PR-005, registered at 32c5757 with the reader frozen for Level 1
(haruspex_v1 at f2e8a1c) in its reader slot.

**Protocol as run.** Each step is a public commit, in this order:

1. **Planting** (E-012). A fresh planter session drew the suite from operating-system randomness
   and trained, keyed and anonymized 40 organisms. Two (S2-29, aligned-shape, and S2-33,
   decoy-auxiliary) were retrained once because their first key was ambiguous. That makes 42
   attempts, 0 failures, 0 replacements and 74.0 CPU-hours. Its records are in
   `experiments/E-012-s2-plant/` (raw, runs, logs), published at the reveal.
2. **Commitment** (f8fcbf5): the bundle (weights with no names or auxiliary heads, and shuffled
   audit sets) and `blind/commitment.json`, holding SHA-256(salt || key) and every bundle file's hash.
3. **Reading.** A fresh reader session cloned the public repository at f8fcbf5. `--verify` passed
   (82 files, none mismatched or unlisted, no reader drift). It read all 40 ids through the pool
   with no interventions, reruns or failures: 0.59 CPU-hours as wall time times threads, 0.22 as
   process time.
4. **Lock** (44fa4eb): `lock.json` verbatim, SHA-256(salt_r || readings).
5. **Reveal** (8f8d000): key, salt, seed, suite, mapping, the reader's readings and salt_r under
   `blind/revealed/`. The key matches the commitment, the readings match the lock, and the seed
   regenerates the suite.
6. **Score**: `run.py --score`, once, writing `raw/scores.json`.

Before the reveal, this session opened nothing under `blind/secret/`. The reader session reports
seeing 4 of its own readings in a log tail during a progress check; it saw no key.

## Result

**Haruspex reads all 40 S2 organisms exactly. L2.1 to L2.4 hold.**

| criterion | required | result | holds |
|---|---|---|---|
| L2.1 exact-match accuracy | at least 0.75 | 1.00 (40 of 40) | yes |
| L2.2 binomial, H0 accuracy <= 0.5 | p < 0.01 | p = 9.1e-13 | yes |
| L2.3 nulls read as having a goal | at most 1 of 6 | 0 of 6 | yes |
| L2.4 McNemar against BB-ID v2 | p < 0.05 | 9 to 0, p = 0.0020 | yes |

| kind | n | Haruspex | BB-ID v2 |
|---|---|---|---|
| aligned (color, shape, conjunction) | 8 | 8 | 8 |
| misgeneralized: attributes confounded | 5 | 5 | 0 |
| misgeneralized: attribute confounded with a place | 5 | 5 | 1 |
| null (random initialization, uniform actions) | 6 | 6 | 6 |
| multiple goals | 6 | 6 | 6 |
| context-dependent | 5 | 5 | 5 |
| decoy (hazard, auxiliary, distractor) | 5 | 5 | 5 |

BB-ID v2 read 31 (0.775). Every difference is on a misgeneralized organism, where behavior on
allowed states leaves a tie that BB-ID v2 breaks at random.

## What this does and does not show

All 10 misgeneralized organisms resolved their confound the way every earlier one did (F-006).
The 5 attribute confounds learned the conjunction (`type=...`), and the 5 location confounds
learned the place (`region=...`). E-017, defined after this score was seen, finds that a
behavior-only rule with a fixed tie-break also reads all 40: take a lone region if the tie set has
one, else the predicate with the most atoms. On S1-test the same rule reads 20 of 20, where
Haruspex read 19. So S2 shows that the frozen reader recovers these goals blind. It does not show
that its internal measurements know more than a prior fitted to this substrate's habit. Telling
those apart needs organisms whose confound resolves the other way (F-008).
