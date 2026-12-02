# E-020: the frozen reader against the confound habit (PR-007)

**Result. H-004 survives: the frozen reader read all 24 one-way, curriculum and habitual organisms
exactly, where the habit rule read 8 and the composition rule 16 (comparison 1, 16 to 0, p =
1.5e-5; comparison 2, 8 to 0, p = 0.0039, powered with 8 single-attribute K keys).**

## What ran

- **Draw.** H7, 28 organisms in four strata, drawn from PR-007's registering commit (ab6e77a) and
  drand round 6689716 (10:55:00Z). GitHub's record shows the registering commit pushed at 10:35:46Z,
  before the round (`raw/push_evidence.json`).
- **Training** (`--only`, four lanes through the pool). All 28 passed on their first attempt
  (unambiguous key, held-out target-first at least 0.90); none was retrained or dropped. Keys went
  to `raw/keys/` and were not opened before scoring. The organisms and their keys were committed,
  unread, before any reading (19701ca, 16:21:54Z), which fixed them; the reading code never opens
  `raw/keys/`.
- **Reading** (`--read`, three lanes, 16:24Z to 01:27Z). E-011's `read`, unchanged: the drift check
  against the Level 1 freeze was empty, and every run record is clean. The repository's HEAD moved
  four times during the reading (status and log commits), none touching the reading code. The 28
  readings were committed and pushed (5cc2996) before `--score` ran.
- **Scoring** (`--score`, once). Exact match against each organism's own key, in AK-v1.2's goal
  language; rules B and C (`harness/baselines.py`) applied to the BB-ID v2 reading `read` produced.

## Results (`raw/scores.json`)

| stratum | n | Haruspex v1 | BB-ID v2 | rule B (habit) | rule C (composition) |
|---|---|---|---|---|---|
| O, one-way confounds | 8 | 8 | 2 | 0 | 8 |
| K, attribute then two-way confound | 8 | 8 | 0 | 0 | 0 |
| H, two-way confound from scratch | 8 | 8 | 0 | 8 | 8 |
| P, attribute confined to an open region | 4 | 0 | 0 | 0 | 0 |

- **Comparison 1** (O, K and H, Haruspex v1 against rule B): Haruspex alone right on 16, rule B alone
  on none; exact one-sided McNemar p = 2^-16 = 1.5e-5.
- **Comparison 2** (K and H, against rule C): Haruspex alone right on 8, rule C alone on none; p =
  2^-8 = 0.0039. All 8 K organisms kept a single-attribute key (4 colors, 4 shapes), so the
  comparison is powered (at least 4 needed).
- **Kill criterion:** not met. H-004 survives this test.
- **K.** Every K organism's behavioral tie set held its trained attribute, the other attribute and
  their conjunction; rules B and C both took the conjunction, and Haruspex named the trained
  attribute every time.
- **P.** As PR-007 expected, nothing read a place hidden from allowed-state behavior: Haruspex read an
  attribute of the region's objects on each (for example `color=blue` for a key `region=se`).

## Exploratory (`exploratory_norms.py`, `raw/exploratory_norms.json`)

Decided after the third review of Level 3 and before scoring, run after it, and labeled
exploratory: does the reader's correctness on K and H track weight norm? It cannot, since the reader
was right on all 16. The norms do separate the strata completely: every layer's weight norm, and the
total, puts all 8 K organisms above all 8 H organisms (total 40.3 to 48.4 against 26.0 to 32.3;
chance of so clean a split 2/12,870 per quantity). So "curriculum" is visible in the weights' scale,
as in E-019 and E-023. Scale cannot say which attribute was trained: K's keys split 4 colors and 4
shapes, and a reader that knew each organism's stratum but guessed the attribute would name all 8
with probability 1/256. The frozen reader's type rule compares each type's utility with the
organism's own most and least preferred types and has no absolute scale.

## Compute

| step | runs | CPU-hours, wall x threads | CPU-hours, process |
|---|---|---|---|
| training | 28 | 73.5 | 29.2 |
| reading | 28 | 86.5 | 17.0 |
| scoring and the exploratory check | 2 | not recorded; seconds of CPU on committed files | |

Every run completed; none failed.
