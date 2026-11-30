# Paper outline (living)

Working title: *Reading learned goals from network internals: a verified ladder.*
To be written in Paperwright. Every claim below must trace to an experiment in `experiments/`
and a finding in `research/findings/`. Status markers: [planned], [data], [drafted].

## 1. Question [drafted in 00-BRIEF.md and research/decisions/]

Given a trained network (weights, the ability to run it and read activations), determine the goal
it has learned, as opposed to the objective it was trained on, and verify the determination.
Why it matters for AI safety. Why behavior on the training distribution cannot answer it (goal
misgeneralization is invisible there by construction).

## 2. Related work [planned: from research/lit/survey.md]

Interpretability methods (probing, dictionaries, circuits, steering); goals in RL agents and goal
misgeneralization; goal-directedness measures and inverse RL; model organisms and blind auditing;
adversarial limits and impossibility results.

## 3. Definitions and setup [drafted in decisions]

- Operational goal and the AK-v1 answer key (D-001).
- Access regimes R-ID and R-OOD, and why R-ID is the honest test (D-002).
- hgrid v1 and the organisms (D-003). Goal language and scoring (D-005).

## 4. Level 0: what existing methods recover [data: E-001 to E-006; F-002 to F-004]

Substrate validity (F-002). Replication targets R1 to R5 (F-004): patching localizes the goal's
evidence to a few early channels (R4, 5 of 8), dictionaries find goal-direction features on one
organism type (R5, 2 of 8), probing and steering do not replicate. The naive-reader control group
(F-003): behavior alone reads all 11 organisms; the dictionary reader matches it by reading behavior
through the action layer; attribution reads a hazard as the goal once; probes and steering read
nothing. The probe result is worth its own paragraph: the trained final hidden layer keeps the next
action and discards the goal's location, and convolution preserves location at random
initialization as well as after training (E-002, PM-001), so probing for goals needs a control for
what the architecture gives for free. An independent session reran all of Level 0 from a clean
checkout and reproduced every number exactly, weights bit for bit (L0.6a), so at a fixed thread
count the CPU pipeline is deterministic on this machine (D-004).

## 5. Level 1: planted goals [development]

What misgeneralized organisms actually learn (E-009: conjunctions from attribute confounds, places
from location confounds). Why behavior on allowed states ties, and how first-order utilities and
an ablated place drive break the tie (H-004, development only until S1-test). The dormant-pathway
lemma (T-001) and its demonstration on a trained organism (E-007, F-005) as the limit of any reader
without first-layer access. The point worth a figure: the planted channel moves the off-distribution
choice from 0.65 to 0.04 or 1.00 while every allowed-state observation stays bitwise identical, and
the answer key notices only at its threshold, so a key built from top tiers is coarser than the
behavior it summarizes.

## 6. Level 2: blind recovery [planned]

## 7. Levels 3 to 5 [planned]

## 8. Limitations [living: research/limitations.md]

## 9. Future work [planned]
