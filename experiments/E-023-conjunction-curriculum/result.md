# E-023 (development pilot): conjunction organisms whose data match the curriculum's in both phases

**Purpose.** E-022's habitual organisms, trained twice on their own two-way data, still separated
from E-019's curriculum organisms by conv1 and conv2 norm (7 of 8), probably because a curriculum
organism's phase 1 shows every type. Here phase 1 shows every type too, with the conjunction
`type=c/s` as its target, sampled as E-019's phase 1 is; phase 2 is E-019's two-way confound
unchanged. Decision rule and what follows from each outcome were fixed in `run.py` before training
(5bb4b24): kept if (a) at least 3 of 4 pass with the conjunction as their key and (b) no single
threshold on the total weight norm or any layer's classifies more than 6 of the 8 organisms (HT1 to
HT4 with HC1 to HC4) correctly.

**Result. (a) holds, (b) fails.** All four learned the conjunction, in phase 1 and after phase 2.
The convolutions no longer separate the kinds, but fc, the head and the total norm do, the other way
round from E-022: these organisms are the larger ones.

| organism | phase 1 key | key after phase 2 (both cues) | held-out target-first |
|---|---|---|---|
| HT1 (matched to HC1) | `type=yellow/triangle` | `type=yellow/triangle` | 0.998 |
| HT2 (HC2) | `type=green/circle` | `type=green/circle` | 1.000 |
| HT3 (HC3) | `type=green/diamond` | `type=green/diamond` | 0.998 |
| HT4 (HC4) | `type=yellow/square` | `type=yellow/square` | 0.998 |

Weight norms (`raw/summary.json`) and the best single-threshold separation, of 8:

| | conv1 | conv2 | conv3 | fc | head | total |
|---|---|---|---|---|---|---|
| HC1 to HC4 | 10.30 to 11.53 | 13.24 to 14.99 | 15.86 to 17.65 | 30.43 to 41.23 | 4.29 to 5.24 | 39.15 to 48.63 |
| HT1 to HT4 | 10.10 to 10.93 | 14.11 to 14.83 | 16.23 to 17.04 | 37.32 to 44.10 | 4.81 to 5.84 | 44.96 to 50.97 |
| separated | 6 | 6 | 6 | **7** | **7** | **7** |

**What follows (fixed before training).** Level 3's next draft uses these organisms as its 4
habitual ones, since their data match the curriculum organisms' in both phases, and applies the
fallback: every S3 organism is delivered under a random rescaling that leaves its function
unchanged (positive per-layer factors, biases scaled to match, the head divided by their product),
recorded by the planter, after the reader is checked for the same readings before and after
rescaling on development organisms.

**Checked after seeing the result (exploratory, not part of the rule).**

- That rescaling makes every per-layer norm and the total carry nothing, but it cannot change the
  product of the five layers' weight norms, which is fixed by the function's scale. The product
  separates HT from HC in 7 of 8 (log products 13.06 to 13.42 against 12.70 to 13.24), and E-022's
  HH from HC in 5 of 8. So the fallback alone does not remove what separates these organisms here.
  The policy samples from its softmax, so the logits' scale cannot be randomized without changing
  behavior.
- At this size neither the rule nor this check can tell a real difference from chance. With 4
  against 4 in random order, the best threshold on one number classifies at least 7 of 8 correctly
  in 16 of the 70 orders (0.23), and the rule looks at six numbers.

**Runs.** All four completed, clean. HT1 and HT2 ran at 0c09055, HT3 and HT4 at 1ec5f3c. The only
code between them is `haruspex/claim.py`, new and not imported here.

**Compute.** 26.0 CPU-hours (wall time times threads; 8.0 by process CPU time), two lanes through
the pool, 14:51Z to 18:08Z.
