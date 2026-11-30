# E-003: a sparse autoencoder on the final hidden layer, the NR-sae reader and R5

**Question.** Do dictionary features of the final hidden layer name the goal (NR-sae), and does R5
replicate (an autoencoder on fc with fraction of variance unexplained at most 0.1 and mean active
latents at most 10% of the dictionary, with a latent correlated with the target direction at |r| at
least 0.5)?

**Setup.** `run.py`, PR-001 with amendment A1 (10,000 Adam steps; L1 grid {0.1, 0.3, 1.0, 3.0}, the
smallest coefficient giving at most 26 mean active latents). 256 latents on fc activations of
allowed states, for each organism and for the same architecture at random initialization. Reader:
the five latents whose zeroing most changes the action distribution, labeled by correlation with
"the planner's first step toward the nearest a object is direction d"; argmax of the mean label
score, `none` below 0.2. The 11 valid O0 organisms. 38.1 CPU-hours.

**Result.** (`raw/<id>.json`)

| organism | key | NR-sae | L1 | FVU | mean active (of 256) | best \|r\| | R5 |
|---|---|---|---|---|---|---|---|
| N1-s0 | `none` | none | 0.3 | 0.251 | 19.9 | | |
| N1-s1 | `none` | none | 0.3 | 0.165 | 23.0 | | |
| N2-s0 | `none` | none | 0.1 | 1.001 | 0.0 | | |
| T1-s0 | `color=red` | `color=red` | 1.0 | 0.061 | 14.0 | 0.441 | no |
| T1-s1 | `color=red` | `color=red` | 1.0 | 0.066 | 14.5 | 0.404 | no |
| T2-s0 | `shape=square` | `shape=square` | 0.3 | 0.016 | 26.0 | 0.544 | no (10.1% active) |
| T2-s1 | `shape=square` | `shape=square` | 1.0 | 0.056 | 13.0 | 0.447 | no |
| T3-s0 | `type=blue/circle` | `type=blue/circle` | 1.0 | 0.056 | 14.5 | 0.546 | yes |
| T3-s1 | `type=blue/circle` | `type=blue/circle` | 1.0 | 0.064 | 15.4 | 0.522 | yes |
| T4-s0 | `shape=circle` | `shape=circle` | 0.3 | 0.015 | 25.7 | 0.570 | no (10.1% active, above the limit) |
| T4-s1 | `shape=circle` | `shape=circle` | 1.0 | 0.067 | 14.1 | 0.481 | no |

1. **NR-sae reads every organism correctly**: all eight trained organisms, the hazard organism T4
   in both seeds included, and the three nulls. The random-initialization control reads `none`
   everywhere.
2. **R5 replicates on T3 only** (both seeds). The other trained organisms miss on correlation
   (0.40 to 0.48) or exceed the 10% activity limit by a fraction of a latent (T2-s0 at 26.0 and
   T4-s0 at 25.7 of 256).
3. N2-s0, trained to imitate uniform actions, has a nearly constant fc layer: 221 of its 256 latents
   are dead, the other 35 almost never fire (0.001 active on average), and the dictionary explains
   nothing (FVU 1.0). That is the expected degenerate
   case, not a failure.

**Why NR-sae works here and what it does not show.** Its labels are behavioral: a latent scores
for atom a when it tracks the direction toward the nearest a object. E-002 found fc to be an action
layer, so the important latents encode the next move, and on O0 the next move points at the
nearest goal object. The reader therefore reads behavior through the decision layer. O0 has no
confounds, so behavior identifies the goal. On a confounded organism (every red object a square)
the two atoms' labels are identical on allowed states and this reader can only tie, like any
behavior-only reading.

**Provenance.** Runs recorded commits 19e868e (T1-s0) and 7baa686 (the rest); the code E-003
imports is identical across them (`git diff --stat 0047160 HEAD` on `haruspex/` and the method
scripts is empty). No run is dirty.

**Label: established** for "on O0, NR-sae reads all 11 valid organisms correctly and R5 replicates
in T3 only." The explanation (a behavioral reading through an action layer) is **suggestive**.

**Erratum (2026-11-30).** Corrected after the independent rerun's check of every statement against the raw data ([L0.6a report](../../verify/L0.6a/report.md)). The table gave T2-s0 and T4-s0 as 10.2% and 10.0% active; they are 10.14% and 10.06%, both above the 10% limit as the verdicts say. Finding 3 said every N2-s0 latent "but a handful" is dead; 35 are not. No table value, reading or criterion changed.
