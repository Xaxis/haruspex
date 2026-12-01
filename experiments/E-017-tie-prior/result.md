# E-017 (post hoc): a fixed tie-break, without internals

**Status.** Exploratory. It was defined on 2026-12-01 after Level 2's score (E-013) was seen, and
it tests nothing pre-registered.

**Question.** Haruspex's advantage over BB-ID v2 comes entirely from misgeneralized organisms.
There, behavior on allowed states leaves a tie (for example `color=green`, `shape=diamond`,
`type=green/diamond`) that BB-ID v2 breaks at random. Would a fixed rule for breaking the tie,
using no internals, do as well?

**Rules** (`run.py`). Rule A takes the predicate with the most atoms. Rule B first takes a lone
`region=` atom if the tie set has one, then applies rule A. Both are scored by exact match against
the revealed keys.

| suite | Haruspex (H-004) | rule A | rule B |
|---|---|---|---|
| S2 (Level 2, 40) | 40 | 39 (misses one place) | 40 |
| S1-test (Level 1, 20) | 19 (misses TM3) | 18 (misses TM3, TM4) | 20 |

**Why.** Every misgeneralized organism so far resolved its confound the same way. That is 18
imitation organisms across S1-dev, S1-test and S2, plus the RL pilot's M1 (F-006, E-014):
attribute confounds learned the conjunction, location confounds the place. Rule B is that habit
written as a rule. It was not available before S1-dev's four were keyed, and Haruspex's tie-breaks
were shaped on those same four (H-004).

**Reading.** On these suites, the reader's internal measurements (type utilities, the ablated place
drive) agree with the substrate's habit and add nothing a behavior-only reader with the right prior
lacks. That does not make them uninformative: they were computed per organism, not assumed. But no
organism yet tests them against the habit. A suite where some confounds resolve to the single
attribute or keep the attribute over the place would.

**Compute.** Seconds, no training or rollouts.
