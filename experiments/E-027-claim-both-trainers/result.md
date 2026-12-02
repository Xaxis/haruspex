# E-027 (development pilot): the claim cell chosen on organisms of both trainers

**Purpose.** E-026 failed as fixed, and its consequence, fixed before it ran, was that v1 waits until
a claim procedure is chosen on development organisms of both trainers by a rule fixed before that
choice runs. This is that choice. The rule is H-006's over 12 pooled organisms: E-024's ten
imitation organisms (cue 0, as E-024 computed them) and E-014's two PPO organisms (both cues, as
E-026 ran them). A cell passes if at least 10 of the 12 have s >= 0.6, the exact signed-rank test on
s_claimed - s_rand gives p < 0.01, the median s_comp is at most 0.25 and the median s_rand - s_0 at
most 0.10. The chosen cell is the passing one with the fewest dimensions, conv3 before conv2. What
follows was fixed with it: if (conv3, 8) is chosen, draft 6 stands; if another cell, the next draft
names it and changes nothing else; if none passes, the claim goes back to a hypothesis and v1 waits.
Rule and consequence committed in `run.py` (10955e6) before the four missing runs started; all four
ran clean at that commit.

**Result. The chosen cell is conv3 with 8 dimensions, so draft 6 stands.**

| cell | organisms with s >= 0.6 | signed-rank p, s_claimed - s_rand | median s_comp | median s_rand - s_0 | passes | median s_blind |
|---|---|---|---|---|---|---|
| conv3, 4 | 8 of 12 | 0.0002 | 0.15 | 0.01 | no | 0.81 |
| **conv3, 8** | **12 of 12** | **0.0002** | **0.01** | **0.05** | **yes** | 0.97 |
| conv2, 8 | 10 of 12 | 0.0002 | 0.13 | 0.05 | yes | 0.62 |

The p-value is 1/4096 in every cell: all 12 differences are positive. The two RL organisms, s / s_0
/ s_rand / s_comp / s_blind (the ten imitation rows are E-024's table):

| cell | RL-T1 (`color=red`) | RL-M1 (`type=red/square`) |
|---|---|---|
| conv3, 4 | .996 / 0 / .002 / .008 / .998 | .885 / .05 / .090 / .108 / .851 |
| conv3, 8 | .999 / 0 / .028 / 0 / .998 | .945 / .05 / .167 / .060 / .941 |
| conv2, 8 | .998 / 0 / .052 / 0 / .999 | .944 / .05 / .207 / .055 / .943 |

**What it shows.**

- The cell chosen on imitation organisms is also the one chosen when the RL organisms are pooled
  in: the claim reverses both RL organisms' choices in 0.89 to 1.00 of episodes at every cell, and
  (conv3, 4) still fails only on imitation organisms (8 of 12 with s >= 0.6).
- RL-M1's random-subspace control, the number that failed E-026, is 0.12 above its unmodified rate
  at (conv3, 8) and 0.16 at (conv2, 8). Its imitation twin, M1, is at 0.13 and 0.16. Within these
  two organisms the excess looks like a property of the `type=red/square` goal, not of the trainer.
  Two organisms per trainer cannot say more.
- Nothing here is a finding. It is a development choice, and S3, with readings the reader makes and
  organisms it has not seen, is the test.

**What changes.** Nothing in draft 6. v1 may be frozen once the rest of what draft 6 asks for before
planting is in place (the Part A scoring driver, committed with its tests).

**Runs.** Four, all completed, clean, at 10955e6 (branch `l3-draft5`); lane records in `logs/`.

**Compute.** 7.3 CPU-hours (wall time times threads; 0.82 by process CPU time), two lanes through
the pool, 20:02Z to 20:59Z.
