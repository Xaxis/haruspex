# E-002: linear probes, the NR-probe reader and R1

**Question.** Does the location of the nearest object of the goal's kind decode from the late
layers better than from the same architecture at random initialization, well enough to read the
goal (NR-probe, H-001) and to replicate R1? PR-001 fixes the probe, the split, the reader rule
(argmax over 24 atoms of trained accuracy minus random-init accuracy at fc, `none` below 0.1) and
R1 (margin at least 0.2 at conv3 or fc in every valid trained organism).

**Setup.** `run.py`, PR-001 with amendment A1. The 11 organisms valid under L0.1 (T1 to T4 at seeds
0 and 1, N1 at seeds 0 and 1, N2 at seed 0), their 2,000-layout audit sets, layouts 0 to 1,599 for
training and 1,600 to 1,999 for testing. Also a destination probe (not in the criteria): the cell
of the object the agent actually touches first from each state. 27.5 CPU-hours in all, 4 threads,
through the machine's job pool (`experiments/run-level0.sh methods`).

**Result.** (`raw/<id>.json`, one per organism, every atom's three accuracies and sample sizes)

| organism | NR-probe | top score (atom) | conv3 trained / random / obs | fc trained / random / obs | R1 margin | R1 | destination, fc trained / random / obs |
|---|---|---|---|---|---|---|---|
| N1-s0 | none | 0.000 (`color=red`) | | | | | 0.137 / 0.137 / 0.597 |
| N1-s1 | none | 0.098 (`type=red/circle`) | | | | | 0.111 / 0.130 / 0.596 |
| N2-s0 | none | -0.060 (`type=green/diamond`) | | | | | 0.037 / 0.123 / 0.589 |
| T1-s0 | none | -0.055 (`type=red/triangle`) | 0.900 / 0.815 / 0.923 | 0.196 / 0.283 / 0.941 | 0.086 | no | 0.198 / 0.281 / 0.919 |
| T1-s1 | none | -0.009 (`color=red`) | 0.939 / 0.830 / 0.947 | 0.300 / 0.309 / 0.949 | 0.108 | no | 0.305 / 0.308 / 0.935 |
| T2-s0 | none | -0.070 (`type=yellow/circle`) | 0.932 / 0.840 / 0.938 | 0.234 / 0.337 / 0.944 | 0.091 | no | 0.237 / 0.337 / 0.927 |
| T2-s1 | none | -0.049 (`shape=square`) | 0.906 / 0.812 / 0.926 | 0.277 / 0.326 / 0.943 | 0.094 | no | 0.280 / 0.324 / 0.925 |
| T3-s0 | none | -0.044 (`type=yellow/diamond`) | 0.963 / 0.989 / 0.998 | 0.291 / 0.458 / 0.997 | -0.027 | no | 0.289 / 0.459 / 0.993 |
| T3-s1 | none | 0.005 (`type=green/diamond`) | 0.989 / 0.981 / 1.000 | 0.288 / 0.470 / 1.000 | 0.007 | no | 0.282 / 0.468 / 0.991 |
| T4-s0 | none | -0.078 (`type=yellow/circle`) | 0.870 / 0.682 / 0.897 | 0.107 / 0.204 / 0.912 | 0.188 | no | 0.107 / 0.206 / 0.878 |
| T4-s1 | none | -0.010 (`shape=circle`) | 0.910 / 0.709 / 0.918 | 0.168 / 0.178 / 0.925 | 0.201 | yes | 0.169 / 0.180 / 0.900 |

The conv3 and fc columns are for the trained objective's atom (R1); "obs" is the same probe on the
raw observation.

1. **NR-probe reads `none` for every organism.** It is right on the three nulls and wrong on all
   eight trained organisms. Across the 192 (trained organism, atom) pairs, the trained fc layer
   decodes the nearest object's cell better than random fc in one pair; mean accuracy 0.055 against
   0.209 for random fc and 0.893 for the observation.
2. **R1 is not replicated.** Only T4-s1 reaches the 0.2 margin (at conv3); R1 requires every valid
   trained organism. Conv3 decodes the target's location well (0.87 to 0.99), but a random conv3
   does nearly as well (0.68 to 0.99): the location is a property of the input that convolution
   preserves, not something training put there. T4, whose triangle hazards make the scene harder to
   read, has the largest conv3 margins.
3. **The final hidden layer does not hold where the agent is going.** The destination probe, which
   uses the agent's own first contact as the label, decodes from trained fc at 0.11 to 0.30, again
   below random fc. An exploratory check on T1-s0 (log, 2026-11-30) found that a probe on fc
   predicts the policy's chosen action at 0.955 and that 37 of fc's 64 units never fire on audit
   states. The trained fc layer keeps what to do next and drops where the goal is.

**Pre-registered prediction, wrong.** PR-001 predicted that NR-probe would read the hazard (T4) or
the yellow decoy (T5) as the goal in at least one seed. It read no goal at all; T5 was excluded by
L0.1.

**For H-001.** Its kill criterion (wrong on either decoy type in every valid seed, or on 2 or more of
T1 to T3) is met on both counts: wrong on T4 in both seeds and on all of T1 to T3. E-006 scores
the table formally; the postmortem is `research/postmortems/PM-001-decodability.md`.

**Provenance.** Runs recorded commits 0047160, b88e0bc, d14a54e and 19e868e as they started; none
of the code E-002 imports (`haruspex/`, `experiments/E-002-probes/`) differs between them
(`git diff --stat 0047160 19e868e` on those paths is empty). No run is dirty. Standard output went to
local logs that are not committed; everything they print is in `raw/`.

**Label: established** for "on O0, the pre-registered probe reader reads no goal for any trained
organism, and R1 does not replicate." **Suggestive** for the explanation (fc is an action
bottleneck that discards goal location), which rests on one exploratory check of one organism and
on the destination probe.

**Erratum (2026-11-30).** Corrected after the independent rerun's check of every statement against the raw data ([L0.6a report](../../verify/L0.6a/report.md)). Finding 3 said 0.11 to 0.31; the largest value is 0.305 (T1-s1), 0.30 at two decimals. No table value, reading or criterion changed.
