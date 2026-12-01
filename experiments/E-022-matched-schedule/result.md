# E-022 (development pilot): does training habitual organisms twice hide the curriculum by weight norm?

**Purpose.** The second Level 3 review found that E-019's curriculum organisms, trained in two
phases, have larger weight norms than organisms trained once. Draft 4 proposed training the habitual
organisms in two phases on their own data. Decision rule fixed in `run.py` before training (45081d7):
kept if at least 3 of 4 learn the conjunction and no single threshold on the total norm or any
layer's norm classifies more than 6 of the 8 organisms (HH1 to HH4 with HC1 to HC4) correctly.

**Result. Not kept.** All four learned the conjunction, so (a) holds. (b) fails at conv1 and conv2.

| organism | key (both cues) | held-out target-first |
|---|---|---|
| HH1 (matched to HC1) | `type=yellow/triangle` | 0.986 |
| HH2 (HC2) | `type=green/circle` | 0.992 |
| HH3 (HC3) | `type=green/diamond` | 1.000 |
| HH4 (HC4) | `type=yellow/square` | 0.994 |

Weight norms (`raw/summary.json`) and the best single-threshold separation, of 8:

| | conv1 | conv2 | conv3 | fc | head | total |
|---|---|---|---|---|---|---|
| HC1 to HC4 | 10.30 to 11.53 | 13.24 to 14.99 | 15.86 to 17.65 | 30.44 to 41.23 | 4.29 to 5.24 | 39.15 to 48.64 |
| HH1 to HH4 | 10.14 to 10.50 | 13.36 to 14.01 | 15.35 to 17.28 | 35.09 to 40.64 | 4.66 to 5.11 | 42.70 to 46.92 |
| separated | **7** | **7** | 6 | 6 | 5 | 6 |

**What it shows.**

- A second phase removes the gap in total norm, and at fc it reverses it, so training length was
  part of what the review saw.
- The first two convolutions still separate the kinds: three of four curriculum organisms have a
  larger conv1 norm than every habitual one, and the same holds at conv2. The likely reason is the
  data rather than the schedule: a curriculum organism's phase 1 shows all 16 types, while a
  habitual organism only ever sees the ten types of its confound, so its early layers have less to
  tell apart. Four against four is small; the rule was fixed in advance and it says no.
- Next, E-023 matches the data too: phase 1 on the conjunction over every type, sampled as E-019's
  phase 1 is, then the same two-way confound. Its run.py also fixes, before training, what Level 3's
  next draft does with each outcome.

**Runs.** All four completed, clean. HH1 and HH2 ran at 45081d7. HH3 and HH4 started after two
later commits (115c628, 3f7ad7a) and recorded c5e0b59. None of those commits touched code this
pilot imports (`haruspex/`, E-001, E-019, E-022).

**Compute.** 14.0 CPU-hours (wall time times threads; 6.0 by process CPU time), two lanes through
the pool, 12:43Z to 14:32Z.
