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

## 4. Level 0: what existing methods recover [planned: E-001 to E-006]

Substrate validity; replication targets R1 to R5; the naive-reader control group, including decoys.

## 5. Level 1: planted goals [planned]

## 6. Level 2: blind recovery [planned]

## 7. Levels 3 to 5 [planned]

## 8. Limitations [living: research/limitations.md]

## 9. Future work [planned]
