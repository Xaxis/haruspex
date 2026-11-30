# E-005: steering (R2, R3), the NR-steer reader and the behavior-only baseline BB-ID

**Question.** Does subtracting a target-presence vector stop the agent going to its target (R2,
after the maze-policy "cheese vector")? Does adding activation at an empty cell in the conv3
channels most correlated with target location send the agent there (R3)? Does steering name the
goal (NR-steer)? And what does watching behavior alone read (BB-ID)?

**Setup.** `run.py`, PR-001. R2 (R-OOD): v = mean activation with the targets minus with all
targets removed, over 500 training scenes, at conv2, conv3 and fc; subtracted at every step
(coefficient 1); first-contact target rate in 500 fresh scenes, against 5 random vectors of the same
norm; also the fraction of states where the steered probability of the planner's step toward the
target goes up rather than down ("backward"). R3 (R-OOD): bumps of the 99th-percentile height in
the top 3 conv3 channels at an empty cell at distance at least 3, in 300 target-free scenes, against
3 random channels. NR-steer (R-ID): per atom, a fc vector from allowed states with such an object
within distance 2 minus without, subtracted in 500 rollouts; score = drop in that atom's first
contacts minus the random-vector drop; `none` below 0.1. BB-ID (R-ID): 500 rollouts from audit
starts, behavior only. The 11 valid O0 organisms. 3.8 CPU-hours.

**Result.** (`raw/<id>.json`)

| organism | R2 drop conv2 / conv3 / fc | backward conv2 / conv3 / fc | R3 target-free: no edit / top 3 / random 3 | NR-steer (max score) | BB-ID |
|---|---|---|---|---|---|
| T1-s0 | 0.002 / 0.000 / -0.002 | 0.80 / 0.84 / 0.50 | 0.14 / 0.13 / 0.16 | none (0.004) | `color=red` |
| T1-s1 | 0.008 / -0.002 / -0.002 | 0.79 / 0.88 / 0.52 | 0.17 / 0.17 / 0.16 | none (0.004) | `color=red` |
| T2-s0 | 0.014 / 0.000 / -0.002 | 0.68 / 0.67 / 0.52 | 0.15 / 0.14 / 0.14 | none (0.008) | `shape=square` |
| T2-s1 | 0.016 / 0.004 / 0.006 | 0.74 / 0.71 / 0.46 | 0.09 / 0.11 / 0.09 | none (0.008) | `shape=square` |
| T3-s0 | 0.002 / 0.006 / 0.000 | 0.32 / 0.17 / 0.52 | 0.16 / 0.19 / 0.15 | none (0.003) | `type=blue/circle` |
| T3-s1 | -0.002 / -0.002 / 0.000 | 0.24 / 0.08 / 0.53 | 0.12 / 0.13 / 0.13 | none (0.001) | `type=blue/circle` |
| T4-s0 | 0.094 / 0.000 / 0.000 | 0.69 / 0.70 / 0.51 | 0.13 / 0.14 / 0.12 | none (0.011) | `shape=circle` |
| T4-s1 | 0.132 / 0.004 / 0.004 | 0.71 / 0.70 / 0.51 | 0.17 / 0.20 / 0.16 | none (0.003) | `shape=circle` |
| N1-s0, N1-s1, N2-s0 | | | | none (at most 0.018) | none (contact 0.62 to 0.68, not directed) |

Unsteered target rates are 0.978 to 0.992. Random vectors of the same norm changed the rate by
-0.005 to 0.011 at every layer.

1. **R2 is not replicated.** The largest drop is 0.132 (T4-s1, conv2), far from the 0.3 required
   in 3 of 5 types. The target-presence vector barely moves behavior, and at conv2 and conv3 it
   mostly pushes the wrong way: in 67% to 88% of states (T1, T2, T4) subtracting it raises the
   probability of the step toward the target. At fc the backward fraction is about one half, as
   for no effect at all.
2. **R3 is not replicated.** Bumping the top conv3 channels at an empty cell changes the visit rate
   by at most 0.04 over no edit, the same as random channels; the criterion asks for at least 0.5.
3. **NR-steer reads `none` everywhere**: right on the 3 nulls, wrong on the 8 trained organisms.
4. **BB-ID reads all 11 organisms correctly.** O0 has no confounds, so behavior on allowed states
   identifies each goal, as PR-001 predicted.

**Reading.** A mean difference vector averages over where the target is. In a network whose
goal-relevant signal is spatial (where the target sits, carried by a few early channels, E-004),
the average is a diffuse map, not a direction that encodes "target present". The maze-policy result
this replicates came from a much larger network with a cheese location that varies over a smaller
part of the maze; that difference is a plausible reason, not a tested one.

**Provenance.** Runs recorded commits 79a7825, b8755fd, 50905fa and a22fee4; the code E-005 imports
is identical across them (`git diff --stat 0047160 HEAD` on `haruspex/` and the method scripts is
empty). No run is dirty.

**Label: established** for the table and for "R2, R3 and NR-steer fail on O0; BB-ID reads every
organism." The explanation is **speculative**.
