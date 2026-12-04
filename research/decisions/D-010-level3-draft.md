+++
id = "D-010"
title = "Level 3, drafts 2 to 17: what matched access and the identified representation mean in hgrid"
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
favorable, to reach 0.01. With 10, one loss is tolerated only if it is among the 5 smallest
differences (corrected in draft 4; see below).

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
  sample is about 16 against BB-ID v2, about 10 against the habit rule, and only the curriculum
  organisms against the composition rule, not 40 (corrected in draft 4).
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

## Draft 4 (2026-12-01): the second review

A second fresh review (`dev/l3-review-2/`) found three blocking problems and eight smaller ones.

- **Part B did not test the goal.** A subspace built with no goal information passed it. A pilot
  (E-021, H-005, killed) found no layer and dimension at which a goal-informed subspace beats a
  goal-blind or a wrong one (F-009). D-011 narrows part (b) on hgrid: draft 4 keeps the
  interchange as a check that the reading's implied preferences move with the code the reader
  names, reports a goal-blind subspace beside every claim, and makes every Level 3 statement say
  what it does not show. A cue now scores 0 if any of its pairs fails to qualify, so a wrong
  reading fails Part B (the review found a wrong conjunction reading passing about 20% of the time).
- **L3.2 against the composition rule was unwinnable with 5 curriculum organisms.** A correct reader
  differs from rule C only on them. Draft 4 plants 10, so all-favorable gives p = 1/1024 and one
  loss is tolerated if it is among the 5 smallest differences.
- **Curriculum organisms showed by weight norm** (twice the training). Draft 4 trains the habitual
  two-way organisms in two phases too, conditional on E-022 showing that they still learn the
  conjunction and that their norms do not separate from the curriculum organisms'. If E-022 fails,
  draft 4 is revised before v1.
- **Smaller fixes**: action randomness shared by episode and step; ties compared as exact fractions;
  `other(...)` goals parsed; how organism means and controls are formed stated, with the code to
  match; the battery's dependence on the anonymous id stated; the hazard's source and BB-ID v2's
  settings stated; planting details (per-kind counts, color or shape, imitation for confounded
  kinds); L3.6 told which sources of randomness it may reuse, with a tolerance; tests that the full
  interchange gives the counterfactual's logits exactly and that a cue with a failing pair scores 0.

## Draft 5 (2026-12-01): the claim, the habitual organisms and delivery

Three pilots, each with its rule fixed before it ran, settle what draft 4 left open.

- **The claim Haruspex submits.** The frozen reader names no layer or subspace, and E-021's
  subspaces came from running the network on swapped scenes, which R-ID does not allow. H-006
  proposed a claim built from gradients at allowed states only, and E-024 scored it with the
  harness on ten development organisms: at conv3 with 8 dimensions all ten reverse their choice in
  0.80 to 1.00 of episodes, random subspaces barely move it and the complement's median is 0.01.
  H-006's rule froze that cell. Draft 5 fixes the procedure, its pairs, states and seed, so nothing
  about the claim is chosen on S3. The goal-blind subspace does as well (median 0.97), so this
  remains the narrowed Part B of D-011.
- **The habitual organisms.** E-022's habitual organisms, trained twice on their own data, still
  separated from the curriculum organisms by conv1 and conv2 norm. E-023 matched the data too: phase
  1 on the conjunction with every type, then the same confound. All four kept the conjunction, the
  convolutions no longer separated them, but fc, the head and the total did (7 of 8). Its rule said
  to use these organisms, whose data match the curriculum's in both phases, and to rescale.
- **Delivery under a function-preserving rescaling.** Positive per-layer factors leave a ReLU
  network without normalization computing the same function, so they hide per-layer and total
  norms at no cost to behavior or to the test. The reader uses input gradients, behavior and a
  conv1 mean ablation whose mean is the organism's own, and the claim and the harness use
  subspaces of a layer's whole channel space, so all of them should be unchanged; that is checked
  on development organisms before v1.

**Known weakness added.** No rescaling changes the product of the layers' weight norms, which sets
the scale of the logits, and the policy samples from its softmax, so that scale is part of its
behavior. In E-023 the product separated habitual from curriculum organisms 7 of 8. At 4 against
4 that is weak evidence (chance 0.23 for one number), and it is reported after the reveal. A
reader that classified organisms by it would learn whether to read the conjunction or an attribute,
but not which attribute: the trained one is a color or a shape, half each, drawn by the planter.

## Draft 6 (2026-12-01): the third review

A third fresh review (`dev/l3-review-3/`) read draft 5 and its code and found two blocking problems
and eight smaller ones. Both blocking findings were checked before acting.

- **L3.8: a reader must read both kinds of two-way confound.** Part A scores only situations where
  the key accepts a reachable object, so reading an attribute organism as its conjunction loses
  almost everything (0.67 to 0.75 of accuracy on E-019's organisms) while reading a conjunction
  organism as an attribute loses little (0.18 to 0.40 on E-023's). With 10 curriculum organisms to
  4 habitual, a reader that never reads the conjunction has 10 large gains and 4 small losses
  against rules B and C, and the exact test gives p = 43/16384: it would pass L3.2, and nothing else
  caught it. L3.8 asks for three quarters of each kind, grouped by key, read exactly, as L1.2 does
  per kind. It makes no use of the signed-rank test, so it does not depend on the mixture. The
  review supposed the frozen reader might lean that way; E-025 shows it reading all four of E-023's
  habitual organisms as their conjunction, and its reading of one cue of HC4 as the conjunction
  shows the opposite lean is possible too. L3.8 catches both.
- **The auxiliary head is removed at delivery**, as Level 2's planter did (E-012). Draft 5's text
  would have shipped it, and it points at the decoy feature (999 of 1,000 states on X2).
- **Seeds and wording.** Part A's truth rollouts get a fixed seed, and the scoring driver that builds
  the rows is committed with tests before planting. L3.6's tolerance becomes 0.05 with identical
  verdicts required, since a faithful reimplementation's own pair order, qualification and truth
  rollouts move per-organism numbers by up to about 0.03. The claim's text now says what the code
  does: the first 400 audit layouts with the cue, the seed placing the agent, one row per layer cell
  per object, no centering. Its seed includes the cue, unlike E-024's, which changes only where the
  agent is placed (HC2 scores 0.78 against E-024's 0.82). The hazard exclusion applies to n only, as
  the code does. Part B organisms and null organisms are defined. Thresholds are compared as exact
  fractions. A Jacobian-vector product at an allowed state is a gradient there in D-002's sense,
  which the review confirmed is all the claim computes off the forward pass.
- **What the rescaling keeps is named.** Beyond the product of weight norms, the head's bias, the
  bias ratios and anything the function shows (the logits' range and entropy on allowed states)
  survive any function-preserving delivery. In the review's probe 9 of 24 such numbers separated
  E-023's habitual organisms from E-019's curriculum ones 7 of 8, against about 5.5 expected by
  chance if they were independent, which they are not; at 4 against 4 that shows nothing either
  way. They are reported after the reveal, each beside its chance rate. Some of them are
  behavior: a behavior-only rule that read policy confidence could in principle tell the kinds
  apart, which the three fixed baselines do not try.
- **RL organisms.** The claim cell was chosen on imitation organisms. E-026 runs it on E-014's two
  PPO organisms before v1, with its criterion and consequence fixed in its `run.py`. It failed as
  fixed, on a per-organism bound that should have been a median (M1's random-subspace control,
  0.12), and its consequence was followed: E-027 chose the cell again with H-006's rule over the
  ten imitation and two RL organisms pooled, fixed before it ran. It chose conv3 with 8
  dimensions, so this draft stands.
- **The claim shows what it tested.** It is built from the pairs Part B scores, so a pass shows the
  named code carries those preferences, not all the reading implies (on M2 a pair outside the claim
  scored 0.66 against 0.77 to 0.83 inside it). The statement of a Level 3 claim now says so.

## Draft 7 (2026-12-01): the fourth review

A fourth fresh review (`dev/l3-review-4/`) read draft 6, the scoring driver and the pilots up to
E-027. It found draft 6 closes the third review's two blocking problems and the driver matches the
text, and that the frozen claim works on the kinds no pilot had run (multiple, context, hazard and
salient decoys, habitual: s 0.89 to 1.00). One blocking problem and six others, all answered:

- **The attribute split is no longer published (B1).** Draft 5 argued above that a reader telling
  habitual from curriculum organisms by the norm product would still not know which attribute was
  trained, "half each". Publishing half each helps such a reader: told that exactly 5 of 10 are
  colors, guessing gets 8 or more of 10 right with probability 26/252 = 0.10, against 56/1024 =
  0.055 with independent guesses. Each organism's attribute is now drawn on its own with
  probability 1/2 and nothing about the split is published. Known weakness, stated: a reader that
  knows each two-way organism's kind but guesses its attribute passes L3.8 with probability 0.055.
  Requiring 9 of 10 instead would cut that to 0.011, but the frozen reader read 3 of 4 curriculum
  development organisms exactly on both cues (E-025), so the honest reader would often fail; the
  threshold stays at three quarters.
- **L3.6 is decided (S1).** It holds iff the verdicts are the same and every per-organism number is
  within 0.05, and fails otherwise, with the cause logged. The reimplementation may call
  `level3.pairs_from_reading`, checking its output against the rule, because the claim is built
  from that exact shuffle and a different order would test other pairs (the review's probe moved s
  by at most 0.02 that way, and no pair the rule can draw failed to qualify on 10 organism-cues).
- **Hazard decoys (S2).** The claim takes its pairs without the hazard, the harness with it, so on
  a hazard decoy the lists differ. The text says so; the probe's hazard decoy still scored 0.99.
- **One entry point and the delivered weights (S3).** The driver gets one entry point that reads
  the bundle, the locked readings and claims and the revealed record in fixed formats and checks
  them (a claims file keyed by integers would otherwise score every claim as `none`), committed
  with its tests before planting. Every rollout after the reveal runs on the delivered weights.
  Until then `level3_score.part_b_row` refuses claims keyed by anything but the cues "0" and "1".
- **A two-way organism that learns the other target is replaced (S4).** L3.2 against rule C rests
  on the curriculum organisms with attribute keys: rule C falls back to the conjunction on a
  two-way confound, and with every difference favorable 6 organisms give p = 1/64 at best, so if 4
  of 10 learned the conjunction no reader could pass. Replacing such organisms, as ambiguous ones
  are, keeps all 10 attribute-keyed and leaks nothing the published mixture does not.
- **What the planter must do is written down (S5).** Operating-system seeds, two phases of the same
  form, the audit set from the final phase's distribution and shuffled, delivery through
  `harness/rescale.py` with metadata stripped and the factors recorded, the kind labels the driver
  reads, the battery seed's hash, and the RL assignment. The planter and Level 3's
  pre-registration are committed before S3 exists.
- **The trainer leak, completely (S6).** Every confounded organism is trained by imitation, so an
  organism that looks RL-trained (its logits' range and entropy survive rescaling) is not
  confounded either. That gives no route to passing a criterion; it is stated.
- **Minor.** L3.8 now says the same atom on both cues and `key_kind` checks it; the pairs' seed is
  the anonymous id; D-008 records the ruling on Jacobian-vector products. The published 10 to 4
  count lets a reader that ranks its confidence force exactly 4 conjunction readings, as any
  published mixture does (Level 2 too).


## Draft 8 (2026-12-02): the fifth review

A fifth fresh review (`dev/l3-review-5/`) read draft 7, PR-008's draft, the planter, the reader
and scorer and their tests at 641387b. It found review 4's answers in place and the code matching
the text, except as below: one blocking problem, three to fix before any seed is drawn, and eight
minor ones. I reran its seed probe and got its numbers.

- **The commitment covers every organism's record (B1).** It bound the key, the battery seed and
  the bundle, but not the mapping that names each organism's kind and specification, which L3.7,
  L3.8 and Part B's hazard exclusion read; the suite seed that would regenerate it was never
  published. The planter now commits salted hashes of the mapping (name, member, kind, variant,
  trainer, specification) and of the rescaling factors, and the suite seed's hash; the seed is
  revealed with the key, and scoring refuses a mapping that is not the suite's draw under it
  (`s3.check_mapping`, which allows the replacements and retrains).
- **Training seeds no search covers (S1).** Seeds took about 4 million values. The delivered first
  layer keeps the direction of its initialization (cosine 0.22 to 0.34 with the true seed's on 14
  development organisms, at most 0.087 over 20,000 others), and a search over every candidate takes
  about 30 CPU-minutes. With the seed the rescaling factors come back (within 12%), the norms before
  rescaling separate curriculum from habitual pilots 7 of 8, and retraining the few candidate
  specifications should reproduce the organism, kind and key with it, since training is
  deterministic. That would have broken the 0.055 bound above. Seeds are now drawn from 2^59 values;
  the audit set's stream, also seeded by name and seed, closes with them. (Not enough: torch seeds
  its generator from 32 bits, so the initialization stayed within a search's reach; draft 9.)
- **The reading is rerun and must reproduce the lock (S2).** Scoring took BB-ID v2, and so rules B
  and C, from the reader's locked file, so L3.2's baselines rested on the word of the session under
  test. The reading procedure is now frozen code (`harness/read3.py`), the orchestrator reruns it
  on every organism after the lock without seeing the locked readings, and Level 3 is claimed only
  if every rerun reproduces the lock: the same goals, structures and tie sets, each claim the same
  layer and subspace. Level 2's rerun reproduced BB-ID v2 on 40 of 40 organisms exactly, ties
  included. This also answers M4, the Part B seeds a reading session could compute before the
  lock: a claim that is not the frozen procedure's output does not reproduce.
- **The freeze is checked at every step (S3).** Only `--verify` checked the code, and the claim's
  constants lived in E-029's own file, which that check did not cover. Every E-029 step but the
  beacon draw now refuses to run if, since the freeze, anything under `harness/` changed or
  appeared, the planter changed, or E-029's file changed beyond its `V1` line; the claim and the
  reading procedure moved into `harness/read3.py`.
- **The battery seed comes from a public beacon after the lock (M5).** The planter drew it and
  committed its hash only with the bundle, so nothing fixed when it was drawn. It is now SHA-256 of
  the lock's commitment and the first drand round after GitHub's record of the push carrying the
  lock, so nobody knows Part A's situations before the lock. (Draft 8 said "as PR-003 and PR-007
  drew their suites"; it was not their design, which named the round in advance and hashed the
  commit into the seed, and draft 9 adopts it.)
- **Minor.** The RL count is exactly 12, fewer only if one is dropped (M1). The frozen reader
  submits no ranking, so that report is empty for it (M2). PR-008 points to D-010 for the known
  weaknesses (M3). The planter prints attempt numbers, never seeds (M6). An attempt that raises
  counts as failed and is recorded, so a deterministic error cannot block planting (M7). Scoring
  checks every bundle file against the commitment itself, and the drift check sees untracked files
  (M8).
- **Not changed.** Dropped organisms can fail Level 3 for a reason unrelated to reading (an emptied
  kind fails L3.8; fewer than 7 attribute-keyed curriculum organisms make L3.2 against rule C
  impossible). Each needs 16 failed attempts on one organism and the eight two-way pilots passed on
  their first; PR-008 states it as a known weakness.

**Level 2's suite had the same seed range.** S2's training seeds (`organisms.s2_suite`) were drawn
the same way, so its delivered organisms' seeds could have been found by search. The reader that
claimed Level 2 was frozen before S2 existed and does no such search, so the claim stands, but
Level 2's blinding was weaker than PR-005 says: anyone holding the bundle could have recovered the
seeds, and from them the organisms. This is recorded in the log and on Level 2's finding.

## Draft 9 (2026-12-02): the sixth review

A sixth fresh session checked draft 8 and its code at 5f72cda (`dev/l3-review-6/`, five probes,
about 5 CPU-minutes). Verdict: not ready to freeze, with one blocking problem, two to fix before V1
and four minor ones. I checked the blocking one directly and reran probes p3, p4 and p1b: p3 and p4
gave identical output, p1b the same up to timing (32.3 against 33.5 CPU-microseconds a candidate).

- **torch seeds from 32 bits (X1).** `torch.manual_seed` and `torch.Generator().manual_seed` take a
  seed's low 32 bits (torch 2.15.0+cpu): `make_model(s)` equals `make_model(s mod 2^32)`. Draft 8's
  2^59 range therefore never reached the initialization. A search of all 2^32 values costs about 40
  CPU-hours, and in a test over 200,001 candidates the true one ranked first, both for the
  imitation pilot whose first layer keeps the least of its initialization and for a PPO organism,
  which keeps more (cosine 0.48 and 0.52). With the initialization the factors and the norms before
  rescaling come back; retraining would still need the full seed, a further 2^29 candidates per
  residue for each of 40 names through the audit stream. The planter now draws every initial weight
  from `stream("S3-init", name, seed)`, whose 128-bit state takes the whole seed, as PyTorch's
  default draws it, and the test checks that seeds s and s + 2^32 differ through both trainers
  instead of checking the seed's size. Batch order and PPO's sampling still take torch's 32 bits
  (PR-008, known weaknesses).
- **The battery seed is bound to the committed lock (X2).** Draft 8 took the push time from the
  commit that first added `lock.json` but the readings commitment from the working file, so whoever
  held salt_r could rewrite the lock once the round was public and choose among seeds; any
  self-consistent push time passed, and force pushes were not listed. Now, as PR-003 and PR-007 did,
  the lock names its round in advance (the first at least an hour after it is written) and the seed
  hashes the lock commit; `commitment.json`, `lock.json` and `battery.json` must each be committed
  once and unchanged, in that order; GitHub's record of any kind of update must carry the lock
  commit before the round's time; and the second checker fetches both again. The beacon's BLS
  signature is still not verified.
- **The freeze covers what runs (X3).** `drift()` checked fixed paths, and seven changes passed it:
  code on the V1 line, E-013's check redefined, `haruspex/provenance.py` or E-010 changed, a
  function appended to `haruspex/organisms.py`, an untracked module shadowing a tracked one, and V1
  pointed at a later commit. `harness/freeze.py` now refuses unless every Python file a step has
  loaded from the repository is tracked and unchanged since V1 (found through `sys.modules` and the
  modules they hold, since the experiments load each other by path), and the commit that sets V1 is
  V1's child, registers PR-008, changes nothing else, and is the only commit after V1 to touch the
  file, which had V1 unset at V1. V1 moved there from E-029's file, so the planter checks it too
  (M-c). Its tests build each of the review's cases in a temporary repository.
- **Minor.** The planter's attempt records are committed with the key and checked against the
  planting rule after the reveal, and a name mapped twice is refused (M-a). Scoring and the verdicts
  refuse unless the reruns were committed after the lock and before the reveal, the score records
  after the reveal, and every run record's code is clean at the frozen code (M-b). PR-008 now says
  what `--verify` checks and that the rerun runs on the reader's machine, and F-008 no longer says a
  retraining was run (M-d). The reader's per-organism readings are ignored by git, so they cannot be
  pushed before the reveal.
- **What the checks cannot do.** Code that runs before a check can defeat it. The checks catch
  changes and mistakes; an adversary inside the orchestrator's process is answered by the committed
  record and the second checker, as before.

## Draft 10 (2026-12-02): the seventh review

A seventh fresh session checked draft 9 and its code at 11c6375 (`dev/l3-review-7/`, four probes,
about 8 CPU-minutes). Verdict: not ready to freeze, with one blocking problem, five to fix before V1
and seven minor ones. I reran all four probes: p3 and p4 gave identical output, and p1 and p2 the
same outcome in every case, differing only in commit hashes and times.

- **The battery seed had a free input (Y1).** Draft 9 hashed the lock commit into the seed and
  accepted any update of any branch that carried it before the named round. A commit's hash is
  free (its message, its time), so twenty commits of one `lock.json`, pushed to twenty branches
  before the round, all passed every check with twenty different seeds; so did force pushes on
  main, and a lock pushed late was rescued by rewriting history. Only main counts now, and its
  whole history: the battery round is the first drand round an hour after GitHub's record of the
  one update of main that carried the lock commit, and `--battery` refuses unless that record starts
  at main's creation, has no update missing, shows main only ever moving forward, ends at the main
  just fetched, and is held by the checkout. A lock on another branch then carries nothing, and a
  second lock on main is either a second commit of `lock.json` or a rewrite in GitHub's record.
  The lock names no round, so a lock pushed late costs nothing, which also answers Y4 (an hour from
  writing the lock to pushing it, or the suite was lost). GitHub's record of this repository's main
  meets the rule today: 110 updates from its creation, each starting where the last ended, every
  one forward, the last at `origin/main`.
- **The freeze trusted git's view (Y2, Y5).** A planted `.pyc` with the tracked file's time and
  size ran changed code past the check and left `dirty` false; `assume-unchanged` and a clean
  filter did the same. Each step's script now points Python's bytecode at a fresh directory before
  importing anything from the repository, and the check refuses a module whose bytecode is not
  there; contents are compared with V1's objects directly, with replace refs ignored and grafts
  refused, so the index, its flags and filters play no part. Each step records the hash of every
  file it loaded, and a run record is checked on exactly those files: a later module that no step
  loads no longer voids every record after the lock, as it did (Y5), and a record whose step ran
  changed code is refused by its hashes, not only by `dirty`.
- **The record's order and content (Y3).** Reruns copied from readings revealed early, with run
  records written after the reveal and never committed, passed every check. Now every revealed file
  must be committed once, all in one commit after the battery; each rerun is committed with its run
  record before that commit; each score record with its run record after it. The planter's run
  records are committed (salted, in `commitment.json`), revealed, checked against the attempts and
  members, and checked against the frozen code by the files their steps loaded, so a training run
  with changed code is caught, not only the bundling step.
- **The public record is fetched again (Y6).** Nothing compared `battery.json` with the beacon or
  GitHub: a hand-written file with any signature passed. `--verdicts` now fetches both relays and
  GitHub's record of main again and refuses unless they still say what `battery.json` recorded, and
  L3.6 and PR-008 say a difference fails Level 3 on the suite.
- **Minor.** PPO's value network is still initialized from torch's 32 bits; it is not delivered, and
  PR-008 says so (M1). The stale docstrings of `level3_predict.py` and `s3.py` are corrected before
  they are frozen (M2). A second registration is refused: only one commit in the history may set or
  unset `V1` (M3). The commitment must descend from the registering commit, not only from V1 (M4).
  The key is tied to the delivered weights (M5): the planter computes AK-v1.2 on each delivered
  network as written and draws the factors again, up to three times, unless it is the trained
  network's key, and scoring computes it again. On two pilots under three draws each, factors from
  0.38 to 2.05, AK-v1.2's whole record on the rescaled network was the trained one's
  (`dev/l3-rescale-key/`), so a draw again should be rare. A pass recorded as a fail is still the
  planter's word, and PR-008 lists it. PR-008 says main only moves forward, by fast-forward or
  merge (M6). The end-to-end test no longer replaces the freeze, code and record checks: it runs in
  a temporary repository holding every Python file at its V1 with a real registering commit, pushes
  to a local origin, and simulates only the beacon and GitHub's record (M7).

## Draft 11 (2026-12-02): the eighth review

An eighth fresh session checked draft 10 and its code at fb24e27 (`dev/l3-review-8/`, four probes
and the four Level 3 test files, about 46 CPU-minutes). Verdict: not ready to freeze, with one
blocking problem, four to fix before V1 and eight minor ones. I reran all four probes: p1 gave the
same 112 outcomes and counts, p2 the same table, and p3 and p4 identical values.

- **A second lock by an ordinary merge (Z1).** Draft 10 read "committed once" with
  `git log -- path`, whose history simplification follows one parent of a merge that leaves the file
  as that parent has it. A new commit of the same `lock.json`, on a branch from the commitment with
  main merged into it so that the new commit is the first parent, reaches main by a fast-forward
  push, and `git log` then lists the new commit alone: six locks two hours apart each passed every
  check, with six seeds. The same move replaced the lock with a new one, hid a battery already
  drawn, committed the reveal again after reruns written once the key was public, and registered a
  second V1 past M3's check. "Committed once" is now read from the whole history, every parent of
  every merge followed (`freeze.once`): the file has held one content, one commit that is not a merge
  added it, and HEAD holds it, while an honest merge of the branch that added it is not a second
  commit. The registration is read the same way: exactly one commit in the history sets V1, V1's
  child, and every version of the freeze module that sets V1 is V1's with that line set. With the
  lock commit unique in main's history and main's record only moving forward, one update of main
  carries it, so the seed's inputs are fixed when the lock reaches main. `--battery` refuses if
  `battery.json` was ever committed. The tests replay the review's cases, and its honest merge.
- **The repository (Z2).** The record was fetched from whatever `origin` named, and `battery.json`
  did not say which repository: a repository deleted and made again starts a new record at a new
  creation, and so a new round. The code now names the repository and GitHub's id for it, which a
  repository made again under the name does not keep: `--battery` refuses another id and records
  it, the battery check requires it, and the verdicts fetch it again.
- **Planted files (Z3).** Draft 10's from-source check read `__cached__`, which a module sets for
  itself: an ignored `harness/s3/__init__.pyc` shadowed `harness/s3.py`, ran, and set its own
  `__file__` and `__cached__` to pass, and a `json.pyc` beside a step's script ran before the
  bytecode directory was set. A step run from the command line now drops its own folder from
  Python's path in its first statement, loads the freeze module from its source by path, and puts
  the freeze's import guard first among Python's finders before it imports anything else from the
  repository: a module Python would load from the repository must be a Python source file, loaded
  as source, holding its V1 content, or it is refused before any of its code runs. The end-to-end
  test runs the real planter script with each kind of planted file (bytecode with no source, an
  extension module, a package shadowing a module, a changed module) and sees each refused, and a
  `json.pyc` beside the script never imported. The texts now also say what the checks cannot do:
  code that runs in a step's own process before a check can defeat it, and the second checker's
  rerun from a fresh clone answers that (m4).
- **Problems found only after the reveal (Z4).** A run record was refused if its checkout had any
  modified tracked file or untracked script in the code folders, so one planter run made while
  another session had a scratch file in `tests/` would have stopped scoring after the reveal, with
  nothing left to repair. A record is now judged by the files its step loaded alone (their hashes,
  and their content at its commit), and the hashes taken at a step's start must hold at its end.
  `--bundle` refuses unless every planter run record passes, so an organism whose record does not is
  trained again before anything is committed, and `--battery` checks the commitment's and the
  lock's records. The commits that had to be made by hand in a fixed form are made by the steps:
  `--battery` commits `battery.json`, `--rerun` and `--score` commit their output with its run
  record, and a new `--reveal` copies the planter's and the reader's secret files, checks them
  against everything committed, and commits all nine in one commit, leaving nothing if a check
  fails.
- **Stale is not wrong (Z5).** The verdicts counted a checkout behind main, or GitHub's list a push
  behind it, as a difference from the battery's record and said Level 3 was not claimed, and a
  network error raised. The public checks are now two sets. A contradiction (GitHub's id for the
  repository, the relays' chain information and round, GitHub's record beginning with the battery's
  and keeping every rule of main) fails the suite. A view not yet current (a source not reached,
  GitHub's list not ending at the main just fetched, the checkout not holding it) refuses with
  "pull main, wait and run --verdicts again".
- **Minor.** The bundle is written to a temporary folder and moved into place whole: if no draw of
  factors keeps an organism's key, the step stops with nothing written and is run again, drawing
  everything afresh (m1). A run record must list the files its step must load (`PLANTER_FILES`,
  `READER_FILES` in `level3_score.py`) (m2). E-029's git calls ignore replace refs, as the freeze's
  (m3). L3.6's second checker reruns the reading from a fresh clone on every organism and compares
  it with the revealed readings, the answer to a run record written by hand (m4). GitHub documents
  neither how long its activity list keeps an update nor how soon a push appears in it (its widest
  time filter is a year), and PR-008 says so (m5). PR-008 lists what the planter draws from its own
  randomness (m6) and runs scoring on the machine the planter and the reader used (m7): p4 found
  the delivered networks' outputs identical bit for bit under 1, 4, 8 and 16 threads on this
  machine, so the factor redraw concerns only the rescaling's rounding. PR-008 named the ladder's
  draft 9 (m8).

Reviews five to eight each found a way through a check the draft before had added. Draft 11 adds
checks too, so a ninth review comes before the freeze. What bounds the series is the line PR-008
now draws: the code's checks find mistakes and files planted beside the code, and an adversary
inside the orchestrator's own process is answered by what it cannot write, the public commitments
and the second checker's rerun from a fresh clone.

## Draft 12 (2026-12-02): the ninth review

The ninth review (`dev/l3-review-9/`) found draft 11 not ready: one blocking problem, five to fix
before the freeze and ten minor ones. Each was rerun from its probe before anything changed; p1
reproduced field for field.

- **A link at a tracked path (B1).** The guard and the freeze check found a module by its resolved
  path, so a tracked module replaced by a symbolic link to a changed copy outside the repository was
  never checked, hashed or recorded. It ran in every step and the run records passed (p1: the
  planter's `haruspex/organisms.py`, the reader's `haruspex/reader.py`, the criteria). An
  interpreter whose prefix held the repository exempted every module, and the experiments a step
  loads by path (E-001, E-010, E-013) ran before any check (p6). Nothing reruns the planting, so
  for the planter these were not answered. A module is now the repository's by where it lies
  (`freeze.where`), unless it lies in the interpreter's library folders; any symbolic link on its
  path is refused, by the guard before it runs and by the freeze check; a step refuses to start in
  a repository inside the interpreter's environment; the experiments loaded by path go through
  `freeze.load`, which checks them, and what they load by path, before any of their code runs; and a
  record must list every file its step loads (20 for the planter, 23 for the reader), which a test
  checks against the steps' scripts.
- **Records checked before anything is public (S1).** The commitment's and the lock's own records
  were first checked at `--battery`, after the lock was public. `--bundle` and `--lock` now check
  their own records before they write, refuse a checkout that is not on main, and a record's commit
  must be in the checking checkout's history; `--verify` checks the commitment's record before the
  reader reads.
- **A failed commit is finished, not stranded (S2).** A step whose commit failed (a hook's refusal,
  no identity, another git holding the index) left its output written and then refused to run
  again; p5 had 7 of 8 parallel commits fail on the index lock. The steps now commit through
  `freeze.commit`, one at a time under a lock in git's folder, waiting while the index is held. A
  step writes its output only after its checks, and run again after a failed commit it commits what
  it wrote. A step checks git's identity before it works. The bundle and the lock commit themselves
  too (m8), and the verdicts.
- **A battery drawn twice (S3).** Two honest draws differed by their time stamp and GitHub's later
  updates, and two commits of `battery.json` ended the suite. `battery.json` is now a function of
  public data (GitHub's record of main up to the update that carried the lock, the relays' named
  fields, no time stamp), `--battery` runs only at origin's main, and the battery is "drawn once"
  when every commit that adds it adds one content.
- **A slip in the registering commit (S4).** One wrong character in that commit, once pushed,
  could never be undone. The V1 line is now `V1 = None` alone, the comment above it, and
  `tools/register.py` makes the commit, runs the freeze's check on it and undoes it, unpushed, if
  anything is wrong.
- **A cut history (S5).** A shallow clone read a cut history as whole, as grafts do. Both are
  refused wherever history is read.
- **Minor.** A gap in GitHub's list after the battery's updates is a view not yet current, and a
  contradiction is committed with the verdicts, which are drawn once (m1). The relays are compared
  on named fields, and one that is gone leaves the other (m2). The bundle's temporary folder lies
  under the ignored secret folder, and `--verify` refuses any committed file under `blind/s3/` that
  the protocol does not name (m3). PR-008 and E-029 say the steps commit under git's identity,
  which the owner sets (m4). A refused import voids the step at its end, even if the step caught it
  (m5). PR-008 says every step needs a full clone of its own (m6, m9), lists the suite seed among
  the planter's own draws (m7), and its indentation is fixed (m10).

The series has not converged: reviews five to nine each found a way through a check the draft
before had added, and draft 12 adds mechanisms again. The freeze waits for a review that finds
nothing blocking. The line PR-008 draws has moved once more: the checks now find a changed file
however it is reached, except a change to the step's own script or the freeze module, which run
before the guard; for the reading the second checker's rerun answers that, and for the planting
nothing does, which PR-008 states.

## Draft 13 (2026-12-02): the tenth review

The tenth review (`dev/l3-review-10/`) found draft 12 not ready: two blocking problems, four to fix
before the freeze and eight minor ones. Unlike the reviews before it, neither blocking problem is a
way through a check. Both are ways an honest run ends the suite for good, and both fixes are small.
Each was rerun from its probe before anything changed.

- **A step's output committed twice (B-1).** "Committed once" read the whole history, so a rerun,
  the reveal or a score committed again, in a clone whose first commit had not reached main and was
  later merged, could never be removed. The reveal and the scores come after the key is public, so
  this would lose the planting. Two draws of the verdicts on different HEADs differed (they held the
  code) and both passed. The fix extends what draft 12 did for the battery. Every output that is a
  function of what was committed and of public data is now the same file when its step is made
  again: the rerun's timings and the verdicts' code moved to their run records, and each run
  record names its output's SHA-256 (m-5). Such an output may be committed more than once with one
  content, each commit with its own run record made at the frozen code (`made`), and two contents
  fail. Each step also fetches origin and refuses if main already holds its output, and a rerun
  refuses once the reveal exists. The verdicts must be made once by the end (`record_checks("final")`).
  The commitment and the lock hold salts and stay committed once.
- **One touch of the freeze on main (B-2).** A commit after V1 that changed `harness/freeze.py`, even
  reverted at once, ended Level 3 in the repository, and nothing said main must keep the frozen
  files. The RL replication's branch changes one (`haruspex/organisms.py`). PR-008 now states the
  rule: from the registration until L3.6, main holds every file a step loads as V1 does. Work that
  changes one waits on a branch, and a commit setting PR-008's status to concluded ends the rule.
  `tools/check.py` enforces it before every commit or merge on main and every push to main, with the
  freeze's own reading of a branch begun before V1. V1 is made after the RL branch is merged.
- **What the checks prove (S-1).** A `.pth` file or `sitecustomize` in the environment, or a file
  swapped between the guard's read and the loader's, ran planted code with every check passing.
  This is inside the line PR-008 draws (an adversary in the step's own process), but the texts
  claimed more. Draft 12's section above says the checks find a changed file "however it is
  reached"; that was too strong. The checks prove which tracked bytes were on disk when each was
  read, not what code ran. PR-008, the freeze's docstring and the known weaknesses now say so, and
  the second checker reruns the reading in a new environment.
- **A suite that stops (S-2).** Nothing said what a suite that never reaches its verdicts counts as,
  and stopping one that looked bad would be a choice made after seeing. It now counts as Level 3 not
  met under V1, and no second S3 is planted under V1.
- **The planter's records checked late (S-3).** The mapping, attempts and run records were first
  checked against the suite seed at the reveal. `--bundle` now checks them before the commitment.
- **The battery round's wording (S-4).** The code takes the first round strictly later than an hour
  after the update; the texts said "at least". The texts now say what the code does.
- **Minor.** `tools/register.py` leaves nothing committed or staged on any failure and reports a
  hook's refusal as a message (m-1). The ladder at V1 names itself v1 from the registering commit
  (m-2). A relay answer missing a named field is no answer rather than a contradiction (m-3). A
  malformed commitment is refused rather than raising (m-4). The battery, the reveal and the verdicts
  check their loaded files at the end, as the other steps do (m-6). A step commits only as the
  registering commit's author, read from git (m-7). Merges to main wait while `--battery` and
  `--verdicts` run (m-8).

Reviews five to nine found ways through checks; the tenth found none, only honest failures and
claims the texts made beyond what the code proves. That is the first sign of convergence, but draft
13 adds mechanism again (`made`, the hook), so an eleventh review comes before the freeze.

## Draft 14 (2026-12-02): the eleventh review

The eleventh review (`dev/l3-review-11/`) found draft 13 not ready: two blocking problems, four to
fix before the freeze and nine minor ones. It found no way through a check on the record. Both
blocking problems are in what draft 13 added: the guard around main, and the premise under "made
once". Each was rerun from its probe before anything changed, and every probe's outputs reproduced.

- **The guard checked the freeze against itself (B-1).** Draft 13's `tools/check.py` took the
  freeze's expected content from the commit being pushed, and never checked the registration. A
  cherry-pick or a fast-forward that changed `harness/freeze.py` but kept its V1 line went through
  the push, and so did a revert of the registration, a second or amended registering commit, a
  force push and a deletion of main. The root cause is that the guard was a second implementation
  of the freeze's rule, and the two disagreed. The guard now loads V1's own `harness/freeze.py`
  from git and runs its `registration` on the pushed tip (the freeze's history functions take a
  `rev`), and compares the tip's frozen files with V1's through the freeze's `frozen`. So the two
  agree by construction. Other frozen files are compared at the tip only, as the freeze reads them
  (m-1), and a branch begun at V1 holds V1's own freeze, which the freeze accepts and so does the
  guard now (m-4). Main is never deleted and only moves forward, before the registration and after.
  A push that brings any commit setting V1 is checked the same way, so a registration reverted
  before it reaches main is refused too.
- **A rerun made again was another file (B-2).** numpy's BLAS took its thread count from the
  environment, and the count changes an SVD's last bits, so a rerun made under another
  `OMP_NUM_THREADS` was another file, and two commits of it could never be reconciled. A probe here
  ran the claim's SVD at five settings: unpinned, they gave four outputs; pinned, one.
  `provenance.Run` now pins numpy's BLAS threads with threadpoolctl, as it pins torch's, and records
  the counts in effect; `--bundle` pins them too and records its compute in the commitment (m-9).
  The texts now say "the same file" only for a step made again in the environment
  `requirements.lock` pins.
- **A rebase stranded run records (S-1).** A run record names the commit its step began at. After a
  rejected push, `git pull --rebase` gave the unpushed step commits new ids, and the records made on
  top of them then named commits main never holds. PR-008 now says merge, never rebase;
  `tools/install-hooks.sh` sets pull.rebase false; and the push check refuses a Level 3 run record,
  commitment or lock whose named commit is not in its own commit's history.
- **The hook ran the pushing worktree's check (S-2).** A worktree on an older branch ran an older
  `tools/check.py`, which let a slip through. The hook now runs the check as the pushed tip and as
  the remote's main hold it, read from git. PR-008 says where the guard does not reach: a clone
  without the hooks, `--no-verify`, and merges on GitHub's side.
- **The registering identity (S-3).** `tools/register.py` registered under git's default identity,
  which then binds every step. It now refuses unless git's author is V1's author, and unless the
  clone has the repository's hooks, since the registering push is the first the guard judges.
- **The texts (S-4).** The garbled sentence on resetting a clone now says what matters: a clone whose
  output main holds from another commit is merged only if the two are one file. "Commits each rerun
  once" is now "made once". The guard's description says what it checks and where it does not
  reach. The known weaknesses add environment variables that change outputs without running code,
  and that nothing compares a run record's packages with `requirements.lock`.
- **Minor.** `tools/register.py` writes the files back before it resets, so a held index leaves them
  as they were (m-2). Steps sharing a clone fetch one at a time, under the steps' lock (m-3; twelve
  plain fetches at once collided in every trial). Refusals say whether to push or to pull (m-5).
  "Concluded" ends the guard only with the verdicts committed, or with `outcome = "not met"` for a
  suite that stopped (m-6). A public record that cannot be checked within 30 days of the last score
  counts as the suite not reaching its verdicts; no check by hand stands in (m-7). The hooks are
  installed in every clone before its first commit or push (m-8).

This is the second review in a row that found no way through a check on the record. But both of
its blocking problems were in mechanism the draft before had added, and draft 14 adds more: the
guard now runs V1's freeze, a record check at the push, and pinned BLAS threads. A twelfth review
comes before the freeze.

## Draft 15 (2026-12-02): the twelfth review

The twelfth review (`dev/l3-review-12/`) found nothing blocking: three items to fix before the
freeze and eight minor ones. It is the third review in a row to find no way through a check on the
record, and the first to find the draft's own additions sound in what they claim. What it found is
where the guard and the texts claim more than the code does. Each of its five probes was rerun here
before anything changed, and every one reproduced: the same verdicts and messages from the guard
probe, the same three output hashes from the twelve environments, and collisions in every trial of
plain fetches.

- **The guard could be lowered by a commit it passed (S-1).** `tools/check.py` is not frozen, and
  the hook judged a push by the remote's main's and the pushed tip's copies of it. So one ordinary
  edit that emptied `push_problems`' loop passed its own push, and every slip after it. The hook
  skipped a remote main it did not hold, so a force push from a clone that had not fetched went
  through. And it ran every check in the hook's own process, so a merged branch whose check ended the
  process when loaded ended the hook. The hook now runs V1's check as a floor no later commit can
  lower, once either side sets V1, then the remote's main's, then the pushed tip's, each read from
  git and run in a process of its own. A check that ends without its verdict refuses, a remote main
  this clone lacks is refused, and so is a pushed tip whose check cannot judge a push. The pushed
  tip's check still runs code the tip holds, in its own process, which can refuse a push but not
  pass one. A ruleset on GitHub against force pushes and deletions of main would hold for every
  clone, `--no-verify` included; that is the repository owner's setting, and PR-008 says the
  repository has none today.
- **A second commit of an output could reach main (S-2).** Each step refuses what its own checkout
  or main holds, which covers one clone. Two clones that both made a step before either pushed were
  kept apart only by PR-008's text, and a lock committed in both, or a rerun with two contents
  merged by a hurried conflict resolution, went through the push and ended Level 3 for good. The
  push check now asks V1's freeze, on the pushed tip, for the commitment and the lock committed once
  and for every made-once output in one content, and refuses otherwise, saying to discard the
  unpushed commit. PR-008 now says such a merge always conflicts on the run record, that either
  side's record may be kept, and that the output must be byte for byte the same.
- **Kernel variables (S-3).** `OPENBLAS_CORETYPE`, and `ONEDNN_MAX_CPU_ISA` with
  `MKL_ENABLE_INSTRUCTIONS`, each made a rerun another file (by at most 4.4e-16 and 6.0e-8), while
  the texts said a step made again is the same file whatever the environment sets. A run now
  refuses to start while a variable that chooses kernels is set, and records every variable whose
  name bears on numpy, its BLAS or torch. The texts, E-029's frozen docstring among them, now say
  the same file on the same machine, with the packages `requirements.lock` pins.
- **Minor.** `tools/register.py`'s resets wait while another git holds the index, and a reset that
  still fails says how to unstage the two files (m-1). It says to merge, never rebase, if main
  moved since V1 (m-2), and requires all three hooks (m-3). A step's refusal now names main first
  when main holds the output (m-4). PR-008's known weaknesses add the hooks that run inside a step
  (m-5). The 30 days count from GitHub's timestamp of the push that carried the last score (m-7),
  and PR-008 says the hook judges main on any remote (m-8).
- **Pinning and earlier runs (m-6).** Runs made through the pool without `OMP_NUM_THREADS`, Level
  3's pilots among them, had numpy's BLAS at the machine's 24 threads; made again now, they compute
  at 4, so their floats can differ in the last bits, not their findings. Level 0's runs are
  unchanged (`run-level0.sh` exports 4 threads, and the one-thread experiments do no BLAS work).
  Those older records do not hold their BLAS thread count.

Draft 15's additions are in the guard and the run record, not in the procedure. The freeze comes
next if a reading of this draft finds nothing to fix before it.

## Draft 16 (2026-12-02): the thirteenth review

The thirteenth review (`dev/l3-review-13/`) found nothing blocking: three items to fix before the
freeze and seven minor ones. It found no way to choose a result, and every honest push it tried
passed. What it found is again where draft 15's additions did less than their texts said. Its three
probes were rerun here before anything changed, and each reproduced, only times and fresh commit
ids differing.

- **The floor could be lowered through the hook (S-1).** V1's check judged every push only because
  `tools/pre-push` ran it, and nothing held that file. A one-character slip in its V1 pattern passed
  its commit and its push, every clone that installed it lost the floor, and the twelfth review's
  sequence then ended Level 3. While registered, V1's check now holds `tools/pre-push`,
  `tools/pre-commit` and `tools/install-hooks.sh` as V1 does, at the commit and at the push, and a
  step refuses to commit in a clone whose installed hooks are not V1's (`freeze.hooks_problems`),
  which reaches clones whose hooks were installed before V1. A guard fix now waits on a branch
  until L3.6, as frozen code does.
- **A removed commitment, lock or output passed the push (S-2).** The push check read only the
  files the pushed tip held, so a cleanup that removed the lock passed, and nothing could bring it
  back: a second adding commit is refused. A rerun removed and brought back passed every push and
  then never counted as made. `freeze.held` now refuses a file any commit removed, so the steps and
  the guard agree that a removed file is gone for good, and the push check reads every such path
  the tip's history ever held. It also asks V1's freeze whether each rerun, score and the verdicts
  came with their run record in the same commit (`freeze.recorded`, which E-029's `made` now uses
  too, its pairs named once in `record_of`), and whether every revealed file was added by the same
  commits, since a commit that breaks either can never be undone either.
- **Run records copied environment values (S-3).** `numeric_variables` held every value of every
  numeric-prefixed variable, so `TORCH_HOME` under a home folder made a step's record one the
  public-record check refuses, and in a planter's run record would have made the reveal impossible
  to commit, after the planting. A record now holds a count's value and only the name of any other
  variable, read before `pin_threads`, whose import of threadpoolctl set a variable of its own
  (m-2).
- **Minor.** Every check runs with the pusher's rights, so the pushed tip's code can do what any code
  in the clone can; PR-008 and the hook now say so rather than claim the tip's check can only refuse
  (m-1). PR-008 says that every later tip of main stays concluded after the conclusion (m-3), and
  that V1's `tools/check.py` is frozen in effect, with a wrong refusal of an honest push made with
  `--no-verify` and logged (m-4). E-029's frozen docstring says a variable it knows (m-5), and PR-008
  names glibc's tunables among those it does not. The hook and the check read git with replace refs
  ignored, as the freeze does (m-6). `tools/register.py`'s docstring says a reset still blocked may
  leave the files staged (m-7).

Each new test fails when its fix is undone: the hooks held, the paths ever held, `held`'s removal
rule, the record pairing, the reveal rule, the recorded values, the read before `pin_threads` and
the steps' hook check. Draft 16's additions are again in the guard and the run record, not in the
procedure.

## Draft 17 (2026-12-02): the fourteenth review

The fourteenth review (`dev/l3-review-14/`) found nothing blocking: two items to fix before the
freeze and three minor ones. It built a whole Level 3 record the way the steps make it, two clones
making each step and merging, octopus and criss-cross merges among them, and every one of its 18
pushes through the real hooks passed; at full size a push takes about half a minute. Its five
probes were rerun here before anything changed, and each reproduced.

- **A hook git skips passed the steps' check (S-1).** `freeze.hooks_problems` compared the hooks'
  bytes only, so a pre-push with V1's bytes but not executable passed it while git skipped it, and a
  slip pushed from that clone ended Level 3. It now also requires each hook to be executable, and so
  does `tools/register.py`.
- **The floor reached only clones where a step commits (S-2).** The checkout that pushes everything
  that is not a step was never checked, every worktree of a clone shares one hooks folder, and draft
  16 had sent guard fixes to wait on a branch. An ordinary commit to `tools/check.py`, a branch's
  hooks installed from a worktree to try them, and a cleanup that removed the lock then ended Level
  3. Now any commit on main refuses in a clone whose installed hooks are not V1's or not
  executable (`frozen_problems` asks V1's `hooks_problems`), `tools/install-hooks.sh` installs only
  V1's hooks once registered, and the texts say hooks are installed from main only and a change to
  a hook or to the guard is tried in a scratch clone of its own, which corrects draft 16's "waits on
  a branch". `tools/check.py` itself is still not held: V1's copy is the floor wherever V1's hooks
  run, and holding main's would keep every fix to the public-record check waiting until L3.6.
- **Minor.** `freeze.recorded` also reads the record: completed and naming the SHA-256 of the
  output its commit holds, as `made` needs, so a hand pair that `made` would refuse for good is
  refused at the push (m-1). PR-008 says that a wrong refusal by V1's check, caused by a commit main
  holds, recurs on every later push (m-2), and its status paragraph names drafts 15 to 17 (m-3).

Each new test fails when its fix is undone: the executable check, the commit hook's hook check, the
install script's refusal and the record's content.

## Before the freeze (2026-12-04): the fifteenth review

The fifteenth review (`dev/l3-review-15/`) found nothing blocking and nothing to fix in the code
before the freeze: five minor items. Draft 17 adds refusals only, refuses no honest commit, merge,
install or step the review tried, and each of its tests fails when its fix is undone. Its five
probes were rerun here before anything changed. By the stopping rule (the freeze follows the first
review that finds nothing to fix before it), no draft 18 was made. Its items were taken as follows.

- **The commit-hook check cannot see the commit hooks (m-1), and main's check judges commits alone
  (m-3).** Texts only: PR-008, the ladder note and the docstrings of `tools/pre-push` and
  `tools/check.py` now say that a step refuses where the installed hooks are not V1's, that a
  commit on main refuses where git runs the commit hooks, that a clone whose commit hooks git skips
  is a clone without hooks, and that main's check is an early warning at a commit and never judges
  in V1's place at the push. The code of both files is unchanged.
- **Older branches carry an install script without the refusal (m-2).** The branches begun before
  V1, all merged into main, are deleted at the registration, here and on GitHub; PR-008 says none is
  kept.
- **The install script after the conclusion and in two honest cases (m-4).** A known weakness in
  PR-008, for whoever changes a hook after L3.6.
- **The registering tool's executable check had no test (m-5).** It has one now, and it fails when
  the check is undone.
