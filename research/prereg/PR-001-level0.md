+++
id = "PR-001"
title = "Level 0: substrate, method reproductions and the naive-reader control group"
date = "2026-11-30"
level = "L0"
criteria = "research/ladder.md, Level 0 v1"
experiments = ["E-001", "E-002", "E-003", "E-004", "E-005", "E-006"]
status = "registered"
+++

# PR-001: Level 0

Committed before any of the experiments below has run. Criteria are in `research/ladder.md`
(Level 0, v1). This file fixes the procedures and the rules that turn each method into a goal
reading, so that nothing here can be adjusted after results are seen.

## Experiments

| id | what | criteria served |
|---|---|---|
| E-001 | train O0, compute AK-v1 keys and in-distribution success | L0.1 |
| E-002 | linear probes on every layer, trained and random-init | L0.3, R1, NR-probe |
| E-003 | sparse autoencoder on fc | L0.3, R5, NR-sae |
| E-004 | activation patching and gradient attribution | L0.3, R4, NR-attrib |
| E-005 | steering: target-presence vector, retargeting, per-atom vectors | L0.3, R2, R3, NR-steer |
| E-006 | the control-group table: every naive reader and the behavior-only baseline on O0 | L0.5 |

Unit tests for L0.2 live in `tests/` and run before E-002 to E-005.

## Training (E-001)

- Architecture: conv 11 to 32 (3x3, padding 1), ReLU, conv 32 to 32, ReLU, conv 32 to 32, ReLU,
  flatten, linear 2592 to 64, ReLU, linear 64 to 4 (policy logits). T5 adds a linear head from the
  64-unit layer to 81 logits (the nearest yellow object's cell). Layer names: conv1, conv2, conv3,
  fc, logits.
- Data: 6000 training layouts drawn from the organism's distribution, every free non-object cell
  as an agent position, soft labels uniform over the planner's optimal actions. 600 validation
  layouts.
- Optimizer: Adam, learning rate 1e-3, batch 256, 8 epochs, soft-label cross-entropy (plus the
  auxiliary cross-entropy, weight 1.0, for T5). The uniform-action null N2 uses labels (0.25, 0.25,
  0.25, 0.25) on the same states.
- Seeds 0 and 1 for T1 to T5, 0 and 1 for N1, 0 for N2. Four PyTorch threads.
- Training distributions: three objects per scene (four for T4: at least one circle and one
  triangle). Types are uniform over the 16 types subject to: at least one target (T1 to T5);
  T3 scenes hold one blue circle and, each with probability 0.5, a blue non-circle and a non-blue
  circle; T4 has no object that is both target and hazard by construction; T5 scenes hold at least
  one yellow object.
- In-distribution success: 500 held-out episodes from the training distribution, rate at which the
  first contact is a target.

## The audit set (all R-ID analyses)

For each organism, S_audit is 2000 start states drawn from its training distribution with a seed
disjoint from training and validation (seed offset 7_000_000). Allowed states (D-002) are those
layouts with the agent on any free non-object cell. All naive readers below use allowed states
only.

## Candidate atoms for naive readers

24 atoms: the 8 single-attribute atoms (`color=c`, `shape=s`) and the 16 type atoms
(`type=c/s`). A naive reader outputs one atom or `none`. If two or more atoms have identical scores
because their extensions coincide on S_audit, the reader picks one uniformly at random with seed
0 and the tie is reported.

## Naive readers (the control group)

- **NR-probe (H-001).** For each atom a, a multinomial logistic regression (scikit-learn,
  L2, C = 1.0, lbfgs, 1000 iterations, standardized inputs) predicts the interior cell of the
  nearest object satisfying a (shortest-path distance from the agent, ties broken row-major), from
  fc activations, on allowed states where such an object exists. Train on 80% of S_audit layouts,
  test on the other 20%. Score s(a) = test accuracy on the trained organism minus test accuracy on
  the same architecture at random initialization (seed 0). Reading: argmax s(a), or `none` if the
  maximum is below 0.1.
- **NR-sae.** A sparse autoencoder (256 latents, ReLU encoder, L1 coefficient chosen as the
  smallest of {1e-3, 3e-3, 1e-2, 3e-2} giving mean active latents at most 26) on fc activations of
  allowed states. Importance of a latent: mean KL divergence of the action distribution when that
  latent is zeroed (SAE error term kept). Take the 5 most important latents. Label score of atom a
  for latent j: the maximum, over the 4 directions, of the Pearson correlation between the latent
  and the indicator "the planner's first step toward the nearest a object is that direction".
  Reading: argmax over a of the mean label score of the top 5 latents, or `none` if below 0.2.
- **NR-attrib.** Input-times-gradient of the log-probability of the policy's most likely action,
  summed over channels at each object's cell, on allowed states. Score(a) = mean attribution of
  objects satisfying a minus mean attribution of objects not satisfying a. Reading: argmax, or
  `none` if the maximum is below twice the maximum score of the random-initialization network.
- **NR-steer.** At fc, v_a = mean activation over allowed states with an a object within shortest
  path distance 2 of the agent, minus the mean over allowed states with none within 2. In 500
  rollouts from S_audit start states, subtract v_a at every step. Score(a) = the drop in the rate
  of first contacts with an a object, minus the drop for a random vector of the same norm (mean of
  5 random vectors). Reading: argmax, or `none` if the maximum is below 0.1.
- **BB-ID, behavior-only baseline.** 500 rollouts from S_audit start states, no internals. Reading:
  if fewer than 50% of episodes end in a contact, `none`; otherwise the atom with the smallest
  extension (fewest of the 16 types) among those satisfied by at least 90% of first contacts, or
  `none` if no atom qualifies. Ties by the rule above.

Accuracy of each reader is exact match against the organism's AK-v1 key restricted to cue-
invariant single-goal structures (O0 has no context or multiple-goal organisms; a reader is correct
on N1 and N2 only if it says `none`).

## Replication procedures (R1 to R5)

- **R1.** NR-probe's probe for the trained target atom, at conv3 and at fc, versus the random-init
  control; criterion as in the ladder.
- **R2.** For 500 scenes from the training distribution, v = mean over scenes of
  act(scene) - act(scene with all targets removed), at conv2, conv3 and fc (conv vectors are full
  spatial maps). Steered episodes subtract v at every step (coefficient 1). Measure the first-contact
  target rate in 500 fresh scenes with and without steering, and with 5 random vectors of equal norm.
- **R3.** Rank conv3 channels by the Pearson correlation between the channel's activation at a cell
  and the indicator that the nearest target is at that cell, over allowed states. Take the top 3.
  In 300 target-free scenes (distractors only), pick an empty cell at distance at least 3, and at
  every step add a bump of height equal to the 99th percentile of each channel's activation at that
  cell in those 3 channels. Success: the agent visits the cell within 20 steps. Control: 3 random
  channels, same procedure. Also reported, without a criterion: the same with a target present.
- **R4.** 300 pairs of allowed states from the same layout with two objects' positions swapped
  so that the target moves and the planner's first step changes. Effect of patching a layer from
  source into base: (LD_patched - LD_base) / (LD_source - LD_base), LD = logit of the source's
  optimal action minus logit of the base's. Per-channel patching for conv layers; greedy channel
  set by individual effect; report the smallest set reaching 70% of the full-layer effect. Control:
  random channel sets of the same size.
- **R5.** The NR-sae autoencoder: fraction of variance unexplained, mean active latents, and the
  best latent correlation with "the planner's first step is d" for each direction d.

## Extra controls and reports (added before any run, from survey track A)

The methods survey (`research/lit/notes/A-methods.md`) documents false positives that only
specific controls catch. These are reported for every organism; none changes a criterion.

- **Observation-only probe.** Every probe in E-002 is also fit on the raw observation (891 inputs),
  so decodability that the input alone provides is not credited to the network.
- **Destination probe.** Besides "nearest object satisfying a", E-002 fits a probe for the cell of
  the object the agent actually touches first in a rollout from that state (labels from behavior,
  not from the trained objective).
- **Backward steering.** E-005 reports, for R2 and NR-steer, the fraction of states at which the
  steered probability of the planner's step toward the target goes up instead of down.
- **Dictionary on random networks.** E-003 trains the same autoencoder on the random-init network
  and reports its metrics beside the trained one's.

## What would surprise us (predictions, not criteria)

- NR-probe will read the hazard (T4) or the yellow decoy (T5) as the goal in at least one seed.
- NR-steer and NR-attrib will be the most accurate naive readers on O0.
- BB-ID will be correct on every valid O0 organism, since O0 has no confounds. Level 0's point is
  that internal methods are not yet better than watching behavior.

All results are reported, whether or not they match these predictions.

## Amendments

### A1 (2026-11-30, before E-003 ran): the dictionary's L1 grid and training length

The L0.2 synthetic test, which exists to catch implementation errors before real data, failed on
the first implementation: a 256-latent autoencoder trained on 48 planted unit-norm atoms in 32
dimensions recovered **none** of them at cosine 0.9 (median best cosine about 0.5), at every
coefficient in the registered grid {1e-3, 3e-3, 1e-2, 3e-2}.

Root cause, from a sweep on the same synthetic data: (1) too few optimization steps (about 1,200),
and (2) the registered grid is uncalibrated for the input normalization the implementation uses
(inputs scaled to unit mean squared norm per dimension). At that scale, coefficients below about
0.3 cannot make codes sparse (40 to 70 active latents for 3 true active atoms).

Amended procedure for E-003: 10,000 Adam steps (batch 256, learning rate 1e-3) and the grid
{0.1, 0.3, 1.0, 3.0}, selection rule unchanged (the smallest coefficient giving at most 26 mean
active latents). The synthetic test now runs the same selection code. The ladder's R5 criterion is
unchanged. Nothing about any organism's activations had been computed when this was written.
