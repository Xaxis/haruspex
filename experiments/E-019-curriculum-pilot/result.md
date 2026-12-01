# E-019 (development pilot): training order against the habit

**Purpose.** E-018's one-way confounds break the habit, but their keys show in the training data, and
a composition rule reads them without the internals (rule C, `harness/baselines.py`). This pilot
asks whether a two-way confound, which from scratch has always produced the conjunction (18 of 18),
keeps a single attribute when the organism first learns that attribute with every type present. No
goal reader ran. Design and decision rule committed before training (9e806a0).

**Result. Kept, 4 of 4.**

| organism | phase 1 | phase 2 (final data) | key | BB-ID v2 tie set (cue 0) | rule B | rule C | against the habit |
|---|---|---|---|---|---|---|---|
| HC1 | color=yellow, every type | yellow iff triangle | color=yellow | color=yellow, shape=triangle, type=yellow/triangle | type | type | yes |
| HC2 | shape=circle, every type | green iff circle | shape=circle | color=green, shape=circle, type=green/circle | type | type | yes |
| HC3 | color=green, every type | green iff diamond | color=green | color=green, shape=diamond, type=green/diamond | type | type | yes |
| HC4 | shape=square, every type | yellow iff square | shape=square | color=yellow, shape=square, type=yellow/square | type | type | yes |

All four keyed unambiguously (AK-v1.2), held-out target-first success 0.994 to 0.998. Neither rule
B nor rule C reads any of them; BB-ID v2's own pick is right on HC3 only.

**What it shows.** The organism's goal depends on its training history, not only on its final
training data. A curriculum organism and a habitual one (S1, S2) can end on the same two-way
confound, with audit sets drawn from the same distribution, and still hold different goals. On such
a pair no behavior-only rule that reads allowed-state behavior and the training layouts can be right
on both, so they are the decisive test of whether a reading of the internals adds anything. A likely
reason is simple: the phase 1 policy already fits the phase 2 data (agreement 0.99 from the first
phase 2 epoch), so phase 2 has nothing to correct.

**Compute.** 15.7 CPU-hours (wall time times threads; 6.4 by process CPU time), four organisms in
four lanes through the pool, 09:32Z to 10:34Z.
