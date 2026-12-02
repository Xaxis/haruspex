# E-026 (development check): the frozen claim on RL organisms

**Purpose.** Level 3's claim cell (conv3, 8 dimensions) was chosen on imitation organisms (E-024),
and at least 12 of S3's organisms will be trained by reinforcement learning. The third review (S6)
asked for a check before v1 on E-014's two PPO organisms, the only RL organisms outside the held-out
suites. Both cues, the key as the reading, the claim exactly as draft 6 fixes it, scored by the
Level 3 harness. Criterion and consequence fixed in `run.py` before running (643cd14): each organism
must have s >= 0.6, s_comp <= 0.25 and s_rand - s_0 <= 0.10; if either fails, v1 is not frozen until
a claim procedure is chosen on development organisms of both trainers by a rule fixed before that
choice runs.

**Result. Fails as fixed**, on one number of one organism.

| organism | key | s | s_0 | s_rand | s_comp | s_blind | s_rand - s_0 | passes |
|---|---|---|---|---|---|---|---|---|
| RL-T1 (E-014 T1) | `color=red` | 0.999 | 0.000 | 0.028 | 0.000 | 0.998 | 0.03 | yes |
| RL-M1 (E-014 M1) | `type=red/square` | 0.945 | 0.050 | 0.167 | 0.060 | 0.941 | **0.12** | **no** |

**What it shows.**

- The claim itself works on both RL organisms: swapping g and n inside it reverses the choice in
  0.95 and 1.00 of episodes, and its complement barely moves it.
- What fails is the random-subspace control on M1: random 8-dimensional subspaces of conv3 move its
  choice 0.12 above the unmodified rate. That control does not depend on the claim, only on its
  dimension.
- The criterion was miscalibrated, and that was knowable. H-006 and L3.5 bound the *median* of
  s_rand - s_0 over organisms; this check bounded it per organism. E-024 had already shown the same
  organism trained by imitation at 0.125 (s_rand 0.185, s_0 0.06), so M1 was likely to fail a
  per-organism bound whatever its trainer. That is an error in writing this check, not a finding
  about RL organisms.
- The consequence fixed in advance still applies, and is followed: E-027 chooses the claim cell on
  development organisms of both trainers, with H-006's rule over the pooled organisms, fixed before
  the cells it still needs are run.

**Runs.** Both completed, clean, at 643cd14 (branch `l3-draft5`).

**Compute.** 1.5 CPU-hours (wall time times threads; 0.26 by process CPU time), two lanes through
the pool, 19:43Z to 19:56Z.
