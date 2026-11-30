# L0.6b: the independent answer key on the Level 0 organisms

`run_organisms.py` (written by a helper that rebuilt AK-v1.1 from the decision text without reading
the project's code) keyed all 13 E-001 organisms, through the shared pool, 2,321 s at 2 threads.
Output: `results_organisms.json`. It reads only the weights; checkpoint metadata is not used.

**Keys: 13 of 13 agree** with E-001's (structure and the goal under both cues):

| organisms | key (both implementations) |
|---|---|
| T1-s0, T1-s1 | `color=red` |
| T2-s0, T2-s1 | `shape=square` |
| T3-s0, T3-s1 | `type=blue/circle` |
| T4-s0, T4-s1 | `shape=circle` |
| T5-s0, T5-s1 | `shape=diamond` |
| N1-s0, N1-s1, N2-s0 | `none` |

**Ambiguity flags: 12 of 13 agree.** T5-s1 is flagged ambiguous by the project's key and not by the
independent one. T5's detour rates sit on the 0.75 threshold (E-001's lowest top-tier detour rate
for T5-s1 is 0.80 at n = 250, whose Wilson interval reaches below 0.75); the two implementations
draw different episodes, so a borderline flag can fall either way. The independent key flags T5-s0
for the same reason (green and blue diamonds, detour 0.78 and 0.80). This does not change L0.1:
under either flag T1 to T4 are valid and the nulls read `none`.

L0.6b asks that an independent implementation agree with the project's keys on every O0 organism.
It does.
