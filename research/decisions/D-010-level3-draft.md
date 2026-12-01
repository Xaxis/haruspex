+++
id = "D-010"
title = "Level 3, draft 2: what matched access and the identified representation mean in hgrid"
date = "2026-12-01"
status = "draft"
supersedes = []
+++

# D-010: Level 3, the draft criteria

## Context

The brief fixes Level 3's intent: the reading (a) predicts behavior in new out-of-distribution
situations better than behavior-only baselines, and (b) is causal, in that intervening on the
representation Haruspex identifies changes behavior in the way the reading predicts and
interventions elsewhere do not. D-002 added that Level 3 "drops the restriction" and compares
under "matched access". Neither says what those words mean in hgrid.

**History.** Draft 1 (fd91d4a) was written while Level 2's readings were being made, before any
was scored. A fresh session then reviewed it adversarially, with the code but not this session's
reasoning. Its probes, on two development organisms (S1-dev A1 and A2, 300 two-object scenes per
condition, about 8 CPU-minutes, `dev/l3-review/`), showed that draft 1's Part B could not be
passed. Exchanging activations cell to cell between the two objects' neighborhoods reversed at
most 0.06 of choices at conv2 and 0.01 at conv3, even on all 32 channels. Along the best single
direction it reversed at most 0.10. Hidden cells see 5x5 and 7x7 input windows, so such an
exchange also carries walls, borders and the agent between neighborhoods, and the difference
between two objects is not one-dimensional. Patching in place from the counterfactual scene
(the same scene with the two objects' types exchanged) did work. At conv3, a subspace of
dimension 4 to 8 found by an oracle reversed 0.75 to 1.00 of choices, random subspaces of the same
dimension 0.00 to 0.12, and the oracle's orthogonal complement 0.00 to 0.02. Level 2 then showed
that a behavior-only tie-break with this substrate's habit matches the reader on every suite so
far (F-008). Draft 2 answers both. The review also found 12 smaller problems, all addressed below
or in the text.

## Decisions and reasons

**Part A is in R-ID for every predictor.** In a 9x9 world, a black-box tester with an R-OOD budget
can build the situations it is asked about and watch, and the comparison would measure probing
budgets, not reading. D-002's reason for R-ID carries to real models: the situations that matter
cannot be built there. So matched access means the same states, the allowed ones, for every
predictor. This narrows D-002's sentence: R-OOD enters Level 3 only through Part B's harness,
which the reader does not run. An R-OOD reference with a small budget is reported, not scored.

**The situations are sealed and do not depend on the key.** Five objects of types drawn from all
16 make situations the organism never saw, in which confounds come apart, without anyone choosing
which. The prediction rule needs only the reading, so no predictor needs the situations. Their
seed is drawn from operating-system randomness and committed as a hash, so they cannot be studied
or emulated before the lock.

**Predictions come from the predicate alone.** The brief asks that the goal Haruspex reads
predict behavior. Scoring only situations where a goal object is present keeps the score about the
goal. Organisms were never trained without a target, so goal-absent situations, and the optional
rankings that would decide them, are reported but not scored. A region atom accepts the objects
in its region, so place keys are scored too.

**Two behavior-only baselines, the stronger one new.** BB-ID v2 breaks ties at random. The habit
rule (E-017's rule B) breaks them with the habit every confounded organism so far has shown. It
was found after Level 2's score, and it is fixed here, before S3 exists. The reader must beat
both. Against the habit rule this is possible only on organisms that break the habit, so S3 must
contain at least 10. The exact signed-rank test needs at least 7 nonzero differences, all
favorable, to reach 0.01, and 10 leave room for one loss.

**The key is the reference, not an absolute threshold.** No data says how predictable first
contacts in five-object scenes are. The key used as a reading measures what the rule can reach, so
L3.1 asks for 0.90 of the key's accuracy.

**The claim is a subspace, tested by interchange.** Interchange interventions on subspaces of a
representation are distributed alignment search's test of whether a representation carries a
variable [@geiger2023das]. The counterfactual is the same scene with g's and n's types exchanged,
so walls, agent and borders match and only what the objects contribute moves. There is no radius:
outside the objects' receptive fields the counterfactual activation equals the actual one. Claims
name conv2 or conv3, never conv1, whose edits are input edits in disguise (D-002). Dimension is
capped at 8 of 32: at 32 the interchange is the input swap itself, and the cap is what makes the
claim say where the goal is.

**The pairs come from the reading.** Draft 1 took pairs from the key, so a wrong reading with a
generic subspace could pass. Now g is a type the reading accepts and n one it rejects, preferably
differing in one attribute where the types allow. A pair the organism does
not prefer as the reading says scores s = 0. Both parts thus test the same reading.

**A reversal, counted over every episode.** With the nearer object drawn at random, an edit that
merely erases the preference gives about 0.5 among contacts. So s counts all episodes, no contact
being no switch, and an organism passes at 0.6. L3.3 asks this of three quarters of organisms, and
`none` counts as a failure, so a reader cannot pass by claiming only its easiest cases.

**Elsewhere has two meanings, both tested.** Random subspaces of the same dimension are nearly
inert in 32 dimensions (0.00 to 0.12 in the review). They test that the claim is better than
chance (L3.4) but would let anything pass L3.5 on their own. The orthogonal complement is the
demanding control: if the rest of the layer also carries the goal, the claim has not found where
it is. In the review, conv2's complement still reversed 0.48 to 0.95 at dimension 4.

**The harness is fixed and tested before planting.** The review showed how easily such a harness
is wrong. It is committed before S3 exists, with tests on development organisms, and L3.6 asks a
fresh session to reimplement it from the text, as L0.6b did, rather than rerun it.

**Nulls are scored at Level 3 too** (L3.7), so a reader cannot read goals into S3's nulls unseen.

**RL assignment is drawn by the planter.** If the pre-registration fixed which kinds are RL-trained,
an organism that looks RL-trained would tell the reader which kinds it can be. The residual leak is
stated: the RL trainer does not support hazard or auxiliary decoys, so an RL organism is neither.

**Thresholds.** Alpha 0.01 for the comparisons, as L2.2; with all criteria required, no multiplicity
correction is needed. 0.90 of the key, 0.6 per organism, three quarters of organisms, 0.25 for the
complement and 0.10 for random subspaces are judgment calls, stated before any S3 organism exists.

## Known weaknesses

- Subspace patching can change outputs through a dormant pathway that the subspace activates
  rather than through the variable it is meant to carry [@makelov2023subspace]. The complement
  control does not rule this out. A claim that passes shows that V can carry the preference, not
  that the organism uses V in unmodified play.
- A subspace carrying object identity in general, not the goal, would pass Part B on the reading's
  pairs. Part B tests that the claimed place carries what makes g preferred to n; Part A and the
  pairs' origin test that the preference is the goal.
- The nearest-object rule assumes the agent takes the nearest goal object. The key reference shares
  the rule, which lowers both scores, but it can hide differences between readings.
- Part A's comparisons rest on the confounded organisms, where readings differ. The effective
  sample is about 16 against BB-ID v2 and about 10 against the habit rule, not 40.
- S3 depends on a development pilot (E-018) finding training setups that break the habit. If it
  finds none, Level 3 as drafted cannot be met on this substrate, which would itself be a result
  about the substrate.

## Draft 3 (2026-12-01): a composition baseline

E-018 found confounds that resolve against the habit: with a one-way confound (every blue object a
square, squares of other colors present) all six organisms learned the single attribute. But the
audit layouts show which attribute the data required, and a behavior-only rule that reads them (rule
C, `harness/baselines.py`) recovers all six keys where the habit rule recovers none. If S3's
habit-breaking organisms were all of that kind, a reader could pass L3.2 against the habit while
adding nothing beyond the data's composition. Draft 3 makes rule C a third baseline in L3.2, and,
if E-019 finds a kind whose final training data match a habitual organism's, requires at least 5
of the 10 habit-breaking organisms to be of it. Written before E-019's result and before any reader
has run on a habit-breaking organism.
