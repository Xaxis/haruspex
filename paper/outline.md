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

## 5. Level 1: planted goals [data: E-009 to E-011; F-006, F-007; L1.5 passed]

What misgeneralized organisms actually learn: in 8 of 8, an attribute confound produced the
conjunction and a location confound the place (F-006, E-009 and E-010). Why behavior on allowed
states ties, and how first-order utilities and an ablated place drive break the tie (H-004). The
test: the reader frozen and pushed 714 seconds before the public random round that drew S1-test,
readings pushed before any key was opened, then one score: 19 of 20 exact (0.95), 3 of 4
misgeneralized, against behavior alone 16 and NR-sae 12 (F-007, figure F7), and a fresh session's
reread with the frozen code agreed on all 20 (L1.5). The honest paragraph:
the advantage over behavior rests on 3 discordant organisms (p = 0.125), and the one miss is a
threshold bracketed on four development organisms (figure F8). The dormant-pathway lemma (T-001)
and its demonstration on a trained organism (E-007, F-005) as the limit of any reader without
first-layer access. The point worth a figure: the planted channel moves the off-distribution
choice from 0.65 to 0.04 or 1.00 while every allowed-state observation stays bitwise identical, and
the answer key notices only at its threshold, so a key built from top tiers is coarser than the
behavior it summarizes.

## 6. Level 2: blind recovery [data: E-012, E-013, E-017; F-008]

The protocol as a sequence of public commits: a planter session draws and trains 40 organisms from
operating-system randomness and commits a hash of the key; a fresh reader session clones the
commitment commit, reads with the reader frozen for Level 1, and commits a hash of its readings;
then the reveal. 40 of 40 exact, against behavior alone 31, the reader alone right on 9 and the
baseline alone on none (p = 0.002). The honest paragraph, which is the section's real result:
all 10 misgeneralized organisms resolved their confound the way all 8 earlier ones did, and a
behavior-only tie-break that encodes that habit also scores 40 of 40 (and 20 of 20 on S1-test).
Blinding answers whether the reader needs to know the key; it cannot answer whether the internals
add to a well-chosen prior, which needs organisms that break the habit.

## 7. Levels 3 to 5 [planned; data so far: E-018, E-019, E-021; F-009; D-011]

Two results shape Level 3 before it runs. First, training history decides how a confound resolves:
one-way confounds and a curriculum (one attribute first, then the two-way confound) keep the single
attribute, and the curriculum's final data match a habitual organism's exactly (E-018, E-019), so
the test the internals must pass exists. Second, a negative result worth its own paragraph: on hgrid
no activation interchange separates the goal from what and where the objects are (F-009). A
subspace found with the goal, one found without it, and one found from a wrong reading move the
choice equally at every layer tried, because the goal lives in the weights and swapping two
objects' codes is swapping the objects. So the brief's causal half can be met here only in a
narrowed sense (D-011), and a goal-specific causal test needs organisms that hold their goal in
memory, where a counterfactual can change the goal without changing the scene.

## 8. Limitations [living: research/limitations.md]

## 9. Future work [planned]

Organisms with a goal held in memory (D-011), as the substrate for a goal-specific causal test.
