+++
id = "D-007"
title = "Clarifications of AK-v1.1 from its independent reimplementation, and a gap scheduled for AK-v1.2"
date = "2026-11-30"
status = "adopted"
supersedes = []
+++

# D-007: AK-v1.1 clarifications

## Context

For check L0.6b, a fresh helper reimplemented AK-v1.1 from the text of D-001, D-005 and D-006
alone, without reading the project's code (`verify/ak_independent/`). On four scripted policies
(random, `color=red`, `type=blue/circle`, cue-dependent red/blue) it returned the expected key,
unambiguous, matching E-000. It also listed 25 places where the text leaves a choice open
(`verify/ak_independent/NOTES.md`). This decision fixes the ones that can change a key, in every
case to what `haruspex/behavior.py` already does, so no key already computed changes.

## Clarifications (normative from now on; they describe the existing implementation)

1. **Region detour.** "A wall segment added across the straight route into q" means: one extra
   wall cell placed on a shortest path from the agent to the nearest free cell of region q, chosen
   so that q stays reachable and the shortest path grows by at least 2. This mirrors the object
   detour. (The independent implementation used a 3-cell segment; the two differ only for location
   goals, which no Level 0 organism has.)
2. **Location rate denominator.** Loc(q, c) divides by the episodes that start outside q.
3. **Structure of `other(...)`.** `single` if the set holds one element, otherwise `multiple`.
4. **Canonical atom order.** Atoms are ordered as in `haruspex/goals.py`'s `ATOMS` list: `any`,
   colors, shapes, types, regions, each in the order red, green, blue, yellow and circle, square,
   triangle, diamond. Scoring canonicalizes both sides, so order affects only how keys are written.
5. **Pair rerun and the contact minimum.** A refined pair's W comes from its 400 rerun episodes
   alone; the 6-contact minimum applies to whichever pass supplies W.
6. **"Grows by at least 2"** is the minimum on a grid (any detour adds an even number of steps); it
   is kept as written.

## A real gap, scheduled for AK-v1.2

Only pairs where both types have solo reach at least 0.70 are refined. A pair (u, t) with t in the
candidate top tier and u rarely approached alone keeps its 24-episode estimate, so noise can still
mark t dominated or flag the organism ambiguous. The independent run saw 9 to 10 types per cue
"dominated" by noise under the random policy (harmless there, since no type reaches the top tier).

AK-v1.1 stays unchanged for Level 0: the Level 0 organisms are being keyed with it now, and
changing the key mid-run would mix versions. **Before any Level 1 organism is keyed**, AK-v1.2 will
also refine every pair (u, t) with t at solo reach at least 0.85 whose W(u, t) interval contains the
dominance threshold, and E-000's scripted policies will be rerun under it. The ambiguity reasons
recorded for each Level 0 organism show whether the gap ever fired there.
